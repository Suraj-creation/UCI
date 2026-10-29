# Web features-capabilities

## Overview

Runtime capability discovery and browser presentation. The catalog request is cached for five minutes; a missing/failed catalog retains a Chat fallback. Known capabilities retain their curated labels/tools; unknown extensions get manifest or humanized labels and no assumed tools.

## Key files

This contract owns 4 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/features/capabilities/api.ts` | `fetchCapabilityCatalog` |
| `web/features/capabilities/model.ts` | `CapabilityManifest`, `CapabilityConfigSchema`, `CapabilityFieldSchema`, `CapabilityDescriptor`, `parseCapabilityCatalogPayload`, `CapabilityConfigResult`, `sanitizeCapabilityConfig` |
| `web/features/capabilities/presentation.tsx` | `ToolName`, `ToolDef`, `ALL_TOOLS`, `CapabilityDef`, `ChatCapabilityDef`, `CHAT_CAPABILITIES`, `MASTERY_CAPABILITY_VALUE`, `VISIBLE_CHAT_CAPABILITIES`, `WORKSPACE_CHAT_CAPABILITIES`, `getChatCapability`, `mergeCapabilityPresentations`, `visibleCapabilityPresentations` |
| `web/features/capabilities/useCapabilityCatalog.ts` | `useCapabilityCatalog`, `CapabilityFilter`, `useCapabilityFilter` |

## Interface

- web/features/capabilities/api.ts: `[web/features/capabilities/api.ts:fetchCapabilityCatalog]` — `fetchCapabilityCatalog(options?: { force?: boolean; }): Promise<CapabilityDescriptor[]>`.
- web/features/capabilities/model.ts: `[web/features/capabilities/model.ts:CapabilityManifest]`; `[web/features/capabilities/model.ts:CapabilityConfigSchema]`; `[web/features/capabilities/model.ts:CapabilityFieldSchema]`; `[web/features/capabilities/model.ts:CapabilityDescriptor]`; `[web/features/capabilities/model.ts:parseCapabilityCatalogPayload]` — `parseCapabilityCatalogPayload(payload: unknown): CapabilityDescriptor[]`; `[web/features/capabilities/model.ts:CapabilityConfigResult]`; `[web/features/capabilities/model.ts:sanitizeCapabilityConfig]` — `sanitizeCapabilityConfig(schema: CapabilityConfigSchema | null, input: unknown): CapabilityConfigResult`.
- web/features/capabilities/presentation.tsx: `[web/features/capabilities/presentation.tsx:ToolName]`; `[web/features/capabilities/presentation.tsx:ToolDef]`; `[web/features/capabilities/presentation.tsx:ALL_TOOLS]`; `[web/features/capabilities/presentation.tsx:CapabilityDef]`; `[web/features/capabilities/presentation.tsx:ChatCapabilityDef]`; `[web/features/capabilities/presentation.tsx:CHAT_CAPABILITIES]`; `[web/features/capabilities/presentation.tsx:MASTERY_CAPABILITY_VALUE]`; `[web/features/capabilities/presentation.tsx:VISIBLE_CHAT_CAPABILITIES]`; `[web/features/capabilities/presentation.tsx:WORKSPACE_CHAT_CAPABILITIES]`; `[web/features/capabilities/presentation.tsx:getChatCapability]` — `getChatCapability(value: string | null): ChatCapabilityDef`; `[web/features/capabilities/presentation.tsx:mergeCapabilityPresentations]` — `mergeCapabilityPresentations(capabilities: readonly CapabilityDescriptor[]): ChatCapabilityDef[]`; `[web/features/capabilities/presentation.tsx:visibleCapabilityPresentations]` — `visibleCapabilityPresentations(capabilities: readonly ChatCapabilityDef[]): ChatCapabilityDef[]`.
- web/features/capabilities/useCapabilityCatalog.ts: `[web/features/capabilities/useCapabilityCatalog.ts:useCapabilityCatalog]` — `useCapabilityCatalog()`; `[web/features/capabilities/useCapabilityCatalog.ts:CapabilityFilter]`; `[web/features/capabilities/useCapabilityCatalog.ts:useCapabilityFilter]` — `useCapabilityFilter(): CapabilityFilter | null`.

## Depends on / used by

External imports: `lucide-react`, `react`.
Cross-contract implementation dependencies: `web/lib/api.ts`, `web/lib/client-cache.ts`.
Observed direct importers: `web/app/(workspace)/whisper/page.tsx`, `web/components/chat/home/ChatComposer.tsx`, `web/components/chat/home/StandaloneComposer.tsx`, `web/components/space/SpaceDashboard.tsx`, `web/components/space/learning/MasteryComposer.tsx`, `web/features/chat/components/ChatWorkspace.tsx`, `web/hooks/useMasteryStudySession.ts`, `web/hooks/useWorkspaceChatActions.ts`.

## Invariants

- `[web/features/capabilities/model.ts:parseCapabilityCatalogPayload]` accepts string or object descriptors, drops invalid entries and first-wins duplicates by id.
- `[web/features/capabilities/model.ts:sanitizeCapabilityConfig]` accepts only object schemas and primitive declared fields, checks required keys, enums, finite numbers/integer bounds, and rejects unknown fields.
- `[web/features/capabilities/presentation.tsx:visibleCapabilityPresentations]` hides course-study, immersive-reading and legacy actions; known actions sort by catalog order and unknown actions preserve discovery order.
- `[web/features/capabilities/api.ts:fetchCapabilityCatalog]` has an explicit failure branch: `throw new Error('HTTP ${response.status}');`.

## Side Effects

- `[web/features/capabilities/api.ts:fetchCapabilityCatalog]` reads `/api/capabilities/registered` through the shared HTTP/cache layer; the hook cancels state adoption on unmount.
- `web/features/capabilities/api.ts`: explicit calls to `apiFetch`.

## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.
