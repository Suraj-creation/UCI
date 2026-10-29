# Observability & Debuggability brainstorm: explorable lessons (Slice 1)

Paths are under `C:/Users/Govin/Desktop/deeptutor/DeepTutor/`. I read the code unless a line says UNVERIFIED.

## 0. Headline findings (read these first)

1. **Blocker: a truncated or LaTeX-damaged tool call can be silently "fixed" into a wrong stretch.**
   - `deeptutor/runtime/agentic/tool_dispatch.py:536-540` parses arguments with `parse_json_response(..., fallback={})`.
   - `deeptutor/utils/json_parser.py:105-181` tries `json.loads`, then fence extraction, then `raw_decode`, then `json_repair`. A repaired result is logged only at `log.info("Successfully repaired malformed JSON")` (line 173). That line has no turn id, no tool name, and is not in the journal.
   - Only top-level required names are checked (`tool_arg_guard.py:95-180`). Nothing validates nested fields, so "which unit, which field" has no source today.
   - Valid-JSON LaTeX damage: in JSON, `\f`, `\b`, `\t`, `\n`, `\r` are legal escapes. `\frac`, `\beta`, `\times` and `\nabla` parse without error into form-feed, backspace, tab and newline plus the rest of the word. This is JSON-spec reasoning, not probed against this model. `json.loads` then succeeds with corrupted text and nothing flags it.
   - Invalid escapes such as `\(`, `\sum`, `\alpha`, `\ ` fail strict parsing and fall into the repair path. What `json_repair` returns for them is UNVERIFIED.
2. **Blocker: a new segment kind will vanish on reload unless it is registered in two persistence places.**
   - `deeptutor/services/session/event_preview.py:36` lists `_CARD_METADATA_KEYS = ("ask_user", "mastery_question")`. The settled-message preview keeps only `done/error/cancelled/result/tool_call/tool_result` events plus events carrying those keys (lines 19-23, 39-55).
   - `deeptutor/services/session/sqlite_store.py:2623-2624` has the same keys as SQL `json_extract` filters in the canonical trace preview.
   - A lesson payload not listed in both places is dropped from the session-detail preview. The learner would see a degraded message after reload, with no error anywhere.
   - `warning` progress events (truncation notices and similar) are also dropped from the preview. They survive only in the full `turn_events` fetch.
3. **Major: no log line on the turn path carries `turn_id` or `session_id`.**
   - `deeptutor/logging/context.py:30` offers `bind_log_context`, but its only callers are `api/utils/task_log_stream.py:355` and `api/routers/question.py:276,459`. The chat turn path never binds it.
   - `agent_loop_round_complete` (`deeptutor/agents/loop/agent_loop.py:1736-1764`) has only `model` and `call_id`, which is `prefix-<uuid10>` (`deeptutor/core/trace.py:20-22`).
   - To go from a log line to a turn you must find the same `call_id` in a journal `call_status` event.
4. **Major: there is no client-side error sink at all.**
   - No React error boundary under `web/components/chat` or `web/features/chat`.
   - No telemetry or client-error endpoint under `deeptutor/api`.
   - `console.*` appears in only 4 files under `web/lib` and in `ChatComposer.tsx` once.
   - Any fallback decided in the browser is invisible to the developer unless the server also recorded the reason.
5. **Major: the Azure path the loop uses is probably not the file named in the brief. This is an inference.**
   - `deeptutor/runtime/agentic/client.py:147-182`: `azure_openai` has `supports_wire_api_selection` false (`provider_registry.py:90,106`), so `wire_api` is `auto`.
   - `_NATIVE_ADAPTER_BUILDERS` (`client.py:361-366`) has no `azure_openai` entry. The client falls through to `AsyncAzureOpenAI(...).chat.completions` (`client.py:175-181`), which is Chat Completions, not `azure_openai_provider.py`.
   - `AzureOpenAIProvider` (Responses API, `provider_core/azure_openai_provider.py`) serves the services-layer `complete()` callers such as `reading/*`. I did not read `provider_factory.py` end to end, so this split is UNVERIFIED in detail.
   - Why it matters: Chat Completions streams `delta.tool_calls` natively, so live argument preview works on the loop path. `AzureOpenAIProvider.chat_stream` (lines 189-246) has no `on_tool_args_delta` parameter. If a deployment ever routed the loop through it, previews would silently disappear. See `client.py:467-483` (`_provider_streams_tool_args`).
   - The design must say which wire the loop uses for `gpt-4.1-mini` on Azure, and probe it once.

