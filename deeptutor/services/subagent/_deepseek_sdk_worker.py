"""Run the optional, blocking DeepSeek SDK inside a contained process."""

from dataclasses import dataclass
import json
import os
from pathlib import Path
import sys
from threading import Lock
from typing import Any, BinaryIO

MAX_REQUEST_BYTES = 1024 * 1024
MAX_FRAME_BYTES = 1024 * 1024
MAX_OUTPUT_BYTES = 16 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class SdkRequest:
    prompt: str
    session_id: str
    dsh_home: str
    model: str
    effort: str

    @classmethod
    def read(cls, path: Path) -> "SdkRequest":
        with path.open("rb") as handle:
            data = handle.read(MAX_REQUEST_BYTES + 1)
        if len(data) > MAX_REQUEST_BYTES:
            raise ValueError("Oversized SDK request")
        fields = json.loads(data)
        if not isinstance(fields, dict) or not all(type(value) is str for value in fields.values()):
            raise ValueError("Invalid SDK request")
        request = cls(**fields)
        # Payload custody ends before the SDK or any of its children starts.
        path.unlink()
        return request


def _run(request: SdkRequest, protocol: BinaryIO) -> None:
    from deepseek_harness import DeepSeekHarness

    output_size = 0
    failed = False
    lock = Lock()

    def write(frame: dict[str, Any]) -> None:
        nonlocal output_size, failed
        with lock:
            if failed:
                raise ValueError("Invalid SDK output")
            try:
                line = json.dumps(frame, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
                encoded = line.encode("ascii") + b"\n"
                output_size += len(encoded)
                if len(encoded) > MAX_FRAME_BYTES or output_size > MAX_OUTPUT_BYTES:
                    raise ValueError("Oversized SDK output")
                protocol.write(encoded)
                protocol.flush()
            except Exception:
                failed = True
                raise

    def on_notification(notification: Any) -> None:
        if getattr(notification, "method", None) != "session.event":
            return
        payload = getattr(notification, "payload", None)
        if isinstance(payload, dict) and isinstance(event := payload.get("event"), dict):
            write({"type": "notification", "event": event})

    options = {"cwd": os.getcwd(), "dsh_home": request.dsh_home, "profile": "sdk"}
    if request.model:
        options["model"] = request.model
    if request.effort:
        options["reasoning_effort"] = request.effort
    with DeepSeekHarness(**options) as harness:
        result = harness.run(
            request.prompt, session_id=request.session_id, on_notification=on_notification
        )
    write(
        {
            "type": "result",
            "session_id": str(getattr(result, "session_id", "") or request.session_id),
            "final_response": str(getattr(result, "final_response", "") or ""),
            "finish_reason": str(getattr(result, "finish_reason", "") or ""),
        }
    )


def _main(path: Path) -> int:
    # Keep the protocol pipe separate from SDK diagnostics, including direct
    # writes to stdout/stderr. The duplicate is private to this process.
    with os.fdopen(os.dup(1), "wb") as protocol, open(os.devnull, "wb") as quiet:
        os.dup2(quiet.fileno(), 1)
        os.dup2(quiet.fileno(), 2)
        try:
            _run(SdkRequest.read(path), protocol)
        except Exception:
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(_main(Path(sys.argv[1])))
