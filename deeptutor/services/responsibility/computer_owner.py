"""N8 dispatch and reaping under the existing native owner and arbitration G."""

from concurrent.futures import Future
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
import threading
import time

from .arbitration import CONTROL, ControlBusy
from .computer_browser import ComputerResult
from .computer_runtime import WorksheetRuntime
from .computer_sandbox import SandboxError
from .config import ProfileError, qualify_storage, read_profile


@dataclass
class _Task:
    job_id: str
    cancelled: threading.Event
    result: Future
    thread: threading.Thread


class ComputerOwner:
    def __init__(self, owner, binding):
        self.owner, self.runtime = owner, WorksheetRuntime(binding)
        self.session_control = binding.session_control
        self.task = None
        self.next_tick = time.monotonic()
        self.cleanup_retries = 0
        self.cleanup_after = 0.0

    @property
    def available(self):
        return self.runtime.available

    def wait(self):
        return max(0, self.next_tick - time.monotonic())

    def _launch(self, job_id, *, assignment=None):
        owner = self.owner
        cancelled = threading.Event()
        result = Future()
        input_deadline = None
        if assignment is not None:
            remaining = datetime.fromisoformat(assignment.expires_at) - datetime.now(UTC)
            input_deadline = time.monotonic() + remaining.total_seconds()

        @contextmanager
        def permit(*, check_account=True):
            deadline = time.monotonic() + 3
            expiry = datetime.fromisoformat(assignment.expires_at)

            def check():
                if (
                    cancelled.is_set()
                    or owner._closing
                    or owner._terminal
                    or datetime.now(UTC) >= expiry
                    or time.monotonic() >= input_deadline
                ):
                    raise SandboxError("fenced")

            with ExitStack() as stack:
                while True:
                    check()
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise SandboxError("arbitration_unavailable")
                    try:
                        # Join the lock waiters without postponing the next fence check.
                        stack.enter_context(CONTROL.source_update(timeout=min(remaining, 0.1)))
                    except ControlBusy:
                        continue
                    else:
                        break
                # The same G orders both source revocation and the actual
                # resume/input. The thread has no ledger handle or authority.
                if check_account:
                    current, _ = read_profile(qualify_storage(owner._home))
                    if (
                        current.initialization != "ready"
                        or current.authority != owner.profile.authority
                        or current.read_only(owner.mode)
                        or not self.available
                    ):
                        raise SandboxError("computer_authority_changed")
                    owner._check_registration(current)
                    stack.enter_context(owner._recheck(*assignment.key[:2], write=True))
                check()
                yield

        def run():
            try:
                if assignment is None:
                    value = self.runtime.reap(job_id)
                else:
                    value = self.runtime.execute(
                        assignment, permit=permit, cancelled=cancelled.is_set
                    )
            except Exception:
                value = ComputerResult(False, False, None, "cleanup_unconfirmed")
            result.set_result(value)

        thread = threading.Thread(target=run, name="responsibility-computer-step")
        thread.start()
        self.task = _Task(job_id, cancelled, result, thread)

    def fence_if_needed(self):
        """Called under G immediately after a committed owner control."""
        if self.task is not None:
            try:
                active = self.owner._ledger.computer_active()
            except Exception:
                self.task.cancelled.set()
                raise
            if (
                active is None
                or active["status"] == "stopping"
                or active["job_id"] != self.task.job_id
            ):
                self.task.cancelled.set()

    def tick(self):
        if self.wait():
            return
        self.next_tick = time.monotonic() + 0.4
        owner = self.owner
        try:
            with CONTROL.operation(owner, timeout=0.1), owner._ledger_context():
                if owner._closing or owner._terminal:
                    if self.task is not None:
                        self.task.cancelled.set()
                    return
                ledger = owner._ledger
                active = ledger.computer_active()
                task = self.task
                if task is not None and (active is None or active["job_id"] != task.job_id):
                    task.cancelled.set()
                    if not task.result.done():
                        return
                    task.thread.join()
                    task = self.task = None
                if active is None:
                    return
                now = datetime.now(UTC)
                contact = active.get("controller_contact_until")
                controller_present = (
                    not self.session_control
                    or active["mode"] != "owner"
                    or (contact is not None and now < datetime.fromisoformat(contact))
                )
                if (
                    task is not None
                    and not task.result.done()
                    and not task.cancelled.is_set()
                    and active["status"] == "executing"
                    and controller_present
                    and now < datetime.fromisoformat(active["expires_at"])
                ):
                    # Only a lost interval needs the full fencing pass. The
                    # holder still revalidates under G at actual input.
                    return
                current, _ = read_profile(qualify_storage(owner._home))
                owner._check_registration(current)
                if current.authority != owner.profile.authority:
                    if self.task is not None:
                        self.task.cancelled.set()
                    return
                try:
                    read_only = current.read_only(owner.mode)
                except ProfileError:
                    read_only = True
                if read_only:
                    self._expired()
                    return

                def drive(denied):
                    assignment = ledger.computer_advance(
                        active, denied=denied, fence_only=not self.available
                    )
                    if assignment is not None:
                        if task is not None:
                            task.cancelled.set()
                            raise SandboxError("computer_holder_busy")
                        ledger.checkpoint()
                        self._launch(assignment.job_id, assignment=assignment)
                        return
                    current = ledger.computer_active()
                    self.fence_if_needed()
                    if task is not None and task.result.done():
                        result = task.result.result()
                        ledger.computer_settle(task.job_id, result)
                        task.thread.join()
                        self.task = None
                        ledger.checkpoint()
                    elif (
                        task is None
                        and current
                        and current["job_id"]
                        and current["status"] != "cleanup_required"
                    ):
                        # Reserved without a known local holder, or an
                        # explicit cleanup retry. Clean only, never replay.
                        self._launch(current["job_id"])

                owner._with_account(active["key"], drive)
        except ControlBusy:
            # The browser's own guarded handoff can hold G. A busy
            # observation is not evidence that authority was revoked.
            return
        except Exception:
            # A lost native check or uncertain commit can only withdraw input.
            # The next owner tick reconciles the same durable reservation.
            if self.task is not None:
                self.task.cancelled.set()

    def _expired(self):
        if self.owner.mode != "evaluation":
            return
        if self.task is not None:
            self.task.cancelled.set()
            if not self.task.result.done():
                return
            result = self.task.result.result()
            self.task.thread.join()
            self.owner._ledger.computer_restart(
                cleaned=result.cleaned, cleanup_reason=result.reason
            )
            self.task = None
            self.cleanup_after = time.monotonic() + 2
            return
        active = self.owner._ledger.computer_active()
        if active is None or active["reason"] == "job_identity_conflict":
            return
        if active["job_id"] is None:
            self.owner._ledger.computer_restart(cleaned=True)
        elif self.cleanup_retries < 3 and time.monotonic() >= self.cleanup_after:
            self.cleanup_retries += 1
            self._launch(active["job_id"])

    def restart(self, previous=None):
        owner = self.owner
        active = owner._ledger.computer_active()
        if active is None or active["reason"] == "job_identity_conflict":
            return
        result = None
        if active["job_id"] is not None:
            if (
                previous is not None
                and previous.job_id == active["job_id"]
                and previous.result.done()
                and previous.result.result().reason == "job_identity_conflict"
            ):
                result = previous.result.result()
            else:
                result = self.runtime.reap(active["job_id"])
        if owner.mode == "evaluation":
            owner._ledger.computer_restart(
                cleaned=result is None or result.cleaned,
                cleanup_reason=result.reason if result is not None else None,
            )
            owner._ledger.checkpoint()

    def close(self):
        owner = self.owner
        previous = self.task
        if previous is not None:
            previous.cancelled.set()
            previous.thread.join(timeout=30)
            if previous.thread.is_alive():
                raise SandboxError("process_stop_unconfirmed")
            self.task = None
        try:
            with CONTROL.operation(owner, timeout=-1), owner._ledger_context():
                self.restart(previous)
        finally:
            self.runtime.close()
