# AVEN Institutional Platform Foundation — Wave 1

*   **Author:** Owner (shuva.b), drafted with Claude
*   **Status:** Draft. Overview & Goals were approved 2026-11-08. The Technical Plan is
    approved 2026-11-08 (TP-1 to TP-3 resolved as IP-D38–IP-D40). Alternatives
    Considered is approved 2026-11-08. Detailed Implementation is drafted and awaiting
    owner approval.
*   **Date:** 2026-11-08
*   **Predecessors:** [concepts brief](concepts_brief_institutional_platform.md) (binding);
    [decision review and register](decision_review_20261108/README.md) (IP-D01–IP-D37)

--------------------------------------------------------------------------------

## Overview

### What we are building

This design adds an institution layer to AVEN. An organisation such as a training provider,
school, university or company can have its own AVEN environment, and its learners and
instructors work inside it.

The organisation's structure is described as **configuration data**:
- programmes;
- cohorts;
- sessions;
- learning material;
- people and roles.

That data comes from versioned templates and is applied by audited commands. It is never
written as custom code for each customer.

The first deployment is for **Fintech School**, and its **Fintech Launchpad** programme:
- an adult, 15-weekend fintech certificate;
- 3 phases, with each weekend session pairing a concept, an Indian case and a hands-on lab.

Fintech keeps its own LMS, payments, Zoom classes, attendance and certificates. AVEN gives
its learners an AI tutor grounded in each session's material. It gives the programme team
learning evidence about the work they assigned.

### Shape of the pilot (IP-D34)

The pilot runs as a **dedicated deployment**: its own application instance, its own
PostgreSQL database, its own storage. It still uses the multi-tenant domain model:
- every institutional row carries `tenant_id`;
- every request, job and worker carries a server-assigned context and fails closed without
  one;
- the five data classes are kept apart by rules that tests enforce.

Shared hosting of many customers in one deployment is a later phase. The domain model must
not need redefining when that phase arrives.

### Where the data lives (IP-D35, IP-D36, IP-D37)

| Data class | Example | Store in the pilot | Default visibility |
|---|---|---|---|
| Personal | personal chats, memory, notebooks, personal KBs, personal mastery | existing per-user SQLite and files (unchanged) | learner only |
| Institutional conversation | tutor chats held in the Fintech context | PostgreSQL | learner only; shared by learner choice; audited break-glass |
| Institutional evidence | attempts, advisory AI judgements, mastery from assigned work | PostgreSQL, append-only | learner; instructors of that cohort; programme lead per policy |
| Institutional record | memberships, enrollments, assignments, submissions, instructor judgements | PostgreSQL | per role |
| Operational metadata | provisioning results, counts, errors, usage, audit | PostgreSQL | operators (metadata only); admins |

Identity is split the same way:
- **Institutional deployments** use a new PostgreSQL identity store.
- **Personal installs** keep today's `users.json` authentication, unchanged.
- **Shared model.** Both follow one canonical identity domain model. Convergence is
  revisited at named triggers.

## The Problem

AVEN has no concept of an organisation. Four things are missing today:

1. **No institution, membership or cohort.** The code has one deployment owner (`admin`)
   and individual users.
   - Roles `teacher` and `student` exist as values, but nothing checks them
     (`deeptutor/multi_user/models.py:9`).
   - No entity represents an institution, a programme, a cohort, an enrollment, or an
     instructor's assignment to a cohort.
2. **No way to describe an organisation without code.**
   - Courses are per-user JSON (`deeptutor/services/courses.py`).
   - Books and knowledge bases belong to a user or to the deployment admin.
   - Setting up Fintech's programme today would mean hand-building content in an admin
     account and sharing it user by user.
3. **No separation between what a learner owns and what an institution may see.**
   - Every store is keyed by the account's folder: chats, memory, mastery, notebooks, usage
     and audit (`deeptutor/multi_user/paths.py`).
   - No field anywhere says whether a chat or a mastery update happened for the learner
     personally, or for an institution's assigned work.
   - Worse, missing context fails *open*: with no request user set, the code falls back to
     the local admin user and the admin's data folder (`deeptutor/multi_user/context.py:22-23`,
     `deeptutor/multi_user/paths.py:153-189`). A background job that lost its context would
     read or write the admin's files.
4. **No institution-grade identity or evidence.**
   - Users live in a JSON file with a thread lock.
   - There is no email verification, password reset, session revocation or rate limiting.
   - Admin CSV import sets passwords and records no audit (`deeptutor/api/routers/auth.py:1707`).
   - Mastery evidence lives in a per-user SQLite file and is mutable: rows are updated and
     deleted (`deeptutor/learning/storage.py:726-801`). It cannot serve as an institution's
     authoritative record.

Fintech School cannot be served without these. Every later customer would then become a
one-off build, because there is no shared foundation.

**Proposed solution in one paragraph.**
- Add a PostgreSQL-backed institutional layer: organisations, memberships, a generic
  education core (reusable programme definitions, frozen versions, dated cohorts),
  institutional content, institutional conversations, append-only evidence, audit and
  identity.
- Configure each organisation from validated, versioned template files, applied by
  idempotent commands that show a plan first and are run by a human.
- Leave the personal stores where they are.
- Make every request, job and worker carry a server-assigned context that picks the right
  store and fails closed when absent.

## Goals

Each goal is a pass/fail criterion for the pilot.

*   **G1 — Fintech is live.**
    - Fintech Launchpad is configured entirely from template data, with no Fintech-specific
      table, branch or code path.
    - At least one live cohort uses the tutor in the Fintech context.
*   **G2 — Personal data is unreachable from the institution.** No institutional role
    (owner, admin, advisor, instructor) and no operator path can read any personal-class
    data. Automated tests at the repository and API layers prove this.
*   **G3 — Institutional conversations stay private by default.** No instructor or admin
    can read a learner's institutional conversation without either a learner share record
    or an approved, time-boxed, learner-visible break-glass record. Tests prove this.
*   **G4 — Evidence is authoritative and append-only.**
    - Every institutional evidence record is written to PostgreSQL with an immutable
      `evidence_id` and full provenance: tenant, learner, cohort, session/activity, source,
      advisory flag, time, and model/evaluation version.
    - Corrections are new superseding records.
    - No institutional evidence or conversation is ever written to personal SQLite.
