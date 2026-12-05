"""Exercise owned consult servers with a local stand-in for the provider CLI."""

from __future__ import annotations

import asyncio
from pathlib import Path
import sys
import textwrap

import httpx
import psutil
import pytest

from deeptutor.services.subagent import opencode_server

_CLI = textwrap.dedent("""\
    import base64
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    import json
    import os
    from pathlib import Path
    import sys
    import threading

    assert sys.argv[1] == "serve"
    port = int(sys.argv[sys.argv.index("--port") + 1])
    host = sys.argv[sys.argv.index("--hostname") + 1]
    assert host == "127.0.0.1"
    prefix = "MIMOCODE" if "MIMOCODE_SERVER_PASSWORD" in os.environ else "OPENCODE"
    credentials = os.environ[prefix + "_SERVER_USERNAME"] + ":" + os.environ[prefix + "_SERVER_PASSWORD"]
    authorization = "Basic " + base64.b64encode(credentials.encode()).decode()
    mode = Path("mode").read_text(encoding="utf-8")

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def reply(self, status, body=None):
            content = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        def authenticated(self):
            if self.headers.get("Authorization") == authorization:
                return True
            self.reply(401)
            return False

        def do_GET(self):
            if not self.authenticated():
                return
            if self.path == "/doc":
                self.reply(503 if mode == "not-ready" else 200)
            elif self.path == "/event":
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                self.wfile.flush()
                threading.Event().wait()
            else:
                self.reply(404)

        def do_POST(self):
            if not self.authenticated():
                return
            self.rfile.read(int(self.headers.get("Content-Length", 0)))
            session = Path("native-session")
            if self.path == "/session":
                session.write_text("native-1", encoding="utf-8")
                Path("created-" + str(os.getpid())).touch()
                self.reply(200, {"id": "native-1"})
            elif not session.exists():
                self.reply(404)
            elif self.path == "/session/native-1/message":
                Path("prompt-started").touch()
                if mode == "http-error":
                    self.reply(500)
                elif mode == "hang":
                    threading.Event().wait()
                else:
                    self.reply(200, {"parts": [{"type": "text", "text": "Local answer"}]})
            elif self.path == "/session/native-1/abort":
                Path("abort-started").touch()
                threading.Event().wait()
            else:
                self.reply(404)

    with ThreadingHTTPServer((host, port), Handler) as server:
        Path(f"server-{port}-{os.getpid()}").touch()
        if mode == "starting":
            threading.Event().wait()
        server.serve_forever()
    """)


@pytest.fixture
def cli_workdir(monkeypatch, tmp_path):
    script = tmp_path / "local_provider.py"
    script.write_text(_CLI, encoding="utf-8")
    (tmp_path / "mode").write_text("normal", encoding="utf-8")
    for prefix in ("OPENCODE", "MIMOCODE"):
        for name in ("SERVER_PASSWORD", "SERVER_USERNAME"):
            monkeypatch.delenv(f"{prefix}_{name}", raising=False)

    def resolve_stub(command, *, path):
        return [sys.executable, str(script), *command[1:]]

    monkeypatch.setattr(opencode_server, "resolve_cli_command", resolve_stub)
    return tmp_path


def _open(workdir):
    return opencode_server.open_server(
        "opencode", cwd=str(workdir), env_prefix="OPENCODE", username="opencode"
    )


async def _wait_for(workdir: Path, pattern: str) -> Path:
    async with asyncio.timeout(10):
        while True:
            match = next(workdir.glob(pattern), None)
            if match is not None:
                return match
            await asyncio.sleep(0.01)


def _assert_stopped(marker: Path) -> None:
    pid = int(marker.name.rsplit("-", 1)[1])
    try:
        status = psutil.Process(pid).status()
    except psutil.NoSuchProcess:
        return
    assert status in (psutil.STATUS_DEAD, psutil.STATUS_ZOMBIE), (pid, status)


@pytest.mark.asyncio
async def test_each_open_server_has_an_independent_live_process(cli_workdir):
    async with _open(cli_workdir) as first:
        first_port = first.base_url.rsplit(":", 1)[1]
        async with _open(cli_workdir) as second:
            assert first.base_url != second.base_url
            second_port = second.base_url.rsplit(":", 1)[1]
            async with httpx.AsyncClient(
                base_url=second.base_url, auth=second.auth, trust_env=False
            ) as client:
                assert (await client.get("/doc")).status_code == 200
        _assert_stopped(next(cli_workdir.glob(f"server-{second_port}-*")))
        async with httpx.AsyncClient(
            base_url=first.base_url, auth=first.auth, trust_env=False
        ) as client:
            assert (await client.get("/doc")).status_code == 200
    _assert_stopped(next(cli_workdir.glob(f"server-{first_port}-*")))


