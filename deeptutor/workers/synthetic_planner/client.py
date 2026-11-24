"""Signing loopback client for the private handoff listener (127.0.0.1 only)."""

from __future__ import annotations

import http.client
import time
import uuid

from deeptutor.workers import handoff_wire as wire
from deeptutor.workers.synthetic_planner.planner import canonical_json, payload_digest

PROTOCOL = "1.0"  # challenge, hello, discover, renew and result stay 1.0 at every store level
REPORTING_PROTOCOL = (
    "1.1"  # command envelopes at a level 3 store carry the cumulative fixture units
)
_MAX_RESPONSE = 1 << 20
TERMINAL_CODES = frozenset({"read_only", "evaluation_expired", "inspection_expired"})
FATAL_CODES = frozenset(
    {
        "worker_credential_required",
        "command_conflict",
        "invalid_request",
        "worker_protocol_mismatch",
    }
)
STALE_CODES = frozenset({"stale_instance", "stale_incarnation"})


class WorkerError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


class ImpostorError(WorkerError):
    """The listener's response was unsigned or signed wrongly."""


class TerminalRefusal(WorkerError):
    """The owner is read-only or the evaluation ended: stop, do not retry."""


class Refused(WorkerError):
    """A definite, non-retryable refusal (renew refusals, fatal request errors)."""


class Unavailable(WorkerError):
    """Bounded retries ran out."""


class _Lost(Exception):
    pass


def _body(value: dict) -> bytes:
    return canonical_json(value)


