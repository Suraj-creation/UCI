MIGRATION & ROLLBACK BRAINSTORM (Mode: BRAINSTORM, read-only)

Bottom line: Slice 1 needs no SQL schema change. Everything rides in existing JSON blobs (`messages.metadata_json`, `turn_events.metadata_json`, `sessions.preferences_json`). The risk is in four places the concept does not mention: settled-message reload, rollback, history replay, and exploration-thread storage. The partner-consultation pattern is the wrong store. An existing "selection tutor" child-session mechanism fits much better.

All paths below are relative to `C:/Users/Govin/Desktop/deeptutor/DeepTutor/`.

## A. How storage and replay work today (verified)

1. **Schema and migration.**
   - `deeptutor/services/session/sqlite_store.py` lines 290-315: `messages` has `content`, `events_json`, `attachments_json`, `metadata_json` and `parent_message_id`.
   - `turn_events` (lines 358-370) has `type`, `source`, `stage`, `content`, `metadata_json`, `seq`, unique on `(turn_id, seq)`.
   - There is no `schema_version` or `user_version`; a grep for both returned nothing. Migrations (lines 475-534) are idempotent and run on every start: `CREATE TABLE IF NOT EXISTS`, then `PRAGMA table_info` and `ALTER TABLE ADD COLUMN`. Additive changes are rollback-safe because old code ignores new columns and tables.
   - There is also `deeptutor/services/session/pocketbase_store.py`. Parity with it is UNVERIFIED.

2. **Where a stretch would be stored if it goes in a tool call.** There is no dedicated column.
   - The assistant row's `content` is only the concatenated CONTENT deltas. See `deeptutor/services/session/turns/executor.py` 1054-1056 (capture), 1110-1166 (persist) and `_turn_runtime_shared.py` 41-48.
   - Terminator-tool text counts as answer content because `call_kind` is `llm_final_response`, which is in `_ANSWER_CONTENT_CALL_KINDS` (`_turn_runtime_shared.py` line 37). `deeptutor/agents/loop/pipeline.py` 1643-1672 emits it as a CONTENT event with `tool_metadata` attached.
   - The tool call and its arguments live in `turn_events` (TOOL_CALL and TOOL_RESULT). The assistant row's `events_json` is written as `[]` (executor 1126).
   - The full model exchange, including tool_call arguments verbatim, is stored in `messages.metadata_json["model_turn"]` (`deeptutor/agents/loop/agent_loop.py` 374-392, `deeptutor/services/session/model_history.py` 14, 40-107).
   - So one stretch is stored up to three times: flattened `content`, `turn_events` metadata, and `model_turn.tool_calls.arguments`.

3. **Settled reload does not replay full events.**
   - `_get_messages_sync` (sqlite_store 2703-2736) returns a bounded preview from `_canonical_trace_preview_sync` (2600-2663) and `deeptutor/services/session/event_preview.py`. Limits are 200 events and 128 KB (lines 14-15). CONTENT events are not in the preview.
   - Only terminal, `result`, `tool_call`, `tool_result` and "card" events survive. A card is an event whose metadata has `ask_user` or `mastery_question` (`event_preview.py` 36-48; the SQL allowlist at sqlite_store 2619-2625).
   - The frontend rebuilds the body from the `content` string, placing cards at `assistant_content_offset`. Offsets are stamped on TOOL_CALL and resolved ask_user events (`_turn_runtime_shared.py` 282-305). Layout code: `web/components/chat/home/AskUserOptions.tsx` 666-679 and 697-726.

4. **Live replay and reconnect.**
   - `TurnEventJournal.replay` (`deeptutor/runtime/coordination/journal.py` 79-94) merges durable and shared-stream events by `seq`. It raises `ValueError` if the two copies of an event differ in `type/source/stage/content/metadata` (lines 85-87).
   - `subscribe_turn` (`deeptutor/services/session/turns/lifecycle.py` 354-410) replays backlog after `after_seq`, then live events. It synthesises a DONE if none arrived.
   - Every unit event is an ordinary event with a `seq`, so a unit-structured stretch replays correctly mid-stream, provided each event is complete and immutable at publish time.

