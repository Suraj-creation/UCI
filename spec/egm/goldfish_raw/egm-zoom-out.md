## BRAINSTORM report: Skeptical Architect (YAGNI / reuse). Dimension: Contrarian / YAGNI & Code Minimization

All paths are under `C:/Users/Govin/Desktop/deeptutor/DeepTutor`. I read only code and specs. I read no `.env` file, nothing under `data/`, and no key files.

### Headline finding (Blocker for the concept as written)

The concept says there is "no existing quote / ask about selection feature". That is wrong. DeepTutor already ships a "Little Tutor" / Selection Tutor, which covers journey steps 3 (partly) and 4, and half of step 5.

- Selecting text inside any assistant message in `/chat` shows a floating button. The handler is `handleMessagesSelection` at `web/features/chat/components/ChatWorkspace.tsx:1664-1731` (wired at line 2536 via `onMouseUp`). It requires the selection to sit inside one `[data-chat-message-id]` element and sets `selectionTutorPrompt`.
- `openSelectionTutor` (lines 1733-1747) calls `viewerPanelRef.current?.openSelectionTutorTab(...)`. That is defined at `web/components/chat/home/SessionViewerPanel.tsx:478-535`.
- The tab is a side-panel tab of kind `selection-tutor`. It renders `QuizFollowupTabBody` (`SessionViewerPanel.tsx:758-762`). That component is a full chat thread plus composer running the `chat` capability (`web/components/quiz/QuizFollowupTabBody.tsx:1-15`).
- The tab is keyed by hash(parentSessionId, sourceMessageId, selectedText) (`web/lib/selection-tutor.ts:32-44`). Re-selecting the same passage reuses the tab.
- Backend: the context is `selection_tutor_context` (`deeptutor/services/session/_turn_runtime_shared.py:1165-1194`). `_resolve_selection_tutor_context` (1290-1336) re-reads the source message from the parent session and rejects the selection if it is not grounded in that message's text. LaTeX is handled: the frontend rewrites KaTeX back to TeX (`selection-tutor.ts:91-139`) and the backend has `_latex_selection_is_grounded`.
- The tutor runs as a child session. `request_preparer.py:656-692` writes `parent_session_id` and `session_kind: "selection_tutor"`. It is isolated: no memory, no learning journal, no task board, and `allowed_builtin_tools=[]` (`deeptutor/services/session/turns/executor.py:501, 577, 908, 926`). It never touches the parent thread. The source passage is a per-turn system context and is not copied into history (`executor.py:533-536`).
- The backend allows arbitrary ancestry depth. `validate_parent_assignment` (`deeptutor/services/session/organization.py:29-56`) only rejects cycles. So a child session of a child session is already legal server-side.

What this existing feature does not do:
- No unit or term identity. It anchors on a message id plus a verbatim text span, not on a server-assigned unit id.
- No action menu. It has one button, "Little Tutor".
- No keyboard or touch path. It uses `onMouseUp` only (UNVERIFIED for touch; I did not test it). No hover affordance.
- No nesting UI. `QuizFollowupTabBody` has no selection handler (no `getSelection` in it; the only `getSelection` uses in `web/` are `ChatWorkspace.tsx`, `web/components/reading/*`).
- No breadcrumb or "Return to lesson" control.
- No pacing, no Continue, no stretches.

### Primary question: what must exist, and what can existing code cover

**1. Selection tutor (above).** It covers roughly 60-70% of steps 3-5 as a mechanism: the anchored side surface, grounding, isolation, persistence as a child session, and no writes to the main thread. The concept's "new exploration thread store" is not needed. Slice 1 should extend this feature, not replace it.

**2. Reading-mode `readingSelection`** (`ChatMessageList.tsx:1889-1902`, state at `ChatStateAdapter.tsx:312, 1787-1823, 3012`). This is a quote-with-locator chip on the user message. It is a display and persistence pattern for quoted spans, not a mechanism for splitting an answer into units. It covers about 10% (a way to show "asked about: X" on a user turn). I would not copy it. The selection tutor does not put anything in the main thread, so no chip is needed.

**3. `ask_user` and `mastery_question` segments** (`web/components/chat/home/AskUserOptions.tsx:250-313, 461, 506-561`). `extractMessageSegments` already builds typed segments from tool events, with draft previews and resolution state. This is the correct seam for a new segment kind (the concept is right here). It covers about 70% of the Strategy A rendering plumbing, but only if units really come from a tool call. `AskUserDraftEmitter` exists (`deeptutor/agents/loop/ask_user_drafts.py:102`). A terminator tool whose content becomes the final answer exists (`agent_loop.py:196-203, 822-829`; `pipeline.py:1643-1672`).

