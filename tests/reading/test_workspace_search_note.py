"""A chat turn's ``workspace_search`` also reports what the attached document has.

The attachment sits in the workspace as a binary PDF, so the workspace search
can never match its text; measured, the model searched there first and once
concluded from the empty result that the document lacked a sentence it has.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from types import SimpleNamespace

import pytest

from deeptutor.capabilities.reading import MATERIAL_ID_KEY, ReadingCapability
from deeptutor.capabilities.reading.capability import MODE_KEY, WORKSPACE_ID_KEY
from deeptutor.core.context import UnifiedContext
from deeptutor.multi_user import learning_access
from deeptutor.reading import service as reading_service
from deeptutor.services.config import runtime_settings
from deeptutor.services.path_service import PathService

pymupdf = pytest.importorskip("pymupdf")

PAGES = [
    "Chapter one. Sequence models process tokens one at a time.",
    "Chapter two. Transformers use scaled dot-product attention over all tokens.",
    "Chapter three. Positional encoding injects order into the representation.",
]
RESULT = {"result_text": '{"matches": []}', "metadata": {"matches": []}}


@pytest.fixture
def material_id(monkeypatch, tmp_path: Path):
    from deeptutor.reading import ReadingStore

    monkeypatch.setenv("DEEPTUTOR_HOME", str(tmp_path))
    PathService.reset_instance()
    source = tmp_path / "attention.pdf"
    doc = pymupdf.open()
    for body in PAGES:
        doc.new_page().insert_textbox(pymupdf.Rect(50, 50, 545, 780), body, fontsize=11)
    doc.save(source)
    doc.close()
    yield ReadingStore().ingest(source).material_id
    PathService.reset_instance()


@pytest.fixture(autouse=True)
def flag_on(monkeypatch):
    monkeypatch.setattr(runtime_settings, "lesson_flags", lambda: {"living_document": True})


def _chat(material_id: str, **meta) -> UnifiedContext:
    return UnifiedContext(
        session_id="s1",
        user_message="Show me where it explains attention.",
        metadata={MATERIAL_ID_KEY: material_id, **meta},
    )


def _note(context, query="dot-product attention", tool="workspace_search"):
    return asyncio.run(
        ReadingCapability().tool_result_note(tool, {"query": query}, dict(RESULT), context)
    )


def _title(material_id: str) -> str:
    # The shown title; how it is cleaned up is not this test's concern.
    from deeptutor.reading import ReadingStore

    manifest = ReadingStore().manifest(material_id)
    return reading_service.display_title(manifest)


def test_hits_are_listed_with_their_page_and_the_right_tools(material_id) -> None:
    note = _note(_chat(material_id))
    lines = note.splitlines()
    assert lines[0] == (
        f'Attached document "{_title(material_id)}" (use search_material / read_material / '
        "reader_goto for it — it is not a workspace file):"
    )
    assert lines[1].startswith("- page 2: ")
    assert "dot-product attention" in lines[1]
    assert len(lines) <= 4


def test_snippets_are_clipped_and_hits_capped(material_id) -> None:
    note = _note(_chat(material_id), query="Chapter")
    hits = [line for line in note.splitlines() if line.startswith("- ")]
    assert 1 <= len(hits) <= 3
    assert all(len(line.split(": ", 1)[1]) <= 160 for line in hits)


def test_a_miss_says_the_document_was_searched_too(material_id) -> None:
    note = _note(_chat(material_id), query="Bayes theorem posterior")
    assert note == (
        f'Attached document "{_title(material_id)}" was searched too (it is not a workspace file): '
        "no match for these exact words. Try other words with search_material, or "
        "material_outline to see what it covers."
    )


def test_printed_page_labels_are_used_when_known(material_id, monkeypatch) -> None:
    import deeptutor.reading as reading

    labels = SimpleNamespace(label=lambda locator: "548" if locator == 2 else "")
    monkeypatch.setattr(reading, "page_labels", lambda _store, _mid: labels)
    assert "- page 2 (printed page 548): " in _note(_chat(material_id))


def test_a_failing_lookup_leaves_the_workspace_result_alone(material_id, monkeypatch) -> None:
    import deeptutor.reading as reading

    def broken(_store, _mid):
        raise RuntimeError("boom")

    monkeypatch.setattr(reading, "page_labels", broken)
    assert _note(_chat(material_id)) is None


@pytest.mark.parametrize(
    "meta",
    [{MODE_KEY: True}, {WORKSPACE_ID_KEY: "ws1"}],
    ids=["reader-mode", "reading-workspace"],
)
def test_silent_outside_plain_chat(material_id, meta) -> None:
    assert _note(_chat(material_id, **meta)) is None


def test_silent_for_other_tools_and_empty_queries(material_id) -> None:
    ctx = _chat(material_id)
    assert _note(ctx, tool="workspace_list") is None
    assert _note(ctx, tool="search_material") is None
    assert _note(ctx, query="  ") is None


def test_silent_when_the_flag_is_off(material_id, monkeypatch) -> None:
    monkeypatch.setattr(runtime_settings, "lesson_flags", lambda: {"living_document": False})
    assert _note(_chat(material_id)) is None


def test_silent_for_a_learner_without_access(material_id, monkeypatch) -> None:
    monkeypatch.setattr(learning_access, "learning_material_allowed", lambda _mid: False)
    assert _note(_chat(material_id)) is None


def test_silent_without_a_material() -> None:
    ctx = UnifiedContext(session_id="s1", user_message="hi", metadata={})
    assert _note(ctx) is None


def test_never_raises_for_a_vanished_material(material_id) -> None:
    assert _note(_chat("no-such-material")) is None


def test_the_tool_result_is_not_modified(material_id) -> None:
    result = {"result_text": '{"matches": []}', "metadata": {"matches": []}}
    asyncio.run(
        ReadingCapability().tool_result_note(
            "workspace_search", {"query": "attention"}, result, _chat(material_id)
        )
    )
    assert result == {"result_text": '{"matches": []}', "metadata": {"matches": []}}
