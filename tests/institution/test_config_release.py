"""S4: configuration release and education core on real PostgreSQL
(B8 items 1-8, C7 items 1-2, G1, G8, G9, CUJ 2 and 10)."""

from __future__ import annotations

import copy
from pathlib import Path

import pytest
import sqlalchemy as sa
import yaml

from deeptutor.institution import config as release
from deeptutor.institution.context import (
    OperatorPrincipal,
    PersonPrincipal,
    SystemPrincipal,
    TenantContext,
)
from deeptutor.institution.db import tables as T
from deeptutor.institution.db import unit_of_work
from deeptutor.institution.errors import ConfigInvalid, Conflict, Denied
from deeptutor.institution.identity.pg import MembershipRepository

from .test_identity import make_person

pytestmark = pytest.mark.pg_integration
FIXTURES = Path(__file__).with_name("fixtures")
OP = OperatorPrincipal("op-1", "cli-1")


@pytest.fixture(autouse=True)
def _fixture_templates():
    release.EXTRA_TEMPLATE_DIRS[:] = [FIXTURES / "templates"]
    yield
    release.EXTRA_TEMPLATE_DIRS[:] = []
    release.PROVISIONERS.pop("test.flaky", None)


def load(name: str, tenant: str = "tenant-a") -> dict:
    raw = yaml.safe_load((FIXTURES / name).read_text(encoding="utf-8"))
    raw["tenant"] = tenant
    return raw


def owner(runtime, email="owner@example.org") -> TenantContext:
    person_id = make_person(runtime, email=email)
    ctx = TenantContext(runtime.tenant_id, SystemPrincipal("test"))
    with unit_of_work(runtime.engine) as conn:
        repo = MembershipRepository(conn)
        repo.set_status(ctx, repo.create(ctx, person_id, "owner"), "active")
    return TenantContext(runtime.tenant_id, PersonPrincipal(person_id, "s"))


def ship(runtime, raw: dict, approver: TenantContext) -> tuple[str, str]:
    op_ctx = TenantContext(runtime.tenant_id, OP)
    release_id, _ = release.submit(runtime.engine, op_ctx, raw)
    release.decide(runtime.engine, approver, release_id, approve=True, comment="ok")
    return release_id, release.apply(runtime.engine, op_ctx, release_id)


def count(runtime, table) -> int:
    with runtime.engine.connect() as conn:
        return conn.execute(sa.select(sa.func.count()).select_from(table).where(
            table.c.tenant_id == runtime.tenant_id)).scalar_one()


# ----------------------------------------------------------------- full flow


def test_plan_submit_approve_apply_and_idempotency(inst_runtime) -> None:
    raw = load("professional_programme_example.yaml")
    op_ctx = TenantContext(inst_runtime.tenant_id, OP)
    preview = release.plan(inst_runtime.engine, op_ctx, raw)
    assert {c["kind"] for c in preview.changes} >= {"definition", "definition_node", "run", "run_schedule"}
    assert count(inst_runtime, T.definition) == 0  # plan writes nothing
    assert "Plan hash" in preview.text()

    release_id, status = ship(inst_runtime, raw, owner(inst_runtime))
    assert status == "complete"
    assert count(inst_runtime, T.definition_node) == 5 and count(inst_runtime, T.activity_slot) == 5
    with inst_runtime.engine.connect() as conn:
        version = conn.execute(T.definition_version.select()).mappings().one()
        facts = {r["fact_key"] for r in conn.execute(T.readiness_fact.select()).mappings()}
        settings = conn.execute(sa.select(T.organization.c.settings).where(
            T.organization.c.id == inst_runtime.tenant_id)).scalar_one()
        audit = [r[0] for r in conn.execute(sa.select(T.audit_event.c.action).where(
            T.audit_event.c.target_id == release_id))]
    assert version["status"] == "published" and version["pinned_at"] is not None  # frozen by the Run
    assert facts == {"age_policy", "content_rights_attested_by"}
    assert settings["role_labels"] == {"advisor": "Programme lead"}
    assert {"release.submit", "release.approved", "release.apply", "release.complete"} <= set(audit)

    # B8-2: applying the same config again plans zero changes and cannot be submitted.
    assert release.plan(inst_runtime.engine, op_ctx, raw).changes == []
    with pytest.raises(Conflict):
        release.submit(inst_runtime.engine, op_ctx, raw)
    # Applying the same release twice is a no-op.
    assert release.apply(inst_runtime.engine, op_ctx, release_id) == "complete"


