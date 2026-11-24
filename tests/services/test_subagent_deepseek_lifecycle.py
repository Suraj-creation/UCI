"""Exercise the DeepSeek SDK lifecycle without an installed SDK or provider."""

import asyncio
import json
import os
from pathlib import Path
import sys
from textwrap import dedent

import pytest

from deeptutor.services import auth
from deeptutor.services.subagent import deepseek_harness
from deeptutor.services.subagent.config import BackendConfig
from deeptutor.services.subagent.process_tree import StopNotConfirmed


@pytest.fixture
def fake_sdk(monkeypatch, tmp_path):
    package_dir = tmp_path / "sdk"
    package_dir.mkdir()
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (package_dir / "deepseek_harness.py").write_text(
        dedent(r"""
            import json
            import os
            from pathlib import Path
            import sys
            import time
            from types import SimpleNamespace

            class DeepSeekHarness:
                def __init__(self, **options):
                    self.options = options

                def __enter__(self):
                    return self

                def __exit__(self, *args):
                    pass

                def run(self, prompt, *, session_id, on_notification):
                    workspace = Path(self.options["cwd"])
                    (workspace / "observed.json").write_text(json.dumps({
                        "pid": os.getpid(),
                        "argv": sys.argv,
                        "options": self.options,
                        "session_id": session_id,
                        "prompt": prompt[:4096],
                    }), encoding="utf-8")
                    if os.getpid() != int(os.environ["AVEN_TEST_PARENT_PID"]):
                        os.write(1, b"SDK wrote unrelated stdout\n")
                    on_notification(SimpleNamespace(
                        method="session.event",
                        payload={"event": {"type": "assistant/chunk", "data": {
                            "step": 1, "chunk": {"type": "text-delta", "text": "First delta"}
                        }}},
                    ))
                    if prompt == "wait for cancellation":
                        deadline = time.monotonic() + 10
                        while not (workspace / "release").exists() and time.monotonic() < deadline:
                            time.sleep(0.02)
                    return SimpleNamespace(
                        session_id=session_id,
                        final_response="Completed answer",
                        finish_reason="completed",
                    )
        """),
        encoding="utf-8",
    )
    monkeypatch.setattr(auth, "AUTH_ENABLED", False)
    monkeypatch.syspath_prepend(str(package_dir))
    monkeypatch.setenv("PYTHONPATH", str(package_dir))
    monkeypatch.setenv("DSH_HOME", str(tmp_path / "dsh"))
    monkeypatch.setenv("AVEN_TEST_PARENT_PID", str(os.getpid()))
    previous = sys.modules.pop("deepseek_harness", None)
    try:
        yield workspace
    finally:
        sys.modules.pop("deepseek_harness", None)
        if previous is not None:
            sys.modules["deepseek_harness"] = previous


@pytest.mark.asyncio
async def test_sdk_runs_in_child_and_preserves_resume_and_event_mapping(fake_sdk):
    events = []

    async def on_event(event):
        events.append(event)

    result = await deepseek_harness.DeepSeekHarnessBackend().consult(
        "private follow-up",
        on_event=on_event,
        cwd=str(fake_sdk),
        session_id="private-session-id",
        config=BackendConfig(model="deepseek-v4", effort="high", system_prompt="first turn only"),
        images=["private attachment.png"],
    )

    assert result.success, result.error
    assert result.session_id == "private-session-id"
    assert result.final_text == "Completed answer"
    assert [(event.kind, event.text) for event in events] == [("text", "First delta")]
    assert events[0].meta["merge_id"] == "deepseek:text:1"
    observed = json.loads((fake_sdk / "observed.json").read_text(encoding="utf-8"))
    assert observed["pid"] != os.getpid()
    assert observed["prompt"] == (
        "private follow-up\n\nAttached local files:\n- private attachment.png"
    )
    assert observed["session_id"] == "private-session-id"
    assert observed["options"] == {
        "cwd": str(fake_sdk),
        "dsh_home": str(fake_sdk.parent / "dsh"),
        "profile": "sdk",
        "model": "deepseek-v4",
        "reasoning_effort": "high",
    }
    for secret in ("private follow-up", "private-session-id", "private attachment.png"):
        assert all(secret not in argument for argument in observed["argv"])
    assert not Path(observed["argv"][-1]).exists()


