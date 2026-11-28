"""Living document: chat PDF attachment -> reading material, binding and tools."""

from __future__ import annotations

import asyncio
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from deeptutor.api.routers import reading as reading_router
from deeptutor.capabilities.reading import MATERIAL_ID_KEY, MATERIAL_KWARG, ReadingCapability
from deeptutor.capabilities.reading.capability import ATTACHMENT_BOUND_KEY, MODE_KEY
from deeptutor.capabilities.reading.tools import ReaderGotoTool, ReaderPresentTool
from deeptutor.core.context import UnifiedContext
from deeptutor.reading import ReadingStore
from deeptutor.reading import attachments as att
from deeptutor.services.config import runtime_settings
from deeptutor.services.path_service import PathService
from deeptutor.services.storage import get_attachment_store

pymupdf = pytest.importorskip("pymupdf")

PAGES = [
    "Chapter one. Sequence models process tokens one at a time.",
    "Chapter two. Transformers use scaled dot-product attention over all tokens.",
]


def _pdf(pages=PAGES) -> bytes:
    doc = pymupdf.open()
    for body in pages:
        page = doc.new_page()
        page.insert_textbox(pymupdf.Rect(50, 50, 545, 780), body, fontsize=11)
    data = doc.tobytes()
    doc.close()
    return data


