"""One FIFO and one owned native thread for the retained evaluation ledger."""

from __future__ import annotations

import asyncio
import base64
from collections import Counter
from concurrent.futures import Future
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
import json
import logging
import os
from pathlib import Path
import queue
import threading
import time
from uuid import uuid4

from deeptutor.u2_fixture.identity import WORKER_STAGES

from .access import DEFINITE_DENIALS, AccessError, NativeAccess
from .accounting_models import PayerResolution
from .arbitration import CONTROL, ControlBusy
from .computer_config import read_computer
from .computer_owner import ComputerOwner
from .config import (
    ProfileError,
    preflight,
    qualify_storage,
    read_accounting,
    read_profile,
    read_registration,
    record_initialization,
)
from .effects_config import read_effects
from .effects_owner import EffectsOwner
from .handoff_models import (
    CheckedWorker,
    DiscoverResult,
    HelloResult,
    RenewRequest,
    RenewResult,
    WorkerCommandEnvelope,
    WorkerCommandResult,
    WorkerProof,
)
from .leases import LeaseRefused, LeaseTable
from .ledger import (
    CanonicalStudyReviewLedger,
    LedgerError,
    LedgerOpenCleanupError,
    SQLiteLedger,
    fence_review_participants,
    inspect_sqlite_runtime,
)
from .memory_config import read_memory
from .models import ActorProof, Availability, CheckedActor
from .occurrence_config import qualify_occurrences, read_occurrences
from .review_maintenance import lock_owner_file
from .study_review_errors import StudyReviewUnavailable
from .u2_config import qualify_u2, read_u2


class OwnerError(RuntimeError):
    def __init__(self, code, *, outcome="not_applied"):
        self.code, self.outcome = code, outcome
        super().__init__(code)


_registry_lock = threading.Lock()
_registry = {}
_CONTROL_WAKE = object()
_log = logging.getLogger(__name__)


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
            self.handle = lock_owner_file(self.path)
        except BaseException as exc:
            self.release()
            if isinstance(exc, OSError):
                raise OwnerError("owner_busy") from None
            raise

    def bind(
        self,
        profile,
        registration=None,
        accounting=None,
        effects=None,
        u2=None,
        occurrences=None,
        memory=None,
        computer=None,
    ):
        # Byte zero is the live kernel lock on Windows. The retained fingerprint
        # after it prevents a restarted profile from extending dates or membership.
        # A version 2 store also retains the registration digest after it, and a
        # level 3 store the accounting digest after that; a version 1 lock still
        # ends right after the fingerprint.
        self.handle.seek(1)
        fingerprint = profile.authority.evaluation_profile_fingerprint.encode("ascii")
        digest = b"" if registration is None else registration.digest.encode("ascii")
        pinned = b"" if accounting is None else accounting.digest.encode("ascii")
        effect_pin = b"" if effects is None else effects.digest.encode("ascii")
        u2_pin = b"" if u2 is None else u2.digest.encode("ascii")
        occurrence_pin = b"" if occurrences is None else occurrences.digest.encode("ascii")
        memory_pin = b"" if memory is None else memory.digest.encode("ascii")
        computer_pin = b"" if computer is None else computer.digest.encode("ascii")
        prefix = digest + pinned + effect_pin + u2_pin + occurrence_pin
        expected = prefix + memory_pin + computer_pin
        stored = self.handle.read(64)
        tail = self.handle.read(449)
        if not stored and not tail and profile.initialization == "fresh":
            self.handle.seek(0, os.SEEK_END)
            if self.handle.tell() == 0:
                self.handle.write(b"\0")
            self.handle.write(fingerprint + expected)
            os.fsync(self.handle.fileno())
        elif profile.initialization == "fresh" or stored != fingerprint:
            raise OwnerError("profile_binding_mismatch")
        elif tail != expected:
            if memory is not None and tail[:384] == prefix + memory_pin:
                raise OwnerError("computer_binding_mismatch")
            if (
                occurrences is not None
                and tail[:320] == digest + pinned + effect_pin + u2_pin + occurrence_pin
            ):
                raise OwnerError("memory_binding_mismatch")
            if (
                u2 is not None
                and tail[:256] == digest + pinned + effect_pin + u2_pin
                and (occurrences is not None or len(tail) > 256)
            ):
                raise OwnerError("occurrence_binding_mismatch")
            if (
                effects is not None
                and tail[:192] == digest + pinned + effect_pin
                and (u2 is not None or len(tail) >= 256)
            ):
                raise OwnerError("u2_binding_mismatch")
            if tail[:128] == digest + pinned and (effects is not None or len(tail) == 192):
                raise OwnerError("effects_binding_mismatch")
            # The registration part keeps its Slice 2 mapping; only a matching
            # registration part with a differing accounting part is level 3's.
            if (
                registration is not None
                and tail[:64] == digest
                and (accounting is not None or len(tail) == 128)
            ):
                raise OwnerError("accounting_binding_mismatch")
            raise OwnerError(
                "handoff_registration_mismatch"
                if registration is not None or len(tail) in (64, 128)
                else "profile_binding_mismatch"
            )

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


@dataclass
class _WorkerJob:
    """A worker-budget job: its own counter, never a Slice 1 queue slot."""

    run: object
    deadline: float
    future: Future
    write: bool
    write_may_have_applied: bool = False


