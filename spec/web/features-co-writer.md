# Web features-co-writer

## Overview

An empty library presents draft creation, template and Word import in the empty state.
A populated library presents those actions in the page header.

Document workspace with versioned local drafts, grouped undo/redo, selection edit cancellation, synchronized editor/preview scrolling and persisted split preferences.

## Key files

This contract owns 7 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/features/co-writer/components/CoWriterWorkspace.tsx` | `CoWriterWorkspaceProps`, `CoWriterWorkspace` |
| `web/features/co-writer/hooks/useDocumentLifecycle.ts` | `useDocumentLifecycle` |
| `web/features/co-writer/hooks/useSelectionEdit.ts` | `useSelectionEdit` |
| `web/features/co-writer/hooks/useSplitPane.ts` | `useSplitPane` |
| `web/features/co-writer/hooks/useSynchronizedScroll.ts` | `ScrollSyncSource`, `useSynchronizedScroll` |
| `web/features/co-writer/model/editor-state.ts` | `EditorHistoryState`, `SelectedTextRange`, `ScrollMarker`, `createEditorHistory`, `applyEditorEdit`, `closeEditorEditGroup`, `undoEditorEdit`, `redoEditorEdit`, `replaceSelectedText`, `clampPanelRatio`, `interpolateScrollMarker`, `shouldCommitAutosave` |
| `web/features/co-writer/storage/drafts.ts` | `DRAFT_STORAGE_VERSION`, `DRAFT_STORAGE_PREFIX`, `LEGACY_DRAFT_STORAGE_PREFIX`, `SPLIT_RATIO_KEY`, `SYNC_SCROLL_KEY`, `StoredDraft`, `KeyValueStorage`, `loadDraft`, `saveDraft`, `clearDraft`, `loadSplitRatio`, `saveSplitRatio`, `loadSynchronizedScroll`, `saveSynchronizedScroll` |

## Interface

- web/features/co-writer/components/CoWriterWorkspace.tsx: `[web/features/co-writer/components/CoWriterWorkspace.tsx:CoWriterWorkspaceProps]`; `[web/features/co-writer/components/CoWriterWorkspace.tsx:CoWriterWorkspace]` (default export) — `CoWriterWorkspace({ docId }: CoWriterWorkspaceProps)`.
- web/features/co-writer/hooks/useDocumentLifecycle.ts: `[web/features/co-writer/hooks/useDocumentLifecycle.ts:useDocumentLifecycle]` — `useDocumentLifecycle()`.
- web/features/co-writer/hooks/useSelectionEdit.ts: `[web/features/co-writer/hooks/useSelectionEdit.ts:useSelectionEdit]` — `useSelectionEdit()`.
- web/features/co-writer/hooks/useSplitPane.ts: `[web/features/co-writer/hooks/useSplitPane.ts:useSplitPane]` — `useSplitPane(containerRef: RefObject<HTMLElement | null>)`.
- web/features/co-writer/hooks/useSynchronizedScroll.ts: `[web/features/co-writer/hooks/useSynchronizedScroll.ts:ScrollSyncSource]`; `[web/features/co-writer/hooks/useSynchronizedScroll.ts:useSynchronizedScroll]` — `useSynchronizedScroll()`.
- web/features/co-writer/model/editor-state.ts: `[web/features/co-writer/model/editor-state.ts:EditorHistoryState]`; `[web/features/co-writer/model/editor-state.ts:SelectedTextRange]`; `[web/features/co-writer/model/editor-state.ts:ScrollMarker]`; `[web/features/co-writer/model/editor-state.ts:createEditorHistory]` — `createEditorHistory(content = ""): EditorHistoryState`; `[web/features/co-writer/model/editor-state.ts:applyEditorEdit]` — `applyEditorEdit(state: EditorHistoryState, content: string, options: { group?: string; limit?: number } = {}): EditorHistoryState`; `[web/features/co-writer/model/editor-state.ts:closeEditorEditGroup]` — `closeEditorEditGroup(state: EditorHistoryState): EditorHistoryState`; `[web/features/co-writer/model/editor-state.ts:undoEditorEdit]` — `undoEditorEdit(state: EditorHistoryState): EditorHistoryState`; `[web/features/co-writer/model/editor-state.ts:redoEditorEdit]` — `redoEditorEdit(state: EditorHistoryState): EditorHistoryState`; `[web/features/co-writer/model/editor-state.ts:replaceSelectedText]` — `replaceSelectedText(content: string, range: SelectedTextRange, replacement: string): string | null`; `[web/features/co-writer/model/editor-state.ts:clampPanelRatio]` — `clampPanelRatio(ratio: number, min = 0.18, max = 0.82): number`; `[web/features/co-writer/model/editor-state.ts:interpolateScrollMarker]` — `interpolateScrollMarker(markers: readonly ScrollMarker[], sourcePosition: number): number`; `[web/features/co-writer/model/editor-state.ts:shouldCommitAutosave]` — `shouldCommitAutosave(requestRevision: number, currentRevision: number): boolean`.
- web/features/co-writer/storage/drafts.ts: `[web/features/co-writer/storage/drafts.ts:DRAFT_STORAGE_VERSION]`; `[web/features/co-writer/storage/drafts.ts:DRAFT_STORAGE_PREFIX]`; `[web/features/co-writer/storage/drafts.ts:LEGACY_DRAFT_STORAGE_PREFIX]`; `[web/features/co-writer/storage/drafts.ts:SPLIT_RATIO_KEY]`; `[web/features/co-writer/storage/drafts.ts:SYNC_SCROLL_KEY]`; `[web/features/co-writer/storage/drafts.ts:StoredDraft]`; `[web/features/co-writer/storage/drafts.ts:KeyValueStorage]`; `[web/features/co-writer/storage/drafts.ts:loadDraft]` — `loadDraft(storage: KeyValueStorage, docId: string): StoredDraft | null`; `[web/features/co-writer/storage/drafts.ts:saveDraft]` — `saveDraft(storage: KeyValueStorage, docId: string, content: string, revision: number, now = Date.now()): StoredDraft | null`; `[web/features/co-writer/storage/drafts.ts:clearDraft]` — `clearDraft(storage: KeyValueStorage, docId: string): boolean`; `[web/features/co-writer/storage/drafts.ts:loadSplitRatio]` — `loadSplitRatio(storage: KeyValueStorage): number`; `[web/features/co-writer/storage/drafts.ts:saveSplitRatio]` — `saveSplitRatio(storage: KeyValueStorage, ratio: number): boolean`; `[web/features/co-writer/storage/drafts.ts:loadSynchronizedScroll]` — `loadSynchronizedScroll(storage: KeyValueStorage): boolean`; `[web/features/co-writer/storage/drafts.ts:saveSynchronizedScroll]` — `saveSynchronizedScroll(storage: KeyValueStorage, enabled: boolean): boolean`.

## Depends on / used by

External imports: `lucide-react`, `next/dynamic`, `next/navigation`, `react`, `react-i18next`.
Cross-contract implementation dependencies: `web/app/(workspace)/co-writer/sampleTemplate.ts`, `web/components/activity/index.ts`, `web/components/chat/home/ModelSelector.tsx`, `web/components/notebook/SaveToNotebookModal.tsx`, `web/features/chat/model/protocol.ts`, `web/features/knowledge/api/catalog.ts`, `web/hooks/useLLMOptions.ts`, `web/lib/api.ts`, `web/lib/co-writer-api.ts`, `web/lib/co-writer-events.ts`, `web/lib/knowledge-helpers.ts`, `web/shared/ui/Tooltip.tsx`.
Observed direct importers: `web/app/(workspace)/co-writer/[docId]/page.tsx`.

## Invariants

- The draft header wraps its action controls as the workspace narrows. The title and Rename control keep their own room alongside the back button. The editor and preview retain their split and independent controls.
- `[web/features/co-writer/model/editor-state.ts:replaceSelectedText]` returns null unless the full snapshot, range bounds and selected text still match.
- `[web/features/co-writer/model/editor-state.ts:applyEditorEdit]` ignores unchanged content, starts one undo entry per edit group, defaults to 50 retained entries and clears redo on new edits.
- `[web/features/co-writer/model/editor-state.ts:shouldCommitAutosave]` accepts only the current request revision.
- `[web/features/co-writer/storage/drafts.ts:loadDraft]` accepts only matching version-2/doc-id drafts; a legacy plain-text draft migrates only when storage permits, and a failed migration still returns its content.
- `[web/features/co-writer/components/CoWriterWorkspace.tsx:CoWriterWorkspace]` has an explicit failure branch: `throw new Error( (await response.text()) || t("Failed to edit selected text."), );`.
- `[web/features/co-writer/components/CoWriterWorkspace.tsx:CoWriterWorkspace]` has an explicit failure branch: `throw new Error(t("Streaming response body is missing."));`.
- `[web/features/co-writer/components/CoWriterWorkspace.tsx:CoWriterWorkspace]` has an explicit failure branch: `throw new Error( String(payload?.detail || t("Failed to edit selected text.")), );`.
- `[web/features/co-writer/components/CoWriterWorkspace.tsx:CoWriterWorkspace]` has an explicit failure branch: `throw new Error(t("Did not receive a final edit result."));`.
- `[web/features/co-writer/components/CoWriterWorkspace.tsx:CoWriterWorkspace]` has an explicit failure branch: `throw new Error( t( "The draft changed before AI edit finished. Please reselect the text and try again.", ), );`.
- `[web/features/co-writer/components/CoWriterWorkspace.tsx:CoWriterWorkspace]` has an explicit failure branch: `throw new Error(data?.detail || t("Failed to edit document."));`.
- `[web/features/co-writer/components/CoWriterWorkspace.tsx:CoWriterWorkspace]` has an explicit failure branch: `throw new Error( t("The draft changed while AI edit was running. Please try again."), );`.
- `[web/features/co-writer/components/CoWriterWorkspace.tsx:CoWriterWorkspace]` has an explicit failure branch: `throw new Error(data?.detail || t("Failed to auto-mark document."));`.
- `[web/features/co-writer/components/CoWriterWorkspace.tsx:CoWriterWorkspace]` has an explicit failure branch: `throw new Error( t("The draft changed while AI edit was running. Please try again."), );`.

## Side Effects

- `[web/features/co-writer/storage/drafts.ts:saveDraft]` writes `deeptutor.co_writer.draft.v2.` plus encoded document id; storage failures return null/false rather than escape.
- `[web/features/co-writer/hooks/useSelectionEdit.ts:useSelectionEdit]` aborts the previous selection request and aborts on unmount. Split drag owns pointer listeners; synchronized-scroll release uses a 90 ms timer.
- `web/features/co-writer/components/CoWriterWorkspace.tsx`: explicit calls to `setTimeout`, `window.addEventListener`, `window.removeEventListener`, `requestAnimationFrame`, `URL.createObjectURL`, `URL.revokeObjectURL`, `apiFetch`, `document.addEventListener`, `document.removeEventListener`, `cancelAnimationFrame`, `inner.addEventListener`, `inner.removeEventListener`, `router.push`.
- `web/features/co-writer/hooks/useSplitPane.ts`: explicit calls to `window.addEventListener`, `window.removeEventListener`.
- `web/features/co-writer/hooks/useSynchronizedScroll.ts`: explicit calls to `setTimeout`.
- `web/features/co-writer/storage/drafts.ts`: explicit calls to `storage.removeItem`, `storage.setItem`.

## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.
