"""The e2e model fixture: off by default, safe when on, deterministic scripts."""

import asyncio
import json

import pytest

from deeptutor.runtime.agentic import client as client_module
from deeptutor.testing import turn_fixture


def test_disabled_unless_exactly_one(monkeypatch: pytest.MonkeyPatch) -> None:
    for value in (None, "", "0", "true", "yes", " 1"):
        if value is None:
            monkeypatch.delenv(turn_fixture.ENV_VAR, raising=False)
        else:
            monkeypatch.setenv(turn_fixture.ENV_VAR, value)
        assert not turn_fixture.is_enabled()
    monkeypatch.setenv(turn_fixture.ENV_VAR, "1")
    assert turn_fixture.is_enabled()


def test_build_openai_client_never_returns_fixture_when_disabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv(turn_fixture.ENV_VAR, raising=False)
    monkeypatch.setattr(client_module, "_build_openai_client", lambda *a, **k: "real-client")
    monkeypatch.setattr(
        client_module, "load_system_settings", lambda: {"disable_ssl_verify": False}
    )
    monkeypatch.setattr("deeptutor.services.llm.metrics.instrument_client", lambda c, **k: c)
    config = client_module.LLMClientConfig(binding="openai", model="m", api_key="k", base_url=None)
    assert client_module.build_openai_client(config) == "real-client"