**4. Partner-consultation panel** (`ConsultationTabBody.tsx:111-143`, `getPartnerConsultationSession` in `web/lib/partners-api.ts`). Wrong mechanism. It renders `PartnerChat` for a partner agent and group discussion, keyed by `partner_id` and `session_key`. It has no anchor to a message or span, and it is not a child session with a parent. Reject it as the storage pattern (concept item: "candidate for storing exploration threads"). The selection tutor is the correct precedent, and it is the one that already exists.

**5. Guided Learning / `mastery_path`** (`deeptutor/capabilities/mastery/`, `spec/backend/capabilities-mastery.md`). It is an objective / outline / study / review state machine with gated assessment. Its tools are `mastery_quiz`, `mastery_grade`, `mastery_build`, `mastery_prepare_lesson` and others (`mode.py:71-81`; the spec lists 17 mastery tools plus rag, read_source and ask_user). It already runs inside a chat as a workspace mode (`executor.py:553-557` uses `WORKSPACE_MODE_MASTERY`). It already pauses the lesson on a posed question and records "explained" separately from "assessed" (`MasteryNoteExplainedTool`). It is not a good base for "explorable paced explanation". It requires an agreed outline and a persisted path, and it owns learner-state authority. It covers pacing by question only (about 15% of the pacing idea), and none of the unit or exploration idea. This supports the concept's "must not duplicate mastery_path". It also means the lesson mode must stay a separate, lightweight thing and must not write mastery state.

**6. Existing pacing / "continue".** I found nothing in `AskUserOptions.tsx` and found no `present_lesson`, `lesson_stretch` or similar anywhere in `deeptutor/` (grep found zero files). Pacing today is only: the turn ends, or the loop halts on an unresolved `ask_user` (`agent_loop.py:795-801`). So "Continue" can be an ordinary user message ("continue") sent through the normal start-turn path. Nothing in the stack needs a new engine.

### Which parts of Slice 1 are speculative and can be cut

Ordered by how safely they can go:

1. **Auto-continue setting** (Major, cut). It needs hold conditions (selection, focus, open exploration), a settings schema, and an ordering race with cancellation. The journey (steps 6-7) is fully shown with manual Continue. Defer it.
2. **Model-marked checkpoints inside a stretch** (Major, cut). Stretch boundaries already are the pause. A stretch with a question as its last unit is the checkpoint. This removes an entire marker contract that the 4.1-mini model would have to emit correctly.
3. **Eight-action menu** (Major, cut to 2-3). Each action is a canned prompt prefix sent to the selection tutor. Ship "Explain this", "Simpler" and "Ask a question" (free text), or just one "Explore" button plus the composer. The other actions (intuition, deeper, example, visual, prerequisites) are copy variations. "Visual" has no backing capability in a no-tool child session (`allowed_builtin_tools=[]`, `executor.py:926`), so it cannot work as written.
4. **Nesting beyond one level** (Nit to Major, cut for Slice 1). The backend already permits depth, but the UI is the new work: breadcrumbs, Back, and a per-level tab key. Step 5 says "one level deeper then back". Keep exactly one nested level (see "Smallest Slice 1" below) or cut it and keep the existing single level. I would keep one level because the backend cost is zero.
5. **Adaptation-from-exploration summary** (Major, partly cut). Carrying summaries of what was explored needs server-side reads of child sessions and a summarisation step. The cheapest working version: Continue sends one fixed line plus a list of the explored term strings, taken from the browser's own record of tabs opened. No LLM summarisation. Defer anything beyond that.
6. **Learner-model inferences** ("provisional"). Cut. No stored learner labels in Slice 1.
7. **Hover affordances for every eligible term** (Nit). Keep the key-term underline only if the term matching is cheap; otherwise use text selection alone, which already works.

### Unit strategy: which is the smallest change

My ranking, smallest to largest:

- **C (smallest): units = top-level Markdown blocks of the ordinary answer, parsed on the client.** Headings, paragraphs, list items, display math blocks and fenced blocks each become a unit. A client-side pass over the Markdown AST, keyed by block index within a message. No tool call, no prompt contract, no JSON-in-LaTeX hazard, no truncation hazard, and graceful degradation is automatic because the answer is plain Markdown. Weakness: ids are positional (message id + block index), which is stable for a finished, persisted message but not during streaming. It also does not mark "kind" (worked example vs. distinction) or key terms. I did not find an existing block-level wrapper in `MarkdownRenderer` (UNVERIFIED; my grep of that file failed with a tool error), so the wrapper is new work.
- **B: validated inline markup.** Smaller than A on the server and works on any model, but the prompt is the only enforcement, and `gpt-4.1-mini` drifting on markup is the main failure case. Needs a parser plus a fallback path.
- **A (largest): `present_lesson_stretch` tool.** It needs: a new tool and schema, prompt rules for when to call it, a new segment kind, partial-JSON streaming, a terminator wiring, and LaTeX-in-JSON handling. It also makes the model's tool choice the lesson-versus-direct switch, which is the riskiest property for the direct-answer regression requirement (step 9) on a small model. Both A and B demand a prompt change, which touches the "must not break direct answers" constraint.

Recommendation: C for Slice 1. Add B-style optional markers later only if block-level units turn out too coarse. The concept's own hard constraint says "prioritise reliable unit identification and graceful degradation over any one model capability". C is the only option where "degradation" is the default state rather than an error path. A is justified only if stable semantic unit kinds (derivation step, worked example) are a Slice 1 requirement. The journey (step 2) lists kinds, but the journey can be shown with headings and paragraphs plus the existing "continue" turn.

Caveat on C: key terms and unit kinds are lost. Step 3 says "eligible terms ... without turning every word into a button". With C, terms are found by text selection only. That is exactly what the existing feature does. It is an acceptable reduction for Slice 1, but the owner should decide whether "discoverable key terms" is a hard requirement.

### Lessons in home chat vs. extending Guided Learning

Lessons belong in home chat. Mastery is a gated, state-owning mode that needs an outline, and "teach me how LLMs work" does not fit that (`mode.py:122-139`: study cannot start without an outline). Extending Guided Learning would be larger, not smaller, and it would couple the lesson UX to the mastery state authority that the concept says must not be duplicated. The one point worth holding: if a learner is in a mastery conversation, the selection tutor already runs there too (it is chat-wide), so the exploration UX carries over for free. Do not build lessons inside `mastery_path`.

### Smallest Slice 1 that still shows the journey

1. Prompt-only: when the learner asks for a deep explanation, the chat answers with a first stretch of ordinary Markdown ending in a check question or "ready to continue?". Nothing new in the tool surface. (Prompt file: `deeptutor/agents/chat/prompts/en/agentic_chat.yaml`; the existing mentions of teaching are at lines 11, 65, 101.) Direct-answer protection: write the regression prompt set first, as the concept says.
2. Client: split assistant Markdown into blocks, wrap each in an element carrying `data-unit-id={messageId}:{blockIndex}`. Extend `handleMessagesSelection` (`ChatWorkspace.tsx:1664`) to include the unit id, and add a keyboard path (focusable block plus a key to open the tutor) and a tap path. Everything else stays: `openSelectionTutorTab`, the grounding check, the child session, the isolation.
3. Nesting: add the same selection handler inside `QuizFollowupTabBody` so the child thread can open a grandchild tab. `parent_session_id` would be the child's session id. The backend already accepts this (`organization.py:29-56`). Add a Back affordance as the tab bar already provides tabs. Breadcrumbs can be deferred.
4. Continue: a button below the last block that sends the normal "continue" turn. The existing flow supplies generation, cancel, replay and persistence.
5. Adaptation: Continue appends the list of explored terms (browser-held) to the continue message. No server summary.

Open, outside my ownership, which the synthesizer should weigh: if the owner insists on semantic units (kind, key terms, server-assigned ids, strict schema), that is Strategy A or B, and then my "smallest" ranking no longer holds.

### (a) Concept claims checked against code

