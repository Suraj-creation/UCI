"""Versioned table definitions shared by migrations and the live metadata.

Rule: a ``*_vN`` function is frozen once a migration that calls it has shipped.
A schema change adds a new migration (``op.add_column`` ...) and, if the table
shape changes, a ``*_vN+1`` function used by ``tables.py``. Migrations and
``tables.py`` therefore build tables from one definition, and
``tests/institution/test_db_foundation.py`` checks that the migrated database
matches ``tables.metadata`` exactly.

Tenant tables follow G §5.1: ULID ``id``, ``tenant_id`` -> ``organization.id``,
``UNIQUE (tenant_id, id)`` (the target of composite foreign keys, and an index
that starts with ``tenant_id``), ``created_at`` in UTC.
"""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

NAMING = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_N_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

ID = sa.String(26)  # ULID


def new_metadata() -> sa.MetaData:
    return sa.MetaData(naming_convention=NAMING)


def _id() -> sa.Column:
    return sa.Column("id", ID, primary_key=True)


def _created_at() -> sa.Column:
    return sa.Column(
        "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
    )


def _ts(name: str, nullable: bool = True) -> sa.Column:
    return sa.Column(name, sa.DateTime(timezone=True), nullable=nullable)


def _jsonb(name: str, default: str = "'{}'::jsonb") -> sa.Column:
    return sa.Column(name, JSONB, nullable=False, server_default=sa.text(default))


def _check_in(column: str, values: tuple[str, ...], name: str) -> sa.CheckConstraint:
    allowed = ", ".join(f"'{value}'" for value in values)
    return sa.CheckConstraint(f"{column} IN ({allowed})", name=name)


def tenant_table(md: sa.MetaData, name: str, *items: sa.SchemaItem) -> sa.Table:
    return sa.Table(
        name,
        md,
        _id(),
        sa.Column("tenant_id", ID, sa.ForeignKey("organization.id"), nullable=False),
        *items,
        _created_at(),
        sa.UniqueConstraint("tenant_id", "id"),
    )


def tenant_fk(column: str, target: str, *, ondelete: str | None = None) -> sa.ForeignKeyConstraint:
    """Composite FK: a row can never reference another tenant's row (A3)."""
    return sa.ForeignKeyConstraint(
        ["tenant_id", column], [f"{target}.tenant_id", f"{target}.id"], ondelete=ondelete
    )


# --------------------------------------------------------------------------- 0001


ORG_STATUS = ("provisioning", "active", "suspended", "offboarding", "closed")
ACTOR_TYPES = ("person", "operator", "system", "agent")


def organization_v1(md: sa.MetaData) -> sa.Table:
    """Global. Its id *is* the tenant_id (A3)."""
    return sa.Table(
        "organization",
        md,
        _id(),
        sa.Column("key", sa.Text, nullable=False, unique=True),
        sa.Column("display_name", sa.Text, nullable=False),
        sa.Column("legal_name", sa.Text),
        sa.Column("category", sa.Text, nullable=False),
        sa.Column("country", sa.Text),
        sa.Column("region", sa.Text),
        sa.Column("status", sa.Text, nullable=False, server_default="provisioning"),
        sa.Column("data_region", sa.Text),
        _jsonb("settings"),
        _created_at(),
        _check_in("status", ORG_STATUS, "status"),
    )


def org_unit_v1(md: sa.MetaData) -> sa.Table:
    return tenant_table(
        md,
        "org_unit",
        sa.Column("key", sa.Text, nullable=False),
        sa.Column("parent_id", ID),
        sa.Column("unit_label", sa.Text, nullable=False),
        sa.Column("name", sa.Text, nullable=False),
        sa.Column("created_by_release_id", ID),
        sa.UniqueConstraint("tenant_id", "key"),
        tenant_fk("parent_id", "org_unit"),
    )


def operator_principal_v1(md: sa.MetaData) -> sa.Table:
    """Global (A8). Operators are a separate principal type (I11)."""
    return sa.Table(
        "operator_principal",
        md,
        _id(),
        sa.Column("email", sa.Text, nullable=False, unique=True),
        sa.Column("display_name", sa.Text, nullable=False),
        sa.Column("password_hash", sa.Text, nullable=False),
        sa.Column("totp_secret_enc", sa.Text, nullable=False),
        sa.Column("totp_last_step", sa.BigInteger),  # blocks TOTP code replay
        sa.Column("status", sa.Text, nullable=False, server_default="active"),
        _created_at(),
        _check_in("status", ("active", "disabled"), "status"),
    )


