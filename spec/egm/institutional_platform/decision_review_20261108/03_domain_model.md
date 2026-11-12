# Deliverable D — Revised Institutional Domain Model

Status: [P] throughout, unless a line says otherwise. Education is the first implemented
environment. Every entity name is universal; environment templates supply the display
labels.

## 1. Layers

| Layer | Entities | Owned by | Who may change it |
|---|---|---|---|
| L1 Identity | Person, AuthIdentity, Session, RefreshToken, OperatorPrincipal | platform (Person is a global identity) | the person; operators (lifecycle only) |
| L1 Tenancy | Organization, OrgUnit, Membership, RoleDefinition, Assignment, GuardianLink, AccessGrant | tenant | org owner/admin via changesets |
| L1 Governance | ConfigChangeset, PublishedVersion, ProvisioningRun, ResourceCondition, AuditEvent, ConsentRecord, PolicySet | tenant (audit is append-only) | engine only |
| L1 Context | ContextRef | platform-assigned | server only |
| L2 Environment | Environment, EnvironmentTemplate (versioned), ReadinessFact | template: platform; instance: tenant | platform team / org admin |
| L3 Education core | Definition, DefinitionVersion, DefinitionNode, ActivitySlot, Run, RunSchedule, Enrollment, Group, Period, Framework, FrameworkNode, NodeEdge | tenant | org admin / advisor via changesets |
| L3 Content | Resource, ResourceVersion, ResourceBinding, KnowledgeBaseRef | tenant | admin / advisor / instructor (scoped) |
| L3 Evidence | EvidenceEvent, Submission | tenant (Zone 3 and Zone 1) | runtime, instructors (corrections) |
| L3 Extension | CustomEntityType (versioned), CustomRecord, CustomLink | tenant | admin via changesets |
| L4 Capabilities | CapabilityManifest (versioned), CapabilityEnablement, compiled Grant | platform manifest; tenant enablement | engine (compiles grants) |
| Reserved | ProgramLicense, CompletionRule, Outcome, AchievementDefinition, Award, Entitlement/Plan | — | — |

Zone 2 personal stores are learner-owned: chats, memory, notebooks, personal KBs and
personal mastery. They stay outside the tenant schema. Their placement in hosted mode is
open question G02.

## 2. Entity relationships

```mermaid
erDiagram
    PERSON ||--o{ AUTH_IDENTITY : "signs in via"
    PERSON ||--o{ MEMBERSHIP : holds
    ORGANIZATION ||--o{ ORG_UNIT : contains
    ORG_UNIT ||--o{ ORG_UNIT : parent_of
    ORG_UNIT ||--o| ENVIRONMENT : hosts
    ENVIRONMENT }o--|| ENVIRONMENT_TEMPLATE : "instantiates version of"
    ORGANIZATION ||--o{ MEMBERSHIP : grants
    MEMBERSHIP }o--|| ROLE_DEFINITION : "has role"
    MEMBERSHIP ||--o{ ASSIGNMENT : "is assigned via"
    PERSON ||--o{ GUARDIAN_LINK : "guardian or learner in"
    ORGANIZATION ||--o{ DEFINITION : owns
    DEFINITION ||--o{ DEFINITION_VERSION : versions
    DEFINITION_VERSION ||--o{ DEFINITION_NODE : "tree of"
    DEFINITION_NODE ||--o{ ACTIVITY_SLOT : carries
    DEFINITION_NODE }o--o{ FRAMEWORK_NODE : "aligns to"
    FRAMEWORK ||--o{ FRAMEWORK_NODE : contains
    FRAMEWORK_NODE ||--o{ NODE_EDGE : "typed edge"
    RUN }o--|| DEFINITION_VERSION : pins
    RUN }o--|| PERIOD : "runs in"
    RUN }o--|| ORG_UNIT : "hosted by"
    RUN }o--o| PROGRAM_LICENSE : "reserved: licensed via"
    RUN ||--o{ ENROLLMENT : has
    MEMBERSHIP ||--o{ ENROLLMENT : "enrolled as"
    GROUP }o--o{ MEMBERSHIP : "reusable set of"
    RESOURCE ||--o{ RESOURCE_VERSION : versions
    RESOURCE_VERSION ||--o{ RESOURCE_BINDING : "bound by"
    RESOURCE_BINDING }o--o| DEFINITION_NODE : "to node"
    RESOURCE_BINDING }o--o| RUN : "or to run"
    CONTEXT_REF }o--|| MEMBERSHIP : "institutional zone"
    CONTEXT_REF }o--o| RUN : "optionally run"
    EVIDENCE_EVENT }o--|| CONTEXT_REF : "produced in"
    EVIDENCE_EVENT }o--o| DEFINITION_NODE : "about node version"
    CUSTOM_ENTITY_TYPE ||--o{ CUSTOM_RECORD : "validates"
    CUSTOM_RECORD ||--o{ CUSTOM_LINK : "links to typed entity"
    CONFIG_CHANGESET ||--o{ PUBLISHED_VERSION : produces
    PUBLISHED_VERSION ||--o{ PROVISIONING_RUN : "reconciled by"
    PROVISIONING_RUN ||--o{ RESOURCE_CONDITION : reports
```

