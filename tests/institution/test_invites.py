"""Invitation primitive on real PostgreSQL (A7, A11 item 5, G6, CUJ 1-2)."""

from __future__ import annotations

import pytest
import sqlalchemy as sa

from deeptutor.institution.context import OperatorPrincipal, PersonPrincipal, TenantContext
from deeptutor.institution.db import tables, unit_of_work
from deeptutor.institution.errors import AuthRequired, Conflict, Denied, InvalidToken
from deeptutor.institution.identity.pg import AuthIdentityRepository, PersonRepository
from deeptutor.institution.identity.security import hash_password
from deeptutor.institution.invites import create_invite, invite_status, revoke_invite
from deeptutor.institution.mail.outbox import SuppressionRepository

from .conftest import deliver
from .test_identity import PASSWORD, make_person

pytestmark = pytest.mark.pg_integration
OP = OperatorPrincipal("op-1", "cli-1")


def _invite(runtime, email, role="learner", principal=OP):
    ctx = TenantContext(runtime.tenant_id, principal)
    with unit_of_work(runtime.engine) as conn:
        invite_id, outbound = create_invite(conn, ctx, email=email, role_key=role)
    (token,) = deliver(runtime, [outbound])
    return invite_id, token


def _membership(runtime, email):
    t, p = tables.membership, tables.person
    with runtime.engine.connect() as conn:
        return conn.execute(
            sa.select(t).join(p, p.c.id == t.c.person_id).where(p.c.primary_email == email)
        ).mappings().first()


def test_owner_invite_by_operator_creates_account_on_claim(inst_runtime) -> None:
    _, token = _invite(inst_runtime, "lead@fintech.example", role="owner")
    preview = inst_runtime.invites.preview(token, ip="1.1.1.1")
    assert preview == {
        "organization": "Tenant A", "role_key": "owner",
        "email": "l***@fintech.example", "account_exists": False,
    }
    result = inst_runtime.invites.claim(token, ip="1.1.1.1", password=PASSWORD)
    assert result["created_account"] is True
    membership = _membership(inst_runtime, "lead@fintech.example")
    assert membership["status"] == "active" and membership["role_key"] == "owner"
    inst_runtime.identity.login("lead@fintech.example", PASSWORD, ip="1.1.1.1")
    message = inst_runtime.mailer.sent[-1]
    assert message.to == "lead@fintech.example"
    assert message.from_name == "Tenant A on AVEN"


@pytest.mark.parametrize("role", ["owner", "admin"])
def test_people_cannot_invite_privileged_roles(inst_runtime, role) -> None:
    person = PersonPrincipal(make_person(inst_runtime), "s")
    with pytest.raises(Denied):
        _invite(inst_runtime, "x@example.org", role=role, principal=person)


def test_operator_cannot_invite_admin(inst_runtime) -> None:
    with pytest.raises(Denied):
        _invite(inst_runtime, "x@example.org", role="admin")


def test_claim_with_a_different_verified_account_fails(inst_runtime) -> None:
    make_person(inst_runtime, email="invited@example.org")
    make_person(inst_runtime, email="intruder@example.org")
    _, token = _invite(inst_runtime, "invited@example.org")
    with pytest.raises(AuthRequired):
        inst_runtime.invites.claim(token, ip="1.1.1.2")
    intruder = inst_runtime.identity.authenticate(
        inst_runtime.identity.login("intruder@example.org", PASSWORD, ip="1.1.1.2").access_token
    )
    with pytest.raises(Denied) as info:
        inst_runtime.invites.claim(token, ip="1.1.1.2", authenticated=intruder)
    assert info.value.code == "invite.email_mismatch"
    owner = inst_runtime.identity.authenticate(
        inst_runtime.identity.login("invited@example.org", PASSWORD, ip="1.1.1.2").access_token
    )
    inst_runtime.invites.claim(token, ip="1.1.1.2", authenticated=owner)
    assert _membership(inst_runtime, "invited@example.org")["status"] == "active"


