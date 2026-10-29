# Web components-whisper

## Overview

Whisper room composer, seat-filtered messages and room identity chip.

## Key files

This contract owns 3 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/components/whisper/WhisperComposer.tsx` | `WhisperComposer` |
| `web/components/whisper/WhisperMessageList.tsx` | `WhisperMessageList` |
| `web/components/whisper/WhisperRoomChip.tsx` | `WhisperRoomChip` |

## Interface

- web/components/whisper/WhisperComposer.tsx: `[web/components/whisper/WhisperComposer.tsx:WhisperComposer]` (default export) — `WhisperComposer({ seat, draft, busy, sendDisabled, inputDisabled, showEndButton, endDisabled, onDraftChange, onSend, onEnd, }: WhisperComposerProps)`.
- web/components/whisper/WhisperMessageList.tsx: `[web/components/whisper/WhisperMessageList.tsx:WhisperMessageList]` (default export) — `WhisperMessageList({ messages, seat, }: WhisperMessageListProps)`.
- web/components/whisper/WhisperRoomChip.tsx: `[web/components/whisper/WhisperRoomChip.tsx:WhisperRoomChip]` (default export) — `WhisperRoomChip({ roomId }: WhisperRoomChipProps)`.

## Depends on / used by

External imports: `lucide-react`, `react`, `react-i18next`.
Cross-contract implementation dependencies: `web/components/common/MarkdownRenderer.tsx`, `web/lib/composer-keyboard.ts`, `web/lib/use-ime-composing.ts`, `web/lib/whisper-transcript.ts`.
Observed direct importers: `web/app/(workspace)/whisper/page.tsx`.

## Invariants

- `[web/components/whisper/WhisperComposer.tsx:WhisperComposer]` separates sendDisabled from inputDisabled so a busy request need not lock drafting; Enter respects IME composition and send gating, while the send button also requires nonblank draft.
- `[web/components/whisper/WhisperMessageList.tsx:WhisperMessageList]` uses Markdown only for non-user/non-system messages, labels whisper/debrief stages and suppresses internal whisper visitor/trainee source labels; empty transcripts show seat-specific instructions.


## Side Effects

- Composer mutates parent draft/send/end state through callbacks and maintains IME refs; message rendering uses passed data. `[web/components/whisper/WhisperRoomChip.tsx:WhisperRoomChip]` additionally writes the room ID to navigator.clipboard, sets copied feedback and schedules a1500ms window timer to clear it; clipboard denial is swallowed. These components do not own the room WebSocket; the routed page owns transport.


## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.

