"""Signed handoff wire strings shared by the private listener and the worker."""

import hashlib
import hmac
from importlib import import_module

import pytest

WORKER = "w_one"
INSTANCE = "40000000-0000-4000-8000-000000000004"
INCARNATION = "60000000-0000-4000-8000-000000000006"
SECRET = "0123456789abcdef" * 4
CHALLENGE = "c" * 64
BODY = b'{"protocol_version":"1.0"}'


def wire():
    return import_module("deeptutor.workers.handoff_wire")


def test_request_string_is_exact_nine_line_format():
    value = wire().request_string(
        "POST",
        "/aven-handoff/v1/claim",
        WORKER,
        INSTANCE,
        INCARNATION,
        7,
        None,
        BODY,
    )
    lines = value.split("\n")
    assert lines == [
        "aven-handoff-request-v1",
        "POST",
        "/aven-handoff/v1/claim",
        WORKER,
        INSTANCE,
        INCARNATION,
        "7",
        "-",
        hashlib.sha256(BODY).hexdigest(),
    ]
    assert not value.endswith("\n")
    assert wire().body_digest(BODY) == hashlib.sha256(BODY).hexdigest()
    for operation in (
        "discover",
        "claim",
        "renew",
        "checkpoint",
        "propose-plan",
        "release",
        "result",
    ):
        wire().request_string(
            "POST", "/aven-handoff/v1/" + operation, WORKER, INSTANCE, INCARNATION, 1, None, BODY
        )
    bad_calls = [
        ("GET", "/aven-handoff/v1/claim", WORKER, INSTANCE, INCARNATION, 1, None, BODY),
        ("POST", "/aven-handoff/v1/unknown", WORKER, INSTANCE, INCARNATION, 1, None, BODY),
        ("POST", "/aven-handoff/v1/claim?x=1", WORKER, INSTANCE, INCARNATION, 1, None, BODY),
        ("POST", "/aven-handoff/v1/challenge", WORKER, None, None, 0, None, BODY),
        ("POST", "/aven-handoff/v1/claim", "w_one\nPOST", INSTANCE, INCARNATION, 1, None, BODY),
        ("POST", "/aven-handoff/v1/claim", "W_ONE", INSTANCE, INCARNATION, 1, None, BODY),
        ("POST", "/aven-handoff/v1/claim", WORKER, None, INCARNATION, 1, None, BODY),
        ("POST", "/aven-handoff/v1/claim", WORKER, "-", INCARNATION, 1, None, BODY),
        ("POST", "/aven-handoff/v1/claim", WORKER, INSTANCE, INCARNATION + "\n", 1, None, BODY),
        ("POST", "/aven-handoff/v1/claim", WORKER, INSTANCE, INCARNATION, -1, None, BODY),
        ("POST", "/aven-handoff/v1/claim", WORKER, INSTANCE, INCARNATION, True, None, BODY),
        ("POST", "/aven-handoff/v1/claim", WORKER, INSTANCE, INCARNATION, 1 << 63, None, BODY),
        ("POST", "/aven-handoff/v1/claim", WORKER, INSTANCE, INCARNATION, 1, CHALLENGE, BODY),
        ("POST", "/aven-handoff/v1/claim", WORKER, INSTANCE, INCARNATION, 1, None, "text"),
    ]
    for call in bad_calls:
        with pytest.raises(ValueError):
            wire().request_string(*call)