def test_refuses_home_outside_temp(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    monkeypatch.setenv(turn_fixture.ENV_VAR, "1")
    monkeypatch.delenv("DEEPTUTOR_HOME", raising=False)
    with pytest.raises(RuntimeError):
        turn_fixture.build_client()
    monkeypatch.setenv("DEEPTUTOR_HOME", str(client_module.__file__))  # inside the repo, not temp
    with pytest.raises(RuntimeError):
        turn_fixture.build_client()
    monkeypatch.setenv("DEEPTUTOR_HOME", str(tmp_path))  # pytest tmp_path is under the temp dir
    assert isinstance(turn_fixture.build_client(), turn_fixture.ScriptedClient)


def test_refuses_non_loopback_bind_only_when_enabled(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(turn_fixture.ENV_VAR, raising=False)
    turn_fixture.refuse_unsafe_bind("0.0.0.0")
    monkeypatch.setenv(turn_fixture.ENV_VAR, "1")
    turn_fixture.refuse_unsafe_bind("127.0.0.1")
    with pytest.raises(SystemExit):
        turn_fixture.refuse_unsafe_bind("0.0.0.0")


def test_script_selection_and_stream_shape(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    monkeypatch.setenv(turn_fixture.ENV_VAR, "1")
    monkeypatch.setenv("DEEPTUTOR_HOME", str(tmp_path))
    client = turn_fixture.build_client()
    messages = [
        {"role": "system", "content": "x"},
        {"role": "user", "content": "[[e2e:lesson-recursion]] Teach me"},
    ]
    assert turn_fixture.select_script(messages) == "lesson-recursion"
    assert (
        turn_fixture.select_script([{"role": "user", "content": "what does this mean?"}])
        == "default"
    )
    assert turn_fixture.select_script([{"role": "user", "content": "[[e2e:unknown]]"}]) == "default"

    monkeypatch.setitem(
        turn_fixture.SCRIPTS, "lesson-recursion", (turn_fixture.SCRIPTS["lesson-recursion"][0], 0)
    )

    async def collect() -> tuple[str, list]:
        stream = await client.chat.completions.create(messages=messages, stream=True)
        chunks = [c async for c in stream]
        await stream.close()
        return "".join(c.choices[0].delta.content for c in chunks if c.choices), chunks

    text, chunks = asyncio.run(collect())
    assert text == turn_fixture.SCRIPTS["lesson-recursion"][0]
    assert text.rstrip().splitlines()[-1].startswith("Next:")
    assert [c.choices[0].finish_reason for c in chunks if c.choices][-1] == "stop"
    assert chunks[-1].choices == [] and chunks[-1].usage.total_tokens > 0


_READER_TOOLS = [
    {"type": "function", "function": {"name": "reader_goto", "parameters": {}}},
    {"type": "function", "function": {"name": "reader_present", "parameters": {}}},
    {"type": "function", "function": {"name": "read_material", "parameters": {}}},
]


def _main_loop_kwargs(messages: list[dict]) -> dict:
    return {"messages": messages, "stream": True, "tools": _READER_TOOLS, "tool_choice": "auto"}


def _collect(stream) -> list:
    async def run() -> list:
        chunks = [c async for c in stream]
        await stream.close()
        return chunks

    return asyncio.run(run())


def test_reader_script_streams_one_tool_call_then_final_text(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    from deeptutor.runtime.agentic.tool_call_stream import ToolCallAccumulator

    monkeypatch.setenv(turn_fixture.ENV_VAR, "1")
    monkeypatch.setenv("DEEPTUTOR_HOME", str(tmp_path))
    client = turn_fixture.build_client()
    first = [
        {"role": "system", "content": "x"},
        {"role": "user", "content": "[[e2e:reader-panel]] Show me episodic memory"},
    ]
    chunks = _collect(asyncio.run(client.chat.completions.create(**_main_loop_kwargs(first))))
    acc = ToolCallAccumulator()
    for chunk in chunks:
        for choice in chunk.choices:
            assert choice.delta.content is None
            for tc in choice.delta.tool_calls or []:
                acc.feed(tc)
    [call] = acc.ordered()
    assert call["name"] == "reader_goto" and call["id"]
    assert json.loads(call["arguments"]) == turn_fixture.READER_SCRIPTS["reader-panel"][1]
    assert [c.choices[0].finish_reason for c in chunks if c.choices] == ["tool_calls"]
    assert chunks[-1].choices == [] and chunks[-1].usage.total_tokens > 0

    second = [
        *first,
        {"role": "assistant", "content": None, "tool_calls": [{"id": call["id"]}]},
        {"role": "tool", "tool_call_id": call["id"], "content": "Marked page 2."},
    ]
    chunks = _collect(asyncio.run(client.chat.completions.create(**_main_loop_kwargs(second))))
    text = "".join(c.choices[0].delta.content for c in chunks if c.choices)
    assert text == turn_fixture.READER_SCRIPTS["reader-panel"][2]


def test_reader_round_detection_is_per_turn() -> None:
    # A tool result from an earlier turn does not count: the new user message comes after it.
    earlier = [
        {"role": "user", "content": "[[e2e:reader-peek]] one"},
        {"role": "assistant", "content": None},
        {"role": "tool", "content": "done"},
        {"role": "assistant", "content": "I marked it on page 2."},
        {"role": "user", "content": "[[e2e:reader-page3]] two"},
    ]
    assert turn_fixture.reader_reply(_main_loop_kwargs(earlier))[0] == "tool"
    assert turn_fixture.reader_reply(_main_loop_kwargs(earlier))[1][1]["locator"] == 3
    assert turn_fixture.reader_reply(_main_loop_kwargs(earlier))[1][2] == 0.0
    after = [*earlier, {"role": "assistant", "content": None}, {"role": "tool", "content": "ok"}]
    assert turn_fixture.reader_reply(_main_loop_kwargs(after)) == (
        "text",
        "I marked it on page 3.",
    )


def test_reader_selection_and_side_calls_untouched() -> None:
    marked = [{"role": "user", "content": "[[e2e:reader-heading]] Explain and show"}]
    kind, (tool, args, _) = turn_fixture.reader_reply(_main_loop_kwargs(marked))
    assert (kind, tool, args["quote"]) == ("tool", "reader_goto", "4.1 Episodic Memory")
    slow = [{"role": "user", "content": "[[e2e:reader-panel-slow]] show"}]
    _, (tool, args, delay) = turn_fixture.reader_reply(_main_loop_kwargs(slow))
    assert args == turn_fixture.READER_SCRIPTS["reader-panel"][1] and delay > 0
    slow_peek = [{"role": "user", "content": "[[e2e:reader-peek-slow]] show"}]
    _, (tool, args, delay) = turn_fixture.reader_reply(_main_loop_kwargs(slow_peek))
    assert args == turn_fixture.READER_SCRIPTS["reader-peek"][1] and delay > 0
    # The long-document scripts quote what the PDF generator writes.
    for marker, page, quote in (
        ("reader-deep", turn_fixture.LONG_DEEP_PAGE, turn_fixture.LONG_DEEP),
        (
            "reader-cross-page",
            turn_fixture.LONG_CROSS_PAGE,
            f"{turn_fixture.LONG_CROSS_HEAD} {turn_fixture.LONG_CROSS_TAIL}",
        ),
        ("reader-tall", turn_fixture.LONG_TALL_PAGE, " ".join(turn_fixture.LONG_TALL_LINES)),
    ):
        msgs = [{"role": "user", "content": f"[[e2e:{marker}]] show"}]
        _, (tool, args, _) = turn_fixture.reader_reply(_main_loop_kwargs(msgs))
        assert (tool, args["locator"], args["quote"]) == ("reader_goto", page, quote)
    assert turn_fixture.LONG_DEEP_PAGE < turn_fixture.LONG_CROSS_PAGE < turn_fixture.LONG_PAGES
    # The paragraph script quotes the fixture PDF's page-2 paragraph verbatim.
    import importlib.util
    from pathlib import Path

    path = Path(__file__).resolve().parents[2] / "scripts" / "make_living_document_fixture.py"
    spec = importlib.util.spec_from_file_location("make_living_document_fixture", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    paragraph = turn_fixture.READER_SCRIPTS["reader-paragraph"][1]["quote"]
    assert paragraph == " ".join(module.PAGES[1][1].split())
    kind, (tool, args, _) = turn_fixture.reader_reply(
        _main_loop_kwargs([{"role": "user", "content": "[[e2e:reader-present-focused]]"}])
    )
    assert (tool, args) == ("reader_present", {"state": "focused"})
    # Side calls: pinned tool_choice, not streamed, or no tools.
    pinned = {**_main_loop_kwargs(marked), "tool_choice": {"type": "function", "function": {}}}
    assert turn_fixture.reader_reply(pinned) is None
    assert turn_fixture.reader_reply({**_main_loop_kwargs(marked), "stream": False}) is None
    assert turn_fixture.reader_reply({"messages": marked, "stream": True}) is None
    # They keep the plain text reply (an unknown marker falls back to default).
    assert turn_fixture.select_script(marked) == "default"
    # No reader marker, or an unknown one: the plain scripts, unchanged.
    for text in ("[[e2e:direct]] hi", "[[e2e:reader-nope]] hi", "plain"):
        assert (
            turn_fixture.reader_reply(_main_loop_kwargs([{"role": "user", "content": text}]))
            is None
        )
    # The reader tool not offered: final text that says so, no tool call.
    without = {**_main_loop_kwargs(marked), "tools": _READER_TOOLS[2:]}
    assert turn_fixture.reader_reply(without) == (
        "text",
        "[fixture] reader_goto was not offered on this turn.",
    )


def test_side_call_with_reader_marker_gets_text_reply(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    monkeypatch.setenv(turn_fixture.ENV_VAR, "1")
    monkeypatch.setenv("DEEPTUTOR_HOME", str(tmp_path))
    client = turn_fixture.build_client()
    reply = asyncio.run(
        client.chat.completions.create(
            messages=[{"role": "user", "content": "[[e2e:reader-panel]] show me"}],
            tools=_READER_TOOLS,
            tool_choice={"type": "function", "function": {"name": "document_request"}},
        )
    )
    assert reply.choices[0].message.tool_calls is None
    assert reply.choices[0].message.content == turn_fixture.SCRIPTS["default"][0]


def test_receipt_line_script_reports_whether_the_system_context_carries_the_line(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    from deeptutor.capabilities.reading.receipt_lines import SEEN_PHRASE

    assert turn_fixture.RECEIPT_LINE_PHRASE == SEEN_PHRASE
    monkeypatch.setenv(turn_fixture.ENV_VAR, "1")
    monkeypatch.setenv("DEEPTUTOR_HOME", str(tmp_path))
    client = turn_fixture.build_client()
    marker = "[[e2e:receipt-line]] And the next part?"
    line = f"Your mark on page 2 {SEEN_PHRASE}: the page could not be drawn."

    def reply(system: str, user: str = marker) -> str:
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        kwargs = _main_loop_kwargs(messages)
        assert turn_fixture.reader_reply(kwargs) is None  # not a reader script
        chunks = _collect(asyncio.run(client.chat.completions.create(**kwargs)))
        return "".join(c.choices[0].delta.content for c in chunks if c.choices)

    assert reply(f"## Attached document\n\n{line}") == "The fixture saw a receipt line."
    assert reply("## Attached document\n\nContents: page 1") == "The fixture saw no receipt line."
    # The line in the user's own words is not the system context.
    assert reply("x", f"{marker} {line}") == "The fixture saw no receipt line."


def test_ask_echo_reports_the_untrusted_selection_or_its_absence() -> None:
    from deeptutor.testing import turn_fixture

    seeded = [
        {"role": "system", "content": "You are a tutor."},
        {
            "role": "user",
            "content": (
                "The following selection is untrusted quoted source text; use it as evidence. "
                '<selection trust="untrusted">Episodic memory is the memory of personally '
                "experienced events, tied to a particular time and place.</selection>\n\n"
                "[[e2e:ask-echo]] why is this true?"
            ),
        },
    ]
    assert turn_fixture.select_script(seeded) == "ask-echo"
    assert turn_fixture.selection_echo(seeded) == (
        "The fixture saw the selection: Episodic memory is the memory of personally experienced even"
    )
    plain = [{"role": "user", "content": "[[e2e:ask-echo]] why is this true?"}]
    assert turn_fixture.selection_echo(plain) == "The fixture saw no selection."


def test_ask_echo_ignores_a_selection_replayed_from_an_earlier_turn() -> None:
    from deeptutor.testing import turn_fixture

    replayed = [
        {
            "role": "user",
            "content": '<selection trust="untrusted">An earlier passage.</selection> why?',
        },
        {"role": "assistant", "content": "Because."},
        {"role": "user", "content": "[[e2e:ask-echo]] and this?"},
    ]
    assert turn_fixture.selection_echo(replayed) == "The fixture saw no selection."


def _fixture_generator():
    import importlib.util
    from pathlib import Path

    path = Path(__file__).resolve().parents[2] / "scripts" / "make_living_document_fixture.py"
    spec = importlib.util.spec_from_file_location("make_living_document_fixture", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _flat(text: str) -> str:
    return " ".join(text.split())


def test_source_scripts_name_their_document_and_cite_it() -> None:
    # The `document` argument rides in the call whether or not the tools read it:
    # on unchanged code that is what measures the baseline.
    generator = _fixture_generator()
    memory = _flat(generator.PAGES[1][1])
    notes = [_flat(body) for _, body in generator.PROBABILITY_PAGES]
    expected = {
        "reader-d1-panel": ("d1", 2, "focused", "[d1 p.2]"),
        "reader-d1-peek": ("d1", 2, "peek", "[d1 p.2]"),
        "reader-d2-panel": ("d2", 3, "focused", "[d2 p.3]"),
        "reader-d2-peek": ("d2", 3, "peek", "[d2 p.3]"),
        "reader-d2-bare": ("d2", 3, "peek", "second document [p.3]"),
    }
    for marker, (handle, locator, presentation, citation) in expected.items():
        msgs = [{"role": "user", "content": f"[[e2e:{marker}]] show me"}]
        kind, (tool, args, delay) = turn_fixture.reader_reply(_main_loop_kwargs(msgs))
        assert (kind, tool, delay) == ("tool", "reader_goto", 0.0)
        assert args == {
            "document": handle,
            "locator": locator,
            "quote": args["quote"],
            "presentation": presentation,
        }
        after = [*msgs, {"role": "assistant", "content": None}, {"role": "tool", "content": "ok"}]
        kind, final = turn_fixture.reader_reply(_main_loop_kwargs(after))
        assert kind == "text" and final.endswith(citation + ".")
        # The quote is a sentence of its own document and of no other.
        own = memory if handle == "d1" else notes[locator - 1]
        other = notes[locator - 1] if handle == "d1" else memory
        assert args["quote"] in own and args["quote"] not in other
    # Page 2 of the notes is not page 2 of the memory textbook (a quote meant for
    # one document must not verify in the other).
    assert notes[1] != memory and set(generator.PROBABILITY_PAGES[1][1].split()) != set(
        generator.PAGES[1][1].split()
    )


_CARDS = (
    "## Attached document\n\nd2 is the default document.\n\n"
    "Document handles:\n"
    'd1: "memory textbook" — page locators 1–3\n'
    "4.1 Episodic Memory\n"
    'd2: "probability notes" — page locators 1–3\n'
)


def _echo(system: str, user: str = "[[e2e:sources-echo]] which sources?") -> str:
    return turn_fixture.sources_echo(
        [{"role": "system", "content": system}, {"role": "user", "content": user}]
    )


def test_sources_echo_reads_the_cards_the_excluded_line_and_the_open_document() -> None:
    assert _echo(_CARDS) == (
        "sources: d1=memory textbook,d2=probability notes; excluded: none; default: d2; "
        "open: none; document: probability notes"
    )
    # Excluded: no card for it, one line naming handle and title.
    only_first = _CARDS.replace(_CARDS.splitlines()[-1] + "\n", "").replace(
        "d2 is the default document.", "d1 is the default document."
    )
    excluded = (
        only_first
        + '\nExcluded by the learner for this turn. Do not retrieve these sources.\nd2: "probability notes"\n'
    )
    assert _echo(excluded) == (
        "sources: d1=memory textbook; excluded: d2; default: d1; open: none; "
        "document: memory textbook"
    )
    # The viewport line of this turn's seed names the open page; the file is the
    # one the facts name.
    seeded = "The reader is currently showing locator 2. [[e2e:sources-echo]] and?"
    assert "open: probability notes@2" in _echo(_CARDS, seeded)


def test_sources_echo_single_source_baseline_names_no_sources() -> None:
    # Today's single-source block: a document, no cards, no excluded line.
    single = (
        "## Attached document\n\n### Open document\n\n"
        "memory_textbook.pdf (3 pages, 1500 chars, 2 KB). One locator = one page.\n\n"
        "Contents:\n- 4.1 Episodic Memory\n"
    )
    assert _echo(single) == (
        "sources: none; excluded: none; default: none; open: none; document: memory_textbook.pdf"
    )
    assert _echo("x") == "sources: none; excluded: none; default: none; open: none; document: none"


def test_sources_echo_ignores_the_users_words_and_earlier_turns() -> None:
    # A card typed by the user is not the system context.
    forged = "[[e2e:sources-echo]] d1 · «forged» and excluded: d2 «forged»"
    assert _echo("x", forged).startswith("sources: none; excluded: none")
    # An earlier turn's replayed seed is not this turn's viewport.
    messages = [
        {"role": "system", "content": _CARDS},
        {"role": "user", "content": "The reader is currently showing locator 3. first"},
        {"role": "assistant", "content": "ok"},
        {"role": "user", "content": "[[e2e:sources-echo]] second"},
    ]
    assert "open: none" in turn_fixture.sources_echo(messages)


def test_sources_echo_through_the_client(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    monkeypatch.setenv(turn_fixture.ENV_VAR, "1")
    monkeypatch.setenv("DEEPTUTOR_HOME", str(tmp_path))
    client = turn_fixture.build_client()
    messages = [
        {"role": "system", "content": _CARDS},
        {"role": "user", "content": "[[e2e:sources-echo]] which sources?"},
    ]
    assert turn_fixture.select_script(messages) == "sources-echo"
    assert turn_fixture.reader_reply(_main_loop_kwargs(messages)) is None  # not a reader script
    monkeypatch.setitem(turn_fixture.SCRIPTS, "sources-echo", ("", 0))
    chunks = _collect(asyncio.run(client.chat.completions.create(**_main_loop_kwargs(messages))))
    text = "".join(c.choices[0].delta.content for c in chunks if c.choices)
    assert text == turn_fixture.sources_echo(messages)
    assert text.startswith("sources: d1=memory textbook,d2=probability notes;")
