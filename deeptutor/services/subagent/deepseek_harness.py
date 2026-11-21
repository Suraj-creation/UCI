"""DeepSeek Harness backend with SDK streaming and headless CLI fallback.

The Python SDK is the only official surface that combines durable sessions
with structured runtime events, so it is preferred whenever installed.  The
published ``dsh --profile headless`` command remains useful for npm-only
installations, but it is deliberately one task per process and cannot resume.
"""

from __future__ import annotations

from contextlib import aclosing
from dataclasses import asdict
import importlib.util
import json
import logging
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from typing import Any
import uuid

from deeptutor.services.subagent._deepseek_sdk_worker import (
    MAX_FRAME_BYTES,
    MAX_OUTPUT_BYTES,
    MAX_REQUEST_BYTES,
    SdkRequest,
)
from deeptutor.services.subagent.base import LocalCliBackend, OnEvent
from deeptutor.services.subagent.config import BackendConfig
from deeptutor.services.subagent.process import (
    not_found_detail,
    probe_version,
    stream_process_lines,
)
from deeptutor.services.subagent.process_tree import StopNotConfirmed
from deeptutor.services.subagent.types import (
    EVENT_ERROR,
    EVENT_LOG,
    EVENT_REASONING,
    EVENT_TEXT,
    EVENT_TOOL,
    EVENT_TOOL_RESULT,
    ConsultResult,
    DetectResult,
    SubagentEvent,
)
from deeptutor.utils.secret_files import write_secret_text

logger = logging.getLogger(__name__)

_HEADLESS_REASONING = "dsh: reasoning:"
_SDK_WORKER = Path(__file__).with_name("_deepseek_sdk_worker.py").resolve()