*   **G5 — Fail closed.**
    - Any request, worker, background job, agent call or WebSocket turn without a resolved
      Person and context is refused.
    - A PostgreSQL outage refuses institutional turns. It never silently writes them
      elsewhere.
    - Tests cover each entry path.
*   **G6 — People arrive safely.** A cohort roster is imported with preview, commit and
    rollback, and creates no duplicate Persons. Invitations are email-bound, single-use and
    expire after 7 days. They are claimed only with proof of inbox control. An existing
    account must sign in before a membership attaches.
*   **G7 — Institution-grade authentication.** The institutional deployment provides:
    - email verification;
    - password reset;
    - session revocation;
    - rate limiting on authentication endpoints;
    - operator authentication separate from institutional users.
*   **G8 — Configuration is reviewable and repeatable.**
    - Template files validate against a versioned schema.
    - Every apply command shows a plan (a diff) before execution, runs only on explicit
      human confirmation, and writes an audit record.
    - Re-running the same apply makes no further change.
    - A failed apply leaves a recorded, resumable state.
*   **G9 — The model is universal.** A K-12 fixture (CBSE and ISC Class 11–12 with JEE
    overlap) validates and applies against the same education core, with no schema change.
    It runs in CI from the education-core slice onward.
*   **G10 — It can be operated.** The deployment, backup and restore, cost and quota model,
    monitoring, and incident runbooks are documented. Backup and restore are tested
    independently for:
    - PostgreSQL;
    - per-user SQLite;
    - the storage volume;
    - one learner's personal data;
    - one learner's institutional data.
*   **G11 — Usage is bounded and measured.**
    - Each institutional LLM call is attributed to tenant, context and capability, with an
      estimated cost.
    - Per-learner daily and per-organisation monthly caps, plus a concurrent-turn limit, are
      enforced.
    - Weekend-cohort load is validated against the single-worker ceiling.

## Non-Goals

*   Replacing Fintech's LMS, payments, Zoom delivery, attendance tracking or certificate
    issuance.
*   Admitting minors in any environment. Blocked until a parental-consent flow exists and
    counsel signs off (IP-D07).
*   Shared multi-tenant hosting, broad row-level security on every table, the full
    configuration changeset engine and reconciler, arbitrary custom entity types, and the
    operator web console. All belong to the shared-hosting phase (IP-D34).
*   The AI onboarding agent (IP-D13). It comes later, behind an evaluation gate.
*   SSO, SCIM, LTI, OneRoster sync, webhooks, a public API.
*   Program licensing across organisations. Schema allowance only (IP-D25).
*   Completion rules, certificates, Open Badges (IP-D24).
*   A guardian portal, analytics beyond the evidence views, billing.
*   Migrating personal stores or personal identity off SQLite/JSON in this phase
    (IP-D36, IP-D37).
*   Multiple app workers. A single worker is a provisional, measured pilot constraint
    (IP-D37).

## Open Questions

These stay open across drafting sessions. Each needs an owner and a date before the slice
that depends on it ships.

*   **Q-A — Fintech facts (C1–C12).** Cohort dates and sizes, whether every cohort follows
    the published plan, roster export format, age confirmation, content rights, where labs
    are submitted, what evidence they want back, roles, success criteria, partner
    constraints. Owner: unassigned. C2, C5 and C6 can change the schema or stall the pilot.
*   **Q-B — LLM route approvals.** Which provider, region and deployment routes, with zero
    data retention or modified abuse monitoring, are available for institutional and
    personal data. No researched provider guarantees in-India inference by default.
    Owner: unassigned. Start on day 1.
*   **Q-C — Counsel review, split by deadline.** Pilot gate: DPA and contract terms, learner
    notice text, LLM sub-processors. Before 14 May 2027: DPDP notice and consent machinery,
    breach process, retention. Owner: unassigned.
*   **Q-D — IP-D33 amendment.** The persistent-personal-agent design on branch `work` must
    adopt the per-profile ledger. Owner and date: unassigned.
*   **Q-E — Hosting target.** RESOLVED 2026-11-08: AWS `ap-south-1` managed services
    (IP-D39). The RPO/RTO values that set RDS retention and Multi-AZ are still open.
*   **Q-I — AWS operations owner.** Who operates IAM, networking, deployment, backup
    restores and incident response for the pilot. This is a named person or a contracted
    qualified operator. Owner: unassigned. IP-D39 holds only if this is filled.
*   **Q-F — Mail provider.** RESOLVED 2026-11-08: Amazon SES `ap-south-1` with an
    AVEN-owned sending domain (IP-D40). Still open: the choice of sending domain, SES
    production access, and Fintech's authorized reply-to address.
*   **Q-G — Quota values.** Numeric per-learner and per-organisation caps and the
    concurrent-turn limit. Set after a load estimate, not invented in advance.
*   **Q-H — K-12 fixture source.** Which syllabus extracts to use for the CBSE/ISC/JEE
    fixture (hand-built, since no machine-readable board syllabus was found).

## Critical User Journeys (CUJs)

### CUJ 1: Operator sets up Fintech School

*   **Given**:
    - The dedicated deployment is running with an empty institutional database.
    - An operator account exists with operator authentication.
*   **When**: The operator runs the organisation command with Fintech's profile, sees the
    plan, confirms, and invites the programme lead as owner.
*   **Then**:
    - One Organization row and one owner Membership in `invited` state exist.
    - An audit record names the operator.
    - An email-bound invite (7-day, single-use) is sent.
    - Re-running the command changes nothing.

### CUJ 2: Programme lead claims the account and the programme is configured

*   **Given**: CUJ 1 is complete.
*   **When**:
    - The lead opens the invite link, proves inbox control and sets a password.
    - The operator, with the lead, applies `professional-programme` template data for
      Launchpad (3 phases, 15 sessions, concept/case/lab slots, six outcomes). They review
      the plan first, and the lead confirms.
*   **Then**:
    - The Membership is `active`.
    - Definition "Fintech Launchpad" v1 exists, frozen once a cohort uses it.
    - The Institution entry appears in the lead's sidebar and shows the programme.
    - Every step is audited.

### CUJ 3: A cohort is created and its learners invited

*   **Given**: CUJ 2 is complete. Fintech supplies a roster CSV for one cohort.
*   **When**: The lead uploads the roster, reviews the preview (valid rows, duplicates,
    rejected rows with reasons), and commits.
