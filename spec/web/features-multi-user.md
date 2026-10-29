# Web features-multi-user

## Overview

Admin resource grants and book permissions, with guardian and learner profile editors. The browser represents grant intent; API authorization remains a backend responsibility.

## Key files

This contract owns 6 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/features/multi-user/api.ts` | `fetchAdminResources`, `fetchUserGrant`, `saveUserGrant`, `fetchAdminBooks`, `fetchBookPermission`, `saveBookPermission` |
| `web/features/multi-user/components/BookPermissionEditor.tsx` | `BookPermissionEditor` |
| `web/features/multi-user/components/GrantEditor.tsx` | `GrantEditor` |
| `web/features/multi-user/components/GuardianRelationshipsEditor.tsx` | `GuardianRelationshipsEditor` |
| `web/features/multi-user/components/LearnerProfileEditor.tsx` | `LearnerProfileEditor` |
| `web/features/multi-user/types.ts` | `GrantPayload`, `LearningPolicy`, `ToolOption`, `McpToolOption`, `MultiUserResources`, `BookPermissionLevel`, `BookPermission`, `AdminBook` |

## Interface

- web/features/multi-user/api.ts: `[web/features/multi-user/api.ts:fetchAdminResources]` — `fetchAdminResources(): Promise<MultiUserResources>`; `[web/features/multi-user/api.ts:fetchUserGrant]` — `fetchUserGrant(userId: string): Promise<GrantPayload>`; `[web/features/multi-user/api.ts:saveUserGrant]` — `saveUserGrant(userId: string, grant: GrantPayload): Promise<GrantPayload>`; `[web/features/multi-user/api.ts:fetchAdminBooks]` — `fetchAdminBooks(): Promise<AdminBook[]>`; `[web/features/multi-user/api.ts:fetchBookPermission]` — `fetchBookPermission(userId: string): Promise<BookPermission>`; `[web/features/multi-user/api.ts:saveBookPermission]` — `saveBookPermission(userId: string, permission: BookPermission): Promise<BookPermission>`.
- web/features/multi-user/components/BookPermissionEditor.tsx: `[web/features/multi-user/components/BookPermissionEditor.tsx:BookPermissionEditor]` — `BookPermissionEditor({ userId }: { userId: string })`.
- web/features/multi-user/components/GrantEditor.tsx: `[web/features/multi-user/components/GrantEditor.tsx:GrantEditor]` — `GrantEditor({ userId, lockLearningPolicy = false, }: { userId: string; lockLearningPolicy?: boolean; })`.
- web/features/multi-user/components/GuardianRelationshipsEditor.tsx: `[web/features/multi-user/components/GuardianRelationshipsEditor.tsx:GuardianRelationshipsEditor]` — `GuardianRelationshipsEditor({ learnerId, learnerUsername, users, }: { learnerId: string; learnerUsername: string; users: UserRecord[]; })`.
- web/features/multi-user/components/LearnerProfileEditor.tsx: `[web/features/multi-user/components/LearnerProfileEditor.tsx:LearnerProfileEditor]` — `LearnerProfileEditor({ username }: { username: string })`.
- web/features/multi-user/types.ts: `[web/features/multi-user/types.ts:GrantPayload]`; `[web/features/multi-user/types.ts:LearningPolicy]`; `[web/features/multi-user/types.ts:ToolOption]`; `[web/features/multi-user/types.ts:McpToolOption]`; `[web/features/multi-user/types.ts:MultiUserResources]`; `[web/features/multi-user/types.ts:BookPermissionLevel]`; `[web/features/multi-user/types.ts:BookPermission]`; `[web/features/multi-user/types.ts:AdminBook]`.

## Depends on / used by

External imports: `lucide-react`, `react`, `react-i18next`.
Cross-contract implementation dependencies: `web/components/common/McpToolGroups.tsx`, `web/components/ui/ConfirmDialog.tsx`, `web/lib/admin-api.ts`, `web/lib/api.ts`, `web/lib/guardian-api.ts`, `web/lib/mcp-tool-groups.ts`.
Observed direct importers: `web/app/(admin)/admin/users/page.tsx`.

## Invariants

- `[web/features/multi-user/types.ts:GrantPayload]` distinguishes null defaults from empty whitelists for enabled/MCP tools and null deployment policy from explicit exec denial.
- `[web/features/multi-user/types.ts:LearningPolicy]` constrains age bands to 6–8, 9–12, 13–15; allowed learning capabilities/surfaces are explicit unions.
- `[web/features/multi-user/types.ts:BookPermission]` separates creation, default read permission and per-book none/read/edit overrides.
- `[web/features/multi-user/api.ts:fetchAdminResources]` has an explicit failure branch: `throw new Error( await readError(res, "Failed to load assignable resources"), );`.
- `[web/features/multi-user/api.ts:fetchUserGrant]` has an explicit failure branch: `throw new Error(await readError(res, "Failed to load user grant"));`.
- `[web/features/multi-user/api.ts:saveUserGrant]` has an explicit failure branch: `throw new Error(await readError(res, "Failed to save user grant"));`.
- `[web/features/multi-user/api.ts:fetchAdminBooks]` has an explicit failure branch: `throw new Error(await readError(res, "Failed to load shared books"));`.
- `[web/features/multi-user/api.ts:fetchBookPermission]` has an explicit failure branch: `throw new Error(await readError(res, "Failed to load book permission"));`.
- `[web/features/multi-user/api.ts:saveBookPermission]` has an explicit failure branch: `throw new Error(await readError(res, "Failed to save book permission"));`.

## Side Effects

- `[web/features/multi-user/api.ts:saveUserGrant]` PUTs `{grant}` to the encoded user grant URL and adopts `data.grant`; book permission PUT sends the permission directly. Failed responses prefer backend detail text.
- `web/features/multi-user/api.ts`: explicit calls to `apiFetch`.

## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.
