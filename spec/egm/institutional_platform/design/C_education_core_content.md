# Sub-draft C — Education Core and Content

Part of [design_draft_institutional_platform.md](../design_draft_institutional_platform.md).

**Binding invariants:** I1, I4, I5, I9, I13.

**Status:** draft for owner review. No code exists. TP-1 was resolved 2026-11-08 as IP-D38
(§6).

## C1. Problem this sub-draft solves

AVEN has no shared programme structure today.
- Courses are per-user JSON (`deeptutor/services/courses.py`).
- Books and KBs belong to one user or the deployment admin.
- Knowledge-point ids are unique only inside one mastery path
  (`deeptutor/learning/objective_relations.py:70`).

The pilot needs three things:
1. A generic structure: reusable definitions, frozen versions and dated runs. It must
   express Fintech Launchpad and a K-12 board school without schema changes.
2. Institutional content with rights and versions.
3. A way for an institutional turn to reach exactly the material bound to the learner's
   cohort and session.

## C2. Tables (pilot)

Every table carries `tenant_id`, `id` (ULID), `key` (unique per tenant and table, where
configured), `created_at` and `created_by_release_id`.

| Table | Key columns | Notes |
|---|---|---|
| `definition` | `owner_tenant_id`, `kind_label`, `title`, `system_of_record` | `owner_tenant_id` = `tenant_id` in the pilot; it may differ under a future license (IP-D25) |
| `definition_version` | `definition_id`, `version` (int), `status` (`draft|published|retired`), `template_id`, `template_version`, `published_at`, `pinned_at` | immutable once `pinned_at` is set (first Run) |
| `definition_node` | `version_id`, `parent_id`, `position`, `node_label`, `title`, `facets` (jsonb), `objectives` (jsonb array of text) | tree; `node_label` constrained by template |
| `activity_slot` | `node_id`, `slot_kind` (`concept|case|lab|reading|assessment|project|discussion`), `capability_template?`, `settings` (jsonb) | only capability-backed slots trigger behaviour |
| `period` | `parent_id`, `period_label`, `starts_at`, `ends_at` | the pilot uses one level per Run; the tree shape is kept for schools and universities |
| `run` | `definition_version_id`, `unit_id`, `period_id`, `display_label`, `status` (`planned|open|active|closed|archived`), `license_id` (nullable, reserved), `system_of_record`, `external_ids` (jsonb) | Fintech: one Run per cohort |
| `run_schedule` | `run_id`, `node_id`, `release_at`, `session_at?`, `external_link?` | external link = Zoom or recording URL |
| `enrollment` | `run_id`, `membership_id`, `role_in_run` (`learner|observer`), `status` (`pending|active|withdrawn|transferred|ended`), `started_at`, `ended_at`, `registration_id` | instructors are **Assignments** (sub-draft A), not enrollments. Completion is not a status (IP-D24). |
| `person_group` | `run_id?`, `label`, `purpose` | e.g. Demo Day teams |
| `person_group_member` | `group_id`, `membership_id` | |
| `framework` | `kind` (`syllabus|exam|competency|outcomes`), `title`, `version`, `owner` (`tenant|platform`) | Fintech outcomes = one `outcomes` framework |
| `framework_node` | `framework_id`, `parent_id`, `code`, `title`, `facets` (jsonb) | |
| `framework_edge` | `from_node_id`, `to_node_id`, `edge_type` (`child_of|exact_match_of|part_of|precedes|related_to|replaced_by`) | cross-framework overlap (K-12 CBSE/ISC/JEE) |
| `node_alignment` | `definition_node_id`, `framework_node_id` | session ↔ outcome; chapter ↔ syllabus node |

Name changes from the decision review, for clarity:
- `Group` becomes `person_group`, because "group" is reserved in SQL.
- Instructors are modelled only as Assignments, which resolves the reviewers'
  "instructor is both" finding.

## C3. How the two reference shapes load

| Concept | Fintech Launchpad | K-12 fixture (CBSE/ISC Class 11, JEE overlap) |
|---|---|---|
| Template | `professional-programme@1` | `k12-board@1` (fixture-only in the pilot) |
| Definition | "Fintech Launchpad" | "Physics 11 (CBSE)", "Physics 11 (ISC)", "JEE Physics" |
| Nodes | 3 `phase` → 15 `session` | `chapter` → `topic` |
| Slots | concept, case, lab per session; project on session 15 | reading, assessment per topic |
| Frameworks | `outcomes` (6 nodes) | CBSE syllabus, ISC syllabus, JEE syllabus, with `exact_match_of`/`part_of` edges |
| Run | one per cohort | one per section per academic year |
| Period | cohort dates | academic year → term |
| Groups | Demo Day teams | none needed |

The K-12 fixture is test data (`tests/institution/fixtures/k12_board_fixture.yaml`) built
by hand from public syllabus outlines. Building it is Open Question Q-H. No board syllabus
content beyond titles and codes is included.

## C4. Institutional content

