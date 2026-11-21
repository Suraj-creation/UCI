## Long-Term Maintainability Brainstorm: Explorable, paced lessons (Slice 1)

Reviewer: Structural Goldfish, BRAINSTORM mode. Read-only. Root: `C:/Users/Govin/Desktop/deeptutor/DeepTutor`.

Scope note: I read the persona, `execution_instructions.md` and the `.importlinter`, `web/.dependency-cruiser.cjs` and `spec/README.md` files. I listed but did not read `resources/document_standards/*`; they are document-audit standards and this is not a document audit. I did not read `.env` files, `data/` or key files. I did not read the PocketBase store or the Partner consultation backend (see UNVERIFIED items). The line numbers cited below are from this repo, not the plugin directory.

### Verdict

The core hypothesis is sound: lessons as normal turns on the existing loop, with the model's tool choice as the lesson-versus-direct switch. Three things are wrong or missing.

1. The concept's list of "linked conversation" precedents is missing the best one. A **Selection Tutor** ("Little Tutor") already exists. It is a child session anchored to a message and a selected span, shown in the side panel. Reuse it. Do not build exploration threads on partner consultation.
2. A new card kind is not one new segment kind. Card kinds are hard-coded in at least six places across Python persistence and the web layout. These are lockstep edits, and they fail silently on reload if any one is missed.
3. The pacing state in the concept has no owner. The prose says "no second lesson-state authority", but pacing state has to live somewhere, and the design must say where.

---

### Findings

**F1. Selection Tutor is an unlisted fourth linked-conversation concept, and the right one to extend. (Major, positive and risk)**
- Evidence:
  - `web/lib/selection-tutor.ts:4-10` defines `SelectionTutorContext` with `selectedText`, `parentSessionId`, `sourceMessageId`, `sourceMessageText` and `sourceMessageRole`.
  - `web/lib/selection-tutor.ts:32-44` builds a deterministic tab key from the session, the message and the text.
  - `deeptutor/services/session/turns/request_preparer.py:641-692` validates the selection server-side. It checks that the parent session exists, that the session is not its own parent, and that the workspace is inherited. It then stores `parent_session_id` and `session_kind: "selection_tutor"` in the session preferences.
  - `deeptutor/services/session/_turn_runtime_shared.py:1290-1329` plus the `_selection_is_grounded` helpers at 1272-1287 prove the quoted span occurs in the authoritative stored message (`source_message_text` is re-read from the store).
  - `web/components/chat/home/SessionViewerPanel.tsx:165-170` and 194-197 give it a `selection-tutor` tab kind in the same panel the concept targets.
  - `spec/backend/api-sessions.md:68` shows `session_kind` is a `Literal['chat','selection_tutor','immersive_reading']`.
- Risk: the concept proposes anchoring "to (message, unit, quoted span)". That is the Selection Tutor schema plus one field (`unit_id`). Building exploration threads on partner consultation, or a new session type, would give DeepTutor four overlapping "thread off a message" mechanisms. Those are Selection Tutor, partner consultation, quiz follow-up (`quiz-followup` tab, `SessionViewerPanel.tsx:159-164`) and edit-branching.
- Requirement: exploration threads must be a child session with a `parent_session_id` link, built on the Selection Tutor path. This is the preferred option. It needs only `unit_id` and a nesting/breadcrumb field added to the anchor. Writing a new session kind or a new store is a Blocker unless the design shows why Selection Tutor cannot be extended. The design must also say what "one level deeper" means in storage: a child of the child session (`parent_session_id` chain), or a flat list with a depth field. `validate_parent_assignment` (imported at `request_preparer.py:660`) may constrain nesting depth. I did not read it, so that is UNVERIFIED.

**F2. Partner consultation is the wrong storage candidate. (Major)**
- Evidence:
  - `web/lib/partners-api.ts:750-754` shows consultation lookup is by `(chatSessionId, partnerName)`. Its comment calls it a resolver for "older saved consultations which did not yet carry native session IDs".
  - `web/components/chat/home/ConsultationTabBody.tsx:111-151` shows consultation bodies, including a `LegacyPartnerConsultation` path.
  - `spec/README.md:101` says Partner persistence uses JSONL `PartnerSessionStore` and "is not the interactive session store's durable application admission/journal protocol".
  - `spec/README.md:11` says Partner and IM paths do not inherit all admission, idempotency or replay properties.
