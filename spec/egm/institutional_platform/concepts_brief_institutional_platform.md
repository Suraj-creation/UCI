# AVEN Institutional Platform Foundation (Onboarding Studio + Institution Dashboard)

* **Author:** Owner (shuva.b), drafted with Claude
* **Date:** 2026-11-08
* **Status:** Brainstorm brief, Goldfish-reviewed (6 lenses, Mode BRAINSTORM). All four owner decisions are resolved (IP-D34–IP-D37). Ready for the design draft.
* **Inputs:** [decision review](decision_review_20261108/README.md), owner ruling of 2026-11-08 (IP-D01–D32 accepted, IP-D33 accepted with amendments)

## Overview

AVEN today is a learning app for individuals. It can also be one deployment that a single
admin shares with learners. It has no idea of an institution.

This feature adds an institution layer:
- A training provider, school, university or company signs up through The Inevitable's
  staff.
- An admin describes how the organisation teaches, in an onboarding studio, and publishes
  that description.
- AVEN then gives the organisation's learners and instructors a matching experience. That
  experience is set up as configuration, not custom code.

The first real customer is Fintech School. Its "Fintech Launchpad" programme is an adult,
15-weekend fintech certificate. The organisation keeps its own LMS, Zoom and payments, and
uses AVEN as the AI tutor and learning-evidence layer beside them.

The core value has three parts:
1. One product serves many kinds of organisation.
2. Each learner keeps a private personal space that the organisation does not own.
3. The organisation gets learning evidence about its own assigned work, and nothing more.

### Words used in this brief

These are fixed here so that the design draft does not drift.

| Term | Meaning |
|---|---|
| The Inevitable | The company. Its staff are **platform operators**. |
| AVEN | The product that organisations and learners use. Python package name is still `deeptutor`. |
| Tenant / Organization | One customer organisation. All its data carries its `tenant_id`. |
| Person | One human being, global across organisations. |
| Membership | A Person's role inside one Organization (owner, admin, advisor, instructor, learner). |
| Environment kind | The kind of organisation setup: education/professional programme, K-12, higher-ed, enterprise learning. |
| Template | A versioned, platform-authored starting configuration for one environment kind. |
| Changeset | A set of proposed configuration edits that is validated, previewed, approved and published together. |
| Release | One published changeset. It produces immutable versions of what it touched. Provisioning makes a release real. |
| Definition / DefinitionVersion | A reusable programme or course, and one frozen version of it. |
| Run | One dated delivery of a DefinitionVersion. Fintech calls it a cohort; a school calls it a section. |
| Data class | The privacy class of a piece of data (see the table below). It replaces the loose word "zone". |
| B2B2C | An organisation pays and provides AVEN to its own learners, and the learner's personal space is on. B2B means employees, and the personal space may be off. Both are the same model with two switches: **payer** and **personal space on/off**. |

### Data classes

| Class | Examples | Owner | Who sees it by default |
|---|---|---|---|
| Personal | personal chats, memory, notes, personal uploads, self-directed practice | learner | learner only |
| Institutional conversation | tutor chats held inside the organisation context | learner | learner only; shared by learner choice; audited break-glass |
| Institutional evidence | attempts, AI judgements (advisory), mastery estimates from assigned work | organisation (authority); learner gets a frozen copy on leaving | learner; instructors of that Run; admins per policy |
| Institutional record | enrollments, assignments, submissions, instructor judgements | organisation | per role |
| Operational metadata | provisioning status, counts, errors, usage | platform + organisation | operators (metadata only), admins |

## Analysis

The six reviewers agreed on one main point. **The accepted direction is sound, but the
pilot plan builds a full multi-tenant platform for one customer, in a codebase that has none
of the required foundations.** Their objections, strongest first:

1. **The timeline does not fit.**
   - The repo has no Postgres, no ORM, no migration tool and no Postgres driver. Persistence
     is raw SQLite with ad hoc `ALTER` statements (`pyproject.toml`;
     `services/session/sqlite_store.py`).
   - Slice S1 alone carries Postgres, Alembic, a new identity schema, sessions, RLS, an
     operator console, audit, and a ledger adapter with a two-database test suite. Reviewers
     estimate it at 4–8 engineer-weeks, against the 2 weeks on paper.
   - The whole plan is about 20–26 engineer-weeks, without the onboarding agent.
   - The current cut line removes the builder UI and the agent, but keeps the whole
     substrate.