5. **History for the next model call.**
   - `ContextBuilder.build` (`deeptutor/services/session/context_builder.py` 636-687) prefers `model_turn` and replays whole turns including tool_calls (`model_history.py` 133-168). It falls back to display text (`content` plus ask_user clarifications, `context_builder.py` 170-190) when `model_turn` is absent or invalid.
   - Summarisation (`context_builder.py` 689-805) builds its transcript from `content` only.
   - The Continue summary would enter as part of the prepared user message. `executor.py` 859-862 shows the same mechanism for `[Workspace Context]`. `model_turn` stores that prepared input while the display row keeps `raw_user_content` (878-883), so the model history keeps the summary and the UI does not show it.

6. **Edit-branch and regenerate.**
   - A new assistant row gets `parent_message_id` set to the user row (executor 1121-1166). Message ids are SQLite autoincrement integers, assigned only at the end of the turn. The frontend uses negative optimistic ids until DONE (executor 1188-1190).
   - Branch context is a path walk from the leaf (`sqlite_store.py` 2857-2893). `PUT /api/sessions/{id}/branch-selection` (`deeptutor/api/routers/sessions.py` 700-711) only writes `preferences.selected_branches`.

## B. Findings (lead with what is wrong or risky)

**1. Major (borderline Blocker). The flattened Markdown in `content` is load-bearing and must be deduplicated against the unit segment.**
- Compatibility hazard: if a lesson turn stores units only in tool arguments and `content` is empty, five paths break. These are old-code rollback rendering, title generation (`deeptutor/services/session/turns/title_service.py` 59-74 skips empty assistant content, so no title), session search (`sqlite_store.py` 3034-3057 matches on `content`), the summariser transcript, and the display-history fallback.
- If `content` holds the flattened text and the new frontend also renders a lesson segment from tool metadata, a reload shows the stretch twice. A settled message has no content events, so the frontend cannot tell which part of `content` is the lesson (`AskUserOptions.tsx` 666-679).
- Migration requirement:
  - The terminator CONTENT must carry a complete, readable flattened rendition. This is the existing ask_user pattern, `_flatten_ask_user_summary` (pipeline ~1255).
  - The lesson-carrying event must stamp both `assistant_content_offset` and a flattened-length field. The segment layout then consumes exactly that slice, so there is no duplicate.
  - A server-side flatten test must cover LaTeX, code fences and units that fail validation.

**2. Major. A new event key must be allowlisted in three or more places or it vanishes on reload.**
- The key must be added to `_CARD_METADATA_KEYS` (`event_preview.py` 36), to both SQL `cards` clauses (`sqlite_store.py` 2619-2625), and to the frontend's `extractMessageSegments`/`producesCard`. `_ask_user_events_sync` (2680-2701) is a related ask_user filter and probably does not apply.
- Otherwise the event competes with other trace rows under the 200-event and 128 KB caps and may be dropped. Server unit IDs then do not survive reload, and the stretch degrades to plain Markdown. That is graceful, but exploration anchors are lost.
- A single oversize event is replaced by a truncated stub (`event_preview.py` 126-134). Size-cap each stretch.
- PocketBase parity is UNVERIFIED.

**3. Major. Cancelled or truncated stretches lose their units.**
- The cancel path persists only `_persisted_answer()` (CONTENT text) plus the `model_turn` snapshot (executor 1293-1323). If units are shown live from previews (per-unit events or an `AskUserDraftEmitter`-style draft) but the flattened CONTENT is only emitted at tool completion, a cancel mid-stretch shows units live and leaves nothing after reload.
- `AskUserDraftEmitter` is hard-coded to `ask_user` (`deeptutor/agents/loop/ask_user_drafts.py` 44, 124). Its drafts are `progress` events, absent from the settled preview. `AskUserOptions.tsx` lines 658-660 explicitly drop never-dispatched drafts after settle.
- Requirement: flush completed units as durable events and as CONTENT, not as draft-only previews.
- Each draft event repeats the whole payload (`ask_user_drafts.py` 160-171). One event per completed unit is O(n) journal growth; one event per token burst is O(n²). Emit per completed unit only.

