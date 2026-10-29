DESIGN CRITIC REPORT. Mode: BRAINSTORM. Role: Cost & Architecture. Read-only. I did not read any `.env`, `data/` or key file. All paths are under `C:/Users/Govin/Desktop/deeptutor/DeepTutor/`.

# 0. Headline

1. **The home-chat agent loop does not use the Azure Responses path.** The concept's premise about `converters.py` and strict forwarding does not apply to the loop. I read this from code only (UNVERIFIED at runtime), so confirm it with one logged request.
   - `deeptutor/runtime/agentic/client.py:144-182`: the Azure provider spec has backend `azure_openai`.
   - `deeptutor/services/provider_registry.py:88-90, 703-711`: `wire_api_for_provider` returns "auto" for any provider that is not `openai_compat`, so the `wire_api == "responses"` branch at `client.py:147` is skipped.
   - `client.py:361-366, 393-394`: there is no native adapter for `azure_openai`.
   - `client.py:175-181`: the loop therefore builds `AsyncAzureOpenAI(...)` and calls `chat.completions.create` (Chat Completions, with `api_version`).
   - `AzureOpenAIProvider` (the Responses code) is reached only through `deeptutor/services/llm/provider_factory.py:96-99`, the services-layer `complete()` path.
2. **A tool call cut off at the token limit is dispatched with repaired, partial arguments.** It is not dropped. See B3.
3. **`strict` is never set by any tool today.** `ToolDefinition.to_openai_schema` has no `strict` field (`deeptutor/core/tool_protocol.py:93-125`). A grep of `deeptutor/**/*.py` finds `strict` only at `converters.py:132-136`.
4. **LaTeX inside JSON string arguments can be silently corrupted, and strict schemas do not prevent it.** See B4.

# 1. Token and cost estimates

## Assumptions

- Tokenizer rule of thumb: about 4 characters per token for prose, about 3 for Markdown with LaTeX.
- A stretch is 6 units of about 250 tokens of unit text each.
- The default tool set is 8-15 enabled tools at about 180 tokens each. I did not count the real tool list.
- Optional blocks (memory, learning_journal, learner_profile, skills, sources) cost 0-1,500 tokens.
- Output budget: `capabilities.chat.responding.max_tokens` defaults to 8000 (`deeptutor/services/config/loader.py:287-294`; read at `deeptutor/agents/loop/pipeline.py:289-291`; `loop_max_tokens` at `pipeline.py:387-395`). It applies to every loop round. The user's `agents.yaml` may override it, and I did not read it.
- Temperature is 0.2 and `max_rounds` is 8 (`pipeline.py:106, 282, 285`).

## (1) One lesson stretch

| Item | Tokens |
|---|---|
| Static system prompt: general, runtime_context, runtime_policy, `loop.system` (about 3,000 characters, `agentic_chat.yaml:82-122`), tool_call_policy, language directive | about 1,250 |
| New lesson playbook block (when to teach vs answer, unit kinds, escaping rule, checkpoint rule) | 400-600 |
| Optional runtime blocks | 0-1,500 |
| Existing tool schemas | 1,500-2,700 |
| New `present_lesson_stretch` schema (units array, kind enum, text, key_terms, checkpoint flag, description) | 400-500 |
| **Input, stretch 1** | **about 4.5-6.5k, call it 5.5k** |
| Output: narration before the tool call (`agentic_chat.yaml:90-95` asks for it), 40-80 | |
| Output: arguments, 6 units x about 250 text plus about 50 JSON overhead per unit, plus about 10-15% for doubled backslashes | about 2.0k, range 1.6-3.5k |

- One stretch fits the 8000 output cap even at the 3.5k worst case. The cap is hit only on a runaway or repeating generation.
- Input grows about 1.8-2.5k per prior stretch, because history carries the prior stretch.
  - Stretch 5 costs about 13.5k input.
  - Stretch 10 costs about 24k input.
  - A 10-stretch lesson costs about 145k input and 20k output (about 55k fixed plus about 90k history).