def test_stale_plan_is_refused_and_marked(inst_runtime) -> None:
    raw = load("professional_programme_example.yaml")
    op_ctx = TenantContext(inst_runtime.tenant_id, OP)
    release_id, _ = release.submit(inst_runtime.engine, op_ctx, raw)
    release.decide(inst_runtime.engine, owner(inst_runtime), release_id, approve=True)
    with unit_of_work(inst_runtime.engine) as conn:  # someone changes the database after approval
        conn.execute(T.framework.insert().values(
            id="01STALE0000000000000000000", tenant_id=inst_runtime.tenant_id, key="outcomes",
            kind="outcomes", title="Programme outcomes", version="1", owner="tenant"))
    with pytest.raises(release.ReleaseStale):
        release.apply(inst_runtime.engine, op_ctx, release_id)
    with inst_runtime.engine.connect() as conn:
        assert release.get_release(conn, op_ctx, release_id)["status"] == "stale"
        assert count(inst_runtime, T.run) == 0  # nothing written


def test_mid_apply_failure_leaves_no_partial_state(inst_runtime, monkeypatch) -> None:
    from deeptutor.institution.config import executor as ex

    raw = load("professional_programme_example.yaml")
    op_ctx = TenantContext(inst_runtime.tenant_id, OP)
    release_id, _ = release.submit(inst_runtime.engine, op_ctx, raw)
    release.decide(inst_runtime.engine, owner(inst_runtime), release_id, approve=True)
    audits_before = count(inst_runtime, T.audit_event)

    def boom(self, op):
        raise RuntimeError("database error mid-apply")

    monkeypatch.setattr(ex.Executor, "_op_create_run", boom)
    with pytest.raises(RuntimeError):
        release.apply(inst_runtime.engine, op_ctx, release_id)
    assert count(inst_runtime, T.definition) == 0 and count(inst_runtime, T.definition_node) == 0
    assert count(inst_runtime, T.audit_event) == audits_before  # no audit rows for failed operations


def test_failed_provisioning_item_degrades_then_resumes_once(inst_runtime, monkeypatch) -> None:
    from deeptutor.institution.config import executor as ex

    calls: list[str] = []

    def flaky(engine, ctx, payload):
        calls.append(payload["n"])
        if len(calls) == 1:
            raise ConnectionError("transient")

    release.PROVISIONERS["test.flaky"] = flaky
    original = ex.Executor._op_create_run

    def with_item(self, op):
        original(self, op)
        self.add_item("test.flaky", f"run:{op.key}", {"n": op.key})

    monkeypatch.setattr(ex.Executor, "_op_create_run", with_item)
    release_id, status = ship(inst_runtime, load("professional_programme_example.yaml"), owner(inst_runtime))
    assert status == "degraded"
    op_ctx = TenantContext(inst_runtime.tenant_id, OP)
    assert release.resume(inst_runtime.engine, op_ctx, release_id) == "complete"
    assert release.resume(inst_runtime.engine, op_ctx, release_id) == "complete"  # nothing left to run
    assert calls == ["cohort-01", "cohort-01"]  # exactly one retry, no duplicates
    with inst_runtime.engine.connect() as conn:
        item = conn.execute(T.provisioning_item.select()).mappings().one()
    assert item["status"] == "done" and item["attempts"] == 2


# ---------------------------------------------------------------- validation


def _codes(exc: ConfigInvalid) -> set[str]:
    return {d["code"] for d in exc.details}


