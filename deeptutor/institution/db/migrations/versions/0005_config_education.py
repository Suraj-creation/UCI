"""0005 release, provisioning_item, readiness_fact and the education core (B6, C2).

Revision ID: 0005
Revises: 0004
Create Date: 2026-11-08
"""

from alembic import op

from deeptutor.institution.db import ddl
from deeptutor.institution.db.privileges import apply_grants

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def _metadata():
    md = ddl.new_metadata()
    for build in (ddl.organization_v1, ddl.org_unit_v1, ddl.person_v1, ddl.membership_v1,
                  *ddl.EDUCATION_BUILDERS_0005):
        build(md)
    return md


def _new(md):
    return [md.tables[b.__name__.removesuffix("_v1")] for b in ddl.EDUCATION_BUILDERS_0005]


def upgrade() -> None:
    md = _metadata()
    md.create_all(op.get_bind(), tables=_new(md))
    apply_grants(op.get_bind())


def downgrade() -> None:
    md = _metadata()
    md.drop_all(op.get_bind(), tables=_new(md))