**4. Major. The consultation pattern is the wrong store.**
- `GET /api/partners/consultation-session` (`deeptutor/api/routers/partners.py` 647-661) resolves a partner by name. It returns the native session id from `subagent_sessions.json` (`deeptutor/services/subagent/sessions.py` 24-83), keyed `"{chat_session_id}::{connection}"`: one live session per (chat, partner).
- The `ConsultationTabBody.tsx` 38-51 and 145-156 pattern renders a `PartnerChat` for a model-initiated partner consult. It has no per-unit or span key, and a second exploration in the same chat would collide.
- It also uses a non-atomic whole-file JSON write in the settings dir (`sessions.py` 49-52) and has no cascade on session delete or branch.
- Do not reuse it.

**5. Major (positive). A better precedent already exists: the selection tutor.**
- It is a child session with `preferences.parent_session_id`, `session_kind: "selection_tutor"` and `source_message_id` (`deeptutor/services/session/turns/request_preparer.py` 641-692; `_turn_runtime_shared.py` 1165-1336).
- Isolation is real:
  - The child gets its own `session_id`, so the parent's `get_messages_for_context` never reads it.
  - The child skips prior-image reattachment (executor 501).
  - It gets `allowed_builtin_tools=[]` (executor 926).
  - It skips the learning journal (577) and memory unless referenced.
- Lifecycle:
  - The source message is resolved on the correct branch path via `get_messages_for_context(parent, source_message_id)` (1305).
  - Selected text must be a substring of the message `content`, whitespace and LaTeX normalised (1272-1287).
  - Archive, course and workspace changes cascade to children (`sessions.py` 604-614), and delete cascades (627-638).
  - The frontend already has a selection trigger and panel hook (`web/features/chat/components/ChatWorkspace.tsx` 417-424, 1670-1725).
- Constraints:
  - It anchors on a persisted integer message id plus a quoted string, not a unit ID. Units still streaming only have a `turn_id`. Decide whether exploring a unit is allowed only after DONE, or whether anchors are `(turn_id, unit_id)` resolved through `turns.assistant_message_id`.
  - Grounding is checked against `content`, so a unit's text and key terms must appear verbatim in the flattened Markdown (finding 1).
  - `session_kind` is a closed TS union (`web/lib/session-api.ts` 122; generated `web/contracts/generated/api.ts` 15472). Reuse `selection_tutor` and put `unit_id`, `quoted_span` and `exploration_path` in `preferences_json`, so there is no contract change and no migration.

**6. Major. Child threads can leak into session lists and search.**
- `_list_sessions_sync` with `workspace_id=None` (`sqlite_store.py` 3002) and `_search_sessions_sync` (3034-3057) do not filter `parent_session_id`. Only the workspace-scoped list does, at line 3008.
- The frontend `ChatHistorySection.tsx` 170-176 hides tutor sessions only when a "chat" filter is chosen. Whether the default view shows them is UNVERIFIED.
- Exploration text leaks into search results and history references as separate sessions. Each child also gets an LLM-generated title (an extra call per exploration).
- Requirement: add a server-side filter or a distinct kind, and test list, search and `history_references` (`executor.py` 679-761).

**7. Major. The Continue summary must be branch-aware.**
- Explorations anchored on messages in a sibling branch (after edit or regenerate) must not feed the summary. Filter children by `source_message_id` ∈ the leaf's ancestor path (`get_messages_for_context` with `leaf_message_id`).
- Likewise, only show exploration markers for units on the visible branch.
- The summary must go through the prepared user message, as in finding 5 of section A.

**8. Major. History replay can bias non-lesson turns.**
- `model_turn` replays prior tool calls with full arguments ("Do not truncate ... tool arguments during replay", `model_history.py` 42-43). Every earlier `present_lesson_stretch` call and its whole JSON is re-sent to the model.
- Cost: a stretch of several units is ~1.5-3k tokens per stretch, until summarisation folds it (`context_builder.py` 689+).
- Risk: many in-context tool calls on a small model is a few-shot invitation to call the tool on a direct-answer turn. The direct-answer regression set must run against sessions that already contain stretches, not only fresh sessions.
- Mitigation to consider: a compact `model_turn` projection for old stretches. Mastery already has `project_mastery_replay` (`deeptutor/capabilities/mastery/memory.py` 99-101, 188) as a precedent.

