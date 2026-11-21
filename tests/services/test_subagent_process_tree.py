"""Exercise process ownership with real subprocesses on the host platform."""

import asyncio
import os
import sys
from textwrap import dedent

import psutil
import pytest

_GRANDCHILD = dedent("""
    import os, signal, time
    if os.name == "posix":
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
    print(os.getpid(), flush=True)
    time.sleep(20)
""")

_CHILD = dedent(f"""
    import os, subprocess, sys, time
    print(os.getpid(), flush=True)
    subprocess.Popen([sys.executable, "-I", "-S", "-c", {_GRANDCHILD!r}])
    time.sleep(20)
""")

_ROOT = dedent(f"""
    import os, subprocess, sys, time
    print(os.getpid(), flush=True)
    subprocess.Popen([sys.executable, "-I", "-S", "-c", {_CHILD!r}])
    if sys.argv[1] == "exit":
        raise SystemExit(17)
    time.sleep(20)
""")


def _active(process: psutil.Process) -> bool:
    try:
        return process.is_running() and process.status() != psutil.STATUS_ZOMBIE
    except psutil.NoSuchProcess:
        return False


@pytest.mark.asyncio
@pytest.mark.parametrize("root_exits", [False, True])
async def test_stop_verifies_child_and_grandchild_even_after_root_exit(root_exits):
    from deeptutor.services.subagent.process_tree import launch_process_tree

    tree = await launch_process_tree(
        [sys.executable, "-I", "-S", "-c", _ROOT, "exit" if root_exits else "wait"]
    )
    try:
        assert tree.process.stdout is not None
        async with asyncio.timeout(5):
            root_pid = int(await tree.process.stdout.readline())
            child = psutil.Process(int(await tree.process.stdout.readline()))
            grandchild = psutil.Process(int(await tree.process.stdout.readline()))
            assert len({root_pid, child.pid, grandchild.pid}) == 3
            assert _active(child) and _active(grandchild)
            if root_exits:
                while tree.process.returncode is None:
                    await asyncio.sleep(0.01)
                assert tree.process.returncode == 17

        await tree.stop()
        assert not _active(child)
        assert not _active(grandchild)
        await tree.stop()
    finally:
        await tree.stop()


@pytest.mark.asyncio
@pytest.mark.parametrize("stdin", [asyncio.subprocess.DEVNULL, asyncio.subprocess.PIPE])
async def test_launch_preserves_stdin_output_and_exit_status(stdin):
    from deeptutor.services.subagent.process_tree import launch_process_tree

    tree = await launch_process_tree(
        [
            sys.executable,
            "-I",
            "-S",
            "-c",
            "import sys; sys.stdout.buffer.write(sys.stdin.buffer.read()); "
            "sys.stdout.buffer.write(sys.argv[1].encode()); "
            "sys.stderr.buffer.write(b'diagnostic'); sys.exit(7)",
            'argument with spaces and "quotes"',
        ],
        stdin=stdin,
    )
    input_bytes = b"piped input\n" if stdin == asyncio.subprocess.PIPE else None
    try:
        assert await asyncio.wait_for(tree.process.communicate(input_bytes), timeout=5) == (
            (input_bytes or b"") + b'argument with spaces and "quotes"',
            b"diagnostic",
        )
        assert tree.process.returncode == 7
    finally:
        await tree.stop()


@pytest.mark.asyncio
async def test_missing_executable_still_raises_file_not_found(tmp_path):
    from deeptutor.services.subagent.process_tree import launch_process_tree

    with pytest.raises(FileNotFoundError):
        await launch_process_tree([str(tmp_path / "missing.exe")])


@pytest.mark.asyncio
async def test_cancelling_launch_waits_for_process_cleanup(monkeypatch):
    from deeptutor.services.subagent.process_tree import launch_process_tree

    spawned = asyncio.Event()
    release_spawn = asyncio.Event()
    real_spawn = asyncio.create_subprocess_exec

    async def spawn(*args, **kwargs):
        nonlocal native_child
        process = await real_spawn(*args, **kwargs)
        native_child = psutil.Process(process.pid)
        spawned.set()
        await release_spawn.wait()
        return process

    native_child = None
    monkeypatch.setattr(asyncio, "create_subprocess_exec", spawn)
    launch = asyncio.create_task(
        launch_process_tree([sys.executable, "-I", "-S", "-c", "import time; time.sleep(20)"])
    )
    try:
        await asyncio.wait_for(spawned.wait(), timeout=5)
        assert native_child is not None and _active(native_child)
        launch.cancel()
        release_spawn.set()
        with pytest.raises(asyncio.CancelledError):
            await asyncio.wait_for(launch, timeout=5)
        assert not _active(native_child)
    finally:
        release_spawn.set()
        launch.cancel()
        await asyncio.gather(launch, return_exceptions=True)