class Client:
    def __init__(self, worker_id, secret, port, *, timeout=10.0, retries=30, sleep=time.sleep):
        wire.sign(secret, "check")  # refuse a malformed secret early
        self.worker_id, self._secret, self.port = worker_id, secret, int(port)
        self.timeout, self.retries, self.sleep = timeout, retries, sleep
        self.retry_s = 0.5
        self.instance_id = self.incarnation = None
        self.sequence = 0
        self.limits = None
        self.protocol = PROTOCOL  # the command envelope protocol the store announced at hello

    # -- one signed exchange -------------------------------------------------

    def _send(self, op: str, body: dict, challenge=None):
        path = wire.PATH_PREFIX + op
        data = _body(body)
        headers = {"Content-Type": "application/json", "X-Aven-Worker": self.worker_id}
        request_signature = None
        if op == "challenge":
            sequence = 0
            headers["X-Aven-Sequence"] = "0"
        else:
            if op == "hello":
                sequence, instance, incarnation = 0, None, None
            else:
                self.sequence += 1
                sequence, instance, incarnation = self.sequence, self.instance_id, self.incarnation
            request_signature = wire.sign(
                self._secret,
                wire.request_string(
                    "POST", path, self.worker_id, instance, incarnation, sequence, challenge, data
                ),
            )
            headers.update(
                {
                    "X-Aven-Instance": instance or "-",
                    "X-Aven-Incarnation": incarnation or "-",
                    "X-Aven-Sequence": str(sequence),
                    "X-Aven-Signature": request_signature,
                }
            )
            if challenge is not None:
                headers["X-Aven-Challenge"] = challenge
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=self.timeout)
        try:
            connection.request("POST", path, data, headers)
            response = connection.getresponse()
            payload = response.read(_MAX_RESPONSE + 1)
            status, signature = response.status, response.getheader("X-Aven-Signature")
            declared = response.getheader("Content-Length")
        except (OSError, http.client.HTTPException) as error:
            raise _Lost() from error
        finally:
            connection.close()
        if len(payload) > _MAX_RESPONSE:
            raise _Lost()
        if declared is not None and (not declared.isdigit() or int(declared) != len(payload)):
            # Cut short after the headers: a lost reply, never an impostor.
            raise _Lost()
        response_instance = self.instance_id if op not in ("hello", "challenge") else None
        parsed = None
        if op == "hello" and status == 200:
            try:
                parsed = wire.strict_json(payload)
                response_instance = parsed["instance_id"]
            except (ValueError, KeyError, TypeError):
                raise ImpostorError("listener_not_authenticated") from None
        try:
            message = wire.response_string(
                self.worker_id, response_instance, sequence, status, payload, request_signature
            )
        except ValueError:
            raise ImpostorError("listener_not_authenticated") from None
        if not wire.verify(self._secret, message, signature):
            raise ImpostorError("listener_not_authenticated")
        try:
            parsed = parsed if parsed is not None else wire.strict_json(payload)
        except ValueError:
            raise _Lost() from None
        if not isinstance(parsed, dict):
            raise _Lost()
        return status, parsed

    # -- hello ---------------------------------------------------------------

    def challenge_hello(self) -> dict:
        """Fetch a challenge and say hello; a new instance replaces any earlier one."""
        for attempt in range(self.retries):
            if attempt:
                self.sleep(self.retry_s)
            try:
                status, obj = self._send(
                    "challenge", {"protocol_version": PROTOCOL, "worker_id": self.worker_id}
                )
                if status != 200:
                    self._classify(status, obj, command_id=None)
                    continue
                status, obj = self._send(
                    "hello", {"protocol_version": PROTOCOL}, challenge=obj["challenge"]
                )
            except _Lost:
                continue
            if status != 200:
                self._classify(status, obj, command_id=None)
                continue
            protocol = obj.get("protocol_version", PROTOCOL)
            if protocol not in (PROTOCOL, REPORTING_PROTOCOL):
                raise Refused("worker_protocol_unsupported")
            self.protocol = protocol
            self.instance_id, self.incarnation = obj["instance_id"], obj["owner_incarnation"]
            self.sequence, self.limits = 0, obj["limits"]
            self.retry_s = obj["limits"]["discovery_interval_ms"] / 1000
            return obj
        raise Unavailable("hello_unavailable")

    # -- generic call with retry ---------------------------------------------

    @staticmethod
    def _classify(status, obj, command_id):
        """Raise for terminal or fatal errors; return the error code for retryable ones."""
        error = obj.get("error")
        code = error.get("code") if isinstance(error, dict) else "bad_response"
        if code in TERMINAL_CODES:
            raise TerminalRefusal(code)
        if code in FATAL_CODES or (
            status == 409 and code not in STALE_CODES and code != "sequence_replayed"
        ):
            raise Refused(code)
        return code

    def _call(self, op: str, body: dict, command_id=None):
        final_report = op == "release" and self.reports_units
        for attempt in range(self.retries):
            if attempt:
                self.sleep(self.retry_s)
            try:
                status, obj = self._send(op, body)
            except _Lost:
                continue
            if "error" not in obj:
                if status == 200 or (
                    obj.get("command_id") is not None
                    and obj.get("command_id") == body.get("command_id", command_id)
                ):
                    return obj
                continue
            if op == "result" and obj["error"].get("code") == "original_unresolved":
                return None
            code = self._classify(status, obj, command_id)
            if code in STALE_CODES:
                self.challenge_hello()
                if command_id is not None:
                    resolved = self.result(command_id)
                    if resolved is not None:
                        return resolved
                if final_report:
                    # Late evidence belongs to the original instance. Lookup may recover
                    # its receipt, but re-hello cannot give this release a new holder.
                    raise Refused(code)
        raise Unavailable(op + "_unavailable")

    # -- operations ------------------------------------------------------------

    def discover(self) -> list:
        return self._call("discover", {"protocol_version": PROTOCOL})["handles"]

    def renew(self, assignment_id, attempt_no, fence) -> dict:
        return self._call(
            "renew",
            {
                "protocol_version": PROTOCOL,
                "assignment_id": assignment_id,
                "attempt_no": attempt_no,
                "fence": fence,
            },
        )

    def result(self, command_id):
        """The stored receipt for a command id, or None when the owner holds none."""
        return self._call("result", {"protocol_version": PROTOCOL, "command_id": command_id})

    @property
    def reports_units(self) -> bool:
        """True when the store announced protocol 1.1: writes carry the cumulative fixture units."""
        return self.protocol == REPORTING_PROTOCOL

    def _report(self, fixture_units):
        """The report field of a write: required at 1.1, never sent (not even null) at 1.0."""
        if not self.reports_units:
            return {}
        if fixture_units is None:
            raise ValueError("fixture_units is required at protocol 1.1")
        return {"fixture_units": fixture_units}

    def _command(self, operation, fields, command_id):
        command_id = command_id or str(uuid.uuid4())
        op = operation.replace("_", "-")
        body = {
            "protocol_version": self.protocol,
            "command_id": command_id,
            "command": {"operation": operation, **fields},
        }
        return self._call(op, body, command_id=command_id)

    def claim(self, assignment_id, command_id=None):
        return self._command("claim", {"assignment_id": assignment_id}, command_id)

    def checkpoint(
        self, assignment_id, attempt_no, fence, seq, payload, command_id=None, *, fixture_units=None
    ):
        return self._command(
            "checkpoint",
            {
                "assignment_id": assignment_id,
                "attempt_no": attempt_no,
                "fence": fence,
                "seq": seq,
                "payload": payload,
                "digest": payload_digest(payload),
                **self._report(fixture_units),
            },
            command_id,
        )

    def propose(
        self, assignment_id, attempt_no, fence, seq, plan, command_id=None, *, fixture_units=None
    ):
        return self._command(
            "propose_plan",
            {
                "assignment_id": assignment_id,
                "attempt_no": attempt_no,
                "fence": fence,
                "seq": seq,
                "plan": plan,
                "digest": payload_digest(plan),
                **self._report(fixture_units),
            },
            command_id,
        )

    def release(self, assignment_id, attempt_no, fence, command_id=None, *, fixture_units=None):
        return self._command(
            "release",
            {
                "assignment_id": assignment_id,
                "attempt_no": attempt_no,
                "fence": fence,
                **self._report(fixture_units),
            },
            command_id,
        )
