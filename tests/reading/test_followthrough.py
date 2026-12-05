"""Document follow-through: post-loop reader action with a stubbed provider."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

import pytest

from deeptutor.capabilities.reading import MATERIAL_ID_KEY, MATERIAL_KWARG, ReadingCapability
from deeptutor.capabilities.reading._tool_base import (
    BINDING_KWARG,
    ORIGIN_KWARG,
    READ_LOCATORS_KEY,
    SHOWN_KEY,
)
from deeptutor.capabilities.reading.capability import MODE_KEY
from deeptutor.capabilities.reading.tools import ReaderGotoTool, ReadMaterialTool
from deeptutor.core.context import UnifiedContext
from deeptutor.reading import attachments as att
from deeptutor.services.config import runtime_settings
from deeptutor.services.path_service import PathService
from deeptutor.services.storage import get_attachment_store

pymupdf = pytest.importorskip("pymupdf")

PAGES = [
    "Chapter one. Sequence models process tokens one at a time.",
    "Chapter two. Transformers use scaled dot-product attention over all tokens.",
]
GOOD = "Transformers use scaled dot-product attention over all tokens."


def _pdf() -> bytes:
    doc = pymupdf.open()
    for body in PAGES:
        doc.new_page().insert_textbox(pymupdf.Rect(50, 50, 545, 780), body, fontsize=11)
    data = doc.tobytes()
    doc.close()
    return data


@pytest.fixture
def mid(monkeypatch, tmp_path: Path) -> str:
    monkeypatch.setenv("DEEPTUTOR_HOME", str(tmp_path))
    PathService.reset_instance()
    asyncio.run(
        get_attachment_store().put(
            session_id="s1", attachment_id="a1", filename="paper.pdf", data=_pdf()
        )
    )
    material_id = asyncio.run(att.ingest_chat_attachment("s1", "a1")).material_id
    yield material_id
    PathService.reset_instance()


def _flag(monkeypatch, value: bool) -> None:
    monkeypatch.setattr(runtime_settings, "lesson_flags", lambda: {"living_document": value})


class _Provider:
    """Stub for the pipeline's forced single-function call."""

    def __init__(self, *replies: Any) -> None:
        self.replies = list(replies)
        self.calls: list[list[dict[str, Any]]] = []

    async def __call__(self, messages, schema):
        self.calls.append((schema["function"]["name"], messages))
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


class _Dispatch:
    """Runs the real reader tool, as the pipeline's dispatcher would."""

    def __init__(self, material_id: str, binding: dict[str, Any]) -> None:
        self.material_id = material_id
        self.binding = binding
        self.calls: list[tuple[str, dict[str, Any]]] = []

    async def __call__(self, name, args):
        self.calls.append((name, args))
        assert name == "reader_goto"
        res = await ReaderGotoTool().execute(
            **args, **{MATERIAL_KWARG: self.material_id, BINDING_KWARG: self.binding}
        )
        return res.metadata


def _context(material_id: str, message: str = "Show me where it explains attention.", **meta):
    ctx = UnifiedContext(
        session_id="s1", user_message=message, metadata={MATERIAL_ID_KEY: material_id, **meta}
    )
    binding = ctx.extension("reading").setdefault("tool_binding", {"material_id": material_id})
    return ctx, binding


def _run(ctx, provider, dispatch, *, completed: bool = True) -> None:
    asyncio.run(
        ReadingCapability().post_loop(
            ctx,
            None,
            result={"completed": completed, "response": "Attention is explained on page 2."},
            call_function=provider,
            dispatch_tool=dispatch,
        )
    )


def test_none_shows_nothing(mid, monkeypatch) -> None:
    _flag(monkeypatch, True)
    ctx, binding = _context(mid, "What is attention?")
    provider, dispatch = _Provider({"request_words": "", "action": "none"}), _Dispatch(mid, binding)
    _run(ctx, provider, dispatch)
    assert len(provider.calls) == 1 and dispatch.calls == []
    assert ctx.extension("reading")["followthrough"]["action"] == "none"


