"""Token-free native recheck: the real container sources, without the browser token."""

import json
from types import SimpleNamespace
from uuid import uuid4

import pytest

from tests.responsibility.conftest import handoff_registration
from tests.responsibility.test_handoff_ledger import checkpoint_env, envelope
from tests.responsibility.test_handoff_owner import Clock, hello
from tests.responsibility.test_owner import admit


@pytest.fixture
def native(tmp_path, write_marker, write_registration, monkeypatch, require_qualified_storage):
    """A version 2 owner over the real NativeResponsibilityAccess and native stores."""
    from deeptutor.app.container import NativeResponsibilityAccess
    from deeptutor.multi_user import identity
    from deeptutor.multi_user.context import user_from_token_payload
    from deeptutor.multi_user.paths import user_context
    from deeptutor.services import auth
    from deeptutor.services.responsibility.ledger import inspect_sqlite_runtime
    from deeptutor.services.responsibility.owner import ResponsibilityOwner
    from deeptutor.services.workspace.context import workspace_context

    runtime = inspect_sqlite_runtime()
    require_qualified_storage(runtime.version_admissible, str(runtime.reason))
    monkeypatch.setattr(auth, "AUTH_ENABLED", True)
    monkeypatch.setattr(auth, "AUTH_SECRET", "isolated-handoff-token-key")
    identity.save_user("handoff-bootstrap-" + uuid4().hex[:8], "fixture")
    tag = uuid4().hex[:8]
    names = ["handoff-one-" + tag, "handoff-two-" + tag]
    records = [identity.save_user(name, "fixture") for name in names]
    users, proofs = [], []
    access = NativeResponsibilityAccess()
    for name, record in zip(names, records):
        token = auth.create_token(name, record["role"], record["id"])
        payload = auth.decode_token(token)
        user = user_from_token_payload(payload)
        users.append(user)
        with user_context(user), workspace_context(""):
            proofs.append(access.capture_actor(payload, token))
    # Only the first account is allowlisted by the marker.
    marker = write_marker([records[0]["id"]])
    write_registration(
        marker, handoff_registration(json.loads(marker.read_text()), workers=("w_alpha", "w_beta"))
    )
    owner = ResponsibilityOwner(
        tmp_path,
        {"mode": "evaluation", "profile": "evaluation-v1"},
        native_enabled=access.enabled,
        workers=1,
        reload=False,
        access=access,
    )
    owner._monotonic = Clock()

    def patch_record(name, **fields):
        data = json.loads(identity.USERS_FILE.read_text())
        data[name].update(fields)
        identity.USERS_FILE.write_text(json.dumps(data))

    return SimpleNamespace(
        owner=owner,
        access=access,
        names=names,
        records=records,
        users=users,
        proofs=proofs,
        patch_record=patch_record,
    )


@pytest.mark.parametrize("token_free", [False, True], ids=["request", "worker"])
def test_admitted_work_keeps_its_provider_timeout(native, token_free):
    scope = (
        native.access.current_account(native.users[0].id, "", write=True)
        if token_free
        else native.access.current(native.proofs[0], write=True)
    )
    timeout = TimeoutError("provider deadline")
    with pytest.raises(TimeoutError) as failed:
        with scope:
            raise timeout
    assert failed.value is timeout


async def admitted(n):
    record = (await n.owner.command(n.proofs[0], admit())).record
    view = await n.owner.planning_handoff(n.proofs[0], record.responsibility_id)
    return record, view.assignments[0].assignment_id


async def view_of(n, record):
    return (await n.owner.planning_handoff(n.proofs[0], record.responsibility_id)).assignments[0]


def recheck(n, account_id, workspace_id="", *, write=True):
    with n.owner._recheck(account_id, workspace_id, write=write):
        return True


