"""Bounded signed U2 exchanges; an assignment never leaves its original holder."""

from __future__ import annotations

from dataclasses import dataclass
import http.client
from secrets import randbelow
import time

from deeptutor.u2_fixture.identity import WORKER_STAGES
from deeptutor.u2_fixture.workload import digest, encode
from deeptutor.workers import handoff_wire, u2_wire

PROTOCOL = "1.0"
_LIMIT = 32768
_TERMINAL = {
    "read_only",
    "evaluation_expired",
    "inspection_expired",
    "stale_instance",
    "u2_unsupported",
}


class ImpostorError(Exception):
    pass


class Refused(Exception):
    pass


class TerminalRefusal(Exception):
    pass


class Unavailable(Exception):
    pass


class StaleHolder(Refused):
    """The listener authenticated a refusal of this worker session."""


class AttemptClosed(Refused):
    """This fence is closed, independently of the worker session."""


class _Lost(Exception):
    pass


@dataclass(frozen=True, slots=True)
class Assignment:
    run_id: str
    stage: str
    attempt_no: int
    fence: str
    payload: dict
    holder: tuple[str, str]


class Client:
    def __init__(self, worker_id, secret, port, *, timeout=3.0, retries=4, sleep=time.sleep):
        if not isinstance(worker_id, str) or worker_id not in WORKER_STAGES:
            raise ValueError("invalid U2 worker id")
        handoff_wire.sign(secret, "check")
        if (
            type(port) is not int
            or not 1024 <= port <= 65535
            or type(retries) is not int
            or not 1 <= retries <= 8
            or isinstance(timeout, bool)
            or not isinstance(timeout, (int, float))
            or not 0 < timeout <= 10
        ):
            raise ValueError("invalid listener bounds")
        self._worker_id, self._secret, self._port = worker_id, secret, port
        self._timeout, self._retries, self._sleep = timeout, retries, sleep
        self._retry_s, self._sequence = 0.5, 0
        self._holder = (None, None)
        self._stage = WORKER_STAGES[worker_id]

    @property
    def holder(self):
        return self._holder

    def challenge_hello(self):
        for retry in range(self._retries):
            if retry:
                self.wait()
            try:
                status, response = self._send(
                    handoff_wire,
                    "challenge",
                    encode(
                        {
                            "protocol_version": PROTOCOL,
                            "worker_id": self._worker_id,
                        }
                    ),
                    (None, None),
                    0,
                )
                if status != 200:
                    self._refusal(status, response)
                    continue
                challenge = handoff_wire._match(
                    handoff_wire._HEX64, response.get("challenge"), "challenge"
                )
                status, response = self._send(
                    handoff_wire,
                    "hello",
                    encode({"protocol_version": PROTOCOL}),
                    (None, None),
                    0,
                    challenge=challenge,
                )
            except _Lost:
                continue
            except ValueError:
                raise Refused("invalid_hello_response") from None
            if status != 200:
                self._refusal(status, response)
                continue
            try:
                holder = (
                    handoff_wire._match(
                        handoff_wire._UUID4, response["instance_id"], "instance id"
                    ),
                    handoff_wire._match(
                        handoff_wire._UUID4, response["owner_incarnation"], "owner incarnation"
                    ),
                )
                limits = response["limits"]
                if (
                    response["worker_id"] != self._worker_id
                    or holder == self.holder
                    or any(
                        type(limits[name]) is not int or limits[name] <= 0
                        for name in ("lease_ms", "discovery_interval_ms", "discovery_rows")
                    )
                ):
                    raise ValueError()
                self._retry_s = max(0.5, limits["discovery_interval_ms"] / 1000)
            except (ValueError, KeyError, TypeError, OverflowError):
                raise Refused("invalid_hello_response") from None
            self._holder, self._sequence = holder, 0
            return response
        raise Unavailable("hello_unavailable")

    def wait(self):
        self._sleep(self._retry_s * (1 + randbelow(501) / 1000))

    def _exchange(self, operation, raw, holder):
        if self._sequence >= u2_wire.MAX_SEQUENCE:
            raise Refused("worker_session_required")
        self._sequence += 1
        return self._send(u2_wire, operation, raw, holder, self._sequence)

    def _send(self, wire, operation, raw, holder, sequence, *, challenge=None):
        instance, incarnation = holder
        path = wire.PATH_PREFIX + operation
        headers = {
            "Content-Type": "application/json",
            "Connection": "close",
            "X-Aven-Worker": self._worker_id,
            "X-Aven-Sequence": str(sequence),
        }
        signature = None
        if operation != "challenge":
            signature = wire.sign(
                self._secret,
                wire.request_string(
                    "POST",
                    path,
                    self._worker_id,
                    instance,
                    incarnation,
                    sequence,
                    challenge,
                    raw,
                ),
            )
            headers.update(
                {
                    "X-Aven-Instance": instance or "-",
                    "X-Aven-Incarnation": incarnation or "-",
                    "X-Aven-Signature": signature,
                }
            )
            if challenge is not None:
                headers["X-Aven-Challenge"] = challenge
        connection = http.client.HTTPConnection("127.0.0.1", self._port, timeout=self._timeout)
        try:
            connection.request("POST", path, raw, headers)
            response = connection.getresponse()
            body = response.read(_LIMIT + 1)
            status = response.status
            declared = response.getheader("Content-Length")
            response_signature = response.getheader("X-Aven-Signature")
        except (OSError, http.client.HTTPException):
            raise _Lost() from None
        finally:
            connection.close()
        if len(body) > _LIMIT or (declared is not None and declared != str(len(body))):
            raise _Lost()
        value = None
        try:
            if operation == "hello" and status == 200:
                value = wire.strict_json(body)
                instance = value["instance_id"]
            message = wire.response_string(
                self._worker_id, instance, sequence, status, body, signature
            )
        except (ValueError, TypeError, KeyError):
            raise ImpostorError("listener_not_authenticated") from None
        if not wire.verify(self._secret, message, response_signature):
            raise ImpostorError("listener_not_authenticated")
        try:
            value = value if value is not None else wire.strict_json(body)
        except ValueError:
            raise Refused("invalid_u2_response") from None
        versions = (PROTOCOL, "1.1") if operation == "hello" and status == 200 else (PROTOCOL,)
        if not isinstance(value, dict) or value.get("protocol_version") not in versions:
            raise Refused("invalid_u2_response")
        return status, value

    @staticmethod
    def _refusal(status, response, operation=None):
        error = response.get("error")
        code = error.get("code") if isinstance(error, dict) else None
        if not isinstance(code, str):
            raise Refused("invalid_u2_response")
        if code in _TERMINAL:
            raise TerminalRefusal(code)
        if operation is not None and code == "stale_incarnation":
            raise StaleHolder(code)
        if operation == "checkpoint" and code == "attempt_closed":
            raise AttemptClosed(code)
        if code in {
            "worker_credential_required",
            "invalid_request",
            "worker_protocol_mismatch",
        } or (
            status < 500
            and status != 429
            and code not in {"sequence_replayed", "challenge_invalid"}
        ):
            raise Refused(code)

    def _call(self, operation, value, holder):
        raw = encode(value)
        if len(raw) > _LIMIT:
            raise Refused("invalid_request")
        for retry in range(self._retries):
            if retry:
                self.wait()
            if None in holder or holder != self.holder:
                raise Refused("worker_session_required")
            try:
                status, response = self._exchange(operation, raw, holder)
            except _Lost:
                continue
            if status == 200:
                return response
            self._refusal(status, response, operation)
        raise Unavailable(operation + "_unavailable")

    def claim(self):
        holder = self.holder
        response = self._call("claim", {}, holder)
        if response.keys() != {"protocol_version", "assignment"}:
            raise Refused("invalid_u2_claim")
        item = response["assignment"]
        if item is None:
            return None
        try:
            if (
                not isinstance(item, dict)
                or item.keys()
                != {
                    "run_id",
                    "stage",
                    "attempt_no",
                    "fence",
                    "input_sha256",
                    "payload",
                }
                or item["stage"] != self._stage
            ):
                raise ValueError()
            handoff_wire._match(handoff_wire._UUID4, item["run_id"], "run id")
            handoff_wire._match(handoff_wire._UUID4, item["fence"], "fence")
            handoff_wire._match(handoff_wire._HEX64, item["input_sha256"], "input digest")
            if type(item["attempt_no"]) is not int or not 1 <= item["attempt_no"] <= 2:
                raise ValueError()
            payload = item["payload"]
            if (
                not isinstance(payload, dict)
                or payload.keys() != {"snapshot", "checkpoints"}
                or not isinstance(payload["snapshot"], dict)
                or not isinstance(payload["checkpoints"], dict)
                or digest(encode(payload)) != item["input_sha256"]
            ):
                raise ValueError()
        except (ValueError, RecursionError):
            raise Refused("invalid_u2_claim") from None
        return Assignment(
            item["run_id"], self._stage, item["attempt_no"], item["fence"], payload, holder
        )

    def checkpoint(self, assignment, output):
        if assignment.stage != self._stage:
            raise Refused("invalid_u2_assignment")
        response = self._call(
            "checkpoint",
            {
                "run_id": assignment.run_id,
                "attempt_no": assignment.attempt_no,
                "fence": assignment.fence,
                "output": output,
            },
            assignment.holder,
        )
        if response != {"protocol_version": PROTOCOL, "status": "accepted"}:
            raise Refused("invalid_u2_checkpoint_receipt")
        return response