def test_goto_verified_runs_the_real_tool_with_origin(mid, monkeypatch) -> None:
    _flag(monkeypatch, True)
    ctx, binding = _context(mid)
    provider = _Provider(
        {"request_words": "Show me", "action": "highlight"}, {"locator": 2, "quote": GOOD}
    )
    dispatch = _Dispatch(mid, binding)
    _run(ctx, provider, dispatch)
    ((name, args),) = dispatch.calls
    assert args[ORIGIN_KWARG] == "followthrough" and args["locator"] == 2
    outcome = ctx.extension("reading")["followthrough"]
    assert outcome == {"action": "highlight", "attempts": 1, "verified": True, "locator": 2}
    assert "emphasis" not in args
    assert binding[SHOWN_KEY] is True


def test_an_ordinary_teaching_question_can_surface_book_evidence(mid, monkeypatch) -> None:
    _flag(monkeypatch, True)
    ctx, binding = _context(mid, "Help me understand how the model focuses on the right words.")
    ctx.conversation_history = [
        {"role": "user", "content": "I'm studying the chapter on attention in this book."},
        {"role": "assistant", "content": "We started with sequence models."},
    ]
    provider = _Provider(
        {
            "request_words": "understand how the model focuses",
            "action": "teach",
            "search_query": "scaled dot-product attention",
        },
        {"locator": 2, "quote": GOOD, "presentation": "workspace"},
    )
    dispatch = _Dispatch(mid, binding)
    _run(ctx, provider, dispatch)
    assert "studying the chapter on attention" in provider.calls[0][1][-1]["content"]
    assert GOOD in provider.calls[1][1][-1]["content"]
    ((name, args),) = dispatch.calls
    assert name == "reader_goto" and args["presentation"] == "peek"
    assert ctx.extension("reading")["followthrough"] == {
        "action": "teach",
        "attempts": 1,
        "verified": True,
        "locator": 2,
    }


def test_teaching_can_continue_without_a_passage_when_none_is_useful(mid, monkeypatch) -> None:
    _flag(monkeypatch, True)
    ctx, binding = _context(mid, "Can you explain the next step?")
    provider = _Provider(
        {"action": "teach", "request_words": "explain the next step", "search_query": "attention"},
        {"locator": 0, "quote": ""},
    )
    dispatch = _Dispatch(mid, binding)
    _run(ctx, provider, dispatch)
    assert len(provider.calls) == 2 and dispatch.calls == []
    assert ctx.extension("reading")["followthrough"] == {"action": "none", "attempts": 1}


def test_origin_and_shown_are_recorded_by_the_tool(mid) -> None:
    binding: dict[str, Any] = {"material_id": mid}
    res = asyncio.run(
        ReaderGotoTool().execute(
            **{MATERIAL_KWARG: mid, BINDING_KWARG: binding, ORIGIN_KWARG: "followthrough"},
            locator=2,
            quote=GOOD,
        )
    )
    assert res.metadata["origin"] == "followthrough" and binding[SHOWN_KEY] is True
    asyncio.run(
        ReadMaterialTool().execute(**{MATERIAL_KWARG: mid, BINDING_KWARG: binding}, locators="1-2")
    )
    assert binding[READ_LOCATORS_KEY] == [1, 2]


def test_unverified_quote_is_retried_once_with_the_verifier_message(mid, monkeypatch) -> None:
    _flag(monkeypatch, True)
    ctx, binding = _context(mid)
    provider = _Provider(
        {"request_words": "Show me", "action": "highlight"},
        {"locator": 2, "quote": "Transformers attend to everything…"},
        {"locator": 2, "quote": GOOD},
    )
    dispatch = _Dispatch(mid, binding)
    _run(ctx, provider, dispatch)
    assert len(provider.calls) == 3
    assert "does not appear verbatim" in provider.calls[2][1][-1]["content"]
    assert len(dispatch.calls) == 1
    assert ctx.extension("reading")["followthrough"]["attempts"] == 2


def test_still_unverified_after_retry_shows_nothing(mid, monkeypatch) -> None:
    _flag(monkeypatch, True)
    ctx, binding = _context(mid)
    bad = {"locator": 2, "quote": "not in the document"}
    provider, dispatch = (
        _Provider({"request_words": "Show me", "action": "highlight"}, bad, bad),
        _Dispatch(mid, binding),
    )
    _run(ctx, provider, dispatch)
    assert dispatch.calls == [] and SHOWN_KEY not in binding
    assert ctx.extension("reading")["followthrough"]["action"] == "unverified"


