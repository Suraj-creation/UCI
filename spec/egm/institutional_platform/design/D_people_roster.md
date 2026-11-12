# Sub-draft D — People Provisioning and Roster Import

Part of [design_draft_institutional_platform.md](../design_draft_institutional_platform.md).
Slice: **S6** ([G §4.1](G_detailed_implementation.md#41-slices-and-dependencies)).

**Binding invariants:** I1, I2, I3, I5, I6, I7, I8, I9, I11, I13.
**Decisions implemented:** IP-D07 (adult only, per person), IP-D23 (external system of
record), IP-D26 (roster import, inbox-bound invites, no auto-link), IP-D27 (revocation on
the next request), IP-D38 (PostgreSQL decides institutional access).
**Goals and journeys:** G6; CUJ 3; the membership-end trigger of CUJ 9.

**Status:** revision 2, 2026-11-12, after the fresh review
([goldfish_review_D.md](../goldfish_review_D.md), 38 findings, all resolved in §D15).
Awaiting owner approval. No S6 code exists.

Evidence markers follow G: **[V]** verified in the repository on 2026-11-12 with
`path:line`; **[P]** proposed; **[U]** unverified.

--------------------------------------------------------------------------------

## D1. Problem this sub-draft solves

S2–S5 can create one person at a time: `create_invite` makes a pending Person, an
`invited` Membership and a queued invite email, and audits `invite.create`
(`deeptutor/institution/invites.py:107-142` [V]). Nothing else can put people into a
cohort:
- `education.enroll()` exists, creates `active` enrollments, and is called only by tests
  (`deeptutor/institution/education/__init__.py:40-55` [V]).
- `create_assignment` was left out of S4 because it references people (ledger S4 [V]). An
  instructor cannot be assigned to a Run in the product today.
- No route enrolls, withdraws, transfers, ends a membership or forms a group.

CUJ 3 needs a lead to upload a cohort roster, review a preview, commit it, and undo it. Its
"Then" also rejects rows lacking adult confirmation with an actionable reason. G6 requires
no duplicate Persons and email-bound, single-use invites with a 7-day expiry.

## D2. Fintech inputs and what they change

G §4.1 and the index's S6 row name the prerequisites as "Fintech answers C2 (roster format)
and C5 (age confirmation)". The Fintech checklist numbers them as **C3** (roster export) and
**C4** (all learners 18+). C2 is per-cohort session variation, and C5 is content rights
([decision review 05 §1](../decision_review_20261108/05_fintech_pilot_mapping.md) [V]).
This draft uses the checklist numbers. Both labels are corrected in D14.

None of these answers changes the schema:

| Fintech answer | Becomes | Until stated |
|---|---|---|
| C3 roster columns | `policy.roster.columns`, set by release (B4): canonical column → Fintech's header | canonical headers (D4) |
| C4 adults only | an `adult_confirmed` column per row (D4); Fintech's export or a manual column supplies it | rows without it are rejected |
| C8 instructors per cohort | `role = instructor` rows | — |

**Committing a roster requires the readiness fact `roster_source` to be stated** (B5; D9).
S6 can therefore be built and tested before the answers arrive, but no real roster can be
committed until an owner records where rosters come from.

## D3. Scope

**In scope (S6):**
- roster import: upload → preview → commit → rollback within a window;
- per-person operations:
  - enroll an existing Membership;
  - withdraw, re-enroll and transfer;
  - assign or unassign an instructor;
  - end a membership;
  - group membership;
- a `create_group` configuration operation (structure only);
- people read models for the dashboard (F);
- a durable departure record that E's export job consumes.

**Out of scope:**
- **Operator access to rosters.** A roster is learners' personal data, so there is no
  operator command (I11, A8).
- **People in configuration files.** People never appear in `aven.config/v1` files (B2).
  B2's `create_assignment` operation is therefore **withdrawn** from the config vocabulary
  and replaced by the assignment route (D6). Its `unit` and `definition` targets and its
  `coordinates` and `mentors` relations have no pilot use, so they are dropped. The
  `assignment` table keeps the columns.
- **Roster-driven transfers.** A transfer is a per-person action in the pilot (D6). A
  learner who appears in a new cohort's roster while active in another Run is shown with
  the warning `also_active_in` and is added to the new Run, not moved. The 05 mapping note
  "transfer driven by roster" is amended in D14.
- **Importer attestation of age.** One attestation for a whole file would amount to the
  tenant-level adult flag that IP-D07 rejected. S6 accepts **per-row confirmation only**.
- **Departure export contents.** E9 owns them. D creates the trigger record only.
- **LMS sync, OneRoster REST, SCIM, SSO** (Non-Goals). **Minors** (IP-D07):
  `membership.age_class` keeps its `adult`-only check (`ddl.py:278` [V]).

## D4. Roster file format and row outcomes

### Columns (OneRoster-shaped, IP-D26)

| Canonical column | Required | Meaning | OneRoster analogue |
|---|---|---|---|
| `email` | yes | the invite address; normalised lowercase | `email` |
| `given_name`, `family_name` | no | the display name of a *new* pending Person | `givenName`, `familyName` |
| `role` | yes | `learner` or `instructor` | `role` |
| `run` | yes, unless the upload names a default Run | Run key | `classSourcedId` |
| `external_user_id` | no | the id in the institution's system of record | `sourcedId` |
| `adult_confirmed` | yes for learners | case-insensitive `yes`, `y`, `true`, `1` | — |
| `group` | no | a `person_group` key belonging to the row's Run | — |

- **Mapping.** `policy.roster.columns` maps canonical names to the institution's headers.
  Unmapped canonical columns use their own names. Unknown columns are ignored and listed.
- **Instructors and age.** Instructor rows do not need `adult_confirmed`: instructors are
  staff, and the age policy (`adult_only`, B3) covers the environment. Every Membership is
  still `age_class = adult`.
- **Roles.** Only `learner` and `instructor` may be imported, by every importer. `owner`,
  `admin` and `advisor` come from single invites (A7). A file can never escalate a role.
- **Encoding.** UTF-8 (a BOM is accepted), RFC 4180, a header row first.
- **Names are sanitised.**
  - Control and bidirectional-override characters are stripped.
  - A name containing `@`, `://` or `www.` is rejected with `row.name_invalid`. Names are
    rendered in invite emails (A12), so this blocks phishing text.
  - Names apply only to a newly created pending Person. A Person's existing name is never
    overwritten.
- **The raw file is not kept.** Only parsed rows are stored (D5).

### Outcome model

Each row gets a **membership action** and a **Run action**. The preview shows a public
outcome derived from both.

| Existing Membership for (Person, role) in this tenant | Membership action |
|---|---|
| none (whether or not the Person exists elsewhere) | `invite` — create an `invited` Membership and an invite |
| `invited` or `pending`, with a usable invite (unclaimed, unrevoked, unexpired, delivery not failed) | `keep_invite` — no new email |
| `invited` or `pending`, invite expired, revoked or undeliverable | `reinvite` — issue a new invite |
| `active` | `none` |
| `suspended` | **reject** `row.member_suspended` ("Suspended by an administrator. Restore from People.") |
| `ended` | **reject** `row.member_ended` ("This person left. Re-invite them from People.") |

| Role | Existing row in this Run | Run action |
|---|---|---|
| learner | none | `enroll` |
| learner | `pending` or `active` | `none` |
| learner | `withdrawn`, `ended` or `transferred` | `re_enroll`: update the same row; the previous status is recorded for rollback |
| instructor | no open `instructs` assignment | `assign` |
| instructor | open assignment | `none` |

**Enrollment status follows the Membership:**
- If the Membership is `active` after the row, the enrollment becomes `active` with
  `started_at = now`.
- Otherwise it becomes `pending`, and the claim activates it (D6).

So an active learner added to a second cohort can open it at once.

**Public outcomes in the preview:**

| Outcome | When |
|---|---|
| `invite` | `invite` or `reinvite` |
| `already_invited` | `keep_invite` with a Run action |
| `add_to_run` | membership `none` and Run action `enroll`, `re_enroll` or `assign` |
| `no_change` | both actions `none` |
| `reject` | any reject reason |

`invite` deliberately does not say whether a Person already exists. `person` is global
(A5), so separate "create" and "attach" outcomes would tell an importer which addresses hold
an AVEN account. That distinction stays server-side.

Informational warnings never block a row:
- `also_active_in: <run keys>`: the learner is active in another Run of the same
  Definition;
- `ignored_name`: names given for an existing Person.

### Reject reasons

| Code | Reason |
|---|---|
| `row.email_invalid` | missing or not an email |
| `row.role_invalid` | not `learner` or `instructor` |
| `row.run_unknown` | no Run with this key in this tenant |
| `row.run_closed` | the Run is `closed` or `archived` |
| `row.adult_unconfirmed` | a learner row without a yes value. The message names the mapped column. |
| `row.duplicate_in_file` | the same `(email, run)` appears earlier |
| `row.external_id_conflict` | `external_user_id` is already recorded for a different email in this tenant |
| `row.external_id_changed` | this Membership already holds a different id for the same system of record |
| `row.undeliverable` | the address cannot receive email. The reason (bounce, complaint, manual) is not shown, because suppression is global (G §5.1). |
| `row.group_unknown` | `group` is not a group of the row's Run |
| `row.role_conflict` | a learner row for a Run where the Person is instructor, or the reverse |
| `row.member_suspended`, `row.member_ended` | above |
| `row.name_invalid`, `row.too_long` | name rules; email 254, names 100, ids 100 |
| `row.person_disabled` | the Person is `disabled` (A5) |

## D5. Data model (migration `0007_people`)

| Table | Columns |
|---|---|
| `roster_import` | `id`, `tenant_id`, `status` (`previewed|committed|rolled_back|expired|failed`), `default_run_id?`, `file_sha256`, `row_count`, `counts` (jsonb by public outcome), `preview_hash`, `mapping` (jsonb), `policy_release_id` (the release that last set `policy.roster`), `created_by_membership_id`, `created_at`, `expires_at`, `committed_at?`, `rollback_until?`, `rolled_back_at?`, `error_code?`, `pii_purged_at?` |
| `roster_import_row` | `id`, `tenant_id`, `import_id`, `line_no`, `email?`, `display_name?`, `role_key`, `run_id?`, `external_user_id?`, `group_id?`, `outcome`, `membership_action`, `run_action`, `reasons` (jsonb), `warnings` (jsonb), `person_id?`, `membership_id?`, `enrollment_id?`, `assignment_id?`, `group_member_id?`, `invite_id?`, `undo` (jsonb: what the commit created or changed, with prior values), `rollback_result?` |
| `departure` | `id`, `tenant_id`, `membership_id`, `status` (`pending|exported|failed`), `attempts`, `last_error?`, `created_at`, `updated_at` |

Changes to existing tables, all expand-only (G §4.2):
- `enrollment.created_by_import_id?` and `assignment.created_by_import_id?`.
- **Partial unique index** on `assignment (tenant_id, membership_id, relation, target_type,
  target_id) WHERE valid_to IS NULL`. Today the table has no uniqueness (`ddl.py:339-355`
  [V]), so a duplicate could keep access alive after an unassign.
- `person_group_member` gains `added_at` and `removed_at`. Removal sets `removed_at`; rows
  are never deleted (G §5.1).
- `membership.external_ids` (exists, `ddl.py:272` [V]) stores
  `{"<system_of_record>": "<external_user_id>"}`. The key is the Run's
  `system_of_record`, or `policy.roster.system_of_record`.

Other rules:
- **Privileges.** The new tables join a new `NO_DELETE_TABLES` list beside
  `APPEND_ONLY_TABLES` (`db/catalog.py` [V], applied in `db/privileges.py:40-46` [V]), so
  `aven_app` has INSERT, SELECT and UPDATE but no DELETE.
- **Composite foreign keys** throughout. The catalog test covers the new tables (I1).
- **Retention [P]:**
  - A never-committed import's row PII (`email`, `display_name`) is nulled at
    `expires_at` + 24 h.
  - A committed or rolled-back import's row PII is nulled at `rollback_until` + 30 days.
  - Counts, actions and ids are kept.
  - A pending Person left with no Membership by a rollback is listed for the Q-C retention
    decision, not deleted by S6.
  - A daily job (`roster.purge`, system principal) does this work.

## D6. Services and flows

New package `deeptutor/institution/people/` (`roster.py`, `service.py`, `pg.py`). Routers
only parse and map (G §5.3).

### Refactor of the S2 primitives

- **`create_invite` is split** into `ensure_membership(conn, ctx, email, role_key, unit_id)`
  and `issue_invite(conn, ctx, membership_id)`. Both enforce the role ceiling. The existing
  single-invite behaviour and route are unchanged and keep their tests. Import calls the two
  parts directly, because it needs the Membership id before it can create enrollments.
- **`education.enroll()`** gains a `status` argument and a `re_enroll` path that updates an
  existing row.

### Upload and preview

`POST /api/inst/roster-imports` (multipart: `file`, `default_run?`):
1. `authorize(people.import, …)` for each Run the file names. Assigning instructors also
   needs `people.assign` (D8).
2. Size and row caps; at most 5 open previews per tenant; upload rate limit (D7).
3. Parse, map, sanitise. Classify every row **read-only**. No Person, Membership, invite,
   enrollment or assignment is written.
4. Store `roster_import` (`previewed`, `expires_at = now + 24 h`) and its rows.
5. Compute `preview_hash`: SHA-256 over the normalised rows plus every fact any row's
   outcome or commit precondition read. That covers:
   - Person id and status;
   - Membership id and status;
   - the open invite's id, expiry and delivery status;
   - suppression;
   - Run id and status;
   - enrollment and assignment ids and status;
   - group ids;
   - external ids;
   - `policy_release_id`.
6. Audit `roster.preview` with counts only.
7. Return the import id, counts, rows with public outcome, reasons and warnings, and the
   ignored columns. **The preview never returns stored Person data** (names, verification,
   other memberships). It shows only what the file contained and the outcome.

### Commit

`POST /api/inst/roster-imports/{id}/commit`:
1. Authorize as at upload, plus the `roster_source` readiness gate (D9).
2. Take the tenant-level advisory lock `roster:<tenant_id>`. Lock the import row.
   - `committed`: return **200 with the stored result**, so a retried commit is safe.
   - `rolled_back`, `failed` or `expired`: `roster.state` (409).
   - `previewed` past `expires_at`: set `expired`, then `roster.expired` (409).
3. Recompute the hash under the lock. A mismatch → `roster.stale` (409); nothing is written.
4. In **one transaction** (I7), for each non-reject row in file order:
   - `ensure_membership`, then `issue_invite` for `invite` or `reinvite`. Never for
     `keep_invite`.
   - Run action:
     - `enroll`: insert with the status rule above.
     - `re_enroll`: update the row, recording the prior status and timestamps in `undo`.
     - `assign`: insert an `instructs` assignment, `valid_from = now`.
   - Group: insert a `person_group_member` row.
   - Merge `external_ids`.
   - Write ids and `undo` to the row.

   Any precondition error raised inside the transaction is mapped to `roster.stale` (409),
   never 500. Examples: `mail.suppressed` or `invite.already_member` from a concurrent single
   invite.
5. Set `committed`, `committed_at` and `rollback_until`. Audit `roster.commit` with counts.
6. **After commit**, enqueue one `mail.send` job per queued email. A failed enqueue leaves
   rows `queued`, and `deeptutor inst mail resend-queued` re-dispatches them (S2, ledger
   [V]).

If the transaction fails, a separate transaction sets `failed` and `error_code`.

### Claim activates enrollment (change to the S2 claim)

The claim locks the invite, then the Membership `FOR UPDATE`, then sets the Membership
`active` (`invites.py:194-231` [V]). In the same transaction it now also sets that
Membership's `pending` enrollments to `active` with `started_at = now`.

### Rollback

- `GET /api/inst/roster-imports/{id}/rollback-plan` is a dry run that returns, per row, what
  would be undone and what would be kept, with reasons (F8).
- `POST /api/inst/roster-imports/{id}/rollback` is allowed while `now < rollback_until`. It
  takes the tenant advisory lock, then works through the rows in file order. For each row
  it locks the **recorded** `invite_id`, then the Membership `FOR UPDATE` (the claim's
  order, so the two never interleave), and applies:

| Created or changed by this import | Undone when | Undo | Otherwise kept as |
|---|---|---|---|
| invite (`invite_id`) | unclaimed | revoke **that invite only** | `kept_claimed` |
| Membership (created by this import) | its recorded invite is unclaimed, **and** no enrollment, assignment or open invite outside this import references it | `ended` | `kept_dependent` |
| enrollment (`enroll`) | no ContextRef exists for (Membership, Run) and no evidence references it (S7) | `ended` | `kept_used` |
| enrollment (`re_enroll`) | same | restore the recorded prior status and timestamps | `kept_used` |
| assignment | — | `valid_to = now` | — |
| group member | — | `removed_at = now` | — |

- Pending Person rows stay (D5 retention).
- Audit `roster.rollback` with counts by result. Status becomes `rolled_back`.

This refines CUJ 3's "restores the pre-import state". The state is restored for every row
that nobody has acted on. A claimed invite, an opened cohort context or recorded evidence
is kept and listed, because evidence must keep its enrollment (I6). See D14.

### Per-person operations

| Route | Permission | Effect | Audit |
|---|---|---|---|
| `POST /api/inst/runs/{run_key}/enrollments` (`membership_id`) | `people.enroll` | enroll, or re-enroll, a learner Membership; status follows the Membership | `enrollment.create` |
| `POST /api/inst/enrollments/{id}/withdraw` (`reason_code`) | `people.enroll` | `withdrawn`, `ended_at = now` | `enrollment.withdraw` |
| `POST /api/inst/enrollments/{id}/transfer` (`to_run`) | `people.enroll` | source → `transferred`; target created or re-enrolled with the **source's** status (`pending` stays `pending`); closed or archived targets refused | `enrollment.transfer` |
| `POST /api/inst/runs/{run_key}/assignments` (`membership_id`) | `people.assign` | `instructs` assignment for an instructor Membership; idempotent (an open one is returned) | `assignment.create` |
| `DELETE /api/inst/assignments/{id}` | `people.assign` | `valid_to = now` | `assignment.end` |
| `POST /api/inst/members/{id}/end` (`reason_code`) | learner Membership: `people.end_learner`; any other: `people.manage` | D6 "Ending a membership" | `membership.end` |
| `POST /api/inst/groups/{key}/members`, `DELETE /api/inst/groups/{key}/members/{membership_id}` | `people.enroll` | add a member, or set `removed_at` | `group.member_add` / `group.member_remove` |
| `POST /api/inst/invites/{id}/resend` | `people.invite` | `issue_invite` for that Membership (re-invite revokes older tokens, A7) | `invite.create` |

- **Reason codes.** `reason_code` is an enum: `left_programme`, `transferred_out`,
  `duplicate_account`, `administrative`, `other`. There is no free-text reason, because
  free text could carry health or financial data into audit (A9).

### Ending a membership

1. **Owner protection.**
   - Only an `owner` may end an `owner` Membership.
   - The last active `owner` cannot be ended.
   - Nobody may end their own Membership through this route.
   - Owner re-creation is operator-only (A7), so these rules prevent lockout and takeover.
2. Membership → `ended`, `valid_to = now`.
3. Its `pending` and `active` enrollments → `ended`. Rows already `withdrawn` or
   `transferred` keep their history.
4. Its open assignments → `valid_to = now`.
5. Sessions are revoked only if the Person holds no other active Membership in the tenant.
   Per-request checks already cut access to this Membership's contexts (IP-D27,
   `contexts.py:119-128` [V]).
6. For a learner Membership: insert a `departure` row (`pending`) in the same transaction.
   After commit, enqueue the `person.departure` job with the system principal `departure`.
   That principal is added to `SYSTEM_JOB_PRINCIPALS` (`jobs.py:28` [V]). If enqueueing
   fails, the row stays `pending`, and `deeptutor inst departures resend` re-dispatches
   pending rows. E §E9 defines the job body. Until S7, it sets `failed` with
   `last_error = export_unavailable`, and the row remains retryable.

Withdrawal from a learner's last active Run does **not** end the Membership and does not
start a departure. Only `membership.end` does (D14 owner question 6).

### Read models (for F)

| Route | Permission | Returns |
|---|---|---|
| `GET /api/inst/people?run=&role=&status=&q=` | `people.read` (owner, admin, advisor) | Memberships: name, email, role label, status, invite delivery status (`invite_status`, `invites.py:244` [V]), enrolled or assigned Runs; paginated |
| `GET /api/inst/runs/{run_key}/people` | `people.read`; instructor: assigned Run only | learners and instructors of the Run; **instructors see names only, no emails** |
| `GET /api/inst/roster-imports`, `GET /api/inst/roster-imports/{id}` | `people.import` | imports and rows (row PII until purged) |

Owners, admins and advisors see full emails everywhere. They hold the roster already.
Instructors never see emails.

## D7. Limits

| Limit | Value | Reason |
|---|---|---|
| File size | 2 MiB | well above a cohort roster |
| Rows per file | 2,000 | 4× the largest plausible cohort; keeps one commit transaction small |
| Open previews per tenant | 5 | bounds PII held for abandoned uploads |
| Uploads | 20 per hour per Membership (in-process limiter, the S2 pattern) | same |
| Preview TTL | 24 h | — |
| Rollback window | 72 h after commit [P] | covers a weekend correction; `policy.roster.rollback_hours` may change it |

- **Mail volume.** A 2,000-row commit queues up to 2,000 `mail.send` jobs. SES throttling
  must surface as a transient error that Procrastinate retries. S6 verifies the S2 mailer
  classifies throttling as `TransientMailError` [U], and adds the mapping if it does not.
- **CSV export safety.** Any CSV the platform produces from these rows (F, E) prefixes cells
  starting with `=`, `+`, `-`, `@`, tab or carriage return with `'`.

## D8. Permissions (amends G §5.6)

| Permission | owner | admin | advisor | instructor | learner | Relationship |
|---|---|---|---|---|---|---|
| `people.import` | ✓ | ✓ | ✓ | — | — | rows limited to learner and instructor (D4) |
| `people.read` | ✓ | ✓ | ✓ | ✓ | — | instructor: Runs they `instructs`, names only |
| `people.enroll` | ✓ | ✓ | ✓ | — | — | learner Memberships only |
| `people.assign` | ✓ | ✓ | ✓ [P] | — | — | instructor Memberships only |
| `people.end_learner` | ✓ | ✓ | ✓ | — | — | learner Memberships only |
| `people.invite` (existing) | ✓ | ✓ | ✓ (learner, instructor) | — | — | role ceiling (A7) |
| `people.manage` (existing) | ✓ | ✓ | — | — | — | non-learner Memberships, session revocation |

- **Fintech's programme lead is an advisor** (05 §2 [V]). The lead's journeys need these
  rows: importing (CUJ 3), ending a learner (CUJ 9), and naming instructors per cohort
  (C8). The advisor powers are therefore explicit permissions, not relationship checks
  that inspect the action.
- **`people.assign` for advisors** lets the lead give an instructor read access to a
  cohort's evidence and shared conversations. **Owner to confirm (D14 question 1).** If
  refused, advisors' instructor rows are limited to `invite`, and the assignment waits for
  an owner or admin.
- Operators hold no row (I11). Every new route calls `authorize`, and the route-inventory
  test (G §5.6) covers it.

## D9. Readiness, policy and the group operation

- **Commit gate.** Commit requires the readiness fact `roster_source` to be stated (B5).
  The fact stays a `go_live` fact for go-live. It is additionally required at roster
  commit.
- **Template `professional-programme@1.1.0`.** It adds the typed `policy.roster` keys. No new
  readiness fact is needed: per-row confirmation needs none. `1.0.0` stays loadable.
- **`set_policy`.** It gains a typed `roster` field: `columns`, `system_of_record`,
  `rollback_hours`. Today `set_policy` takes free-form `visibility` and `quotas` dicts
  (`config/ops.py:186-190` [V]). E types those two.
- **`create_group` config operation** (B2 Education core family, structure only):
  `{op: create_group, key, run, label, purpose}`. It creates `person_group` rows, which
  already carry `created_by_release_id` (`ddl.py:614-625` [V]). Memberships of groups
  come from import or the group route, never from config (B2).

## D10. Error codes (additions to G §5.8)

| Code | HTTP | When |
|---|---|---|
| `roster.too_large` | 413 | over a size, row or open-preview cap |
| `roster.unreadable` | 422 | not UTF-8, no header, unbalanced quotes |
| `roster.missing_column` | 422 | a required canonical column has no mapped header |
| `roster.state` | 409 | commit or rollback in the wrong status |
| `roster.stale` | 409 | hash mismatch, or a precondition changed during commit |
| `roster.expired` | 409 | preview TTL or rollback window passed |
| `readiness.missing` | 409 | `roster_source` not stated |
| `membership.protected` | 409 | owner protection (D6) |

## D11. Files (S6)

| Path | Change |
|---|---|
| `deeptutor/institution/db/{ddl,tables,catalog,privileges}.py`, `db/migrations/versions/0007_people.py` | D5 |
| `deeptutor/institution/people/{__init__,roster,service,pg}.py` (new) | D4, D6 |
| `deeptutor/institution/invites.py` | split `create_invite`; the claim activates pending enrollments |
| `deeptutor/institution/education/__init__.py` | `enroll(status)`, re-enroll |
| `deeptutor/institution/authz/permissions.py`, `authz/__init__.py` | D8 |
| `deeptutor/institution/config/ops.py`, `config/executor.py`, `templates/professional-programme@1.1.0.yaml` | typed `policy.roster`, `create_group` |
| `deeptutor/institution/jobs.py` | `departure` system principal; `person.departure` and `roster.purge` tasks |
| `deeptutor/api/routers/institution_people.py` (**extend**; it exists) | D6 routes |
| `deeptutor_cli/institution.py` | `inst departures resend` |
| `web/lib/institution-api.ts` | typed client (screens are F) |
| `spec/backend/institution.md` | contract update in the same change |
| `tests/institution/test_roster.py`, `test_people_ops.py` | D12 |

## D12. Tests that define "done" for D

1. **Preview writes nothing.** The Person, Membership, invite, enrollment and assignment
   counts are unchanged.
2. **Outcome matrix.** A golden CSV covers every membership action × Run action pair and
   every reject code.
3. **No enumeration.** The preview response is identical for an unknown email and for an
   email held by a Person in another tenant. A suppressed address shows
   `row.undeliverable` with no reason.
4. **No duplicate Persons.** The same email across imports, Runs and letter case gives one
   Person. A verified Person must sign in to claim (A7 unchanged).
5. **Active learner, new cohort.** An active learner imported into a second Run can open it
   immediately. The enrollment is `active` and no invite is sent.
6. **Suspended or ended.** Both are rejected. An advisor cannot lift a suspension through
   any route.
7. **Re-import loop.** Commit, roll back, then re-import the same file: the commit
   succeeds, re-enrolling rows.
8. **Commit.**
   - A failure injected at row N leaves no rows and no audit, and the status is `failed`.
   - A retried commit returns the stored result.
   - A stale hash is refused, including suppression or Run-status changes after preview.
9. **Adult rule.** A learner row without confirmation is rejected with the column named.
10. **Rollback.**
    - Unclaimed rows are reverted.
    - Claimed, dependent and used rows are kept and listed.
    - Two imports on one Membership: rolling back the first leaves the second intact.
    - A concurrent claim and rollback never end an active Membership (race test with two
      connections).
    - Rollback after the window is refused.
    - The plan route matches the actual result.
11. **Claim activates enrollment.** Before claim, `POST /contexts` refuses. After claim it
    succeeds.
12. **Per-person operations.**
    - Enroll, withdraw, transfer, assign, unassign and end take effect on the next request.
    - A duplicate assignment create is idempotent, and unassign removes access.
    - Transfer preserves `pending`.
    - Owner protection holds in all three cases (D6).
    - `membership.end` writes a `departure` row and enqueues the job. A failed enqueue
      leaves it `pending` for `departures resend`.
13. **Authorization.**
    - Learners, operators and instructors cannot import.
    - Instructors see only assigned Runs' people, without emails.
    - Advisors can do each D8 action and nothing else.
    - Cross-tenant ids return 404, and every refusal is audited.
14. **Two tenants.** An import in tenant A cannot reference tenant B's Run or group.
15. **Privacy.** No email or name appears in logs or audit `detail`. The purge job nulls row
    PII on schedule. The CSV formula guard holds.
16. **CUJ 3 at the API level** in S6: upload, preview, commit, rollback, re-upload. The
    Playwright version runs in S8 (F15), and G §6.7 is amended to match.

## D13. Reconciliation with A, B, C, G, the index and 05

| Item | Change | Why |
|---|---|---|
| G §4.1 S6 row and the index S6 row: "C2 (roster format) and C5 (age confirmation)" | read as C3 and C4 | checklist numbering (D2) |
| B2 People family `create_assignment` | withdrawn; `unit`/`definition` targets and `coordinates`/`mentors` relations dropped for the pilot | people stay out of config files (B2's own rule) |
| B2 vocabulary | adds `create_group` (structure only) | groups need a creator (D9) |
| A7 claim | also activates the Membership's `pending` enrollments | D6 |
| A7 `create_invite` | split into `ensure_membership` and `issue_invite`; behaviour of single invites unchanged | D6 |
| CUJ 3 "rolling back restores the pre-import state" | for every row nobody has acted on; claimed, used and dependent rows are kept and listed | evidence keeps its enrollment (I6) |
| G §5.6 | adds `people.import`, `people.read`, `people.enroll`, `people.assign`, `people.end_learner` | D8 |
| G §6.7 CUJ 3 | API-level in S6; Playwright in S8 | D12 item 16 |
| 05 §2 "transfer driven by roster" | per-person transfer in the pilot; roster shows `also_active_in` | D3 |

No IP decision is reopened. In particular, IP-D07 is kept: confirmation is per person.

## D14. Owner questions

| # | Question | Default applied in this draft |
|---|---|---|
| 1 | May an advisor (Fintech's lead) assign instructors, which grants them cohort evidence access (`people.assign`)? | yes |
| 2 | Rollback window | 72 h |
| 3 | Retention of import row PII | 24 h after expiry if never committed; 30 days after the rollback window if committed (feeds Q-C) |
| 4 | Groups: created by release (`create_group`) rather than in the UI? | by release |
| 5 | Is per-person transfer enough for the pilot, without roster-driven transfer? | yes |
| 6 | Does withdrawal from a learner's last Run trigger the departure export, or only `membership.end`? | only `membership.end` |

## D15. Review resolution (goldfish_review_D.md)

| Findings | Resolution |
|---|---|
| D-01 | enrollment status follows the Membership (D4); test D12-5 |
| D-02 | `suspended` and `ended` rejected; never reached by import (D4); test D12-6 |
| D-03, D-28 | `re_enroll` updates the existing row; transfer reuses rows and keeps status (D4, D6); test D12-7 |
| D-04 | membership action × Run action; `keep_invite` sends no email (D4) |
| D-05, D-06 | rollback revokes only the recorded invite; dependent and used rows kept; claim lock order; advisory lock (D6); tests D12-10 |
| D-07 | hash covers every fact read; preconditions → `roster.stale` (D6) |
| D-08 | single public `invite` outcome; `row.undeliverable` without reason; no stored Person data in the preview (D4, D6); test D12-3 |
| D-09, D-10 | explicit advisor permissions; owner question 1 (D8, D14) |
| D-11 | `importer_attests` removed; per-row only; no new fact (D3, D9) |
| D-12 | durable `departure` row, named principal, resend command; E §E9 now exists (D6) |
| D-13 | purge at expiry + 24 h; preview and upload caps (D5, D7) |
| D-14 | `create_group` operation (D9) |
| D-15 | partial unique index; idempotent assign (D5, D6) |
| D-16 | owner protection (D6) |
| D-17 | single enroll route; transfer scope stated (D3, D6) |
| D-18 | `create_invite` split; `enroll(status)` (D6, D11) |
| D-19, D-20 | retried commit returns the stored result; `failed` set in its own transaction; lazy expiry (D6) |
| D-21 | only pending or active enrollments ended; conditional session revocation (D6) |
| D-22 | reason-code enum, no free text (D6) |
| D-23 | name sanitising and `row.name_invalid` (D4) |
| D-24 | one rule: owners, admins and advisors see emails; instructors never do (D6) |
| D-25 | `NO_DELETE_TABLES`; group members use `removed_at` (D5) |
| D-26 | dropped targets and relations recorded (D3, D13) |
| D-27 | commit gated on `roster_source` (D9) |
| D-29 | API-level CUJ 3 in S6 (D12-16) |
| D-30 | rollback-plan route; resend route (D6) |
| D-31 | key from the Run or policy; `row.external_id_changed` (D4, D5) |
| D-32 | throttling as transient, verified in S6 (D7) |
| D-33 | moot: no attestation remains |
| D-34 | re-attributed to CUJ 3 (D1) |
| D-35 | index S6 row included (D13) |
| D-36 | I3 and I6 added to the header |
| D-37 | `reinvite` is part of the `invite` outcome, which sends one email |
| D-38 | case-insensitive `yes/y/true/1` (D4) |
