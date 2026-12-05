"""Fixed, local test receiver. Its journal is not canonical approval authority.

One accepted record contains both the simulated mutation and its evidence.
Invocation records deliberately remain distinct: missing evidence never proves
that an admitted operation was not invoked. No network or arbitrary file target
is supported by this module.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import hmac
import json
import os
from pathlib import Path
import shutil
import threading
from uuid import uuid4

from .effects import (
    canonical_json,
    lookup_query,
    lookup_response,
    outbound_content_refusal,
    sign_fact,
    verify_fact,
)
from .effects_models import ACTION_ADAPTER, ProviderFact

MAX_JOURNAL_BYTES = 8388608
APPEND_CAPACITY = 110592


class ReceiverError(RuntimeError):
    def __init__(self, code="receiver_unavailable"):
        self.code = code
        super().__init__(code)


class _AcceptanceRefused(Exception):
    """The final trusted permit refused before any mutation-record write."""


@dataclass(frozen=True, slots=True)
class CompletionHandle:
    fact: ProviderFact | None
    gate: object = field(default=None, repr=False)
    query_frame: bytes | None = field(default=None, repr=False)
    response_frame: bytes | None = field(default=None, repr=False)

    def result(self, stop=None):
        # Only completion/lookup runners call this. Never retain a receiver
        # mutex, database handle, native proof or G while waiting.
        while self.gate is not None and not self.gate.is_set():
            if stop is not None and stop.is_set():
                return None
            self.gate.wait(0.05)
        return self.fact


class _Reservation:
    def __init__(self, receiver, *, lookup=False):
        self.receiver, self.closed, self.used, self.lookup_only = receiver, False, False, lookup

    def accept(self, admission, *, validate):
        if self.closed or self.used or self.lookup_only:
            raise ReceiverError("handoff_already_used")
        self.used = True
        return self.receiver._accept(admission, validate)

    def lookup(self, admission, *, lookup_id, validate):
        if self.closed or self.used or not self.lookup_only:
            raise ReceiverError("lookup_already_used")
        self.used = True
        action = self.receiver._action(admission)
        self.receiver._check()
        query = lookup_query(lookup_id, admission, target=action.target)
        if not validate():
            return CompletionHandle(None)
        fact = self.receiver._lookup_locked(admission, action)
        if fact is None:
            return CompletionHandle(None, self.receiver.lookup_gate, query)
        response = lookup_response(lookup_id, query, fact)
        decoded = ProviderFact.model_validate(json.loads(response)["fact"])
        return CompletionHandle(decoded, self.receiver.lookup_gate, query, response)

    def close(self):
        if not self.closed:
            self.closed = True
            self.receiver._mutex.release()


class FakeEffectReceiver:
    @property
    def available(self):
        """Last observed local integrity/readiness, with no provider probe."""
        return self._available

    @classmethod
    def open(cls, home, binding, store_epoch, *, initialized, admitted):
        receiver = cls()
        receiver.binding, receiver.epoch = binding, store_epoch
        receiver._key = bytes.fromhex(binding.receiver_key.get_secret_value())
        receiver._mutex = threading.Lock()
        receiver.scenario, receiver.completion_gate, receiver.lookup_gate = "success", None, None
        receiver._operations, receiver._keys, receiver._documents = {}, {}, {}
        receiver._sequence, receiver._tail, receiver._size = 0, "0" * 64, 0
        receiver._available = True
        receiver.header = dict(
            protocol_version="1.0",
            store_id=binding.store_id,
            store_epoch=store_epoch,
            receiver_id=binding.receiver_id,
            key_fingerprint=binding.receiver_key_fingerprint,
            configuration_digest=binding.digest,
        )
        receiver.header_fingerprint = hashlib.sha256(canonical_json(receiver.header)).hexdigest()
        directory = Path(home) / "data" / "system" / "aven-effects"
        receiver.path = directory / "receiver.jsonl"
        try:
            # The sibling directory has its own closed allowlist. Canonical
            # SQLite sidecars and their established allowlist remain unchanged.
            if not directory.exists():
                if initialized or admitted:
                    raise ValueError()
                directory.mkdir(parents=True, mode=0o700)
            for component in (directory, *directory.parents):
                if component.is_symlink() or (
                    os.name == "nt" and component.lstat().st_file_attributes & 0x400
                ):
                    raise ValueError()
            if os.name != "nt" and directory.stat().st_mode & 0o077:
                raise ValueError()
            if any(p.name not in {"effects.json", "receiver.jsonl"} for p in directory.iterdir()):
                raise ValueError()
            if receiver.path.exists():
                stat = receiver.path.lstat()
                if (
                    receiver.path.is_symlink()
                    or stat.st_nlink != 1
                    or (os.name == "nt" and stat.st_file_attributes & 0x400)
                    or (os.name != "nt" and stat.st_mode & 0o077)
                ):
                    raise ValueError()
                raw = receiver.path.read_bytes()
                if not raw or len(raw) > MAX_JOURNAL_BYTES or not raw.endswith(b"\n"):
                    raise ValueError()
                for number, line in enumerate(raw.splitlines()):
                    frame = json.loads(line)
                    receiver._read_frame(frame, header=(number == 0))
                receiver._size = len(raw)
            else:
                if initialized or admitted:
                    raise ValueError()
                fd = os.open(receiver.path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                try:
                    raw, frame = receiver._frame(dict(kind="header", header=receiver.header))
                    with os.fdopen(fd, "wb") as stream:
                        stream.write(raw)
                        stream.flush()
                        os.fsync(stream.fileno())
                    receiver._read_frame(frame, header=True)
                    receiver._size = len(raw)
                    if os.name != "nt":
                        directory_fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
                        try:
                            os.fsync(directory_fd)
                        finally:
                            os.close(directory_fd)
                except BaseException:
                    # A partial journal is retained and refused on reopen.
                    raise
            receiver._stamp = receiver._file_stamp()
            return receiver
        except (OSError, ValueError, KeyError, TypeError, UnicodeError, RecursionError):
            raise ReceiverError() from None

    def _file_stamp(self):
        info = self.path.lstat()
        if (
            self.path.is_symlink()
            or info.st_nlink != 1
            or (os.name == "nt" and info.st_file_attributes & 0x400)
        ):
            raise ReceiverError()
        return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns

    def _check(self):
        try:
            valid = self._available and self._stamp == self._file_stamp()
        except (OSError, ReceiverError):
            valid = False
        if not valid:
            self._available = False
            raise ReceiverError()

    def _frame(self, body):
        content = dict(sequence=self._sequence + 1, previous=self._tail, body=body)
        digest = hashlib.sha256(canonical_json(content)).hexdigest()
        frame = {
            **content,
            "digest": digest,
            "signature": hmac.new(
                self._key, b"aven-effects-journal-v1\n" + canonical_json(content), hashlib.sha256
            ).hexdigest(),
        }
        return canonical_json(frame) + b"\n", frame

    def _read_frame(self, frame, *, header=False):
        if not isinstance(frame, dict) or set(frame) != {
            "sequence",
            "previous",
            "body",
            "digest",
            "signature",
        }:
            raise ValueError()
        content = {k: frame[k] for k in ("sequence", "previous", "body")}
        digest = hashlib.sha256(canonical_json(content)).hexdigest()
        if (
            type(frame["sequence"]) is not int
            or frame["sequence"] != self._sequence + 1
            or frame["previous"] != self._tail
            or frame["digest"] != digest
            or not hmac.compare_digest(
                frame["signature"],
                hmac.new(
                    self._key,
                    b"aven-effects-journal-v1\n" + canonical_json(content),
                    hashlib.sha256,
                ).hexdigest(),
            )
        ):
            raise ValueError()
        body = frame["body"]
        if header:
            if body != dict(kind="header", header=self.header):
                raise ValueError()
        elif body.get("kind") == "invocation":
            identity = body["identity"]
            operation = identity["operation_id"]
            prior = self._operations.get(operation)
            if prior is not None and prior["identity"] != identity:
                raise ValueError()
            if self._keys.get(identity["idempotency_key"], operation) != operation:
                raise ValueError()
            self._keys[identity["idempotency_key"]] = operation
            if prior is None:
                self._operations[operation] = dict(identity=identity, invocations=1, fact=None)
            else:
                prior["invocations"] += 1
        elif body.get("kind") == "accepted":
            fact = ProviderFact.model_validate(body["fact"])
            prior = self._operations[fact.operation_id]
            identity = prior["identity"]
            if (
                prior["fact"] is not None
                or not verify_fact(fact, self._key)
                or (fact.action_id, fact.attempt_id, fact.digest, fact.target)
                != tuple(identity[k] for k in ("action_id", "attempt_id", "digest", "target"))
                or fact.receiver_id != self.binding.receiver_id
                or fact.store_epoch != self.epoch
            ):
                raise ValueError()
            succeeds = body["mutation"]
            if type(succeeds) is not bool or (fact.outcome == "succeeded") != succeeds:
                raise ValueError()
            if fact.committed_effects != int(succeeds):
                raise ValueError()
            if "action" in body:
                action = ACTION_ADAPTER.validate_python(body["action"])
                raw = canonical_json(action.model_dump(mode="json"))
                if hashlib.sha256(raw).hexdigest() != fact.digest:
                    raise ValueError()
                if action.operation == "document.update" and succeeds:
                    key = action.account_id, action.target
                    current = self._documents.get(key, (1, ""))
                    if current[0] != action.expected_version:
                        raise ValueError()
                    self._documents[key] = (current[0] + 1, action.content)
            elif fact.outcome != "failed" or set(body) != {"kind", "mutation", "fact"}:
                # G5 message refusals retain signed evidence and the original
                # digest in the invocation frame, without retaining the text.
                raise ValueError()
            prior["fact"] = fact
        else:
            raise ValueError()
        self._sequence, self._tail = frame["sequence"], digest

    def _append(self, body, *, accept_check=None):
        self._check()
        raw, frame = self._frame(body)
        if len(raw) > 32768 or self._size + len(raw) > MAX_JOURNAL_BYTES:
            raise ReceiverError("receiver_capacity")
        try:
            with self.path.open("ab", buffering=0) as stream:
                if accept_check is not None and not accept_check():
                    raise _AcceptanceRefused()
                if stream.write(raw) != len(raw):
                    raise OSError()
                os.fsync(stream.fileno())
            self._read_frame(frame)
            self._size += len(raw)
            self._stamp = self._file_stamp()
            return len(raw)
        except _AcceptanceRefused:
            raise
        except BaseException:
            self._available = False
            raise

    def reserve(self, *, lookup=False):
        if not self._mutex.acquire(blocking=False):
            return None
        try:
            self._check()
            if not lookup and (
                self._size + APPEND_CAPACITY > MAX_JOURNAL_BYTES
                or shutil.disk_usage(self.path.parent).free < 134217728 + APPEND_CAPACITY
            ):
                self._mutex.release()
                return None
            return _Reservation(self, lookup=lookup)
        except (OSError, ReceiverError):
            self._available = False
            self._mutex.release()
            return None

    @staticmethod
    def _identity(admission, action):
        return {
            k: getattr(admission, k)
            for k in ("operation_id", "action_id", "attempt_id", "idempotency_key", "digest")
        } | {"target": action.target, "account_id": action.account_id}

    def _action(self, admission):
        action = ACTION_ADAPTER.validate_json(admission.canonical_bytes)
        if (
            len(admission.canonical_bytes) > 16384
            or canonical_json(action.model_dump(mode="json")) != admission.canonical_bytes
            or hashlib.sha256(admission.canonical_bytes).hexdigest() != admission.digest
            or action.store_epoch != self.epoch
            or admission.store_epoch != self.epoch
            or admission.receiver_id != self.binding.receiver_id
            or not any(
                (t.account_id, t.operation, t.target, t.audience)
                == (
                    action.account_id,
                    action.operation,
                    action.target,
                    getattr(action, "audience", None),
                )
                for t in self.binding.targets
            )
        ):
            raise ReceiverError("receiver_identity_mismatch")
        return action

    def _accept(self, admission, validate):
        action = self._action(admission)
        identity = self._identity(admission, action)
        prior = self._operations.get(admission.operation_id)
        if prior is not None:
            if prior["identity"] != identity:
                raise ReceiverError("receiver_identity_mismatch")
            if action.operation == "message.send":
                # A durable invocation closes forward delivery for this
                # operation. Only guarded lookup can return its saved fact.
                return CompletionHandle(None)

        def permit():
            return outbound_content_refusal(action) is None and validate(admission)

        try:
            invocation_bytes = self._append(
                dict(kind="invocation", identity=identity), accept_check=permit
            )
        except _AcceptanceRefused:
            return None
        prior = self._operations[admission.operation_id]
        if prior["fact"] is not None:
            return CompletionHandle(prior["fact"], self.completion_gate)
        if self.scenario == "timeout_before_accept":
            return CompletionHandle(None, self.completion_gate)
        succeeds = self.scenario != "reject"
        if action.operation == "document.update":
            succeeds = (
                succeeds
                and self.document(action.account_id, action.target)[0] == action.expected_version
            )
        template = ProviderFact(
            receipt_id=str(uuid4()),
            receiver_id=self.binding.receiver_id,
            store_epoch=self.epoch,
            operation_id=admission.operation_id,
            action_id=admission.action_id,
            attempt_id=admission.attempt_id,
            digest=admission.digest,
            target=action.target,
            outcome="succeeded" if succeeds else "failed",
            fixture_units=1,
            byte_count=0,
            usage_final=True,
            stopped=True,
            observed_invocations=prior["invocations"],
            committed_effects=int(succeeds),
            signature="0" * 64,
        )

        # Exact original-workload bytes: request, durable invocation/mutation,
        # completion transport and the canonical fact copy. The byte-count field
        # changes its own encoding length; solve that small fixed point before
        # the single atomic accepted append. Lookup framing is charged separately.
        def record(success):
            fact = sign_fact(
                template.model_copy(
                    update={
                        "outcome": "succeeded" if success else "failed",
                        "committed_effects": int(success),
                    }
                ),
                self._key,
            )
            for _ in range(10):
                accepted = dict(
                    kind="accepted",
                    mutation=success,
                    fact=fact.model_dump(mode="json"),
                )
                if success or action.operation != "message.send":
                    accepted["action"] = action.model_dump(mode="json")
                framed, _ = self._frame(accepted)
                measured = (
                    len(admission.canonical_bytes)
                    + invocation_bytes
                    + len(framed)
                    + 2 * len(canonical_json(fact.model_dump(mode="json")))
                )
                if measured == fact.byte_count:
                    return fact, accepted
                fact = sign_fact(fact.model_copy(update={"byte_count": measured}), self._key)
            raise ReceiverError()

        fact, accepted = record(succeeds)
        try:
            # The mutation handoff linearizes at this final permit/write entry,
            # after invocation fsync, framing and every private test barrier.
            self._append(accepted, accept_check=permit)
        except _AcceptanceRefused:
            # One invocation occurred, but no mutation was accepted. Persist
            # truthful nonmutating failure evidence, not a zero-call owner fact.
            fact, accepted = record(False)
            self._append(accepted)
        return CompletionHandle(
            None if self.scenario in {"lost_result", "timeout_after_accept"} else fact,
            self.completion_gate,
        )

    def lookup(self, admission):
        # Direct fixture inspection. Production uses the guarded reservation.
        action = self._action(admission)
        with self._mutex:
            self._check()
            return self._lookup_locked(admission, action)

    def _lookup_locked(self, admission, action):
        prior = self._operations.get(admission.operation_id)
        if prior is None:
            return None
        if prior["identity"] != self._identity(admission, action):
            raise ReceiverError("receiver_identity_mismatch")
        if prior["fact"] is None:
            return None
        fact = prior["fact"].model_copy(
            update={"receipt_id": str(uuid4()), "observed_invocations": prior["invocations"]}
        )
        return sign_fact(fact, self._key)

    def lookup_completion(self, admission):
        return CompletionHandle(self.lookup(admission), self.lookup_gate)

    def counts(self, operation_id):
        prior = self._operations.get(operation_id)
        return (
            (0, 0)
            if prior is None
            else (
                prior["invocations"],
                0 if prior["fact"] is None else prior["fact"].committed_effects,
            )
        )

    def document(self, account_id, target):
        return self._documents.get((account_id, target), (1, ""))