@pytest.mark.parametrize(
    "meta",
    [{MODE_KEY: True}, {"reading_workspace_id": "w1"}],
    ids=["immersive", "workspace"],
)
def test_reader_mode_is_skipped(mid, monkeypatch, meta) -> None:
    _flag(monkeypatch, True)
    ctx, binding = _context(mid, **meta)
    provider = _Provider()
    _run(ctx, provider, _Dispatch(mid, binding))
    assert provider.calls == []


def test_flag_off_skips(mid, monkeypatch) -> None:
    _flag(monkeypatch, False)
    ctx, binding = _context(mid)
    provider = _Provider()
    _run(ctx, provider, _Dispatch(mid, binding))
    assert provider.calls == []


def test_reader_action_already_happened_skips(mid, monkeypatch) -> None:
    _flag(monkeypatch, True)
    ctx, binding = _context(mid)
    binding[SHOWN_KEY] = True
    provider = _Provider()
    _run(ctx, provider, _Dispatch(mid, binding))
    assert provider.calls == []


def test_incomplete_turn_skips(mid, monkeypatch) -> None:
    _flag(monkeypatch, True)
    ctx, binding = _context(mid)
    provider = _Provider()
    _run(ctx, provider, _Dispatch(mid, binding), completed=False)
    assert provider.calls == []


def test_provider_error_is_swallowed(mid, monkeypatch) -> None:
    _flag(monkeypatch, True)
    ctx, binding = _context(mid)
    provider, dispatch = _Provider(RuntimeError("provider down")), _Dispatch(mid, binding)
    _run(ctx, provider, dispatch)  # must not raise
    assert dispatch.calls == [] and "followthrough" not in ctx.extension("reading")


def test_context_holds_the_pages_the_turn_read(mid, monkeypatch) -> None:
    _flag(monkeypatch, True)
    ctx, binding = _context(mid)
    binding[READ_LOCATORS_KEY] = [2]
    provider = _Provider(
        {"request_words": "Show me", "action": "highlight"}, {"locator": 2, "quote": GOOD}
    )
    _run(ctx, provider, _Dispatch(mid, binding))
    (intent_name, intent), (passage_name, passage) = provider.calls
    assert intent_name == "document_request" and passage_name == "document_passage"
    assert "Latest user message:\nShow me where it explains attention." in intent[-1]["content"]
    assert "Assistant's answer:" not in intent[-1]["content"]
    assert "--- page 2 ---" not in intent[-1]["content"]
    user = passage[-1]["content"]
    assert "--- page 2 ---" in user and "--- page 1 ---" not in user
    assert "Show me where it explains attention." in user


def test_underline_is_its_own_action(mid, monkeypatch) -> None:
    _flag(monkeypatch, True)
    ctx, binding = _context(mid, "Underline where it explains attention.")
    provider = _Provider(
        {"request_words": "Underline", "action": "underline"}, {"locator": 2, "quote": GOOD}
    )
    dispatch = _Dispatch(mid, binding)
    _run(ctx, provider, dispatch)
    ((_, args),) = dispatch.calls
    assert args["emphasis"] == "underline"


def test_action_without_its_words_in_the_message_is_dropped(mid, monkeypatch) -> None:
    _flag(monkeypatch, True)
    ctx, binding = _context(mid, "What is attention?")
    provider = _Provider({"request_words": "highlight it", "action": "highlight"})
    dispatch = _Dispatch(mid, binding)
    _run(ctx, provider, dispatch)
    assert len(provider.calls) == 1 and dispatch.calls == []
    assert ctx.extension("reading")["followthrough"]["action"] == "none"


# -- evidence before explanation: the early intent call and the finish guard --

SHOW = {"request_words": "Show me", "action": "highlight"}
WITHDRAWN = "Your reply above was withdrawn and the user has not seen it as the answer."


class _Hanging:
    """An intent call that never comes back on its own."""

    def __init__(self) -> None:
        self.calls = 0

    async def __call__(self, messages, schema):
        self.calls += 1
        await asyncio.Event().wait()


def _started(ctx, provider) -> ReadingCapability:
    cap = ReadingCapability()
    cap.loop_starting(ctx, call_function=provider)
    return cap


async def _settle() -> None:
    for _ in range(3):
        await asyncio.sleep(0)


