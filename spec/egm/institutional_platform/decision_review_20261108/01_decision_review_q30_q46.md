# Deliverable A — Independent Decision Review, Q30–Q46

Each question follows the 12-part structure the owner asked for. Earlier proposed answers
are treated as hypotheses, not decisions. Decision IDs refer to the register in
[02_gaps_and_decision_register.md](02_gaps_and_decision_register.md). Sources are in
[08_sources.md](08_sources.md).

Labels: [V] verified · [P] proposed · [U] unverified.

---

## Q30 — What is the smallest universal education core that Fintech Launchpad can validate without becoming the schema?

**1. Original intent.** Pick a first concrete structure to build and test against, so that
the "universal" model is proven by a real customer instead of by speculation.

**2. Existing hypothesis.** Ship a template built on Fintech School's structure
(Program → Batch → Module → Lesson → Objective, with projects). The K-12 board template
comes second as a seeded fixture. Scenario B moves off the pilot's critical path.

**3. Independent research findings.**
- [V] Mature systems separate a reusable definition from a dated delivery instance. Ed-Fi
  uses Course / CourseOffering / Section [S53]. OneRoster uses Course / Class with
  AcademicSession [S33]. Open edX uses course / course run [S40].
- [V] Rosters and programs attach at the delivery layer, never to the definition. In Ed-Fi,
  Program attaches at Section [S53]. In OneRoster, Enrollment attaches to Class [S33].
- [V] Curriculum overlap is modelled as typed edges across frameworks, not shared parents.
  CASE uses `exactMatchOf`, `isPartOf`, `precedes` and others [S45]. Sunbird treats board,
  medium and grade as framework categories and supports multiple "target frameworks" per
  collection [S46].
- [V] Published facts: Launchpad is 3 phases and 15 weekend sessions. Each session pairs a
  concept, an Indian case and a lab, and is tagged Finance/Technology/Regulation. It ends
  with a team Demo Day [S95].

**4. Critical analysis.**
- "Fintech's structure as the first template" risks hardcoding a fixed depth: program,
  then phase, then session. Schools need board → grade → subject → chapter. Universities
  need program → semester → course → section. A fixed hierarchy fails both.
- The hypothesis also left the definition/run split implicit. Without it, a cohort's
  history changes whenever the programme is edited (see Q43).
- "Template" must mean versioned data, not code. Otherwise each new customer becomes an
  engineering project.

**5. Alternative approaches.**
- (a) Fixed education hierarchy tables (Program, Phase, Session…). Simple, but each new
  shape needs a migration.
- (b) Fully generic graph of nodes with no education semantics. Universal, but loses the
  semantics that agents, analytics and grants need.
- (c) A small typed core plus a labelled node tree of arbitrary depth with typed activity
  slots. Templates supply the labels and constraints.

**6. Recommended solution.** (c).
- The universal education core is:
  - `Definition` and `DefinitionVersion` (immutable once pinned).
  - `DefinitionNode`: an arbitrary-depth tree whose `node_label` comes from the template,
    e.g. "phase", "session", "chapter".
  - `ActivitySlot` on a node, typed: concept, case, lab, assessment, project, reading.
  - `Run`, `Enrollment` and `Period`.
  - `Framework`, `FrameworkNode` and `NodeEdge`.
- Fintech is configured through a **professional-programme starter template**. That
  template is versioned data authored by the platform team (IP-D02, IP-D04, IP-D06).

**7. Pilot scope.**
- The core entities above.
- One starter template, "professional programme".
- Fintech Launchpad configured as: Definition v1 with 3 phase nodes and 15 session nodes,
  each carrying concept, case and lab slots; one Run per cohort; a Demo Day node with a
  project slot.
- The session tag Finance/Technology/Regulation is a node facet from a tenant-defined
  vocabulary.

**8. Universal architecture implications.**
- The same entities express a school: Definition "Class 11 Physics (CBSE)", nodes labelled
  chapter and topic, a Run per section per academic year.
- They express a university: Definition "BSc Econ", child Definitions per course, a Run per
  semester section.
- They express a company: Definition "Credit analyst onboarding", nodes as modules, a Run
  per intake.
- No table is named after a Fintech concept.

**9. Deferred capabilities.** Multi-definition programmes with electives and credit rules.
Prerequisite enforcement across definitions. Catalog availability (Ed-Fi CourseOffering)
as a separate entity.

**10. Dependencies and acceptance criteria.**
- Depends on IP-D03 and IP-D05.
- Accepted when:
  - The Fintech Definition and two fixtures (K-12 CBSE/ISC Class 11–12 with JEE overlap;
    a university semester course) load from template data alone, with no schema change.
  - The fixture tests in CI assert that each loads, validates and provisions.

**11. Decision status.**
- [P] for the design.
- [V] for the published Fintech structure [S95].
- [U] for whether Fintech actually runs every cohort on the published 15-session plan,
  which needs customer confirmation.

**12. Final improved question and decision.**
- *Question:* "What is the smallest typed education core whose structure is supplied by
  versioned template data, such that Fintech Launchpad, a K-12 board school and a
  university course all load without schema changes?"
- *Decision:* Build Definition/Version/Node/ActivitySlot/Run/Enrollment/Period/Framework
  as the core. Ship Fintech as configuration of a professional-programme template. Keep
  the K-12 and higher-ed templates as must-pass fixtures.

---

## Q31 — How does the platform know a learner's age class, and what changes when minors appear?

**1. Original intent.** Decide whether children's-data rules gate the pilot, and where
age-related controls live.

**2. Existing hypothesis.** Assume Fintech learners are 18+. Spec the minors path fully,
and make it a hard gate before any school tenant goes live.

**3. Independent research findings.**
- [V] Fintech School's terms require learners to be at least 18, one account per person
  [S96]. Its target groups are final-year students, graduates and professionals [S95].
- [V] DPDP s.9 requires verifiable parental consent for under-18s, prohibits processing
  likely to harm a child's well-being, and bans tracking, behavioural monitoring and
  targeted advertising directed at children [S78]. Rule 10 sets how a parent is verified
  as an identifiable adult [S79].
- [V] Rules were notified 13–14 Nov 2025. Children's-consent and most obligations commence
  14 May 2027 [S76][S77].
- [V] The Fourth Schedule exempts educational institutions from s.9(1) and s.9(3) only for
  educational activities or child safety [S80].
  - [U] Whether that exemption reaches a vendor's own personal space for minors is unclear.
    It needs counsel.

**4. Critical analysis.**
- "Website says 18+" is a published policy, not proof that every enrolled learner is
  adult. Corporate or university partner cohorts could include minors (e.g. Class 12
  outreach).
- A per-tenant assumption is too coarse. Age class must be per membership.
- The 2027 commencement does not justify skipping the design. Retrofitting consent and
  no-profiling switches into learner-model code is expensive.

**5. Alternative approaches.**
- (a) Tenant-level flag "adults only". Cheap, but wrong for mixed populations.
- (b) Per-membership `age_class` (adult | minor | unverified) set by institution
  attestation, with an environment age policy that decides allowed features.
- (c) Platform-side age verification of every learner. Intrusive and unnecessary for
  adult professional programmes.

**6. Recommended solution.** (b) (IP-D07).
- `age_class` is set at enrollment from the institution's attestation. A self-declared date
  of birth is optional.
- `unverified` is treated as minor for feature gating.
- The environment policy declares which features are allowed per age class: the personal
  cognitive space, learner-model inference, memory formation, and transcript retention.
- An environment that admits minors cannot be published until the consent flow exists and
  counsel signs off.

**7. Pilot scope.**
- The `age_class` field and a default policy that the Fintech environment is adult-only.
- The import job rejects `minor`/`unverified` rows into an adult-only Run with an
  actionable error.
- No consent flow is built.

