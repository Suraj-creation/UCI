"""``GET /api/inst/health``: liveness for the institutional profile. No tenant data."""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError

from deeptutor.institution.db import get_engine
from deeptutor.institution.db.migrate import database_revision, head_revision
from deeptutor.multi_user.missing_user import context_fallback_total

router = APIRouter()


@router.get("/health")
def health() -> JSONResponse:
    fallback = context_fallback_total()
    try:
        at_head = database_revision(get_engine()) == head_revision()
    except OperationalError:
        return JSONResponse(
            {"status": "unavailable", "db": "down", "context_fallback_total": fallback},
            status_code=503,
        )
    status = "ok" if at_head and fallback == 0 else "degraded"
    return JSONResponse(
        {"status": status, "db": "ok", "schema_head": at_head, "context_fallback_total": fallback},
        status_code=200 if status == "ok" else 503,
    )
