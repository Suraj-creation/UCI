"""Private loopback listener for registered planner workers (plan §5.2).

A separate ASGI application on its own 127.0.0.1 socket, never mounted on the
public application. Before anything reaches the owner worker port, a request
must name a registered worker, carry no user credential, fit the body cap and
carry a valid HMAC signature with a sequence strictly greater than the last one
accepted for its instance. A command envelope must speak the protocol the store
announced at hello (`worker_protocol_mismatch` otherwise, before the owner).
Sequences are kept only for instances this listener said hello to (at most one
live instance per registered worker); a challenge is single-use, one per
worker, and expires after `queue_wait_ms`. Every response to a registered
worker is signed, errors included; unknown workers and malformed headers get an
unsigned 401.
"""

from __future__ import annotations

import hmac
import json
import os
import re
import secrets
import socket
import time

from pydantic import ValidationError
import uvicorn

from deeptutor.services.responsibility.handoff_models import (
    ChallengeRequest,
    ChallengeResult,
    DiscoverRequest,
    HelloRequest,
    RenewRequest,
    ResultRequest,
    TransportErrorBody,
    WorkerCommandEnvelope,
    WorkerProof,
    WorkerTransportError,
)
from deeptutor.services.responsibility.owner import OwnerError
from deeptutor.workers import handoff_wire as wire

HOST = "127.0.0.1"
_UUID4 = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}")
_HEX64 = re.compile(r"[0-9a-f]{64}")
_WORKER = re.compile(r"w_[a-z0-9-]{1,32}")
_DECIMAL = re.compile(r"0|[1-9][0-9]*")
_STALE = frozenset({"stale_instance", "stale_incarnation"})
_STATUS = {
    "not_found": 404,
    "worker_credential_required": 401,
    "challenge_invalid": 401,
    "sequence_replayed": 409,
    "stale_instance": 409,
    "stale_incarnation": 409,
    "command_conflict": 409,
    "stale_fence": 409,
    "attempt_closed": 409,
    "lease_expired": 409,
    "parent_not_eligible": 409,
    "account_access_lost": 409,
    "invalid_request": 422,
    "worker_protocol_mismatch": 422,
    "discovery_rate_limited": 429,
}
_clock = time.monotonic
_COMMANDS = {"claim": "claim", "checkpoint": "checkpoint", "propose-plan": "propose_plan", "release": "release"}


class _Malformed(Exception):
    pass


def _json(value) -> bytes:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()


def _error_body(code, outcome="not_applied", command_id=None) -> tuple[int, bytes]:
    value = WorkerTransportError(error=TransportErrorBody(
        code=code, message=code.replace("_", " ").capitalize() + ".", outcome=outcome,
        command_id=command_id,
    ))
    return _STATUS.get(code, 503), _json(value.model_dump(mode="json", exclude_none=True))


class _Exchange:
    """Header facts of one request from a registered worker; signs its replies."""

    def __init__(self, operation, worker_id, secret, header):
        self.operation, self.worker_id, self._secret = operation, worker_id, secret
        sequence = header("x-aven-sequence")
        self.instance_id = self.incarnation = self.challenge = self.signature = None
        if operation == "challenge":
            if sequence not in (None, "0"):
                raise _Malformed()
            self.sequence = 0
            return
        if sequence is None or not _DECIMAL.fullmatch(sequence) or int(sequence) > wire.MAX_SEQUENCE:
            raise _Malformed()
        self.sequence = int(sequence)
        self.signature = header("x-aven-signature")
        if self.signature is None or not _HEX64.fullmatch(self.signature):
            raise _Malformed()
        instance, incarnation, challenge = (
            header("x-aven-instance"), header("x-aven-incarnation"), header("x-aven-challenge")
        )
        if operation == "hello":
            if instance != "-" or incarnation != "-" or self.sequence != 0:
                raise _Malformed()
            if challenge is None or not _HEX64.fullmatch(challenge):
                raise _Malformed()
            self.challenge = challenge
        else:
            if challenge is not None or not all(
                value is not None and _UUID4.fullmatch(value) for value in (instance, incarnation)
            ):
                raise _Malformed()
            self.instance_id, self.incarnation = instance, incarnation

    def verified(self, body: bytes) -> bool:
        message = wire.request_string(
            "POST", wire.PATH_PREFIX + self.operation, self.worker_id, self.instance_id,
            self.incarnation, self.sequence, self.challenge, body,
        )
        return wire.verify(self._secret, message, self.signature)

    def reply(self, status, body, instance_id=None):
        message = wire.response_string(
            self.worker_id, instance_id or self.instance_id, self.sequence, status, body, self.signature
        )
        return status, body, wire.sign(self._secret, message)

    def error(self, code, outcome="not_applied", command_id=None):
        return self.reply(*_error_body(code, outcome, command_id))


