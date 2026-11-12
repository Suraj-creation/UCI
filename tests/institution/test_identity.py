"""Institutional identity on real PostgreSQL (A5, A11 item 4, G7)."""

from __future__ import annotations

import pytest
import sqlalchemy as sa

from deeptutor.institution.context import OperatorPrincipal, TenantContext
from deeptutor.institution.db import tables, unit_of_work
from deeptutor.institution.errors import (
    AuthRequired,
    InvalidCredentials,
    InvalidToken,
    RateLimited,
    SessionRevoked,
)
from deeptutor.institution.identity import ratelimit
from deeptutor.institution.identity.pg import AuthIdentityRepository, PersonRepository
from deeptutor.institution.identity.security import WeakPassword, hash_password

from .conftest import deliver

pytestmark = pytest.mark.pg_integration
PASSWORD = "correct horse battery staple"


def make_person(runtime, email="learner@example.org", password=PASSWORD, verified=True) -> str:
    with unit_of_work(runtime.engine) as conn:
        people = PersonRepository(conn)
        person_id = people.create(email, display_name="Asha", status="active")
        AuthIdentityRepository(conn).set_password(person_id, hash_password(password))
        if verified:
            people.mark_verified(person_id)
    return person_id


def test_login_issues_session_and_access_token(inst_runtime) -> None:
    person_id = make_person(inst_runtime)
    issued = inst_runtime.identity.login("Learner@Example.org ", PASSWORD, ip="10.0.0.1")
    auth = inst_runtime.identity.authenticate(issued.access_token)
    assert auth.principal.person_id == person_id
    assert auth.principal.session_id == issued.session_id


def test_unknown_account_and_wrong_password_look_identical(inst_runtime) -> None:
    make_person(inst_runtime)
    with pytest.raises(InvalidCredentials) as unknown:
        inst_runtime.identity.login("nobody@example.org", PASSWORD, ip="10.0.0.2")
    with pytest.raises(InvalidCredentials) as wrong:
        inst_runtime.identity.login("learner@example.org", "wrong password!!", ip="10.0.0.2")
    assert (unknown.value.code, unknown.value.message) == (wrong.value.code, wrong.value.message)


def test_refresh_rotates_and_reuse_revokes_the_session(inst_runtime) -> None:
    make_person(inst_runtime)
    first = inst_runtime.identity.login("learner@example.org", PASSWORD, ip="10.0.0.3")
    second = inst_runtime.identity.refresh(first.refresh_token)
    assert second.refresh_token != first.refresh_token
    assert second.session_id == first.session_id
    # Presenting the rotated token again revokes the whole session (theft signal).
    with pytest.raises(SessionRevoked):
        inst_runtime.identity.refresh(first.refresh_token)
    with pytest.raises(SessionRevoked):
        inst_runtime.identity.refresh(second.refresh_token)
    with pytest.raises(SessionRevoked):
        inst_runtime.identity.authenticate(second.access_token)


def test_revocation_takes_effect_on_next_request(inst_runtime) -> None:
    person_id = make_person(inst_runtime)
    issued = inst_runtime.identity.login("learner@example.org", PASSWORD, ip="10.0.0.4")
    admin = TenantContext(inst_runtime.tenant_id, OperatorPrincipal("op", "cli"))
    with unit_of_work(inst_runtime.engine) as conn:
        assert inst_runtime.identity.revoke_person_sessions(conn, admin, person_id, "suspended") == 1
    with pytest.raises(SessionRevoked):
        inst_runtime.identity.authenticate(issued.access_token)


def test_logout_one_and_all(inst_runtime) -> None:
    make_person(inst_runtime)
    a = inst_runtime.identity.login("learner@example.org", PASSWORD, ip="10.0.0.5")
    b = inst_runtime.identity.login("learner@example.org", PASSWORD, ip="10.0.0.5")
    inst_runtime.identity.logout(inst_runtime.identity.authenticate(a.access_token).principal)
    with pytest.raises(SessionRevoked):
        inst_runtime.identity.authenticate(a.access_token)
    principal_b = inst_runtime.identity.authenticate(b.access_token).principal
    inst_runtime.identity.logout(principal_b, everywhere=True)
    with pytest.raises(SessionRevoked):
        inst_runtime.identity.authenticate(b.access_token)


