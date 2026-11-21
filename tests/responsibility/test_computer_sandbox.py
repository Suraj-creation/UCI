"""Windows kernel boundary for the synthetic computer fixture."""

import json
import os
from pathlib import Path
import socket
import subprocess
import sys
from uuid import uuid4

import pytest

pytestmark = pytest.mark.skipif(os.name != "nt", reason="Windows AppContainer required")


@pytest.mark.parametrize(
    "destination",
    ["https://aven-fixture.invalid/other", "https://another-fixture.invalid/worksheet"],
)
def test_browser_refuses_to_serve_another_document(destination):
    from contextlib import nullcontext
    from types import SimpleNamespace

    from deeptutor.services.responsibility.computer_browser import _Pipe
    from deeptutor.services.responsibility.computer_sandbox import SandboxError

    paused = {
        "method": "Fetch.requestPaused",
        "params": {
            "requestId": "fixture-request",
            "resourceType": "Document",
            "request": {"method": "GET", "url": destination},
        },
    }
    replies = iter((paused, {"id": 1, "result": {}}))
    sent = []
    job = SimpleNamespace(
        read_line=lambda **_: json.dumps(next(replies)).encode() + b"\0",
        write=sent.append,
    )
    pipe = _Pipe(job, lambda **_: nullcontext(), lambda: False)
    with pytest.raises(SandboxError, match="fixture_navigation_denied"):
        pipe.call("Page.navigate", {"url": destination})
    assert [json.loads(message[:-1])["method"] for message in sent] == ["Page.navigate"]


