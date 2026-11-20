# Explorable, paced lessons in DeepTutor's home chat (Slice 1)

* **Author:** shuva.b@dsetconsulting.com
* **Date:** 2026-10-29

## Overview

The concept turns a deep-explanation request in home chat (`/chat`) into a series of bounded chat turns ("stretches"). Each stretch is made of identifiable units, and the learner can open any unit, term or selected text in a linked exploration thread in the side panel without disturbing the main lesson. The proposed method (Strategy A) has the model call a `present_lesson_stretch` tool with a strict JSON schema. Inline markup (Strategy B) is the fallback.

Six Goldfish lenses reviewed the concept: design, codebase-details, zoom-out, comprehension, implementation-readiness and structural. All six completed. Their raw reports are in `spec/egm/goldfish_raw/`.

Verdict: the problem is real, but the concept does not hold as written.

1. **It misses an existing feature.** DeepTutor already ships a selection-anchored, isolated side-panel tutor ("Ask Little Tutor", the Selection Tutor). It covers most of the exploration half of the journey, and the concept never mentions it. Four lenses raised this.
2. **Strategy A has the most failure modes:**
   - truncated tool calls are silently "repaired" and dispatched;
   - LaTeX in JSON strings is silently corrupted;
   - strict schemas are not plumbed;
   - a stretch does not stream;
   - the lesson-versus-direct switch is unmeasured.

   Three lenses (zoom-out, structural, design) say a Markdown-based unit strategy (B, or a block or sentence splitter "C") should be weighed first or spiked against A.
3. **A new message card kind fails silently in at least six hard-coded places.** If any one is missed, the lesson vanishes on reload. A trailing tool card is also folded into "Working notes" after the turn settles.

The lenses agree on several decisions:
- No SQL schema change is needed.
- Persisted message `content` must stay readable Markdown.
- Exploration should extend the Selection Tutor child session, not partner consultation.
- The Continue summary should be built server-side and deterministically, with no extra model call.
- Auto-continue, in-stretch checkpoints and the eight-action menu should be cut from Slice 1.

## Analysis

### Answers to the six framing questions

**1. Why must this exist, and can an existing mechanism cover most of it (YAGNI)?** (zoom-out, with structural and implementation-readiness)

What already exists:
- **Exploration half: about 60-70% exists today.** This is the Selection Tutor. Selecting text in an assistant message shows "Ask Little Tutor". That opens a `selection-tutor` side-panel tab, which runs a child chat session.
  - Frontend: `web/features/chat/components/ChatWorkspace.tsx:1664-1747`, `web/components/chat/home/SessionViewerPanel.tsx:478-535, 758-762`.
  - The child session is linked by `preferences.parent_session_id` and `session_kind: "selection_tutor"` (`deeptutor/services/session/turns/request_preparer.py:641-692`).
  - It is grounded against the stored source message (`deeptutor/services/session/_turn_runtime_shared.py:1272-1336`).
  - It is isolated: no memory, no learning journal, and `allowed_builtin_tools=[]` (`deeptutor/services/session/turns/executor.py:501, 577, 926`).
  - The backend already allows nesting. `validate_parent_assignment` rejects only cycles (`deeptutor/services/session/organization.py:29-56`).
- **Main-answer half: no unit identity and no pacing exist.** A grep found no `present_lesson`, `lesson_stretch` or similar in `deeptutor/`. That half is new work.
- **Guided Learning (`mastery_path`) is not a fit.** It needs an agreed outline and owns learner-state authority (`deeptutor/capabilities/mastery/mode.py:122-139`). Extending it would be larger, not smaller.
- **Partner consultation is the wrong precedent.** See M8.

Speculative parts that zoom-out would cut from Slice 1:
- auto-continue;
- model-marked checkpoints inside a stretch;
- the eight-action menu (cut to 2-3 actions);
- LLM-written adaptation summaries;
- learner-model inferences;
- nesting beyond one level.

The smallest Slice 1 that still shows the journey, per zoom-out:
1. A prompt-only change so the model answers in stretches.
2. Units taken from the Markdown blocks of an ordinary answer.
3. The Selection Tutor extended with a unit anchor, plus keyboard and touch triggers and one nested level.
4. A Continue button that sends a normal turn.
5. A list of explored terms appended to the Continue turn.

**2. What does it cost in model calls and tokens?** (design; estimates with stated assumptions, unverified against the real tool list, pricing and latency)

| Item | Model calls | Input tokens | Output tokens |
|---|---|---|---|
| Stretch 1 (Strategy A, terminator tool) | 1 | about 5.5k (4.5-6.5k) | about 2.0k (1.6-3.5k) |
| Stretch N | 1 | grows about 1.8-2.5k per prior stretch (stretch 5 about 13.5k, stretch 10 about 24k) | about 2.0k |
| Stretch, if the tool is not a terminator | 2 | plus about 8k for the closing round | plus the closing answer |
| Exploration, depth 1 | 1, plus 1 title-generation call per new child session (implementation-readiness M9) | about 1.5k with no tools, about 4k with the full chat tool set | 150-400 (cap it) |
| Exploration, depth 3 (anchor chain plus clipped ancestor answers) | 1 | about 2.8-5.3k (6-9k if full ancestor transcripts are replayed) | 150-400 |
| Continue summary, deterministic template | 0 extra | plus 100-300 | none |
| Continue summary, LLM-written (rejected) | 1 extra | about 1-4k | about 150 |
| Tax on every chat turn, including direct answers (Strategy A) | 0 | plus about 0.8-1.1k (about 15-20%) for the tool schema and lesson prompt block | none |
| Whole lesson: 10 stretches and about 15 explorations | about 25 | about 190k | about 25k |

How the estimates break:
- **Price.** At assumed pricing of $0.40 per million input and $1.60 per million output (unverified), a whole lesson costs about $0.12 uncached.
- **Output cap.** The 8000-token per-round cap holds one stretch with headroom. The default is in `deeptutor/services/config/loader.py:287-294`, read at `deeptutor/agents/loop/pipeline.py:289-291`.
- **History format.** The figures assume history carries rendered Markdown. Replaying the full JSON tool arguments from `model_turn` adds about 1.5-3k per stretch (implementation-readiness; `deeptutor/services/session/model_history.py:42-43`).
- **Strategies B and C** remove the per-turn schema tax.

**3. Is the learner-facing interaction clear on desktop, touch and keyboard?** (comprehension, with zoom-out)

No. Comprehension found two Blockers (B1, B2) and ten Majors (M21-M31). Six questions are still open:
- Which single selection affordance applies to lesson text.
- How keyboard users reach a term.
- The Escape order.
- The touch trigger.
- How a paused stretch is shown.
- What "return to the same place" means.

The existing selection trigger listens only to `mouseup` and `keyup`, so it is likely not touch-safe. This is unverified on devices.

**4. How do existing sessions, stored messages and the event journal behave, and how is it rolled back?** (implementation-readiness, with structural and codebase-details)

- **Storage.** No SQL schema change is needed. Lesson data fits in the existing JSON columns:
  - `messages.metadata_json`;
  - `turn_events.metadata_json`;
  - `sessions.preferences_json`.

  Migrations are additive and idempotent (`deeptutor/services/session/sqlite_store.py:475-534`).
- **Old data.** Existing sessions and messages are untouched.
- **Risks:**
  - the settled-reload preview allowlist (B3);
  - deduplicating `content` against the unit segment (M5);
  - units lost on cancel (M6);
  - replayed tool-call history biasing later turns (M4);
  - replaying calls to a tool that no longer exists after rollback (M13);
  - child sessions leaking into lists and search (M9).
