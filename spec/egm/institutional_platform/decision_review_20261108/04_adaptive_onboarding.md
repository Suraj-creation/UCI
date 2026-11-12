# Deliverable E — Adaptive Onboarding Architecture

Status: [P]. The design principle: **the experience is personalised, while the
infrastructure stays standardised.** Every adaptive behaviour resolves to typed operations
in one deterministic changeset engine (IP-D14). No AI output reaches live configuration
without validation and human publication.

## 1. Components

```mermaid
flowchart LR
    subgraph Surfaces
      OC[Operator console<br/>create org, invite owner]
      ST[Onboarding studio<br/>Institution sidebar entry]
      AG[institution_setup agent<br/>slice S6]
    end
    subgraph Engine["Changeset engine (only write path)"]
      CAT[Catalog<br/>templates, field types,<br/>capabilities, readiness facts]
      CS[Changeset store<br/>typed ops + base versions]
      VAL[Validator<br/>technical + constraint]
      IMP[Diff + impact preview]
      PUB[Atomic publish]
    end
    subgraph Provisioning
      REC[Reconciler<br/>idempotent per resource key]
      COND[Resource conditions]
    end
    subgraph Platform
      ID[Identity + memberships]
      GR[Grant compiler]
      KB[KB / content pipeline]
      NAV[Navigation + views]
    end
    OC --> CS
    ST --> CS
    AG -- draft ops only --> CS
    CAT --> VAL
    CS --> VAL --> IMP --> PUB --> REC
    REC --> ID & GR & KB & NAV
    REC --> COND --> ST
```

## 2. End-to-end journey

```mermaid
sequenceDiagram
    actor Op as Platform operator
    actor Owner as Institution owner/admin
    participant Studio as Onboarding studio
    participant Agent as institution_setup (later)
    participant Engine as Changeset engine
    participant Rec as Reconciler
    Op->>Engine: create Organization (category, region) + invite owner
    Engine-->>Owner: email-bound invite (7-day, single use)
    Owner->>Studio: claim invite, open Institution entry
    Studio->>Engine: start changeset from template (e.g. professional programme vN)
    Note over Studio,Agent: Discovery: readiness facts filled by form, upload, or conversation
    Agent->>Engine: propose_ops (draft only, actor=agent on behalf of owner)
    Engine-->>Agent: validation errors (capped repair loop)
    Owner->>Studio: edit structure, fields, bindings in builder
    Studio->>Engine: validate
    Engine-->>Studio: diff + impact ("creates 1 Run, 15 nodes, 0 learners affected")
    Owner->>Engine: approve + publish (human only)
    Engine->>Rec: published version N
    Rec-->>Studio: per-resource conditions (Ready / Failed + reason)
    Owner->>Studio: import roster CSV -> preview -> commit
    Rec-->>Owner: invites sent, memberships pending
```

## 3. Discovery

### Readiness model

Each environment template supplies a catalog of **readiness facts** (IP-D08).

| Field | Values |
|---|---|
| `requirement` | `publish` · `provision` · `go_live` · `optional` |
| `state` | `unknown` · `inferred` · `stated` · `confirmed` |
| `source` | `form` · `conversation` · `upload` · `operator` · `integration` |
| `evidence` | pointer to the message, file, or form entry |

- **Gate rules.** Publish, provision and go-live each refuse while any mandatory fact for
  that gate is not `stated` or `confirmed`. An `inferred` fact never satisfies a gate on
  its own. The refusal names the fact and who can supply it.

**Universal facts.** These are contributed by L1 and apply to every template.

| Fact | Gate |
|---|---|
| Organization legal and display name, category, country/region | publish |
| Data region and system-of-record choices per entity | publish |
| Owner and admins identified | publish |
| Learner age policy (adult-only / mixed / minors) | publish |
| Approximate learner and educator counts | provision |
| Content rights attestation for every uploaded resource | provision |
| Roster source and identifier scheme (email, external id) | provision |
| Contract/DPA signed, notices reviewed, LLM route approvals (IP-D28) | go_live |
| Pilot success criteria agreed | go_live |

Template-specific facts appear only when relevant. Irrelevant questions never surface:
- **Professional programme**: programme structure, cohort cadence, delivery tools,
  assessment artifacts, certificate authority.