*   **Then**:
    - A Run "Launchpad cohort N" pinned to v1 exists with its session dates.
    - Pending Persons, Memberships and Enrollments exist with no duplicates.
    - Invites are sent.
    - Rows lacking adult confirmation are rejected with an actionable reason.
    - Rolling back within the window restores the pre-import state.

### CUJ 4: A learner studies in the Fintech context

*   **Given**: A learner has claimed their invite and is enrolled in an active cohort.
*   **When**: The learner selects "Fintech School · Launchpad cohort N" in the context
    switcher, opens this week's session, and asks the tutor about the lab.
*   **Then**:
    - The tutor is grounded in that session's bound material.
    - The conversation is stored in PostgreSQL as an institutional conversation.
    - Practice results are written as append-only evidence with provenance, and AI
      judgements are marked advisory.
    - Nothing from this session is written to the learner's personal SQLite.
    - The learner sees a plain statement of what Fintech can and cannot see.

### CUJ 5: The same learner studies personally

*   **Given**: CUJ 4.
*   **When**: The learner switches to their personal context and chats.
*   **Then**:
    - The chat and any memory go to the learner's personal stores.
    - No institutional role, operator path or institutional query can reach them.
    - The institutional session can use personal memory only if the learner turns on
      "use my personal memory here", and then it reads without copying.

### CUJ 6: An instructor reviews the cohort

*   **Given**: An instructor holds an active assignment to cohort N.
*   **When**: The instructor opens the cohort's evidence view.
*   **Then**:
    - They see per-learner and per-session evidence for cohort N only, and any
      conversations a learner chose to share.
    - A request for another cohort's evidence, or for an unshared conversation, is
      refused and audited.

### CUJ 7: PostgreSQL is unavailable

*   **Given**: A learner is in an institutional session and PostgreSQL stops responding.
*   **When**: The learner sends a message.
*   **Then**:
    - The turn is refused with a clear error, or held in a durable retry state that does
      not claim success.
    - No institutional conversation or evidence is written to SQLite.
    - Personal-context use continues.
    - An alert fires.

### CUJ 8: A background job loses its context

*   **Given**: A job (e.g. content ingestion or an export) is enqueued for Fintech.
*   **When**: The worker runs it without a restorable context.
*   **Then**:
    - The job fails closed with a logged error.
    - It reads and writes no admin or other-user data.
    - The fallback metric stays at zero.

### CUJ 9: A learner leaves

*   **Given**: A learner's membership is ended by the lead.
*   **When**: Departure processing runs.
*   **Then**:
    - Access ends on the next request.
    - A frozen, signed export of the learner's institutional evidence is written into
      their personal store, labelled with its source.
    - Fintech keeps its records under its retention policy.
    - The learner's personal data is untouched.

### CUJ 10: The model proves universal

*   **Given**: The K-12 fixture template data (CBSE and ISC Class 11–12, JEE overlap).
*   **When**: CI validates and applies it to a fresh test tenant.
*   **Then**: It validates, plans and applies with no schema or code change, and its
    cross-framework links resolve.

--------------------------------------------------------------------------------

## Technical Plan (Architecture)

Status: drafted 2026-11-08. Owner decisions TP-1 (IP-D38), TP-2 (IP-D39) and TP-3 (IP-D40)
are resolved. This section is the index and the binding invariants. Detail is in
three Wave 1 sub-drafts:

| Sub-draft | Covers |
|---|---|
| [A — Tenancy, identity, operator](design/A_tenancy_identity_operator.md) | deployment profile, tenant model, request/job/WebSocket context, fail-closed rules, institutional identity and sessions, memberships and authorization, invites (primitive), operator access, audit |
| [B — Configuration and release](design/B_configuration_release.md) | template and organisation-config files, validation, plan, approval, apply, resume, release records |
| [C — Education core and content](design/C_education_core_content.md) | Definition, Version, Node, Slot, Run, Period, Enrollment, Group, Framework; resources, storage, KB integration, content access for institutional turns |

Wave 2 sub-drafts follow the same shape:
- D: people provisioning and roster import.
- E: data classes, institutional conversations, evidence, LLM routing, quotas.
- F: institution dashboard.

E holds the full contracts for the institutional session store and the evidence repository.
This index fixes their invariants now, so A–C cannot contradict them.

### Architecture at a glance

```mermaid
flowchart LR
    subgraph Browser
      UI[Next.js app<br/>Institution entry, context switcher,<br/>learner chat]
    end
    subgraph API["FastAPI (single worker in pilot)"]
      MW[Auth + context middleware<br/>Principal + ContextRef, fail closed]
      INST[institution routers<br/>org, people, config approval, evidence views]
      TURN[TurnApplicationService<br/>-> ChatOrchestrator]
      ROUTE{Store router<br/>by session context}
    end
    subgraph Personal["Personal stores (unchanged)"]
      PS[(chat_history.db,<br/>memory, notebooks,<br/>personal KBs, mastery.sqlite3)]
    end
    subgraph Institutional["Institutional PostgreSQL"]
      ID[(identity, memberships,<br/>sessions, invites)]
      ED[(education core,<br/>resources, releases)]
      CV[(institutional<br/>conversations)]
      EV[(evidence<br/>append-only)]
      AU[(audit<br/>append-only)]
      JB[(jobs)]
    end
    OBJ[(Institutional object storage<br/>+ tenant KB roots)]
    CLI[Operator CLI<br/>deeptutor inst ...]
    WK[Job worker<br/>context-restoring]
    UI --> MW --> INST & TURN
    TURN --> ROUTE
    ROUTE -- personal context --> PS
    ROUTE -- institutional context --> CV & EV
    INST --> ID & ED & AU
    CLI --> ID & ED & AU & JB
    JB --> WK --> OBJ & ED
    TURN --> OBJ
```

### Binding invariants

Every sub-draft and every later implementation plan must satisfy these. A conflict is a
design bug, not a trade-off.