@pytest.fixture
def home(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("DEEPTUTOR_HOME", str(tmp_path))
    PathService.reset_instance()
    yield tmp_path
    PathService.reset_instance()


def _put(session_id: str, attachment_id: str, filename: str, data: bytes) -> None:
    asyncio.run(
        get_attachment_store().put(
            session_id=session_id, attachment_id=attachment_id, filename=filename, data=data
        )
    )


def _set_flag(monkeypatch, value: bool) -> None:
    monkeypatch.setattr(
        runtime_settings,
        "lesson_flags",
        lambda: {**{k: True for k in ("living_document",)}, "living_document": value},
    )


# -- ingest ---------------------------------------------------------------


def test_ingest_is_idempotent_and_registers_in_catalog(home) -> None:
    _put("s1", "a1", "paper.pdf", _pdf())
    first = asyncio.run(att.ingest_chat_attachment("s1", "a1"))
    second = asyncio.run(att.ingest_chat_attachment("s1", "a1"))
    assert first.material_id == second.material_id
    assert first.unit_count == 2
    assert len(ReadingStore().list_materials()) == 1


def test_ingest_is_scoped_to_the_session_and_pdf_only(home) -> None:
    _put("s1", "a1", "paper.pdf", _pdf())
    _put("s1", "a2", "notes.txt", b"hello")
    with pytest.raises(att.MaterialNotFound):
        asyncio.run(att.ingest_chat_attachment("other-session", "a1"))
    with pytest.raises(att.ReadingError):
        asyncio.run(att.ingest_chat_attachment("s1", "a2"))


def test_learner_without_upload_right_is_refused(home, monkeypatch) -> None:
    _put("s1", "a1", "paper.pdf", _pdf())
    monkeypatch.setattr(
        "deeptutor.multi_user.learning_access.current_learning_policy",
        lambda: {"reading": {"allow_upload": False, "material_ids": ["*"]}},
    )
    with pytest.raises(PermissionError):
        asyncio.run(att.ingest_chat_attachment("s1", "a1"))
    assert asyncio.run(att.bind_session_pdf("s1")) == ""


def test_route_returns_material_detail(home) -> None:
    _put("s1", "a1", "paper.pdf", _pdf())
    app = FastAPI()
    app.include_router(reading_router.router, prefix="/api/reading")
    with TestClient(app) as client:
        body = {"session_id": "s1", "attachment_id": "a1"}
        ok = client.post("/api/reading/materials/from-attachment", json=body)
        assert ok.status_code == 200, ok.text
        again = client.post("/api/reading/materials/from-attachment", json=body)
        assert again.json()["material_id"] == ok.json()["material_id"]
        assert ok.json()["unit_count"] == 2 and "outline" in ok.json()
        missing = client.post(
            "/api/reading/materials/from-attachment",
            json={"session_id": "s1", "attachment_id": "nope"},
        )
        assert missing.status_code == 404


def test_material_detail_is_built_off_the_event_loop(home, monkeypatch) -> None:
    """The first detail after a restart derives a book's outline: never on the loop."""
    _put("s1", "a1", "paper.pdf", _pdf())
    monkeypatch.setattr(reading_router, "captions_enabled", lambda: False)
    real = reading_router._detail
    on_loop: list[bool] = []

    def spy(store, manifest):
        try:
            asyncio.get_running_loop()
            on_loop.append(True)
        except RuntimeError:  # a worker thread has no running loop
            on_loop.append(False)
        return real(store, manifest)

    monkeypatch.setattr(reading_router, "_detail", spy)
    app = FastAPI()
    app.include_router(reading_router.router, prefix="/api/reading")
    with TestClient(app) as client:
        made = client.post(
            "/api/reading/materials/from-attachment",
            json={"session_id": "s1", "attachment_id": "a1"},
        )
        assert made.status_code == 200, made.text
        got = client.get(f"/api/reading/materials/{made.json()['material_id']}")
        assert got.status_code == 200 and got.json()["material_id"] == made.json()["material_id"]
        upload = client.post(
            "/api/reading/materials",
            files={"file": ("other.pdf", _pdf(["Another document."]), "application/pdf")},
        )
        assert upload.status_code == 200, upload.text
        copy = client.post(
            "/api/reading/materials?reuse=false",
            files={"file": ("other.pdf", _pdf(["Another document."]), "application/pdf")},
        )
        assert copy.status_code == 200, copy.text
    assert on_loop == [False, False, False, False]


def test_binding_warms_the_structure_in_the_worker_thread(home, monkeypatch) -> None:
    import sys
    from types import SimpleNamespace

    import deeptutor.reading as reading

    _set_flag(monkeypatch, True)
    _put("s1", "a1", "paper.pdf", _pdf())
    warmed: list[tuple[str, bool]] = []

    def warm(store, material_id):
        try:
            asyncio.get_running_loop()
            warmed.append((material_id, True))
        except RuntimeError:
            warmed.append((material_id, False))

    fake = SimpleNamespace(warm=warm)
    monkeypatch.setitem(sys.modules, "deeptutor.reading.structure", fake)
    monkeypatch.setattr(reading, "structure", fake, raising=False)
    bound = asyncio.run(att.bind_session_pdf("s1"))
    assert bound and warmed == [(bound, False)]

    def broken(store, material_id):
        raise RuntimeError("outline down")

    fake.warm = broken
    assert asyncio.run(att.bind_session_pdf("s1")) == bound  # binding never fails over it


# -- turn binding ---------------------------------------------------------


def test_binding_picks_the_most_recent_pdf(home, monkeypatch) -> None:
    import os

    _set_flag(monkeypatch, True)
    _put("s1", "a1", "old.pdf", _pdf(["Old document text here."]))
    _put("s1", "a2", "new.pdf", _pdf())
    store = get_attachment_store()
    old = store.resolve_path(session_id="s1", attachment_id="a1", filename="old.pdf")
    os.utime(old, (1, 1))
    bound = asyncio.run(att.bind_session_pdf("s1"))
    assert bound and ReadingStore().manifest(bound).filename == "new.pdf"


def test_binding_off_when_flag_off_explicit_or_no_pdf(home, monkeypatch) -> None:
    _put("s1", "a1", "paper.pdf", _pdf())
    _set_flag(monkeypatch, False)
    assert asyncio.run(att.bind_session_pdf("s1")) == ""
    _set_flag(monkeypatch, True)
    assert asyncio.run(att.bind_session_pdf("s1", explicit=True)) == ""
    assert asyncio.run(att.bind_session_pdf("empty-session")) == ""
    assert asyncio.run(att.bind_session_pdf("s1")) != ""


def test_ingest_failure_never_raises(home, monkeypatch) -> None:
    _set_flag(monkeypatch, True)
    _put("s1", "a1", "broken.pdf", b"not a pdf")
    assert asyncio.run(att.bind_session_pdf("s1")) == ""

    def boom(*_a, **_k):
        raise RuntimeError("store down")

    monkeypatch.setattr(att, "_ingest_path", boom)
    _put("s1", "a2", "paper.pdf", _pdf())
    assert asyncio.run(att.bind_session_pdf("s1")) == ""


def test_flag_defaults_on() -> None:
    assert runtime_settings.DEFAULT_SYSTEM_SETTINGS["lesson_experience"]["living_document"] is True


# -- prompt ---------------------------------------------------------------


def test_attachment_prompt_differs_from_immersive(home) -> None:
    _put("s1", "a1", "paper.pdf", _pdf())
    mid = asyncio.run(att.ingest_chat_attachment("s1", "a1")).material_id
    cap = ReadingCapability()

    def block(**meta):
        ctx = UnifiedContext(
            session_id="s1", user_message="hi", metadata={MATERIAL_ID_KEY: mid, **meta}
        )
        return cap.system_block(ctx, language="en", prompts={}).content

    chat = block(**{ATTACHMENT_BOUND_KEY: True})
    assert "Attached document" in chat and "peek" in chat and "verified" in chat
    assert "Immersive reading" in block(**{ATTACHMENT_BOUND_KEY: True, MODE_KEY: True})
    # Chat context is decided by the turn (no reading mode, no reading
    # workspace), not by how the material was bound: an explicitly named
    # material in plain chat gets the same block.
    assert "Attached document" in block()
    assert "Immersive reading" in block(reading_workspace_id="w1")


# -- tools ----------------------------------------------------------------


@pytest.fixture
def mid(home) -> str:
    _put("s1", "a1", "paper.pdf", _pdf())
    return asyncio.run(att.ingest_chat_attachment("s1", "a1")).material_id


@pytest.mark.asyncio
async def test_goto_metadata_and_verified_text(mid) -> None:
    res = await ReaderGotoTool().execute(
        **{
            MATERIAL_KWARG: mid,
            "locator": 2,
            "quote": "scaled dot-product",
            "emphasis": "underline",
            "zoom": "passage",
            "presentation": "focused",
        }
    )
    assert res.success
    md = res.metadata
    assert md["reader_action"] == "goto" and md["verified"] is True
    assert (md["emphasis"], md["zoom"], md["presentation"]) == ("underline", "passage", "focused")
    assert md["material"] == {
        "title": md["material"]["title"],
        "filename": "paper.pdf",
        "kind": "pdf",
        "unit_count": 2,
    }
    assert "verified" in res.content and "NOT" not in res.content


@pytest.mark.asyncio
async def test_goto_unverified_and_defaults(mid) -> None:
    res = await ReaderGotoTool().execute(
        **{MATERIAL_KWARG: mid, "locator": 2, "quote": "something made up"}
    )
    assert res.metadata["verified"] is False and res.metadata["quote"] == ""
    assert res.metadata["emphasis"] == "highlight"
    assert "zoom" not in res.metadata and "presentation" not in res.metadata
    assert "NOT verified" in res.content


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "key,value", [("emphasis", "glow"), ("zoom", "huge"), ("presentation", "popup")]
)
async def test_goto_rejects_unknown_enum_values(mid, key, value) -> None:
    res = await ReaderGotoTool().execute(**{MATERIAL_KWARG: mid, "locator": 1, key: value})
    assert res.success is False and key in res.content