def operator_audit_v1(md: sa.MetaData) -> sa.Table:
    """Global, append-only: operator lifecycle actions that precede any tenant."""
    return sa.Table(
        "operator_audit",
        md,
        _id(),
        sa.Column("at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("actor_type", sa.Text, nullable=False),
        sa.Column("actor_id", sa.Text, nullable=False),
        sa.Column("action", sa.Text, nullable=False),
        sa.Column("target_type", sa.Text, nullable=False),
        sa.Column("target_id", sa.Text, nullable=False),
        _jsonb("detail"),
        _check_in("actor_type", ACTOR_TYPES, "actor_type"),
    )


def audit_event_v1(md: sa.MetaData) -> sa.Table:
    """Append-only (A9, I7). No conversation text and no secrets in ``detail``."""
    table = sa.Table(
        "audit_event",
        md,
        _id(),
        sa.Column("tenant_id", ID, sa.ForeignKey("organization.id"), nullable=False),
        sa.Column("at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("actor_type", sa.Text, nullable=False),
        sa.Column("actor_id", sa.Text, nullable=False),
        sa.Column("on_behalf_of", sa.Text),
        sa.Column("action", sa.Text, nullable=False),
        sa.Column("target_type", sa.Text, nullable=False),
        sa.Column("target_id", sa.Text, nullable=False),
        sa.Column("context_ref_id", ID),
        sa.Column("reason", sa.Text),
        _jsonb("detail"),
        _check_in("actor_type", ACTOR_TYPES, "actor_type"),
    )
    sa.Index("ix_audit_event_tenant_at", table.c.tenant_id, table.c.at)
    return table


# --------------------------------------------------------------------------- 0002

PERSON_STATUS = ("pending", "active", "disabled")
ROLE_KEYS = ("owner", "admin", "advisor", "instructor", "learner", "guest_instructor")
MEMBERSHIP_STATUS = ("invited", "pending", "active", "suspended", "ended")
EMAIL_TOKEN_PURPOSE = ("verify", "reset")
MAIL_PURPOSE = ("invite", "verify", "reset")
MAIL_STATUS = ("queued", "sent", "delivered", "bounced", "complained", "failed", "suppressed")
SUPPRESSION_REASON = ("hard_bounce", "complaint", "manual")


def person_v1(md: sa.MetaData) -> sa.Table:
    """Global (A5). ``primary_email`` is stored normalised (lowercase)."""
    return sa.Table(
        "person",
        md,
        _id(),
        sa.Column("primary_email", sa.Text, nullable=False, unique=True),
        _ts("email_verified_at"),
        sa.Column("display_name", sa.Text, nullable=False, server_default=""),
        sa.Column("status", sa.Text, nullable=False, server_default="pending"),
        _created_at(),
        _check_in("status", PERSON_STATUS, "status"),
        sa.CheckConstraint("primary_email = lower(primary_email)", name="email_normalised"),
    )


def auth_identity_v1(md: sa.MetaData) -> sa.Table:
    """Global. ``password_hash`` is argon2id (bcrypt only for a future legacy import)."""
    return sa.Table(
        "auth_identity",
        md,
        _id(),
        sa.Column("person_id", ID, sa.ForeignKey("person.id"), nullable=False),
        sa.Column("provider", sa.Text, nullable=False),
        sa.Column("subject", sa.Text, nullable=False),
        sa.Column("password_hash", sa.Text),
        sa.Column("hash_scheme", sa.Text, nullable=False, server_default="argon2id"),
        _created_at(),
        _ts("last_used_at"),
        sa.UniqueConstraint("provider", "subject"),
    )


def auth_session_v1(md: sa.MetaData) -> sa.Table:
    return tenant_table(
        md,
        "auth_session",
        sa.Column("person_id", ID, sa.ForeignKey("person.id"), nullable=False),
        _ts("last_seen_at", nullable=False),
        _ts("expires_at", nullable=False),
        _ts("revoked_at"),
        sa.Column("revoked_reason", sa.Text),
        sa.Column("ip_hash", sa.Text),
        sa.Column("user_agent", sa.Text),
    )


def refresh_token_v1(md: sa.MetaData) -> sa.Table:
    """Rotated on every use; reuse of a used token revokes the whole session (A5)."""
    return tenant_table(
        md,
        "refresh_token",
        sa.Column("session_id", ID, nullable=False),
        sa.Column("token_hash", sa.Text, nullable=False, unique=True),
        _ts("issued_at", nullable=False),
        _ts("expires_at", nullable=False),
        _ts("used_at"),
        sa.Column("replaced_by", ID),
        tenant_fk("session_id", "auth_session"),
    )


def email_token_v1(md: sa.MetaData) -> sa.Table:
    return tenant_table(
        md,
        "email_token",
        sa.Column("person_id", ID, sa.ForeignKey("person.id"), nullable=False),
        sa.Column("purpose", sa.Text, nullable=False),
        sa.Column("token_hash", sa.Text, unique=True),  # set by the mail job when sent
        _ts("expires_at", nullable=False),
        _ts("used_at"),
        _check_in("purpose", EMAIL_TOKEN_PURPOSE, "purpose"),
    )


def membership_v1(md: sa.MetaData) -> sa.Table:
    return tenant_table(
        md,
        "membership",
        sa.Column("person_id", ID, sa.ForeignKey("person.id"), nullable=False),
        sa.Column("unit_id", ID),
        sa.Column("role_key", sa.Text, nullable=False),
        sa.Column("status", sa.Text, nullable=False, server_default="invited"),
        _ts("valid_from"),
        _ts("valid_to"),
        sa.Column("age_class", sa.Text, nullable=False, server_default="adult"),
        _jsonb("external_ids"),
        sa.UniqueConstraint("tenant_id", "person_id", "role_key"),
        tenant_fk("unit_id", "org_unit"),
        _check_in("role_key", ROLE_KEYS, "role_key"),
        _check_in("status", MEMBERSHIP_STATUS, "status"),
        # Minors are blocked until a consent flow exists (IP-D07).
        _check_in("age_class", ("adult",), "age_class"),
    )


def invite_v1(md: sa.MetaData) -> sa.Table:
    return tenant_table(
        md,
        "invite",
        sa.Column("email", sa.Text, nullable=False),
        sa.Column("role_key", sa.Text, nullable=False),
        sa.Column("membership_id", ID, nullable=False),
        sa.Column("token_hash", sa.Text, unique=True),  # set by the mail job when sent
        _ts("expires_at", nullable=False),
        _ts("sent_at"),
        _ts("claimed_at"),
        _ts("revoked_at"),
        sa.Column("invited_by_type", sa.Text, nullable=False),
        sa.Column("invited_by_id", sa.Text, nullable=False),
        tenant_fk("membership_id", "membership"),
        _check_in("role_key", ROLE_KEYS, "role_key"),
    )


def outbound_email_v1(md: sa.MetaData) -> sa.Table:
    """One recipient per message (A12)."""
    return tenant_table(
        md,
        "outbound_email",
        sa.Column("purpose", sa.Text, nullable=False),
        sa.Column("recipient_email", sa.Text, nullable=False),
        sa.Column("related_type", sa.Text, nullable=False),
        sa.Column("related_id", ID, nullable=False),
        sa.Column("ses_message_id", sa.Text, unique=True),
        sa.Column("status", sa.Text, nullable=False, server_default="queued"),
        sa.Column("template_id", sa.Text, nullable=False),
        sa.Column("template_version", sa.Text, nullable=False),
        sa.Column("last_error", sa.Text),
        _ts("updated_at"),
        _check_in("purpose", MAIL_PURPOSE, "purpose"),
        _check_in("status", MAIL_STATUS, "status"),
    )


def email_suppression_v1(md: sa.MetaData) -> sa.Table:
    """Global: a hard bounce or complaint belongs to the address (A12)."""
    return sa.Table(
        "email_suppression",
        md,
        sa.Column("email", sa.Text, primary_key=True),
        sa.Column("reason", sa.Text, nullable=False),
        sa.Column("at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        _check_in("reason", SUPPRESSION_REASON, "reason"),
    )


# --------------------------------------------------------------------------- 0004

ASSIGNMENT_RELATIONS = ("instructs", "coordinates", "mentors")
ASSIGNMENT_TARGETS = ("run", "unit", "definition")


def assignment_v1(md: sa.MetaData) -> sa.Table:
    """Relationship rows behind relationship-scoped permissions (A6)."""
    table = tenant_table(
        md,
        "assignment",
        sa.Column("membership_id", ID, nullable=False),
        sa.Column("relation", sa.Text, nullable=False),
        sa.Column("target_type", sa.Text, nullable=False),
        sa.Column("target_id", ID, nullable=False),
        _ts("valid_from", nullable=False),
        _ts("valid_to"),
        sa.Column("created_by_release_id", ID),
        tenant_fk("membership_id", "membership"),
        _check_in("relation", ASSIGNMENT_RELATIONS, "relation"),
        _check_in("target_type", ASSIGNMENT_TARGETS, "target_type"),
    )
    sa.Index("ix_assignment_tenant_target", table.c.tenant_id, table.c.target_type, table.c.target_id)
    return table


def access_grant_v1(md: sa.MetaData) -> sa.Table:
    """Owner-created, time-boxed support access for an operator (A8, IP-D16).
    The table exists in the pilot; its use is a documented manual procedure."""
    return tenant_table(
        md,
        "access_grant",
        sa.Column("granted_by_membership_id", ID, nullable=False),
        sa.Column("operator_id", ID, sa.ForeignKey("operator_principal.id"), nullable=False),
        sa.Column("scope", sa.Text, nullable=False),
        sa.Column("reason", sa.Text, nullable=False),
        _ts("expires_at", nullable=False),
        _ts("revoked_at"),
        tenant_fk("granted_by_membership_id", "membership"),
    )


def context_ref_v1(md: sa.MetaData) -> sa.Table:
    """Server-assigned and immutable (I3): the app role may INSERT and SELECT only."""
    return tenant_table(
        md,
        "context_ref",
        sa.Column("person_id", ID, sa.ForeignKey("person.id"), nullable=False),
        sa.Column("zone", sa.Text, nullable=False),
        sa.Column("membership_id", ID),
        sa.Column("run_id", ID),
        sa.Column("activity_slot_id", ID),
        sa.Column("initiator", sa.Text, nullable=False, server_default="learner"),
        tenant_fk("membership_id", "membership"),
        _check_in("zone", ("personal", "institutional"), "zone"),
        _check_in("initiator", ("learner", "institution"), "initiator"),
        sa.CheckConstraint(
            "(zone = 'personal' AND membership_id IS NULL AND run_id IS NULL) "
            "OR (zone = 'institutional' AND membership_id IS NOT NULL)",
            name="zone_shape",
        ),
    )


# --------------------------------------------------------------------------- 0005

RELEASE_STATUS = (
    "pending_approval", "approved", "rejected", "stale", "applying",
    "applied", "complete", "degraded", "failed",
)
ITEM_STATUS = ("pending", "done", "failed")
VERSION_STATUS = ("draft", "published", "retired")
RUN_STATUS = ("planned", "open", "active", "closed", "archived")
ENROLLMENT_STATUS = ("pending", "active", "withdrawn", "transferred", "ended")
SLOT_KINDS = ("concept", "case", "lab", "reading", "assessment", "project", "discussion")
FRAMEWORK_KINDS = ("syllabus", "exam", "competency", "outcomes")
EDGE_TYPES = ("child_of", "exact_match_of", "part_of", "precedes", "related_to", "replaced_by")


def _key() -> sa.Column:
    return sa.Column("key", sa.Text, nullable=False)


def _release_ref() -> sa.Column:
    return sa.Column("created_by_release_id", ID)


def release_v1(md: sa.MetaData) -> sa.Table:
    return tenant_table(
        md,
        "release",
        _jsonb("config_payload"),
        sa.Column("template_id", sa.Text, nullable=False),
        sa.Column("template_version", sa.Text, nullable=False),
        _jsonb("plan"),
        sa.Column("plan_hash", sa.Text, nullable=False),
        sa.Column("status", sa.Text, nullable=False, server_default="pending_approval"),
        sa.Column("submitted_by", sa.Text, nullable=False),
        sa.Column("approved_by", sa.Text),
        _ts("approved_at"),
        sa.Column("approval_comment", sa.Text),
        sa.Column("applied_by", sa.Text),
        _ts("applied_at"),
        sa.Column("last_error", sa.Text),
        _check_in("status", RELEASE_STATUS, "status"),
    )


def provisioning_item_v1(md: sa.MetaData) -> sa.Table:
    return tenant_table(
        md,
        "provisioning_item",
        sa.Column("release_id", ID, nullable=False),
        sa.Column("item_key", sa.Text, nullable=False),
        sa.Column("kind", sa.Text, nullable=False),
        _jsonb("payload"),
        sa.Column("status", sa.Text, nullable=False, server_default="pending"),
        sa.Column("attempts", sa.Integer, nullable=False, server_default="0"),
        sa.Column("last_error", sa.Text),
        _ts("updated_at"),
        sa.UniqueConstraint("tenant_id", "release_id", "item_key"),
        tenant_fk("release_id", "release"),
        _check_in("status", ITEM_STATUS, "status"),
    )


def readiness_fact_v1(md: sa.MetaData) -> sa.Table:
    return tenant_table(
        md,
        "readiness_fact",
        sa.Column("fact_key", sa.Text, nullable=False),
        sa.Column("value", JSONB, nullable=False),
        sa.Column("stated_by", sa.Text, nullable=False),
        _ts("stated_at", nullable=False),
        sa.UniqueConstraint("tenant_id", "fact_key"),
    )


def definition_v1(md: sa.MetaData) -> sa.Table:
    return tenant_table(
        md,
        "definition",
        _key(),
        sa.Column("owner_tenant_id", ID, nullable=False),
        sa.Column("kind_label", sa.Text, nullable=False),
        sa.Column("title", sa.Text, nullable=False),
        sa.Column("system_of_record", sa.Text),
        sa.Column("status", sa.Text, nullable=False, server_default="active"),
        _release_ref(),
        sa.UniqueConstraint("tenant_id", "key"),
    )


def definition_version_v1(md: sa.MetaData) -> sa.Table:
    """Immutable once ``pinned_at`` is set (a Run uses it)."""
    return tenant_table(
        md,
        "definition_version",
        sa.Column("definition_id", ID, nullable=False),
        sa.Column("version", sa.Integer, nullable=False),
        sa.Column("status", sa.Text, nullable=False, server_default="draft"),
        sa.Column("template_id", sa.Text, nullable=False),
        sa.Column("template_version", sa.Text, nullable=False),
        _ts("published_at"),
        _ts("pinned_at"),
        _release_ref(),
        sa.UniqueConstraint("tenant_id", "definition_id", "version"),
        tenant_fk("definition_id", "definition"),
        _check_in("status", VERSION_STATUS, "status"),
    )


def definition_node_v1(md: sa.MetaData) -> sa.Table:
    return tenant_table(
        md,
        "definition_node",
        sa.Column("version_id", ID, nullable=False),
        _key(),
        sa.Column("parent_id", ID),
        sa.Column("position", sa.Integer, nullable=False, server_default="0"),
        sa.Column("node_label", sa.Text, nullable=False),
        sa.Column("title", sa.Text, nullable=False),
        _jsonb("facets"),
        _jsonb("objectives", "'[]'::jsonb"),
        _release_ref(),
        sa.UniqueConstraint("tenant_id", "version_id", "key"),
        tenant_fk("version_id", "definition_version"),
        tenant_fk("parent_id", "definition_node"),
    )


def activity_slot_v1(md: sa.MetaData) -> sa.Table:
    return tenant_table(
        md,
        "activity_slot",
        sa.Column("node_id", ID, nullable=False),
        _key(),
        sa.Column("slot_kind", sa.Text, nullable=False),
        sa.Column("capability_template", sa.Text),
        _jsonb("settings"),
        _release_ref(),
        sa.UniqueConstraint("tenant_id", "node_id", "key"),
        tenant_fk("node_id", "definition_node"),
        _check_in("slot_kind", SLOT_KINDS, "slot_kind"),
    )


def period_v1(md: sa.MetaData) -> sa.Table:
    return tenant_table(
        md,
        "period",
        _key(),
        sa.Column("parent_id", ID),
        sa.Column("period_label", sa.Text, nullable=False),
        sa.Column("starts_at", sa.Date, nullable=False),
        sa.Column("ends_at", sa.Date, nullable=False),
        _release_ref(),
        sa.UniqueConstraint("tenant_id", "key"),
        tenant_fk("parent_id", "period"),
        sa.CheckConstraint("ends_at >= starts_at", name="dates"),
    )


def run_v1(md: sa.MetaData) -> sa.Table:
    return tenant_table(
        md,
        "run",
        _key(),
        sa.Column("definition_version_id", ID, nullable=False),
        sa.Column("unit_id", ID),
        sa.Column("period_id", ID, nullable=False),
        sa.Column("display_label", sa.Text, nullable=False),
        sa.Column("status", sa.Text, nullable=False, server_default="planned"),
        sa.Column("license_id", ID),  # reserved (IP-D25)
        sa.Column("system_of_record", sa.Text),
        _jsonb("external_ids"),
        _release_ref(),
        sa.UniqueConstraint("tenant_id", "key"),
        tenant_fk("definition_version_id", "definition_version"),
        tenant_fk("unit_id", "org_unit"),
        tenant_fk("period_id", "period"),
        _check_in("status", RUN_STATUS, "status"),
    )


def run_schedule_v1(md: sa.MetaData) -> sa.Table:
    return tenant_table(
        md,
        "run_schedule",
        sa.Column("run_id", ID, nullable=False),
        sa.Column("node_id", ID, nullable=False),
        _ts("release_at", nullable=False),
        _ts("session_at"),
        sa.Column("external_link", sa.Text),
        _release_ref(),
        sa.UniqueConstraint("tenant_id", "run_id", "node_id"),
        tenant_fk("run_id", "run"),
        tenant_fk("node_id", "definition_node"),
    )


def enrollment_v1(md: sa.MetaData) -> sa.Table:
    """Learners only; instructors are Assignments. Completion is not a status (IP-D24)."""
    return tenant_table(
        md,
        "enrollment",
        sa.Column("run_id", ID, nullable=False),
        sa.Column("membership_id", ID, nullable=False),
        sa.Column("role_in_run", sa.Text, nullable=False, server_default="learner"),
        sa.Column("status", sa.Text, nullable=False, server_default="pending"),
        _ts("started_at"),
        _ts("ended_at"),
        sa.Column("registration_id", sa.Text),
        sa.UniqueConstraint("tenant_id", "run_id", "membership_id"),
        tenant_fk("run_id", "run"),
        tenant_fk("membership_id", "membership"),
        _check_in("role_in_run", ("learner", "observer"), "role_in_run"),
        _check_in("status", ENROLLMENT_STATUS, "status"),
    )


def person_group_v1(md: sa.MetaData) -> sa.Table:
    return tenant_table(
        md,
        "person_group",
        _key(),
        sa.Column("run_id", ID),
        sa.Column("label", sa.Text, nullable=False),
        sa.Column("purpose", sa.Text),
        _release_ref(),
        sa.UniqueConstraint("tenant_id", "key"),
        tenant_fk("run_id", "run"),
    )


def person_group_member_v1(md: sa.MetaData) -> sa.Table:
    return tenant_table(
        md,
        "person_group_member",
        sa.Column("group_id", ID, nullable=False),
        sa.Column("membership_id", ID, nullable=False),
        sa.UniqueConstraint("tenant_id", "group_id", "membership_id"),
        tenant_fk("group_id", "person_group"),
        tenant_fk("membership_id", "membership"),
    )


def framework_v1(md: sa.MetaData) -> sa.Table:
    return tenant_table(
        md,
        "framework",
        _key(),
        sa.Column("kind", sa.Text, nullable=False),
        sa.Column("title", sa.Text, nullable=False),
        sa.Column("version", sa.Text, nullable=False),
        sa.Column("owner", sa.Text, nullable=False, server_default="tenant"),
        _release_ref(),
        sa.UniqueConstraint("tenant_id", "key"),
        _check_in("kind", FRAMEWORK_KINDS, "kind"),
        _check_in("owner", ("tenant", "platform"), "owner"),
    )


def framework_node_v1(md: sa.MetaData) -> sa.Table:
    return tenant_table(
        md,
        "framework_node",
        sa.Column("framework_id", ID, nullable=False),
        sa.Column("parent_id", ID),
        sa.Column("code", sa.Text, nullable=False),
        sa.Column("title", sa.Text, nullable=False),
        _jsonb("facets"),
        _release_ref(),
        sa.UniqueConstraint("tenant_id", "framework_id", "code"),
        tenant_fk("framework_id", "framework"),
        tenant_fk("parent_id", "framework_node"),
    )


def framework_edge_v1(md: sa.MetaData) -> sa.Table:
    return tenant_table(
        md,
        "framework_edge",
        sa.Column("from_node_id", ID, nullable=False),
        sa.Column("to_node_id", ID, nullable=False),
        sa.Column("edge_type", sa.Text, nullable=False),
        _release_ref(),
        sa.UniqueConstraint("tenant_id", "from_node_id", "to_node_id", "edge_type"),
        tenant_fk("from_node_id", "framework_node"),
        tenant_fk("to_node_id", "framework_node"),
        _check_in("edge_type", EDGE_TYPES, "edge_type"),
    )


def node_alignment_v1(md: sa.MetaData) -> sa.Table:
    return tenant_table(
        md,
        "node_alignment",
        sa.Column("definition_node_id", ID, nullable=False),
        sa.Column("framework_node_id", ID, nullable=False),
        _release_ref(),
        sa.UniqueConstraint("tenant_id", "definition_node_id", "framework_node_id"),
        tenant_fk("definition_node_id", "definition_node"),
        tenant_fk("framework_node_id", "framework_node"),
    )


EDUCATION_BUILDERS_0005 = (
    release_v1, provisioning_item_v1, readiness_fact_v1, definition_v1, definition_version_v1,
    definition_node_v1, activity_slot_v1, period_v1, run_v1, run_schedule_v1, enrollment_v1,
    person_group_v1, person_group_member_v1, framework_v1, framework_node_v1, framework_edge_v1,
    node_alignment_v1,
)


# --------------------------------------------------------------------------- 0006

RESOURCE_KINDS = ("document", "book", "recording_link", "dataset", "lab_template", "question_bank", "kb")
PROCESSING_STATUS = ("pending", "indexed", "failed", "stored")
BINDING_PURPOSES = ("core", "reference", "practice", "assessment")


def resource_v1(md: sa.MetaData) -> sa.Table:
    """Institutional content with rights and provenance (C4)."""
    return tenant_table(
        md,
        "resource",
        _key(),
        sa.Column("kind", sa.Text, nullable=False),
        sa.Column("title", sa.Text, nullable=False),
        sa.Column("current_version_id", ID),
        sa.Column("rights_basis", sa.Text, nullable=False),
        sa.Column("rights_attested_by", sa.Text, nullable=False),
        _ts("rights_attested_at", nullable=False),
        sa.Column("usage_restrictions", sa.Text),
        _jsonb("provenance"),
        sa.Column("status", sa.Text, nullable=False, server_default="active"),
        _release_ref(),
        sa.UniqueConstraint("tenant_id", "key"),
        _check_in("kind", RESOURCE_KINDS, "kind"),
        _check_in("status", ("active", "retired"), "status"),
    )


def resource_version_v1(md: sa.MetaData) -> sa.Table:
    return tenant_table(
        md,
        "resource_version",
        sa.Column("resource_id", ID, nullable=False),
        sa.Column("version", sa.Integer, nullable=False),
        sa.Column("object_key", sa.Text),
        sa.Column("content_hash", sa.Text),
        sa.Column("byte_size", sa.BigInteger),
        sa.Column("media_type", sa.Text),
        sa.Column("external_url", sa.Text),
        sa.Column("processing_status", sa.Text, nullable=False, server_default="pending"),
        sa.Column("processing_error", sa.Text),
        _release_ref(),
        sa.UniqueConstraint("tenant_id", "resource_id", "version"),
        tenant_fk("resource_id", "resource"),
        _check_in("processing_status", PROCESSING_STATUS, "processing_status"),
        sa.CheckConstraint(
            "(object_key IS NOT NULL AND content_hash IS NOT NULL) OR external_url IS NOT NULL",
            name="has_content",
        ),
    )


def resource_binding_v1(md: sa.MetaData) -> sa.Table:
    table = tenant_table(
        md,
        "resource_binding",
        sa.Column("resource_version_id", ID, nullable=False),
        sa.Column("target_type", sa.Text, nullable=False),
        sa.Column("target_id", ID, nullable=False),
        sa.Column("purpose", sa.Text, nullable=False, server_default="core"),
        _ts("effective_from", nullable=False),
        _ts("effective_to"),
        _release_ref(),
        tenant_fk("resource_version_id", "resource_version"),
        _check_in("target_type", ("node", "run"), "target_type"),
        _check_in("purpose", BINDING_PURPOSES, "purpose"),
    )
    sa.Index("ix_resource_binding_tenant_target", table.c.tenant_id, table.c.target_type, table.c.target_id)
    return table


CONTENT_BUILDERS_0006 = (resource_v1, resource_version_v1, resource_binding_v1)


# --------------------------------------------------------------------------- 0007

ROSTER_STATUS = ("previewed", "committed", "rolled_back", "expired", "failed")
DEPARTURE_STATUS = ("pending", "exported", "failed")


def roster_import_v1(md: sa.MetaData) -> sa.Table:
    """One roster upload (D5). The raw file is never stored."""
    return tenant_table(
        md,
        "roster_import",
        sa.Column("status", sa.Text, nullable=False, server_default="previewed"),
        sa.Column("default_run_id", ID),
        sa.Column("file_sha256", sa.Text, nullable=False),
        sa.Column("row_count", sa.Integer, nullable=False),
        _jsonb("counts"),
        sa.Column("preview_hash", sa.Text, nullable=False),
        _jsonb("mapping"),
        sa.Column("policy_release_id", ID),
        sa.Column("created_by_membership_id", ID, nullable=False),
        _ts("expires_at", nullable=False),
        _ts("committed_at"),
        _ts("rollback_until"),
        _ts("rolled_back_at"),
        sa.Column("error_code", sa.Text),
        _ts("pii_purged_at"),
        tenant_fk("default_run_id", "run"),
        tenant_fk("created_by_membership_id", "membership"),
        _check_in("status", ROSTER_STATUS, "status"),
    )


def roster_import_row_v1(md: sa.MetaData) -> sa.Table:
    table = tenant_table(
        md,
        "roster_import_row",
        sa.Column("import_id", ID, nullable=False),
        sa.Column("line_no", sa.Integer, nullable=False),
        sa.Column("email", sa.Text),
        sa.Column("display_name", sa.Text),
        sa.Column("role_key", sa.Text),
        sa.Column("run_id", ID),
        sa.Column("external_user_id", sa.Text),
        sa.Column("group_id", ID),
        _jsonb("inputs"),  # the parsed row as uploaded; purged with the PII (D5)
        sa.Column("outcome", sa.Text, nullable=False),
        sa.Column("membership_action", sa.Text, nullable=False),
        sa.Column("run_action", sa.Text, nullable=False),
        _jsonb("reasons", "'[]'::jsonb"),
        _jsonb("warnings", "'[]'::jsonb"),
        sa.Column("person_id", ID),
        sa.Column("membership_id", ID),
        sa.Column("enrollment_id", ID),
        sa.Column("assignment_id", ID),
        sa.Column("group_member_id", ID),
        sa.Column("invite_id", ID),
        _jsonb("undo"),
        sa.Column("rollback_result", sa.Text),
        tenant_fk("import_id", "roster_import"),
        tenant_fk("run_id", "run"),
        tenant_fk("group_id", "person_group"),
    )
    sa.Index("ix_roster_import_row_tenant_import", table.c.tenant_id, table.c.import_id, table.c.line_no)
    return table


def departure_v1(md: sa.MetaData) -> sa.Table:
    """Durable trigger for the departure export (D6, E14)."""
    return tenant_table(
        md,
        "departure",
        sa.Column("membership_id", ID, nullable=False),
        sa.Column("status", sa.Text, nullable=False, server_default="pending"),
        sa.Column("attempts", sa.Integer, nullable=False, server_default="0"),
        sa.Column("last_error", sa.Text),
        sa.Column("sha256", sa.Text),
        sa.Column("key_id", sa.Text),
        _ts("exported_at"),
        _ts("updated_at"),
        sa.UniqueConstraint("tenant_id", "membership_id"),
        tenant_fk("membership_id", "membership"),
        _check_in("status", DEPARTURE_STATUS, "status"),
    )


PEOPLE_BUILDERS_0007 = (roster_import_v1, roster_import_row_v1, departure_v1)


def enrollment_v2(md: sa.MetaData) -> sa.Table:
    """0007: provenance of roster-created enrollments (D5)."""
    table = enrollment_v1(md)
    table.append_column(sa.Column("created_by_import_id", ID))
    table.append_constraint(tenant_fk("created_by_import_id", "roster_import"))
    return table


def assignment_v2(md: sa.MetaData) -> sa.Table:
    """0007: provenance, and one open assignment per relationship (D5)."""
    table = assignment_v1(md)
    table.append_column(sa.Column("created_by_import_id", ID))
    table.append_constraint(tenant_fk("created_by_import_id", "roster_import"))
    sa.Index(
        "uq_assignment_open", table.c.tenant_id, table.c.membership_id, table.c.relation,
        table.c.target_type, table.c.target_id, unique=True,
        postgresql_where=sa.text("valid_to IS NULL"),
    )
    return table


def person_group_member_v2(md: sa.MetaData) -> sa.Table:
    """0007: removal is a timestamp, never a DELETE (G §5.1)."""
    table = person_group_member_v1(md)
    table.append_column(sa.Column("added_at", sa.DateTime(timezone=True), nullable=False,
                                  server_default=sa.func.now()))
    table.append_column(sa.Column("removed_at", sa.DateTime(timezone=True)))
    return table


# --------------------------------------------------------------------------- 0008

SUBMISSION_STATUS = ("pending", "evaluated", "failed")
EVIDENCE_KINDS = ("formative_feedback", "instructor_judgement")
EVIDENCE_SOURCES = ("tutor", "instructor")
BANDS = ("not_yet", "developing", "meets", "exceeds")
BREAK_GLASS_STATUS = ("requested", "approved", "denied", "revoked", "expired")
BREAK_GLASS_REASONS = ("safety", "conduct_investigation", "legal_request", "learner_request")
TURN_STATUS = ("queued", "running", "waiting_input", "completed", "failed", "cancelled")


def inst_session_v1(md: sa.MetaData) -> sa.Table:
    """An institutional conversation (E5). Bound to one ContextRef for life (I3)."""
    table = tenant_table(
        md,
        "inst_session",
        sa.Column("person_id", ID, sa.ForeignKey("person.id"), nullable=False),
        sa.Column("context_ref_id", ID, nullable=False),
        sa.Column("membership_id", ID, nullable=False),
        sa.Column("run_id", ID, nullable=False),
        sa.Column("title", sa.Text, nullable=False, server_default="New conversation"),
        _jsonb("preferences"),
        sa.Column("compressed_summary", sa.Text, nullable=False, server_default=""),
        sa.Column("summary_up_to_msg_id", sa.BigInteger, nullable=False, server_default="0"),
        _ts("deleted_at"),
        _ts("updated_at", nullable=False),
        tenant_fk("context_ref_id", "context_ref"),
        tenant_fk("membership_id", "membership"),
        tenant_fk("run_id", "run"),
    )
    sa.Index("ix_inst_session_tenant_owner", table.c.tenant_id, table.c.person_id, table.c.context_ref_id,
             table.c.updated_at)
    return table


def inst_message_v1(md: sa.MetaData) -> sa.Table:
    """Messages keep integer ids, like the personal store, because the turn
    pipeline orders and watermarks by id (summary_up_to_msg_id)."""
    table = sa.Table(
        "inst_message",
        md,
        sa.Column("id", sa.BigInteger, sa.Identity(), primary_key=True),
        sa.Column("tenant_id", ID, sa.ForeignKey("organization.id"), nullable=False),
        sa.Column("session_id", ID, nullable=False),
        sa.Column("parent_message_id", sa.BigInteger),
        sa.Column("role", sa.Text, nullable=False),
        sa.Column("content", sa.Text, nullable=False, server_default=""),
        sa.Column("capability", sa.Text, nullable=False, server_default=""),
        _jsonb("events", "'[]'::jsonb"),
        _jsonb("metadata"),
        sa.Column("turn_id", sa.Text),
        _ts("superseded_at"),
        _created_at(),
        sa.UniqueConstraint("tenant_id", "id"),
        tenant_fk("session_id", "inst_session"),
    )
    sa.Index("ix_inst_message_tenant_session", table.c.tenant_id, table.c.session_id, table.c.id)
    return table


def inst_turn_v1(md: sa.MetaData) -> sa.Table:
    table = sa.Table(
        "inst_turn",
        md,
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column("tenant_id", ID, sa.ForeignKey("organization.id"), nullable=False),
        sa.Column("session_id", ID, nullable=False),
        sa.Column("capability", sa.Text, nullable=False, server_default=""),
        sa.Column("status", sa.Text, nullable=False, server_default="running"),
        sa.Column("error", sa.Text, nullable=False, server_default=""),
        sa.Column("owner_id", sa.Text, nullable=False, server_default=""),
        sa.Column("fencing_token", sa.BigInteger, nullable=False, server_default="0"),
        sa.Column("state_version", sa.Integer, nullable=False, server_default="1"),
        sa.Column("failure_code", sa.Text, nullable=False, server_default=""),
        sa.Column("retryable", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("assistant_message_id", sa.BigInteger),
        _created_at(),
        _ts("updated_at", nullable=False),
        _ts("finished_at"),
        sa.UniqueConstraint("tenant_id", "id"),
        tenant_fk("session_id", "inst_session"),
        _check_in("status", TURN_STATUS, "status"),
    )
    sa.Index("ix_inst_turn_tenant_session", table.c.tenant_id, table.c.session_id, table.c.updated_at)
    sa.Index("uq_inst_turn_one_active", table.c.session_id, unique=True,
             postgresql_where=sa.text("status IN ('queued', 'running', 'waiting_input')"))
    return table


def inst_turn_event_v1(md: sa.MetaData) -> sa.Table:
    table = sa.Table(
        "inst_turn_event",
        md,
        sa.Column("id", sa.BigInteger, sa.Identity(), primary_key=True),
        sa.Column("tenant_id", ID, sa.ForeignKey("organization.id"), nullable=False),
        sa.Column("turn_id", sa.Text, nullable=False),
        sa.Column("seq", sa.Integer, nullable=False),
        _jsonb("event"),
        _created_at(),
        sa.UniqueConstraint("tenant_id", "turn_id", "seq"),
        tenant_fk("turn_id", "inst_turn"),
    )
    return table


def conversation_share_v1(md: sa.MetaData) -> sa.Table:
    return tenant_table(
        md,
        "conversation_share",
        sa.Column("session_id", ID, nullable=False),
        sa.Column("up_to_message_id", sa.BigInteger, nullable=False),
        sa.Column("created_by_person_id", ID, sa.ForeignKey("person.id"), nullable=False),
        _ts("revoked_at"),
        tenant_fk("session_id", "inst_session"),
    )


def break_glass_v1(md: sa.MetaData) -> sa.Table:
    return tenant_table(
        md,
        "break_glass",
        sa.Column("learner_membership_id", ID, nullable=False),
        sa.Column("run_id", ID, nullable=False),
        sa.Column("requested_by_person_id", ID, sa.ForeignKey("person.id"), nullable=False),
        sa.Column("requested_by_membership_id", ID, nullable=False),
        sa.Column("reason_code", sa.Text, nullable=False),
        sa.Column("reason", sa.Text, nullable=False),
        sa.Column("hours", sa.Integer, nullable=False),
        sa.Column("status", sa.Text, nullable=False, server_default="requested"),
        sa.Column("approved_by_person_id", ID, sa.ForeignKey("person.id")),
        _ts("approved_at"),
        _ts("expires_at"),
        _ts("revoked_at"),
        tenant_fk("learner_membership_id", "membership"),
        tenant_fk("requested_by_membership_id", "membership"),
        tenant_fk("run_id", "run"),
        _check_in("status", BREAK_GLASS_STATUS, "status"),
        _check_in("reason_code", BREAK_GLASS_REASONS, "reason_code"),
        sa.CheckConstraint("approved_by_person_id IS NULL OR approved_by_person_id <> requested_by_person_id",
                           name="maker_checker"),
    )


def work_submission_v1(md: sa.MetaData) -> sa.Table:
    """Learner work submitted for feedback (E7): the only source of evidence."""
    return tenant_table(
        md,
        "work_submission",
        sa.Column("person_id", ID, sa.ForeignKey("person.id"), nullable=False),
        sa.Column("membership_id", ID, nullable=False),
        sa.Column("enrollment_id", ID, nullable=False),
        sa.Column("run_id", ID, nullable=False),
        sa.Column("node_id", ID, nullable=False),
        sa.Column("activity_slot_id", ID, nullable=False),
        sa.Column("context_ref_id", ID, nullable=False),
        sa.Column("text", sa.Text),
        sa.Column("link", sa.Text),
        sa.Column("status", sa.Text, nullable=False, server_default="pending"),
        sa.Column("attempts", sa.Integer, nullable=False, server_default="0"),
        sa.Column("last_error", sa.Text),
        sa.Column("supersedes", ID),
        _ts("updated_at", nullable=False),
        tenant_fk("membership_id", "membership"),
        tenant_fk("enrollment_id", "enrollment"),
        tenant_fk("run_id", "run"),
        tenant_fk("node_id", "definition_node"),
        tenant_fk("activity_slot_id", "activity_slot"),
        tenant_fk("context_ref_id", "context_ref"),
        _check_in("status", SUBMISSION_STATUS, "status"),
        sa.CheckConstraint("(text IS NOT NULL) <> (link IS NOT NULL)", name="text_or_link"),
    )


def submission_feedback_v1(md: sa.MetaData) -> sa.Table:
    return tenant_table(
        md,
        "submission_feedback",
        sa.Column("submission_id", ID, nullable=False),
        sa.Column("text", sa.Text, nullable=False),
        sa.UniqueConstraint("tenant_id", "submission_id"),
        tenant_fk("submission_id", "work_submission"),
    )


def evidence_v1(md: sa.MetaData) -> sa.Table:
    """Append-only (I6): aven_app has INSERT and SELECT only. ``id`` is the
    server-generated ``evidence_id``."""
    table = tenant_table(
        md,
        "evidence",
        sa.Column("person_id", ID, sa.ForeignKey("person.id"), nullable=False),
        sa.Column("membership_id", ID, nullable=False),
        sa.Column("enrollment_id", ID, nullable=False),
        sa.Column("run_id", ID, nullable=False),
        sa.Column("definition_version_id", ID, nullable=False),
        sa.Column("node_id", ID, nullable=False),
        sa.Column("activity_slot_id", ID, nullable=False),
        _jsonb("resource_version_ids", "'[]'::jsonb"),
        sa.Column("kind", sa.Text, nullable=False),
        sa.Column("source", sa.Text, nullable=False),
        sa.Column("advisory", sa.Boolean, nullable=False),
        sa.Column("submission_id", ID),
        _jsonb("result"),
        sa.Column("route_id", sa.Text),
        sa.Column("model", sa.Text),
        sa.Column("evaluation_version", sa.Text),
        sa.Column("actor_person_id", ID, sa.ForeignKey("person.id")),
        sa.Column("supersedes", ID),
        tenant_fk("membership_id", "membership"),
        tenant_fk("enrollment_id", "enrollment"),
        tenant_fk("run_id", "run"),
        tenant_fk("definition_version_id", "definition_version"),
        tenant_fk("node_id", "definition_node"),
        tenant_fk("activity_slot_id", "activity_slot"),
        tenant_fk("submission_id", "work_submission"),
        tenant_fk("supersedes", "evidence"),
        _check_in("kind", EVIDENCE_KINDS, "kind"),
        _check_in("source", EVIDENCE_SOURCES, "source"),
    )
    sa.Index("ix_evidence_tenant_run", table.c.tenant_id, table.c.run_id, table.c.person_id)
    sa.Index("uq_evidence_supersedes", table.c.tenant_id, table.c.supersedes, unique=True,
             postgresql_where=sa.text("supersedes IS NOT NULL"))
    return table


def llm_usage_v1(md: sa.MetaData) -> sa.Table:
    """Append-only usage of institutional LLM calls (E12, IP-D29)."""
    table = tenant_table(
        md,
        "llm_usage",
        sa.Column("person_id", ID),
        sa.Column("context_ref_id", ID),
        sa.Column("run_id", ID),
        sa.Column("purpose", sa.Text, nullable=False),
        sa.Column("session_id", sa.Text),
        sa.Column("turn_id", sa.Text),
        sa.Column("submission_id", ID),
        sa.Column("route_id", sa.Text, nullable=False),
        sa.Column("model", sa.Text, nullable=False),
        sa.Column("prompt_tokens", sa.Integer, nullable=False, server_default="0"),
        sa.Column("completion_tokens", sa.Integer, nullable=False, server_default="0"),
        sa.Column("total_tokens", sa.Integer, nullable=False, server_default="0"),
        sa.Column("estimated_cost", sa.Numeric(14, 6), nullable=False, server_default="0"),
        sa.Column("price_version", sa.Text, nullable=False),
        _ts("at", nullable=False),
        _check_in("purpose", ("chat", "evaluation", "embedding"), "purpose"),
    )
    sa.Index("ix_llm_usage_tenant_at", table.c.tenant_id, table.c.at)
    return table


def membership_preference_v1(md: sa.MetaData) -> sa.Table:
    return tenant_table(
        md,
        "membership_preference",
        sa.Column("membership_id", ID, nullable=False),
        sa.Column("personal_memory_enabled", sa.Boolean, nullable=False, server_default=sa.false()),
        _ts("updated_at", nullable=False),
        sa.UniqueConstraint("tenant_id", "membership_id"),
        tenant_fk("membership_id", "membership"),
    )


CONVERSATION_BUILDERS_0008 = (
    inst_session_v1, inst_message_v1, inst_turn_v1, inst_turn_event_v1, conversation_share_v1,
    break_glass_v1, work_submission_v1, submission_feedback_v1, evidence_v1, llm_usage_v1,
    membership_preference_v1,
)

MAIL_PURPOSE_V2 = (*MAIL_PURPOSE, "notice")


def outbound_email_v2(md: sa.MetaData) -> sa.Table:
    """0008: purpose ``notice`` (break-glass, E8)."""
    table = outbound_email_v1(md)
    for constraint in list(table.constraints):
        if isinstance(constraint, sa.CheckConstraint) and constraint.name == "purpose":
            table.constraints.remove(constraint)
    table.append_constraint(_check_in("purpose", MAIL_PURPOSE_V2, "purpose"))
    return table


def template_catalog_v1(md: sa.MetaData) -> sa.Table:
    """Global. Templates ship in the code repository (B2)."""
    return sa.Table(
        "template_catalog",
        md,
        sa.Column("template_id", sa.Text, primary_key=True),
        sa.Column("version", sa.Text, primary_key=True),
        sa.Column("environment_kind", sa.Text, nullable=False),
        sa.Column("content_hash", sa.Text, nullable=False),
        sa.Column(
            "loaded_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )


def studio_draft_v1(md: sa.MetaData) -> sa.Table:
    """0009: private author-owned configuration drafts, never student rosters."""
    return tenant_table(
        md, "studio_draft",
        sa.Column("author_id", ID, sa.ForeignKey("person.id"), nullable=False),
        sa.Column("revision", sa.Integer, nullable=False, server_default="1"),
        sa.Column("status", sa.Text, nullable=False, server_default="draft"),
        _jsonb("body"), sa.Column("release_id", ID),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        tenant_fk("release_id", "release"),
        _check_in("status", ("draft", "submitted"), "status"),
        sa.CheckConstraint("revision > 0", name="revision_positive"),
        sa.Index("ix_studio_draft_tenant_author", "tenant_id", "author_id"),
    )