| ID | Invariant | Source |
|---|---|---|
| I1 | Every institutional table has `tenant_id NOT NULL`, except the listed global tables (`person`, `auth_identity`, `operator_principal`, template catalog). Every repository method takes an explicit tenant context. No repository exposes an unscoped query. A catalog test fails CI if a new table lacks `tenant_id`, or lacks an index that begins with it. | IP-D19, IP-D34 |
| I2 | In the `institutional` deployment profile, missing context fails closed. Requests, workers, jobs, agent tool calls and WebSocket turns without a resolved Principal and context are refused. `get_current_user()` raises instead of returning the local admin user, and no code path resolves the admin data root. | IP-D34, brief |
| I3 | Context is server-assigned and immutable per session. The session's context is fixed when the session is created. Model-supplied or client-supplied ids are selectors that the server validates, never authority. | IP-D09 |
| I4 | Store selection follows the data class of the session's context: personal context goes to the existing personal stores; institutional context goes to PostgreSQL. There is no fallback in either direction. | IP-D35, IP-D37 |
| I5 | Institutional conversations, evidence and records are never written to personal SQLite. Personal data is never readable through any institutional role or operator path. | IP-D10, IP-D37 |
| I6 | Evidence is append-only. `evidence_id` is a server-generated ULID, assigned before the write. A correction is a new row with `supersedes`. The application role has no `UPDATE` or `DELETE` privilege on evidence or audit tables. | IP-D35, IP-D31 |
| I7 | An audit record commits in the same PostgreSQL transaction as the action it describes. If the audit write fails, the action fails. | IP-D31 |
| I8 | Any AI component (tutor, later the onboarding agent) acts with the requesting human's authority, never more. No AI tool can approve, apply, change roles, or read another learner's data. | IP-D13, IP-D18 |
| I9 | No Fintech-specific table, branch, flag or code path. Fintech exists only as rows in its tenant and as an organisation-config file outside the code repository. | IP-D34 |
| I10 | The template and organisation-config format is a list of typed operations. That is the same vocabulary the future changeset engine will accept, so a release payload can later be replayed as a changeset. | IP-D14, IP-D34 |
| I11 | Operators are a separate principal type. Operators can run lifecycle and configuration commands. They cannot read personal data or institutional conversations. | IP-D16, IP-D34 |
| I12 | Quotas are checked before any LLM call in institutional context. An exceeded quota refuses the call with a clear message. It never silently degrades. | brief |
| I13 | A dedicated database never replaces authorization. Every institutional read checks membership, role and relationship (e.g. instructor assignment to the Run) even with one tenant. Cross-tenant tests run with two tenants in the test database. | IP-D34 |
| I15 | The context selects the authorization policy: grants for personal context, PostgreSQL relationships for institutional context. Every protected path calls the one `AccessPolicy` interface. Neither policy can authorize the other context's data, and neither falls back to the other. | IP-D38 |
| I14 | Personal installs are unchanged. With the `personal` profile, no institutional module is imported at startup and no PostgreSQL is required. | IP-D36, IP-D37 |

### Deployment profiles

The existing default is renamed in documentation only. The two profiles:

| Setting | `personal` (existing behaviour) | `institutional` (new) |
|---|---|---|
| Selected by | absence of `data/user/settings/deployment.json` or `{"profile": "personal"}` | `{"profile": "institutional", "tenant_key": "<key>", ...}` in `data/user/settings/deployment.json` |
| Identity | `users.json`, existing auth | PostgreSQL identity (sub-draft A) |
| Missing context | falls back to local admin (unchanged) | raises (I2) |
| PostgreSQL | not used | required; startup refuses if unreachable or not at the current Alembic head |
| `/admin/users`, grants editor, CSV import | available | hidden and refused server-side |
| Personal stores | as today | as today, for each Person's personal context |
| Institutional stores | absent | PostgreSQL plus institutional object storage |

Runtime settings live in `data/user/settings/*.json`, following the repo rule that `.env`
is ignored. Database credentials are read from a settings file referenced by
`deployment.json`, or from the process environment injected by the hosting platform. They
are never committed.

### What is new and what is reused

| Component | Status | Where |
|---|---|---|
| Institutional domain, repositories, services | new | `deeptutor/institution/` (packages: `db`, `identity`, `org`, `config`, `education`, `content`, `audit`, `context`; Wave 2: `conversations`, `evidence`, `quota`) |
| Schema migrations | new | `deeptutor/institution/db/migrations/` (Alembic) |
| Institutional API | new | `deeptutor/api/routers/institution_*.py` |
| Operator CLI | new | `deeptutor_cli/institution.py` (`deeptutor inst ...`) |
| Institution UI | new | `web/app/(institution)/institution/...`, sidebar entry in `web/components/sidebar/nav-entries.ts` |
| Turn pipeline | reused; context-aware | `deeptutor/services/session/turns/request_preparer.py`, `executor.py` |
| Session store selection | reused seam | `deeptutor/services/session/__init__.py:get_session_store()` already chooses between SQLite and PocketBase behind `SessionStoreProtocol` (`services/session/protocol.py:202`). The institutional PostgreSQL store is a third implementation, chosen by context (E). |
| Mastery engine | refactored behind a storage interface | `deeptutor/learning/storage.py` (`LearningStore.__init__` resolves paths itself at `:400-407`; schema lock at `:50`) (E) |
| KB engine | reused under tenant-scoped roots | `deeptutor/knowledge/`, resolver in `deeptutor/multi_user/knowledge_access.py` (C) |
| Context propagation pattern | reused pattern | `deeptutor/services/workspace/context.py` (`WorkspaceScope`: immutable dataclass in a ContextVar, propagates into async tasks and `asyncio.to_thread`) (A) |
| Cookie session transport | reused | httponly cookie attributes in `deeptutor/api/routers/auth.py:136-143` (A) |
| WebSocket pre-accept auth | reused seam | `ws_require_auth` (`api/routers/auth.py:541`) (A) |
| Grants / learning policy | reused for **personal context only**; behind the common `AccessPolicy` interface (IP-D38) | `deeptutor/multi_user/grants.py`, `learning_access.py`; sub-draft C §6 |
| Personal stores, `users.json` auth, `/admin/users` | unchanged in `personal`; unused in `institutional` | — |

### Technology choices (one defensible answer each)

