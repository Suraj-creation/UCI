"""Guarded submissions fence stale context writes as well as model execution."""

from __future__ import annotations

import asyncio
import threading
from types import SimpleNamespace

import pytest
import pytest_asyncio

from deeptutor.app.service import TurnApplicationService
from deeptutor.core.stream import StreamEvent, StreamEventType
from deeptutor.runtime.coordination import MemoryCoordinator
from deeptutor.services.session.protocol import ActiveTurnConflict
from deeptutor.services.session.sqlite_store import SQLiteSessionStore
from deeptutor.services.session.turn_runtime import TurnRuntimeManager
from deeptutor.services.task_board import CreateCard, TaskBoardStore


class _ContextBuilder:
    def __init__(self, *_args, **_kwargs):
        pass

    async def build(self, **_kwargs):
        return SimpleNamespace(
            conversation_history=[],
            conversation_summary="",
            context_text="",
            token_count=0,
            budget=0,
        )


class _Engine:
    def __init__(self):
        self.inputs = []
        self.contexts = []

    async def execute(self, context):
        self.inputs.append(context.user_message)
        self.contexts.append(context)
        yield StreamEvent(type=StreamEventType.CONTENT, source="chat", content="Current answer.")
        yield StreamEvent(type=StreamEventType.DONE, source="chat")


class _TrackingCoordinator(MemoryCoordinator):
    def __init__(self):
        super().__init__(lease_ttl_seconds=30)
        self.acquired = []

    async def acquire_turn(self, turn_id, session_id, owner_id):
        lease = await super().acquire_turn(turn_id, session_id, owner_id)
        if lease is not None:
            self.acquired.append(lease)
        return lease


@pytest_asyncio.fixture
async def applications(tmp_path, monkeypatch):
    """Use production stores/coordinator/runtime with only provider work stubbed."""
    from deeptutor.multi_user import paths
    from deeptutor.services.path_service import PathService
    from deeptutor.services.session.turns.title_service import SessionTitleService

    monkeypatch.setenv("DEEPTUTOR_HOME", str(tmp_path))
    monkeypatch.setenv("DEEPTUTOR_WORKSPACE_ROOT", str(tmp_path / "workspace"))
    monkeypatch.delenv("DEEPTUTOR_WORKSPACE_ALLOWED_ROOTS", raising=False)
    (tmp_path / "workspace").mkdir()
    monkeypatch.setattr(PathService, "_instance", PathService(workspace_root=tmp_path / "data"))
    monkeypatch.setattr(paths, "ADMIN_WORKSPACE_ROOT", tmp_path / "data")
    monkeypatch.setattr(paths, "SYSTEM_ROOT", tmp_path / "data" / "system")
    monkeypatch.setattr(paths, "USERS_ROOT", tmp_path / "data" / "users")
    monkeypatch.setattr("deeptutor.services.llm.config.get_llm_config", lambda: SimpleNamespace())
    monkeypatch.setattr(
        "deeptutor.services.session.context_builder.ContextBuilder", _ContextBuilder
    )
    monkeypatch.setattr(
        "deeptutor.services.config.runtime_settings.load_system_settings", lambda: {}
    )
    monkeypatch.setattr(
        "deeptutor.services.config.runtime_settings.lesson_flags",
        lambda: {
            "explorations": True,
            "reader": False,
            "generation": False,
            "selection_actions": False,
        },
    )

    async def noop(*_args, **_kwargs):
        pass

    monkeypatch.setattr(SessionTitleService, "_maybe_generate_session_title", noop)
    monkeypatch.setattr(
        "deeptutor.services.memory.get_memory_store", lambda: SimpleNamespace(emit=noop)
    )
    tasks = TaskBoardStore(tmp_path / "tasks.sqlite3")
    monkeypatch.setattr(
        "deeptutor.services.task_board.get_task_board_store", lambda **_kwargs: tasks
    )
    coordinator = _TrackingCoordinator()
    engine = _Engine()
    store_a = SQLiteSessionStore(tmp_path / "turns.sqlite3")
    store_c = SQLiteSessionStore(tmp_path / "turns.sqlite3")
    runtimes = [
        TurnRuntimeManager(store, coordinator=coordinator, owner_id=worker, turn_engine=engine)
        for store, worker in ((store_a, "worker-a"), (store_c, "worker-c"))
    ]
    services = [
        TurnApplicationService(
            SimpleNamespace(get=lambda selected=store: selected),
            SimpleNamespace(get=lambda _store, selected=runtime: selected),
            coordinator,
        )
        for store, runtime in zip((store_a, store_c), runtimes, strict=True)
    ]
    try:
        yield SimpleNamespace(
            a=services[0],
            c=services[1],
            store=store_c,
            coordinator=coordinator,
            runtimes=runtimes,
            engine=engine,
            tasks=tasks,
        )
    finally:
        for runtime in runtimes:
            await runtime.close()
        await coordinator.close()


def _payload(submission_id, *, session_id=None, epoch=1, **overrides):
    return {
        "content": f"Question {submission_id}",
        "client_submission_id": submission_id,
        "explanation_intent": {
            "experience_id": "experience",
            "intent_id": submission_id,
            "epoch": epoch,
        },
        "capability": "chat",
        "session_id": session_id,
        "tools": [],
        "knowledge_bases": [],
        "attachments": [],
        "language": "en",
        "config": {},
        **overrides,
    }


@pytest.fixture
def textbook_turns(applications, monkeypatch):
    from deeptutor.services.config import runtime_settings

    flags = {
        key: True
        for key in (
            "explorations",
            "reader",
            "generation",
            "selection_actions",
            "explainer",
            "quiet",
            "interactive",
            "living_document",
        )
    }
    flags["figures"] = False
    monkeypatch.setattr(runtime_settings, "lesson_flags", lambda: flags)
    return applications


async def _finish_textbook_turn(testbed, request):
    session, turn = await asyncio.wait_for(testbed.a.start_turn(request), timeout=30)
    await _finish(testbed.a, turn, timeout=30)
    return session["id"]


def _textbook_pdf(text, illustration=None):
    fitz = pytest.importorskip("fitz")
    with fitz.open() as document:
        page = document.new_page()
        page.insert_text((40, 40), text)
        if illustration is not None:
            page.insert_image(fitz.Rect(40, 65, 200, 225), stream=illustration)
        return document.tobytes()


async def _attach_textbook(session_id, attachment_id, text):
    from deeptutor.reading.store import content_hash
    from deeptutor.services.storage import get_attachment_store

    data = _textbook_pdf(text)
    await get_attachment_store().put(
        session_id=session_id,
        attachment_id=attachment_id,
        filename=f"{attachment_id}.pdf",
        data=data,
    )
    return content_hash(data)


def _set_pdf_upload_order(session_id, *attachment_ids):
    from os import utime

    from deeptutor.services.storage import get_attachment_store

    store = get_attachment_store()
    for i, attachment_id in enumerate(attachment_ids):
        path = store.resolve_path(
            session_id=session_id, attachment_id=attachment_id, filename=f"{attachment_id}.pdf"
        )
        assert path is not None
        utime(path, (1_600_000_000 + i, 1_600_000_000 + i))


