"""0008 institutional conversations, submissions, evidence, usage (sub-draft E).

New: inst_session, inst_message, inst_turn, inst_turn_event, conversation_share,
break_glass, work_submission, submission_feedback, evidence (append-only),
llm_usage (append-only), membership_preference. outbound_email.purpose gains
``notice``.

Revision ID: 0008
Revises: 0007
Create Date: 2026-11-12
"""

from alembic import op

from deeptutor.institution.db import ddl
from deeptutor.institution.db.privileges import apply_grants

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def _metadata():
    md = ddl.new_metadata()
    for build in (ddl.organization_v1, ddl.person_v1, ddl.org_unit_v1, ddl.membership_v1,
                  ddl.context_ref_v1, ddl.definition_v1, ddl.definition_version_v1, ddl.definition_node_v1,
                  ddl.activity_slot_v1, ddl.period_v1, ddl.run_v1, ddl.person_group_v1,
                  ddl.roster_import_v1, ddl.enrollment_v2, *ddl.CONVERSATION_BUILDERS_0008):
        build(md)
    return md


def _new(md):
    return [md.tables[b.__name__.removesuffix("_v1")] for b in ddl.CONVERSATION_BUILDERS_0008]


def _purpose_check(values: tuple[str, ...]) -> str:
    return "purpose IN (" + ", ".join(f"'{v}'" for v in values) + ")"


def upgrade() -> None:
    bind = op.get_bind()
    md = _metadata()
    md.create_all(bind, tables=_new(md))
    op.drop_constraint("purpose", "outbound_email", type_="check")
    op.create_check_constraint("purpose", "outbound_email", _purpose_check(ddl.MAIL_PURPOSE_V2))
    apply_grants(bind)


def downgrade() -> None:
    md = _metadata()
    op.drop_constraint("purpose", "outbound_email", type_="check")
    op.create_check_constraint("purpose", "outbound_email", _purpose_check(ddl.MAIL_PURPOSE))
    md.drop_all(op.get_bind(), tables=_new(md))