- Risk: reusing it puts exploration on a second persistence stack, with a legacy-resolution branch, no replay or journal guarantees, and a consultation lifecycle tied to a named partner. UNVERIFIED: its exact lifecycle in `deeptutor/services/partners`. My grep for "consult" under that directory found no matches, and I did not read the `subagent/partner*.py` files.
- Requirement: reject for exploration storage. Reuse of partner consultation is allowed only for its UI shell, if at all.

**F3. Adding a lesson card means a lockstep edit across at least six sites; one miss makes the card vanish on reload. (Blocker for the design, solvable)**

Sites that enumerate card kinds today (`ask_user`, `mastery_question`):
- `deeptutor/services/session/event_preview.py:36` (`_CARD_METADATA_KEYS`) and 39-48 (`_carries_card`). A card not named here is dropped from the bounded reload preview. The comment at lines 31-35 says so.
- `deeptutor/services/session/sqlite_store.py:2619-2625` (hard-coded `json_extract` SQL for `$.ask_user` and `$.mastery_question`) and the `_ask_user_events_sync` filter near 2689.
- `deeptutor/services/session/ask_user_trace.py` (`select_ask_user_events`, used at `sqlite_store.py:2851,2884`) and `filter_ask_user_events` in `pocketbase_store.py:1219`. I did not read either file; they filter by ask_user names.
- `deeptutor/services/session/_turn_runtime_shared.py:282-305` (`_stamp_content_offset`). It anchors only `ask_user_resolved` and `TOOL_CALL` events. A lesson card relies on `assistant_content_offset` placement for reload layout.
- `web/components/chat/home/AskUserOptions.tsx:271-301` (the `MessageSegment` union), plus `producesCard` (770-783), `leadingTraceEvents` (794-807) and the main loop (419-638).
- `web/features/chat/messages/ChatMessageList.tsx`, with `kind` branches at 225-233, 293-313, 420-441 and 930-939.
- The generated turn protocol contract in `web/contracts/generated/turn-protocol.ts` is also touched by `selection-tutor`. I did not check whether lesson cards add wire fields; if they do, `npm run contracts:check` is in the lockstep set.

Contract-in-lockstep list for one `present_lesson_stretch` card:
1. Python tool schema (arguments JSON schema).
2. Prompt guidance in `deeptutor/agents/chat/prompts/en/agentic_chat.yaml` **and** `prompts/zh/agentic_chat.yaml`. Two languages exist, and `chat_agent.yaml` exists in both as well.
3. Server-side validation and ID assignment.
4. Persistence shape: the `tool_metadata.<key>` name, the preview key list, the SQL filters, the PocketBase filter, and the PocketBase store variant.
5. TypeScript segment type, normaliser and extractor.
6. Layout branches in `ChatMessageList.tsx` and the card renderer.
7. Specs under `spec/backend` and `spec/web`, because `AGENT.md` requires them updated in the same change.

Requirement: one card-kind registry on each side, so adding a kind is one declaration rather than six greps. Python side: a single tuple of card metadata keys, used by `event_preview.py`, the SQL builder and the trace filters. Web side: a registry mapping segment kind to `producesCard`, `isPendingCard` and `isAnswerBlock`. Do this refactor first and keep it behaviour-preserving, in its own change, before lessons use it.

