"""The finish guard's heading redirect (milestone 2, owner decision 1, option a).

On the living-document test document (``scripts/make_living_document_fixture.py``):
page 2 opens with the heading "4.1 Episodic Memory" and the definition right
under it. A turn that asked to be shown something and marked only that heading
is sent back once with the section's pointer; a request that names the section,
a heading whose section states nothing, and a second finish are not.
"""

from __future__ import annotations

import asyncio
import importlib.util
from pathlib import Path
from typing import Any

import pytest

from deeptutor.capabilities.reading import MATERIAL_ID_KEY, ReadingCapability
from deeptutor.capabilities.reading._tool_base import SHOWN_KEY
from deeptutor.capabilities.reading.capability import INTENT_TASK_KEY
from deeptutor.capabilities.reading.heading_redirect import (
    HEADING_POINTERS_KEY,
    heading_only,
    names_section,
)
from deeptutor.capabilities.reading.tools import ReaderGotoTool
from deeptutor.core.context import UnifiedContext
from deeptutor.reading import ReadingStore
from deeptutor.services.path_service import PathService

pymupdf = pytest.importorskip("pymupdf")

FIXTURE = Path(__file__).resolve().parents[2] / "scripts" / "make_living_document_fixture.py"
HEADING = "4.1 Episodic Memory"
DEFINITION = "Episodic memory is the memory of personally experienced events"
EXPLAIN = "Explain episodic memory while showing me the relevant passage."
SHOW_WORDS = {"request_words": "showing me the relevant passage", "action": "highlight"}
WITHDRAWN = "Your reply above was withdrawn"


