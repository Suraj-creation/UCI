"""Trusted closed-form controller for the qualified Windows Chromium image.

The DevTools pipe is private to the supervisor. There is no public CDP, shell,
URL, selector, filesystem path or evaluation-string capability.
"""

import base64
from dataclasses import dataclass
import json
import logging
import re
import time
from uuid import UUID

from .computer_models import CLEANUP_WITNESS_FAILURES
from .computer_sandbox import SandboxError, SandboxJob, recover_job

VERSION = "143.0.7499.4"
PRODUCT = f"HeadlessChrome/{VERSION}"
log = logging.getLogger(__name__)
REPORT_NAME = "reading-report.txt"
_FORM = """<!doctype html><meta charset=utf-8>
<meta http-equiv=Content-Security-Policy content="default-src 'none'; script-src 'unsafe-inline'; form-action 'none'; base-uri 'none'">
<title>Reading room worksheet</title><h1>Reading room worksheet</h1>
<label>Room <input id=room required maxlength=80></label>
<label>Window <select id=slot><option value=morning>Morning</option><option value=afternoon>Afternoon</option></select></label>
<button id=generate>Generate report</button><output id=result>Ready</output>
<script>
document.getElementById('generate').onclick=async()=>{
 const room=document.getElementById('room');
 if(!room.reportValidity())return;
 const root=await navigator.storage.getDirectory();
 const file=await root.getFileHandle('reading-report.txt',{create:true});
 const writer=await file.createWritable();
 await writer.write('Reading room: '+room.value+'\\nWindow: '+document.getElementById('slot').value+'\\n');
 await writer.close();
 document.getElementById('result').value='Report generated';
};
</script>"""
_FORM_URL = "https://aven-fixture.invalid/worksheet"
_PAGE_BYTES = base64.b64encode(_FORM.encode()).decode()
_FLAGS = (
    "--headless",
    "--single-process",
    "--no-sandbox",
    "--disable-gpu",
    "--disable-software-rasterizer",
    "--disable-background-networking",
    "--disable-component-update",
    "--disable-extensions",
    "--disable-crash-reporter",
    "--no-first-run",
    "--no-default-browser-check",
    "--no-startup-window",
)


@dataclass(frozen=True, slots=True)
class ComputerResult:
    cleaned: bool
    succeeded: bool
    artifact: bytes | None
    reason: str | None


def _cleanup_reason(exc):
    if isinstance(exc, SandboxError) and str(exc) in CLEANUP_WITNESS_FAILURES:
        return str(exc)
    return "cleanup_unconfirmed"