## 3. Key entity definitions

Every tenant table carries `tenant_id` (= Organization id) and is protected by FORCE RLS
(IP-D19).

### Identity and tenancy

- **Person**: `id`, `display_name`, `primary_email` (normalised), `email_verified_at`,
  `status` (pending / active / disabled), `created_at`. Global identity: no `tenant_id`.
  Tenant-visible fields are exposed through Membership only.
- **AuthIdentity**: `person_id`, `provider` (password / magic_link / google / entra / …),
  `subject` (`sub`, or `tid:oid`), `verified_at`. Authorization never keys on email
  (IP-D26, [S30]).
- **Organization**: `id` (= tenant id), `legal_name`, `display_name`, `category` (from the
  template catalog), `country`, `region`, `status` (provisioning / active / suspended /
  offboarding / closed), `data_region`, `system_of_record_settings`.
- **OrgUnit**: `id`, `parent_id`, `unit_label` (template-supplied: campus, department,
  division, business unit), `name`. The v1 UI exposes one unit.
- **Membership**: `person_id`, `org_id`, `unit_id?`, `role_key`, `status` (invited /
  pending / active / suspended / ended), `valid_from`, `valid_to`, `age_class` (adult /
  minor / unverified), `external_ids` (map), `system_of_record`.
- **RoleDefinition**: platform role keys `owner`, `admin`, `advisor`, `instructor`,
  `learner`, plus reserved `guest_instructor`. Each has a permission set. A tenant may
  narrow a role, and may widen `advisor` only within the platform ceiling. Template display
  labels map onto these keys, e.g. "Programme lead" → `advisor`.
- **Assignment**: `membership_id`, `relation` (instructs, coordinates, mentors, advises),
  `target_type` (run / org_unit / definition / group), `target_id`, `valid_from/to`. This
  is how relationship-based checks are answered, as SQL joins (IP-D18).
- **GuardianLink**: migrated from `deeptutor/multi_user/guardians.py`. Keeps its permission
  vocabulary and gains `org_id?` plus a consent reference.
- **AccessGrant** (operator): `org_id`, `operator_id`, `scope`, `reason`, `ticket_ref`,
  `granted_by`, `expires_at`.

### Context

- **ContextRef**: `id`, `zone` (personal / institutional), `person_id`, `org_id?`,
  `membership_id?`, `run_id?`, `activity_slot_id?`, `initiator` (learner / institution).
  Created by the server. Immutable. Referenced by `context_id` on every artifact and job
  (IP-D09).

### Education core

- **Definition**: `id`, `owner_org_id`, `kind_label` (programme / course / subject /
  training), `title`, `system_of_record`.
- **DefinitionVersion**: `definition_id`, `version`, `status` (draft / published /
  retired), `template_version`, `published_at`. Immutable once published **and** pinned.
- **DefinitionNode**: `version_id`, `parent_id`, `position`, `node_label` (phase / session
  / chapter / topic / module), `title`, `facets` (tenant vocabulary, e.g. Finance /
  Technology / Regulation), `objectives[]`.
- **ActivitySlot**: `node_id`, `slot_kind` (concept / case / lab / reading / assessment /
  project / discussion), `capability_template?` (only capability-backed kinds trigger
  behaviour), `settings`.
- **Period**: `id`, `parent_id`, `period_label` (year / term / phase / week), `starts_at`,
  `ends_at`.
