# Deliverable H — Implementation and Migration Roadmap

Status: [P]. The plan assumes 1–3 engineers plus AI agents and a provisional ~3-month
pilot horizon [U]. It must be recalibrated after the owner rules on the decision register,
after IP-D33 is resolved, and after Fintech answers C1–C12.

**No implementation starts until the Wave 1 design is approved (IP-D32).**

## 1. Inventory: reuse, change, isolate, migrate

| Area | Reuse as-is [V] | Change | Keep isolated | Migration path |
|---|---|---|---|---|
| Turn pipeline (`TurnApplicationService` → `ChatOrchestrator`) | yes | stamp `context_id`; context assembly read rules | — | — |
| Capability registry | yes | manifest gains id/version/permissions/data classes; environment enablement | — | additive |
| Grants (`multi_user/grants.py`) | as the enforcement format | `org:` resource ids; compiled from published config; book access folded in | personal and self-host grants stay as today | compile-on-publish |
| KB engine (`knowledge/`, `knowledge_access.py`) | yes | tenant-scoped path root; `org:` resolution; registry linkage | personal KBs untouched | pgvector decided by spike |
| Mastery and assessments (`learning/`) | yes, as working state | outbox emit of EvidenceEvent in institutional context | personal-context evidence stays local | adapter only |
| Memory (`services/memory/`) | yes | institution-context partition; `context_id` in trace payload | personal memory never read by institution paths | additive |
| Identity (`multi_user/identity.py`, `users.json`) | — | replaced by the SQLAlchemy identity schema | personal-local profile on SQLite | `deeptutor migrate identity` |
| Guardians, learner profile | concepts | migrate into GuardianLink and membership/personal profile | — | migration script |
| Admin UI (`/admin/users`) | personal-local profile only | — | hidden in the hosted profile | — |
| CSV import (`auth.py:1707`) | — | replaced by the org-scoped import job | personal-local keeps the old one | — |
| Audit (`audit.py`) | — | Postgres append-only in the hosted profile | — | — |
| Usage ledger | yes | org/context/capability/cost columns; Postgres aggregate | — | additive |
| Cron | personal jobs | — | not used for tenant work | Procrastinate for tenant jobs |
| Sidebar (`nav-entries.ts`) | yes | gated "Institution" entry; context switcher | — | — |
| Design system (`web/shared/ui`) | yes | builder components (tree, field editor, diff, conditions) | — | — |

## 2. Spikes (before Wave 1 approval)

Each spike gets one short written result in `spec/egm/institutional_platform/spike/`,
with no production code.

| Spike | Question | Exit criterion |
|---|---|---|
| SP1 Tenant context + RLS | SQLAlchemy `after_begin` + `set_config(...,true)` + FORCE RLS with a non-owner role; cross-tenant test harness | Leak tests pass, including with unset context [S01][S02][S04] |
| SP2 Context propagation | Can `context_id` be stamped through request preparer → executor → mastery/memory/notebook writes and cron/job restore without broad refactor? | List of touch points + effort estimate; one end-to-end proof path |
| SP3 Evidence outbox | Emit EvidenceEvent from the mastery write path to Postgres via an outbox; idempotent replay | Double replay leaves identical state |
| SP4 Jobs | Procrastinate with per-tenant concurrency caps alongside the outbox | Fairness under 2 tenants with skewed load |
| SP5 Retrieval isolation | One tenant corpus in FAISS-under-tenant-root vs pgvector + RLS (`iterative_scan`) | recall@k, latency, and ops steps compared [S18] |
| SP6 Hosted Zone 2 storage (G02) | Per-user files on an encrypted volume with snapshot backup vs Postgres-backed personal stores | Backup/restore and multi-worker behaviour documented |
| SP7 LLM routes (G03) | Which provider/region/ZDR routes are obtainable for the pilot | Route table with approval status |

## 3. Vertical slices

Each slice ends in a demonstrable end-to-end outcome.

