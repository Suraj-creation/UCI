# Web features-runtime-status

## Overview

Credential-filtered runtime health model, shared polling store, health card and turn-coordination settings. This is the browser observation/configuration surface for backend workers and Redis coordination.

## Key files

This contract owns 6 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/features/runtime-status/RuntimeHealthCard.tsx` | `RuntimeHealthCardProps`, `RuntimeHealthCard` |
| `web/features/runtime-status/TurnCoordinationSettings.tsx` | `TurnCoordinationSettingsProps`, `TurnCoordinationSettings` |
| `web/features/runtime-status/api.ts` | `RUNTIME_STATUS_PATH`, `fetchRuntimeStatus` |
| `web/features/runtime-status/index.ts` | Re-export facade |
| `web/features/runtime-status/model.ts` | `RuntimeHealth`, `RuntimeStatusModel`, `RuntimeStatusSnapshot`, `UnsafeRuntimePayloadError`, `parseRuntimeStatus`, `runtimeHealth`, `TurnCoordinationDraft`, `validateTurnCoordination` |
| `web/features/runtime-status/useRuntimeStatus.ts` | `refreshRuntimeStatus`, `useRuntimeStatus` |

## Interface

- web/features/runtime-status/RuntimeHealthCard.tsx: `[web/features/runtime-status/RuntimeHealthCard.tsx:RuntimeHealthCardProps]`; `[web/features/runtime-status/RuntimeHealthCard.tsx:RuntimeHealthCard]` — `RuntimeHealthCard({ snapshot, onRefresh, showDetails = false, compact = false, }: RuntimeHealthCardProps)`.
- web/features/runtime-status/TurnCoordinationSettings.tsx: `[web/features/runtime-status/TurnCoordinationSettings.tsx:TurnCoordinationSettingsProps]`; `[web/features/runtime-status/TurnCoordinationSettings.tsx:TurnCoordinationSettings]` — `TurnCoordinationSettings({ value, redisConfigured, onChange, onSaveRedisUrl, }: TurnCoordinationSettingsProps)`.
- web/features/runtime-status/api.ts: `[web/features/runtime-status/api.ts:RUNTIME_STATUS_PATH]`; `[web/features/runtime-status/api.ts:fetchRuntimeStatus]` — `fetchRuntimeStatus(signal?: AbortSignal): Promise<RuntimeStatusModel>`.
- `web/features/runtime-status/index.ts` forwards `export { fetchRuntimeStatus, RUNTIME_STATUS_PATH } from "./api";`; `export {
   parseRuntimeStatus,
   runtimeHealth,
   validateTurnCoordination,
   UnsafeRuntimePayloadError,
 } from "./model";`; `export type {
   RuntimeHealth,
   RuntimeStatusModel,
   RuntimeStatusSnapshot,
   TurnCoordinationDraft,
 } from "./model";`; `export { RuntimeHealthCard } from "./RuntimeHealthCard";`; `export { TurnCoordinationSettings } from "./TurnCoordinationSettings";`; `export { refreshRuntimeStatus, useRuntimeStatus } from "./useRuntimeStatus";`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/features/runtime-status/api.ts:fetchRuntimeStatus]`, `[web/features/runtime-status/api.ts:RUNTIME_STATUS_PATH]`, `[web/features/runtime-status/model.ts:parseRuntimeStatus]`, `[web/features/runtime-status/model.ts:runtimeHealth]`, `[web/features/runtime-status/model.ts:validateTurnCoordination]`, `[web/features/runtime-status/model.ts:UnsafeRuntimePayloadError]`, `[web/features/runtime-status/model.ts:RuntimeHealth]`, `[web/features/runtime-status/model.ts:RuntimeStatusModel]`, `[web/features/runtime-status/model.ts:RuntimeStatusSnapshot]`, `[web/features/runtime-status/model.ts:TurnCoordinationDraft]`, `[web/features/runtime-status/RuntimeHealthCard.tsx:RuntimeHealthCard]`, `[web/features/runtime-status/TurnCoordinationSettings.tsx:TurnCoordinationSettings]`, `[web/features/runtime-status/useRuntimeStatus.ts:refreshRuntimeStatus]`, `[web/features/runtime-status/useRuntimeStatus.ts:useRuntimeStatus]`.
