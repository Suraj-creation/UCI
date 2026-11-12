"""${message}

Revision ID: ${up_revision}
Revises: ${down_revision | comma,n}
Create Date: ${create_date}
"""

from alembic import op
import sqlalchemy as sa

from deeptutor.institution.db import ddl
from deeptutor.institution.db.privileges import apply_grants

revision = ${repr(up_revision)}
down_revision = ${repr(down_revision)}
branch_labels = None
depends_on = None


def upgrade() -> None:
    ${upgrades if upgrades else "pass"}
    apply_grants(op.get_bind())


def downgrade() -> None:
    ${downgrades if downgrades else "pass"}
