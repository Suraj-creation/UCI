"""Private, single owner-thread canonical tracking ledger.

Only the owner may import/open this connector in production. A CheckedActor is
not an auth mechanism: the required context assertion must establish current G,
source/workspace checks and lifetime native ownership before every entry point.
Returned values are detached; the lifetime connection never crosses threads.
"""

from __future__ import annotations

import base64
from contextlib import ExitStack, closing, contextmanager, nullcontext
from dataclasses import asdict, dataclass, fields
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import shutil
import sqlite3
import stat
import struct
import threading
import time
from typing import Callable
from uuid import uuid4

from pydantic import TypeAdapter

from . import accounting as acc
from .accounting_models import (
    VIEW_UNITS,
    AccountingAttempt,
    AccountingAttemptUnit,
    AccountingUnitView,
    PayerResolution,
    ResponsibilityAccountingView,
)
from .computer_config import ComputerBinding
from .computer_schema import (
    computer_anchor_statements,
    computer_statements,
    session_control_statements,
)
from .computer_store import ComputerStore
from .effects import qualification_bound
from .effects_accounting import EffectAccounting
from .effects_config import EffectsBinding
from .effects_models import CheckedNoHandoff, EffectCommandEnvelope, ProviderFact
from .effects_schema import (
    EFFECT_PAYLOADS,
    EFFECT_RECORDS,
    _effect_anchor_statements,
    _effect_statements,
)
from .effects_store import EffectStore
from .handoff import (
    ProposalRejected,
    assignment_after_control,
    canonical_json,
    payload_digest,
    scope_digest,
    validate_plan,
    worker_command_fingerprint,
)
from .handoff import (
    close as close_status,
)
from .handoff_models import (
    MAX_EXACT_AMOUNT,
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
from .inbox_models import INBOX_LIMIT, InboxPage, InboxView
from .lifecycle import admission_fingerprint, command_fingerprint, decide_transition
from .memory_config import MemoryBinding
from .memory_schema import memory_anchor_statements, memory_statements
from .memory_store import MemoryStore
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
from .occurrence_config import PARENT_ATTEMPTS_LIMIT as N6_PARENT_ATTEMPTS_LIMIT
from .occurrence_config import OccurrenceBinding
from .occurrence_models import OccurrenceReport
from .occurrence_policy import notice_draft
from .occurrence_schema import (
    N6_PAYLOADS,
    N6_RECORDS,
    occurrence_anchor_statements,
    occurrence_statements,
)
from .occurrence_store import OccurrenceStore
from .practice_routine import PracticeRoutines
from .research_connection_ledger import ResearchConnections
from .review_maintenance import is_indirect_review_path, review_maintenance
from .study_brief import StudyBriefs
from .study_review_errors import StudyReviewMaintenanceError
from .study_review_ledger import (
    _GUIDANCE_SCHEMA_V3,
    StudyReviewConflict,
    StudyReviewLedger,
)
from .study_review_ledger import (
    _SCHEMA as _LEGACY_REVIEW_SCHEMA,
)
from .study_review_ledger import (
    _V3_STATEMENTS as _REVIEW_V3_STATEMENTS,
)
from .u2_config import U2Binding
from .u2_schema import U2_PAYLOADS, U2_RECORDS, u2_anchor_statements, u2_statements
from .u2_store import U2Store

_REVIEW_SCHEMA = (*_LEGACY_REVIEW_SCHEMA, _GUIDANCE_SCHEMA_V3, *_REVIEW_V3_STATEMENTS)
_REVIEW_APPLICATION_ID = 0x41565243
_REVIEW_SEALED_VERSION = 4
# Canonical format 1 never held research rows. Format 2 may, and is set by the first research
# admission. A reader that predates it refuses format 2; this one refuses anything newer.
_REVIEW_FORMATS = frozenset({1, 2})
_RESEARCH_FORMAT = 2
_REVIEW_FILE = "responsibilities.sqlite3"
_LEGACY_REVIEW_FILE = "study-reviews-v1.sqlite3"
_REVIEW_ACTIVATION = """CREATE TABLE study_review_activation (
    generation TEXT PRIMARY KEY CHECK(length(generation)=32),
    owner_epoch INTEGER NOT NULL CHECK(owner_epoch > 0),
    imported_counts TEXT NOT NULL
) STRICT"""


@dataclass(frozen=True)
class StudyReviewActivation:
    generation: str
    owner_epoch: int
    imported_counts: tuple[tuple[str, int], ...]


def _review_storage_failure(error):
    code = (getattr(error, "sqlite_errorcode", 0) or 0) & 0xFF
    busy = code in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED)
    return StudyReviewMaintenanceError("participant_busy" if busy else "participant_unavailable")


def _verify_cold_review_database(path):
    for suffix in ("-wal", "-journal"):
        sidecar = path.with_name(path.name + suffix)
        if is_indirect_review_path(sidecar):
            raise StudyReviewMaintenanceError("participant_unavailable")
        if sidecar.exists() and (suffix == "-journal" or sidecar.stat().st_size):
            raise StudyReviewMaintenanceError("participant_busy")


@contextmanager
def fence_review_participants(paths, *, practice=False):
    """Reserve each current database's writer slot without changing its rows."""
    with ExitStack() as stack:
        seen = set()
        try:
            for member in paths:
                path = Path(member).absolute()
                info = path.lstat()
                file_id = (info.st_dev, info.st_ino)
                if (
                    not stat.S_ISREG(info.st_mode)
                    or info.st_nlink != 1
                    or getattr(info, "st_file_attributes", 0) & 0x400
                    or file_id in seen
                    or any(is_indirect_review_path(parent) for parent in path.parents)
                ):
                    raise StudyReviewMaintenanceError("participant_unavailable")
                seen.add(file_id)
                _verify_cold_review_database(path)
                connection = stack.enter_context(
                    closing(sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, timeout=0))
                )
                connection.execute("BEGIN IMMEDIATE")
                _verify_cold_review_database(path)
                if practice:
                    tables = set(
                        connection.execute(
                            "SELECT name FROM sqlite_schema WHERE type='table' "
                            "AND name IN ('notebook_entries','practice_review_events')"
                        )
                    )
                    if tables != {("notebook_entries",), ("practice_review_events",)}:
                        raise StudyReviewMaintenanceError("participant_unavailable")
        except (sqlite3.Error, OSError, TypeError, ValueError) as error:
            raise _review_storage_failure(error) from None
        yield


class CanonicalStudyReviewLedger(
    ResearchConnections, PracticeRoutines, StudyBriefs, StudyReviewLedger
):
    """Typed review rows in the narrow Responsibilities store."""

    strict_native_evidence = True
    supports_workspace_proposals = True

    def __init__(self, path, generation, *, clock=time.time, writer_scope=None):
        self.path = path
        self._generation = generation
        self._clock = self._guided_clock = clock
        self._writer_scope = writer_scope

    @property
    def generation(self):
        return self._generation

    @contextmanager
    def _transaction(self, *, write: bool):
        scope = self._writer_scope() if write and self._writer_scope is not None else nullcontext()
        with scope, super()._transaction(write=write) as connection:
            yield connection

    def _connect_transaction(self):
        return sqlite3.connect(
            self.path.as_uri() + "?mode=rw", uri=True, isolation_level=None, timeout=0.25
        )

    def _assert_generation(self, connection):
        receipt = self._activation(connection)
        if receipt is None or receipt.generation != self._generation:
            raise StudyReviewConflict("Study review generation changed")

    @staticmethod
    def _activation(connection, schema="main"):
        if connection.execute(f"PRAGMA {schema}.application_id").fetchone()[0] != (
            _REVIEW_APPLICATION_ID
        ):
            return None
        if connection.execute(f"PRAGMA {schema}.user_version").fetchone()[0] not in _REVIEW_FORMATS:
            raise StudyReviewConflict("Incompatible canonical review schema")
        rows = connection.execute(
            f"SELECT generation, owner_epoch, imported_counts FROM {schema}.study_review_activation"
        ).fetchall()
        if len(rows) != 1:
            raise StudyReviewConflict("Invalid study review activation receipt")
        generation, epoch, counts = rows[0]
        return StudyReviewActivation(generation, epoch, tuple(sorted(json.loads(counts).items())))

    @staticmethod
    def _mark_research_format(connection):
        """Set format 2 inside the caller's write transaction; a rollback restores format 1."""
        if connection.execute("PRAGMA main.user_version").fetchone()[0] != _RESEARCH_FORMAT:
            connection.execute(f"PRAGMA main.user_version={_RESEARCH_FORMAT}")

    @staticmethod
    def _check_seal(connection, receipt):
        if connection.execute("PRAGMA main.user_version").fetchone()[
            0
        ] != _REVIEW_SEALED_VERSION or connection.execute(
            "SELECT generation FROM canonical_review_seal"
        ).fetchall() != [(receipt.generation,)]:
            raise StudyReviewConflict("Study review activation seal does not match")

    @classmethod
    def open_active(cls, directory, *, clock=time.time, writer_scope=None):
        directory = Path(directory).absolute()
        path = directory / _REVIEW_FILE
        if not path.exists():
            return None
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as canonical:
            receipt = cls._activation(canonical)
        if receipt is None:
            return None
        legacy = directory / _LEGACY_REVIEW_FILE
        with closing(sqlite3.connect(legacy.as_uri() + "?mode=ro", uri=True)) as seal:
            cls._check_seal(seal, receipt)
        return cls(path, receipt.generation, clock=clock, writer_scope=writer_scope)

    @classmethod
    def activate(cls, directory, *, practice=None, clock=time.time, before_commit=None):
        """Fold a v3 generation that has no retained Practice scopes."""
        if practice:
            raise StudyReviewMaintenanceError("participant_unavailable")
        return cls._activate_with_resolved_members(directory, dict, clock, before_commit)

    @classmethod
    def _activate_with_resolved_members(cls, directory, read_members, clock, before_commit):
        directory = Path(directory).absolute()
        with review_maintenance(directory):
            current = read_members()
            with fence_review_participants(current.values(), practice=True):
                try:
                    return cls._activate(directory, current, clock, before_commit)
                except sqlite3.Error as error:
                    raise _review_storage_failure(error) from None

    @staticmethod
    def _require_practice_members(connection, practice):
        scopes = set(
            connection.execute(
                """SELECT owner_id,workspace_id FROM study_review_items
                   WHERE json_extract(source,'$.kind')='practice'
                   UNION SELECT owner_id,workspace_id FROM study_review_check_outcomes"""
            )
        )
        if not scopes <= practice.keys():
            raise StudyReviewMaintenanceError("participant_unavailable")

    @classmethod
    def _activate(cls, directory, practice, clock, before_commit):
        path, legacy = directory / _REVIEW_FILE, directory / _LEGACY_REVIEW_FILE
        if not legacy.is_file() or any(is_indirect_review_path(p) for p in (path, legacy)):
            raise StudyReviewConflict("Unsafe study review activation paths")
        for member in (path, legacy):
            if not member.exists():
                continue
            if not member.is_file() or member.stat().st_nlink != 1:
                raise StudyReviewConflict("Unsafe study review activation paths")
        if not path.exists():
            with closing(sqlite3.connect(legacy.as_uri() + "?mode=ro", uri=True)) as proof:
                if cls._classify(proof) != "v3":
                    raise StudyReviewConflict("Study review activation requires a stopped v3 store")
                cls._require_practice_members(proof, practice)
            try:
                descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            except FileExistsError:
                raise StudyReviewConflict("Canonical store appeared during activation") from None
            os.close(descriptor)
        with closing(
            sqlite3.connect(legacy.as_uri() + "?mode=rw", uri=True, isolation_level=None, timeout=0)
        ) as connection:
            connection.execute("ATTACH DATABASE ? AS canonical", (path.as_uri() + "?mode=rw",))
            receipt = cls._activation(connection, "canonical")
            if receipt is not None:
                cls._check_seal(connection, receipt)
                return receipt
            if (
                connection.execute("SELECT name FROM canonical.sqlite_schema").fetchone()
                or connection.execute("PRAGMA canonical.application_id").fetchone() != (0,)
                or connection.execute("PRAGMA canonical.user_version").fetchone() != (0,)
                or cls._classify(connection) != "v3"
            ):
                raise StudyReviewConflict(
                    "Study review activation requires a stopped v3 store and empty canonical store"
                )
            # SQLite uses a super-journal for this transaction. WAL cannot commit
            # the two attached files atomically if the process dies.
            for schema in ("main", "canonical"):
                mode = connection.execute(f"PRAGMA {schema}.journal_mode=DELETE").fetchone()
                if mode != ("delete",):
                    raise StudyReviewConflict("Study review activation requires rollback journals")
                connection.execute(f"PRAGMA {schema}.synchronous=FULL")
                connection.execute(f"PRAGMA {schema}.secure_delete=ON")
            connection.execute("BEGIN EXCLUSIVE")
            try:
                cls._require_practice_members(connection, practice)
                receipt = cls._fold(connection, path, clock)
                if before_commit is not None:
                    before_commit()
                connection.commit()
            except BaseException:
                connection.rollback()
                raise
        return receipt

    @classmethod
    def _fold(cls, connection, path, clock):
        for statement in _REVIEW_SCHEMA:
            # Both stores have the same table names. Qualify DDL with the
            # destination so references inside its schema stay local.
            parts = statement.split(maxsplit=3 if statement.startswith("CREATE UNIQUE") else 2)
            *prefix, name_and_rest = parts
            connection.execute(" ".join((*prefix, f"canonical.{name_and_rest}")))
        catalog = "SELECT type,name FROM {}.sqlite_schema WHERE name NOT LIKE 'sqlite_%'"
        source = set(connection.execute(catalog.format("main")))
        target = set(connection.execute(catalog.format("canonical")))
        if source != target or connection.execute("PRAGMA main.quick_check").fetchall() != [
            ("ok",)
        ]:
            raise StudyReviewConflict("Legacy review schema is incomplete or unknown")
        counts = {}
        tables = sorted(name for kind, name in target if kind == "table")
        for table in tables:
            source_columns = [
                row[1] for row in connection.execute(f"PRAGMA main.table_info({table})")
            ]
            dest_columns = [
                row[1] for row in connection.execute(f"PRAGMA canonical.table_info({table})")
            ]
            if source_columns != dest_columns:
                raise StudyReviewConflict("Legacy review columns are incomplete or unknown")
            if table == "study_review_incarnations":
                # The INTEGER PRIMARY KEY is already the rowid.
                counts[table] = connection.execute(
                    f"INSERT INTO canonical.{table} SELECT * FROM main.{table}"
                ).rowcount
            else:
                counts[table] = connection.execute(
                    f"INSERT INTO canonical.{table}(rowid,{','.join(dest_columns)}) "
                    f"SELECT rowid,* FROM main.{table}"
                ).rowcount
        if connection.execute("PRAGMA canonical.foreign_key_check").fetchone():
            raise StudyReviewConflict("Imported review references do not match")

        generation = uuid4().hex
        # Column names are used by the shared epoch transition; temporary views
        # are unnecessary after removing the moved legacy tables.
        for table in tables:
            connection.execute(f"DROP TABLE main.{table}")
        connection.execute(
            "CREATE TABLE main.canonical_review_seal (generation TEXT PRIMARY KEY) STRICT"
        )
        connection.execute("INSERT INTO main.canonical_review_seal VALUES (?)", (generation,))
        connection.execute(f"PRAGMA main.user_version={_REVIEW_SEALED_VERSION}")
        connection.row_factory = sqlite3.Row
        epoch, *_ = cls(path, generation, clock=clock)._start_incarnation(connection, clock())
        connection.execute(
            _REVIEW_ACTIVATION.replace("CREATE TABLE ", "CREATE TABLE canonical.", 1)
        )
        connection.execute(
            "INSERT INTO canonical.study_review_activation VALUES (?,?,?)",
            (generation, epoch, json.dumps(counts, sort_keys=True)),
        )
        connection.execute(f"PRAGMA canonical.application_id={_REVIEW_APPLICATION_ID}")
        connection.execute("PRAGMA canonical.user_version=1")
        return StudyReviewActivation(generation, epoch, tuple(sorted(counts.items())))

    def restore_snapshot(self):
        """Read every retained review and native link from a stopped generation."""
        with self._transaction(write=False) as connection:
            if [row[0] for row in connection.execute("PRAGMA quick_check")] != ["ok"] or (
                connection.execute("PRAGMA foreign_key_check").fetchone()
            ):
                raise StudyReviewConflict("Study review restore integrity check failed")
            return {
                "epoch": connection.execute(
                    "SELECT max(incarnation) FROM study_review_incarnations"
                ).fetchone()[0],
                "revisions": [
                    dict(row)
                    for row in connection.execute(
                        """SELECT i.owner_id, i.workspace_id, i.source, i.retired_at AS item_retired_at,
                              r.id, r.revision, r.status, r.stop_target, r.retired_at, r.result
                       FROM study_review_items i JOIN study_review_revisions r USING (id)
                       ORDER BY i.id, r.revision"""
                    )
                ],
                "commands": set(
                    map(
                        tuple,
                        connection.execute(
                            """SELECT owner_id, workspace_id, command_id, fingerprint, id, revision,
                              action, created_at FROM study_review_receipts"""
                        ),
                    )
                ),
                "usage": set(
                    map(
                        tuple,
                        connection.execute(
                            """SELECT i.owner_id, u.* FROM study_review_usage u
                       JOIN study_review_attempts a USING (lease_id)
                       JOIN study_review_items i ON i.id=a.id"""
                        ),
                    )
                ),
                "links": [
                    dict(row)
                    for row in connection.execute(
                        """SELECT * FROM study_review_check_outcomes
                       ORDER BY created_at,id,revision"""
                    )
                ],
            }

    def fence_staged_restore(self, cancelled, cancellations, allowed, *, now, prior_epoch):
        """Rotate a private copy only, after its evidence and current authority are checked."""
        legacy = self.path.with_name(_LEGACY_REVIEW_FILE)
        with closing(self._connect_transaction()) as connection:
            connection.execute("ATTACH DATABASE ? AS seal", (legacy.as_uri() + "?mode=rw",))
            for schema in ("main", "seal"):
                if connection.execute(f"PRAGMA {schema}.journal_mode=DELETE").fetchone() != (
                    "delete",
                ):
                    raise StudyReviewConflict("Study review restore requires rollback journals")
                connection.execute(f"PRAGMA {schema}.synchronous=FULL")
                connection.execute(f"PRAGMA {schema}.secure_delete=ON")
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("BEGIN EXCLUSIVE")
            try:
                self._assert_generation(connection)
                connection.row_factory = sqlite3.Row
                connection.executemany(
                    """INSERT INTO study_review_receipts
                       (owner_id,workspace_id,command_id,fingerprint,id,revision,action,created_at)
                       VALUES (?,?,?,?,?,?,?,?)""",
                    cancellations,
                )
                epoch, *_ = self._start_incarnation(connection, now, prior_epoch=prior_epoch)
                queued = connection.execute(
                    """SELECT i.owner_id,i.workspace_id,r.id,r.revision,r.lease_id
                       FROM study_review_revisions r JOIN study_review_items i USING (id)
                       WHERE r.retired_at IS NULL AND i.retired_at IS NULL
                       AND (
                           r.status IN ('queued','working','stopping','stop_not_confirmed')
                           OR (r.id,r.revision) IN (
                               SELECT json_extract(value,'$[0]'),json_extract(value,'$[1]')
                               FROM json_each(?)
                           )
                       )""",
                    (json.dumps(sorted(cancelled)),),
                )
                for row in queued.fetchall():
                    if (row["id"], row["revision"]) in cancelled:
                        self._fence(connection, row, now, "cancelled")
                    elif (row["owner_id"], row["workspace_id"]) not in allowed:
                        self._fence(connection, row, now, "blocked")
                    else:
                        # Only a new explicit command can resume restored model work.
                        self._fence(connection, row, now, "cancelled")
                generation = uuid4().hex
                connection.execute(
                    "UPDATE study_review_activation SET generation=?,owner_epoch=?",
                    (generation, epoch),
                )
                connection.execute(
                    "UPDATE seal.canonical_review_seal SET generation=?", (generation,)
                )
                connection.commit()
                return generation, epoch
            except BaseException:
                connection.rollback()
                raise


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
    # Separate LeaseTable keys; old planning lease APIs never see these triples.
    closed_preparations: frozenset = frozenset()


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
_MEMORY_INSPECTION_ID = 0x41564E37