@pytest.mark.asyncio
async def test_cancel_during_readiness_stops_the_process(cli_workdir):
    (cli_workdir / "mode").write_text("starting", encoding="utf-8")

    async def open_until_ready():
        async with _open(cli_workdir):
            pytest.fail("The startup fixture never answers HTTP")

    task = asyncio.create_task(open_until_ready())
    try:
        marker = await _wait_for(cli_workdir, "server-*")
    finally:
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    _assert_stopped(marker)


@pytest.mark.asyncio
async def test_readiness_budget_rejects_non_success_response(cli_workdir, monkeypatch):
    (cli_workdir / "mode").write_text("not-ready", encoding="utf-8")
    monkeypatch.setattr(opencode_server, "_READY_TIMEOUT_SECONDS", 2.0)
    with pytest.raises(RuntimeError, match="server did not become ready in time"):
        async with _open(cli_workdir):
            pytest.fail("A 503 response did not prove readiness")
    _assert_stopped(next(cli_workdir.glob("server-*")))


async def _ignore_event(event):
    pass


@pytest.mark.asyncio
@pytest.mark.parametrize("backend_type", ["OpencodeBackend", "MimoBackend"])
async def test_new_consult_resumes_the_native_session(cli_workdir, backend_type):
    from deeptutor.services.subagent import opencode_family

    backend = getattr(opencode_family, backend_type)()
    first = await backend._consult("First", cwd=str(cli_workdir), on_event=_ignore_event)
    assert first.success and first.final_text == "Local answer"
    assert first.session_id == "native-1"
    first_server = next(cli_workdir.glob("server-*"))
    _assert_stopped(first_server)

    second = await backend._consult(
        "Second", cwd=str(cli_workdir), session_id=first.session_id, on_event=_ignore_event
    )
    assert second.success and second.final_text == "Local answer"
    assert second.session_id == first.session_id
    assert len(list(cli_workdir.glob("created-*"))) == 1
    second_servers = set(cli_workdir.glob("server-*")) - {first_server}
    assert len(second_servers) == 1
    _assert_stopped(second_servers.pop())


@pytest.mark.asyncio
async def test_failed_http_response_stops_the_process(cli_workdir):
    from deeptutor.services.subagent.opencode_family import OpencodeBackend

    (cli_workdir / "mode").write_text("http-error", encoding="utf-8")
    result = await OpencodeBackend()._consult("Ask", cwd=str(cli_workdir), on_event=_ignore_event)
    assert not result.success
    assert "500" in result.error
    _assert_stopped(next(cli_workdir.glob("server-*")))


@pytest.mark.asyncio
async def test_cancelled_prompt_stops_the_process_when_abort_hangs(cli_workdir, monkeypatch):
    from deeptutor.services.subagent import opencode_family

    (cli_workdir / "mode").write_text("hang", encoding="utf-8")
    monkeypatch.setattr(opencode_family, "_ABORT_TIMEOUT_SECONDS", 0.4)
    task = asyncio.create_task(
        opencode_family.OpencodeBackend()._consult(
            "Ask", cwd=str(cli_workdir), on_event=_ignore_event
        )
    )
    try:
        await _wait_for(cli_workdir, "prompt-started")
    finally:
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            async with asyncio.timeout(3):
                await task
    assert (cli_workdir / "abort-started").exists()
    _assert_stopped(next(cli_workdir.glob("server-*")))


@pytest.mark.asyncio
async def test_consult_surfaces_unconfirmed_shutdown(cli_workdir, monkeypatch):
    from deeptutor.services.subagent.opencode_family import OpencodeBackend
    from deeptutor.services.subagent.process_tree import StopNotConfirmed

    launch = opencode_server.launch_process_tree

    async def launch_without_final_witness(*args, **kwargs):
        tree = await launch(*args, **kwargs)

        class UnconfirmedTree:
            process = tree.process

            async def stop(self):
                await tree.stop()
                raise StopNotConfirmed()

        return UnconfirmedTree()

    monkeypatch.setattr(opencode_server, "launch_process_tree", launch_without_final_witness)
    with pytest.raises(StopNotConfirmed, match=r"^Stop not confirmed\.$"):
        await OpencodeBackend()._consult("Ask", cwd=str(cli_workdir), on_event=_ignore_event)
    _assert_stopped(next(cli_workdir.glob("server-*")))
