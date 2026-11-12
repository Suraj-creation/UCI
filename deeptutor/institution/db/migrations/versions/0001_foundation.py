"""0001 foundation: organization, org_unit, operator_principal, audit, template catalog.

Revision ID: 0001
Revises:
Create Date: 2026-11-08
"""

from alembic import op

from deeptutor.institution.db import ddl
from deeptutor.institution.db.privileges import apply_grants

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

_BUILDERS = (
    ddl.organization_v1,
    ddl.org_unit_v1,
    ddl.operator_principal_v1,
    ddl.operator_audit_v1,
    ddl.audit_event_v1,
    ddl.template_catalog_v1,
)


def upgrade() -> None:
    md = ddl.new_metadata()
    for build in _BUILDERS:
        build(md)
    md.create_all(op.get_bind())
    op.execute(
        """
        CREATE VIEW ops_audit_counts AS
        SELECT tenant_id, action, date_trunc('day', at) AS day, count(*) AS events
        FROM audit_event GROUP BY tenant_id, action, date_trunc('day', at)
        """
    )
    apply_grants(op.get_bind())


def downgrade() -> None:
    op.execute("DROP VIEW IF EXISTS ops_audit_counts")
    md = ddl.new_metadata()
    for build in _BUILDERS:
        build(md)
    md.drop_all(op.get_bind())
