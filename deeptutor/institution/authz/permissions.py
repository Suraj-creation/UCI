"""The pilot permission table — the canonical home of the permission matrix
(G §5.6; reconciliation 2026-11-08). Tenant overrides are deferred.

Operators and system principals hold no row here: operators reach only the
CLI commands of A8, and no role reads personal data (I5, I11).
"""

from __future__ import annotations

#: People provisioning (D8): the programme lead (advisor) imports rosters, enrolls,
#: assigns instructors and ends learner memberships. Owner ruling D14 q1 (2026-11-12).
PEOPLE_STAFF = (
    "people.import", "people.read", "people.enroll", "people.assign", "people.end_learner",
)

ROLE_PERMISSIONS: dict[str, frozenset[str]] = {
    "owner": frozenset(
        {
            "config.read", "config.approve", "people.invite", "people.manage",
            "programme.read", "content.read", "audit.read", "evidence.read.run",
            *PEOPLE_STAFF,
        }
    ),
    "admin": frozenset(
        {
            "config.read", "config.approve", "people.invite", "people.manage",
            "programme.read", "content.read", "audit.read", "evidence.read.run",
            *PEOPLE_STAFF,
        }
    ),
    "advisor": frozenset(
        {"config.read", "people.invite", "programme.read", "content.read", "evidence.read.run",
         *PEOPLE_STAFF}
    ),
    "instructor": frozenset(
        {"programme.read", "content.read", "evidence.read.run", "conversation.read.shared",
         "people.read"}
    ),
    "learner": frozenset({"programme.read", "content.read"}),
    "guest_instructor": frozenset(),  # reserved
}

#: Roles an advisor may invite (G §5.6: "learner, instructor only").
ADVISOR_INVITABLE = frozenset({"learner", "instructor"})

#: Permissions whose decision also depends on a relationship to the resource.
RELATIONSHIP_SCOPED = frozenset(
    {"people.invite", "programme.read", "content.read", "evidence.read.run", "conversation.read.shared",
     "people.read"}
)

ALL_PERMISSIONS = frozenset().union(*ROLE_PERMISSIONS.values())