| Need | Choice | Reason |
|---|---|---|
| Database | PostgreSQL 16 or later | owner answer to Q23; IP-D34 |
| Data access | SQLAlchemy 2.0 (Core + ORM) with psycopg 3 | the codebase mixes sync and async code; psycopg 3 serves both. SQLAlchemy is named in IP-D17/IP-D36. |
| Migrations | Alembic, separate migration role | the repo has no migration tool; `CREATE TABLE IF NOT EXISTS` plus ad hoc `ALTER` is not acceptable for institutional data |
| IDs | ULID strings for externally visible ids; natural `key` slugs per tenant for configured entities | ULIDs are sortable and safe to expose; keys make template apply idempotent |
| Password hashing (institutional) | argon2id (`argon2-cffi`) | current OWASP first choice. Personal installs keep bcrypt (IP-D36). |
| Session tokens | existing JWT library and httponly cookie for a short-lived access token, plus an opaque rotating refresh token stored hashed | IP-D27; reuses the existing cookie transport |
| Background jobs | Procrastinate on the same PostgreSQL | IP-D22 (accepted). The reviewer alternative is recorded under Alternatives. |
| Validation | Pydantic v2 models for config operations and API payloads | already used across the codebase |
| Hosting target | AWS `ap-south-1` (Mumbai), managed services (IP-D39); see "Pilot hosting" below | owner decision TP-2 |
| Mail provider | Amazon SES in `ap-south-1`, AVEN-owned sending domain (IP-D40); see sub-draft A §A12 | owner decision TP-3 |

### Pilot hosting (IP-D39, owner decision TP-2, 2026-11-08)

| Component | Target |
|---|---|
| Application | one EC2 instance in `ap-south-1`, single backend worker |
| Personal SQLite stores | encrypted persistent EBS volume, attached only to the app instance |
| PostgreSQL | Amazon RDS for PostgreSQL, private subnets, automated backups and point-in-time recovery |
| Institutional objects | S3 bucket in `ap-south-1`, SSE-KMS, versioning on |
| Logs | CloudWatch Logs in `ap-south-1`, 180-day retention |
| Secrets | AWS Secrets Manager in `ap-south-1` |
| Encryption keys | regional KMS keys |
| Mail | Amazon SES in `ap-south-1`, with SNS in `ap-south-1` for bounce and complaint events (IP-D40) |

Conditions:

1. **SQLite backup consistency.** Per-user SQLite databases are backed up with SQLite's
   online backup API, or after a WAL checkpoint. EBS snapshots alone are not relied on.
   Restoring a single user's stores is tested.
2. **PostgreSQL recovery.** The recovery point and recovery time objectives are set before
   choosing RDS backup retention and the Multi-AZ setting. An actual point-in-time restore
   is tested.
3. **Logs.** Raw conversation transcripts, prompts, personal memory and unnecessary personal
   data never enter operational logs. Structured log fields are limited to ids (tenant,
   context, turn, evidence, request) and error codes.
4. **Network isolation.** RDS is private, with no public endpoint. Access is limited to the
   app instance's security group and IAM roles. Operator host access goes through IAM-gated
   sessions (e.g. SSM Session Manager), not open SSH.
5. **Single worker is a pilot limitation.** CPU, memory, request latency, database
   connections, disk usage and job queue depth are monitored, with alert thresholds.
6. **Residency verification.** A Mumbai deployment does not prove that support processes,
   sub-processors, control-plane operations or AI inference stay in India. Contractual
   terms, sub-processors, access arrangements and inference-provider residency are verified
   separately before production approval (Q-B, Q-C).

Qualification: Option 1 holds only if someone competent operates AWS (IAM, networking,
deployment, backup restores, incident response). This is tracked as Open Question Q-I. The
skills gap must not be solved by switching to an unverified database vendor or to
self-managed PostgreSQL.

### Institutional turn, end to end

```mermaid
sequenceDiagram
    participant B as Browser (learner)
    participant M as Auth + context middleware
    participant P as Request preparer
    participant S as Store router
    participant O as Orchestrator + capability
    participant Q as Quota check
    participant PG as PostgreSQL
    B->>M: message, session id (cookie auth)
    M->>PG: resolve Session -> Person -> session's ContextRef -> Membership active?
    alt missing or inactive
        M-->>B: 401/403 (fail closed, audited)
    end
    M->>P: Principal + ContextRef installed in ContextVars
    P->>PG: Run, current node, ResourceBindings (content access, C §6)
    P->>Q: per-learner / per-org / concurrent-turn check
    Q-->>P: allowed
    P->>O: payload with institutional KB ids and node material
    O->>S: append messages / turn events
    S->>PG: institutional conversation rows (never chat_history.db)
    O->>PG: evidence rows (append-only, evidence_id assigned first)
    O-->>B: streamed reply
    Note over PG: on PostgreSQL failure the turn errors or enters a durable retry state; nothing falls back to SQLite (I4, I5)
```

### Data model summary

The full entity set and lifecycles are in
[decision review 03](decision_review_20261108/03_domain_model.md). Sub-drafts A and C fix the
pilot tables and columns. The education core keeps the accepted shape: Definition →
DefinitionVersion → DefinitionNode → ActivitySlot; Run → RunSchedule → Enrollment; Period;
Group; Framework → FrameworkNode → NodeEdge.

Deferred to the shared-hosting phase (IP-D34):
- broad RLS;
- the changeset engine and reconciler;
- custom entity types;
- the operator web console;
- the onboarding agent.

The tables are named so that these slot in without renames.

## Alternatives Considered

Status: approved by the owner 2026-11-08. Sources:
- the concepts brief's "Alternatives Weighed";
- the options presented at each owner decision (IP-D34–IP-D40);
- the earlier decision review.

Each entry says why the option lost **for this pilot**. Several are recorded as the
path for a later phase.

### Scope and deployment

#### Alternative A: Full multi-tenant substrate in the pilot (IP-D34 option A)

*   **Pros**:
    - Builds every accepted decision once, with no later rework.
    - Proves shared hosting from day one.
*   **Cons**:
    - The repo has no PostgreSQL, ORM or migration tool.
    - Reviewers estimated about 20–26 engineer-weeks for the full plan, excluding the
      agent.
    - It builds RLS on every table, a changeset engine and reconciler, custom entity
      types, and an operator web console, all for one customer.
*   **Reason for Rejection**: Fintech is the only tenant. Owner chose a dedicated deployment
    with a multi-tenant-ready domain (IP-D34). The deferred items are the shared-hosting
    phase's plan, not discarded.

#### Alternative B: Thin slice on shared hosting (IP-D34 option B)

*   **Pros**:
    - Fits roughly three months.
    - Shares infrastructure from the start.
*   **Cons**:
    - Still needs tenant-isolation controls on shared infrastructure before isolation is
      exercised by a second tenant.
    - Moving from the seed command to the changeset engine is planned rework.
*   **Reason for Rejection**: Owner preferred the dedicated deployment as the isolation
    boundary for the pilot. The template-file and seed-command part of this option was
    kept inside IP-D34.

#### Alternative C: Schema-per-tenant or database-per-tenant as the long-term model

