"""0007 people provisioning and roster import (sub-draft D).

New: roster_import, roster_import_row, departure.
Expand-only changes: enrollment.created_by_import_id, assignment.created_by_import_id
plus one open assignment per relationship, person_group_member.added_at/removed_at.

Revision ID: 0007
Revises: 0006
Create Date: 2026-11-12
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.schema import AddConstraint, DropConstraint

from deeptutor.institution.db import ddl
from deeptutor.institution.db.privileges import apply_grants

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def _metadata():
    md = ddl.new_metadata()
    for build in (ddl.organization_v1, ddl.person_v1, ddl.org_unit_v1, ddl.membership_v1,
                  ddl.definition_v1, ddl.definition_version_v1, ddl.period_v1, ddl.run_v1,
                  ddl.person_group_v1, *ddl.PEOPLE_BUILDERS_0007,
                  ddl.enrollment_v2, ddl.assignment_v2, ddl.person_group_member_v2):
        build(md)
    return md


def _new(md):
    return [md.tables[b.__name__.removesuffix("_v1")] for b in ddl.PEOPLE_BUILDERS_0007]


def _import_fk(table: sa.Table) -> sa.ForeignKeyConstraint:
    return next(c for c in table.constraints
                if isinstance(c, sa.ForeignKeyConstraint) and "created_by_import_id" in c.column_keys)


def upgrade() -> None:
    bind = op.get_bind()
    md = _metadata()
    md.create_all(bind, tables=_new(md))
    for name in ("enrollment", "assignment"):
        op.add_column(name, sa.Column("created_by_import_id", ddl.ID))
        bind.execute(AddConstraint(_import_fk(md.tables[name])))
    op.add_column("person_group_member", sa.Column(
        "added_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))
    op.add_column("person_group_member", sa.Column("removed_at", sa.DateTime(timezone=True)))
    next(i for i in md.tables["assignment"].indexes if i.name == "uq_assignment_open").create(bind)
    apply_grants(bind)


def downgrade() -> None:
    bind = op.get_bind()
    md = _metadata()
    op.drop_index("uq_assignment_open", table_name="assignment")
    op.drop_column("person_group_member", "removed_at")
    op.drop_column("person_group_member", "added_at")
    for name in ("enrollment", "assignment"):
        bind.execute(DropConstraint(_import_fk(md.tables[name])))
        op.drop_column(name, "created_by_import_id")
    md.drop_all(bind, tables=_new(md))
