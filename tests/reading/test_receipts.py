"""Draw receipts: the store, the fold, validation on read, and the REST routes.

The session store is the real SQLite one under a throwaway ``DEEPTUTOR_HOME``;
targets ride on ``tool_result`` events shaped the way the tool dispatcher
emits them (``tool_metadata`` inside the trace metadata).
"""

from __future__ import annotations

import asyncio
from pathlib import Path
import subprocess
import sys
import threading
import time
from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from deeptutor.api.routers import reading as reading_router
from deeptutor.core.stream import StreamEvent, StreamEventType
from deeptutor.core.trace import merge_trace_metadata
from deeptutor.reading import receipts
from deeptutor.reading.receipts import (
    ReceiptError,
    ReceiptStore,
    TurnTargets,
    compact,
    fold,
    parse_target,
    session_receipts,
    session_turns,
    unseen_targets,
)
from deeptutor.services.path_service import PathService
from deeptutor.services.session import get_sqlite_session_store

A = "abcdef0123456789@1#2:10-40"
B = "abcdef0123456789@1#3:0-25"
BARE = "abcdef0123456789@1#4"


@pytest.fixture
def home(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("DEEPTUTOR_HOME", str(tmp_path))
    PathService.reset_instance()
    yield tmp_path
    PathService.reset_instance()


@pytest.fixture
def client(home):
    app = FastAPI()
    app.include_router(reading_router.router, prefix="/api/reading")
    with TestClient(app) as test_client:
        yield test_client


def _tool_result_event(tool_metadata: dict[str, Any]) -> dict[str, Any]:
    """The event the dispatcher emits (``runtime/agentic/tool_dispatch.py``)."""
    trace = merge_trace_metadata({"call_id": "c1", "trace_kind": "tool_call"}, {})
    meta = merge_trace_metadata(trace, {"trace_kind": "tool_result"})
    meta = merge_trace_metadata(meta, {"tool_metadata": dict(tool_metadata)})
    event = StreamEvent(
        type=StreamEventType.TOOL_RESULT,
        source="chat",
        stage="responding",
        content="Marked page 2.",
        metadata=merge_trace_metadata({"tool": "reader_goto"}, meta),
    )
    return event.to_dict()


def _goto(target: str, *, anchored: bool = True) -> dict[str, Any]:
    md: dict[str, Any] = {"reader_action": "goto", "verified": anchored, "target_id": target}
    if anchored:
        md["anchor"] = {"id": target}
    return md


async def _session(store) -> str:
    return (await store.create_session(title="receipts"))["id"]


async def _turn(store, session_id: str, *metadata: dict[str, Any], flush: bool = True) -> str:
    """One finished turn whose tool results carry ``metadata``; returns its id."""
    turn = await store.create_turn(session_id, "chat")
    turn_id = str(turn["id"])
    if flush:
        await _flush(store, session_id, turn_id, *metadata)
    return turn_id


async def _flush(store, session_id: str, turn_id: str, *metadata: dict[str, Any]) -> None:
    for md in metadata:
        await store.append_turn_event(turn_id, _tool_result_event(md))
    message_id = await store.add_message(session_id, "assistant", "answer", capability="chat")
    await store.link_turn_message(turn_id, message_id)
    await store.update_turn_status(turn_id, "completed")


def _run(coro):
    return asyncio.run(coro)


# -- the pure parts ------------------------------------------------------------


def test_parse_target_takes_both_forms() -> None:
    anchored = parse_target(A)
    assert anchored is not None and (anchored.locator, anchored.anchored) == (2, True)
    bare = parse_target(BARE)
    assert bare is not None and (bare.locator, bare.anchored) == (4, False)
    assert parse_target("nonsense") is None


def test_fold_is_last_write_wins_with_sticky_visible() -> None:
    turns = [TurnTargets("t1", 100.0, frozenset({A}))]
    rows = [
        {"turn_id": "t1", "target_id": A, "surface": "peek", "state": "drawn", "at": 101.0},
        {"turn_id": "t1", "target_id": A, "surface": "peek", "state": "visible", "at": 102.0},
        {"turn_id": "t1", "target_id": A, "surface": "panel", "state": "visible", "at": 103.0},
        {"turn_id": "t1", "target_id": A, "surface": "panel", "state": "hidden", "at": 104.0},
    ]
    folded = fold(rows, turns)
    assert [(r["surface"], r["state"], r["ever_visible"]) for r in folded] == [
        ("peek", "visible", True),
        ("panel", "hidden", True),
    ]
    assert folded[-1]["updated_at"] == 104.0
    assert unseen_targets(folded, "t1") == []  # seen once: a later minimise does not unsee


def test_fold_drops_targets_no_turn_emitted_and_turns_that_did_not_emit_them() -> None:
    turns = [TurnTargets("t1", 100.0, frozenset({A})), TurnTargets("t2", 200.0, frozenset({B}))]
    rows = [
        {"turn_id": "t1", "target_id": "zz@1#9", "surface": "peek", "state": "drawn", "at": 101},
        {"turn_id": "t1", "target_id": B, "surface": "peek", "state": "drawn", "at": 102},
        {"turn_id": "t9", "target_id": A, "surface": "peek", "state": "drawn", "at": 103},
        {"turn_id": "t2", "target_id": B, "surface": "peek", "state": "failed", "at": 201},
    ]
    assert [(r["turn_id"], r["target_id"]) for r in fold(rows, turns)] == [("t2", B)]


def test_blank_turn_goes_to_the_latest_emitter_started_before_the_write() -> None:
    turns = [
        TurnTargets("t1", 100.0, frozenset({A})),
        TurnTargets("t2", 200.0, frozenset({B})),
        TurnTargets("t3", 300.0, frozenset({A})),
    ]
    rows = [
        {"turn_id": "", "target_id": A, "surface": "panel", "state": "visible", "at": 150.0},
        {"turn_id": "", "target_id": A, "surface": "panel", "state": "hidden", "at": 310.0},
        {"turn_id": "", "target_id": A, "surface": "panel", "state": "drawn", "at": 50.0},
    ]
    folded = {(r["turn_id"], r["state"]) for r in fold(rows, turns)}
    # The same passage marked in t1 and t3: each panel receipt stays with its own
    # turn, so t1's visible does not make t3's hidden look seen.
    assert folded == {("t1", "visible"), ("t3", "hidden"), (None, "drawn")}
    assert unseen_targets(fold(rows, turns), "t3") == [(A, ("hidden",))]


def test_compaction_never_decides_a_turn_and_keeps_what_the_read_needs() -> None:
    rows = [
        {"turn_id": "t1", "target_id": A, "surface": "peek", "state": "visible", "at": 1.0},
        {"turn_id": "t1", "target_id": A, "surface": "peek", "state": "drawn", "at": 2.0},
        {"turn_id": "", "target_id": A, "surface": "panel", "state": "visible", "at": 3.0},
        {"turn_id": "", "target_id": A, "surface": "panel", "state": "hidden", "at": 4.0},
    ]
    out = compact(rows)
    assert len(out) == 3
    peek = next(r for r in out if r["surface"] == "peek")
    assert peek["state"] == "drawn" and peek["ever_visible"] is True and peek["at"] == 2.0
    assert [r["at"] for r in out if r["surface"] == "panel"] == [3.0, 4.0]
    many = [
        {"turn_id": "", "target_id": A, "surface": "panel", "state": "drawn", "at": float(i)}
        for i in range(40)
    ]
    kept = compact(many)
    assert len(kept) == receipts.BLANK_ROWS_PER_KEY and kept[-1]["at"] == 39.0
    # A burst of later changes does not drop the one row that said visible.
    burst = [{**many[0], "state": "visible", "at": -1.0}, *many]
    kept = compact(burst)
    assert len(kept) == receipts.BLANK_ROWS_PER_KEY + 1 and kept[0]["state"] == "visible"
    assert len(compact(kept)) == len(kept)  # stable


# -- the file store --------------------------------------------------------------


def test_store_appends_validates_and_bounds_keys(home, monkeypatch) -> None:
    store = ReceiptStore()
    store.record("s1", target_id=A, surface="peek", state="drawn", turn_id="t1", now=1.0)
    store.record("s1", target_id=A, surface="peek", state="visible", turn_id="t1", now=2.0)
    from deeptutor.reading import ReadingStore

    # Beside the materials, at the reading store's root: not a material directory.
    assert store.path("s1").parent == ReadingStore().root / receipts.RECEIPTS_DIR
    assert ReadingStore().list_materials() == []
    assert len(store.path("s1").read_text().splitlines()) == 2
    for bad in (
        {"target_id": "", "surface": "peek", "state": "drawn"},
        {"target_id": "x" * 301, "surface": "peek", "state": "drawn"},
        {"target_id": A, "surface": "card", "state": "drawn"},
        {"target_id": A, "surface": "peek", "state": "seen"},
    ):
        with pytest.raises(ReceiptError):
            store.record("s1", **bad)
    monkeypatch.setattr(receipts, "MAX_KEYS", 2)
    store.record("s1", target_id=B, surface="peek", state="drawn", turn_id="t1")
    store.record("s1", target_id=B, surface="peek", state="visible", turn_id="t1")  # same key
    with pytest.raises(ReceiptError):
        store.record("s1", target_id=B, surface="panel", state="drawn")


def test_store_file_name_is_sanitised(home) -> None:
    store = ReceiptStore()
    path = store.path("../../etc/passwd")
    assert path.parent == store.root and path.name.startswith("h_") and ".." not in path.name
    assert store.path("unified_123-abc").name == "unified_123-abc.jsonl"


def test_reading_an_untouched_session_creates_no_files(tmp_path: Path) -> None:
    root = tmp_path / "receipts"
    store = ReceiptStore(root)
    assert not store.exists("untouched")
    assert store.rows("untouched") == []
    assert not root.exists()


def test_concurrent_writes_are_all_kept(home) -> None:
    store = ReceiptStore()
    errors: list[BaseException] = []

    def post(i: int) -> None:
        try:
            surface = "peek" if i % 2 else "panel"
            store.record("s1", target_id=f"m{i}@1#1", surface=surface, state="drawn", turn_id="t")
        except BaseException as exc:  # pragma: no cover - surfaced below
            errors.append(exc)

    threads = [threading.Thread(target=post, args=(i,)) for i in range(40)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert errors == []
    assert len(store.rows("s1")) == 40


def test_path_aliases_share_the_receipt_mutex(tmp_path: Path) -> None:
    if sys.platform == "win32":
        alias_root = Path("\\\\?\\" + str(tmp_path.resolve()))
    else:
        child = tmp_path / "child"
        child.mkdir()
        alias_root = child / ".."
    path = ReceiptStore(tmp_path).path("aliased")
    alias = ReceiptStore(alias_root).path("aliased")
    assert str(alias) != str(path)
    with receipts._lock_for(path):
        alias_lock = receipts._lock_for(alias)
        acquired = alias_lock.acquire(blocking=False)
        if acquired:
            alias_lock.release()
    assert not acquired


def test_append_and_compaction_hold_the_same_interprocess_lock(tmp_path: Path, monkeypatch) -> None:
    store = ReceiptStore(tmp_path)
    store.record("shared", target_id=A, surface="peek", state="drawn", turn_id="turn")
    read_rows, write_rows = receipts._read_rows, receipts._write_rows

    def assert_locked(path):
        probe = subprocess.run(
            [
                sys.executable,
                "-c",
                """
import errno
import sys

with open(sys.argv[1], "a+b") as handle:
    handle.seek(0)
    try:
        if sys.platform == "win32":
            import msvcrt
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as error:
        if error.errno in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
            sys.exit(0)
        raise
    sys.exit(1)
""",
                str(path.with_name(path.name + ".lock")),
            ],
            check=False,
            capture_output=True,
            timeout=10,
        )
        assert probe.returncode == 0, probe.stderr.decode(errors="replace")

    def checked_read(path):
        assert_locked(path)
        return read_rows(path)

    def checked_replace(path, rows):
        assert_locked(path)
        write_rows(path, rows)

    monkeypatch.setattr(receipts, "_read_rows", checked_read)
    monkeypatch.setattr(receipts, "_write_rows", checked_replace)
    store.record("shared", target_id=A, surface="peek", state="visible", turn_id="turn")
    store.record("shared", target_id=B, surface="panel", state="drawn", turn_id="turn")
    assert [(row["target_id"], row["state"]) for row in store.rows("shared")] == [
        (A, "visible"),
        (B, "drawn"),
    ]


def test_a_growing_file_is_compacted_on_write(home) -> None:
    store = ReceiptStore()
    for i in range(receipts.COMPACT_MIN_ROWS):
        store.record("s1", target_id=A, surface="peek", state="drawn", turn_id="t1", now=float(i))
    assert len(store.path("s1").read_text().splitlines()) == 1


def test_reading_compacts_the_file_without_dropping_unvalidated_rows(home) -> None:
    store = ReceiptStore()
    for i in range(5):
        store.record("s1", target_id=A, surface="peek", state="drawn", turn_id="t1", now=float(i))
    store.record("s1", target_id="not-yet@1#1", surface="panel", state="hidden", now=9.0)
    assert len(store.path("s1").read_text().splitlines()) == 6
    rows = store.rows("s1")
    assert len(rows) == 2 and len(store.path("s1").read_text().splitlines()) == 2
    assert any(r["target_id"] == "not-yet@1#1" for r in rows)


# -- validation on read, through the real session store ------------------------------


def test_session_turns_reads_targets_from_events_not_the_preview(home) -> None:
    store = get_sqlite_session_store()

    async def scenario():
        sid = await _session(store)
        first = await _turn(store, sid, _goto(A), {"reader_action": "present"})
        second = await _turn(store, sid, _goto(BARE, anchored=False))
        return sid, first, second, await session_turns(store, sid)

    sid, first, second, turns = _run(scenario())
    assert [t.turn_id for t in turns] == [first, second]
    assert turns[0].targets == frozenset({A}) and turns[1].targets == frozenset({BARE})
    assert turns[0].started_at <= turns[1].started_at
    excluded = _run(session_turns(store, sid, limit=1, exclude_turn_id=second))
    assert [t.turn_id for t in excluded] == [first]


def test_comparison_receipts_track_each_verified_side_through_activity(home) -> None:
    store = get_sqlite_session_store()
    sid = _run(_session(store))
    sides = [
        {
            **_goto(A),
            "material_id": "abcdef0123456789",
            "material_revision": 1,
            "locator": 2,
            "quote": "First source",
            "material": {"title": "First", "kind": "pdf"},
        },
        {
            **_goto(B),
            "material_id": "abcdef0123456789",
            "material_revision": 1,
            "locator": 3,
            "quote": "Second source",
            "material": {"title": "Second", "kind": "pdf"},
        },
    ]
    turn_id = _run(
        _turn(store, sid, {"reader_action": "compare", "verified": True, "sides": sides})
    )
    unverified_id = _run(
        _turn(
            store,
            sid,
            {
                "reader_action": "compare",
                "verified": True,
                "sides": [sides[0], {**sides[1], "verified": False}],
            },
        )
    )
    receipt_store = ReceiptStore()
    receipt_store.record(sid, target_id=A, surface="peek", state="visible", turn_id=turn_id)
    receipt_store.record(sid, target_id=B, surface="panel", state="drawn", turn_id=turn_id)
    receipt_store.record(sid, target_id=A, surface="peek", state="visible", turn_id=unverified_id)
    receipt_store.record(sid, target_id=BARE, surface="peek", state="visible", turn_id=turn_id)

    activity = _run(receipts.activity_evidence(store, sid))
    assert [(row["target_id"], row["excerpt"]) for row in activity["events"]] == [
        (A, "First source"),
        (B, "Second source"),
    ]
    assert {
        (row["turn_id"], row["target_id"], row["surface"], row["state"])
        for row in activity["receipts"]
    } == {
        (turn_id, A, "peek", "visible"),
        (turn_id, B, "panel", "drawn"),
    }
    assert _run(session_receipts(store, sid)) == activity["receipts"]


def test_a_receipt_posted_before_its_events_are_stored_appears_once_they_are(home) -> None:
    store = get_sqlite_session_store()
    sid = _run(_session(store))
    turn_id = _run(_turn(store, sid, flush=False))
    rstore = ReceiptStore()
    rstore.record(sid, target_id=A, surface="peek", state="drawn", turn_id=turn_id)
    rstore.record(sid, target_id=A, surface="panel", state="hidden")
    assert _run(session_receipts(store, sid)) == []  # not stored yet: unvalidated, kept
    _run(_flush(store, sid, turn_id, _goto(A)))
    rows = _run(session_receipts(store, sid))
    assert {(r["turn_id"], r["surface"], r["state"]) for r in rows} == {
        (turn_id, "peek", "drawn"),
        (turn_id, "panel", "hidden"),
    }


def test_the_real_tool_metadata_shape_is_recognised(home, tmp_path) -> None:
    pymupdf = pytest.importorskip("pymupdf")
    from deeptutor.capabilities.reading import MATERIAL_KWARG
    from deeptutor.capabilities.reading.tools import CHAT_ATTACHED_KWARG, ReaderGotoTool
    from deeptutor.reading import ReadingStore

    source = tmp_path / "doc.pdf"
    doc = pymupdf.open()
    doc.new_page().insert_textbox(
        pymupdf.Rect(50, 50, 545, 780), "Attention weighs every token.", fontsize=11
    )
    doc.save(source)
    doc.close()
    mid = ReadingStore().ingest(source).material_id
    result = _run(
        ReaderGotoTool().execute(
            **{MATERIAL_KWARG: mid, CHAT_ATTACHED_KWARG: True},
            locator=1,
            quote="Attention weighs every token.",
        )
    )
    target = result.metadata["target_id"]
    store = get_sqlite_session_store()
    sid = _run(_session(store))
    turn_id = _run(_turn(store, sid, result.metadata))
    assert _run(session_turns(store, sid))[0].targets == frozenset({target})
    ReceiptStore().record(sid, target_id=target, surface="peek", state="visible", turn_id=turn_id)
    (row,) = _run(session_receipts(store, sid))
    assert row["ever_visible"] is True and row["turn_id"] == turn_id


# -- the routes -------------------------------------------------------------------


def test_post_then_get_through_the_routes(client) -> None:
    store = get_sqlite_session_store()
    sid = _run(_session(store))
    turn_id = _run(_turn(store, sid, _goto(A), _goto(B)))
    # After the turn has ended, which is when most receipts arrive.
    for body in (
        {
            "session_id": sid,
            "turn_id": turn_id,
            "target_id": A,
            "surface": "peek",
            "state": "drawn",
        },
        {
            "session_id": sid,
            "turn_id": turn_id,
            "target_id": A,
            "surface": "peek",
            "state": "visible",
        },
        {"session_id": sid, "target_id": B, "surface": "panel", "state": "held"},
        {"session_id": sid, "target_id": "never@1#1", "surface": "panel", "state": "failed"},
    ):
        response = client.post("/api/reading/receipts", json=body)
        assert response.status_code == 204, response.text
        assert response.content == b""
    got = client.get("/api/reading/receipts", params={"session_id": sid})
    assert got.status_code == 200
    rows = sorted(got.json(), key=lambda r: r["target_id"])
    assert [
        (r["turn_id"], r["target_id"], r["surface"], r["state"], r["ever_visible"]) for r in rows
    ] == [
        (turn_id, A, "peek", "visible", True),
        (turn_id, B, "panel", "held", False),
    ]
    assert all(r["updated_at"] <= time.time() for r in rows)


def test_routes_refuse_unknown_sessions_and_bad_bodies(client, monkeypatch) -> None:
    store = get_sqlite_session_store()
    sid = _run(_session(store))
    ok = {"session_id": sid, "target_id": A, "surface": "peek", "state": "drawn"}
    missing = client.post("/api/reading/receipts", json={**ok, "session_id": "nope"})
    assert missing.status_code == 404
    assert client.get("/api/reading/receipts", params={"session_id": "nope"}).status_code == 404
    for bad in (
        {**ok, "surface": "card"},
        {**ok, "state": "seen"},
        {**ok, "target_id": "x" * 301},
        {**ok, "target_id": ""},
        {k: v for k, v in ok.items() if k != "state"},
    ):
        assert client.post("/api/reading/receipts", json=bad).status_code == 422, bad
    monkeypatch.setattr(receipts, "MAX_KEYS", 1)
    assert client.post("/api/reading/receipts", json=ok).status_code == 204
    second = client.post("/api/reading/receipts", json={**ok, "target_id": B})
    assert second.status_code == 422


def test_activity_reads_full_stored_events_and_historical_receipts(client, monkeypatch) -> None:
    store = get_sqlite_session_store()
    sid = _run(_session(store))
    action = {
        **_goto(A),
        "material": {
            "title": r"D:\Manuscripts\Author Source.pmd",
            "filename": "Memory.pdf",
            "kind": "pdf",
        },
        "page_label": "12",
        "passage_kind": "definition",
        "section": "Recall",
        "origin": "followthrough",
        "quote": "A" * 250,
    }
    tid = _run(_turn(store, sid, action, {"reader_action": "present", "target_id": B}))
    ReceiptStore().record(sid, turn_id=tid, target_id=A, surface="peek", state="visible")
    for _ in range(receipts.SCAN_TURNS):
        _run(_turn(store, sid))
    _run(_turn(store, sid, {**_goto(BARE, anchored=False), "quote": "unverified"}))
    other = _run(_session(store))
    _run(_turn(store, other, _goto(B)))
    get_messages = store.get_messages

    async def empty_previews(session_id):
        return [{**m, "events": []} for m in await get_messages(session_id)]

    monkeypatch.setattr(store, "get_messages", empty_previews)
    response = client.get("/api/reading/receipts", params={"session_id": sid, "view": "activity"})
    assert response.status_code == 200, response.text
    result = response.json()
    assert [event["target_id"] for event in result["events"]] == [A, BARE]
    first, second = result["events"]
    assert first == {
        "target_id": A,
        "title": "Memory",
        "locator": 2,
        "document_kind": "pdf",
        "excerpt": "A" * 180,
        "page_label": "12",
        "passage_kind": "definition",
        "section": "Recall",
        "follow_through": True,
        "timestamp": first["timestamp"],
    }
    assert second["excerpt"] == ""
    assert [(r["target_id"], r["ever_visible"]) for r in result["receipts"]] == [(A, True)]
    denied = client.get(
        "/api/reading/receipts", params={"session_id": "missing", "view": "activity"}
    )
    assert denied.status_code == 404