@pytest.mark.parametrize(
    ("mutate", "code"),
    [
        (lambda r: r.update(schema="aven.config/v9"), "file.invalid"),
        (lambda r: r.update(tenant="someone-else"), "tenant.mismatch"),
        (lambda r: r["facts"].pop("age_policy"), "fact.missing"),
        (lambda r: r["facts"].update(age_policy="mixed"), "policy.minors"),
        (lambda r: r["facts"].update(favourite_colour="blue"), "fact.unknown"),
        (lambda r: r["operations"].append({"op": "drop_table", "key": "x"}), "op.invalid"),
        (lambda r: r["operations"].append({"op": "create_unit", "key": "Bad Key", "unit_label": "u", "name": "n"}), "key.invalid"),
        (lambda r: r["operations"].append(dict(r["operations"][5])), "key.duplicate"),
        (lambda r: r["operations"].insert(6, {"op": "add_node", "definition": "example-launchpad", "key": "x",
                                              "node_label": "module", "title": "t"}), "template.node_label"),
        (lambda r: r["operations"].insert(6, {"op": "add_node", "definition": "example-launchpad", "key": "x",
                                              "node_label": "phase", "title": "t", "facets": {"colour": "red"}}), "template.facet"),
        (lambda r: r["operations"].insert(8, {"op": "add_node", "definition": "example-launchpad", "key": "deep",
                                              "parent": "s01", "node_label": "session", "title": "t"}), "template.depth"),
        (lambda r: r["operations"].insert(9, {"op": "add_activity_slot", "definition": "example-launchpad",
                                              "node": "s01", "key": "x", "slot_kind": "karaoke"}), "template.slot_kind"),
        (lambda r: r["operations"].insert(0, {"op": "create_run", "key": "early", "definition": "nope", "version": 1,
                                              "display_label": "x", "starts_on": "2026-01-01", "ends_on": "2026-02-01"}), "ref.unknown"),
    ],
)
def test_invalid_configs_give_machine_readable_errors(inst_runtime, mutate, code) -> None:
    raw = copy.deepcopy(load("professional_programme_example.yaml"))
    mutate(raw)
    with pytest.raises(ConfigInvalid) as info:
        release.plan(inst_runtime.engine, TenantContext(inst_runtime.tenant_id, OP), raw)
    assert code in _codes(info.value)
    assert all({"code", "operation_index", "key", "message"} <= set(d) for d in info.value.details)


# ------------------------------------------------------------ versioning (C7)


def test_pinned_version_is_immutable_and_upgrade_leaves_other_runs(inst_runtime) -> None:
    approver = owner(inst_runtime)
    ship(inst_runtime, load("professional_programme_example.yaml"), approver)
    op_ctx = TenantContext(inst_runtime.tenant_id, OP)
    edit = load("professional_programme_example.yaml")
    edit["operations"].append({"op": "add_node", "definition": "example-launchpad", "key": "s99",
                               "parent": "phase-2", "node_label": "session", "title": "Late addition"})
    with pytest.raises(ConfigInvalid) as info:
        release.plan(inst_runtime.engine, op_ctx, edit)
    assert "version.pinned" in _codes(info.value)

    v2 = {"schema": "aven.config/v1", "template": "professional-programme@1.0.0", "tenant": "tenant-a",
          "facts": {}, "operations": [
              {"op": "new_definition_version", "definition": "example-launchpad", "version": 2},
              {"op": "add_node", "definition": "example-launchpad", "key": "s04", "parent": "phase-2",
               "node_label": "session", "title": "Regulation", "position": 2},
              {"op": "publish_definition_version", "definition": "example-launchpad", "version": 2},
              {"op": "create_run", "key": "cohort-02", "definition": "example-launchpad", "version": 2,
               "display_label": "Cohort 02", "starts_on": "2027-04-03", "ends_on": "2027-07-10"},
          ]}
    _, status = ship(inst_runtime, v2, approver)
    assert status == "complete"
    with inst_runtime.engine.connect() as conn:
        runs = {r["key"]: r["version"] for r in conn.execute(
            sa.select(T.run.c.key, T.definition_version.c.version).join(
                T.definition_version, T.definition_version.c.id == T.run.c.definition_version_id)).mappings()}
        v2_nodes = conn.execute(sa.select(sa.func.count()).select_from(T.definition_node).join(
            T.definition_version, T.definition_version.c.id == T.definition_node.c.version_id).where(
            T.definition_version.c.version == 2)).scalar_one()
    assert runs == {"cohort-01": 1, "cohort-02": 2}  # cohort 01 stays on v1
    assert v2_nodes == 6  # 5 copied from v1 + 1 new

    upgrade = {**v2, "operations": [{"op": "upgrade_run", "run": "cohort-01", "version": 2}]}
    ship(inst_runtime, upgrade, approver)
    with inst_runtime.engine.connect() as conn:
        schedules = conn.execute(sa.select(T.definition_version.c.version).select_from(T.run_schedule).join(
            T.definition_node, T.definition_node.c.id == T.run_schedule.c.node_id).join(
            T.definition_version, T.definition_version.c.id == T.definition_node.c.version_id)).scalars().all()
    assert set(schedules) == {2}  # schedules remapped to v2 nodes by key