2. **One tenant, many-tenant machinery.** The pilot has exactly one customer, yet the plan
   ships these together for it:
   - RLS on every table with a dedicated app role;
   - an MFA operator console;
   - an identity rewrite;
   - a typed changeset engine with a reconciler;
   - custom entity types;
   - a 4×4 readiness model.

   Fintech maps entirely onto core entities, with zero custom sections. Reviewers propose
   moving pilot/reserve tags, not reversing decisions.
3. **Missing context fails open to the admin's data.** This was verified in code:
   - `multi_user/context.py:22-23` returns the local admin user when no request user is
     set.
   - `multi_user/paths.py:153-189` then falls back to the admin's `data/` root.

   A background job that loses its context would read or write admin files, which RLS never
   sees. Hosted mode must raise an error on missing context. This is a day-one rule
   regardless of which scope option is chosen.
4. **Stamping a context id on every artifact is a hidden refactor.**
   - Mastery, KB, cron, usage and audit are all keyed by directory or by a per-account file
     (`learning/storage.py`, `knowledge_access.py` with `lru_cache`, `services/cron/`).
   - The roadmap calls these "reuse as-is" while spike SP2 asks whether stamping is even
     possible.
   - A close precedent exists and should be extended rather than reinvented:
     `services/workspace/context.py` (`WorkspaceScope`, an immutable ContextVar restored per
     turn and into jobs).
5. **The evidence path crosses two databases.**
   - The local mastery evidence table is mutable: it updates rows and deletes from an
     ordinal (`learning/storage.py:726-801`). `evidence_id` can be empty
     (`learning/models.py:182`).
   - A same-transaction outbox cannot span SQLite and Postgres, and the failure behaviour is
     unspecified.
   - Reviewers prefer two options:
     - write institutional evidence straight to Postgres in the turn's commit;
     - tail the existing revisioned `mastery_events`.
6. **The grants file cannot carry the adult pilot as written.**
   - `grants.py:23` allows only age bands 6-8, 9-12 and 13-15.
   - Learning-policy capabilities are only `chat` and `immersive_reading`.
   - There is one grant file per user, with no organisation dimension, so one Person with
     two memberships cannot be expressed.
   - "Compile config into grants" therefore means changing the grant format and every
     caller.
7. **External gates sit on the critical path with no owner.**
   - LLM zero-retention approvals: no researched provider guarantees in-India inference.
   - Counsel review.
   - Fintech's answers to C1–C12. C5 (content rights) can stall the pilot by itself, and C2
     and C6 change the schema.
   - DPDP's main obligations start 14 May 2027, likely after the pilot. Pilot gates and
     pre-May-2027 obligations should be split.
8. **No cost or load limits.** Usage is measured but not capped. The real risk is a whole
   cohort using the tutor at once on a weekend session day.
9. **Hosting is unnamed.** The Postgres host, backups, secrets, worker topology,
   monitoring and log shipping are all unspecified. Hosted storage for personal data (G02)
   is the largest open infrastructure item. A single app worker on one encrypted volume is a
   possible accepted ceiling.
10. **Identity work is underspecified.** None of these is chosen:
    - password hashing and JWT library;
    - cookie vs bearer, CSRF and the WebSocket handshake;
    - MFA, rate limits and password reset;
    - a mail provider. None exists in `multi_user`, and invites need one.

    The existing PocketBase mode, device-PIN login and session handoff are not addressed.
11. **Vocabulary drift.** Environment, template, version, run, operator and zone each had
    several meanings. The "Words used" table above fixes them. The institution dashboard
    itself was barely specified.

Where the reviewers disagreed:
- Readiness and zoom-out would leave personal-install identity untouched and make only the
  institutional schema Postgres. That contradicts the accepted IP-D17 and needs an explicit
  owner amendment.
- Codebase suggested modelling an organisation as a synthetic scope, like Partners, on file
  roots. That reduces SQL surface but keeps the file-path risks.

## Goals vs. Non-Goals