def test_reset_is_identical_for_unknown_and_revokes_all_sessions(inst_runtime) -> None:
    make_person(inst_runtime)
    issued = inst_runtime.identity.login("learner@example.org", PASSWORD, ip="10.0.0.6")
    assert inst_runtime.identity.request_reset("ghost@example.org", ip="10.0.0.6") == []
    outbound = inst_runtime.identity.request_reset("learner@example.org", ip="10.0.0.6")
    assert len(outbound) == 1  # caller returns 204 either way
    (token,) = deliver(inst_runtime, outbound)
    inst_runtime.identity.confirm_reset(token, "a brand new passphrase")
    with pytest.raises(SessionRevoked):
        inst_runtime.identity.authenticate(issued.access_token)
    with pytest.raises(InvalidToken):  # single use
        inst_runtime.identity.confirm_reset(token, "another new passphrase")
    inst_runtime.identity.login("learner@example.org", "a brand new passphrase", ip="10.0.0.6")


def test_expired_reset_token_is_refused(inst_runtime) -> None:
    make_person(inst_runtime)
    (token,) = deliver(inst_runtime, inst_runtime.identity.request_reset("learner@example.org", ip="10.0.0.7"))
    with unit_of_work(inst_runtime.engine) as conn:
        conn.execute(tables.email_token.update().values(expires_at=sa.func.now() - sa.text("interval '1 minute'")))
    with pytest.raises(InvalidToken):
        inst_runtime.identity.confirm_reset(token, "a brand new passphrase")


def test_email_verification_flow(inst_runtime) -> None:
    person_id = make_person(inst_runtime, verified=False)
    (token,) = deliver(inst_runtime, inst_runtime.identity.request_verify("learner@example.org", ip="10.0.0.8"))
    inst_runtime.identity.confirm_verify(token)
    with inst_runtime.engine.connect() as conn:
        assert PersonRepository(conn).get(person_id)["email_verified_at"] is not None


def test_login_rate_limit_and_progressive_backoff(inst_runtime) -> None:
    make_person(inst_runtime)
    for _ in range(ratelimit.FAILURE_THRESHOLD):
        with pytest.raises(InvalidCredentials):
            inst_runtime.identity.login("learner@example.org", "wrong password!!", ip="10.0.0.9")
    with pytest.raises(RateLimited) as info:  # even the right password waits now
        inst_runtime.identity.login("learner@example.org", PASSWORD, ip="10.0.0.9")
    assert int(info.value.headers["Retry-After"]) >= 1
    ratelimit.reset_all()
    limit, _ = ratelimit.LIMITS["login.ip"]
    for n in range(limit):  # distinct accounts: only the per-IP window can trip
        with pytest.raises(InvalidCredentials):
            inst_runtime.identity.login(f"ghost{n}@example.org", "whatever password", ip="10.9.9.9")
    with pytest.raises(RateLimited):
        inst_runtime.identity.login("ghost-last@example.org", "whatever password", ip="10.9.9.9")


def test_password_policy_and_missing_token(inst_runtime) -> None:
    with pytest.raises(WeakPassword):
        hash_password("short")
    with pytest.raises(AuthRequired):
        inst_runtime.identity.authenticate(None)
    with pytest.raises(AuthRequired):
        inst_runtime.identity.authenticate("not-a-jwt")


def test_sessions_are_tenant_scoped(inst_runtime, two_tenants) -> None:
    """A token minted for tenant A's deployment is useless with tenant B's tid."""
    from deeptutor.institution.identity import IdentityService

    make_person(inst_runtime)
    issued = inst_runtime.identity.login("learner@example.org", PASSWORD, ip="10.0.0.10")
    other = IdentityService(inst_runtime.engine, two_tenants["b"], inst_runtime.identity.secret)
    with pytest.raises(AuthRequired):
        other.authenticate(issued.access_token)
