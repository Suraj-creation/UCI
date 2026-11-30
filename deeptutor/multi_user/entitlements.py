"""Learner entitlement store: the seam that could one day open work kinds to learners.

Built in S1 and used only by tests (FIRST_SLICE.md 5.6 and 12.2). The file
``data/system/learner-entitlements.sqlite3`` is created only by
:meth:`EntitlementStore.issue`; no route, CLI or startup path calls it. The
reader opens the file ``mode=ro`` and answers ``None`` when it is absent. The
native access adapter consults :meth:`EntitlementStore.current` only when the
``learner_entitlements_enabled`` system flag is on and a caller passes a
``work_kind``; no product caller does (AC-37).

No age band is stored. The learning policy is the single source of the band and
is read at use (ARCHITECTURE.md 5.6). The consent-source, conflict, learner
narrowing and withdrawal rules of that section are S3 work and are not
implemented here; S1 fixes only the store shape so S3 needs no migration.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import os
from pathlib import Path
import sqlite3
import time
from typing import Callable, Literal, get_args
from uuid import uuid4

WorkKind = Literal["private_study_review", "guided_check", "study_suggestions"]
GrantorRole = Literal["guardian", "institution_admin"]

WORK_KINDS: frozenset[str] = frozenset(get_args(WorkKind))
GRANTOR_ROLES: frozenset[str] = frozenset(get_args(GrantorRole))
_FILENAME = "learner-entitlements.sqlite3"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS learner_entitlements (
  entitlement_id TEXT PRIMARY KEY,
  account_id TEXT NOT NULL, workspace_id TEXT NOT NULL,
  work_kind TEXT NOT NULL CHECK(work_kind IN ('private_study_review','guided_check','study_suggestions')),
  version INTEGER NOT NULL CHECK(version >= 1),
  granted_by TEXT NOT NULL,
  grantor_role TEXT NOT NULL CHECK(grantor_role IN ('guardian','institution_admin')),
  consent_record_id TEXT NOT NULL CHECK(length(consent_record_id) > 0),
  model_profile_id TEXT NOT NULL,
  issued_at REAL NOT NULL, expires_at REAL NOT NULL, revoked_at REAL,
  CHECK(expires_at > issued_at), CHECK(revoked_at IS NULL OR revoked_at >= issued_at),
  CHECK(granted_by != account_id)
) STRICT;
CREATE INDEX IF NOT EXISTS learner_entitlement_live
  ON learner_entitlements(account_id, workspace_id, work_kind) WHERE revoked_at IS NULL;
CREATE TABLE IF NOT EXISTS entitlement_events (
  entitlement_id TEXT NOT NULL REFERENCES learner_entitlements(entitlement_id),
  version INTEGER NOT NULL,
  action TEXT NOT NULL CHECK(action IN ('issue','revoke','expire','withdraw_consent','decline','pause','resume')),
  actor TEXT NOT NULL, at REAL NOT NULL,
  PRIMARY KEY(entitlement_id, version, action)
) STRICT;
"""

_COLUMNS = (
    "entitlement_id, account_id, workspace_id, work_kind, version, granted_by, grantor_role, "
    "consent_record_id, model_profile_id, issued_at, expires_at, revoked_at"
)