def _wall():
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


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
        occurrence_clock=None,
    ):
        self._home, self._setting = Path(home), dict(setting)
        mode = setting.get("mode")
        self.mode = mode if mode in ("off", "inspection", "evaluation") else None
        self._native_enabled, self._access = native_enabled, access
        self._workers, self._reload = workers, reload
        self._mutex = threading.Lock()
        self._study_review_ledger = None
        self._study_review_writer = None
        self._queue = queue.SimpleQueue()
        self._control_queue = queue.SimpleQueue()
        self._control_wake_queued = False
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
        # Planner handoff (version 2 store only); all state below is owner-thread.
        self._monotonic = time.monotonic
        self._registration = None
        self._accounting = None  # level 3: the pinned AccountingBinding
        self._effects_binding = None
        self._u2_binding = None
        self._occurrence_binding = None
        self._memory_binding = None
        self._computer_binding = None
        self._computer_runtime = None
        self._occurrence_clock = occurrence_clock
        self._occurrence_cursor = None
        self._effects_runtime = None
        self._handoff_ready = False
        self._worker_pending = 0
        self._leases = None
        self._u2_leases = None
        self._u2_cursors = {}
        self._renewals = Counter()
        self._instances = {}
        self._discovery = {}
        self._hellos = {}  # worker_id -> monotonic time of its last registered hello
        self._next_sweep = None
        self._reported_sweep_failures = set()

    @property
    def handoff_enabled(self) -> bool:
        return self._handoff_ready and self._reason is None and not self._closing

    @property
    def accounting_enabled(self) -> bool:
        return self.handoff_enabled and self._accounting is not None

    @property
    def effects_enabled(self) -> bool:
        return self.handoff_enabled and self._effects_runtime is not None

    @property
    def classroom_binding(self):
        binding = self._effects_binding
        if self.effects_enabled and getattr(binding, "classroom_account", None) is not None:
            return binding.classroom_account, binding.classroom_id
        return None

    @property
    def worker_protocol(self) -> str | None:
        """The store level's worker protocol ("1.1" at level 3), None without handoff."""
        if not self.handoff_enabled:
            return None
        return "1.1" if self._accounting is not None else "1.0"

    def handoff_binding(self):
        """The validated registration (with secrets) for the private listener only."""
        return self._registration if self.handoff_enabled else None

    @property
    def u2_worker_incarnation(self):
        return self._incarnation if self._u2_binding is not None else None

    def bind_study_review_writer(self, writer_scope):
        self._study_review_writer = writer_scope

    def _study_review_writer_scope(self):
        if self._study_review_writer is None:
            raise StudyReviewUnavailable("study_review_writer_unavailable")
        return self._study_review_writer()

    def study_review_ledger(self):
        """Open the review writer selected by the stopped generation switch."""
        from .config import ProfileError, qualify_storage
        from .ledger import inspect_sqlite_runtime
        from .study_review_ledger import StudyReviewLedger

        with self._mutex:
            if self._closing:
                raise OwnerError("owner_closed")
            if self._study_review_ledger is None:
                if self._reload or type(self._workers) is not int or self._workers != 1:
                    raise ProfileError("unsupported_topology")
                if not inspect_sqlite_runtime().version_admissible:
                    raise ProfileError("unsupported_sqlite_runtime")
                directory = qualify_storage(self._home)
                database = directory / "study-reviews-v1.sqlite3"
                paths = (
                    database,
                    *(
                        directory / (database.name + suffix)
                        for suffix in (
                            "-wal",
                            "-shm",
                            "-journal",
                        )
                    ),
                )
                if any(
                    path.is_symlink()
                    or (
                        os.name == "nt"
                        and path.exists()
                        and path.lstat().st_file_attributes & 0x400
                    )
                    for path in paths
                ):
                    raise ProfileError("unsupported_storage_path")
                canonical = CanonicalStudyReviewLedger.open_active(
                    directory, writer_scope=self._study_review_writer_scope
                )
                self._study_review_ledger = (
                    canonical if canonical is not None else StudyReviewLedger(database)
                )
            return self._study_review_ledger

    @staticmethod
    def stopped_canonical_review(directory):
        """Open an already-fenced, isolated review copy for an operator drill."""
        return CanonicalStudyReviewLedger.open_active(directory)

    @staticmethod
    def fence_review_participants(paths, *, practice=False):
        return fence_review_participants(paths, practice=practice)

    @staticmethod
    def _activate_scoped_review(directory, read_members, *, clock=time.time, before_commit=None):
        """Internal app adapter port for resolving Practice membership under the cutover fences."""
        return CanonicalStudyReviewLedger._activate_with_resolved_members(
            directory, read_members, clock, before_commit
        )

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
            wants_u2 = qualify_u2(self._home) is not None
            wants_occurrences = qualify_occurrences(self._home) is not None
            registration = read_registration(self._home, profile, u2=wants_u2)
            # The level is chosen by which operator files exist; an accounting
            # file without a registration refuses (accounting_requires_handoff).
            accounting = read_accounting(self._home, profile, registration)
            effects = read_effects(
                self._home,
                profile,
                registration,
                accounting,
                u2=wants_u2,
                occurrences=wants_occurrences,
            )
            u2 = read_u2(self._home, profile, effects)
            occurrences = read_occurrences(self._home, profile, u2)
            memory = read_memory(self._home, profile, occurrences)
            computer = read_computer(self._home, profile, memory)
            if occurrences is not None and not callable(self._occurrence_clock):
                raise OwnerError("occurrence_clock_unavailable")
            lifetime.bind(
                profile, registration, accounting, effects, u2, occurrences, memory, computer
            )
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
                    handoff=registration,
                    accounting=accounting,
                    effects=effects,
                    u2=u2,
                    occurrences=occurrences,
                    occurrence_clock=self._occurrence_clock,
                    memory=memory,
                    computer=computer,
                )
            if computer is not None:
                self._computer_binding = computer
                self._computer_runtime = ComputerOwner(self, computer)
                with self._ledger_context():
                    self._computer_runtime.restart()
            if registration is not None:
                self._registration = registration
                self._accounting = accounting
                self._effects_binding = effects
                self._u2_binding = u2
                self._occurrence_binding = occurrences
                self._memory_binding = memory
                self._leases = LeaseTable(registration.limits.lease_ms)
                if u2 is not None:
                    self._u2_leases = LeaseTable(registration.limits.lease_ms)
                if not readonly:
                    # Worker commands are refused until every attempt of an
                    # earlier incarnation is closed. Read-only keeps them open.
                    with self._ledger_context():
                        self._ledger.close_restart_attempts(self._incarnation)
                        if u2 is not None:
                            self._ledger.u2_restart()
                        if memory is not None:
                            self._ledger.expire_memory()
                        self._ledger.checkpoint()
                    self._next_sweep = (
                        self._monotonic() + registration.limits.sweep_interval_ms / 1000
                    )
                self._handoff_ready = True
            if effects is not None:
                self._effects_runtime = EffectsOwner(self, effects)
                with self._ledger_context():
                    self._effects_runtime.initialize(readonly=readonly)
                    if not readonly:
                        self._ledger.checkpoint()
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
                # Accepted native controls have their own reserved ingress.
                # Results already own slots, so user saturation cannot hide them.
                try:
                    priority = self._control_queue.get_nowait()
                except queue.Empty:
                    priority = None
                if priority is not None:
                    self._perform(priority)
                    continue
                if self._effects_runtime is not None:
                    self._effects_runtime.drain_results()
                try:
                    job = self._queue.get(timeout=self._sweep_wait())
                except queue.Empty:
                    job = False
                if job is _CONTROL_WAKE:
                    with self._mutex:
                        self._control_wake_queued = False
                    job = False
                if job is None:
                    break
                if job is not False:
                    self._perform(job)
                self._maybe_sweep()
                if self._computer_runtime is not None:
                    self._computer_runtime.tick()
                if (
                    self._effects_runtime is not None
                    and self._control_queue.empty()
                    and self._queue.empty()
                ):
                    self._effects_runtime.tick()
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
                if self._effects_runtime is not None:
                    self._effects_runtime.close()
                if self._computer_runtime is not None:
                    self._computer_runtime.close()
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
        if isinstance(job, _WorkerJob):
            return self._perform_worker(job)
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

    def _perform_worker(self, job):
        # The worker slot is free before the reply resolves, so a worker's
        # next command is never refused by its own finished one.
        result = error = None
        try:
            if not job.future.set_running_or_notify_cancel():
                return
            remaining = job.deadline - time.monotonic()
            if remaining <= 0:
                raise OwnerError("queue_expired")
            with CONTROL.operation(self, timeout=remaining):
                result = self._worker_operation(job)
        except ControlBusy:
            outcome = "unknown" if job.write_may_have_applied else "not_applied"
            error = OwnerError("control_busy", outcome=outcome)
        except (AccessError, ProfileError, OwnerError, LedgerError) as exc:
            error = OwnerError(exc.code, outcome="unknown") if job.write_may_have_applied else exc
        except Exception:
            error = OwnerError("operation_unavailable", outcome="unknown")
        finally:
            with self._mutex:
                self._worker_pending -= 1
        if error is not None:
            job.future.set_exception(error)
        else:
            job.future.set_result(result)

    def _current_operation(self, job):
        if self._terminal:
            raise OwnerError("owner_closed", outcome="unknown")
        proof = job.proof
        profile = self.profile
        current, _ = read_profile(qualify_storage(self._home))
        if current.authority != profile.authority or current.initialization != "ready":
            raise ProfileError("profile_binding_mismatch")
        self._check_registration(current)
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
            if (
                job.action.startswith(("u2_", "occurrence_", "memory_", "computer_", "inbox_"))
                and job.reviewed_context is None
            ):
                raise AccessError("scope_denied")
            if job.reviewed_context is not None:
                # Exact comparison to the canonical encoding of strictly validated native
                # fields rejects every other encoding and never parses untrusted JSON.
                fields = [
                    1,
                    actor.principal_id,
                    actor.workspace_id,
                    actor.instance_id,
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
            args = job.args
            if job.action == "planning_handoff":
                leases = self._leases.snapshot(self._monotonic()) if self._leases else {}
                args = (*args, leases, readonly)
            elif job.action in {
                "responsibility_accounting",
                "u2_view",
                "u2_history",
                "occurrence_view",
                "memory_view",
                "computer_view",
                "inbox_view",
            }:
                args = (*args, readonly)
            if job.action == "inbox_view" and job.args[0] == "reconciliation":
                dispatcher = (
                    self._effects_runtime.dispatcher if self._effects_runtime is not None else None
                )
                args = (*args, dispatcher.pending_completions() if dispatcher is not None else ())
            if job.action in {"computer_view", "computer_command", "computer_heartbeat"}:
                session_hash = session_expires_at = None
                if self._computer_binding is not None and self._computer_binding.session_control:
                    with self._access.current_approval(proof, write=job.write) as session:
                        if session.distinct_session:
                            session_hash = session.session_hash
                            session_expires_at = session.expires_at
                args = (
                    *args,
                    self._computer_runtime is not None and self._computer_runtime.available,
                    session_hash,
                )
                if job.action == "computer_command":
                    args = (*args, session_expires_at)
            with self._ledger_context():
                try:
                    if job.action.startswith("effect_") and self._effects_runtime is not None:
                        result = self._effects_runtime.perform(job, actor)
                    else:
                        result = getattr(self._ledger, job.action)(actor, *args)
                    if job.write:
                        job.write_may_have_applied = True
                        if self._computer_runtime is not None and job.action in {
                            "execute",
                            "computer_command",
                        }:
                            self._computer_runtime.fence_if_needed()
                        # Leases of attempts this control closed end after commit.
                        self._drop(getattr(result, "closed_attempts", ()))
                        if self._effects_runtime is not None:
                            self._effects_runtime.preparations.drop(
                                getattr(result, "closed_preparations", ())
                            )
                            self._effects_runtime.sync_witnesses()
                        self._ledger.checkpoint()
                    return result
                except LedgerError as exc:
                    if job.write and exc.outcome == "unknown":
                        job.write_may_have_applied = True
                        if self._computer_runtime is not None and job.action in {
                            "execute",
                            "computer_command",
                        }:
                            self._computer_runtime.fence_if_needed()
                    raise
                except BaseException:
                    job.write_may_have_applied = job.write
                    if self._computer_runtime is not None and job.action in {
                        "execute",
                        "computer_command",
                    }:
                        self._computer_runtime.fence_if_needed()
                    raise
                finally:
                    if self._ledger.is_terminal():
                        self._terminal = True
                        with self._mutex:
                            self._reason = "owner_closed"

    # Planner handoff (version 2). Worker jobs run on the owner thread under G,
    # one at a time on their own counter, never using Slice 1 queue capacity.

    def _check_registration(self, profile):
        """Per-operation re-read: absent for version 1, the started digest for 2,
        and the accounting file absent below level 3, its started digest at 3."""
        try:
            found = read_registration(self._home, profile, u2=self._u2_binding is not None)
            digest = found and found.digest
        except ProfileError:
            digest = "invalid"
        if digest != (self._registration and self._registration.digest):
            raise ProfileError("handoff_registration_mismatch")
        try:
            found = read_accounting(self._home, profile, self._registration)
            digest = found and found.digest
        except ProfileError as error:
            if error.code == "accounting_requires_handoff":
                raise
            digest = "invalid"
        if digest != (self._accounting and self._accounting.digest):
            raise ProfileError("accounting_binding_mismatch")
        try:
            found = read_effects(
                self._home,
                profile,
                self._registration,
                self._accounting,
                u2=self._u2_binding is not None,
                occurrences=self._occurrence_binding is not None,
            )
            digest = found and found.digest
        except ProfileError:
            digest = "invalid"
        if digest != (self._effects_binding and self._effects_binding.digest):
            raise ProfileError("effects_binding_mismatch")
        found = read_u2(self._home, profile, self._effects_binding)
        if (found and found.digest) != (self._u2_binding and self._u2_binding.digest):
            raise ProfileError("u2_binding_mismatch")
        occurrences = read_occurrences(self._home, profile, found)
        if (occurrences and occurrences.digest) != (
            self._occurrence_binding and self._occurrence_binding.digest
        ):
            raise ProfileError("occurrence_binding_mismatch")
        memory = read_memory(self._home, profile, occurrences)
        if (memory and memory.digest) != (self._memory_binding and self._memory_binding.digest):
            raise ProfileError("memory_binding_mismatch")
        computer = read_computer(self._home, profile, memory)
        if (computer and computer.digest) != (
            self._computer_binding and self._computer_binding.digest
        ):
            raise ProfileError("computer_binding_mismatch")

    def _drop(self, keys):
        if self._leases is not None and keys:
            self._leases.drop(keys)
            for key in keys:
                self._renewals.pop(key, None)

    @contextmanager
    def _recheck(self, account_id, workspace_id, *, write):
        """Token-free account check: allowlist, then every native predicate."""
        if not self._native_enabled():
            raise AccessError("native_source_unavailable")
        if account_id not in self.profile.uids:
            raise AccessError("access_denied")
        with self._access.current_account(account_id, workspace_id, write=write):
            yield

    def _with_account(self, identity, run, *, write=True):
        """Run under the account check; a definite denial runs with denied=True,
        an unavailable read refuses before any canonical transaction."""
        entered = False
        try:
            with self._recheck(identity[0], identity[1], write=write):
                entered = True
                return run(False)
        except AccessError as exc:
            if entered or exc.code not in DEFINITE_DENIALS:
                raise
        return run(True)

    def _checked_worker(self, proof):
        if not isinstance(proof, WorkerProof):
            raise OwnerError("worker_credential_required")
        if proof.owner_incarnation != self._incarnation:
            raise OwnerError("stale_incarnation")
        if self._instances.get(proof.instance_id) != proof.worker_id:
            raise OwnerError("stale_instance")
        return self._worker(proof.worker_id, proof.instance_id)

    def _worker(self, worker_id, instance_id):
        return CheckedWorker(
            worker_id=worker_id,
            instance_id=instance_id,
            owner_incarnation=self._incarnation,
            store_instance_id=self.profile.authority.instance_id,
            evaluation_profile_fingerprint=self.profile.authority.evaluation_profile_fingerprint,
            registration_digest=self._registration.digest,
        )

    def _planning_worker(self, proof):
        worker = self._checked_worker(proof)
        if self._u2_binding is not None and worker.worker_id in WORKER_STAGES:
            raise OwnerError("worker_credential_required")
        return worker

    def _u2_worker(self, proof):
        worker = self._checked_worker(proof)
        if self._u2_binding is None or worker.worker_id not in WORKER_STAGES:
            raise OwnerError("worker_credential_required")
        return worker

    def _sweep_u2(self):
        leases = self._u2_leases.snapshot(self._monotonic())
        expired = self._ledger.u2_expire()
        active, retired = self._ledger.u2_sweep(leases, self._instances)
        self._u2_leases.drop(leases.keys() - active)
        return expired or retired

    def _u2_lease_live(self, fence):
        fact = self._u2_leases.snapshot(self._monotonic()).get(fence)
        return fact is not None and not fact.expired

    def _sweep_occurrences(self):
        deadline = self._monotonic() + self._registration.limits.worker_transaction_ms / 1000
        candidates = self._ledger.occurrence_candidates(self._occurrence_cursor)
        changed = False
        for index, key in enumerate(candidates):
            if index and self._monotonic() >= deadline:
                break
            self._occurrence_cursor = key
            try:
                changed |= self._with_account(
                    key, lambda denied: self._ledger.occurrence_tick(key, denied=denied)
                )
            except (AccessError, LedgerError) as error:
                if error.code not in (
                    "native_source_unavailable",
                    "workspace_unavailable",
                    "capacity_exhausted",
                ):
                    raise
        return changed

    def _worker_operation(self, job):
        if self._terminal:
            raise OwnerError("owner_closed", outcome="unknown")
        current, _ = read_profile(qualify_storage(self._home))
        if current.authority != self.profile.authority or current.initialization != "ready":
            raise ProfileError("profile_binding_mismatch")
        self._check_registration(current)
        if job.write and current.read_only(self.mode):
            raise OwnerError("read_only")
        with self._ledger_context():
            try:
                return job.run(job)
            except LedgerError as exc:
                if job.write and exc.outcome == "unknown":
                    job.write_may_have_applied = True
                raise
            finally:
                if self._ledger.is_terminal():
                    self._terminal = True
                    with self._mutex:
                        self._reason = "owner_closed"

    def _sweep_wait(self):
        waits = []
        if self._next_sweep is not None:
            waits.append(max(0.0, self._next_sweep - self._monotonic()))
        if self._effects_runtime is not None:
            waits.append(self._effects_runtime.wait())
        if self._computer_runtime is not None:
            waits.append(self._computer_runtime.wait())
        return min(waits) if waits else None

    def _maybe_sweep(self):
        """Close lapsed leases as a worker-budget job, only while writable."""
        if self._next_sweep is None or self._monotonic() < self._next_sweep:
            return
        if datetime.now(UTC) >= datetime.fromisoformat(
            self.profile.authority.evaluation_expires_at
        ):
            self._next_sweep = None  # Normal retirement follows the pinned cutoff.
            return
        with self._mutex:
            limits = self._registration.limits
            if self._closing or self._worker_pending >= limits.worker_commands_in_flight:
                return  # the queued worker job runs first; the sweep follows it
            self._worker_pending += 1
        phase = "authority"
        try:
            with CONTROL.operation(self, timeout=self.profile.limits["queue_wait_ms"] / 1000):
                current, _ = read_profile(qualify_storage(self._home))
                if self._terminal:
                    return
                if current.authority != self.profile.authority:
                    raise ProfileError("profile_binding_mismatch")
                self._check_registration(current)
                if current.read_only(self.mode):
                    return
                phase = "lease_snapshot"
                now = self._monotonic()
                expired, leased = self._leases.expired(now), self._leases.snapshot(now)
                with self._ledger_context():
                    try:
                        phase = "memory_expiry"
                        if self._memory_binding is not None and self._ledger.expire_memory():
                            self._ledger.checkpoint()
                        phase = "effect_witnesses"
                        if self._effects_runtime is not None:
                            self._effects_runtime.sweep()
                        phase = "lease_settlement"
                        # An open attempt of this incarnation without a lease
                        # (its grant was lost after the commit) is swept too.
                        stranded = frozenset(
                            key for key in self._ledger.open_attempt_keys() if key not in leased
                        )
                        expired = expired | stranded
                        if expired:
                            closed = self._ledger.sweep_expired(expired, dict(self._renewals))
                            self._drop(closed)
                            self._ledger.checkpoint()
                        phase = "u2_recovery"
                        if self._u2_binding is not None:
                            if self._sweep_u2():
                                self._ledger.checkpoint()
                        phase = "occurrence_recovery"
                        if self._occurrence_binding is not None and self._sweep_occurrences():
                            self._ledger.checkpoint()
                    finally:
                        if self._ledger.is_terminal():
                            self._terminal = True
                            with self._mutex:
                                self._reason = "owner_closed"
        except ControlBusy:
            pass  # Expected contention is distinct from a recurring maintenance incident.
        except Exception as exc:
            if phase not in self._reported_sweep_failures:
                self._reported_sweep_failures.add(phase)
                if isinstance(exc, (AccessError, ProfileError)):
                    reason = "authority_unavailable"
                elif isinstance(exc, LedgerError):
                    reason = "ledger_unavailable"
                else:
                    reason = "internal_failure"
                _log.warning("AVEN maintenance blocked phase=%s reason=%s", phase, reason)
        else:
            if self._reported_sweep_failures:
                _log.info(
                    "AVEN maintenance sweep completed after failures phases=%s",
                    ",".join(sorted(self._reported_sweep_failures)),
                )
                self._reported_sweep_failures.clear()
        finally:
            with self._mutex:
                self._worker_pending -= 1
            self._next_sweep = self._monotonic() + limits.sweep_interval_ms / 1000

    async def _submit_worker(self, run, *, write):
        with self._mutex:
            if self._closing:
                raise OwnerError("owner_closed")
            if not self._started.done():
                raise OwnerError("handoff_starting")
            if self._reason:
                raise OwnerError(self._reason)
            if not self._handoff_ready:
                raise OwnerError("handoff_unsupported")
            if self._worker_pending >= self._registration.limits.worker_commands_in_flight:
                raise OwnerError("worker_busy")
            self._worker_pending += 1
            wait = self.profile.limits["queue_wait_ms"] / 1000
            future = Future()
            self._queue.put(_WorkerJob(run, time.monotonic() + wait, future, write))
        return await self._await_job(future, wait)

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
            job = _Request(
                action, proof, args, time.monotonic() + wait, future, write, reviewed_context
            )
            is_control = self._effects_runtime is not None and (
                (action == "execute" and args[0].command.operation in {"pause", "cancel", "revise"})
                or (action == "effect_pairing" and args[1])
                or (
                    action == "effect_command"
                    and args[1].command.operation
                    in {"revoke_permission", "stop_outcome_checks", "reject"}
                )
                or (
                    action == "memory_command"
                    and args[1].command.operation in {"delete", "withdraw", "reject"}
                )
                or (
                    action == "computer_command"
                    and args[1].command.operation in {"takeover", "cancel", "withdraw"}
                )
            )
            if is_control:
                self._control_queue.put(job)
                if not self._control_wake_queued:
                    self._control_wake_queued = True
                    self._queue.put(_CONTROL_WAKE)
            else:
                self._queue.put(job)
        return await self._await_job(future, wait)

    @staticmethod
    async def _await_job(future, wait):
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
            "execute",
            proof,
            envelope,
            write=True,
            reserved=envelope.command.operation != "admit",
            reviewed_context=reviewed_context,
        )

    async def command(self, proof, envelope):
        return (await self.command_with_metadata(proof, envelope)).result

    async def get_command(self, proof, command_id, reviewed_context=None):
        try:
            return await self._submit(
                "command_result",
                proof,
                command_id,
                reserved=True,
                reviewed_context=reviewed_context,
            )
        except (AccessError, OwnerError, LedgerError, ProfileError) as exc:
            raise OwnerError(exc.code, outcome="unknown") from None

    async def snapshot(self, proof, reviewed_context=None):
        return await self._submit("snapshot", proof, reviewed_context=reviewed_context)

    async def inbox(self, proof, reviewed_context, filter_=None, after=None):
        return await self._submit(
            "inbox_view", proof, filter_, after, reviewed_context=reviewed_context
        )

    async def detail(
        self, proof, responsibility_id, before=None, limit=None, reviewed_context=None
    ):
        return await self._submit(
            "detail", proof, responsibility_id, before, limit, reviewed_context=reviewed_context
        )

    async def changes(self, proof, cursor, limit=None):
        return await self._submit("changes_after", proof, cursor, limit)

    async def planning_handoff(self, proof, responsibility_id, reviewed_context=None):
        """PlanningHandoffView or None (unknown or cross-scope); never writes."""
        return await self._submit(
            "planning_handoff", proof, responsibility_id, reviewed_context=reviewed_context
        )

    async def accounting(self, proof, responsibility_id, reviewed_context=None):
        """ResponsibilityAccountingView or None (unknown or cross-scope); never
        writes. Below level 3 the ledger refuses `accounting_unsupported`."""
        return await self._submit(
            "responsibility_accounting", proof, responsibility_id, reviewed_context=reviewed_context
        )

    async def effects(self, proof, responsibility_id, reviewed_context=None):
        return await self._submit(
            "effect_view", proof, responsibility_id, reviewed_context=reviewed_context
        )

    async def effect_pairing(self, proof, responsibility_id, reviewed_context, *, revoke):
        if not self.effects_enabled:
            raise AccessError("scope_denied")
        return await self._submit(
            "effect_pairing",
            proof,
            responsibility_id,
            revoke,
            write=True,
            reserved=revoke,
            reviewed_context=reviewed_context,
        )

    async def effect_detail(
        self,
        proof,
        responsibility_id,
        intent_id,
        reviewed_context=None,
        *,
        action_id=None,
        approval_id=None,
        include_cost=False,
        include_review_expiry=False,
    ):
        return await self._submit(
            "effect_detail",
            proof,
            responsibility_id,
            intent_id,
            action_id,
            approval_id,
            include_cost,
            include_review_expiry,
            reviewed_context=reviewed_context,
        )

    async def effect_command(self, proof, responsibility_id, envelope, reviewed_context=None):
        return await self._submit(
            "effect_command",
            proof,
            responsibility_id,
            envelope,
            write=True,
            reserved=envelope.command.operation not in {"request_intent", "revise_intent"},
            reviewed_context=reviewed_context,
        )

    async def effect_result(self, proof, responsibility_id, command_id, reviewed_context=None):
        return await self._submit(
            "effect_result",
            proof,
            responsibility_id,
            command_id,
            reserved=True,
            reviewed_context=reviewed_context,
        )

    async def u2_view(self, proof, responsibility_id, reviewed_context, *, current_delivery=False):
        return await self._submit(
            "u2_view", proof, responsibility_id, current_delivery, reviewed_context=reviewed_context
        )

    async def u2_history(
        self, proof, responsibility_id, run_id, reviewed_context, *, current_delivery=False
    ):
        return await self._submit(
            "u2_history",
            proof,
            responsibility_id,
            run_id,
            current_delivery,
            reviewed_context=reviewed_context,
        )

    async def u2_start(self, proof, responsibility_id, command, reviewed_context):
        return await self._submit(
            "u2_start",
            proof,
            responsibility_id,
            command,
            write=True,
            reviewed_context=reviewed_context,
        )

    async def u2_receipt(self, proof, responsibility_id, command_id, reviewed_context):
        return await self._submit(
            "u2_receipt",
            proof,
            responsibility_id,
            command_id,
            reserved=True,
            reviewed_context=reviewed_context,
        )

    async def u2_artifact(self, proof, responsibility_id, run_id, name, reviewed_context):
        return await self._submit(
            "u2_artifact", proof, responsibility_id, run_id, name, reviewed_context=reviewed_context
        )

    async def occurrence_view(self, proof, responsibility_id, reviewed_context):
        return await self._submit(
            "occurrence_view", proof, responsibility_id, reviewed_context=reviewed_context
        )

    async def occurrence_command(self, proof, responsibility_id, envelope, reviewed_context):
        return await self._submit(
            "occurrence_command",
            proof,
            responsibility_id,
            envelope,
            write=True,
            reviewed_context=reviewed_context,
        )

    async def occurrence_receipt(self, proof, responsibility_id, command_id, reviewed_context):
        return await self._submit(
            "occurrence_receipt",
            proof,
            responsibility_id,
            command_id,
            reserved=True,
            reviewed_context=reviewed_context,
        )

    async def memory_view(self, proof, responsibility_id, offset, reviewed_context):
        return await self._submit(
            "memory_view", proof, responsibility_id, offset, reviewed_context=reviewed_context
        )

    async def memory_recall(self, proof, responsibility_id, query, reviewed_context):
        return await self._submit(
            "memory_recall", proof, responsibility_id, query, reviewed_context=reviewed_context
        )

    async def memory_command(self, proof, responsibility_id, envelope, reviewed_context):
        cleanup = envelope.command.operation in {"delete", "withdraw", "reject"}
        return await self._submit(
            "memory_command",
            proof,
            responsibility_id,
            envelope,
            write=True,
            reserved=cleanup,
            reviewed_context=reviewed_context,
        )

    async def memory_receipt(self, proof, responsibility_id, command_id, reviewed_context):
        return await self._submit(
            "memory_receipt",
            proof,
            responsibility_id,
            command_id,
            reserved=True,
            reviewed_context=reviewed_context,
        )

    async def computer_view(self, proof, responsibility_id, reviewed_context, *, requires=None):
        return await self._submit(
            "computer_view", proof, responsibility_id, requires, reviewed_context=reviewed_context
        )

    async def computer_command(self, proof, responsibility_id, envelope, reviewed_context):
        return await self._submit(
            "computer_command",
            proof,
            responsibility_id,
            envelope,
            write=True,
            reserved=envelope.command.operation in {"takeover", "cancel", "withdraw"},
            reviewed_context=reviewed_context,
        )

    async def computer_heartbeat(self, proof, responsibility_id, heartbeat, reviewed_context):
        return await self._submit(
            "computer_heartbeat",
            proof,
            responsibility_id,
            heartbeat,
            write=True,
            reviewed_context=reviewed_context,
        )

    async def computer_receipt(self, proof, responsibility_id, command_id, reviewed_context):
        return await self._submit(
            "computer_receipt",
            proof,
            responsibility_id,
            command_id,
            reserved=True,
            reviewed_context=reviewed_context,
        )

    async def computer_artifact(self, proof, responsibility_id, run_id, reviewed_context):
        return await self._submit(
            "computer_artifact", proof, responsibility_id, run_id, reviewed_context=reviewed_context
        )

    async def worker_u2_claim(self, proof):
        def run(job):
            worker = self._u2_worker(proof)
            limits = self._registration.limits
            polling = self._discovery[worker.instance_id]
            now = self._monotonic()
            if polling[0] is not None and now - polling[0] < limits.discovery_interval_ms / 1000:
                raise OwnerError("discovery_rate_limited")
            polling[0] = now
            if self._sweep_u2():
                job.write_may_have_applied = True
                self._ledger.checkpoint()
            deadline = now + limits.worker_transaction_ms / 1000
            held, candidates = self._ledger.u2_candidates(
                worker, self._u2_cursors.get(worker.worker_id)
            )
            for index, candidate in enumerate(candidates):
                if index and self._monotonic() >= deadline:
                    break
                if not held:
                    *_, run_id, started_at = candidate
                    self._u2_cursors[worker.worker_id] = (started_at, run_id)
                try:
                    result = self._with_account(
                        candidate,
                        lambda denied: self._ledger.u2_claim(
                            candidate,
                            worker,
                            denied=denied,
                            leased=self._u2_lease_live,
                        ),
                    )
                except AccessError as exc:
                    if exc.code not in ("native_source_unavailable", "workspace_unavailable"):
                        raise
                    continue
                job.write_may_have_applied = True
                if result is None:
                    continue
                assignment, granted = result
                if granted:
                    self._u2_leases.grant(
                        assignment["fence"],
                        assignment["attempt_no"],
                        worker.instance_id,
                        self._monotonic(),
                    )
                    self._ledger.checkpoint()
                if not self._u2_lease_live(assignment["fence"]):
                    if self._sweep_u2():
                        self._ledger.checkpoint()
                    return None
                return assignment
            return None

        return await self._submit_worker(run, write=True)

    async def worker_u2_checkpoint(self, proof, submission):
        def run(job):
            worker = self._u2_worker(proof)
            candidate = self._ledger.u2_checkpoint_identity(worker, submission)

            accepted = self._with_account(
                candidate,
                lambda denied: self._ledger.u2_checkpoint(
                    candidate,
                    worker,
                    submission,
                    denied=denied,
                    leased=lambda: self._u2_lease_live(submission.fence),
                ),
            )
            job.write_may_have_applied = True
            self._ledger.checkpoint()
            if not accepted:
                raise OwnerError("attempt_closed")
            self._u2_leases.drop((submission.fence,))

        return await self._submit_worker(run, write=True)

    async def worker_hello(self, worker_id) -> HelloResult:
        """Mint and store a worker instance; earlier instances of that worker retire."""

        def run(job):
            if worker_id not in self._registration.worker_ids:
                raise OwnerError("worker_credential_required")
            last, now = self._hellos.get(worker_id), self._monotonic()
            interval = self._registration.limits.discovery_interval_ms / 1000
            if last is not None and now - last < interval:
                raise OwnerError("discovery_rate_limited")
            instance_id = str(uuid4())
            try:
                result = self._ledger.register_instance(
                    self._worker(worker_id, instance_id), worker_id
                )
            except LedgerError:
                raise
            except BaseException:
                job.write_may_have_applied = True
                raise
            job.write_may_have_applied = True
            self._hellos[worker_id] = now
            for instance, owner in list(self._instances.items()):
                if owner == worker_id:
                    del self._instances[instance]
                    self._discovery.pop(instance, None)
            self._instances[instance_id] = worker_id
            self._discovery[instance_id] = [None, 0]
            self._ledger.checkpoint()
            return result

        return await self._submit_worker(run, write=True)

    async def worker_discover(self, proof) -> DiscoverResult:
        """Opaque handles of claimable assignments on accounts that pass the recheck."""

        def run(job):
            worker = self._planning_worker(proof)
            limits = self._registration.limits
            state = self._discovery[worker.instance_id]
            now = self._monotonic()
            if state[0] is not None and now - state[0] < limits.discovery_interval_ms / 1000:
                raise OwnerError("discovery_rate_limited")
            state[0], state[1] = now, state[1] + 1
            # Account checks share the worker transaction budget: once it is
            # spent, return the handles checked so far (at least one check).
            deadline = now + limits.worker_transaction_ms / 1000
            handles, verdicts = [], {}
            for assignment_id, account_id, workspace_id in self._ledger.discover_candidates(
                self.profile.limits["history_max"]
            ):
                scope = (account_id, workspace_id)
                if scope not in verdicts:
                    if verdicts and self._monotonic() >= deadline:
                        break
                    try:
                        with self._recheck(account_id, workspace_id, write=True):
                            verdicts[scope] = True
                    except AccessError:
                        verdicts[scope] = False
                if verdicts[scope]:
                    handles.append(assignment_id)
                    if len(handles) == limits.discovery_rows:
                        break
            return DiscoverResult(handles=tuple(handles))

        return await self._submit_worker(run, write=False)

    async def worker_command(self, proof, envelope) -> WorkerCommandResult:
        """claim, checkpoint, propose_plan or release; one decision transaction."""

        def run(job):
            worker = self._planning_worker(proof)
            command = WorkerCommandEnvelope.model_validate(envelope.model_dump(mode="json"))
            identity = self._ledger.assignment_identity(command.command.assignment_id)
            # Level 3: the payer comes from the pinned file for the parent's
            # account, resolved before the ledger; never from worker input.
            payer = {}
            if self._accounting is not None and command.command.operation == "claim":
                payer["payer"] = (
                    self._accounting.resolve(identity[0])
                    if identity is not None
                    else PayerResolution(status="none", payer_id=None)
                )

            def execute(denied):
                now = self._monotonic()
                calls = self._discovery[worker.instance_id][1]
                try:
                    outcome = self._ledger.worker_execute(
                        worker,
                        command,
                        self._leases.expired(now),
                        denied,
                        self._leases.snapshot(now),
                        discovery_calls=calls,
                        renewals=dict(self._renewals),
                        **payer,
                    )
                except LedgerError:
                    raise
                except BaseException:
                    job.write_may_have_applied = True
                    raise
                job.write_may_have_applied = True
                # Every attempt the ledger closed, overrun closures included.
                self._drop(outcome.closed)
                if outcome.granted is not None:
                    key, fence, holder = outcome.granted
                    self._leases.grant(key, fence, holder, self._monotonic())
                    self._discovery[worker.instance_id][1] = 0
                self._ledger.checkpoint()
                return outcome.result

            if identity is None:
                return execute(False)
            return self._with_account(identity, execute)

        return await self._submit_worker(run, write=True)

    async def worker_renew(self, proof, request) -> RenewResult:
        """Extend the in-memory lease after read-only checks; never writes."""

        def run(job):
            worker = self._planning_worker(proof)
            checked = RenewRequest.model_validate(request.model_dump(mode="json"))
            identity = self._ledger.assignment_identity(checked.assignment_id)
            if identity is None:
                raise OwnerError("stale_fence")

            def renew(denied):
                if denied:
                    raise OwnerError("account_access_lost")  # the lease lapses; a write closes it
                key = self._ledger.worker_renew_check(worker, checked)
                try:
                    remaining = self._leases.renew(
                        key, checked.fence, self._monotonic(), contact_at=_wall()
                    )
                except LeaseRefused as refused:
                    raise OwnerError(refused.reason) from None
                self._renewals[key] += 1
                return RenewResult(
                    assignment_id=checked.assignment_id,
                    attempt_no=checked.attempt_no,
                    fence=checked.fence,
                    lease_remaining_ms=remaining,
                )

            return self._with_account(identity, renew, write=False)

        return await self._submit_worker(run, write=True)

    async def worker_result(self, proof, command_id) -> WorkerCommandResult:
        """Original receipt of an earlier command; every error is unknown."""

        def run(job):
            worker = self._planning_worker(proof)
            return self._ledger.worker_result(worker.worker_id, command_id)

        try:
            return await self._submit_worker(run, write=False)
        except (AccessError, OwnerError, LedgerError, ProfileError) as exc:
            raise OwnerError(exc.code, outcome="unknown") from None

    def _effect_worker(self, proof):
        worker = self._checked_worker(proof)
        if self._effects_runtime is None:
            raise OwnerError("effects_unsupported")
        if worker.worker_id not in self._effects_binding.preparer_worker_ids:
            raise OwnerError("worker_credential_required")
        return worker

    async def worker_effect_discover(self, proof):
        def run(job):
            worker = self._effect_worker(proof)
            state = self._discovery[worker.instance_id]
            now = self._monotonic()
            limits = self._registration.limits
            if state[0] is not None and now - state[0] < limits.discovery_interval_ms / 1000:
                raise OwnerError("discovery_rate_limited")
            state[0], state[1] = now, state[1] + 1
            handles, verdicts = [], {}
            deadline = now + limits.worker_transaction_ms / 1000
            for (
                intent_id,
                account,
                workspace,
                rid,
                generation,
            ) in self._ledger.effect_prepare_candidates(self.profile.limits["history_max"]):
                identity = account, workspace
                if identity not in verdicts:
                    if verdicts and self._monotonic() >= deadline:
                        break
                    try:
                        with self._recheck(account, workspace, write=True):
                            verdicts[identity] = True
                    except AccessError:
                        verdicts[identity] = False
                if verdicts[identity]:
                    handles.append(dict(intent_id=intent_id, generation=generation))
                    if len(handles) >= limits.discovery_rows:
                        break
            return dict(protocol_version="1.0", handles=handles)

        return await self._submit_worker(run, write=False)

    async def worker_effect_command(self, proof, envelope):
        from .effects_models import EffectPreparationEnvelope

        def run(job):
            worker = self._effect_worker(proof)
            checked = EffectPreparationEnvelope.model_validate(envelope.model_dump(mode="json"))
            runtime = self._effects_runtime
            identity = self._ledger.effect_intent_identity(checked.command.intent_id)

            def execute(denied):
                runtime.sweep()
                outcome = self._ledger.effect_prepare_execute(
                    worker,
                    checked,
                    lease_view=runtime.preparations.snapshot(self._monotonic()),
                    denied=denied,
                )
                job.write_may_have_applied = True
                runtime.preparations.drop(outcome.closed)
                if outcome.granted is not None:
                    key, fence, holder = outcome.granted
                    runtime.preparations.grant(key, fence, holder, self._monotonic())
                self._ledger.checkpoint()
                return outcome.result

            return execute(False) if identity is None else self._with_account(identity, execute)

        return await self._submit_worker(run, write=True)

    async def worker_effect_renew(self, proof, request):
        from .effects_models import EffectPreparationRenew

        def run(job):
            worker = self._effect_worker(proof)
            checked = EffectPreparationRenew.model_validate(request.model_dump(mode="json"))
            identity = self._ledger.effect_intent_identity(checked.intent_id)
            if identity is None:
                raise OwnerError("stale_preparation_holder")

            def renew(denied):
                if denied:
                    raise OwnerError("account_access_lost")
                runtime = self._effects_runtime
                key = self._ledger.effect_prepare_renew_check(
                    worker, checked, lease_view=runtime.preparations.snapshot(self._monotonic())
                )
                try:
                    remaining = runtime.preparations.renew(
                        key, checked.fence, self._monotonic(), contact_at=_wall()
                    )
                except LeaseRefused as exc:
                    raise OwnerError(exc.reason) from None
                return dict(
                    protocol_version="1.0",
                    intent_id=checked.intent_id,
                    generation=checked.generation,
                    preparation_no=checked.preparation_no,
                    fence=checked.fence,
                    lease_remaining_ms=remaining,
                )

            return self._with_account(identity, renew, write=False)

        return await self._submit_worker(run, write=True)

    async def worker_effect_result(self, proof, command_id):
        def run(job):
            worker = self._effect_worker(proof)
            identity = self._ledger.effect_prepare_result_identity(worker, command_id)
            if identity is None:
                return None

            def recover(denied):
                readonly = self.profile.read_only(self.mode)
                if denied and not readonly:
                    closed = self._ledger.effect_close_scoped_preparations(identity)
                    job.write_may_have_applied = True
                    self._effects_runtime.preparations.drop(closed)
                return self._ledger.effect_prepare_result(
                    worker,
                    command_id,
                    lease_view={}
                    if denied or readonly
                    else self._effects_runtime.preparations.snapshot(self._monotonic()),
                )

            return self._with_account(identity, recover, write=True)

        try:
            return await self._submit_worker(run, write=False)
        except (AccessError, OwnerError, LedgerError, ProfileError) as exc:
            raise OwnerError(exc.code, outcome="unknown") from None