def test_preregistered_unverified_account_cannot_capture_membership(inst_runtime) -> None:
    """An attacker pre-registers the victim's address without verifying it."""
    attacker_password = "attacker chosen password"
    victim_id = make_person(inst_runtime, email="victim@example.org", password=attacker_password, verified=False)
    attacker_session = inst_runtime.identity.login("victim@example.org", attacker_password, ip="6.6.6.6")
    _, token = _invite(inst_runtime, "victim@example.org")
    # Only the inbox owner has the token. Claiming replaces the credentials and
    # revokes every session the pre-registration created.
    inst_runtime.invites.claim(token, ip="1.1.1.3", password="victim's real passphrase")
    from deeptutor.institution.errors import InvalidCredentials, SessionRevoked

    with pytest.raises(SessionRevoked):
        inst_runtime.identity.authenticate(attacker_session.access_token)
    with pytest.raises(InvalidCredentials):
        inst_runtime.identity.login("victim@example.org", attacker_password, ip="1.1.1.3")
    with inst_runtime.engine.connect() as conn:
        assert PersonRepository(conn).get(victim_id)["email_verified_at"] is not None


def test_expired_revoked_and_reused_tokens_fail(inst_runtime) -> None:
    _, reused = _invite(inst_runtime, "a@example.org")
    inst_runtime.invites.claim(reused, ip="1.1.1.4", password=PASSWORD)
    with pytest.raises(InvalidToken):
        inst_runtime.invites.claim(reused, ip="1.1.1.4", password=PASSWORD)

    revoked_id, revoked = _invite(inst_runtime, "b@example.org")
    with unit_of_work(inst_runtime.engine) as conn:
        revoke_invite(conn, TenantContext(inst_runtime.tenant_id, OP), revoked_id)
    with pytest.raises(InvalidToken):
        inst_runtime.invites.claim(revoked, ip="1.1.1.4", password=PASSWORD)
    assert _membership(inst_runtime, "b@example.org")["status"] == "ended"

    _, expired = _invite(inst_runtime, "c@example.org")
    with unit_of_work(inst_runtime.engine) as conn:
        conn.execute(tables.invite.update().values(expires_at=sa.func.now() - sa.text("interval '1 day'")))
    with pytest.raises(InvalidToken):
        inst_runtime.invites.claim(expired, ip="1.1.1.4", password=PASSWORD)


def test_reinvite_revokes_the_older_token(inst_runtime) -> None:
    _, old = _invite(inst_runtime, "d@example.org")
    _, new = _invite(inst_runtime, "d@example.org")
    with pytest.raises(InvalidToken):
        inst_runtime.invites.claim(old, ip="1.1.1.5", password=PASSWORD)
    inst_runtime.invites.claim(new, ip="1.1.1.5", password=PASSWORD)


def test_active_member_cannot_be_reinvited_and_suppressed_address_refused(inst_runtime) -> None:
    _, token = _invite(inst_runtime, "e@example.org")
    inst_runtime.invites.claim(token, ip="1.1.1.6", password=PASSWORD)
    with pytest.raises(Conflict) as info:
        _invite(inst_runtime, "e@example.org")
    assert info.value.code == "invite.already_member"
    with unit_of_work(inst_runtime.engine) as conn:
        SuppressionRepository(conn).suppress("bounced@example.org", "hard_bounce")
    with pytest.raises(Conflict) as info:
        _invite(inst_runtime, "bounced@example.org")
    assert info.value.code == "mail.suppressed"


def test_new_account_claim_requires_a_password(inst_runtime) -> None:
    _, token = _invite(inst_runtime, "f@example.org")
    with pytest.raises(InvalidToken) as info:
        inst_runtime.invites.claim(token, ip="1.1.1.7")
    assert info.value.code == "password.required"


def test_invites_and_memberships_are_tenant_scoped(inst_runtime, two_tenants) -> None:
    invite_id, _ = _invite(inst_runtime, "g@example.org")
    other = TenantContext(two_tenants["b"], OP)
    from deeptutor.institution.errors import NotFound

    with inst_runtime.engine.connect() as conn:
        with pytest.raises(NotFound):
            invite_status(conn, other, invite_id)
        assert invite_status(conn, TenantContext(inst_runtime.tenant_id, OP), invite_id)["delivery"] == "sent"