* **In-Scope Goals:**
  - Fintech School is configured, provisioned and used by at least one live cohort.
    Learners use a tutor grounded in that session's material, inside an organisation
    context.
  - The learner's personal data class is never readable by any organisation role or
    operator path. Tests enforce this, as well as code.
  - Institutional evidence is queryable by the programme lead and the instructors of that
    Run. AI judgements are labelled advisory.
  - A roster is imported with preview and rollback. Invites are email-bound and claimed
    only with inbox proof. No duplicate Persons are created.
  - The cross-tenant and cross-class isolation tests exist from the first slice. Missing
    context fails closed.
  - The universal model is demonstrated by at least one K-12 fixture loading without a
    schema change. It is pulled into the education-core slice, not left to the end.
  - The institution dashboard shows: programme structure, cohorts, people and invites,
    resources, evidence, and release/provisioning status.
* **Out-of-Scope Non-Goals:**
  - Replacing Fintech's LMS, payments, Zoom, attendance or certificates.
  - Minors in any environment. Blocked until a consent flow exists and counsel signs off.
  - The AI onboarding agent as a go-live requirement. It comes later, behind evals.
  - SSO, SCIM, LTI, OneRoster sync, webhooks and a public API.
  - Program licensing across organisations (schema allowance only).
  - Completion rules, certificates, Open Badges.
  - A guardian portal, analytics beyond the evidence views, and billing.
  - Moving personal (non-institutional) stores off SQLite in this phase.

## Alternatives Weighed

These are carried into the draft's "Alternatives Considered". Earlier rejections (decision
review) and reviewer proposals are both listed. Reviewer proposals that are still open are
marked **open** and appear under Key Decisions.

| Alternative | Status | Reason |
|---|---|---|
| New database schema or table per custom section | rejected | breaks migrations, RLS and backups; Twenty/Directus show the cost [S07][S08] |
| Schema-per-tenant / DB-per-tenant as the default | rejected for default; **open** for the pilot only (dedicated deployment) | migration fan-out [S05]; reviewers note one-customer pilot may justify it |
| External policy engine (OpenFGA, SpiceDB, Oso, Topaz) | rejected for pilot | small rule set; Oso OSS deprecated, Topaz vendor gone [S22][S23] |
| Kafka/Debezium CDC, event sourcing | rejected | team size; outbox in Postgres is enough [S12] |
| Multi-agent onboarding | rejected | shared evolving draft; cost [S70][S71] |
| Learner-authoritative evidence store + projection | rejected (IP-D11) | corrections cross into personal data; two authorities |
| Shared per-cohort join link | rejected | open enrolment risk |
| Admin-set passwords in CSV | rejected | poor practice; replaced by invites |
| Copying institutional content into personal trees | rejected | leakage, deletion and versioning problems |
| Full changeset engine + reconciler for the pilot | **open** | reviewers: a validated template file applied by an idempotent seed command covers one operator-assisted programme |
| Outbox from local SQLite to Postgres | **open** | cannot be one transaction; direct Postgres write for institutional turns is the reviewer alternative |
| Managed auth (Cognito, Supabase, Clerk, Keycloak) | rejected earlier (owner answer to Q24), **re-raised** | only `sub` needed; residency check open |
| Postgres-only institutional schema, legacy personal identity untouched | **open** (conflicts with IP-D17) | removes dual-database identity and ledger conformance cost |
| Procrastinate | **re-raised** | a plain `jobs` table with `SKIP LOCKED` or the existing cron plus an outbox poller may suffice for one tenant |
| Operator MFA console | **re-raised** | a CLI with audit may suffice for the pilot |

## Key Decisions & Staging for Next Steps

### Binding (accepted, carried into the draft unchanged)

All 33 decisions in the [register](decision_review_20261108/02_gaps_and_decision_register.md),
subject to the scope choices below. IP-D33 is **accepted**, but its implementation is
**pending** the amendment of `DeepTutor-work/spec/egm/design_draft.md` through its own EGM
flow. Owner and date for that amendment: **unassigned, needs owner**.

### Added by this brief (mechanical fixes with one defensible answer)

- **Fail-closed context.** In hosted mode, any request, job or worker without a resolved
  Person and context raises an error. It never falls back to the admin user or path. A
  metric counts any fallback in personal mode.
- **One canonical home per artefact in the draft.** The visibility matrix, operation list
  and permission matrix each live in exactly one file.
- **Log taxonomy:**

  | Log | Purpose | Store |
  |---|---|---|
  | Audit | who did what, for accountability | Postgres, append-only |
  | Evidence | learning facts from institutional context | Postgres, append-only |
  | Outbox | delivery of internal events | Postgres, transient |
  | Personal-agent ledger | personal responsibilities | per IP-D33 adapter |

  None doubles as another.
