# S3.1 private Practice suggestions

**✓ Done within the disposable native-account fixture.** The guardian opens
Settings → Guardian and selects the learner. The proposal covers one
learner-initiated Practice check in General. The learner opens Settings →
Learner profile to decide and run it. The server rechecks the exact relationship,
consent revision, age band, expiry, learner choice and native login before
disclosing the result. Each check has an original request ID and retains only
the source reference and digest. The guardian sees the last check time.

**Review and verification.** Source tree `196159c9265221ec95f014225af1c7e0c70ff578`
was independently reviewed against `6e6c74fd`. The reviewer reran
`python -m pytest -q tests/multi_user/test_study_permissions.py tests/multi_user/test_entitlements.py`
on Windows in a fresh disposable home. All 37 checks passed. The API tests
cover interrupted authority during a scan, rollback of the check receipt,
native signed session identity, changed consents, a replaced relationship,
restart, two checks across midnight, and stale-device refusal.

`web/scripts/verify-study-permission.mjs` passed on packaged Chromium build
`H9PXoDltgSucne9AF_1Fb` with two independently authenticated browser contexts.
The guardian used a 1280 px desktop viewport. The learner used Pixel 7
emulation. They proposed, accepted, checked, reopened the result and revoked.
The stale phone no longer displayed the item. No physical phone was tested.

For a fresh trial, run
`python -m tests.responsibility.study_permission_preview --port 58931`.
It creates a new disposable AVEN home, prints the path to its local demo
login file, and listens on loopback. Point a packaged client at that port
using `DEEPTUTOR_API_BASE_URL`, with `DEEPTUTOR_AUTH_ENABLED=true`.
The optional UI check takes its loopback URL and demo login file as arguments.
The fixture keeps the S1 pilot and the standing routine off.

**Pending for actual minors.** The owner selected synthetic policy only.
Live age and consent authority, handling of disputes and withdrawals,
retention/erasure, and review and correction of learner-memory proposals still
need institutional decisions. The shipped service has no live G4 reader.
This workload reads Practice and makes no memory update.