- **Live replay.** The journal replays units correctly mid-stream only if each event is complete and immutable at publish time (`deeptutor/runtime/coordination/journal.py:79-94`).
- **Rollback.** Use a two-layer flag and ship the reader first (M13).

**5. How will someone debug a broken lesson in production?** (codebase-details)

Today it is hard:
- The journal records one `call_status` per round (`finish_reason`, token counts, `tool_call_count`), plus `tool_call` and `tool_result` events.
- No turn-path log line carries `turn_id` or `session_id`.
- Repaired JSON is logged at INFO with no turn id.
- No browser-side error boundary or error sink exists.

Slice 1 needs these structured records:
- `lesson_decision`;
- `lesson_validation`;
- `render_mode` with `fallback_reason`;
- `anchor_state`;
- `summary_source`.

It also needs log context bound at turn start, and log-safety rules that keep learner text out of logs (M15-M17).

**6. What will be painful to maintain in two years?** (structural, with design and codebase-details)

- Card kinds are hard-coded in six or more lockstep sites (B3).
- The segment extractor is already about 370 lines and holds seven pieces of mutable bookkeeping (M18).
- There would be four overlapping "thread off a message" mechanisms (M12).
- Pacing state has no single owner (M10).
- The feature overlaps Guided Learning, and no import rule guards that boundary (M19).
- Prompt behaviour tuned to `gpt-4.1-mini` will drift on a model change, with English and Chinese prompts to keep in step (M4, M20).
- The live eval and reload test set must stay green indefinitely (M20).

### Concept and context claims checked in code

| Claim | Result | Lens and evidence |
|---|---|---|
| Home chat's Azure path is the Responses API (`converters.py`, `strict` forwarding, `response_format` doubt) | **Likely wrong for the agent loop.** The loop appears to build `AsyncAzureOpenAI` and call Chat Completions. The Responses provider serves only services-layer `complete()` callers. This is a code reading, unverified at runtime | design, codebase-details: `deeptutor/runtime/agentic/client.py:144-182, 361-366`; `deeptutor/services/provider_registry.py:88-90, 703-711`; `deeptutor/services/llm/provider_factory.py:96-99` |
| A tool call cut off at the output limit loses the stretch | **Wrong, and worse.** The call is dispatched with `json_repair`-ed partial arguments and only a warning | design, codebase-details: `deeptutor/agents/loop/agent_loop.py:728-784`; `deeptutor/runtime/agentic/tool_dispatch.py:536-540`; `deeptutor/utils/json_parser.py:105-181` |
| `converters.py` forwards a tool's `strict` flag | Correct, but no tool sets it, and `ToolDefinition` has no `strict` field | design, codebase-details, structural: `converters.py:132-136`; `deeptutor/core/tool_protocol.py:93-125` |
| `AskUserDraftEmitter` previews tool arguments while they stream | Correct, but hard-coded to `ask_user`. It re-publishes the whole payload and publishes partial cards, not validated units | all lenses that checked: `deeptutor/agents/loop/ask_user_drafts.py:44, 124, 131-171` |
| `LoopOutcome` lets a terminator tool's content be the final answer | Correct. No built-in chat tool uses `terminate` today, so the path is unexercised in chat. Content is emitted whole after dispatch | codebase-details, design, structural: `agent_loop.py:195-207, 822-829`; `pipeline.py:1643-1672`; `tool_dispatch.py:107-110` |
| `ask_user` and `mastery_question` render as typed segments | Correct. Adding a new kind also needs persistence allowlisting and layout changes (B2, B3) | all: `web/components/chat/home/AskUserOptions.tsx:271-301, 313` |
| A new segment kind in `extractMessageSegments` is enough to render a stretch | **Wrong.** Placement logic in `ChatMessageList.tsx` folds it into "Working notes" | comprehension: `web/features/chat/messages/ChatMessageList.tsx:401-455, 974-978` |
| The existing flow "keeps generation, cancellation, replay and persistence" | Partly wrong. Settled reload uses a bounded preview plus the `content` string, not a full replay | implementation-readiness: `sqlite_store.py:2600-2663, 2703-2736`; `deeptutor/services/session/event_preview.py:14-48` |
| Partner consultation is a candidate store for exploration threads | **Wrong fit.** It is keyed by partner, has no message or span anchor, is a separate JSONL or in-memory store, and does not cascade | zoom-out, structural, implementation-readiness, design (see M8) |
| `messages.parent_message_id` is used for edit-branching only | Correct | structural: `sqlite_store.py:314, 498-524, 2114-2145` |
| One active turn per session | Correct, which affects exploration design (B6) | design: `sqlite_store.py:1506-1521` |
| `response_format` passes through `adapt_chat_kwargs_to_responses` | Correct as a code reading. Runtime failure is unverified, and the lesson does not depend on it | codebase-details: `converters.py:177-204`; `deeptutor/services/llm/capabilities.py:52-60` |

### Blocker

**B1. The concept misses the existing Selection Tutor, and a second selection affordance would collide with it.**
- Lenses: zoom-out (Blocker), comprehension (Blocker), structural (Major), implementation-readiness (Major, as a positive precedent).
- The existing flow:
  - Selecting 2 or more characters inside one `[data-chat-message-id]` shows a fixed "Ask Little Tutor" button (`ChatWorkspace.tsx:1664-1747, 2536-2537, 2620-2635`).
  - The button opens a `selection-tutor` tab whose body is a full chat thread (`SessionViewerPanel.tsx:478-535, 758-762`; `web/components/quiz/QuizFollowupTabBody.tsx`).
  - The tab is keyed by a hash of the session, the message and the selected text (`web/lib/selection-tutor.ts:32-44`).
  - The new action menu would appear next to the existing button on the same selection.
- Gaps in the existing feature:
  - **Triggers.** `mouseup` and `keyup` only. Touch is unverified on devices, but the code has no other trigger.
  - **Tabs.** Flat, with no breadcrumb, Back or nested selection.
  - **Anchor.** The selected text, not a unit ID.
  - **Reload.** A tab may not re-attach to its thread, because `openSelectionTutorTab` passes `followupSessionId: null` (`SessionViewerPanel.tsx:503`; hydration at `QuizFollowupTabBody.tsx:91-124`). Unverified end to end.
- Requirement:
  - Extend the Selection Tutor: add a `unit_id` anchor, a nesting field, and `selectionchange` or pointer triggers.
  - Show exactly one selection affordance on lesson text.

**B2. A lesson segment is folded into "Working notes" after the turn settles.**
- Lens: comprehension (Blocker). Structural F4 notes the same answer-versus-process boundary.
- `answerStart` is the start of the trailing run of `text` segments (`ChatMessageList.tsx:974-978`).
- Any non-text segment before it goes into a `ProcessFold` run, which collapses once the turn settles (`ChatMessageList.tsx:342-379, 401-455`).
- Only unresolved `ask_user` and `mastery_question` are exempt (`ChatMessageList.tsx:435-442`).
- Under Strategy A, a trailing `lesson_stretch` card would be hidden.
- Requirement: lesson segments are answer-class and never foldable. `buildMessageBlocks`, `answerStart` and the `hasInlineCards`/`useSegmentLayout` checks (`ChatMessageList.tsx:929-939`) must change.

**B3. A new card kind vanishes on reload unless it is registered in six or more lockstep sites.**
- Lenses: structural (Blocker), codebase-details (Blocker), implementation-readiness (Major).
- The settled-message preview keeps only terminal, result, `tool_call` and `tool_result` events, plus "card" events whose metadata carries `ask_user` or `mastery_question`:
  - `deeptutor/services/session/event_preview.py:36, 39-48`;
  - the SQL `json_extract` allowlist at `sqlite_store.py:2619-2625`.
