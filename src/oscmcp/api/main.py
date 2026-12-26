"""Main entry point for OSC-MCP FastAPI server."""

import asyncio
import logging
import platform
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from oscmcp import __version__
from oscmcp.activity_log import activity_log
from oscmcp.api import api_router
from oscmcp.api.logs import router as logs_router
from oscmcp.app_detect import detect_all
from oscmcp.osc.client import OSCClient
from oscmcp.server import server as mcp_server

logger = logging.getLogger(__name__)

_START_TIME = time.time()


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    activity_log.info("server", "Server started")
    yield


app = FastAPI(
    title="OSC-MCP API", description="REST interface for OSC-MCP tools", version=__version__, lifespan=lifespan
)

# Enable CORS for the webapp and Tauri WebView
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:10766",
        "http://127.0.0.1:10766",
        "http://localhost:10767",
        "http://127.0.0.1:10767",
        "http://tauri.localhost",
        "https://tauri.localhost",
        "tauri://localhost",
    ],
    allow_origin_regex=r"https?://(?:[a-zA-Z0-9-]+\.ts\.net|.*?\.tail-[a-f0-9]+\.ts\.net|tauri\.localhost|localhost|127\.0\.0\.1|192\.168\.\d{1,3}\.\d{1,3}|10\.\d{1,3}\.\d{1,3}\.\d{1,3}|100\.\d{1,3}\.\d{1,3}\.\d{1,3})(?::\d+)?$|^tauri://localhost$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)
app.include_router(logs_router)


@app.get("/api/v1/health")
@app.get("/health")
async def health():
    return {"status": "ok", "server": "osc-mcp-sota", "version": __version__}


@app.get("/api/v1/stats")
async def stats(request: Request):
    """Live state: which wrapped apps run here, and what this process has sent.

    OSC over UDP has no handshake, so "running" means the app's process exists, not
    that it is listening for OSC.
    """
    apps = await asyncio.to_thread(detect_all)
    return {
        "targets": {
            a.key: {
                "status": "running" if a.running else "installed" if a.installed else "not_installed",
                "port": a.default_osc_port,
            }
            for a in apps
        },
        "messages_sent": OSCClient.total_sent,
        "uptime_seconds": int(time.time() - _START_TIME),
        "backend_port": request.url.port,
    }


@app.get("/api/v1/diagnostics")
async def diagnostics():
    """Return server diagnostics: tool count, version, system info."""
    tools = await mcp_server.list_tools()
    tool_count = len(tools)

    return {
        "status": "ok",
        "server": "osc-mcp-sota",
        "version": __version__,
        "uptime_seconds": int(time.time() - _START_TIME),
        "tool_count": tool_count,
        "system": {
            "platform": platform.system(),
            "release": platform.release(),
            "python": platform.python_version(),
            "machine": platform.machine(),
        },
        "errors": [],
    }


@app.get("/api/v1/capabilities")
async def capabilities(request: Request):
    """Return server capabilities for SOTA discovery."""
    from oscmcp.server import server as mcp_srv

    tools = await mcp_srv.list_tools()
    tool_count = len(tools)

    return {
        "server": "OSC-MCP",
        "version": __version__,
        "transport": ["stdio", "http"],
        "port": request.url.port,
        "features": ["tools", "resources", "prompts", "sampling", "prefab", "skills"],
        "tool_count": tool_count,
    }


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=10767)