@pytest.mark.asyncio
async def test_chat_document_handles_survive_aliases_omission_and_return(
    textbook_turns, monkeypatch
):
    from fastapi import FastAPI
    from httpx import ASGITransport, AsyncClient

    from deeptutor.api.routers import sessions as sessions_router
    from deeptutor.services.storage import get_attachment_store

    store = textbook_turns.store
    root = await store.ensure_session(None)
    session_id = root["id"]
    a = await _attach_textbook(session_id, "alpha", "A set is a collection of objects.")
    b = await _attach_textbook(session_id, "beta", "A relation is a set of ordered pairs.")
    storage = get_attachment_store()
    alpha = storage.resolve_path(session_id=session_id, attachment_id="alpha", filename="alpha.pdf")
    await storage.put(
        session_id=session_id, attachment_id="alias", filename="alias.pdf", data=alpha.read_bytes()
    )
    _set_pdf_upload_order(session_id, "alpha", "beta", "alias")
    await store.add_message(
        session_id=session_id,
        role="user",
        content="I added these books.",
        attachments=[
            {"id": "alpha", "filename": "alpha.pdf", "extracted_text": "Old generic alpha text"},
            {"id": "beta", "filename": "beta.pdf", "extracted_text": "Old generic beta text"},
            {"id": "alias", "filename": "alias.pdf", "extracted_text": "Old generic alias text"},
        ],
    )
    await _finish_textbook_turn(
        textbook_turns, {"content": "Compare the definitions.", "session_id": session_id}
    )
    expected = [
        {"handle": "d1", "material_id": a, "revision": 1},
        {"handle": "d2", "material_id": b, "revision": 1},
    ]
    context = textbook_turns.engine.contexts[-1]
    assert context.metadata["reading_sources"] == {"default": "d1", "sources": expected}
    assert not context.metadata["source_index"]
    row = await store.get_last_message(session_id, role="user")
    assert (
        row["metadata"]["request_snapshot"]["readingSources"] == context.metadata["reading_sources"]
    )

    registry = (await store.get_session(session_id))["preferences"]["document_sources"]
    assert registry["sources"][0]["attachment_ids"] == ["alpha", "alias"]
    assert registry["sources"][1]["attachment_ids"] == ["beta"]
    app = FastAPI()
    app.include_router(sessions_router.router, prefix="/api/sessions")
    monkeypatch.setattr(sessions_router, "get_session_store", lambda: store)
    endpoint = f"/api/sessions/{session_id}/document-sources"
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        listed = await client.get(endpoint)
        assert [row["handle"] for row in listed.json()["sources"]] == ["d1", "d2"]

        assert (await client.patch(f"{endpoint}/d2", json={"pinned": True})).status_code == 200
        await _finish_textbook_turn(
            textbook_turns, {"content": "Use the pinned book.", "session_id": session_id}
        )
        assert textbook_turns.engine.contexts[-1].metadata["reading_sources"]["default"] == "d2"

        response = await client.patch(f"{endpoint}/d1", json={"included": False})
        assert response.status_code == 200
        assert not response.json()["sources"][0]["included"]
        await _finish_textbook_turn(
            textbook_turns, {"content": "Continue from the other book.", "session_id": session_id}
        )
        context = textbook_turns.engine.contexts[-1]
        assert context.metadata["reading_sources"]["sources"] == expected[1:]
        assert [row["handle"] for row in context.metadata["reading_sources"]["excluded"]] == ["d1"]
        assert context.metadata["reading_sources"]["excluded"][0]["title"] == "alpha"
        assert context.runtime.workspace_documents.attachment_ids == {"alpha", "alias", "beta"}
        assert {
            material_id for _, material_id in context.runtime.workspace_documents.fingerprints
        } == {a, b}
        assert not context.metadata["source_index"]

        assert (await client.patch(f"{endpoint}/d1", json={"included": True})).status_code == 200
        await _finish_textbook_turn(
            textbook_turns, {"content": "Use both books again.", "session_id": session_id}
        )
        assert textbook_turns.engine.contexts[-1].metadata["reading_sources"] == {
            "default": "d2",
            "sources": expected,
        }


@pytest.mark.asyncio
async def test_excluded_pdf_illustration_stays_out_of_current_and_prior_model_images(
    textbook_turns,
    monkeypatch,
):
    from base64 import b64encode
    from random import Random

    from deeptutor.services import config
    from deeptutor.services.config.runtime_settings import ChatAttachmentLimits
    from deeptutor.services.session import attachment_parsing
    from deeptutor.services.storage import get_attachment_store

    monkeypatch.setattr(
        attachment_parsing,
        "get_chat_attachment_limits",
        lambda: ChatAttachmentLimits(8_000_000, 16_000_000, 10_000, 20_000),
    )
    monkeypatch.setattr(
        attachment_parsing,
        "get_parse_service",
        lambda: SimpleNamespace(
            parse=lambda *_args, **_kwargs: SimpleNamespace(
                markdown="The chapter includes an illustration."
            ),
        ),
    )
    fitz = pytest.importorskip("fitz")
    pixels = fitz.Pixmap(fitz.csRGB, 160, 160, Random(17).randbytes(160 * 160 * 3), False)
    image = pixels.tobytes("png")
    pdf = _textbook_pdf("This chapter illustrates the definition with an example.", image)
    store = textbook_turns.store
    session_id = (await store.ensure_session(None))["id"]
    await get_attachment_store().put(
        session_id=session_id,
        attachment_id="book",
        filename="book.pdf",
        data=pdf,
        mime_type="application/pdf",
    )
    await _finish_textbook_turn(
        textbook_turns,
        {"content": "Use this chapter.", "session_id": session_id},
    )
    await store.update_session_preferences(
        session_id, {"document_source_inclusions": {"d1": False}}
    )
    monkeypatch.setattr(config, "get_prior_image_reinject_limit", lambda: 1)

    # The separately attached image uses the same picture and resembles a
    # derived ID. Only the extractor's embedded record belongs to the book.
    await _finish_textbook_turn(
        textbook_turns,
        {
            "content": "Look at the screenshot while keeping the chapter excluded.",
            "session_id": session_id,
            "attachments": [
                {
                    "id": "book",
                    "filename": "book.pdf",
                    "type": "file",
                    "mime_type": "application/pdf",
                    "base64": b64encode(pdf).decode("ascii"),
                },
                {
                    "id": "book-e02",
                    "filename": "screenshot.png",
                    "type": "image",
                    "mime_type": "image/png",
                    "base64": b64encode(image).decode("ascii"),
                },
            ],
        },
    )
    current = textbook_turns.engine.contexts[-1]
    saved = (await store.get_last_message(session_id, role="user"))["attachments"]
    illustration = next(row for row in saved if row.get("embedded"))
    assert illustration["id"].startswith("book-e") and illustration["url"]
    assert {row["id"] for row in saved} == {"book", "book-e02", illustration["id"]}
    assert [row["handle"] for row in current.metadata["reading_sources"]["excluded"]] == ["d1"]

    await _finish_textbook_turn(
        textbook_turns,
        {"content": "Return to the screenshot.", "session_id": session_id},
    )
    later = textbook_turns.engine.contexts[-1]
    assert [{image.id for image in context.attachments} for context in (current, later)] == [
        {"book-e02"},
        {"book-e02"},
    ]
    for context in (current, later):
        assert context.runtime.workspace_documents.attachment_ids == {"book", illustration["id"]}