**F4. The segment pipeline is already at its limit. (Major)**
- Evidence: `extractMessageSegments` in `AskUserOptions.tsx:313-680` is one function of about 370 lines. It holds 4 segment kinds (`text`, `ask_user`, `mastery_question`, `trace`) and 7 pieces of mutable bookkeeping (`answerOffsets`, `byToolCall`, `seenAskUserCards`, `draftsByCall`, `anonymousDraftIdx`, `pendingTextIdx`, `pendingTraceIdx`). It has separate live-turn and settled-turn layout paths (`layOutAnswerContent`, 697-726). It has an offset-snapping heuristic with an 8-character window (734-760). It has a streaming-only drop rule for unfinished previews (652-664). Only 22 test cases cover it (`web/tests/ask-user-segments.test.ts`). `ChatMessageList.tsx:401-455` has `buildMessageBlocks`, which already special-cases Mastery (`isMastery`, `preserveTeachingBefore`).
- Risk: a lesson card adds draft-preview handling, because unit-by-unit reveal copies the ask_user draft path. It adds the answer-versus-process boundary. A trailing lesson card must count as "answer" and must not fold into the process block; `ChatMessageList.tsx:949-964` documents that this boundary is structural. It also adds reload layout from a persisted string. The AskUserOptions.tsx file name is already wrong for what it holds.
- Requirement: do not add a fifth interleaved branch into this function. Make the lesson body a text-segment replacement: the segment layer emits one `lesson_stretch` segment holding a validated payload, with no streaming-draft path in Slice 1 (see F9). Split the extractor into per-kind reducers before adding it. Add golden tests (live versus settled versus reloaded) for the lesson kind first.

**F5. Stored message shape: two truths for one answer. (Major)**
- Evidence: a terminator tool's `content` becomes the turn's final text and persisted message content (`agent_loop.py:822-829`, and `_emit_terminator_final_response` at `pipeline.py:1643-1672`, which forwards the tool metadata under `tool_metadata`). `_resolve_selection_tutor_context` (`_turn_runtime_shared.py:1322`) validates quoted spans against `message.content`.
- Risk: if the tool's content is JSON, every non-web consumer sees JSON. These are CLI, IM channels, Partner JSONL, cron, memory summarisation and conversation history sent back to the model. Selection Tutor grounding would fail. If content is Markdown and the units live in `tool_metadata`, there are two representations that can drift. The `_selection_is_grounded` helper already pays this cost for KaTeX versus source.
- Requirement: the persisted message `content` stays the canonical readable Markdown, byte-for-byte what a plain chat would have stored. Units are an annotation over it (unit ID, character span, kind, terms). The segment pipeline's fallback (Markdown with no annotations) is then also the persisted truth. This honours the concept's graceful-degradation constraint and keeps CLI/IM/memory working. The units payload must be derived from the Markdown, or validated against it, server-side at one point. Pick one writer.

**F6. Pacing state has no owner; the concept promises none and describes three. (Major)**
- Evidence: `ChatMessageList.tsx` holds `readingSelection`, per the brief. `SessionViewerPanel.tsx:288` keeps tabs in `useState`. `SessionViewerPanel.tsx:352` wipes tabs on session change, so a reload loses exploration state. Mastery keeps its mode as session state with an explicit REST endpoint (`mode.py:12-16`, 131-133).
- Risk: pacing is: paused or not, checkpoint index, auto-continue hold, and exploration summary. If these live in React state, a reload or second tab shows a different lesson position than the server's turn history. If the server owns them, then every hold (text selected, focus in a unit) becomes a round trip, which is wrong for something driven by hover and focus. The exploration summary is the dangerous one. It is carried into the next stretch's prompt, so the server needs a trustworthy copy. Client-written summary text injected into a prompt is also a prompt-injection path.
- Requirement: split it by who needs it. Derived server-side from persisted data: lesson identity, stretch ordinal, which units exist, exploration summary (computed from child-session messages at Continue time, never sent by the browser). Client-only and ephemeral: auto-continue holds (selection, focus, hover). The auto-continue setting is a user preference, so persisted via the existing preferences path. Nothing in Slice 1 may exist in both places. Require a written state table (field, owner, lifetime, how it survives reload) before design.

