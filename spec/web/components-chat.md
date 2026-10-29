# Web components-chat

## Overview

Chat reference pickers and chat-space menu. [Home](components-chat-home.md) owns the composer/session presentation and [preview](components-chat-preview.md) owns binary/text document renderers.

## Key files

This contract owns 8 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/components/chat/BookReferencePicker.tsx` | `BookReferencePicker` |
| `web/components/chat/HistorySessionPicker.tsx` | `SelectedHistorySession`, `HistorySessionPicker` |
| `web/components/chat/MemoryPicker.tsx` | `MemoryPicker` |
| `web/components/chat/MyAgentsPicker.tsx` | `MyAgentsPicker` |
| `web/components/chat/PersonaPicker.tsx` | `PersonaPicker` |
| `web/components/chat/QuestionBankPicker.tsx` | `SelectedQuestionEntry`, `QuestionBankPicker` |
| `web/components/chat/ReadingReferencePicker.tsx` | `ReadingReferencePicker` |
| `web/components/chat/space/ChatSpaceMenu.tsx` | `ChatSpaceSelectionCounts`, `ChatSpaceMenu` |

## Interface

- web/components/chat/BookReferencePicker.tsx: `[web/components/chat/BookReferencePicker.tsx:BookReferencePicker]` (default export) — `BookReferencePicker({ open, initialReferences, onClose, onApply, }: BookReferencePickerProps)`.
- web/components/chat/HistorySessionPicker.tsx: `[web/components/chat/HistorySessionPicker.tsx:SelectedHistorySession]`; `[web/components/chat/HistorySessionPicker.tsx:HistorySessionPicker]` (default export) — `HistorySessionPicker({ open, onClose, onApply, }: HistorySessionPickerProps)`.
- web/components/chat/MemoryPicker.tsx: `[web/components/chat/MemoryPicker.tsx:MemoryPicker]` (default export) — `MemoryPicker({ open, initialFiles, onClose, onApply, }: MemoryPickerProps)`.
- web/components/chat/MyAgentsPicker.tsx: `[web/components/chat/MyAgentsPicker.tsx:MyAgentsPicker]` (default export) — `MyAgentsPicker({ open, onClose, onApply, }: MyAgentsPickerProps)`.
- web/components/chat/PersonaPicker.tsx: `[web/components/chat/PersonaPicker.tsx:PersonaPicker]` (default export) — `PersonaPicker({ open, initialPersona, onClose, onApply, }: PersonaPickerProps)`.
- web/components/chat/QuestionBankPicker.tsx: `[web/components/chat/QuestionBankPicker.tsx:SelectedQuestionEntry]`; `[web/components/chat/QuestionBankPicker.tsx:QuestionBankPicker]` (default export) — `QuestionBankPicker({ open, initialSelected, onClose, onApply, }: QuestionBankPickerProps)`.
- web/components/chat/ReadingReferencePicker.tsx: `[web/components/chat/ReadingReferencePicker.tsx:ReadingReferencePicker]` (default export) — `ReadingReferencePicker({ open, initialReferences, onClose, onApply, }: ReadingReferencePickerProps)`.
- web/components/chat/space/ChatSpaceMenu.tsx: `[web/components/chat/space/ChatSpaceMenu.tsx:ChatSpaceSelectionCounts]`; `[web/components/chat/space/ChatSpaceMenu.tsx:ChatSpaceMenu]` (default export).

## Depends on / used by

External imports: `lucide-react`, `react`, `react-i18next`.
Cross-contract implementation dependencies: `web/components/common/PickerHeader.tsx`, `web/components/common/PickerShell.tsx`, `web/lib/book-api.ts`, `web/lib/book-references.ts`, `web/lib/book-types.ts`, `web/lib/chat-import/agent-store.ts`, `web/lib/chat-import/attribution.ts`, `web/lib/chat-import/index.ts`, `web/lib/imports-api.ts`, `web/lib/message-content.ts`, `web/lib/notebook-api.ts`, `web/lib/personas-api.ts`, `web/lib/picker-origin.ts`, `web/lib/question-bank-answers.ts`, `web/lib/reading-api.ts`, `web/lib/reading-references.ts`, `web/lib/session-api.ts`, `web/lib/session-title.ts`, `web/lib/space-items.ts`, `web/shared/ui/Tooltip.tsx`.
Observed direct importers: `web/components/chat/home/ChatComposer.tsx`, `web/components/chat/home/ComposerInput.tsx`, `web/components/chat/home/StandaloneComposer.tsx`, `web/features/chat/components/ChatWorkspace.tsx`, `web/features/chat/messages/ChatMessageList.tsx`.

## Invariants

- `[web/components/chat/MemoryPicker.tsx:MemoryPicker]` resets its local selection from initialFiles on each open, toggles entries without mutating the prop array, disables Apply for an empty selection and calls onApply before onClose. The selectable memory options are summary/profile.
- Reference pickers return selections to their callers; they do not themselves start a chat turn. The nested space menu remains inside this ownership boundary, while the composer/viewer and previews are separately linked contracts.


## Side Effects

- `[web/components/chat/MemoryPicker.tsx:MemoryPicker]` owns React selection state and an open/reset effect; Apply invokes caller callbacks. PickerShell owns its focus trap, body scroll lock and open-body flag. These state/context/DOM changes are side effects even though this picker has no direct network request.
- Other pickers delegate catalog/session/resource reads to their imported API clients; explicit HTTP/timer/listener sites are listed below where present.


## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.

