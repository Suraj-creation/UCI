"""The pilot permission table — the canonical home of the permission matrix
(G §5.6; reconciliation 2026-11-08). Tenant overrides are deferred.

Operators and system principals hold no row here: operators reach only the
CLI commands of A8, and no role reads personal data (I5, I11).
"""

from __future__ import annotations

ROLE_PERMISSIONS: dict[str, frozenset[str]] = {
    "owner": frozenset(
        {
            "config.read", "config.approve", "people.invite", "people.manage",
            "programme.read", "content.read", "audit.read", "evidence.read.run",
        }
    ),
    "admin": frozenset(
        {
            "config.read", "config.approve", "people.invite", "people.manage",
            "programme.read", "content.read", "audit.read", "evidence.read.run",
        }
    ),
    "advisor": frozenset(
        {"config.read", "people.invite", "programme.read", "content.read", "evidence.read.run"}
    ),
    "instructor": frozenset(
        {"programme.read", "content.read", "evidence.read.run", "conversation.read.shared"}
    ),
    "learner": frozenset({"programme.read", "content.read"}),
    "guest_instructor": frozenset(),  # reserved
}

#: Roles an advisor may invite (G §5.6: "learner, instructor only").
ADVISOR_INVITABLE = frozenset({"learner", "instructor"})

#: Permissions whose decision also depends on a relationship to the resource.
RELATIONSHIP_SCOPED = frozenset(
    {"people.invite", "programme.read", "content.read", "evidence.read.run", "conversation.read.shared"}
)

ALL_PERMISSIONS = frozenset().union(*ROLE_PERMISSIONS.values())
