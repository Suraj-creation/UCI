"""0004 assignment, access_grant, context_ref.

Revision ID: 0004
Revises: 0003
Create Date: 2026-11-08
"""

from alembic import op

from deeptutor.institution.db import ddl
from deeptutor.institution.db.privileges import apply_grants

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

_BUILDERS = (ddl.assignment_v1, ddl.access_grant_v1, ddl.context_ref_v1)


def _metadata():
    md = ddl.new_metadata()
    for build in (ddl.organization_v1, ddl.org_unit_v1, ddl.operator_principal_v1,
                  ddl.person_v1, ddl.membership_v1, *_BUILDERS):
        build(md)
    return md


def _new(md):
    return [md.tables[b.__name__.removesuffix("_v1")] for b in _BUILDERS]


def upgrade() -> None:
    md = _metadata()
    md.create_all(op.get_bind(), tables=_new(md))
    apply_grants(op.get_bind())


def downgrade() -> None:
    md = _metadata()
    md.drop_all(op.get_bind(), tables=_new(md))
