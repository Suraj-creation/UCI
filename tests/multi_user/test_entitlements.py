"""AC-37: the learner entitlement store and the static proof that no product caller opens the seam."""

from __future__ import annotations

from pathlib import Path
import re
import sqlite3

import pytest

from deeptutor.multi_user import entitlements as ent
from deeptutor.multi_user import guardians
from deeptutor.multi_user.entitlements import EntitlementError, EntitlementStore

NOW = 1_000_000.0
LATER = NOW + 3600


@pytest.fixture
def people(mu_isolated_root):
    from deeptutor.multi_user.identity import save_user

    save_user("root", "hash", role="admin")
    return {
        "admin": save_user("inst-admin", "hash", role="admin")["id"],
        "guardian": save_user("guardian", "hash")["id"],
        "weak": save_user("weak-guardian", "hash")["id"],
        "stranger": save_user("stranger", "hash")["id"],
        "learner": save_user("learner", "hash", preset="learner")["id"],
    }


@pytest.fixture
def store(mu_isolated_root, people):
    guardians.authorize_guardian(people["guardian"], people["learner"], {"manage_restrictions"})
    guardians.authorize_guardian(people["weak"], people["learner"], {"view_reports"})
    return EntitlementStore(clock=lambda: NOW)


def issue(store, people, **overrides):
    fields = {
        "account_id": people["learner"],
        "workspace_id": "ws1",
        "work_kind": "guided_check",
        "granted_by": people["guardian"],
        "grantor_role": "guardian",
        "consent_record_id": "consent-1",
        "model_profile_id": "profile-9-12",
        "expires_at": LATER,
    }
    fields.update(overrides)
    return store.issue(**fields)


def test_the_store_file_exists_only_after_an_issue(store, people):
    assert not store.path.exists()
    assert store.current(people["learner"], "ws1", "guided_check") is None
    assert not store.path.exists()  # the reader never creates it
    assert store.revoke("ent_missing", actor=people["guardian"]) is False
    assert not store.path.exists()
    granted = issue(store, people)
    assert store.path.exists()
    assert store.path.name == "learner-entitlements.sqlite3"
    assert store.path.parent.name == "system"
    assert granted.version == 1 and granted.revoked_at is None
    assert store.current(people["learner"], "ws1", "guided_check") == granted


def test_the_reader_opens_the_file_read_only(store, people):
    issue(store, people)
    uri = f"{store.path.resolve().as_uri()}?mode=ro"
    connection = sqlite3.connect(uri, uri=True)
    try:
        with pytest.raises(sqlite3.OperationalError):
            connection.execute("DELETE FROM learner_entitlements")
    finally:
        connection.close()
    assert store.current(people["learner"], "ws1", "guided_check") is not None


@pytest.mark.parametrize(
    "overrides, code",
    [
        ({"granted_by": "$learner"}, "self_issue"),
        ({"granted_by": "$weak"}, "grantor_authority_required"),  # view_reports only
        ({"granted_by": "$stranger"}, "grantor_authority_required"),  # no link at all
        ({"consent_record_id": ""}, "consent_required"),
        ({"consent_record_id": "   "}, "consent_required"),
        ({"expires_at": NOW}, "finite_future_expiry_required"),
        ({"expires_at": NOW - 1}, "finite_future_expiry_required"),
        ({"expires_at": float("inf")}, "finite_future_expiry_required"),
        ({"expires_at": float("nan")}, "finite_future_expiry_required"),
        ({"work_kind": "mastery"}, "invalid_work_kind"),
        ({"grantor_role": "teacher"}, "invalid_grantor_role"),
        ({"grantor_role": "institution_admin"}, "grantor_authority_required"),  # a guardian
        ({"granted_by": "$admin", "grantor_role": "guardian"}, "grantor_authority_required"),
        ({"model_profile_id": ""}, "model_profile_required"),
    ],
)
def test_every_issue_refusal_is_raised_and_writes_nothing(store, people, overrides, code):
    resolved = {
        key: (people[value[1:]] if isinstance(value, str) and value.startswith("$") else value)
        for key, value in overrides.items()
    }
    with pytest.raises(EntitlementError) as refused:
        issue(store, people, **resolved)
    assert refused.value.code == code
    assert not store.path.exists()


def test_an_institution_admin_can_issue_and_a_second_live_grant_is_refused(store, people):
    granted = issue(store, people, granted_by=people["admin"], grantor_role="institution_admin")
    assert granted.grantor_role == "institution_admin"
    with pytest.raises(EntitlementError) as duplicate:
        issue(store, people)  # same account, workspace and kind, still live
    assert duplicate.value.code == "live_entitlement_exists"
    # Another kind and another workspace are independent grants.
    issue(store, people, work_kind="study_suggestions")
    issue(store, people, workspace_id="ws2")
    rows = sqlite3.connect(store.path).execute("SELECT count(*) FROM learner_entitlements")
    assert rows.fetchone()[0] == 3


