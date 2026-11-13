"""One FIFO and one owned native thread for the retained evaluation ledger."""

from __future__ import annotations

import asyncio
import base64
from collections import Counter
from concurrent.futures import Future
from contextlib import contextmanager
from dataclasses import dataclass
import json
import os
from pathlib import Path
import queue
import threading
import time
from uuid import uuid4

from .access import AccessError, NativeAccess
from .arbitration import CONTROL, ControlBusy
from .config import ProfileError, preflight, qualify_storage, read_profile, record_initialization
from .ledger import LedgerError, LedgerOpenCleanupError, SQLiteLedger, inspect_sqlite_runtime
from .models import ActorProof, Availability, CheckedActor


class OwnerError(RuntimeError):
    def __init__(self, code, *, outcome="not_applied"):
        self.code, self.outcome = code, outcome
        super().__init__(code)


_registry_lock = threading.Lock()
_registry = {}


class _Lifetime:
    def __init__(self, directory):
        self.path = directory / "owner.lock"
        self.key = os.path.normcase(str(directory.resolve() / "responsibilities.sqlite3"))
        self.handle = None

    def acquire(self):
        with _registry_lock:
            if self.key in _registry:
                raise OwnerError("owner_busy")
            _registry[self.key] = self
        try:
            self.handle = self.path.open("a+b", buffering=0)
            if os.name == "nt":
                import msvcrt

                self.handle.seek(0)
                msvcrt.locking(self.handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(self.handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BaseException as exc:
            self.release()
            if isinstance(exc, OSError):
                raise OwnerError("owner_busy") from None
            raise

    def bind(self, profile):
        # Byte zero is the live kernel lock on Windows. The retained fingerprint
        # after it prevents a restarted profile from extending dates or membership.
        self.handle.seek(1)
        fingerprint = profile.authority.evaluation_profile_fingerprint.encode("ascii")
        stored = self.handle.read(65)
        if not stored and profile.initialization == "fresh":
            self.handle.seek(0, os.SEEK_END)
            if self.handle.tell() == 0:
                self.handle.write(b"\0")
            self.handle.write(fingerprint)
            os.fsync(self.handle.fileno())
        elif profile.initialization == "fresh" or stored != fingerprint:
            raise OwnerError("profile_binding_mismatch")

    def release(self):
        if self.handle is not None:
            self.handle.close()
            self.handle = None
        with _registry_lock:
            if _registry.get(self.key) is self:
                del _registry[self.key]


@dataclass
class _Request:
    action: str
    proof: ActorProof
    args: tuple
    deadline: float
    future: Future
    write: bool
    reviewed_context: str | None = None
    write_may_have_applied: bool = False


class ResponsibilityOwner:
    def __init__(
        self,
        home: Path,
        setting: dict,
        *,
        native_enabled,
        workers: int,
        reload: bool,
        access: NativeAccess,
    ):
        self._home, self._setting = Path(home), dict(setting)
        mode = setting.get("mode")
        self.mode = mode if mode in ("off", "inspection", "evaluation") else None
        self._native_enabled, self._access = native_enabled, access
        self._workers, self._reload = workers, reload
        self._mutex = threading.Lock()
        self._queue = queue.SimpleQueue()
        self._counts = Counter()
        self._pending = 0
        self._thread = None
        self._started, self._finished = Future(), Future()
        self._closing = False
        self._reason = "disabled" if self.mode == "off" else "owner_unavailable"
        self._lifetime = None
        self._ledger = None
        self._terminal = False
        self._authorized = False
        self._incarnation = str(uuid4())
        self.profile = None

    async def start(self):
        with self._mutex:
            if self._thread is None and not self._closing:
                if self._setting == {"mode": "off", "profile": None}:
                    return
                self._thread = threading.Thread(target=self._run, name="responsibility-owner")
                self._thread.start()
            if self._thread is None:
                return
        await asyncio.shield(asyncio.wrap_future(self._started))

    async def close(self):
        with self._mutex:
            if not self._closing:
                self._closing = True
                self._reason = "owner_closed"
                self._queue.put(None)
            if self._thread is None:
                return
        await asyncio.shield(asyncio.wrap_future(self._finished))
        await asyncio.to_thread(self._thread.join)

    @contextmanager
    def _ledger_context(self):
        self._authorized = True
        try:
            yield
        finally:
            self._authorized = False

    def _assert_context(self):
        if (
            threading.current_thread() is not self._thread
            or not self._authorized
            or not CONTROL.owns_operation(self)
            or not self._lifetime
            or self._lifetime.handle is None
        ):
            raise OwnerError("owner_context_required")

    def _open(self):
        preflight(
            self._setting,
            runtime=inspect_sqlite_runtime(),
            workers=self._workers,
            reload=self._reload,
            native_enabled=self._native_enabled,
        )
        directory = qualify_storage(self._home)
        read_profile(directory)  # reject malformed profiles before acquiring the lock
        lifetime = _Lifetime(directory)
        lifetime.acquire()
        self._lifetime = lifetime
        with CONTROL.operation(self, timeout=2):
            profile, data = read_profile(directory)
            self.profile = profile
            readonly = profile.read_only(self.mode)
            path = directory / "responsibilities.sqlite3"
            fresh = profile.initialization == "fresh"
            pending = profile.initialization == "pending"
            if fresh and (path.exists() or readonly):
                raise OwnerError("fresh_store_required")
            if not fresh and not path.is_file():
                raise OwnerError("store_missing")
            if pending and readonly:
                raise OwnerError("store_initialization_incomplete")
            lifetime.bind(profile)
            if fresh:
                record_initialization(directory, data, "pending")
            with self._ledger_context():
                self._ledger = SQLiteLedger.open(
                    path,
                    store_id=profile.store_id,
                    authority=profile.authority,
                    owner_incarnation=self._incarnation,
                    limits=profile.ledger_limits,
                    assert_owner_context=self._assert_context,
                    initialize=fresh or pending,
                    read_only=readonly,
                )
            if fresh or pending:
                record_initialization(directory, data, "ready")

    def _run(self):
        try:
            self._open()
            with self._mutex:
                if not self._closing:
                    self._reason = None
            self._started.set_result(None)
            while True:
                job = self._queue.get()
                if job is None:
                    break
                self._perform(job)
        except LedgerOpenCleanupError as exc:
            self._ledger = exc.ledger
            with self._mutex:
                self._reason = exc.code
        except Exception as exc:
            with self._mutex:
                self._reason = getattr(exc, "code", "owner_unavailable")
        finally:
            # A blocked driver retains both its connection and its kernel lock.
            # If actual close fails, retain the lifetime object in the registry.
            try:
                if self._ledger is not None:
                    with CONTROL.operation(self, timeout=-1), self._ledger_context():
                        self._ledger.close()
                if self._lifetime is not None:
                    self._lifetime.release()
            except BaseException:
                # The registry pins the native lifetime and unresolved driver
                # handle even if a failed container is garbage collected.
                self._lifetime.unconfirmed_ledger = self._ledger
                self._finished.set_exception(
                    OwnerError("owner_stop_unconfirmed", outcome="unknown")
                )
            else:
                self._finished.set_result(None)
            if not self._started.done():
                self._started.set_result(None)

    def _perform(self, job):
        try:
            if not job.future.set_running_or_notify_cancel():
                return
            remaining = job.deadline - time.monotonic()
            if remaining <= 0:
                raise OwnerError("queue_expired")
            with CONTROL.operation(self, timeout=remaining):
                result = self._current_operation(job)
        except ControlBusy:
            outcome = "unknown" if job.write_may_have_applied else "not_applied"
            job.future.set_exception(OwnerError("control_busy", outcome=outcome))
        except (AccessError, ProfileError, OwnerError, LedgerError) as exc:
            if job.write_may_have_applied:
                exc = OwnerError(exc.code, outcome="unknown")
            job.future.set_exception(exc)
        except Exception:
            job.future.set_exception(OwnerError("operation_unavailable", outcome="unknown"))
        else:
            job.future.set_result(result)
        finally:
            with self._mutex:
                uid = job.proof.principal_id
                self._pending -= 1
                self._counts[uid] -= 1
                if not self._counts[uid]:
                    del self._counts[uid]

    def _current_operation(self, job):
        if self._terminal:
            raise OwnerError("owner_closed", outcome="unknown")
        proof = job.proof
        profile = self.profile
        current, _ = read_profile(qualify_storage(self._home))
        if current.authority != profile.authority or current.initialization != "ready":
            raise ProfileError("profile_binding_mismatch")
        if not self._native_enabled() or proof.principal_id not in profile.uids:
            raise AccessError("access_denied")
        with self._access.current(proof, write=job.write) as scope:
            readonly = current.read_only(self.mode)
            actor = CheckedActor(
                principal_id=proof.principal_id,
                workspace_id=proof.workspace_id,
                instance_id=profile.authority.instance_id,
                evaluation_profile_fingerprint=profile.authority.evaluation_profile_fingerprint,
                trusted_scope=scope,
                owner_incarnation=self._incarnation,
            )
            if job.reviewed_context is not None:
                # Exact comparison to the canonical encoding of strictly validated native
                # fields rejects every other encoding and never parses untrusted JSON.
                fields = [
                    1, actor.principal_id, actor.workspace_id, actor.instance_id,
                    self._ledger.store_epoch,
                ]
                canonical = json.dumps(fields, ensure_ascii=False, separators=(",", ":")).encode()
                expected = base64.urlsafe_b64encode(canonical).rstrip(b"=").decode("ascii")
                if job.reviewed_context != expected:
                    raise AccessError("scope_denied")
            if job.action == "availability":
                return Availability(
                    mode=self.mode,
                    enabled=True,
                    available=True,
                    read_only=readonly,
                    reason=None,
                    principal_id=actor.principal_id,
                    workspace_id=actor.workspace_id,
                    instance_id=actor.instance_id,
                    store_epoch=self._ledger.store_epoch,
                    evaluation_expires_at=profile.authority.evaluation_expires_at,
                    inspection_until=profile.inspection_until,
                    tracking_supported=True,
                )
            if job.write and readonly:
                raise OwnerError("read_only")
            with self._ledger_context():
                try:
                    result = getattr(self._ledger, job.action)(actor, *job.args)
                    if job.write:
                        job.write_may_have_applied = True
                        self._ledger.checkpoint()
                    return result
                except LedgerError as exc:
                    if job.write and exc.outcome == "unknown":
                        job.write_may_have_applied = True
                    raise
                except BaseException:
                    job.write_may_have_applied = job.write
                    raise
                finally:
                    if self._ledger.is_terminal():
                        self._terminal = True
                        with self._mutex:
                            self._reason = "owner_closed"

    async def _submit(
        self, action, proof, *args, write=False, reserved=False, reviewed_context=None
    ):
        if not isinstance(proof, ActorProof):
            raise AccessError("authentication_required")
        with self._mutex:
            if self._reason or self._closing:
                raise OwnerError(self._reason or "owner_closed")
            limits = self.profile.limits
            cap = limits["queue_total"] - (0 if reserved else limits["queue_reserved"])
            if self._pending >= cap or self._counts[proof.principal_id] >= limits["queue_per_uid"]:
                raise OwnerError("queue_full")
            self._pending += 1
            self._counts[proof.principal_id] += 1
            wait = limits["queue_wait_ms"] / 1000
            future = Future()
            job = _Request(action, proof, args, time.monotonic() + wait, future, write, reviewed_context)
            self._queue.put(job)
        wrapped = asyncio.wrap_future(future)
        # The asyncio waiter may disappear. Always observe detached exceptions;
        # capacity follows the concurrent future through actual worker completion.
        wrapped.add_done_callback(lambda f: None if f.cancelled() else f.exception())
        try:
            return await asyncio.wait_for(asyncio.shield(wrapped), timeout=wait)
        except asyncio.TimeoutError:
            if future.done():
                return future.result()
            if future.cancel():
                raise OwnerError("queue_expired") from None
            raise OwnerError("operation_unfinished", outcome="unknown") from None

    async def availability(self, proof):
        reason = self._reason
        if reason is None:
            try:
                return await self._submit("availability", proof)
            except (OwnerError, AccessError, ProfileError, LedgerError) as exc:
                reason = exc.code
        return Availability(
            mode=self.mode,
            enabled=self.mode in ("inspection", "evaluation"),
            available=False,
            read_only=True,
            reason=reason,
            tracking_supported=False,
        )

    async def command_with_metadata(self, proof, envelope, reviewed_context=None):
        return await self._submit(
            "execute", proof, envelope, write=True, reserved=envelope.command.operation != "admit",
            reviewed_context=reviewed_context,
        )

    async def command(self, proof, envelope):
        return (await self.command_with_metadata(proof, envelope)).result

    async def get_command(self, proof, command_id, reviewed_context=None):
        try:
            return await self._submit(
                "command_result", proof, command_id, reserved=True, reviewed_context=reviewed_context
            )
        except (AccessError, OwnerError, LedgerError, ProfileError) as exc:
            raise OwnerError(exc.code, outcome="unknown") from None

    async def snapshot(self, proof, reviewed_context=None):
        return await self._submit("snapshot", proof, reviewed_context=reviewed_context)

    async def detail(self, proof, responsibility_id, before=None, limit=None, reviewed_context=None):
        return await self._submit(
            "detail", proof, responsibility_id, before, limit, reviewed_context=reviewed_context
        )

    async def changes(self, proof, cursor, limit=None):
        return await self._submit("changes_after", proof, cursor, limit)
