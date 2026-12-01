"""Authenticated loopback transport to the separate paired-notes helper."""

import hashlib
import hmac
import http.client
from uuid import uuid4

from .effects import authenticate_fact, canonical_json, sign_fact
from .effects_models import ProviderFact
from .fake_effect_receiver import CompletionHandle, ReceiverError
from .paired_copy_payload import LOOKUP_IDENTITY as LOOKUP_IDENTITY
from .paired_copy_payload import TARGET, CopyProposal, paired_bound
from .paired_copy_payload import request_signature as request_signature
from .paired_copy_payload import response_signature as response_signature
from .study_calendar import SandboxCalendarReceiver


def provider_key(master, receiver_id, account, workspace):
    return hmac.new(
        master,
        b"aven-paired-notes-provider-v1\n" + canonical_json([receiver_id, account, workspace]),
        hashlib.sha256,
    ).digest()


def _open(port):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=0.25)
    try:
        connection.connect()
    except Exception:
        connection.close()
        raise
    return connection


def _send(connection, key, path, body):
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


def _read(connection, *, header=None):
    response = connection.getresponse()
    raw = response.read(4097)
    body = raw if response.status == 200 and len(raw) <= 4096 else None
    return (body, response.getheader(header, "")) if header else body


def inspect_pairing(binding, *, account, workspace, responsibility_id, revoke=False):
    if not paired_bound(binding, account, workspace, TARGET):
        return None
    path = "/revoke" if revoke else "/proposal"
    body = canonical_json(
        dict(
            account_id=account,
            workspace_id=workspace,
            responsibility_id=responsibility_id,
            nonce=str(uuid4()),
        )
    )
    key = provider_key(
        bytes.fromhex(binding.receiver_key.get_secret_value()),
        binding.receiver_id,
        account,
        workspace,
    )
    connection = None
    try:
        connection = _open(binding.paired_port)
        _send(connection, key, path, body)
        raw, signature = _read(connection, header="X-Paired-Notes-Signature")
        if raw is None or not hmac.compare_digest(
            signature, response_signature(key, path, body, raw)
        ):
            return None
        if revoke:
            return raw == b'{"revoked":true}'
        proposal = CopyProposal.model_validate_json(raw)
        return proposal if proposal.responsibility_id == responsibility_id else None
    except (OSError, ValueError, http.client.HTTPException):
        return None
    finally:
        if connection is not None:
            connection.close()


class _PendingReply:
    def __init__(self, connection, admission, key, master, request=None):
        self.connection, self.admission, self.key, self.master = connection, admission, key, master
        self.request = request

    def result(self, stop=None):
        try:
            if self.request is None:
                raw = _read(self.connection)
            else:
                raw, signature = _read(self.connection, header="X-Paired-Notes-Signature")
                if raw is None or not hmac.compare_digest(
                    signature, response_signature(self.key, "/lookup", self.request, raw)
                ):
                    return None
            if raw is None:
                return None
            fact = ProviderFact.model_validate_json(raw)
            if (
                fact.target != TARGET
                or not authenticate_fact(fact, self.key)
                or any(
                    getattr(fact, name) != getattr(self.admission, name) for name in LOOKUP_IDENTITY
                )
            ):
                return None
            return sign_fact(fact, self.master)
        finally:
            self.connection.close()


class _PairedReservation:
    def __init__(self, receiver, fallback):
        self.receiver, self.fallback = receiver, fallback

    def _transfer(self, action, admission, validate, *, lookup_id=None):
        if (
            not paired_bound(
                self.receiver.binding, action.account_id, action.workspace_id, action.target
            )
            or action.provider != "paired-notes-v1"
            or action.operation != "document.update"
            or admission.operation_id != admission.action_id
            or action.expected_version != 1
        ):
            raise ReceiverError("receiver_identity_mismatch")
        fields = {name: getattr(admission, name) for name in LOOKUP_IDENTITY}
        if lookup_id is None:
            proposal = CopyProposal.model_validate_json(action.content)
            if proposal.responsibility_id != action.responsibility_id:
                raise ReceiverError("receiver_identity_mismatch")
            path = "/copy"
            fields.update(
                account_id=action.account_id,
                workspace_id=action.workspace_id,
                responsibility_id=action.responsibility_id,
                target=action.target,
                expires_at=admission.expires_at,
                proposal=proposal.model_dump(mode="json"),
            )
        else:
            path = "/lookup"
            fields["lookup_id"] = lookup_id
        body = canonical_json(fields)
        master = self.receiver._key
        key = provider_key(master, admission.receiver_id, action.account_id, action.workspace_id)
        try:
            connection = _open(self.receiver.binding.paired_port)
        except (OSError, http.client.HTTPException):
            return None
        try:
            if not validate():
                connection.close()
                return None
            _send(connection, key, path, body)
        except (OSError, http.client.HTTPException):
            connection.close()
            return CompletionHandle(None)
        except BaseException:
            connection.close()
            raise
        return _PendingReply(connection, admission, key, master, body if lookup_id else None)

    def accept(self, admission, *, validate):
        action = self.receiver._action(admission)
        if action.target != TARGET:
            return self.fallback.accept(admission, validate=validate)
        return self._transfer(action, admission, lambda: validate(admission))

    def lookup(self, admission, *, lookup_id, validate):
        action = self.receiver._action(admission)
        if action.target != TARGET:
            return self.fallback.lookup(admission, lookup_id=lookup_id, validate=validate)
        return self._transfer(action, admission, validate, lookup_id=lookup_id) or CompletionHandle(
            None
        )

    def close(self):
        self.fallback.close()


class PairedNotesReceiver(SandboxCalendarReceiver):
    def reserve(self, *, lookup=False):
        fallback = super().reserve(lookup=lookup)
        return _PairedReservation(self, fallback) if fallback is not None else None