class WorkerListenerApp:
    """ASGI application for the private worker paths only."""

    def __init__(self, owner, binding, body_limit: int):
        self._owner, self._secrets = owner, dict(binding.secrets)
        self._body_limit = body_limit
        self._challenge_s = owner.profile.limits["queue_wait_ms"] / 1000
        # worker_id -> (challenge, monotonic expiry); one outstanding per worker.
        self._challenges: dict[str, tuple[str, float]] = {}
        # instance_id -> [worker_id, last accepted sequence]
        self._sequences: dict[str, list] = {}

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return
        status, body, signature = await self._handle(scope, receive)
        headers = [
            (b"content-type", b"application/json"),
            (b"cache-control", b"no-store"),
            (b"content-length", str(len(body)).encode()),
        ]
        if signature is not None:
            headers.append((b"x-aven-signature", signature.encode()))
        await send({"type": "http.response.start", "status": status, "headers": headers})
        await send({"type": "http.response.body", "body": body})

    async def _handle(self, scope, receive):
        path = scope.get("path", "")
        operation = path[len(wire.PATH_PREFIX):] if path.startswith(wire.PATH_PREFIX) else None
        if (
            scope.get("method") != "POST"
            or operation not in wire.OPERATIONS
            or scope.get("query_string")
            or scope.get("raw_path", path.encode()) != path.encode()
        ):
            return (*_error_body("not_found"), None)
        headers: dict[str, list[str]] = {}
        for name, value in scope.get("headers", ()):
            headers.setdefault(name.decode("latin-1").lower(), []).append(value.decode("latin-1"))

        def header(name):
            values = headers.get(name, ())
            if len(values) > 1:
                raise _Malformed()
            return values[0] if values else None

        try:
            worker_id = header("x-aven-worker")
            secret = self._secrets.get(worker_id) if worker_id and _WORKER.fullmatch(worker_id) else None
            if secret is None:
                raise _Malformed()
            exchange = _Exchange(operation, worker_id, secret, header)
        except _Malformed:
            return (*_error_body("worker_credential_required"), None)
        if "authorization" in headers or "cookie" in headers:
            return exchange.error("worker_credential_required")
        body = await self._body(receive)
        if body is None:
            return exchange.error("invalid_request")
        if operation == "challenge":
            return self._challenge(exchange, body)
        if not exchange.verified(body):
            return exchange.error("worker_credential_required")
        if operation == "hello":
            return await self._hello(exchange, body)
        entry = self._sequences.get(exchange.instance_id)
        if entry is None or entry[0] != worker_id:
            # Never helloed here (or retired by a later hello): not recorded.
            return exchange.error("stale_instance")
        if exchange.sequence <= entry[1]:
            return exchange.error("sequence_replayed")
        # Recorded before dispatch: a retry of the same command needs a new sequence.
        self._sequences[exchange.instance_id] = [worker_id, exchange.sequence]
        proof = WorkerProof(
            worker_id=worker_id, instance_id=exchange.instance_id,
            owner_incarnation=exchange.incarnation, sequence=exchange.sequence,
        )
        return await self._dispatch(exchange, proof, body)

    async def _body(self, receive):
        data = bytearray()
        while True:
            message = await receive()
            if message["type"] != "http.request":
                return None
            chunk = message.get("body", b"")
            data.extend(memoryview(chunk)[: self._body_limit + 1 - len(data)])
            if len(data) > self._body_limit:
                return None
            if not message.get("more_body", False):
                return bytes(data)

    @staticmethod
    def _parse(model, body):
        try:
            return model.model_validate(wire.strict_json(body))
        except (ValueError, ValidationError):
            return None

    def _challenge(self, exchange, body):
        request = self._parse(ChallengeRequest, body)
        if request is None or request.worker_id != exchange.worker_id:
            return exchange.error("invalid_request")
        challenge = secrets.token_hex(32)
        # Replaces an earlier one, so at most one per registered worker.
        self._challenges[exchange.worker_id] = (challenge, _clock() + self._challenge_s)
        return exchange.reply(200, _json(ChallengeResult(challenge=challenge).model_dump(mode="json")))

    async def _hello(self, exchange, body):
        outstanding = self._challenges.get(exchange.worker_id)
        if outstanding is not None and _clock() >= outstanding[1]:
            del self._challenges[exchange.worker_id]  # expired
            outstanding = None
        if outstanding is None or not hmac.compare_digest(outstanding[0], exchange.challenge):
            return exchange.error("challenge_invalid")
        del self._challenges[exchange.worker_id]  # single use
        if self._parse(HelloRequest, body) is None:
            return exchange.error("invalid_request")
        try:
            result = await self._owner.worker_hello(exchange.worker_id)
        except Exception as exc:
            return self._failure(exchange, exc)
        for instance, entry in list(self._sequences.items()):
            if entry[0] == exchange.worker_id:
                del self._sequences[instance]
        self._sequences[result.instance_id] = [exchange.worker_id, 0]
        return exchange.reply(200, _json(result.model_dump(mode="json")), result.instance_id)

    async def _dispatch(self, exchange, proof, body):
        operation, command_id = exchange.operation, None
        try:
            if operation == "discover":
                if self._parse(DiscoverRequest, body) is None:
                    return exchange.error("invalid_request")
                result = await self._owner.worker_discover(proof)
            elif operation == "renew":
                request = self._parse(RenewRequest, body)
                if request is None:
                    return exchange.error("invalid_request")
                result = await self._owner.worker_renew(proof, request)
            elif operation == "result":
                request = self._parse(ResultRequest, body)
                if request is None:
                    return exchange.error("invalid_request", "unknown")
                command_id = request.command_id
                result = await self._owner.worker_result(proof, command_id)
            else:
                envelope = self._parse(WorkerCommandEnvelope, body)
                if envelope is None or envelope.command.operation != _COMMANDS[operation]:
                    return exchange.error("invalid_request")
                command_id = envelope.command_id
                speaks = self._owner.worker_protocol
                if speaks is not None and envelope.protocol_version != speaks:
                    # The store's level fixes the protocol (1.0 below level 3, 1.1 at it).
                    return exchange.error("worker_protocol_mismatch", command_id=command_id)
                result = await self._owner.worker_command(proof, envelope)
                status = 200 if result.outcome == "applied" else 409
                return exchange.reply(status, _json(result.model_dump(mode="json")))
        except Exception as exc:
            return self._failure(exchange, exc, command_id)
        return exchange.reply(200, _json(result.model_dump(mode="json")))

    def _failure(self, exchange, exc, command_id=None):
        code, outcome = getattr(exc, "code", None), getattr(exc, "outcome", None)
        if not isinstance(code, str) or outcome not in ("not_applied", "unknown"):
            code, outcome = "operation_unavailable", "unknown"
        if exchange.operation == "result":
            outcome = "unknown"
        if code in _STALE:
            self._sequences.pop(exchange.instance_id, None)
        return exchange.error(code, outcome, command_id)