@pytest.mark.asyncio
async def test_chat_document_binding_ingests_at_most_two_cold_pdfs(textbook_turns, monkeypatch):
    from threading import get_ident

    from deeptutor.reading import ReadingStore, attachments, structure

    root = await textbook_turns.store.ensure_session(None)
    first = await _attach_textbook(root["id"], "first", "First definition in an unselected book.")
    second = await _attach_textbook(root["id"], "second", "Second definition in a separate book.")
    third = await _attach_textbook(root["id"], "third", "Third definition in the latest book.")
    _set_pdf_upload_order(root["id"], "first", "second", "third")
    calls = []
    structure_threads: dict[str, set[int]] = {}
    event_loop_thread = get_ident()
    ingest_path = attachments._ingest_path
    structure_units = structure._units

    def observe(path, filename):
        calls.append(filename)
        return ingest_path(path, filename)

    def observe_structure(store, material_id):
        structure_threads.setdefault(material_id, set()).add(get_ident())
        return structure_units(store, material_id)

    monkeypatch.setattr(attachments, "_ingest_path", observe)
    monkeypatch.setattr(structure, "_units", observe_structure)
    await _finish_textbook_turn(
        textbook_turns, {"content": "Explain the latest book.", "session_id": root["id"]}
    )
    context = textbook_turns.engine.contexts[-1]
    assert context.metadata["reading_sources"] == {
        "default": "d3",
        "inactive": [{"handle": "d1", "title": "first.pdf"}],
        "sources": [
            {"handle": "d2", "material_id": second, "revision": 1},
            {"handle": "d3", "material_id": third, "revision": 1},
        ],
    }
    assert calls == ["third.pdf", "second.pdf"]
    assert structure_threads.keys() == {second, third}
    assert all(event_loop_thread not in threads for threads in structure_threads.values())
    assert not ReadingStore().exists(first)
    await _finish_textbook_turn(
        textbook_turns, {"content": "Use the books now.", "session_id": root["id"]}
    )
    assert textbook_turns.engine.contexts[-1].metadata["reading_sources"]["sources"] == [
        {"handle": "d1", "material_id": first, "revision": 1},
        {"handle": "d2", "material_id": second, "revision": 1},
        {"handle": "d3", "material_id": third, "revision": 1},
    ]
    assert calls == ["third.pdf", "second.pdf", "first.pdf"]


@pytest.mark.asyncio
async def test_chat_document_binding_does_not_substitute_an_older_pdf_for_a_scan(textbook_turns):
    from deeptutor.reading import ReadingStore
    from deeptutor.services.storage import get_attachment_store

    root = await textbook_turns.store.ensure_session(None)
    older = await _attach_textbook(root["id"], "older", "The older readable textbook definition.")
    fitz = pytest.importorskip("fitz")
    with fitz.open() as document:
        document.new_page().draw_rect(fitz.Rect(40, 40, 70, 70), fill=(0, 0, 0))
        await get_attachment_store().put(
            session_id=root["id"],
            attachment_id="scan",
            filename="scan.pdf",
            data=document.tobytes(),
        )
    _set_pdf_upload_order(root["id"], "older", "scan")
    await _finish_textbook_turn(
        textbook_turns, {"content": "Teach me the newest file.", "session_id": root["id"]}
    )
    assert textbook_turns.engine.contexts[-1].metadata["reading_sources"] == {
        "default": None,
        "sources": [],
        "inactive": [{"handle": "d1", "title": "older.pdf"}],
    }
    assert not ReadingStore().exists(older)


@pytest.mark.asyncio
@pytest.mark.parametrize("stale_book", ["first", "second"])
async def test_chat_document_regenerate_drops_stale_source_without_substitution(
    textbook_turns, monkeypatch, stale_book
):
    from dataclasses import replace

    from deeptutor.reading import ReadingStore

    root = await textbook_turns.store.ensure_session(None)
    a = await _attach_textbook(root["id"], "first", "The first textbook definition.")
    b = await _attach_textbook(root["id"], "second", "The second textbook definition.")
    _set_pdf_upload_order(root["id"], "first", "second")
    await _finish_textbook_turn(
        textbook_turns, {"content": "Compare these books.", "session_id": root["id"]}
    )
    await _attach_textbook(root["id"], "third", "This source was added after the question.")
    manifest = ReadingStore.manifest

    def current_manifest(self, material_id):
        value = manifest(self, material_id)
        stale_id = a if stale_book == "first" else b
        return replace(value, revision=2) if material_id == stale_id else value

    monkeypatch.setattr(ReadingStore, "manifest", current_manifest)
    _, turn = await textbook_turns.runtimes[0].regenerate_last_turn(root["id"])
    await _finish(textbook_turns.a, turn, timeout=30)
    roster = textbook_turns.engine.contexts[-1].metadata["reading_sources"]
    if stale_book == "first":
        assert roster == {
            "default": "d2",
            "sources": [{"handle": "d2", "material_id": b, "revision": 1}],
        }
    else:
        assert roster == {
            "default": None,
            "sources": [{"handle": "d1", "material_id": a, "revision": 1}],
        }


@pytest.mark.asyncio
async def test_chat_followup_keeps_the_library_textbook_on_its_branch(textbook_turns, tmp_path):
    from deeptutor.reading import ReadingStore

    root = await textbook_turns.store.ensure_session(None)
    first_pdf = tmp_path / "sets.pdf"
    first_pdf.write_bytes(_textbook_pdf("A set is a well-defined collection of objects."))
    selected = ReadingStore().ingest(first_pdf)
    await _finish_textbook_turn(
        textbook_turns,
        {
            "content": "Teach me the textbook definition.",
            "session_id": root["id"],
            "reading_material_id": selected.material_id,
            "reading_material_revision": selected.revision,
            "reading_viewport": {"locator": 1},
        },
    )
    reply = await textbook_turns.store.get_last_message(root["id"])
    other_pdf = tmp_path / "relations.pdf"
    other_pdf.write_bytes(_textbook_pdf("A relation is a subset of a Cartesian product."))
    other = ReadingStore().ingest(other_pdf)
    await _finish_textbook_turn(
        textbook_turns,
        {
            "content": "What is a relation?",
            "session_id": root["id"],
            "reading_material_id": other.material_id,
        },
    )

    for parent in ({"parent_message_id": reply["id"]}, {}):
        await _finish_textbook_turn(
            textbook_turns,
            {"content": "Why does it need to be well-defined?", "session_id": root["id"], **parent},
        )
        context = textbook_turns.engine.contexts[-1]
        assert context.metadata["reading_material_id"] == selected.material_id
        assert context.metadata["reading_material_revision"] == 1
        assert context.metadata["reading_viewport"] == {}


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", [None, "quiet", "interactive"])
async def test_lesson_start_records_the_attachment_revision(textbook_turns, mode):
    store = textbook_turns.store
    session = await store.ensure_session(None)
    material_id = await _attach_textbook(session["id"], "first", "The first textbook definition.")
    request = {
        "content": "Teach me this chapter.",
        "session_id": session["id"],
        "lesson_start": True,
    }
    if mode:
        request.update(_payload("start-lesson", lesson_start=True, learning_mode=mode))
        request["session_id"] = session["id"]
    await _finish_textbook_turn(textbook_turns, request)

    context = textbook_turns.engine.contexts[-1]
    assert context.metadata["lesson"]["start"] is True
    assert context.metadata["lesson"]["learning_mode"] == mode
    rows = await store.get_messages(session["id"])
    snapshot = rows[0]["metadata"]["request_snapshot"]
    assert snapshot["readingMaterialId"] == material_id
    assert snapshot.get("readingMaterialRevision") == 1
    assert rows[-1]["metadata"]["lesson"]["stretch"] is True