**F7. Overlap with Guided Learning / `mastery_path` is real. (Major)**
- Evidence: `deeptutor/capabilities/mastery/mode.py:1-38` is a mutable per-session mode state machine (outline, study, review), enforced at call time. `loop.py:3-4`: "A posed question ends its turn" through `final_text_override`. `loop.py:330` uses `_end_turn_on_card`. `loop.py:194` has `_announces_an_unposed_question`, a regex-style heuristic that patches model drift. `mastery_note_explained` exists in `TOOL_MODES` (`mode.py:80`). `ChatMessageList.tsx:392-426` already preserves teaching text before a mastery question outside the fold.
- Risk: a "stretch" that ends in a question is nearly what a mastery study turn is. Two systems will each own "teaching text, then a pause, then a question". Likely drift: the learner-model signal ("struggled with a prerequisite") will be wanted in both, and the concept's rule that "one basic question must not label a learner a beginner" needs one implementation.
- Requirement: lessons in Slice 1 write nothing to mastery state and read nothing from it. A lesson turn must never carry `mastery_mode` metadata. State in the design where an eventual handoff would go (exploration summary to mastery objective), and mark it out of scope. Reject any lesson-specific learner-level field in Slice 1. Do not add any "mastery_*" call from the lesson code path.

**F8. Chat capability and loop gain lesson-specific branches. (Major)**
- Evidence: `agent_loop.py` is about 1950 lines and already special-cases `ask_user` by tool name at 1238-1251 (`AskUserDraftEmitter`), 1627-1631 (`settle`) and 1644-1670 (forced `tool_choice == "ask_user"` fallback). `pipeline.py` has about 20 `ask_user` and mastery references, including `_notify_pause_hooks` and mastery nav gating at 785-827. The chat system prompt (`en/agentic_chat.yaml:80-122`) says "the final answer is the round that calls no tools" and "Before you call a tool, say what you are about to do".
- Risk: that second sentence conflicts with a presentation tool. The model would write a preamble sentence, then call `present_lesson_stretch`, and the preamble would appear above the lesson as ordinary prose. If the terminator content must be the entire answer, the preamble is a duplicate or leftover. Every future change to the final-answer rule (`_finalize_finish`, `continue_truncated`, `finish_empty_nudge`, `empty_final_response`) must now consider a second way for a turn to end. The `continue_truncated` path assumes the cut-off text is prose to continue; a cut-off tool call is a different failure (`notices.tool_call_truncated`, `en/agentic_chat.yaml:171`, only warns).
- Requirement: the lesson tool is a normal registered tool using the existing `terminate_turn` flag (`core/tool_protocol.py:178-200`, `tool_dispatch.py:929-935`). `agent_loop.py` and `pipeline.py` must gain zero lesson-named branches. If the draft-preview feature is wanted, generalise `AskUserDraftEmitter` to a tool-name-keyed emitter registry first, or drop streaming previews from Slice 1 (see F9). Prompt text for lessons lives in a separate prompt block, mounted only when the tool is mounted. The shared `general`, `runtime_policy` and `loop.system` text is not edited.

**F9. Streaming per-unit reveal duplicates ask_user's draft machinery. (Major)**
- Evidence: the concept says "a unit is shown only after its JSON object is complete" and cites `AskUserDraftEmitter`. That emitter (`deeptutor/agents/loop/ask_user_drafts.py`) has throttling by character gain and time (line 16 and the constant at 58), previews that must be replaced by the dispatched result (line 176-191), and a frontend `draftsByCall` / `anonymousDraftIdx` machine (`AskUserOptions.tsx:340-343, 533-574`).
- Risk: a lesson-unit draft emitter would need a partial-JSON parser that finds complete array elements in an unfinished tool argument string, with LaTeX backslash escaping inside JSON strings. Every future model or provider change that alters how tool-argument deltas arrive (a provider that sends no call id, or sends arguments in one chunk) must be re-tested against it.
- Requirement: Slice 1 reveals the stretch whole when its tool call completes, using the settled path only. Per-unit streaming is a Slice 2 candidate, and only if a reusable emitter exists by then.

