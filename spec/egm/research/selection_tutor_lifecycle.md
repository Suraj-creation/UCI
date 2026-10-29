# Research: Selection Tutor lifecycle (for design_draft.md Q7a, Q8, Q6)

* Date: 2026-10-29. Read-only investigation by a Sonnet subagent. Headline claim spot-checked by the Elephant: `SessionViewerPanel.tsx:288` (`useState<ViewerTab[]>([])`), `:355-361` (tabs wiped on session change), `:503` (`followupSessionId: null`), `QuizFollowupTabBody.tsx:91-96` (no hydration without a followup id) — confirmed.
* Paths relative to `DeepTutor/`.

## Headline (VERIFIED)
Tutor tabs, their threads and the child-session id are memory-only. After a reload the learner gets an empty tab. The backend child session survives, but nothing links the selection back to it. A re-send after reload creates a second child session; the first is orphaned.

## 1. Creation (VERIFIED)
- Button `web/features/chat/components/ChatWorkspace.tsx:2620-2635` → `openSelectionTutor` (`:1731-1746`) → `openSelectionTutorTab` (`SessionViewerPanel.tsx:478-535`): pushes a React-state tab; no backend call.
- Tab id `selection-tutor:<parent>:<fnv32(parent, sourceMessageId, selectedText)>` (`web/lib/selection-tutor.ts:32-44`).
- Child session created on first message: `QuizFollowupContext.tsx:~468-490` sends `start_turn` with `session_id: null`, `capability: "chat"`, `selection_tutor_context` (`selection-tutor.ts:46-60`).
- Backend `request_preparer.py:641-692` validates the parent and writes `preferences_json`: `parent_session_id`, `session_kind: "selection_tutor"`, course and workspace ids (`sqlite_store.py:~3099`).
- NOT persisted: selected text, `source_message_id`, offsets or locator. They exist only per turn in the payload and `UnifiedContext.metadata` (`executor.py:~962`). The source passage is deliberately not copied into child history (`executor.py:533-537`).
- Selection is a client string from `textFromDomSelection` (`selection-tutor.ts:91`, KaTeX → LaTeX); no DOM offsets.

## 2. Reattachment (VERIFIED)
- Tab list not persisted (no localStorage, URL or server). Only panel width and the open flag persist (`ChatWorkspace.tsx:~422`).
- `followupSessionId: null` makes `QuizFollowupTabBody.tsx:91-96` skip hydration; hydration via `getSession` exists only for quiz notebook entries.
- Child id held only in `QuizFollowupProvider` state (`QuizFollowupContext.tsx:~295-310`), keyed by the tab hash; survives tab close/reopen while the page stays mounted; lost on reload.
- No API finds "children of parent P for message M and selection S".

## 3. Anchoring (VERIFIED)
- Client sends selected text, parent id, source message id and the source text (capped at 24k chars, `selection-tutor.ts:2, 24-29`).
- Server resolves authoritatively per turn: `_turn_runtime_shared.py:1290-1328` re-reads the source message via `store.get_messages_for_context(parent, source_message_id)` and requires the selection to occur in it (`_selection_is_grounded`, `:1272-1287`, whitespace-normalised, LaTeX-aware); errors "source message was not found" / "Selected text was not found in the authoritative source message".
- Injected each turn as a system-level `sidebar_tutor_context` block (`_format_selection_tutor_context`, `:1499-1560`; `prompt_blocks.py:151-152`), not history.
- Tutor runs plain `chat` with `allowed_builtin_tools=[]` (`executor.py:926`), no journal, no image carry-over, no task board.

## 4. Lifecycle
- Parent deleted (VERIFIED): `DELETE /sessions/{id}` (`api/routers/sessions.py:619-651`) cascades to descendants of any depth in app code, leaf-first. No DB foreign key. `soft_delete_session` and purge (`:682`) do not cascade and have no non-test caller (INFERRED: unsafe if wired up).
- Course/archive/workspace change cascades one level only (`sessions.py:606-616`).
- Source message deleted (VERIFIED): `DELETE /sessions/{id}/messages/{mid}` (`:714`) has no child handling; the next tutor turn fails grounding.
- Regenerate / edit-branch (INFERRED): old rows remain, so the child still grounds against the old message, which the main UI no longer shows. Tabs are wiped on session change but not on branch change.
- Listing (VERIFIED): `GET /sessions` without `workspace_id` and `GET /sessions/search` include children (`sqlite_store.py:3025-3040, 3153+`); the frontend filters them (`SidebarShell.tsx:181`, `CoursesShelf.tsx:83`, `ChatHistorySection.tsx:170-174` "Tutor threads").

## 5. Concurrency (VERIFIED)
- One active turn per session id (`sqlite_store.py:1506-1521`; lease `request_preparer.py:~735`). The child has its own id, so a tutor turn can run while the parent streams. Own WebSocket per thread (`QuizFollowupContext.tsx:~383-405`).
- A source message still streaming is not yet persisted with final text, so grounding against it can fail.

## 6. Triggers (VERIFIED unless noted)
- `onMouseUp` / `onKeyUp` on the messages container only (`ChatWorkspace.tsx:2536-2537`, handler `:1664-1727`). No `selectionchange`, touch or pointer.
- Rejects selections under 2 chars and selections across two messages; requires an integer, persisted `msg.id` (`:1683-1706`).
- Keyboard path weak, touch unreliable (INFERRED).
- No nesting in the UI (no selection handler in `QuizFollowupTabBody.tsx`); backend would permit it (`validate_parent_assignment` rejects only cycles).

## Risks for the design (subagent)
1. No durable anchor on the child; add `preferences_json` fields and a lookup by parent.
2. Tab list and child id are memory-only; need server lookup keyed on (parent, message, unit or selection) and hydration via `getSession`.
3. Anchor drift: grounding is a string match against the live message.
4. Cascade covers only hard `DELETE`.
5. Children leak into list and search APIs unless filtered.
6. Triggers are mouse/key-up only.
7. Nesting permitted in the backend, blocked in the UI, untested.
8. The source must be persisted before a tutor turn can ground on it.
