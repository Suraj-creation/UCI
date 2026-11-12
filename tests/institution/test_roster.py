"""S6 roster import (sub-draft D §D4–§D7, §D12), on real PostgreSQL."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import pytest
import sqlalchemy as sa

from deeptutor.institution import config as release_flow
from deeptutor.institution.context import (
    OperatorPrincipal,
    PersonPrincipal,
    SystemPrincipal,
    TenantContext,
)
from deeptutor.institution.db import tables as T
from deeptutor.institution.db import unit_of_work
from deeptutor.institution.errors import InstitutionError
from deeptutor.institution.ids import new_id
from deeptutor.institution.invites import InviteClaims
from deeptutor.institution.people import service as people
from deeptutor.institution.people.roster import RosterTooLarge

from .conftest import deliver
from .test_authz_context import assign, member
from .test_config_release import load
from .test_identity import PASSWORD, make_person

pytestmark = pytest.mark.pg_integration

HEADER = "email,given_name,family_name,role,run,external_user_id,adult_confirmed,group\n"


def csv(*lines: str) -> bytes:
    return (HEADER + "\n".join(lines) + "\n").encode()


def setup_programme(rt, *, roster_source: bool = True) -> tuple[TenantContext, str]:
    """The example programme applied, cohort-01 and cohort-02 open, one group."""
    owner_person, owner_membership = member(rt, "owner")
    op_ctx = TenantContext(rt.tenant_id, OperatorPrincipal("op", "cli"))
    release_id, _ = release_flow.submit(rt.engine, op_ctx, load("professional_programme_example.yaml"))
    release_flow.decide(rt.engine, TenantContext(rt.tenant_id, PersonPrincipal(owner_person, "s")),
                        release_id, approve=True)
    release_flow.apply(rt.engine, op_ctx, release_id)
    with unit_of_work(rt.engine) as conn:
        run = conn.execute(T.run.select()).mappings().one()
        conn.execute(T.run.update().values(status="open"))
        period_id = new_id()
        conn.execute(T.period.insert().values(id=period_id, tenant_id=rt.tenant_id, key="cohort-02-dates",
                                              period_label="dates", starts_at=date(2027, 4, 1),
                                              ends_at=date(2027, 7, 1)))
        conn.execute(T.run.insert().values(id=new_id(), tenant_id=rt.tenant_id, key="cohort-02",
                                           definition_version_id=run["definition_version_id"],
                                           period_id=period_id, display_label="Cohort 02", status="open"))
        conn.execute(T.person_group.insert().values(id=new_id(), tenant_id=rt.tenant_id, key="team-a",
                                                    run_id=run["id"], label="Team A"))
        if roster_source:
            conn.execute(T.readiness_fact.insert().values(
                id=new_id(), tenant_id=rt.tenant_id, fact_key="roster_source", value="lms_csv_export",
                stated_by=f"person:{owner_person}", stated_at=datetime.now(UTC)))
    return TenantContext(rt.tenant_id, PersonPrincipal(owner_person, "s")), owner_membership


def counts(rt) -> dict[str, int]:
    with rt.engine.connect() as conn:
        return {t.name: conn.execute(sa.select(sa.func.count()).select_from(t)).scalar_one()
                for t in (T.person, T.membership, T.invite, T.enrollment, T.assignment, T.person_group_member)}


def run_id(rt, key: str) -> str:
    with rt.engine.connect() as conn:
        return conn.execute(sa.select(T.run.c.id).where(T.run.c.key == key)).scalar_one()


def preview(rt, ctx, actor, data, default_run=None):
    return people.preview(rt.engine, ctx, actor_membership_id=actor, data=data, default_run_key=default_run)


def outcomes(result) -> list[tuple[int, str, list[str]]]:
    return [(r["line_no"], r["outcome"], r["reasons"]) for r in result["rows"]]


def test_preview_writes_nothing_and_classifies_every_row(inst_runtime) -> None:
    rt = inst_runtime
    ctx, actor = setup_programme(rt)
    _, active_learner = member(rt, "learner", email="active@example.org")
    _, suspended = member(rt, "learner", email="paused@example.org")
    with unit_of_work(rt.engine) as conn:
        conn.execute(T.membership.update().where(T.membership.c.id == suspended).values(status="suspended"))
        conn.execute(T.email_suppression.insert().values(email="bounced@example.org", reason="hard_bounce"))
    before = counts(rt)
    result = preview(rt, ctx, actor, csv(
        "new@example.org,Ravi,K,learner,cohort-01,ext-1,yes,team-a",       # 2 invite
        "Active@Example.org,,,learner,cohort-01,,Y,",                      # 3 add_to_run
        "paused@example.org,,,learner,cohort-01,,yes,",                    # 4 suspended
        "teacher@example.org,,,instructor,cohort-01,,,",                   # 5 invite (instructor)
        "minor@example.org,,,learner,cohort-01,,no,",                      # 6 adult
        "new@example.org,,,learner,cohort-01,,yes,",                       # 7 duplicate
        "x@example.org,,,owner,cohort-01,,yes,",                           # 8 role
        "y@example.org,,,learner,nope,,yes,",                              # 9 run
        "bounced@example.org,,,learner,cohort-01,,yes,",                   # 10 undeliverable
        "z@example.org,See http://evil,,learner,cohort-01,,yes,",          # 11 name
        "w@example.org,,,learner,cohort-01,,yes,ghost",                    # 12 group
    ))
    assert counts(rt) == before  # D12-1
    got = outcomes(result)
    assert got[0][:2] == (2, "invite")
    assert got[1][:2] == (3, "add_to_run")
    assert got[2] == (4, "reject", ["row.member_suspended"])
    assert got[3][:2] == (5, "invite")
    assert got[4] == (6, "reject", ["row.adult_unconfirmed"])
    assert got[5] == (7, "reject", ["row.duplicate_in_file"])
    assert got[6] == (8, "reject", ["row.role_invalid"])
    assert got[7] == (9, "reject", ["row.run_unknown"])
    assert got[8] == (10, "reject", ["row.undeliverable"])
    assert got[9] == (11, "reject", ["row.name_invalid"])
    assert got[10] == (12, "reject", ["row.group_unknown"])
    assert result["counts"] == {"invite": 2, "add_to_run": 1, "reject": 8}
    assert active_learner  # used


def test_preview_does_not_reveal_accounts_elsewhere(inst_runtime, two_tenants) -> None:
    """An email held by a Person (in tenant B) previews like an unknown one (D12-3)."""
    rt = inst_runtime
    ctx, actor = setup_programme(rt)
    make_person(rt, email="known@example.org")  # a Person, no membership here
    result = preview(rt, ctx, actor, csv("known@example.org,,,learner,cohort-01,,yes,",
                                         "unknown@example.org,,,learner,cohort-01,,yes,"))
    rows = result["rows"]
    strip = [{k: v for k, v in r.items() if k not in {"line_no", "email"}} for r in rows]
    assert strip[0] == strip[1] and rows[0]["outcome"] == "invite"


def test_commit_invites_claim_activates_and_existing_learner_gets_access(inst_runtime) -> None:
    rt = inst_runtime
    ctx, actor = setup_programme(rt)
    _, active = member(rt, "learner", email="active@example.org")
    result = preview(rt, ctx, actor, csv("new@example.org,Ravi,K,learner,cohort-01,ext-1,yes,team-a",
                                         "active@example.org,,,learner,cohort-02,,yes,",
                                         "new@example.org,,,learner,cohort-02,,yes,"))
    committed = people.commit(rt.engine, ctx, result["import_id"])
    assert committed["status"] == "committed"
    assert len(committed["outbound_ids"]) == 1  # one invite per person per file
    with rt.engine.connect() as conn:
        rows = {(r.email, r.key): r.status for r in conn.execute(
            sa.select(T.person.c.primary_email.label("email"), T.run.c.key, T.enrollment.c.status)
            .select_from(T.enrollment.join(T.membership, T.membership.c.id == T.enrollment.c.membership_id)
                         .join(T.person, T.person.c.id == T.membership.c.person_id)
                         .join(T.run, T.run.c.id == T.enrollment.c.run_id)))}
        assert conn.execute(sa.select(sa.func.count()).select_from(T.person)
                            .where(T.person.c.primary_email == "new@example.org")).scalar_one() == 1
        ext = conn.execute(sa.select(T.membership.c.external_ids).join(T.person, T.person.c.id == T.membership.c.person_id)
                           .where(T.person.c.primary_email == "new@example.org")).scalar_one()
    assert rows[("active@example.org", "cohort-02")] == "active"  # D12-5: no claim needed
    assert rows[("new@example.org", "cohort-01")] == "pending"
    assert rows[("new@example.org", "cohort-02")] == "pending"
    assert ext == {"external": "ext-1"}
    # claim -> both enrollments active (D6)
    token = deliver(rt, committed["outbound_ids"])[0]
    InviteClaims(rt.engine, rt.tenant_id).claim(token, ip="10.0.0.9", password=PASSWORD)
    with rt.engine.connect() as conn:
        statuses = set(conn.execute(sa.select(T.enrollment.c.status).join(
            T.membership, T.membership.c.id == T.enrollment.c.membership_id).join(
            T.person, T.person.c.id == T.membership.c.person_id)
            .where(T.person.c.primary_email == "new@example.org")).scalars())
    assert statuses == {"active"}
    assert active


def test_commit_is_retry_safe_and_refuses_stale_or_expired(inst_runtime) -> None:
    rt = inst_runtime
    ctx, actor = setup_programme(rt)
    first = preview(rt, ctx, actor, csv("a@example.org,,,learner,cohort-01,,yes,"))
    stale = preview(rt, ctx, actor, csv("b@example.org,,,learner,cohort-01,,yes,"))
    expired = preview(rt, ctx, actor, csv("c@example.org,,,learner,cohort-01,,yes,"))
    done = people.commit(rt.engine, ctx, first["import_id"])
    again = people.commit(rt.engine, ctx, first["import_id"])
    assert again["status"] == "committed" and again["import_id"] == done["import_id"]  # D12-8
    with unit_of_work(rt.engine) as conn:
        conn.execute(T.email_suppression.insert().values(email="b@example.org", reason="complaint"))
        conn.execute(T.roster_import.update().where(T.roster_import.c.id == expired["import_id"])
                     .values(expires_at=datetime.now(UTC) - timedelta(minutes=1)))
    before = counts(rt)
    with pytest.raises(InstitutionError) as stale_err:
        people.commit(rt.engine, ctx, stale["import_id"])
    assert stale_err.value.code == "roster.stale" and counts(rt) == before
    with pytest.raises(InstitutionError) as expired_err:
        people.commit(rt.engine, ctx, expired["import_id"])
    assert expired_err.value.code == "roster.expired"


def test_commit_needs_roster_source_fact(inst_runtime) -> None:
    rt = inst_runtime
    ctx, actor = setup_programme(rt, roster_source=False)
    result = preview(rt, ctx, actor, csv("a@example.org,,,learner,cohort-01,,yes,"))
    with pytest.raises(InstitutionError) as err:
        people.commit(rt.engine, ctx, result["import_id"])
    assert err.value.code == "readiness.missing"


def test_suspended_or_ended_membership_is_never_reinstated_by_import(inst_runtime) -> None:
    rt = inst_runtime
    ctx, actor = setup_programme(rt)
    _, ended = member(rt, "learner", email="gone@example.org")
    with unit_of_work(rt.engine) as conn:
        conn.execute(T.membership.update().where(T.membership.c.id == ended).values(status="ended"))
    result = preview(rt, ctx, actor, csv("gone@example.org,,,learner,cohort-01,,yes,"))
    assert outcomes(result) == [(2, "reject", ["row.member_ended"])]
    people.commit(rt.engine, ctx, result["import_id"])
    with rt.engine.connect() as conn:
        assert conn.execute(sa.select(T.membership.c.status).where(T.membership.c.id == ended)).scalar_one() == "ended"


def test_rollback_reverts_unclaimed_keeps_claimed_and_reimport_works(inst_runtime) -> None:
    rt = inst_runtime
    ctx, actor = setup_programme(rt)
    data = csv("one@example.org,,,learner,cohort-01,,yes,team-a", "two@example.org,,,learner,cohort-01,,yes,",
               "teach@example.org,,,instructor,cohort-01,,,")
    committed = people.commit(rt.engine, ctx, preview(rt, ctx, actor, data)["import_id"])
    tokens = deliver(rt, committed["outbound_ids"])
    InviteClaims(rt.engine, rt.tenant_id).claim(tokens[0], ip="10.0.0.9", password=PASSWORD)  # one@ claims
    plan = people.rollback(rt.engine, ctx, committed["import_id"], apply=False)
    done = people.rollback(rt.engine, ctx, committed["import_id"])
    assert plan["counts"] == done["counts"] == {"kept_claimed": 1, "undone": 2}  # D12-10
    with rt.engine.connect() as conn:
        status = dict(conn.execute(sa.select(T.person.c.primary_email, T.membership.c.status)
                                   .join(T.person, T.person.c.id == T.membership.c.person_id)).all())
        open_assignments = conn.execute(sa.select(sa.func.count()).select_from(T.assignment)
                                        .where(T.assignment.c.valid_to.is_(None))).scalar_one()
    assert status["one@example.org"] == "active"
    assert status["two@example.org"] == status["teach@example.org"] == "ended"
    assert open_assignments == 0
    with pytest.raises(InstitutionError):
        people.rollback(rt.engine, ctx, committed["import_id"])
    # D12-7: re-import the corrected file; ended memberships are rejected, never reinstated
    again = preview(rt, ctx, actor, csv("two@example.org,,,learner,cohort-02,,yes,",
                                        "one@example.org,,,learner,cohort-02,,yes,"))
    assert [o for _, o, _ in outcomes(again)] == ["reject", "add_to_run"]
    people.commit(rt.engine, ctx, again["import_id"])


def test_rollback_restores_a_re_enrolled_row(inst_runtime) -> None:
    rt = inst_runtime
    ctx, actor = setup_programme(rt)
    _, learner = member(rt, "learner", email="back@example.org")
    with unit_of_work(rt.engine) as conn:
        conn.execute(T.enrollment.insert().values(id=new_id(), tenant_id=rt.tenant_id, run_id=run_id(rt, "cohort-01"),
                                                  membership_id=learner, status="withdrawn",
                                                  ended_at=datetime.now(UTC)))
    result = preview(rt, ctx, actor, csv("back@example.org,,,learner,cohort-01,,yes,"))
    assert outcomes(result) == [(2, "add_to_run", [])]
    committed = people.commit(rt.engine, ctx, result["import_id"])
    people.rollback(rt.engine, ctx, committed["import_id"])
    with rt.engine.connect() as conn:
        rows = conn.execute(sa.select(T.enrollment.c.status).where(T.enrollment.c.membership_id == learner)).scalars().all()
    assert rows == ["withdrawn"]


def test_two_imports_on_one_membership_rollback_first_keeps_second(inst_runtime) -> None:
    rt = inst_runtime
    ctx, actor = setup_programme(rt)
    first = people.commit(rt.engine, ctx, preview(rt, ctx, actor, csv("dup@example.org,,,learner,cohort-01,,yes,"))["import_id"])
    second = people.commit(rt.engine, ctx, preview(rt, ctx, actor, csv("dup@example.org,,,learner,cohort-02,,yes,"))["import_id"])
    result = people.rollback(rt.engine, ctx, first["import_id"])
    assert result["counts"] == {"kept_dependent": 1}
    with rt.engine.connect() as conn:
        status = conn.execute(sa.select(T.membership.c.status).join(T.person, T.person.c.id == T.membership.c.person_id)
                              .where(T.person.c.primary_email == "dup@example.org")).scalar_one()
        live = conn.execute(sa.select(T.enrollment.c.status).where(T.enrollment.c.run_id == run_id(rt, "cohort-02"))).scalar_one()
    assert status == "invited" and live == "pending"
    assert second["status"] == "committed"


def test_caps_and_unreadable_files(inst_runtime) -> None:
    rt = inst_runtime
    ctx, actor = setup_programme(rt)
    with pytest.raises(InstitutionError) as missing:
        preview(rt, ctx, actor, b"name,role\nx,learner\n")
    assert missing.value.code == "roster.missing_column"
    with pytest.raises(InstitutionError) as bad:
        preview(rt, ctx, actor, b"\xff\xfe\x00bad")
    assert bad.value.code == "roster.unreadable"
    with pytest.raises(RosterTooLarge):
        preview(rt, ctx, actor, csv(*[f"u{i}@example.org,,,learner,cohort-01,,yes," for i in range(2001)]))
    for _ in range(people.OPEN_PREVIEW_CAP):
        preview(rt, ctx, actor, csv("a@example.org,,,learner,cohort-01,,yes,"))
    with pytest.raises(RosterTooLarge):
        preview(rt, ctx, actor, csv("a@example.org,,,learner,cohort-01,,yes,"))


def test_purge_nulls_row_pii_on_schedule(inst_runtime) -> None:
    rt = inst_runtime
    ctx, actor = setup_programme(rt)
    old = preview(rt, ctx, actor, csv("old@example.org,Old,Name,learner,cohort-01,,yes,"))
    fresh = preview(rt, ctx, actor, csv("fresh@example.org,,,learner,cohort-01,,yes,"))
    with unit_of_work(rt.engine) as conn:
        conn.execute(T.roster_import.update().where(T.roster_import.c.id == old["import_id"])
                     .values(expires_at=datetime.now(UTC) - timedelta(days=2)))
    sys_ctx = TenantContext(rt.tenant_id, SystemPrincipal("roster"))
    assert people.purge_roster_pii(rt.engine, sys_ctx) == 1
    with rt.engine.connect() as conn:
        rows = {r.import_id: (r.email, r.inputs) for r in conn.execute(T.roster_import_row.select())}
    assert rows[old["import_id"]] == (None, {})
    assert rows[fresh["import_id"]][0] == "fresh@example.org"


def test_role_conflict_and_assignment_idempotence(inst_runtime) -> None:
    rt = inst_runtime
    ctx, actor = setup_programme(rt)
    _, instructor = member(rt, "instructor", email="both@example.org")
    assign(rt, instructor, run_id(rt, "cohort-01"))
    learner_row = preview(rt, ctx, actor, csv("both@example.org,,,learner,cohort-01,,yes,"))
    assert outcomes(learner_row) == [(2, "reject", ["row.role_conflict"])]
    again = preview(rt, ctx, actor, csv("both@example.org,,,instructor,cohort-01,,,"))
    assert outcomes(again) == [(2, "no_change", [])]  # the open assignment is reused
    with unit_of_work(rt.engine) as conn:
        assert people.create_assignment(conn, ctx, instructor, run_id(rt, "cohort-01"))
        assert conn.execute(sa.select(sa.func.count()).select_from(T.assignment)
                            .where(T.assignment.c.valid_to.is_(None))).scalar_one() == 1