**9. Major. Rolling back with lesson history present is UNVERIFIED.**
- With the flag off, the tool is no longer declared, but replayed `model_turn` messages still contain `tool_calls` and tool results for `present_lesson_stretch`. Prior `tools` also drive tool ordering and the summarisation request (`pipeline.py` 419-421, `context_builder.py` 733).
- Whether Azure Responses accepts function-call history for an undeclared function must be tested, not assumed. Also test the converter in `openai_responses/converters.py`.
- Prompt-cache invalidation on tool-list change is a cost issue, not a correctness one.
- Fallback if it fails: collapse old lesson `model_turn` rows to display text on the first non-lesson turn.

**10. Major. Unit IDs must be assigned once, before publish, and be stable.**
- A journal conflict raises `ValueError` (`journal.py` 85-87) if the durable and shared copies differ, so IDs must be assigned exactly once, before `publish_event`.
- Message ids do not exist until turn end. Use `{turn_id}:{ordinal}` (or an opaque uuid chosen in the tool executor), not a message id and not display text.
- Survival:
  - Reconnect and reload: yes, if finding 2 is done. Both the durable and live paths read the same event.
  - Regenerate: a new assistant message gets a new turn and new IDs. Old explorations keep pointing at the old message.
  - Edit-branch: IDs are unaffected because they are message-scoped. Explorations stay in the old branch.
- Test: one stretch, regenerate, switch branch, delete message. `delete_turn_by_message` (`sessions.py` 714+) removes the message while its child threads stay; the next exploration turn then fails with "source message was not found" (`_turn_runtime_shared.py` 1320-1321). The UI must show the old thread as read-only.

**11. Nit. Other readers of message content.**
- Title generation: needs non-empty assistant `content` (finding 1).
- Session search: matches `content` only, so flattened text is searchable and units are not.
- Usage stats (`usage_records`, `sqlite_store.py` 2773-2822): reads events and `message_metadata` and should be fine.
- Export: no session export in `web/` or `routers/sessions.py` (grep found none). UNVERIFIED for CLI/SDK.
- Memory and learning journal: only mastery memory reads messages (`capabilities/mastery/memory.py`). Not checked for lesson units.
- All of these see the flattened Markdown, so they are safe if finding 1 is done.

**12. Nit. Naming collision.** `_lesson_packet` already exists in `model_history.py` line 35 and `deeptutor/capabilities/mastery/pipeline.py` 98-203. Avoid reusing the word "lesson" in metadata keys. Use `lesson_stretch`, namespaced.

**13. Old frontend with new data (UNVERIFIED rendering).**
- Old `extractMessageSegments` has no branch for unknown `tool_metadata` keys. An unknown `tool_call` and `tool_result` would take the generic trace-row path (`appendTraceEvent`, `AskUserOptions.tsx` 379-417). The CONTENT text shows as normal Markdown.
- I did not trace `hasRenderableCallTrace`. Run an old-bundle render test.
- No unknown segment kind can reach the old frontend, because new segment kinds are produced only by the new `extractMessageSegments`.

## C. Rollout and rollback strategy I would require

- **Flag location.** Two layers:
  - Server gate in `_compose_enabled_tools` (`deeptutor/agents/loop/pipeline.py` 753) so the tool is simply not registered when off. Use a runtime settings entry under `data/user/settings` (via `deeptutor/services/config/runtime_settings.py`). I did not find an existing feature-flag mechanism there (grep empty), so this is new. Add a per-session opt-in in `preferences_json` (e.g. `lesson_mode`) so a flag flip never changes existing sessions mid-conversation. Do not make it a client-only flag.
  - A separate frontend render flag defaulting to on, so rendering never depends on the generation flag.
- **Phasing.**
  1. Reader-first: ship the segment renderer, the event allowlists, flatten and dedupe, and the child-thread plumbing with the tool disabled.
  2. Enable the tool for one session type or user.
  3. Enable broadly.
- **Rollback order.** Turn off the generation flag first. New turns return to plain chat; the Continue message is an ordinary user message, so a lesson in progress degrades cleanly. Keep the reader and allowlists live. Revert code last.
- **Data that must stay readable after rollback.**
  - `messages.content` as full flattened Markdown.
  - `turn_events` rows carrying the lesson key.
  - `model_turn` containing `present_lesson_stretch` calls (verify replay with the tool absent, finding 9).
  - Child sessions with `selection_tutor` kind and anchor fields in `preferences_json`.
  - Nothing may require a new column or table in Slice 1. If an index table is ever needed, use `CREATE TABLE IF NOT EXISTS` and never drop it on rollback.