**F10. Model and prompt drift on `gpt-4.1-mini`. (Major)**
- Evidence: `deeptutor/services/llm/provider_core/openai_responses/converters.py:132-136` forwards a tool's `strict` only if explicitly set. I read nothing proving strict-mode schemas work for this deployment (UNVERIFIED). The brief states no JSON-schema output is wired on the Azure path and that `response_format` may be passed through wrongly. I grepped `provider_core`: `response_format` handling exists in `openai_compat_provider.py` (error-retry at 1044-1049 and 1203-1208) but no match in the Azure/Responses provider. That means a `json_object` caller may fail there, or not, UNVERIFIED and not probed. Anyone designing around structured output on Azure must probe it first.
- Risk: lesson-versus-direct routing becomes whatever the small model decides, tuned by prompt wording. A model swap changes that behaviour silently. The mastery capability shows the cost: `loop.py:194` exists because a model announced a question without posing it. Expect the same class of heuristic patches here.
- Requirement:
  - The tool schema must be minimal and flat, with few required fields. Make `strict` an explicit, tested choice. Do not depend on `strict: true` without a probe on the actual Azure deployment.
  - A versioned `schema_version` field on the stored payload.
  - An eval set (not unit tests) of at least direct-answer prompts, lesson prompts and borderline prompts, run against the live deployment on every prompt or model change, with a recorded pass-rate threshold. The concept's "direct-answer regression set written before any routing change" is right; also pin the borderline cases.
  - No prompt wording may be fixed by editing shared prompt blocks; fix it in the lesson block.

**F11. Layering rules the feature would strain. (Nit to Major)**
- `.importlinter` only forbids `core` importing upward and runtime, services, knowledge, learning, multi_user, capabilities and agents importing `api`, and `app` importing `api`. Nothing stops `agents/chat` importing from `capabilities/mastery` or the reverse. The overlap in F7 is therefore unprotected by tooling. Requirement: lesson code must not import from `deeptutor.capabilities.mastery`. Add a forbidden-import contract for it, since the tool does not enforce this today.
- `core-purity`: unit schema and ID types, if shared between server and the stream, belong in `deeptutor/core` as pure values only. Validation logic with store access belongs in `services`.
- `web/.dependency-cruiser.cjs` forbids `features/*/(model|store|transport)` importing `components`, `app` or `context`. The segment types and `extractMessageSegments` live in `components/chat/home/AskUserOptions.tsx`, but they are consumed by `features/chat/messages/ChatMessageList.tsx`, a feature-to-components import that is allowed (only model/store/transport are barred). A lesson-pacing store must therefore live in `features/chat/store/` and cannot import the card components. It must receive anything it needs by props or events. `lib/` cannot import `components/`, so the segment types should move to `lib/` or `features/chat/model/` when the registry refactor in F3 happens. Reading `readingSelection` precedent in `ChatMessageList.tsx` shows UI-held state is the current habit; resist copying it for pacing.
- `no-circular` applies: a lesson module importing `AskUserOptions.tsx`, which imports card components, which import the message list, is a likely cycle.

**F12. Linked-conversation concepts: keep the three distinct in code and names. (Major)**
- Evidence: `sqlite_store.py:314,498-524` shows `messages.parent_message_id` is the edit-branch tree, with a branch picker API (`PUT /api/sessions/{id}/branch-selection`). The Selection Tutor uses `parent_session_id` as a session preference (`request_preparer.py:686-691`). Consultation uses a `chat_session_id` plus `partner_name` query.
- Risk: same word, "parent", with different meanings. A developer who greps `parent` will conflate them. Exploration threads must never write to `messages.parent_message_id`, and "Continue" must not be implemented as an edit-branch sibling.
- Requirement: exploration anchors use their own field names (`lesson_unit_anchor`), never `parent_message_id`. Edit-branching of a lesson turn (the user edits the lesson request) must have a defined result: does it orphan the exploration children? State this before design. Also state what happens to exploration child sessions when a stretch message is deleted, regenerated or branched.

**F13. Test burden that must stay green. (Major)**

