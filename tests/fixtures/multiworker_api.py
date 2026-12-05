"""Launch one native API worker for the disposable four-worker browser fixture."""

from __future__ import annotations

import argparse
import asyncio
from collections.abc import AsyncIterator
import os
from pathlib import Path
import re
import tempfile
from urllib.parse import urlsplit

from deeptutor.core.context import UnifiedContext
from deeptutor.core.stream import StreamEvent, StreamEventType

SCENARIOS = {
    "cross_worker_resume",
    "cross_worker_cancel",
    "cross_worker_reply",
    "owner_loss",
    "reload_replay",
    "foreign_observation",
}
MARKER = re.compile(r"\[\[multiworker:([0-9a-f]{32}):([a-z_]+)\]\]")
FIRST_CONTENT = "The study is in progress."
FINAL_CONTENT = "The study is complete."
ANSWER = "Continue on the same turn"


class FixtureEngine:
    def __init__(self, home: Path, name: str):
        self.home = home
        self.name = name

    async def execute(self, context: UnifiedContext) -> AsyncIterator[StreamEvent]:
        marker = MARKER.search(context.user_message)
        if not marker or marker[2] not in SCENARIOS:
            raise ValueError("Expected a four-worker scenario prompt")
        scenario_id, scenario = marker.groups()

        def event(kind: StreamEventType, content: str = "", **metadata: object) -> StreamEvent:
            return StreamEvent(
                type=kind, source="chat", stage="responding", content=content, metadata=metadata
            )

        yield event(StreamEventType.STAGE_START, "Preparing the study")
        yield event(StreamEventType.CONTENT, FIRST_CONTENT, call_kind="llm_final_response")
        if scenario == "cross_worker_reply":
            question_id = "continue_study"
            call_id = "ask_" + scenario_id
            prompt = "How should the study proceed?"
            question = {
                "id": question_id,
                "prompt": prompt,
                "options": [{"label": ANSWER}],
                "allow_free_text": True,
                "placeholder": "Your answer",
            }
            yield event(
                StreamEventType.TOOL_CALL,
                tool="ask_user",
                tool_call_id=call_id,
                call_kind="tool_planning",
                trace_group="tool_call",
            )
            yield event(
                StreamEventType.TOOL_RESULT,
                tool="ask_user",
                tool_call_id=call_id,
                assistant_content_offset=len(FIRST_CONTENT),
                tool_metadata={"ask_user": {"questions": [question]}},
            )
            yield event(StreamEventType.WAIT_FOR_INPUT, prompt)
            waiter = context.runtime.wait_for_user_reply
            if waiter is None:
                raise RuntimeError("The native turn has no reply waiter")
            reply = await asyncio.wait_for(waiter(), timeout=120)
            if not reply or not (reply.get("answers") or reply.get("text")):
                raise ValueError("Expected a reply to the native turn")
            yield event(
                StreamEventType.PROGRESS,
                ask_user_resolved=True,
                ask_user_tool_call_id=call_id,
                answers=reply.get("answers")
                or [{"questionId": question_id, "text": reply["text"]}],
            )
        elif scenario != "owner_loss" or self.name == "worker-a":
            release = self.home / f"{scenario_id}.release"
            async with asyncio.timeout(120):
                while not release.is_file():
                    await asyncio.sleep(0.05)

        yield event(StreamEventType.CONTENT, "\n\n" + FINAL_CONTENT, call_kind="llm_final_response")
        yield event(StreamEventType.STAGE_END)
        yield event(StreamEventType.DONE)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", required=True, type=int)
    parser.add_argument("--name", required=True, choices=[f"worker-{c}" for c in "abcd"])
    parser.add_argument("--home", required=True, type=Path)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    home = args.home.resolve(strict=True)
    marker = home / ".multiworker-fixture"
    if (
        not args.home.is_absolute()
        or Path(tempfile.gettempdir()).resolve() not in home.parents
        or not marker.is_file()
        or marker.is_symlink()
    ):
        parser.error("--home must be an absolute, marked fixture directory inside the OS temp root")
    os.environ["DEEPTUTOR_HOME"] = str(home)
    # Auxiliary title generation uses the existing offline test model as well.
    os.environ["DEEPTUTOR_TURN_E2E_FIXTURE"] = "1"

    import uvicorn

    from deeptutor.api.main import app
    from deeptutor.app.container import get_application_container

    container = get_application_container()
    if (
        container.settings.backend != "redis"
        or container.settings.backend_workers != 4
        or urlsplit(container.settings.redis_url).hostname not in {"127.0.0.1", "::1", "localhost"}
    ):
        parser.error(
            "Configure four backend workers and a loopback Redis instance for this fixture"
        )
    container.turn_engine.execute = FixtureEngine(home, args.name).execute
    uvicorn.run(app, host="127.0.0.1", port=args.port, access_log=False)


if __name__ == "__main__":
    main()