@pytest.mark.asyncio
async def test_continue_uses_the_named_stretch_source_after_a_new_upload(textbook_turns):
    store = textbook_turns.store
    session = await store.ensure_session(None)
    session_id = session["id"]
    original = await _attach_textbook(session_id, "first", "The original textbook definition.")
    await _finish_textbook_turn(
        textbook_turns,
        {"content": "Teach me this chapter.", "session_id": session_id, "lesson_start": True},
    )
    stretch = await store.get_last_message(session_id)
    newer = await _attach_textbook(session_id, "second", "The other textbook definition.")
    await _finish_textbook_turn(
        textbook_turns,
        {
            "content": "Continue the lesson",
            "session_id": session_id,
            "parent_message_id": stretch["id"],
            "lesson_continue": {"stretch_message_id": stretch["id"]},
        },
    )

    context = textbook_turns.engine.contexts[-1]
    assert context.metadata["lesson"]["continue"] is True
    assert context.metadata["reading_material_id"] == original
    assert context.metadata["reading_material_id"] != newer


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("mode", "revoked"), [("quiet", False), ("interactive", False), ("interactive", True)]
)
async def test_audio_followup_uses_its_saved_reply_source_while_allowed(
    textbook_turns, monkeypatch, mode, revoked
):
    from deeptutor.multi_user import learning_access
    from deeptutor.reading.attachments import ingest_chat_attachment

    store = textbook_turns.store
    root = await store.ensure_session(None)
    await store.compare_and_swap_learning_experience(
        root["id"],
        0,
        {
            "v": 1,
            "mode": mode,
            "experience_id": "experience",
            "batch": None,
            "return_unit": None,
            "units": [],
        },
    )
    textbook = await _attach_textbook(
        root["id"], "first", "A definition from the original textbook."
    )
    await _finish_textbook_turn(
        textbook_turns,
        {"content": "Teach me this chapter.", "session_id": root["id"], "lesson_start": True},
    )
    source = await store.get_last_message(root["id"])
    newer = await _attach_textbook(
        root["id"], "second", "A different definition from the new textbook."
    )
    await ingest_chat_attachment(root["id"], "second")
    await _finish_textbook_turn(
        textbook_turns,
        {
            "content": "Teach from the latest upload.",
            "session_id": root["id"],
            "reading_material_id": newer,
        },
    )
    if revoked:
        monkeypatch.setattr(
            learning_access,
            "current_learning_policy",
            lambda: {"allowed_capabilities": ["chat"], "reading": {"material_ids": [newer]}},
        )

    child_id = await _finish_textbook_turn(
        textbook_turns,
        _payload(
            "audio-followup",
            epoch=2,
            content="Why does the definition work?",
            learning_mode=mode,
            selection_tutor_context={
                "parent_session_id": root["id"],
                "source_message_id": source["id"],
                "selected_text": source["content"],
            },
        ),
    )

    context = textbook_turns.engine.contexts[-1]
    assert child_id != root["id"]
    assert context.metadata["lesson"]["learning_mode"] == mode
    assert context.metadata["reading_material_id"] == ("" if revoked else textbook)
    assert context.metadata["reading_material_revision"] == (None if revoked else 1)
    assert context.allowed_builtin_tools == []


@pytest.mark.asyncio
async def test_regenerate_restores_the_open_page_for_the_same_material(textbook_turns):
    store = textbook_turns.store
    root = await store.ensure_session(None)
    material = await _attach_textbook(root["id"], "first", "The opening textbook definition.")
    await _finish_textbook_turn(
        textbook_turns, {"content": "What does the book cover?", "session_id": root["id"]}
    )
    await _finish_textbook_turn(
        textbook_turns,
        {
            "content": "Why is this definition useful?",
            "session_id": root["id"],
            "reading_material_id": material,
            "reading_material_revision": 1,
            "reading_viewport": {"locator": 1},
        },
    )

    _, turn = await textbook_turns.runtimes[0].regenerate_last_turn(root["id"])
    await _finish(textbook_turns.a, turn)
    context = textbook_turns.engine.contexts[-1]
    assert context.metadata["reading_material_id"] == material
    assert context.metadata["reading_viewport"] == {"locator": 1}


@pytest.mark.asyncio
async def test_regenerate_with_the_wrong_reading_revision_preserves_the_answer(textbook_turns):
    store = textbook_turns.store
    root = await store.ensure_session(None)
    await _attach_textbook(root["id"], "first", "The opening textbook definition.")
    await _finish_textbook_turn(
        textbook_turns, {"content": "What does the book cover?", "session_id": root["id"]}
    )
    previous = await store.get_last_message(root["id"])

    with pytest.raises(RuntimeError, match="reading material changed"):
        await textbook_turns.runtimes[0].regenerate_last_turn(
            root["id"], {"reading_material_revision": 2}
        )

    assert (await store.get_last_message(root["id"]))["id"] == previous["id"]


@pytest.mark.asyncio
async def test_quick_selection_action_does_not_mount_reading_tools(textbook_turns):
    from deeptutor.capabilities.reading.capability import ReadingCapability

    store = textbook_turns.store
    root = await store.ensure_session(None)
    material = await _attach_textbook(root["id"], "first", "The opening textbook definition.")
    await _finish_textbook_turn(
        textbook_turns,
        {"content": "Teach me this chapter.", "session_id": root["id"], "lesson_start": True},
    )
    source = await store.get_last_message(root["id"])
    await _finish_textbook_turn(
        textbook_turns,
        {
            "content": "Give an analogy.",
            "reading_material_id": material,
            "selection_tutor_context": {
                "parent_session_id": root["id"],
                "source_message_id": source["id"],
                "selected_text": source["content"],
                "action": "analogy",
            },
        },
    )

    assert not ReadingCapability().is_active(textbook_turns.engine.contexts[-1])


async def _finish(app, turn, *, timeout=5):
    async def collect():
        return [event async for event in app.subscribe_turn(turn["id"])]

    events = await asyncio.wait_for(collect(), timeout=timeout)
    assert any(event["type"] == "done" for event in events)