def test_browser_close_hint_failure_still_reaps_the_job(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from deeptutor.services.responsibility import computer_browser
    from deeptutor.services.responsibility.computer_sandbox import SandboxError

    stopped = []

    def close_hint(_):
        raise SandboxError("assignment_incomplete")

    job = SimpleNamespace(
        scratch=tmp_path,
        launch=lambda *args, **kwargs: None,
        write=close_hint,
        stop=lambda: stopped.append(True),
    )
    monkeypatch.setattr(computer_browser, "SandboxJob", lambda *_: job)
    monkeypatch.setattr(computer_browser._Pipe, "open", lambda _: None)
    assignment = SimpleNamespace(job_id=str(uuid4()), action="open")
    result = computer_browser.run_browser_step(
        tmp_path / "browser.exe",
        tmp_path,
        assignment,
        permit=None,
        cancelled=lambda: False,
    )
    assert stopped == [True]
    assert result.cleaned and result.succeeded


def test_failed_profile_creation_does_not_delete_an_unowned_profile(tmp_path, monkeypatch):
    from deeptutor.services.responsibility import computer_sandbox

    def refuse_profile(_):
        raise computer_sandbox.SandboxError("profile_create_failed")

    deleted = []
    monkeypatch.setattr(computer_sandbox, "_create_profile", refuse_profile)
    monkeypatch.setattr(computer_sandbox, "_delete_profile", deleted.append)
    job_id = uuid4()
    job = computer_sandbox.SandboxJob(tmp_path / job_id.hex, job_id)
    try:
        with pytest.raises(computer_sandbox.SandboxError, match="profile_create_failed"):
            job.launch(tmp_path / "not_launched.exe", [], b"")
    finally:
        job.stop()
    assert deleted == []
    assert not job.scratch.exists()


def test_inaccessible_scratch_never_counts_as_removed(tmp_path, monkeypatch):
    from deeptutor.services.responsibility import computer_sandbox

    job_id = uuid4()
    scratch = tmp_path / job_id.hex
    scratch.mkdir()
    original_lstat = Path.lstat

    def deny_scratch(path):
        if path == scratch:
            raise PermissionError("fixture scratch inspection denied")
        return original_lstat(path)

    def delete_unchecked_profile(_):
        pytest.fail("Profile cleanup must wait for confirmed scratch removal")

    monkeypatch.setattr(Path, "lstat", deny_scratch)
    monkeypatch.setattr(computer_sandbox, "_delete_profile", delete_unchecked_profile)
    with pytest.raises(computer_sandbox.SandboxError, match="scratch_cleanup_unconfirmed"):
        computer_sandbox.recover_job(scratch, job_id)


def test_existing_job_name_is_quarantined_without_cleanup(tmp_path, monkeypatch):
    from types import SimpleNamespace

    import win32job

    from deeptutor.services.responsibility import computer_sandbox
    from deeptutor.services.responsibility.computer_browser import run_browser_step

    job_id = uuid4()
    name = computer_sandbox._job_name(computer_sandbox._name(job_id))
    existing = win32job.CreateJobObject(None, name)

    def unexpected_cleanup(_):
        pytest.fail("A conflicting Job or AppContainer profile must be left untouched")

    monkeypatch.setattr(computer_sandbox, "_stop_job", unexpected_cleanup)
    monkeypatch.setattr(computer_sandbox, "_delete_profile", unexpected_cleanup)
    try:
        assignment = SimpleNamespace(job_id=str(job_id), action="open")
        result = run_browser_step(
            tmp_path / "unused.exe", tmp_path, assignment, permit=None, cancelled=lambda: False
        )
        assert not result.cleaned and not result.succeeded and result.artifact is None
        assert result.reason == "job_identity_conflict"
    finally:
        existing.Close()


def test_appcontainer_denies_host_file_and_loopback_and_reaps_job(tmp_path, monkeypatch):
    import shutil

    from deeptutor.services.responsibility.computer_sandbox import SandboxJob, grant_read

    node = shutil.which("node")
    assert node, "Node is required for the Windows computer phase"
    runtime = tmp_path / "runtime"
    runtime.mkdir()
    executable = Path(shutil.copyfile(node, runtime / "node.exe"))
    grant_read(runtime)
    protected = tmp_path / "private.txt"
    protected.write_text("synthetic secret")
    monkeypatch.setenv("N8_TEST_SECRET", "synthetic parent environment secret")
    job_id = uuid4()
    scratch = tmp_path / job_id.hex
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        server.listen()
        job = SandboxJob(scratch, job_id)
        try:
            job.launch(
                executable,
                [
                    "-e",
                    """
                const fs = require("node:fs"), net = require("node:net");
                let read = false, write = false;
                try { fs.readFileSync(process.argv[1]); read = true; } catch {}
                try { fs.writeFileSync(process.argv[1], 'overwritten'); write = true; } catch {}
                fs.writeFileSync("allowed.txt", "written inside the AppContainer");
                const client = net.connect(+process.argv[2], "127.0.0.1");
                const report = connected => {
                  console.log(JSON.stringify({read, write, connected, secret: 'N8_TEST_SECRET' in process.env}));
                  setInterval(() => {}, 1000);
                };
                client.once("connect", () => report(true));
                client.once("error", () => report(false));
            """,
                    str(protected),
                    str(server.getsockname()[1]),
                ],
                b"",
            )
            result = json.loads(job.read_line(timeout=12, limit=256))
            assert result == dict(read=False, write=False, connected=False, secret=False)
            assert job.active_processes() >= 1
            assert (scratch / "allowed.txt").read_text() == "written inside the AppContainer"
            peer_id = uuid4()
            peer = SandboxJob(tmp_path / peer_id.hex, peer_id)
            try:
                peer.launch(
                    executable,
                    [
                        "-e",
                        """
                    try {
                      require("node:fs").readFileSync(process.argv[1]);
                      console.log("cross-workspace read");
                    } catch {
                      console.log("access denied");
                    }
                """,
                        str(scratch / "allowed.txt"),
                    ],
                    b"",
                )
                assert peer.read_line(timeout=8, limit=64).strip() == b"access denied"
            finally:
                peer.stop()
        finally:
            job.stop()
        assert not scratch.exists()
        assert protected.read_text() == "synthetic secret"


def test_named_job_stops_on_supervisor_crash_and_reaps_original_workspace(tmp_path):
    import shutil

    import win32api
    import win32event

    from deeptutor.services.responsibility.computer_sandbox import grant_read, recover_job

    node = shutil.which("node")
    assert node
    runtime = tmp_path / "runtime"
    runtime.mkdir()
    executable = Path(shutil.copyfile(node, runtime / "node.exe"))
    grant_read(runtime)
    identity = uuid4()
    scratch = tmp_path / identity.hex
    supervisor = subprocess.Popen(
        [
            sys.executable,
            "-u",
            "-c",
            """
from pathlib import Path
import sys, time
from uuid import UUID
from deeptutor.services.responsibility.computer_sandbox import SandboxJob
job = SandboxJob(Path(sys.argv[2]), UUID(sys.argv[3]))
job.launch(Path(sys.argv[1]), ["-e", "console.log(process.pid);setInterval(()=>{},1000)"], b"")
print(int(job.read_line(timeout=8, limit=64)), flush=True)
time.sleep(300)
""",
            str(executable),
            str(scratch),
            str(identity),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    child = None
    try:
        # The short supervisor marker is bounded by its own read deadline.
        line = supervisor.stdout.readline().strip()
        assert line.isdigit()
        child = win32api.OpenProcess(0x00100000, False, int(line))  # SYNCHRONIZE
        assert win32event.WaitForSingleObject(child, 0) == win32event.WAIT_TIMEOUT
        supervisor.kill()
        supervisor.wait(timeout=8)
        assert win32event.WaitForSingleObject(child, 5_000) == win32event.WAIT_OBJECT_0
        assert scratch.exists()
        recover_job(scratch, identity)
        recover_job(scratch, identity)
        assert not scratch.exists()
    finally:
        if supervisor.poll() is None:
            supervisor.kill()
        supervisor.communicate(timeout=8)
        if child is not None:
            child.Close()
        recover_job(scratch, identity)


def test_image_manifest_refuses_hardlinked_payload(tmp_path):
    from deeptutor.services.responsibility.computer_config import image_digest
    from deeptutor.services.responsibility.computer_sandbox import SandboxError

    outside = tmp_path / "private.txt"
    outside.write_bytes(b"protected")
    image = tmp_path / "runtime"
    image.mkdir()
    os.link(outside, image / "chrome-headless-shell.exe")
    with pytest.raises(SandboxError, match="invalid_image_entry"):
        image_digest(image)


def test_pinned_image_denies_new_writable_or_delete_handles(tmp_path):
    from deeptutor.services.responsibility.computer_sandbox import lock_image_entry

    image = tmp_path / "fixture.bin"
    image.write_bytes(b"pinned")
    pin = lock_image_entry(image, directory=False)
    try:
        with pytest.raises(OSError):
            image.open("wb").close()
        with pytest.raises(OSError):
            image.unlink()
        assert image.read_bytes() == b"pinned"
    finally:
        pin.Close()
    image.unlink()