*   **Pros**:
    - Strong physical isolation.
    - Simple per-tenant backup and deletion.
*   **Cons**:
    - Migrations fan out across tenants.
    - Cross-tenant operations get harder.
    - Citus reports DDL across thousands of schemas going from seconds to hours [S05].
*   **Reason for Rejection**: As a *default* it costs too much to operate. A dedicated
    database stays available as a premium profile (IP-D33/IP-D34). The shared-hosting
    phase uses one schema with `tenant_id` and RLS.

### Configuration

#### Alternative D: A new database table or schema per custom section

*   **Pros**:
    - Native SQL types and constraints per section.
    - Fast queries.
*   **Cons**:
    - Every admin action becomes a migration.
    - RLS, backups and query plans fragment.
    - Twenty CRM and Directus run real DDL per custom object and inherit these costs
      [S07][S08].
*   **Reason for Rejection**: Rejected since Q9. Custom sections, when built, use one
    validated JSONB table (IP-D20). Arbitrary custom entities are deferred (IP-D34).

#### Alternative E: Full changeset engine and reconciler now (IP-D14 as originally scoped)

*   **Pros**:
    - Self-serve configuration with a web builder.
    - Per-resource provisioning status.
    - It is the substrate the AI agent needs.
*   **Cons**:
    - Large build with nothing to reuse in the repo.
    - Fintech maps entirely to core entities with zero custom sections.
    - The pilot is operator-assisted anyway.
*   **Reason for Rejection**: Deferred by IP-D34. Template files, plan, owner approval,
    operator apply and resume give the same contract (sub-draft B). The file format is the
    future changeset payload (I10).

#### Alternative F: Multi-agent onboarding

*   **Pros**:
    - Parallel discovery, drafting and validation.
*   **Cons**:
    - Agents share one evolving draft.
    - Anthropic reports multi-agent setups use about 15× chat tokens, and they fit poorly
      where context is shared [S70]. Cognition argues for single-threaded agents for the
      same reason [S71].
*   **Reason for Rejection**: The onboarding agent is deferred (IP-D34). When built, it is a
    single capability with typed tools (IP-D13).

### Data, evidence and storage

#### Alternative G: Learner-authoritative evidence with an institutional projection (original Q35 hypothesis)

*   **Pros**:
    - "The learner keeps a copy" is automatic.
    - Reuses the existing mastery store.
*   **Cons**:
    - Instructor corrections would have to write into the learner's personal store.
    - Two authoritative copies need reconciling.
    - The local evidence table is mutable (`learning/storage.py:726-801`).
*   **Reason for Rejection**: IP-D11 made PostgreSQL the authority for institutional
    evidence. The learner gets a frozen export on departure.

#### Alternative H: Outbox from the local SQLite store to PostgreSQL (IP-D35 option A)

*   **Pros**:
    - Smallest change to the mastery engine.
*   **Cons**:
    - A transaction cannot span SQLite and PostgreSQL.
    - The authoritative record lags.
    - The relay must reach every learner's file.
    - A lost file before sync loses evidence.
*   **Reason for Rejection**: Owner chose direct PostgreSQL writes in institutional turns
    (IP-D35). No institutional data passes through personal SQLite.

#### Alternative I: Tail the existing `mastery_events` (IP-D35 option C)

*   **Pros**:
    - No engine change at all.
*   **Cons**:
    - The events record path state, not evidence. Source, advisory flag and node-version
      references may be missing.
    - Scans per-user files.
*   **Reason for Rejection**: It risks a lossy authoritative record. Rejected in favour of
    IP-D35.

#### Alternative J: Kafka, Debezium CDC or event sourcing

*   **Pros**:
    - Durable streams.
    - Replay.
    - Decoupled consumers.
*   **Cons**:
    - New infrastructure that a 1–3 person team would have to run.
    - Not needed once evidence is written directly (IP-D35).
*   **Reason for Rejection**: Rejected since IP-D21. A PostgreSQL outbox remains available
    for later cross-service events.

#### Alternative K: Personal-store layout for the pilot deployment (IP-D37 options A, B, C)

*   **A — everything in per-user files on one volume.**
    - Pros: no code change.
    - Cons: institutional conversations would sit in `chat_history.db`, contradicting I5.
*   **B — all stores in PostgreSQL now.**
    - Pros: multiple workers and point-in-time recovery.
    - Cons: refactor of five or more path-bound stores before the pilot.
*   **C — personal space off.**
    - Pros: smallest data surface.
    - Cons: the learner-owned space is not demonstrated.
*   **Reason for Rejection**: Owner chose hybrid D (IP-D37). Personal stores stay as they
    are. Institutional conversations, evidence, records and audit go to PostgreSQL.

#### Alternative L: Migrate KBs to pgvector in the pilot

*   **Pros**:
    - One store for vectors.
    - Simpler backup and tenant deletion [S18].
*   **Cons**:
    - Recall tuning under filters.
    - Rewrites a working KB pipeline.
*   **Reason for Rejection**: The pilot keeps the existing KB engine under tenant-scoped
    roots (sub-draft C §4), with sources recoverable from S3. A spike decides pgvector for
    the shared-hosting phase.

#### Alternative M: Copy institutional content into each learner's personal tree

*   **Pros**:
    - Reuses `_stage_assigned_materials` (`api/routers/multi_user.py:247`).
*   **Cons**:
    - Copies leak past revocation.
    - Versioning and deletion multiply.
    - Institutional data ends up in personal stores.
*   **Reason for Rejection**: Contradicts I5. Institutional content is read in place through
    `InstitutionalAccessPolicy`.

### Identity, access and people

#### Alternative N: One identity schema on two databases now (IP-D36 option A, original IP-D17)

*   **Pros**:
    - A single identity model from day one.
*   **Cons**:
    - Personal installs change during the pilot.
    - Every identity feature is tested on two databases.
    - Regression risk to existing users.
*   **Reason for Rejection**: Owner chose PostgreSQL-only institutional identity, with
    documented migration and convergence triggers (IP-D36).

#### Alternative O: Managed identity provider (Keycloak, Cognito, Supabase, Clerk)

*   **Pros**:
    - Offloads password storage, MFA, reset and verification email.
*   **Cons**:
    - Another service or vendor.
    - Residency and cost checks.
    - The provider's organisation model may conflict with AVEN's memberships and invite
      rules.