def test_finish_guard_asks_for_book_evidence_on_a_teaching_followup(mid, monkeypatch) -> None:
    _flag(monkeypatch, True)
    ctx, _ = _context(mid, "Let's keep going.")
    ctx.conversation_history = [
        {"role": "user", "content": "Teach me the book's chapter on attention."},
    ]

    async def scenario():
        provider = _Provider(
            {"action": "teach", "request_words": "keep going", "search_query": "attention"}
        )
        cap = _started(ctx, provider)
        await _settle()
        assert "chapter on attention" in provider.calls[0][1][-1]["content"]
        instruction = cap.finish_instruction(ctx, "Attention selects relevant words.")
        assert "reader_goto" in instruction
        assert "teach" in instruction.lower()
        assert cap.finish_instruction(ctx, "Here is a second explanation.") == ""

    asyncio.run(scenario())


def test_finish_guard_redirects_once_when_nothing_was_shown(mid, monkeypatch) -> None:
    _flag(monkeypatch, True)
    ctx, _ = _context(mid)

    async def scenario():
        cap = _started(ctx, _Provider(SHOW))
        await _settle()
        assert cap.finish_instruction(ctx, "") == ""
        first = cap.finish_instruction(ctx, "The document does not define it.")
        second = cap.finish_instruction(ctx, "The document does not define it.")
        return first, second

    first, second = asyncio.run(scenario())
    assert first.startswith(WITHDRAWN)
    assert "reader_goto" in first and "search_material" in first
    assert "underline" not in first and "reader_annotate" not in first
    assert second == ""
    assert ctx.extension("reading")["redirected"] is True


@pytest.mark.parametrize(
    ("message", "intent", "wording"),
    [
        (
            "Underline it.",
            {"request_words": "Underline", "action": "underline"},
            'emphasis "underline"',
        ),
        ("Mark it for me.", {"request_words": "Mark it", "action": "annotate"}, "reader_annotate"),
    ],
    ids=["underline", "annotate"],
)
def test_finish_guard_wording_follows_the_action(
    mid, monkeypatch, message, intent, wording
) -> None:
    _flag(monkeypatch, True)
    ctx, _ = _context(mid, message)

    async def scenario():
        cap = _started(ctx, _Provider(intent))
        await _settle()
        return cap.finish_instruction(ctx, "An answer.")

    text = asyncio.run(scenario())
    assert text.startswith(WITHDRAWN) and wording in text


def _guard_after(ctx, provider) -> str:
    async def scenario():
        cap = _started(ctx, provider)
        await _settle()
        text = cap.finish_instruction(ctx, "An answer.")
        task = ctx.extension("reading").get("intent_task")
        if task is not None and not task.done():
            task.cancel()
        return text

    return asyncio.run(scenario())


def test_finish_guard_is_silent_without_a_known_request(mid, monkeypatch) -> None:
    _flag(monkeypatch, True)
    ctx, _ = _context(mid)
    assert _guard_after(ctx, _Hanging()) == ""  # still in flight
    ctx, _ = _context(mid)
    assert _guard_after(ctx, _Provider(RuntimeError("provider down"))) == ""
    ctx, _ = _context(mid, "What is attention?")
    assert _guard_after(ctx, _Provider({"request_words": "", "action": "none"})) == ""
    assert "redirected" not in ctx.extension("reading")


def test_finish_guard_is_silent_once_a_passage_was_shown(mid, monkeypatch) -> None:
    _flag(monkeypatch, True)
    ctx, binding = _context(mid)
    binding[SHOWN_KEY] = True
    assert _guard_after(ctx, _Provider(SHOW)) == ""


@pytest.mark.parametrize(
    "meta",
    [{MODE_KEY: True}, {"reading_workspace_id": "w1"}],
    ids=["immersive", "workspace"],
)
def test_finish_guard_is_chat_only(mid, monkeypatch, meta) -> None:
    _flag(monkeypatch, True)
    ctx, _ = _context(mid, **meta)
    provider = _Provider(SHOW)
    assert _guard_after(ctx, provider) == ""
    assert provider.calls == [] and "intent_task" not in ctx.extension("reading")


def test_finish_guard_is_off_with_the_flag(mid, monkeypatch) -> None:
    _flag(monkeypatch, False)
    ctx, _ = _context(mid)
    provider = _Provider(SHOW)
    assert _guard_after(ctx, provider) == ""
    assert provider.calls == []


def test_follow_through_reuses_a_precomputed_intent(mid) -> None:
    from deeptutor.capabilities.reading.followthrough import follow_through

    ctx, binding = _context(mid)
    provider = _Provider({"locator": 2, "quote": GOOD})
    outcome = asyncio.run(
        follow_through(
            ctx,
            material_id=mid,
            answer="",
            contents="",
            call_function=provider,
            dispatch_tool=_Dispatch(mid, binding),
            intent=SHOW,
        )
    )
    assert [name for name, _ in provider.calls] == ["document_passage"]
    assert outcome["verified"] is True