| Table | Columns |
|---|---|
| `resource` | `kind` (`document|book|recording_link|dataset|lab_template|question_bank|kb`), `title`, `current_version_id`, `rights_basis`, `rights_attested_by`, `rights_attested_at`, `usage_restrictions`, `provenance` (jsonb), `status` |
| `resource_version` | `resource_id`, `object_key`, `content_hash`, `byte_size`, `media_type`, `processing_status` (`pending|indexed|failed`), `processing_error?` |
| `resource_binding` | `resource_version_id`, `target_type` (`node|run`), `target_id`, `purpose` (`core|reference|practice|assessment`), `effective_from`, `effective_to` |

- **Object storage.** Storage is behind an `ObjectStore` protocol in
  `deeptutor/institution/content/storage.py`, with two implementations:
  - filesystem, under an encrypted volume at `<institution_storage_root>/<tenant_id>/objects/`;
  - S3-compatible.

  The pilot uses the S3 implementation: a bucket in `ap-south-1` with SSE-KMS and
  versioning (IP-D39). The filesystem implementation serves tests and local development.
  Object keys always begin with `<tenant_id>/`.
- **Tenant KB roots.** These are directories of the existing KB engine, so they live on the
  app instance's encrypted EBS volume. Their source documents are kept as S3 resource
  versions, so an index can be rebuilt from S3.
- **KB integration.** Each `resource` of kind `kb`, or each bound collection, maps to an
  existing KB engine knowledge base:
  - Root: `<institution_storage_root>/<tenant_id>/knowledge_bases/<kb_key>/`.
  - Id: `org:<tenant_id>:kb:<kb_key>`.
  - Indexing runs as a provisioning item (B4) through the existing pipeline
    (`deeptutor/knowledge/`).
  - The KB manager cache (`lru_cache` keyed by root) stays valid, because roots are
    distinct per tenant and KB.
- **Never copied into personal trees.** The personal-profile pattern
  `_stage_assigned_materials` (copying admin materials into a user's folder;
  `api/routers/multi_user.py:247`) is not used for institutional content.
- **Versioning (Scenario H).** Replacing a textbook or notes:
  1. `add_resource_version` creates a new version.
  2. `bind_resource` binds the new version with an `effective_from` date.
  3. The old binding gets `effective_to`.

  Evidence produced earlier keeps a reference to the node version and the resource version
  it used.

## C5. Context assembly for an institutional turn

The request preparer (`services/session/turns/request_preparer.py`) gains one
institutional step, after context resolution (A4) and before the capability runs:
1. From the session's ContextRef, load the Run and the learner's active Enrollment. If
   either is missing or inactive, refuse.
2. Determine the current node:
   - the node the learner opened (an explicit selector, validated against the Run's
     DefinitionVersion); otherwise
   - the most recent node whose `run_schedule.release_at` has passed.

   Unreleased nodes are refused.
3. Collect active `resource_binding` rows for that node and for the Run. Resolve them to
   `org:` KB ids and resource versions.
4. Put the KB ids and node material (title, objectives, slot kinds) into the payload. The
   tutor is grounded only in that material plus the learner's own institutional
   conversation.
5. Personal memory is added only if the learner has enabled "use my personal memory here"
   for that membership. It is read at runtime and never copied (IP-D09).

Steps 1–3 run through `authorize(principal, "content.read", binding, ctx)` (sub-draft A6).

## C6. Content access enforcement — RESOLVED 2026-11-08 (TP-1 → IP-D38, Option 3 hybrid, refined)

**Principle.** The context selects the authorization policy. The policy, not the presence
of a grants file, decides access.

1. **Institutional context: PostgreSQL is authoritative.** Every institutional turn
   resolves and validates all of:
   - an active Person and Membership;
   - an Enrollment in the relevant Run;
   - an active Run and its DefinitionVersion;
   - the current session node and activity;
   - the resources bound to that activity;
   - the capabilities allowed by the institution's published environment policy.

   The server builds the permitted resource and capability set. Client-supplied ids are
   selectors only.
2. **Personal context: the existing grants mechanism.** Grants files govern personal-context
   access inside the institutional deployment. The format is extended with an adult age
   band, the needed personal-context capabilities, and an explicit `scope: personal`.
   Personal grants never authorize institutional resources or capabilities.
3. **One authorization interface.** `AccessPolicy` lives in
   `deeptutor/institution/authz/policy.py`. The base protocol is placed so personal code
   can use it without importing institutional modules (I14). It has two implementations:
   - `GrantsAccessPolicy` (personal context), wrapping `deeptutor/multi_user/grants.py`,
     `learning_access.py` and `knowledge_access.py`;
   - `InstitutionalAccessPolicy` (institutional context), backed by PostgreSQL
     relationships.

   A resolver picks the implementation from the current ContextRef. Every protected
   repository, KB resolution, capability gate and tool gate calls the interface. Direct
   calls to `load_grant` or `apply_learning_policy` from request-handling code become
   violations: a test fails, and an import-linter rule is added where feasible.