_META_SQL = """CREATE TABLE store_meta (
    singleton INTEGER PRIMARY KEY CHECK(singleton=1), schema_version INTEGER NOT NULL,
    store_id TEXT NOT NULL, instance_id TEXT NOT NULL, store_epoch TEXT NOT NULL,
    owner_incarnation TEXT NOT NULL, initialized INTEGER NOT NULL CHECK(initialized IN (0,1)),
    created_at TEXT NOT NULL) STRICT"""


def _tracking_statements():
    """Level 1 (Slice 1 tracking), verbatim."""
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
    return statements


def _levels():
    """The ordered registry of additive schema steps: (step, anchor) per level.

    A store is created at one level and never upgraded; each level extends the
    previous one strictly by its own step, whose anchor (if any) is written in
    the store's first transaction together with its pinned configuration.
    """
    return (
        (_tracking_statements, None),  # 1: marker
        (_handoff_statements, _registration_statements),  # 2: handoff registration
        (_accounting_statements, _accounting_anchor_statements),  # 3: accounting file
        (_effect_statements, _effect_anchor_statements),  # 4: exact-action fake effects
        (u2_statements, u2_anchor_statements),
        (occurrence_statements, occurrence_anchor_statements),
        (memory_statements, memory_anchor_statements),
        (computer_statements, computer_anchor_statements),
        (session_control_statements, None),
    )


def _level_steps(level):
    steps = _levels()
    if type(level) is not int or not 1 <= level <= len(steps):
        raise ValueError("unknown schema level")
    return steps[:level]


def _schema_statements(level=1):
    result = []
    for step, _ in _level_steps(level):
        if level >= 5 and step is _effect_statements:
            result.extend(step(u2=True, computer=level >= 8))
        elif level >= 9 and step is computer_statements:
            result.extend(step(session_control=True))
        elif level >= 6 and step is u2_statements:
            result.extend(step(occurrences=True))
        else:
            result.extend(step())
    return result


def _anchor_statements(level):
    return [statement for _, anchor in _level_steps(level) if anchor for statement in anchor()]


