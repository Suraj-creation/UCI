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

#: Institutional conversations and evidence (E7, E8, E12). Owner and admin only.
GOVERNANCE = ("usage.read", "conversation.break_glass.request", "conversation.break_glass.approve")

#: Dashboard read models (F10).
DASHBOARD_STAFF = ("dashboard.read", "run.summary.read", "programme.detail.read")

ROLE_PERMISSIONS: dict[str, frozenset[str]] = {
    "owner": frozenset(
        {
            "config.read", "config.write", "config.apply", "config.approve", "people.invite", "people.manage",
            "programme.read", "content.read", "audit.read", "evidence.read.run",
            *PEOPLE_STAFF, *GOVERNANCE, *DASHBOARD_STAFF,
        }
    ),
    "admin": frozenset(
        {
            "config.read", "config.write", "config.apply", "config.approve", "people.invite", "people.manage",
            "programme.read", "content.read", "audit.read", "evidence.read.run",
            *PEOPLE_STAFF, *GOVERNANCE, *DASHBOARD_STAFF,
        }
    ),
    "advisor": frozenset(
        {"config.read", "people.invite", "programme.read", "content.read", "evidence.read.run",
         *PEOPLE_STAFF, *DASHBOARD_STAFF}
    ),
    "instructor": frozenset(
        {"programme.read", "content.read", "evidence.read.run", "conversation.read.shared",
         "people.read", "evidence.judge", "submission.read.run", "dashboard.read", "run.summary.read"}
    ),
    "learner": frozenset({"programme.read", "content.read", "evidence.submit.self"}),
    "guest_instructor": frozenset(),  # reserved
}

#: Roles an advisor may invite (G §5.6: "learner, instructor only").
ADVISOR_INVITABLE = frozenset({"learner", "instructor"})

#: Permissions whose decision also depends on a relationship to the resource.
RELATIONSHIP_SCOPED = frozenset(
    {"people.invite", "programme.read", "content.read", "evidence.read.run", "conversation.read.shared",
     "people.read", "evidence.judge", "submission.read.run", "evidence.submit.self", "run.summary.read"}
)

ALL_PERMISSIONS = frozenset().union(*ROLE_PERMISSIONS.values())