def create_workspace(user, name, *, archive=False):
    from deeptutor.multi_user.paths import user_context
    from deeptutor.services.workspace import get_content_workspace_service
    from deeptutor.services.workspace.activity import data_activity
    from deeptutor.services.workspace.context import workspace_context

    with user_context(user), workspace_context(""):
        catalog = get_content_workspace_service()
        ws = catalog.create_workspace(name)["workspace_id"]
        if archive:
            with data_activity(exclusive=True):
                catalog.update_workspace(ws, archived=True)
    return ws


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "case",
    [
        "absent_record",
        "disabled",
        "learner_preset",
        "learning_policy",
        "not_allowlisted",
        "workspace_not_owned",
        "workspace_archived_on_write",
    ],
)
async def test_token_free_recheck_applies_every_slice1_predicate_except_token(native, case):
    from deeptutor.multi_user import grants, identity
    from deeptutor.services.responsibility.access import DEFINITE_DENIALS, AccessError

    n = native
    await n.owner.start()
    try:
        one, two = (r["id"] for r in n.records)
        assert recheck(n, one) and recheck(n, one, write=False)
        workspace = ""
        if case == "absent_record":
            identity.delete_user(n.names[0])
        elif case == "disabled":
            n.patch_record(n.names[0], disabled=True)
        elif case == "learner_preset":
            n.patch_record(n.names[0], preset="learner")
        elif case == "learning_policy":
            grants.save_grant(one, grants.learner_grant(one))
        elif case == "not_allowlisted":
            # The container predicates allow this account; only the allowlist denies it.
            with n.access.current_account(two, "", write=True):
                pass
            one = two
        elif case == "workspace_not_owned":
            workspace = create_workspace(n.users[1], "Other account's workspace")
        elif case == "workspace_archived_on_write":
            workspace = create_workspace(n.users[0], "Archived workspace", archive=True)
            assert recheck(n, one, workspace, write=False)
        with pytest.raises(AccessError) as denied:
            recheck(n, one, workspace)
        assert denied.value.code == "access_denied" and denied.value.code in DEFINITE_DENIALS
        assert denied.value.outcome == "not_applied"
    finally:
        await n.owner.close()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "case",
    [
        "disabled",
        "learner_preset",
        "learning_policy",
        "workspace_archived",
        "absent_record",
        "not_owned",
    ],
)
async def test_bookkeeping_scope_carries_no_authority_but_needs_a_real_account_and_workspace(
    native, case
):
    """AC-67: a refusal reads the event under its key even after authority is gone (read-only)."""
    from deeptutor.multi_user import grants, identity
    from deeptutor.services.responsibility.access import AccessError
    from deeptutor.services.workspace.context import get_workspace_scope

    n = native
    one = n.records[0]["id"]
    workspace = ""
    if case == "disabled":
        n.patch_record(n.names[0], disabled=True)
    elif case == "learner_preset":
        n.patch_record(n.names[0], preset="learner")
    elif case == "learning_policy":
        grants.save_grant(one, grants.learner_grant(one))
    elif case == "workspace_archived":
        workspace = create_workspace(n.users[0], "Archived workspace", archive=True)
    elif case == "absent_record":
        identity.delete_user(n.names[0])
    else:
        workspace = create_workspace(n.users[1], "Other account's workspace")
    if case in {"absent_record", "not_owned"}:
        with (
            pytest.raises(AccessError) as gone,
            n.access.bookkeeping_account(one, workspace, write=False),
        ):
            pytest.fail("a missing account or a foreign workspace has no store to read")
        assert gone.value.code == "access_denied"
    else:
        with pytest.raises(AccessError) as denied:
            with n.access.current_account(one, workspace, write=True):
                pass
        assert denied.value.code == "access_denied" or case == "workspace_archived"
        with n.access.bookkeeping_account(one, workspace, write=False) as current:
            assert current.workspace_id == workspace
            assert get_workspace_scope().workspace_id == workspace
    # A write scope is never opened through this door.
    with (
        pytest.raises(AccessError) as write,
        n.access.bookkeeping_account(n.records[1]["id"], "", write=True),
    ):
        pytest.fail("bookkeeping is read-only")
    assert write.value.code == "native_source_unavailable"