- **Run**: `id`, `definition_version_id`, `host_org_id`, `unit_id`, `period_id`,
  `display_label` (cohort / section / batch / intake), `status` (planned / open / active /
  closed / archived), `license_id?` (reserved), `run_overrides`, `system_of_record`,
  `external_ids`.
- **RunSchedule**: `run_id`, `node_id`, `release_at`, `session_at?`, `external_link?`.
- **Enrollment**: `run_id`, `membership_id`, `role_in_run` (learner / instructor /
  observer), `status` (pending / active / completed / withdrawn / transferred),
  `started_at`, `ended_at`, `registration_id` (xAPI-style per learner-in-run [S47]).
- **Group**: a reusable set of memberships, e.g. "JEE aspirants 2026". It can feed
  enrollments. It is not a Run [S43].
- **Framework / FrameworkNode / NodeEdge**: CASE-shaped [S45]. `Framework.kind`
  (syllabus / exam / competency / internal concept graph), `owner` (tenant or platform
  catalog), `version`. NodeEdge types: `child_of`, `exact_match_of`, `part_of`, `precedes`,
  `related_to`, `replaced_by`. Board, medium and grade are framework facets, not hierarchy
  levels [S46].

### Content

- **Resource**: `kind` (book / document / recording / dataset / question_bank / kb /
  link), `title`, `current_version_id`, `rights` (attested_by, attested_at, basis,
  restrictions), `provenance`, `status`.
- **ResourceVersion**: `object_key` (`tenant/<org_id>/…`), `content_hash`,
  `processing_status`, `derived_artifacts[]`.
- **ResourceBinding**: `resource_version_id`, `target` (node or run), `purpose` (core /
  reference / practice / assessment), `effective_from/to`.
- **KnowledgeBaseRef**: maps a resource collection onto the existing KB engine id
  `org:<org_id>:kb:<kb_id>`, resolved by `multi_user/knowledge_access.py` (IP-D12).

### Evidence

- **EvidenceEvent** (append-only): `id`, `context_id`, `subject_person_id`, `verb`
  (attempted / answered / submitted / judged / mastered / corrected), `object_ref` (node
  version, activity slot, framework node), `result` (score, success, response),
  `source` (ai / instructor / external_lms / learner), `advisory` (bool), `supersedes?`,
  `occurred_at`. xAPI-compatible field names [S47]. Authoritative for institutional
  context (IP-D11).
- **Submission**: the artifact of an assigned activity (Zone 1), visible to instructors of
  the Run.

### Extension

- **CustomEntityType**: `type_key`, `version`, `json_schema`, `field_catalog_refs`,
  `filterable_fields[]`, `display`, `capability_template?`, `agent_context_exposure`
  (none / summary / full), `status`. Compatibility rules per IP-D15.
- **CustomRecord**: `type_key`, `schema_version`, `data` (JSONB), `context_scope`
  (org / unit / run).
- **CustomLink**: `record_id`, `relation_key`, `target_type` (any typed core entity or a
  custom record), `target_id`.

### Governance

- **ConfigChangeset**: `id`, `status` (draft / validating / ready / approved / publishing /
  published / rejected / stale), `base_versions` (map), `ops[]`, `created_by`
  (`actor_type` human / agent, plus `on_behalf_of`), `validation_report`, `impact_report`,
  `approvals[]`.
- **PublishedVersion**: immutable snapshot reference per affected type.
- **ProvisioningRun / ResourceCondition**: Kubernetes-style conditions per resource key
  (`Ready`, `Synced`, `Failed` with `reason`, `message`, `observed_version`) [S57].
- **AuditEvent**: `actor`, `actor_type`, `on_behalf_of`, `org_id`, `action`, `target`,
  `context_id?`, `reason?`, `at`. Append-only. Writes are transactional with the action
  (IP-D31).
- **ConsentRecord**: `person_id`, `fiduciary` (org or platform), `purpose`, `notice_version`,
  `status`, `evidence`, `verified_by?` (guardian), `at`, `withdrawn_at?`.
- **PolicySet**: environment policies: visibility matrix (IP-D10), age policy (IP-D07),
  personal-space enablement, retention, LLM route class (IP-D28).

## 4. Lifecycles