| Slice | Outcome demonstrated | Contents | Decisions |
|---|---|---|---|
| **S1 Foundation** | Operator creates "Fintech School", invites the owner; the owner signs in and sees an empty Institution workspace; a cross-tenant test suite runs in CI | Postgres + Alembic; identity schema + `users.json` migration; Organization/OrgUnit/Membership/Role; sessions + refresh tokens; `authorize()`; RLS; operator principal + console; append-only audit; personal-agent ledger PostgreSQL adapter with tenant isolation, plus SQLite/PostgreSQL adapter conformance suite | IP-D16–D19, D27, D31, D33 |
| **S2 Config engine** | Owner builds the Launchpad structure from the professional-programme template, sees diff and impact, publishes; reconciler reports conditions | Catalog; changeset ops API; validator; impact; publish; reconciler; outbox; jobs; minimal builder UI; custom entity types | IP-D02, D08, D14, D15, D20–D22 |
| **S3 Education core + content** | Launchpad v1 with 15 sessions and bound resources; cohort Run with schedule; KB built under the tenant root | Definition/Version/Node/Slot/Run/Period/Framework; resource registry; tenant S3; `org:` grants; grant compilation | IP-D03–D06, D12, D30 |
| **S4 People** | Roster CSV for one cohort imported (preview/commit/rollback); learners and instructors claim invites; memberships active | Import job; invites; claim flow; assignments; `age_class` gate | IP-D07, D26 |
| **S5 Learner experience** | A learner chats in cohort context grounded in session resources; evidence events land in Postgres; the instructor sees cohort evidence; the learner sees the visibility notice | ContextRef + switcher; context assembly rules; evidence outbox; instructor views; visibility matrix defaults; LLM routing policy; usage attribution | IP-D09–D11, D28, D29 |
| **Pilot go-live gate** | Readiness facts confirmed; contract/DPA/notices; route approvals; runbooks | — | IP-D08, D31 |
| **S6 Onboarding agent** | The agent drafts a Launchpad-like configuration from an interview; evals pass; enabled behind a flag | `institution_setup` capability; eval suite; injection tests | IP-D13 |
| **S7 Breadth fixtures** | K-12 CBSE/ISC + JEE and university fixtures load, validate and provision in CI | Templates + fixture tests | IP-D06 |
| **Later** | Analytics, completion rules, Open Badges, SSO/SCIM, LTI, guardian consent flow, ProgramLicense | — | IP-D24, D25 |

## 4. Provisional sequencing [U]

| Weeks (from Wave 1 approval) | Work |
|---|---|
| 1–2 | Spikes SP1–SP7 (parallel where independent); Wave 1 resolve |
| 2–4 | S1 Foundation |
| 4–7 | S2 Config engine |
| 6–8 | S3 Education core + content (overlaps S2 once the engine API is stable) |
| 8–9 | S4 People |
| 9–11 | S5 Learner experience |
| 11–12 | Go-live gate; hardening; S6 starts (the agent can land after go-live) |

**Risk statement.** For 1–3 engineers this is aggressive. The cut line, if needed:
1. Ship S1–S5 with operator-assisted configuration through the engine API and a minimal
   builder.
2. Defer the polished builder UI and the agent (S6) to after go-live.
3. Never cut RLS, context stamping, audit or the invite security rules.

## 5. Dependency graph

```mermaid
flowchart TD
    D33[IP-D33 accepted 2026-11-08<br/>work-branch design amendment] --> W1[Wave 1 design approved]
    REG[Owner ruling on register] --> W1
    W1 --> SP[Spikes SP1-SP7]
    SP --> S1[S1 Foundation]
    S1 --> S2[S2 Config engine]
    S2 --> S3[S3 Education core + content]
    S1 --> S4[S4 People]
    S3 --> S4
    S3 --> S5[S5 Learner experience]
    S4 --> S5
    SP7[SP7 LLM routes] --> S5
    S5 --> GATE[Pilot go-live gate]
    CUST[Fintech answers C1-C12] --> GATE
    LEGAL[Counsel: DPA, notices, routes] --> GATE
    S2 --> S6[S6 Onboarding agent + evals]
    S2 --> S7[S7 Breadth fixtures]
```

## 6. Testing strategy (per slice)

| Test class | First slice | Examples |
|---|---|---|
| Cross-tenant isolation | S1 | tenant A queries return 0 tenant B rows for every table and API; unset context returns 0 rows; ledger events invisible across tenants via replay, jobs, admin tools and agent context assembly |
| Ledger adapter conformance | S1 | same behavioural suite passes on SQLite and PostgreSQL adapters: append-only, idempotent append, replay, correction, provenance; a failed write raises and is never reported committed |
| Authorization | S1 | instructor cannot read an unassigned Run; agent actor rejected on publish/roles; operator token rejected on tenant APIs |
| Schema/compatibility | S2 | breaking field change blocked without migration; record pinned to schema_version still renders |
| Changeset | S2 | stale-base approval rejected; atomic publish; reconciler resumes after kill without duplicates |
| Domain | S3 | definition edit never mutates a pinned Run; upgrade preview lists affected evidence |
| Provisioning | S4 | re-import creates no duplicate Persons; rollback restores state; invite claim requires inbox proof |
| Zone enforcement | S5 | no institution path returns personal-zone rows; context immutable per session; job restores context |
| Evidence | S5 | outbox double-replay idempotent; correction supersedes; departure export reproducible |
| Agent | S6 | eval suite pass^3; injected document cannot cause publish or role change |
| Breadth | S7 | K-12 and higher-ed fixtures load and provision with no schema change |
| Accessibility | S2+ | builder and dashboard meet the repo's Playwright UI audit |

## 7. Definition of done for the planning phase

An implementation team can answer every question in the owner's definition of done from
these documents and the Wave 1 package without reinterpreting the vision. The register's
open items are explicitly owner-ruled. IP-D33 is resolved.
