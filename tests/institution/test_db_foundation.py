"""S1 database foundation on real PostgreSQL (I1, I6, I7, A2, A3, A10, G §4.2, §6.4)."""

from __future__ import annotations

from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
import psycopg
import pytest
import sqlalchemy as sa

from deeptutor.institution import shutdown, startup
from deeptutor.institution.audit import AuditRepository
from deeptutor.institution.context import OperatorPrincipal, TenantContext
from deeptutor.institution.db import make_engine, tables, unit_of_work
from deeptutor.institution.db.catalog import GLOBAL_TABLES, PROCRASTINATE_TABLES
from deeptutor.institution.db.migrate import downgrade, include_name, upgrade
from deeptutor.institution.errors import InstitutionStartupError
from deeptutor.institution.ids import new_id
from deeptutor.institution.org import OrganizationRepository, create_organization
from deeptutor.multi_user import missing_user
from deeptutor.runtime.deployment_profile import DeploymentProfile

from .conftest import as_sqlalchemy_url, institutional_profile

pytestmark = pytest.mark.pg_integration


# --------------------------------------------------------------------- migrations


def test_migrated_schema_matches_models_exactly(migrated_db) -> None:
    urls, _ = migrated_db
    engine = make_engine(as_sqlalchemy_url(urls["migrate"]))
    try:
        with engine.connect() as conn:
            ctx = MigrationContext.configure(
                conn,
                opts={
                    "compare_type": True,
                    "compare_server_default": True,
                    "include_name": include_name,
                },
            )
            diff = compare_metadata(ctx, tables.metadata)
    finally:
        engine.dispose()
    assert diff == []


def test_downgrade_to_base_and_upgrade_again(migrated_db) -> None:
    urls, _ = migrated_db
    url = as_sqlalchemy_url(urls["migrate"])
    downgrade(url, "base")
    upgrade(url)


# ------------------------------------------------------------------------ catalog

_TENANT_RULES = """
SELECT c.relname AS table_name,
       bool_or(a.attname = 'tenant_id' AND a.attnotnull) AS has_tenant_id,
       EXISTS (
         SELECT 1 FROM pg_constraint fk
         JOIN pg_attribute fa ON fa.attrelid = fk.conrelid AND fa.attnum = fk.conkey[1]
         WHERE fk.conrelid = c.oid AND fk.contype = 'f'
           AND fk.confrelid = 'organization'::regclass
           AND array_length(fk.conkey, 1) = 1 AND fa.attname = 'tenant_id'
       ) AS fk_to_org,
       EXISTS (
         SELECT 1 FROM pg_index i
         JOIN pg_attribute ia ON ia.attrelid = i.indrelid AND ia.attnum = i.indkey[0]
         WHERE i.indrelid = c.oid AND ia.attname = 'tenant_id'
       ) AS index_leads_with_tenant
FROM pg_class c
JOIN pg_namespace n ON n.oid = c.relnamespace AND n.nspname = 'public'
JOIN pg_attribute a ON a.attrelid = c.oid AND a.attnum > 0 AND NOT a.attisdropped
WHERE c.relkind = 'r'
GROUP BY c.oid, c.relname
"""


def test_catalog_every_tenant_table_is_scoped(migrated_db) -> None:
    """I1: tenant_id NOT NULL, FK to organization, and an index that starts with it."""
    _, engine = migrated_db
    with engine.connect() as conn:
        rows = [dict(r._mapping) for r in conn.execute(sa.text(_TENANT_RULES))]
    checked = [r for r in rows if r["table_name"] not in GLOBAL_TABLES | PROCRASTINATE_TABLES]
    assert checked, "expected tenant tables"
    bad = [
        r["table_name"]
        for r in checked
        if not (r["has_tenant_id"] and r["fk_to_org"] and r["index_leads_with_tenant"])
    ]
    assert bad == []
    # Every table in the database is either checked or explicitly allowlisted.
    unknown = {r["table_name"] for r in rows} - {r["table_name"] for r in checked} - (
        GLOBAL_TABLES | PROCRASTINATE_TABLES
    )
    assert unknown == set()


def test_composite_fk_blocks_cross_tenant_reference(two_tenants) -> None:
    engine = two_tenants["engine"]
    with unit_of_work(engine) as conn:
        parent = new_id()
        conn.execute(
            tables.org_unit.insert().values(
                id=parent, tenant_id=two_tenants["a"], key="root", unit_label="campus", name="A"
            )
        )
    with pytest.raises(sa.exc.IntegrityError):
        with unit_of_work(engine) as conn:
            conn.execute(
                tables.org_unit.insert().values(
                    id=new_id(),
                    tenant_id=two_tenants["b"],
                    key="child",
                    parent_id=parent,  # tenant A's row
                    unit_label="campus",
                    name="B child",
                )
            )