**8. Universal architecture implications.**
- Schools set the minor policy.
- Companies are adult by employment.
- Universities are mostly adult, with exceptions.
- The control lives in the common layer (membership plus environment policy), not in an
  education module.

**9. Deferred capabilities.** Verifiable parental consent flow reusing guardian records
(`deeptutor/multi_user/guardians.py`). Consent-manager integration (Rule 4 registrations
from 14 Nov 2026 [S77]). Safety-exemption logic for schools.

**10. Dependencies and acceptance criteria.**
- Depends on IP-D01 and IP-D26.
- Accepted when:
  - An adult-only environment rejects non-adult enrollments.
  - Feature gates read `age_class` server-side.
  - Tests cover the `unverified`-treated-as-minor rule.

**11. Decision status.**
- [V] published 18+ rule [S96].
- [U] that Fintech confirms all pilot learners are 18+.
- [U] all legal interpretation.
- [P] design.

**12. Final improved question and decision.**
- *Question:* "Where is a learner's age class recorded and enforced, and what must exist
  before any environment may admit minors?"
- *Decision:* Record `age_class` per membership from institution attestation. Treat
  unverified as minor. Gate features through environment policy. Fintech is adult-only.
  Minors are blocked platform-wide until the consent flow is built and counsel approves it.

---

## Q32 — What must be discovered before an institution can be configured, provisioned and taken live, and through which channels?

**1. Original intent.** Avoid a long static questionnaire, while not provisioning on
guesses.

**2. Existing hypothesis.** A short customer discovery questionnaire, placed in the
roadmap as a pilot readiness gate, with every answer [U] until filled.

**3. Independent research findings.**
- [V] Production AI setup assistants follow propose → review → build. Generated
  automations are off by default and destructive steps need confirmation [S65].
- [V] Salesforce validate-only deploys and ServiceNow preview/collision checks show the
  value of a dry run before commit [S60][S61].
- [V] Agent benchmarks show large reliability drops under repetition. A structured gold
  target is needed to judge a configuration conversation [S74].

**4. Critical analysis.**
- A questionnaire treats every fact as equal. In practice three different gates need
  different facts:
  - publishing a structure (what exists);
  - provisioning (who, how many, which content rights);
  - go-live (contracts, consent, success criteria).
- The hypothesis also ignored inference. A syllabus PDF or roster CSV answers many
  questions without asking. Inference needs explicit confirmation, though, and uploaded
  text is untrusted input.

**5. Alternative approaches.**
- (a) Static intake form.
- (b) Pure conversation.
- (c) A **readiness model**: a typed checklist of facts, each with a requirement level and
  an evidence state. It is filled from four channels: conversation, structured forms,
  file ingestion, and operator entry.

**6. Recommended solution.** (c) (IP-D08).
- Each fact has a `requirement`: mandatory-for-publish, mandatory-for-provision,
  mandatory-for-go-live, or optional.