_IMMUTABLE = "BEGIN SELECT RAISE(ABORT, 'immutable'); END"
_BASES = "'worker_released','lease_expired_fenced','owner_restart','owner_control','proposal_rejected','account_access_lost'"
_ASSIGNMENT_COLUMNS = (
    "account_id",
    "workspace_id",
    "responsibility_id",
    "scope_version",
    "assignment_id",
    "status",
    "blocked_reason",
    "fence",
    "attempt_count",
    "handoff_version",
)
_ATTEMPT_COLUMNS = (
    "account_id",
    "workspace_id",
    "responsibility_id",
    "scope_version",
    "assignment_id",
    "attempt_no",
    "worker_id",
    "instance_id",
    "owner_incarnation",
    "parent_record_version",
    "parent_control_version",
    "fence",
    "status",
    "close_basis",
    "command_count",
    "renew_count",
    "discovery_calls",
    "checkpoint_count",
    "checkpoint_bytes",
    "opened_at",
    "last_contact_at",
    "closed_at",
)
# Fixed budget charge per handoff record row (above its stored row and index
# size), so rows without payload still spend the handoff budget (review I1).
_HANDOFF_ROW_BYTES = 256
_HANDOFF_RECORDS = (
    "worker_instances",
    "planning_assignments",
    "planning_attempts",
    "planning_checkpoints",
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
        for name in (
            "command_count",
            "renew_count",
            "discovery_calls",
            "checkpoint_count",
            "checkpoint_bytes",
        )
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


# Level 3: whole-parent accounting (Slice 3 design §9). `A` is an attempt's identity.
_EXACT = f"BETWEEN 1 AND {MAX_EXACT_AMOUNT}"
_REPORTED = f"BETWEEN 0 AND {MAX_EXACT_AMOUNT}"
_A = f"{_KEY},scope_version,assignment_id,attempt_no"
_OWNER_CLOSED = "'lease_expired_fenced','account_access_lost','owner_control','owner_restart'"
_ACCOUNTING_RECORDS = (
    "parent_allowances",
    "accounting_reservations",
    "accounting_legs",
    "fixture_reports",
    "accounting_settlements",
    "accounting_late_evidence",
    "accounting_overruns",
)


def _accounting_anchor_statements():
    # Part of a level 3 store's identity anchor, beside the registration.
    pins = ", ".join(
        f"{name} INTEGER NOT NULL CHECK({name} {_EXACT})"
        for name in (
            "parent_attempts",
            "parent_checkpoint_bytes",
            "parent_fixture_units",
            "parent_recovery_reserve",
        )
    )
    return [
        f"""CREATE TABLE accounting_binding (singleton INTEGER PRIMARY KEY CHECK(singleton=1),
        accounting_digest TEXT NOT NULL CHECK(length(accounting_digest)=64),
        registration_digest TEXT NOT NULL CHECK(length(registration_digest)=64), {pins},
        attempt_attempts INTEGER NOT NULL CHECK(attempt_attempts=1),
        attempt_checkpoint_bytes INTEGER NOT NULL CHECK(attempt_checkpoint_bytes {_EXACT}),
        attempt_fixture_units INTEGER NOT NULL CHECK(attempt_fixture_units {_EXACT}),
        payers_json TEXT NOT NULL, recorded_at TEXT NOT NULL,
        CHECK(parent_recovery_reserve<parent_fixture_units),
        CHECK(attempt_attempts<=parent_attempts AND attempt_checkpoint_bytes<=parent_checkpoint_bytes
        AND attempt_fixture_units<=parent_fixture_units-parent_recovery_reserve)) STRICT""",
        *_no_change("accounting_binding"),
    ]


def _aggregate_rule(table, owner_observed, settled=()):
    """Design §9 aggregate rule: worker-reported amounts fall only with evidence,
    owner-observed ones only with a settlement; settled amounts and counters never fall."""
    total = "fixture_units_settled+fixture_units_reserved+fixture_units_unknown"
    counted = ("overrun_count", "settlements", "worker_closed_settlements", "late_evidence_count")
    rule = " AND ".join(
        [
            *(f"NEW.{name}>=OLD.{name}" for name in ("fixture_units_settled", *settled)),
            "(NEW.fixture_units_unknown>=OLD.fixture_units_unknown OR NEW.late_evidence_count=OLD.late_evidence_count+1)",
            f"(NEW.{total.replace('+', '+NEW.')}>=OLD.{total.replace('+', '+OLD.')} OR NEW.worker_closed_settlements=OLD.worker_closed_settlements+1 OR NEW.late_evidence_count=OLD.late_evidence_count+1)",
            *(f"NEW.{name}>=OLD.{name}" for name in counted),
            "NEW.revision>OLD.revision",
            *(f"({decrease} OR NEW.settlements=OLD.settlements+1)" for decrease in owner_observed),
        ]
    )
    return (
        f"CREATE TRIGGER {table}_aggregates BEFORE UPDATE ON {table} WHEN NOT ({rule}) {_IMMUTABLE}"
    )


def _accounting_statements():
    prefix = "account_id TEXT NOT NULL, workspace_id TEXT NOT NULL, responsibility_id TEXT NOT NULL"
    attempt = f"{prefix}, scope_version INTEGER NOT NULL CHECK(scope_version {_RANGE}), assignment_id TEXT NOT NULL, attempt_no INTEGER NOT NULL CHECK(attempt_no {_RANGE})"
    reservation = f"FOREIGN KEY({_A}) REFERENCES accounting_reservations({_A})"

    def nonnegative(*names):
        return ", ".join(f"{name} INTEGER NOT NULL CHECK({name} {_NONNEGATIVE})" for name in names)

    counts = ("overrun_count", "settlements", "worker_closed_settlements", "late_evidence_count")
    fixture_total = "fixture_units_settled+fixture_units_reserved+fixture_units_unknown"
    return [
        *_accounting_anchor_statements(),
        f"""CREATE TABLE accounting_payers (payer_id TEXT NOT NULL PRIMARY KEY,
        open_attempts_ceiling INTEGER NOT NULL CHECK(open_attempts_ceiling {_EXACT}),
        fixture_units_ceiling INTEGER NOT NULL CHECK(fixture_units_ceiling {_EXACT}),
        {nonnegative("open_attempts_in_use", "fixture_units_settled", "fixture_units_reserved", "fixture_units_unknown", *counts)},
        fixture_units_overrun INTEGER NOT NULL CHECK(fixture_units_overrun {_NONNEGATIVE}),
        revision INTEGER NOT NULL CHECK(revision {_RANGE}),
        CHECK(open_attempts_in_use<=open_attempts_ceiling),
        CHECK(fixture_units_overrun<={fixture_total}),
        CHECK({fixture_total}-fixture_units_overrun<=fixture_units_ceiling)) STRICT""",
        f"CREATE TRIGGER accounting_payers_pins_immutable BEFORE UPDATE OF payer_id,open_attempts_ceiling,fixture_units_ceiling ON accounting_payers {_IMMUTABLE}",
        _aggregate_rule(
            "accounting_payers",
            ("NEW.open_attempts_in_use>=OLD.open_attempts_in_use",),
            ("fixture_units_overrun",),
        ),
        f"CREATE TRIGGER accounting_payers_no_delete BEFORE DELETE ON accounting_payers {_IMMUTABLE}",
        """CREATE TABLE accounting_payer_members (payer_id TEXT NOT NULL, account_id TEXT NOT NULL,
        PRIMARY KEY(payer_id,account_id), FOREIGN KEY(payer_id) REFERENCES accounting_payers(payer_id)) STRICT""",
        *_no_change("accounting_payer_members"),
        f"""CREATE TABLE parent_allowances ({prefix},
        attempts_allowance INTEGER NOT NULL CHECK(attempts_allowance {_EXACT}),
        checkpoint_bytes_allowance INTEGER NOT NULL CHECK(checkpoint_bytes_allowance {_EXACT}),
        fixture_units_allowance INTEGER NOT NULL CHECK(fixture_units_allowance {_EXACT}),
        fixture_units_recovery_reserve INTEGER NOT NULL CHECK(fixture_units_recovery_reserve {_EXACT}),
        {nonnegative("attempts_settled", "attempts_reserved", "checkpoint_bytes_settled", "checkpoint_bytes_reserved", "fixture_units_settled", "fixture_units_reserved", "fixture_units_unknown", *counts)},
        revision INTEGER NOT NULL CHECK(revision {_RANGE}),
        created_command_id TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
        CHECK(fixture_units_recovery_reserve<fixture_units_allowance),
        CHECK(attempts_settled+attempts_reserved<=attempts_allowance),
        CHECK(checkpoint_bytes_settled+checkpoint_bytes_reserved<=checkpoint_bytes_allowance),
        CHECK(overrun_count>0 OR {fixture_total}<=fixture_units_allowance-fixture_units_recovery_reserve),
        PRIMARY KEY({_KEY}), FOREIGN KEY({_KEY}) REFERENCES {_PARENT}) STRICT""",
        f"CREATE TRIGGER parent_allowances_pins_immutable BEFORE UPDATE OF account_id,workspace_id,responsibility_id,attempts_allowance,checkpoint_bytes_allowance,fixture_units_allowance,fixture_units_recovery_reserve,created_command_id,created_at ON parent_allowances {_IMMUTABLE}",
        _aggregate_rule(
            "parent_allowances",
            (
                "NEW.attempts_reserved>=OLD.attempts_reserved",
                "NEW.checkpoint_bytes_settled+NEW.checkpoint_bytes_reserved>=OLD.checkpoint_bytes_settled+OLD.checkpoint_bytes_reserved",
            ),
            ("attempts_settled", "checkpoint_bytes_settled"),
        ),
        f"CREATE TRIGGER parent_allowances_no_delete BEFORE DELETE ON parent_allowances {_IMMUTABLE}",
        f"""CREATE TABLE accounting_reservations ({attempt}, payer_id TEXT NOT NULL,
        grant_leg TEXT NOT NULL CHECK(grant_leg='not_applicable'),
        accounting_digest TEXT NOT NULL CHECK(length(accounting_digest)=64),
        state TEXT NOT NULL CHECK(state IN ('open','settled')), opened_at TEXT NOT NULL, settled_at TEXT,
        CHECK((state='open') = (settled_at IS NULL)),
        PRIMARY KEY({_A}), FOREIGN KEY({_A}) REFERENCES planning_attempts({_A}),
        FOREIGN KEY(payer_id) REFERENCES accounting_payers(payer_id)) STRICT""",
        f"CREATE TRIGGER accounting_reservations_pins_immutable BEFORE UPDATE OF {_A},payer_id,grant_leg,accounting_digest,opened_at ON accounting_reservations {_IMMUTABLE}",
        f"CREATE TRIGGER accounting_reservations_settled_final BEFORE UPDATE ON accounting_reservations WHEN OLD.state='settled' OR NEW.state<>'settled' {_IMMUTABLE}",
        f"CREATE TRIGGER accounting_reservations_no_delete BEFORE DELETE ON accounting_reservations {_IMMUTABLE}",
        f"""CREATE TABLE accounting_legs ({attempt},
        unit TEXT NOT NULL CHECK(unit IN ('attempts','checkpoint_bytes','fixture_units','open_attempts')),
        observation TEXT NOT NULL CHECK(observation IN ('owner_observed','worker_reported')),
        charges_parent INTEGER NOT NULL CHECK(charges_parent IN (0,1)),
        charges_payer INTEGER NOT NULL CHECK(charges_payer IN (0,1)),
        reserved INTEGER NOT NULL CHECK(reserved {_RANGE}),
        {nonnegative("consumed", "settled", "held_unknown", "released")},
        late_evidenced INTEGER NOT NULL CHECK(late_evidenced IN (0,1)),
        state TEXT NOT NULL CHECK(state IN ('reserved','settled')),
        CHECK((unit='fixture_units') = (observation='worker_reported')),
        CHECK(charges_parent=(unit<>'open_attempts') AND charges_payer=(unit IN ('fixture_units','open_attempts'))),
        CHECK((state='reserved' AND settled=0 AND held_unknown=0 AND released=0 AND late_evidenced=0)
        OR (state='settled' AND settled=consumed AND settled+held_unknown+released=max(reserved,consumed))),
        CHECK(observation='worker_reported' OR (held_unknown=0 AND late_evidenced=0)),
        CHECK(late_evidenced=0 OR held_unknown=0),
        CHECK(unit<>'attempts' OR consumed=1), CHECK(unit<>'open_attempts' OR consumed=0),
        PRIMARY KEY({_A},unit), {reservation}) STRICT""",
        f"""CREATE TABLE fixture_reports ({attempt}, report_no INTEGER NOT NULL CHECK(report_no {_RANGE}),
        reported INTEGER NOT NULL CHECK(reported {_REPORTED}),
        operation TEXT NOT NULL CHECK(operation IN ('checkpoint','propose_plan','release')),
        applied INTEGER NOT NULL CHECK(applied IN (0,1)), command_id TEXT NOT NULL, recorded_at TEXT NOT NULL,
        PRIMARY KEY({_A},report_no), {reservation}) STRICT""",
        *_no_change("fixture_reports"),
        f"""CREATE TABLE accounting_settlements ({attempt}, close_basis TEXT CHECK(close_basis IN ({_BASES})),
        evidence TEXT NOT NULL CHECK(evidence IN ('worker_closed','owner_closed')), settled_at TEXT NOT NULL,
        CHECK((evidence='owner_closed') = coalesce(close_basis IN ({_OWNER_CLOSED}),0)),
        PRIMARY KEY({_A}), {reservation}) STRICT""",
        *_no_change("accounting_settlements"),
        f"""CREATE TABLE accounting_late_evidence ({attempt}, worker_id TEXT NOT NULL, instance_id TEXT NOT NULL,
        reported INTEGER NOT NULL CHECK(reported {_REPORTED}), kind TEXT NOT NULL CHECK(kind IN ('evidence','overrun')),
        released INTEGER NOT NULL CHECK(released {_NONNEGATIVE}), command_id TEXT NOT NULL, recorded_at TEXT NOT NULL,
        CHECK(kind='evidence' OR released=0), PRIMARY KEY({_A}), {reservation}) STRICT""",
        *_no_change("accounting_late_evidence"),
        f"""CREATE TABLE accounting_overruns ({attempt}, unit TEXT NOT NULL CHECK(unit='fixture_units'),
        reserved INTEGER NOT NULL CHECK(reserved {_RANGE}), reported INTEGER NOT NULL CHECK(reported {_REPORTED}),
        in_arithmetic INTEGER NOT NULL CHECK(in_arithmetic IN (0,1)), command_id TEXT NOT NULL, recorded_at TEXT NOT NULL,
        CHECK(reported>reserved), PRIMARY KEY({_A},unit), {reservation}) STRICT""",
        *_no_change("accounting_overruns"),
        # Legs: identity and reservation fixed; consumed only rises; a settled leg
        # changes once more only by late evidence whose row was inserted first.
        f"CREATE TRIGGER accounting_legs_pins_immutable BEFORE UPDATE OF {_A},unit,observation,charges_parent,charges_payer,reserved ON accounting_legs {_IMMUTABLE}",
        f"CREATE TRIGGER accounting_legs_consumed_monotonic BEFORE UPDATE ON accounting_legs WHEN NEW.consumed<OLD.consumed {_IMMUTABLE}",
        f"""CREATE TRIGGER accounting_legs_settled_final BEFORE UPDATE ON accounting_legs WHEN OLD.state='settled'
        AND NOT (NEW.state='settled' AND OLD.late_evidenced=0 AND NEW.late_evidenced=1 AND OLD.held_unknown>0
        AND NEW.held_unknown=0 AND NEW.consumed>=OLD.consumed AND EXISTS (SELECT 1 FROM accounting_late_evidence e
        WHERE e.assignment_id=OLD.assignment_id AND e.attempt_no=OLD.attempt_no)) {_IMMUTABLE}""",
        f"CREATE TRIGGER accounting_legs_no_delete BEFORE DELETE ON accounting_legs {_IMMUTABLE}",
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
        accounting=None,
        effects=None,
        u2=None,
        occurrences=None,
        occurrence_clock=None,
        memory=None,
        computer=None,
        range_limit: int = MAX_INTEGER,
    ) -> SQLiteLedger:
        """`handoff` (a validated HandoffRegistration) selects schema level 2;
        `handoff` and `accounting` (a validated binding with `digest` and
        `terms`, an AccountingTerms) select level 3.

        The level is fixed in store_meta at creation; each level refuses to
        open as another. No secret is passed to or stored by the ledger.
        `range_limit` bounds every accounting aggregate; only tests lower it.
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
        if accounting is not None:
            if handoff is None:
                raise LedgerError("accounting_requires_handoff")
            terms = getattr(accounting, "terms", None)
            if not isinstance(terms, acc.AccountingTerms) or not (
                isinstance(accounting.digest, str)
                and re.fullmatch(r"[0-9a-f]{64}", accounting.digest)
            ):
                raise ValueError("validated accounting binding required")
            if (terms.store_id, terms.instance_id, terms.registration_digest) != (
                store_id,
                authority.instance_id,
                handoff.digest,
            ):
                raise LedgerError("accounting_binding_mismatch")
        if effects is not None:
            if accounting is None:
                raise LedgerError("effects_requires_accounting")
            if not isinstance(effects, EffectsBinding):
                raise ValueError("validated effects binding required")
            if (effects.store_id, effects.instance_id, effects.accounting_digest) != (
                store_id,
                authority.instance_id,
                accounting.digest,
            ):
                raise LedgerError("effects_binding_mismatch")
        if u2 is not None:
            if effects is None:
                raise LedgerError("u2_requires_effects")
            if not isinstance(u2, U2Binding) or (
                u2.store_id,
                u2.instance_id,
                u2.effects_digest,
            ) != (
                store_id,
                authority.instance_id,
                effects.digest,
            ):
                raise LedgerError("u2_binding_mismatch")
        if occurrences is not None:
            if u2 is None:
                raise LedgerError("occurrences_require_u2")
            if (
                not isinstance(occurrences, OccurrenceBinding)
                or (occurrences.store_id, occurrences.instance_id, occurrences.u2_digest)
                != (store_id, authority.instance_id, u2.digest)
                or accounting.terms.parent.attempts != N6_PARENT_ATTEMPTS_LIMIT
            ):
                raise LedgerError("occurrence_binding_mismatch")
            if not callable(occurrence_clock):
                raise LedgerError("occurrence_clock_unavailable")
        if memory is not None:
            if occurrences is None:
                raise LedgerError("memory_requires_occurrences")
            if not isinstance(memory, MemoryBinding) or (
                memory.store_id,
                memory.instance_id,
                memory.occurrence_digest,
            ) != (
                store_id,
                authority.instance_id,
                occurrences.digest,
            ):
                raise LedgerError("memory_binding_mismatch")
        if computer is not None:
            if memory is None:
                raise LedgerError("computer_requires_memory")
            if not isinstance(computer, ComputerBinding) or (
                computer.store_id,
                computer.instance_id,
                computer.memory_digest,
            ) != (
                store_id,
                authority.instance_id,
                memory.digest,
            ):
                raise LedgerError("computer_binding_mismatch")
        if type(range_limit) is not int or not 1 <= range_limit <= MAX_INTEGER:
            raise ValueError("range limit must be a finite positive integer")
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
        self.handoff, self.accounting, self.range_limit = handoff, accounting, range_limit
        self.effects, self._effects = effects, None
        self.u2, self._u2 = u2, None
        self.occurrences, self._occurrences = occurrences, None
        self.memory, self._memory = memory, None
        self.computer, self._computer = computer, None
        self._occurrence_clock = occurrence_clock
        self.effect_report_limit = (
            min(range_limit, qualification_bound(limits.ledger_bytes))
            if effects is not None
            else None
        )
        self.terms = accounting.terms if accounting is not None else None
        self.schema_version = (
            9
            if computer is not None and computer.session_control
            else 8
            if computer is not None
            else 7
            if memory is not None
            else 6
            if occurrences is not None
            else 5
            if u2 is not None
            else 4
            if effects is not None
            else 3
            if accounting is not None
            else 2
            if handoff is not None
            else 1
        )
        # Worker envelopes and hello answer at the store level's protocol.
        self.worker_protocol = "1.1" if accounting is not None else "1.0"
        self._closed = False
        self._connection = None
        try:
            uri = path.absolute().as_uri() + ("?mode=rw" if existing else "?mode=rwc")
            self._connection = sqlite3.connect(
                uri, uri=True, isolation_level=None, check_same_thread=True, timeout=0
            )
            self._run("PRAGMA busy_timeout=0")
            self._run("PRAGMA foreign_keys=ON")
            if self._run("PRAGMA application_id") != [(0,)]:
                raise LedgerError("incompatible_schema")
            if memory is not None:
                self._run("PRAGMA secure_delete=ON")
            if existing:
                self._read_meta(allow_uninitialized=initialize)
            self._run("PRAGMA journal_mode=WAL")
            self._run("PRAGMA synchronous=FULL")
            self._run("PRAGMA wal_autocheckpoint=0")
            if effects is not None:
                page_size = self._run("PRAGMA page_size")[0][0]
                if (
                    limits.ledger_bytes % page_size
                    or self.effect_report_limit < effects.limits["dispatch_bytes"]
                ):
                    raise LedgerError("unsupported_storage_settings")
                maximum = limits.ledger_bytes // page_size
                if self._run(f"PRAGMA max_page_count={maximum}")[0][0] != maximum:
                    raise LedgerError("unsupported_storage_settings")
            self._settings()
            anchors = _anchor_statements(self.schema_version)
            schema = _schema_statements(self.schema_version)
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
                    for statement in anchors:
                        self._run(statement)
                    if handoff is not None:
                        self._run(
                            "INSERT INTO handoff_registration VALUES (1,?,?,?,?,?)",
                            (*self._registration_binding(), self._now()),
                        )
                    if accounting is not None:
                        self._run(
                            "INSERT INTO accounting_binding VALUES (1,?,?,?,?,?,?,?,?,?,?,?)",
                            (*self._accounting_binding(), self._now()),
                        )
                    if effects is not None:
                        self._run(
                            "INSERT INTO effects_binding VALUES (1,?,?,?,?,?,?,?,?,?,?,?)",
                            (*self._effects_binding(), self._now()),
                        )
                        self._run("INSERT INTO effect_runtime_meta VALUES (1,0,NULL,0)")
                    if u2 is not None:
                        self._run("INSERT INTO u2_binding VALUES (1,?)", (u2.digest,))
                    if occurrences is not None:
                        self._run("INSERT INTO n6_binding VALUES (1,?)", (occurrences.digest,))
                    if memory is not None:
                        self._run("INSERT INTO n7_binding VALUES (1,?)", (memory.digest,))
                    if computer is not None:
                        self._run("INSERT INTO n8_binding VALUES (1,?)", (computer.digest,))
            meta = self._read_meta(allow_uninitialized=initialize)
            if not meta[6]:
                if not initialize or read_only:
                    raise LedgerError("store_initialization_incomplete")
                anchored = frozenset(anchors)
                additions = [statement for statement in schema if statement not in anchored]
                with self._transaction(write=True):
                    self._verify_schema(anchors)
                    if handoff is not None:
                        self._verify_registration()
                    if accounting is not None:
                        self._verify_binding()
                    if effects is not None:
                        self._verify_effects_binding()
                    if u2 is not None:
                        self._verify_u2_binding()
                    if occurrences is not None:
                        self._verify_occurrence_binding()
                    if memory is not None:
                        self._verify_memory_binding()
                    if computer is not None:
                        self._verify_computer_binding()
                    for statement in additions:
                        self._run(statement)
                    self._run(f"PRAGMA user_version={self.schema_version}")
                    if handoff is not None:
                        self._run("INSERT INTO handoff_usage VALUES (1,0,0)")
                    if accounting is not None:
                        # Pinned payers and members: creation rows, not charged to handoff_usage.
                        for payer in self.terms.payers:
                            self._run(
                                "INSERT INTO accounting_payers VALUES (?,?,?,0,0,0,0,0,0,0,0,0,1)",
                                (
                                    payer.payer_id,
                                    payer.open_attempts_ceiling,
                                    payer.fixture_units_ceiling,
                                ),
                            )
                            for member in payer.member_account_ids:
                                self._run(
                                    "INSERT INTO accounting_payer_members VALUES (?,?)",
                                    (payer.payer_id, member),
                                )
                            if effects is not None:
                                self._run(
                                    "INSERT INTO effect_payer_partitions VALUES (?,8)",
                                    (payer.payer_id,),
                                )
                    self._run("UPDATE store_meta SET initialized=1 WHERE singleton=1")
                    self._verify_schema(schema)
            self._verify_schema(schema)
            if effects is not None:
                self._compose_effects()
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
                if accounting is not None:
                    self._verify_binding()
                    self._verify_accounting()
                if effects is not None:
                    self._verify_effects_binding()
                    self._effects.verify()
                if u2 is not None:
                    self._verify_u2_binding()
                    self._u2.verify()
                if occurrences is not None:
                    self._verify_occurrence_binding()
                    self._occurrences.verify()
                if memory is not None:
                    self._verify_memory_binding()
                    self._memory.verify()
                if computer is not None:
                    self._verify_computer_binding()
                    self._computer.verify()
            if not read_only or u2 is None:
                with self._transaction(write=True):
                    if u2 is not None:
                        self._window_open()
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
            if (
                not commit_attempted
                and isinstance(error, sqlite3.OperationalError)
                and getattr(error, "sqlite_errorcode", None) == sqlite3.SQLITE_INTERRUPT
                and time.monotonic() >= deadline
            ):
                raise LedgerError("transaction_deadline") from None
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
        if self.memory is not None:
            wanted["secure_delete"] = 1
        if self.effects is not None:
            page_size = self._run("PRAGMA page_size")[0][0]
            if self.limits.ledger_bytes % page_size:
                raise LedgerError("unsupported_storage_settings")
            wanted["max_page_count"] = self.limits.ledger_bytes // page_size
            if self._run("PRAGMA page_count")[0][0] > wanted["max_page_count"]:
                raise LedgerError("unsupported_storage_settings")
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

    def _verify_schema(self, statements):
        expected_objects = []
        for statement in (_META_SQL, *statements):
            match = re.match(r"CREATE (TABLE|TRIGGER|VIEW|UNIQUE INDEX|INDEX) (\w+)", statement)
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

    def _storage_capacity(self, *, reclaim=False):
        size = self.path.stat().st_size
        if (
            size > self.limits.ledger_bytes
            or (size == self.limits.ledger_bytes and not reclaim)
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
            closed_preparations = frozenset()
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
                        (account, workspace, parent),
                        current,
                        plan,
                        operation.operation,
                        command.command_id,
                        stamp,
                    )
                if self._effects is not None:
                    closed_preparations = self._effects.control(
                        (account, workspace, parent),
                        operation.operation,
                        stamp,
                    )
                if self._u2 is not None:
                    self._u2.control((account, workspace, parent), current, operation.operation)
                if self._occurrences is not None:
                    self._occurrences.control(
                        (account, workspace, parent), current, operation.operation
                    )
                if self._computer is not None:
                    self._computer.parent_control(
                        (account, workspace, parent), current, operation.operation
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
            return ExecutionOutcome(result, False, closed_attempts, closed_preparations)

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
            result = ChangeBatch(
                events=tuple(events),
                head_seq=head,
                has_more=last < head,
                next_cursor=self._cursor(actor, last),
            )
            if self._computer is not None:
                result._computer_revision = self._run(
                    "SELECT coalesce(sum(revision),0) FROM n8_runs WHERE account_id=? AND workspace_id=?",
                    (actor.principal_id, actor.workspace_id),
                )[0][0]
            if self._memory is not None:
                result._artifact_access_revision = self._run(
                    "SELECT count(*) FROM n7_withdrawals WHERE account_id=? AND workspace_id=?",
                    (actor.principal_id, actor.workspace_id),
                )[0][0]
            return result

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
        tables = (
            _HANDOFF_RECORDS
            + (_ACCOUNTING_RECORDS if self.accounting is not None else ())
            + (EFFECT_RECORDS if self.effects is not None else ())
            + (U2_RECORDS if self.u2 is not None else ())
            + (N6_RECORDS if self.occurrences is not None else ())
        )
        recorded = " + ".join(f"(SELECT count(*) FROM {table})" for table in tables)
        effect_payload = (
            ""
            if self.effects is None
            else "".join(
                f"-(SELECT coalesce(sum(length(CAST({column} AS BLOB))),0) FROM {table})"
                for table, column in EFFECT_PAYLOADS.items()
            )
        )
        if self.u2 is not None:
            effect_payload += "".join(
                f"-(SELECT coalesce(sum(length({column})),0) FROM {table})"
                for table, column in U2_PAYLOADS
            )
        if self.occurrences is not None:
            effect_payload += "".join(
                f"-(SELECT coalesce(sum(length(CAST({column} AS BLOB))),0) FROM {table})"
                for table, column in N6_PAYLOADS
            )
        checks = (
            "SELECT count(*) FROM scope_versions s LEFT JOIN planning_assignments a ON a.account_id=s.account_id AND a.workspace_id=s.workspace_id AND a.responsibility_id=s.responsibility_id AND a.scope_version=s.scope_version WHERE a.assignment_id IS NULL",
            "SELECT (SELECT count(*) FROM planning_assignments)-(SELECT count(*) FROM scope_versions)",
            f"SELECT count(*) FROM planning_assignments a WHERE attempt_count<>(SELECT count(*) {attempts}) OR (status='active')<>(SELECT count(*) {attempts} AND t.status='open') OR fence<attempt_count+(SELECT count(*) {attempts} AND t.close_basis IS NOT NULL)",
            f"SELECT count(*) FROM planning_assignments a WHERE (status='awaiting_result_validation' AND NOT {proposal}) OR (status NOT IN ('awaiting_result_validation','cancelled') AND {proposal})",
            f"SELECT count(*) FROM planning_attempts t WHERE checkpoint_count<>(SELECT count(*) {checkpoints}) OR checkpoint_count<>coalesce((SELECT max(seq) {checkpoints}),0) OR (checkpoint_count>0 AND (SELECT min(seq) {checkpoints})<>1) OR checkpoint_bytes<>(SELECT coalesce(sum(payload_bytes),0) {checkpoints})",
            "SELECT count(*) FROM planning_checkpoints WHERE payload_bytes<>length(CAST(payload_json AS BLOB))",
            "SELECT (SELECT payload_bytes FROM handoff_usage)-(SELECT coalesce(sum(length(CAST(payload_json AS BLOB))),0) FROM planning_checkpoints)-(SELECT coalesce(sum(length(CAST(result_json AS BLOB))),0) FROM worker_receipts)"
            + effect_payload,
            f"SELECT (SELECT row_count FROM handoff_usage)-({recorded})",
            "SELECT count(*)-1 FROM handoff_usage",
        )
        if any(self._run(query)[0][0] != 0 for query in checks):
            raise LedgerError("incompatible_stored_context")

    # Whole-parent accounting (schema level 3, Slice 3 design §5-§9).

    def _accounting_binding(self):
        terms = self.terms
        payers = [
            {
                "payer_id": payer.payer_id,
                "member_account_ids": list(payer.member_account_ids),
                "ceilings": {
                    "open_attempts": payer.open_attempts_ceiling,
                    "fixture_units": payer.fixture_units_ceiling,
                },
            }
            for payer in terms.payers
        ]
        return (
            self.accounting.digest,
            terms.registration_digest,
            terms.parent.attempts,
            terms.parent.checkpoint_bytes,
            terms.parent.fixture_units,
            terms.parent.fixture_units_recovery_reserve,
            terms.attempt.attempts,
            terms.attempt.checkpoint_bytes,
            terms.attempt.fixture_units,
            canonical_json(payers).decode(),
        )

    def _verify_binding(self):
        rows = self._run(
            "SELECT accounting_digest,registration_digest,parent_attempts,parent_checkpoint_bytes,parent_fixture_units,parent_recovery_reserve,attempt_attempts,attempt_checkpoint_bytes,attempt_fixture_units,payers_json FROM accounting_binding"
        )
        if len(rows) != 1:
            raise LedgerError("incompatible_stored_context")
        if rows[0] != self._accounting_binding():
            raise LedgerError("accounting_binding_mismatch")

    def _reserved_by_unit(self):
        attempt = self.terms.attempt
        return {
            "attempts": attempt.attempts,
            "checkpoint_bytes": attempt.checkpoint_bytes,
            "fixture_units": attempt.fixture_units,
            "open_attempts": 1,
        }

    def _effects_binding(self):
        binding = self.effects
        return (
            binding.digest,
            binding.store_id,
            binding.instance_id,
            binding.accounting_digest,
            binding.receiver_id,
            binding.receiver_key_fingerprint,
            binding.catalogue_version,
            json.dumps(binding.preparer_worker_ids, separators=(",", ":")),
            json.dumps(
                [asdict(t) for t in binding.targets],
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
            ),
            json.dumps(dict(binding.limits), sort_keys=True, separators=(",", ":")),
        )

    def _verify_effects_binding(self):
        rows = self._run(
            "SELECT effects_digest,store_id,instance_id,accounting_digest,receiver_id,receiver_key_fingerprint,catalogue_version,worker_ids_json,targets_json,limits_json FROM effects_binding"
        )
        if rows != [self._effects_binding()]:
            raise LedgerError("effects_binding_mismatch")

    def _compose_effects(self):
        # Resolve callbacks dynamically: the ledger remains the sole SQL and
        # counted-insert owner, including fault/deadline handling.
        def run(query, parameters=()):
            return self._run(query, parameters)

        def insert(table, values, payload=None):
            return self._insert(table, values, payload)

        accounting = EffectAccounting(
            run=run,
            insert=insert,
            error=LedgerError,
            binding=self.effects,
            terms=self.terms,
            range_limit=self.effect_report_limit,
            u2=self.u2 is not None,
            computer=self.computer is not None,
        )
        self._effects = EffectStore(
            run=run,
            insert=insert,
            error=LedgerError,
            accounting=accounting,
            binding=self.effects,
            store_epoch=self.store_epoch,
            owner_incarnation=self.owner_incarnation,
            profile_expiry=self.authority.evaluation_expires_at,
            now=lambda: self._now(),
            current_parent=self._current,
            current_instance=self._current_instance,
            lease_ms=self.handoff.limits.lease_ms,
            history_max=self.limits.history_max,
            handoff_bytes=self.handoff.limits.handoff_bytes,
            receipt_rows=self.limits.receipt_rows,
            notice_refusal=self._occurrence_effect_refusal
            if self.occurrences is not None
            else None,
            notice_linked=self._occurrence_effect_linked if self.occurrences is not None else None,
        )
        if self.u2 is not None:
            self._u2 = U2Store(
                run=run,
                error=LedgerError,
                now=self._now,
                current=self._current,
                payer=lambda account_id: self._pinned_resolution(account_id).payer_id,
                accounting=accounting,
                binding=self.u2,
                incarnation=self.owner_incarnation,
                has_space=self._u2_space,
                evaluation_expires_at=self.authority.evaluation_expires_at,
                runtime=f"Python {platform.python_version()}; SQLite {sqlite3.sqlite_version}; store level {self.schema_version}",
                occurrence_authority=self._occurrence_work_refusal
                if self.occurrences is not None
                else None,
            )
        if self.occurrences is not None:
            self._occurrences = OccurrenceStore(
                run=run,
                error=LedgerError,
                now=self._now,
                clock=self._occurrence_clock,
                current=lambda key: self._current(*key),
                u2=self._u2,
                has_space=self._u2_space,
                binding=self.occurrences,
                fake_targets=self._occurrence_fake_targets,
                evaluation_expires_at=self.authority.evaluation_expires_at,
            )
        if self.memory is not None:
            self._memory = MemoryStore(
                run=run,
                error=LedgerError,
                current=self._current,
                now=lambda: self._now(),
                artifact=self._u2.artifact,
                evaluation_expires_at=self.authority.evaluation_expires_at,
            )
        if self.computer is not None:
            self._computer = ComputerStore(
                session_control=self.computer.session_control,
                run=run,
                error=LedgerError,
                current=self._current,
                now=self._now,
                accounting=accounting,
                payer=lambda uid: self._pinned_resolution(uid).payer_id,
                evaluation_expires_at=self.authority.evaluation_expires_at,
            )

    def _verify_accounting(self):
        """Recompute every accounting fact from the legs and rows (design §9).

        Open reservations on open attempts are accepted: an earlier
        incarnation's attempts settle at the restart closure, after open."""
        terms = self.terms

        def table(query, width):
            return {tuple(row[:width]): row[width:] for row in self._run(query)}

        members = {}
        for payer_id, account in self._run(
            "SELECT payer_id,account_id FROM accounting_payer_members"
        ):
            members.setdefault(account, []).append(payer_id)
        payer_rows = self._run(
            "SELECT payer_id,open_attempts_ceiling,fixture_units_ceiling FROM accounting_payers ORDER BY payer_id"
        )
        ok = [
            payer_rows
            == sorted(
                (p.payer_id, p.open_attempts_ceiling, p.fixture_units_ceiling) for p in terms.payers
            ),
            sorted((p, a) for a, ids in members.items() for p in ids)
            == sorted((p.payer_id, m) for p in terms.payers for m in p.member_account_ids),
        ]
        # Accounting evidence must have the original holder's matching durable receipt.
        # Totals alone cannot expose altered report operation/applied flags or forged evidence.
        for name in ("fixture_reports", "accounting_late_evidence", "accounting_overruns"):
            extra = (
                "e.operation<>w.operation OR e.applied<>(w.disposition='applied')"
                if name == "fixture_reports"
                else "w.disposition<>'rejected' OR w.operation NOT IN ('checkpoint','propose_plan','release')"
            )
            ok.append(
                self._run(
                    f"SELECT count(*) FROM {name} e JOIN planning_attempts a USING({_A}) "
                    "LEFT JOIN worker_receipts w ON w.worker_id=a.worker_id AND w.instance_id=a.instance_id "
                    "AND w.command_id=e.command_id AND w.assignment_id=a.assignment_id AND w.attempt_no=a.attempt_no "
                    f"WHERE w.command_id IS NULL OR {extra}"
                )[0][0]
                == 0
            )
        bad_overrun_closure = "a.status<>'failed' OR a.close_basis IS NOT 'proposal_rejected'"
        if self.effects is not None:
            bad_overrun_closure = (
                "(e.in_arithmetic=1 AND (a.status<>'failed' OR a.close_basis IS NOT 'proposal_rejected')) OR "
                "(e.in_arithmetic=0 AND (a.status<>CASE WHEN a.close_basis='owner_control' THEN 'cancelled' ELSE 'interrupted' END OR a.close_basis NOT IN ('owner_control','lease_expired_fenced','account_access_lost')))"
            )
            ok.append(
                self._run(
                    "SELECT count(*) FROM accounting_legs WHERE unit='fixture_units' AND consumed>?",
                    (self.effect_report_limit,),
                )[0][0]
                == 0
            )
        ok.append(
            self._run(
                f"SELECT count(*) FROM accounting_overruns e JOIN planning_attempts a USING({_A}) "
                f"LEFT JOIN accounting_late_evidence l USING({_A}) "
                "JOIN worker_receipts w ON w.worker_id=a.worker_id AND w.command_id=e.command_id "
                "WHERE a.status='open' OR (l.assignment_id IS NULL AND "
                f"({bad_overrun_closure} OR "
                "w.reason<>CASE WHEN e.in_arithmetic=1 THEN 'overrun_recorded' ELSE 'fixture_report_out_of_range' END)) "
                "OR (e.in_arithmetic=0 AND l.assignment_id IS NOT NULL)"
            )[0][0]
            == 0
        )
        attempts = table(
            "SELECT assignment_id,attempt_no,account_id,workspace_id,responsibility_id,status,close_basis,checkpoint_bytes,worker_id,instance_id FROM planning_attempts",
            2,
        )
        reservations = table(
            "SELECT assignment_id,attempt_no,payer_id,state,accounting_digest FROM accounting_reservations",
            2,
        )
        settlements = table(
            "SELECT assignment_id,attempt_no,close_basis,evidence FROM accounting_settlements", 2
        )
        late = table(
            "SELECT assignment_id,attempt_no,worker_id,instance_id,reported,kind,released FROM accounting_late_evidence",
            2,
        )
        overruns = table(
            "SELECT assignment_id,attempt_no,in_arithmetic,reserved,reported FROM accounting_overruns",
            2,
        )
        legs = {}
        for row in self._run(
            "SELECT assignment_id,attempt_no,unit,reserved,consumed,settled,held_unknown,released,late_evidenced,state FROM accounting_legs"
        ):
            legs.setdefault(row[:2], {})[row[2]] = row[3:]
        reports = {}
        for aid, number, reported in self._run(
            "SELECT assignment_id,attempt_no,reported FROM fixture_reports ORDER BY assignment_id,attempt_no,report_no"
        ):
            reports.setdefault((aid, number), []).append(reported)
        numbers = {}
        for aid, number, report_no in self._run(
            "SELECT assignment_id,attempt_no,report_no FROM fixture_reports ORDER BY 1,2,3"
        ):
            numbers.setdefault((aid, number), []).append(report_no)
        ok += [
            set(reservations) == set(attempts),
            set(legs) <= set(attempts)
            and set(settlements) <= set(attempts)
            and set(late) <= set(attempts),
            set(overruns) <= set(attempts) and set(reports) <= set(attempts),
            all(found == list(range(1, len(found) + 1)) for found in numbers.values()),
            all(found == sorted(found) for found in reports.values()),
        ]
        pinned = self._reserved_by_unit()
        zero = dict(settled=0, reserved=0, unknown=0)
        parents, payers = {}, {}
        for key, (
            account,
            workspace,
            parent_id,
            status,
            basis,
            nbytes,
            worker_id,
            instance_id,
        ) in attempts.items():
            if key not in reservations:
                continue
            payer_id, state, digest = reservations[key]
            settlement = settlements.get(key)
            units = legs.get(key, {})
            parent = parents.setdefault((account, workspace, parent_id), {})
            payer = payers.setdefault(payer_id, {})
            ok += [
                digest == self.accounting.digest,
                members.get(account) == [payer_id],
                (state == "open") == (status == "open"),
                (state == "settled") == (settlement is not None),
                settlement is None
                or (settlement[0] == basis and settlement[1] == acc.evidence_for(basis)),
                set(units) == set(pinned),
            ]
            if set(units) != set(pinned):
                continue
            evidence = settlement[1] if settlement else None
            for unit, (
                reserved,
                consumed,
                settled,
                held,
                released,
                evidenced,
                leg_state,
            ) in units.items():
                exposure = max(reserved, consumed)
                ok += [reserved == pinned[unit], (leg_state == "reserved") == (state == "open")]
                if leg_state == "settled" and evidence is not None and not evidenced:
                    ok.append(
                        (settled, held, released)
                        == acc.settle_leg(unit, reserved, consumed, evidence)
                    )
                rows = [parent] if acc.UNITS[unit].charges_parent else []
                rows += [payer] if acc.UNITS[unit].charges_payer else []
                for target in rows:
                    sums = target.setdefault(unit, dict(zero))
                    sums["settled"] += settled
                    sums["reserved"] += exposure if leg_state == "reserved" else 0
                    sums["unknown"] += held
            fixture = units["fixture_units"]
            evidence_row = late.get(key)
            ok += [
                fixture[1]
                == max(max(reports.get(key, [0])), evidence_row[2] if evidence_row else 0),
                units["checkpoint_bytes"][1] == nbytes,
                bool(fixture[5]) == (evidence_row is not None),
                (key in overruns and overruns[key][0] == 1) == (fixture[1] > fixture[0]),
            ]
            if key in overruns:
                arithmetic, reserved, reported = overruns[key]
                ok += [
                    reserved == fixture[0],
                    reported > reserved,
                    not arithmetic or reported == fixture[1],
                ]
            if evidence_row is not None:
                ok += [
                    evidence == "owner_closed" and basis != "owner_restart",
                    evidence_row[:2] == (worker_id, instance_id),
                    evidence_row[2] == fixture[1],
                    evidence_row[3] == ("overrun" if fixture[1] > fixture[0] else "evidence"),
                    evidence_row[4] == fixture[4],
                ]
            for target in (parent, payer):
                target["overrun_count"] = target.get("overrun_count", 0) + int(key in overruns)
                overrun = overruns.get(key)
                target["fixture_units_overrun"] = target.get("fixture_units_overrun", 0) + (
                    overrun[2] - overrun[1] if overrun and overrun[0] else 0
                )
                target["settlements"] = target.get("settlements", 0) + int(settlement is not None)
                target["worker_closed_settlements"] = target.get(
                    "worker_closed_settlements", 0
                ) + int(evidence == "worker_closed")
                target["late_evidence_count"] = target.get("late_evidence_count", 0) + int(
                    evidence_row is not None
                )
        counts = (
            "overrun_count",
            "settlements",
            "worker_closed_settlements",
            "late_evidence_count",
        )

        def expected(found, units, extra):
            sums = {unit: found.get(unit, dict(zero)) for unit in units}
            return (
                *(
                    sums[unit][part]
                    for unit in units
                    for part in ("settled", "reserved", "unknown")
                ),
                *(found.get(name, 0) for name in counts),
                *extra(sums),
            )

        allowances = table(
            f"SELECT {_KEY},attempts_allowance,checkpoint_bytes_allowance,fixture_units_allowance,fixture_units_recovery_reserve,attempts_settled,attempts_reserved,0,checkpoint_bytes_settled,checkpoint_bytes_reserved,0,fixture_units_settled,fixture_units_reserved,fixture_units_unknown,{','.join(counts)} FROM parent_allowances",
            3,
        )
        assigned = table(
            f"SELECT {_KEY},sum(attempt_count) FROM planning_assignments GROUP BY {_KEY}", 3
        )
        parent_pins = (
            terms.parent.attempts,
            terms.parent.checkpoint_bytes,
            terms.parent.fixture_units,
            terms.parent.fixture_units_recovery_reserve,
        )
        ok += [set(allowances) == set(assigned), set(parents) <= set(allowances)]
        for key, row in allowances.items():
            ok += [
                row[:4] == parent_pins,
                row[4] + row[5] == (assigned.get(key) or (0,))[0],
                row[4:]
                == expected(
                    parents.get(key, {}),
                    ("attempts", "checkpoint_bytes", "fixture_units"),
                    lambda _: (),
                ),
            ]
        for payer_id, *row in self._run(
            f"SELECT payer_id,fixture_units_settled,fixture_units_reserved,fixture_units_unknown,{','.join(counts)},open_attempts_in_use,fixture_units_overrun FROM accounting_payers"
        ):
            ok.append(
                tuple(row)
                == expected(
                    payers.get(payer_id, {}),
                    ("fixture_units",),
                    lambda sums: (
                        payers.get(payer_id, {}).get("open_attempts", dict(zero))["reserved"],
                        payers.get(payer_id, {}).get("fixture_units_overrun", 0),
                    ),
                )
            )
        ok.append(set(payers) <= {row[0] for row in payer_rows})
        if not all(ok):
            raise LedgerError("incompatible_stored_context")

    def _usage(self, cls, table, where, args):
        names = [field.name for field in fields(cls) if field.name != "payer_id"]
        rows = self._run(f"SELECT {','.join(names)} FROM {table} WHERE {where}", args)
        if len(rows) != 1:
            raise LedgerError("incompatible_stored_context")
        return dict(zip(names, rows[0]))

    def _parent_usage(self, key):
        return acc.ParentUsage(
            **self._usage(
                acc.ParentUsage,
                "parent_allowances",
                "account_id=? AND workspace_id=? AND responsibility_id=?",
                key,
            )
        )

    def _payer_usage(self, payer_id):
        return acc.PayerUsage(
            payer_id, **self._usage(acc.PayerUsage, "accounting_payers", "payer_id=?", (payer_id,))
        )

    def _pinned_resolution(self, account_id):
        pinned = [
            row[0]
            for row in self._run(
                "SELECT payer_id FROM accounting_payer_members WHERE account_id=? ORDER BY payer_id",
                (account_id,),
            )
        ]
        if len(pinned) == 1:
            return PayerResolution(status="payer", payer_id=pinned[0])
        return PayerResolution(status="none" if not pinned else "ambiguous", payer_id=None)

    def _charge(self, key, payer_id, stamp, parent, payer):
        """One UPDATE per aggregate row (the triggers judge each event whole)."""
        for name, where, args, delta, extra in (
            (
                "parent_allowances",
                "account_id=? AND workspace_id=? AND responsibility_id=?",
                key,
                parent,
                ",updated_at=?",
            ),
            ("accounting_payers", "payer_id=?", (payer_id,), payer, ""),
        ):
            self._run(
                f"UPDATE {name} SET {''.join(f'{column}={column}+?,' for column in delta)}revision=revision+1{extra} WHERE {where}",
                (*delta.values(), *((stamp,) if extra else ()), *args),
            )
            if self._run("SELECT changes()")[0][0] != 1:
                raise LedgerError("incompatible_stored_context")

    def _fixture_leg(self, aid, number):
        rows = self._run(
            "SELECT l.reserved,l.consumed,l.held_unknown,r.payer_id FROM accounting_legs l JOIN accounting_reservations r ON r.assignment_id=l.assignment_id AND r.attempt_no=l.attempt_no WHERE l.assignment_id=? AND l.attempt_no=? AND l.unit='fixture_units'",
            (aid, number),
        )
        if len(rows) != 1:
            raise LedgerError("incompatible_stored_context")
        return rows[0]

    def _claim_legs(self, assignment, resolution):
        """Return (refusal reason, None) or (None, (payer_id, reserved by unit)); never writes."""
        self._verify_binding()
        pinned = self._pinned_resolution(assignment["account_id"])
        if pinned != resolution:
            # The owner's resolution and the store's pin disagree: integrity, not a refusal.
            raise LedgerError("incompatible_stored_context")
        refusal = acc.payer_refusal(resolution)
        if refusal:
            return refusal, None
        key = tuple(assignment[name] for name in _ASSIGNMENT_COLUMNS[:3])
        if self._effects is not None:
            refusal = self._effects.accounting.planning_refusal(key, resolution.payer_id)
            if refusal:
                return refusal, None
        decision = acc.decide_claim(
            self.terms, self._parent_usage(key), self._payer_usage(resolution.payer_id)
        )
        if isinstance(decision, acc.Refuse):
            return decision.reason, None
        return None, (resolution.payer_id, decision.reserved)

    def _reserve(self, identity, payer_id, reserved, stamp):
        """Attempt reservation, parent allowance and payer ceiling legs (design §5.1 step 5)."""
        self._insert(
            "accounting_reservations",
            (*identity, payer_id, "not_applicable", self.accounting.digest, "open", stamp, None),
        )
        for unit, rule in acc.UNITS.items():
            self._insert(
                "accounting_legs",
                (
                    *identity,
                    unit,
                    rule.observation,
                    int(rule.charges_parent),
                    int(rule.charges_payer),
                    reserved[unit],
                    int(unit == "attempts"),
                    0,
                    0,
                    0,
                    0,
                    "reserved",
                ),
            )
        self._charge(
            identity[:3],
            payer_id,
            stamp,
            dict(
                attempts_reserved=reserved["attempts"],
                checkpoint_bytes_reserved=reserved["checkpoint_bytes"],
                fixture_units_reserved=reserved["fixture_units"],
            ),
            dict(
                open_attempts_in_use=reserved["open_attempts"],
                fixture_units_reserved=reserved["fixture_units"],
            ),
        )

    def _settle(self, attempt, basis, stamp):
        """Settle a just-closed attempt's legs in the closing transaction (design §5.3).

        Owner-originated, constant-size, never refused; a no-op if already settled."""
        aid, number = attempt["assignment_id"], attempt["attempt_no"]
        where = "assignment_id=? AND attempt_no=?"
        if self._run(f"SELECT 1 FROM accounting_settlements WHERE {where}", (aid, number)):
            return
        reservation = self._run(
            f"SELECT payer_id,state FROM accounting_reservations WHERE {where}", (aid, number)
        )
        if len(reservation) != 1 or reservation[0][1] != "open":
            raise LedgerError("incompatible_stored_context")
        evidence = acc.evidence_for(basis)
        self._observe_bytes(aid, number)
        totals = {}
        for unit, reserved, consumed in self._run(
            f"SELECT unit,reserved,consumed FROM accounting_legs WHERE {where} AND state='reserved'",
            (aid, number),
        ):
            settled, held, released = acc.settle_leg(unit, reserved, consumed, evidence)
            self._run(
                f"UPDATE accounting_legs SET state='settled',settled=?,held_unknown=?,released=? WHERE {where} AND unit=?",
                (settled, held, released, aid, number, unit),
            )
            totals[unit] = (settled, max(reserved, consumed), held)
        if set(totals) != set(acc.UNITS):
            raise LedgerError("incompatible_stored_context")
        identity = tuple(attempt[name] for name in _ATTEMPT_COLUMNS[:6])
        self._insert("accounting_settlements", (*identity, basis, evidence, stamp))
        self._run(
            f"UPDATE accounting_reservations SET state='settled',settled_at=? WHERE {where}",
            (stamp, aid, number),
        )
        closed = int(evidence == "worker_closed")
        fixture = totals["fixture_units"]
        counted = dict(settlements=1, worker_closed_settlements=closed)
        units = dict(
            fixture_units_settled=fixture[0],
            fixture_units_reserved=-fixture[1],
            fixture_units_unknown=fixture[2],
        )
        self._charge(
            identity[:3],
            reservation[0][0],
            stamp,
            dict(
                attempts_settled=totals["attempts"][0],
                attempts_reserved=-totals["attempts"][1],
                checkpoint_bytes_settled=totals["checkpoint_bytes"][0],
                checkpoint_bytes_reserved=-totals["checkpoint_bytes"][1],
                **units,
                **counted,
            ),
            dict(open_attempts_in_use=-totals["open_attempts"][1], **units, **counted),
        )

    def _observe_bytes(self, aid, number):
        # Owner-observed: the bytes leg follows the attempt's own counter.
        self._run(
            "UPDATE accounting_legs SET consumed=(SELECT checkpoint_bytes FROM planning_attempts WHERE assignment_id=? AND attempt_no=?) WHERE assignment_id=? AND attempt_no=? AND unit='checkpoint_bytes' AND state='reserved'",
            (aid, number, aid, number),
        )

    def _report(
        self, attempt, worker, envelope, stamp, renewals, closed, reports, essential_evidence
    ):
        """The identity-checked report point (design §5.2, §5.4, §5.5).

        Returns (reason, closure) to reject the command, or None to continue."""
        command = envelope.command
        aid, number = attempt["assignment_id"], attempt["attempt_no"]
        identity = tuple(attempt[name] for name in _ATTEMPT_COLUMNS[:6])
        key = identity[:3]
        reported = command.fixture_units
        reserved, consumed, held, payer_id = self._fixture_leg(aid, number)
        parent, payer = self._parent_usage(key), self._payer_usage(payer_id)
        leg = "UPDATE accounting_legs SET consumed=? WHERE assignment_id=? AND attempt_no=? AND unit='fixture_units'"
        if attempt["status"] == "open":
            kind = acc.report_kind(reserved, consumed, reported)
            if kind == "regressed":
                return "fixture_report_regressed", None
            if kind == "within":
                self._run(leg, (reported, aid, number))
                reports.append((identity, reported, command.operation))
                return None
            # Overrun: recorded, never clipped; the attempt closes (DESIGN DECISION 25).
            raised = reported - max(reserved, consumed)
            fits = acc.within_range(
                (
                    parent.fixture_units_reserved,
                    parent.fixture_units_settled,
                    payer.fixture_units_reserved,
                    payer.fixture_units_settled,
                ),
                (raised, reported, raised, reported),
                self.range_limit,
            )
            if self.effects is not None:
                fits = fits and reported <= self.effect_report_limit
            if fits:
                self._run(leg, (reported, aid, number))
                reports.append((identity, reported, command.operation))
            self._insert(
                "accounting_overruns",
                (
                    *identity,
                    "fixture_units",
                    reserved,
                    reported,
                    int(fits),
                    envelope.command_id,
                    stamp,
                ),
            )
            essential_evidence.append((aid, number))
            delta = dict(fixture_units_reserved=raised if fits else 0, overrun_count=1)
            self._charge(
                key,
                payer_id,
                stamp,
                delta,
                dict(delta, fixture_units_overrun=raised if fits else 0),
            )
            self._touch(attempt, stamp, renewals, commands=1)
            basis = (
                "owner_control" if self.effects is not None and not fits else "proposal_rejected"
            )
            closed_key, closure = self._close_attempt(attempt, basis, stamp)
            closed.append(closed_key)
            return ("overrun_recorded" if fits else "fixture_report_out_of_range"), closure
        # Late evidence from the original instance, once (DESIGN DECISION 28).
        settlement = self._run(
            "SELECT close_basis,evidence FROM accounting_settlements WHERE assignment_id=? AND attempt_no=?",
            (aid, number),
        )
        if (
            self.effects is not None
            and reported > self.effect_report_limit
            and settlement
            and settlement[0][1] == "owner_closed"
        ):
            if not self._run(
                "SELECT 1 FROM accounting_overruns WHERE assignment_id=? AND attempt_no=?",
                (aid, number),
            ):
                self._insert(
                    "accounting_overruns",
                    (*identity, "fixture_units", reserved, reported, 0, envelope.command_id, stamp),
                )
                essential_evidence.append((aid, number))
                self._charge(key, payer_id, stamp, dict(overrun_count=1), dict(overrun_count=1))
            return "fixture_report_out_of_range", None
        if self.effects is not None and self._run(
            "SELECT 1 FROM accounting_overruns WHERE assignment_id=? AND attempt_no=? AND in_arithmetic=0",
            (aid, number),
        ):
            return None  # Cost qualification was lost; no automatic late repair.
        if (
            len(settlement) != 1
            or settlement[0][1] != "owner_closed"
            or settlement[0][0] == "owner_restart"
            or held <= 0
            or reported < consumed
            or not acc.within_range(
                (parent.fixture_units_settled, payer.fixture_units_settled),
                (reported - consumed,) * 2,
                self.range_limit,
            )
        ):
            return None
        over = reported > reserved
        released = 0 if over else reserved - reported
        self._insert(
            "accounting_late_evidence",
            (
                *identity,
                worker.worker_id,
                worker.instance_id,
                reported,
                "overrun" if over else "evidence",
                released,
                envelope.command_id,
                stamp,
            ),
        )
        essential_evidence.append((aid, number))
        self._run(
            "UPDATE accounting_legs SET consumed=?,settled=?,held_unknown=0,released=?,late_evidenced=1 WHERE assignment_id=? AND attempt_no=? AND unit='fixture_units'",
            (reported, reported, released, aid, number),
        )
        if over:
            self._insert(
                "accounting_overruns",
                (*identity, "fixture_units", reserved, reported, 1, envelope.command_id, stamp),
            )
        delta = dict(
            fixture_units_settled=reported - consumed,
            fixture_units_unknown=-held,
            late_evidence_count=1,
            overrun_count=int(over),
        )
        self._charge(
            key,
            payer_id,
            stamp,
            delta,
            dict(delta, fixture_units_overrun=max(0, reported - reserved)),
        )
        return None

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
        instances = self._run(
            "SELECT count(*) FROM worker_instances WHERE worker_id=?", (worker_id,)
        )[0][0]
        share = self.handoff.limits.handoff_bytes // len(self.handoff.worker_ids)
        if nbytes + (receipts + instances) * _HANDOFF_ROW_BYTES > share:
            raise LedgerError("handoff_capacity_exhausted")

    def _set_assignment(self, assignment_id, status, reason, stamp, *, fence=0, attempts=0):
        self._run(
            "UPDATE planning_assignments SET status=?,blocked_reason=?,fence=fence+?,attempt_count=attempt_count+?,handoff_version=handoff_version+1,updated_at=? WHERE assignment_id=?",
            (status, reason, fence, attempts, stamp, assignment_id),
        )
        rows = self._run(
            "SELECT fence FROM planning_assignments WHERE assignment_id=?", (assignment_id,)
        )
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
        closure = (
            None
            if basis is None
            else AttemptClosure(attempt_no=key[1], close_basis=basis, fence=fence)
        )
        if self.accounting is not None:
            # Every closure settles in its own transaction (design §5.3).
            self._settle(attempt, basis, stamp)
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
                    current["status"],
                    current["blocked_reason"],
                    bool(proposal),
                    operation,
                    plan.state,
                )
                open_attempts = self._attempts(current["assignment_id"], "AND status='open'")
                for attempt in open_attempts:
                    closed.add(
                        self._close_attempt(attempt, "owner_control", stamp, target=target)[0]
                    )
                if not open_attempts and target != (current["status"], current["blocked_reason"]):
                    self._set_assignment(current["assignment_id"], *target, stamp)
            if plan.new_scope:
                status, reason = assignment_after_control(None, None, False, operation, plan.state)
                self._insert(
                    "planning_assignments",
                    (
                        *key,
                        plan.scope_version,
                        str(uuid4()),
                        "synthetic_plan",
                        1,
                        status,
                        reason,
                        0,
                        0,
                        1,
                        command_id,
                        stamp,
                        stamp,
                    ),
                )
                where = "account_id=? AND workspace_id=? AND responsibility_id=?"
                if self.accounting is not None and not self._run(
                    f"SELECT 1 FROM parent_allowances WHERE {where}", key
                ):
                    # With the first assignment only: a revision never refills (DESIGN DECISION 14).
                    pins = self.terms.parent
                    self._insert(
                        "parent_allowances",
                        (
                            *key,
                            pins.attempts,
                            pins.checkpoint_bytes,
                            pins.fixture_units,
                            pins.fixture_units_recovery_reserve,
                            *(0,) * 11,
                            1,
                            command_id,
                            stamp,
                            stamp,
                        ),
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
                        if (
                            canonical_json(payload).decode() != text
                            or payload_digest(payload) != digest
                        ):
                            raise ValueError()
                        prior.append(
                            VerifiedCheckpoint(
                                attempt_no=number,
                                seq=seq,
                                kind="progress",
                                payload=payload,
                                digest=digest,
                            )
                        )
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
            if self._run(
                "SELECT 1 FROM worker_instances WHERE instance_id=?", (worker.instance_id,)
            ):
                raise LedgerError("stale_instance")
            self._run(
                "UPDATE worker_instances SET retired=1 WHERE worker_id=? AND retired=0",
                (worker_id,),
            )
            self._insert(
                "worker_instances",
                (worker.instance_id, worker_id, self.owner_incarnation, self._now(), 0),
            )
            self._handoff_capacity()
            self._worker_share(worker_id)
            return HelloResult(
                protocol_version=self.worker_protocol,
                worker_id=worker_id,
                instance_id=worker.instance_id,
                owner_incarnation=self.owner_incarnation,
                limits=WorkerLimits(
                    **{name: getattr(limits, name) for name in WorkerLimits.model_fields}
                ),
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
        capacity, args = "", ()
        if self._effects is not None:
            capacity, args = self._effects.accounting.planning_predicate()
        elif self.accounting is not None:
            # decide_claim's predicate, before the LIMIT, so exhausted parents never
            # fill the window (design §7): no overrun, room for one worst-case
            # attempt at the parent, exactly one pinned payer with a free slot and room.
            capacity = (
                " AND EXISTS (SELECT 1 FROM parent_allowances p WHERE p.account_id=a.account_id AND p.workspace_id=a.workspace_id AND p.responsibility_id=a.responsibility_id AND p.overrun_count=0"
                " AND p.attempts_settled+p.attempts_reserved+?<=p.attempts_allowance"
                " AND p.checkpoint_bytes_settled+p.checkpoint_bytes_reserved+?<=p.checkpoint_bytes_allowance"
                " AND p.fixture_units_settled+p.fixture_units_reserved+p.fixture_units_unknown+?<=p.fixture_units_allowance-p.fixture_units_recovery_reserve)"
                " AND (SELECT count(*) FROM accounting_payer_members m WHERE m.account_id=a.account_id)=1"
                " AND EXISTS (SELECT 1 FROM accounting_payer_members m JOIN accounting_payers y ON y.payer_id=m.payer_id WHERE m.account_id=a.account_id"
                " AND y.open_attempts_in_use+1<=y.open_attempts_ceiling"
                " AND y.fixture_units_settled+y.fixture_units_reserved+y.fixture_units_unknown+?<=y.fixture_units_ceiling)"
            )
            attempt = self.terms.attempt
            args = (
                attempt.attempts,
                attempt.checkpoint_bytes,
                attempt.fixture_units,
                attempt.fixture_units,
            )
        with self._transaction(write=False, budget_ms=self.handoff.limits.worker_transaction_ms):
            return tuple(
                tuple(row)
                for row in self._run(
                    "SELECT a.assignment_id,a.account_id,a.workspace_id FROM planning_assignments a JOIN responsibilities r ON r.account_id=a.account_id AND r.workspace_id=a.workspace_id AND r.responsibility_id=a.responsibility_id JOIN planning_intents i ON i.account_id=a.account_id AND i.workspace_id=a.workspace_id AND i.responsibility_id=a.responsibility_id AND i.scope_version=a.scope_version WHERE a.status='queued' AND r.state='waiting' AND r.blocker='execution_unavailable' AND r.scope_version=a.scope_version AND i.status='blocked'"
                    + capacity
                    + " ORDER BY a.created_at,a.assignment_id LIMIT ?",
                    (*args, limit),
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
            if (attempt["worker_id"], attempt["instance_id"]) != (
                worker.worker_id,
                worker.instance_id,
            ):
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
            with self._transaction(
                write=False, budget_ms=self.handoff.limits.worker_transaction_ms
            ):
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
        payer: PayerResolution | None = None,
    ) -> WorkerOutcome:
        """One worker command in one write transaction (plan §4.4 step 4).

        `expired`: lease keys the owner's clock found lapsed. `lease_view`:
        optional `LeaseTable.snapshot`; an open attempt without a current
        lease in it is also treated as expired. `account_denied`: a definite
        token-free denial. Original-command lookup comes first. `payer`: at
        level 3 the owner's PayerResolution for the parent's account, required
        for a claim; absent at levels below 3.
        """
        self._handoff_check(worker)
        self._handoff_writable()
        envelope = WorkerCommandEnvelope.model_validate(envelope.model_dump(mode="json"))
        if envelope.protocol_version != self.worker_protocol:
            raise LedgerError("worker_protocol_mismatch")
        if self.accounting is None:
            if payer is not None:
                raise ValueError("payer resolution requires an accounting store")
        elif envelope.command.operation == "claim":
            if not isinstance(payer, PayerResolution):
                raise ValueError("payer resolution required for a claim")
            payer = PayerResolution.model_validate(payer.model_dump(mode="json"))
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
            closed, reports, essential_evidence = [], [], []
            fields_, granted = self._worker_apply(
                worker,
                envelope,
                assignment,
                expired,
                account_denied,
                lease_view,
                discovery_calls,
                renewals,
                stamp,
                closed,
                payer,
                reports,
                essential_evidence,
            )
            for identity, reported, operation in reports:
                # Recorded whether its command was applied or refused (DESIGN DECISION 7).
                number = self._run(
                    "SELECT coalesce(max(report_no),0)+1 FROM fixture_reports WHERE assignment_id=? AND attempt_no=?",
                    (identity[4], identity[5]),
                )[0][0]
                self._insert(
                    "fixture_reports",
                    (
                        *identity,
                        number,
                        reported,
                        operation,
                        int(fields_["outcome"] == "applied"),
                        envelope.command_id,
                        stamp,
                    ),
                )
            if fields_.get("fence") is None and assignment is not None:
                fields_["fence"] = self._assignment("assignment_id=?", (command.assignment_id,))[
                    "fence"
                ]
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
            # One immutable overrun or late-evidence row per attempt, plus its fixed-size
            # settlement/report/receipt, must survive a full operational handoff budget.
            # These commands reject before storing any checkpoint or proposal payload.
            # Every row and receipt is still charged by _insert; ordinary reports and
            # repeated evidence commands retain both capacity checks.
            if not essential_evidence:
                self._handoff_capacity()
                self._worker_share(worker.worker_id)
            return WorkerOutcome(
                self._materialise(result, False), False, frozenset(closed), granted
            )

    def _worker_apply(
        self,
        worker,
        envelope,
        assignment,
        expired,
        denied,
        lease_view,
        discovery_calls,
        renewals,
        stamp,
        closed,
        payer=None,
        reports=None,
        essential_evidence=None,
    ):
        """Return (result fields, lease grant); appends closed keys to `closed`
        and identity-checked fixture reports to `reports`."""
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
            admitted = None
            if self.accounting is not None:
                # Every refusal is decided before the first write and receipted.
                refusal, admitted = self._claim_legs(assignment, payer)
                if refusal:
                    return reject(refusal)
            number, fence = assignment["attempt_count"] + 1, assignment["fence"] + 1
            self._insert(
                "planning_attempts",
                (
                    *(assignment[name] for name in _ASSIGNMENT_COLUMNS[:5]),
                    number,
                    worker.worker_id,
                    worker.instance_id,
                    self.owner_incarnation,
                    summary.record_version,
                    summary.control_version,
                    fence,
                    "open",
                    "not_dispatched",
                    None,
                    1,
                    0,
                    discovery_calls,
                    0,
                    0,
                    stamp,
                    stamp,
                    None,
                ),
            )
            if admitted:
                self._reserve(
                    (*(assignment[name] for name in _ASSIGNMENT_COLUMNS[:5]), number),
                    *admitted,
                    stamp,
                )
            self._set_assignment(aid, "active", None, stamp, fence=1, attempts=1)
            applied = dict(
                outcome="applied",
                reason="claimed",
                attempt_no=number,
                fence=fence,
                lease_ms=limits.lease_ms,
            )
            return applied, ((aid, number), fence, worker.worker_id)
        attempt = self._attempt(aid, command.attempt_no)
        if attempt is None or command.fence != attempt["fence"]:
            return reject("stale_fence")
        if self.accounting is not None and (attempt["worker_id"], attempt["instance_id"]) == (
            worker.worker_id,
            worker.instance_id,
        ):
            found = self._report(
                attempt, worker, envelope, stamp, renewals, closed, reports, essential_evidence
            )
            if found is not None:
                return reject(found[0]) if found[1] is None else reject(*found)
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
                (
                    *identity,
                    command.seq,
                    "progress",
                    text,
                    size,
                    command.digest,
                    envelope.command_id,
                    stamp,
                ),
                text,
            )
            self._touch(attempt, stamp, renewals, commands=1, checkpoints=1, nbytes=size)
            if self.accounting is not None:
                self._observe_bytes(aid, command.attempt_no)
            self._set_assignment(aid, "active", None, stamp)
            return dict(
                applied,
                reason="checkpoint_recorded",
                checkpoint_seq=command.seq,
                digest=command.digest,
            ), None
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
            (
                *identity,
                command.seq,
                "plan_proposal",
                text,
                size,
                command.digest,
                envelope.command_id,
                stamp,
            ),
            text,
        )
        self._touch(attempt, stamp, renewals, commands=1, checkpoints=1, nbytes=size)
        key, _ = self._close_attempt(attempt, None, stamp)
        closed.append(key)
        return dict(
            applied, reason="proposal_recorded", checkpoint_seq=command.seq, digest=command.digest
        ), None

    def planning_handoff(
        self, actor: CheckedActor, responsibility_id: str, leases, read_only: bool
    ):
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
                f"SELECT coalesce(sum(handoff_version),0) FROM planning_assignments WHERE {where}",
                key,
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

    def responsibility_accounting(
        self, actor: CheckedActor, responsibility_id: str, read_only: bool = False
    ):
        """One read transaction: the parent cut and its whole-parent accounting.

        Never writes. Returns None for an unknown or cross-scope
        responsibility; a store below level 3 refuses `accounting_unsupported`.
        `read_only` changes nothing here: an earlier incarnation's open
        attempt is shown open until the next writable start settles it.
        """
        self._check(actor)
        if self.accounting is None:
            raise LedgerError("accounting_unsupported")
        if self._effects is not None:
            with self._transaction(write=False):
                key = (actor.principal_id, actor.workspace_id, responsibility_id)
                record, _ = self._current(*key)
                if record is None:
                    return None
                return self._effects.accounting.view(
                    key,
                    parent_cut=self._effects.parent_cut(record),
                    now=self._now(),
                    revision=1
                    + self._run(
                        "SELECT revision FROM parent_allowances WHERE account_id=? AND workspace_id=? AND responsibility_id=?",
                        key,
                    )[0][0]
                    + self._run(
                        "SELECT coalesce(sum(revision),0) FROM effect_charges WHERE account_id=? AND workspace_id=? AND responsibility_id=?",
                        key,
                    )[0][0],
                )
        terms = self.terms
        with self._transaction(write=False):
            record, _ = self._current(actor.principal_id, actor.workspace_id, responsibility_id)
            if record is None:
                return None
            key = (actor.principal_id, actor.workspace_id, responsibility_id)
            where = "account_id=? AND workspace_id=? AND responsibility_id=?"
            revision = self._run(f"SELECT revision FROM parent_allowances WHERE {where}", key)
            if len(revision) != 1:
                raise LedgerError("incompatible_stored_context")
            usage = self._parent_usage(key)
            legs = {}
            for aid, number, unit, *amounts in self._run(
                f"SELECT assignment_id,attempt_no,unit,reserved,consumed,settled,held_unknown,released FROM accounting_legs WHERE {where} AND unit<>'open_attempts'",
                key,
            ):
                legs.setdefault((aid, number), {})[unit] = amounts
            late = dict(
                ((aid, number), kind)
                for aid, number, kind in self._run(
                    f"SELECT assignment_id,attempt_no,kind FROM accounting_late_evidence WHERE {where}",
                    key,
                )
            )
            overrun = {
                tuple(row)
                for row in self._run(
                    f"SELECT assignment_id,attempt_no FROM accounting_overruns WHERE {where}", key
                )
            }
            reservations = self._run(
                f"SELECT assignment_id,attempt_no,scope_version,state FROM accounting_reservations WHERE {where} ORDER BY scope_version DESC,attempt_no DESC LIMIT ?",
                (*key, self.limits.history_max),
            )
            assignment = self._assignment(
                f"{where} AND scope_version=?", (*key, record.scope_version)
            )
            waiting = ()
            if (
                assignment is not None
                and assignment["status"] == "queued"
                and self._eligible(record, assignment)
            ):
                # Only new work that could start now can wait on accounting (design §10.1).
                resolution = self._pinned_resolution(actor.principal_id)
                payer = (
                    self._payer_usage(resolution.payer_id) if resolution.status == "payer" else None
                )
                waiting = acc.waiting_reasons(terms, usage, resolution, payer)

            def outcome(attempt, state):
                if state == "open":
                    return "in_progress"
                if attempt in overrun:
                    return "reported_more_than_set_aside"
                if attempt in late:
                    return "reported_later"
                return (
                    "stopped_without_full_report"
                    if legs[attempt]["fixture_units"][3]
                    else "reported"
                )

            allowance = dict(
                attempts=terms.parent.attempts,
                checkpoint_bytes=terms.parent.checkpoint_bytes,
                fixture_units=terms.parent.fixture_units,
            )
            remaining = acc.forward_capacity(terms, usage)
            try:
                return ResponsibilityAccountingView(
                    responsibility_id=responsibility_id,
                    observed_at=self._now(),
                    synthetic_exercise=True,
                    parent=HandoffParentCut(
                        state=record.state,
                        blocker=record.blocker,
                        record_version=record.record_version,
                        scope_version=record.scope_version,
                        control_version=record.control_version,
                        last_seq=record.last_seq,
                    ),
                    accounting_revision=revision[0][0],
                    units=tuple(
                        AccountingUnitView(
                            unit=unit,
                            measured_by="work_report" if unit == "fixture_units" else "owner",
                            allowance=allowance[unit],
                            used=getattr(usage, f"{unit}_settled"),
                            in_use_now=getattr(usage, f"{unit}_reserved"),
                            uncertain=usage.fixture_units_unknown if unit == "fixture_units" else 0,
                            set_aside_for_recovery=terms.parent.fixture_units_recovery_reserve
                            if unit == "fixture_units"
                            else 0,
                            remaining=remaining[unit],
                            overrun=sum(
                                max(0, units[unit][1] - units[unit][0]) for units in legs.values()
                            ),
                        )
                        for unit in VIEW_UNITS
                    ),
                    attempts=tuple(
                        AccountingAttempt(
                            scope_version=scope_version,
                            attempt_no=number,
                            state=state,
                            outcome=outcome((aid, number), state),
                            units=tuple(
                                AccountingAttemptUnit(
                                    unit=unit,
                                    reserved=reserved,
                                    consumed=consumed,
                                    settled=settled,
                                    uncertain=held,
                                    released=released,
                                    overrun=max(0, consumed - reserved),
                                )
                                for unit in VIEW_UNITS
                                for reserved, consumed, settled, held, released in (
                                    legs[(aid, number)][unit],
                                )
                            ),
                        )
                        for aid, number, scope_version, state in reservations
                    ),
                    waiting=waiting,
                    constraint=acc.waiting_constraint(waiting),
                )
            except (KeyError, ValueError):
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
                CheckpointSummary(
                    seq=seq, kind=kind, digest=digest, bytes=size, committed_at=committed
                )
            )
            if kind == "plan_proposal":
                if payload_digest(json.loads(text)) != digest:
                    raise ValueError("proposal digest mismatch")
                proposal = HandoffProposal(
                    attempt_no=number,
                    seq=seq,
                    digest=digest,
                    recorded_at=committed,
                    adopted=False,
                    plan=SyntheticPlan.model_validate_json(text),
                )
        opened = [attempt for attempt in attempts if attempt["status"] == "open"]
        ownership, holder = "absent", None
        if opened:
            fact = leases.get((assignment_id, opened[0]["attempt_no"]))
            holder = opened[0]["worker_id"]
            ownership = (
                "unknown" if read_only or fact is None else "expired" if fact.expired else "active"
            )
        contact = None
        if attempts:
            latest = attempts[-1]
            contact = latest["last_contact_at"]
            fact = leases.get((assignment_id, latest["attempt_no"]))
            wall = getattr(fact, "last_contact_wall", None)
            if wall and datetime.fromisoformat(
                wall.replace("Z", "+00:00")
            ) > datetime.fromisoformat(contact.replace("Z", "+00:00")):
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

    # Level-4 facade: every storage operation stays on this connection and
    # transaction domain. No returned handle contains SQL or native credentials.

    def _verify_u2_binding(self):
        if self._run("SELECT digest FROM u2_binding WHERE singleton=1") != [(self.u2.digest,)]:
            raise LedgerError("u2_binding_mismatch")

    def _u2_check(self, actor=None, *, write=False):
        self._check(actor)
        if self._u2 is None:
            raise LedgerError("u2_unsupported")
        self._verify_u2_binding()
        if write:
            self._handoff_writable()
            self._window_open()

    def _u2_space(self, *, nbytes, rows):
        payload, records = self._run(
            "SELECT payload_bytes,row_count FROM handoff_usage WHERE singleton=1"
        )[0]
        return (
            payload + nbytes + (records + rows) * _HANDOFF_ROW_BYTES
            <= self.handoff.limits.handoff_bytes
        )

    @contextmanager
    def _u2_write(self, *, budget_ms=None):
        with self._transaction(write=True, budget_ms=budget_ms):
            self._window_open()
            yield
            self._window_open()

    def _u2_delivery(self, key, view, *, current_delivery):
        if self._memory is None or not view.artifacts:
            return view
        artifacts = tuple(
            artifact
            for artifact in view.artifacts
            if not self._memory.withdrawn(key, view.run_id, artifact.name)
        )
        if artifacts == view.artifacts:
            return view
        verification = view.verification
        if current_delivery:
            delivery = "owner_download_partial" if artifacts else "owner_download_withdrawn"
            verification = verification.model_copy(update={"delivery": delivery})
        elif not artifacts:
            # A legacy client only understands an affirmative delivery claim.
            verification = None
        return view.model_copy(update={"artifacts": artifacts, "verification": verification})

    def u2_view(self, actor, responsibility_id, current_delivery, read_only):
        self._u2_check(actor)
        key = (actor.principal_id, actor.workspace_id, responsibility_id)
        with self._transaction(write=False):
            view = self._u2.view(key, read_only=read_only)
            return self._u2_delivery(key, view, current_delivery=current_delivery)

    def u2_history(self, actor, responsibility_id, run_id, current_delivery, read_only):
        self._u2_check(actor)
        key = (actor.principal_id, actor.workspace_id, responsibility_id)
        with self._transaction(write=False):
            view = self._u2.history(key, run_id, read_only=read_only)
            return self._u2_delivery(key, view, current_delivery=current_delivery)

    def u2_start(self, actor, responsibility_id, command):
        self._u2_check(actor, write=True)
        key = (actor.principal_id, actor.workspace_id, responsibility_id)
        with self._transaction(write=False):
            original = self._u2.original(key, command)
        if original is not None:
            return original
        self._storage_capacity()
        with self._u2_write():
            if self._occurrences is not None and self._occurrences.before_manual_start(key):
                raise LedgerError("u2_work_in_progress")
            return self._u2.start(key, command)

    def u2_receipt(self, actor, responsibility_id, command_id):
        self._u2_check(actor)
        with self._transaction(write=False):
            return self._u2.receipt(
                (actor.principal_id, actor.workspace_id, responsibility_id), command_id
            )

    def u2_artifact(self, actor, responsibility_id, run_id, name):
        self._u2_check(actor)
        key = (actor.principal_id, actor.workspace_id, responsibility_id)
        with self._transaction(write=False):
            artifact = self._current_u2_artifact(key, run_id, name)
            if artifact is None:
                raise LedgerError("not_found")
            return artifact

    def _current_u2_artifact(self, key, run_id, name):
        if self._memory is not None and self._memory.withdrawn(key, run_id, name):
            return None
        return self._u2.artifact(key, run_id, name)

    def u2_candidates(self, worker, cursor):
        self._u2_check()
        self._handoff_check(worker=worker)
        with self._transaction(write=False, budget_ms=self.handoff.limits.worker_transaction_ms):
            self._current_instance(worker)
            return self._u2.candidates(worker.worker_id, cursor)

    def u2_expire(self):
        self._u2_check(write=True)
        with self._transaction(write=False):
            expired = self._u2.expired()
        if not expired:
            return False
        with self._u2_write():
            self._u2.expire(expired)
        return True

    def u2_restart(self):
        self._u2_check(write=True)
        with self._u2_write():
            self._u2.restart()

    def u2_sweep(self, leases, instances):
        self._u2_check(write=True)
        with self._transaction(write=False):
            stale = self._u2.stale(leases, instances)
        if stale:
            with self._u2_write(budget_ms=self.handoff.limits.worker_transaction_ms):
                self._u2.interrupt(stale)
        with self._transaction(write=False):
            return self._u2.active_fences(), bool(stale)

    def u2_claim(self, candidate, worker, *, denied, leased):
        self._u2_check(write=True)
        self._handoff_check(worker=worker)
        try:
            self._storage_capacity()
            has_capacity = True
        except LedgerError as error:
            if error.code != "capacity_exhausted":
                raise
            has_capacity = False
        with self._u2_write(budget_ms=self.handoff.limits.worker_transaction_ms):
            self._current_instance(worker)
            return self._u2.claim(
                candidate, worker, denied=denied, capacity=has_capacity, leased=leased
            )

    def u2_checkpoint_identity(self, worker, submission):
        self._u2_check()
        self._handoff_check(worker=worker)
        with self._transaction(write=False):
            self._current_instance(worker)
            return self._u2.checkpoint_identity(worker, submission)

    def u2_checkpoint(self, candidate, worker, submission, *, denied, leased):
        self._u2_check(write=True)
        self._handoff_check(worker=worker)
        with self._u2_write(budget_ms=self.handoff.limits.worker_transaction_ms):
            self._current_instance(worker)
            return self._u2.checkpoint(candidate, worker, submission, denied=denied, leased=leased)

    def _verify_occurrence_binding(self):
        if self._run("SELECT digest FROM n6_binding WHERE singleton=1") != [
            (self.occurrences.digest,)
        ]:
            raise LedgerError("occurrence_binding_mismatch")

    def _verify_memory_binding(self):
        if self._run("SELECT digest FROM n7_binding WHERE singleton=1") != [(self.memory.digest,)]:
            raise LedgerError("memory_binding_mismatch")

    def _memory_check(self, actor=None, *, write=False):
        self._check(actor)
        if self._memory is None:
            raise LedgerError("memory_unsupported")
        self._verify_memory_binding()
        if write:
            self._handoff_writable()
            self._window_open()

    def memory_view(self, actor, responsibility_id, offset, read_only):
        self._memory_check(actor)
        with self._transaction(write=False):
            return self._memory.view(
                (actor.principal_id, actor.workspace_id, responsibility_id), read_only, offset
            )

    def memory_recall(self, actor, responsibility_id, query):
        self._memory_check(actor)
        with self._transaction(write=False):
            return self._memory.recall(
                (actor.principal_id, actor.workspace_id, responsibility_id), query
            )

    def memory_receipt(self, actor, responsibility_id, command_id):
        self._memory_check(actor)
        with self._transaction(write=False):
            return self._memory.receipt(
                (actor.principal_id, actor.workspace_id, responsibility_id), command_id
            )

    def memory_command(self, actor, responsibility_id, envelope):
        self._memory_check(actor, write=True)
        key = (actor.principal_id, actor.workspace_id, responsibility_id)
        with self._transaction(write=False):
            original = self._memory.original(key, envelope)
        if original is not None:
            return original
        self._storage_capacity(
            reclaim=envelope.command.operation in {"reject", "delete", "withdraw"}
        )
        with self._u2_write():
            return self._memory.command(key, envelope)

    def expire_memory(self):
        self._memory_check(write=True)
        with self._u2_write():
            return self._memory.expire()

    def capture_memory_cut(self):
        """Trusted in-process evaluation seam. No native or worker export route."""
        self._memory_check()
        with self._transaction(write=False):
            if self._computer is not None:
                self._verify_computer_binding()
                self._computer.verify()
                if self._computer.active() is not None:
                    raise LedgerError("memory_cut_unavailable")
            self._verify_registration()
            self._verify_handoff()
            self._verify_binding()
            self._verify_accounting()
            self._verify_effects_binding()
            self._effects.verify()
            self._verify_u2_binding()
            self._u2.verify()
            self._verify_occurrence_binding()
            self._occurrences.verify()
            self._memory.verify()
        # G and the owner lifetime lock span all participating ledger writes.
        deadline = time.monotonic() + self.limits.transaction_ms / 1000

        def progress(status, *_):
            if (
                status in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED)
                or time.monotonic() >= deadline
            ):
                raise LedgerError("memory_cut_unavailable")

        try:
            with closing(sqlite3.connect(":memory:", isolation_level=None)) as target:
                self._connection.backup(target, pages=128, progress=progress, sleep=0)
                # Inspection mode keeps the live ledger read-only. Bind the
                # detached copy to the actual holder even in that mode.
                target.execute(
                    "UPDATE store_meta SET owner_incarnation=? WHERE singleton=1",
                    (self.owner_incarnation,),
                )
                target.execute(f"PRAGMA application_id={_MEMORY_INSPECTION_ID}")
                data = target.serialize()
        except sqlite3.Error:
            raise LedgerError("memory_cut_unavailable") from None
        # SQLite's in-memory deserializer requires rollback format (header
        # bytes 18 and 19). The application ID fences these inspection bytes.
        return data[:18] + b"\x01\x01" + data[20:]

    def memory_inspect_cut(self, actor, responsibility_id, image):
        self._memory_check(actor)
        key = (actor.principal_id, actor.workspace_id, responsibility_id)
        parent, _ = self._current(*key)
        if parent is None:
            raise LedgerError("not_found")
        if type(image) is not bytes or not 100 <= len(image) <= self.limits.ledger_bytes:
            raise LedgerError("memory_cut_unavailable")
        # Compare to the owner-captured image before SQLite sees the input.
        # Any change to the ledger or holder invalidates an earlier cut.
        if image != self.capture_memory_cut():
            raise LedgerError("memory_cut_unavailable")
        deadline = time.monotonic() + self.limits.transaction_ms / 1000
        with closing(sqlite3.connect(":memory:", isolation_level=None)) as target:
            try:
                target.deserialize(image)
                target.set_progress_handler(lambda: int(time.monotonic() >= deadline), 100)
                target.execute("PRAGMA trusted_schema=OFF")
                target.execute("PRAGMA temp_store=MEMORY")
                target.execute("PRAGMA query_only=ON")
                if (
                    target.execute("PRAGMA application_id").fetchone() != (_MEMORY_INSPECTION_ID,)
                    or target.execute("PRAGMA user_version").fetchone() != (self.schema_version,)
                    or target.execute("PRAGMA quick_check").fetchall() != [("ok",)]
                    or target.execute("PRAGMA foreign_key_check").fetchone() is not None
                ):
                    raise LedgerError("memory_cut_unavailable")
                store = MemoryStore(
                    run=lambda sql, args=(): target.execute(sql, args).fetchall(),
                    error=LedgerError,
                    current=self._current,
                    now=self._now,
                    artifact=None,
                    evaluation_expires_at=self.authority.evaluation_expires_at,
                )
                store.verify()
                return store.view(key, True, 0)
            except sqlite3.Error:
                raise LedgerError("memory_cut_unavailable") from None

    def _verify_computer_binding(self):
        if self._run("SELECT digest FROM n8_binding WHERE singleton=1") != [
            (self.computer.digest,)
        ]:
            raise LedgerError("computer_binding_mismatch")

    def _computer_check(self, actor=None, *, write=False):
        self._check(actor)
        if self._computer is None:
            raise LedgerError("computer_unsupported")
        self._verify_computer_binding()
        if write:
            self._handoff_writable()
            self._window_open()

    def computer_view(
        self, actor, responsibility_id, requires, read_only, runtime_ready, session_hash=None
    ):
        self._computer_check(actor)
        with self._transaction(write=False):
            return self._computer.view(
                (actor.principal_id, actor.workspace_id, responsibility_id),
                read_only,
                runtime_ready=runtime_ready,
                requires=requires,
                session_hash=session_hash,
            )

    def computer_receipt(self, actor, responsibility_id, command_id):
        self._computer_check(actor)
        with self._transaction(write=False):
            return self._computer.receipt(
                (actor.principal_id, actor.workspace_id, responsibility_id), command_id
            )

    def computer_artifact(self, actor, responsibility_id, run_id):
        self._computer_check(actor)
        with self._transaction(write=False):
            return self._computer.artifact(
                (actor.principal_id, actor.workspace_id, responsibility_id), run_id
            )

    def computer_command(
        self,
        actor,
        responsibility_id,
        envelope,
        runtime_ready,
        session_hash=None,
        session_expires_at=None,
    ):
        self._computer_check(actor, write=True)
        key = (actor.principal_id, actor.workspace_id, responsibility_id)
        with self._transaction(write=False):
            duplicate = self._computer.original(key, envelope)
        if duplicate is not None:
            return duplicate
        self._storage_capacity(
            reclaim=envelope.command.operation in {"takeover", "cancel", "withdraw"}
        )
        with self._u2_write():
            return self._computer.command(
                key,
                envelope,
                runtime_ready=runtime_ready,
                session_hash=session_hash,
                session_expires_at=session_expires_at,
            )

    def computer_heartbeat(self, actor, responsibility_id, heartbeat, runtime_ready, session_hash):
        self._computer_check(actor, write=True)
        if not runtime_ready:
            raise LedgerError("computer_runtime_unavailable")
        with self._u2_write():
            self._computer.heartbeat(
                (actor.principal_id, actor.workspace_id, responsibility_id), heartbeat, session_hash
            )

    def computer_active(self):
        self._computer_check()
        with self._transaction(write=False):
            return self._computer.active()

    def computer_advance(self, active, *, denied, fence_only=False):
        self._computer_check(write=True)
        with self._u2_write():
            return self._computer.advance(active, denied=denied, fence_only=fence_only)

    def computer_settle(self, job_id, result):
        self._computer_check(write=True)
        with self._u2_write():
            self._computer.settle(
                job_id,
                cleaned=result.cleaned,
                succeeded=result.succeeded,
                artifact=result.artifact,
                reason=result.reason,
            )

    def computer_restart(self, *, cleaned, cleanup_reason=None):
        # Safety-only reconciliation after stop confirmation. May discard a
        # reservation past the forward cutoff, but cannot dispatch or publish.
        self._computer_check()
        with self._transaction(write=True):
            self._computer.restart(cleaned=cleaned, cleanup_reason=cleanup_reason)

    def _occurrence_check(self, actor=None, *, write=False):
        self._check(actor)
        if self._occurrences is None:
            raise LedgerError("occurrences_unsupported")
        self._verify_occurrence_binding()
        if write:
            self._handoff_writable()
            self._window_open()

    def _occurrence_report(self, key, run_id):
        name = "decision_report.md"
        artifact = self._current_u2_artifact(key, run_id, name)
        if artifact is None:
            return None
        sha256, body = artifact
        return OccurrenceReport(name=name, sha256=sha256, bytes=len(body))

    def occurrence_view(self, actor, responsibility_id, read_only):
        self._occurrence_check(actor)
        self._u2_check(actor)
        with self._transaction(write=False):
            return self._occurrences.view(
                (actor.principal_id, actor.workspace_id, responsibility_id),
                read_only=read_only,
                report_artifact=self._occurrence_report,
            )

    def occurrence_receipt(self, actor, responsibility_id, command_id):
        self._occurrence_check(actor)
        with self._transaction(write=False):
            return self._occurrences.result(
                (actor.principal_id, actor.workspace_id, responsibility_id), command_id
            )

    def occurrence_command(self, actor, responsibility_id, envelope):
        self._occurrence_check(actor, write=True)
        key = (actor.principal_id, actor.workspace_id, responsibility_id)
        with self._transaction(write=False):
            original = self._occurrences.original(key, envelope)
        if original is not None:
            return original
        self._storage_capacity()
        with self._u2_write():

            def prepare_fake(**fields):
                return self._prepare_occurrence_fake(actor, **fields)

            return self._occurrences.command(key, envelope, prepare_fake=prepare_fake)

    def occurrence_candidates(self, cursor):
        self._occurrence_check()
        with self._transaction(write=False, budget_ms=self.handoff.limits.worker_transaction_ms):
            return self._occurrences.tick_candidates(cursor)

    def occurrence_tick(self, key, *, denied):
        self._occurrence_check(write=True)
        self._storage_capacity()
        with self._u2_write(budget_ms=self.handoff.limits.worker_transaction_ms):
            return self._occurrences.tick(key, denied=denied)

    def _occurrence_work_refusal(self, run_id):
        return self._occurrences.work_refusal(run_id)

    def _occurrence_effect_refusal(self, intent_id):
        return self._occurrences.effect_refusal(intent_id)

    def _occurrence_effect_linked(self, intent_id):
        return self._occurrences.effect_linked(intent_id)

    def effect_notice_current(self, intent_id):
        if self._occurrences is None:
            return True
        self._occurrence_check()
        with self._transaction(write=False):
            return self._occurrence_effect_refusal(intent_id) is None

    def _occurrence_fake_targets(self, account_id):
        return tuple(
            {"target": entry.target, "audience": entry.audience}
            for entry in self.effects.targets
            if entry.account_id == account_id and entry.operation == "message.send"
        )

    def _prepare_occurrence_fake(self, actor, *, key, record, notice_id, digest, target, audience):
        if {"target": target, "audience": audience} not in self._occurrence_fake_targets(
            actor.principal_id
        ):
            raise LedgerError("occurrence_target_not_supported")
        self._verify_effects_binding()
        now = datetime.fromisoformat(self._now())
        cutoff = datetime.fromisoformat(self.authority.evaluation_expires_at)
        forward = min(cutoff, now + timedelta(minutes=10)).isoformat()
        recovery = min(cutoff, now + timedelta(minutes=20)).isoformat()
        draft = notice_draft(notice_id, digest, target, audience)
        if self._run(
            """SELECT 1 FROM effect_attempts t JOIN effect_actions a USING(action_id)
            JOIN effect_intents i ON i.intent_id=t.intent_id
            WHERE i.account_id=? AND i.workspace_id=? AND i.responsibility_id=?
            AND json_extract(a.canonical_json,'$.operation')='message.send'
            AND json_extract(a.canonical_json,'$.subject')=?
            AND json_extract(a.canonical_json,'$.body')=? LIMIT 1""",
            (*key, draft["subject"], draft["body"]),
        ):
            raise LedgerError("occurrence_fake_preparation_unavailable")
        envelope = EffectCommandEnvelope.model_validate(
            dict(
                protocol_version="1.0",
                command_id=str(uuid4()),
                command=dict(
                    operation="request_intent",
                    request_id=str(uuid4()),
                    permission_name="One N6 fake notice",
                    accept_preparation=True,
                    expected_record_version=record.record_version,
                    expected_scope_version=record.scope_version,
                    expected_control_version=record.control_version,
                    forward_expires_at=forward,
                    recovery_expires_at=recovery,
                    draft=draft,
                ),
            )
        )
        result = self._effects.command(actor, key[2], envelope, notice_link_pending=True)
        if result.outcome != "applied" or result.intent_id is None:
            raise LedgerError("occurrence_fake_preparation_unavailable")
        return result.intent_id

    def _effect_check(self, *, actor=None, worker=None, write=False):
        self._check(actor)
        if self._effects is None:
            raise LedgerError("effects_unsupported")
        self._handoff_check(worker=worker, actor=actor)
        self._verify_effects_binding()
        if write:
            self._handoff_writable()
            self._storage_capacity()

    def _inbox_cursor(self, actor, filter_, anchor):
        fields = (
            "inbox-order-v1",
            actor.principal_id,
            actor.workspace_id,
            actor.instance_id,
            self.store_epoch,
            filter_,
            anchor,
        )
        binding = sha256(
            json.dumps(fields, ensure_ascii=False, separators=(",", ":")).encode()
        ).hexdigest()
        return base64.urlsafe_b64encode(f"{anchor}.{binding}".encode()).decode().rstrip("=")

    def _inbox_anchor(self, actor, filter_, after):
        try:
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,256}", after):
                raise ValueError()
            raw = base64.b64decode(
                after + "=" * (-len(after) % 4), altchars=b"-_", validate=True
            ).decode("ascii")
            anchor = raw.split(".", 1)[0]
            if len(anchor) != 36 or after != self._inbox_cursor(actor, filter_, anchor):
                raise ValueError()
        except ValueError:
            raise LedgerError("inbox_cursor_stale") from None
        return anchor

    def inbox_view(self, actor, filter_, after, read_only, awaiting_completion=()):
        self._effect_check(actor=actor)
        if self._occurrences is not None:
            self._occurrence_check(actor)
            self._u2_check(actor)
        with self._transaction(write=False):
            anchor = self._inbox_anchor(actor, filter_, after) if after is not None else None
            if filter_ == "reconciliation":
                items = tuple(
                    self._effects.inbox_reconciliation(
                        actor,
                        INBOX_LIMIT + 1,
                        after=anchor,
                        awaiting_completion=awaiting_completion,
                    )
                )
            else:
                if anchor and (read_only if filter_ == "decisions" else self._occurrences is None):
                    raise LedgerError("inbox_cursor_stale")
                decisions = (
                    self._effects.inbox_decisions(actor, INBOX_LIMIT + 1, after=anchor)
                    if not read_only and filter_ in (None, "decisions")
                    else []
                )
                remaining = INBOX_LIMIT + 1 - len(decisions)
                notice_state = {"results": "available", "acknowledged": "acknowledged"}.get(filter_)
                results = (
                    self._occurrences.inbox_results(
                        actor, remaining, self._occurrence_report, state=notice_state, after=anchor
                    )
                    if self._occurrences is not None and remaining and filter_ != "decisions"
                    else []
                )
                items = (*decisions, *results)
            has_more = len(items) > INBOX_LIMIT
            if filter_ is None:
                return InboxView(items=items[:INBOX_LIMIT], read_only=read_only, has_more=has_more)
            next_after = None
            if has_more:
                last = items[INBOX_LIMIT - 1]
                match last.kind:
                    case "decision":
                        anchor = last.approval_id
                    case "result":
                        anchor = last.notice_id
                    case "reconciliation":
                        anchor = last.attempt_id
                next_after = self._inbox_cursor(actor, filter_, anchor)
            return InboxPage(
                items=items[:INBOX_LIMIT],
                read_only=read_only,
                has_more=has_more,
                next_after=next_after,
            )

    def effect_view(self, actor, responsibility_id):
        self._effect_check(actor=actor)
        with self._transaction(write=False):
            return self._effects.view(actor, responsibility_id, read_only=self.read_only)

    def effect_detail(
        self,
        actor,
        responsibility_id,
        intent_id,
        action_id=None,
        approval_id=None,
        include_cost=False,
        include_review_expiry=False,
        *,
        include_availability=False,
    ):
        self._effect_check(actor=actor)
        with self._transaction(write=False):
            detail = self._effects.detail(
                actor, responsibility_id, intent_id, action_id=action_id, approval_id=approval_id
            )

            availability = "unavailable"
            if include_availability and not self.read_only:
                availability = self._effects.decision_availability(
                    actor, detail, include_review_expiry=include_review_expiry
                )
            if self._effects.outbound_detail_refusal(detail):
                detail = detail.model_copy(update={"action": None})
                if not detail.historical and detail.attempt is None:
                    linked = self._occurrences is not None and self._occurrence_effect_linked(
                        intent_id
                    )
                    availability = (
                        "outbound_notice_content_refused" if linked else "outbound_content_refused"
                    )
            if not include_availability:
                return detail
            cost = self._effects.message_cost(actor, detail) if include_cost else None
            return detail, availability, cost

    def effect_command(
        self, actor, responsibility_id, envelope, *, authority=None, owner_refusal=None
    ):
        self._effect_check(actor=actor, write=True)
        with self._transaction(write=True):
            return self._effects.command(
                actor, responsibility_id, envelope, authority=authority, owner_refusal=owner_refusal
            )

    def effect_result(self, actor, responsibility_id, command_id):
        self._effect_check(actor=actor)
        with self._transaction(write=False):
            return self._effects.result(
                (actor.principal_id, actor.workspace_id, responsibility_id),
                actor.principal_id,
                command_id,
            )

    def effect_ready(self, limit=1):
        self._effect_check()
        if type(limit) is not int or not 1 <= limit <= self.handoff.limits.discovery_rows:
            raise LedgerError("invalid_discovery_bounds")
        with self._transaction(write=False):
            return self._effects.ready(limit)

    def effect_admit(self, actor, responsibility_id, action_id, *, authority, owner_fence):
        self._effect_check(actor=actor, write=True)
        with self._transaction(write=True):
            return self._effects.admit(
                actor, responsibility_id, action_id, authority=authority, owner_fence=owner_fence
            )

    def effect_message_handoff_current(self, actor, responsibility_id, admission, authority):
        self._effect_check(actor=actor)
        with self._transaction(write=False):
            return self._effects.message_handoff_current(
                actor, responsibility_id, admission, authority
            )

    def effect_approval_facts(self, actor, responsibility_id, action_id):
        self._effect_check(actor=actor)
        with self._transaction(write=False):
            return self._effects.approval_authority_facts(
                (actor.principal_id, actor.workspace_id, responsibility_id), action_id
            )

    def effect_approved_ids(self, approval_ids):
        """Bounded nonsecret maintenance projection for RAM witness retirement."""
        self._effect_check()
        keys = tuple(approval_ids)
        if len(keys) > 32:
            raise ValueError("invalid witness bounds")
        if not keys:
            return frozenset()
        with self._transaction(write=False):
            return frozenset(
                row[0]
                for row in self._run(
                    "SELECT approval_id FROM effect_approvals WHERE status='approved' AND approval_id IN ("
                    + ",".join("?" for _ in keys)
                    + ")",
                    keys,
                )
            )

    def effect_record_evidence(self, fact, *, lookup_id=None):
        self._effect_check(write=True)
        with self._transaction(write=True):
            return self._effects.record_evidence(fact, lookup_id=lookup_id)

    def effect_record_no_handoff(self, facts):
        self._effect_check(write=True)
        if (
            not isinstance(facts, CheckedNoHandoff)
            or facts.owner_incarnation != self.owner_incarnation
        ):
            raise LedgerError("checked_owner_context_mismatch")
        with self._transaction(write=True):
            rows = self._run(
                "SELECT action_id,operation_id,owner_incarnation,owner_fence FROM effect_attempts WHERE attempt_id=?",
                (facts.attempt_id,),
            )
            if not rows or rows[0][2:] != (facts.owner_incarnation, facts.owner_fence):
                raise LedgerError("checked_owner_context_mismatch")
            if self._run(
                "SELECT 1 FROM effect_evidence WHERE attempt_id=? AND source='receiver'",
                (facts.attempt_id,),
            ):
                return False
            action_id, operation_id = rows[0][:2]
            raw, digest = self._run(
                "SELECT canonical_json,digest FROM effect_actions WHERE action_id=?", (action_id,)
            )[0]
            import hashlib
            from uuid import UUID

            receipt = UUID(
                bytes=hashlib.sha256(
                    ("aven-effects-no-handoff:" + facts.attempt_id).encode()
                ).digest()[:16],
                version=4,
            )
            fact = ProviderFact(
                receipt_id=str(receipt),
                receiver_id=self.effects.receiver_id,
                store_epoch=self.store_epoch,
                operation_id=operation_id,
                action_id=action_id,
                attempt_id=facts.attempt_id,
                digest=digest,
                target=json.loads(raw)["target"],
                outcome="failed",
                fixture_units=0,
                byte_count=0,
                usage_final=True,
                stopped=True,
                signature="0" * 64,
            )
            return self._effects.record_evidence(fact, local=True)

    def effect_lookup_handle(self, lookup_id):
        self._effect_check()
        with self._transaction(write=False):
            return self._effects.lookup_handle(lookup_id)

    def effect_lookup_complete(self, lookup_id, fact=None):
        self._effect_check(write=True)
        with self._transaction(write=True):
            return self._effects.lookup_complete(lookup_id, fact)

    def effect_intent_identity(self, intent_id):
        self._effect_check()
        with self._transaction(write=False):
            rows = self._run(
                "SELECT account_id,workspace_id,responsibility_id,generation FROM effect_intents WHERE intent_id=?",
                (intent_id,),
            )
            return rows[0] if rows else None

    def effect_prepare_candidates(self, limit):
        self._effect_check()
        if type(limit) is not int or not 1 <= limit <= self.limits.history_max:
            raise LedgerError("invalid_discovery_bounds")
        with self._transaction(write=False):
            return self._effects.prepare_candidates(limit)

    def effect_prepare_execute(self, worker, envelope, *, lease_view, denied=False):
        self._effect_check(worker=worker, write=True)
        with self._transaction(write=True, budget_ms=self.handoff.limits.worker_transaction_ms):
            return self._effects.prepare_execute(
                worker, envelope, lease_view=lease_view, denied=denied
            )

    def effect_prepare_renew_check(self, worker, request, *, lease_view):
        self._effect_check(worker=worker)
        with self._transaction(write=False):
            return self._effects.prepare_renew_check(worker, request, lease_view)

    def effect_prepare_result(self, worker, command_id, *, lease_view):
        self._effect_check(worker=worker)
        with self._transaction(write=False):
            return self._effects.prepare_result(
                worker, command_id, lease_view={} if self.read_only else lease_view
            )

    def effect_prepare_result_identity(self, worker, command_id):
        """Resolve only nonsecret scope before checking access to work input."""
        self._effect_check(worker=worker)
        with self._transaction(write=False):
            self._current_instance(worker)
            rows = self._run(
                "SELECT account_id,workspace_id,responsibility_id FROM effect_command_receipts WHERE principal_id=? AND command_id=?",
                ("worker:" + worker.worker_id, command_id),
            )
            if len(rows) > 1:
                raise LedgerError("command_conflict")
            return rows[0] if rows else None

    def effect_open_preparation_keys(self):
        self._effect_check()
        with self._transaction(write=False):
            return self._effects.open_preparation_keys()

    def effect_close_preparations(self, keys, basis):
        self._effect_check(write=True)
        with self._transaction(write=True):
            return self._effects.close_preparations(keys, basis)

    def effect_close_scoped_preparations(self, identity):
        self._effect_check(write=True)
        with self._transaction(write=True):
            keys = self._run(
                "SELECT p.intent_id,p.generation,p.preparation_no FROM effect_preparations p JOIN effect_intents i USING(intent_id) WHERE i.account_id=? AND i.workspace_id=? AND i.responsibility_id=? AND p.status='open'",
                tuple(identity[:3]),
            )
            return self._effects.close_preparations(keys, "account_access_lost")

    def effect_restart(self):
        self._effect_check(write=True)
        with self._transaction(write=True):
            return self._effects.restart()

    def effect_needs_fresh_review(self, action_id):
        self._effect_check(write=True)
        with self._transaction(write=True):
            return self._effects.needs_fresh_review(action_id)

    def effect_initialize_receiver(self, header_fingerprint):
        self._effect_check(write=True)
        with self._transaction(write=True):
            self._effects.initialize_receiver(header_fingerprint)

    def effect_receiver_state(self):
        self._effect_check()
        with self._transaction(write=False):
            return self._effects.receiver_state()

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
