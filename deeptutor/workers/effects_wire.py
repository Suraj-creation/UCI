"""Closed preparation signing domain; existing hello/registration stays unchanged.

Shared cryptographic and strict JSON primitives come from handoff_wire. Its
old request/response strings are never used to authenticate an effects path.
"""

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
from .handoff_wire import sign as sign
from .handoff_wire import strict_json as strict_json
from .handoff_wire import verify as verify

PATH_PREFIX = "/aven-effects/v1/"
OPERATIONS = ("discover", "claim", "renew", "propose", "release", "result")


def request_string(
    method, path, worker_id, instance_id, owner_incarnation, sequence, challenge, body
):
    operation = (
        path[len(PATH_PREFIX) :] if isinstance(path, str) and path.startswith(PATH_PREFIX) else None
    )
    if method != "POST" or operation not in OPERATIONS or challenge is not None:
        raise ValueError("not a signed preparation path")
    if type(sequence) is not int or not 1 <= sequence <= MAX_SEQUENCE:
        raise ValueError("invalid preparation sequence")
    return "\n".join(
        (
            "aven-effects-request-v1",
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
            "aven-effects-response-v1",
            _match(_WORKER_ID, worker_id, "worker id"),
            _match(_UUID4, instance_id, "instance id"),
            _sequence(sequence),
            str(status),
            body_digest(body),
            _match(_HEX64, request_signature, "request signature"),
        )
    )