def _post_loop_after_start(ctx, binding, provider, *, completed: bool = True):
    async def scenario():
        cap = _started(ctx, provider)
        await cap.post_loop(
            ctx,
            None,
            result={"completed": completed, "response": "Attention is explained on page 2."},
            call_function=provider,
            dispatch_tool=_Dispatch(ctx.metadata[MATERIAL_ID_KEY], binding),
        )
        await _settle()
        return ctx.extension("reading")["intent_task"]

    return asyncio.run(scenario())


def test_post_loop_awaits_the_early_intent_and_asks_once(mid, monkeypatch) -> None:
    _flag(monkeypatch, True)
    ctx, binding = _context(mid)
    provider = _Provider(SHOW, {"locator": 2, "quote": GOOD})
    _post_loop_after_start(ctx, binding, provider)
    assert [name for name, _ in provider.calls] == ["document_request", "document_passage"]
    assert ctx.extension("reading")["followthrough"]["verified"] is True


def test_post_loop_cancels_an_intent_it_does_not_need(mid, monkeypatch) -> None:
    _flag(monkeypatch, True)
    ctx, binding = _context(mid)
    task = _post_loop_after_start(ctx, binding, _Hanging(), completed=False)
    assert task.cancelled()
    assert ctx.extension("reading")["ledger"]["intent"] == "unknown"


def test_post_loop_asks_again_when_the_early_intent_hangs(mid, monkeypatch) -> None:
    from deeptutor.capabilities.reading import capability as cap_mod

    _flag(monkeypatch, True)
    monkeypatch.setattr(cap_mod, "INTENT_WAIT_SECONDS", 0.01)
    ctx, binding = _context(mid)
    hanging, provider = _Hanging(), _Provider({"request_words": "", "action": "none"})

    async def call(messages, schema):
        return await (hanging if not hanging.calls else provider)(messages, schema)

    task = _post_loop_after_start(ctx, binding, call)
    assert task.cancelled() and len(provider.calls) == 1
    assert ctx.extension("reading")["followthrough"]["action"] == "none"


def test_post_loop_survives_a_failed_early_intent(mid, monkeypatch) -> None:
    _flag(monkeypatch, True)
    ctx, binding = _context(mid)
    provider = _Provider(RuntimeError("provider down"), {"request_words": "", "action": "none"})
    _post_loop_after_start(ctx, binding, provider)  # must not raise
    assert len(provider.calls) == 2  # the follow-through asked again in-line
    assert ctx.extension("reading")["ledger"]["intent"] == "none"


# -- the per-turn action ledger --


def _goto(mid, binding, locator, quote):
    return asyncio.run(
        ReaderGotoTool().execute(
            **{MATERIAL_KWARG: mid, BINDING_KWARG: binding}, locator=locator, quote=quote
        )
    )


def test_ledger_flags_the_same_evidence_shown_twice(mid, monkeypatch) -> None:
    _flag(monkeypatch, True)
    ctx, binding = _context(mid)
    first = _goto(mid, binding, 2, GOOD)
    second = _goto(mid, binding, 2, GOOD)
    other = _goto(mid, binding, 1, "Sequence models process tokens one at a time.")
    assert "repeat" not in first.metadata and second.metadata["repeat"] is True
    assert "repeat" not in other.metadata
    rows = binding["reader_actions"]
    assert [row["repeat"] for row in rows] == [False, True, False]
    assert rows[0]["origin"] == "model" and rows[0]["verified"] is True
    assert rows[0]["evidence"] == first.metadata["anchor"]["id"]
    assert all(GOOD not in str(value) for row in rows for value in row.values())

    _run(ctx, _Provider(), _Dispatch(mid, binding))  # shown already: no follow-through
    ledger = ctx.extension("reading")["ledger"]
    assert ledger["intent"] == "unknown" and ledger["redirected"] is False
    assert ledger["actions"] == rows and ledger["followthrough"] is None


# -- the ledger: what each row holds, and the one event that stores it --------