@pytest.mark.asyncio
async def test_retired_preflight_cannot_overwrite_current_anchor_preferences_or_tasks(
    applications, monkeypatch
):
    """S-ADMIT: A resumes with a stale patch only after C has finished."""
    env = applications
    parent = await env.store.create_session()
    source_id = await env.store.add_message(
        parent["id"], "assistant", "An obsolete passage. A current passage.", capability="chat"
    )
    old_task = env.tasks.create(CreateCard(title="Obsolete task")).cards[-1].id
    current_task = next(
        card.id
        for card in env.tasks.create(CreateCard(title="Current task")).cards
        if card.title == "Current task"
    )
    paused, release = asyncio.Event(), asyncio.Event()
    acquire = env.coordinator.acquire_turn

    async def pause_old_preflight(turn_id, session_id, owner_id):
        if owner_id == "worker-a":
            paused.set()
            await release.wait()
        return await acquire(turn_id, session_id, owner_id)

    monkeypatch.setattr(env.coordinator, "acquire_turn", pause_old_preflight)
    old = asyncio.create_task(
        env.a.start_turn(
            _payload(
                "A",
                language="en",
                config={"linked_task_ids": [old_task]},
                selection_tutor_context={
                    "parent_session_id": parent["id"],
                    "source_message_id": source_id,
                    "selected_text": "An obsolete passage.",
                },
            )
        )
    )
    try:
        await asyncio.wait_for(paused.wait(), timeout=5)
        assert env.tasks.read().session_links == [], "preflight must not link obsolete tasks"
        retired = await env.c.settle_submission("A", "retire-A")
        assert retired["disposition"] == "fenced_unadmitted"
        sid = retired["session_id"]
        _, current = await env.c.start_turn(
            _payload(
                "C",
                session_id=sid,
                epoch=3,
                language="de",
                history_references=[parent["id"]],
                config={"linked_task_ids": [current_task]},
                selection_tutor_context={
                    "parent_session_id": parent["id"],
                    "source_message_id": source_id,
                    "selected_text": "A current passage.",
                },
            )
        )

        async def collect_current():
            return [event async for event in env.c.subscribe_turn(current["id"])]

        events = await asyncio.wait_for(collect_current(), timeout=5)
        assert any(
            event["type"] == "session" and event["metadata"].get("client_submission_id") == "C"
            for event in events
        )
        before = (await env.store.get_session(sid))["preferences"]
        assert before["language"] == "de"
        assert before["history_references"] == [parent["id"]]
        assert before["exploration_anchor"]["quote"] == "A current passage."
        assert before["workspace_dependencies"]["history_references"] == [parent["id"]]
        links = [link for link in env.tasks.read().session_links if link.session_id == sid]
        assert len(links) == 1 and links[0].task_ids == [current_task]
        assert (await env.store.get_turn(current["id"]))["status"] == "completed"
        release.set()
        with pytest.raises(RuntimeError):
            await old
        assert (await env.store.get_session(sid))["preferences"] == before
        links = [link for link in env.tasks.read().session_links if link.session_id == sid]
        assert len(links) == 1 and links[0].task_ids == [current_task]
        assert len(env.engine.inputs) == 1
        assert all(
            [
                await env.coordinator.get_lease(lease.turn_id) is None
                for lease in env.coordinator.acquired
            ]
        )
    finally:
        release.set()
        await asyncio.gather(old, return_exceptions=True)


@pytest.mark.asyncio
async def test_rowless_old_lease_is_fenced_but_new_input_gets_named_busy_until_released(
    applications, monkeypatch
):
    env = applications
    paused, release = asyncio.Event(), asyncio.Event()
    acquire = env.coordinator.acquire_turn

    async def pause_with_lease(turn_id, session_id, owner_id):
        lease = await acquire(turn_id, session_id, owner_id)
        if owner_id == "worker-a" and lease is not None:
            paused.set()
            await release.wait()
        return lease

    monkeypatch.setattr(env.coordinator, "acquire_turn", pause_with_lease)
    old = asyncio.create_task(env.a.start_turn(_payload("A")))
    try:
        await asyncio.wait_for(paused.wait(), timeout=5)
        retired = await env.c.settle_submission("A", "retire-A")
        assert retired["disposition"] == "fenced_unadmitted"
        assert retired.get("turn_id") is None
        assert await env.coordinator.get_lease(env.coordinator.acquired[0].turn_id) is not None
        latest = _payload("C", session_id=retired["session_id"], epoch=3)
        with pytest.raises(ActiveTurnConflict):
            await env.c.start_turn(latest)
        release.set()
        with pytest.raises(RuntimeError):
            await old
        _, current = await env.c.start_turn(latest)
        await _finish(env.c, current)
        assert len(env.engine.inputs) == 1
        assert all(
            [
                await env.coordinator.get_lease(lease.turn_id) is None
                for lease in env.coordinator.acquired
            ]
        )
    finally:
        release.set()
        await asyncio.gather(old, return_exceptions=True)


@pytest.mark.asyncio
async def test_unknown_start_is_fenced_and_current_input_materializes_same_session(applications):
    env = applications
    retired = await env.c.settle_submission("never-arrived", "retire-unknown")
    assert retired["disposition"] == "fenced_unadmitted"
    assert await env.c.settle_submission("never-arrived", "retire-unknown") == retired
    with pytest.raises(RuntimeError):
        await env.a.start_turn(_payload("never-arrived"))
    session, turn = await env.c.start_turn(_payload("C", session_id=retired["session_id"]))
    await _finish(env.c, turn)
    assert session["id"] == retired["session_id"]
    assert len(await env.store.list_sessions()) == 1
    assert len(env.engine.inputs) == 1


@pytest.mark.asyncio
async def test_natural_completion_settles_even_when_cancel_is_rejected(applications):
    env = applications
    session, turn = await env.a.start_turn(_payload("completed"))
    await _finish(env.a, turn)
    assert await env.a.cancel_turn(turn["id"]) is False
    retired = await env.c.settle_submission("completed", "retire-completed", session["id"])
    assert retired == {"disposition": "settled", "session_id": session["id"], "turn_id": turn["id"]}


@pytest.mark.asyncio
async def test_terminal_row_with_live_lease_is_waiting_until_teardown(applications):
    env = applications
    sid = await env.store.reserve_submission("title-tail", "digest")
    lease = await env.coordinator.acquire_turn("title-tail-turn", sid, "worker-a")
    turn = await env.store.begin_turn(
        sid,
        turn_id=lease.turn_id,
        owner_id=lease.owner_id,
        fencing_token=lease.fencing_token,
        submission_id="title-tail",
    )
    await env.store.transition_turn(
        turn["id"], "completed", expected_status="running", fencing_token=lease.fencing_token
    )
    receipt = await env.c.settle_submission("title-tail", "retire-tail", sid)
    assert receipt["disposition"] == "waiting"
    await env.coordinator.release_turn(lease)
    receipt = await env.c.settle_submission("title-tail", "retire-tail", sid)
    assert receipt["disposition"] == "settled"


