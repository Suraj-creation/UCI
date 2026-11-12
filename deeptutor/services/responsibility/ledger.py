"""Private, single owner-thread canonical tracking ledger.

Only the owner may import/open this connector in production. A CheckedActor is
not an auth mechanism: the required context assertion must establish current G,
source/workspace checks and lifetime native ownership before every entry point.
Returned values are detached; the lifetime connection never crosses threads.
"""

from __future__ import annotations

import base64
from contextlib import contextmanager
from dataclasses import dataclass, fields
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
class ExecutionOutcome:
    result: CommandResult
    duplicate: bool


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


def _schema_statements():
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
    ) -> SQLiteLedger:
        assert_owner_context()
        if not inspect_sqlite_runtime().version_admissible:
            raise LedgerError("unsupported_sqlite_runtime")
        if not isinstance(authority, ScopeAuthority) or not isinstance(limits, LedgerLimits):
            raise ValueError("qualified binding and finite limits required")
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
                        "INSERT INTO store_meta VALUES (1,1,?,?,?,?,0,?)",
                        (
                            store_id,
                            authority.instance_id,
                            self.store_epoch,
                            owner_incarnation,
                            self._now(),
                        ),
                    )
            meta = self._read_meta(allow_uninitialized=initialize)
            if not meta[6]:
                if not initialize or read_only:
                    raise LedgerError("store_initialization_incomplete")
                with self._transaction(write=True):
                    self._verify_schema(anchor_only=True)
                    for statement in _schema_statements():
                        self._run(statement)
                    self._run("PRAGMA user_version=1")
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
    def _transaction(self, *, write: bool):
        if self._connection.in_transaction:
            raise LedgerError("nested_transaction_unavailable", outcome="unknown")
        deadline = time.monotonic() + self.limits.transaction_ms / 1000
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
                row[:4] != (1, 1, self.store_id, self.authority.instance_id)
                or row[6] not in (0, 1)
                or version != (1 if row[6] else 0)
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
        expected = [_META_SQL] if anchor_only else [_META_SQL, *_schema_statements()]
        expected_objects = []
        for statement in expected:
            match = re.match(r"CREATE (TABLE|TRIGGER) (\w+)", statement)
            expected_objects.append((match[1].lower(), match[2], " ".join(statement.split())))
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
        if (
            self.path.stat().st_size >= self.limits.ledger_bytes
            or (
                Path(str(self.path) + "-wal").exists()
                and Path(str(self.path) + "-wal").stat().st_size >= self.limits.wal_bytes
            )
            or shutil.disk_usage(self.path.parent).free < self.limits.min_free_bytes
        ):
            raise LedgerError("capacity_exhausted")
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
            return ExecutionOutcome(result, False)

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
