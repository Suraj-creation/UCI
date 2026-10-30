"""E1 lesson-routing evaluation runner (spec/egm/design_draft.md TP7, PR0).

Runs every dataset prompt through the real application path (DeepTutorApp ->
TurnApplicationService -> chat capability) on the configured model, in a fresh
session and in a session primed with a lesson request. It records whether the
stored reply ends with a stretch marker, the time to the first answer content
event, and token counts.

Isolation: the run uses a temporary DEEPTUTOR_HOME. Only ``data/user/settings``
is copied from the active home so the configured model is reachable; nothing is
printed from it, and the temporary home is deleted afterwards. The real session
database is never touched.

Usage (repo root, project .venv):
    # default: 5 prompts (1 lesson, 2 direct, 2 ambiguous), fresh session, 1 rep
    .venv/Scripts/python.exe tests/evals/lesson_routing/run_eval.py --label check \
        --out spec/egm/baselines/e1_check.json
    # full 50-prompt set: only when explicitly requested (--all --contexts fresh,in_lesson)
    # PR3 arm: --lesson-mode opts each new session into lesson mode (a session
    # preference) and turns the reader and generation flags on in the temp home.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from tests.evals.lesson_routing.metrics import (  # noqa: E402
    activation_report,
    has_stretch_marker,
    latency_summary,
    load_dataset,
    validate_dataset,
)

ANSWER_CALL_KINDS = {"llm_final_response", "agent_loop_round"}


def _isolated_home(active_home: Path) -> Path:
    source = active_home / "data" / "user" / "settings"
    if not source.is_dir():
        raise SystemExit(f"No settings directory under the active home ({active_home}); cannot reach the model.")
    home = Path(tempfile.mkdtemp(prefix="deeptutor-e1-"))
    shutil.copytree(source, home / "data" / "user" / "settings")
    return home


def _is_answer_content(event: dict[str, Any]) -> bool:
    # Same rule as _should_capture_assistant_content (_turn_runtime_shared.py:41-48).
    if event.get("type") != "content":
        return False
    metadata = event.get("metadata") or {}
    return not metadata.get("call_id") or metadata.get("call_kind") in ANSWER_CALL_KINDS


async def _run_turn(app: Any, request: dict[str, Any]) -> dict[str, Any]:
    # The per-session coordinator lease outlives DONE (request_preparer.py:733-742),
    # e.g. while the first turn's title is generated, so retry that one error.
    for attempt in range(60):
        started = time.perf_counter()
        try:
            session, turn = await app.start_turn(request)
            break
        except RuntimeError as exc:
            if "active or recovering turn" not in str(exc) or attempt == 59:
                raise
            await asyncio.sleep(1.0)
    first_content = None
    status = None
    # stream_turn holds workspace_context() open across yields. Close it in this
    # task: an abandoned generator is finalised in another Context and its
    # ContextVar reset fails (deeptutor/services/workspace/context.py:101).
    stream = app.stream_turn(turn["id"])
    try:
            async for event in stream:
                if first_content is None and _is_answer_content(event):
                    first_content = time.perf_counter() - started
                if event.get("type") == "done":
                    status = (event.get("metadata") or {}).get("status")
                    break
    finally:
        await stream.aclose()
    # DONE is published before the turn row settles; the next turn in this
    # session is rejected until it does ("Session already has an active ... turn").
    for _ in range(300):
        if not await app.get_active_turn(session["id"]):
            break
        await asyncio.sleep(0.1)
    detail = await app.get_session(session["id"]) or {}
    assistants = [m for m in detail.get("messages", []) if m.get("role") == "assistant"]
    return {
        "session_id": session["id"],
        "status": status,
        "first_content_s": round(first_content, 3) if first_content is not None else None,
        "total_s": round(time.perf_counter() - started, 3),
        "content": assistants[-1].get("content", "") if assistants else "",
    }


async def _lesson_session() -> str:
    from deeptutor.services.session import get_session_store

    store = get_session_store()
    session = await store.ensure_session(None)
    await store.update_session_preferences(session["id"], {"lesson_mode": True})
    return session["id"]


async def _run_item(app: Any, item: dict[str, Any], context: str, rep: int, priming: dict[str, str], extra: dict[str, Any], lesson_mode: bool = False) -> dict[str, Any]:
    row: dict[str, Any] = {k: item[k] for k in ("id", "lang", "expected", "held_out", "source")}
    row.update(context=context, rep=rep)
    try:
        session_id = await _lesson_session() if lesson_mode else None
        if context == "in_lesson":
            primed = await _run_turn(
                app, {"content": priming[item["lang"]], "language": item["lang"], "session_id": session_id, **extra}
            )
            session_id = primed["session_id"]
            row["priming_marker"] = has_stretch_marker(primed["content"])
        result = await _run_turn(
            app, {"content": item["prompt"], "language": item["lang"], "session_id": session_id, **extra}
        )
        row.update(
            status=result["status"],
            first_content_s=result["first_content_s"],
            total_s=result["total_s"],
            chars=len(result["content"]),
            activated=has_stretch_marker(result["content"]),
            content=result["content"],
        )
    except Exception as exc:  # recorded per row, never raised
        row["error"] = f"{type(exc).__name__}: {str(exc)[:300]}"
    return row


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--label", required=True)
    parser.add_argument("--reps", type=int, default=1)
    parser.add_argument("--contexts", default="fresh")
    parser.add_argument("--concurrency", type=int, default=3)
    parser.add_argument("--min-sample", type=int, default=20)
    parser.add_argument("--request-extra", default="{}")
    parser.add_argument("--lesson-mode", action="store_true", help="PR3 arm: lesson-mode sessions, generation on")
    # Default is the smallest useful check (owner preference: 4-5 prompts, lowest cost).
    # The full 50-prompt set runs only with --all, and only when explicitly requested.
    parser.add_argument("--ids", default="L07,D01,D08,M04,M05", help="comma-separated item ids")
    parser.add_argument("--all", action="store_true", help="run the full dataset (costly; ask first)")
    parser.add_argument("--warmup", type=int, default=1)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    data = load_dataset()
    problems = validate_dataset(data)
    if problems:
        raise SystemExit("dataset invalid: " + "; ".join(problems))

    active_home = Path(os.environ.get("DEEPTUTOR_HOME") or Path.cwd()).resolve()
    home = _isolated_home(active_home)
    os.environ["DEEPTUTOR_HOME"] = str(home)
    if args.lesson_mode:
        os.environ["DEEPTUTOR_LESSON_READER"] = "1"
        os.environ["DEEPTUTOR_LESSON_GENERATION"] = "1"
    try:
        from deeptutor.app.facade import DeepTutorApp

        app = DeepTutorApp()
        extra = json.loads(args.request_extra)
        sem = asyncio.Semaphore(args.concurrency)
        wanted = set() if args.all else {i for i in args.ids.split(",") if i}
        items = [item for item in data["items"] if not wanted or item["id"] in wanted]
        jobs = [
            (item, context, rep)
            for rep in range(1, args.reps + 1)
            for context in args.contexts.split(",")
            for item in items
        ]

        # Rows are appended as they finish, so a crash or kill keeps partial results.
        rows_path = Path(args.out).with_suffix(".rows.jsonl")
        rows_path.parent.mkdir(parents=True, exist_ok=True)
        rows_path.write_text("", encoding="utf-8")

        async def guarded(job: tuple[dict[str, Any], str, int]) -> dict[str, Any]:
            async with sem:
                row = await _run_item(app, *job, data["priming_prompt"], extra, args.lesson_mode)
            with rows_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            return row

        # One unmeasured warm-up turn so process cold start does not enter the latency baseline.
        for _ in range(args.warmup):
            await _run_turn(app, {"content": "Reply with the single word: ready.", **extra})
        started = time.time()
        rows = await asyncio.gather(*(guarded(job) for job in jobs))
        try:
            await app.container.close()
        except Exception:
            pass
    finally:
        shutil.rmtree(home, ignore_errors=True)

    report = {
        "label": args.label,
        "request_extra": extra,
        "lesson_mode": args.lesson_mode,
        "reps": args.reps,
        "started_epoch": int(started),
        "errors": sum(1 for r in rows if r.get("error")),
        "activation": activation_report(rows, min_sample=args.min_sample),
        "first_content": {
            group: latency_summary(
                (r.get("first_content_s") for r in rows if r["expected"] == group and not r.get("error")),
                min_sample=200,
            )
            for group in ("lesson", "ordinary", "ambiguous_ordinary")
        },
        "first_content_all": latency_summary(
            (r.get("first_content_s") for r in rows if not r.get("error")), min_sample=200
        ),
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"report": report, "rows": rows}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