- Other sites that enumerate card kinds:
  - `deeptutor/services/session/ask_user_trace.py`;
  - `pocketbase_store.py:1219`;
  - `_stamp_content_offset` in `_turn_runtime_shared.py:282-305`;
  - the `MessageSegment` union and `producesCard` in `AskUserOptions.tsx:271-301, 770-783`;
  - the kind branches in `ChatMessageList.tsx`.
- The preview is capped at 200 events and 128 KB (`event_preview.py:14-15`). An oversize event is replaced by a stub (`event_preview.py:126-134`).
- A missed site gives a lesson that renders live and degrades on reload with no error, and its exploration anchors are lost.
- PocketBase parity is unverified.
- Requirement: first refactor to one card-kind registry on each side (Python and web), in its own behaviour-preserving change. Add a reload round-trip test.

**B4. A tool call truncated at the token limit is dispatched with silently repaired arguments.** (Strategy A only)
- Lenses: codebase-details (Blocker), design (Major).
- On `finish_reason == length` the loop emits only a warning and still dispatches the call (`agent_loop.py:728-749, 763-784`).
- Arguments are parsed with `parse_json_response(..., fallback={})` (`tool_dispatch.py:536-540`). That function falls back to `json_repair` and logs success at INFO, with no turn id (`json_parser.py:105-181`, line 173).
- Only top-level required argument names are checked (`deeptutor/runtime/agentic/tool_arg_guard.py:95-180`).
- The result is a plausible, shorter lesson whose last unit may be cut mid-sentence, and the turn looks normal in the logs.
- Requirements:
  - Add a required final sentinel property, for example `complete: true`.
  - Refuse to dispatch a lesson call from a `length` round, and record `error_code=lesson_truncated`.
  - Cap a stretch at about 6 units or about 1.5k tokens.
  - Retry once with a shorter instruction, or degrade to plain Markdown.

**B5. LaTeX backslashes inside JSON strings are silently corrupted.** (Strategy A only)
- Lenses: codebase-details (Blocker), design (Major).
- `\f`, `\b`, `\t`, `\n` and `\r` are valid JSON escapes. So `\frac`, `\beta`, `\times`, `\nabla` and `\rho` parse cleanly into control characters plus broken words.
- The broken text passes `json.loads`, `json_repair` and strict schema validation.
- Invalid escapes such as `\(`, `\sum` and `\alpha` fall into the repair path, and what that path returns is unverified.
- This is JSON-spec reasoning and has not been probed against `gpt-4.1-mini`.
- Doubled backslashes also add about 10-15% output tokens.
- Requirements:
  - A server-side sanitizer and a `latex_escape_suspect_count`.
  - Worked escaping examples in the tool description.
  - A formula-heavy test set.
- This hazard is an argument for Strategy B or C, which keep LaTeX in native Markdown.

**B6. Only one turn can be active per session, so same-session exploration and `waiting_input` pauses fail.**
- Lens: design (Blocker for the same-session design).
- Statuses `queued`, `running` and `waiting_input` are active. A second turn raises `ActiveTurnConflict`:
  - `sqlite_store.py:129, 1506-1521, 1545-1548`;
  - `pocketbase_store.py:1270-1283`;
  - the per-session coordinator lease, `request_preparer.py:733-742`;
  - `deeptutor/app/service.py:148-162`.
- An exploration turn in the main session is rejected while a stretch runs or is paused.
- Checkpoint pauses built on the `ask_user`-style pause (`agent_loop.py:789-801`) keep the session active for the whole pause. They also pull in reclaim logic that has had bugs (`deeptutor/services/session/turns/lifecycle.py:202-215`).
- Separate sessions run concurrently. There is no cross-session lock in `turn_runtime.py` or `turn_engine.py`.
- Requirement: exploration runs in separate child sessions, which resolves this with B1. Pauses are stretch boundaries where the turn ends `done`. In-stretch checkpoints, if kept, are client-side reveals only.

### Major

#### Model, generation and cost

**M1. The home-chat loop probably uses Azure Chat Completions, not the Responses provider.**
- Lenses: design (Major), codebase-details (Major). Inferred from code; unverified at runtime.
- `azure_openai` gets `wire_api` "auto" and has no native adapter, so the loop calls `AsyncAzureOpenAI(...).chat.completions.create` (`client.py:144-182, 361-366, 393-394`; `provider_registry.py:88-90, 703-711`).
- On that path:
  - the token parameter is `max_tokens` (`deeptutor/services/llm/config.py:283-329`);
  - tool-argument deltas stream natively (`deeptutor/runtime/agentic/tool_call_stream.py:35-105`);
  - the `converters.py` and `response_format` concerns do not apply.
- Latent issue: `AzureOpenAIProvider.chat_stream` has no `on_tool_args_delta` (`azure_openai_provider.py:189-232`; probe at `client.py:467-483`). Previews would disappear silently if the loop ever moved to the Responses provider.
- Requirement: capture one real loop request, recording wire, `api_version`, token parameter and tool payload, before any design.

**M2. Strict schemas are not plumbed, and a rejected schema strips tools from every chat turn.**
- Lenses: design, codebase-details, structural.
- Nothing sets `strict`, and the Chat Completions path has no strict plumbing.
- Strict mode needs:
  - a `ToolDefinition.strict` field;
  - all properties required, with optional ones made nullable;
  - `additionalProperties: false` at every nested level (today only the top level, `pipeline.py:1086`);
  - only the schema keywords strict mode accepts;
  - `parallel_tool_calls=false` (`MAX_PARALLEL_TOOL_CALLS` is 15, `tool_dispatch.py:53`).
- If the provider rejects the schema, the fallback at `agent_loop.py:1842-1861` retries the whole turn with no tools. One bad lesson schema would turn every chat turn into prose.
- Deployment support is unverified.
- Requirement: probe first. Do not depend on `strict: true` without a probe. Consider mounting the tool through the deferred loader (`deeptutor/agents/loop/prompt_blocks.py:189-190`) to contain the blast radius, at one extra round per lesson start.

**M3. Strategy A as the default is the highest-risk option; three lenses favour a Markdown-based strategy or a spike.**
- Lenses: zoom-out (Major), structural, design, implementation-readiness.
- Strategy A requires:
  - a new tool and schema;
  - prompt rules for when to call it;
  - partial-JSON streaming;
  - terminator wiring;
  - LaTeX escaping;
  - truncation handling.
- It also makes tool choice the lesson-versus-direct switch on a small model.
- Each lens's preference:

  | Lens | Preferred strategy |
  |---|---|
  | zoom-out | C: client-side Markdown blocks |
  | structural | A server-side deterministic splitter over ordinary Markdown, with unit IDs from character spans |
  | design | B as a co-baseline, with A and B spiked on about 20 formula-heavy prompts |
  | implementation-readiness | B's data lives in `content`, so it is trivially safe to roll back |

- What B and C lose: model-labelled unit kinds and key terms.
- Requirement: the owner decides whether semantic unit kinds and key terms are a Slice 1 requirement (Q1), then runs the spike.