class _Stream:
    """The turn bus, as far as the ledger uses it."""

    def __init__(self, *, fail: bool = False) -> None:
        self.events: list[tuple[str, str, dict[str, Any]]] = []
        self.fail = fail

    async def progress(self, message, current=0, total=0, source="", stage="", metadata=None):
        if self.fail:
            raise RuntimeError("bus closed")
        self.events.append((message, source, dict(metadata or {})))


def _post(ctx, provider, dispatch, stream, *, completed: bool = True) -> None:
    asyncio.run(
        ReadingCapability().post_loop(
            ctx,
            stream,
            result={"completed": completed, "response": "Attention is explained on page 2."},
            call_function=provider,
            dispatch_tool=dispatch,
        )
    )


def _ledgers(stream: _Stream) -> list[dict[str, Any]]:
    return [meta["reading_turn"] for _, _, meta in stream.events if "reading_turn" in meta]


@pytest.mark.parametrize(
    "path", ["none", "shown", "incomplete", "flag_off", "followthrough_fails", "ledger_fails"]
)
def test_a_chat_turn_emits_its_ledger_exactly_once(mid, monkeypatch, path) -> None:
    from deeptutor.capabilities.reading import capability as cap_mod

    _flag(monkeypatch, path != "flag_off")
    ctx, binding = _context(mid, "What is attention?")
    provider = _Provider({"request_words": "", "action": "none"})
    if path == "shown":
        binding[SHOWN_KEY] = True
    if path == "followthrough_fails":

        async def boom(*_a, **_k):
            raise RuntimeError("follow-through down")

        monkeypatch.setattr(ReadingCapability, "_follow_through", boom)
    if path == "ledger_fails":

        def broken(*_a, **_k):
            raise RuntimeError("ledger down")

        monkeypatch.setattr(cap_mod, "_record_ledger", broken)
    stream = _Stream()
    _post(ctx, provider, _Dispatch(mid, binding), stream, completed=path != "incomplete")
    assert len(stream.events) == 1
    message, source, meta = stream.events[0]
    # Empty and with no call id: stored with the turn, never a row in the answer.
    assert message == "" and source == "immersive_reading" and "call_id" not in meta
    (ledger,) = _ledgers(stream)
    if path == "ledger_fails":
        assert ledger == {"intent": "unknown", "actions": [], "error": True}
    else:
        assert ledger is ctx.extension("reading")["ledger"]


@pytest.mark.parametrize(
    "meta", [{MODE_KEY: True}, {"reading_workspace_id": "w1"}], ids=["immersive", "workspace"]
)
def test_reader_turns_emit_no_ledger_event(mid, monkeypatch, meta) -> None:
    _flag(monkeypatch, True)
    ctx, binding = _context(mid, **meta)
    stream = _Stream()
    _post(ctx, _Provider(), _Dispatch(mid, binding), stream)
    assert stream.events == [] and "ledger" in ctx.extension("reading")


def test_a_failing_bus_never_fails_the_turn(mid, monkeypatch) -> None:
    _flag(monkeypatch, True)
    ctx, binding = _context(mid, "What is attention?")
    provider = _Provider({"request_words": "", "action": "none"})
    _post(ctx, provider, _Dispatch(mid, binding), _Stream(fail=True))  # must not raise
    assert ctx.extension("reading")["ledger"]["intent"] == "none"


def test_ledger_names_what_the_intent_call_answered(mid, monkeypatch) -> None:
    _flag(monkeypatch, True)
    # Asked in-line by the follow-through; the words are not in the message,
    # so the action is dropped, and the ledger says both.
    ctx, binding = _context(mid, "What is attention?")
    stream = _Stream()
    provider = _Provider({"request_words": "highlight it", "action": "highlight"})
    _post(ctx, provider, _Dispatch(mid, binding), stream)
    (ledger,) = _ledgers(stream)
    assert ledger["intent"] == "none" and ledger["intent_action"] == "highlight"
    assert ledger["request_words"] == "highlight it"

    # Asked early, beside the loop.
    ctx, binding = _context(mid)
    _post_loop_after_start(ctx, binding, _Provider(SHOW, {"locator": 2, "quote": GOOD}))
    ledger = ctx.extension("reading")["ledger"]
    assert (ledger["intent"], ledger["intent_action"], ledger["request_words"]) == (
        "highlight",
        "highlight",
        "Show me",
    )


