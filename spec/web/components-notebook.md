# Web components-notebook

## Overview

Notebook library selection, records, record actions and save-to-notebook interactions.

On phones, `/notebooks` opens the library at full width. Selecting a notebook opens its
record pane at the canonical ID URL, with a Notebooks link back to the same course scope.
Desktop keeps the library and selected records side by side.

## Key files

This contract owns 8 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/components/notebook/NotebookConsole.tsx` | `NotebookCourseScope`, `NotebookConsole` |
| `web/components/notebook/NotebookRecordActions.tsx` | `NotebookRecordActions` |
| `web/components/notebook/NotebookRecordPicker.tsx` | `NotebookRecordPicker` |
| `web/components/notebook/NotebookRecordRow.tsx` | `NotebookRecordRow` |
| `web/components/notebook/NotebookSelector.tsx` | `NotebookSelector` |
| `web/components/notebook/SaveToNotebookModal.tsx` | `NotebookSavePayload`, `NotebookSaveMessage`, `SaveToNotebookModal` |
| `web/components/notebook/useNotebookLibrary.ts` | `NotebookLibrary`, `NotebookDetailState`, `useNotebookLibrary` |
| `web/components/notebook/useNotebookSelection.ts` | `useNotebookSelection` |

## Interface

- web/components/notebook/NotebookConsole.tsx: `[web/components/notebook/NotebookConsole.tsx:NotebookCourseScope]`; `[web/components/notebook/NotebookConsole.tsx:NotebookConsole]` (default export) — `NotebookConsole({ initialNotebookId, courseScope = null, onScopeChanged, }: NotebookConsoleProps)`.
- web/components/notebook/NotebookRecordActions.tsx: `[web/components/notebook/NotebookRecordActions.tsx:NotebookRecordActions]` (default export) — `NotebookRecordActions({ targets, disabled = false, onEdit, onDelete, onRelocate, }: NotebookRecordActionsProps)`.
- web/components/notebook/NotebookRecordPicker.tsx: `[web/components/notebook/NotebookRecordPicker.tsx:NotebookRecordPicker]` (default export) — `NotebookRecordPicker({ open, onClose, onApply, actionLabel = "Use Selected Records ({n})", }: NotebookRecordPickerProps)`.
- web/components/notebook/NotebookRecordRow.tsx: `[web/components/notebook/NotebookRecordRow.tsx:NotebookRecordRow]` (default export) — `NotebookRecordRow({ record, notebooks, currentNotebookId, expanded, onToggle, onEdit, onDelete, onRelocate, onOpenSession, }: NotebookRecordRowProps)`.
- web/components/notebook/NotebookSelector.tsx: `[web/components/notebook/NotebookSelector.tsx:NotebookSelector]` (default export) — `NotebookSelector({ notebooks, expandedNotebooks, notebookRecordsMap, selectedRecords, loadingNotebooks, loadingRecordsFor, isLoading, onToggleExpanded, onToggleRecord, onSelectAll, onDeselectAll, onClearAll, onCreateSession, actionLabel, }: NotebookSelectorProps)`.
- web/components/notebook/SaveToNotebookModal.tsx: `[web/components/notebook/SaveToNotebookModal.tsx:NotebookSavePayload]`; `[web/components/notebook/SaveToNotebookModal.tsx:NotebookSaveMessage]`; `[web/components/notebook/SaveToNotebookModal.tsx:SaveToNotebookModal]` (default export) — `SaveToNotebookModal({ open, payload, messages, onClose, onSaved, }: SaveToNotebookModalProps)`.
- web/components/notebook/useNotebookLibrary.ts: `[web/components/notebook/useNotebookLibrary.ts:NotebookLibrary]`; `[web/components/notebook/useNotebookLibrary.ts:NotebookDetailState]`; `[web/components/notebook/useNotebookLibrary.ts:useNotebookLibrary]` — `useNotebookLibrary(initialId?: string | null, scopeIds?: readonly string[] | null): NotebookLibrary`.
- web/components/notebook/useNotebookSelection.ts: `[web/components/notebook/useNotebookSelection.ts:useNotebookSelection]` — `useNotebookSelection()`.

## Depends on / used by

External imports: `lucide-react`, `next/dynamic`, `next/link`, `next/navigation`, `react`, `react-i18next`.
Cross-contract implementation dependencies: `web/components/common/PickerHeader.tsx`, `web/components/common/PickerShell.tsx`, `web/components/ui/ConfirmDialog.tsx`, `web/lib/api.ts`, `web/lib/courses-api.ts`, `web/lib/notebook-api.ts`, `web/lib/notebook-selection-types.ts`, `web/lib/notifications.ts`, `web/lib/resource-routes.ts`, `web/shared/ui/Tooltip.tsx`.
Observed direct importers: `web/app/(utility)/notebooks/NotebooksRoute.tsx`, `web/app/(workspace)/partners/[partnerId]/page.tsx`, `web/features/co-writer/components/CoWriterWorkspace.tsx`.

## Invariants

- `[web/components/notebook/useNotebookSelection.ts:useNotebookSelection]` lists only nonempty notebooks, normalizes ids to strings and lazily caches records per notebook; selected records are keyed by record id and enriched with notebook identity.

- `[web/components/notebook/SaveToNotebookModal.tsx:SaveToNotebookModal]` has an explicit failure branch: `throw new Error(t("Failed to save to notebook."));`.
- `[web/components/notebook/SaveToNotebookModal.tsx:SaveToNotebookModal]` has an explicit failure branch: `throw new Error( String(event.payload.detail || t("Failed to save to notebook.")), );`.
- `[web/components/notebook/SaveToNotebookModal.tsx:SaveToNotebookModal]` has an explicit failure branch: `throw new Error( t( "No notebook accepted this save. Their files may be missing or damaged.", ), );`.
- `[web/components/notebook/SaveToNotebookModal.tsx:SaveToNotebookModal]` has an explicit failure branch: `throw new Error(t("Notebook save stream ended unexpectedly."));`.

## Side Effects

- The hook delegates reads to `[web/lib/notebook-api.ts:listNotebooks]` and `[web/lib/notebook-api.ts:getNotebook]`; fetch errors are logged, notebook list falls back empty, and loading markers clear in finally.

- `web/components/notebook/NotebookConsole.tsx`: explicit calls to `router.replace`, `router.push`, `URL.createObjectURL`, `URL.revokeObjectURL`.
- `web/components/notebook/NotebookRecordActions.tsx`: explicit calls to `document.addEventListener`, `document.removeEventListener`.
- `web/components/notebook/SaveToNotebookModal.tsx`: explicit calls to `apiFetch`.

## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.