*   **Reason for Rejection**: Rejected in the owner's answer to Q24, and again at IP-D36.
    Revisit if SSO or SCIM demand grows (IP-D26).

#### Alternative P: Compile institutional access into grants files (TP-1 option 1, original IP-D26)

*   **Pros**:
    - One enforcement mechanism for personal and institutional use.
*   **Cons**:
    - The grants format has no adult band and no organisation dimension (`grants.py:23`).
    - File copies can lag the database, leaving stale access after revocation.
*   **Reason for Rejection**: Owner chose the hybrid. The context selects the policy, behind
    one `AccessPolicy` interface (IP-D38).

#### Alternative Q: PostgreSQL-only access with grants ignored (TP-1 option 2)

*   **Pros**:
    - No grant changes at all.
*   **Cons**:
    - Personal-context use inside the Fintech deployment would have no policy source.
*   **Reason for Rejection**: IP-D38 keeps grants for personal context, extended with an
    adult band and `scope: personal`.

#### Alternative R: External policy engine (OpenFGA, SpiceDB, Cerbos, Oso, Topaz)

*   **Pros**:
    - Relationship graphs.
    - Policy as data.
    - Fast "list everything visible" queries.
*   **Cons**:
    - A second datastore to keep in sync with memberships.
    - Oso's open-source library is deprecated [S22].
    - Topaz's vendor has ceased operations [S23].
*   **Reason for Rejection**: The pilot's rules are a handful of SQL joins behind
    `authorize()` (IP-D18). Revisit if permissions become deeply nested.

#### Alternative S: Shared per-cohort join link, or admin-set passwords in a CSV

*   **Pros**:
    - Fastest onboarding.
*   **Cons**:
    - A shared link is open enrolment.
    - Admin-set passwords are poor practice.
    - Today's CSV import records no audit (`api/routers/auth.py:1707`).
*   **Reason for Rejection**: IP-D26 requires email-bound, single-use invites with inbox
    proof.

#### Alternative T: Operator web console in the pilot (IP-D16 as originally scoped)

*   **Pros**:
    - Easier for non-technical staff.
*   **Cons**:
    - A second privileged web surface, with its own MFA, session and authorization hardening.
*   **Reason for Rejection**: Deferred by IP-D34. Operators use the CLI over IAM-gated SSM
    sessions with password plus TOTP and full audit (sub-draft A §A8).

### Infrastructure

#### Alternative U: Managed database vendor plus a separate app VM (TP-2 option 2)

*   **Pros**:
    - Less database operations work.
*   **Cons**:
    - Two or three vendors, each needing a residency check, DPA and incident contact.
    - Region availability unconfirmed [U].
*   **Reason for Rejection**: Owner chose AWS `ap-south-1` managed services (IP-D39).

#### Alternative V: One self-managed VM with Docker Compose and PostgreSQL in a container (TP-2 option 3)

*   **Pros**:
    - Lowest cost.
    - Close to how the app runs today.
*   **Cons**:
    - The team owns PostgreSQL patching, backups and point-in-time recovery.
    - A single point of failure.
*   **Reason for Rejection**: IP-D39 explicitly avoids self-managing the most important
    stateful component.

#### Alternative W: Transactional email SaaS, or the institution's own mail domain (TP-3 options 2 and 3)

*   **Pros**:
    - SaaS: better deliverability tooling.
    - Institution domain: recipients trust the school's sender.
*   **Cons**:
    - SaaS: cross-border processing of learner emails [U] and a new DPA.
    - Institution domain: depends on the customer's DNS and IT, and needs per-tenant
      sender setup.
*   **Reason for Rejection**: Owner chose SES in Mumbai from an AVEN-owned domain, with the
    institution as display name and authorized Reply-To (IP-D40).

#### Alternative X: A plain PostgreSQL `jobs` table, or the existing cron, instead of Procrastinate

*   **Pros**:
    - No new dependency.
    - Reviewers noted it is enough for one tenant and one worker.
*   **Cons**:
    - Rebuilds retries, locking and scheduling that Procrastinate already provides on the
      same PostgreSQL [S13].
    - The existing cron is a single leader running jobs one at a time, with no context
      field (`services/cron/service.py`).
*   **Reason for Rejection**: IP-D22 (accepted) keeps Procrastinate. If it proves heavy in
    implementation, a `SKIP LOCKED` jobs table is the documented fallback.

#### Alternative Y: Multiple app workers in the pilot

*   **Pros**:
    - Headroom for a full cohort at once.
*   **Cons**:
    - Per-user SQLite stores and the in-memory rate limiter are not safe across workers.
*   **Reason for Rejection**: A single worker is a measured, provisional constraint
    (IP-D37, IP-D39). Moving the rate limiter to PostgreSQL and moving personal stores are
    recorded blockers before adding workers.

## Detailed Implementation Plan

Status: drafted 2026-11-08, awaiting owner approval. The full plan is in
[sub-draft G — Detailed Implementation](design/G_detailed_implementation.md). It is a
design: it describes what to build and in what order, and contains no code.

### What G contains

| Section | Content |
|---|---|
| §1 Repository grounding | 21 verified code facts with `path:line`; the disposition of each existing module (reuse, extend, isolate, replace by profile); the contradictions found |
| §2 Traceability | each component mapped to IP decisions, invariants, goals, CUJs and its slice |
| §3 Files | every file to create or modify, with rationale |
| §4 Sequence | slices S0–S9 with prerequisites, exit criteria and estimates; migration order; spikes; the parallelization rules |
| §5 Contracts | entity conventions, repository contract, service boundaries, Wave 1 API, context propagation, authorization table, storage selection, error behaviour |
| §6 Testing | unit, integration, contract, migration, isolation and security, recovery, end-to-end by CUJ |
| §7 Operations | deployment, secrets, observability, backup and restore, rollback, quotas and load, incidents, go-live gate |
| §8 NFRs | security, privacy, isolation, integrity, performance, availability, capacity, maintainability, compatibility, compliance |
| §9 ADRs | ADR-001 to ADR-014, each recording a decision already made |
| §10 Exclusions | what no slice may build |

### Sequence at a glance

