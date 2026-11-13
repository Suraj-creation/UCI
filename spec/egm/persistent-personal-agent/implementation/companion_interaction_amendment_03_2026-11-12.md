# Companion execution amendment 03 — auth status refresh

Date: 2026-11-12. Independent pre-edit review approves an optional force refresh on the existing frontend auth-status helper. The original approved design/plan/47-file inventory and previous amendments remain preserved.

`fetchAuthStatus()` caches completed results for five seconds. Its current invalidation method immediately publishes a null recovery principal as a genuine auth boundary. C2 must recheck server status while retaining its same-scope editor during a pending action check; creating a false logout boundary on each check would lose the draft.

Add optional `{force?: boolean}` to the existing helper. Force bypasses the completed cache, retains current-generation in-flight sharing and publishes only the actual response/failure. It does not clear the principal when refresh starts. Real login/logout/storage boundaries still invalidate and retire stale results. Default caching and single-flight semantics remain unchanged. Tests cover pending principal retention, forced freshness, coalescing and genuine-boundary races. This refresh cannot establish the identity of a later effect; the qualified options response, guarded voice request and matched native socket remain required.

Three existing C2 modification paths are added:

- `web/lib/auth.ts`
- `web/tests/auth-status-singleflight.spec.ts`
- `spec/web/lib-transport-auth.md`, with a dated owning-contract append.

Parent records pre-edit bytes and retains the initial 15-path C2 manifest before release. Effective inventory becomes 63 paths: 11 creates, 50 modifications and two regenerations. C2 owns 18. No route, credential, provider, runtime, wire field, responsibility action or activation is added. The independent review is retained as `auth-refresh-amendment-review.md` in the companion execution workspace.

Ruling: use an explicit refresh option instead of a false auth invalidation. Cost: after a completed cache result a forced check makes another read, while concurrent readers can share the current in-flight request. Its credentials were captured when that request began. Backend context/precondition checks provide same-operation authority; this option supplies only current UI revalidation.

## Settings-owned launcher rail

A6 independently approves an optional floating ReactNode slot in web/components/settings/SettingsMain.tsx, mounted from web/app/(settings)/settings/layout.tsx inside the existing outer CapabilityGate, plus its actual owner spec/web/components-settings.md. SettingsMain fixes the full viewport and owns the wrapping Save toolbar; its own slot provides space without covering those controls and is withheld while its mobile drawer/leave modal is active. Default no-slot settings behavior is preserved. The provisional group-layout mount moves to this nested owner, with no AppShell, chat adapter or provider added.

Parent pinned the three added before files before release. Effective authorized inventory is66=11creates53modifications2regenerations; C2owns21paths. If the original group gate file returns byte-identical after removing the provisional mount, that is the reviewed superseded mount row, not a missing feature; no unrelated edit is required. Cost: one optional presentation slot/safer mount and owning contract; actual C6 geometry must verify clear save controls and one accessible handoff launcher. Original47andpreviousreceipts remain frozen. Pre-edit review: settings-rail-amendment-review.md in the execution workspace.

