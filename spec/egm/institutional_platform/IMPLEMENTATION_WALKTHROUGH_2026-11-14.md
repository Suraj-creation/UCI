# B2B2C: what the branch actually provides

Reviewed against branch `B2B2C`, committed head `c6f8446be`, and the local changes
from November 13-14. This describes implemented behavior; proposed product ideas
and historical test records are identified separately.

**Later November 14 update:** the owner-authorized studio has now been built at
`/institution/studio`. Its server-persisted drafts author institution details,
programmes/sessions and cohorts, then submit through explicit review, approval
and application. Students can be entered through roster preview/commit after
provisioning completes. The operator-only authoring descriptions below record
the earlier branch state; see [the studio plan](STUDIO_IMPLEMENTATION_PLAN_2026-11-14.md)
and the current backend/web contracts for the new owner permissions. The demo's
personal chat also uses its explicitly configured Azure model policy; this is
separate from production approval of institutional tutor routes.

The subsequent cohort-tutor pass also adds an Azure-aware isolated adapter,
explicit route/quota approval and cohort activation in the UI. The localhost
demo can exercise real cohort conversations after owner confirmation. See
[production-readiness evidence](PRODUCTION_READINESS_2026-11-14.md) for the real
student reply and the still-open production accounting/embedding/operations gates.

## 1. The product in plain language

AVEN can now serve an institution and its learners. A programme team controls
its curriculum, cohorts, assigned work and access policies. Learners use a tutor
within the cohort, while keeping a separate personal learning space.

Example: a fintech school runs one curriculum for its January cohort and again
for its July cohort. Each cohort has its own enrollment and instructor
relationships. The institution can review assigned work and permitted learning
evidence; it does not automatically receive everyone's private chats.

This is a dedicated institution deployment profile. It is not a self-service
marketplace where a school registers, enters a credit card and creates a new
tenant in the existing personal app.

## 2. The six concepts behind the screens

| Concept | Meaning | Example |
| --- | --- | --- |
| Institution / organization | The customer organization and its data boundary | Fintech School |
| Person | An individual identity | A learner or instructor |
| Membership | That person's role in this institution | Owner, admin, advisor, instructor or learner |
| Programme | A versioned curriculum | Fintech Launchpad |
| Cohort (called Run in code) | One delivery of a published curriculum version | January cohort |
| Configuration change / release | A proposed set of edits with review and publication controls | Add sessions and create a cohort |

A programme has curriculum nodes (for example phases and sessions). Sessions
can have activity slots such as a reading, case or lab. Resources and knowledge
bases can be bound to the authorized programme/cohort/session context.

Invitation and enrollment are different operations. An invitation establishes
institution membership. Enrollment places a learner in a particular cohort.

## 3. What was implemented, slice by slice

The current implementation ledger marks S1-S8 complete for the pilot scope.
That means backend functionality and pilot screens exist, not that all planned
interfaces or production operations are finished.

| Slice | Actual implementation | Product implication |
| --- | --- | --- |
| S1: foundation | Personal/institutional profile switch; PostgreSQL schema, migrations and restricted roles; tenant context; fail-closed identity handling; startup checks | Institution requests do not fall back into a local administrator's personal files |
| S2: identity and operations | Password login, rotating sessions, verification/reset, invitations, operator password/TOTP, transactional audit, mail outbox and jobs | Owners and learners have institution identities; operators have a separate administrative entry point |
| S3: authorization | Permission matrix, enrollment/assignment relationships, immutable context references, request/job context revalidation | A role alone does not authorize reading another tenant or an unrelated cohort |
| S4: education and configuration | Curriculum definitions and immutable versions; cohorts; typed config operations; plan, submit, approve/reject, apply/resume; readiness requirements | Curriculum changes have a controlled lifecycle rather than editing live learning data arbitrarily |
| S5: learning content | Resource versions and provenance, storage abstraction, tenant knowledge bases, bindings, authorized material assembly | The tutor can receive content belonging to the selected learning context |
| S6: people and rosters | CSV parsing, preview, commit, stale-preview checks, rollback planning, invitations, enrollments/transfers, assignments and membership departure | A cohort can be populated and maintained with controlled bulk operations |
| S7: tutor and evidence | PostgreSQL institutional conversations, cohort tutor over SSE, approved model routes, usage/quota checks, submissions, advisory feedback, instructor judgements, sharing and temporary access, memory opt-in and departure export | There is a bounded institutional learning/evidence path distinct from personal chat |
| S8: dashboard and pilot UI | Role-shaped overview, spaces, cohort and tutor screens, people and roster import, programme details, configuration review, readiness, usage, privacy and access-request screens | The backend is accessible through pilot web surfaces |