@pytest.mark.asyncio
@pytest.mark.parametrize("retired", [False, True])
async def test_real_done_title_tail_holds_lease_until_cross_worker_narration_handoff(
    applications,
    monkeypatch,
    retired,
):
    """DONE is durable before title teardown; only fresh fenced admission may follow."""
    import hashlib

    from deeptutor.capabilities.lesson.units import unit_hash
    from deeptutor.services.config import provider_runtime, runtime_settings
    from deeptutor.services.llm.factory import CompletionReceipt
    from deeptutor.services.session.turns import narration
    from deeptutor.services.session.turns.title_service import SessionTitleService

    env = applications
    flags = dict.fromkeys(
        ("explorations", "reader", "generation", "selection_actions", "explainer", "quiet"),
        True,
    )
    monkeypatch.setattr(runtime_settings, "lesson_flags", lambda: flags)
    monkeypatch.setattr(
        provider_runtime,
        "resolve_tts_runtime_config",
        lambda: SimpleNamespace(max_input_chars=3000),
    )
    monkeypatch.setattr(
        narration,
        "resolve_narration_model",
        lambda *_: ({"profile_id": "fake", "model_id": "fake"}, None),
    )
    title_entered, release_title = asyncio.Event(), asyncio.Event()
    calls = []

    async def title_tail(*_args, **_kwargs):
        title_entered.set()
        await release_title.wait()

    async def complete(**kwargs):
        calls.append(kwargs)
        return CompletionReceipt(
            content="The current answer is explained completely.", finish_reason="stop", usage={}
        )

    monkeypatch.setattr(SessionTitleService, "_maybe_generate_session_title", title_tail)
    for runtime in env.runtimes:
        runtime.narration_completion = complete
    try:
        session, root = await env.a.start_turn(
            _payload("title-root", lesson_start=True, learning_mode="quiet")
        )
        await asyncio.wait_for(title_entered.wait(), 5)
        root_task = env.runtimes[0]._executions[root["id"]].task
        events = env.c.subscribe_turn(root["id"])
        try:
            async for event in events:
                if event["type"] == "done":
                    assert event["metadata"]["status"] == "completed"
                    break
        finally:
            await events.aclose()
        assert (await env.store.get_turn(root["id"]))["status"] == "completed"
        assert await env.coordinator.get_lease(root["id"]) is not None
        assert not root_task.done()
        rows = await env.store.get_messages(session["id"])
        question, source = rows
        units = source["metadata"]["lesson_units"]
        assert units["status"] == "ok"
        unit = units["units"][0]
        await env.store.compare_and_swap_learning_experience(
            session["id"],
            0,
            {
                "v": 1,
                "mode": "quiet",
                "experience_id": "experience",
                "batch": None,
                "return_unit": None,
                "units": [],
            },
        )
        payload = {
            "content": "",
            "session_id": session["id"],
            "client_submission_id": "title-derived",
            "persist_user_message": False,
            "explanation_request": {
                "v": 1,
                "source_message_id": source["id"],
                "source_revision": hashlib.sha256(source["content"].encode()).hexdigest(),
                "unit_id": unit["id"],
                "unit_hash": unit_hash(source["content"][unit["start"] : unit["end"]]),
                "branch_leaf_message_id": source["id"],
                "question_message_id": question["id"],
                "language": "en",
                "prompt_version": "narration-v1",
                "delivery_role": "full",
            },
        }
        with pytest.raises(ActiveTurnConflict):
            await env.c.start_turn(payload)
        assert calls == []
        assert await env.store.submission_turn("title-derived") is None
        assert await env.coordinator.get_lease(root["id"]) is not None
        if retired:
            receipt = await env.c.settle_submission(
                "title-derived", "retire-title-derived", session["id"]
            )
            assert receipt["disposition"] == "fenced_unadmitted"
            assert await env.coordinator.get_lease(root["id"]) is not None
        release_title.set()
        await asyncio.wait_for(root_task, 5)
        assert await env.coordinator.get_lease(root["id"]) is None
        if retired:
            _, newer = await env.c.start_turn(
                _payload("newer-input", session_id=session["id"], epoch=3)
            )
            await _finish(env.c, newer)
            with pytest.raises(RuntimeError):
                await env.a.start_turn(payload)
            assert calls == []
            assert len(env.engine.inputs) == 2
        else:
            _, derived = await env.c.start_turn(payload)
            derived_events = [
                event
                async for event in env.c.subscribe_turn(
                    derived["id"],
                    execution_kind="explanation_narration",
                )
            ]
            assert derived_events[-1]["metadata"]["status"] == "completed"
            assert len(calls) == 1
            assert await env.store.get_messages(session["id"]) == rows
    finally:
        release_title.set()


@pytest.mark.asyncio
async def test_uncertain_retry_replays_without_reapplying_preferences_or_task_links(applications):
    env = applications
    payload = _payload("lost-ack")
    session, turn = await env.a.start_turn(payload)
    await _finish(env.a, turn)
    await env.store.update_session_preferences(session["id"], {"language": "de"})
    replay_session, replay_turn = await env.c.start_turn(payload)
    assert replay_session["id"] == session["id"] and replay_turn["id"] == turn["id"]
    assert (await env.store.get_session(session["id"]))["preferences"]["language"] == "de"
    assert len(env.engine.inputs) == 1
    rows = await env.store.get_messages(session["id"])
    assert [row["role"] for row in rows] == ["user", "assistant"]


@pytest.mark.asyncio
async def test_atomic_admission_replay_keeps_newer_context_and_releases_startup_lease(
    applications, monkeypatch
):
    """A stale preliminary receipt lookup still reaches a side-effect-free replay."""
    from deeptutor.services.task_board import LinkTasks

    env = applications
    task_id = env.tasks.create(CreateCard(title="Original task")).cards[0].id
    payload = _payload("replay-race", config={"linked_task_ids": [task_id]})
    session, turn = await env.a.start_turn(payload)
    await _finish(env.a, turn)
    await env.store.update_session_preferences(session["id"], {"language": "de"})
    env.tasks.link_tasks(session["id"], LinkTasks(task_ids=[]))
    before = (await env.store.get_session(session["id"]))["preferences"]

    async def stale_receipt(_submission_id):
        return None

    monkeypatch.setattr(env.runtimes[0].store, "submission_turn", stale_receipt)
    _, replay = await env.a.start_turn(payload)
    assert replay["id"] == turn["id"]
    assert (await env.store.get_session(session["id"]))["preferences"] == before
    assert all(not link.task_ids for link in env.tasks.read().session_links)
    assert len(env.engine.inputs) == 1
    assert len(env.coordinator.acquired) == 2
    assert all(
        [
            await env.coordinator.get_lease(lease.turn_id) is None
            for lease in env.coordinator.acquired
        ]
    )


@pytest.mark.asyncio
async def test_guarded_store_support_is_required_before_reserving_or_mutating(
    applications, monkeypatch
):
    env = applications
    monkeypatch.setattr(env.runtimes[0].store, "begin_explainer_turn", None, raising=False)
    with pytest.raises(NotImplementedError):
        await env.a.start_turn(_payload("unsupported"))
    assert await env.store.list_sessions() == []
    assert env.engine.inputs == []


