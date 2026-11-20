"""The e2e model fixture: off by default, safe when on, deterministic scripts."""

import asyncio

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
