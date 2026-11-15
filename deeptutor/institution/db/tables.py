"""Live table metadata: the latest version of every table in ``ddl``."""

from __future__ import annotations

from . import ddl

metadata = ddl.new_metadata()

# 0001 foundation
organization = ddl.organization_v1(metadata)
org_unit = ddl.org_unit_v1(metadata)
operator_principal = ddl.operator_principal_v1(metadata)
operator_audit = ddl.operator_audit_v1(metadata)
audit_event = ddl.audit_event_v1(metadata)
template_catalog = ddl.template_catalog_v1(metadata)

# 0002 identity, invites, mail
person = ddl.person_v1(metadata)
auth_identity = ddl.auth_identity_v1(metadata)
auth_session = ddl.auth_session_v1(metadata)
refresh_token = ddl.refresh_token_v1(metadata)
email_token = ddl.email_token_v1(metadata)
membership = ddl.membership_v1(metadata)
invite = ddl.invite_v1(metadata)
outbound_email = ddl.outbound_email_v2(metadata)  # v2: 0008
email_suppression = ddl.email_suppression_v1(metadata)

# 0004 authorization and context
assignment = ddl.assignment_v2(metadata)  # v2: 0007
access_grant = ddl.access_grant_v1(metadata)
context_ref = ddl.context_ref_v1(metadata)

# 0005 configuration release and education core
release = ddl.release_v1(metadata)
provisioning_item = ddl.provisioning_item_v1(metadata)
readiness_fact = ddl.readiness_fact_v1(metadata)
definition = ddl.definition_v1(metadata)
definition_version = ddl.definition_version_v1(metadata)
definition_node = ddl.definition_node_v1(metadata)
activity_slot = ddl.activity_slot_v1(metadata)
period = ddl.period_v1(metadata)
run = ddl.run_v1(metadata)
run_schedule = ddl.run_schedule_v1(metadata)
enrollment = ddl.enrollment_v2(metadata)  # v2: 0007
person_group = ddl.person_group_v1(metadata)
person_group_member = ddl.person_group_member_v2(metadata)  # v2: 0007
framework = ddl.framework_v1(metadata)
framework_node = ddl.framework_node_v1(metadata)
framework_edge = ddl.framework_edge_v1(metadata)
node_alignment = ddl.node_alignment_v1(metadata)

# 0006 institutional content
resource = ddl.resource_v1(metadata)
resource_version = ddl.resource_version_v1(metadata)
resource_binding = ddl.resource_binding_v1(metadata)

# 0007 people provisioning and roster import
roster_import = ddl.roster_import_v1(metadata)
roster_import_row = ddl.roster_import_row_v1(metadata)
departure = ddl.departure_v1(metadata)

# 0008 institutional conversations, evidence, usage
inst_session = ddl.inst_session_v1(metadata)
inst_message = ddl.inst_message_v1(metadata)
inst_turn = ddl.inst_turn_v1(metadata)
inst_turn_event = ddl.inst_turn_event_v1(metadata)
conversation_share = ddl.conversation_share_v1(metadata)
break_glass = ddl.break_glass_v1(metadata)
work_submission = ddl.work_submission_v1(metadata)
submission_feedback = ddl.submission_feedback_v1(metadata)
evidence = ddl.evidence_v1(metadata)
llm_usage = ddl.llm_usage_v1(metadata)
membership_preference = ddl.membership_preference_v1(metadata)

# 0009 owner-authored studio drafts
studio_draft = ddl.studio_draft_v1(metadata)