- web/features/runtime-status/model.ts: `[web/features/runtime-status/model.ts:RuntimeHealth]`; `[web/features/runtime-status/model.ts:RuntimeStatusModel]`; `[web/features/runtime-status/model.ts:RuntimeStatusSnapshot]`; `[web/features/runtime-status/model.ts:UnsafeRuntimePayloadError]` — `UnsafeRuntimePayloadError { }`; `[web/features/runtime-status/model.ts:parseRuntimeStatus]` — `parseRuntimeStatus(raw: unknown): RuntimeStatusModel`; `[web/features/runtime-status/model.ts:runtimeHealth]` — `runtimeHealth(status: RuntimeStatusModel | null): RuntimeHealth`; `[web/features/runtime-status/model.ts:TurnCoordinationDraft]`; `[web/features/runtime-status/model.ts:validateTurnCoordination]` — `validateTurnCoordination(draft: TurnCoordinationDraft, redisConfigured: boolean): string[]`.
- web/features/runtime-status/useRuntimeStatus.ts: `[web/features/runtime-status/useRuntimeStatus.ts:refreshRuntimeStatus]` — `refreshRuntimeStatus(): Promise<void>`; `[web/features/runtime-status/useRuntimeStatus.ts:useRuntimeStatus]` — `useRuntimeStatus(): RuntimeStatusSnapshot & { refresh: () => Promise<void>; }`.

## Depends on / used by

External imports: `lucide-react`, `react`, `react-i18next`.
Cross-contract implementation dependencies: `web/shared/api/client.ts`, `web/shared/ui/index.ts`.
Observed direct importers: `web/components/settings/SettingsStatusPanel.tsx`, `web/features/settings/sections/NetworkSettingsSection.tsx`.

## Invariants

- `[web/features/runtime-status/model.ts:parseRuntimeStatus]` recursively rejects credential-like keys before projecting fields, validates coordination/Redis enums and positive worker/timing integers.
- `[web/features/runtime-status/model.ts:runtimeHealth]` prioritizes recovery backlog, then required Redis/leader degradation, then healthy; absent data is unavailable.
- `[web/features/runtime-status/model.ts:validateTurnCoordination]` requires 1–32 workers, Redis for multiple workers, no multi-worker development reload, TTL 5–300 seconds and recovery interval 1–60 seconds.
- `[web/features/runtime-status/model.ts:record]` has an explicit failure branch: `throw new TypeError("Runtime status must be an object");`.
- `[web/features/runtime-status/model.ts:integer]` has an explicit failure branch: `throw new TypeError('Runtime status field ${field} is invalid');`.
- `[web/features/runtime-status/model.ts:text]` has an explicit failure branch: `throw new TypeError('Runtime status field ${field} is invalid');`.
- `[web/features/runtime-status/model.ts:parseRuntimeStatus]` has an explicit failure branch: `throw new UnsafeRuntimePayloadError();`.
- `[web/features/runtime-status/model.ts:parseRuntimeStatus]` has an explicit failure branch: `throw new TypeError("Runtime coordination mode is invalid");`.
- `[web/features/runtime-status/model.ts:parseRuntimeStatus]` has an explicit failure branch: `throw new TypeError("Runtime Redis status is invalid");`.
- `[web/features/runtime-status/model.ts:parseRuntimeStatus]` has an explicit failure branch: `throw new TypeError("Runtime Redis configuration flag is invalid");`.
- `[web/features/runtime-status/model.ts:parseRuntimeStatus]` has an explicit failure branch: `throw new TypeError("Runtime leader health is invalid");`.

## Side Effects

- `[web/features/runtime-status/useRuntimeStatus.ts:refreshRuntimeStatus]` deduplicates in-flight requests. Successful subscribed visible polling is 30 seconds; failures back off from 5 to 120 seconds. Hiding clears the timer and aborts the current request while retaining focus/visibility listeners; the last subscriber's cleanup also removes those listeners.
- `[web/features/runtime-status/api.ts:fetchRuntimeStatus]` requests `/api/system/runtime` with `cache: no-store`, then validates the payload.
- `web/features/runtime-status/api.ts`: explicit calls to `requestJson`.
- `web/features/runtime-status/useRuntimeStatus.ts`: explicit calls to `setTimeout`, `window.addEventListener`, `document.addEventListener`, `window.removeEventListener`, `document.removeEventListener`.

## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.