- **Grant format changes** are an explicit work item, not hidden in "reuse": an adult
  band, wider capability list, and an organisation dimension.
- **External gates have owners and dates:** LLM route approvals and the Fintech
  questionnaire start on day 1. Counsel items are split into "pilot gate" and "before 14 May
  2027".
- **Quotas:** per-learner daily token cap, per-org monthly cap at the routing layer, a
  concurrent-turn limit, and a weekend-peak estimate.
- **Spikes SP1, SP2 and SP6 are go/no-go gates** with written fallbacks. SP4 and SP5 wait
  until a second tenant is in sight.

### Owner decision 1 — Pilot scope shape (RESOLVED 2026-11-08, recorded as IP-D34)

**Modified Option C: dedicated single-tenant pilot with a multi-tenant-ready domain
architecture.** The Fintech pilot uses a dedicated deployment and database. Shared-hosting
multi-tenancy infrastructure is not built only for the first customer. The domain contracts
and data boundaries needed for future shared hosting are preserved.

- **Pilot builds:**
  1. A dedicated application deployment, PostgreSQL database and isolated institutional
     storage.
  2. Tenant-aware domain entities and repository interfaces. `tenant_id` is retained even
     with one tenant.
  3. Mandatory server-assigned context propagation, failing closed across requests,
     workers, jobs, agents and WebSockets.
  4. Explicit separation of the five data classes.
  5. Validated, versioned configuration templates.
  6. Idempotent seed/provisioning commands with plan/preview, explicit human execution,
     audit and failure recovery.
  7. A generic education core: Definition, DefinitionVersion, Run.
  8. Fintech configured through data and templates only.
  9. A K-12 fixture validating against the same core.
  10. Secure identity, membership, email-bound invites, roster import, evidence
      persistence, quotas and operational monitoring.
- **Deferred to the shared-hosting phase:**
  - broad RLS across every tenant table;
  - shared multi-tenant deployment infrastructure;
  - the full changeset engine and reconciler;
  - arbitrary custom entity definitions;
  - the full operator web console;
  - the AI onboarding agent.
- **Constraints:**
  - No Fintech-specific schemas, branches or logic.
  - Tenant-aware authorization and repository contracts are kept.
  - The template format stays compatible with the future changeset model.
  - The dedicated deployment must migrate into shared hosting without redefining the domain
    model.
  - Cross-tenant security tests are kept, even with one tenant.
  - A dedicated database never substitutes for user-level authorization and data-class
    enforcement.
- **Validation gates:**
  - Fail-closed context is verified.
  - Personal data is unreachable through institutional roles and operator paths.
  - Institutional evidence is reliably persisted and auditable.
  - Launchpad is used by a live cohort.
  - The K-12 fixture passes with no schema change.
  - The deployment, backup, recovery, cost and operations model is documented.
- **Timeline:** re-estimated against this scope after the critical spikes and customer
  dependencies are assessed. There is no fixed three-month commitment.

### Owner decision 2 — Institutional evidence write path (RESOLVED 2026-11-08, recorded as IP-D35)

**Option B: direct Postgres write in institution-context turns.** Institutional evidence
has exactly one authoritative home, which is Postgres. Conditions:

1. **Context-selective storage.** Institution-context turns use a Postgres-backed evidence
   repository. Personal-context turns keep using the existing SQLite mastery store.
2. **No institutional evidence in personal SQLite.** No dual write, and the learner's local
   database is never an intermediate authority.
3. **Atomic evidence persistence.** The evidence record and its essential institutional
   provenance commit together. The design must not claim that a whole AI turn is one
   database transaction when other services and external model calls are involved.
4. **Stable identity and provenance.** Every record has a guaranteed, immutable
   `evidence_id`. It also carries tenant, learner, Run, session/activity reference, source,
   advisory status, timestamp, and the relevant model/evaluation version.
5. **Append-only corrections.** No record is ever updated or deleted. A correction is a new
   record that explicitly supersedes the earlier one.
6. **Fail closed.** If Postgres is unavailable, institutional evidence never falls back to
   SQLite. The turn either fails, or enters an explicitly designed durable retry state that
   does not claim the evidence was recorded.
7. **Storage abstraction.** The mastery engine is refactored to use an explicit storage
   interface, instead of managing file paths and process-wide locks directly. Both adapters
   pass a shared behavioural contract.