- **Required tests.**
  - Round-trip: stream, settle, reload, compare segments.
  - Cancel mid-stretch, then reload.
  - Reconnect with `after_seq` mid-stretch.
  - Regenerate, edit-branch and delete-message with children present.
  - Old-bundle render of a lesson session.
  - Flag-off turn on a session with lesson history, against Azure `gpt-4.1-mini`.
  - Direct-answer prompts in a session that already holds stretches.

## (a) Concept claims checked

- "LoopOutcome allows a terminator tool's content to be the final answer": correct (`agent_loop.py` 822-829).
- "`AskUserDraftEmitter` previews tool arguments while they stream": correct but ask_user-only (`ask_user_drafts.py` 44, 124); it needs generalising, and drafts are not stored.
- "`ask_user` and `mastery_question` render as typed segments": correct (`AskUserOptions.tsx` 271-301), but each needed server allowlisting (finding 2).
- "Keeps existing generation, cancellation, replay and persistence": partly wrong. Settled reload uses a preview plus the content string, not full replay.
- "Exploration never writes to the main thread's history or context": achievable and shown by the selection tutor (executor 501, 926, 1305), not by the partner pattern.
- "Partner-consultation session pattern is a candidate store": wrong fit (finding 4).
- "Stable server IDs not derived from display text or position": correct as a design target; the ID home is `turn_events.metadata`, subject to findings 2 and 10.
- "Any parse failure falls back to readable Markdown": only true if `content` holds flattened text (finding 1).

## (b) Alternatives

- **Add a `lesson_units` table or `messages` column**: defer. Not needed in Slice 1, and it adds a rollback surface.
- **Store units only in the tool call and leave `content` empty**: reject (finding 1).
- **Inline-markup strategy B**: keep as the fallback. Its data lives in `content`, which is trivially rollback-safe. Its only cost is prompt-only enforcement.
- **Reuse the partner consultation store**: reject.
- **Selection-tutor child sessions for exploration**: preferred.
- **New `session_kind` value**: defer, because it forces a generated-contract change; reuse `selection_tutor`.
- **Compact projection of old stretches in `model_turn`**: defer until the token or bias measurement says it is needed (mastery precedent exists).

## (c) Open questions that block a formal design

1. Can a learner explore a unit while the stretch is still streaming (anchor on `turn_id:unit_id`), or only after DONE (anchor on the persisted message id the selection tutor requires)?
2. How is the flattened Markdown told apart from the segment on settled reload: a length stamp, or a distinct CONTENT `call_kind`? The chosen option must be decided and tested before UI work.
3. Does Azure Responses accept replayed `function_call` history for an undeclared tool? This is the rollback-critical question and needs a probe.
4. What should happen to existing child exploration threads when their source message is deleted, regenerated or abandoned by edit-branching?
5. How are exploration threads kept out of the sidebar list and search: a backend filter, or a new `session_kind` and contract change?
6. PocketBase store parity for the new event key and allowlist: required or out of scope?
7. Where does the Continue summary live: in the prepared user message (so `model_turn` keeps it) or as a per-turn `sidebar_context` (not kept in history)? That decides whether later stretches can see earlier exploration.

Files read: `deeptutor/services/session/sqlite_store.py`, `event_preview.py`, `model_history.py`, `context_builder.py`, `ask_user_trace.py`, `turns/executor.py`, `turns/lifecycle.py`, `turns/title_service.py`, `turns/request_preparer.py` (630-720), `_turn_runtime_shared.py` (selection tutor, offsets), `deeptutor/runtime/coordination/journal.py`, `deeptutor/agents/loop/agent_loop.py` and `pipeline.py` (relevant ranges), `ask_user_drafts.py`, `deeptutor/services/subagent/sessions.py`, `deeptutor/api/routers/partners.py` and `sessions.py`, and the web files `AskUserOptions.tsx`, `ConsultationTabBody.tsx`, `ChatHistorySection.tsx`, `SessionAvatar.tsx`, `partners-api.ts` and `ChatWorkspace.tsx`.
