"""N8 dispatch and reaping under the existing native owner and arbitration G."""

from concurrent.futures import Future
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
import threading
import time

from .arbitration import CONTROL, ControlBusy
from .computer_browser import ComputerResult, clean_browser_step, run_browser_step
from .computer_config import read_computer, verify_computer_image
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
        self.owner, self.binding = owner, binding
        self.task = None
        self.next_tick = time.monotonic()
        self.cleanup_retries = 0
        self.cleanup_after = 0.0
        self.image = verify_computer_image(binding)

    def wait(self):
        return max(0, self.next_tick - time.monotonic())

    def _launch(self, job_id, *, assignment=None):
        owner = self.owner
        cancelled = threading.Event()
        result = Future()

        @contextmanager
        def permit(*, check_account=True):
            deadline = time.monotonic() + 3
            expiry = datetime.fromisoformat(assignment.expires_at)

            def check():
                if cancelled.is_set() or owner._closing or datetime.now(UTC) >= expiry:
                    raise SandboxError("fenced")

            with ExitStack() as stack:
                while True:
                    check()
                    try:
                        stack.enter_context(CONTROL.source_update(blocking=False))
                    except ControlBusy:
                        if time.monotonic() >= deadline:
                            raise SandboxError("arbitration_unavailable") from None
                        time.sleep(0.01)
                    else:
                        break
                # The same G orders both source revocation and the actual
                # resume/input. The thread has no ledger handle or authority.
                if check_account:
                    current, _ = read_profile(qualify_storage(owner._home))
                    found = read_computer(owner._home, current, owner._memory_binding)
                    if (current.initialization != "ready" or current.authority != owner.profile.authority
                            or current.read_only(owner.mode) or found != self.binding):
                        raise SandboxError("computer_authority_changed")
                    stack.enter_context(owner._recheck(*assignment.key[:2], write=True))
                check()
                yield

        def run():
            try:
                if assignment is None:
                    value = clean_browser_step(self.binding.scratch, job_id)
                else:
                    value = run_browser_step(self.binding.executable, self.binding.scratch, assignment,
                                             permit=permit, cancelled=cancelled.is_set)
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
            if active is None or active["status"] == "stopping" or active["job_id"] != self.task.job_id:
                self.task.cancelled.set()

    def tick(self):
        if self.wait():
            return
        self.next_tick = time.monotonic() + 0.4
        owner = self.owner
        try:
            with CONTROL.operation(owner, timeout=0.1), owner._ledger_context():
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
                if (task is not None and not task.result.done()
                        and not task.cancelled.is_set() and active["status"] == "executing"
                        and datetime.now(UTC) < datetime.fromisoformat(active["expires_at"])):
                    # The holder revalidates under G at actual input. No
                    # account probe or write transaction on a quiet tick.
                    return
                current, _ = read_profile(qualify_storage(owner._home))
                owner._check_registration(current)
                if owner._closing or owner._terminal or current.authority != owner.profile.authority:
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
                    assignment = ledger.computer_advance(active, denied=denied)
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
                    elif task is None and current and current["job_id"] and current["status"] != "cleanup_required":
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
            cleaned = self.task.result.result().cleaned
            self.task.thread.join()
            self.task = None
            self.owner._ledger.computer_restart(cleaned=cleaned)
            self.cleanup_after = time.monotonic() + 2
            return
        active = self.owner._ledger.computer_active()
        if active is None:
            return
        if active["job_id"] is None:
            self.owner._ledger.computer_restart(cleaned=True)
        elif self.cleanup_retries < 3 and time.monotonic() >= self.cleanup_after:
            self.cleanup_retries += 1
            self._launch(active["job_id"])

    def restart(self):
        owner = self.owner
        active = owner._ledger.computer_active()
        if active is None:
            return
        cleaned = True
        if active["job_id"] is not None:
            cleaned = clean_browser_step(self.binding.scratch, active["job_id"]).cleaned
        if owner.mode == "evaluation":
            owner._ledger.computer_restart(cleaned=cleaned)
            owner._ledger.checkpoint()

    def close(self):
        owner = self.owner
        if self.task is not None:
            self.task.cancelled.set()
            self.task.thread.join(timeout=30)
            if self.task.thread.is_alive():
                raise SandboxError("process_stop_unconfirmed")
            self.task = None
        try:
            with CONTROL.operation(owner, timeout=-1), owner._ledger_context():
                self.restart()
        finally:
            self.image.close()
