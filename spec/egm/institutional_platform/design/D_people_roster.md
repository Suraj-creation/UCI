# Sub-draft D — People Provisioning and Roster Import

Part of [design_draft_institutional_platform.md](../design_draft_institutional_platform.md).
Slice: **S6** ([G §4.1](G_detailed_implementation.md#41-slices-and-dependencies)).

**Binding invariants:** I1, I2, I5, I7, I8, I9, I11, I13.
**Decisions implemented:** IP-D07 (adult only), IP-D23 (external system of record),
IP-D26 (roster import, inbox-bound invites, no auto-link), IP-D38 (PostgreSQL decides
institutional access).
**Goals and journeys:** G6; CUJ 3; the membership-end trigger of CUJ 9.

**Status:** draft for owner review, 2026-11-12. No S6 code exists.

Evidence markers follow G: **[V]** verified in the repository on 2026-11-12 with
`path:line`; **[P]** proposed; **[U]** unverified.

--------------------------------------------------------------------------------

## D1. Problem this sub-draft solves

S2–S5 can create one person at a time: `create_invite` makes a pending Person, an
`invited` Membership and a queued invite email (`deeptutor/institution/invites.py:107-142`
[V]). Nothing else can put people into a cohort:
- `education.enroll()` exists as a primitive, but nothing calls it outside tests
  (`deeptutor/institution/education/__init__.py:40-55` [V]).
- `create_assignment` was left out of S4 because it references people (ledger S4 [V]).
  An instructor therefore cannot be assigned to a Run in the product today.
- A Membership does not record which Run a learner joined, and no withdrawal, transfer or
  membership-end action exists.

CUJ 3 needs a lead to upload a cohort roster, see what will happen, commit it, and undo it.
G6 adds: no duplicate Persons, invites that are email-bound and single-use with a 7-day
expiry, and rejection of rows without adult confirmation.

## D2. Fintech inputs and what they change

G §4.1 names the S6 prerequisites as "Fintech answers C2 (roster format) and C5 (age
confirmation)". The Fintech checklist numbers these differently
([decision review 05 §1](../decision_review_20261108/05_fintech_pilot_mapping.md) [V]):
- roster export is **C3**;
- "all learners 18+" is **C4**;
- C2 is per-cohort session variation, and C5 is content rights.

This draft uses the checklist numbers. **G §4.1's labels are a typo and are corrected in
the index reconciliation (D11).**

None of these answers changes the schema. Each becomes **tenant configuration**, approved
through a release like any other configuration (B4):

| Fintech answer | Becomes | Default until stated |
|---|---|---|
| C3 roster columns | `policy.roster.columns`: a map from canonical column to the header in Fintech's export | the canonical headers in D4 |
| C4 age confirmation | `policy.roster.adult_confirmation`: `per_row` or `importer_attests` | `per_row` (strictest) |
| C1 cohort sizes | nothing in D; the D7 caps are platform limits | — |
| C8 instructors per cohort | rows with `role = instructor` | — |

So S6 can be built and tested before the answers arrive. **Committing a real Fintech roster
still waits for C3 and C4**, through the readiness fact `roster_source` (go-live gate, B5)
and a new apply-gate fact `adult_confirmation_basis` (D9).

## D3. Scope

**In scope (S6):**
- roster import: upload → preview → commit → rollback within a window;
- per-person operations: assign or unassign an instructor; withdraw, transfer or re-enroll a
  learner; end a membership; group membership;
- people read models for the dashboard (F);
- the membership-end trigger that E's departure export consumes.

**Out of scope:**
- **Operator access to rosters.** A roster holds learners' personal data. Operators are
  not given a roster command (I11; A8's allowed list does not include one).
- **Personal data in configuration files.** People never appear in `aven.config/v1`
  files (B2). The B2 operation `create_assignment` is therefore **withdrawn** from the
  config vocabulary and replaced by D6's assignment API. This settles the S4 deferral.
- **Departure export contents and delivery.** E owns them; D only emits the trigger.
- **LMS sync, OneRoster REST, SCIM, SSO** (Non-Goals).
- **Minors** (IP-D07). `membership.age_class` keeps its `adult`-only check constraint
  (`deeptutor/institution/db/ddl.py:278` [V]).

## D4. Roster file format

### Canonical columns (OneRoster-shaped, IP-D26)

| Canonical column | Required | Meaning | OneRoster analogue |
|---|---|---|---|
| `email` | yes | the invite address; normalised lowercase | `email` |
| `given_name` | no | display name part | `givenName` |
| `family_name` | no | display name part | `familyName` |
| `role` | yes | `learner` or `instructor` | `role` |
| `run` | yes, unless the import names a default Run | Run key, e.g. `cohort-03` | `classSourcedId` |
| `external_user_id` | no | the id in the institution's system of record | `sourcedId` |
| `adult_confirmed` | in `per_row` mode | `yes`/`true`/`1` confirms the person is 18 or older | — |
| `group` | no | a `person_group` key in the same Run, e.g. a Demo Day team | — |

- **Mapping.** `policy.roster.columns` maps canonical names to the institution's headers,
  e.g. `{"email": "Email Address", "run": "Batch"}`. Unmapped canonical columns use their
  own names. Unknown columns are ignored and listed in the preview.
- **Roles.** Only `learner` and `instructor` may be imported. `owner`, `admin` and
  `advisor` come from single invites (A7), so a file can never escalate a role. This is
  stricter than the per-row ceiling, and it holds for every importer.
- **Encoding.** UTF-8 (a BOM is accepted), comma-separated, RFC 4180 quoting, a header row
  first.
- **The raw file is not kept.** Parsed rows go into `roster_import_row` (D5). Nothing is
  written to object storage, so the upload adds no second copy of personal data.

### Row outcomes in the preview

| Outcome | Meaning | Commit does |
|---|---|---|
| `create` | no Person with this email | pending Person, `invited` Membership, enrollment or assignment, invite |
| `attach` | a Person exists in the system but has no Membership with this role here | `invited` Membership (no linking until claim, A7), enrollment or assignment, invite |
| `add_to_run` | an active Membership with this role exists, but not this Run | enrollment or assignment only; no invite |
| `no_change` | already enrolled in or assigned to this Run with an active Membership | nothing |
| `reinvite` | an `invited` Membership exists with an unclaimed or expired invite | a new invite (re-invite revokes older tokens, A7) |
| `reject` | invalid row | nothing; the reason codes below |

### Reject reason codes

| Code | Reason |
|---|---|
| `row.email_invalid` | missing or not an email |
| `row.role_invalid` | not `learner` or `instructor` |
| `row.run_unknown` | no Run with this key in this tenant |
| `row.run_closed` | the Run is `closed` or `archived` |
| `row.adult_unconfirmed` | `per_row` mode and `adult_confirmed` is not a yes value. The message says which column to fill. |
| `row.duplicate_in_file` | the same `(email, run)` appears earlier in the file |
| `row.external_id_conflict` | `external_user_id` is already recorded for a different email in this tenant |
| `row.suppressed` | the address is on `email_suppression` (A12) |
| `row.group_unknown` | `group` is not a key in this Run |
| `row.role_conflict` | the Person is a learner in this Run and the row makes them its instructor, or the reverse |
| `row.too_long` | a field exceeds its limit (email 254, names 100, ids 100) |

Every reason has a plain, actionable message for the preview screen (F).

## D5. Data model (migration `0007_people`)

| Table | Columns | Notes |
|---|---|---|
| `roster_import` | `id`, `tenant_id`, `status` (`previewed|committing|committed|rolled_back|expired|failed`), `default_run_id?`, `file_sha256`, `row_count`, `counts` (jsonb by outcome), `preview_hash`, `mapping` (jsonb, the mapping used), `adult_confirmation` (`per_row|importer_attests`), `attested_by_membership_id?`, `created_by_membership_id`, `created_at`, `committed_at?`, `rollback_until?`, `rolled_back_at?` | one row per upload |
| `roster_import_row` | `id`, `tenant_id`, `import_id`, `line_no`, `email`, `display_name?`, `role_key`, `run_id?`, `external_user_id?`, `group_id?`, `outcome`, `reasons` (jsonb array of codes), `person_id?`, `membership_id?`, `enrollment_id?`, `assignment_id?`, `invite_id?`, `created_flags` (jsonb: which of these rows the commit created) | the commit records exactly what it created, so rollback undoes only that |

- **Columns on existing tables (expand only, G §4.2):**
  - `enrollment.created_by_import_id?` and `assignment.created_by_import_id?`, for provenance
    and rollback.
  - `membership.external_ids` already exists (`ddl.py:272` [V]). It stores
    `{"<system_of_record>": "<external_user_id>"}` (IP-D23).
- **Composite foreign keys** `(tenant_id, …)` on every reference. The catalog test covers
  both new tables (I1).
- **Privileges:** `aven_app` gets `INSERT`, `SELECT` and `UPDATE` on both tables (status
  and result columns change). Rows are never deleted by the app.
- **Retention [P].** Row detail (`email`, `display_name`) is needed for the preview and the
  rollback window. After `rollback_until` plus 30 days, a job sets both to null and keeps
  the outcome counts and ids. The retention period itself is a Q-C item.

## D6. Services and flows

New module `deeptutor/institution/people/` with `roster.py`, `service.py` and `pg.py`.
Routers only parse and map (G §5.3).

### Upload and preview

`POST /api/inst/roster-imports` (multipart: `file`, `default_run?`, `attest_adult?`):
1. `authorize(people.import, Resource("run", run_id))` for the default Run, then again for
   every Run the file names. Advisors may import into any Run in the tenant; the role list
   is already limited to learner and instructor (D4).
2. Size and row caps (D7). Parse. Apply the tenant mapping.
3. Classify every row (D4) against the current database, **read-only**. No Person,
   Membership or invite is written.
4. Store `roster_import` (`previewed`) and its rows, plus `preview_hash`: a SHA-256 over the
   normalised rows and the database facts each outcome depended on (existing Person ids,
   Membership status, enrollment and assignment ids for the named Runs).
5. Audit `roster.preview` with the counts only, never emails.
6. Response: import id, counts by outcome, rows with outcomes and reasons, ignored columns.

`importer_attests` mode needs `attest_adult=true` on upload. The importer's Membership is
recorded in `attested_by_membership_id`, and the audit row says "attested that all rows are
18+". The attestation is a person's statement, so it is never set by an AI component (I8).

### Commit

`POST /api/inst/roster-imports/{id}/commit`:
1. `authorize(people.import, …)` again, as at upload.
2. Lock the import (`SELECT … FOR UPDATE`). It must be `previewed` and younger than the
   preview TTL (D7). Otherwise `roster.state` (409) or `roster.expired` (409).
3. Recompute the preview hash. A mismatch → `roster.stale` (409), and the client must
   re-upload. Nothing is written.
4. In **one transaction** (I7), for each non-reject row in file order:
   - Person: reuse the global row for the email, or create it `pending`
     (`PersonRepository.create`, as `create_invite` does). There are never two Persons for
     one email: `person.primary_email` is unique (A5).
   - Membership: reuse or create, as `create_invite` does. `external_ids` is merged.
     `display_name` is set on a *pending* Person only. A verified Person's name belongs to
     them.
   - Learner: create the enrollment with `status = pending`. Instructor: create the
     `instructs` assignment, with `valid_from = now`.
   - Group: add a `person_group_member` row.
   - Invite: for `create`, `attach` and `reinvite`, the existing `create_invite` path
     inserts the invite and queues one `outbound_email` row (A12).
   - Write the produced ids and `created_flags` back to the row.
5. Set `committed`, `committed_at` and `rollback_until`. Audit `roster.commit` with counts.
6. **After commit**, enqueue one `mail.send` job per queued email. If enqueueing fails, the
   rows stay `queued`, and `deeptutor inst mail resend-queued` re-dispatches them (S2
   behaviour, ledger [V]).

A second commit of the same import is refused by the status check. That makes commit
idempotent.

### Claim activates enrollment (change to the S2 claim)

Today a claim sets the Membership `active`
(`deeptutor/institution/invites.py:226-231` [V]). In the same transaction, the claim now
also sets that Membership's `pending` enrollments to `active` with `started_at = now`. An
instructor's assignment is already effective, but `authorize` still requires an active
Membership, so an unclaimed instructor has no access.

### Rollback

`POST /api/inst/roster-imports/{id}/rollback`, allowed while `now < rollback_until`:
- For each row, undo only what `created_flags` says the commit created, and only if the
  Person has not claimed:
  - revoke the open invite;
  - end the `invited` Membership the import created;
  - set an enrollment it created to `ended`;
  - end an assignment it created (`valid_to = now`);
  - remove its group member row.
- **Rows whose Person has claimed are kept** and listed as `kept_claimed`. A claimed learner
  may already have evidence (E), and evidence rows must never lose their enrollment.
  Withdrawing such a person is a deliberate per-person action (below).
- Pending Person rows stay. They are global, hold no membership afterwards, and can be
  invited again later.
- Audit `roster.rollback` with counts. Status becomes `rolled_back`.

This refines CUJ 3's "restores the pre-import state". The state is restored for everyone who
has not yet accepted. The index reconciliation records this (D11).

### Per-person operations

| Route | Permission | Effect | Audit |
|---|---|---|---|
| `POST /api/inst/runs/{run_key}/assignments` (`membership_id`, `relation`) | `people.manage` | create an `instructs`, `coordinates` or `mentors` assignment for an instructor Membership | `assignment.create` |
| `DELETE /api/inst/assignments/{id}` | `people.manage` | `valid_to = now` | `assignment.end` |
| `POST /api/inst/enrollments/{id}/withdraw` (`reason`) | `people.manage`; advisor allowed | `withdrawn`, `ended_at = now`; access ends on the next request | `enrollment.withdraw` |
| `POST /api/inst/enrollments/{id}/transfer` (`to_run`) | `people.manage` | old row `transferred`; new `active` row in `to_run` (IP-D23 transfer) | `enrollment.transfer` |
| `POST /api/inst/members/{id}/end` (`reason`) | `people.manage` | Membership `ended`, all its enrollments `ended`, its assignments ended, sessions for that tenant revoked; enqueue `person.departure` (E) for learners | `membership.end` |
| `POST /api/inst/groups/{key}/members` / `DELETE …` | `people.manage` | group membership | `group.member_add` / `remove` |

- **Revocation timing.** `resolve_context` already re-checks the Membership and enrollment
  on every request and job (`deeptutor/institution/contexts.py:119-128` [V]). Every row
  above therefore takes effect on the next request (IP-D27).
- **Departure trigger.** `membership.end` enqueues the `person.departure` job with
  `context_task` (ledger S2 [V]). The job's principal is `system`, and its payload carries
  `tenant_id` and the ended Membership id. E §E9 defines what the job does. Until S7 lands,
  the job is registered and records `departure.pending_export`.

### Read models (for F)

| Route | Permission | Returns |
|---|---|---|
| `GET /api/inst/people?run=&role=&status=&q=` | `people.read` (owner, admin, advisor) | Memberships with name, email, role label, status, invite delivery status (`invite_status`, `invites.py:244` [V]), enrolled Runs or assigned Runs; paginated |
| `GET /api/inst/runs/{run_key}/people` | `people.read` (instructor: assigned Run only) | learners and instructors of the Run; instructors see names, not emails |
| `GET /api/inst/roster-imports`, `GET /api/inst/roster-imports/{id}` | `people.import` | imports and rows with outcomes |

## D7. Limits

| Limit | Value | Reason |
|---|---|---|
| File size | 2 MiB | well above a cohort roster; bounds parsing cost |
| Rows per file | 2,000 | 4× the largest plausible cohort; keeps one commit transaction small |
| Preview TTL | 24 h | a stale preview is refused anyway; this bounds the row detail kept for abandoned uploads |
| Rollback window | 72 h after commit [P] | covers a weekend correction; owner may change it through `policy.roster.rollback_hours` |
| Concurrent previews per tenant | no limit; commit holds a tenant-level advisory lock | two commits cannot interleave |

The values are platform limits, not customer facts, so D sets them. The rollback window is
the only one marked for owner confirmation.

**CSV export safety.** Any CSV the platform produces from these rows (F's export) prefixes
cells that start with `=`, `+`, `-`, `@`, tab or carriage return with `'`, to block formula
injection.

## D8. Permissions (additions to G §5.6)

| Permission | owner | admin | advisor | instructor | learner | Relationship |
|---|---|---|---|---|---|---|
| `people.import` | ✓ | ✓ | ✓ | — | — | rows limited to learner and instructor for every role (D4) |
| `people.read` | ✓ | ✓ | ✓ | ✓ | — | instructor: Runs they `instructs` |
| `people.manage` (existing) | ✓ | ✓ | withdraw only [P] | — | — | — |

- Advisor and withdrawal: Fintech's programme lead is an advisor (decision review 05 §2
  [V]) and needs to correct a cohort. The advisor gets
  `people.manage` for `enrollment.withdraw` only, through a relationship check that inspects
  the action. **Owner to confirm.**
- Operators hold no row, as before (I11).
- Every route calls `authorize`; the route-inventory test (G §5.6) covers the new routes.

## D9. Readiness and gates

- New template fact in `professional-programme@1.1.0`: `adult_confirmation_basis`
  (gate `apply`). Its value names the basis Fintech gives in C4, e.g. "LMS registration
  requires 18+". `policy.roster.adult_confirmation = importer_attests` is accepted at apply
  only when this fact is stated. This stops the weaker mode from being switched on without
  a recorded reason.
- The existing go-live fact `roster_source` (B5) stays the gate for using a real roster in
  production.
- Template version bump: `1.0.0` stays loadable for existing releases. `1.1.0` adds the fact
  and the `policy.roster` keys. The `set_policy` operation gains a typed `roster` field
  (`columns`, `adult_confirmation`, `rollback_hours`). Today it accepts free-form
  `visibility` and `quotas` dicts (`deeptutor/institution/config/ops.py:186-190` [V]).

## D10. Error codes (additions to G §5.8)

| Code | HTTP | When |
|---|---|---|
| `roster.too_large` | 413 | over the size or row cap |
| `roster.unreadable` | 422 | not UTF-8, no header, unbalanced quotes |
| `roster.missing_column` | 422 | a required canonical column has no mapped header |
| `roster.attestation_required` | 422 | `importer_attests` mode without `attest_adult` |
| `roster.state` | 409 | commit or rollback in the wrong status |
| `roster.stale` | 409 | the preview hash no longer matches |
| `roster.expired` | 409 | preview TTL or rollback window passed |

## D11. Reconciliation with A, B, C and G

| Item | Change | Why |
|---|---|---|
| G §4.1 "C2 (roster format) and C5 (age confirmation)" | read as C3 and C4 | checklist numbering (D2) |
| B2 People family `create_assignment` | withdrawn from the config vocabulary; replaced by the D6 route | people stay out of config files (B2's own rule) |
| A7 claim | also activates the Membership's `pending` enrollments | D6 |
| CUJ 3 "rolling back restores the pre-import state" | for everyone who has not claimed; claimed rows are listed and kept | evidence must keep its enrollment (I6) |
| G §5.6 permission table | adds `people.import`, `people.read` | D8 |

No IP decision is reopened.

## D12. Files (S6)

| Path | Change |
|---|---|
| `deeptutor/institution/db/ddl.py`, `db/tables.py`, `db/migrations/versions/0007_people.py`, `db/privileges.py` | two tables, two columns, grants |
| `deeptutor/institution/people/{__init__,roster,service,pg}.py` | D4–D6 |
| `deeptutor/institution/invites.py` | claim activates pending enrollments |
| `deeptutor/institution/authz/permissions.py`, `authz/__init__.py` | D8 |
| `deeptutor/institution/config/ops.py`, `templates/professional-programme@1.1.0.yaml` | typed `policy.roster`, new fact |
| `deeptutor/institution/jobs.py` | `person.departure` task (body completed in E) |
| `deeptutor/api/routers/institution_people.py` | D6 routes |
| `web/lib/institution-api.ts` | typed client for D6 (screens are F) |
| `spec/backend/institution.md` | contract update in the same change |
| `tests/institution/test_roster.py`, `test_people_ops.py` | D13 |

## D13. Tests that define "done" for D

1. **Preview writes nothing.** After a preview, the `person`, `membership`, `invite`,
   `enrollment` and `assignment` counts are unchanged.
2. **Outcomes.** A golden CSV produces each outcome in D4 and each reject code.
3. **No duplicate Persons.** The same email in two imports, in two Runs and with different
   case gives one Person. An existing *verified* Person gets an `invited` Membership and must
   sign in to claim (A7 behaviour unchanged).
4. **Adult rule.** `per_row` mode rejects rows without confirmation with an actionable
   message. `importer_attests` without the readiness fact fails at release apply. With the
   attestation flag missing, the upload is refused.
5. **Commit.** One transaction: a failure injected at row N leaves no rows and no audit.
   The second commit is refused. A stale preview is refused with nothing written.
6. **Invites.** One `outbound_email` per created or attached row. Raw tokens never appear
   in the database or job payload (S2 property, re-asserted).
7. **Claim activates enrollment.** After claim the learner can open the cohort context.
   Before claim `POST /contexts` refuses.
8. **Rollback.** Unclaimed rows are fully reverted. Claimed rows are kept and listed.
   Rollback after the window is refused.
9. **Per-person operations.** Withdraw, transfer, end and assignment take effect on the next
   request (`resolve_context` refuses). `membership.end` enqueues `person.departure`.
10. **Authorization.** A learner, an operator and an instructor cannot import. An
    instructor sees only assigned Runs' people and no emails. Cross-tenant ids return 404.
    Every refusal is audited.
11. **Two tenants.** An import in tenant A cannot name tenant B's Run, and B's Person
    memberships are untouched.
12. **Log scan.** No email address or name appears in logs or audit `detail`.
13. **CSV formula guard** on any exported cell.
14. **CUJ 3 in Playwright** (with F): upload, preview, commit, rollback.
