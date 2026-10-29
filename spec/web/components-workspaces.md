# Web components-workspaces

## Overview

Workspace switching/navigation, resources and instructions, runtime boundary and system snapshot views.

## Key files

This contract owns 8 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/components/workspaces/SystemWorkspaceSnapshot.tsx` | `SystemWorkspaceSnapshot` |
| `web/components/workspaces/WorkspaceChatGroups.tsx` | `WorkspaceChatGroups` |
| `web/components/workspaces/WorkspaceInstructionsField.tsx` | `WorkspaceInstructionsField` |
| `web/components/workspaces/WorkspaceNavigation.tsx` | `WorkspaceNavigation` |
| `web/components/workspaces/WorkspacePill.tsx` | `WorkspacePill` |
| `web/components/workspaces/WorkspaceResourcePicker.tsx` | `WorkspaceResourcePicker` |
| `web/components/workspaces/WorkspaceRuntimeBoundary.tsx` | `WorkspaceRuntimeBoundary` |
| `web/components/workspaces/WorkspaceSwitcher.tsx` | `WorkspaceSwitcher` |

## Interface

- web/components/workspaces/SystemWorkspaceSnapshot.tsx: `[web/components/workspaces/SystemWorkspaceSnapshot.tsx:SystemWorkspaceSnapshot]` — `SystemWorkspaceSnapshot()`.
- web/components/workspaces/WorkspaceChatGroups.tsx: `[web/components/workspaces/WorkspaceChatGroups.tsx:WorkspaceChatGroups]` — `WorkspaceChatGroups({ workspaces, ...props }: Props)`.
- web/components/workspaces/WorkspaceInstructionsField.tsx: `[web/components/workspaces/WorkspaceInstructionsField.tsx:WorkspaceInstructionsField]` — `WorkspaceInstructionsField({ value, onChange, }: { value: string onChange: (value: string) => void })`.
- web/components/workspaces/WorkspaceNavigation.tsx: `[web/components/workspaces/WorkspaceNavigation.tsx:WorkspaceNavigation]` — `WorkspaceNavigation()`.
- web/components/workspaces/WorkspacePill.tsx: `[web/components/workspaces/WorkspacePill.tsx:WorkspacePill]` — `WorkspacePill({ workspaces, workspaceId, onSelect, disabled = false, readOnly = false, collapsible = false, error = "", label: pickerLabel = "Conversation workspace", }: { workspaces: ChatWorkspaceRegistration[]; workspaceId: string; onSelect: (workspaceId: string) => void; disabled?: boolean; collapsible?: boolean; /** Freeze the binding as a label: this conversation already has messages. */ readOnly?: boolean; error?: string; label?: string; })`.
- web/components/workspaces/WorkspaceResourcePicker.tsx: `[web/components/workspaces/WorkspaceResourcePicker.tsx:WorkspaceResourcePicker]` — `WorkspaceResourcePicker({ value, onChange, workspaceId = '', }: { value: WorkspaceResources onChange: (value: WorkspaceResources) => void workspaceId?: string })`.
- web/components/workspaces/WorkspaceRuntimeBoundary.tsx: `[web/components/workspaces/WorkspaceRuntimeBoundary.tsx:WorkspaceRuntimeBoundary]` — `WorkspaceRuntimeBoundary({ children }: { children: ReactNode })`.
- web/components/workspaces/WorkspaceSwitcher.tsx: `[web/components/workspaces/WorkspaceSwitcher.tsx:WorkspaceSwitcher]` — `WorkspaceSwitcher()`.

## Depends on / used by

External imports: `lucide-react`, `next/link`, `next/navigation`, `react`, `react-i18next`.
Cross-contract implementation dependencies: `web/components/SessionList.tsx`, `web/components/chat/home/ToolbarLabel.tsx`, `web/components/courses/OrganizedSessionList.tsx`, `web/components/settings/shared.tsx`, `web/hooks/use-linger-expand.ts`, `web/hooks/useChatWorkspaces.ts`, `web/lib/reading-turn-state.ts`, `web/lib/session-api.ts`, `web/lib/session-events.ts`, `web/lib/sidebar-layout.ts`, `web/lib/workspace-scope.ts`, `web/lib/workspaces-api.ts`, `web/shared/ui/Tooltip.tsx`.
Observed direct importers: `web/app/(workspace)/layout.tsx`, `web/app/layout.tsx`, `web/components/chat/home/ChatComposer.tsx`, `web/features/settings/sections/WorkspaceSettingsSection.tsx`.

## Invariants

- `[web/components/workspaces/WorkspaceRuntimeBoundary.tsx:WorkspaceRuntimeBoundary]` keys children by `dt_workspace`, then legacy `workspace`, then empty string; disposal resets reading turn state even on query-only/back-forward navigation.


## Side Effects

- `[web/components/workspaces/WorkspaceNavigation.tsx:WorkspaceNavigation]` registers Next navigation and captures eligible same-origin primary anchor clicks to save drafts before changing stores. Modifier/download/blank-target/external links retain browser behavior.

- `web/components/workspaces/WorkspaceNavigation.tsx`: explicit calls to `document.addEventListener`, `document.removeEventListener`.
- `web/components/workspaces/WorkspacePill.tsx`: explicit calls to `document.addEventListener`, `document.removeEventListener`.
- `web/components/workspaces/WorkspaceSwitcher.tsx`: explicit calls to `window.addEventListener`, `window.removeEventListener`.

## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.