**M4. The lesson-versus-direct switch is unmeasured, taxes every turn, and history replay biases it.**
- Lenses: design (B2, B9), implementation-readiness (#8), structural (F10), zoom-out.
- Both misfire directions cost something:
  - a false positive turns a direct answer into a 2k-token lesson;
  - a false negative returns a plain block of Markdown.
- The tool schema and lesson prompt add about 0.8-1.1k input tokens to every turn.
- `model_turn` replays earlier tool calls with full arguments (`model_history.py:42-43, 133-168`). On a small model, that acts as a few-shot invitation to call the tool on a direct-answer turn.
- Requirements:
  - A live eval with lesson, direct-answer and borderline prompts (for example "explain X" with no depth cue).
  - Run it in fresh sessions and in sessions that already hold stretches.
  - Record a pass-rate threshold, and re-run on every prompt or model change.
- `deeptutor/capabilities/mastery/memory.py:99-101, 188` (`project_mastery_replay`) is a precedent for compacting old stretches in replay.

**M5. Persisted `content` must stay complete, readable Markdown, and must be deduplicated against the unit segment on reload.**
- Lenses: implementation-readiness (Major, borderline Blocker), structural (F5), comprehension (#1).
- Paths that break if `content` is empty or JSON:
  - title generation (`deeptutor/services/session/turns/title_service.py:59-74`);
  - session search (`sqlite_store.py:3034-3057`);
  - the summariser transcript (`deeptutor/services/session/context_builder.py:689-805`);
  - the display-history fallback;
  - Selection Tutor grounding (`_turn_runtime_shared.py:1322`);
  - rollback rendering;
  - CLI, IM, Partner and cron consumers.
- If `content` holds the flattened text and the frontend also renders a segment from tool metadata, the stretch shows twice on reload (`AskUserOptions.tsx:666-679, 697-726`).
- One stretch is already stored up to three times: in `content`, in `turn_events`, and in `model_turn`.
- Requirements:
  - `content` is the canonical Markdown, and units are annotations over it with one server-side writer.
  - The lesson event stamps `assistant_content_offset` and a flattened length (precedent: `_flatten_ask_user_summary` near `pipeline.py:1255`).
  - Unit text and key terms appear verbatim in `content`.

**M6. Streaming, latency and cancellation pull against each other; lenses disagree.**
- Lenses: design (B5, Latency), structural (F9), codebase-details (P1, #8), implementation-readiness (#3), comprehension (#11).
- A terminator's content arrives as one CONTENT event after dispatch (`agent_loop.py:822-829`; `pipeline.py:1643-1671`). A 2k-token stretch could appear only after about 20-30 s, an unverified estimate.
- Copying the `ask_user` draft pattern has problems:
  - it re-publishes the whole payload on each step (`ask_user_drafts.py:131-171`), so journal bytes grow O(n²);
  - it writes one journal row per about 24 characters;
  - it drops unfinished drafts on settle (`AskUserOptions.tsx:658-660`).
- On cancel, only CONTENT text and `model_turn` persist (`executor.py:1293-1323`). Units shown only as previews disappear on reload.
- Where the lenses stand:

  | Lens | Position |
  |---|---|
  | design | Streaming is required |
  | structural | No streaming path in Slice 1 |
  | comprehension | Show readable text early; make terms interactive after validation |

- Strategies B and C stream through CONTENT natively.
- Requirement, if Strategy A streams: emit one durable event per completed unit, with stable IDs. Flush completed units as CONTENT.

**M7. The terminator path is unexercised in chat, and the chat prompt conflicts with a presentation tool.**
- Lenses: codebase-details (P2), structural (F8), design (B6).
- `DispatchOutcome` documents that no built-in chat tool uses `terminate` (`tool_dispatch.py:107-110`). The model never sees the tool result.
- The chat prompt says "Before you call a tool, say what you are about to do" (`deeptutor/agents/chat/prompts/en/agentic_chat.yaml:80-122`). That preamble would render above the lesson.
- If the tool is not a terminator, each stretch pays a second full-input round.
- Requirements:
  - Use the existing `terminate_turn` flag (`tool_protocol.py:178-200`; `tool_dispatch.py:929-935`), with `content` set to the rendered Markdown.
  - Add zero lesson-named branches to `agent_loop.py` and `pipeline.py`.
  - Put lesson guidance in its own prompt block, mounted only with the tool.
  - Give the terminator path its own test.

**M14. No per-user or per-session LLM rate limit exists.**
- Lens: design (B8).
- The only throttle is 429 key rotation (`client.py:185-205`).
- Exposures:
  - auto-continue left running in an open tab;
  - rapid parallel exploration actions;
  - unbounded depth;
  - concurrent learners: about 130k tokens per minute for 8 learners, under an assumption.

  Deployment TPM and RPM are not in code and are unverified.
- Requirements:
  - cap auto-continue if it ships;
  - one in-flight exploration per lesson;
  - a server-side depth cap and an hourly exploration cap;
  - exclude explorations from memory and journal writes.

#### Persistence, sessions and rollback

**M8. Partner consultation is the wrong store for exploration threads.**
- Lenses: zoom-out, structural (F2), implementation-readiness (#4), design (B7).
- Lookup is by chat session and partner name, with a legacy resolver (`web/lib/partners-api.ts:750-754`; `deeptutor/api/routers/partners.py:647-661`).
- Storage is one JSON file keyed `{chat_session_id}::{connection}`, written non-atomically (`deeptutor/services/subagent/sessions.py:24-83, 49-52`). Group consultation state is in memory (`deeptutor/services/partner_groups/manager.py:135-137`).
- It has no message or span anchor and no cascade. Partner persistence also sits outside the session journal protocol (`spec/README.md:11, 101`).
- Requirement: reject it. Use Selection Tutor child sessions.

**M9. Exploration child sessions leak into session lists and search, and each one costs a title-generation call.**
- Lens: implementation-readiness (#6).
- `_list_sessions_sync` with no workspace, and `_search_sessions_sync`, do not filter on `parent_session_id` (`sqlite_store.py:3002, 3034-3057`). Only the workspace-scoped list filters (`sqlite_store.py:3008`).
- The frontend hides tutor sessions only under the "chat" filter (`web/components/space/ChatHistorySection.tsx:170-176`). Whether the default view shows them is unverified.
- Requirement: filter server-side. Test list, search and `history_references` (`executor.py:679-761`). Decide whether child sessions get titles at all.

**M10. Pacing state has no owner.**
- Lens: structural (F6).
- The concept promises no second lesson-state authority, but it describes four pieces of pacing state: paused, checkpoint index, auto-continue hold and exploration summary.
- Side-panel tabs live in React `useState` and are wiped on session change (`SessionViewerPanel.tsx:288, 352`), so a reload loses exploration UI state.
- Requirement: a written state table (field, owner, lifetime, reload behaviour) before design.
  - Server-derived: lesson identity, stretch ordinal, units, summary.
  - Client-only: ephemeral holds.
  - Persisted preference: any user setting.
  - Nothing exists in both places.

**M11. The Continue summary must be server-built, bounded, branch-aware and auditable.**
- Lenses: codebase-details (F8), structural (F6), design (section 3), implementation-readiness (#7). Zoom-out dissents: it would accept a browser-held list of explored terms.
- A client-written summary injected into a prompt is a prompt-injection and desync path.
- Explorations anchored on a sibling branch must not feed the summary. Filter by `source_message_id` within the leaf's ancestor path.
- Requirements:
  - A deterministic template that reports behaviour, not diagnoses, capped at about 300 tokens, with zero extra model calls.
  - Carry it in the prepared user message, so `model_turn` keeps it and the UI does not show it (`executor.py:859-862, 878-883`).
  - Record `summary_source`, counts and schema version, and reject mismatched exploration ids.

**M12. Unit IDs and exploration anchors must survive replay, regeneration, edit-branching and deletion.**
- Lenses: implementation-readiness (#10), codebase-details (F7), structural (F12), comprehension (#15).
- The journal raises `ValueError` if the durable and live copies of an event differ (`journal.py:85-87`), so IDs must be assigned exactly once, before publish.
- Message IDs exist only at turn end; the frontend uses negative optimistic IDs (`executor.py:1188-1190`).
- After the source message is deleted, the next exploration turn fails with "source message was not found" (`_turn_runtime_shared.py:1320-1321`).
- Three meanings of "parent" already coexist (`messages.parent_message_id`, `preferences.parent_session_id`, the partner `chat_session_id`). A developer grepping for "parent" will mix them up.
- Requirements:
  - IDs of the form `{turn_id}:{ordinal}`.
  - Anchors carry `unit_content_hash`.
  - Record `anchor_state` on open, and show a read-only "source no longer available" view.
  - Never reuse `parent_message_id`. Continue is never an edit-branch sibling.

**M13. Rollback with lesson history present is unverified, and no feature-flag mechanism exists.**
- Lens: implementation-readiness (#9, section C).
- With the flag off, replayed `model_turn` rows still contain calls to an undeclared `present_lesson_stretch` (`pipeline.py:419-421`; `context_builder.py:733`).
- Whether the provider accepts that history must be probed on the loop's actual wire (see M1). The reviewer framed the question for Responses.
- No existing feature-flag mechanism was found in `runtime_settings.py`.
- Requirements:
  - **Server gate:** in `_compose_enabled_tools` (`pipeline.py:753`), plus a per-session opt-in in `preferences_json`.
  - **Frontend:** a render flag that defaults to on.
  - **Rollout order:** ship the reader first, then enable for one user, then enable broadly.
  - **Rollback order:** turn off generation first, keep the reader, and revert code last.
  - **Fallback:** collapse old lesson `model_turn` rows to display text.

#### Observability

**M15. No turn-path log line carries `turn_id` or `session_id`.**
- Lens: codebase-details.
- `bind_log_context` exists (`deeptutor/logging/context.py:30`) but is never bound on the chat turn path.
- `agent_loop_round_complete` carries only `model` and a `call_id` (`agent_loop.py:1736-1764`).
- Requirement: bind `turn_id`, `session_id` and capability once at turn start.

**M16. There is no structured record of the lesson decision or of validation.**
- Lens: codebase-details (F1-F5).
- "Not called" cannot be told apart from "not offered" or "prompt changed".
- Requirements:
  - **`lesson_decision` record:** `offered`, `called`, `tool_choice`, prompt version, and the message hash and length.
  - **`lesson_validation` record** in `tool_result.metadata.tool_metadata`:
    - `parse_path`, `repaired`, `truncated_upstream`, `latex_escape_suspect_count`;
    - units accepted and dropped;
    - per-unit `{unit_index, field, code}` with a closed enum;
    - term-match counts.
  - Validation errors stay value-free, because existing paths log `str(exc)` and raw provider bodies (`agent_loop.py:1849-1853`; `executor.py:1359, 1378`).
  - Raw arguments are stored only on a failed `tool_result`, and capped.

**M17. There is no client error boundary or error sink, and fallback is not a recorded state.**
- Lens: codebase-details (0.4, F6, section 4).
- There is no React error boundary under `web/components/chat` or `web/features/chat`, and no client-error endpoint.
- Requirements:
  - The server writes `render_mode` and `fallback_reason`.
  - An error boundary wraps the lesson segment only and falls back to plain Markdown.
  - Fallback is visible to developers through the journal and a WARNING log line.
  - The learner sees one calm line, with no codes.
  - Defer the beacon.

#### Maintainability

**M18. The segment pipeline is at its limit.**
- Lens: structural (F4).
- `extractMessageSegments` (`AskUserOptions.tsx:313-680`) is about 370 lines, with seven pieces of mutable bookkeeping.
- It has separate live and settled layout paths (`AskUserOptions.tsx:697-726`) and an offset-snapping heuristic (`AskUserOptions.tsx:734-760`).
- Only 22 tests cover it (`web/tests/ask-user-segments.test.ts`).
- Requirements:
  - Split it into per-kind reducers before adding a lesson kind.
  - Emit one validated `lesson_stretch` segment.
  - Add golden tests for the live, settled and reloaded layouts.

**M19. The overlap with Guided Learning is real, and no tooling guards it.**
- Lenses: structural (F7, F11), comprehension (#14), zoom-out.
- Mastery already owns "teaching text, a pause, then a question" (`deeptutor/capabilities/mastery/loop.py:3-4, 194, 330`). Its question card also renders outside the fold (`ChatMessageList.tsx:392-426`).
- `.importlinter` has no contract between `agents/chat` and `capabilities/mastery` (`.importlinter:1-37`).
- Requirements:
  - Lessons neither read nor write mastery state.
  - Add a forbidden-import contract.
  - Make a lesson question visually distinct from a `mastery_question` card.
  - Name the future handoff point and mark it out of scope.

**M20. The permanent test and eval burden, and bilingual prompts.**
- Lens: structural (F13, F3, requirement 11).
- Tests that must stay green:
  - segment tests for the live, settled and reloaded layouts, malformed units, a cut-off call, and a missing annotation;
  - preview tests at the 128 KB cap;
  - SQLite and PocketBase parity;
  - cancel, replay and reconnect;
  - the live direct-answer eval;
  - grounding with LaTeX;
  - Playwright keyboard and touch tests;
  - `contracts:check`, `architecture:check`, `i18n:check` and `scripts/check_architecture.py`.
- Lesson prompt strings are needed in `prompts/en` and `prompts/zh`, or the feature is gated off for other languages.

#### Learner interaction (desktop, touch, keyboard, screen reader)

**M21. Escape is one global "close panel" key.**
- Lens: comprehension (#3).
- The panel handles Escape on `document`, calls `stopPropagation()`, then closes the whole panel (`SessionViewerPanel.tsx:649-660`). `web/components/reading/AnnotationPopover.tsx:144-153` uses the same pattern.
- With nesting, Escape discards the whole trail.
- Requirement: an Escape stack. Escape first closes the menu, then goes back one level, then closes the panel. Focus returns to the originating term.

**M22. The panel has no proper dialog semantics or focus management.**
- Lens: comprehension (#4).
- It has `role="dialog"` with `aria-hidden`, but no `aria-modal`, no label and no focus move (`SessionViewerPanel.tsx:705-709`). Partly unverified.
- Requirements:
  - On desktop, a labelled non-modal region.
  - On the narrow sheet, `aria-modal` with the rest of the page `inert`.
  - Focus moves into the panel on open and returns on close.

**M23. Eight actions are too many, and "Visual" has no backing.**
- Lenses: comprehension (#5), zoom-out.
- The in-app precedent caps inline AI actions at 3 (`AnnotationPopover.tsx:49`, `INLINE_AI_ACTIONS = 3`).
- Five of the eight actions are rewrites of one intent.
- Selection Tutor children run with `allowed_builtin_tools=[]` (`executor.py:926`), so "Visual" cannot work as written.
- Requirement: at most 3 primary actions per selection type, with the rest in overflow. "Ask" is a free-text field. Hide "Visual" unless a backing path exists.

**M24. How eligible terms are discovered is undefined.**
- Lens: comprehension (#6).
- Touch has no hover.
- Requirements:
  - Key terms stay highlighted and render as real buttons.
  - Cap highlights at 2-3 per unit.
  - Show a one-time hint.
  - Text selection is the universal path.

**M25. Touch conflicts are unresolved.**
- Lens: comprehension (#7).
- Tapping a term, long-pressing to select, and the system context menu all collide.
- Requirements:
  - A tap opens the menu. Long-press and drag leave native selection alone.
  - Do not set `user-select: none` on lesson text.
  - On touch, use a bottom sheet. The precedent is `AnnotationPopover.tsx:304-336`, with `env(safe-area-inset-bottom)`.
  - Hover never opens anything.

**M26. The keyboard model is undefined.**
- Lens: comprehension (#8).
- Requirements:
  - One tab stop per unit, with roving tabindex and arrow keys between units.
  - Enter opens the unit menu, and a second key cycles through terms.
  - Do not make every term a tab stop.
- The existing `onKeyUp={handleMessagesSelection}` fires on Tab and arrow keys, so it must be scoped out of lesson units.

**M27. Screen-reader semantics are unspecified.**
- Lens: comprehension (#9).
- Requirements:
  - Units are `article` or `li` elements with names that include their kind.
  - Terms carry `aria-haspopup="menu"` and `aria-expanded`, and the action list is `role="menu"`.
  - A single `role="status"` line reports progress, never `aria-live` per delta.
  - The breadcrumb is a `nav` with `aria-current`.
  - Formulas render as MathML or carry a label. How `MarkdownRenderer` emits math is unverified.

**M28. Auto-continue and model-marked in-stretch checkpoints are speculative, surprising and costly.**
- Lenses: zoom-out (Major), comprehension (#10), design (B8).
- A hold based on focus leaves keyboard users held forever.
- A hold based on selection is unreliable on touch.
- Auto-continue is an unbounded cost loop.
- An in-stretch checkpoint and a stretch boundary look the same to the learner.
- Requirements:
  - Slice 1 uses manual Continue only.
  - The paused state is an in-flow button ("Paused here. Continue").
  - Stretch boundaries are the only pause.
  - If checkpoints return later, label them differently ("Next part" and "Continue lesson").

**M29. Learner-visible wait and failure states are undefined.**
- Lenses: comprehension (#11), codebase-details (section 4).
- If units appear only after validation, the learner sees a blank gap first.
- A cut-off stretch must offer a retry, not an empty turn. The precedent is "Not sent / Retry" (`ChatMessageList.tsx:1908-1929`).
- Requirements:
  - When a whole stretch falls back, show one quiet line, such as "Interactive terms unavailable for this part".
  - Never show raw JSON.
  - Show no notice for a plain direct answer.

**M30. "Return to the lesson at the same place" is undefined.**
- Lens: comprehension (#12).
- Requirements:
  - "Same place" means the unit ID plus the quoted span, with focus moved there, not a numeric scroll offset.
  - Each trail level keeps its own scroll position.
  - Decide what the browser Back button does on the narrow sheet.
- Scroll retention under the fixed sheet is unverified.

**M31. The learner cannot tell a lesson stretch from a direct answer and cannot opt out.**
- Lens: comprehension (#13).
- Requirements:
  - A fixed header label on lesson messages, such as "Lesson · part 2".
  - A "Treat this as a plain answer" escape.
  - "Skip this part".

### Nit

- **N1. Highlighting every eligible term on hover is unnecessary** (zoom-out). Keep key-term underlines only if term matching is cheap.
- **N2. Positional unit IDs under Strategy C are unstable while streaming** (zoom-out). They are message ID plus block index.
- **N3. Nesting beyond one level** (zoom-out, Nit to Major). The backend cost is zero, but the breadcrumb UI is new work. Keep one nested level, and add a depth cap (design suggests 3-4) for anything beyond.
- **N4. History size is a cost issue, not a window limit** (design B10). The window is 1,047,576 tokens (`deeptutor/services/llm/context_window.py:91`). The context guard trims only `role=tool` messages (`pipeline.py:1674-1722`). How `context_builder` compacts long runs of assistant messages is unverified.
- **N5. Other readers of `content`** (implementation-readiness #11). Usage stats should be fine (`sqlite_store.py:2773-2822`). Session export does not exist in `web/` or `routers/sessions.py`; CLI and SDK export is unverified. These readers are safe if M5 is done.
- **N6. Naming collision** (implementation-readiness #12). `_lesson_packet` already exists in `model_history.py:35` and `deeptutor/capabilities/mastery/pipeline.py:98-203`. Namespace new keys as `lesson_stretch`.
- **N7. An old frontend given new data** (implementation-readiness #13, unverified). An unknown tool event should take the generic trace path (`AskUserOptions.tsx:379-417`). Run an old-bundle render test.
- **N8. Error handling on the services-layer Azure path** (codebase-details). `_handle_error` returns provider error text as content (`azure_openai_provider.py:155-161`), and `response_format` passes through to `responses.create` (runtime failure unverified). Neither is a lesson dependency.
- **N9. Web layering** (structural F11). A lesson-pacing store belongs in `features/chat/store/` and cannot import card components (`web/.dependency-cruiser.cjs`). Move the segment types to `lib/` or `features/chat/model/` during the registry refactor. Watch for `no-circular` violations.
- **N10. Interaction details a designer would otherwise guess** (comprehension #15):
  - Selections spanning two units. Cross-message selection is already rejected (`ChatWorkspace.tsx:1694`).
  - A "visited" marker for explored terms.
  - Inflection, case and RTL in term matching.
  - Copy remapping (`ChatWorkspace.tsx:1749-1767`).
  - Never display a learner level in Slice 1.

### Severity count

| Severity | Count |
|---|---|
| Blocker | 6 (B1-B6) |
| Major | 31 (M1-M31) |
| Nit | 10 (N1-N10) |

## Goals vs. Non-Goals

* **In-Scope Goals:** (recommended Slice 1 scope, where the lenses converge)
  - A deep-explanation request produces a first stretch of identifiable units. The unit strategy depends on Q1.
  - Persisted `content` stays readable Markdown, and units are annotations over it.
  - Lesson segments are answer-class and survive reload, behind a card-kind registry.
  - The learner opens a unit, a highlighted key term or selected text in one side-panel exploration thread, by pointer, touch or keyboard.
    - The thread is built on Selection Tutor child sessions.
    - It allows one nested level, Back, and Return to lesson at the origin unit.
  - Manual Continue starts the next stretch as a normal chat turn. It carries a deterministic, server-built, branch-aware exploration summary capped at about 300 tokens.
  - If annotations are missing or invalid, the lesson falls back to plain Markdown. The reason is recorded and one calm line is shown to the learner.
  - Direct-answer requests stay direct. A live eval set guards this, with lesson, direct-answer and borderline prompts run in fresh and lesson-bearing sessions, and it exists before any prompt change.
  - Accessibility basics: an Escape stack, focus management, roving tabindex across units, menu semantics, and a single status line.
  - Observability:
    - bound log context;
    - `lesson_decision` and `lesson_validation` records;
    - `render_mode` and `fallback_reason`;
    - `anchor_state` and `summary_source`;
    - an error boundary around the lesson segment.
  - Rollout:
    - a server generation flag, plus a per-session opt-in, plus a reader that is always on;
    - the reader ships first;
    - the rollback order is documented.
  - Server-side caps: one in-flight exploration per lesson, a depth cap, and a per-lesson rate cap.

* **Out-of-Scope Non-Goals:**
  - Auto-continue, and any focus- or selection-based hold.
  - Model-marked checkpoints inside a stretch.
  - More than 3 primary actions. "Visual" is excluded unless a backing path exists.
  - LLM-written exploration summaries, and any client-written summary.
  - Learner-model inferences or displayed learner levels.
  - Any read or write of `mastery_path` state, and any new `mastery_*` call from lesson code.
  - Reusing partner consultation. A new session store, or a new `session_kind`, without written justification.
  - New SQL tables or columns.
  - Responses API JSON-schema output (`text.format`), and `strict: true` without a probe.
  - A second intent router or classifier call.
  - Whole-lesson-in-one-call generation.
  - A client telemetry beacon.
  - Nesting deeper than one level, beyond a capped trail.
  - Lesson behaviour on Partner, IM and cron surfaces that share the chat capability (pending Q12).

## Alternatives Weighed

| Option | Verdict | Reason | Lens |
|---|---|---|---|
| Strategy A: `present_lesson_stretch` tool with a strict schema | **Deferred pending a spike and the Q1 decision** | Adds the most failure modes: silent repair of truncated calls (B4), LaTeX corruption (B5), unplumbed strict mode (M2), no streaming (M6), an unmeasured switch (M4), and an unexercised terminator path (M7). Justified only if semantic unit kinds and key terms are required in Slice 1 | zoom-out, design, codebase-details, structural |
| Strategy B: validated inline markup in the Markdown answer | **Deferred as a co-baseline for the spike** (design), or as the upgrade path from C (zoom-out) | Streams through CONTENT, keeps LaTeX native, and stays in `content`, so it is safe to roll back. It is enforced only by the prompt and needs a parser. Codebase-details would not run it as a second live format next to A | design, implementation-readiness, zoom-out, codebase-details |
| Strategy C: units are the Markdown blocks of an ordinary answer, parsed on the client | **Carried as the smallest candidate; open (Q1)** | No tool, no JSON escaping, no truncation hazard, and degradation is the default state. It loses unit kinds and key terms, and positional IDs are unstable while streaming | zoom-out |
| Server-side deterministic splitter (paragraph or sentence spans, unit IDs from character spans) | **Carried as a candidate; open (Q1)** | The lowest-maintenance route, with `content` unchanged. Unit kinds and terms could come from a light footer or a second small call | structural |
| Whole lesson in one call | **Rejected** | Cannot adapt to exploration. An 8000-token round holds about 3-4 stretches | all |
| Extend Guided Learning (`mastery_path`) | **Rejected** | Needs an outline and owns learner-state authority (`mode.py:122-139`). Larger, not smaller | zoom-out, structural |
| A new capability or chat engine | **Rejected** | The existing loop covers it, and the concept forbids it | zoom-out |
| Partner consultation as the exploration store | **Rejected** | No anchor, keyed by partner, a separate JSONL or in-memory store, and no cascade (M8) | zoom-out, structural, implementation-readiness, design |
| Exploration as turns in the main session | **Rejected** | `ActiveTurnConflict` and history pollution (B6) | design |
| A new exploration `session_kind` or store | **Deferred** | Forces a generated-contract change. Reuse `selection_tutor` and put anchor fields in `preferences_json` | implementation-readiness, structural |
| Selection Tutor child sessions for exploration | **Carried forward** (see D1) | Already anchored, grounded, isolated, cascading and nestable | zoom-out, structural, implementation-readiness, design |
| Mount the lesson tool through the deferred tool loader | **Deferred** | Removes the per-turn token tax and the strict-schema blast radius, at one extra round per lesson start | design |
| A separate intent-classifier call per turn | **Rejected** | An extra call of about 1.5k input on every turn. The concept also rejects a second router | design |
| A composer "lesson mode" toggle, or a "Make this a lesson" override | **Deferred** | Makes lesson versus direct visible, but adds a control and conflicts with "no second router". Worth a user test | comprehension |
| An always-visible per-unit "Ask / Explain" button | **Deferred to user testing** | Discoverable with no hover or selection. The risk is visual noise | comprehension |
| An LLM-written exploration summary | **Rejected for Slice 1** | One extra call per Continue, and it can overstate learner state | design, zoom-out, codebase-details |
| A client-built Continue summary | **Rejected** | A prompt-injection and desync path | codebase-details, structural |
| A browser-held list of explored terms as the summary | **Rejected in favour of a server-built template** | Zoom-out's cheapest option. The other lenses require server provenance | zoom-out (for), codebase-details and structural (against) |
| Per-unit streaming of tool arguments in Slice 1 | **Open (Q4)** | Design says it is required for latency. Structural says defer it until a reusable emitter exists | design, structural |
| `strict: true` function schemas | **Deferred until probed** | Needs `ToolDefinition` changes and a nested `additionalProperties:false`, and risks stripping tools from every turn. It does not fix truncation or LaTeX | design, codebase-details, structural |
| `response_format` / `text.format` JSON-schema output | **Rejected** | Not on the loop path, and it loses the tool-versus-direct switch | design, codebase-details |
| A `lesson_units` table or new `messages` column | **Deferred** | Not needed, and it adds rollback surface | implementation-readiness |
| Compact `model_turn` projection of old stretches | **Deferred until measured** | The mastery precedent exists (`project_mastery_replay`) | implementation-readiness |
| Speculative prefetch of the next stretch | **Deferred** | Wastes tokens when exploration changes the plan | design |
| Client telemetry beacon for fallbacks | **Deferred** | Server-decided reasons cover most cases | codebase-details |

## Key Decisions & Staging for Next Steps

### Owner decisions (2026-10-29)

These override any conflicting lens recommendation below.

- **O1. Strategy C is the Slice 1 baseline.** The tutor writes ordinary Markdown. Paragraphs, headings, list items and display formulas become the first units, with stable IDs and source spans derived from the Markdown structure. The Markdown stays canonical. The model does not classify units in Slice 1. Answers Q1.
- **O2. Exploration is never limited to highlighted terms.** Every unit is selectable, and any text selection opens the tutor. Validated key-term highlights only improve discoverability.
- **O3. The Selection Tutor ("Ask Little Tutor") is the only exploration surface.** It gains unit-aware anchors, nested exploration, a breadcrumb trail with a small explicit depth limit, and return to lesson. No competing panel. No partner consultation. Confirms D1.
- **O4. Lessons are multi-turn stretches with manual Continue.** Continue carries a bounded, server-built exploration summary. Auto-continue is deferred until the basic journey is proven. This supersedes the original concept's auto-continue requirement for Slice 1.
- **O5. Unit identity must survive streaming, reload, cancellation, replay and edit-branching.** If annotation fails, the answer displays as normal Markdown.
- **O6. A direct-answer eval set (deep-learning requests, direct questions, ambiguous cases) exists before any prompt or routing change.** No second intent-classification call.
- **O7. Richer semantic units (definitions, examples, derivation steps, problems) come later,** and only when experiments show they improve learning interactions reliably enough to justify the complexity.
- **O8. Next step before design sign-off:** a small comparison of C (deterministic splitting), B (validated inline annotations) and A (structured tool output, as a reference for richer units) on the configured Azure model. It measures streaming, annotation accuracy, malformed output, LaTeX handling, latency and direct-answer behaviour. Results: `spec/egm/spike_report.md`.
- **O9. Spike results (2026-10-29, `spec/egm/spike_report.md`), small sample.**
  - C confirmed as the baseline: first unit at 2.75 s, LaTeX native, 0 of 6 direct regressions, 0 of 3 ambiguous prompts turned into lessons.
  - The lesson policy alone yields bounded stretches (6 of 6). No tool is needed.
  - The deployment accepts strict nested function schemas on Chat Completions (answers Q3).
  - No LaTeX corruption seen under A (8 calls), but A's `complete` sentinel was set to false in 8 of 8 calls, so B4's sentinel must not be a meaning-bearing boolean.
  - B under-marks key terms (0-1 in 4 of 6 lessons) and is dropped as specified.
  - C units are too fine (about 18 per stretch). The design needs a grouping rule: a heading joins the next block, and a formula joins its lead-in sentence.

### Decisions to carry into the formal design

- **D1. Exploration is built on Selection Tutor child sessions.**
  - Reuse `parent_session_id` and `session_kind: "selection_tutor"`. Add `unit_id`, `quoted_span`, `exploration_path` and `unit_content_hash` in `preferences_json`.
  - Lesson text shows one selection affordance only. Triggers move from `mouseup`/`keyup` to `selectionchange` or pointer events, plus a keyboard path.
  - Partner consultation is not used.
  - Lenses: zoom-out, structural, implementation-readiness, comprehension, design.
- **D2. Exploration never runs in the main session.**
  - Pauses are stretch boundaries (the turn ends `done`). `waiting_input` is never used for lesson pacing. (design)
- **D3. `content` stays canonical, readable Markdown.**
  - Units are annotations with one server-side writer.
  - The lesson event stamps `assistant_content_offset` and a flattened length, so reload does not duplicate the stretch. (implementation-readiness, structural)
- **D4. The card-kind registry refactor comes first.**
  - It covers Python (`event_preview.py`, SQL filters, trace filters) and web (`MessageSegment` handling), in its own behaviour-preserving change.
  - The lesson segment is answer-class and never folded. The extractor is split into per-kind reducers. (structural, codebase-details, comprehension)
- **D5. If Strategy A is chosen:**
  - The tool is a terminator through `terminate_turn`, with `content` set to the rendered Markdown.
  - `agent_loop.py` and `pipeline.py` gain zero lesson-named branches. The lesson prompt block is mounted with the tool.
  - A required final sentinel. Truncated calls are refused, not repaired.
  - A LaTeX sanitizer and a `lesson_validation` record.
  - (design, codebase-details, structural)
- **D6. The Continue summary is built on the server.**
  - It is deterministic and branch-aware, capped at about 300 tokens, and built from stored child-session records.
  - It is carried in the prepared user message, with zero extra model calls, and recorded with `summary_source`. (codebase-details, structural, design, implementation-readiness)
- **D7. Unit IDs are assigned once, before publish.**
  - Format: `{turn_id}:{ordinal}`.
  - Anchors carry a content hash, and orphaned explorations open read-only. (implementation-readiness, codebase-details)
- **D8. Lessons neither read nor write mastery state.**
  - Enforced by an `.importlinter` forbidden contract. (structural)
- **D9. Rollout and rollback.**
  - Server gate in `_compose_enabled_tools`, a per-session opt-in, and a frontend reader that is always on.
  - Ship the reader first. On rollback, turn off generation first, then revert code last. (implementation-readiness)
- **D10. Observability ships with Slice 1, not after it.**
  - Bound log context, `lesson_decision`, `lesson_validation`, `render_mode`/`fallback_reason`, `anchor_state`, an error boundary, and value-free errors. (codebase-details)
- **D11. Slice 1 scope cuts.**
  - Manual Continue only, with no in-stretch checkpoints.
  - 3 or fewer primary actions.
  - One nested level, plus a depth cap.
  - No learner level.
  - Server-side caps on explorations. (zoom-out, comprehension, design)
- **D12. A live eval comes before any prompt or routing change.**
  - Lesson, direct-answer and borderline prompts, run in fresh and in lesson-bearing sessions, with a recorded threshold.
  - Re-run on every prompt or model change. (design, structural, implementation-readiness)

### Open questions

**Blocking the design:**

- **Q1. Is semantic unit identity a Slice 1 requirement?** That means unit kinds, key terms and model-assigned units. The answer decides A or B against C or the server splitter, and it is an owner decision. If A or B is still in play, spike them on about 20 formula-heavy prompts.
- **Q2. Which wire does the agent loop use for `gpt-4.1-mini` on Azure?** Chat Completions through `AsyncAzureOpenAI` (code reading) or the Responses provider? Capture one real request.
  - *Elephant check (2026-10-29), code reading:* Chat Completions. `azure_openai` has no entry in `_NATIVE_ADAPTER_BUILDERS` (`deeptutor/runtime/agentic/client.py:361-366`), and `wire_api_for_provider` returns `auto` for Azure (`provider_registry.py:106, 703-711`). So `build` falls through to `AsyncAzureOpenAI(azure_endpoint, api_version=...)` (`client.py:176-182`), and the configured dated `api_version` (`2025-04-01-preview`) is sent. The concept's Responses-API notes apply only to services-layer `complete()` callers. One captured request is still needed to confirm at runtime.
- **Q3. Does the deployment accept `strict: true` nested function schemas with `parallel_tool_calls=false`?** *Answered yes by the spike (O9).* This blocks only if A with strict is chosen.
- **Q4. Does Slice 1 show units progressively?** If yes, how: per-unit durable events, or Markdown CONTENT under B or C? If no, what does the learner see during the about 20-30 s wait?
- **Q5. Where do unit text and IDs persist?** In message metadata, in `tool_result` events, or both? How does settled reload tell the flattened Markdown from the segment: a length stamp, or a distinct CONTENT `call_kind`?
- **Q6. Can a learner explore a unit while the stretch is still streaming?** If yes, anchor on `turn_id:unit_id`. If no, anchor only after DONE on the persisted message ID.
- **Q7. How does the Selection Tutor change?**
  - How is nesting represented: a `parent_session_id` chain, or a depth field?
  - Does a tab rehydrate its thread after reload (`followupSessionId: null`)?
  - Which touch trigger is used?
- **Q8. What is the lifecycle of exploration child sessions?**
  - What happens to them when the source message is deleted, regenerated or left behind by an edit branch?
  - How are they kept out of the session list and search: a backend filter, or a contract change?
- **Q9. Interaction decisions:**
  - Which single selection affordance applies to lesson text?
  - Is there one tab stop per unit or per term?
  - What is the Escape stack, and where does focus return?
  - What do the primary action verbs say?
  - What does "same place" mean?
  - What does browser Back do on the narrow sheet?
  - How does a learner opt out of lesson treatment?
- **Q10. Do Partner, IM and cron turns, which share the chat capability, see the lesson tool or prompt block?** How is mounting gated per surface? (Unverified.)
- **Q11. Is PocketBase store parity required for reload and allowlists, or is SQLite the only supported store for the feature?**

**Blocking rollout (not the design):**

- **Q12. Does the provider accept replayed tool-call history for an undeclared tool, on the loop's actual wire?** This is the rollback-critical probe.
- **Q13. What are the measured precision and recall of lesson versus direct on `gpt-4.1-mini`?** Over the eval set, in fresh and in lesson-bearing sessions.
- **Q14. What are the deployment's TPM, RPM, latency and pricing?** They size the caps and confirm the cost estimates.
- **Q15. What are the acceptable `repaired`, `truncated` and `latex_escape_suspect` rates, and what happens when one is exceeded?** For example: turn the flag off, or change the prompt.

**Not blocking:**

- **Q16. Does the lesson tool refuse repaired JSON outright, or accept it when every unit validates?** The counters from D10 inform this choice.
- **Q17. Which locales ship in Slice 1?** English and Chinese prompt blocks, plus `i18n:check` strings, or gate the feature off for other languages.
- **Q18. How is an auto-continue preference persisted, if auto-continue returns after Slice 1?**

### Staging

1. **Probes and baselines (before design sign-off):**
   - Capture one loop request (Q2).
   - Probe a strict schema if A remains (Q3).
   - Build the live eval set and record baseline rates (D12, Q13).
   - Spike A against B or C on formula-heavy prompts (Q1).
2. **Behaviour-preserving refactors, each in its own change:**
   - The card-kind registry, Python and web (D4).
   - Split `extractMessageSegments` into per-kind reducers.
   - Bind log context at turn start (M15).
   - Add the chat-to-mastery `.importlinter` contract (D8).
3. **Reader first, with generation off:**
   - The lesson segment renderer as answer-class, and the persistence allowlists.
   - Flatten and dedupe.
   - The Selection Tutor extension: unit anchor, triggers, one nested level, Escape stack and focus.
   - Child-session filtering.
   - The error boundary.
4. **Generation behind the server flag and per-session opt-in:** watch the D10 counters against the Q15 thresholds.
5. **Broad enable**, only after the rollback probe (Q12) passes.