@pytest.mark.asyncio
async def test_stop_reports_when_process_death_cannot_be_verified(monkeypatch):
    from deeptutor.services.subagent import process_tree

    tree = await process_tree.launch_process_tree(
        [sys.executable, "-I", "-S", "-c", "import time; time.sleep(20)"]
    )
    if os.name == "nt":
        import win32job

        query = win32job.QueryInformationJobObject

        def without_accounting(job, info_class):
            if info_class == win32job.JobObjectBasicAccountingInformation:
                raise OSError("accounting unavailable")
            return query(job, info_class)

        monkeypatch.setattr(win32job, "QueryInformationJobObject", without_accounting)
    else:
        killpg = os.killpg

        def without_probe(group, sig):
            if sig == 0:
                raise OSError("group probe unavailable")
            killpg(group, sig)

        monkeypatch.setattr(os, "killpg", without_probe)
    monkeypatch.setattr(process_tree, "_TERM_GRACE_SECONDS", 0.05)
    monkeypatch.setattr(process_tree, "_KILL_GRACE_SECONDS", 0.1)

    with pytest.raises(process_tree.StopNotConfirmed, match=r"^Stop not confirmed\.$"):
        await asyncio.wait_for(tree.stop(), timeout=5)
    await asyncio.wait_for(tree.process.wait(), timeout=5)


@pytest.mark.asyncio
@pytest.mark.skipif(os.name != "nt", reason="requires Windows Job Objects")
async def test_windows_stop_waits_for_descendant_handle_even_after_job_is_empty(monkeypatch):
    import win32con
    import win32event
    import win32process

    from deeptutor.services.subagent.process_tree import launch_process_tree

    tree = await launch_process_tree([sys.executable, "-I", "-S", "-c", _ROOT, "wait"])
    release_handle = asyncio.Event()
    try:
        assert tree.process.stdout is not None
        async with asyncio.timeout(5):
            await tree.process.stdout.readline()
            await tree.process.stdout.readline()
            grandchild_pid = int(await tree.process.stdout.readline())
        wait = win32event.WaitForSingleObject
        waiting_for_handle = asyncio.Event()

        def wait_for_process(handle, milliseconds):
            if win32process.GetProcessId(handle) == grandchild_pid:
                waiting_for_handle.set()
                if not release_handle.is_set():
                    return win32con.WAIT_TIMEOUT
            return wait(handle, milliseconds)

        monkeypatch.setattr(win32event, "WaitForSingleObject", wait_for_process)
        stop = asyncio.create_task(tree.stop())
        await asyncio.wait_for(waiting_for_handle.wait(), timeout=5)
        stop.cancel()
        await asyncio.sleep(0)
        assert not stop.done()
        release_handle.set()
        with pytest.raises(asyncio.CancelledError):
            await asyncio.wait_for(stop, timeout=5)
    finally:
        release_handle.set()
        await tree.stop()


@pytest.mark.asyncio
@pytest.mark.skipif(os.name != "nt", reason="requires Windows Job Objects")
async def test_windows_assignment_failure_cannot_run_cli(monkeypatch, tmp_path):
    import win32job

    from deeptutor.services.subagent.process_tree import launch_process_tree

    assignment_attempted = False

    def deny_assignment(*args):
        nonlocal assignment_attempted
        assignment_attempted = True
        raise OSError("assignment denied")

    monkeypatch.setattr(win32job, "AssignProcessToJobObject", deny_assignment)
    marker = tmp_path / "ran"
    with pytest.raises(RuntimeError, match="contain the CLI process"):
        await launch_process_tree(
            [
                sys.executable,
                "-I",
                "-S",
                "-c",
                "from pathlib import Path; import sys; Path(sys.argv[1]).touch()",
                str(marker),
            ]
        )
    assert assignment_attempted
    assert not marker.exists()
