"""Guardian permission for a learner-initiated check of due Practice items."""

from __future__ import annotations

from collections.abc import Callable
from contextlib import closing, contextmanager
from dataclasses import dataclass
import math
import sqlite3

from deeptutor.services.responsibility.arbitration import CONTROL

from . import grants, guardians, identity
from .entitlements import EntitlementError, EntitlementStore

KIND = "study_suggestions"
PURPOSE = "check_due_practice"


@dataclass(frozen=True)
class StudyConsent:
    record_id: str
    revision: str
    learner: str
    workspace: str
    relationship: str
    purpose: str
    age_band: str
    expires_at: float
    status: str


ConsentReader = Callable[[str, str, str], StudyConsent | None]


class StudyPermissions(EntitlementStore):
    def __init__(self, *args, consent_reader: ConsentReader | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        # No G4 authority is configured in the shipping application. An institution
        # must resolve age, disputes and withdrawal through its own approved source.
        self.consent_reader = consent_reader

    def _consent(self, learner: str, workspace: str, guardian: str) -> StudyConsent:
        relationship = guardians.authorized_relationship_id(
            guardian, learner, "manage_restrictions"
        )
        grantor = identity.read_current_native_record(guardian)
        if relationship is None or grantor is None or grantor[1]["role"] != "user":
            raise EntitlementError("relationship_unavailable")
        if self.consent_reader is None:
            raise EntitlementError("policy_unavailable")
        consent = self.consent_reader(learner, workspace, relationship)
        policy = grants.inspect_grant(learner).get("learning_policy") or {}
        if (
            consent is None
            or consent.status != "verified"
            or not consent.record_id
            or not consent.revision
            or consent.age_band not in grants.LEARNING_AGE_BANDS
            or consent.age_band != policy.get("age_band")
            or "chat" not in policy.get("allowed_surfaces", ())
            or (consent.learner, consent.workspace, consent.relationship, consent.purpose)
            != (learner, workspace, relationship, PURPOSE)
            or not math.isfinite(consent.expires_at)
            or consent.expires_at <= self._clock()
        ):
            raise EntitlementError("consent_unavailable")
        return consent

    def propose(
        self,
        learner: str,
        workspace: str,
        guardian: str,
        expires_at: float,
        previous_id: str | None = None,
        previous_version: int | None = None,
    ):
        with CONTROL.source_update():
            consent = self._consent(learner, workspace, guardian)
            row = self._latest(learner, workspace)
            seen = (
                (row["entitlement_id"], row["version"])
                if row and row["relationship_id"] == consent.relationship
                else (None, None)
            )
            if seen != (previous_id, previous_version):
                raise EntitlementError("permission_changed")
            if expires_at > consent.expires_at:
                raise EntitlementError("outside_consent_window")
            return self.issue(
                account_id=learner,
                workspace_id=workspace,
                work_kind=KIND,
                granted_by=guardian,
                grantor_role="guardian",
                consent_record_id=consent.record_id,
                model_profile_id="practice_schedule_only",
                expires_at=expires_at,
                study_consent=(consent.relationship, consent.revision),
            )

    def _latest(self, learner: str, workspace: str) -> dict | None:
        if not self.path.exists():
            return None
        with closing(sqlite3.connect(f"{self.path.resolve().as_uri()}?mode=ro", uri=True)) as db:
            if not db.execute(
                "SELECT 1 FROM sqlite_schema WHERE type='table' AND name='study_permission_choices'"
            ).fetchone():
                return None
            db.row_factory = sqlite3.Row
            row = db.execute(
                "SELECT e.*, c.state, c.consent_revision, c.last_checked, g.relationship_id, "
                "(SELECT request_id FROM study_suggestion_checks s WHERE s.entitlement_id=e.entitlement_id "
                "ORDER BY s.rowid DESC LIMIT 1) AS last_request_id "
                "FROM learner_entitlements e JOIN study_permission_choices c USING(entitlement_id) "
                "JOIN entitlement_guardian_links g USING(entitlement_id) "
                "WHERE account_id=? AND workspace_id=? AND work_kind=? ORDER BY e.rowid DESC LIMIT 1",
                (learner, workspace, KIND),
            ).fetchone()
            return dict(row) if row else None

    def _verify(self, row: dict):
        if (
            row["revoked_at"] is not None
            or not row["issued_at"] <= self._clock() < row["expires_at"]
        ):
            raise EntitlementError("permission_ended")
        consent = self._consent(row["account_id"], row["workspace_id"], row["granted_by"])
        if (consent.record_id, consent.revision, consent.relationship) != (
            row["consent_record_id"],
            row["consent_revision"],
            row["relationship_id"],
        ):
            raise EntitlementError("consent_scope_changed")

    def report(self, learner: str, workspace: str, actor: str):
        with CONTROL.source_update():
            if actor != learner and not guardians.guardian_can_access(
                actor, learner, "manage_restrictions"
            ):
                raise EntitlementError("relationship_unavailable")
            row = self._latest(learner, workspace)
            if (
                row
                and actor != learner
                and row["relationship_id"]
                != guardians.authorized_relationship_id(actor, learner, "manage_restrictions")
            ):
                row = None
            if not row:
                reason = "no_permission" if self.consent_reader else "policy_unavailable"
                if actor != learner:
                    try:
                        self._consent(learner, workspace, actor)
                    except EntitlementError as exc:
                        reason = exc.code
                return {"reason": reason, "permission": None}
            try:
                self._verify(row)
                reason = "available"
            except EntitlementError as exc:
                reason = exc.code
            return {
                "reason": reason,
                "permission": {
                    key: row[key]
                    for key in (
                        "entitlement_id",
                        "account_id",
                        "workspace_id",
                        "version",
                        "granted_by",
                        "expires_at",
                        "state",
                        "last_checked",
                    )
                },
                "last_request_id": row["last_request_id"] if actor == learner else None,
                "purpose": PURPOSE,
            }

    def decide(
        self, learner, workspace, actor, entitlement_id, version, action, *, expires_at=None
    ):
        with CONTROL.source_update():
            row = self._latest(learner, workspace)
            if not row or row["entitlement_id"] != entitlement_id or row["version"] != version:
                raise EntitlementError("permission_changed")
            allowed = {
                "accept": ("proposed",),
                "decline": ("proposed",),
                "pause": ("accepted",),
                "resume": ("paused",),
                "stop": ("proposed", "accepted", "paused"),
                "revoke": ("proposed", "accepted", "paused"),
                "limit": ("proposed", "accepted", "paused"),
            }
            if action in {"revoke", "limit"}:
                if (
                    actor != row["granted_by"]
                    or guardians.authorized_relationship_id(actor, learner, "manage_restrictions")
                    != row["relationship_id"]
                ):
                    raise EntitlementError("relationship_unavailable")
            elif actor != learner:
                raise EntitlementError("learner_required")
            if row["state"] not in allowed.get(action, ()) or row["revoked_at"] is not None:
                raise EntitlementError("permission_changed")
            if action in {"accept", "resume"}:
                self._verify(row)
            if action == "limit" and (
                expires_at is None or not self._clock() < expires_at < row["expires_at"]
            ):
                raise EntitlementError("shorter_window_required")
            state = {
                "accept": "accepted",
                "decline": "declined",
                "pause": "paused",
                "resume": "accepted",
                "stop": "stopped",
                "revoke": "revoked",
                "limit": row["state"],
            }[action]
            now = self._clock()
            ended = max(row["issued_at"], now) if action in {"stop", "decline", "revoke"} else None
            with closing(self._open_for_write()) as db, db:
                db.execute("BEGIN IMMEDIATE")
                if not db.execute(
                    "UPDATE learner_entitlements SET version=version+1, revoked_at=?, expires_at=? "
                    "WHERE entitlement_id=? AND version=? AND revoked_at IS NULL",
                    (
                        ended,
                        expires_at if action == "limit" else row["expires_at"],
                        entitlement_id,
                        version,
                    ),
                ).rowcount:
                    raise EntitlementError("permission_changed")
                db.execute(
                    "UPDATE study_permission_choices SET state=? WHERE entitlement_id=?",
                    (state, entitlement_id),
                )
                db.execute(
                    "INSERT INTO study_permission_decisions VALUES (?,?,?,?,?,?)",
                    (entitlement_id, version + 1, action, actor, now, expires_at),
                )

    def current(self, account_id, workspace_id, work_kind, now=None):
        if work_kind != KIND:
            return None
        with CONTROL.source_update():
            row = self._latest(account_id, workspace_id)
            if not row or row["state"] != "accepted":
                return None
            try:
                self._verify(row)
            except EntitlementError:
                return None
            return super().current(account_id, workspace_id, work_kind, now)

    @contextmanager
    def use(self, learner, workspace, entitlement_id, version):
        with CONTROL.source_update():
            if not self.path.is_file():
                raise EntitlementError("permission_changed")
            with closing(sqlite3.connect(self.path, isolation_level=None)) as db, db:
                db.execute("BEGIN IMMEDIATE")

                def verify():
                    current = self.current(learner, workspace, KIND)
                    if not current or (current.entitlement_id, current.version) != (
                        entitlement_id,
                        version,
                    ):
                        raise EntitlementError("permission_changed")

                verify()
                db.row_factory = sqlite3.Row
                yield db
                verify()

    @staticmethod
    def check_receipt(db, permission_id, request_id):
        return db.execute(
            "SELECT * FROM study_suggestion_checks WHERE entitlement_id=? AND request_id=?",
            (permission_id, request_id),
        ).fetchone()

    @staticmethod
    def record_check(db, permission_id, request_id, version, checked_at, item_id, digest):
        db.execute(
            "INSERT INTO study_suggestion_checks VALUES (?,?,?,?,?,?)",
            (permission_id, request_id, version, checked_at, item_id, digest),
        )
        db.execute(
            "UPDATE study_permission_choices SET last_checked=? WHERE entitlement_id=?",
            (checked_at, permission_id),
        )