@pytest.mark.asyncio
async def test_sdk_cancellation_closes_the_running_worker(fake_sdk):
    import psutil

    streaming = asyncio.Event()

    async def on_event(event):
        if event.kind == "text":
            streaming.set()

    task = asyncio.create_task(
        deepseek_harness.DeepSeekHarnessBackend().consult(
            "wait for cancellation", on_event=on_event, cwd=str(fake_sdk)
        )
    )
    try:
        await asyncio.wait_for(streaming.wait(), timeout=8)
        observed = json.loads((fake_sdk / "observed.json").read_text(encoding="utf-8"))
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await asyncio.wait_for(task, timeout=5)
        worker_pid = observed["pid"]
        assert worker_pid != os.getpid()
        assert not psutil.pid_exists(worker_pid)
        assert not Path(observed["argv"][-1]).exists()
    finally:
        # The original in-process implementation leaves its thread running.
        (fake_sdk / "release").touch()
        if not task.done():
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)


@pytest.mark.asyncio
async def test_sdk_surfaces_unconfirmed_stop_without_retry(fake_sdk, monkeypatch):
    commands = []
    events = []

    async def uncertain_stream(cmd, *, cwd=None):
        commands.append(cmd)
        try:
            yield (
                "stdout",
                json.dumps(
                    {
                        "type": "result",
                        "session_id": "private-session-id",
                        "final_response": "Unconfirmed answer",
                        "finish_reason": "completed",
                    }
                ),
            )
            yield "exit", "0"
        finally:
            raise StopNotConfirmed()

    async def on_event(event):
        events.append(event)

    monkeypatch.setattr(deepseek_harness, "stream_process_lines", uncertain_stream)
    result = await deepseek_harness.DeepSeekHarnessBackend().consult(
        "private question", on_event=on_event, cwd=str(fake_sdk)
    )

    assert result.success is False
    assert result.error == "Stop not confirmed."
    assert result.session_id is None
    assert result.final_text == ""
    assert [(event.kind, event.text) for event in events] == [("error", "Stop not confirmed.")]
    assert len(commands) == 1
    assert not Path(commands[0][-1]).exists()


@pytest.mark.asyncio
async def test_sdk_refuses_oversized_worker_output_and_closes_stream(fake_sdk, monkeypatch):
    closed = []
    paths = []
    events = []

    async def noisy_stream(cmd, *, cwd=None):
        paths.append(Path(cmd[-1]))
        try:
            yield (
                "stdout",
                json.dumps(
                    {
                        "type": "notification",
                        "event": {
                            "type": "assistant/chunk",
                            "data": {
                                "chunk": {"type": "text-delta", "text": "x" * (2 * 1024 * 1024)}
                            },
                        },
                    }
                ),
            )
            await asyncio.Future()
        finally:
            closed.append(True)

    async def on_event(event):
        events.append(event)

    monkeypatch.setattr(deepseek_harness, "stream_process_lines", noisy_stream)
    result = await asyncio.wait_for(
        deepseek_harness.DeepSeekHarnessBackend().consult(
            "private question", on_event=on_event, cwd=str(fake_sdk)
        ),
        timeout=3,
    )

    assert result.success is False
    assert result.session_id is None
    assert result.final_text == ""
    assert [event.kind for event in events] == ["error"]
    assert closed == [True]
    assert not paths[0].exists()


@pytest.mark.asyncio
async def test_sdk_rejects_oversized_private_request_before_launch(fake_sdk, monkeypatch):
    async def unexpected_worker(*args, **kwargs):
        pytest.fail("oversized request reached the SDK worker")
        yield "exit", "0"

    async def on_event(event):
        pass

    monkeypatch.setattr(deepseek_harness, "stream_process_lines", unexpected_worker)
    result = await deepseek_harness.DeepSeekHarnessBackend().consult(
        "x" * (2 * 1024 * 1024), on_event=on_event, cwd=str(fake_sdk)
    )

    assert result.success is False
    assert result.session_id is None
    assert "too large" in result.error