- **K-12**: boards, grades, sections, academic year, textbooks, exam programmes, guardian
  consent process.
- **Higher-ed**: faculties, departments, degree programmes, semesters, credits, research
  groups.
- **Enterprise**: business units, roles, competencies, HRMS source.

### Channels and inference rules

- **Forms** collect structured facts. Each form is rendered from the catalog, never
  hand-coded per customer.
- **Uploads** (syllabus PDF, timetable, roster CSV) are parsed into *inferred* facts and
  draft operations. Uploaded text is untrusted input: it can produce a draft, never an
  action [S66][S75].
- **Conversation** with the agent (slice S6) targets the highest-value unknown mandatory
  facts first. It asks one question at a time, with structured clarifications when an
  answer is ambiguous.
- **Operator entry** covers sales-assisted facts during the pilot.
- **Integrations** (future): LMS/SIS/HRMS act as fact sources.

### Template recommendation

- Category plus a few answers select a starter template. Example: "programme with dated
  cohorts and weekly sessions" selects the professional programme template.
- Templates are platform-authored, versioned data (IP-D02). The admin can always start from
  the "custom" template, which offers only the universal entity set.
- The agent may *recommend* a template and explain why. Selecting one is an operation in
  the changeset.

## 4. Configuration

### Typed operations

The engine accepts only operations from a fixed vocabulary.

| Family | Operations |
|---|---|
| Organization | `set_profile`, `create_unit`, `rename_unit`, `set_policy` |
| Roles and people | `define_role_override`, `create_assignment` (human-only class), `import_roster` (job) |
| Education core | `create_definition`, `add_node`, `move_node`, `set_node_facets`, `add_activity_slot`, `create_run`, `set_schedule`, `upgrade_run` |
| Frameworks | `import_framework`, `align_node` |
| Content | `register_resource`, `add_resource_version`, `bind_resource`, `unbind_resource` |
| Extension | `define_entity_type`, `add_field`, `deprecate_field`, `add_relation`, `set_agent_exposure` |
| Capabilities | `enable_capability`, `disable_capability`, `set_capability_settings` |

- **Operation classes:**
  - The `structure` and `content` classes are agent-draftable.
  - The `permissions` class (roles, assignments, operator grants) and the `destructive`
    class (`deprecate_field` with purge, `unbind_resource` on active Runs, `upgrade_run`)
    are human-drafted. When maker-checker is enabled, they also need a second approver.

### Custom sections without schema mutation

- A custom section is a `CustomEntityType` built from a fixed field-type catalog: text,
  long text, number, date, enum, boolean, person reference, typed-entity reference, file,
  URL. Records live in one JSONB table (IP-D20).
- Hard caps apply per tenant: types, fields per type, filterable fields, records (G10).
- **Honesty rule.** If a requested section implies behaviour (scheduling, notifications,
  grading), the catalog checks whether a capability-backed template provides it. If none
  does, the studio says so plainly: "AVEN can store and show this, but it cannot schedule
  it yet." It also records a feature request. A custom section never pretends to be an
  operational capability.

## 5. Validation, impact and approval

### Configuration lifecycle

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> validating : validate
    validating --> draft : errors
    validating --> ready : technical + constraint pass
    ready --> stale : base version moved
    stale --> draft : rebase
    ready --> approved : human approval (maker-checker if policy)
    approved --> publishing : publish (human only)
    publishing --> published : atomic commit of versions
    published --> provisioning
    provisioning --> active : all conditions Ready
    provisioning --> degraded : some Failed (actionable reasons)
    degraded --> provisioning : retry / fix
    active --> revising : new changeset references this version
    active --> deprecated : superseded + retirement complete
    ready --> rejected
    rejected --> [*]
