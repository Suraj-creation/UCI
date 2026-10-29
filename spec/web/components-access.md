# web/components/access

## Overview
Client-side capability gating for authed route groups. It answers one question: "may this user use model-backed features?" Today only one capability exists (`Capability = "llm"`, [web/lib/capability-routes.ts:Capability]). Admins and the pre-probe window are never gated; for non-admins the grant-filtered LLM option list decides. The backend remains the real enforcement boundary — this layer only explains why a feature is unavailable instead of hiding it.

UI role: a React context provider plus a route-level gate that swaps a feature page for a "Feature locked" notice.

Used by pages: `app/(workspace)/layout.tsx`, `app/(utility)/layout.tsx`, `app/(settings)/layout.tsx` each mount `CapabilityAccessProvider` and `CapabilityGate`. `components/sidebar/SidebarNav.tsx` calls `useCapabilityAccess` to lock nav items.

State/data flow:
1. `CapabilityAccessProvider` starts optimistic (`isAdmin=true`, `hasLlm=true`, `loading=true`) so no locked UI flashes.
2. `refresh()` GETs `/api/settings`; presence of `payload.catalog` is the admin signal (catalog only exposed to admins). Otherwise `listLLMOptions()` (GET `/api/settings/llm-options`) sets `hasLlm = options.length > 0`.
3. `CapabilityGate` reads `usePathname()`, maps to a capability via `capabilityForPath` (prefixes `/chat`, `/partners`, `/co-writer`, `LEARNING_HUB`), and renders `RequireCapability`.

## Key files

- `web/components/access/CapabilityAccessContext.tsx`.
- `web/components/access/CapabilityGate.tsx`.
- `web/components/access/RequireCapability.tsx`.

## Interface
- `[web/components/access/CapabilityAccessContext.tsx:CapabilityAccessProvider]({children})` — fetches access, exposes context value `{loading, isAdmin, hasLlm, has(capability), refresh()}`.
- `[web/components/access/CapabilityAccessContext.tsx:useCapabilityAccess]()` — returns context; default value (outside provider) is fully permissive (`isAdmin: true`, `has: () => true`).
- `[web/components/access/RequireCapability.tsx:RequireCapability]({capability: Capability|null, children})` — renders children unless `capability && !has(capability)`; `null` never gates.
- `[web/components/access/RequireCapability.tsx:LockedFeatureNotice]({capability})` — full-surface lock notice, copy via `CAPABILITY_LABEL` and i18n keys "Feature locked" / "Your account doesn't have {{model}} assigned yet…".
- `[web/components/access/CapabilityGate.tsx:CapabilityGate]({children})` — pathname -> capability -> `RequireCapability`.

## Depends on / used by

Depends on: `@/lib/capability-routes` (`capabilityForPath`, `CAPABILITY_LABEL`, `Capability`), `@/lib/api` (`apiFetch`, `apiUrl`), `@/lib/llm-options` (`listLLMOptions`), `react-i18next`, `lucide-react` (`Lock`).
Used by: the three route-group layouts above; `components/sidebar/SidebarNav.tsx`.

## Invariants
- `has()` returns `true` whenever `isAdmin || loading`; only after the probe resolves and user is non-admin does it return `hasLlm`. Never gate during `loading`.
- Failed probes (non-OK response or thrown error) keep the last known state; `loading` is always cleared in `finally`.
- Provider-less usage must stay permissive (`DEFAULT_VALUE`); do not make `useCapabilityAccess` throw.
- Gating is cosmetic: server must reject unauthorized calls independently.
- Adding a new `Capability` requires updating `ROUTE_CAPABILITIES`, `CAPABILITY_LABEL`, and the `has` implementation (currently ignores its argument and only consults `hasLlm`).

## Side Effects
- Network: GET `/api/settings`; GET `/api/settings/llm-options` (non-admins only).
- Listeners: `window` `focus` and `document` `visibilitychange` (visible) both trigger `refresh()` — the only mechanism that picks up mid-session grant revocation; no polling/timers.
- No storage writes.

## Verification
- Run: `npm run typecheck` · `npm run lint` · `npm run architecture:check` (from `web/`)
- Related test filenames are present under sidebar/capability route tests under `web/tests/` (run `npm run test:node`, `npm run test:unit`).


- Static review: current source declarations, imports and complete Key files inventory checked; proposed commands above were **not executed**. Working directory is `web/`. Listed test names establish layout only, not behavioral coverage.