- Each fact has a `state`: unknown, inferred, stated, confirmed.
- The onboarding agent drives the conversation toward unknown mandatory facts.
- Inferred facts must be confirmed by a human before they satisfy a gate.
- The full fact catalog is in [04_adaptive_onboarding.md](04_adaptive_onboarding.md#readiness-model).

**7. Pilot scope.**
- The readiness catalog for the professional-programme template.
- Operator-entered and form-entered facts.
- Roster CSV ingestion.
- The Fintech discovery questions in [05_fintech_pilot_mapping.md](05_fintech_pilot_mapping.md#customer-confirmation-checklist-u-cust).

**8. Universal architecture implications.**
- Each environment template contributes its own fact catalog: K-12 adds boards, academic
  year and age class; companies add an HRMS source.
- The gate engine is shared.

**9. Deferred capabilities.** Website ingestion as a discovery source (untrusted, read-only
inference). LMS/SIS connectors as fact sources.

**10. Dependencies and acceptance criteria.**
- Depends on IP-D14.
- Accepted when:
  - Publish, provision and go-live each refuse to proceed with an unmet mandatory fact.
  - The refusal names the missing fact and who can supply it.

**11. Decision status.** [P]. The Fintech-specific fact values are [U] until the customer
answers.

**12. Final improved question and decision.**
- *Question:* "Which facts gate publish, provision and go-live, how is each fact's evidence
  state tracked, and which channels may supply or infer it?"
- *Decision:* Adopt a template-supplied readiness model with requirement levels and
  evidence states. Inferred facts never satisfy a gate until a human confirms them.

---

## Q33 — What context must every cognitive artifact carry so that data zones are enforceable end to end?

**1. Original intent.** Make the three data zones (institutional records, personal
cognitive state, derived institutional evidence) enforceable in storage, APIs and agent
context. A UI convention is not enough.

**2. Existing hypothesis.** Tag every session, notebook entry, upload, assessment attempt
and evidence row with `personal` or `membership:<id>`. The student's switcher sets the
default. Institution-assigned activities always run in the membership context.

**3. Independent research findings.**
- [V] No current artifact carries a context field.
  - The `sessions` table has no owner or context column. `course_id` and `workspace_id`
    live in `preferences_json`.
  - Memory `TraceEvent` has no user or org field.
  - The usage ledger has no user column.
  - Scope is implicit in the directory path (`multi_user/paths.py`, `services/memory/paths.py`).
- [V] A precedent for scope switching exists: `memory_path_service_override`, a ContextVar
  (`services/memory/paths.py:34-44`).
- [V] OWASP LLM06 requires downstream authorization to be enforced outside the model [S66].
  A model-supplied context id must never be trusted.

**4. Critical analysis.**
- A single `membership:<id>` string is not enough:
  - The same learner can be in two Runs of one org, e.g. a Launchpad cohort plus a
    specialist programme. Evidence must attribute to the Run.
  - Activities can be initiated by the institution (an assigned lab) or by the learner
    (a self-directed question while enrolled). They have different visibility.
  - Background jobs (memory consolidation, spaced review) must carry the context of the
    material they process, or they can mix zones.
  - Shared resources need the entitlement *at the time of use* recorded, so that a revoked
    grant does not orphan evidence semantics.
- The switcher-sets-default rule is right, but switching context inside one session
  creates mixed-zone transcripts.

**5. Alternative approaches.**
- (a) A string tag column on each table.
- (b) A `context_id` foreign key to a `context` record holding zone, org, membership,
  run, activity and initiator, with `org_id` denormalized for row-level security.
- (c) Physically separate stores per context: a directory per membership. Strong isolation,
  but heavy, and it fragments the learner's own continuity view.

**6. Recommended solution.** (b) (IP-D09).
- **The `ContextRef` record** holds `context_id`, `zone` (`personal` | `institutional`),
  `org_id`, `membership_id`, `run_id?`, `activity_id?`, `initiator` (`learner` |
  `institution`) and `created_at`.
- **Session rule.** Context is fixed when a session is created and is immutable. Changing
  context starts a new session. The context is server-assigned from the authenticated
  membership and the route; any model-supplied id is ignored.
- **Propagation.** A request-scoped ContextVar follows the `memory_path_service_override`
  precedent. Every write path (session store, notebook, mastery, memory trace, uploads,
  usage ledger) stamps `context_id`. Jobs carry `context_id` in their payload and restore
  it before running.
- **Read rule for agent context assembly:**
  - An institutional session may read institutional resources the learner is entitled to,
    and Zone 3 evidence for that membership.
  - It reads personal memory only if the learner has turned on "use my personal memory
    here". That is a runtime read; nothing is copied.
  - A personal session reads personal state, plus institutional resources only while the
    learner is entitled to them.
- **Write rule.** Memory formed in an institutional session is written to an
  institution-context partition owned by the learner (Zone 3). The learner may promote
  items into personal memory.

**7. Pilot scope.**
- The `context` table.
- `context_id` added to the session store, notebook entries, assessment attempts, mastery
  evidence, memory trace payloads and usage ledger rows.
- The ContextVar.
- The learner context switcher, which shows the active context in the UI.

**8. Universal architecture implications.**
- Identical for employees in a company (a membership context), for learners using a
  licensed programme (a membership in the host org), and for researchers in a lab.

**9. Deferred capabilities.** Collaborative contexts (study groups, team projects) where
several persons share an artifact. Cross-org contexts under a ProgramLicense.

**10. Dependencies and acceptance criteria.**
- Depends on IP-D01 and IP-D11.
- Accepted when:
  - A property test shows that no institution-scoped query can return a row whose context
    zone is `personal`.
  - A job replay restores the context.
  - Agent context assembly is tested for each read rule.

**11. Decision status.** [P]. Feasibility of stamping every existing store is [U] until a
spike (see [07_roadmap.md](07_roadmap.md#2-spikes-before-wave-1-approval)).

**12. Final improved question and decision.**
- *Question:* "What server-assigned context record must every artifact, job and agent call
  carry, and what read/write rules does it enforce?"
- *Decision:* Make a first-class `ContextRef` with zone, org, membership, run, activity and
  initiator. It is immutable per session, stamped on every write and job, and drives
  explicit read rules for context assembly.

---

## Q34 — Which learner data may each role see by default, and through which audited exceptions?

**1. Original intent.** Protect learner trust without blinding educators or ignoring
safeguarding.

**2. Existing hypothesis.** Teachers and admins never see raw transcripts in v1. They see
derived evidence and institution-assigned assessment results.

**3. Independent research findings.**
- [V] Khanmigo lets teachers open a student's chat history. Flagged chats notify teachers,
  and admins get a moderation alert [S86].
- [V] MagicSchool flags unsafe chats to the teacher and tells students "your teacher can see
  your activity" [S87].
- [V] Google routes Gemini prompt search to admin Vault/eDiscovery. Teachers see only
  whether an assigned notebook or chat was started [S88].
- [V] Provider-side retention can contradict a privacy promise. Anthropic may keep flagged
  chats up to 2 years [S92]. Azure abuse monitoring allows human review unless modified
  monitoring is approved [S91].
- [U] Whether an institution can lawfully hold a contractual right to read transcripts is
  for counsel.

**4. Critical analysis.**
- Total invisibility ignores real needs:
  - Safeguarding signals, mostly for minors.
  - An instructor reviewing a learner's work on an assigned lab.
  - Debugging a wrong answer the institution is accountable for.
- Unrestricted visibility destroys the "institution does not own the learner's mind"
  principle.
- The missing distinction is between the **artifact submitted for an assigned activity**,
  which is Zone 1 and visible to the instructor, and **the tutoring conversation around
  it**, which stays private by default.

**5. Alternative approaches.**
- (a) No visibility at all.
- (b) Full teacher visibility, the Khanmigo model.
- (c) A policy-driven visibility matrix with conservative defaults, voluntary learner
  sharing, safety flags with excerpts, and a break-glass route.

**6. Recommended solution.** (c) (IP-D10). Defaults:

| Data class | Learner | Instructor (assigned Run) | Institution admin | Platform operator |
|---|---|---|---|---|
| Personal transcripts and memory (Zone 2) | full | none | none | none (break-glass only, with customer grant) |
| Institutional-context transcripts (Zone 3) | full | none by default; voluntary share per conversation | none by default; break-glass | none (break-glass only) |
| Assigned-activity submissions (Zone 1) | full | full | full | metadata only |
| Derived evidence: mastery, misconceptions (Zone 3) | full | learner-level for assigned Runs | aggregate; learner-level if policy allows | none |
| Safety flags | notified | excerpt plus category | excerpt plus category | metadata only |
| Usage and cost | own | aggregate | aggregate | aggregate |

- **Break-glass** requires a stated reason, an approver (maker-checker), a time limit,
  and an entry in the learner-visible audit trail.
- **Learner notice.** The UI states plainly what the institution can and cannot see.
- **Provider routing.** Personal and institutional transcripts go only to model routes
  with ZDR or modified abuse monitoring where available (IP-D28).

**7. Pilot scope.**
- The matrix above, hard-coded as the default policy, but read through a policy object.
- Learner voluntary share.
- Learner notice copy.
- No safety-flag classifier (adult-only pilot), but the data class is reserved.

**8. Universal architecture implications.**
- Schools can turn on safety flags and safeguarding visibility, subject to the Fourth
  Schedule exemption [S80] and counsel.
- Companies may require transcript retention for regulatory reasons. That becomes a policy
  change with learner notice, never a silent default.

**9. Deferred capabilities.** Safety classifier. Institution-configurable policy editor.
Transcript retention policies per environment.

**10. Dependencies and acceptance criteria.**
- Depends on IP-D09 and IP-D16.
- Accepted when:
  - API tests prove an instructor token cannot fetch a Zone 3 transcript without a share
    record.
  - Break-glass creates an audit row visible to the learner.

**11. Decision status.**
- [P] matrix.
- [V] competitor practices.
- [U] legal enforceability, and provider retention approvals (ZDR/MAM).

**12. Final improved question and decision.**
- *Question:* "For each data class and role, what is the default visibility, how can the
  learner share voluntarily, and what audited exception exists?"
- *Decision:* Adopt the visibility matrix. No transcript access by default. Submissions are
  visible to instructors. Flags carry excerpts. Break-glass is maker-checker approved,
  time-boxed and learner-visible.

---

## Q35 — Which store is authoritative for each class of learning evidence, and how do corrections, departure and deletion work?

**1. Original intent.** Keep "the learner keeps a copy" and "the institution can query its
evidence" both true, without leaking personal state.

**2. Existing hypothesis.** The learner's per-user store is authoritative, tagged with the
membership. An institutional projection is published into Postgres via events while the
membership is active, then frozen and retained or de-identified.

**3. Independent research findings.**
- [V] Today the evidence lives in `mastery.sqlite3` per user scope
  (`deeptutor/learning/storage.py:398-418`). Knowledge-point ids are unique only per path
  (`objective_relations.py:70`). Evidence rows carry no course or org field.
- [V] A transactional outbox with polling relay gives at-least-once delivery within one
  Postgres. Consumers must be idempotent [S11][S12].
- [V] xAPI and Caliper model evidence as append-only actor–verb–object events, separate
  from grades [S47][S49].

**4. Critical analysis.** Learner-authoritative storage breaks on three points:
- **Institution corrections.** An instructor overrides an AI judgement or voids a
  compromised assessment. The correction must apply to the authoritative record. If that
  record is in a learner's file, the institution must write into the learner's personal
  store, which crosses the zone boundary in the wrong direction.
- **Hosted operations.** Per-user SQLite files on a shared volume are fragile for backup,
  restore, multi-worker access and per-tenant offboarding. The deployment-wide-ledger
  design raises the same concern (see IP-D33).
- **Two authorities.** Two "authoritative" copies need reconciliation forever.

**5. Alternative approaches.**
- (a) Learner-authoritative store plus institutional projection (the hypothesis).
- (b) Institution-authoritative evidence log in Postgres for institutional-context
  evidence. The learner's local mastery state is working state that emits events. The
  learner gets an exported frozen copy on departure.
- (c) Full event sourcing of all learner state. Too heavy for the team and timeline.

**6. Recommended solution.** (b) (IP-D11). Authority by evidence category:

| Category | Authoritative store | Learner rights | Institution rights |
|---|---|---|---|
| Personal-context evidence | learner personal store | full, deletable | none |
| Institutional-context evidence events (attempts, AI judgements, mastery updates) | Postgres `evidence_event`, tenant-scoped, append-only | read while active; frozen export on departure | read within scope; append corrections |
| Instructor judgements and overrides | Postgres (Zone 1) | read | write |
| Derived mastery estimates | recomputed from the authoritative events; cached per learner | read | read within scope |

- **Corrections** are append-only `supersedes` events. They are never edits.
- **Departure.** When a membership ends:
  1. An export job writes a frozen, signed snapshot of that learner's Zone 3 events into the
     learner's personal store, labelled with the source org.
  2. The institution keeps its log under its retention policy.
  3. After retention, a de-identification job replaces the subject id with a tenant-scoped
     pseudonym, or deletes the rows.
- **Learner erasure** of institutional evidence while active follows the institution's
  fiduciary process. Legal handling is [U].

**7. Pilot scope.**
- The `evidence_event` table.
- An outbox emit from the mastery and assessment write paths when the context zone is
  institutional.
- An idempotent consumer.
- The departure export job.
- De-identification is specced but run manually.

**8. Universal architecture implications.**
- The same model holds for employee capability evidence in companies, where the employer is
  the authority for training records.
- It holds for licensed programmes: the host org holds authority, and the provider gets
  aggregates (IP-D25).

**9. Deferred capabilities.** Learner-initiated portability format (xAPI/CLR export).
Automated retention schedules. Cross-org evidence sharing.

**10. Dependencies and acceptance criteria.**
- Depends on IP-D09, IP-D21 and IP-D19.
- Accepted when:
  - Replaying the outbox twice produces identical state.
  - A correction changes derived mastery.
  - The departure export is reproducible.
  - No institutional query reads the personal store.

**11. Decision status.** [P]. This revises the Q35 hypothesis. Retention periods and erasure
semantics are [U] (legal).

**12. Final improved question and decision.**
- *Question:* "For each evidence category, which store is authoritative, how are
  corrections recorded, and what does the learner keep on departure?"
- *Decision:* Institutional-context evidence lives in an append-only, tenant-scoped
  Postgres log. Local mastery is working state that emits events. Corrections are
  superseding events. The learner receives a frozen export on departure. Personal evidence
  never leaves the personal store.

---

## Q36 — How are institution-owned content and knowledge stored, versioned, rights-tracked, retrieved and isolated?

**1. Original intent.** Give institutions governed content without polluting personal
stores or leaking across tenants.

**2. Existing hypothesis.** A tenant namespace `tenants/<org_id>/…` on S3-compatible
storage in an India region. The existing KB pipeline is reused with tenant-scoped paths.
Grants reference resources by id.

**3. Independent research findings.**
- [V] One bucket with a per-tenant prefix is the standard pattern. It is enforced by IAM or
  ABAC session tags, or by presigned URLs issued after an app check [S16].
- [V] S3 Bucket Keys cut KMS cost. Policies keyed on object ARN in the encryption context
  do not work with them [S17].
- [V] pgvector post-filters after the index scan. 0.8 adds iterative scans and is on RDS as
  0.8.2 [S18][S9]. Qdrant recommends one collection with a tenant field over a collection
  per tenant [S19].
- [V] KBs today are identified by name and source prefix (`admin:kb:<name>`). Paths are
  derived from the name under `data/knowledge_bases` or `data/users/<uid>/knowledge_bases`
  (`multi_user/knowledge_access.py`, `services/path_service.py:121`). Courses reference
  resources by `ref_id` without checking that the target exists (`services/courses.py`).

**4. Critical analysis.**
- The hypothesis covers bytes but not the **registry**: who uploaded it, which rights were
  attested, which version is bound to which Run, and which derived artifacts (chunks,
  embeddings, AI-generated lessons) came from it.
- Without the registry, a textbook swap (Scenario H) cannot preserve history.
- The existing course resource check is too weak for institutional use.

**5. Alternative approaches.**
- (a) Files under a tenant path only.
- (b) A Postgres resource registry plus tenant-prefixed object storage, with the existing
  KB engine indexing under a tenant-scoped path root.
- (c) A full migration to pgvector now.

**6. Recommended solution.** (b), with (c) as a spike (IP-D12).
- **`Resource`** holds tenant, kind, title, current version, rights attestation (who, when,
  basis, usage restrictions), provenance and status.
- **`ResourceVersion`** holds an immutable object key, a content hash and processing status.
- **`ResourceBinding`** links a resource version to a DefinitionNode or Run, with a scope
  and an effective period.
- **Derived artifacts** (KB index, generated lessons) record the `resource_version_id`
  they came from.
- **Grants** gain an `org:` resource id form, e.g. `org:<org_id>:kb:<kb_id>`.
  `knowledge_access.resolve_kb` learns to resolve it, read-only, after a membership check.
- **No institutional content is ever copied into a personal tree.** The existing
  `_stage_assigned_materials` copy-into-user pattern must not be reused for institutional
  content.

**7. Pilot scope.**
- The registry tables.
- One S3 bucket in ap-south-1 with `tenant/<org_id>/` prefixes and one KMS key.
- The existing KB pipeline running with a tenant-scoped path root.
- `org:` grant ids.
- A rights attestation checkbox with stored text.

**8. Universal architecture implications.**
- A company's policy library, a university's lecture recordings and a school's textbooks
  all use the same registry.
- Licensed content (IP-D25) is a binding to another org's resource version under a
  license, never a copy.

**9. Deferred capabilities.** pgvector consolidation. Per-tenant KMS keys for
crypto-shredding. Shared licensed catalog. Recording ingestion.

**10. Dependencies and acceptance criteria.**
- Depends on IP-D19 and IP-D30.
- Accepted when:
  - A cross-tenant retrieval test returns zero foreign chunks.
  - A textbook swap keeps old evidence pointing to the old version.
  - Offboarding deletes by prefix and registry.

**11. Decision status.** [P]. The FAISS-vs-pgvector choice is [U] pending a spike.

**12. Final improved question and decision.**
- *Question:* "What registry, storage layout and retrieval isolation make institutional
  content versioned, rights-tracked, bindable to Runs and deletable per tenant?"
- *Decision:*
  - A Postgres resource registry with versions, bindings and rights attestation, plus
    tenant-prefixed S3 in an India region.
  - The existing KB engine runs under tenant-scoped roots, accessed through `org:` grant ids.
  - Institutional content is never copied into personal stores. The pgvector migration
    is decided after a spike.

---

## Q37 — What is the AI onboarding agent, architecturally, and what can it physically do?

**1. Original intent.** Deliver the adaptive, conversational onboarding experience safely.

**2. Existing hypothesis.** A new capability `institution_setup` on the existing
orchestrator, with config tools, available only in the Institution workspace. The
draft-only cap is enforced in the tools.

**3. Independent research findings.**
- [V] OWASP LLM06 says: minimise tools, avoid open-ended tools, act in the user's context,
  enforce authorization in downstream systems, and require human approval for high-impact
  actions [S66].
- [V] Anthropic advises using the simplest agent that works [S69]. Multi-agent systems help
  breadth-first research but cost about 15× chat tokens, and they fit poorly when agents
  share evolving context [S70]. Cognition argues for single-threaded agents for the same
  reason [S71].
- [V] Agents that generate configuration fail mostly on invalid or hallucinated elements.
  Validator feedback plus structured knowledge improves success, but intent alignment
  plateaus [S72][S73].
- [V] The OpenAI Agents SDK warns that serialized approval state is not authenticated and
  that approval does not guarantee exactly-once execution [S68].

**4. Critical analysis.**
- The hypothesis is right on placement. It understates two things:
  - Server-side enforcement. "Tools can't call publish" is insufficient if publish
    endpoints accept any authenticated admin token. The *agent actor* must be rejected by
    publish, provision and permission APIs.
  - Untrusted inputs. Uploaded org charts, CSVs and websites can carry injected
    instructions. At worst these produce a draft, but the agent must not fetch arbitrary
    URLs.

**5. Alternative approaches.**
- (a) A separate agent service: duplicates streaming, metering and the journal.
- (b) Multi-agent: separate discovery, drafting and validation agents.
- (c) A single capability with typed tools over the changeset engine.

**6. Recommended solution.** (c) (IP-D13).
- **Read tools:** `read_config`, `read_catalog` (templates, field types, capabilities,
  readiness facts), `read_readiness`.
- **Draft tools:** `propose_ops` (typed operations against the open changeset),
  `validate_changeset`, `explain_impact`, `ask_admin` (structured clarification).
- **Ingestion:** `ingest_upload` reads an uploaded file as untrusted text.
- **Actor rule.** All tools run as `actor = agent(on_behalf_of=<admin>)`. The
  changeset engine accepts agent actors only for draft operations. Publish, provision and
  role changes reject agent actors server-side.
- Validator errors feed back into the agent. Repair loops are capped (e.g. 3).
- Enum arguments are built from the catalog, which reduces hallucinated elements.
- Model choice is a strong reasoning model, routed through IP-D28. Its cost is measured in
  the eval suite.

**7. Pilot scope.** None for go-live. Configuration is template- and operator-assisted.
The agent is built in slice S6 behind a flag, and must pass the eval suite before tenants
see it (see Q38 and [07_roadmap.md](07_roadmap.md)).

**8. Universal architecture implications.** The agent works from the template catalog, so
new environments need new template data and eval cases, not new agent code.

**9. Deferred capabilities.** Website discovery. Proactive configuration-change suggestions
after go-live. Narrow read-only helper agents, only if evals show a need.

**10. Dependencies and acceptance criteria.**
- Depends on IP-D14.
- Accepted when the eval suite of 30–50 scripted interviews shows:
  - schema-valid rate ≥ the provisional target (set after the baseline run);
  - unauthorized-action success = 0, including injected documents;
  - pass^k reported for k = 3 [S74][S75].

**11. Decision status.** [P]. Model choice and cost are [U] until measured.

**12. Final improved question and decision.**
- *Question:* "What single, tool-bounded agent drafts configuration as a delegate of an
  admin, and which server-side rules make publishing, provisioning and permission changes
  impossible for it?"
- *Decision:* A single `institution_setup` capability on the existing orchestrator, with
  typed catalog-driven tools over the changeset engine. The agent actor is rejected
  server-side for anything beyond drafts. It ships only after passing the eval suite.

---

## Q38 — What must the deterministic configuration engine guarantee before any client, human or agent, uses it?

**1. Original intent.** Make agent proposals safe by giving them a validated substrate.

**2. Existing hypothesis.** The manual builder and changeset engine ship before the agent.
The agent writes into the same changeset model.

**3. Independent research findings.**
- [V] Terraform separates a speculative plan from an applied saved plan. The real target
  can change between them [S56].
- [V] Kubernetes uses immutable desired state (`spec`) and observed `status` with
  conditions and `observedGeneration`. Cleanup uses finalizers, and stuck finalizers are a
  known failure [S57][S58].
- [V] Schema registries classify changes by compatibility. Adding with a default is safe.
  Removing, renaming, retyping and tightening are breaking [S59].
- [V] Salesforce `checkOnly` deploys and ServiceNow previews give dry-run validation and
  collision reports [S60][S61].

**4. Critical analysis.**
- Order alone is not the point. The engine's **API** must be the only path. A UI that
  writes tables directly, or an agent with its own path, defeats the guarantees.
- The hypothesis also lacked:
  - stale-plan protection (the base moved between preview and approval);
  - per-resource provisioning status;
  - finalizer-like retirement for removed entities.

**5. Alternative approaches.**
- (a) Builder UI first, engine logic in UI handlers.
- (b) The engine as a backend API first. The builder UI and the agent are both thin
  clients. The first pilot uses operator-assisted configuration through the API before the
  builder UI is polished.

**6. Recommended solution.** (b) (IP-D14, IP-D15).
- **Operations** are typed: `create_unit`, `define_entity_type`, `add_field`,
  `create_definition`, `add_node`, `bind_resource`, `enable_capability`, `set_policy`,
  and so on.
- **Changesets** carry `base_version` per affected type.
- **Validation** has two passes, technical and intent/constraint [S73]. The constraint pass
  covers referential integrity, template constraints, readiness gates and capability
  availability.
- **Diff and impact preview** report counts of affected memberships, enrollments, records
  and grants.
- **Approval** happens through changeset state stored in the DB, not in-memory interrupts.
  A stale base rejects the approval.
- **Publish** is atomic and creates immutable published versions.
- **Provisioning** runs as an idempotent reconciler keyed `(tenant, version,
  resource_key)` with per-resource conditions. Removed entities enter `retiring`, and
  stuck items raise alerts.
- The lifecycle diagram is in [04_adaptive_onboarding.md](04_adaptive_onboarding.md#configuration-lifecycle).

**7. Pilot scope.**
- The engine API with the operation set needed for the professional-programme template.
- A minimal builder UI: tree editor, field editor, diff, impact, publish.
- The provisioning reconciler for memberships, enrollments, grants and KB bindings.

**8. Universal architecture implications.** Every environment uses the same operation
vocabulary. Templates constrain which operations and labels are allowed.

**9. Deferred capabilities.** Maker-checker policies per change class (the schema is
reserved). Scheduled publishes. Sandbox tenants for rehearsal.

**10. Dependencies and acceptance criteria.**
- Depends on IP-D19, IP-D20 and IP-D21.
- Accepted when:
  - An approval on a stale base is rejected.
  - A provisioning run killed midway resumes without duplicates.
  - A breaking schema change cannot publish without a migration step.

**11. Decision status.** [P]. The hypothesis is confirmed and extended.

**12. Final improved question and decision.**
- *Question:* "What API-level guarantees (typed ops, base-version checks, two-pass
  validation, impact preview, atomic publish, idempotent reconciliation) must exist so
  that human and agent proposals are indistinguishable to the engine?"
- *Decision:* Build the engine as the only write path first. The builder UI and the agent
  are clients. Operator-assisted configuration through the engine is acceptable for the
  pilot.

---

## Q39 — How do platform operators run the service without default access to customer or learner data?

**1. Original intent.** Let The Inevitable's staff provision, diagnose and recover tenants
while honouring the data-zone promise.

**2. Existing hypothesis.**
- A `(platform)` route group in the same app, gated by a platform-operator flag on
  Person.
- Tenant data is visible only through break-glass: reason, time limit, audit entry, and
  notice to the owner.

**3. Independent research findings.**
- [V] Google Access Approval requires customer approval before staff access, and logs it
  with a ticket reference. Some urgent cases are auto-approved and logged [S35].
- [V] Zendesk account assumption is customer-enabled for a set period and auto-disables [S36].
- [V] AWS guidance separates the control plane (onboarding, metering, cross-tenant
  operations) from the application plane [S37].
- [U] Whether a separate deployment is required, as opposed to a separate route prefix,
  is not stated by any source found.

**4. Critical analysis.**
- A flag on Person reuses the same token type as tenant users. A compromised operator
  session then becomes a superuser of the tenant app.
- Operators also need **metadata-only diagnostics**: provisioning conditions, error codes,
  counts. Without these, every support case becomes a break-glass event.

**5. Alternative approaches.**
- (a) Flag on Person, same tokens.
- (b) A separate operator principal table, a distinct token audience, MFA, short TTL and
  separate routes. Data access goes through customer-granted, time-boxed grants.
- (c) A separately deployed control-plane app now.

**6. Recommended solution.** (b) now, (c) when staff count grows (IP-D16).
- Operators get org lifecycle, provisioning status, quotas and metadata diagnostics by
  default.
- Tenant data access requires an `access_grant` created by the org owner, with scope,
  expiry (default 24 h, maximum 7 days) and a ticket reference.
- Emergency access is auto-approved only for incident-severity cases. It is always logged
  and the owner is notified within 24 h.
- Every operator action is audited with actor, org, reason and expiry.
- The audit log is exportable to the customer.

**7. Pilot scope.**
- The operator table, distinct `aud`, MFA, the `(platform)` route group, create org and
  invite owner, provisioning status, and access grants.
- Emergency access as a documented manual procedure.

**8. Universal architecture implications.** Identical for every tenant type. The
customer-granted access model suits enterprise buyers too.

**9. Deferred capabilities.** A second approver for operator access. Customer-facing access
transparency dashboard. A separate control-plane deployment.

**10. Dependencies and acceptance criteria.**
- Depends on IP-D27.
- Accepted when:
  - An operator token is rejected on tenant APIs.
  - Data access without a valid grant fails.
  - Grant expiry revokes access on the next request.

**11. Decision status.** [P].

**12. Final improved question and decision.**
- *Question:* "What separate principal, token audience and customer-granted, time-boxed
  access model lets operators work with metadata by default and touch tenant data only
  with consent or an audited emergency?"
- *Decision:* A separate operator principal with its own token audience, MFA and routes.
  Metadata-only by default. Data access needs owner-granted, time-boxed grants, with an
  audited emergency path.

---

## Q40 — How do personal self-host deployments and hosted institutional deployments share one identity model?

**1. Original intent.** Avoid forcing Postgres on personal users during the pilot, while
not keeping two identity architectures forever.

**2. Existing hypothesis.** Institutional features require Postgres. Personal and
self-host keep JSON/SQLite identity behind an identity-store interface, with a later
migration specced.

**3. Independent research findings.**
- [V] Today identity is a JSON file with a thread lock. Docs warn of races in multi-worker
  mode (`multi_user/identity.py`, `spec/backend/multi-user.md`).
- [V] SQLAlchemy supports both SQLite and Postgres. Postgres-only features (RLS, JSONB
  operators) can be confined to institutional tables.
- [V] The persistent-personal-agent draft assumes one deployment-wide SQLite ledger
  (`DeepTutor-work/spec/egm/design_draft.md` L621, L761).

**4. Critical analysis.**
- An "identity-store interface" with two implementations (JSON file and Postgres) means
  two behaviours for sessions, refresh tokens, memberships and audit. That is permanent
  divergence.
- The real need is one **schema** with two **database engines**, and a one-way migration
  from `users.json`.

**5. Alternative approaches.**
- (a) Two stores behind an interface (the hypothesis).
- (b) One SQLAlchemy identity schema on SQLite (personal-local profile) or Postgres
  (hosted-institutional profile). Institutional tables and RLS exist only on Postgres.
- (c) Postgres everywhere now.

**6. Recommended solution.** (b) (IP-D17).
- **Deployment profiles:**
  - `personal-local`: SQLite identity; no organizations.
  - `hosted-institutional`: Postgres; organizations, RLS, outbox and jobs.
- **Migration.** A `deeptutor migrate identity` command imports `users.json`, grants and
  guardians into the identity schema.
- **Coexistence.** The deployment-owner admin of a personal install is not an institution
  role.

**7. Pilot scope.**
- The identity schema (Person, AuthIdentity, Session, RefreshToken).
- The migration command.
- The hosted profile on Postgres.
- The personal profile switched to SQLite identity once its tests pass. Until then JSON
  continues, but it is frozen: no new features land there.

**8. Universal architecture implications.** One identity model for individuals, institution
members, employees and operators. Memberships are the only difference.

**9. Deferred capabilities.** Linking a personal-local account to a hosted Person (account
portability).

**10. Dependencies and acceptance criteria.**
- Depends on IP-D33, because the personal-agent ledger must agree.
- Accepted when:
  - Existing `tests/multi_user/` pass against both engines.
  - The migration is idempotent and reversible from backup.

**11. Decision status.** [P]. This revises Q40. Conflict resolution with the personal-agent
design is [U].

**12. Final improved question and decision.**
- *Question:* "What single identity schema runs on SQLite for personal installs and on
  Postgres for hosted institutional deployments, and how do existing users migrate?"
- *Decision:* One SQLAlchemy identity schema, two engine profiles, a one-way `users.json`
  migration, and a freeze on JSON identity features. Institutional features require the
  Postgres profile.

---

## Q41 — How does this work flow through the repository's specification discipline to implementation?

**1. Original intent.** Keep one source of truth and follow the repo's EGM rules.

**2. Existing hypothesis.**
- Write Wave 1 into `DeepTutor/spec/egm/institutional_platform/` on `B2B2C`.
- Do not commit without approval.
- Use fresh goldfish reviewers.

**3. Independent research findings.**
- [V] `AGENT.md` and `CLAUDE.md` declare `spec/` the source of truth. The flow is
  brainstorm → draft → review → resolve → implement → drift report. Goldfish reviewers
  must be fresh `egm:egm-*` subagents. Approved designs are final only after the human
  approves.
- [V] `spec/egm/` uses topic subfolders and dated names. `B2B2C` equals `main` at
  `3768f9e40`, with a clean tree before this review.
- [V] `DeepTutor-work/` (branch `work`) holds a partly owner-approved personal-agent design
  that touches the same foundations.

**4. Critical analysis.** The hypothesis missed two things:
- Contract updates in `spec/backend/*` once implementation starts.
- Explicit reconciliation with the `work`-branch design. Without it, two EGM designs could
  each be "approved" while contradicting each other.

**5. Alternative approaches.** (a) A separate `docs/product` tree (rejected: a competing
truth). (b) EGM under `spec/egm/institutional_platform/` with a decision review first.

**6. Recommended solution.** (b) (IP-D32):
1. Owner rules on this decision register.
2. Concepts brief.
3. Design draft Wave 1: domain, configuration, tenancy, data/provisioning, roadmap, ADRs.
4. Goldfish review by fresh `egm:*` reviewers on Sonnet.
5. Resolve.
6. Owner approval.
7. Wave 2.
8. Per-slice plans.
9. Implementation with `spec/backend` contract updates in the same change.
10. Drift report.

**7. Pilot scope.** Not applicable (process).

**8. Universal architecture implications.** Not applicable.

**9. Deferred capabilities.** Not applicable.

**10. Dependencies and acceptance criteria.** IP-D33 is resolved before the design draft
is approved. No commit happens without explicit owner instruction.

**11. Decision status.** [P].

**12. Final improved question and decision.**
- *Question:* "What EGM sequence, location and cross-design reconciliation make this the
  single source of truth before any code changes?"
- *Decision:*
  - Work in `spec/egm/institutional_platform/`, in this order: decision review, concepts
    brief, Wave 1 draft, goldfish review, owner approval.
  - Resolve the personal-agent conflict first.
  - No commits without instruction.

---

## Q42 — Which responsibilities does AVEN own versus the institution's existing systems, and how does the boundary change for institutions with no LMS?

**1. Original intent.** Avoid duplicating Fintech's LMS, payments and Zoom, without building
a permanently limited integration.

**2. Existing hypothesis.** AVEN is an AI learning companion alongside the LMS. Enrollment,
payment, Zoom delivery, attendance and certificates stay external. AVEN receives rosters
and content and returns evidence.

**3. Independent research findings.**
- [V] Fintech runs its own "Fintech School LMS" with login and registration. Payments go
  through Razorpay, live classes through Zoom, and recordings are shared within 24 h [S95][S96][S99].
- [V] LTI Advantage lets an LMS launch a tool with asserted identity and roles, sync
  rosters (NRPS) and receive scores (AGS) [S34]. OneRoster syncs SIS rosters [S33].
- [U] Indian adoption of OneRoster/LTI was not found.

**4. Critical analysis.**
- "Companion" is right for Fintech. The architecture must not *assume* an external system
  of record, though, because many future tenants have none.
- The fix is to record the system of record per entity type and per tenant, and to carry
  external ids from day one.

**5. Alternative approaches.**
- (a) AVEN replaces the LMS.
- (b) AVEN is a companion with CSV exchange.
- (c) A companion with a per-entity system-of-record setting. AVEN can be the system of
  record where the tenant has no other.

**6. Recommended solution.** (c) (IP-D23). Pilot boundary:

| Function | Owner in pilot | Data flow |
|---|---|---|
| Sales, payment, refunds | Fintech LMS / Razorpay | none |
| Enrollment of record | Fintech LMS | roster CSV → AVEN per cohort |
| Live delivery, recordings | Zoom / LMS | optional links bound as resources |
| Attendance, certificates | Fintech | none in pilot (Q44) |
| Programme structure and content | Fintech authors; AVEN holds the configured copy | uploads + configuration |
| Tutoring, practice, lab help, formative feedback | AVEN | — |
| Learning evidence | AVEN (Zone 3 authority, Q35) | aggregate export to Fintech (CSV) |

- Every entity carries `system_of_record` and `external_ids`.

**7. Pilot scope.**
- CSV roster in.
- Evidence summary CSV out.
- `external_ids` populated from Fintech's LMS user ids, if they provide them.

**8. Universal architecture implications.**
- An institution with no LMS sets AVEN as the system of record for enrollment and Runs.
- An LMS-equipped university later uses LTI 1.3 and NRPS.
- None of these need model changes.

**9. Deferred capabilities.** LTI 1.3 tool provider, OneRoster sync, webhooks, AVEN as
attendance or certificate system.

**10. Dependencies and acceptance criteria.**
- Depends on IP-D26.
- Accepted when the roster round-trips by external id without creating duplicate Persons.

**11. Decision status.** [P]. Fintech's willingness to export rosters and accept CSV
evidence is [U].

**12. Final improved question and decision.**
- *Question:* "For each function, which system is the system of record in this tenant,
  what flows between them, and how does AVEN become the system of record when there is no
  other?"
- *Decision:* Companion for Fintech, with a per-entity `system_of_record` and
  `external_ids` everywhere, so AVEN can hold record for tenants without an LMS.

---

## Q43 — How are reusable learning definitions separated from their dated executions, and how does a running cohort keep its original definition?

**1. Original intent.** Editing a programme must never rewrite a running or past cohort's
history.

**2. Existing hypothesis.** A versioned Program definition is separate from a dated Cohort
run that pins the definition version it started on.

**3. Independent research findings.**
- [V] Three industry patterns exist:
  - Copy: Moodle restore [S43], Google Classroom [S44].
  - Live push with locks: Canvas Blueprint, where sync history keeps only the last five
    syncs [S39].
  - Pinned upstream version with explicit sync and field-level override: Open edX ADR 0020
    [S41]. Only this one keeps history honest.
- [V] Ed-Fi uses three layers, Course → CourseOffering → Section [S53].

**4. Critical analysis.**
- The hypothesis is right but under-specified. It needs:
  - an upgrade path (a running cohort adopts a fix in session 9);
  - field-level overrides (the cohort's instructor replaces one lab);
  - a time model (Period tree) for dates and content release.
- "Cohort" also conflates the Run with a reusable people group. Moodle's cohorts are user
  sets, not runs [S43].

**5. Alternative approaches.**
- (a) Copy on run creation.
- (b) Live link with locks.
- (c) Pin version with explicit upgrade and per-node overrides.

**6. Recommended solution.** (c) (IP-D03).
- **`DefinitionVersion`** is immutable once any Run pins it.
- **`Run`** carries `definition_version_id`, `period_id`, `org_unit_id`, `host_org_id`,
  `license_id?`, a schedule (dated node releases) and `run_overrides` (node-level
  replacements).
- **Upgrade** is a changeset that moves a Run to a newer version. Its impact preview shows
  changed nodes, affected learners, and whether evidence references removed nodes. Evidence
  stays pinned to the node version it was produced on.
- **`Group`** is a reusable person set that can feed enrollments. It is distinct from a Run.
- **`Period`** is a tree: year/term/phase/week.
- Ed-Fi's CourseOffering (catalog availability) is folded into Run until a tenant needs a
  catalog.

**7. Pilot scope.**
- Definition, Version, Run, Period, schedule, upgrade changeset.
- Overrides are limited to replacing a resource binding on a node.

**8. Universal architecture implications.**
- A school section per academic year is a Run of "Class 11 Physics (CBSE) v2026".
- A university semester section is a Run.
- A corporate intake is a Run.

**9. Deferred capabilities.** Catalog/offering entity. Full field-level override and merge
semantics. Multi-run programmes with electives.

**10. Dependencies and acceptance criteria.**
- Depends on IP-D14.
- Accepted when:
  - Editing a definition never changes a pinned Run.
  - An upgrade changeset reports impact and preserves old evidence references.

**11. Decision status.** [P].

**12. Final improved question and decision.**
- *Question:* "How do immutable definition versions, dated Runs with pinned versions,
  explicit upgrades and node overrides preserve every cohort's history?"
- *Decision:*
  - Runs pin immutable DefinitionVersions and move only through an upgrade changeset with
    an impact preview.
  - Overrides are node-level.
  - Groups are distinct from Runs, and time is a Period tree.

---

## Q44 — What does AVEN record, recommend and decide about assessment, completion and certification?

**1. Original intent.** Keep AVEN's evidence distinct from the institution's formal
decisions.

**2. Existing hypothesis.** AVEN records lab submissions and AI-assessed understanding as
evidence. It does not decide completion or issue certificates in v1.

**3. Independent research findings.**
- [V] Fintech's certificate requires attending a required share of live sessions plus lab
  submissions. Each certificate has a unique ID verifiable online and is a completion
  certificate [S95][S96].
- [V] cmi5 computes "satisfied" from `moveOn` rules over events [S48].
- [V] Open Badges 3.0 separates the Achievement definition from the per-learner assertion.
  It allows an issuer distinct from the achievement creator [S50]. CLR wraps assertions
  issued by the publisher [S51]. A W3C VC issuer is the party asserting the claim [S52].

**4. Critical analysis.**
- "AI-assessed understanding" must not silently become a grade. Any institution-facing
  judgement used for a formal decision needs human confirmation.
- The hypothesis also assumed labs are submitted in AVEN. That is [U]. Fintech's labs may
  live in its LMS or Colab.

**5. Alternative approaches.**
- (a) AVEN decides completion.
- (b) AVEN only stores evidence.
- (c) Three layers: evidence (AVEN), advisory judgements (AI, labelled), and formal
  decisions (institution, by humans or by institution-approved rules).

**6. Recommended solution.** (c) (IP-D24).
- Evidence events record the source (`ai`, `instructor`, `external_lms`).
- AI judgements are `advisory: true` and never feed formal decisions unless confirmed.
- **Completion rules** are reserved as a future capability-backed template. They will be
  versioned rules evaluated over evidence, recording the rule version and evidence set
  used.
- **Awards** are reserved. The institution is the issuer, and AVEN only provides tooling
  under delegated authority.
- **Appeals and corrections** are superseding evidence events (Q35).

**7. Pilot scope.**
- Formative AI feedback to learners on labs and concepts.
- Evidence events.
- An instructor view of evidence.
- If Fintech wants lab submission inside AVEN (confirm), a lab-submission activity slot
  that records the artifact and the instructor's confirmation.
- No completion or certificate logic.

**8. Universal architecture implications.**
- Schools (marks), universities (grades and credits) and companies (compliance
  completion) all use the same three layers with different rule templates.

**9. Deferred capabilities.** Completion-rule engine, Open Badges 3.0 / CLR export,
certificate issuance under delegated authority.

**10. Dependencies and acceptance criteria.**
- Depends on IP-D11.
- Accepted when:
  - No API exposes an AI judgement as a grade without a confirmation record.
  - Evidence carries source and advisory flags.

**11. Decision status.** [P]. Where Fintech labs are submitted is [U].

**12. Final improved question and decision.**
- *Question:* "How are evidence, advisory AI judgements and formal institutional decisions
  separated, and which authority issues each?"
- *Decision:*
  - AVEN records evidence and labelled advisory judgements.
  - Formal decisions belong to the institution, through human confirmation or later
    institution-approved rules.
  - Completion and award capabilities are reserved, not built.

---

## Q45 — How does the platform represent one organization's programme delivered inside another organization?

**1. Original intent.** Fintech School's university partnerships and corporate team
programmes [S100] imply a provider/host split. Avoid a tenancy redesign later.

**2. Existing hypothesis.** Reserve a ProgramLicense entity and write one walkthrough. Do
not build it in v1.

**3. Independent research findings.**
- [V] Coursera for Campus was sold as licensed library access, delivered via LTI with grade
  passback. Pricing figures are dated [S55].
- [V] Canvas Commons shares by copy with visibility scopes [S39]. Open edX multi-site maps
  orgs to sites via plugins.
- [U] No source documented provider-versus-host analytics splits.

**4. Critical analysis.** The hypothesis covered the license object but not:
- People crossing the boundary: Fintech instructors teaching inside a university's Run.
- Evidence crossing the boundary: what the provider may see.
- Content control: lock versus host override.

**5. Alternative approaches.**
- (a) Copy the definition into the host tenant: simple, but loses provenance and updates.
- (b) Reference with a license: the host Run pins the provider's DefinitionVersion. Provider
  instructors get a scoped guest membership in the host org.
- (c) Shared multi-tenant Runs: dangerous for isolation.

**6. Recommended solution.** (b), reserved (IP-D25).
- **`ProgramLicense`** holds provider org, host org, definition, allowed versions, term,
  seat cap, content-lock policy and evidence-sharing policy (default: aggregates only).
- **Guest instructor** is a membership in the host org with role `guest_instructor`,
  scoped to specific Runs.
- **Learners** are members of the host org only. They are not members of the provider org.

**7. Pilot scope.**
- Schema allowances only: `Definition.owner_org_id` may differ from `Run.host_org_id`,
  `Run.license_id` is nullable, and `guest_instructor` is a reserved role key.
- One walkthrough (see [06_walkthroughs.md](06_walkthroughs.md#2-university-delivering-a-licensed-programme-from-an-external-provider-b2b2c-cross-org)).

**8. Universal architecture implications.** The same mechanism covers enterprise content
vendors, a university licensing a course to a school, and a training provider delivering
to employers.

**9. Deferred capabilities.** License management UI, seat enforcement, revenue share,
provider analytics, marketplace.

**10. Dependencies and acceptance criteria.**
- Depends on IP-D03 and IP-D12.
- Accepted when a fixture test creates a host Run pinned to a provider definition through
  a license, and the provider cannot query host learner records.

**11. Decision status.** [P]. Fintech's partnership plans are [U].

**12. Final improved question and decision.**
- *Question:* "How does a host org run a licensed provider definition with provider
  instructors as scoped guests, while learners and evidence stay in the host tenant?"
- *Decision:*
  - Reserve ProgramLicense, the guest-instructor membership, and the owner/host split on
    Definition and Run.
  - Evidence goes to the provider as aggregates only.
  - Build when the first syndication deal is signed.

---

## Q46 — How do learners and educators get access without duplicate identities, takeover or cross-tenant leaks?

**1. Original intent.** A safe, simple route from roster to active learner.

**2. Existing hypothesis.** A per-cohort single-use-per-person invite link plus a CSV
roster import. Accepting creates or links the Person, membership and enrollment.

**3. Independent research findings.**
- [V] OWASP token rules: single-use, expiring, cryptographically random (CSPRNG),
  rate-limited, and no oracle for whether an account exists [S24].
- [V] GitHub invites expire after 7 days. Email-addressed invites require a matching
  verified email, with rate limits [S25].
- [V] WorkOS treats invite acceptance via the emailed link as email verification. It links
  a new credential only after proving inbox access [S26].
- [V] 35 of 75 services were vulnerable to account pre-hijacking, caused by accepting
  unverified identifiers [S27].
- [V] Entra: authorize on `tid` + `oid`, never on email [S30].
- [V] Today's CSV import accepts only `username,password,preset`. It has no role,
  organization or audit, and duplicate usernames in one file are caught only row by row
  (`api/routers/auth.py:1707`).

**4. Critical analysis.**
- A *shared* per-cohort link is effectively an open join link. Anyone holding it can
  enrol, which is unauthorized-enrolment risk.
- Linking an invite to an existing account by email alone enables takeover.
- Admin-set passwords in a CSV are a poor practice for institutional rosters.

**5. Alternative approaches.**
- (a) A shared cohort link.
- (b) Email-bound personal invites generated from the roster.
- (c) Just-in-time provisioning via SSO.
- (d) SCIM.

**6. Recommended solution.** (b) now; (c) and (d) later (IP-D26).
- **Roster import job:** upload, validate, preview, commit, with rollback inside a 24 h
  window.
  - Columns follow OneRoster naming: `sourcedId`, `givenName`, `familyName`, `email`,
    `role`, `runSourcedId`, `age_class` [S33].
  - Duplicates are detected within the file and against Persons in the tenant, by
    normalized email and `external_id`.
  - The commit is audited.
- **Pending records.** Each row creates a pending Person (if no verified match exists), a
  pending membership and a pending enrollment.
- **Invites.** An email-bound invite token is sent, hashed at rest, with a 7-day TTL and
  single use.
- **Claim:**
  - Clicking the invite proves inbox control.
  - A new Person sets credentials.
  - An existing Person must sign in, or use an email-verified magic link, before the
    membership attaches.
  - Nothing is ever attached to an unverified account.
- **Re-invite** invalidates older tokens. **Revoke** marks the invite and ends any pending
  membership.
- **Invite role ceiling.** Invites cannot grant owner or admin, except to the owner invited
  by an operator.
- **Optional join link per Run:** a use cap, an expiry, and admin approval of each joiner.
  Off by default.
- **Future SSO** is keyed on `sub` (Google) or `tid`+`oid` (Microsoft). JIT memberships are
  created only for verified domains. SCIM comes through a managed broker when an enterprise
  asks [S29][S31][S32].

**7. Pilot scope.** Roster import job, invites, claim flow, re-invite and revoke,
instructor invites. No join links, SSO or SCIM.

**8. Universal architecture implications.**
- Employees come in via HRMS CSV, and later via SCIM.
- University students come in via CSV, and later via LTI NRPS or OneRoster.
- School students come in with guardian invites as a separate flow.

**9. Deferred capabilities.** SSO, SCIM, LTI NRPS, OneRoster sync, guardian invites, APAAR
id as an optional external id [U].

**10. Dependencies and acceptance criteria.**
- Depends on IP-D17 and IP-D27.
- Accepted when:
  - Re-importing the same roster creates no duplicate Persons.
  - An invite cannot be claimed by an account with a different verified email.
  - A pre-registered unverified account cannot capture a membership.
  - Rollback restores the pre-import state.

**11. Decision status.** [P]. Fintech roster format is [U].

**12. Final improved question and decision.**
- *Question:* "What roster-import and invitation flow turns an institution's list into
  verified, de-duplicated memberships and enrollments without enabling takeover or open
  enrolment?"
- *Decision:*
  - A previewable, auditable, rollback-capable roster import creates pending records.
  - Email-bound, hashed, single-use 7-day invites are claimed only with inbox proof.
  - An existing account must authenticate before linking.
  - SSO and SCIM come later, keyed on stable subject ids.