@pytest.mark.asyncio
async def test_reader_present(mid) -> None:
    res = await ReaderPresentTool().execute(**{MATERIAL_KWARG: mid, "state": "minimized"})
    assert res.success
    assert res.metadata == {
        "material_id": mid,
        "reader_action": "present",
        "presentation": "minimized",
    }
    bad = await ReaderPresentTool().execute(**{MATERIAL_KWARG: mid, "state": "sideways"})
    assert bad.success is False
    none = await ReaderPresentTool().execute(state="peek")
    assert none.success is False


@pytest.mark.asyncio
async def test_annotate_metadata_matches_goto_for_chat(mid) -> None:
    from deeptutor.capabilities.reading.tools import ReaderAnnotateTool

    res = await ReaderAnnotateTool().execute(
        **{MATERIAL_KWARG: mid, "locator": 2, "quote": "scaled dot-product", "presentation": "peek"}
    )
    assert res.success
    md = res.metadata
    assert md["reader_action"] == "annotate" and md["verified"] is True
    assert md["emphasis"] == "highlight" and md["presentation"] == "peek"
    assert md["material"]["filename"] == "paper.pdf" and md["material"]["unit_count"] == 2
    assert md["annotation"]["quote"] == "scaled dot-product" and md["locator"] == 2
    plain = await ReaderAnnotateTool().execute(
        **{MATERIAL_KWARG: mid, "locator": 2, "quote": "scaled dot-product"}
    )
    assert "presentation" not in plain.metadata
    bad = await ReaderAnnotateTool().execute(
        **{MATERIAL_KWARG: mid, "locator": 2, "quote": "scaled dot-product", "presentation": "x"}
    )
    assert bad.success is False


def test_attachment_prompt_requires_reader_goto_to_show() -> None:
    import yaml

    for lang in ("en", "zh"):
        with open(
            f"deeptutor/capabilities/reading/prompts/{lang}/reading.yaml", encoding="utf-8"
        ) as fh:
            text = yaml.safe_load(fh)["attachment_playbook"]
        assert "reader_goto" in text and "reader_annotate" in text and "underline" in text
        # read_source lives only in the explore_context pre-pass, never on this loop.
        assert "read_source" not in text


