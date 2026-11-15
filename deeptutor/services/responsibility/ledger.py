"""Private, single owner-thread canonical tracking ledger.

Only the owner may import/open this connector in production. A CheckedActor is
not an auth mechanism: the required context assertion must establish current G,
source/workspace checks and lifetime native ownership before every entry point.
Returned values are detached; the lifetime connection never crosses threads.
"""

from __future__ import annotations

import base64
from contextlib import contextmanager
from dataclasses import asdict, dataclass, fields
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import re
import shutil
import sqlite3
import struct
import threading
import time
from typing import Callable
from uuid import uuid4

from pydantic import TypeAdapter

from .handoff import (
    ProposalRejected,
    assignment_after_control,
    canonical_json,
    close as close_status,
    payload_digest,
    scope_digest,
    validate_plan,
    worker_command_fingerprint,
)
from .handoff_models import (
    AttemptClosure,
    AttemptUsage,
    CheckedWorker,
    CheckpointSummary,
    HandoffAssignment,
    HandoffAttempt,
    HandoffParentCut,
    HandoffProposal,
    HelloResult,
    PlanningHandoffView,
    ReleasedScope,
    RenewRequest,
    SyntheticPlan,
    VerifiedCheckpoint,
    WorkerCommandEnvelope,
    WorkerCommandResult,
    WorkerLimits,
)
from .lifecycle import admission_fingerprint, command_fingerprint, decide_transition
from .models import (
    MAX_INTEGER,
    AcceptedScope,
    Admit,
    ChangeBatch,
    ChangeEnvelope,
    CheckedActor,
    CommandEnvelope,
    CommandResult,
    HistoryEntry,
    NativeUID,
    ResponsibilityDetail,
    ResponsibilitySummary,
    ScopeAuthority,
    Snapshot,
    UUID4String,
    WorkspaceID,
)

_CURSOR_UID = TypeAdapter(NativeUID)
_CURSOR_WORKSPACE = TypeAdapter(WorkspaceID)
_CURSOR_EPOCH = TypeAdapter(UUID4String)


@dataclass(frozen=True)
class SQLiteRuntime:
    version: tuple[int, int, int]
    implementation: str
    pointer_bits: int
    version_admissible: bool
    reason: str | None


def _version_is_admissible(version: tuple[int, int, int], implementation: str, bits: int) -> bool:
    # This controlled profile expressly excludes earlier/backported builds.
    return implementation == "CPython" and bits == 64 and version >= (3, 51, 3)


def inspect_sqlite_runtime() -> SQLiteRuntime:
    """Metadata only; never connects. Admission is not host/storage qualification."""
    version = tuple(sqlite3.sqlite_version_info)
    implementation = platform.python_implementation()
    bits = struct.calcsize("P") * 8
    admissible = _version_is_admissible(version, implementation, bits)
    return SQLiteRuntime(
        version,
        implementation,
        bits,
        admissible,
        None if admissible else "unsupported_sqlite_runtime",
    )


@dataclass(frozen=True)
class LedgerLimits:
    transaction_ms: int
    snapshot_parents: int
    snapshot_bytes: int
    history_page: int
    history_max: int
    change_batch: int
    change_bytes: int
    ledger_bytes: int
    wal_bytes: int
    min_free_bytes: int
    change_rows: int
    receipt_rows: int

    def __post_init__(self):
        for field in fields(self):
            value = getattr(self, field.name)
            if type(value) is not int or not 1 <= value <= MAX_INTEGER:
                raise ValueError("all ledger bounds must be finite positive integers")
        if self.history_page > self.history_max:
            raise ValueError("history page exceeds maximum")


@dataclass(frozen=True)
class HandoffLimits:
    """S2-D5 limits; constructed only from a validated handoff registration."""

    attempts_per_assignment: int
    checkpoints_per_attempt: int
    checkpoint_bytes: int
    proposal_bytes: int
    lease_ms: int
    registered_workers_max: int
    worker_commands_in_flight: int
    worker_transaction_ms: int
    discovery_rows: int
    discovery_interval_ms: int
    handoff_bytes: int
    sweep_interval_ms: int
    handoff_read_interval_ms: int

    def __post_init__(self):
        for field in fields(self):
            value = getattr(self, field.name)
            if type(value) is not int or not 1 <= value <= MAX_INTEGER:
                raise ValueError("all handoff bounds must be finite positive integers")


@dataclass(frozen=True)
class ExecutionOutcome:
    result: CommandResult
    duplicate: bool
    # Attempt keys (assignment_id, attempt_no) a version 2 control closed;
    # the owner drops their in-memory leases after commit.
    closed_attempts: frozenset = frozenset()


@dataclass(frozen=True)
class WorkerOutcome:
    result: WorkerCommandResult
    duplicate: bool
    closed: frozenset = frozenset()
    # ((assignment_id, attempt_no), fence, worker_id) to grant after commit.
    granted: tuple | None = None


class LedgerError(RuntimeError):
    """Safe transport classification; never contains SQL, paths or private data."""

    def __init__(self, code: str, *, outcome: str = "not_applied"):
        self.code = code
        self.outcome = outcome
        super().__init__(code)


class LedgerOpenCleanupError(LedgerError):
    """Opening failed and ownership of an unconfirmed native handle must transfer."""

    def __init__(self, ledger):
        super().__init__("owner_stop_unconfirmed", outcome="unknown")
        self.ledger = ledger


_KEY = "account_id, workspace_id, responsibility_id"
_PARENT = "responsibilities(account_id, workspace_id, responsibility_id)"
_RANGE = f"BETWEEN 1 AND {MAX_INTEGER}"
_NONNEGATIVE = f"BETWEEN 0 AND {MAX_INTEGER}"
_META_SQL = """CREATE TABLE store_meta (
    singleton INTEGER PRIMARY KEY CHECK(singleton=1), schema_version INTEGER NOT NULL,
    store_id TEXT NOT NULL, instance_id TEXT NOT NULL, store_epoch TEXT NOT NULL,
    owner_incarnation TEXT NOT NULL, initialized INTEGER NOT NULL CHECK(initialized IN (0,1)),
    created_at TEXT NOT NULL) STRICT"""


def _schema_statements(version=1):
    states = "'proposed','accepted','planning','running','waiting','paused','completed','partially_completed','failed','cancelled'"
    prefix = "account_id TEXT NOT NULL, workspace_id TEXT NOT NULL, responsibility_id TEXT NOT NULL"
    statements = [
        f"""CREATE TABLE responsibilities ({prefix}, request_id TEXT NOT NULL,
        request_fingerprint TEXT NOT NULL, state TEXT NOT NULL CHECK(state IN ({states})),
        scope_version INTEGER NOT NULL CHECK(scope_version {_RANGE}),
        record_version INTEGER NOT NULL CHECK(record_version {_RANGE}),
        control_version INTEGER NOT NULL CHECK(control_version {_RANGE}),
        blocker TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
        last_seq INTEGER NOT NULL CHECK(last_seq {_RANGE}), profile_fingerprint TEXT NOT NULL,
        PRIMARY KEY({_KEY}), UNIQUE(account_id,workspace_id,request_id),
        FOREIGN KEY({_KEY},scope_version) REFERENCES scope_versions({_KEY},scope_version) DEFERRABLE INITIALLY DEFERRED)""",
        f"""CREATE TABLE scope_versions ({prefix}, scope_version INTEGER NOT NULL CHECK(scope_version {_RANGE}),
        scope_json TEXT NOT NULL, author_id TEXT NOT NULL, command_id TEXT NOT NULL, accepted_at TEXT NOT NULL,
        PRIMARY KEY({_KEY},scope_version), FOREIGN KEY({_KEY}) REFERENCES {_PARENT})""",
        f"""CREATE TABLE command_dispositions (account_id TEXT NOT NULL, workspace_id TEXT NOT NULL,
        command_id TEXT NOT NULL, actor_id TEXT NOT NULL, operation TEXT NOT NULL CHECK(operation IN ('admit','pause','resume','cancel','revise')),
        fingerprint TEXT NOT NULL, expected_record_version INTEGER CHECK(expected_record_version {_RANGE}),
        expected_scope_version INTEGER CHECK(expected_scope_version {_RANGE}),
        expected_control_version INTEGER CHECK(expected_control_version {_RANGE}),
        disposition TEXT NOT NULL CHECK(disposition IN ('applied','rejected')), responsibility_id TEXT,
        result_json TEXT NOT NULL, committed_at TEXT NOT NULL,
        authority_invalidated INTEGER NOT NULL CHECK(authority_invalidated IN (0,1)),
        resume_authorized INTEGER NOT NULL CHECK(resume_authorized IN (0,1)),
        delivery_intent TEXT NOT NULL CHECK(delivery_intent IN ('unchanged','withdrawn')),
        PRIMARY KEY(account_id,workspace_id,command_id), FOREIGN KEY({_KEY}) REFERENCES {_PARENT})""",
        f"""CREATE TABLE transition_history ({prefix}, transition_seq INTEGER NOT NULL CHECK(transition_seq {_RANGE}),
        from_state TEXT NOT NULL CHECK(from_state IN ({states})), to_state TEXT NOT NULL CHECK(to_state IN ({states})),
        scope_version INTEGER NOT NULL CHECK(scope_version {_RANGE}), record_version INTEGER NOT NULL CHECK(record_version {_RANGE}),
        control_version INTEGER NOT NULL CHECK(control_version {_RANGE}), actor_id TEXT NOT NULL,
        command_id TEXT NOT NULL, reason TEXT NOT NULL, committed_at TEXT NOT NULL,
        PRIMARY KEY({_KEY},transition_seq), FOREIGN KEY({_KEY}) REFERENCES {_PARENT},
        FOREIGN KEY({_KEY},scope_version) REFERENCES scope_versions({_KEY},scope_version))""",
        f"""CREATE TABLE planning_intents ({prefix}, scope_version INTEGER NOT NULL CHECK(scope_version {_RANGE}),
        status TEXT NOT NULL CHECK(status IN ('blocked','withdrawn')), command_id TEXT NOT NULL,
        reason TEXT NOT NULL CHECK(reason='execution_unavailable'), PRIMARY KEY({_KEY},scope_version),
        FOREIGN KEY({_KEY},scope_version) REFERENCES scope_versions({_KEY},scope_version))""",
        f"""CREATE TABLE projection_intents ({prefix}, record_version INTEGER NOT NULL CHECK(record_version {_RANGE}),
        status TEXT NOT NULL CHECK(status IN ('pending','withdrawn')), command_id TEXT NOT NULL,
        view_kind TEXT NOT NULL CHECK(view_kind='canonical'), PRIMARY KEY({_KEY},record_version),
        FOREIGN KEY({_KEY}) REFERENCES {_PARENT})""",
        f"""CREATE TABLE scope_heads (account_id TEXT NOT NULL, workspace_id TEXT NOT NULL,
        head_seq INTEGER NOT NULL CHECK(head_seq {_NONNEGATIVE}), PRIMARY KEY(account_id,workspace_id))""",
        f"""CREATE TABLE changes ({prefix}, seq INTEGER NOT NULL CHECK(seq {_RANGE}),
        command_id TEXT NOT NULL, summary_json TEXT NOT NULL, committed_at TEXT NOT NULL,
        PRIMARY KEY(account_id,workspace_id,seq), FOREIGN KEY({_KEY}) REFERENCES {_PARENT})""",
    ]
    # SQLite's ordinary INTEGER affinity otherwise admits fractional REALs.
    # STRICT complements the explicit lower/upper CHECKs on every counter.
    statements = [statement + " STRICT" for statement in statements]
    for table in ("scope_versions", "command_dispositions", "transition_history", "changes"):
        for action in ("UPDATE", "DELETE"):
            statements.append(
                f"CREATE TRIGGER {table}_no_{action.lower()} BEFORE {action} ON {table} BEGIN SELECT RAISE(ABORT, 'immutable'); END"
            )
    statements.append(
        "CREATE TRIGGER parent_identity_immutable BEFORE UPDATE OF account_id,workspace_id,responsibility_id,request_id,request_fingerprint,created_at,profile_fingerprint ON responsibilities BEGIN SELECT RAISE(ABORT, 'immutable'); END"
    )
    return statements if version == 1 else statements + _handoff_statements()


