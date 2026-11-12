"""Tables exempt from the ``tenant_id`` rule (I1). Nothing joins without review."""

from __future__ import annotations

GLOBAL_TABLES = frozenset(
    {
        "organization",  # its id is the tenant_id
        "person",  # identity is global within the institutional system (A5)
        "auth_identity",
        "operator_principal",  # operators are not tenant members (A8)
        "operator_audit",  # operator actions that precede any tenant
        "template_catalog",  # templates ship with the code (B2)
        "email_suppression",  # a hard bounce belongs to the address, not the tenant
        "alembic_version",
    }
)

#: Procrastinate's own tables; jobs carry the tenant inside their payload.
PROCRASTINATE_TABLES = frozenset(
    {
        "procrastinate_jobs",
        "procrastinate_events",
        "procrastinate_periodic_defers",
        "procrastinate_workers",
        "procrastinate_version",
    }
)

#: The application role has INSERT + SELECT only on these (I6, I7, A10).
APPEND_ONLY_TABLES = ("audit_event", "operator_audit", "context_ref", "evidence", "llm_usage",
                      "inst_turn_event")

#: The application role has no DELETE (or TRUNCATE) on these: rows are retired,
#: never removed (G §5.1, D5).
NO_DELETE_TABLES = (
    "roster_import", "roster_import_row", "departure", "enrollment", "assignment",
    "person_group_member", "inst_session", "inst_message", "inst_turn", "conversation_share",
    "break_glass", "work_submission", "submission_feedback", "membership_preference",
)