class DeepSeekHarnessBackend(LocalCliBackend):
    kind = "deepseek_harness"
    display_name = "DeepSeek Harness"
    cli_command = "dsh"

    async def _detect(self) -> DetectResult:
        ok, text = await probe_version([self.cli_command, "--version"])
        sdk = _sdk_available()
        return DetectResult(
            kind=self.kind,
            display_name=self.display_name,
            available=ok or sdk,
            version=text if ok else ("Python SDK" if sdk else ""),
            detail="" if ok or sdk else not_found_detail(text, "dsh CLI / Python SDK not found"),
        )

    def _build_headless_command(
        self, question: str, *, config: BackendConfig, images: list[str] | None = None
    ) -> list[str]:
        prompt = question
        if config.system_prompt.strip():
            prompt = f"{config.system_prompt.strip()}\n\n{question}"
        if images:
            prompt += "\n\nAttached local files:\n" + "\n".join(f"- {path}" for path in images)
        return [self.cli_command, "--profile", "headless", *config.extra_args, prompt]

    async def _consult(
        self,
        question: str,
        *,
        on_event: OnEvent,
        cwd: str | None = None,
        session_id: str | None = None,
        config: BackendConfig | None = None,
        images: list[str] | None = None,
        partner_id: str | None = None,  # noqa: ARG002 — partner-only
    ) -> ConsultResult:
        config = config or BackendConfig()
        if _sdk_available():
            return await self._consult_sdk(
                question,
                on_event=on_event,
                cwd=cwd,
                session_id=session_id,
                config=config,
                images=images,
            )
        return await self._consult_headless(
            question, on_event=on_event, cwd=cwd, config=config, images=images
        )

    async def _consult_headless(
        self,
        question: str,
        *,
        on_event: OnEvent,
        cwd: str | None,
        config: BackendConfig,
        images: list[str] | None,
    ) -> ConsultResult:
        cmd = self._build_headless_command(question, config=config, images=images)
        # The official headless profile creates one fresh agent per invocation.
        result = ConsultResult(session_id=None)
        answer_lines: list[str] = []
        reasoning_lines: list[str] = []
        reasoning_active = False
        returncode = "0"

        async def emit(
            kind: str, text: str, raw: dict[str, Any], meta: dict[str, Any] | None = None
        ) -> None:
            result.event_count += 1
            await on_event(SubagentEvent(kind=kind, text=text, raw=raw, meta=meta or {}))

        try:
            async with aclosing(stream_process_lines(cmd, cwd=cwd)) as lines:
                async for channel, line in lines:
                    if channel == "exit":
                        returncode = line
                        continue
                    if channel == "stdout":
                        answer_lines.append(line)
                        text = "\n".join(answer_lines).strip()
                        if text:
                            await emit(
                                EVENT_TEXT,
                                text,
                                {"stream": "stdout"},
                                {"merge_id": "deepseek:final"},
                            )
                        continue
                    stripped = line.strip()
                    if stripped.lower() == _HEADLESS_REASONING:
                        reasoning_active = True
                        continue
                    if reasoning_active and not stripped.lower().startswith("dsh:"):
                        reasoning_lines.append(line)
                        text = "\n".join(reasoning_lines).strip()
                        if text:
                            await emit(
                                EVENT_REASONING,
                                text,
                                {"stream": "stderr"},
                                {"merge_id": "deepseek:reasoning"},
                            )
                    elif stripped:
                        reasoning_active = False
                        await emit(EVENT_LOG, line, {"stream": "stderr"})
        except (StopNotConfirmed, TimeoutError):
            raise
        except Exception as exc:  # pragma: no cover - defensive process boundary
            logger.warning("deepseek headless consult failed: %s", exc, exc_info=True)
            result.success = False
            result.error = str(exc)
            await emit(EVENT_ERROR, result.error, {})

        result.final_text = "\n".join(answer_lines).strip()
        if returncode != "0" and result.success:
            result.success = False
            result.error = f"dsh headless exited with code {returncode}"
            await emit(EVENT_ERROR, result.error, {"returncode": returncode})
        elif not result.final_text and result.success:
            result.success = False
            result.error = "dsh headless returned no answer"
            await emit(EVENT_ERROR, result.error, {})
        return result

    async def _consult_sdk(
        self,
        question: str,
        *,
        on_event: OnEvent,
        cwd: str | None,
        session_id: str | None,
        config: BackendConfig,
        images: list[str] | None,
    ) -> ConsultResult:
        sid = session_id or f"deeptutor-{uuid.uuid4().hex}"
        result = ConsultResult()
        state: dict[str, dict[str, str]] = {"text": {}, "reasoning": {}}
        emitted_final = False

        prompt = question
        if config.system_prompt.strip() and not session_id:
            prompt = f"{config.system_prompt.strip()}\n\n{question}"
        if images:
            prompt += "\n\nAttached local files:\n" + "\n".join(f"- {path}" for path in images)

        async def publish(event: SubagentEvent) -> None:
            result.event_count += 1
            await on_event(event)

        try:
            request = SdkRequest(
                prompt, sid, str(Path(_dsh_home()).absolute()), config.model, config.effort
            )
            fields = asdict(request)
            if sum(len(value) for value in fields.values()) > MAX_REQUEST_BYTES:
                raise _SdkProtocolError("DeepSeek Harness SDK request is too large.")
            payload = json.dumps(fields, ensure_ascii=True, separators=(",", ":"))
            if len(payload) > MAX_REQUEST_BYTES:
                raise _SdkProtocolError("DeepSeek Harness SDK request is too large.")
            terminal = None
            returncode = None
            frame_bytes = 0
            event_bytes = 0
            # If a worker still holds the file, cleanup must preserve the
            # original stop outcome.
            with TemporaryDirectory(
                prefix="aven-deepseek-", ignore_cleanup_errors=True
            ) as directory:
                request_path = Path(directory) / "request.json"
                write_secret_text(request_path, payload)
                # -P prevents the adapter beside the script from shadowing the
                # independently installed top-level deepseek_harness package.
                cmd = [sys.executable, "-P", "-u", str(_SDK_WORKER), str(request_path)]
                async with aclosing(stream_process_lines(cmd, cwd=cwd)) as lines:
                    async for channel, line in lines:
                        if channel == "stderr":
                            continue
                        if returncode is not None:
                            raise _SdkProtocolError()
                        if channel == "exit":
                            returncode = line
                            continue
                        if channel != "stdout" or terminal is not None:
                            raise _SdkProtocolError()
                        frame_bytes += len(line) + 1
                        if frame_bytes > MAX_OUTPUT_BYTES:
                            raise _SdkProtocolError()
                        frame = _sdk_frame(line)
                        if frame["type"] == "result":
                            terminal = frame
                            continue
                        notification = SimpleNamespace(
                            method="session.event", payload={"event": frame["event"]}
                        )
                        for event in _sdk_notification_events(notification, state):
                            event_bytes += len(event.text.encode("utf-8"))
                            if event_bytes > MAX_OUTPUT_BYTES:
                                raise _SdkProtocolError()
                            emitted_final |= event.kind == EVENT_TEXT
                            await publish(event)
            if returncode != "0" or terminal is None:
                raise _SdkProtocolError()
            result.session_id = terminal["session_id"] or sid
            result.final_text = terminal["final_response"].strip()
            if terminal["finish_reason"] == "error":
                result.error = "DeepSeek Harness ended the turn with an error"
            elif result.final_text and not emitted_final:
                await publish(SubagentEvent(EVENT_TEXT, result.final_text, {}))
            elif not result.final_text:
                result.error = "DeepSeek Harness returned no answer"
        except (StopNotConfirmed, _SdkProtocolError) as exc:
            result.error = str(exc)
        except TimeoutError:
            raise
        except Exception:
            # SDK and process errors can include source text or credentials.
            logger.warning("DeepSeek Harness SDK worker failed.")
            result.error = "DeepSeek Harness SDK worker failed."
        if result.error:
            result.success = False
            await publish(SubagentEvent(EVENT_ERROR, result.error, {}))
        return result


