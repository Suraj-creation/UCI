"""Signed handoff wire strings shared by the worker and the private listener.

Standard library only: a worker process imports this without loading any
service package. Requests and responses are signed with HMAC-SHA-256 over the
exact strings below; `challenge` is the only unsigned request and `hello` is
signed over the one-time challenge at sequence 0.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import math
import re

PATH_PREFIX = "/aven-handoff/v1/"
OPERATIONS = (
    "challenge",
    "hello",
    "discover",
    "claim",
    "renew",
    "checkpoint",
    "propose-plan",
    "release",
    "result",
)
MAX_SEQUENCE = (1 << 63) - 2
_HEX64 = re.compile(r"[0-9a-f]{64}")
_WORKER_ID = re.compile(r"w_[a-z0-9-]{1,32}")
_UUID4 = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}")


def _match(pattern: re.Pattern, value: object, name: str) -> str:
    if not isinstance(value, str) or pattern.fullmatch(value) is None:
        raise ValueError(f"invalid {name}")
    return value


def _sequence(value: object) -> str:
    if type(value) is not int or not 0 <= value <= MAX_SEQUENCE:
        raise ValueError("invalid sequence")
    return str(value)


def _optional(pattern: re.Pattern, value: object, name: str) -> str:
    return "-" if value is None else _match(pattern, value, name)


def body_digest(body: bytes) -> str:
    if not isinstance(body, bytes):
        raise ValueError("body must be bytes")
    return hashlib.sha256(body).hexdigest()


def request_string(
    method: str,
    path: str,
    worker_id: str,
    instance_id: str | None,
    owner_incarnation: str | None,
    sequence: int,
    challenge: str | None,
    body: bytes,
) -> str:
    """The nine-line signed request string (no trailing newline)."""
    if method != "POST":
        raise ValueError("only POST is signed")
    operation = (
        path[len(PATH_PREFIX) :] if isinstance(path, str) and path.startswith(PATH_PREFIX) else None
    )
    if operation not in OPERATIONS or operation == "challenge":
        raise ValueError("not a signed handoff path")
    if operation == "hello":
        if (
            instance_id is not None
            or owner_incarnation is not None
            or sequence != 0
            or challenge is None
        ):
            raise ValueError("hello is signed over a challenge at sequence 0 without an instance")
    elif instance_id is None or owner_incarnation is None or challenge is not None:
        raise ValueError("a signed command names its instance and incarnation and no challenge")
    return "\n".join(
        (
            "aven-handoff-request-v1",
            method,
            path,
            _match(_WORKER_ID, worker_id, "worker id"),
            _optional(_UUID4, instance_id, "instance id"),
            _optional(_UUID4, owner_incarnation, "owner incarnation"),
            _sequence(sequence),
            _optional(_HEX64, challenge, "challenge"),
            body_digest(body),
        )
    )


def response_string(
    worker_id: str,
    instance_id: str | None,
    sequence: int,
    status: int,
    body: bytes,
    request_signature: str | None,
) -> str:
    """The seven-line signed response string, bound to the request signature."""
    if type(status) is not int or not 100 <= status <= 599:
        raise ValueError("invalid status")
    return "\n".join(
        (
            "aven-handoff-response-v1",
            _match(_WORKER_ID, worker_id, "worker id"),
            _optional(_UUID4, instance_id, "instance id"),
            _sequence(sequence),
            str(status),
            body_digest(body),
            _optional(_HEX64, request_signature, "request signature"),
        )
    )


def _key(secret: bytes | str) -> bytes:
    if isinstance(secret, bytes) and len(secret) == 32:
        return secret
    if isinstance(secret, str) and _HEX64.fullmatch(secret):
        return bytes.fromhex(secret)
    raise ValueError("secret must be 32 bytes or 64 lowercase hex characters")


def sign(secret: bytes | str, message: str) -> str:
    return hmac.new(_key(secret), message.encode("utf-8"), hashlib.sha256).hexdigest()


def verify(secret: bytes | str, message: str, signature: object) -> bool:
    key = _key(secret)
    if not isinstance(signature, str) or _HEX64.fullmatch(signature) is None:
        return False
    expected = hmac.new(key, message.encode("utf-8"), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


def _no_constant(value: str):
    raise ValueError(f"non-finite JSON constant {value}")


def _finite_float(value: str) -> float:
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("non-finite JSON number")
    return number


def _unique_keys(pairs: list[tuple[str, object]]) -> dict:
    result: dict = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def strict_json(data: bytes | str) -> object:
    """Parse UTF-8 JSON refusing duplicate keys and non-finite numbers."""
    try:
        text = data.decode("utf-8") if isinstance(data, bytes) else data
        if not isinstance(text, str) or text.startswith("﻿"):
            raise ValueError("JSON must be UTF-8 text without a byte order mark")
        return json.loads(
            text,
            object_pairs_hook=_unique_keys,
            parse_constant=_no_constant,
            parse_float=_finite_float,
        )
    except (UnicodeDecodeError, RecursionError) as error:
        raise ValueError("invalid JSON") from error