4. **Revocation and consistency:**
   - Institutional membership and access are re-evaluated on every new turn.
   - No indefinitely cached grant or membership decisions.
   - A revoked membership blocks access on the next request.
   - Background jobs restore the original immutable session context, and re-validate
     authorization before acting.
   - Missing context, or unavailable authorization data, fails closed.
5. **Tests in both directions:**
   - Personal grants cannot reach institutional content.
   - Institutional memberships cannot reach personal data.
   - An instructor cannot reach another Run's resources.
   - A revoked membership cannot keep using a previously authorized session.
   - A missing or mismatched context cannot fall back to either policy.

This amends IP-D26: published configuration no longer compiles into grants for
institutional access. It also amends IP-D12 in the same way: institutional KBs resolve
through `InstitutionalAccessPolicy`, not through `org:` entries in grants files.

The options as presented to the owner are kept below for the record.

### Options considered for TP-1

The accepted decisions IP-D26 and IP-D12 say published configuration compiles into the
existing per-user **grants** files, with new `org:` resource ids. The code facts the
reviewers found make that harder than the register assumed:
- `grants.py:23` allows only age bands `6-8`, `9-12` and `13-15`.
- `learning_policy` capabilities are only `chat` and `immersive_reading`.
- There is one grant file per user (`data/system/grants/<uid>.json`), with no organisation
  dimension, so one Person with two memberships cannot be expressed.
- `apply_learning_policy` clears KBs and tools for learner accounts
  (`request_preparer.py:399`).

This needs an owner decision. Three options, unranked:

- **Option 1 — Compile into the existing grants format (as accepted in IP-D26).**
  - *Mechanism.* Extend the grant schema:
    - an adult age band;
    - a wider capability list;
    - a per-organisation section keyed by `tenant_id` and membership.

    Each release apply and membership change recompiles affected learners' grant files.
    `knowledge_access.resolve_kb` learns `org:` ids from the grant.
  - *Trade-off.* One enforcement path shared with personal installs. But the grant format,
    `validate_grant`, `learning_access.py` and every `load_grant` caller change. File
    writes need to stay consistent with PostgreSQL state.
  - *Fails when.* A recompile lags or fails after a membership change. A file grant then
    allows access the database has already removed. This stale-access window contradicts
    the "revoked on next request" rule (IP-D27) unless recompiles are synchronous.
- **Option 2 — Resolve institutional access directly from PostgreSQL; leave grants for
  personal installs.**
  - *Mechanism.* In institutional context, content access is decided per request by
    `authorize()`: membership, then enrollment, then Run, then active bindings (C5).
    Grants files are not used for institutional learners. `knowledge_access.resolve_kb`
    gains an `org:` branch that calls the institutional resolver. Capability availability
    comes from the environment policy (`set_policy`), checked in the request preparer
    instead of `learning_policy`.
  - *Trade-off.* There is no stale copy: access follows the database on every request. But
    there are two enforcement paths, grants for personal and PostgreSQL for institutional.
    IP-D26's single-path goal is abandoned for the pilot and needs an amendment.
  - *Fails when.* Code paths that call `load_grant` or `apply_learning_policy` directly are
    missed. Institutional learners could then hit personal-profile restrictions or gaps.
    Every call site must branch on context, with tests per site.
- **Option 3 — Hybrid: PostgreSQL decides, grants carry only the personal-space policy.**
  - *Mechanism.* Institutional content and capability access follow Option 2. Each
    institutional learner also gets a minimal grant file that governs only their personal
    context: an adult band, and capabilities allowed in personal use inside this
    deployment. It is compiled from environment policy, and it changes only when that
    policy changes.
  - *Trade-off.* Personal-context behaviour in the Fintech deployment reuses the existing
    grant machinery. Institutional access stays live from the database. But the grant
    format still needs the adult band and wider capabilities, and there are still two
    mechanisms.
  - *Fails when.* Policy for personal use in an institutional deployment diverges from what
    the grant format can express. The grant format then grows again.

## C7. Tests that define "done" for C

1. **Universality.** Fintech and K-12 configs both load through B with no schema change.
   Cross-framework edges resolve.
2. **Pinned versions.** Editing a pinned version is refused. An upgrade to v2 leaves cohort
   01 on v1.
3. **Release gating.** A learner cannot open an unreleased node. An instructor without an
   assignment cannot read a Run's bindings.
4. **Grounding.** An institutional turn's payload contains only the bound KB ids for that
   node and Run, and never `admin:kb:*` or another tenant's `org:` ids.
5. **Textbook swap.** After a version swap, new turns use the new version. Earlier evidence
   still references the old version.
6. **Cross-tenant retrieval.** With two tenants, a retrieval in tenant A returns zero
   chunks from tenant B's KBs.
7. **Policy isolation (IP-D38).** All five two-direction tests in §6 item 5 pass. A
   request-path call to `load_grant` or `apply_learning_policy` outside
   `GrantsAccessPolicy` fails the guard test.
