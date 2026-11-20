"""Opt-in trace of the requests the agent loops send to the model provider.

Off unless ``DEEPTUTOR_PROVIDER_TRACE_DIR`` names a directory. When set, every
traced call writes one JSON file there: turn and session id, the call's kind,
model, tool names, full tool schemas, ``tool_choice`` and the messages exactly
as they leave the loop. Nothing else from the request is copied, so API keys,
headers and endpoint settings never reach the file. Inline image data is
replaced by its length.

It exists so a live turn (browser, WebSocket, SDK) can be inspected after the
fact without a harness. Tracing never raises into the caller.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
import threading
import time
from typing import Any

logger = logging.getLogger(__name__)

TRACE_DIR_ENV = "DEEPTUTOR_PROVIDER_TRACE_DIR"
_COUNTER = {"n": 0}
_LOCK = threading.Lock()


def trace_dir() -> Path | None:
    raw = os.environ.get(TRACE_DIR_ENV, "").strip()
    return Path(raw) if raw else None


def _scrub(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _scrub(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_scrub(item) for item in value]
    if isinstance(value, str) and value.startswith("data:") and len(value) > 200:
        return f"{value[:40]}…[{len(value)} chars]"
    return value


def _tool_names(tools: Any) -> list[str]:
    names = []
    for tool in tools or []:
        if isinstance(tool, dict):
            names.append(str((tool.get("function") or {}).get("name") or tool.get("name") or ""))
    return names


def trace_provider_request(
    *,
    kind: str,
    request: dict[str, Any],
    turn_id: str = "",
    session_id: str = "",
) -> None:
    """Write one request to the trace directory, if tracing is on. Never raises."""
    directory = trace_dir()
    if directory is None:
        return
    try:
        with _LOCK:
            _COUNTER["n"] += 1
            seq = _COUNTER["n"]
        record = {
            "kind": kind,
            "turn_id": turn_id,
            "session_id": session_id,
            "time": time.time(),
            "model": request.get("model"),
            "tool_names": _tool_names(request.get("tools")),
            "tool_choice": request.get("tool_choice"),
            "tools": _scrub(request.get("tools") or []),
            "messages": _scrub(request.get("messages") or []),
        }
        directory.mkdir(parents=True, exist_ok=True)
        safe_turn = "".join(ch for ch in turn_id if ch.isalnum() or ch in "-_")[:80] or "noturn"
        name = f"{int(record['time'] * 1000)}_{seq:05d}_{safe_turn}_{kind}.json"
        (directory / name).write_text(
            json.dumps(record, ensure_ascii=False, indent=1, default=str), encoding="utf-8"
        )
    except Exception:
        logger.warning("provider request trace failed", exc_info=True)


__all__ = ["TRACE_DIR_ENV", "trace_dir", "trace_provider_request"]