@pytest.mark.asyncio
@pytest.mark.parametrize("entry", ["application", "runtime"])
async def test_guarded_input_requires_coordinator_ownership(applications, entry):
    env = applications
    env.runtimes[0].coordinator = None
    session = await env.store.create_session() if entry == "runtime" else None
    before = await env.store.list_sessions()
    start = env.a.start_turn if entry == "application" else env.runtimes[0].start_turn
    with pytest.raises(NotImplementedError, match="ownership"):
        await start(_payload("uncoordinated", session_id=session["id"] if session else None))
    assert await env.store.list_sessions() == before
    assert env.coordinator.acquired == []
    assert env.tasks.read().session_links == []
    assert env.engine.inputs == []


@pytest.mark.asyncio
async def test_cancelled_admitted_link_finishes_before_owner_release(applications, monkeypatch):
    """A cancelled request cannot leave a task-link thread writing after C."""
    env = applications
    old_task = env.tasks.create(CreateCard(title="Old task")).cards[0].id
    current_task = next(
        card.id
        for card in env.tasks.create(CreateCard(title="New task")).cards
        if card.title == "New task"
    )
    started, release = asyncio.Event(), threading.Event()
    loop = asyncio.get_running_loop()
    link_tasks = env.tasks.link_tasks

    def pause_old_link(session_id, links):
        if links.task_ids == [old_task]:
            loop.call_soon_threadsafe(started.set)
            if not release.wait(timeout=5):
                raise TimeoutError("test did not release old link")
        return link_tasks(session_id, links)

    monkeypatch.setattr(env.tasks, "link_tasks", pause_old_link)
    old = asyncio.create_task(
        env.a.start_turn(_payload("A", config={"linked_task_ids": [old_task]}))
    )
    retiring = None
    try:
        await asyncio.wait_for(started.wait(), timeout=5)
        lease = env.coordinator.acquired[0]
        old.cancel()
        await asyncio.sleep(0)
        assert not old.done(), "ownership must wait for the already-started durable effect"
        assert await env.coordinator.get_lease(lease.turn_id) is not None
        retiring = asyncio.create_task(env.c.settle_submission("A", "retire-A"))
        with pytest.raises(TimeoutError):
            await asyncio.wait_for(asyncio.shield(retiring), timeout=0.1)
        release.set()
        with pytest.raises(asyncio.CancelledError):
            await old
        retired = await asyncio.wait_for(retiring, timeout=5)
        assert retired["disposition"] in {"waiting", "settled"}
        assert await env.coordinator.get_lease(lease.turn_id) is None
        assert (await env.store.get_turn(lease.turn_id))["status"] == "failed"
        latest = _payload(
            "C", session_id=retired["session_id"], config={"linked_task_ids": [current_task]}
        )
        _, current = await env.c.start_turn(latest)
        await _finish(env.c, current)
        links = [
            link
            for link in env.tasks.read().session_links
            if link.session_id == retired["session_id"]
        ]
        assert len(links) == 1 and links[0].task_ids == [current_task]
        assert len(env.engine.inputs) == 1
    finally:
        release.set()
        await asyncio.gather(old, return_exceptions=True)
        if retiring is not None:
            await asyncio.gather(retiring, return_exceptions=True)


@pytest.mark.asyncio
async def test_guarded_update_rejection_after_begin_releases_lease(applications, monkeypatch):
    env = applications
    checks = 0

    def reject_after_initial_check():
        nonlocal checks
        checks += 1
        return checks > 1

    monkeypatch.setattr(
        env.runtimes[0], "_turns_blocked_for_update_locked", reject_after_initial_check
    )
    with pytest.raises(RuntimeError, match="preparing an update"):
        await env.a.start_turn(_payload("update-race"))
    assert len(env.coordinator.acquired) == 1
    lease = env.coordinator.acquired[0]
    assert await env.coordinator.get_lease(lease.turn_id) is None
    assert (await env.store.get_turn(lease.turn_id))["status"] == "failed"
    assert env.engine.inputs == []


@pytest.mark.asyncio
async def test_retirement_cancels_live_owner_and_waits_for_terminal_teardown(applications):
    env = applications
    started = asyncio.Event()

    class WaitingEngine:
        async def execute(self, _context):
            yield StreamEvent(type=StreamEventType.CONTENT, source="chat", content="Partial answer")
            started.set()
            await asyncio.Event().wait()

    env.runtimes[0].turn_engine = WaitingEngine()
    session, turn = await env.a.start_turn(_payload("active"))
    await asyncio.wait_for(started.wait(), timeout=5)
    receipt = await env.c.settle_submission("active", "retire-active", session["id"])
    deadline = asyncio.get_running_loop().time() + 3
    while receipt["disposition"] == "waiting" and asyncio.get_running_loop().time() < deadline:
        await asyncio.sleep(0.02)
        receipt = await env.c.settle_submission("active", "retire-active", session["id"])
    assert receipt["disposition"] == "settled"
    assert (await env.store.get_turn(turn["id"]))["status"] == "cancelled"
    assert await env.coordinator.get_lease(turn["id"]) is None


@pytest.mark.asyncio
async def test_guarded_startup_renews_lease_while_admitted_link_is_in_flight(
    applications, monkeypatch
):
    """Advance coordinator time by hand; wait on renewal events, not sleeps."""
    from deeptutor.runtime.coordination import memory

    env = applications
    now = [100.0]
    monkeypatch.setattr(memory, "time", SimpleNamespace(time=lambda: now[0]))
    env.coordinator.lease_ttl_seconds = 0.9
    task_id = env.tasks.create(CreateCard(title="Linked task")).cards[0].id
    linking, renewing, renewed = asyncio.Event(), asyncio.Event(), asyncio.Event()
    release_link = threading.Event()
    release_renewal = asyncio.Event()
    loop = asyncio.get_running_loop()
    link_tasks, renew_turn = env.tasks.link_tasks, env.coordinator.renew_turn
    first_renewal = True

    def hold_link(session_id, links):
        loop.call_soon_threadsafe(linking.set)
        if not release_link.wait(timeout=5):
            raise TimeoutError("test did not release link")
        return link_tasks(session_id, links)

    async def observe_renewal(lease):
        nonlocal first_renewal
        # The synchronous ownership check before links is allowed through;
        # gate the later maintenance renewal while the link is held.
        if linking.is_set() and first_renewal:
            first_renewal = False
            renewing.set()
            await release_renewal.wait()
            result = await renew_turn(lease)
            renewed.set()
            return result
        return await renew_turn(lease)

    monkeypatch.setattr(env.tasks, "link_tasks", hold_link)
    monkeypatch.setattr(env.coordinator, "renew_turn", observe_renewal)
    starting = asyncio.create_task(
        env.a.start_turn(_payload("long-start", config={"linked_task_ids": [task_id]}))
    )
    try:
        await asyncio.wait_for(linking.wait(), timeout=5)
        original_lease = env.coordinator.acquired[0]
        await asyncio.wait_for(renewing.wait(), timeout=2)
        now[0] = 100.6
        release_renewal.set()
        await asyncio.wait_for(renewed.wait(), timeout=2)
        now[0] = 101.0  # The original lease expired at 100.9.
        assert await env.coordinator.get_lease(original_lease.turn_id) is not None
        release_link.set()
        _, turn = await asyncio.wait_for(starting, timeout=5)
        await _finish(env.a, turn)
        assert await env.coordinator.get_lease(turn["id"]) is None
    finally:
        release_link.set()
        release_renewal.set()
        await asyncio.gather(starting, return_exceptions=True)