class _Pipe:
    def __init__(self, job, permit, cancelled):
        self.job = job
        self.deadline = time.monotonic() + 20
        self.permit, self.cancelled = permit, cancelled
        self.sequence = 0
        self.session = None

    def _receive(self):
        raw = self.job.read_line(
            timeout=max(0, self.deadline - time.monotonic()),
            limit=65536,
            delimiter=b"\0",
            cancelled=self.cancelled,
        )
        result = json.loads(raw[:-1])
        if not isinstance(result, dict):
            raise SandboxError("invalid_browser_message")
        return result

    def _send(self, method, values=None, *, browser=False, operator_input=False):
        self.sequence += 1
        message = {"id": self.sequence, "method": method, "params": values or {}}
        if self.session and not browser:
            message["sessionId"] = self.session
        data = json.dumps(message, ensure_ascii=True, separators=(",", ":")).encode() + b"\0"
        with self.permit(
            check_account=operator_input or method == "Page.navigate" or method.startswith("Input.")
        ):
            self.job.write(data)
        return self.sequence

    def call(self, method, values=None, *, operator_input=False):
        matching = self._send(method, values, operator_input=operator_input)
        for _ in range(256):
            reply = self._receive()
            if reply.get("method") == "Fetch.requestPaused":
                params = reply["params"]
                request = params["request"]
                if (
                    request["url"] != _FORM_URL
                    or request["method"] != "GET"
                    or params["resourceType"] != "Document"
                ):
                    raise SandboxError("fixture_navigation_denied")
                self._send(
                    "Fetch.fulfillRequest",
                    {
                        "requestId": params["requestId"],
                        "responseCode": 200,
                        "responseHeaders": [
                            {"name": "Content-Type", "value": "text/html; charset=utf-8"}
                        ],
                        "body": _PAGE_BYTES,
                    },
                )
            if reply.get("id") == matching:
                if "error" in reply:
                    raise SandboxError("browser_command_failed")
                return reply["result"]
        raise SandboxError("browser_event_limit")

    def evaluate(self, expression, *, operator_input=False):
        reply = self.call(
            "Runtime.evaluate",
            {"expression": expression, "returnByValue": True, "awaitPromise": True},
            operator_input=operator_input,
        )
        if reply.get("exceptionDetails"):
            raise SandboxError("browser_document_changed")
        return reply["result"].get("value")

    def open(self):
        if self.call("Browser.getVersion").get("product") != PRODUCT:
            raise SandboxError("browser_runtime_mismatch")
        target = self.call("Target.createTarget", {"url": "about:blank"})["targetId"]
        self.session = self.call("Target.attachToTarget", {"targetId": target, "flatten": True})[
            "sessionId"
        ]
        self.call("Fetch.enable", {"patterns": [{"urlPattern": "*", "requestStage": "Request"}]})
        self.call("Page.enable")
        self.call("Page.navigate", {"url": _FORM_URL})
        while self.evaluate("document.title") != "Reading room worksheet":
            if time.monotonic() >= self.deadline:
                raise SandboxError("fixture_not_loaded")
            time.sleep(0.02)

    def fill(self, draft, window):
        if (
            not isinstance(draft, str)
            or not re.fullmatch(r"[A-Za-z0-9 .-]{1,80}", draft)
            or not draft.strip()
            or draft.strip() != draft
            or window not in ("morning", "afternoon")
        ):
            raise SandboxError("invalid_fixture_input")
        if (
            self.evaluate(
                "document.getElementById('room').focus(); document.activeElement.id",
                operator_input=True,
            )
            != "room"
        ):
            raise SandboxError("fixture_input_unavailable")
        self.call("Input.insertText", {"text": draft})
        # The only selectable values are known runner literals.
        choice = "'morning'" if window == "morning" else "'afternoon'"
        self.evaluate(f"document.getElementById('slot').value={choice}", operator_input=True)
        observed = self.evaluate(
            "[document.getElementById('room').value,document.getElementById('slot').value]"
        )
        if observed != [draft, window]:
            raise SandboxError("fixture_input_unconfirmed")

    def generate(self, draft, window):
        x, y = self.evaluate(
            "(()=>{const r=document.getElementById('generate').getBoundingClientRect();"
            "return [r.x+r.width/2,r.y+r.height/2]})()"
        )
        for kind, buttons in (("mousePressed", 1), ("mouseReleased", 0)):
            self.call(
                "Input.dispatchMouseEvent",
                {
                    "type": kind,
                    "x": x,
                    "y": y,
                    "button": "left",
                    "buttons": buttons,
                    "clickCount": 1,
                },
            )
        while self.evaluate("document.getElementById('result').value") != "Report generated":
            if time.monotonic() >= self.deadline:
                raise SandboxError("fixture_submit_unconfirmed")
            time.sleep(0.02)
        observed = self.evaluate(
            "(async()=>{const dir=await navigator.storage.getDirectory();"
            "const file=await (await dir.getFileHandle('reading-report.txt')).getFile();"
            "return file.size<=160?await file.text():null})()"
        )
        if observed != f"Reading room: {draft}\nWindow: {window}\n":
            raise SandboxError("workspace_artifact_mismatch")
        return observed.encode("ascii")


def run_browser_step(executable, scratch_root, assignment, *, permit, cancelled):
    job_id = UUID(assignment.job_id)
    job = SandboxJob(scratch_root / job_id.hex, job_id)
    artifact = reason = None
    completed = False
    try:
        job.launch(
            executable,
            [*_FLAGS, "--user-data-dir=" + str(job.scratch / "profile")],
            b"",
            cdp=True,
            permit=permit,
        )
        pipe = _Pipe(job, permit, cancelled)
        pipe.open()
        if assignment.action in ("fill", "generate"):
            pipe.fill(assignment.draft, assignment.window)
        if assignment.action == "generate":
            artifact = pipe.generate(assignment.draft, assignment.window)
        completed = True
    except Exception as exc:
        code = str(exc) if isinstance(exc, SandboxError) else getattr(exc, "winerror", None)
        log.info(
            "Computer step %s %s could not confirm a result (%s %s)",
            assignment.job_id,
            assignment.action,
            type(exc).__name__,
            code,
        )
        reason = "step_unconfirmed"
    if completed:
        # This courtesy close can fail even when the kernel can reap the job.
        try:
            job.write(b'{"id":0,"method":"Browser.close"}\0')
            closing = time.monotonic() + 0.75
            while job.active_processes() and time.monotonic() < closing:
                time.sleep(0.025)
        except Exception:
            log.debug("Graceful close unavailable for computer step %s", assignment.job_id)
    try:
        job.stop()
    except Exception as exc:
        log.warning(
            "Computer step %s cleanup unconfirmed (%s %s)",
            assignment.job_id,
            type(exc).__name__,
            getattr(exc.__cause__ or exc, "winerror", None),
        )
        reason = "job_identity_conflict" if job.conflict else _cleanup_reason(exc)
        return ComputerResult(False, False, None, reason)
    return ComputerResult(True, completed, artifact, reason)


def clean_browser_step(scratch_root, job_id):
    identity = UUID(job_id)
    try:
        recover_job(scratch_root / identity.hex, identity)
    except Exception as exc:
        return ComputerResult(False, False, None, _cleanup_reason(exc))
    return ComputerResult(True, False, None, "step_unconfirmed")