_IMMUTABLE = "BEGIN SELECT RAISE(ABORT, 'immutable'); END"
_BASES = "'worker_released','lease_expired_fenced','owner_restart','owner_control','proposal_rejected','account_access_lost'"
_ASSIGNMENT_COLUMNS = (
    "account_id", "workspace_id", "responsibility_id", "scope_version", "assignment_id",
    "status", "blocked_reason", "fence", "attempt_count", "handoff_version",
)
_ATTEMPT_COLUMNS = (
    "account_id", "workspace_id", "responsibility_id", "scope_version", "assignment_id",
    "attempt_no", "worker_id", "instance_id", "owner_incarnation", "parent_record_version",
    "parent_control_version", "fence", "status", "close_basis", "command_count", "renew_count",
    "discovery_calls", "checkpoint_count", "checkpoint_bytes", "opened_at", "last_contact_at",
    "closed_at",
)
# Fixed budget charge per handoff record row (above its stored row and index
# size), so rows without payload still spend the handoff budget (review I1).
_HANDOFF_ROW_BYTES = 256
_HANDOFF_RECORDS = (
    "worker_instances", "planning_assignments", "planning_attempts", "planning_checkpoints",
    "worker_receipts",
)


def _no_change(table):
    return [
        f"CREATE TRIGGER {table}_no_{action.lower()} BEFORE {action} ON {table} {_IMMUTABLE}"
        for action in ("UPDATE", "DELETE")
    ]


def _registration_statements():
    # Part of a version 2 store's identity anchor, so an interrupted
    # initialisation can only be completed with the same registration.
    return [
        """CREATE TABLE handoff_registration (singleton INTEGER PRIMARY KEY CHECK(singleton=1),
        registration_digest TEXT NOT NULL CHECK(length(registration_digest)=64),
        worker_ids_json TEXT NOT NULL, limits_json TEXT NOT NULL,
        listener_port INTEGER NOT NULL CHECK(listener_port BETWEEN 1024 AND 65535),
        recorded_at TEXT NOT NULL) STRICT""",
        *_no_change("handoff_registration"),
    ]


def _handoff_statements():
    prefix = "account_id TEXT NOT NULL, workspace_id TEXT NOT NULL, responsibility_id TEXT NOT NULL"
    counters = ", ".join(
        f"{name} INTEGER NOT NULL CHECK({name} {_NONNEGATIVE})"
        for name in ("command_count", "renew_count", "discovery_calls", "checkpoint_count", "checkpoint_bytes")
    )
    return [
        *_registration_statements(),
        f"""CREATE TABLE handoff_usage (singleton INTEGER PRIMARY KEY CHECK(singleton=1),
        payload_bytes INTEGER NOT NULL CHECK(payload_bytes {_NONNEGATIVE}),
        row_count INTEGER NOT NULL CHECK(row_count {_NONNEGATIVE})) STRICT""",
        f"CREATE TRIGGER handoff_usage_monotonic BEFORE UPDATE ON handoff_usage WHEN NEW.payload_bytes<OLD.payload_bytes OR NEW.row_count<OLD.row_count OR NEW.singleton<>OLD.singleton {_IMMUTABLE}",
        f"CREATE TRIGGER handoff_usage_no_delete BEFORE DELETE ON handoff_usage {_IMMUTABLE}",
        """CREATE TABLE worker_instances (instance_id TEXT NOT NULL PRIMARY KEY,
        worker_id TEXT NOT NULL CHECK(length(worker_id) BETWEEN 3 AND 34),
        owner_incarnation TEXT NOT NULL, registered_at TEXT NOT NULL,
        retired INTEGER NOT NULL CHECK(retired IN (0,1))) STRICT""",
        f"CREATE TRIGGER worker_instances_identity_immutable BEFORE UPDATE OF instance_id,worker_id,owner_incarnation,registered_at ON worker_instances {_IMMUTABLE}",
        f"CREATE TRIGGER worker_instances_retire_only BEFORE UPDATE OF retired ON worker_instances WHEN NOT (OLD.retired=0 AND NEW.retired=1) {_IMMUTABLE}",
        f"CREATE TRIGGER worker_instances_no_delete BEFORE DELETE ON worker_instances {_IMMUTABLE}",
        f"""CREATE TABLE planning_assignments ({prefix}, scope_version INTEGER NOT NULL CHECK(scope_version {_RANGE}),
        assignment_id TEXT NOT NULL, kind TEXT NOT NULL CHECK(kind='synthetic_plan'),
        owner_mediated INTEGER NOT NULL CHECK(owner_mediated=1),
        status TEXT NOT NULL CHECK(status IN ('queued','active','awaiting_result_validation','blocked','cancelled')),
        blocked_reason TEXT CHECK(blocked_reason IN ('parent_not_eligible','attempt_limit_reached')),
        fence INTEGER NOT NULL CHECK(fence {_NONNEGATIVE}),
        attempt_count INTEGER NOT NULL CHECK(attempt_count {_NONNEGATIVE}),
        handoff_version INTEGER NOT NULL CHECK(handoff_version {_RANGE}),
        created_command_id TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
        CHECK((status='blocked') = (blocked_reason IS NOT NULL)),
        PRIMARY KEY({_KEY},scope_version,assignment_id), UNIQUE(assignment_id), UNIQUE({_KEY},scope_version),
        FOREIGN KEY({_KEY},scope_version) REFERENCES planning_intents({_KEY},scope_version)) STRICT""",
        f"CREATE TRIGGER planning_assignments_identity_immutable BEFORE UPDATE OF account_id,workspace_id,responsibility_id,scope_version,assignment_id,kind,owner_mediated,created_command_id,created_at ON planning_assignments {_IMMUTABLE}",
        f"CREATE TRIGGER planning_assignments_monotonic BEFORE UPDATE ON planning_assignments WHEN NEW.fence<OLD.fence OR NEW.attempt_count<OLD.attempt_count OR NEW.handoff_version<=OLD.handoff_version {_IMMUTABLE}",
        f"CREATE TRIGGER planning_assignments_cancelled_final BEFORE UPDATE ON planning_assignments WHEN OLD.status='cancelled' {_IMMUTABLE}",
        f"CREATE TRIGGER planning_assignments_no_delete BEFORE DELETE ON planning_assignments {_IMMUTABLE}",
        f"""CREATE TABLE planning_attempts ({prefix}, scope_version INTEGER NOT NULL CHECK(scope_version {_RANGE}),
        assignment_id TEXT NOT NULL, attempt_no INTEGER NOT NULL CHECK(attempt_no {_RANGE}),
        worker_id TEXT NOT NULL, instance_id TEXT NOT NULL, owner_incarnation TEXT NOT NULL,
        parent_record_version INTEGER NOT NULL CHECK(parent_record_version {_RANGE}),
        parent_control_version INTEGER NOT NULL CHECK(parent_control_version {_RANGE}),
        fence INTEGER NOT NULL CHECK(fence {_RANGE}),
        status TEXT NOT NULL CHECK(status IN ('open','succeeded','failed','interrupted','cancelled')),
        effect_certainty TEXT NOT NULL CHECK(effect_certainty='not_dispatched'),
        close_basis TEXT CHECK(close_basis IN ({_BASES})), {counters},
        opened_at TEXT NOT NULL, last_contact_at TEXT NOT NULL, closed_at TEXT,
        CHECK((status='open' AND close_basis IS NULL AND closed_at IS NULL)
        OR (status='succeeded' AND close_basis IS NULL AND closed_at IS NOT NULL)
        OR (status='failed' AND close_basis='proposal_rejected' AND closed_at IS NOT NULL)
        OR (status='cancelled' AND close_basis='owner_control' AND closed_at IS NOT NULL)
        OR (status='interrupted' AND close_basis IN ('worker_released','lease_expired_fenced','owner_restart','account_access_lost') AND closed_at IS NOT NULL)),
        PRIMARY KEY({_KEY},scope_version,assignment_id,attempt_no),
        FOREIGN KEY({_KEY},scope_version,assignment_id) REFERENCES planning_assignments({_KEY},scope_version,assignment_id),
        FOREIGN KEY(instance_id) REFERENCES worker_instances(instance_id)) STRICT""",
        "CREATE UNIQUE INDEX planning_attempts_one_open ON planning_attempts(assignment_id) WHERE status='open'",
        f"CREATE TRIGGER planning_attempts_pins_immutable BEFORE UPDATE OF account_id,workspace_id,responsibility_id,scope_version,assignment_id,attempt_no,worker_id,instance_id,owner_incarnation,parent_record_version,parent_control_version,fence,effect_certainty,opened_at ON planning_attempts {_IMMUTABLE}",
        f"CREATE TRIGGER planning_attempts_closed_final BEFORE UPDATE ON planning_attempts WHEN OLD.status<>'open' {_IMMUTABLE}",
        f"CREATE TRIGGER planning_attempts_counters_monotonic BEFORE UPDATE ON planning_attempts WHEN NEW.command_count<OLD.command_count OR NEW.renew_count<OLD.renew_count OR NEW.discovery_calls<OLD.discovery_calls OR NEW.checkpoint_count<OLD.checkpoint_count OR NEW.checkpoint_bytes<OLD.checkpoint_bytes {_IMMUTABLE}",
        f"CREATE TRIGGER planning_attempts_no_delete BEFORE DELETE ON planning_attempts {_IMMUTABLE}",
        f"""CREATE TABLE planning_checkpoints ({prefix}, scope_version INTEGER NOT NULL CHECK(scope_version {_RANGE}),
        assignment_id TEXT NOT NULL, attempt_no INTEGER NOT NULL CHECK(attempt_no {_RANGE}),
        seq INTEGER NOT NULL CHECK(seq {_RANGE}), kind TEXT NOT NULL CHECK(kind IN ('progress','plan_proposal')),
        payload_json TEXT NOT NULL, payload_bytes INTEGER NOT NULL CHECK(payload_bytes {_RANGE}),
        digest TEXT NOT NULL CHECK(length(digest)=64), command_id TEXT NOT NULL, committed_at TEXT NOT NULL,
        PRIMARY KEY({_KEY},scope_version,assignment_id,attempt_no,seq),
        FOREIGN KEY({_KEY},scope_version,assignment_id,attempt_no) REFERENCES planning_attempts({_KEY},scope_version,assignment_id,attempt_no)) STRICT""",
        "CREATE UNIQUE INDEX planning_checkpoints_one_proposal ON planning_checkpoints(assignment_id) WHERE kind='plan_proposal'",
        *_no_change("planning_checkpoints"),
        f"""CREATE TABLE worker_receipts (worker_id TEXT NOT NULL, command_id TEXT NOT NULL,
        instance_id TEXT NOT NULL, owner_incarnation TEXT NOT NULL,
        operation TEXT NOT NULL CHECK(operation IN ('claim','checkpoint','propose_plan','release')),
        fingerprint TEXT NOT NULL CHECK(length(fingerprint)=64),
        disposition TEXT NOT NULL CHECK(disposition IN ('applied','rejected')), reason TEXT NOT NULL,
        account_id TEXT, workspace_id TEXT, responsibility_id TEXT,
        scope_version INTEGER CHECK(scope_version {_RANGE}), assignment_id TEXT,
        attempt_no INTEGER CHECK(attempt_no {_RANGE}), result_json TEXT NOT NULL, committed_at TEXT NOT NULL,
        PRIMARY KEY(worker_id,command_id), FOREIGN KEY(instance_id) REFERENCES worker_instances(instance_id),
        FOREIGN KEY({_KEY},scope_version,assignment_id) REFERENCES planning_assignments({_KEY},scope_version,assignment_id)) STRICT""",
        *_no_change("worker_receipts"),
    ]