@pytest.mark.asyncio
async def test_guarded_lease_loss_before_links_fails_without_writing_dependencies(
    applications, monkeypatch
):
    env = applications
    task_id = env.tasks.create(CreateCard(title="Must stay unlinked")).cards[0].id

    async def lost_lease(_lease):
        return None

    monkeypatch.setattr(env.coordinator, "renew_turn", lost_lease)
    with pytest.raises(RuntimeError, match="ownership"):
        await env.a.start_turn(_payload("lost-owner", config={"linked_task_ids": [task_id]}))
    assert env.tasks.read().session_links == []
    assert env.engine.inputs == []
    assert all(
        [
            await env.coordinator.get_lease(lease.turn_id) is None
            for lease in env.coordinator.acquired
        ]
    )


@pytest.mark.asyncio
async def test_cancelled_startup_before_execution_registration_releases_owner(
    applications, monkeypatch
):
    """Cancellation between begin and task registration closes startup ownership."""
    env = applications
    runtime = env.runtimes[0]
    admitted = asyncio.Event()
    begin = runtime.store.begin_explainer_turn

    async def hold_registration(*args, **kwargs):
        turn = await begin(*args, **kwargs)
        await runtime._lock.acquire()
        admitted.set()
        return turn

    monkeypatch.setattr(runtime.store, "begin_explainer_turn", hold_registration)
    starting = asyncio.create_task(env.a.start_turn(_payload("cancel-registration")))
    try:
        await asyncio.wait_for(admitted.wait(), timeout=5)
        starting.cancel()
        with pytest.raises(asyncio.CancelledError):
            await starting
        assert len(env.coordinator.acquired) == 1
        assert await env.coordinator.get_lease(env.coordinator.acquired[0].turn_id) is None
        assert env.engine.inputs == []
    finally:
        if runtime._lock.locked():
            runtime._lock.release()
        await asyncio.gather(starting, return_exceptions=True)


@pytest.mark.asyncio
async def test_lost_lease_during_task_link_cannot_overwrite_newer_admitted_links(
    applications, monkeypatch
):
    """Even lease-free recovery must wait for an already-running local write."""
    from deeptutor.runtime.coordination import memory

    env = applications
    now = [100.0]
    monkeypatch.setattr(memory, "time", SimpleNamespace(time=lambda: now[0]))
    env.coordinator.lease_ttl_seconds = 0.9
    old_task = env.tasks.create(CreateCard(title="Old task")).cards[0].id
    current_task = next(
        card.id
        for card in env.tasks.create(CreateCard(title="New task")).cards
        if card.title == "New task"
    )
    linking, renewal_lost = asyncio.Event(), asyncio.Event()
    release_link = threading.Event()
    loop = asyncio.get_running_loop()
    link_tasks, renew_turn = env.tasks.link_tasks, env.coordinator.renew_turn

    def hold_old_link(session_id, links):
        if links.task_ids == [old_task]:
            loop.call_soon_threadsafe(linking.set)
            if not release_link.wait(timeout=10):
                raise TimeoutError("test did not release old link")
        return link_tasks(session_id, links)

    async def fail_expired_renewal(lease):
        result = await renew_turn(lease)
        if lease.owner_id == "worker-a" and result is None:
            renewal_lost.set()
        return result

    monkeypatch.setattr(env.tasks, "link_tasks", hold_old_link)
    monkeypatch.setattr(env.coordinator, "renew_turn", fail_expired_renewal)
    old = asyncio.create_task(
        env.a.start_turn(_payload("A", config={"linked_task_ids": [old_task]}))
    )
    current_flow = None
    try:
        await asyncio.wait_for(linking.wait(), timeout=5)
        lease = env.coordinator.acquired[0]
        # Expire actual coordinator ownership while the native write remains
        # blocked. The startup renewal observes loss and cancels its request.
        now[0] = 102.0
        assert await env.coordinator.get_lease(lease.turn_id) is None
        await asyncio.wait_for(renewal_lost.wait(), timeout=2)

        async def retire_and_admit_latest():
            retired = await env.c.settle_submission("A", "retire-A")
            assert retired["disposition"] == "settled"
            _, current = await env.c.start_turn(
                _payload(
                    "C",
                    session_id=retired["session_id"],
                    epoch=3,
                    config={"linked_task_ids": [current_task]},
                )
            )
            await _finish(env.c, current)
            return retired["session_id"], current

        current_flow = asyncio.create_task(retire_and_admit_latest())
        completed_before_old_write = False
        try:
            await asyncio.wait_for(asyncio.shield(current_flow), timeout=1)
            completed_before_old_write = True
        except TimeoutError:
            pass
        release_link.set()
        with pytest.raises(RuntimeError, match="ownership"):
            await old
        session_id, current = await asyncio.wait_for(current_flow, timeout=5)
        links = [link for link in env.tasks.read().session_links if link.session_id == session_id]
        assert len(links) == 1 and links[0].task_ids == [current_task]
        assert not completed_before_old_write, (
            "retirement must serialize with the old durable write"
        )
        assert (await env.store.get_turn(current["id"]))["status"] == "completed"
        assert len(env.engine.inputs) == 1
        assert all(
            [
                await env.coordinator.get_lease(acquired.turn_id) is None
                for acquired in env.coordinator.acquired
            ]
        )
    finally:
        release_link.set()
        await asyncio.gather(old, return_exceptions=True)
        if current_flow is not None:
            await asyncio.gather(current_flow, return_exceptions=True)


@pytest.mark.asyncio
async def test_lease_expiring_at_local_write_completion_cannot_launch_execution(
    applications, monkeypatch
):
    """Expiry before the maintenance timer fires still fails the ownership handoff."""
    from deeptutor.runtime.coordination import memory

    env = applications
    now = [100.0]
    monkeypatch.setattr(memory, "time", SimpleNamespace(time=lambda: now[0]))
    env.coordinator.lease_ttl_seconds = 0.9
    task_id = env.tasks.create(CreateCard(title="Linked task")).cards[0].id
    link_tasks = env.tasks.link_tasks

    def expire_on_return(session_id, links):
        result = link_tasks(session_id, links)
        now[0] = 102.0
        return result

    monkeypatch.setattr(env.tasks, "link_tasks", expire_on_return)
    with pytest.raises(RuntimeError, match="ownership"):
        await env.a.start_turn(_payload("expired-handoff", config={"linked_task_ids": [task_id]}))
    assert env.engine.inputs == []
    assert await env.coordinator.get_lease(env.coordinator.acquired[0].turn_id) is None
