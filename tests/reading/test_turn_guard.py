"""What counts as "shown" this turn: the guard behind the redirect and follow-through.

Live run 1 found both defects through the turn ledger: a model-supplied printed
page with a failed quote counted as shown (B2, conditional probability), and a
verified heading stayed "shown" after the model's own failed attempt at the
statement (B1, Bayes run 1). Either switched off the redirect and the
follow-through for the turn.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

import pytest

from deeptutor.capabilities.reading import MATERIAL_ID_KEY, ReadingCapability
from deeptutor.capabilities.reading._tool_base import SHOWN_KEY, USER_NUMBERS_KEY
from deeptutor.capabilities.reading.capability import INTENT_TASK_KEY
from deeptutor.capabilities.reading.tools import ReaderAnnotateTool, ReaderGotoTool
from deeptutor.core.context import UnifiedContext
from deeptutor.reading import ReadingStore
from deeptutor.services.config import runtime_settings
from deeptutor.services.path_service import PathService
from tests.reading.test_page_labels import _book

pymupdf = pytest.importorskip("pymupdf")

# Page 5 of the fixture is printed 548 and reads this; page 9 is printed 548 too.
ON_548 = "A unit vector has magnitude one."
ON_546 = "Vectors add by the triangle law."  # page 3, printed 546


@pytest.fixture
def book(monkeypatch, tmp_path: Path) -> str:
    monkeypatch.setenv("DEEPTUTOR_HOME", str(tmp_path))
    PathService.reset_instance()
    yield ReadingStore().ingest(_book(tmp_path), filename="Physics-Notes_Part-1.pdf").material_id
    PathService.reset_instance()


def _turn(book: str, message: str) -> tuple[ReadingCapability, UnifiedContext]:
    ctx = UnifiedContext(session_id="s1", user_message=message, metadata={MATERIAL_ID_KEY: book})
    return ReadingCapability(), ctx


def _call(cap, ctx, tool, **args) -> Any:
    """Run a reader tool with the kwargs the pipeline would inject for this turn."""
    name = tool.name
    return asyncio.run(tool.execute(**cap.augment_kwargs(name, args, ctx)))


def _shown(ctx) -> bool:
    return bool(ctx.extension("reading")["tool_binding"].get(SHOWN_KEY))


# -- B1: a printed page counts as shown only for the user's own bare jump -----


def test_the_turn_binding_carries_the_numbers_in_the_users_message(book) -> None:
    cap, ctx = _turn(book, "带我去第548页，再看 ５４９ 和 p.0547")
    cap.augment_kwargs("read_material", {}, ctx)
    assert ctx.extension("reading")["tool_binding"][USER_NUMBERS_KEY] == ["548", "549", "547"]


def test_a_printed_page_goto_with_a_failed_quote_is_not_shown(book) -> None:
    cap, ctx = _turn(book, "Show me where the book defines a unit vector.")
    res = _call(cap, ctx, ReaderGotoTool(), printed_page=548, quote="a made-up formula P(E|F)")
    assert res.metadata["page_label"] == "548" and res.metadata["verified"] is False
    assert not _shown(ctx)


def test_a_bare_printed_jump_the_user_did_not_name_is_not_shown(book) -> None:
    # The model picked the printed number itself, from a hit line.
    cap, ctx = _turn(book, "Show me where the book defines a unit vector.")
    _call(cap, ctx, ReaderGotoTool(), printed_page=548)
    assert not _shown(ctx)


def test_a_bare_jump_to_the_page_the_user_named_is_shown(book) -> None:
    cap, ctx = _turn(book, "Take me to page 548.")
    res = _call(cap, ctx, ReaderGotoTool(), printed_page=548)
    assert res.metadata["page_label"] == "548" and res.metadata["quote_given"] is False
    assert _shown(ctx)


def test_the_user_named_another_page_than_the_one_reached(book) -> None:
    cap, ctx = _turn(book, "Take me to page 546.")
    _call(cap, ctx, ReaderGotoTool(), printed_page=548)
    assert not _shown(ctx)


# -- B2: the model's own later failed attempt clears an earlier mark ----------


def test_a_failed_quote_after_a_verified_mark_clears_shown(book) -> None:
    cap, ctx = _turn(book, "Show me where it says how vectors add.")
    _call(cap, ctx, ReaderGotoTool(), locator=3, quote=ON_546)
    assert _shown(ctx)
    _call(cap, ctx, ReaderGotoTool(), locator=5, quote="Vectors add tip to tail P(E|F)")
    assert not _shown(ctx)
    # A later verified attempt sets it again.
    _call(cap, ctx, ReaderGotoTool(), locator=5, quote=ON_548)
    assert _shown(ctx)


def test_a_failed_quote_before_a_verified_mark_leaves_it_shown(book) -> None:
    cap, ctx = _turn(book, "Show me where it says how vectors add.")
    _call(cap, ctx, ReaderGotoTool(), locator=5, quote="Vectors add tip to tail P(E|F)")
    assert not _shown(ctx)
    _call(cap, ctx, ReaderGotoTool(), locator=3, quote=ON_546)
    assert _shown(ctx)


def test_a_refused_annotation_clears_shown_too(book) -> None:
    cap, ctx = _turn(book, "Mark where it says how vectors add.")
    _call(cap, ctx, ReaderGotoTool(), locator=3, quote=ON_546)
    res = _call(cap, ctx, ReaderAnnotateTool(), locator=5, quote="not in the document")
    assert res.success is False and not _shown(ctx)


def test_a_bare_jump_after_a_verified_mark_keeps_it(book) -> None:
    cap, ctx = _turn(book, "Show me where it says how vectors add.")
    _call(cap, ctx, ReaderGotoTool(), locator=3, quote=ON_546)
    _call(cap, ctx, ReaderGotoTool(), locator=4)  # no quote: not an attempt at a passage
    assert _shown(ctx)


def _intent(ctx, reply) -> None:
    async def done():
        return reply

    async def start():
        task = asyncio.ensure_future(done())
        await task
        return task

    ctx.extension("reading")[INTENT_TASK_KEY] = asyncio.run(start())


def test_the_finish_guard_redirects_after_the_later_attempt_failed(book, monkeypatch) -> None:
    monkeypatch.setattr(runtime_settings, "lesson_flags", lambda: {"living_document": True})
    cap, ctx = _turn(book, "Show me where it says how vectors add.")
    _intent(ctx, {"request_words": "Show me", "action": "highlight"})
    _call(cap, ctx, ReaderGotoTool(), locator=3, quote=ON_546)
    assert cap.finish_instruction(ctx, "It is on page 3.") == ""
    _call(cap, ctx, ReaderGotoTool(), locator=5, quote="Vectors add tip to tail P(E|F)")
    redirect = cap.finish_instruction(ctx, "It is on page 3.")
    assert redirect.startswith("Your reply above was withdrawn") and "reader_goto" in redirect
    # A card from the earlier mark is attached: the redirect does not deny it.
    assert "nothing has been marked" not in redirect
    assert "your last attempt to mark the passage did not verify" in redirect
    assert cap.finish_instruction(ctx, "It is on page 3.") == ""  # once per turn


def test_the_follow_through_and_ledger_after_a_cleared_mark(book, monkeypatch) -> None:
    monkeypatch.setattr(runtime_settings, "lesson_flags", lambda: {"living_document": True})
    cap, ctx = _turn(book, "Show me where it says how vectors add.")
    _call(cap, ctx, ReaderGotoTool(), locator=3, quote=ON_546)
    _call(cap, ctx, ReaderGotoTool(), locator=5, quote="Vectors add tip to tail P(E|F)")
    calls: list[tuple[str, dict]] = []
    replies = [{"request_words": "Show me", "action": "highlight"}, {"locator": 3, "quote": ON_546}]

    async def provider(messages, schema):
        return replies.pop(0)

    async def dispatch(name, args):
        calls.append((name, args))
        res = await ReaderGotoTool().execute(**cap.augment_kwargs(name, args, ctx))
        return res.metadata

    asyncio.run(
        cap.post_loop(
            ctx,
            None,
            result={"completed": True, "response": "Vectors add by the triangle law."},
            call_function=provider,
            dispatch_tool=dispatch,
        )
    )
    # Not shown any more, so the follow-through ran and marked the passage.
    assert [name for name, _ in calls] == ["reader_goto"] and _shown(ctx)
    ledger = ctx.extension("reading")["ledger"]
    assert [(row["verified"], row["origin"]) for row in ledger["actions"]] == [
        (True, "model"),
        (False, "model"),
        (True, "followthrough"),
    ]


def test_the_redirect_says_nothing_was_shown_when_nothing_was(book, monkeypatch) -> None:
    monkeypatch.setattr(runtime_settings, "lesson_flags", lambda: {"living_document": True})
    cap, ctx = _turn(book, "Show me where it says how vectors add.")
    _intent(ctx, {"request_words": "Show me", "action": "highlight"})
    _call(cap, ctx, ReaderGotoTool(), locator=5, quote="Vectors add tip to tail P(E|F)")
    redirect = cap.finish_instruction(ctx, "It is on page 3.")
    assert "nothing has been marked yet" in redirect and "last attempt" not in redirect


# -- the default emphasis follows the turn's own finished intent ---------------

UNDERLINE = {"request_words": "Underline the sentence", "action": "underline"}


def _pending(ctx) -> asyncio.AbstractEventLoop:
    """An intent call still running: a future nobody has resolved."""
    loop = asyncio.new_event_loop()
    ctx.extension("reading")[INTENT_TASK_KEY] = loop.create_future()
    return loop


def test_an_unstated_emphasis_follows_a_finished_underline_intent(book) -> None:
    cap, ctx = _turn(book, "Underline the sentence about how vectors add.")
    _intent(ctx, UNDERLINE)
    goto = _call(cap, ctx, ReaderGotoTool(), locator=3, quote=ON_546)
    assert goto.metadata["emphasis"] == "underline"
    assert "Underlined, as the user asked." in goto.content
    mark = _call(cap, ctx, ReaderAnnotateTool(), locator=5, quote=ON_548)
    assert mark.metadata["emphasis"] == "underline" and mark.metadata["annotation"]["kind"] == (
        "underline"
    )
    assert "Underlined, as the user asked." in mark.content
    rows = ctx.extension("reading")["tool_binding"]["reader_actions"]
    assert [row["emphasis"] for row in rows] == ["underline", "underline"]


def test_an_intent_still_running_leaves_the_default(book) -> None:
    cap, ctx = _turn(book, "Underline the sentence about how vectors add.")
    loop = _pending(ctx)
    try:
        goto = _call(cap, ctx, ReaderGotoTool(), locator=3, quote=ON_546)
    finally:
        loop.close()
    assert goto.metadata["emphasis"] == "highlight" and "as the user asked" not in goto.content


@pytest.mark.parametrize(
    "reply",
    [
        {"request_words": "Show me", "action": "highlight"},
        {"request_words": "Mark it", "action": "annotate"},
        {"request_words": "", "action": "none"},
        # The words are not in the message, so the action is dropped.
        {"request_words": "underline it twice", "action": "underline"},
    ],
    ids=["highlight", "annotate", "none", "dropped"],
)
def test_other_intents_leave_the_default(book, reply) -> None:
    cap, ctx = _turn(book, "Show me the sentence about how vectors add. Mark it.")
    _intent(ctx, reply)
    goto = _call(cap, ctx, ReaderGotoTool(), locator=3, quote=ON_546)
    assert goto.metadata["emphasis"] == "highlight"


@pytest.mark.parametrize("given", ["highlight", "outline"])
def test_an_explicit_emphasis_always_wins(book, given) -> None:
    cap, ctx = _turn(book, "Underline the sentence about how vectors add.")
    _intent(ctx, UNDERLINE)
    goto = _call(cap, ctx, ReaderGotoTool(), locator=3, quote=ON_546, emphasis=given)
    assert goto.metadata["emphasis"] == given and "as the user asked" not in goto.content
    mark = _call(cap, ctx, ReaderAnnotateTool(), locator=5, quote=ON_548, emphasis="highlight")
    assert mark.metadata["emphasis"] == "highlight"