- This holds only if history stores the rendered Markdown and not the escaped JSON arguments.
- If `present_lesson_stretch` is not a terminator tool, the loop runs a second round to write a closing answer. That adds the full input again, about 8k or more, plus output per stretch. It must be a terminator (see B6 and Q5).
- If the model calls `rag` or another tool first, each extra round re-sends the full input (`max_rounds` 8).
- **Tax on every chat turn, including direct-answer turns.** The playbook and the new schema add about 0.8-1.1k input (about +15-20%), and the new tool is exposed to the model on every turn (see B2).

## (2) One exploration turn

Assume a separate session with a smaller exploration system prompt (about 600 tokens), the anchor (unit text plus quoted span, about 300), a lesson digest (about 500), and the user action or question (about 30).

| Case | Input | Output |
|---|---|---|
| Depth 1, no tools | about 1.5k | 150-400 (cap it) |
| Depth 1, full chat tool set | about 4k | 150-400 |
| Depth 3, passing the ancestor chain: 3 anchors (about 250 each) plus 2 ancestor answers clipped to about 300 each | +about 1.3k, so about 2.8k (no tools) to about 5.3k (full tools) | 150-400 |

- Pass only the anchor chain plus each ancestor's clipped final answer. Do not pass full ancestor transcripts. If the full transcripts are replayed, depth-3 input is roughly 6-9k.
- Within one breadcrumb node, back-and-forth history grows normally.

## (3) Continue turn with an exploration summary

- Input equals a normal stretch-N input plus a summary of 100-250 tokens. Cap it at about 300.
- **Who produces the summary.** I recommend deterministic server-side templating, which costs zero extra model calls. It would list anchors visited, actions chosen (for example "asked for prerequisites of X twice"), the learner's own typed questions clipped to about 200 characters, and the first sentence of each exploration answer.
- An LLM-written summary would cost one extra call per Continue after exploring, about 1-4k input and 150 output, roughly 30% on top of a stretch. I would defer it.
- The summary must report behavior, not diagnoses. A template cannot overstate learner state, which satisfies the "provisional learner-model" constraint.

## Whole-lesson order of magnitude

- 10 stretches plus about 15 explorations costs about 190k input and 25k output.
- If the deployment pricing is the usual one, UNVERIFIED and from memory (about $0.40 per million input, $1.60 per million output), that is about $0.12 per full lesson uncached.
- Prefix caching might cut input cost. The system prompt is deliberately byte-stable (`deeptutor/agents/loop/prompt_blocks.py:195-197`). Cache discount on Azure for this deployment is UNVERIFIED.

## Latency

- A 2k-token stretch takes roughly 20-30 s at gpt-4.1-mini speeds (UNVERIFIED).
- A terminator tool's `content` is emitted as one CONTENT event only after dispatch (`agent_loop.py:822-829`; `pipeline.py:1643-1671`). Without a unit-aware streaming preview (B5), a stretch appears all at once after 20-30 s. That is worse than today's streamed text.

# 2. Findings

## B1. Wrong wire assumption (Major)
- **Dimension:** Cost, Quota & Token Economics.
- **Risk:** The loop uses Azure Chat Completions via `AsyncAzureOpenAI` (see headline). Consequences:
  - Tool dicts go to `chat.completions` unchanged.
  - The token parameter is `max_tokens`. `uses_max_completion_tokens` (`deeptutor/services/llm/config.py:283-329`) does not match `gpt-4.1`.
  - Tool-argument streaming uses the native `ToolCallAccumulator` (`deeptutor/runtime/agentic/tool_call_stream.py:35-105`).
  - `api_version` must be set, because `AsyncAzureOpenAI` needs it.
  - The `response_format` and `text.format` doubt in `adapt_chat_kwargs_to_responses` (`converters.py:177-204`) is irrelevant to the loop.
- **Latent Responses-path defect.** `AzureOpenAIProvider.chat_stream` (`azure_openai_provider.py:189-232`) does not declare `on_tool_args_delta`. The probe at `client.py:467-483` checks the signature, so live tool-argument previews would silently not work if the loop ever moved to Responses. It is a roughly 3-line fix, but not needed now.
- **Mitigation requirement:** Before design, capture one real loop request and record wire, `api_version`, token parameter, and tool payload. Write the design against Chat Completions. Treat the Responses path as out of scope for Slice 1.

