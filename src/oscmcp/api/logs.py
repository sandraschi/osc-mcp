"""Activity log API for the dashboard Logs page."""

from typing import Any, Literal

from fastapi import APIRouter, Query
from fastapi.responses import Response

from oscmcp.activity_log import activity_log

router = APIRouter(tags=["logs"], prefix="/api/logs")


@router.get("")
async def get_logs(
    limit: int = Query(50, ge=1, le=2000),
    offset: int = Query(0, ge=0),
    level: str | None = None,
    kind: str | None = None,
    search: str | None = None,
    sort: Literal["asc", "desc"] = "desc",
    after_id: str | None = None,
) -> dict[str, Any]:
    """Query log entries; `level` is a minimum, `after_id` returns only newer entries."""
    return activity_log.query(
        limit=limit, offset=offset, level=level, kind=kind, search=search, sort=sort, after_id=after_id
    )


@router.get("/stats")
async def logs_stats() -> dict[str, Any]:
    """Entry counts by level and kind."""
    return activity_log.stats()


@router.get("/export")
async def logs_export(
    format: Literal["json", "csv"] = "json",
    level: str | None = None,
    kind: str | None = None,
    search: str | None = None,
) -> Response:
    """Download the matching entries."""
    return Response(
        content=activity_log.export(format=format, level=level, kind=kind, search=search),
        media_type="text/csv" if format == "csv" else "application/json",
        headers={"Content-Disposition": f'attachment; filename="logs.{format}"'},
    )


@router.delete("")
async def clear_logs() -> dict[str, Any]:
    """Empty the log."""
    activity_log.clear()
    return {"success": True, "message": "Logs cleared."}
