"""0002 identity, sessions, memberships, invites, outbound mail, suppression.

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-08
"""

from alembic import op

from deeptutor.institution.db import ddl
from deeptutor.institution.db.privileges import apply_grants

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

_BUILDERS = (
    ddl.person_v1,
    ddl.auth_identity_v1,
    ddl.auth_session_v1,
    ddl.refresh_token_v1,
    ddl.email_token_v1,
    ddl.membership_v1,
    ddl.invite_v1,
    ddl.outbound_email_v1,
    ddl.email_suppression_v1,
)


def _metadata():
    md = ddl.new_metadata()
    # Referenced tables must be known to the metadata, but are not (re)created.
    ddl.organization_v1(md)
    ddl.org_unit_v1(md)
    for build in _BUILDERS:
        build(md)
    return md


def upgrade() -> None:
    md = _metadata()
    new = [md.tables[b.__name__.removesuffix("_v1")] for b in _BUILDERS]
    md.create_all(op.get_bind(), tables=new)
    apply_grants(op.get_bind())


def downgrade() -> None:
    md = _metadata()
    new = [md.tables[b.__name__.removesuffix("_v1")] for b in _BUILDERS]
    md.drop_all(op.get_bind(), tables=new)