# --------------------------------------------------------- approval authority


@pytest.mark.parametrize("who", ["operator", "system", "advisor", "learner"])
def test_only_owner_or_admin_people_can_approve(inst_runtime, who) -> None:
    op_ctx = TenantContext(inst_runtime.tenant_id, OP)
    release_id, _ = release.submit(inst_runtime.engine, op_ctx, load("professional_programme_example.yaml"))
    if who == "operator":
        ctx = op_ctx
    elif who == "system":
        ctx = TenantContext(inst_runtime.tenant_id, SystemPrincipal("agent"))
    else:
        person_id = make_person(inst_runtime, email=f"{who}@example.org")
        sys_ctx = TenantContext(inst_runtime.tenant_id, SystemPrincipal("test"))
        with unit_of_work(inst_runtime.engine) as conn:
            repo = MembershipRepository(conn)
            repo.set_status(sys_ctx, repo.create(sys_ctx, person_id, who), "active")
        ctx = TenantContext(inst_runtime.tenant_id, PersonPrincipal(person_id, "s"))
    with pytest.raises(Denied):
        release.decide(inst_runtime.engine, ctx, release_id, approve=True)
    with pytest.raises(release.ReleaseState):  # and an unapproved release cannot be applied
        release.apply(inst_runtime.engine, op_ctx, release_id)


def test_owner_can_submit_but_cannot_apply_without_human_approval(inst_runtime) -> None:
    approver = owner(inst_runtime)
    release_id, _ = release.submit(inst_runtime.engine, approver, load("professional_programme_example.yaml"))
    with pytest.raises(release.ReleaseState):
        release.apply(inst_runtime.engine, approver, release_id)


# ------------------------------------------------------------ universality (G9)


def test_k12_fixture_applies_with_no_schema_change(inst_runtime, two_tenants, monkeypatch) -> None:
    """CUJ 10: same code, same schema, a different template and tenant."""
    from deeptutor.institution.context import set_deployment_tenant

    tenant_b = two_tenants["b"]
    set_deployment_tenant(tenant_b)
    try:
        person_id = make_person(inst_runtime, email="principal@b.example")
        sys_ctx = TenantContext(tenant_b, SystemPrincipal("test"))
        with unit_of_work(inst_runtime.engine) as conn:
            repo = MembershipRepository(conn)
            repo.set_status(sys_ctx, repo.create(sys_ctx, person_id, "owner"), "active")
        approver = TenantContext(tenant_b, PersonPrincipal(person_id, "s"))
        op_ctx = TenantContext(tenant_b, OP)
        release_id, _ = release.submit(inst_runtime.engine, op_ctx, load("k12_board_fixture.yaml", "tenant-b"))
        release.decide(inst_runtime.engine, approver, release_id, approve=True)
        assert release.apply(inst_runtime.engine, op_ctx, release_id) == "complete"
    finally:
        set_deployment_tenant(inst_runtime.tenant_id)
    with inst_runtime.engine.connect() as conn:
        edges = conn.execute(sa.text(
            "SELECT f1.key || ':' || a.code, e.edge_type, f2.key || ':' || b.code FROM framework_edge e "
            "JOIN framework_node a ON a.id = e.from_node_id JOIN framework f1 ON f1.id = a.framework_id "
            "JOIN framework_node b ON b.id = e.to_node_id JOIN framework f2 ON f2.id = b.framework_id "
            "WHERE e.tenant_id = :t"), {"t": tenant_b}).all()
        a_defs = conn.execute(sa.select(sa.func.count()).select_from(T.definition).where(
            T.definition.c.tenant_id == inst_runtime.tenant_id)).scalar_one()
    assert ("isc-physics-11:S3", "exact_match_of", "cbse-physics-11:U3") in edges
    assert len(edges) == 4
    assert a_defs == 0  # tenant A untouched (I13)