## B2. Strict JSON schema (Major)
- **Dimension:** Cost, Quota & Token Economics.
- **Risk.**
  - `strict` is forwarded only in `converters.py:132-136`, and nothing sets it. The Chat Completions loop path has no strict plumbing at all.
  - To use strict function calling, the design must add:
    - a `strict` field to `ToolDefinition`;
    - all properties required, with optional ones made nullable (`ToolParameter.nullable` exists, `tool_protocol.py:37-41`);
    - `additionalProperties: false` at every nested object (`pipeline.py:1086` sets it at the top level only);
    - only the JSON-Schema keywords strict mode accepts (`ToolParameter.min_items`/`max_items` may be rejected);
    - `parallel_tool_calls=false`, because Structured Outputs are documented as incompatible with parallel calls and `MAX_PARALLEL_TOOL_CALLS` is 15 (`deeptutor/runtime/agentic/tool_dispatch.py:53`).
  - Whether this deployment and `api_version` support Structured Outputs for gpt-4.1-mini is UNVERIFIED. It needs a live probe.
  - **Blast radius.** If the provider rejects the schema, `is_tool_schema_unsupported` triggers the fallback at `agent_loop.py:1842-1861`, which retries the whole turn WITHOUT ANY TOOLS. One bad strict schema degrades every chat turn to prose, not just lessons.
  - Strict does not prevent B3 or B4.
- **Mitigation requirement:**
  - Probe the real schema against the deployment before any code work.
  - Add a startup or test-time schema probe.
  - Decide between mounting the tool on every turn (about 450 tokens per turn plus the blast radius above) and mounting it via the deferred tool loader (`load_tools` / `extended_tools` block, `prompt_blocks.py:189-190`), which costs one extra round per lesson start.

## B3. Truncated tool call (Major)
- **Dimension:** Cost, Quota & Token Economics.
- **Risk.**
  - On `finish_reason == length` with tool calls present, the loop only emits a warning notice (`agent_loop.py:728-749`).
  - It then dispatches the call (`agent_loop.py:763-784`). The Responses parser repairs the truncated JSON with `json_repair` and returns a plausible but short object, logging only a warning (`parsing.py:200-268`).
  - The tool therefore cannot tell that the last unit was cut mid-sentence.
  - The text-continuation branch (`agent_loop.py:538-625`) does not apply to tool calls, so there is no retry.
  - On the Responses stream only, a cut-off call might never get `output_item.done`, in which case it would be dropped entirely (`parsing.py:607-637` appends calls only on done). UNVERIFIED whether Azure emits done for incomplete items.
- **Mitigation requirement:**
  - Put a required final sentinel as the LAST schema property, for example `"complete": true`. The handler rejects any call without it.
  - Cap stretch size in the schema description and playbook (at most 6 units, about 1.5k tokens). The 8000 cap then leaves about 2x headroom.
  - On a rejected or truncated stretch, retry once with a "shorter, 3 units" instruction, or degrade to plain Markdown.
  - Do not render a unit unless its closing brace and the sentinel were seen.

## B4. LaTeX backslashes in JSON strings (Major)
- **Dimension:** Cost, Quota & Token Economics.
- **Risk.**
  - Valid JSON escapes `\f \b \t \n \r` silently turn `\frac`, `\beta`, `\theta`/`\times`/`\tau`, `\nabla`/`\nu`, and `\rho`/`\right` into control characters plus broken words.
  - The result parses cleanly under `json.loads` and `json_repair`, and passes strict schema validation.
  - A math-heavy "LLMs from zero to deep" lesson will hit this constantly.
  - Doubled backslashes also cost about 10-15% extra output tokens.
- **Mitigation requirement:**
  - Add a server-side sanitizer on parsed unit text: detect `\x08`, `\x0c`, `\r`, and `\t` or `\n` followed by LaTeX-command-like letters, and repair or reject them.
  - Include a few worked escaping examples in the tool description.
  - Add a test set of formula-heavy units.
  - This hazard is a real argument for the delimited-markup strategy B (see section 4).