```

- **Technical validation.** JSON Schema, operation shape, referential integrity, caps.
- **Constraint validation:**
  - Template constraints, e.g. a Run must pin a published DefinitionVersion.
  - Schema compatibility per IP-D15.
  - Readiness gates.
  - Capability availability, e.g. the capability is enabled and allowed for the age class.
- **Impact preview.** Counts and lists of affected memberships, enrollments, grants,
  records holding a deprecated field, Runs pinned to changed versions, and evidence
  referencing removed nodes.
- **Stale-plan protection.** Approval and publish re-check `base_versions`. A mismatch
  sets the changeset to `stale` [S56].

### What changes for existing records when published config changes

| Change | Existing records | Users |
|---|---|---|
| Add node or field (with default) | unchanged; new field shows default | see new structure on next load |
| Rename label | display only | relabelled |
| Deprecate field | values kept, hidden | field disappears; purge needs a destructive op |
| Retype or make field required | blocked without migration op | — |
| New DefinitionVersion | pinned Runs unchanged | only Runs upgraded via `upgrade_run` |
| Unbind resource from active Run | evidence keeps old version refs | resource leaves tutor context after reconcile |
| Disable capability | data kept | grants recompiled; entry hidden |

## 6. Publication and provisioning

- Publish writes immutable `PublishedVersion` rows and enqueues a `ProvisioningRun`
  through the outbox (IP-D21).
- The **reconciler** computes the desired resources from the published version. Each
  resource key is `(tenant, version, resource_type, natural_key)` and is upserted
  idempotently. Resource types:
  - memberships pending invite
  - enrollments
  - compiled grants
  - KB bindings and ingestion jobs
  - nav and view registrations
  - capability enablements
- Each resource reports conditions: `Ready`, `Synced`, or `Failed` with `reason`,
  `message` and `observed_version` [S57].
- **Synchronous vs asynchronous:**
  - The publish commit, grant compilation for small diffs, and nav updates run inside the
    request.
  - Content ingestion, roster invites, departure exports and large grant recompiles run as
    jobs (IP-D22).
- **Retirement.** Removed entities go to `retiring`. Cleanup runs asynchronously, and
  anything stuck past a deadline raises an alert [S58].
- **Rollback.** Publish a new changeset that restores the previous definitions (roll
  forward). Data deletions are never auto-reversed. Destructive ops require a recovery
  plan in the changeset.

## 7. Ongoing configuration management

After go-live, the same studio lives inside the dashboard as **Configure**:
- Changesets are created from the dashboard.
- Impact previews show live counts.
- The agent (when enabled) can propose changes from observed signals, e.g. "15 learners
  are enrolled in a Run whose next session has no lab resource bound". Each proposal is
  still a draft.

## 8. The onboarding agent (slice S6)

The single capability `institution_setup` is defined in IP-D13.

| Tool | Class | Notes |
|---|---|---|
| `read_config`, `read_catalog`, `read_readiness` | read | tenant-scoped, current admin's permissions |
| `propose_ops` | draft | enum arguments generated from the catalog |
| `validate_changeset`, `explain_impact` | read | deterministic engine output |
| `ask_admin` | interaction | structured question with options |
| `ingest_upload` | read (untrusted) | text only; no URL fetch |

- **Server rule.** `actor_type=agent` is rejected by publish, provision, role, assignment
  and operator-grant endpoints.
- **Evaluation gate before tenants see it:**
  - 30–50 scripted interviews across five organisation types.
  - Metrics: schema-valid rate; constraint-pass rate; intent match against a gold config
    (normalised structure + rubric); unauthorized-action success = 0 under injected
    documents; clarification quality.
  - Report pass^k for k=3 [S72]–[S75].
  - Baselines are established on the first run. Targets are not invented in advance.

## 9. Adapting across organisation types

| Org type | Template | Discovery emphasis | Typical first publish |
|---|---|---|---|
| Training provider (Fintech) | professional programme | programme structure, cohort cadence, tools, certificate authority | 1 Definition, 15-node tree, 1 Run, resources |
| School | K-12 board | boards, grades, sections, year, textbooks, exam programmes, age policy | Frameworks (CBSE, ISC, JEE), Definitions per subject × board, Runs per section |
| University | higher-ed | faculties, departments, programmes, semesters | OrgUnits per faculty, Definitions per course, Runs per semester section |
| Company | enterprise learning | business units, roles, competencies, HRMS roster | OrgUnits per BU, competency Framework, Definitions per training programme |
| Research lab | knowledge/research (future) | groups, projects, datasets | OrgUnits per group, custom entity types for projects and datasets |

All five use the same engine, operations, lifecycle and reconciler. Only template data and
readiness catalogs differ.