## 1. What is recorded today on the turn path

| Layer | What is recorded | Where | File and lines |
|---|---|---|---|
| Journal | Every stream event, `type/source/stage/content/metadata/turn_id/seq`. Published to the shared coordinator, batched (25 events or 0.25 s), then persisted; replayable. Full content is stored, including `CONTENT` deltas and tool args. | `turn_events` table | `deeptutor/runtime/coordination/journal.py:15-95` |
| Per model round | A `call_status` progress event: `finish_reason`, `requested_max_tokens`, prompt/completion/reasoning tokens, `output_chars`, `reasoning_chars`, `content_chars`, `tool_call_chars`, `tool_call_count`, `call_role`, `answer_visible`, `request_cache`. Also a log line `agent_loop_round_complete`, at WARNING when truncated or empty, else INFO. | Journal, plus log | `agent_loop.py:1709-1766` |
| Truncated text | `notices.output_truncated` warning, then a continue-instruction round. | Journal (progress, `trace_kind: warning`) | `agent_loop.py:538-625` |
| Truncated tool call | `notices.tool_call_truncated` warning, with no structured fields (no tool name, no unit). The call is still dispatched with its partial arguments. | Journal | `agent_loop.py:728-749` |
| Tool dispatch | `tool_call` (args minus `_`-prefixed and `sensitive` params), `call_status` running/complete/error, `tool_result` with `tool_metadata`. Per-tool trace meta carries `session_id`, `turn_id`, `tool_call_id`, `tool_name`, `iteration_index`. | Journal | `tool_dispatch.py:192-222, 580-627, 854-905` |
| Arg guard | WARNING log "Rejected X before dispatch: missing required args [...]" (names only, no turn id). A `call_status` error event. Corrective `role=tool` text to the model. | Log, journal | `tool_dispatch.py:436-516` |
| Failed tool | `logger.error("Tool %s failed", exc_info=True)` plus `call_status` error. | Log, journal | `tool_dispatch.py:808-851` |
| ask_user drafts | `ask_user_draft` progress events, throttled to at least 24 new chars and 0.18 s apart. Each one is a journal row. | Journal | `ask_user_drafts.py:58-63, 160-173` |
| Retries and fallbacks | Provider retry, tool-schema fallback (logs the raw provider error body), forced finish, budget exhaustion. | Log, journal | `agent_loop.py:513-523, 1528-1604, 1849-1865` |
| Turn terminal | `ERROR` and `DONE` events with `status`, `error_code`, `retryable`, `usage_summary`. The capability failure is logged with traceback. | Journal, log | `runtime/orchestrator.py:150-209`; `services/session/turns/executor.py:1351-1409` |
| Message row | `metadata_json` holds `model_turn` (the full system prompt, messages and `tools` list) and `provider_response_state`. Both are stripped at public boundaries. | `messages` table | `agent_loop.py:381-392`; `executor.py:1296-1320`; `provider_response_state.py:21,111-118` |
| Usage | `TurnUsage` summary on `DONE`. | Journal | `orchestrator.py:136-149, 206` |

There are no log calls in `deeptutor/runtime/turn_engine.py`, `deeptutor/runtime/coordination/journal.py` or `deeptutor/services/session/turn_runtime.py`. `turn_runtime.py` is a facade over `services/session/turns/*`.

Two Azure-side hazards in `provider_core/azure_openai_provider.py`:
- `_handle_error` (lines 155-161) returns the provider error text as `LLMResponse.content` with `finish_reason="error"`. It does not raise.
- `deeptutor/runtime/agentic/client.py:536-567` converts it back into an exception only on the adapter path. The services-layer `complete()` path gets "Error calling Azure OpenAI: ..." as content, unless `deeptutor/services/llm/factory.py` re-checks. I did not verify that.

## 2. Per-failure diagnosis table

For each failure, "have today" means what is already recorded.