```mermaid
stateDiagram-v2
    direction LR
    state Membership {
        [*] --> invited
        invited --> pending : roster row / invite sent
        pending --> active : claim with inbox proof
        active --> suspended : admin action
        suspended --> active
        active --> ended : departure / offboarding
        pending --> ended : revoke / expiry
        ended --> [*]
    }
```

```mermaid
stateDiagram-v2
    direction LR
    state Run {
        [*] --> planned
        planned --> open : enrollment opens
        open --> active : first release
        active --> closed : end of period
        closed --> archived : retention review
    }
```

- **On membership end:**
  1. Grants are recompiled, so access is removed on the next request (IP-D27).
  2. A departure export job snapshots Zone 3 evidence to the learner (IP-D11).
  3. The institution retains its records under policy, then de-identifies them.
- **On Run upgrade:** Runs move between DefinitionVersions only through a changeset with
  an impact preview. Evidence stays pinned to the node version it was produced on.

## 5. Versioning rules

| Object | Versioned how | Mutable after use? |
|---|---|---|
| EnvironmentTemplate | platform semver | no; tenants pin a version |
| DefinitionVersion | integer per definition | no, once pinned by a Run |
| CustomEntityType | integer per type; FULL_TRANSITIVE-like checks | additive only without migration |
| Framework | version per framework | new version; `replaced_by` edges |
| ResourceVersion | content-hash identity | never |
| PolicySet | version per environment | new version; audit references version |
| CapabilityManifest | semver | enablement pins a major version |

## 6. Ownership and authorization boundaries

- **Tenant boundary.** Every tenant row has `tenant_id`, protected by RLS with a
  non-owner app role. Global tables (Person, AuthIdentity, OperatorPrincipal, templates,
  manifests) are read through narrow views.
- **Zone boundary.** Zone 2 personal stores are reachable only with a personal-zone
  context of the same person. No institution role has a path to them (IP-D10).
- **Relationship boundary.** An instructor sees evidence only for Runs where an active
  Assignment or Enrollment with `role_in_run = instructor` exists.
- **Agent boundary.** `actor_type = agent` may create and edit changesets only (IP-D13).
- **Operator boundary.** Separate principal. Data access only through an active
  AccessGrant (IP-D16).

### Permission matrix (pilot defaults)

| Action | owner | admin | advisor | instructor | learner | agent (for admin) | operator |
|---|---|---|---|---|---|---|---|
| Edit org profile and policies | ✓ | ✓ | — | — | — | draft | lifecycle only |
| Create, edit and publish changesets | ✓ | ✓ | ✓ (structure, content) | — | — | draft only | — |
| Change roles and permissions | ✓ | ✓ (not owner) | — | — | — | — | — |
| Import roster and send invites | ✓ | ✓ | ✓ | — | — | draft only | — |
| Bind resources to nodes | ✓ | ✓ | ✓ | own Runs (if policy allows) | — | draft only | — |
| View learner-level evidence | policy | policy | policy | assigned Runs | own | — | — |
| View institutional-context transcripts | break-glass | break-glass | — | shared only | own | — | grant only |
| View personal-zone data | — | — | — | — | own | — | — |
| Approve break-glass | ✓ | ✓ | — | — | — | — | — |
| Create access grant for operator | ✓ | ✓ | — | — | — | — | — |

## 7. How the existing code maps in

| Existing [V] | Target | Treatment |
|---|---|---|
| `users.json` user record (`identity.py`) | Person + AuthIdentity | migrate (IP-D17) |
| global `role` (`models.py:9`) | Membership.role_key | replaced in hosted profile |
| `grants/<uid>.json` (`grants.py`) | compiled Grant (output of config) | reused as the enforcement format; gains `org:` ids |
| `book_permission` on user record | ResourceBinding plus compiled grant | migrate into grant compilation |
| `guardians.json` | GuardianLink | migrate |
| `learner_profile` | Membership attributes plus personal profile | split by zone |
| `courses.json` StudyCourse | personal-zone course (unchanged) | stays personal; institutional Definitions are separate |
| `mastery.sqlite3` evidence | local working state plus EvidenceEvent emit | adapter (IP-D11) |
| `audit/usage.jsonl` | AuditEvent | replace in hosted profile |
| `llm_calls` | usage rows with org, context, capability and cost | extend (IP-D29) |
| capability manifest | versioned manifest plus enablement | extend (IP-D30) |
