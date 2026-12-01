"""An exact study-session document for the separately provisioned sandbox calendar."""

from __future__ import annotations

import hashlib
import hmac
import http.client

from .calendar_payload import CALENDAR_TARGET, CalendarPayload, calendar_bound
from .effects import authenticate_fact, canonical_json, sign_fact
from .effects_models import ProviderFact
from .fake_effect_receiver import CompletionHandle, FakeEffectReceiver, ReceiverError


def provider_key(master, receiver_id, account):
    return hmac.new(
        master,
        b"aven-calendar-provider\\n" + canonical_json([receiver_id, account]),
        hashlib.sha256,
    ).digest()


def request_signature(key, path, body):
    return hmac.new(
        key, b"aven-test-calendar-v1\n" + path.encode("ascii") + b"\n" + body, hashlib.sha256
    ).hexdigest()


class _PendingCalendarReply:
    def __init__(self, connection, admission, key, master):
        self.connection, self.admission, self.key, self.master = connection, admission, key, master

    def result(self, stop=None):
        try:
            reply = self.connection.getresponse()
            raw = reply.read(4097)
            if reply.status != 200 or len(raw) > 4096:
                return None
            fact = ProviderFact.model_validate_json(raw)
            if (
                not authenticate_fact(fact, self.key)
                or fact.target != CALENDAR_TARGET
                or any(
                    getattr(fact, f) != getattr(self.admission, f)
                    for f in (
                        "operation_id",
                        "action_id",
                        "attempt_id",
                        "receiver_id",
                        "store_epoch",
                        "digest",
                    )
                )
            ):
                return None
            return sign_fact(fact, self.master)
        except (OSError, ValueError, http.client.HTTPException):
            return None
        finally:
            self.connection.close()


class _CalendarReservation:
    def __init__(self, receiver, legacy):
        self.receiver, self.legacy = receiver, legacy

    def _calendar(self, admission):
        action = self.receiver._action(admission)
        if not calendar_bound(self.receiver.binding, action.account_id, action.target):
            return None
        if (
            action.provider != "sandbox-calendar-v1"
            or action.operation != "document.update"
            or admission.operation_id != admission.action_id
            or action.expected_version != 1
        ):
            raise ReceiverError("receiver_identity_mismatch")
        return action

    def _request(self, path, admission, action, validate, *, lookup_id=None):
        envelope = {
            name: getattr(admission, name)
            for name in (
                "operation_id",
                "action_id",
                "attempt_id",
                "receiver_id",
                "store_epoch",
                "digest",
            )
        } | {
            "account_id": action.account_id,
            "workspace_id": action.workspace_id,
            "target": action.target,
        }
        if lookup_id is None:
            payload = CalendarPayload.parse(action.content)
            envelope.update(
                expires_at=admission.expires_at,
                title=payload.title,
                start_utc=payload.start_utc,
                end_utc=payload.end_utc,
            )
        else:
            envelope["lookup_id"] = lookup_id
        body = canonical_json(envelope)
        master = self.receiver._key
        key = provider_key(master, admission.receiver_id, action.account_id)
        connection = http.client.HTTPConnection(
            "127.0.0.1", self.receiver.binding.calendar_port, timeout=0.25
        )
        try:
            # Connect before the final permit. No mutation bytes have been sent.
            connection.connect()
        except (OSError, http.client.HTTPException):
            connection.close()
            return None
        try:
            if not validate():
                connection.close()
                return None
            connection.request(
                "POST",
                path,
                body=body,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": "HMAC " + request_signature(key, path, body),
                },
            )
            connection.sock.settimeout(1.5)
            return _PendingCalendarReply(connection, admission, key, master)
        except (OSError, http.client.HTTPException):
            # A request may already have reached the provider.
            connection.close()
            return CompletionHandle(None)
        except BaseException:
            connection.close()
            raise

    def accept(self, admission, *, validate):
        action = self._calendar(admission)
        if action is None:
            return self.legacy.accept(admission, validate=validate)
        return self._request("/sessions", admission, action, lambda: validate(admission))

    def lookup(self, admission, *, lookup_id, validate):
        action = self._calendar(admission)
        if action is None:
            return self.legacy.lookup(admission, lookup_id=lookup_id, validate=validate)
        return self._request(
            "/lookup", admission, action, validate, lookup_id=lookup_id
        ) or CompletionHandle(None)

    def close(self):
        self.legacy.close()


class SandboxCalendarReceiver(FakeEffectReceiver):
    """Keeps the closed historical receiver for all other registered destinations."""

    def reserve(self, *, lookup=False):
        reservation = super().reserve(lookup=lookup)
        return _CalendarReservation(self, reservation) if reservation is not None else None
