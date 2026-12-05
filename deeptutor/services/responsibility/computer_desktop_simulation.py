"""Offline worksheet simulator implementing the existing computer holder contract.

The trusted owner can exercise the desktop adapter contract through this
module. A production computer runtime cannot select it.
"""

from contextlib import suppress
from pathlib import Path
from threading import Event
from uuid import UUID

from pydantic import TypeAdapter

from .computer_browser import REPORT_NAME, ComputerResult
from .computer_models import Draft, Window
from .computer_sandbox import SandboxError
from .computer_store import _report


class DesktopWorksheetSimulation:
    """One private scratch directory and three closed worksheet input events."""

    def __init__(self, scratch: Path):
        self.scratch = scratch
        self.contact = Event()
        self.contact.set()

    @property
    def available(self):
        return self.contact.is_set()

    def _job(self, job_id):
        parsed = UUID(job_id)
        if parsed.version != 4 or str(parsed) != job_id:
            raise SandboxError("bad_job_identity")
        return self.scratch / parsed.hex

    def execute(self, assignment, *, permit, cancelled):
        report = None
        reason = None
        try:

            def check():
                if not self.available:
                    raise SandboxError("desktop_host_unavailable")
                if cancelled():
                    raise SandboxError("fenced")

            with permit():
                check()
                job = self._job(assignment.job_id)
                job.mkdir()
                match assignment.action:
                    case "open":
                        (job / "worksheet").write_text("Reading room worksheet\n", encoding="utf-8")
                    case "fill" | "generate":
                        draft = TypeAdapter(Draft).validate_python(assignment.draft)
                        window = TypeAdapter(Window).validate_python(assignment.window)
                        form = job / "worksheet"
                        form.write_bytes(_report(draft, window))
                        if assignment.action == "generate":
                            form.rename(job / REPORT_NAME)
                            report = (job / REPORT_NAME).read_bytes()
                    case _:
                        raise SandboxError("desktop_action_unsupported")
                check()
        except SandboxError as exc:
            reason = str(exc)
        except (OSError, ValueError):
            reason = "desktop_step_failed"
        cleaned = self.reap(assignment.job_id)
        if not cleaned.cleaned:
            return cleaned
        return ComputerResult(True, reason is None, report if reason is None else None, reason)

    def reap(self, job_id):
        if not self.available:
            return ComputerResult(False, False, None, "process_stop_unconfirmed")
        try:
            job = self._job(job_id)
            with suppress(FileNotFoundError):
                for file in ("worksheet", REPORT_NAME):
                    (job / file).unlink(missing_ok=True)
                job.rmdir()
        except (OSError, ValueError, SandboxError):
            return ComputerResult(False, False, None, "scratch_cleanup_unconfirmed")
        return ComputerResult(True, False, None, None)