@pytest.mark.asyncio
async def test_expired_browser_session_does_not_stop_planning(native):
    from jose import jwt
    from pydantic import SecretStr

    from deeptutor.services import auth
    from deeptutor.services.responsibility.access import AccessError
    from deeptutor.services.responsibility.handoff_models import RenewRequest

    n = native
    await n.owner.start()
    try:
        record, aid = await admitted(n)
        expired = jwt.encode(
            {"sub": n.names[0], "uid": n.records[0]["id"], "role": "user", "exp": 1},
            auth.AUTH_SECRET,
            algorithm="HS256",
        )
        browser = n.proofs[0].model_copy(update={"token": SecretStr(expired)})
        with pytest.raises(AccessError, match="authentication_required"):
            await n.owner.snapshot(browser)
        proof = await hello(n.owner)
        assert (await n.owner.worker_discover(proof)).handles == (aid,)
        claimed = await n.owner.worker_command(proof, envelope("claim", aid))
        assert claimed.outcome == "applied"
        step = await n.owner.worker_command(proof, checkpoint_env(aid, 1, claimed.fence, 1))
        assert step.outcome == "applied"
        renewed = await n.owner.worker_renew(
            proof,
            RenewRequest(
                protocol_version="1.0", assignment_id=aid, attempt_no=1, fence=claimed.fence
            ),
        )
        assert renewed.lease_remaining_ms == 30000
    finally:
        await n.owner.close()


@pytest.mark.asyncio
async def test_definite_denial_closes_attempt_account_access_lost(native):
    n = native
    await n.owner.start()
    try:
        record, aid = await admitted(n)
        proof = await hello(n.owner)
        claimed = await n.owner.worker_command(proof, envelope("claim", aid))
        n.patch_record(n.names[0], disabled=True)
        lost = await n.owner.worker_command(proof, checkpoint_env(aid, 1, claimed.fence, 1))
        assert (lost.outcome, lost.reason) == ("rejected", "account_access_lost")
        assert (lost.closure.attempt_no, lost.closure.close_basis) == (1, "account_access_lost")
        assert (aid, 1) not in n.owner._leases.snapshot(n.owner._monotonic())
        n.owner._monotonic.offset += 1
        assert (await n.owner.worker_discover(proof)).handles == ()
        again = await n.owner.worker_command(proof, envelope("claim", aid))
        assert (again.outcome, again.reason) == ("rejected", "account_access_lost")
        n.patch_record(n.names[0], disabled=False)
        current = await view_of(n, record)
        assert (current.status, current.attempt_count) == ("queued", 1)
        assert [(a.status, a.close_basis) for a in current.attempts] == [
            ("interrupted", "account_access_lost")
        ]
    finally:
        await n.owner.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("source", ["identity", "grant", "workspace"])
async def test_transient_identity_or_workspace_failure_refuses_not_applied_and_leaves_attempt_open(
    native, monkeypatch, source
):
    from deeptutor.multi_user import grants, identity
    from deeptutor.multi_user.paths import user_context
    from deeptutor.services.responsibility.access import AccessError
    from deeptutor.services.workspace.activity import data_activity

    n = native
    await n.owner.start()
    try:
        record, aid = await admitted(n)
        proof = await hello(n.owner)
        claimed = await n.owner.worker_command(proof, envelope("claim", aid))
        step = checkpoint_env(aid, 1, claimed.fence, 1)
        expected = "workspace_unavailable" if source == "workspace" else "native_source_unavailable"
        with monkeypatch.context() as m:
            if source == "identity":

                def broken(uid):
                    raise identity.NativeIdentityStorageError("native_identity_unavailable")

                m.setattr(identity, "read_current_native_record", broken)
            elif source == "grant":

                def broken(uid):
                    raise grants.GrantStorageError("unavailable")

                m.setattr(grants, "load_grant", broken)
            if source == "workspace":
                with user_context(n.users[0]), data_activity(exclusive=True):
                    with pytest.raises(AccessError) as refused:
                        await n.owner.worker_command(proof, step)
            else:
                with pytest.raises(AccessError) as refused:
                    await n.owner.worker_command(proof, step)
        assert (refused.value.code, refused.value.outcome) == (expected, "not_applied")
        with pytest.raises(Exception) as missing:
            await n.owner.worker_result(proof, step.command_id)
        assert (missing.value.code, missing.value.outcome) == ("original_unresolved", "unknown")
        current = await view_of(n, record)
        assert current.ownership == "active" and current.attempts[0].status == "open"
        assert current.attempts[0].usage.checkpoints == 0
        assert (await n.owner.worker_command(proof, step)).outcome == "applied"
    finally:
        await n.owner.close()


