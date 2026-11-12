# Sub-draft B — Configuration and Release

Part of [design_draft_institutional_platform.md](../design_draft_institutional_platform.md).

**Binding invariants:** I7, I8, I9, I10, I13.

**Status:** draft for owner review. No code exists.

## B1. Problem this sub-draft solves

An organisation's structure must be described as data, reviewed before it takes effect, and
applied the same way every time. That structure covers its programme, phases, sessions,
activity slots, outcomes, cohorts and resources.

IP-D34 defers the full changeset engine and reconciler to the shared-hosting phase. The
pilot therefore needs a smaller mechanism that keeps the same contract:
- versioned **template files** and **organisation-config files**;
- a **plan** (diff plus impact);
- **approval** by an institution owner;
- **apply** by an operator;
- an audited **release** record.

The file format is a list of typed operations, so the future engine can accept it unchanged
(I10).

## B2. Two file kinds

| Kind | Authored by | Lives in | Contains |
|---|---|---|---|
| **Template** | platform team | code repo: `deeptutor/institution/templates/<template_id>@<semver>.yaml` | environment kind, display labels, allowed node labels and slot kinds, max depth, facet vocabularies, readiness facts, and default operations (e.g. a "phase/session" skeleton) |
| **Organisation config** | operator with the institution | **outside** the code repo (ops repository or secure storage); a copy is stored in each release record | `template: professional-programme@1.0.0`, organisation profile, and the operation list that creates this organisation's definitions, runs, bindings, people roles and facts |

No customer data, Fintech's included, is committed to the application repository (I9). The
only organisation configs in the code repo are test fixtures, e.g. the K-12 fixture under
`tests/institution/fixtures/`.

### File schema (`aven.config/v1`)

```yaml
schema: aven.config/v1
template: professional-programme@1.0.0
tenant: fintech-school            # must equal deployment tenant_key
facts:                            # readiness facts (B5)
  age_policy: adult_only
  roster_source: lms_csv_export
  content_rights_attested_by: person:lead@example.org
operations:
  - op: set_org_profile
    display_name: "Fintech School"
    category: training_provider
  - op: create_definition
    key: fintech-launchpad
    kind_label: programme
    title: "Fintech Launchpad"
  - op: add_node
    definition: fintech-launchpad
    key: phase-1
    node_label: phase
    title: "Foundations"
  - op: add_node
    definition: fintech-launchpad
    parent: phase-1
    key: s01
    node_label: session
    title: "Fintech and India's fintech map"
    facets: { domain: finance }
  - op: add_activity_slot
    node: s01
    key: s01-lab
    slot_kind: lab
  - op: publish_definition_version
    definition: fintech-launchpad      # freezes the version once a Run pins it
  - op: create_run
    key: cohort-01
    definition: fintech-launchpad
    version: 1
    display_label: cohort
    starts_on: 2026-12-05
    ends_on: 2027-03-13
```