## B5. Streaming units as they complete (Major)
- **Dimension:** Cost, Quota & Token Economics.
- **Risk.**
  - Streaming is required, not optional (see Latency above).
  - `AskUserDraftEmitter` is wired in the loop (`agent_loop.py:1242-1251`, skipped when `defer_visible_output`), but it is hard-coded to `ask_user` (`deeptutor/agents/loop/ask_user_drafts.py:124`).
  - It re-publishes the whole rendered payload on every throttled growth step (`ask_user_drafts.py:131-160`). Per-unit events must be incremental, otherwise they are O(n^2) bytes in the durable journal.
  - A lesson emitter needs a string-aware bracket-depth scanner for complete unit objects. Calling `json_repair` on every delta is O(n^2).
  - Unit IDs must be deterministic so the preview units and the final terminator CONTENT (`agent_loop.py:822-829`) deduplicate, for example `{turn_id}:{call_id}:{index}`.
  - Whether preview `progress` events are replayed and persisted is UNVERIFIED. I did not read the journal path (`deeptutor/runtime/coordination/journal.py`).
  - A unit must not render until its object is complete and its key terms are matched.
- **Mitigation requirement:** A lesson-specific emitter that emits one event per completed unit with a stable ID. Define replay and persistence behavior for these events. Persist the rendered unit list or Markdown, not raw partial JSON.

## B6. Is the tool a terminator? Pause design (Major)
- **Dimension:** Cost, Quota & Token Economics.
- **Risk.**
  - Chat's `loop.system` says a tool-less round ends the loop (`agentic_chat.yaml:97-99`).
  - If `present_lesson_stretch` is not a terminator, every stretch pays a second full-input round (see section 1).
  - A terminator returns `LoopOutcome(completed=True)` with `content` as the final answer (`agent_loop.py:822-829`). That fits.
  - But `final_text` is then whatever the tool puts in `content`. Make it compact rendered Markdown so history stays small.
- **Mitigation requirement:** Terminator semantics, with `content` set to the rendered Markdown of the stretch.