def test_a_revoked_or_expired_grant_can_be_replaced(store, people):
    first = issue(store, people)
    assert store.revoke(first.entitlement_id, actor=people["guardian"]) is True
    assert store.revoke(first.entitlement_id, actor=people["guardian"]) is False  # idempotent
    second = issue(store, people)
    assert second.entitlement_id != first.entitlement_id
    later = EntitlementStore(store.path, clock=lambda: LATER + 1)
    assert later.current(people["learner"], "ws1", "guided_check") is None  # expired
    third = later.issue(
        account_id=people["learner"],
        workspace_id="ws1",
        work_kind="guided_check",
        granted_by=people["guardian"],
        grantor_role="guardian",
        consent_record_id="consent-2",
        model_profile_id="profile",
        expires_at=LATER * 2,
    )
    assert later.current(people["learner"], "ws1", "guided_check") == third


def test_the_reader_returns_none_for_expired_revoked_and_other_scope(store, people):
    granted = issue(store, people)
    learner = people["learner"]
    assert store.current(learner, "ws1", "guided_check", NOW + 1) == granted
    assert store.current(learner, "ws1", "guided_check", LATER) is None  # expired at expiry
    assert store.current(learner, "ws1", "guided_check", NOW - 1) is None  # not yet issued
    assert store.current(learner, "ws2", "guided_check") is None  # other workspace
    assert store.current(learner, "ws1", "private_study_review") is None  # other kind
    assert store.current(people["stranger"], "ws1", "guided_check") is None  # other account
    assert store.current(learner, "ws1", "not_a_kind") is None
    assert store.revoke(granted.entitlement_id, actor=people["guardian"])
    assert store.current(learner, "ws1", "guided_check") is None  # revoked
    rows = sqlite3.connect(store.path).execute(
        "SELECT version, action FROM entitlement_events ORDER BY version"
    )
    assert rows.fetchall() == [(1, "issue"), (2, "revoke")]


def test_grantor_authority_is_rechecked_at_every_use(store, people):
    learner = people["learner"]
    by_guardian = issue(store, people)
    assert store.current(learner, "ws1", "guided_check") == by_guardian
    guardians.revoke_relationships_for_user(people["guardian"], reason="test")
    assert store.current(learner, "ws1", "guided_check") is None  # grantor_authority_lost
    # An institution admin who is disabled or demoted loses the authority too.
    issue(store, people, granted_by=people["admin"], grantor_role="institution_admin")
    assert store.current(learner, "ws1", "guided_check") is not None
    from deeptutor.multi_user import identity

    assert identity.set_role("inst-admin", "user")
    assert store.current(learner, "ws1", "guided_check") is None


def test_the_store_keeps_no_age_band_and_refuses_a_self_grant_in_the_schema(store, people):
    issue(store, people)
    connection = sqlite3.connect(store.path)
    columns = [row[1] for row in connection.execute("PRAGMA table_info(learner_entitlements)")]
    assert "age_band" not in columns and "age" not in columns
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(
            "INSERT INTO learner_entitlements VALUES ('e','a','w','guided_check',1,'a',"
            "'guardian','c','p',1,2,NULL)"
        )
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(
            "INSERT INTO learner_entitlements VALUES ('e','a','w','guided_check',1,'g',"
            "'guardian','','p',1,2,NULL)"
        )


def test_replacing_a_guardian_link_requires_a_new_permission(store, people):
    first = issue(store, people)
    guardian, learner = people["guardian"], people["learner"]
    guardians.revoke_relationships_for_user(guardian, reason="relationship ended")
    guardians.authorize_guardian(guardian, learner, {"manage_restrictions"})
    reopened = EntitlementStore(store.path, clock=lambda: NOW)
    assert reopened.current(learner, "ws1", "guided_check") is None
    replacement = issue(reopened, people)
    assert replacement.entitlement_id != first.entitlement_id
    assert reopened.current(learner, "ws1", "guided_check") == replacement


def test_the_seam_is_off_by_default_in_system_settings():
    from deeptutor.services.config.runtime_settings import DEFAULT_SYSTEM_SETTINGS

    assert DEFAULT_SYSTEM_SETTINGS["learner_entitlements_enabled"] is False


def test_only_the_scoped_practice_suggestion_handler_can_name_a_work_kind():
    """All other work and background callers retain the S1 learner barrier."""
    import ast

    root = Path(ent.__file__).resolve().parents[1]
    offenders = []
    for path in root.rglob("*.py"):
        if "__pycache__" in path.parts:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
            if name in {"current", "current_account"} and any(
                keyword.arg == "work_kind" for keyword in node.keywords
            ):
                if path == root / "app" / "learning_offers.py" and name == "current":
                    containing = next(
                        (
                            fn
                            for fn in ast.walk(tree)
                            if isinstance(fn, ast.FunctionDef)
                            and fn.lineno <= node.lineno <= fn.end_lineno
                            and fn.name == "learner_practice"
                        ),
                        None,
                    )
                    if containing is not None:
                        continue
                offenders.append(f"{path.relative_to(root)}:{node.lineno}")
    assert offenders == []
    # The adapter itself must keep its optional parameter, or the assertion proves nothing.
    container = (root / "app" / "container.py").read_text(encoding="utf-8")
    assert re.search(r"def current\(self, proof, \*, write, work_kind=None\)", container)
    assert re.search(
        r"def current_account\(self, account_id, workspace_id, \*, write, work_kind", container
    )
