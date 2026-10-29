# Web components-tasks

## Overview

Task-board runtime subscription, task links/colors and task panel controls.

## Key files

This contract owns 4 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/components/tasks/TaskBoardRuntime.tsx` | `TaskBoardRuntime` |
| `web/components/tasks/TaskColorPicker.tsx` | `TaskColorPicker` |
| `web/components/tasks/TaskLinkSelector.tsx` | `TaskLinkSelector` |
| `web/components/tasks/TaskPanelSection.tsx` | `TaskPanelSection` |

## Interface

- web/components/tasks/TaskBoardRuntime.tsx: `[web/components/tasks/TaskBoardRuntime.tsx:TaskBoardRuntime]` (default export) — `TaskBoardRuntime({ children }: { children: ReactNode })`.
- web/components/tasks/TaskColorPicker.tsx: `[web/components/tasks/TaskColorPicker.tsx:TaskColorPicker]` (default export) — `TaskColorPicker({ colors, disabled, busy, error, onSave, }: { colors: TaskColors disabled: boolean busy: boolean error?: string onSave: SaveColors })`.
- web/components/tasks/TaskLinkSelector.tsx: `[web/components/tasks/TaskLinkSelector.tsx:TaskLinkSelector]` (default export) — `TaskLinkSelector({ sessionId, workspaceId, draftTaskIds = [], onDraftChange, onLinked, }: { sessionId?: string | null workspaceId: string draftTaskIds?: string[] onDraftChange?: (ids: string[]) => void onLinked?: () => void })`.
- web/components/tasks/TaskPanelSection.tsx: `[web/components/tasks/TaskPanelSection.tsx:TaskPanelSection]` (default export) — `TaskPanelSection({ sessionId, draftTaskIds = [], onDraftChange, }: { sessionId: string | null draftTaskIds?: string[] onDraftChange?: (ids: string[]) => void })`.

## Depends on / used by

External imports: `lucide-react`, `next/link`, `react`, `react-i18next`.
Cross-contract implementation dependencies: `web/hooks/use-outside-click.ts`, `web/hooks/useModalDialog.ts`, `web/lib/task-board-api.ts`, `web/lib/task-board-store.ts`, `web/lib/workspace-scope.ts`.
Observed direct importers: `web/app/(workspace)/kanban/page.tsx`, `web/app/(workspace)/layout.tsx`, `web/components/chat/home/ChatComposer.tsx`, `web/components/chat/home/SessionViewerPanel.tsx`.

## Invariants

- `[web/components/tasks/TaskBoardRuntime.tsx:TaskBoardRuntime]` mounts `[web/lib/task-board-store.ts:startTaskBoardSync]` in one effect and returns its children; synchronization cleanup is the function returned by that store entry point.


## Side Effects

- The runtime component delegates network/listener ownership to task-board-store; task links use account-wide board URLs rather than a selected content workspace.


## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.

