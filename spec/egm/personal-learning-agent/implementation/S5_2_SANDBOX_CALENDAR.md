# S5.2 disposable study calendar

The effects owner stages one calendar item as a version-one document in the specific enrolled sandbox calendar. The learner chooses a title and two UTC times. The existing exact-review card binds the immutable action ID, digest, native account, workspace, destination, expiry and approval revision. For this destination the action ID shown during review becomes the operation ID and calendar event UID.

The owner dispatches to a separately running loopback test provider. The provider persists the event and signed receipt in one SQLite transaction. Its authenticated list returns actual calendar membership and times. A lost response leaves the owner uncertain. An explicit lookup reads the original provider event and its original receipt. An absent or unverifiable receipt keeps the outcome uncertain. The supported action creates one personal study session with a maximum duration of 24 hours.

## Disposable native evaluation

Use the existing effects evaluation profile in a fresh disposable AVEN home. In the synthetic external provider's own private directory, provision `provider.json` with a loopback `port`, the synthetic native `account`, and its effects receiver's `receiver` identity and a calendar-only derived `key` from `study_calendar.provider_key`. From the checkout root, start `python -m tests.responsibility.calendar_sandbox_provider --directory <provider-directory>`. The operator pins the same port and account in the effects profile's optional `sandbox_calendar` object before its first initialization, and adds the existing document-shaped target with destination `test-aven-study-calendar` for that account. The setup belongs to a new disposable deployment.

On a waiting responsibility, open its test actions, select the study calendar, choose the times, request preparation and open the exact review. Approve once. A prepared action has a stable calendar operation ID. The ordinary effects reconciliation action queries the provider for that same ID. Neither provider credentials nor a caller-supplied provider URL enters a draft or receipt.

The independent-process test exercises the provider's lost reply after commit and authoritative lookup. A commercial calendar account, globally reachable calendar service and a production provider identity need separate authorization.
