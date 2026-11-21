"""Launch a local CLI inside an owned process group or Windows Job Object."""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import ExitStack, contextmanager, suppress
import os
import signal
import sys
from typing import TypeVar

_TERM_GRACE_SECONDS = 1.0
_KILL_GRACE_SECONDS = 2.0
_POLL_SECONDS = 0.025
_CONTAINMENT_ERROR = "Could not contain the CLI process."
_T = TypeVar("_T")


class StopNotConfirmed(RuntimeError):
    """The OS did not confirm that the execution boundary is empty."""

    def __init__(self, message: str = "Stop not confirmed.") -> None:
        super().__init__(message)


class _WindowsJob:
    def __init__(self) -> None:
        import win32job

        self._api = win32job
        self._handle = win32job.CreateJobObject(None, "")
        try:
            self._configure_limits()
        except Exception:
            self.close()
            raise

    def _configure_limits(self, *, stopping: bool = False) -> None:
        info_class = self._api.JobObjectExtendedLimitInformation
        limits = self._api.QueryInformationJobObject(self._handle, info_class)
        basic = limits["BasicLimitInformation"]
        basic["LimitFlags"] |= self._api.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if stopping:
            basic["LimitFlags"] |= self._api.JOB_OBJECT_LIMIT_ACTIVE_PROCESS
            basic["ActiveProcessLimit"] = 0
        self._api.SetInformationJobObject(self._handle, info_class, limits)

    def assign(self, pid: int) -> None:
        import win32api
        import win32con

        access = win32con.PROCESS_SET_QUOTA | win32con.PROCESS_TERMINATE
        handle = win32api.OpenProcess(access, False, pid)
        try:
            self._api.AssignProcessToJobObject(self._handle, handle)
        finally:
            handle.Close()

    def resume(self, pid: int) -> None:
        import psutil
        import win32api
        import win32con
        import win32process

        # CREATE_SUSPENDED leaves exactly one thread before CLI code can run.
        threads = psutil.Process(pid).threads()
        if len(threads) != 1:
            raise RuntimeError("Cannot identify the suspended CLI main thread.")
        thread = win32api.OpenThread(win32con.THREAD_SUSPEND_RESUME, False, threads[0].id)
        try:
            if win32process.ResumeThread(thread) != 1:
                raise RuntimeError("Cannot resume the suspended CLI main thread.")
        finally:
            thread.Close()

    def terminate(self) -> None:
        self._api.TerminateJobObject(self._handle, 1)

    @contextmanager
    def observe_members(self) -> Iterator[Callable[[], bool]]:
        import pywintypes
        import win32api
        import win32con
        import win32event
        import winerror

        # Pin every member before termination. The job's accounting can
        # drop a terminating process before its own handle signals exit.
        # Lowering the limit blocks new child execution during the snapshot.
        self._configure_limits(stopping=True)
        pids = self._api.QueryInformationJobObject(
            self._handle, self._api.JobObjectBasicProcessIdList
        )
        access = win32con.SYNCHRONIZE | win32con.PROCESS_QUERY_LIMITED_INFORMATION
        with ExitStack() as stack:
            members = []
            for pid in pids:
                try:
                    handle = win32api.OpenProcess(access, False, pid)
                except pywintypes.error as exc:
                    if exc.winerror == winerror.ERROR_INVALID_PARAMETER:
                        continue  # The listed process exited before OpenProcess.
                    raise
                stack.callback(handle.Close)
                if self._api.IsProcessInJob(handle, self._handle):
                    members.append(handle)

            def stopped() -> bool:
                accounting = self._api.QueryInformationJobObject(
                    self._handle, self._api.JobObjectBasicAccountingInformation
                )
                return accounting["ActiveProcesses"] == 0 and all(
                    win32event.WaitForSingleObject(handle, 0) == win32event.WAIT_OBJECT_0
                    for handle in members
                )

            yield stopped

    def close(self) -> None:
        with suppress(Exception):
            self._handle.Close()


def _linux_group_is_zombie_only(pgid: int) -> bool:
    # Container init processes may leave terminated orphans as zombies. They
    # keep the group number alive, but cannot run or create new children.
    with open("/proc/self/stat", "rb") as current:
        if int(current.read().split(b" ", 1)[0]) != os.getpid():
            return False
    saw_member = False
    with os.scandir("/proc") as entries:
        for entry in entries:
            if not entry.name.isdecimal():
                continue
            try:
                with open(f"{entry.path}/stat", "rb") as stat:
                    state, _, group, *_ = stat.read().rsplit(b") ", 1)[1].split()
            except (FileNotFoundError, ProcessLookupError):
                continue
            if int(group) == pgid:
                if state != b"Z":
                    return False
                saw_member = True
    return saw_member


async def _finish(task: asyncio.Task[_T]) -> _T:
    """Retain ownership until a shielded cleanup task has settled."""
    while not task.done():
        with suppress(asyncio.CancelledError):
            await asyncio.shield(task)
    return task.result()