@pytest.mark.asyncio
async def test_recheck_runs_under_g_before_canonical_transaction(native, monkeypatch):
    from deeptutor.multi_user import identity
    from deeptutor.services.responsibility.arbitration import CONTROL
    from deeptutor.services.responsibility.ledger import SQLiteLedger
    from deeptutor.services.workspace import activity

    n = native
    await n.owner.start()
    try:
        record, aid = await admitted(n)
        proof = await hello(n.owner)
        observations = []
        read, acquire, run = (
            identity.read_current_native_record,
            activity.acquire_activity,
            SQLiteLedger._run,
        )

        def observed_read(uid):
            observations.append(("source", CONTROL.owns_operation(n.owner)))
            return read(uid)

        def observed_acquire(**kwargs):
            observations.append(("activity", CONTROL.owns_operation(n.owner)))
            return acquire(**kwargs)

        def observed_run(self, query, parameters=()):
            if query in ("BEGIN", "BEGIN IMMEDIATE"):
                observations.append((query, CONTROL.owns_operation(n.owner)))
            return run(self, query, parameters)

        monkeypatch.setattr(identity, "read_current_native_record", observed_read)
        monkeypatch.setattr(activity, "acquire_activity", observed_acquire)
        monkeypatch.setattr(SQLiteLedger, "_run", observed_run)
        assert (await n.owner.worker_command(proof, envelope("claim", aid))).outcome == "applied"
        # Identity pre-read, then the native recheck, then one decision transaction.
        assert observations == [
            ("BEGIN", True),
            ("source", True),
            ("activity", True),
            ("BEGIN IMMEDIATE", True),
        ]
    finally:
        await n.owner.close()


@pytest.mark.asyncio
async def test_bookkeeping_scope_is_unavailable_while_a_data_migration_needs_recovery(native):
    """F4: an unrecovered store is never evidence that no Practice event exists."""
    from deeptutor.multi_user.paths import user_context
    from deeptutor.services.responsibility.access import AccessError
    from deeptutor.services.workspace.data_migration import _journal_root

    n = native
    one = n.records[0]["id"]
    with n.access.bookkeeping_account(one, "", write=False):
        pass  # nothing pending: opens
    with user_context(n.users[0]):
        journal = _journal_root() / ("2" * 32)
        journal.mkdir(parents=True, exist_ok=True)
        (journal / "operation.json").write_text(
            json.dumps(
                {"id": "2" * 32, "status": "transferring", "created_at": "2026-01-01T00:00:00Z"}
            )
        )
    for unreadable in (False, True):
        if unreadable:
            (journal / "operation.json").write_text("{ truncated journal")
        with (
            pytest.raises(AccessError) as unavailable,
            n.access.bookkeeping_account(one, "", write=False),
        ):
            pytest.fail("a store under recovery is not readable as empty")
        assert unavailable.value.code == "workspace_unavailable"


class _Entitlements:
    """A reader that records every question and answers from a set of live scopes."""

    def __init__(self, *live):
        self.live = set(live)
        self.asked = []

    def current(self, account_id, workspace_id, work_kind, now=None):
        self.asked.append((account_id, workspace_id, work_kind))
        return object() if (account_id, workspace_id, work_kind) in self.live else None