This amends IP-D11: the "local mastery emits outbox events" mechanism is replaced by direct
writes. The outbox (IP-D21) is no longer on the evidence path.

### Owner decision 3 — Identity scope (RESOLVED 2026-11-08, recorded as IP-D36)

**Option B: Postgres-only identity for institutional deployments, with a deliberate
migration path for personal installs.** The dedicated Fintech deployment is a clean boundary
for introducing institutional identity without regression risk to personal auth.
Conditions:

1. **One canonical identity domain model.** `Person`, `AuthIdentity`, `Session`,
   `RefreshToken` and `Membership` are defined once, with domain contracts independent of
   persistence.
2. **Separate persistence implementations.** Institutional identity uses Postgres. Personal
   installs keep `users.json` and the existing auth. Institutional code never depends on the
   legacy JSON store.
3. **Identity semantics preserved.** A Person is global across organisations within the
   institutional identity system. Memberships are organisation-scoped.
4. **Migration path documented.** The draft specifies how legacy users, password hashes,
   sessions and account relationships will eventually migrate. IP-D17's long-term
   convergence objective is kept.
5. **Pilot security requirements are complete:**
   - email verification and inbox-bound invitations;
   - secure password handling;
   - password reset;
   - session revocation;
   - rate limiting;
   - appropriate operator authentication.

   JWT plus bcrypt alone is not a complete authentication system.
6. **Convergence triggers.** Unified persistence is revisited before any of: linking
   personal and institutional accounts, shared identity across deployments, or
   shared-hosting expansion.

This amends IP-D17. Single-schema-on-two-databases is replaced by one domain model with
separate persistence, and convergence is deferred to the named triggers.

### Owner decision 4 — Personal and conversation storage in the pilot deployment (RESOLVED 2026-11-08, recorded as IP-D37)

**Option D (owner hybrid): personal data stays in per-user stores; institution-context data
goes to Postgres.** Personal data and institution-context conversation data have different
ownership, access, lifecycle and operational needs, so they get different storage.

| Data | Storage | Reason |
|---|---|---|
| Personal chats and memory | per-user SQLite | preserve the existing personal architecture |
| Personal notebooks and KBs | existing personal stores | avoid a broad migration during the pilot |
| Personal mastery | SQLite | separate from institutional evidence |
| Institutional conversation transcripts | Postgres | explicit tenant, Person and context association |
| Institutional learning evidence | Postgres, append-only | IP-D35 |
| Institutional records and audit | Postgres | institutional authority and accountability |

Conditions:

1. Institutional conversations are **never** written to `chat_history.db`. They have a
   dedicated Postgres persistence path.
2. Institutional conversation transcripts stay learner-private by default. Instructors and
   admins cannot read them just because the conversation happened inside their
   institution.
3. Personal, institutional conversation, institutional evidence and institutional record
   have distinct authorization rules. A transcript never automatically becomes evidence.
4. Personal stores are unchanged: SQLite and encrypted persistent storage for personal
   memory, notebooks, KBs and mastery.
5. A single app worker is a **provisional pilot constraint**, not a permanent assumption.
   Weekend-cohort concurrency, latency, SQLite contention and backup/restore are validated
   under realistic load.
6. Recovery guarantees are defined and tested independently for each of:
   - SQLite backups;
   - Postgres backups;
   - volume recovery;
   - restoring one learner's personal data;
   - restoring one learner's institutional data.
7. No silent degradation. A Postgres failure never causes institutional conversations or
   evidence to be written into personal SQLite.

**Implication for the draft.** The session store gets a context-selective storage
interface, like the mastery engine in IP-D35. The session's immutable context (IP-D09) picks
the store when the session is created. Resolves gap G02 for the pilot.

All four open owner decisions are resolved.

### Staging into the design draft

- The design draft becomes an **index plus invariants**, with sub-drafts reviewed
  separately:
  - **A:** tenancy, identity, operator.
  - **B:** configuration and release.
  - **C:** education core and content.
  - **D:** people provisioning.
  - **E:** data classes, evidence, LLM routing.
  - **F:** institution dashboard.
- Wave 1 covers the index, A, B, C and the roadmap/ADRs. D, E and F follow in Wave 2.
- Spike results go in `institutional_platform/spike/`.
- The timeline is restated as a range tied to the chosen scope (decision 1).
