# Research: answer streaming, persistence and reload (for design_draft.md Q4, Q5, Q5a, Q6)

* Date: 2026-10-29. Read-only investigation by a Sonnet subagent. Spot-checked by the Elephant: no message-metadata update path in `sqlite_store.py` (only `UPDATE messages SET parent_message_id`, line 515); `_persisted_answer` at `executor.py:158-163`; `hydrateMessages` copies only `client_submission_id` / `orphaned_failed_turn` (`ChatStateAdapter.tsx:2004-2008`) — confirmed.
* Abbreviations: EX = `deeptutor/services/session/turns/executor.py`, SH = `deeptutor/services/session/_turn_runtime_shared.py`, CSA = `web/features/chat/ChatStateAdapter.tsx`, STORE = `deeptutor/services/session/sqlite_store.py`.

## 1. Live streaming (VERIFIED)
- Loop emits visible text via `stream.content` with `call_id`, `call_kind` (`agent_loop_round` | `llm_final_response`); `<think>` goes to trace (`agent_loop.py:1226, 1261-1296, 1484`).
- Every event stamped `session_id`, `turn_id`, `seq` (`turns/lifecycle.py:669-685`); client appends content per `shouldAppendEventContent` (`web/lib/stream.ts:16-30`), dedupes on `(turn_id, seq)` (`CSA:651-658`); retracted rounds recomputed (`CSA:995-1003`).
- zh only: client applies its own emphasis repair while streaming (`CSA:1006`).
- `turn_id` known from the first `session` event (`request_preparer.py:866-889`). No persisted message id while streaming (negative optimistic id, `CSA:902-960`); persisted ids arrive on DONE as `assistant_message_id` / `user_message_id` (`EX:1194-1203`); reconcile remaps ids, not content (`web/lib/turn-reconcile.ts:58-120`).

## 2. Persistence (VERIFIED)
- `add_message(role="assistant", content, …, metadata)` (`EX:1121-1165`); `events_json` is `[]`; full trace including CONTENT deltas in `turn_events` (`STORE:358-373`), linked via `turns.assistant_message_id`.
- Stored content = `clean_thinking_tags("".join(captured − retracted))` then `.strip()` (`EX:158-163`, `SH:124-135`, `deeptutor/services/llm/utils.py:180-202`); zh gets `_repair_chinese_emphasis_for_persistence` (`EX:1110-1113`, `SH:257-279`). Not byte-identical to the streamed concatenation.
- Renderers re-normalise for display (`RichMarkdownRenderer.tsx:126`, `markdown-display.ts:957-979`); hydration pre-normalises assistant content (`CSA:1993`). Display offsets ≠ stored offsets.

## 3. Reload (VERIFIED)
- `GET /sessions/{id}` returns stored `content` + bounded event preview with no content events (`STORE:2600-2716`, `event_preview.py`). Text on reload comes only from `content`.
- A running turn reloads by replaying `turn_events` from `after_seq: 0` (`CSA:2664-2694`).
- `extractMessageSegments` uses event text live, `layOutAnswerContent` + `assistant_content_offset` when settled (`AskUserOptions.tsx:313-330, 620-720`). `_stamp_content_offset` measures a stripped, non-zh-repaired string (`SH:282-305`), so offsets can drift (INFERRED).

## 4. Cancellation and failure (VERIFIED unless noted)
- Cancel: ERROR(cancelled) → persists partial `_persisted_answer()` as an assistant row (no zh repair, auto-chained parent) → DONE without message ids (`EX:1255-1347`). Client disconnects and ends locally (`CSA:3256-3290`); optimistic ids persist until the next `loadSession` (INFERRED).
- Generic exception: ERROR + DONE(failed); no assistant row; partial text gone after reload (`EX:1348-1410`).

## 5. Regenerate and edit-branching (VERIFIED)
- Regenerate (last turn only, none active): deletes the old assistant row (`request_preparer.py:894-897`, `STORE:2344-2348`), inserts a new row with a fresh id and a new turn id (`superseded_turn_id` recorded); old `turn_events` remain.
- Edit: new sibling user row; non-selected branch rows unchanged. `selected_branches` is a session preference (`sessions.py:90, 707`); tree walk `web/lib/message-branches.ts:137-200`. LLM context = ancestor path only (`STORE:2857+`, `context_builder.py:623-660`).
- PocketBase ids are strings; parent link in `metadata_json["_parent_message_id"]` (`pocketbase_store.py:46-48, 885-904`). Treat ids as opaque.

## 6. Message metadata (VERIFIED)
- Written only at insert (`EX:1100-1109`; cancel path builds its own dict `EX:1300-1320`). No update method.
- Read: `_serialize_message` returns parsed metadata (`STORE:2575-2593`); REST passes it minus private keys (`sessions.py:455`). Web drops assistant metadata in `hydrateMessages` except two keys (`CSA:2004-2008`).
- Custom `turn_events` types are persisted but excluded from the preview unless `event_preview.py` changes.

## 7. Context building (VERIFIED)
- `ContextBuilder.build` loads ancestors via `get_messages_for_context(session_id, leaf_message_id=…)` (`context_builder.py:623+`).
- Injection hooks on `UnifiedContext` (`EX:921-960`): `sidebar_context` (selection tutor → `sidebar_tutor_context` block, `prompt_blocks.py:151`), `source_manifest`, memory, journal, persona, skills.
- Selection tutor grounding: `_resolve_selection_tutor_context` / `_selection_is_grounded` (`SH:1272-1334`), whitespace-tolerant substring match.

## 8. Evals (VERIFIED)
- `tests/services/llm/test_llm_live.py` is a manual smoke script, no behaviour assertions.
- No direct-vs-long-answer eval exists. RAG eval harness at `tests/services/rag/eval/` (dataset, metrics, runner, report, diff) is a structural precedent.
- Related tests: `tests/services/session/test_turn_runtime.py`, `tests/core/test_answer_call_kinds.py` (frontend/backend drift guard), `tests/services/session/test_regenerate.py`. Pytest markers `integration`, `redis_integration` (`pyproject.toml:496-501`).

## Implications (subagent)
1. Derive units from stored `content`, not the stream or display string.
2. Stream-time units are provisional; IDs settle at DONE from the stored string.
3. No message id while streaming; key provisional units by `turn_id` + ordinal.
4. Cancelled turns persist partial content (client lacks the id until reload); failed turns persist nothing.
5. Regenerate mints new message and turn ids; edit branches keep ids.
6. Metadata only at insert (normal and cancel paths); client must copy new keys.
7. Do not reuse `assistant_content_offset`.
8. Ids are opaque (PocketBase strings).
