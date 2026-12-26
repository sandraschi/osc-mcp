"""Universal Tool API for OSC-MCP.

Exposes FastMCP tools through a standardized REST interface.
"""

import logging
from typing import Any

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from oscmcp.activity_log import activity_log
from oscmcp.server import server

logger = logging.getLogger(__name__)

router = APIRouter(tags=["tools"], prefix="/tools")


class ToolParameter(BaseModel):
    name: str
    type: str
    description: str | None = None
    required: bool = True


class ToolInfo(BaseModel):
    name: str
    description: str
    parameters: list[ToolParameter] = []


class ToolCallRequest(BaseModel):
    name: str
    arguments: dict[str, Any] = {}


class ToolCallResponse(BaseModel):
    status: str
    result: Any = None
    message: str | None = None


@router.get("/", response_model=list[ToolInfo])
async def list_tools() -> list[ToolInfo]:
    """List all registered MCP tools."""
    try:
        tools: list[ToolInfo] = []

        # FastMCP 2.14.3 tool manager access
        # FastMCP 3.4+ public async API (private attrs removed)
        tool_sources = await server.list_tools()

        for tool in tool_sources:
            params = []
            if hasattr(tool, "parameters") and tool.parameters:
                schema = tool.parameters.get("properties", {})
                required_list = tool.parameters.get("required", [])

                for p_name, p_info in schema.items():
                    params.append(
                        ToolParameter(
                            name=p_name,
                            type=p_info.get("type", "any"),
                            description=p_info.get("description"),
                            required=p_name in required_list,
                        )
                    )

            tools.append(ToolInfo(name=tool.name, description=tool.description or "", parameters=params))

        return tools

    except Exception as e:
        logger.error(f"Error listing tools: {e!s}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error listing tools: {e!s}",
        )


@router.post("/call", response_model=ToolCallResponse)
async def call_tool(request: ToolCallRequest) -> ToolCallResponse:
    """Execute a registered MCP tool."""
    try:
        logger.info(f"Calling tool via API: {request.name} with args: {request.arguments}")

        # Execute tool via FastMCP instance
        result = await server.call_tool(request.name, request.arguments)

        # Most tools report failure in their payload rather than by raising
        payload = result.structured_content or {}
        meta = {"tool": request.name, "arguments": request.arguments}
        if payload.get("status") == "error":
            activity_log.warn("tool_call", f"{request.name}: {payload.get('message', 'error')}", **meta)
        else:
            activity_log.info("tool_call", f"{request.name}: ok", **meta)

        return ToolCallResponse(status="success", result=result, message=f"Tool {request.name} executed successfully")

    except ValueError as e:
        activity_log.error("tool_call", f"{request.name}: {e}", tool=request.name, arguments=request.arguments)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error calling tool {request.name}: {e!s}", exc_info=True)
        activity_log.error("tool_call", f"{request.name}: {e}", tool=request.name, arguments=request.arguments)
        return ToolCallResponse(status="error", message=str(e))