Minimum permanent regression set:
- The 22-case `web/tests/ask-user-segments.test.ts`, plus new lesson cases for live, settled and reloaded layouts, malformed units, unmatched terms, a cut-off tool call and a missing annotation.
- `event_preview` bounded-preview tests with a lesson card at the byte and event caps (`MAX_TRACE_PREVIEW_BYTES = 128 KiB`, `event_preview.py:15`). A stretch with many units and long LaTeX could push a card out of the preview when ranked against others. I did not read the existing tests for this.
- SQLite and PocketBase parity: the card must survive reload on both stores (F3).
- Cancellation mid-stretch, replay after reconnect, and the persisted terminal state for a terminator tool turn.
- Direct-answer regression prompts (fact, calculation, translation, code), run as a live eval (F10).
- Selection Tutor grounding against the lesson message content (F5), including KaTeX/LaTeX selections.
- Accessibility: keyboard and touch paths for selection and focus. The concept calls them first-class; they need Playwright coverage in `web/tests`, not unit tests alone (UNVERIFIED which e2e project would host them).
- Auto-continue hold rules (selection, focus, open exploration) as a pure-function state-machine test.
- Contract checks: `npm run contracts:check`, `npm run architecture:check`, `npm run i18n:check` (every new UI string needs all locales), and `python scripts/check_architecture.py`.

---

### Mandatory decoupling requirements

1. **One owner for the unit contract.** A single versioned schema (Python, in `deeptutor/core` as pure values), with the TypeScript types generated or contract-checked from it. The prompt, tool schema and validator must reference the same field names; add a test that fails if they diverge.
2. **Message `content` stays readable Markdown.** Units are annotations over it. Missing or invalid annotations degrade to the plain message with no migration or special case (F5).
3. **Card-kind registry first, in its own behaviour-preserving change** (F3, F4), covering `event_preview.py`, the SQL filters, the trace filters and the web `MessageSegment` handling.
4. **Zero lesson-named branches in `agent_loop.py`, `pipeline.py` and shared prompt blocks** (F8). The tool uses `terminate_turn`. Lesson prompt guidance is its own block.
5. **No streaming preview path in Slice 1** (F9).
6. **Exploration = Selection Tutor child session plus `unit_id`**, validated server-side with the existing grounding check. No new session store, no new `session_kind` unless a written justification exists (F1, F2).
7. **Pacing state table with a single owner per field** (F6). The exploration summary is computed server-side from persisted child messages.
8. **Lessons neither read nor write mastery state**, with an import-linter forbidden contract (F7, F11).
9. **No reuse of `parent_message_id`** for any lesson concept (F12).
10. **Model drift guard:** versioned `schema_version`, a live eval set with a threshold, and a probe of `strict` and structured output on the actual Azure deployment before design commits to them (F10).
11. **Bilingual prompts:** every lesson prompt string exists in `en` and `zh`, or the feature is explicitly gated off for languages without it.
12. **Spec updated in the same change** (`AGENT.md` rule): `spec/backend/agents-chat.md`, `agents-loop.md`, `capabilities-mastery.md` if touched, `api-sessions.md`, `spec/web/components-chat-home.md`, `features-chat.md`.

---

### (a) Concept claims checked in code

| Claim | Result | Evidence |
|---|---|---|
| `extractMessageSegments` and `MessageSegment` live in `AskUserOptions.tsx` | Correct | `AskUserOptions.tsx:271-301, 313` |
| `ask_user` and `mastery_question` already render as typed segments | Correct | `AskUserOptions.tsx:272-291` |
| `AskUserDraftEmitter` previews tool arguments while they stream | Correct, and ask_user-specific | `agent_loop.py:1238-1251`, `ask_user_drafts.py:103` |
| `LoopOutcome` allows a terminator tool's content to be the final answer | Correct | `agent_loop.py:196-203, 822-829`; `tool_dispatch.py:929-935`; `pipeline.py:1643-1672` |
| `messages.parent_message_id` is edit-branching only | Correct | `sqlite_store.py:314, 498-524, 2114-2145` |
| Partner consultation is a candidate for storing exploration threads | Wrong choice; unverified lifecycle, separate JSONL store | `partners-api.ts:750-754`; `spec/README.md:101`; no `consult` match under `deeptutor/services/partners` |
| Chat side panel exists for anchored threads | Correct, and it already hosts anchored threads (Selection Tutor, quiz follow-up) | `SessionViewerPanel.tsx:155-184` |
| "Server assigns stable unit IDs" has a precedent | Partial: Selection Tutor uses a client FNV hash of the quoted text (`selection-tutor.ts:32-44`), not server IDs; keyed on display text, which is what the concept rejects | `selection-tutor.ts:32-44` |
| Existing selection-anchored mechanism | Missing from the concept | `request_preparer.py:641-692` |
| `converters.py` forwards `strict` | Correct, only when explicitly set | `converters.py:132-136` |
| `response_format` passthrough on the Azure path is unproven | Not probed; matches in `provider_core` are in `openai_compat_provider.py` only | grep of `provider_core` |
| Final answer is the tool-less round | Correct, in the prompt | `en/agentic_chat.yaml:97-100` |
| Two prompt languages must change | Correct | `prompts/en` and `prompts/zh` both hold `agentic_chat.yaml` and `chat_agent.yaml` |
| Guided Learning has its own mode state, pacing and question card | Correct | `mastery/mode.py:1-60`, `mastery/loop.py:3-4, 330` |
| Layering rules constrain the feature | Only partly: `.importlinter` has three contracts and none touches chat-versus-mastery | `.importlinter:1-37` |