class ProcessTree:
    def __init__(self, process: asyncio.subprocess.Process, job: _WindowsJob | None = None) -> None:
        self.process = process
        self._job = job
        self._stop_task: asyncio.Task[None] | None = None

    def _group_is_empty(self, *, allow_zombies: bool = False) -> bool:
        try:
            os.killpg(self.process.pid, 0)
        except ProcessLookupError:
            return True
        return (
            allow_zombies
            and sys.platform == "linux"
            and _linux_group_is_zombie_only(self.process.pid)
        )

    async def _wait_for_stop(self, verify: Callable[[], bool], seconds: float) -> bool:
        loop = asyncio.get_running_loop()
        deadline = loop.time() + seconds
        while True:
            # Verification can fail transiently during exit. Such a failure
            # never counts as a successful stop.
            with suppress(Exception):
                if self.process.returncode is not None and verify():
                    return True
            remaining = deadline - loop.time()
            if remaining <= 0:
                return False
            await asyncio.sleep(min(_POLL_SECONDS, remaining))

    async def _stop(self) -> None:
        if self._job is not None:
            try:
                with self._job.observe_members() as stopped:
                    with suppress(Exception):
                        self._job.terminate()
                    if await self._wait_for_stop(stopped, _KILL_GRACE_SECONDS):
                        return
            except Exception as exc:
                raise StopNotConfirmed() from exc
            finally:
                self._job.close()
        else:
            with suppress(OSError):
                os.killpg(self.process.pid, signal.SIGTERM)
            if await self._wait_for_stop(self._group_is_empty, _TERM_GRACE_SECONDS):
                return
            killed = False
            with suppress(OSError):
                os.killpg(self.process.pid, signal.SIGKILL)
                killed = True
            if await self._wait_for_stop(
                lambda: self._group_is_empty(allow_zombies=killed), _KILL_GRACE_SECONDS
            ):
                return
        raise StopNotConfirmed()

    async def stop(self) -> None:
        """Stop the tree once and verify completion independently of the pipes."""
        if self._stop_task is None:
            self._stop_task = asyncio.create_task(self._stop())
        try:
            await asyncio.shield(self._stop_task)
        except asyncio.CancelledError:
            await _finish(self._stop_task)
            raise

    async def _discard(self) -> None:
        try:
            await self.stop()
        finally:
            # No caller received this process, so nothing will drain its pipes.
            with suppress(Exception):
                self.process._transport.close()


async def _spawn(
    cmd: Sequence[str],
    *,
    cwd: str | None,
    env: Mapping[str, str] | None,
    stdin: int,
    stdout: int,
    stderr: int,
) -> ProcessTree:
    options = {
        "cwd": cwd,
        "env": env,
        "stdin": stdin,
        "stdout": stdout,
        "stderr": stderr,
    }
    if os.name == "posix":
        process = await asyncio.create_subprocess_exec(*cmd, start_new_session=True, **options)
        return ProcessTree(process)
    if os.name != "nt":
        raise RuntimeError(_CONTAINMENT_ERROR)
    try:
        import win32con

        job = _WindowsJob()
    except Exception as exc:
        raise RuntimeError(_CONTAINMENT_ERROR) from exc
    try:
        process = await asyncio.create_subprocess_exec(
            *cmd, creationflags=win32con.CREATE_SUSPENDED, **options
        )
    except BaseException:
        job.close()
        raise
    try:
        job.assign(process.pid)
    except Exception as exc:
        # The CLI is still suspended and cannot have created a descendant.
        try:
            with suppress(ProcessLookupError):
                process.kill()
            await asyncio.wait_for(process.wait(), timeout=_KILL_GRACE_SECONDS)
        except (OSError, TimeoutError) as cleanup_error:
            raise StopNotConfirmed() from cleanup_error
        finally:
            job.close()
        raise RuntimeError(_CONTAINMENT_ERROR) from exc
    return ProcessTree(process, job)


async def launch_process_tree(
    cmd: Sequence[str],
    *,
    cwd: str | None = None,
    env: Mapping[str, str] | None = None,
    stdin: int = asyncio.subprocess.DEVNULL,
    stdout: int = asyncio.subprocess.PIPE,
    stderr: int = asyncio.subprocess.PIPE,
) -> ProcessTree:
    """Spawn a contained CLI while preserving direct exec and stream semantics."""
    spawn = asyncio.create_task(
        _spawn(cmd, cwd=cwd, env=env, stdin=stdin, stdout=stdout, stderr=stderr)
    )
    try:
        tree = await asyncio.shield(spawn)
    except asyncio.CancelledError as cancelled:
        try:
            tree = await _finish(spawn)
        except StopNotConfirmed:
            raise
        except Exception:
            raise cancelled from None
        await tree._discard()
        raise
    if tree._job is not None:
        try:
            tree._job.resume(tree.process.pid)
        except Exception as exc:
            await tree._discard()
            raise RuntimeError(_CONTAINMENT_ERROR) from exc
    return tree
