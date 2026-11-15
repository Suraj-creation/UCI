"""0009 author-owned institution setup drafts. No user/student data in config."""
from alembic import op

from deeptutor.institution.db import ddl
from deeptutor.institution.db.privileges import apply_grants

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def _metadata():
    md = ddl.new_metadata()
    for build in (ddl.organization_v1, ddl.person_v1, ddl.template_catalog_v1,
                  ddl.release_v1, ddl.studio_draft_v1):
        build(md)
    return md


def upgrade():
    md = _metadata()
    md.create_all(op.get_bind(), tables=[md.tables["studio_draft"]])
    apply_grants(op.get_bind())


def downgrade():
    md = _metadata()
    md.drop_all(op.get_bind(), tables=[md.tables["studio_draft"]])