### (b) Alternatives weighed

- **Strategy B, inline markup in Markdown, as the primary path: defer.** It is the cheaper fallback and works with any model, but only the prompt enforces it, and a parser for markup inside Markdown fights the Markdown renderer (and KaTeX, and the `snapToLineStart` offset logic). It is worth keeping as the degradation path only. The strategy A fallback (plain Markdown) already covers it.
- **Whole lesson in one call: reject** (agree with the concept). It cannot adapt and exceeds output limits.
- **Server-side unit segmentation by a deterministic splitter (paragraph and sentence boundaries, plus model-supplied terms), with no tool call: weigh seriously, lean accept for Slice 1.** The reply stays an ordinary chat answer, `content` is unchanged, unit IDs derive from character spans, and the direct-answer switch is a cheap pre-turn decision. It removes the tool, the JSON escaping, the cut-off failure mode, the loop changes and the card-kind registry work. It loses model-labelled kinds (worked example, formula, question) and the per-unit "key terms". Those could come from a light structured footer or a second small call. This is the lowest-maintenance route; the design should justify any choice that costs more.
- **Reuse partner consultation for exploration: reject** (F2).
- **New exploration session kind and store: reject** unless Selection Tutor cannot carry the anchor (F1).
- **Client-owned pacing state: defer.** Acceptable for ephemeral holds only (F6).
- **Fold lessons into mastery paths: reject for Slice 1,** because it couples the lesson to learner-model state before the contract exists (F7). Revisit at handoff.
- **Per-unit streaming: defer to Slice 2** (F9).
- **A second intent router: reject** (agree with the concept). But the live eval in F10 is the cost of not having one.

### (c) Open questions that block a formal design

1. Can a Selection Tutor child session carry a `unit_id` and nest to several levels? What does `validate_parent_assignment` (`deeptutor/services/session/organization.py`, imported at `request_preparer.py:660`, not read) allow for depth and cycles? Is `session_kind` extended, or is a field added to the selection context?
2. Which writer owns unit spans: the model (tool arguments) or the server (deterministic splitter)? This decides whether a tool call is needed at all.
3. Does `strict` function-calling work on the `gpt-4.1-mini` Azure deployment through the Responses path? (probe required; I did not run one)
4. What does a lesson turn store as `content` and what appears to CLI, IM, Partner, cron and memory consumers? (F5)
5. Where does the exploration summary come from, who computes it, and how is it bounded and sanitised before entering the next stretch's prompt?
6. What happens to exploration child sessions when the stretch message is edited (branch), regenerated, deleted or the session is archived?
7. Does the lesson-versus-direct decision also apply to Partner, IM and cron turns that share the same chat capability, or only the home chat? If the tool is mounted generally, those surfaces see it too (the chat capability is shared per `spec/README.md:7,101`; UNVERIFIED how mounting is gated per surface).
8. Which locales ship with Slice 1 (en and zh prompt blocks, and `i18n:check` strings)?
9. Is the `PocketBase` session store in scope for lesson reload parity, or is SQLite the only supported store for the feature?
10. How does the auto-continue preference persist, and is it per user, per workspace or per session?
