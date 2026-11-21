"""Bounded synchronous loopback client; no bearer/user/provider credentials."""

from __future__ import annotations

import http.client
import time
from uuid import uuid4

from deeptutor.workers import effects_wire, handoff_wire

from .prepare import canonical_json

PROTOCOL = "1.0"
MAX_RESPONSE = 32768
_TERMINAL = {"read_only", "evaluation_expired", "inspection_expired"}
_FATAL = {
    "worker_credential_required",
    "command_conflict",
    "invalid_request",
    "effects_unsupported",
    "worker_protocol_mismatch",
    "original_unresolved",
}
_STALE = {"stale_instance", "stale_incarnation"}


class WorkerError(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


class ImpostorError(WorkerError):
    pass


class TerminalRefusal(WorkerError):
    pass


class Refused(WorkerError):
    pass


class Unavailable(WorkerError):
    pass


class _Lost(Exception):
    pass


class Client:
    def __init__(self, worker_id, secret, port, *, timeout=3.0, retries=4, sleep=time.sleep):
        handoff_wire.sign(secret, "check")
        handoff_wire._match(handoff_wire._WORKER_ID, worker_id, "worker id")
        if (
            type(port) is not int
            or not 1024 <= port <= 65535
            or type(retries) is not int
            or not 1 <= retries <= 8
        ):
            raise ValueError("invalid listener bounds")
        if (
            isinstance(timeout, bool)
            or not isinstance(timeout, (int, float))
            or not 0 < timeout <= 10
        ):
            raise ValueError("invalid listener bounds")
        self.worker_id, self._secret, self.port = worker_id, secret, port
        self.timeout, self.retries, self.sleep = timeout, retries, sleep
        self.retry_s = 0.5
        self.instance_id = self.incarnation = self.limits = None
        self.sequence = 0

    def _send(self, operation, value, *, handshake=False, challenge=None):
        wire = handoff_wire if handshake else effects_wire
        path, raw = wire.PATH_PREFIX + operation, canonical_json(value)
        if len(raw) > 32768:
            raise Refused("invalid_request")
        headers = {
            "Content-Type": "application/json",
            "X-Aven-Worker": self.worker_id,
            "Connection": "close",
        }
        signature = None
        if operation == "challenge" and handshake:
            sequence, instance, incarnation = 0, None, None
            headers["X-Aven-Sequence"] = "0"
        else:
            if operation == "hello" and handshake:
                sequence, instance, incarnation = 0, None, None
            else:
                if self.instance_id is None or self.sequence >= wire.MAX_SEQUENCE:
                    raise Refused("worker_session_required")
                self.sequence += 1
                sequence, instance, incarnation = self.sequence, self.instance_id, self.incarnation
            signature = wire.sign(
                self._secret,
                wire.request_string(
                    "POST", path, self.worker_id, instance, incarnation, sequence, challenge, raw
                ),
            )
            headers.update(
                {
                    "X-Aven-Instance": instance or "-",
                    "X-Aven-Incarnation": incarnation or "-",
                    "X-Aven-Sequence": str(sequence),
                    "X-Aven-Signature": signature,
                }
            )
            if challenge is not None:
                headers["X-Aven-Challenge"] = challenge
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=self.timeout)
        try:
            connection.request("POST", path, raw, headers)
            response = connection.getresponse()
            payload = response.read(MAX_RESPONSE + 1)
            status, response_signature = response.status, response.getheader("X-Aven-Signature")
            declared = response.getheader("Content-Length")
        except (OSError, http.client.HTTPException):
            raise _Lost() from None
        finally:
            connection.close()
        if len(payload) > MAX_RESPONSE or (
            declared is not None and (not declared.isdigit() or int(declared) != len(payload))
        ):
            raise _Lost()
        parsed = None
        response_instance = instance
        if handshake and operation == "hello" and status == 200:
            try:
                parsed = wire.strict_json(payload)
                response_instance = parsed["instance_id"]
            except (ValueError, TypeError, KeyError):
                raise ImpostorError("listener_not_authenticated") from None
        try:
            response_message = wire.response_string(
                self.worker_id, response_instance, sequence, status, payload, signature
            )
            if not wire.verify(self._secret, response_message, response_signature):
                raise ValueError()
        except ValueError:
            raise ImpostorError("listener_not_authenticated") from None
        try:
            parsed = parsed if parsed is not None else wire.strict_json(payload)
            if not isinstance(parsed, dict) or parsed.get("protocol_version") not in ("1.0", "1.1"):
                raise ValueError()
        except ValueError:
            raise _Lost() from None
        return status, parsed

    @staticmethod
    def _classify(status, response):
        error = response.get("error")
        code = error.get("code") if isinstance(error, dict) else "operation_unavailable"
        if code in _TERMINAL:
            raise TerminalRefusal(code)
        if code in _FATAL or (status == 409 and code not in _STALE and code != "sequence_replayed"):
            raise Refused(code)
        return code

    def challenge_hello(self):
        for number in range(self.retries):
            if number:
                self.sleep(self.retry_s)
            try:
                status, response = self._send(
                    "challenge",
                    {"protocol_version": PROTOCOL, "worker_id": self.worker_id},
                    handshake=True,
                )
                if status != 200:
                    self._classify(status, response)
                    continue
                challenge = response.get("challenge")
                handoff_wire._match(handoff_wire._HEX64, challenge, "challenge")
                status, response = self._send(
                    "hello", {"protocol_version": PROTOCOL}, handshake=True, challenge=challenge
                )
            except _Lost:
                continue
            if status != 200:
                self._classify(status, response)
                continue
            try:
                handoff_wire._match(handoff_wire._UUID4, response["instance_id"], "instance id")
                handoff_wire._match(
                    handoff_wire._UUID4, response["owner_incarnation"], "owner incarnation"
                )
                if response["worker_id"] != self.worker_id:
                    raise ValueError()
                limits = response["limits"]
                for name in ("lease_ms", "discovery_interval_ms", "discovery_rows"):
                    if type(limits[name]) is not int or limits[name] <= 0:
                        raise ValueError()
                self.retry_s = max(0.5, limits["discovery_interval_ms"] / 1000)
                self.instance_id, self.incarnation, self.limits = (
                    response["instance_id"],
                    response["owner_incarnation"],
                    limits,
                )
                self.sequence = 0
            except (ValueError, KeyError, TypeError):
                raise Refused("invalid_hello_response") from None
            return response
        raise Unavailable("hello_unavailable")

    def _call(self, operation, value, command_id=None):
        for number in range(self.retries):
            if number:
                self.sleep(self.retry_s)
            try:
                status, response = self._send(operation, value)
            except _Lost:
                continue
            if "error" not in response:
                if status == 200 or (
                    command_id is not None and response.get("command_id") == command_id
                ):
                    return response
                continue
            if operation == "result" and response["error"].get("code") == "original_unresolved":
                return None
            code = self._classify(status, response)
            if code in _STALE:
                self.challenge_hello()
                if command_id is not None:
                    original = self.result(command_id)
                    if original is not None:
                        return original
                    # No command is replayed under a new holder. Discovery may
                    # later expose a genuine new preparation with a fresh ID.
                    raise Refused(code)
                if operation == "renew":
                    raise Refused(code)
        raise Unavailable(operation + "_unavailable")

    def discover(self):
        response = self._call("discover", {"protocol_version": PROTOCOL})
        handles = response.get("handles")
        if not isinstance(handles, list) or len(handles) > 8:
            raise Refused("invalid_discovery_response")
        for handle in handles:
            if not isinstance(handle, dict) or set(handle) != {"intent_id", "generation"}:
                raise Refused("invalid_discovery_response")
            try:
                handoff_wire._match(handoff_wire._UUID4, handle["intent_id"], "intent id")
                if (
                    type(handle["generation"]) is not int
                    or not 1 <= handle["generation"] <= handoff_wire.MAX_SEQUENCE
                ):
                    raise ValueError()
            except ValueError:
                raise Refused("invalid_discovery_response") from None
        return handles

    def _command(self, operation, fields, command_id):
        command_id = command_id or str(uuid4())
        return self._call(
            operation,
            {
                "protocol_version": PROTOCOL,
                "command_id": command_id,
                "command": {"operation": operation, **fields},
            },
            command_id,
        )

    def claim(self, intent_id, generation, command_id=None):
        return self._command(
            "claim", {"intent_id": intent_id, "generation": generation}, command_id
        )

    def propose(
        self, intent_id, generation, preparation_no, fence, draft, command_id=None, *, fixture_units
    ):
        return self._command(
            "propose",
            {
                "intent_id": intent_id,
                "generation": generation,
                "preparation_no": preparation_no,
                "fence": fence,
                "draft": draft,
                "fixture_units": fixture_units,
            },
            command_id,
        )

    def release(
        self, intent_id, generation, preparation_no, fence, command_id=None, *, fixture_units
    ):
        return self._command(
            "release",
            {
                "intent_id": intent_id,
                "generation": generation,
                "preparation_no": preparation_no,
                "fence": fence,
                "fixture_units": fixture_units,
            },
            command_id,
        )

    def renew(self, intent_id, generation, preparation_no, fence):
        return self._call(
            "renew",
            {
                "protocol_version": PROTOCOL,
                "intent_id": intent_id,
                "generation": generation,
                "preparation_no": preparation_no,
                "fence": fence,
            },
        )

    def result(self, command_id):
        return self._call("result", {"protocol_version": PROTOCOL, "command_id": command_id})