@pytest.mark.asyncio
@pytest.mark.parametrize("learner_case", ["learner_preset", "learning_policy"])
async def test_entitlement_seam_is_closed_for_students_with_the_flag_off_and_on(
    native, learner_case
):
    """AC-9 (adapter part): the flag, the work kind and a live entitlement are all required, and
    every other predicate still holds; every product call (no work kind) stays refused."""
    from deeptutor.app.container import NativeResponsibilityAccess
    from deeptutor.multi_user import grants
    from deeptutor.services.responsibility.access import DEFINITE_DENIALS, AccessError

    n = native
    one = n.records[0]["id"]
    if learner_case == "learner_preset":
        n.patch_record(n.names[0], preset="learner")
    else:
        grants.save_grant(one, grants.learner_grant(one))
    live = _Entitlements((one, "", "guided_check"))

    def refused(access, **kwargs):
        with pytest.raises(AccessError) as denied:
            with access.current_account(one, "", write=True, **kwargs):
                pass
        with pytest.raises(AccessError) as via_proof:
            with access.current(n.proofs[0], write=True, **kwargs):
                pass
        assert denied.value.code == via_proof.value.code == "access_denied"
        assert denied.value.code in DEFINITE_DENIALS

    # Flag off (the default adapter), with and without a live entitlement and a work kind.
    refused(n.access)
    refused(n.access, work_kind="guided_check")
    off = NativeResponsibilityAccess(entitlements=live)
    refused(off, work_kind="guided_check")
    assert live.asked == []  # a closed flag never even reads the store
    # Flag on, no entitlement: refused. A work kind is required: the product call is refused
    # even when a live entitlement exists.
    on = NativeResponsibilityAccess(entitlements_enabled=True, entitlements=live)
    refused(on)
    assert live.asked == []
    refused(on, work_kind="private_study_review")  # live for another kind only
    refused(
        NativeResponsibilityAccess(entitlements_enabled=True, entitlements=_Entitlements()),
        work_kind="guided_check",
    )
    # Only a test that names the kind with a live entitlement, flag on, is admitted.
    with on.current_account(one, "", write=True, work_kind="guided_check"):
        pass
    with on.current(n.proofs[0], write=True, work_kind="guided_check"):
        pass
    # A truthy-but-not-True flag is not on, and an unreadable store is a refusal.
    refused(
        NativeResponsibilityAccess(entitlements_enabled="yes", entitlements=live),
        work_kind="guided_check",
    )

    class Broken:
        def current(self, *args, **kwargs):
            raise OSError("unreadable")

    refused(
        NativeResponsibilityAccess(entitlements_enabled=True, entitlements=Broken()),
        work_kind="guided_check",
    )


@pytest.mark.asyncio
async def test_a_live_entitlement_never_relaxes_the_other_predicates(native):
    from deeptutor.app.container import NativeResponsibilityAccess
    from deeptutor.services.responsibility.access import AccessError

    n = native
    one = n.records[0]["id"]
    n.patch_record(n.names[0], preset="learner", disabled=True)
    live = _Entitlements((one, "", "guided_check"))
    on = NativeResponsibilityAccess(entitlements_enabled=True, entitlements=live)
    with pytest.raises(AccessError) as disabled:
        with on.current_account(one, "", write=True, work_kind="guided_check"):
            pass
    assert disabled.value.code == "access_denied"
    n.patch_record(n.names[0], disabled=False)
    archived = create_workspace(n.users[0], "Archived", archive=True)
    live.live.add((one, archived, "guided_check"))
    with on.current_account(one, archived, write=False, work_kind="guided_check"):
        pass
    with pytest.raises(AccessError):
        with on.current_account(one, archived, write=True, work_kind="guided_check"):
            pass


def test_the_container_reads_the_entitlement_flag_and_warns_when_it_is_on(caplog):
    import logging

    from deeptutor.app.container import ApplicationContainer
    from deeptutor.runtime.coordination import CoordinationSettings, MemoryCoordinator

    def build(system):
        return ApplicationContainer(
            settings=CoordinationSettings.from_runtime_settings({}, {}),
            coordinator=MemoryCoordinator(lease_ttl_seconds=30),
            worker_id="w",
            system_settings=system,
        )

    with caplog.at_level(logging.WARNING, logger="deeptutor.app.container"):
        off = build({})
        assert off.responsibility_access._entitlements_enabled is False
        assert not [r for r in caplog.records if r.getMessage() == "entitlements.flag"]
        assert (
            build(
                {"learner_entitlements_enabled": "true"}
            ).responsibility_access._entitlements_enabled
            is False
        )
        on = build({"learner_entitlements_enabled": True})
    assert on.responsibility_access._entitlements_enabled is True
    flagged = [r for r in caplog.records if r.getMessage() == "entitlements.flag"]
    assert len(flagged) == 1 and flagged[0].levelno == logging.WARNING
    assert flagged[0].enabled is True  # the field FIRST_SLICE.md 9.1 names