### F1. The model did not call the lesson tool when it should have, or called it for a direct-answer request
- **Have today:** `call_status` per round has `tool_call_count` and `finish_reason`, so a no-call round is visible. Nothing records which tools were offered or whether `tool_choice` was `auto`. The tool list sits only inside private `model_turn`.
- **Must record (journal, on the first round's `call_status`, or one `lesson_decision` progress event):**
  - `lesson_tool_offered` (bool);
  - `lesson_tool_called` (bool);
  - `tool_choice` mode;
  - the prompt/schema version id;
  - `request_cache` (already present);
  - a stable hash plus length of the user message.
- **Log line:** one INFO line per turn, `lesson_route turn_id session_id offered called ...`, with the ids bound.
- **No ground truth is available in production.** "Should have" can only come from an offline regression set (already in the concept) plus aggregate rates: called/not-called by prompt class over time. A drift in rate after a prompt edit is the production alarm.
- **Optional:** a learner "this should not be a lesson" or "make this a lesson" action that writes a feedback event. This is the only live signal. DEFER it to after Slice 1.
- **Do not log:** the user message text. Use the hash and length. Message text is already in `messages` and the journal, so adding it to logs adds exposure and no information.

### F2. Tool arguments failed validation (which unit, which field)
- **Have today:** nothing nested. Only top-level required names are checked, and the repaired-JSON path is silent (see 0.1).
- **Must record, at the single parse/validate boundary (new server-side lesson validator):**
  - a structured result `{ok, repaired: bool, units_total, units_accepted, units_dropped, errors: [{unit_index, field, code}]}`;
  - `code` is a closed enum, for example `missing`, `wrong_type`, `empty_text`, `unknown_kind`, `too_long`, `control_char`, `duplicate_term`;
  - the unit index and field path, never the value.
- **Where:**
  - journal: put it in `tool_result.metadata.tool_metadata.lesson_validation` (the same channel `ask_user` and `mastery_question` use);
  - log: one WARNING, `lesson_validation_failed turn_id tool_call_id unit_index field code`.
- **Model feedback:** keep the corrective `role=tool` text, but add the unit and field. The existing guard message names only top-level args.
- **Provenance flag:** set `repaired=true` whenever `json_repair` ran (it is `INFO`-only today). Do not treat a repaired stretch as clean without a flag that reaches the journal.

### F3. Output truncated at the token limit mid tool call
- **Have today:** `finish_reason` is `length` and `tool_call_chars` is present in `call_status`. A generic warning is emitted. The call is dispatched anyway with partial JSON (`agent_loop.py:728-749` does not stop dispatch).
- **Failure shape:** a truncated stretch with `json_repair` can become a plausible shorter lesson (see 0.1).
- **Must record:**
  - on the validation record, `truncated_upstream: bool`, set when the round's `finish_reason` is `length` and a lesson call was in it;
  - the lesson tool must **refuse to dispatch** a truncated call, not repair it. Return a structured "truncated, re-emit a shorter stretch" result and record `error_code=lesson_truncated`;
  - `requested_max_tokens`, `completion_tokens` and `units_complete_before_cut` on the same record.
- **Metric:** truncation rate of lesson calls. If it is above a small percentage, stretch size is wrong.
- **Per-unit streaming caveat:** "unit shown only after its object is complete and validates" is consistent with the draft emitter's behaviour, but see precedent claim P1 below. The draft emitter publishes partial state; a unit-complete gate is new logic, not reuse.

### F4. LaTeX backslashes broke JSON parsing
- **Have today:** nothing specific. DEBUG logs on the parse path only; the repair success is INFO.
- **Must record:**
  - after parsing, scan every unit text for control chars `\x08 \x09 \x0c` and for lone `\x0a` inside math delimiters, and set `latex_escape_suspect_count`;
  - `parse_path` enum: `strict | fence | raw_decode | repaired | failed`. `parse_json_response` does not currently return which path won, so the lesson path needs its own thin wrapper or a flag;
  - raw argument length and the first parse error offset (from `JSONDecodeError.pos`) but not the text.
- **Where:** the same `lesson_validation` record, plus a counter in the usage summary.
- **Design implication:** mitigation (prompt instruction to double-escape, or accept `$...$` math as a separate field, or Markdown-in-Markdown fallback) cannot be judged without these counters. Add them first.

### F5. Key-term matching found nothing
- **Have today:** not applicable, new logic.
- **Must record, per unit:** `terms_declared`, `terms_matched`, `terms_unmatched` (counts), plus `match_strategy`. A turn-level rollup is `term_match_rate`.
- **Where:** journal, on the same validation record. No log line per unit (volume). One WARNING only if a stretch has declared terms and zero matches.
- **Privacy:** counts only. Terms are learner-adjacent content (they are derived from the subject the learner asked about), so keep them out of logs. Terms are already inside the message body.
- **Expected normal:** unmatched is not an error, so no ERROR level. It is a quality signal.

### F6. The frontend fell back to plain Markdown, and why
- **Have today:** nothing. No boundary, no sink (0.4).
- **Two classes of reason:**
  - server-decided (validation failed, repaired, truncated, unknown schema version, lesson tool not called): the server already knows. It must write `render_mode: "lesson" | "markdown_fallback"` and `fallback_reason` (enum) into the tool/result metadata, so the client just obeys.
  - client-decided (render exception, unsupported segment version, segment pipeline error): the client must catch it.
- **Must add:**
  - a React error boundary around the lesson segment only, falling back to the plain Markdown of the same text, with `console.warn` carrying a reason code;
  - an optional, rate-limited POST of `{message_id, turn_id, reason_code, schema_version}` to a small endpoint. **Do not build the beacon in Slice 1 unless on-call needs it.** I would DEFER the beacon but build the boundary and the server-side reason now.
- **Visibility:** see section 4.

### F7. An exploration anchored to a unit or message that no longer exists (edited, branched, deleted)
- **Have today:**
  - message ids are integer autoincrement (`sqlite_store.py:2114-2155`);
  - edit-branching creates new rows linked by `parent_message_id`;
  - a regenerated answer shares its user row with the old turn (`sqlite_store.py:2398-2401` comment);
  - `delete_message` and the by-message turn deletion exist (`sqlite_store.py:2350+`);
  - session delete cascades (`ON DELETE CASCADE`, line 302);
  - an exploration thread stored elsewhere has no FK to messages unless one is added.
- **Must record:**
  - the anchor as `{session_id, message_id, turn_id, unit_id, unit_content_hash, quoted_span, branch_tip_at_creation}`;
  - on open, resolve the anchor and record `anchor_state: ok | message_missing | unit_missing | hash_changed | off_active_branch`;
  - open an orphan in a visible **read-only "source no longer available" state** with the quoted span, rather than failing or re-anchoring silently.
- **Where:** stored anchor on the exploration record; `anchor_state` in a log line `exploration_anchor_unresolved session_id message_id unit_id state` (WARNING) and in the thread's metadata.
- **Hash:** hash of unit text, not text itself, to avoid copying content into logs. A unit ID that is "assigned by the server" must persist inside the stored message payload, otherwise a regenerated message gets new unit IDs and every old anchor silently dangles. Persisting units in the message metadata is a prerequisite.

### F8. A Continue arrived with a wrong or missing exploration summary
- **Have today:** a normal chat turn carries no such field.
- **Must record:**
  - on the Continue turn request: `continue_of_turn_id`, `lesson_id`, `stretch_index`, `summary_source: server_built | client_supplied | absent`, `summary_chars`, `explorations_included` (count), `explorations_open` (count) and the summary's schema version;
  - the summary itself stored in the **user message metadata** (private-style), so a later reviewer sees exactly what the model saw;
  - a server-side check that the summary's exploration ids belong to this session and lesson. A mismatch is rejected and logged as `continue_summary_invalid` (WARNING) with the reason code.
- **Where:** user-message metadata (stored), journal `session`/`progress` event at turn start, and a log line.
- **Design implication:** the server should build the summary from stored exploration records, not accept a client-built string. A client-built one is a prompt-injection and desync path. That is a design question, listed under open questions.

## 3. What must be recorded, where, and the log-safety rule

**Three channels, each with a rule:**

| Channel | Use for | Never put in it |
|---|---|---|
| **Journal event** (`turn_events`, also streamed to the browser) | The structured `lesson_validation` record, `lesson_decision`, render mode, anchor state. Closed enums, counts, indices, ids, hashes. | Raw tool arguments beyond what already ships in `tool_call`; exploration transcripts. |
| **Log line** (server log, 3 AM grep) | One line per decision with `turn_id session_id tool_call_id` bound, plus a reason code. WARNING for degraded, INFO for normal. | Message text, unit text, quoted spans, term strings, the Continue summary, the first N chars of a bad payload. |
| **Stored message metadata** (`messages.metadata_json`) | `lesson_id`, `stretch_index`, unit ids and hashes, validation summary, Continue summary, `schema_version`. Used for reconstruction. | Anything the learner could not already see on their own screen. |

**Specific rules for learner content:**
- The learner's text and the lesson text are already in `messages` and `turn_events`. Logs must not become a second copy.
- Log lengths, counts, hashes and enum codes. Use a short truncated SHA-256 of the payload for correlation.
- **Existing hazard to avoid copying:** `agent_loop.py:1849-1853` logs the raw provider rejection body, and `executor.py:1359,1378` log `str(exc)`. A validation error message that embeds the offending value would flow into those paths. Keep validation errors value-free.
- Use the existing `sensitive` tool-parameter flag (`tool_dispatch.py:195-211, 652-663`) if any lesson argument must stay out of the trace. Today `tool_call` events publish all non-sensitive args, so the full stretch JSON is also in the journal; that is acceptable as it is the lesson itself, but note it duplicates the content.
- A **debug-only** path to see a failing payload: store the raw arguments of a failed stretch on the failed `tool_result` metadata, capped (the `event_preview.py` caps are 16 KB per field, 128 KB total), and only when validation failed. Healthy stretches store no raw copy. This gives the on-call engineer the artifact without logging it.
- **Volume:** `ask_user_draft` already produces one journal row per ~24 characters. A lesson stretch is thousands of characters, so a draft emitter for lessons could write hundreds of rows per turn. Emit drafts per completed unit, not per character.

## 4. Should the fallback to Markdown be visible to the learner, the developer, or both?

**Both, with different content.**
- **Learner:** do not show an error. Show the answer as readable Markdown and, if lesson features are absent, one quiet line such as "Interactive lesson tools are unavailable for this answer." with no codes. Without any hint, a learner who expects selectable terms will believe the product is broken or that the selection UI is flaky. With a loud error, they will believe their answer is wrong. A short, calm one-liner is right. Add a "Try again as a lesson" action only if the retry path is cheap; otherwise defer.
- **Developer:** `fallback_reason` (enum) and the `lesson_validation` record in the journal, the trace panel, and one WARNING log line. A developer-visible reason must never depend on the learner reporting it.
- **Rule:** fallback must be a deliberate recorded state (`render_mode`), never an implicit absence of a segment. If the lesson tool was simply not called (a direct answer), there is no fallback and no notice.

## 5. Precedent claims, verified against code

| # | Claim | Verdict | Evidence |
|---|---|---|---|
| P1 | `AskUserDraftEmitter` previews tool arguments while they stream | **Correct, but narrower than implied.** It previews only `ask_user` (`ask_user_drafts.py:44,124-125`: `if tool_name != _TOOL_NAME: return`), via `build_ask_user_preview` from `deeptutor/tools/ask_user`. It is throttled and never publishes a shrinking shape (lines 58-63, 84-98). It is disabled when `defer_visible_output` is true (`agent_loop.py:1242-1251`). It needs live argument deltas: native on Chat Completions (`agent_loop.py:1486-1500`), via `on_tool_args_delta` on provider adapters (`client.py:582-601`), absent on `AzureOpenAIProvider.chat_stream`. It publishes partial, repaired cards, not "complete and validated" units. A lesson preview would be a second emitter or a generalisation of this one, plus a unit-complete gate. Not free reuse. Severity: Major. |
| P2 | `LoopOutcome` allows a terminator tool's content to be the turn's final answer | **Correct, with caveats.** Two different `LoopOutcome` classes exist. `deeptutor/agents/loop/agent_loop.py:195-207` (docstring: "or a terminator tool's content") and lines 822-829 set `final_text` from `terminate_payload["content"]`. The other is `deeptutor/runtime/agentic/loop.py:73-81` and 335-339, which belongs to the label-driven loop. Content is emitted as a `CONTENT` event by `pipeline._emit_terminator_final_response` (`pipeline.py:1643-1672`), with `tool_metadata` in the event metadata. Caveats: `DispatchOutcome` documents that no built-in chat tool uses `terminate` (`tool_dispatch.py:107-110`), so this path is unexercised in chat. `dispatch.pause` takes precedence, and the capability final-text override runs first (`agent_loop.py:809-829`). The terminating turn gets no closing round, and the model never sees the tool result. Severity: Nit for the claim, Major for "unexercised". |
| P3 | `ask_user` and `mastery_question` render as typed segments through `extractMessageSegments` / `MessageSegment` | **Correct.** `web/components/chat/home/AskUserOptions.tsx:271-301` (union with `kind: "ask_user"`, `"mastery_question"`, `"text"`, `"trace"`), `:313-` (`extractMessageSegments`), mastery at `:449-472`, ask_user from `tool_metadata.ask_user` at `:473-478`. Both are built from `tool_result` events, so a lesson segment must also ride a `tool_result`/`tool_metadata` and be registered in the two persistence lists (finding 0.2). |
| P4 | `converters.py` forwards a tool's `strict` flag | **Correct, but nothing upstream can set it.** `provider_core/openai_responses/converters.py:132-136` forwards `strict` when it is a bool. `ToolDefinition.to_openai_schema` (`deeptutor/core/tool_protocol.py:93-124`) never emits `strict`, and there is no `"strict"` string in `deeptutor/core` or `deeptutor/tools`. Test: `tests/services/llm/test_responses_tool_strict.py`. Also, the loop's Azure path is Chat Completions (finding 0.5), which does not go through `converters.py` at all. Strict-schema use would need a change to `ToolDefinition` or a `raw_parameters`-style bypass. `strict: true` also forces `additionalProperties:false` and all-fields-required, which constrains the unit schema. Severity: Major. |
| P5 | `response_format` pass-through in `adapt_chat_kwargs_to_responses` | **Correct as a code reading; runtime failure UNVERIFIED.** `converters.py:177-204` keeps every non-`None` key except token aliases, so `response_format` passes through. `azure_openai_provider.py:183,211` do `body.update(adapt_chat_kwargs_to_responses(extra_kwargs))` then `responses.create(**body)`. `capabilities.py:52-60` marks `azure_openai` `supports_response_format: True`, so `factory.py:342-343` does not strip it. Callers: `reading/vocabulary.py:114`, `quiz.py:109`, `study_guidance.py:88`, `translation.py:117`. I did not read the SDK signature or probe, so whether `responses.create` raises `TypeError` for `response_format` is UNVERIFIED. If it does, `_handle_error` (lines 155-161, 186-187) would hide it as an error-text `LLMResponse`. No lesson dependency unless the design picks `json_object` on the Responses path. Severity: Nit for this feature, Major for the product. |

## 6. Telemetry gaps (BRAINSTORM format)

1. **Severity: Blocker. Silent repair of truncated or LaTeX-damaged tool JSON.**
   - Dimension: Observability & Operational SRE Debuggability.
   - Operational risk: wrong lesson text reaches the learner, and logs show a normal turn (repair is INFO, no turn id).
   - Mitigation requirement: the lesson tool must record `parse_path`, `repaired`, `truncated_upstream`, `latex_escape_suspect_count`. It must refuse to dispatch calls with `finish_reason=length`. Define a pass/fail threshold for repaired and suspect counts before Slice 1 ships.
2. **Severity: Blocker. New segment kind not registered in `event_preview._CARD_METADATA_KEYS` and `sqlite_store.py:2623-2624`.**
   - Risk: lessons render live and degrade on reload, with no error.
   - Mitigation: add to the design's file list and add a reload test.
3. **Severity: Major. No `turn_id` or `session_id` on turn-path log lines.**
   - Risk: 3 AM log grep cannot find a turn; only the journal can.
   - Mitigation: bind `bind_log_context(turn_id, session_id, capability)` once at turn start, or put ids in every new lesson log line. The first is cheaper.
4. **Severity: Major. No structured lesson-decision record.**
   - Risk: "the model did not call the lesson tool" cannot be told apart from "the tool was not offered" or "the prompt version changed".
   - Mitigation: `lesson_decision` event with `offered`, `called`, `tool_choice`, `prompt_version`, message hash and length.
5. **Severity: Major. No client error sink or boundary.**
   - Risk: browser-side fallbacks are invisible.
   - Mitigation: error boundary around the lesson segment with plain-Markdown fallback and a reason code; server writes `render_mode` and `fallback_reason`. Defer the beacon.
6. **Severity: Major. Anchor integrity.**
   - Risk: explorations dangle after edit, regenerate or delete.
   - Mitigation: persist unit ids and hashes inside the stored message; store anchor with `unit_content_hash`; record `anchor_state` on open; show a read-only orphan state.
7. **Severity: Major. Continue summary provenance.**
   - Risk: a wrong summary silently steers the next stretch.
   - Mitigation: build the summary server-side from stored exploration records; store it in the user-message metadata; record `summary_source`, counts and schema version; reject mismatched ids.
8. **Severity: Major. Draft event volume if a lesson preview copies the `ask_user_draft` pattern.**
   - Risk: hundreds of journal rows per stretch and write amplification (batch size 25 in `journal.py:22`).
   - Mitigation: emit per completed unit; cap draft events per turn.
9. **Severity: Nit. Azure error text surfaces as content on the services-layer path.**
   - `azure_openai_provider.py:155-161`. Not a lesson dependency; relevant only if lesson generation ever uses `complete()`.

## 7. Aggregate signals to define now (so Slice 1 can be judged)

Counters or rates per stretch, readable from the journal with no new infrastructure:
- lesson-tool called rate by prompt class (lesson prompts vs the direct-answer regression set);
- `validation_ok` rate, `repaired` rate, `truncated` rate, `latex_escape_suspect` rate;
- units accepted vs dropped; `term_match_rate`;
- `render_mode` split (lesson vs fallback) and the `fallback_reason` histogram;
- anchor `unresolved` rate; Continue `summary_source` split;
- p50/p95 stretch completion tokens against `requested_max_tokens`.

## 8. (a) Alternatives to weigh

- **Server-side validate-and-normalise step before any UI sees units.** Do it. It is where all of the above is recorded. Not an alternative to anything; it is the required seam.
- **Strategy B (inline markup) as the live fallback inside the same stretch.** DEFER. Two formats double the failure matrix and the telemetry. Fall back to plain Markdown only in Slice 1.
- **`strict: true` JSON schema on the lesson tool.** DEFER. Needs a `ToolDefinition` change (P4), forces `additionalProperties:false` and all-required, and I have not probed Azure support for `gpt-4.1-mini` here. It would reduce validation failures but not truncation or LaTeX escaping.
- **Structured output via `response_format` json_schema instead of a tool call.** REJECT for Slice 1. It loses the tool-vs-direct switch (the concept's key advantage) and the Responses `text.format` wiring is unverified (P5).
- **Terminator tool (P2) versus ordinary tool plus a finish round.** Use the terminator for Slice 1. With an ordinary tool the model's finish round would restate the lesson. The terminator path is unexercised in chat, so it needs its own test.
- **Client-built Continue summary.** REJECT. Server-built from stored records is auditable and avoids injection.
- **A client beacon for fallback telemetry.** DEFER. Server-decided reasons cover most cases; add the beacon only if client-decided fallbacks show up in support.

## 9. (b) Open questions that block a formal design

1. Which Azure wire does the agent loop use for `gpt-4.1-mini` in the shipped config: `AsyncAzureOpenAI` Chat Completions (my reading of `client.py:175-181`) or the Responses provider? It decides whether live argument deltas exist. Needs one probe.
2. Where are validated units persisted? Inside the assistant message's metadata, or only inside `tool_result` events? Anchor stability, reload and regeneration all depend on this.
3. Is the terminator-tool path acceptable given that the model never sees the tool result and no built-in chat tool uses it? What does the next turn's model-visible history contain for a lesson stretch?
4. Who builds the Continue summary, and from what store? The partner-consultation session lifecycle (the candidate store) has not been read by me.
5. What is the acceptable `repaired`, `truncated` and `latex_escape_suspect` rate for Slice 1, and what is the action when it is exceeded (feature flag off, prompt change)?
6. What does the learner see on fallback: nothing, a one-line note, or a retry action?
7. Does the lesson tool refuse repaired JSON outright, or accept repaired JSON when every unit validates? This is a correctness-versus-availability decision, and the counters above exist to inform it.
8. Where do exploration records live and what are their retention and delete rules when the parent message or session is deleted (cascade vs orphan state)?

## Relevant files
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/agents/loop/agent_loop.py`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/agents/loop/ask_user_drafts.py`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/agents/loop/pipeline.py`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/runtime/agentic/tool_dispatch.py`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/runtime/agentic/tool_arg_guard.py`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/runtime/agentic/client.py`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/utils/json_parser.py`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/runtime/coordination/journal.py`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/event_preview.py`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/sqlite_store.py`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/llm/provider_core/azure_openai_provider.py`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/llm/provider_core/openai_responses/converters.py`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/core/tool_protocol.py`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/logging/context.py`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/AskUserOptions.tsx`