class SQLiteLedger:
    """Construct exclusively through open() on the dedicated owner thread."""

    @classmethod
    def open(
        cls,
        path: Path,
        *,
        store_id: str,
        authority: ScopeAuthority,
        owner_incarnation: str,
        limits: LedgerLimits,
        assert_owner_context: Callable[[], None],
        initialize: bool,
        read_only: bool = False,
        handoff=None,
    ) -> SQLiteLedger:
        """`handoff` (a validated HandoffRegistration) selects schema version 2.

        The version is fixed in store_meta at creation; each version refuses
        to open as the other. No secret is passed to or stored by the ledger.
        """
        assert_owner_context()
        if not inspect_sqlite_runtime().version_admissible:
            raise LedgerError("unsupported_sqlite_runtime")
        if not isinstance(authority, ScopeAuthority) or not isinstance(limits, LedgerLimits):
            raise ValueError("qualified binding and finite limits required")
        if handoff is not None:
            if not isinstance(getattr(handoff, "limits", None), HandoffLimits) or not (
                isinstance(handoff.digest, str) and re.fullmatch(r"[0-9a-f]{64}", handoff.digest)
            ):
                raise ValueError("validated handoff registration required")
            if (handoff.store_id, handoff.instance_id) != (store_id, authority.instance_id):
                raise LedgerError("handoff_registration_mismatch")
        # Reuse strict UUID validation without accepting body-side authority.
        ScopeAuthority(
            instance_id=store_id,
            evaluation_profile_id="evaluation-v1",
            evaluation_profile_fingerprint=authority.evaluation_profile_fingerprint,
            evaluation_expires_at=authority.evaluation_expires_at,
        )
        ScopeAuthority(
            instance_id=owner_incarnation,
            evaluation_profile_id="evaluation-v1",
            evaluation_profile_fingerprint=authority.evaluation_profile_fingerprint,
            evaluation_expires_at=authority.evaluation_expires_at,
        )
        path = Path(path)
        if read_only and initialize:
            raise LedgerError("read_only")
        if (
            not path.parent.is_dir()
            or path.is_symlink()
            or any(p.is_symlink() for p in path.parents)
            or str(path).startswith(("\\\\", "//"))
        ):
            raise LedgerError("unsupported_storage_path")
        existing = path.exists()
        if not existing and not initialize:
            raise LedgerError("store_missing")
        self = object.__new__(cls)
        self._thread = threading.get_ident()
        self._assert_owner_context = assert_owner_context
        self.path, self.authority = path, authority
        self.store_id, self.owner_incarnation = store_id, owner_incarnation
        self.limits, self.read_only = limits, read_only
        self.handoff = handoff
        self.schema_version = 1 if handoff is None else 2
        self._closed = False
        self._connection = None
        try:
            uri = path.absolute().as_uri() + ("?mode=rw" if existing else "?mode=rwc")
            self._connection = sqlite3.connect(
                uri, uri=True, isolation_level=None, check_same_thread=True, timeout=0
            )
            self._run("PRAGMA busy_timeout=0")
            self._run("PRAGMA foreign_keys=ON")
            if existing:
                self._read_meta(allow_uninitialized=initialize)
            self._run("PRAGMA journal_mode=WAL")
            self._run("PRAGMA synchronous=FULL")
            self._run("PRAGMA wal_autocheckpoint=0")
            self._settings()
            if not existing:
                # This tiny identity anchor survives an interrupted atomic schema
                # build. An empty/foreign existing file is never a fresh store.
                self.store_epoch = str(uuid4())
                with self._transaction(write=True):
                    self._run(_META_SQL)
                    self._run(
                        "INSERT INTO store_meta VALUES (1,?,?,?,?,?,0,?)",
                        (
                            self.schema_version,
                            store_id,
                            authority.instance_id,
                            self.store_epoch,
                            owner_incarnation,
                            self._now(),
                        ),
                    )
                    if handoff is not None:
                        for statement in _registration_statements():
                            self._run(statement)
                        self._run(
                            "INSERT INTO handoff_registration VALUES (1,?,?,?,?,?)",
                            (*self._registration_binding(), self._now()),
                        )
            meta = self._read_meta(allow_uninitialized=initialize)
            if not meta[6]:
                if not initialize or read_only:
                    raise LedgerError("store_initialization_incomplete")
                with self._transaction(write=True):
                    self._verify_schema(anchor_only=True)
                    anchored = []
                    if handoff is not None:
                        self._verify_registration()
                        anchored = _registration_statements()
                    for statement in _schema_statements(self.schema_version):
                        if statement not in anchored:
                            self._run(statement)
                    self._run(f"PRAGMA user_version={self.schema_version}")
                    if handoff is not None:
                        self._run("INSERT INTO handoff_usage VALUES (1,0,0)")
                    self._run("UPDATE store_meta SET initialized=1 WHERE singleton=1")
                    self._verify_schema()
            self._verify_schema()
            with self._transaction(write=False):
                if self._run("PRAGMA quick_check") != [("ok",)] or self._run(
                    "PRAGMA foreign_key_check"
                ):
                    raise LedgerError("storage_integrity_unavailable")
                for account, workspace in self._run(
                    "SELECT account_id,workspace_id FROM scope_heads"
                ):
                    self._head_for(account, workspace)
                for account, workspace, parent in self._run(f"SELECT {_KEY} FROM responsibilities"):
                    self._current(account, workspace, parent)
                if handoff is not None:
                    self._verify_registration()
                    self._verify_handoff()
            with self._transaction(write=True):
                self._run(
                    "UPDATE store_meta SET owner_incarnation=? WHERE singleton=1",
                    (owner_incarnation,),
                )
            return self
        except BaseException as error:
            try:
                self._close_connection()
            except BaseException:
                raise LedgerOpenCleanupError(self) from None
            if isinstance(error, (KeyboardInterrupt, SystemExit, LedgerError)):
                raise
            raise LedgerError("incompatible_or_unavailable_store") from None

    def _run(self, query: str, parameters=()):
        cursor = self._connection.execute(query, parameters)
        try:
            return cursor.fetchall()
        finally:
            cursor.close()

    def _commit(self):
        self._run("COMMIT")

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

    def _check(self, actor: CheckedActor | None = None):
        if threading.get_ident() != self._thread:
            raise LedgerError("owner_thread_context_required")
        self._assert_owner_context()
        if self._closed:
            raise LedgerError("owner_closed", outcome="unknown")
        if actor is not None and (
            not isinstance(actor, CheckedActor)
            or (actor.instance_id, actor.evaluation_profile_fingerprint, actor.owner_incarnation)
            != (
                self.authority.instance_id,
                self.authority.evaluation_profile_fingerprint,
                self.owner_incarnation,
            )
        ):
            raise LedgerError("checked_owner_context_mismatch")

    @contextmanager
    def _transaction(self, *, write: bool, budget_ms: int | None = None):
        if self._connection.in_transaction:
            raise LedgerError("nested_transaction_unavailable", outcome="unknown")
        deadline = time.monotonic() + (budget_ms or self.limits.transaction_ms) / 1000
        self._connection.set_progress_handler(lambda: int(time.monotonic() >= deadline), 100)
        commit_attempted = False
        try:
            self._run("BEGIN IMMEDIATE" if write else "BEGIN")
            yield
            if time.monotonic() >= deadline:
                raise LedgerError("transaction_deadline")
            commit_attempted = write
            self._commit()
        except BaseException as error:
            self._connection.set_progress_handler(None, 0)
            if self._connection.in_transaction:
                try:
                    self._run("ROLLBACK")
                except BaseException:
                    try:
                        self._close_connection()
                    finally:
                        raise LedgerError("storage_outcome_unknown", outcome="unknown") from None
            if isinstance(error, (KeyboardInterrupt, SystemExit)):
                raise
            if isinstance(error, LedgerError) and not commit_attempted:
                raise
            raise LedgerError(
                "storage_outcome_unknown" if commit_attempted else "storage_unavailable",
                outcome="unknown" if commit_attempted else "not_applied",
            ) from None
        finally:
            if not self._closed:
                self._connection.set_progress_handler(None, 0)

    def _settings(self):
        wanted = {
            "journal_mode": "wal",
            "synchronous": 2,
            "foreign_keys": 1,
            "wal_autocheckpoint": 0,
            "busy_timeout": 0,
        }
        if any(self._run("PRAGMA " + key)[0][0] != value for key, value in wanted.items()):
            raise LedgerError("unsupported_storage_settings")

    def _read_meta(self, *, allow_uninitialized):
        try:
            rows = self._run(
                "SELECT singleton,schema_version,store_id,instance_id,store_epoch,owner_incarnation,initialized,created_at FROM store_meta"
            )
            version = self._run("PRAGMA user_version")[0][0]
            if len(rows) != 1:
                raise ValueError()
            row = rows[0]
            if (
                row[:4] != (1, self.schema_version, self.store_id, self.authority.instance_id)
                or row[6] not in (0, 1)
                or version != (self.schema_version if row[6] else 0)
                or (not row[6] and not allow_uninitialized)
            ):
                raise ValueError()
            # Strict identity syntax, including stable epoch and old incarnation.
            for identifier in (row[4], row[5]):
                ScopeAuthority(
                    instance_id=identifier,
                    evaluation_profile_id="evaluation-v1",
                    evaluation_profile_fingerprint=self.authority.evaluation_profile_fingerprint,
                    evaluation_expires_at=self.authority.evaluation_expires_at,
                )
            self.store_epoch = row[4]
            return row
        except Exception:
            raise LedgerError("incompatible_store_identity_or_schema") from None

    def _verify_schema(self, *, anchor_only=False):
        anchor = [_META_SQL, *(_registration_statements() if self.schema_version == 2 else [])]
        expected = anchor if anchor_only else [_META_SQL, *_schema_statements(self.schema_version)]
        expected_objects = []
        for statement in expected:
            match = re.match(r"CREATE (TABLE|TRIGGER|UNIQUE INDEX) (\w+)", statement)
            expected_objects.append(
                (match[1].split()[-1].lower(), match[2], " ".join(statement.split()))
            )
        # Only implicit autoindexes lack SQL. Every explicit object participates,
        # including legal sqliteX* names and names shared by different types.
        # A list comparison retains multiplicity instead of collapsing names.
        objects = [
            (kind, name, " ".join(statement.split()))
            for kind, name, statement in self._run(
                "SELECT type,name,sql FROM sqlite_master WHERE sql IS NOT NULL"
            )
        ]
        if sorted(objects) != sorted(expected_objects):
            raise LedgerError("incompatible_schema")

    def _capacity(self, actor, *, change=False):
        self._storage_capacity()
        scope = (actor.principal_id, actor.workspace_id)
        receipts = self._run(
            "SELECT count(*) FROM command_dispositions WHERE account_id=? AND workspace_id=?", scope
        )[0][0]
        if receipts >= self.limits.receipt_rows:
            raise LedgerError("capacity_exhausted")
        if change:
            head = self._head_for(*scope)
            if head >= min(self.limits.change_rows, MAX_INTEGER):
                raise LedgerError("capacity_exhausted")

    def _storage_capacity(self):
        if (
            self.path.stat().st_size >= self.limits.ledger_bytes
            or (
                Path(str(self.path) + "-wal").exists()
                and Path(str(self.path) + "-wal").stat().st_size >= self.limits.wal_bytes
            )
            or shutil.disk_usage(self.path.parent).free < self.limits.min_free_bytes
        ):
            raise LedgerError("capacity_exhausted")

    def _head_for(self, account, workspace):
        scope = (account, workspace)
        rows = self._run(
            "SELECT head_seq FROM scope_heads WHERE account_id=? AND workspace_id=?", scope
        )
        head = rows[0][0] if rows else 0
        count, low, high = self._run(
            "SELECT count(*),min(seq),max(seq) FROM changes WHERE account_id=? AND workspace_id=?",
            scope,
        )[0]
        if (
            type(head) is not int
            or not 0 <= head <= MAX_INTEGER
            or count != head
            or (head and (low != 1 or high != head))
        ):
            raise LedgerError("storage_integrity_unavailable")
        return head

    def _cursor(self, actor, seq, *, epoch=None):
        payload = dict(
            v=1,
            store_epoch=epoch or self.store_epoch,
            account_id=actor.principal_id,
            workspace_id=actor.workspace_id,
            seq=seq,
        )
        encoded = (
            base64.urlsafe_b64encode(
                json.dumps(
                    payload,
                    ensure_ascii=False,
                    sort_keys=True,
                    separators=(",", ":"),
                    allow_nan=False,
                ).encode()
            )
            .decode()
            .rstrip("=")
        )
        if len(encoded) > 1024:
            raise LedgerError("cursor_capacity_exhausted")
        return encoded

    def _decode_cursor(self, actor, cursor, head):
        try:
            if (
                not isinstance(cursor, str)
                or len(cursor.encode("utf-8")) > 1024
                or not re.fullmatch(r"[A-Za-z0-9_-]+", cursor)
            ):
                raise ValueError()
            raw = base64.b64decode(
                cursor + "=" * ((-len(cursor)) % 4), altchars=b"-_", validate=True
            )

            def pairs(items):
                result = {}
                for key, value in items:
                    if key in result:
                        raise ValueError()
                    result[key] = value
                return result

            value = json.loads(
                raw.decode("utf-8"),
                object_pairs_hook=pairs,
                parse_constant=lambda _: (_ for _ in ()).throw(ValueError()),
            )
            if (
                not isinstance(value, dict)
                or set(value) != {"v", "store_epoch", "account_id", "workspace_id", "seq"}
                or type(value["v"]) is not int
                or value["v"] != 1
                or type(value["seq"]) is not int
            ):
                raise ValueError()
            _CURSOR_UID.validate_python(value["account_id"])
            _CURSOR_WORKSPACE.validate_python(value["workspace_id"])
            _CURSOR_EPOCH.validate_python(value["store_epoch"])
            canonical = json.dumps(
                value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
            ).encode("utf-8")
            if (
                not 0 <= value["seq"] <= MAX_INTEGER
                or raw != canonical
                or base64.urlsafe_b64encode(raw).decode().rstrip("=") != cursor
            ):
                raise ValueError()
            if (value["account_id"], value["workspace_id"]) != (
                actor.principal_id,
                actor.workspace_id,
            ):
                raise LedgerError("scope_denied")
            if value["seq"] > head or value["store_epoch"] != self.store_epoch:
                raise ValueError()
            return value["seq"]
        except LedgerError:
            raise
        except Exception:
            raise LedgerError("snapshot_required") from None

    @staticmethod
    def _allowed(state):
        if state in {"accepted", "waiting"}:
            return ("pause", "cancel", "revise")
        if state == "paused":
            return ("resume", "cancel", "revise")
        if state == "cancelled":
            return ("revise",)
        return ()

    def _current(self, account, workspace, parent):
        rows = self._run(
            "SELECT responsibility_id,state,blocker,record_version,scope_version,control_version,created_at,updated_at,last_seq,profile_fingerprint FROM responsibilities WHERE account_id=? AND workspace_id=? AND responsibility_id=?",
            (account, workspace, parent),
        )
        if not rows:
            return None, None
        row = rows[0]
        scopes = self._run(
            "SELECT scope_json,author_id,command_id FROM scope_versions WHERE account_id=? AND workspace_id=? AND responsibility_id=? AND scope_version=?",
            (account, workspace, parent, row[4]),
        )
        try:
            accepted = AcceptedScope.model_validate_json(scopes[0][0])
            binding_matches = all(
                getattr(accepted, key) == getattr(self.authority, key)
                for key in ScopeAuthority.model_fields
            )
            if (
                row[1] not in {"accepted", "waiting", "paused", "cancelled"}
                or row[2] not in {None, "execution_unavailable"}
                or accepted.scope_version != row[4]
                or scopes[0][1] != account
                or not binding_matches
                or accepted.evaluation_profile_fingerprint != row[9]
                or row[9] != self.authority.evaluation_profile_fingerprint
            ):
                raise ValueError()
            intents = self._run(
                "SELECT scope_version,status,reason,command_id FROM planning_intents WHERE account_id=? AND workspace_id=? AND responsibility_id=?",
                (account, workspace, parent),
            )
            current_intents = [intent for intent in intents if intent[0] == row[4]]
            if (
                len(current_intents) != 1
                or current_intents[0][3] != scopes[0][2]
                or any(
                    status not in {"blocked", "withdrawn"} or reason != "execution_unavailable"
                    for _, status, reason, _ in intents
                )
            ):
                raise ValueError()
            projections = self._run(
                "SELECT status,view_kind FROM projection_intents WHERE account_id=? AND workspace_id=? AND responsibility_id=?",
                (account, workspace, parent),
            )
            if not projections or any(
                status not in {"pending", "withdrawn"} or kind != "canonical"
                for status, kind in projections
            ):
                raise ValueError()
            summary = ResponsibilitySummary(
                responsibility_id=row[0],
                title=accepted.title,
                state=row[1],
                blocker=row[2],
                record_version=row[3],
                scope_version=row[4],
                control_version=row[5],
                created_at=row[6],
                updated_at=row[7],
                last_seq=row[8],
                allowed_commands=self._allowed(row[1]),
            )
            return summary, accepted
        except Exception:
            raise LedgerError("incompatible_stored_context") from None

    def _receipt(self, actor, command_id):
        try:
            rows = self._run(
                "SELECT fingerprint,result_json FROM command_dispositions WHERE account_id=? AND workspace_id=? AND command_id=?",
                (actor.principal_id, actor.workspace_id, command_id),
            )
            if not rows:
                return None
            result = CommandResult.model_validate_json(rows[0][1])
            if result.command_id != command_id:
                raise ValueError()
            return rows[0][0], result
        except sqlite3.Error:
            raise LedgerError("storage_unavailable", outcome="unknown") from None
        except Exception:
            raise LedgerError("storage_integrity_unavailable", outcome="unknown") from None

    def execute(self, actor: CheckedActor, command: CommandEnvelope) -> ExecutionOutcome:
        self._check(actor)
        if self.read_only:
            raise LedgerError("read_only")
        command = CommandEnvelope.model_validate(command.model_dump(mode="json"))
        self._settings()
        with self._transaction(write=True):
            fingerprint = command_fingerprint(command)
            original = self._receipt(actor, command.command_id)
            if original:
                if original[0] != fingerprint:
                    raise LedgerError("command_conflict")
                return ExecutionOutcome(original[1], True)
            if datetime.now(timezone.utc) >= datetime.fromisoformat(
                self.authority.evaluation_expires_at.replace("Z", "+00:00")
            ):
                raise LedgerError("evaluation_expired")
            self._capacity(actor)
            operation = command.command
            account, workspace = actor.principal_id, actor.workspace_id
            stamp = self._now()
            if isinstance(operation, Admit):
                prior = self._run(
                    "SELECT responsibility_id,request_fingerprint FROM responsibilities WHERE account_id=? AND workspace_id=? AND request_id=?",
                    (account, workspace, operation.request_id),
                )
                if prior:
                    if prior[0][1] != admission_fingerprint(operation.scope):
                        raise LedgerError("request_conflict")
                    # The admission's original historical receipt, not today's
                    # possibly revised/paused parent, supplies the alias facts.
                    self._current(account, workspace, prior[0][0])
                    rows = self._run(
                        "SELECT result_json FROM command_dispositions WHERE account_id=? AND workspace_id=? AND responsibility_id=? AND operation='admit' ORDER BY committed_at,command_id LIMIT 1",
                        (account, workspace, prior[0][0]),
                    )
                    result = CommandResult.model_validate_json(rows[0][0]).model_copy(
                        update={"command_id": command.command_id}
                    )
                    self._store_receipt(actor, command, fingerprint, result, stamp)
                    return ExecutionOutcome(result, False)
                parent = str(uuid4())
                current, accepted = None, None
            else:
                parent = operation.responsibility_id
                current, accepted = self._current(account, workspace, parent)
                if current is None:
                    raise LedgerError("not_found")
            plan = decide_transition(current, accepted, command, authority=self.authority)
            head = self._head_for(account, workspace)
            transition_ids = ()
            closed_attempts = frozenset()
            if plan.outcome == "applied":
                self._capacity(actor, change=True)
                head += 1
                if current is None:
                    parents = self._run(
                        "SELECT count(*) FROM responsibilities WHERE account_id=? AND workspace_id=?",
                        (account, workspace),
                    )[0][0]
                    if parents >= self.limits.snapshot_parents:
                        raise LedgerError("capacity_exhausted")
                    self._run(
                        "INSERT INTO responsibilities VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (
                            account,
                            workspace,
                            parent,
                            operation.request_id,
                            admission_fingerprint(operation.scope),
                            plan.state.value,
                            plan.scope_version,
                            plan.record_version,
                            plan.control_version,
                            plan.blocker,
                            stamp,
                            stamp,
                            head,
                            self.authority.evaluation_profile_fingerprint,
                        ),
                    )
                else:
                    self._run(
                        "UPDATE responsibilities SET state=?,scope_version=?,record_version=?,control_version=?,blocker=?,updated_at=?,last_seq=? WHERE account_id=? AND workspace_id=? AND responsibility_id=?",
                        (
                            plan.state.value,
                            plan.scope_version,
                            plan.record_version,
                            plan.control_version,
                            plan.blocker,
                            stamp,
                            head,
                            account,
                            workspace,
                            parent,
                        ),
                    )
                if plan.new_scope:
                    self._run(
                        "INSERT INTO scope_versions VALUES (?,?,?,?,?,?,?,?)",
                        (
                            account,
                            workspace,
                            parent,
                            plan.scope_version,
                            plan.new_scope.model_dump_json(),
                            account,
                            command.command_id,
                            stamp,
                        ),
                    )
                previous = self._run(
                    "SELECT coalesce(max(transition_seq),0) FROM transition_history WHERE account_id=? AND workspace_id=? AND responsibility_id=?",
                    (account, workspace, parent),
                )[0][0]
                if previous > MAX_INTEGER - len(plan.edges):
                    raise LedgerError("capacity_exhausted")
                transition_ids = tuple(range(previous + 1, previous + len(plan.edges) + 1))
                for seq, edge in zip(transition_ids, plan.edges):
                    self._run(
                        "INSERT INTO transition_history VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (
                            account,
                            workspace,
                            parent,
                            seq,
                            edge.from_state.value,
                            edge.to_state.value,
                            edge.scope_version,
                            edge.record_version,
                            edge.control_version,
                            account,
                            command.command_id,
                            edge.reason,
                            stamp,
                        ),
                    )
                if plan.invalidate_authority:
                    self._run(
                        "UPDATE planning_intents SET status='withdrawn' WHERE account_id=? AND workspace_id=? AND responsibility_id=?",
                        (account, workspace, parent),
                    )
                if plan.planning_intent == "blocked":
                    if plan.new_scope:
                        self._run(
                            "INSERT INTO planning_intents VALUES (?,?,?,?,'blocked',?,'execution_unavailable')",
                            (account, workspace, parent, plan.scope_version, command.command_id),
                        )
                    else:
                        self._run(
                            "UPDATE planning_intents SET status='blocked' WHERE account_id=? AND workspace_id=? AND responsibility_id=? AND scope_version=? AND command_id=(SELECT command_id FROM scope_versions WHERE account_id=? AND workspace_id=? AND responsibility_id=? AND scope_version=?)",
                            (
                                account,
                                workspace,
                                parent,
                                plan.scope_version,
                                account,
                                workspace,
                                parent,
                                plan.scope_version,
                            ),
                        )
                        if self._run("SELECT changes()")[0][0] != 1:
                            raise LedgerError("incompatible_stored_context")
                elif plan.new_scope and plan.planning_intent == "withdrawn":
                    self._run(
                        "INSERT INTO planning_intents VALUES (?,?,?,?,'withdrawn',?,'execution_unavailable')",
                        (account, workspace, parent, plan.scope_version, command.command_id),
                    )
                if plan.projection_intent == "withdrawn":
                    self._run(
                        "UPDATE projection_intents SET status='withdrawn' WHERE account_id=? AND workspace_id=? AND responsibility_id=?",
                        (account, workspace, parent),
                    )
                elif plan.projection_intent == "pending":
                    self._run(
                        "INSERT INTO projection_intents VALUES (?,?,?,?,'pending',?,'canonical')",
                        (account, workspace, parent, plan.record_version, command.command_id),
                    )
                if self.handoff is not None:
                    # Same transaction as the control (plan §3.4); never the parent row.
                    closed_attempts = self._handoff_control(
                        (account, workspace, parent), current, plan, operation.operation,
                        command.command_id, stamp,
                    )
                final_scope = plan.new_scope or accepted
                current = ResponsibilitySummary(
                    responsibility_id=parent,
                    title=final_scope.title,
                    state=plan.state,
                    blocker=plan.blocker,
                    record_version=plan.record_version,
                    scope_version=plan.scope_version,
                    control_version=plan.control_version,
                    created_at=current.created_at if current else stamp,
                    updated_at=stamp,
                    last_seq=head,
                    allowed_commands=self._allowed(plan.state),
                )
                self._run(
                    "INSERT INTO scope_heads VALUES (?,?,?) ON CONFLICT(account_id,workspace_id) DO UPDATE SET head_seq=excluded.head_seq",
                    (account, workspace, head),
                )
                self._run(
                    "INSERT INTO changes VALUES (?,?,?,?,?,?,?)",
                    (
                        account,
                        workspace,
                        parent,
                        head,
                        command.command_id,
                        current.model_dump_json(),
                        stamp,
                    ),
                )
            result = CommandResult(
                command_id=command.command_id,
                operation=operation.operation,
                outcome=plan.outcome,
                reason=plan.reason,
                record=current,
                scope_version=current.scope_version if current else None,
                transition_ids=transition_ids,
                cursor=self._cursor(actor, head),
                last_seq=head,
            )
            self._store_receipt(actor, command, fingerprint, result, stamp, plan=plan)
            # Keep every complete snapshot representable before accepting work.
            self._snapshot(actor)
            return ExecutionOutcome(result, False, closed_attempts)

    def _store_receipt(self, actor, command, fingerprint, result, stamp, plan=None):
        operation = command.command
        self._run(
            "INSERT INTO command_dispositions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                actor.principal_id,
                actor.workspace_id,
                command.command_id,
                actor.principal_id,
                operation.operation,
                fingerprint,
                getattr(operation, "expected_record_version", None),
                getattr(operation, "expected_scope_version", None),
                getattr(operation, "expected_control_version", None),
                result.outcome,
                result.record.responsibility_id if result.record else None,
                result.model_dump_json(),
                stamp,
                int(plan.invalidate_authority) if plan else 0,
                int(plan.resume_authorized) if plan else 0,
                plan.delivery_intent if plan else "unchanged",
            ),
        )

    def command_result(self, actor: CheckedActor, command_id: str) -> CommandResult | None:
        self._check(actor)
        try:
            with self._transaction(write=False):
                receipt = self._receipt(actor, command_id)
                return receipt[1] if receipt else None
        except LedgerError as error:
            # Failure to finish recovery says nothing about whether the named
            # command previously committed, including read BEGIN/COMMIT faults.
            raise LedgerError(error.code, outcome="unknown") from None

    def _snapshot(self, actor):
        head = self._head_for(actor.principal_id, actor.workspace_id)
        rows = self._run(
            "SELECT responsibility_id FROM responsibilities WHERE account_id=? AND workspace_id=? ORDER BY last_seq DESC,responsibility_id LIMIT ?",
            (actor.principal_id, actor.workspace_id, self.limits.snapshot_parents + 1),
        )
        if len(rows) > self.limits.snapshot_parents:
            raise LedgerError("snapshot_capacity_exhausted")
        records = tuple(
            self._current(actor.principal_id, actor.workspace_id, row[0])[0] for row in rows
        )
        snapshot = Snapshot(
            instance_id=self.authority.instance_id,
            store_epoch=self.store_epoch,
            cursor=self._cursor(actor, head),
            last_seq=head,
            records=records,
        )
        if len(snapshot.model_dump_json().encode()) > self.limits.snapshot_bytes:
            raise LedgerError("snapshot_capacity_exhausted")
        return snapshot

    def snapshot(self, actor: CheckedActor) -> Snapshot:
        self._check(actor)
        with self._transaction(write=False):
            return self._snapshot(actor)

    def detail(
        self,
        actor: CheckedActor,
        responsibility_id: str,
        before: int | None = None,
        limit: int | None = None,
    ) -> ResponsibilityDetail | None:
        self._check(actor)
        limit = self.limits.history_page if limit is None else limit
        if (
            type(limit) is not int
            or not 1 <= limit <= self.limits.history_max
            or (before is not None and (type(before) is not int or not 1 <= before <= MAX_INTEGER))
        ):
            raise LedgerError("invalid_history_bounds")
        with self._transaction(write=False):
            record, scope = self._current(actor.principal_id, actor.workspace_id, responsibility_id)
            if record is None:
                return None
            rows = self._run(
                "SELECT transition_seq,from_state,to_state,scope_version,record_version,control_version,actor_id,command_id,reason,committed_at FROM transition_history WHERE account_id=? AND workspace_id=? AND responsibility_id=? AND (? IS NULL OR transition_seq<?) ORDER BY transition_seq DESC LIMIT ?",
                (
                    actor.principal_id,
                    actor.workspace_id,
                    responsibility_id,
                    before,
                    before,
                    limit + 1,
                ),
            )
            names = tuple(HistoryEntry.model_fields)
            history = tuple(HistoryEntry(**dict(zip(names, row))) for row in rows[:limit])
            return ResponsibilityDetail(
                record=record,
                scope=scope,
                history=history,
                history_next_before=history[-1].transition_seq if len(rows) > limit else None,
            )

    def changes_after(
        self, actor: CheckedActor, cursor: str, limit: int | None = None
    ) -> ChangeBatch:
        self._check(actor)
        limit = self.limits.change_batch if limit is None else limit
        if type(limit) is not int or not 1 <= limit <= self.limits.change_batch:
            raise LedgerError("invalid_change_bounds")
        with self._transaction(write=False):
            head = self._head_for(actor.principal_id, actor.workspace_id)
            seq = self._decode_cursor(actor, cursor, head)
            rows = self._run(
                "SELECT seq,command_id,summary_json FROM changes WHERE account_id=? AND workspace_id=? AND seq>? ORDER BY seq LIMIT ?",
                (actor.principal_id, actor.workspace_id, seq, limit),
            )
            events = []
            for number, command, summary in rows:
                if number != seq + len(events) + 1:
                    raise LedgerError("storage_integrity_unavailable")
                record = ResponsibilitySummary.model_validate_json(summary)
                if record.last_seq != number:
                    raise LedgerError("storage_integrity_unavailable")
                event = ChangeEnvelope(
                    cursor=self._cursor(actor, number),
                    seq=number,
                    command_id=command,
                    record=record,
                )
                candidate = ChangeBatch(
                    events=tuple([*events, event]),
                    head_seq=head,
                    has_more=number < head,
                    next_cursor=event.cursor,
                )
                if len(candidate.model_dump_json().encode()) > self.limits.change_bytes:
                    if not events:
                        raise LedgerError("change_capacity_exhausted")
                    break
                events.append(event)
            last = events[-1].seq if events else seq
            return ChangeBatch(
                events=tuple(events),
                head_seq=head,
                has_more=last < head,
                next_cursor=self._cursor(actor, last),
            )

    # Planner handoff (schema version 2). Owner thread only. Handoff writes
    # never touch the parent row, its versions, scope heads or the feed.

    def _registration_binding(self):
        return (
            self.handoff.digest,
            canonical_json(list(self.handoff.worker_ids)).decode(),
            canonical_json(asdict(self.handoff.limits)).decode(),
            self.handoff.listener_port,
        )

    def _verify_registration(self):
        rows = self._run(
            "SELECT registration_digest,worker_ids_json,limits_json,listener_port FROM handoff_registration"
        )
        if len(rows) != 1:
            raise LedgerError("incompatible_stored_context")
        if rows[0] != self._registration_binding():
            raise LedgerError("handoff_registration_mismatch")

    def _verify_handoff(self):
        attempts = "FROM planning_attempts t WHERE t.assignment_id=a.assignment_id"
        checkpoints = "FROM planning_checkpoints c WHERE c.assignment_id=t.assignment_id AND c.attempt_no=t.attempt_no"
        proposal = "EXISTS (SELECT 1 FROM planning_checkpoints c WHERE c.assignment_id=a.assignment_id AND c.kind='plan_proposal')"
        recorded = " + ".join(f"(SELECT count(*) FROM {table})" for table in _HANDOFF_RECORDS)
        checks = (
            "SELECT count(*) FROM scope_versions s LEFT JOIN planning_assignments a ON a.account_id=s.account_id AND a.workspace_id=s.workspace_id AND a.responsibility_id=s.responsibility_id AND a.scope_version=s.scope_version WHERE a.assignment_id IS NULL",
            "SELECT (SELECT count(*) FROM planning_assignments)-(SELECT count(*) FROM scope_versions)",
            f"SELECT count(*) FROM planning_assignments a WHERE attempt_count<>(SELECT count(*) {attempts}) OR (status='active')<>(SELECT count(*) {attempts} AND t.status='open') OR fence<attempt_count+(SELECT count(*) {attempts} AND t.close_basis IS NOT NULL)",
            f"SELECT count(*) FROM planning_assignments a WHERE (status='awaiting_result_validation' AND NOT {proposal}) OR (status NOT IN ('awaiting_result_validation','cancelled') AND {proposal})",
            f"SELECT count(*) FROM planning_attempts t WHERE checkpoint_count<>(SELECT count(*) {checkpoints}) OR checkpoint_count<>coalesce((SELECT max(seq) {checkpoints}),0) OR (checkpoint_count>0 AND (SELECT min(seq) {checkpoints})<>1) OR checkpoint_bytes<>(SELECT coalesce(sum(payload_bytes),0) {checkpoints})",
            "SELECT count(*) FROM planning_checkpoints WHERE payload_bytes<>length(CAST(payload_json AS BLOB))",
            "SELECT (SELECT payload_bytes FROM handoff_usage)-(SELECT coalesce(sum(length(CAST(payload_json AS BLOB))),0) FROM planning_checkpoints)-(SELECT coalesce(sum(length(CAST(result_json AS BLOB))),0) FROM worker_receipts)",
            f"SELECT (SELECT row_count FROM handoff_usage)-({recorded})",
            "SELECT count(*)-1 FROM handoff_usage",
        )
        if any(self._run(query)[0][0] != 0 for query in checks):
            raise LedgerError("incompatible_stored_context")

    def _handoff_check(self, worker=None, actor=None):
        self._check(actor)
        if self.handoff is None:
            raise LedgerError("handoff_unsupported")
        if worker is None:
            return
        if not isinstance(worker, CheckedWorker) or (
            worker.store_instance_id,
            worker.evaluation_profile_fingerprint,
            worker.registration_digest,
        ) != (
            self.authority.instance_id,
            self.authority.evaluation_profile_fingerprint,
            self.handoff.digest,
        ):
            raise LedgerError("checked_owner_context_mismatch")
        if worker.owner_incarnation != self.owner_incarnation:
            raise LedgerError("stale_incarnation")
        if worker.worker_id not in self.handoff.worker_ids:
            raise LedgerError("worker_credential_required")

    def _handoff_writable(self):
        if self.read_only:
            raise LedgerError("read_only")
        self._settings()

    def _window_open(self):
        if datetime.now(timezone.utc) >= datetime.fromisoformat(
            self.authority.evaluation_expires_at.replace("Z", "+00:00")
        ):
            raise LedgerError("evaluation_expired")

    def _current_instance(self, worker):
        rows = self._run(
            "SELECT worker_id,owner_incarnation,retired FROM worker_instances WHERE instance_id=?",
            (worker.instance_id,),
        )
        if rows and rows[0][1] != self.owner_incarnation:
            raise LedgerError("stale_incarnation")
        if not rows or rows[0][0] != worker.worker_id or rows[0][2] != 0:
            raise LedgerError("stale_instance")

    def _assignment(self, where, args):
        rows = self._run(
            f"SELECT {','.join(_ASSIGNMENT_COLUMNS)} FROM planning_assignments WHERE {where}", args
        )
        return dict(zip(_ASSIGNMENT_COLUMNS, rows[0])) if rows else None

    def _attempts(self, assignment_id, where="", args=()):
        rows = self._run(
            f"SELECT {','.join(_ATTEMPT_COLUMNS)} FROM planning_attempts WHERE assignment_id=? {where} ORDER BY attempt_no",
            (assignment_id, *args),
        )
        return [dict(zip(_ATTEMPT_COLUMNS, row)) for row in rows]

    def _attempt(self, assignment_id, attempt_no):
        found = self._attempts(assignment_id, "AND attempt_no=?", (attempt_no,))
        return found[0] if found else None

    def _insert(self, table, values, payload=None):
        # Every handoff record row is counted; payload bytes are checkpoint
        # payloads and receipt results only (plan §4.3).
        self._run(f"INSERT INTO {table} VALUES ({','.join('?' * len(values))})", values)
        self._run(
            "UPDATE handoff_usage SET payload_bytes=payload_bytes+?,row_count=row_count+1 WHERE singleton=1",
            (len(payload.encode("utf-8")) if payload else 0,),
        )

    def _handoff_capacity(self):
        """Worker writes only; owner-originated writes are counted, never refused.

        Budget charge = payload bytes + a fixed cost per handoff row.
        """
        payload, rows = self._run("SELECT payload_bytes,row_count FROM handoff_usage")[0]
        if payload + rows * _HANDOFF_ROW_BYTES > self.handoff.limits.handoff_bytes:
            raise LedgerError("handoff_capacity_exhausted")

    def _worker_share(self, worker_id):
        """A worker's own instances and receipts stay within its equal share of
        the handoff budget. Checkpoint payloads are charged to the whole budget
        only, so one worker's checkpoints can still use space another needs."""
        receipts, nbytes = self._run(
            "SELECT count(*),coalesce(sum(length(CAST(result_json AS BLOB))),0) FROM worker_receipts WHERE worker_id=?",
            (worker_id,),
        )[0]
        instances = self._run("SELECT count(*) FROM worker_instances WHERE worker_id=?", (worker_id,))[0][0]
        share = self.handoff.limits.handoff_bytes // len(self.handoff.worker_ids)
        if nbytes + (receipts + instances) * _HANDOFF_ROW_BYTES > share:
            raise LedgerError("handoff_capacity_exhausted")

    def _set_assignment(self, assignment_id, status, reason, stamp, *, fence=0, attempts=0):
        self._run(
            "UPDATE planning_assignments SET status=?,blocked_reason=?,fence=fence+?,attempt_count=attempt_count+?,handoff_version=handoff_version+1,updated_at=? WHERE assignment_id=?",
            (status, reason, fence, attempts, stamp, assignment_id),
        )
        rows = self._run("SELECT fence FROM planning_assignments WHERE assignment_id=?", (assignment_id,))
        if not rows:
            raise LedgerError("incompatible_stored_context")
        return rows[0][0]

    @staticmethod
    def _renewed(attempt, renewals):
        value = (renewals or {}).get((attempt["assignment_id"], attempt["attempt_no"]), 0)
        if type(value) is not int or not 0 <= value <= MAX_INTEGER:
            raise ValueError("renewal counts must be finite non-negative integers")
        return value

    def _touch(self, attempt, stamp, renewals=None, *, commands=0, checkpoints=0, nbytes=0):
        self._run(
            "UPDATE planning_attempts SET command_count=command_count+?,checkpoint_count=checkpoint_count+?,checkpoint_bytes=checkpoint_bytes+?,renew_count=max(renew_count,?),last_contact_at=coalesce(?,last_contact_at) WHERE assignment_id=? AND attempt_no=? AND status='open'",
            (
                commands,
                checkpoints,
                nbytes,
                self._renewed(attempt, renewals),
                stamp,
                attempt["assignment_id"],
                attempt["attempt_no"],
            ),
        )

    def _close_attempt(self, attempt, basis, stamp, renewals=None, *, target=None):
        """Close one open attempt; basis None is a passing proposal.

        Every closure with a basis increments the assignment fence. Without an
        explicit control target the assignment is requeued, or blocked at the
        attempt limit.
        """
        key = (attempt["assignment_id"], attempt["attempt_no"])
        if self._renewed(attempt, renewals):
            self._touch(attempt, None, renewals)
        self._run(
            "UPDATE planning_attempts SET status=?,close_basis=?,closed_at=? WHERE assignment_id=? AND attempt_no=? AND status='open'",
            (close_status(basis), basis, stamp, *key),
        )
        if basis is None:
            target = ("awaiting_result_validation", None)
        elif target is None:
            count = self._assignment("assignment_id=?", (key[0],))["attempt_count"]
            limited = count >= self.handoff.limits.attempts_per_assignment
            target = ("blocked", "attempt_limit_reached") if limited else ("queued", None)
        fence = self._set_assignment(key[0], *target, stamp, fence=int(basis is not None))
        closure = None if basis is None else AttemptClosure(attempt_no=key[1], close_basis=basis, fence=fence)
        return key, closure

    def _handoff_control(self, key, before, plan, operation, command_id, stamp):
        """Plan §3.4 inside an applied control's transaction; returns closed keys."""
        closed = set()
        try:
            if before is not None:
                current = self._assignment(
                    "account_id=? AND workspace_id=? AND responsibility_id=? AND scope_version=?",
                    (*key, before.scope_version),
                )
                proposal = self._run(
                    "SELECT 1 FROM planning_checkpoints WHERE assignment_id=? AND kind='plan_proposal'",
                    (current["assignment_id"],),
                )
                target = assignment_after_control(
                    current["status"], current["blocked_reason"], bool(proposal), operation, plan.state
                )
                open_attempts = self._attempts(current["assignment_id"], "AND status='open'")
                for attempt in open_attempts:
                    closed.add(self._close_attempt(attempt, "owner_control", stamp, target=target)[0])
                if not open_attempts and target != (current["status"], current["blocked_reason"]):
                    self._set_assignment(current["assignment_id"], *target, stamp)
            if plan.new_scope:
                status, reason = assignment_after_control(None, None, False, operation, plan.state)
                self._insert(
                    "planning_assignments",
                    (*key, plan.scope_version, str(uuid4()), "synthetic_plan", 1, status, reason,
                     0, 0, 1, command_id, stamp, stamp),
                )
        except (TypeError, ValueError):
            raise LedgerError("incompatible_stored_context") from None
        return frozenset(closed)

    def _eligible(self, summary, assignment):
        intent = self._run(
            "SELECT status FROM planning_intents WHERE account_id=? AND workspace_id=? AND responsibility_id=? AND scope_version=?",
            (
                assignment["account_id"],
                assignment["workspace_id"],
                assignment["responsibility_id"],
                assignment["scope_version"],
            ),
        )
        return (
            summary is not None
            and getattr(summary.state, "value", summary.state) == "waiting"
            and summary.blocker == "execution_unavailable"
            and summary.scope_version == assignment["scope_version"]
            and intent == [("blocked",)]
        )

    def _parent(self, row):
        return self._current(row["account_id"], row["workspace_id"], row["responsibility_id"])

    def _worker_receipt(self, worker_id, command_id):
        try:
            rows = self._run(
                "SELECT fingerprint,result_json FROM worker_receipts WHERE worker_id=? AND command_id=?",
                (worker_id, command_id),
            )
            if not rows:
                return None
            result = WorkerCommandResult.model_validate_json(rows[0][1])
            if result.command_id != command_id:
                raise ValueError()
            return rows[0][0], result
        except sqlite3.Error:
            raise LedgerError("storage_unavailable", outcome="unknown") from None
        except Exception:
            raise LedgerError("storage_integrity_unavailable", outcome="unknown") from None

    def _materialise(self, result, duplicate):
        """Receipts hold the disposition; scope and verified checkpoints are
        re-read from immutable rows, digests rechecked, while the claimed
        attempt is still open."""
        update = {"duplicate": duplicate}
        if result.operation == "claim" and result.outcome == "applied":
            attempt = self._attempt(result.assignment_id, result.attempt_no)
            if attempt is not None and attempt["status"] == "open":
                try:
                    rows = self._run(
                        "SELECT scope_json FROM scope_versions WHERE account_id=? AND workspace_id=? AND responsibility_id=? AND scope_version=?",
                        tuple(attempt[name] for name in _ATTEMPT_COLUMNS[:4]),
                    )
                    accepted = AcceptedScope.model_validate_json(rows[0][0])
                    prior = []
                    for number, seq, text, digest in self._run(
                        "SELECT attempt_no,seq,payload_json,digest FROM planning_checkpoints WHERE assignment_id=? AND kind='progress' AND attempt_no<? ORDER BY attempt_no,seq",
                        (attempt["assignment_id"], attempt["attempt_no"]),
                    ):
                        payload = json.loads(text)
                        if canonical_json(payload).decode() != text or payload_digest(payload) != digest:
                            raise ValueError()
                        prior.append(VerifiedCheckpoint(
                            attempt_no=number, seq=seq, kind="progress", payload=payload, digest=digest
                        ))
                    update["released_scope"] = ReleasedScope(
                        scope_version=accepted.scope_version,
                        title=accepted.title,
                        outcome=accepted.outcome,
                        completion_criteria=accepted.completion_criteria,
                        scope_digest=scope_digest(accepted),
                    )
                    update["prior_checkpoints"] = tuple(prior)
                except Exception:
                    raise LedgerError("storage_integrity_unavailable", outcome="unknown") from None
        return result.model_copy(update=update)

    def register_instance(self, worker: CheckedWorker, worker_id: str) -> HelloResult:
        """`hello`: store the owner-minted instance; retire the worker's earlier ones."""
        self._handoff_check(worker)
        if worker_id != worker.worker_id:
            raise LedgerError("worker_credential_required")
        self._handoff_writable()
        limits = self.handoff.limits
        with self._transaction(write=True, budget_ms=limits.worker_transaction_ms):
            self._window_open()
            self._storage_capacity()
            if self._run("SELECT 1 FROM worker_instances WHERE instance_id=?", (worker.instance_id,)):
                raise LedgerError("stale_instance")
            self._run(
                "UPDATE worker_instances SET retired=1 WHERE worker_id=? AND retired=0", (worker_id,)
            )
            self._insert(
                "worker_instances", (worker.instance_id, worker_id, self.owner_incarnation, self._now(), 0)
            )
            self._handoff_capacity()
            self._worker_share(worker_id)
            return HelloResult(
                worker_id=worker_id,
                instance_id=worker.instance_id,
                owner_incarnation=self.owner_incarnation,
                limits=WorkerLimits(**{name: getattr(limits, name) for name in WorkerLimits.model_fields}),
            )

    def close_restart_attempts(self, incarnation: str) -> frozenset:
        """Startup closure: interrupt every attempt of an earlier incarnation."""
        self._handoff_check()
        if incarnation != self.owner_incarnation:
            raise LedgerError("checked_owner_context_mismatch")
        self._handoff_writable()
        with self._transaction(write=True):
            self._window_open()
            stamp = self._now()
            closed = set()
            for assignment_id, attempt_no in self._run(
                "SELECT assignment_id,attempt_no FROM planning_attempts WHERE status='open' AND owner_incarnation<>? ORDER BY assignment_id,attempt_no",
                (incarnation,),
            ):
                attempt = self._attempt(assignment_id, attempt_no)
                closed.add(self._close_attempt(attempt, "owner_restart", stamp)[0])
            self._run(
                "UPDATE worker_instances SET retired=1 WHERE retired=0 AND owner_incarnation<>?",
                (incarnation,),
            )
            return frozenset(closed)

    def sweep_expired(self, expired, renewals=None) -> frozenset:
        """Close the named expired open attempts; returns every named key,
        none of which is open afterwards (drop their leases)."""
        self._handoff_check()
        keys = frozenset(expired)
        if any(
            not isinstance(key, tuple) or len(key) != 2 or type(key[1]) is not int for key in keys
        ):
            raise ValueError("lease keys are (assignment_id, attempt_no)")
        if not keys:
            return keys
        self._handoff_writable()
        with self._transaction(write=True, budget_ms=self.handoff.limits.worker_transaction_ms):
            self._window_open()
            stamp = self._now()
            for assignment_id, attempt_no in sorted(keys):
                attempt = self._attempt(assignment_id, attempt_no)
                if attempt is not None and attempt["status"] == "open":
                    self._close_attempt(attempt, "lease_expired_fenced", stamp, renewals)
            return keys

    def open_attempt_keys(self) -> frozenset:
        """(assignment_id, attempt_no) of this incarnation's open attempts; the
        sweep closes any of them that holds no in-memory lease."""
        self._handoff_check()
        with self._transaction(write=False, budget_ms=self.handoff.limits.worker_transaction_ms):
            return frozenset(
                (row[0], row[1])
                for row in self._run(
                    "SELECT assignment_id,attempt_no FROM planning_attempts WHERE status='open' AND owner_incarnation=?",
                    (self.owner_incarnation,),
                )
            )

    def discover_candidates(self, limit: int) -> tuple:
        """(assignment_id, account_id, workspace_id) of queued assignments on
        eligible parents; the owner filters accounts and releases handles only."""
        self._handoff_check()
        if type(limit) is not int or not 1 <= limit <= MAX_INTEGER:
            raise LedgerError("invalid_discovery_bounds")
        with self._transaction(write=False, budget_ms=self.handoff.limits.worker_transaction_ms):
            return tuple(
                tuple(row)
                for row in self._run(
                    "SELECT a.assignment_id,a.account_id,a.workspace_id FROM planning_assignments a JOIN responsibilities r ON r.account_id=a.account_id AND r.workspace_id=a.workspace_id AND r.responsibility_id=a.responsibility_id JOIN planning_intents i ON i.account_id=a.account_id AND i.workspace_id=a.workspace_id AND i.responsibility_id=a.responsibility_id AND i.scope_version=a.scope_version WHERE a.status='queued' AND r.state='waiting' AND r.blocker='execution_unavailable' AND r.scope_version=a.scope_version AND i.status='blocked' ORDER BY a.created_at,a.assignment_id LIMIT ?",
                    (limit,),
                )
            )

    def assignment_identity(self, assignment_id: str) -> tuple | None:
        """Immutable (account_id, workspace_id, responsibility_id, scope_version)."""
        self._handoff_check()
        with self._transaction(write=False, budget_ms=self.handoff.limits.worker_transaction_ms):
            rows = self._run(
                "SELECT account_id,workspace_id,responsibility_id,scope_version FROM planning_assignments WHERE assignment_id=?",
                (assignment_id,),
            )
            return tuple(rows[0]) if rows else None

    def worker_renew_check(self, worker: CheckedWorker, request: RenewRequest) -> tuple:
        """Read-only renewal facts; returns the lease key. Never writes."""
        self._handoff_check(worker)
        if self.read_only:
            raise LedgerError("read_only")
        request = RenewRequest.model_validate(request.model_dump(mode="json"))
        with self._transaction(write=False, budget_ms=self.handoff.limits.worker_transaction_ms):
            self._window_open()
            self._current_instance(worker)
            attempt = self._attempt(request.assignment_id, request.attempt_no)
            if attempt is None or request.fence != attempt["fence"]:
                raise LedgerError("stale_fence")
            if attempt["status"] != "open":
                raise LedgerError("attempt_closed")
            if (attempt["worker_id"], attempt["instance_id"]) != (worker.worker_id, worker.instance_id):
                raise LedgerError("stale_fence")
            summary, _ = self._parent(attempt)
            if (
                not self._eligible(summary, attempt)
                or summary.control_version != attempt["parent_control_version"]
            ):
                raise LedgerError("parent_not_eligible")
            return (attempt["assignment_id"], attempt["attempt_no"])

    def worker_result(self, worker_id: str, command_id: str) -> WorkerCommandResult:
        """Original disposition; a missing receipt is unknown, never not-applied."""
        self._handoff_check()
        try:
            with self._transaction(write=False, budget_ms=self.handoff.limits.worker_transaction_ms):
                receipt = self._worker_receipt(worker_id, command_id)
                if receipt is None:
                    raise LedgerError("original_unresolved", outcome="unknown")
                return self._materialise(receipt[1], True)
        except LedgerError as error:
            raise LedgerError(error.code, outcome="unknown") from None

    def worker_execute(
        self,
        worker: CheckedWorker,
        envelope: WorkerCommandEnvelope,
        expired=frozenset(),
        account_denied: bool = False,
        lease_view=None,
        *,
        discovery_calls: int = 0,
        renewals=None,
    ) -> WorkerOutcome:
        """One worker command in one write transaction (plan §4.4 step 4).

        `expired`: lease keys the owner's clock found lapsed. `lease_view`:
        optional `LeaseTable.snapshot`; an open attempt without a current
        lease in it is also treated as expired. `account_denied`: a definite
        token-free denial. Original-command lookup comes first.
        """
        self._handoff_check(worker)
        self._handoff_writable()
        envelope = WorkerCommandEnvelope.model_validate(envelope.model_dump(mode="json"))
        if (
            type(account_denied) is not bool
            or type(discovery_calls) is not int
            or not 0 <= discovery_calls <= MAX_INTEGER
        ):
            raise ValueError("finite worker command facts required")
        fingerprint = worker_command_fingerprint(worker.worker_id, envelope)
        expired = frozenset(expired)
        with self._transaction(write=True, budget_ms=self.handoff.limits.worker_transaction_ms):
            self._current_instance(worker)
            original = self._worker_receipt(worker.worker_id, envelope.command_id)
            if original:
                if original[0] != fingerprint:
                    raise LedgerError("command_conflict")
                return WorkerOutcome(self._materialise(original[1], True), True)
            self._window_open()
            self._storage_capacity()
            stamp = self._now()
            command = envelope.command
            assignment = self._assignment("assignment_id=?", (command.assignment_id,))
            closed = []
            fields_, granted = self._worker_apply(
                worker, envelope, assignment, expired, account_denied, lease_view,
                discovery_calls, renewals, stamp, closed,
            )
            if fields_.get("fence") is None and assignment is not None:
                fields_["fence"] = self._assignment("assignment_id=?", (command.assignment_id,))["fence"]
            result = WorkerCommandResult(
                command_id=envelope.command_id,
                operation=command.operation,
                assignment_id=command.assignment_id,
                released_scope=None,
                prior_checkpoints=(),
                duplicate=False,
                **{
                    "attempt_no": getattr(command, "attempt_no", None),
                    "fence": None,
                    "checkpoint_seq": None,
                    "digest": None,
                    "closure": None,
                    "lease_ms": None,
                    **fields_,
                },
            )
            text = result.model_dump_json()
            key = (
                tuple(assignment[name] for name in _ASSIGNMENT_COLUMNS[:4])
                if assignment
                else (None, None, None, None)
            )
            self._insert(
                "worker_receipts",
                (
                    worker.worker_id,
                    envelope.command_id,
                    worker.instance_id,
                    worker.owner_incarnation,
                    command.operation,
                    fingerprint,
                    result.outcome,
                    result.reason,
                    *key,
                    command.assignment_id,
                    result.attempt_no,
                    text,
                    stamp,
                ),
                text,
            )
            self._handoff_capacity()
            self._worker_share(worker.worker_id)
            return WorkerOutcome(self._materialise(result, False), False, frozenset(closed), granted)

    def _worker_apply(
        self, worker, envelope, assignment, expired, denied, lease_view, discovery_calls,
        renewals, stamp, closed,
    ):
        """Return (result fields, lease grant); appends closed keys to `closed`."""
        command = envelope.command
        limits = self.handoff.limits
        if assignment is None:
            return dict(outcome="rejected", reason="unknown_assignment"), None
        aid = command.assignment_id
        lapsed = None
        current = self._attempts(aid, "AND status='open'")
        current = current[0] if current else None
        if current is not None:
            key = (aid, current["attempt_no"])
            fact = None if lease_view is None else lease_view.get(key)
            if key in expired or (lease_view is not None and (fact is None or fact.expired)):
                lapsed = self._close_attempt(current, "lease_expired_fenced", stamp, renewals)
                closed.append(lapsed[0])
                current = None

        def reject(reason, closure=lapsed[1] if lapsed else None):
            return dict(outcome="rejected", reason=reason, closure=closure), None

        if denied:
            closure = lapsed[1] if lapsed else None
            if current is not None:
                key, closure = self._close_attempt(current, "account_access_lost", stamp, renewals)
                closed.append(key)
            return reject("account_access_lost", closure)
        if command.operation == "claim":
            assignment = self._assignment("assignment_id=?", (aid,))
            if assignment["status"] != "queued":
                if assignment["status"] == "blocked":
                    return reject(assignment["blocked_reason"])
                return reject("assignment_not_claimable")
            summary, _ = self._parent(assignment)
            if not self._eligible(summary, assignment):
                return reject("parent_not_eligible")
            if assignment["attempt_count"] >= limits.attempts_per_assignment:
                return reject("attempt_limit_reached")
            number, fence = assignment["attempt_count"] + 1, assignment["fence"] + 1
            self._insert(
                "planning_attempts",
                (
                    *(assignment[name] for name in _ASSIGNMENT_COLUMNS[:5]),
                    number, worker.worker_id, worker.instance_id, self.owner_incarnation,
                    summary.record_version, summary.control_version, fence, "open",
                    "not_dispatched", None, 1, 0, discovery_calls, 0, 0, stamp, stamp, None,
                ),
            )
            self._set_assignment(aid, "active", None, stamp, fence=1, attempts=1)
            applied = dict(outcome="applied", reason="claimed", attempt_no=number, fence=fence,
                           lease_ms=limits.lease_ms)
            return applied, ((aid, number), fence, worker.worker_id)
        attempt = self._attempt(aid, command.attempt_no)
        if attempt is None or command.fence != attempt["fence"]:
            return reject("stale_fence")
        if lapsed and lapsed[0] == (aid, command.attempt_no):
            return reject("lease_expired")
        if attempt["status"] != "open":
            return reject("attempt_closed")
        if (attempt["worker_id"], attempt["instance_id"]) != (worker.worker_id, worker.instance_id):
            return reject("stale_fence")
        applied = dict(outcome="applied", fence=attempt["fence"])
        if command.operation == "release":
            self._touch(attempt, stamp, renewals, commands=1)
            key, closure = self._close_attempt(attempt, "worker_released", stamp)
            closed.append(key)
            return dict(applied, reason="released", closure=closure), None
        summary, accepted = self._parent(attempt)
        if summary is None or summary.scope_version != attempt["scope_version"]:
            return reject("scope_changed")
        if summary.control_version != attempt["parent_control_version"]:
            return reject("control_changed")
        if not self._eligible(summary, attempt):
            return reject("parent_not_eligible")
        if attempt["checkpoint_count"] >= limits.checkpoints_per_attempt:
            return reject("checkpoint_limit_reached")
        if command.seq != attempt["checkpoint_count"] + 1:
            return reject("checkpoint_sequence_invalid")
        identity = tuple(attempt[name] for name in _ATTEMPT_COLUMNS[:6])
        if command.operation == "checkpoint":
            text = canonical_json(command.payload).decode()
            size = len(text.encode("utf-8"))
            if size > limits.checkpoint_bytes:
                return reject("checkpoint_too_large")
            if payload_digest(command.payload) != command.digest:
                return reject("digest_mismatch")
            self._insert(
                "planning_checkpoints",
                (*identity, command.seq, "progress", text, size, command.digest, envelope.command_id, stamp),
                text,
            )
            self._touch(attempt, stamp, renewals, commands=1, checkpoints=1, nbytes=size)
            self._set_assignment(aid, "active", None, stamp)
            return dict(applied, reason="checkpoint_recorded", checkpoint_seq=command.seq,
                        digest=command.digest), None
        plan = command.plan.model_dump(mode="json")
        text = canonical_json(plan).decode()
        size = len(text.encode("utf-8"))
        failure = None
        if size > limits.proposal_bytes:
            failure = "proposal_too_large"
        elif payload_digest(plan) != command.digest:
            failure = "proposal_digest_mismatch"
        else:
            try:
                validate_plan(command.plan, attempt["scope_version"], scope_digest(accepted))
            except ProposalRejected as rejection:
                failure = rejection.reason
        if failure:
            # No payload is stored for a rejected proposal.
            self._touch(attempt, stamp, renewals, commands=1)
            key, closure = self._close_attempt(attempt, "proposal_rejected", stamp)
            closed.append(key)
            return reject(failure, closure)
        self._insert(
            "planning_checkpoints",
            (*identity, command.seq, "plan_proposal", text, size, command.digest, envelope.command_id, stamp),
            text,
        )
        self._touch(attempt, stamp, renewals, commands=1, checkpoints=1, nbytes=size)
        key, _ = self._close_attempt(attempt, None, stamp)
        closed.append(key)
        return dict(applied, reason="proposal_recorded", checkpoint_seq=command.seq,
                    digest=command.digest), None

    def planning_handoff(self, actor: CheckedActor, responsibility_id: str, leases, read_only: bool):
        """One read transaction: the parent cut and its assignments. Never writes.

        `leases` maps (assignment_id, attempt_no) to the owner's LeaseFact.
        Returns None for an unknown or cross-scope responsibility.
        """
        self._handoff_check(actor=actor)
        leases = dict(leases or {})
        with self._transaction(write=False):
            record, _ = self._current(actor.principal_id, actor.workspace_id, responsibility_id)
            if record is None:
                return None
            key = (actor.principal_id, actor.workspace_id, responsibility_id)
            where = "account_id=? AND workspace_id=? AND responsibility_id=?"
            total = self._run(
                f"SELECT coalesce(sum(handoff_version),0) FROM planning_assignments WHERE {where}", key
            )[0][0]
            rows = self._run(
                f"SELECT assignment_id FROM planning_assignments WHERE {where} ORDER BY scope_version DESC LIMIT ?",
                (*key, self.limits.history_max),
            )
            try:
                return PlanningHandoffView(
                    responsibility_id=responsibility_id,
                    parent=HandoffParentCut(
                        state=record.state,
                        blocker=record.blocker,
                        record_version=record.record_version,
                        scope_version=record.scope_version,
                        control_version=record.control_version,
                        last_seq=record.last_seq,
                    ),
                    handoff_version=total,
                    observed_at=self._now(),
                    synthetic_exercise=True,
                    plan_adopted=False,
                    min_read_interval_ms=self.handoff.limits.handoff_read_interval_ms,
                    assignments=tuple(
                        self._view_assignment(row[0], leases, read_only) for row in rows
                    ),
                )
            except ValueError:
                raise LedgerError("incompatible_stored_context") from None

    def _view_assignment(self, assignment_id, leases, read_only):
        assignment = self._assignment("assignment_id=?", (assignment_id,))
        attempts = self._attempts(assignment_id)
        checkpoints = self._run(
            "SELECT attempt_no,seq,kind,digest,payload_bytes,committed_at,payload_json FROM planning_checkpoints WHERE assignment_id=? ORDER BY attempt_no,seq",
            (assignment_id,),
        )
        summaries, proposal = {}, None
        for number, seq, kind, digest, size, committed, text in checkpoints:
            summaries.setdefault(number, []).append(
                CheckpointSummary(seq=seq, kind=kind, digest=digest, bytes=size, committed_at=committed)
            )
            if kind == "plan_proposal":
                if payload_digest(json.loads(text)) != digest:
                    raise ValueError("proposal digest mismatch")
                proposal = HandoffProposal(
                    attempt_no=number, seq=seq, digest=digest, recorded_at=committed,
                    adopted=False, plan=SyntheticPlan.model_validate_json(text),
                )
        opened = [attempt for attempt in attempts if attempt["status"] == "open"]
        ownership, holder = "absent", None
        if opened:
            fact = leases.get((assignment_id, opened[0]["attempt_no"]))
            holder = opened[0]["worker_id"]
            ownership = "unknown" if read_only or fact is None else "expired" if fact.expired else "active"
        contact = None
        if attempts:
            latest = attempts[-1]
            contact = latest["last_contact_at"]
            fact = leases.get((assignment_id, latest["attempt_no"]))
            wall = getattr(fact, "last_contact_wall", None)
            if wall and datetime.fromisoformat(wall.replace("Z", "+00:00")) > datetime.fromisoformat(
                contact.replace("Z", "+00:00")
            ):
                contact = wall
        last = checkpoints[-1] if checkpoints else None
        return HandoffAssignment(
            assignment_id=assignment_id,
            scope_version=assignment["scope_version"],
            kind="synthetic_plan",
            status=assignment["status"],
            blocked_reason=assignment["blocked_reason"],
            attempt_count=assignment["attempt_count"],
            attempt_limit=self.handoff.limits.attempts_per_assignment,
            fence_version=assignment["fence"],
            handoff_version=assignment["handoff_version"],
            ownership=ownership,
            holder_worker_id=holder,
            last_contact_at=contact,
            last_checkpoint_at=last[5] if last else None,
            last_checkpoint_seq=last[1] if last else None,
            last_checkpoint_attempt=last[0] if last else None,
            attempts=tuple(
                HandoffAttempt(
                    attempt_no=attempt["attempt_no"],
                    worker_id=attempt["worker_id"],
                    status=attempt["status"],
                    close_basis=attempt["close_basis"],
                    effect_certainty="not_dispatched",
                    fence=attempt["fence"],
                    opened_at=attempt["opened_at"],
                    closed_at=attempt["closed_at"],
                    usage=AttemptUsage(
                        commands=attempt["command_count"],
                        renewals=attempt["renew_count"],
                        discovery_calls=attempt["discovery_calls"],
                        checkpoints=attempt["checkpoint_count"],
                        checkpoint_bytes=attempt["checkpoint_bytes"],
                    ),
                    checkpoints=tuple(summaries.get(attempt["attempt_no"], ())),
                )
                for attempt in attempts
            ),
            proposal=proposal,
        )

    def checkpoint(self) -> tuple[int, int, int]:
        self._check()
        if self._connection.in_transaction:
            raise LedgerError("checkpoint_inside_transaction")
        deadline = time.monotonic() + self.limits.transaction_ms / 1000
        self._connection.set_progress_handler(lambda: int(time.monotonic() >= deadline), 100)
        try:
            return tuple(self._run("PRAGMA wal_checkpoint(PASSIVE)")[0])
        except sqlite3.Error:
            raise LedgerError("checkpoint_unavailable") from None
        finally:
            self._connection.set_progress_handler(None, 0)

    def is_terminal(self) -> bool:
        if threading.get_ident() != self._thread:
            raise LedgerError("owner_thread_context_required")
        self._assert_owner_context()
        return self._closed

    def _close_connection(self) -> None:
        # Terminal for business operations immediately. Retain the actual
        # handle until its driver confirms closure on this same thread.
        self._closed = True
        if self._connection is not None:
            self._connection.close()
            self._connection = None

    def close(self) -> None:
        if not self.is_terminal() and self._connection.in_transaction:
            raise LedgerError("unfinished_operation", outcome="unknown")
        self._close_connection()