@pytest.mark.asyncio
async def test_annotate_underline_is_stored_and_reported(mid) -> None:
    from deeptutor.capabilities.reading.tools import ReaderAnnotateTool

    res = await ReaderAnnotateTool().execute(
        **{
            MATERIAL_KWARG: mid,
            "locator": 2,
            "quote": "scaled dot-product",
            "emphasis": "underline",
        }
    )
    assert res.success
    assert res.metadata["emphasis"] == "underline"
    assert res.metadata["annotation"]["kind"] == "underline"
    outline = await ReaderAnnotateTool().execute(
        **{MATERIAL_KWARG: mid, "locator": 2, "quote": "scaled dot-product", "emphasis": "outline"}
    )
    assert outline.success is False


def test_material_attachment_ids_match_by_content(home) -> None:
    data = _pdf()
    _put("s1", "a1", "paper.pdf", data)
    _put("s1", "a2", "other.pdf", _pdf(["Something else entirely."]))
    _put("s1", "a3", "copy.pdf", data)
    mid = asyncio.run(att.ingest_chat_attachment("s1", "a1")).material_id
    assert asyncio.run(att.material_attachment_ids("s1", mid)) == {"a1", "a3"}
    assert asyncio.run(att.material_attachment_ids("s2", mid)) == set()
    assert asyncio.run(att.material_attachment_ids("s1", "")) == set()


def test_inventory_discard_drops_bound_attachment() -> None:
    from deeptutor.services.session.source_inventory import (
        SourceEntry,
        SourceInventory,
        render_manifest,
    )

    inv = SourceInventory()
    for sid in ("at-a1", "nb-n1"):
        inv.add(
            SourceEntry(
                sid=sid, kind="attachment", name=sid, full_text="x", fresh=True, first_seen_turn=1
            )
        )
    inv.discard({"at-a1"})
    _, index = render_manifest(inv)
    assert list(index) == ["nb-n1"] and "at-a1" not in inv and "nb-n1" in inv
    inv.discard({"nb-n1"})
    assert inv.is_empty() and render_manifest(inv) == ("", {})


@pytest.mark.asyncio
async def test_read_material_followup_only_suggests_opening_on_request_in_chat(mid) -> None:
    from deeptutor.capabilities.reading.tools import CHAT_ATTACHED_KWARG, ReadMaterialTool

    reader = await ReadMaterialTool().execute(**{MATERIAL_KWARG: mid, "locators": "2"})
    chat = await ReadMaterialTool().execute(
        **{MATERIAL_KWARG: mid, "locators": "2", CHAT_ATTACHED_KWARG: True}
    )
    assert "Now call reader_goto" in reader.content
    assert "Now call reader_goto" not in chat.content
    # The owner's tier-2 rule: answer and cite; a card is the exception.
    assert "if they did not, answer and cite it as [p.N]" in chat.content
    assert "at most one card" in chat.content and "never a heading" in chat.content


def test_augment_kwargs_flags_chat_attachment_only_outside_reading_mode() -> None:
    from deeptutor.capabilities.reading.tools import CHAT_ATTACHED_KWARG

    cap = ReadingCapability()

    def flag(**meta) -> bool:
        ctx = UnifiedContext(user_message="q", metadata={MATERIAL_ID_KEY: "m1", **meta})
        return cap.augment_kwargs("read_material", {}, ctx)[CHAT_ATTACHED_KWARG]

    assert flag(**{ATTACHMENT_BOUND_KEY: True}) is True
    assert flag(**{ATTACHMENT_BOUND_KEY: True, MODE_KEY: True}) is False
    assert flag() is True  # named explicitly in plain chat
    assert flag(reading_workspace_id="w1") is False


def test_material_attachment_ids_keep_textless_materials(home, monkeypatch) -> None:
    data = _pdf()
    _put("s1", "a1", "scan.pdf", data)
    mid = asyncio.run(att.ingest_chat_attachment("s1", "a1")).material_id
    real = ReadingStore.manifest

    def no_text(self, material_id):
        manifest = real(self, material_id)
        manifest.char_count = 0
        return manifest

    monkeypatch.setattr(ReadingStore, "manifest", no_text)
    assert asyncio.run(att.material_attachment_ids("s1", mid)) == set()