@pytest.fixture
def doc(monkeypatch, tmp_path: Path) -> str:
    monkeypatch.setenv("DEEPTUTOR_HOME", str(tmp_path))
    PathService.reset_instance()
    spec = importlib.util.spec_from_file_location("living_document_fixture", FIXTURE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    source = tmp_path / "memory_textbook.pdf"
    assert module.build(source) == []
    yield ReadingStore().ingest(source).material_id
    PathService.reset_instance()


def _turn(material_id: str, message: str, reply: dict[str, Any] | None):
    cap = ReadingCapability()
    ctx = UnifiedContext(
        session_id="s1", user_message=message, metadata={MATERIAL_ID_KEY: material_id}
    )
    if reply is not None:

        async def done():
            return reply

        async def start():
            task = asyncio.ensure_future(done())
            await task
            return task

        ctx.extension("reading")[INTENT_TASK_KEY] = asyncio.run(start())
    return cap, ctx


def _goto(cap, ctx, **args) -> Any:
    return asyncio.run(ReaderGotoTool().execute(**cap.augment_kwargs("reader_goto", args, ctx)))


def _binding(ctx) -> dict[str, Any]:
    return ctx.extension("reading")["tool_binding"]


def test_the_heading_only_mark_is_redirected_once_with_the_sections_pointer(doc) -> None:
    cap, ctx = _turn(doc, EXPLAIN, SHOW_WORDS)
    mark = _goto(cap, ctx, locator=2, quote=HEADING)
    assert mark.metadata["passage_kind"] == "heading" and _binding(ctx)[SHOWN_KEY]
    redirect = cap.finish_instruction(ctx, "Episodic memory is about events [p.2].")
    assert redirect.startswith(WITHDRAWN)
    assert "section's heading" in redirect and "reader_goto" in redirect
    assert "The section's definition: page 2:" in redirect and DEFINITION in redirect
    assert ctx.extension("reading")["redirect_reason"] == "heading"
    # The model marks the definition; the guard never fires a second time.
    again = _goto(cap, ctx, locator=2, quote=DEFINITION + ", tied to a particular time and place.")
    assert again.metadata["verified"] is True and again.metadata["passage_kind"] != "heading"
    assert cap.finish_instruction(ctx, "Episodic memory is about events [p.2].") == ""


def test_implicit_teaching_uses_a_heading_to_find_the_definition_without_showing_it(doc) -> None:
    request = "What kind of memory describes something I experienced as a child?"
    cap, ctx = _turn(doc, request, {"request_words": request, "action": "teach"})
    result = _goto(cap, ctx, locator=2, quote=HEADING)

    assert result.metadata["passage_kind"] == "heading"
    assert "reader_action" not in result.metadata and not _binding(ctx).get(SHOWN_KEY)
    assert DEFINITION in result.content
    assert DEFINITION in cap.finish_instruction(ctx, "That is episodic memory.")


def test_heading_redirect_carries_the_nondefault_source_handle(doc) -> None:
    cap, ctx = _turn(doc, EXPLAIN, SHOW_WORDS)
    default = ReadingStore().ingest_units(
        "b" * 16,
        filename="unrelated.txt",
        units=["This source covers a different topic."],
    )
    ctx.metadata[MATERIAL_ID_KEY] = default.material_id
    ctx.metadata["reading_sources"] = {
        "default": "d2",
        "sources": [
            {"handle": "d1", "material_id": doc, "revision": 1},
            {"handle": "d2", "material_id": default.material_id, "revision": default.revision},
        ],
    }
    _goto(cap, ctx, document="d1", locator=2, quote=HEADING)
    instruction = cap.finish_instruction(ctx, "That is episodic memory.")
    assert DEFINITION in instruction and 'document="d1"' in instruction


def test_it_never_fires_twice_even_when_the_model_marks_the_heading_again(doc) -> None:
    cap, ctx = _turn(doc, EXPLAIN, SHOW_WORDS)
    _goto(cap, ctx, locator=2, quote=HEADING)
    assert cap.finish_instruction(ctx, "An answer.").startswith(WITHDRAWN)
    _goto(cap, ctx, locator=2, quote=HEADING)
    assert cap.finish_instruction(ctx, "An answer.") == ""


def test_after_the_unshown_redirect_a_heading_mark_is_not_redirected_again(doc) -> None:
    cap, ctx = _turn(doc, EXPLAIN, SHOW_WORDS)
    first = cap.finish_instruction(ctx, "Episodic memory is about events.")
    assert first.startswith(WITHDRAWN) and "nothing has been marked yet" in first
    _goto(cap, ctx, locator=2, quote=HEADING)
    assert cap.finish_instruction(ctx, "Episodic memory is about events.") == ""
    assert ctx.extension("reading")["redirect_reason"] == "unshown"


@pytest.mark.parametrize(
    ("message", "reply"),
    [
        (
            "Take me to the section on episodic memory.",
            {"request_words": "Take me to the section on episodic memory", "action": "highlight"},
        ),
        ("Go to section 4.1 please.", {"request_words": "Go to section", "action": "highlight"}),
        ("带我去 4.1 节", {"request_words": "带我去", "action": "highlight"}),
    ],
    ids=["names-title", "names-number", "number-any-language"],
)
def test_a_request_that_names_the_section_is_not_redirected(doc, message, reply) -> None:
    cap, ctx = _turn(doc, message, reply)
    _goto(cap, ctx, locator=2, quote=HEADING)
    assert cap.finish_instruction(ctx, "Here is the section [p.2].") == ""
    assert "redirected" not in ctx.extension("reading")


def test_a_heading_whose_section_states_nothing_is_not_redirected(doc, monkeypatch) -> None:
    from deeptutor.capabilities.reading import tools

    real = tools._passage_identity

    def no_answer(*args, **kwargs):
        return real(*args, **kwargs)._replace(pointer="")

    monkeypatch.setattr(tools, "_passage_identity", no_answer)
    cap, ctx = _turn(doc, EXPLAIN, SHOW_WORDS)
    mark = _goto(cap, ctx, locator=2, quote=HEADING)
    assert mark.metadata["passage_kind"] == "heading"
    assert HEADING_POINTERS_KEY not in _binding(ctx)
    assert cap.finish_instruction(ctx, "An answer.") == ""


def test_a_bare_jump_or_a_turn_that_asked_nothing_is_not_redirected(doc) -> None:
    cap, ctx = _turn(
        doc, "Take me to page 2.", {"request_words": "Take me to page 2", "action": "highlight"}
    )
    _goto(cap, ctx, locator=2)
    # A bare jump the user did not name by printed page is not "shown": the
    # existing redirect may fire, but never as a heading redirect.
    cap.finish_instruction(ctx, "Here is page 2.")
    assert ctx.extension("reading").get("redirect_reason") != "heading"
    cap, ctx = _turn(doc, "What is episodic memory?", {"request_words": "", "action": "none"})
    _goto(cap, ctx, locator=2, quote=HEADING)
    assert cap.finish_instruction(ctx, "An answer.") == ""


def test_a_heading_beside_another_kind_of_mark_is_not_heading_only() -> None:
    binding = {
        "reader_actions": [
            {"verified": True, "passage_kind": "heading", "evidence": "m@1#2:0-19"},
            {"verified": True, "passage_kind": "definition", "evidence": "m@1#2:20-80"},
        ],
        HEADING_POINTERS_KEY: {
            "m@1#2:0-19": {"pointer": "The section's definition: …", "section": HEADING}
        },
    }
    assert heading_only(binding) is None
    binding["reader_actions"].pop()
    assert heading_only(binding) == {"pointer": "The section's definition: …", "section": HEADING}


def test_names_section_reads_numbers_and_titles_only() -> None:
    assert names_section("go to 4.1", {}, HEADING)
    assert not names_section("go to 4.12", {}, HEADING)
    assert not names_section("explain it with 4 examples", {}, HEADING)
    assert names_section("", {"request_words": "the section on Episodic memory"}, HEADING)
    assert not names_section(EXPLAIN, SHOW_WORDS, HEADING)


def test_the_ledger_records_the_heading_redirect(doc) -> None:
    from deeptutor.capabilities.reading.capability import _record_ledger

    cap, ctx = _turn(doc, EXPLAIN, SHOW_WORDS)
    _goto(cap, ctx, locator=2, quote=HEADING)
    cap.finish_instruction(ctx, "An answer.")
    ledger = _record_ledger(ctx, None)
    assert ledger["redirected"] is True and ledger["redirect_reason"] == "heading"
    # The pointer is document text: it stays out of the ledger rows.
    assert DEFINITION not in str(ledger)