# --------------------------------------------------------------------- privileges


@pytest.mark.parametrize(
    "statement",
    [
        "UPDATE audit_event SET reason = 'x'",
        "DELETE FROM audit_event",
        "TRUNCATE audit_event",
        "UPDATE operator_audit SET action = 'x'",
        "CREATE TABLE sneaky (id int)",
        "DROP TABLE organization",
    ],
)
def test_app_role_cannot_rewrite_audit_or_change_schema(two_tenants, statement) -> None:
    with pytest.raises(sa.exc.ProgrammingError) as info:
        with two_tenants["engine"].begin() as conn:
            conn.exec_driver_sql(statement)
    assert isinstance(info.value.orig, psycopg.errors.InsufficientPrivilege)


def test_readonly_role_sees_only_metadata_view(two_tenants, migrated_db) -> None:
    urls, _ = migrated_db
    ro = make_engine(as_sqlalchemy_url(urls["readonly"]))
    try:
        with ro.connect() as conn:
            assert conn.exec_driver_sql("SELECT count(*) FROM ops_audit_counts").scalar_one() >= 1
            with pytest.raises(sa.exc.ProgrammingError):
                conn.exec_driver_sql("SELECT * FROM audit_event")
    finally:
        ro.dispose()


# -------------------------------------------------------------------------- audit


def test_audit_failure_rolls_back_the_action(two_tenants) -> None:
    """I7: an audit write that fails takes the action down with it."""
    engine = two_tenants["engine"]
    ctx = TenantContext(two_tenants["a"], two_tenants["operator"])
    with pytest.raises(ValueError):
        with unit_of_work(engine) as conn:
            OrganizationRepository(conn).update_settings(ctx, {"reply_to": "help@a.example"})
            AuditRepository(conn).record(
                ctx, "org.settings", target_type="organization", target_id=ctx.tenant_id,
                detail={"password": "leak"},  # refused: secrets never enter audit
            )
    with engine.connect() as conn:
        assert OrganizationRepository(conn).get(ctx)["settings"] == {}


def test_create_organization_is_idempotent_and_audited(two_tenants) -> None:
    engine = two_tenants["engine"]
    with unit_of_work(engine) as conn:
        again, created = create_organization(
            conn, two_tenants["operator"], key="tenant-a", display_name="X", category="school"
        )
    assert (again, created) == (two_tenants["a"], False)
    with engine.connect() as conn:
        events = AuditRepository(conn).list_for_tenant(
            TenantContext(two_tenants["a"], two_tenants["operator"])
        )
    assert [e["action"] for e in events] == ["organization.create"]
    assert events[0]["actor_type"] == "operator"


def test_audit_reads_are_tenant_scoped(two_tenants) -> None:
    with two_tenants["engine"].connect() as conn:
        b_events = AuditRepository(conn).list_for_tenant(
            TenantContext(two_tenants["b"], two_tenants["operator"])
        )
    assert {e["tenant_id"] for e in b_events} == {two_tenants["b"]}


# ------------------------------------------------------------------------ startup


def _profile(tenant_key: str) -> DeploymentProfile:
    return institutional_profile(tenant_key)


def test_startup_refuses_unknown_tenant(two_tenants) -> None:
    with pytest.raises(InstitutionStartupError, match="does not exist"):
        startup(_profile("nobody"), engine=two_tenants["engine"])
    assert not missing_user.is_fail_closed()


def test_startup_refuses_schema_not_at_head(scratch_database) -> None:
    engine = make_engine(as_sqlalchemy_url(scratch_database["admin"]))
    try:
        with pytest.raises(InstitutionStartupError, match="not the head"):
            startup(_profile("tenant-a"), engine=engine)
    finally:
        engine.dispose()


def test_startup_refuses_unreachable_database() -> None:
    engine = make_engine(
        "postgresql+psycopg://aven_app:x@127.0.0.1:1/none", connect_args={"connect_timeout": 2}
    )
    try:
        with pytest.raises(InstitutionStartupError, match="unreachable"):
            startup(_profile("tenant-a"), engine=engine)
    finally:
        engine.dispose()
    assert not missing_user.is_fail_closed()


def test_startup_installs_fail_closed_policy(two_tenants) -> None:
    try:
        startup(_profile("tenant-a"), engine=two_tenants["engine"])
        assert missing_user.is_fail_closed()
    finally:
        shutdown()
    assert not missing_user.is_fail_closed()