| Slice | Delivers | Hard prerequisite | Estimate [U] |
|---|---|---|---|
| S0 | named AWS operator, RPO/RTO, dependency approval, spikes SP-1 (Procrastinate), SP-2 (store router), SP-3 (KB under tenant roots) | — | 0.5–1 eng-week + owner time |
| S1 | profile, registry seams, database package, Alembic, roles, fail-closed policy, catalog test, two-tenant fixture | S0 | 1–2 |
| S2 | identity, invites, operator CLI, audit, mail | S1 | 2–3 |
| S3 | `authorize()`, `AccessPolicy`, ContextRef, HTTP and WS context | S2 | 1–1.5 |
| S4 | education core, config and release, approval page | S3 | 2–3 |
| S5 | content, object store, tenant KBs, context assembly (turns still disabled) | S4 | 1–2 |
| S6 | roster import (Wave 2 D) | S4, D approved, Fintech C2/C5 | 1 |
| S7 | institutional conversations, evidence, usage, quotas; turns enabled (Wave 2 E) | S3, S5, E approved, Q-B, Q-G | 2.5–4 |
| S8 | Institution UI and dashboard (Wave 2 F) | S6, S7, F approved | 1.5–2.5 |
| S9 | operations, restore drills, load test, go-live gate | S0; S8 for final drills | 1.5–2 |

Total about 14–22 engineer-weeks [U]. Calendar time depends on Q-A, Q-B and Q-I. IP-D34
sets no fixed date.

### Findings that amend sub-draft A (no IP decision reopened)

1. **Cookie attributes.** `auth.py:36-37` sets `SameSite=None` whenever cookies are secure,
   and the API has no CSRF defence. Institutional cookies therefore use
   `HttpOnly; Secure; SameSite=Lax` plus an `Origin` check on every non-GET request,
   instead of reusing the personal attributes (G §1.3 item 1).
2. **Five fail-open points.** The local-admin fallback exists at five places, not two:
   `context.py:22-23`, `context.py:30-32`, `paths.py:153-158`, `paths.py:186-189`,
   `paths.py:102-104`. One missing-user policy seam covers all five (G §1.3 item 2).
3. **Usage ledger.** LLM usage is written to per-user `usage.sqlite3`
   (`usage_ledger.py:37-40`). Institutional turns stay disabled until E routes usage to
   PostgreSQL (G §1.3 item 3).

## Non-Functional Requirements

See [G §8](design/G_detailed_implementation.md#8-non-functional-requirements).

## Reconciliation against the concepts brief (EGM step 6, 2026-11-08)

Owner approved Detailed Implementation on 2026-11-08. The draft was then checked against the
brief. There are no unresolved contradictions. Three differences exist, and each one is
settled by a later owner decision:

| Brief says | Draft says | Settled by |
|---|---|---|
| Grant format gains an adult band, a wider capability list, **and an organisation dimension** | Grants gain an adult band and `scope: personal`. They carry no organisation dimension, because institutional access is decided by PostgreSQL. | IP-D38 |
| Spikes SP1 (tenant context + RLS), SP2 (context propagation) and SP6 (hosted personal storage) are go/no-go gates | SP1: RLS is deferred, and its cross-tenant harness is part of S1. SP2: covered by S1/S3 fail-closed work plus G's SP-2 store-router inventory. SP6: decided as IP-D37, with backup drills in S9. G renumbers the remaining spikes SP-1 to SP-3. | IP-D34, IP-D37 |
| The permission matrix lives in exactly one file | The canonical home is G §5.6 (in code: `deeptutor/institution/authz/permissions.py`). A6 lists example permission strings only. | this reconciliation |

Additions in the draft that are not in the brief: the cookie and CSRF amendment, the five
fail-open points, and the usage-ledger gate (G §1.3).

Target directory: `spec/egm/institutional_platform/` (unchanged). **Status: final for Wave 1.**

## Wave 2 sub-drafts (approved 2026-11-12)

| Sub-draft | Slice | Review | Status |
|---|---|---|---|
| [D — People provisioning and roster import](design/D_people_roster.md) | S6 | [goldfish_review_D.md](goldfish_review_D.md): 38 findings, all resolved in D §D15 | **approved 2026-11-12; S6 implemented** |
| [E — Conversations, evidence, usage, quotas](design/E_conversations_evidence.md) | S7 | [goldfish_review_E.md](goldfish_review_E.md): 26 findings, all resolved in E §E18 | **approved 2026-11-12; implemented** |
| [F — Institution dashboard and UI](design/F_dashboard_ui.md) | S8 | [goldfish_review_F.md](goldfish_review_F.md): 28 findings, all resolved in F §F17 | **approved 2026-11-12; implemented** |

**Amendments to approved text.** Approved by the owner on 2026-11-12, together with D, E
and F, with the recommended default for each owner question.

| Text | Proposed amendment | Source |
|---|---|---|
| CUJ 3 "Then" | rollback restores the pre-import state for every row nobody has acted on; claimed, used and dependent rows are kept and listed | D §D6 |
| CUJ 4 "Then" | "Feedback on submitted lab and case work is written as append-only evidence" replaces "Practice results…" | E §E2 |
| CUJ 7 "Then" (institutional profile only) | personal requests are also refused while PostgreSQL is down (identity is in PostgreSQL); nothing is written to SQLite | E §E13 |
| IP-D35 conditions | the mastery storage interface is delivered in S7b; until then, mastery is unavailable in institutional context | E §E2 |
| IP-D10 | safety-flag excerpts deferred until a safety classifier exists | E §E8 |
| B2 vocabulary | `create_assignment` withdrawn (people stay out of config); `create_group` added | D §D3, §D9 |
| G §4.1 and the index S6 row | Fintech inputs read as C3 (roster) and C4 (age), not C2 and C5; S7 moves the mastery interface to S7b | D §D2, E §E2 |
| G §5.4 | `POST /contexts` accepts `run_key`; `/me` returns run contexts and permissions | F §F10 |
| G §5.6 | adds `people.import`, `people.read`, `people.enroll`, `people.assign`, `people.end_learner`, `evidence.submit.self`, `evidence.judge`, `submission.read.run`, `usage.read`, `conversation.break_glass.request`, `conversation.break_glass.approve`, `dashboard.read`, `run.summary.read`, `programme.detail.read` | D §D8, E, F §F10 |
| G §3, §6.7, §7.2 | the nav entry is shown to any member; CUJ 3 is API-level in S6 and Playwright in S8; the export signing key is a new secret | F §F13, D §D12, E §E14 |
| S5 behaviour | `kb.ingest` must use an approved embedding route | E §E9 |

Owner questions are listed in D §D14, E §E17 and F's header notes. Each has a recommended
default.

*Drafted with EGM*
