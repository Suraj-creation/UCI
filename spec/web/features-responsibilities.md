# Responsibilities browser feature

Implementation contract, 2026-11-12. [API](../backend/api-responsibilities.md), [service](../backend/services/responsibility.md), [evaluation](../../docs-for-user/responsibility-lifecycle-evaluation.md).

| Owned source | Responsibility |
| --- | --- |
| `web/app/(workspace)/responsibilities/page.tsx` | Additive workspace route; query `responsibility` selects detail and dt_workspace retains scope. |
| `web/features/responsibilities/ResponsibilitiesPage.tsx` | Shared FeaturePage/PageHeader list/detail/history and tracking controls, read/transport/unknown notices. |
| `ResponsibilityForm.tsx`, `ResponsibilityControls.tsx` in that feature | Explicit scope/tracking review and version-bound confirmation; current-scope comparison on conflict; separate resume/reopening decisions. |
| `model.ts` | Strict unknown-wire validators, scope/instance/epoch/sequence correlation, monotonic snapshots/changes and immutable model updates. |
| `api.ts` | Scoped native HTTP transport, validated DTOs and honest original-command dispositions. |
| `pending.ts` | Strict feature-local sessionStorage, cryptographic UUIDs and bounded metadata-only original recovery. |
| `stream.ts` | Detached EventSource feed, monotonic cut/repair, generation cleanup and finite read-only reconnect. |
| `useAvailability.ts` | Current native principal/workspace/learning-policy qualification before lifecycle data/feed/commands. |
| `useLifecycle.ts` | View lifetime, matching detail/version guard, HTTP readCurrent independent of SSE, pending receipts and explicit read repair. |

All abbreviated feature paths share `web/features/responsibilities/`. Sidebar integration remains in `web/components/sidebar/{SidebarNav.tsx, nav-entries.ts}`; separate index contracts own it. No shared AppShell/chat/provider/runtime lift was introduced.

Positive current native auth and lifecycle availability must match UID/workspace before mounting data/feed or enabling commands; learners, unresolved/failed/off/mismatched availability do not fetch lifecycle content. Retry can reverify a failed native status. Scope/principal/generation change clears the old view, aborts reads and closes subscriptions; logout removes prior principal pending metadata. Expanded, folded More and visible rail destinations preserve dt_workspace and learning-policy visibility.

Admission explicitly accepts tracking_only and displays waiting/execution_unavailable. UI uses shared forms/dialogs/status/alerts/skeletons, escaped user text and localized absolute expiry/inspection times. Confirmation captures record/scope/control tuple; stale confirmation refuses. Conflict preserves editable draft and presents the latest accepted title/outcome/all criteria/version. Load latest rebind is explicit and sends nothing. Paused revision stays paused by default; cancelled reopening is an explicit unchecked choice. No execution/completion/autonomy promise or action grant is presented.

Fresh parsed and scope-matching HTTP snapshot establishes readCurrent; selected controls also require current matching detail, allowed command and all three versions. A socket open never grants a write. Plain socket failure preserves a confirmed HTTP cut during backoff; malformed/gapped changes, read repair in progress/failure and access loss invalidate it. Monotonic validation rejects behind snapshots and foreign epoch/scope/cursor. v1 cursor payload is inspected only to correlate scope/epoch/sequence; the intact server cursor is echoed, never synthesized as authority. Automatic repair is at 1/2/4 seconds, reads only, with explicit Retry after exhaustion; no command resubmission.

Before one POST, sessionStorage records only command_id, operation, creation time and request_id or target_id (max 8 entries, no title/outcome/criteria/token). Failure to read/write/list metadata fails closed. Unknown transport or original lookup retains that entry; Inspect checks GET with the original ID. A receipt settles only that operation, never replaces a newer snapshot/detail. Successful authorized absence permits not_applied; access/source/parse/storage/timeout failures stay unknown. Browser models and mocked rendered tests are distinct from real browser/native HTTP qualification. [Tests](tests.md) records both. Desktop and Pixel 7 emulation passed under the named Windows setup; no physical-phone/provider/production claim.


## November 12, 2026 correction to the initial Slice 1 evidence

The browser requires a principal/workspace/generation-matching availability and holds its immutable reviewed context through a command, original lookup, snapshot or detail request. Each carries `X-Responsibility-Context`. A denied read or write invalidates the stale qualified view. Native account notifications are independent of the server check. An unsuccessful original lookup, including an older server’s 404, keeps the saved command/request IDs. Only the matching committed result resolves it. A never-arriving uncertain original can remain pending indefinitely and blocks a replacement admission.

The editor retains an ordered array of 1–20 completion criteria, each with its own numbered multiline field and independent 1–1000 codepoint validation. Add/remove edits stay in the draft. Load latest rebinds the reviewed version while retaining draft values and resetting explicit resume/reopen choices. A title-only save retains the accepted criterion boundaries and embedded newlines.