class WorkerListener:
    """A running private listener; `close()` stops it within the shutdown bound."""

    def __init__(self, server, sock):
        self._server, self._socket = server, sock
        self.address = sock.getsockname()
        self._closed = False

    async def close(self):
        if self._closed:
            return
        self._closed = True
        try:
            await self._server.shutdown()
        finally:
            self._socket.close()


def _bind(port: int) -> socket.socket:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        if os.name != "nt":
            # Rebind after a restart's TIME_WAIT; never shares an active listener.
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((HOST, port))
        sock.listen(16)
        sock.setblocking(False)
        if sock.getsockname() != (HOST, port):
            raise OSError("listener bound an unexpected address")
    except BaseException:
        sock.close()
        raise
    return sock


async def start_worker_listener(owner, binding) -> WorkerListener:
    """Bind 127.0.0.1:<registered port> and serve the worker paths only."""
    if binding is None:
        raise OwnerError("handoff_unsupported")
    try:
        sock = _bind(binding.listener_port)
    except OSError:
        raise OwnerError("handoff_listener_port_unavailable") from None
    limits = owner.profile.limits
    app = WorkerListenerApp(owner, binding, binding.limits.proposal_bytes + limits["body_bytes"])
    config = uvicorn.Config(
        app, lifespan="off", http="h11", ws="none", log_config=None, access_log=False,
        proxy_headers=False, server_header=False, date_header=False,
        timeout_graceful_shutdown=limits["queue_wait_ms"] / 1000,
    )
    config.load()
    server = uvicorn.Server(config)
    # Started without Server.serve: the public server keeps its signal handlers.
    server.lifespan = config.lifespan_class(config)
    try:
        await server.startup(sockets=[sock])
    except BaseException:
        sock.close()
        raise
    return WorkerListener(server, sock)
