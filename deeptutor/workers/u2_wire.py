"""Closed U2 signing domain; challenge and hello stay on handoff_wire."""

from __future__ import annotations

from .handoff_wire import (
    _HEX64,
    _UUID4,
    _WORKER_ID,
    MAX_SEQUENCE,
    _match,
    _sequence,
    body_digest,
)
from .handoff_wire import (
    sign as sign,
)
from .handoff_wire import (
    strict_json as strict_json,
)
from .handoff_wire import (
    verify as verify,
)

PATH_PREFIX = "/aven-u2/v1/"
OPERATIONS = ("claim", "checkpoint")


def request_string(
    method, path, worker_id, instance_id, owner_incarnation, sequence, challenge, body
):
    operation = (
        path[len(PATH_PREFIX) :] if isinstance(path, str) and path.startswith(PATH_PREFIX) else None
    )
    if method != "POST" or operation not in OPERATIONS or challenge is not None:
        raise ValueError("not a signed U2 path")
    if type(sequence) is not int or not 1 <= sequence <= MAX_SEQUENCE:
        raise ValueError("invalid U2 sequence")
    return "\n".join(
        (
            "aven-u2-request-v1",
            method,
            path,
            _match(_WORKER_ID, worker_id, "worker id"),
            _match(_UUID4, instance_id, "instance id"),
            _match(_UUID4, owner_incarnation, "owner incarnation"),
            _sequence(sequence),
            "-",
            body_digest(body),
        )
    )


def response_string(worker_id, instance_id, sequence, status, body, request_signature):
    if type(status) is not int or not 100 <= status <= 599:
        raise ValueError("invalid status")
    return "\n".join(
        (
            "aven-u2-response-v1",
            _match(_WORKER_ID, worker_id, "worker id"),
            _match(_UUID4, instance_id, "instance id"),
            _sequence(sequence),
            str(status),
            body_digest(body),
            _match(_HEX64, request_signature, "request signature"),
        )
    )