def test_executor_drops_only_the_bound_pdf_from_attached_sources(home) -> None:
    """The executor step between build_inventory and render_manifest."""
    from deeptutor.services.session.source_inventory import (
        SourceEntry,
        SourceInventory,
        render_manifest,
    )
    from deeptutor.services.session.turns.executor import _drop_bound_material_sources

    _put("s1", "a1", "paper.pdf", _pdf())
    mid = asyncio.run(att.ingest_chat_attachment("s1", "a1")).material_id

    def inventory() -> SourceInventory:
        inv = SourceInventory()
        for sid, name in (("at-a1", "paper.pdf"), ("at-a2", "notes.txt")):
            inv.add(
                SourceEntry(
                    sid=sid,
                    kind="attachment",
                    name=name,
                    full_text="t",
                    fresh=True,
                    first_seen_turn=1,
                )
            )
        return inv

    bound = inventory()
    asyncio.run(_drop_bound_material_sources(bound, "s1", mid))
    manifest, index = render_manifest(bound)
    assert list(index) == ["at-a2"] and "paper.pdf" not in manifest

    unbound = inventory()
    asyncio.run(_drop_bound_material_sources(unbound, "s1", ""))
    assert list(render_manifest(unbound)[1]) == ["at-a1", "at-a2"]


def test_chat_block_maps_contents_and_skips_locate_prepass(home) -> None:
    _put("s1", "a1", "paper.pdf", _pdf())
    mid = asyncio.run(att.ingest_chat_attachment("s1", "a1")).material_id
    cap = ReadingCapability()

    def ctx(**meta) -> UnifiedContext:
        return UnifiedContext(
            session_id="s1",
            user_message="What does chapter two say about attention?",
            metadata={MATERIAL_ID_KEY: mid, **meta},
        )

    chat = cap.system_block(ctx(**{ATTACHMENT_BOUND_KEY: True}), language="en", prompts={})
    assert "Contents (first line of each page)" in chat.content
    assert "page 2: Chapter two." in chat.content
    assert (
        "Contents"
        not in cap.system_block(ctx(**{MODE_KEY: True}), language="en", prompts={}).content
    )

    chat_locate = asyncio.run(cap.pre_loop(ctx(**{ATTACHMENT_BOUND_KEY: True}), None))
    reader_locate = asyncio.run(cap.pre_loop(ctx(**{MODE_KEY: True}), None))
    assert chat_locate is None
    assert "Where the user's question appears" in reader_locate.content


@pytest.mark.asyncio
async def test_chat_attached_show_defaults_to_peek_and_search_does_not_push(mid) -> None:
    from deeptutor.capabilities.reading.tools import (
        CHAT_ATTACHED_KWARG,
        ReaderAnnotateTool,
        SearchMaterialTool,
    )

    chat = {MATERIAL_KWARG: mid, CHAT_ATTACHED_KWARG: True}
    goto = await ReaderGotoTool().execute(**chat, locator=2, quote="scaled dot-product")
    assert goto.metadata["presentation"] == "peek"
    sized = await ReaderGotoTool().execute(**chat, locator=2, presentation="focused")
    assert sized.metadata["presentation"] == "focused"
    reader = await ReaderGotoTool().execute(**{MATERIAL_KWARG: mid}, locator=2)
    assert "presentation" not in reader.metadata
    mark = await ReaderAnnotateTool().execute(**chat, locator=2, quote="scaled dot-product")
    assert mark.metadata["presentation"] == "peek"

    found = await SearchMaterialTool().execute(**chat, query="attention")
    assert "If the user asked to see the passage, call reader_goto" in found.content
    assert "if they did not, answer and cite it as [p.N]: at most one card" in found.content
    plain = await SearchMaterialTool().execute(**{MATERIAL_KWARG: mid}, query="attention")
    assert "then call reader_goto" in plain.content


def test_tab_tools_mount_only_with_a_reading_workspace() -> None:
    from deeptutor.capabilities.reading.capability import WORKSPACE_ID_KEY

    cap = ReadingCapability()
    chat = cap.owned_tools_for(UnifiedContext(user_message="q", metadata={MATERIAL_ID_KEY: "m"}))
    table = cap.owned_tools_for(
        UnifiedContext(user_message="q", metadata={MATERIAL_ID_KEY: "m", WORKSPACE_ID_KEY: "w"})
    )
    assert "reading_switch_tab" not in chat and "reading_list_tabs" not in chat
    assert "reader_goto" in chat and "read_material" in chat
    assert set(table) == set(cap.owned_tools)