class _SdkProtocolError(RuntimeError):
    def __init__(self, message: str = "DeepSeek Harness SDK worker did not complete.") -> None:
        super().__init__(message)


def _sdk_frame(line: str) -> dict[str, Any]:
    if len(line) + 1 > MAX_FRAME_BYTES or not line.isascii():
        raise _SdkProtocolError()
    try:
        frame = json.loads(line)
    except (ValueError, RecursionError):
        raise _SdkProtocolError() from None
    if not isinstance(frame, dict):
        raise _SdkProtocolError()
    if (
        frame.keys() == {"type", "event"}
        and frame["type"] == "notification"
        and isinstance(frame["event"], dict)
    ):
        return frame
    result_keys = {"session_id", "final_response", "finish_reason"}
    if (
        frame.keys() == {"type", *result_keys}
        and frame["type"] == "result"
        and all(isinstance(frame[key], str) for key in result_keys)
    ):
        return frame
    raise _SdkProtocolError()


def _sdk_available() -> bool:
    try:
        return importlib.util.find_spec("deepseek_harness") is not None
    except (ImportError, ValueError):
        return False


def _dsh_home() -> str:
    configured = os.environ.get("DSH_HOME", "").strip()
    return str(Path(configured).expanduser() if configured else Path.home() / ".dsh")


def _sdk_notification_events(
    notification: Any, state: dict[str, dict[str, str]]
) -> list[SubagentEvent]:
    method = str(getattr(notification, "method", "") or "")
    payload = getattr(notification, "payload", {})
    if method != "session.event" or not isinstance(payload, dict):
        return []
    event = payload.get("event")
    if not isinstance(event, dict):
        return []
    etype = str(event.get("type") or "")
    data = event.get("data") if isinstance(event.get("data"), dict) else {}
    step = str(data.get("step") or "0")

    if etype == "assistant/chunk":
        chunk = data.get("chunk") if isinstance(data.get("chunk"), dict) else {}
        chunk_type = str(chunk.get("type") or "")
        if chunk_type not in {"text-delta", "reasoning-delta"}:
            return []
        channel = "text" if chunk_type == "text-delta" else "reasoning"
        delta = str(chunk.get("text") or "")
        if not delta:
            return []
        state[channel][step] = state[channel].get(step, "") + delta
        kind = EVENT_TEXT if channel == "text" else EVENT_REASONING
        return [
            SubagentEvent(
                kind,
                state[channel][step],
                event,
                {"merge_id": f"deepseek:{channel}:{step}"},
            )
        ]

    if etype == "assistant/message":
        message = data.get("message") if isinstance(data.get("message"), dict) else {}
        text = _content_text(message.get("content"), block_types={"text"})
        if not text or text == state["text"].get(step, ""):
            return []
        state["text"][step] = text
        return [
            SubagentEvent(
                EVENT_TEXT,
                text,
                event,
                {"merge_id": f"deepseek:text:{step}"},
            )
        ]

    if etype == "tool/call":
        name = str(data.get("name") or "tool")
        arguments = str(data.get("arguments") or "").strip()
        text = f"{name}({arguments})" if arguments else name
        return [SubagentEvent(EVENT_TOOL, text, event)]

    if etype == "tool/result":
        message = data.get("message") if isinstance(data.get("message"), dict) else {}
        text = _content_text(message.get("content")) or "(empty result)"
        return [SubagentEvent(EVENT_TOOL_RESULT, text, event)]

    if etype == "turn/end":
        reason = data.get("reason") if isinstance(data.get("reason"), dict) else {}
        kind = str(reason.get("kind") or "")
        if kind == "error":
            detail = str(reason.get("message") or "DeepSeek Harness turn failed")
            return [SubagentEvent(EVENT_ERROR, detail, event)]
    return []


def _content_text(content: Any, *, block_types: set[str] | None = None) -> str:
    allowed = block_types or {"text", "reasoning"}
    if isinstance(content, str):
        return content.strip()
    if not isinstance(content, list):
        return ""
    parts: list[str] = []
    for block in content:
        if not isinstance(block, dict):
            continue
        block_type = str(block.get("type") or "")
        if block_type in allowed and block.get("text"):
            parts.append(str(block["text"]))
        elif block_type == "tool-result":
            nested = _content_text(block.get("content"), block_types=allowed)
            if nested:
                parts.append(nested)
    return "\n".join(parts).strip()


__all__ = ["DeepSeekHarnessBackend"]
