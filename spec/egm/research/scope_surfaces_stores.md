# Research: surfaces and stores (for design_draft.md Q10, Q11)

* Date: 2026-10-29. Read-only code investigation by a Sonnet subagent; key claims to be spot-checked by the Elephant before the Technical Plan cites them.
* VERIFIED = code read; INFERRED = concluded from code.

## Entry points running `chat`
- Web WS, CLI, SDK, REST all go through `TurnApplicationService` → executor builds `UnifiedContext` at `deeptutor/services/session/turns/executor.py:919`, default capability `chat` (`core/turn_request.py:142`). VERIFIED.
- Partner/IM: `deeptutor/services/partners/runtime.py:541` calls `get_turn_engine().execute`; context `active_capability="chat"`, `metadata["source"]="partner"` (`runtime.py:723, 812-835`); history in Partner JSONL store (`runtime.py:342-375`). VERIFIED.
- Cron: `deeptutor/services/cron/executor.py:123-195`, `metadata.source="cron"` (151-166), writes via hard-coded `get_sqlite_session_store()` (145). VERIFIED.
- All reach `LoopPromptAssembler.blocks` (`deeptutor/agents/loop/pipeline.py:446`, `prompt_blocks.py:119-143`): a block added to the shared chat YAML reaches every surface. VERIFIED.

## Surface discrimination
- No surface field on `UnifiedContext` (`core/context.py:87-151`); `TurnRequest` is `extra="forbid"` (`core/turn_request.py:135`). VERIFIED.
- `context.metadata["source"]` is set only for partner and cron; absent for web/CLI/SDK. Readers: `loop/pipeline.py:615` (`_is_partner_turn`), `pipeline.py:1431`. VERIFIED.
- `context.runtime.wait_for_user_reply` is set on the web path (`executor.py:942`), not for Partner (`runtime.py:735`). VERIFIED.
- Gated prompt-block precedent: `LoopExtension.is_active` + `system_block` — mastery (`capabilities/mastery/loop.py:243-244`), reading (`capabilities/reading/capability.py:118-131`), protocol `capabilities/protocol.py:117`; flags set in `executor.py:973, 999`. VERIFIED.

## IM / cron fit
- `OutboundMessage` has no button/action field (`deeptutor/partners/bus/events.py:33-41`). VERIFIED.
- `partner_turn_policy` makes the Soul override chat defaults (`agents/chat/prompts/en/agentic_chat.yaml:45`). VERIFIED.
- Cron stores final text only (`cron/executor.py:180-193`). VERIFIED.
- A "press Continue" stretch would read as an incomplete answer in IM and cron. INFERRED.

## PocketBase
- Selected iff `integrations.pocketbase_url` is set (`deeptutor/services/session/__init__.py:15-38`, `services/pocketbase_client.py:42-44`). Documented as optional, single-user integration (`compose.yaml:86-90`, `docs-for-user/CONTAINERIZATION.md:445-464`, `README.md:953`); SQLite is the supported multi-user path (`multi_user/__init__.py:9-18`). VERIFIED.
- Shared with SQLite: `parent_session_id` inside `preferences_json` (`sqlite_store.py:3008`, `pocketbase_store.py:598`); child-session logic in `session/organization.py`, `routers/sessions.py:540-630`; `metadata_json` on messages (`pocketbase_store.py:904, 982, 1220`); event preview `session/event_preview.py` (allowlist `{done, error, cancelled, result, tool_call, tool_result}` + ask_user/mastery_question cards, lines 19-48). VERIFIED.
- Gaps: `get_messages_for_context` ignores `leaf_message_id` (`pocketbase_store.py:1210-1212`); no `get_message_path`, `delete_turn_by_message`, `reserve_submission`/`replace_submission`; `add_message` swallows errors returning 0 (`pocketbase_store.py:924-926`); branch-selection route is SQLite-only (`routers/sessions.py:700-702`). No PocketBase test touches `parent_session_id` or branching. VERIFIED.
- Frontend does not know the store; only `GET /api/sessions/capabilities` (`routers/sessions.py:42-51`, `web/lib/session-api.ts:17`). VERIFIED.

## Recommended scope (subagent)
- Web home chat only, gated by a `LoopExtension` whose `is_active` excludes `source in {partner, cron}` (and mastery/reading modes), or by a web-only `TurnRequest` field. CLI/SDK are indistinguishable from web at the backend.
- Build and test on SQLite. Keep PocketBase working by using only shared features (message metadata, `result` event, `preferences_json`); do not depend on branching or submission replay; no PocketBase-specific UI.