Primary references: [implementation ledger](IMPLEMENTATION_LEDGER.md),
[backend contract](../../backend/institution.md),
[web contract](../../web/app-institution.md).

## 4. How institutional onboarding actually works

1. **Platform operator provisions the deployment.** Configure PostgreSQL,
   tenant, secret references, mail/storage and the initial owner invitation.
2. **Owner accepts the invitation.** Choose a password if this is a new identity,
   then sign in. This does not create a programme.
3. **Operator prepares a configuration.** The CLI can plan and submit a typed
   programme/cohort configuration using a versioned template.
4. **Owner or permitted admin reviews it.** The web approval screen shows proposed
   changes and impact. An operator or AI cannot approve on the owner's behalf.
5. **Operator applies approved changes.** The plan is checked for staleness; failed
   provisioning can be resumed. Approval alone is not publication.
6. **The team records readiness requirements.** Examples from the professional
   programme template: adult-only policy, content rights, roster source, success
   criteria, contract and approved model routes. Different requirements gate apply
   and go-live. Recording a value does not certify the institution or launch it.
7. **People are invited and enrolled.** Cohort roster import provides preview,
   commit and rollback controls. Instructors need cohort assignments.
8. **Learners enter their cohort.** Released sessions expose authorized materials,
   tutor conversations and enabled submission activities.

The original brief's visual **Onboarding Studio**, conversational setup agent
and general-purpose no-code curriculum builder are not implemented. The setup
engine and operator workflow are implemented. Confusing these two layers is a
major reason the previous empty dashboard felt unfinished.

The new Get started page explains this real handoff and links to existing
actions. It is a guide, not a new configuration authoring service.

## 5. What each screen is for

All paths below are under `/institution`.

| Screen / component | Job | Important boundary |
| --- | --- | --- |
| Overview (`/`) | Programmes, cohorts, pending decisions, readiness gaps and permitted operational counts | Backend shapes sections by active memberships; counts are not unrestricted learner records |
| Get started (`/get-started`, added locally) | Explain setup order, owner/operator responsibilities and terminology | Uses existing dashboard data; does not invent progress or enable launches |
| Programme changes (`/releases`, `/{id}`) | Review the operator's configuration proposal and approve/reject | Operator applies approved changes through the existing workflow |
| Launch readiness (`/readiness`) | Record required declarations with update attribution | An empty list before the first configuration is not proof of readiness |
| People (`/people`) | Search memberships, invite and resend, perform permitted membership actions | Membership does not automatically enroll someone in every cohort |
| Cohort (`/runs/{key}`) | People, evidence and shared conversations; entry to roster import | Instructors and staff see only authorized scopes |
| Roster import (`/runs/{key}/import`) | CSV preview, commit and rollback planning | Adult confirmation, validation, expiry and stale-preview rules still apply |
| Programme (`/programmes/{key}`) | Inspect curriculum version, sessions, slots and resource processing | Primarily a read view, not a curriculum editor |
| Learner cohort (`/learn/{run}`) | Find released sessions and personal progress/submissions | Learner enrollment is checked server-side |
| Cohort tutor (`/learn/{run}/sessions/{node}`) | Materials, bounded tutor conversation, submission slots and feedback | Text-only institutional flow; personal tools, model pickers and attachments are not copied in |
| Usage (`/usage`) | Estimated usage and configured limits | This is not payment processing, invoicing or a billing portal |
| Privacy (`/privacy`) | Explain visibility, sharing, memory choices and temporary access history | Personal space stays separate |
| Access requests and readers | Request/decide temporary conversation access; inspect permitted shared snapshots | A different administrator must approve exceptional access; server audits the access |
| Login, invite, verify, reset | Account entry and invitation acceptance | Invite/reset tokens remain in fragments and POST bodies, not query-string logs |
| Space switcher | Move between personal space and institutional learning contexts | Membership/context state is revalidated; it is not authority supplied by the browser |