class EntitlementError(ValueError):
    """An entitlement could not be issued or revoked; ``code`` is a stable reason."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class Entitlement:
    entitlement_id: str
    account_id: str
    workspace_id: str
    work_kind: WorkKind
    version: int
    granted_by: str
    grantor_role: GrantorRole
    consent_record_id: str
    model_profile_id: str
    issued_at: float
    expires_at: float
    revoked_at: float | None


def default_path() -> Path:
    # Read per call so a patched system root (tests) is honoured.
    from . import paths

    return paths.SYSTEM_ROOT / _FILENAME


def _grantor_holds_authority(grantor_id: str, role: str, account_id: str) -> bool:
    """Authority is re-checked at use: the guardian link with ``manage_restrictions``, or an
    enabled admin account. S1 has no institution roster, so the admin role is the whole check."""
    from . import guardians, identity

    try:
        if role == "guardian":
            return guardians.guardian_can_access(grantor_id, account_id, "manage_restrictions")
        found = identity.get_user_by_id(grantor_id)
    except Exception:
        return False
    if found is None:
        return False
    record = found[1]
    return str(record.get("role") or "user") == "admin" and not record.get("disabled")


def _row(row: sqlite3.Row | tuple) -> Entitlement:
    return Entitlement(*row)


class EntitlementStore:
    def __init__(self, path: Path | None = None, *, clock: Callable[[], float] = time.time) -> None:
        self._path = Path(path) if path is not None else None
        self._clock = clock

    @property
    def path(self) -> Path:
        return self._path if self._path is not None else default_path()

    # -- writes (tests only in S1) -------------------------------------------------

    def issue(
        self,
        *,
        account_id: str,
        workspace_id: str,
        work_kind: str,
        granted_by: str,
        grantor_role: str,
        consent_record_id: str,
        model_profile_id: str,
        expires_at: float,
        issued_at: float | None = None,
    ) -> Entitlement:
        now = self._clock() if issued_at is None else float(issued_at)
        if work_kind not in WORK_KINDS:
            raise EntitlementError("invalid_work_kind")
        if grantor_role not in GRANTOR_ROLES:
            raise EntitlementError("invalid_grantor_role")
        if not account_id or not granted_by or granted_by == account_id:
            raise EntitlementError("self_issue" if granted_by == account_id else "invalid_account")
        if not isinstance(consent_record_id, str) or not consent_record_id.strip():
            raise EntitlementError("consent_required")
        if not isinstance(model_profile_id, str) or not model_profile_id.strip():
            raise EntitlementError("model_profile_required")
        if (
            isinstance(expires_at, bool)
            or not isinstance(expires_at, (int, float))
            or not math.isfinite(expires_at)
            or expires_at <= now
        ):
            raise EntitlementError("finite_future_expiry_required")
        if not _grantor_holds_authority(granted_by, grantor_role, account_id):
            raise EntitlementError("grantor_authority_required")
        entitlement_id = f"ent_{uuid4().hex}"
        connection = self._open_for_write()
        try:
            connection.execute("BEGIN IMMEDIATE")
            try:
                # A partial index cannot compare with ``now``, so the owner enforces
                # "one live entitlement per (account, workspace, kind)" here.
                for live_id, live_version, live_by, live_role, live_at in connection.execute(
                    "SELECT entitlement_id, version, granted_by, grantor_role, issued_at "
                    "FROM learner_entitlements WHERE account_id=? AND workspace_id=? "
                    "AND work_kind=? AND revoked_at IS NULL AND expires_at>?",
                    (account_id, workspace_id, work_kind, now),
                ).fetchall():
                    if _grantor_holds_authority(live_by, live_role, account_id):
                        raise EntitlementError("live_entitlement_exists")
                    # Inactive since its grantor lost authority: a current grantor re-issues it,
                    # which supersedes the old row (ARCHITECTURE.md 5.6, grantor authority at use).
                    connection.execute(
                        "UPDATE learner_entitlements SET revoked_at=?, version=? "
                        "WHERE entitlement_id=?",
                        (max(now, live_at), live_version + 1, live_id),
                    )
                    connection.execute(
                        "INSERT INTO entitlement_events VALUES (?,?,'revoke',?,?)",
                        (live_id, live_version + 1, granted_by, now),
                    )
                connection.execute(
                    f"INSERT INTO learner_entitlements ({_COLUMNS}) "
                    "VALUES (?,?,?,?,1,?,?,?,?,?,?,NULL)",
                    (
                        entitlement_id,
                        account_id,
                        workspace_id,
                        work_kind,
                        granted_by,
                        grantor_role,
                        consent_record_id.strip(),
                        model_profile_id.strip(),
                        now,
                        float(expires_at),
                    ),
                )
                connection.execute(
                    "INSERT INTO entitlement_events VALUES (?,1,'issue',?,?)",
                    (entitlement_id, granted_by, now),
                )
                connection.execute("COMMIT")
            except BaseException:
                connection.execute("ROLLBACK")
                raise
        finally:
            connection.close()
        return Entitlement(
            entitlement_id,
            account_id,
            workspace_id,
            work_kind,  # type: ignore[arg-type]
            1,
            granted_by,
            grantor_role,  # type: ignore[arg-type]
            consent_record_id.strip(),
            model_profile_id.strip(),
            now,
            float(expires_at),
            None,
        )

    def revoke(self, entitlement_id: str, *, actor: str) -> bool:
        """Mark one entitlement revoked as a new version. ``False`` when it is absent or
        already revoked. Idempotent."""
        if not self.path.exists():
            return False
        now = self._clock()
        connection = self._open_for_write()
        try:
            connection.execute("BEGIN IMMEDIATE")
            try:
                row = connection.execute(
                    "SELECT version, issued_at FROM learner_entitlements "
                    "WHERE entitlement_id=? AND revoked_at IS NULL",
                    (entitlement_id,),
                ).fetchone()
                if row is None:
                    connection.execute("ROLLBACK")
                    return False
                version = int(row[0]) + 1
                connection.execute(
                    "UPDATE learner_entitlements SET revoked_at=?, version=? WHERE entitlement_id=?",
                    (max(now, float(row[1])), version, entitlement_id),
                )
                connection.execute(
                    "INSERT INTO entitlement_events VALUES (?,?,'revoke',?,?)",
                    (entitlement_id, version, actor, now),
                )
                connection.execute("COMMIT")
            except BaseException:
                connection.execute("ROLLBACK")
                raise
        finally:
            connection.close()
        return True

    # -- reader ---------------------------------------------------------------------

    def current(
        self, account_id: str, workspace_id: str, work_kind: str, now: float | None = None
    ) -> Entitlement | None:
        """The live entitlement for exactly this account, workspace and kind, else ``None``.

        ``None`` for an absent file, an expired or revoked entitlement, another workspace or
        kind, and one whose grantor no longer holds the authority it held at issue. The file is
        opened read-only and never created.
        """
        if work_kind not in WORK_KINDS or not account_id:
            return None
        path = self.path
        if not path.exists():
            return None
        stamp = self._clock() if now is None else float(now)
        connection = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True, timeout=5)
        try:
            row = connection.execute(
                f"SELECT {_COLUMNS} FROM learner_entitlements WHERE account_id=? AND workspace_id=? "
                "AND work_kind=? AND revoked_at IS NULL AND issued_at<=? AND expires_at>? "
                "ORDER BY version DESC LIMIT 1",
                (account_id, workspace_id, work_kind, stamp, stamp),
            ).fetchone()
        finally:
            connection.close()
        if row is None:
            return None
        entitlement = _row(row)
        if not _grantor_holds_authority(
            entitlement.granted_by, entitlement.grantor_role, entitlement.account_id
        ):
            return None
        return entitlement

    # -- helpers --------------------------------------------------------------------

    def _open_for_write(self) -> sqlite3.Connection:
        path = self.path
        path.parent.mkdir(parents=True, exist_ok=True)
        created = not path.exists()
        connection = sqlite3.connect(path, timeout=5, isolation_level=None)
        if created:
            try:
                os.chmod(path, 0o600)  # owner-only, like the other system stores
            except OSError:
                pass
        connection.execute("PRAGMA foreign_keys=ON")
        connection.executescript(_SCHEMA)
        return connection


__all__ = [
    "Entitlement",
    "EntitlementError",
    "EntitlementStore",
    "GRANTOR_ROLES",
    "WORK_KINDS",
    "WorkKind",
    "default_path",
]