def test_ledger_leaves_the_intent_unknown_when_never_asked(mid, monkeypatch) -> None:
    _flag(monkeypatch, True)
    ctx, binding = _context(mid)
    _post(ctx, _Provider(), _Dispatch(mid, binding), _Stream(), completed=False)
    ledger = ctx.extension("reading")["ledger"]
    assert ledger["intent"] == "unknown"
    assert ledger["intent_action"] is None and ledger["request_words"] is None


def test_action_rows_carry_material_presentation_kind_and_quote_given(mid, monkeypatch) -> None:
    from types import SimpleNamespace

    from deeptutor.capabilities.reading import _tool_base
    from deeptutor.capabilities.reading.tools import CHAT_ATTACHED_KWARG, ReaderAnnotateTool

    structure = SimpleNamespace(
        KIND_LABELS={"statement": "statement"},
        passage_kind=lambda *_a, **_k: "statement",
        section_of=lambda *_a, **_k: None,
    )
    monkeypatch.setattr(_tool_base, "_structure", lambda: structure)
    binding: dict[str, Any] = {"material_id": mid}
    chat = {MATERIAL_KWARG: mid, BINDING_KWARG: binding, CHAT_ATTACHED_KWARG: True}
    asyncio.run(ReaderGotoTool().execute(**chat, locator=2, quote=GOOD))
    asyncio.run(ReaderGotoTool().execute(**chat, locator=1))
    asyncio.run(ReaderAnnotateTool().execute(**chat, locator=2, quote=GOOD))
    goto, bare, mark = binding["reader_actions"]
    assert goto["material_id"] == mid and goto["presentation"] == "peek"
    assert goto["passage_kind"] == "statement" and goto["quote_given"] is True
    assert bare["quote_given"] is False and bare["passage_kind"] is None
    assert mark["action"] == "annotate" and mark["quote_given"] is True
    assert mark["passage_kind"] == "statement"
    # The evidence id is the whole anchor id, and repeat detection still keys on it.
    assert goto["evidence"].startswith(f"{mid}@1#2:")


def test_failed_reader_calls_are_recorded_with_what_they_asked(mid, monkeypatch) -> None:
    from types import SimpleNamespace

    from deeptutor.capabilities.reading._tool_base import _printed_page
    from deeptutor.capabilities.reading.tools import ReaderAnnotateTool, ReaderPresentTool
    import deeptutor.reading as reading

    binding: dict[str, Any] = {"material_id": mid}
    base = {MATERIAL_KWARG: mid, BINDING_KWARG: binding}
    asyncio.run(ReaderGotoTool().execute(**base, locator=1))  # looked at page 1
    far = asyncio.run(ReaderGotoTool().execute(**base, locator=99, quote=GOOD))
    wrong = asyncio.run(ReaderAnnotateTool().execute(**base, locator=2, quote="not in it"))
    odd = asyncio.run(ReaderPresentTool().execute(**base, state="sideways"))
    asyncio.run(ReadMaterialTool().execute(**base, locators="99"))  # not a reader action
    assert not (far.success or wrong.success or odd.success)
    looked, *rows = binding["reader_actions"]
    assert looked["locator"] == 1 and "failed" not in looked
    assert [(row["tool"], row["failed"]) for row in rows] == [
        ("reader_goto", True),
        ("reader_annotate", True),
        ("reader_present", True),
    ]
    assert rows[0]["requested_locator"] == 99 and rows[0]["quote_given"] is True
    assert rows[1]["requested_locator"] == 2 and rows[2]["presentation"] == "sideways"
    assert all(row["material_id"] == mid and row["verified"] is False for row in rows)
    # A refused page was never looked at: it must not steer a printed-page lookup.
    assert all("locator" not in row for row in rows)
    seen: list[Any] = []

    def resolve(_store, _mid, _printed, *, near=None):
        seen.append(near)
        return SimpleNamespace(locator=None, failure=lambda: "no such printed page")

    monkeypatch.setattr(reading, "resolve_printed_page", resolve)
    asyncio.run(_printed_page(object(), mid, {BINDING_KWARG: binding, "printed_page": 5}))
    assert seen == [1]


def test_a_call_with_no_open_material_is_recorded_as_failed() -> None:
    binding: dict[str, Any] = {"material_id": ""}
    res = asyncio.run(ReaderGotoTool().execute(**{BINDING_KWARG: binding}, locator=2))
    assert res.success is False and "No reading material is open" in res.content
    (row,) = binding["reader_actions"]
    assert row["failed"] is True and row["requested_locator"] == 2 and row["material_id"] is None