## 6. Privacy and learning evidence

- Personal chats, notes and uploads are outside institution visibility.
- Institutional tutor conversations are private by default. A learner can share
  a snapshot with instructors; that does not silently share every future message.
- Exceptional conversation access has a scoped, time-limited request/approval
  process with a different approving administrator and learner notification.
- Submitted work, advisory AI feedback and instructor judgements are learning
  evidence with role/relationship-based visibility.
- AI feedback is advisory. It is not automatically a final instructor judgement
  or an institution-issued certification.

## 7. What is still incomplete or unproven

- **S9 production operations** is not implemented in this application branch:
  real infrastructure, operations ownership, recovery targets/drills and launch
  preparation remain separate work.
- **Live models and ingestion:** the ledger records mock/stub-backed validation,
  not a verified approved-provider staging run with real retrieval/embedding.
  Tutor turns require explicit route, policy, readiness and quota configuration.
- **Onboarding authoring UI:** no self-service organization signup, visual studio,
  setup agent or general curriculum editor.
- **Pilot UI coverage:** the cohort page currently implements People, Evidence
  and Shared conversations tabs. The richer Schedule/Submissions views described
  in F are not all present as separate tabs. Several people operations exist in
  the API without equivalent controls on the general People screen.
- **Hardening:** the ledger calls out strict institution CSP, generated API
  types, axe scans, full-stack journeys and remaining personal-auth surfaces.
- **Customer integrations:** external LMS, meeting links and payments are not a
  replacement full LMS or integrated commerce product.

The November 12 handoff predates S6-S8. Its statements that these slices are not
implemented and that all turns are disabled are historical. Use the current
ledger, current code and runtime configuration together.

## 8. UI changes made in this pass

- Added an institution shell with organization identity, permission-shaped
  navigation, breadcrumbs, keyboard focus and a mobile navigation strip.
- Preserved AVEN's existing Geist typography, theme variables and shared Button;
  avoided introducing a second palette or component library.
- Added guided setup and explained programme, cohort and configuration changes.
- Replaced silent empty tables with useful next steps and operator handoffs.
- Made readiness forms readable, labelled, permission-aware and explicit about
  the adult-only value; technical identifiers remain available in details.
- Improved sign-in, invitation acceptance and membership/enrollment explanations.
- Added new copy to the five institution language catalogs.

These are presentation and guidance changes. They do not replace the release
engine, weaken authorization, grant roles, invent customer declarations or turn
on an unconfigured AI route.

## 9. Verification for this UI pass

- 11 institution Playwright tests passed: owner guidance, empty readiness,
  explicit age-policy save, phone navigation/scrolling, three sign-in return
  cases, personal-profile isolation, learner tutor context, inert transcripts
  and privacy text.
- 9 focused Vitest tests passed for auth caching, spaces, refresh and transport.
- TypeScript, dependency boundaries, focused ESLint and translation checks passed.
- The real local PostgreSQL demo passed browser sign-in, dashboard, refresh,
  wrong-password rejection and sign-out. Institution health remained HTTP 200
  with zero context fallbacks.
- Desktop and phone screenshots were inspected, including a populated preview
  and a dark-theme check. Preview data was intercepted in the capture browser;
  no sample curriculum or cohort was inserted into the demo database.

This does not substitute for the broader real-provider/staging and go-live work
listed above. Changes remain local on `B2B2C` pending commit/review.