def test_response_signature_binds_request_signature_status_and_body():
    request_signature = wire().sign(
        SECRET,
        wire().request_string(
            "POST", "/aven-handoff/v1/claim", WORKER, INSTANCE, INCARNATION, 7, None, BODY
        ),
    )
    response_body = b'{"outcome":"applied"}'
    value = wire().response_string(WORKER, INSTANCE, 7, 200, response_body, request_signature)
    assert value.split("\n") == [
        "aven-handoff-response-v1",
        WORKER,
        INSTANCE,
        "7",
        "200",
        hashlib.sha256(response_body).hexdigest(),
        request_signature,
    ]
    signature = wire().sign(SECRET, value)
    assert wire().verify(SECRET, value, signature)
    changed = [
        wire().response_string(WORKER, INSTANCE, 7, 409, response_body, request_signature),
        wire().response_string(
            WORKER, INSTANCE, 7, 200, b'{"outcome":"rejected"}', request_signature
        ),
        wire().response_string(WORKER, INSTANCE, 7, 200, response_body, "e" * 64),
        wire().response_string(WORKER, INSTANCE, 8, 200, response_body, request_signature),
        wire().response_string(WORKER, None, 7, 200, response_body, request_signature),
    ]
    for other in changed:
        assert other != value
        assert not wire().verify(SECRET, other, signature)
    unsigned_challenge = wire().response_string(WORKER, None, 0, 200, response_body, None)
    assert unsigned_challenge.split("\n")[2] == "-" and unsigned_challenge.split("\n")[-1] == "-"
    for bad in (
        (WORKER, INSTANCE, 7, 99, response_body, request_signature),
        (WORKER, INSTANCE, 7, 200, response_body, "E" * 64),
        (WORKER, INSTANCE, -1, 200, response_body, request_signature),
    ):
        with pytest.raises(ValueError):
            wire().response_string(*bad)


def test_hello_string_requires_challenge_and_sequence_zero():
    value = wire().request_string(
        "POST", "/aven-handoff/v1/hello", WORKER, None, None, 0, CHALLENGE, BODY
    )
    assert value.split("\n")[4:8] == ["-", "-", "0", CHALLENGE]
    for call in (
        ("POST", "/aven-handoff/v1/hello", WORKER, None, None, 0, None, BODY),
        ("POST", "/aven-handoff/v1/hello", WORKER, None, None, 1, CHALLENGE, BODY),
        ("POST", "/aven-handoff/v1/hello", WORKER, INSTANCE, None, 0, CHALLENGE, BODY),
        ("POST", "/aven-handoff/v1/hello", WORKER, None, INCARNATION, 0, CHALLENGE, BODY),
        ("POST", "/aven-handoff/v1/hello", WORKER, None, None, 0, "C" * 64, BODY),
        ("POST", "/aven-handoff/v1/hello", WORKER, None, None, 0, "c" * 63, BODY),
    ):
        with pytest.raises(ValueError):
            wire().request_string(*call)


def test_verify_is_constant_time_and_rejects_non_hex(monkeypatch):
    message = "aven-handoff-response-v1\nx"
    signature = wire().sign(SECRET, message)
    assert (
        signature
        == hmac.new(bytes.fromhex(SECRET), message.encode("utf-8"), hashlib.sha256).hexdigest()
    )
    assert wire().sign(bytes.fromhex(SECRET), message) == signature
    calls = []
    real = hmac.compare_digest

    def recording(left, right):
        calls.append((left, right))
        return real(left, right)

    monkeypatch.setattr(wire().hmac, "compare_digest", recording)
    assert wire().verify(SECRET, message, signature) is True
    assert wire().verify(SECRET, message, "0" * 64) is False
    assert len(calls) == 2
    calls.clear()
    for bad in (
        signature.upper(),
        signature[:-1],
        signature + "0",
        "g" * 64,
        "",
        None,
        signature.encode(),
    ):
        assert wire().verify(SECRET, message, bad) is False
    assert calls == []
    assert wire().verify("1" * 64, message, signature) is False
    for bad_secret in ("A" * 64, "a" * 63, b"short", "", None):
        with pytest.raises(ValueError):
            wire().sign(bad_secret, message)
        with pytest.raises(ValueError):
            wire().verify(bad_secret, message, signature)


@pytest.mark.parametrize(
    "raw",
    [
        b'{"a":1,"a":2}',
        b'{"a":{"b":1,"b":1}}',
        b'{"a":NaN}',
        b'{"a":Infinity}',
        b'{"a":-Infinity}',
        b'{"a":1e400}',
        b"\xff{}",
        b'{"a":1',
        '{"a":1}'.encode("utf-16"),
        b'\xef\xbb\xbf{"a":1}',
    ],
)
def test_strict_json_rejects_duplicate_keys_and_nonfinite(raw):
    with pytest.raises(ValueError):
        wire().strict_json(raw)


def test_strict_json_accepts_plain_json():
    assert wire().strict_json(b'{"a":[1,2.5,"\xc3\xa9",null,true]}') == {
        "a": [1, 2.5, "é", None, True]
    }