- "A follow-up becomes a normal turn appended to the main thread": CORRECT for the plain chat composer. WRONG as a general statement, because the selection tutor already routes selection-based follow-ups to a child session (`ChatWorkspace.tsx:1733-1747`; `request_preparer.py:641-692`).
- "No existing quote / ask-about-selection feature" (my reading of the goldfish context; the concept implies it): WRONG. See the headline finding.
- "`ask_user` and `mastery_question` already render as typed message segments": CORRECT, `AskUserOptions.tsx:274, 287, 461, 522, 561`.
- "`AskUserDraftEmitter` already previews tool arguments while they stream": CORRECT that the class exists, `deeptutor/agents/loop/ask_user_drafts.py:102`. I did not read its contents. Whether it generalises to another tool is UNVERIFIED.
- "`LoopOutcome` already allows a terminator tool's content to be the turn's final answer": CORRECT, `agent_loop.py:196-203, 822-829`; `pipeline.py:1643-1672`.
- "`messages.parent_message_id` implements edit-branching only": NOT CHECKED. Not needed. Note the selection tutor does not use it; it uses `preferences.parent_session_id` plus `session_kind` (`request_preparer.py:686-692`; `web/lib/session-api.ts:122, 420`).
- "Converters forward a tool's `strict` flag": CORRECT, `deeptutor/services/llm/provider_core/openai_responses/converters.py:132-136`. The note there says it is left out when unset.
- "`response_format` passes through unchanged on the Azure Responses path": UNVERIFIED. I found `response_format` handling only in `openai_compat_provider.py:1044-1049, 1203-1208` and `anthropic_provider.py`, which is not the Azure path. I did not read `azure_openai_provider.py` or `adapt_chat_kwargs_to_responses`.
- "Mastery is Guided Learning, a separate capability to avoid duplicating": CORRECT. `capabilities-mastery.md`; `mode.py:71-81, 122-139`.
- "Partner-consultation pattern is a candidate for storing exploration threads": WRONG as a fit. `ConsultationTabBody.tsx:111-143` is partner-agent chat keyed by `partner_id`/`session_key`, with no message or span anchor.
- "Side panel is the existing place for an exploration surface": CORRECT, `SessionViewerPanel.tsx:758-762` (selection-tutor tab).

### (b) Alternatives weighed

- **Build the lesson as a new capability or new chat engine:** Reject. The concept itself forbids it, and the existing loop does everything needed.
- **Extend Guided Learning (`mastery_path`):** Reject. Requires an outline and mastery state authority (`mode.py:134-138`); wrong shape for freeform teaching.
- **Reuse partner-consultation sessions for exploration:** Reject. No anchor, wrong ownership model.
- **Strategy A (teaching tool call):** Defer. Revisit only if block-level units prove too coarse. It adds the most failure modes (tool misfire against the direct-answer requirement, JSON/LaTeX escaping, truncation).
- **Strategy B (inline markup):** Defer as the upgrade path from C. Smaller than A on infrastructure, prompt-enforced only.
- **Strategy C (Markdown blocks):** Recommended for Slice 1.
- **Whole-lesson-in-one-call:** Reject. Agree with the concept (cannot adapt, exceeds output limit).
- **Server-side summary of exploration for adaptation:** Defer. Browser-held list of explored terms is enough for Slice 1.
- **Auto-continue:** Defer.
- **Stacked windows for nested exploration:** Reject, agree with the concept. Use tabs, which exist.

### (c) Open questions that block a formal design

1. Is semantic unit identity (kind, key terms, server-assigned stable ids) a Slice 1 requirement, or are block-level units enough to show the journey? This decides A/B versus C.
2. Is the existing Selection Tutor session lifecycle acceptable for exploration threads (child session, persisted, listed in history)? `web/components/space/ChatHistorySection.tsx:170` filters `selection_tutor` sessions out of the "chat" filter, so they are already treated as a distinct kind. The owner should confirm that reuse, rather than a new session kind, is wanted.
3. Does the existing selection button work on touch and keyboard? `onMouseUp` only (`ChatWorkspace.tsx:2536`); UNVERIFIED on touch. If not, step 3's "first-class touch and keyboard" is new work in the existing handler.
4. After a reload, does the selection-tutor tab recover its thread? In `QuizFollowupTabBody.tsx:91-124`, hydration only runs when `followupSessionId` is set, and `openSelectionTutorTab` passes `followupSessionId: null` (`SessionViewerPanel.tsx:503`). The child session exists on the server, but the tab may not re-attach. UNVERIFIED end to end. Step 6/7 ("return to the lesson at the same place") depends on this.
5. Whether the owner wants the lesson-versus-direct decision made by the existing model prompt (cheap, prompt-only) or by a separate router or tool. The concept says no second router. The prompt-only version still needs the regression set for step 9, and `gpt-4.1-mini` behaviour on it is unmeasured.
6. Whether the Azure Responses path accepts a tool `strict` schema end to end (only the converter is verified). This only matters if Strategy A is chosen.

Severity summary: Blocker 1 (the concept's central premise misses the existing selection tutor). Major 4 (cuts: auto-continue, in-stretch checkpoints, eight-action menu, adaptation summary; Strategy A as the default). Nit 2 (hover affordance on every term; positional unit ids for streaming messages).
