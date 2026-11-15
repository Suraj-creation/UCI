# Institution onboarding studio implementation plan

Goal: let institution owners manage setup from AVEN, retaining explicit human
review, approval, stale-plan protection and audited application. Fix the demo's
personal-chat model grant using its existing authorized Azure provider.

User authorization: November 14 request explicitly asks for the actual studio,
institution naming, programmes, cohorts, students and demo model access.

## Architecture and permissions

- Keep the current dedicated tenant and initial identity bootstrap. Owners can
  rename/configure their institution; the studio cannot create another tenant.
- Add `config.write` and `config.apply` to owner/admin only. Existing operator
  CLI access remains. Owners may author and explicitly approve their own change;
  operators/system/AI still cannot approve. No operation auto-approves a release.
- Persist bounded non-student draft bodies in a tenant-scoped PostgreSQL table,
  with author ownership, revision checks and an atomic release link on submit.
- Compile forms into the existing typed config engine. Preview rolls back;
  submit checks the current preview hash; apply revalidates the approved plan.
- Student data stays outside config payloads. Use existing roster preview/commit,
  per-row adult confirmation, membership/enrollment and invitation flows.
- No browser keys. Demo personal model access is an explicit deployment policy
  referencing a configured shareable model; existing grants/revocations win.

## Studio HTTP contract (all under /api/inst)

`GET /studio`: `{organization:{key,display_name,category}, programmes:[{key,title,published_version}], roster_columns:{}, drafts:[{id,revision,status,release_id,updated_at,body}]}`.
`roster_columns` contains the existing canonical-to-source header mapping so
direct student entry respects the same configured import policy as bulk CSV.

`POST /studio/drafts` body `{body: StudioBody}`; `PUT /studio/drafts/{id}` body
`{revision:number,body:StudioBody}`. Both return a draft with fields above.
`GET /studio/drafts/{id}` returns that author's draft.

`StudioBody`:
```json
{
  "organization": {"display_name":"", "category":"training_provider"},
  "programme": {"existing_key":"", "title":"", "key":"", "sessions":[{"title":"", "key":"", "activity":"concept"}]},
  "cohort": {"label":"", "key":"", "starts_on":"", "ends_on":""},
  "facts": {"age_policy":"", "content_rights_attested_by":""}
}
```
Incomplete drafts are saveable. Preview requires the institution name, a new
programme title with at least one session or an existing published programme,
a cohort name, valid ordered dates, explicit adult-only policy and rights
attestation. Empty keys receive stable draft-derived server identifiers.

`POST /studio/drafts/{id}/preview` returns
`{draft_id,revision,plan_hash,changes,impact,provisioning_items,template}`.
`POST /studio/drafts/{id}/submit` body `{revision,plan_hash}` returns
`{release_id,status:"pending_approval"}`. Retrying an already submitted draft
returns its same release. Changed revision/hash yields 409 without publishing.

Existing release decision endpoints remain. Add
`POST /releases/{id}/apply` and `/resume` (config.apply), returning `{status}`.
They require the release's existing approved/applied state respectively.

## Work and verification

- [x] Backend: failing tests for save/preview/submit/approve/apply and denial,
  schema migration 0009, typed organization update, draft persistence and API.
- [x] Frontend: AVEN-styled studio steps, draft resume/save, repeatable sessions,
  preview/review/apply entry points, student onboarding using roster APIs.
- [x] Models: safe explicit demo provider/grants; first-request provisioning and
  regression tests for no policy, revoked/empty grants, inactive membership.
- [x] Validate with isolated PostgreSQL, browser fixtures and the real demo flow;
  check types, boundaries, translations and source diff. Review before finish.

Keep all prior local changes. Do not commit, push, publish customer facts, send
real invitations or change production approval/AI-route readiness implicitly.

## Verification recorded

- Broad institution/missing-context/import-boundary suite: 250 passed on
  isolated PostgreSQL. Studio/API compatibility tests after final changes:
  12 passed, including revision/hash binding, Hindi names, permissions,
  approval/apply, existing programmes, session-key allocation and custom headers.
- Studio browser suite: 19 passed, including explicit complete/applied/degraded
  handling, metadata refresh, draft recovery and CSV quoting/mapping.
- Real browser + isolated PostgreSQL + local mail worker: institution/programme/
  cohort creation, rollback preview, submit, human approval, application,
  student preview/commit, invitation delivery/acceptance, learner login and
  owner-studio denial passed. Its temporary database/services were cleaned up;
  no sample curriculum or students were inserted into the user's demo.
- Demo `/chat`: authenticated model options contain the authorized Azure
  gpt-4.1-mini model, composer is enabled, and a real provider-factory completion
  succeeded without keys in responses or local-admin fallbacks.
- New active students receive an absent personal grant through explicit
  deployment policy; existing grants/revocations and account roles are preserved.
- Follow-up personal resource discovery regressions: 45 passed. Institutional
  personal KB/workspace lists keep owned resources and do not probe forbidden
  local-admin catalogs; unsupported partner catalogs are empty. Partner memory
  snapshot regressions: 38 passed, 4 existing Windows symlink skips. Missing
  identity enforcement, warnings and the fallback counter remain intact.
- A stale Next development routing cache was preserved as a workspace backup
  and refreshed. Cold-cache diagnostics discovered all 83 routes, including the
  existing nested tutor and roster-import pages; no source routes were renamed.

Deployment boundaries: the local demo delivers mail to its private file inbox.
External email requires configured delivery. Institutional tutor provider routes,
pricing/retention/region declarations and production go-live approvals remain
separate from the personal-chat model grant; none were fabricated in this pass.