(Illustrative only. Real titles and dates come from Fintech's answers C1–C2.)

### Operation vocabulary (pilot)

| Family | Operations |
|---|---|
| Organisation | `set_org_profile`, `create_unit` |
| Education core | `create_definition`, `add_node`, `move_node`, `set_node_facets`, `add_activity_slot`, `publish_definition_version`, `create_run`, `set_run_schedule`, `upgrade_run` |
| Frameworks | `create_framework`, `add_framework_node`, `add_framework_edge`, `align_node` |
| Content | `register_resource`, `add_resource_version`, `bind_resource`, `unbind_resource` |
| People (structure only) | `define_role_label`, `create_assignment` |
| Policy | `set_policy` (age policy, visibility defaults, quotas) |

- **Payload validation.** Each operation has a Pydantic model in
  `deeptutor/institution/config/ops.py`.
- **Natural keys.** Every created entity has a `key`, unique per tenant and kind.
  Operations reference other entities by key, never by database id. This makes re-applying
  idempotent.
- **Membership changes are excluded.** Inviting people and enrolling learners are not
  config operations. Invites are sub-draft A, and roster import is sub-draft D. That keeps
  personal data out of config files.

## B3. Validation (two passes)

1. **Technical pass:**
   - schema version is known;
   - every operation parses;
   - keys are well-formed;
   - no duplicate keys within the file;
   - file size and operation count are under caps.
2. **Constraint pass,** against the template and the current database state:
   - **References.** Every referenced key exists, either earlier in the file or in the
     database.
   - **Template constraints.** `node_label`, slot kind and facets are allowed, and depth is
     at most the maximum.
   - **Versioning rules.** A version pinned by any Run is immutable. Operations that would
     change it must target a new version.
   - **Readiness facts.** Facts required for this gate are present (B5).
   - **Policy rules.** For example, `age_policy` must be `adult_only` unless the
     minors-capable flow exists (IP-D07). The pilot rejects other values.

Errors are machine-readable (`code`, `operation_index`, `key`, `message`) and are shown to
the operator and in the approval view.

## B4. Plan, approval, apply, resume

```mermaid
stateDiagram-v2
    [*] --> planned : deeptutor inst plan --config file
    planned --> submitted : deeptutor inst submit (stores release, status pending_approval)
    submitted --> approved : owner/admin approves in Institution UI (web, authenticated)
    submitted --> rejected : owner/admin rejects
    approved --> stale : database changed since plan (plan hash mismatch)
    stale --> planned : re-plan
    approved --> applying : deeptutor inst apply <release_id>
    applying --> applied : DB transaction committed; async items enqueued
    applying --> failed : transaction rolled back (no partial DB state)
    applied --> complete : all async items done
    applied --> degraded : some async items failed (listed with reasons)
    degraded --> applied : deeptutor inst resume <release_id>
```

- **Plan.** The plan computes the desired state from the file, compares it with the
  database, and produces a diff: create, update or retire per `(kind, key)`.
  - Impact counts: runs and enrollments affected, learners whose content access changes,
    and evidence rows referring to nodes that a new version removes.
  - Output: human-readable text plus `plan.json`.
  - The plan hash is computed over the normalised diff and the database snapshot version.
- **Submit.** Submit stores a `release` row with the config payload, plan, plan hash,
  submitting operator and `status=pending_approval`.
- **Approval.** Approval is a human action by an institution `owner` or `admin`, in the
  Institution UI. The approver sees the diff and impact, and approves or rejects with a
  comment. AI components cannot approve (I8).
  - The pilot uses single-person approval, which is the default in the owner's answer to
    Q13. Per-change-class maker-checker settings arrive with the changeset engine.
- **Apply.** Apply is a human action by an operator: `deeptutor inst apply <release_id>`.
  1. It re-plans and refuses if the hash differs (stale plan).
  2. It executes all database operations in **one PostgreSQL transaction**, writing audit
     rows in the same transaction (I7).
  3. In that transaction it enqueues async items: KB ingestion for new resource versions,
     and nav cache refresh. They become **provisioning items** with
     `status=pending|done|failed`, `attempts` and `last_error`.
- **Idempotency.** Applying the same release twice is a no-op. The `release` status guards
  it, and so does key-based upsert of every entity.
- **Resume.** `deeptutor inst resume <release_id>` retries failed provisioning items. Each
  item is idempotent by `(release_id, item_key)`.
- **Rollback.** A rollback is a new config that restores the previous definitions (roll
  forward). Database deletes of entities referenced by evidence are refused: such entities
  are retired, never deleted.

## B5. Readiness facts (minimal)

- **Where facts are declared.** Templates declare facts with a gate:
  - `apply` — must be present to apply;
  - `go_live` — must be present before the first Run opens.
- **Where values come from.** The organisation config's `facts` map, or the Institution UI,
  where an owner can state facts.
- **Evidence state.** The pilot records `stated_by` and `stated_at` per fact. It does not
  have an `inferred` state, because inference comes with the onboarding agent, which is
  deferred.
- **Professional-programme template facts:**
  - `apply`: `age_policy`, `content_rights_attested_by`.
  - `go_live`: `roster_source`, `success_criteria`, `contract_signed`,
    `llm_routes_approved`.

## B6. Tables

| Table | Columns |
|---|---|
| `template_catalog` (global) | `template_id`, `version`, `environment_kind`, `content_hash`, `loaded_at` |
| `release` | `id`, `tenant_id`, `config_payload` (jsonb), `template_id`, `template_version`, `plan` (jsonb), `plan_hash`, `status`, `submitted_by`, `approved_by`, `approved_at`, `approval_comment`, `applied_by`, `applied_at`, `created_at` |
| `provisioning_item` | `id`, `tenant_id`, `release_id`, `item_key`, `kind`, `status`, `attempts`, `last_error`, `updated_at` |
| `readiness_fact` | `id`, `tenant_id`, `fact_key`, `value` (jsonb), `stated_by`, `stated_at` |

Entity tables (definition, run, resource, and so on) are in sub-draft C. Each carries
`key` and `created_by_release_id`.

## B7. Path to the future changeset engine

When the shared-hosting phase builds the changeset engine (IP-D14), nothing in the format
changes:
- A `release.config_payload` operation list becomes a changeset's `ops`.
- `plan` becomes the impact preview.
- `approved` maps to changeset approval.
- `provisioning_item` becomes the reconciler's per-resource condition.

The only new parts are the web builder that writes operations, and the agent that drafts
them.

## B8. Tests that define "done" for B

1. **Validation.** Golden files of valid and invalid configs give the expected error codes.
2. **Idempotency.** Applying a config twice produces zero diff on the second plan.
3. **Stale plan.** Changing the database between approval and apply makes apply refuse.
4. **Atomicity.** A database error mid-apply leaves no partial entities and no audit rows
   for the failed operations.
5. **Resume.** A provisioning item failing on the first attempt succeeds on resume without
   duplicates.
6. **Pinned version.** An operation that edits a pinned version is rejected.
7. **Universality.** The K-12 fixture config validates, plans and applies against the same
   code (G9, CUJ 10).
8. **Authority.** An approval request from an operator or AI actor is refused. Only owner
   and admin can approve.