## B7. Concurrency of exploration vs the main turn (Blocker for the same-session design)
- **Dimension:** Cost, Quota & Token Economics.
- **Risk.**
  - Exactly one active turn per session. Active statuses are `queued`, `running`, `waiting_input`.
  - It is enforced by a SELECT plus a partial unique index, raising `ActiveTurnConflict` (`deeptutor/services/session/sqlite_store.py:129, 1506-1521, 1545-1548`; the same guard is in `pocketbase_store.py:1270-1283`).
  - There is a per-session coordinator lease (`deeptutor/services/session/turns/request_preparer.py:733-742`).
  - `TurnApplicationService.start_turn` re-raises the conflict (`deeptutor/app/service.py:148-162`).
  - An exploration turn in the main session while a stretch is running, or parked at `waiting_input`, is rejected.
  - If checkpoint pauses are built on the `ask_user`-style pause (`agent_loop.py:789-801`), the main session stays "active" for the whole pause. That also drags in the lifecycle reclaim logic that already had bugs (`deeptutor/services/session/turns/lifecycle.py:202-215`, issues #1297 and #1359).
  - I found no cross-session lock in `turn_runtime.py` (only a module-level registry lock at line 39). `turn_engine.py` has none. So separate sessions run concurrently.
  - The partner "consultation" machinery is in-memory dicts in `deeptutor/services/partner_groups/manager.py:135-137` (`_consultations`, `_live_turns`). I did not verify `getPartnerConsultationSession`. It looks like group-discussion plumbing and a poor fit for durable exploration threads.
- **Mitigation requirement:**
  - Exploration threads are separate sessions linked by metadata (parent session, message, unit ID, quoted span, depth). Use the existing `session_kind` preference precedent (`request_preparer.py:716-731`) and filter them from the sidebar session list.
  - Pauses are stretch boundaries (turn ends `done`), with in-stretch checkpoints as a client-side reveal only. They are not `waiting_input`.
  - Never write exploration turns to the main session's messages.

## B8. Quota and abuse risk (Major)
- **Dimension:** Cost, Quota & Token Economics.
- **Risk.**
  - I found no per-user or per-session LLM rate limit in `deeptutor/runtime`, `deeptutor/services/session`, `deeptutor/multi_user`, or `deeptutor/api`. A grep for max-concurrent/limit/quota patterns found only an isolated-worker semaphore and `max_concurrent_files` in knowledge ingestion.
  - The only throttle is 429 key rotation when `api_key` is a list (`client.py:185-205`) and the loop's provider retry delays.
  - Five exposures:
    1. Auto-continue is an unbounded cost loop if a learner leaves a tab open. Each stretch is about 5-25k input.
    2. A learner clicking explain/simpler/example/visual in quick succession starts parallel exploration sessions. Each action is its own turn, for example 4 x 3k input in seconds.
    3. Depth is unbounded without a limit.
    4. Roughly 8 concurrent mid-lesson learners is about 130k TPM at one stretch per minute each (my assumption). The Azure deployment's TPM and RPM are not in code and are UNVERIFIED.
    5. Every exploration turn may also trigger memory or learning-journal updates, which is extra spend. I did not check this.
- **Mitigation requirement:**
  - Cap auto-continue to N stretches without learner interaction (suggest 2-3), and require the tab to be visible.
  - Allow one in-flight exploration turn per lesson; a new action supersedes or cancels the previous one.
  - Cap depth (3-4) and explorations per lesson per hour, enforced server-side.
  - Read the deployment's TPM and RPM, then size for concurrent learners.
  - Exclude exploration turns from memory and journal writes unless the learner asks.

## B9. False-positive and false-negative tool calls at temperature 0.2 (Major)
- **Dimension:** Cost, Quota & Token Economics.
- **Risk.**
  - Using the model's own tool choice as the lesson-vs-direct switch means any misfire has two costs. A false positive turns a direct answer into a 2k-token lesson. A false negative returns a plain Markdown blob, which breaks the feature.
  - gpt-4.1-mini discrimination quality for this is UNVERIFIED. The regression set exists only as a plan.
- **Mitigation requirement:** Build both a direct-answer set and a lesson-intent set. Measure precision and recall against the real deployment before design is locked. Include ambiguous prompts such as "explain X" with no depth cue.

## B10. History size (Nit to Major)
- **Dimension:** Cost, Quota & Token Economics.
- **Risk.** Gpt-4.1-mini's window is 1,047,576 (`deeptutor/services/llm/context_window.py:91`), so the window is not a constraint. Cost is. The context guard (`pipeline.py:1674-1722`, ratio 0.9) snips only `role=tool` messages. How `context_builder` compacts a long run of assistant messages is UNVERIFIED.
- **Mitigation requirement:** Store rendered Markdown plus compact unit metadata in history. Set a history budget for lesson sessions, with summarization of old stretches (deterministic) after N stretches.

# 3. Concept claims checked in code

| # | Claim | Verdict | Evidence |
|---|---|---|---|
| a | Final answer is the loop round with no tool calls and streams as CONTENT | Correct | `agentic_chat.yaml:97-99`; `agent_loop.py:1296-1298` |
| b | `LoopOutcome` allows a terminator tool's content to be the final answer | Correct, with a caveat: emitted whole after dispatch, not streamed | `agent_loop.py:822-829`; `pipeline.py:1643-1671` |
| c | `AskUserDraftEmitter` already previews tool arguments while streaming | Partly correct. Works on the Chat Completions loop path but is hard-coded to `ask_user`. Not wired for the Responses provider | `ask_user_drafts.py:124`; `agent_loop.py:1242-1251`; `azure_openai_provider.py:189-232`; `client.py:467-483` |
| d | The Azure path is the Responses API | Wrong for the loop. True only for services-layer `complete()` | `client.py:144-182`; `provider_registry.py:88-90, 703-711`; `provider_factory.py:96-99` |
| e | `converters.py` forwards `strict` | Correct, but dead for this loop and no tool sets it | `converters.py:132-136`; `tool_protocol.py:93-125` |
| f | `adapt_chat_kwargs_to_responses` passes `response_format` through unchanged | Correct (pass-through); not probed; not relevant to the loop | `converters.py:191-204` |
| g | A tool call cut off at the limit loses the stretch | Wrong, and worse than stated: the call is dispatched with repaired partial arguments plus only a warning | `agent_loop.py:728-776`; `parsing.py:254-262` |
| h | Max output tokens for chat | 8000 default, user-overridable, applied per round | `loader.py:287-294`; `pipeline.py:289-291, 387-395` |
| i | `max_tokens` vs `max_completion_tokens` for gpt-4.1-mini | `max_tokens` on the loop path | `services/llm/config.py:283-329` |
| j | Whole lesson in one call exceeds one answer's output limit | Roughly right: 8000 holds about 3-4 stretches. Hard model ceiling for gpt-4.1-mini is about 32k (UNVERIFIED). Adaptation is the stronger reason | |
| k | One active turn per session | Correct | `sqlite_store.py:1506-1521` |
| l | Partner consultation sessions can store exploration threads | UNVERIFIED and likely poor fit: in-memory, per-group | `partner_groups/manager.py:135-137` |
| m | `mastery_question` and `ask_user` already render as typed message segments | Correct (segment kinds) | `web/components/chat/home/AskUserOptions.tsx:272-301` |
| n | Direct-answer path should be unaffected | Not guaranteed: the tool schema and playbook ride on every turn | See B2 and B9 |

# 4. Alternatives

| Alternative | Verdict | Reason |
|---|---|---|
| Strategy A (strict tool call), as proposed | Defer pending a spike | Two unsolved hazards (B3, B4) and needs a new emitter (B5) |
| Strategy B (validated inline markup in the normal Markdown stream, for example fenced `:::unit` blocks) | Treat as co-baseline, not just a fallback | CONTENT deltas already stream; LaTeX is written natively; unparsed markup degrades to readable Markdown. Costs: enforced only by the prompt, and the lesson-vs-direct switch needs a signal. The parser splits on block boundaries on the client or server. Spike both on about 20 formula-heavy prompts and compare |
| Mount the tool via the deferred loader (`load_tools`) | Defer | Removes the per-turn tax and the blast radius, but adds one round (about 5k input) per lesson start |
| Separate intent-classifier call per turn | Reject | An extra call on every turn (about 1.5k in) plus latency. The concept already rejects a second router |
| LLM-written exploration summary | Reject for Slice 1 | Extra call per Continue. A deterministic summary suffices |
| Whole lesson in one call | Reject | Agree with the concept |
| Speculative prefetch of the next stretch | Defer | Cuts latency but wastes tokens when exploration changes the plan |
| Exploration as normal turns in the main session | Reject | `ActiveTurnConflict` (B7) and history pollution |
| Reuse partner consultation storage | Defer | Needs lifecycle verification (claim l) |
| Responses API / `text.format` JSON-schema output on Azure | Defer | Not on the loop path. Additional rewiring for no Slice 1 gain |

# 5. Open questions that block a formal design

1. Does the live home chat use Chat Completions via `AsyncAzureOpenAI`, as the code reading says? Capture one real request: wire, `api_version`, token parameter.
2. Does this deployment and `api_version` accept `strict: true` function schemas with `parallel_tool_calls=false` for the real nested schema?
3. What are the deployment's TPM, RPM and region latency? What is the real pricing?
4. Stretch granularity target: units per stretch, tokens per stretch, and whether a stretch may call other tools (such as `rag`) first.
5. Is `present_lesson_stretch` a terminator, and what exactly is its `content` (rendered Markdown vs JSON)?
6. Pause model: stretch-boundary only, or any `waiting_input` use? This decides concurrency and lifecycle risk.
7. Where do exploration threads persist: new sessions flagged by `session_kind`, or something else? Retention, sidebar filtering, and whether they write to memory or the learning journal.
8. How does `context_builder` compact repeated stretch messages in history?
9. Are preview `progress` events replayed and persisted by the journal, and at what size?
10. Measured false-positive and false-negative rates of gpt-4.1-mini on tool-vs-direct for the real prompt set.
11. Who owns the auto-continue caps, depth cap and exploration rate limits: server or client?

Relevant files (absolute paths): `C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/runtime/agentic/client.py`, `.../deeptutor/agents/loop/agent_loop.py`, `.../deeptutor/agents/loop/pipeline.py`, `.../deeptutor/agents/loop/ask_user_drafts.py`, `.../deeptutor/services/llm/provider_core/openai_responses/converters.py`, `.../deeptutor/services/llm/provider_core/openai_responses/parsing.py`, `.../deeptutor/services/llm/provider_core/azure_openai_provider.py`, `.../deeptutor/core/tool_protocol.py`, `.../deeptutor/services/session/sqlite_store.py`, `.../deeptutor/services/session/turns/request_preparer.py`, `.../deeptutor/app/service.py`, `.../deeptutor/services/partner_groups/manager.py`.
