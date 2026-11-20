# Explorable, paced lessons in DeepTutor home chat (Slice 1)

*   **Author:** shuva.b@dsetconsulting.com
*   **Status:** Draft
*   **Date:** 2026-10-29
*   **Predecessors:** [concepts brief](concepts_brief_slice1.md) (owner decisions O1–O9), [spike report](spike_report.md)

--------------------------------------------------------------------------------

## How to read this document

Every claim carries one of four labels. A claim without a label is an error in the draft.

| Label | Meaning |
|---|---|
| **[Verified]** | Read in the current code, with a file and line cited. |
| **[Spike]** | Observed in the unit-strategy spike (`spike_report.md`). The spike called the model directly through the chat loop's client. It did not exercise the agent loop, persistence, streaming to the browser, or the Selection Tutor. A spike result is never evidence that the production path works. |
| **[Assumption]** | Believed but not checked. Each assumption names how it will be checked. |
| **[Proposed]** | A design decision in this document. It still needs implementation and tests. |

The spike harness `spec/egm/spike/unit_strategy_spike.py` was written during the brainstorm, before the drafting rule against code in the source tree applied. It is kept unchanged as the evidence behind O9 and `spike_report.md`. It is not product code and nothing imports it.

## Overview

DeepTutor's home chat (`/chat`) answers every request with one agent loop. The answer arrives as streamed text and renders as one Markdown block **[Verified: `deeptutor/agents/loop/agent_loop.py`, `deeptutor/core/stream.py`]**. Nothing inside an answer has its own identity. A learner who wants to know what "parameters" means in the third paragraph must type a new message. That message is appended to the main thread, and the lesson they were reading scrolls away.

This design makes in-depth teaching requests produce a lesson that arrives in **stretches**. Each stretch is one ordinary chat turn whose Markdown is divided, by a deterministic server rule, into **instructional units** with stable identities. The learner can select any unit or any text and explore it in the existing **Selection Tutor** ("Ask Little Tutor") side panel. They can go deeper within a fixed depth limit and return to the exact unit they left. When they press **Continue**, the next stretch is generated with a short, server-built summary of what their exploration showed, so the lesson adapts to them. Requests that need a direct answer stay ordinary chat.

The design extends three existing mechanisms instead of adding parallel ones:
- the chat agent loop and its prompt blocks;
- the message-segment renderer (`extractMessageSegments`);
- the Selection Tutor child sessions.

## The Problem

1. **The learner carries the whole teaching burden.** A correct, complete answer can still fail as teaching. It may introduce several unfamiliar terms without their prerequisites. The learner then has to spot what they did not understand, phrase a follow-up, and keep track of where they were. In the spike, today's prompt answered "Teach me how large language models work, from zero" with one block of about 1,400 output tokens and 98 Markdown blocks **[Spike: baseline L1]**.
2. **Follow-up questions destroy the reading position.** A side question becomes a normal turn in the main thread **[Verified: messages form one active path; `messages.parent_message_id` is used only for edit-branching, `deeptutor/services/session/sqlite_store.py:310-314`]**. The explanation the learner was reading moves out of view, and the lesson's structure is lost in the scroll.
3. **Nothing in an answer can be addressed.** A paragraph, formula or term has no identity that a tool, a link or a later turn could refer to. Explanations therefore cannot be explored, revisited or adapted piece by piece.
4. **The tutor cannot adapt between parts of a lesson.** The whole answer is written in one call, so later parts cannot respond to what the learner struggled with earlier.

What exists today that this design builds on:
- **The Selection Tutor.** It already opens an isolated side-panel chat about selected text from an answer **[Verified: `web/lib/selection-tutor.ts:32-44`, "Ask Little Tutor" in `web/locales/en/app.json:3069`]**. How well it recovers after a reload is not yet verified. This is a critical dependency and is investigated before the Technical Plan.
- **The lesson-stretch prompt rule.** In the spike, one added rule made the configured model give a bounded first stretch for 6 of 6 learning requests. It did not change 6 of 6 direct requests **[Spike: findings 1–2; one run per prompt]**.

## Product invariants

These hold for every stage of this design. A change that breaks one of them is a defect, whatever else it improves.

1. **Coherent teaching.** A lesson moves through connected stretches, from foundations toward technical depth. It is not a pile of disconnected cards or arbitrary fragments.
2. **Exploration without losing place.** The learner can select any meaningful text, open the Selection Tutor, explore further within a depth limit, and return to the exact unit they left.
3. **Real adaptation across turns.** What the learner explored shapes the next stretch, through a bounded summary built on the server. Manual Continue is the only control that advances the lesson.
4. **Reliable identity and recovery.** Unit anchors, tutor threads, breadcrumbs and source references survive reload, cancellation and edit-branching. A reference that can no longer be honoured fails visibly; it is never silently re-attached to other content.
5. **Natural streaming.** The answer streams as readable Markdown through the existing path. Unit structure adds to it and never corrupts it or holds it back.
6. **Ordinary chat stays ordinary.** Direct answers, calculations, translations and code requests never become lessons. The direct-answer evaluation must pass before the lesson behaviour is enabled.
7. **Incremental architecture.** Extend the chat loop, the segment renderer and the Selection Tutor. Do not touch `mastery_path` state and do not add parallel mechanisms without evidence.
8. **Controlled rollout.** A feature flag, visible failure modes, a safe fallback to plain Markdown, and a documented rollback exist before the behaviour is broadly enabled.

## Goals

Each goal has a pass condition that a test or eval can check.

*   **G1. Learning requests become lesson stretches.** On the lesson set of the evaluation suite (see G6), at least 90% of prompts produce a first stretch that ends with a next-stretch line. A stretch is 3–8 units after grouping (see G2) **[Proposed thresholds; spike gave 6/6 stretches, n=6]**.
*   **G2. Units are coherent.**
    - A deterministic grouping rule joins a heading to the block after it and a formula to the sentence that introduces it.
    - Grouping is applied the same way to the same Markdown every time.
    - Across the lesson set, the median stretch has 3–8 units **[Proposed; ungrouped C gave a mean of 18, Spike finding 11]**.
*   **G3. Unit identity is stable across the lifecycle.** For every eval lesson, the IDs and source spans of all settled units are identical:
    - when the stream completes live;
    - after a page reload;
    - after switching edit branches away and back.

    A unit that is still open while streaming is never offered as an exploration anchor.
*   **G4. Explore and return.** From any settled unit, or any text selection inside one, the learner can:
    - open the Selection Tutor in one action by pointer, touch or keyboard;
    - go up to the depth limit (proposed: 3 levels) through a breadcrumb trail;
    - return to the main lesson, which scrolls to the origin unit and moves keyboard focus to it.

    After a full page reload, the tutor thread and its breadcrumb reopen with their messages, and Return still lands on the origin unit.
*   **G5. Continue adapts the next stretch.**
    - Continue starts the next stretch as a normal chat turn.
    - That turn carries a server-built exploration summary with a fixed schema and at most 300 tokens. It is built with no extra model call.
    - The summary lists only learner-evidenced facts: what was explored, questions the learner asked, explanations given, and requests still unresolved. It contains no claims about mastery or confusion.
    - On an eval of scripted explorations, a judge rubric records whether the next stretch addresses the unresolved items. The pass threshold is set from a baseline run without the summary **[Proposed; method detailed in the Technical Plan]**.
*   **G6. Ordinary chat does not regress.**
    - An evaluation suite of lesson, direct and ambiguous prompts exists and has a recorded baseline before any prompt change.
    - On the direct set, 0 prompts become lessons.
    - On the ambiguous set, the lesson rate is at most the recorded baseline rate plus a threshold the owner sets.
    - Whether a suite already exists in the repository is being checked. If it does, it is extended rather than duplicated.
*   **G7. Failure is safe.** If grouping or anchoring fails for a message, it renders exactly as it does today, as plain Markdown, and the failure is recorded with a reason code. No failure in lesson code can blank a message or break the chat page (the lesson renderer sits behind an error boundary).
*   **G8. Streaming latency does not regress.** In the lesson set, the median time to the first visible content is at most today's median time to first token plus 300 ms, measured through the real WebSocket path.

## Non-Goals

*   **Model-chosen unit types** (definition, example, derivation step). These are deferred until an experiment shows they improve learning interactions reliably (O7). The [Spike] showed that Strategy A works mechanically but has a broken completion flag and overly eager lesson routing.
*   **Inline key-term marks written by the model (Strategy B).** Dropped: they were under-marked in 4 of 6 lessons **[Spike finding 10]**. Free text selection is the discovery path in Slice 1.
*   **Auto-continue**, and any pause triggered by hover, focus or selection. Manual Continue only (O4).
*   **Pauses inside a stretch.** A pause would hold the session in its waiting state and block every other turn in the session **[Verified by brief B6: `sqlite_store.py:1506-1521`]**.
*   **Reading or writing `mastery_path` state, learner levels, or any inferred mastery claim.**
*   **A second intent classifier or an extra model call per turn.**
*   **New SQL tables or columns**, unless the Technical Plan's persistence investigation shows existing metadata cannot meet G3.
*   **Partner (IM) and cron surfaces.** These are excluded by default pending evidence about their lifecycle. The Technical Plan records the decision and the evidence.
*   **Nesting beyond the depth limit**, and stacked windows.
*   **Whole-lesson generation in one call.**

## Open Questions

Answered by the foundation investigation, with the answers carried into the Technical Plan:
- Q7a (Selection Tutor recovery): TP0 F1, TP3.2.
- Q8 (source lifecycle): F5, TP3.5, TP9.
- Q5a (identity while streaming): F7, TP2.4.
- Q11 (PocketBase): F10, TP5.
- Q4 and Q6 (streaming boundary, and exploring while streaming): TP2.4.
- Q10 (surfaces): TP4.1, TP5.
- Q12 (summary content): TP4.5.
- Q5 (where units are computed): owner chose Option 2 (TP2.3).

Still open:
*   **Owner decisions OD1–OD8.** Recorded on 2026-10-29 in "Owner decisions" near the end of this document. PR0 and the PR1 test infrastructure are authorised. PR1 product behaviour, PR2 and PR3 still need owner approval.
*   **Activation precision (OD4).** Unknown until E1 runs on held-out prompts. If it stays too low, an explicit "teach me" control goes back to the owner.
*   **G2 range.** In the spike re-run, 24 of 24 stretches fell within 3–6 with grouping v2 and the scope rule (S2). It is still unproven on held-out prompts (E1, A5). The target is kept at 3–8.
*   **Q9 (remaining interaction details).** The final wording of the starter chips and of the anchor-state messages. Settled during implementation with the i18n strings.

## Critical User Journeys (CUJs)

### CUJ 1: A deep lesson starts as a coherent stretch

*   **Given**: The lesson feature is on for the session. The learner has no prior messages.
*   **When**: The learner sends "Teach me how large language models work, from the fundamentals to a deep technical understanding."
*   **Then**:
    - Text starts streaming no later than today's first-token time plus 300 ms.
    - Units become selectable as each one settles.
    - The stretch has 3–8 coherent units and ends with a line saying what comes next.
    - A Continue control appears when the turn finishes.

### CUJ 2: Explore a term, go one level deeper, return

*   **Given**: CUJ 1 has finished.
*   **When**: The learner selects "parameters" in unit 3 and opens the tutor. Inside the tutor's answer they select "weights" and open it. Then they go Back once, then Return to lesson.
*   **Then**:
    - The breadcrumb shows `Lesson › parameters › weights`, then `Lesson › parameters`.
    - Return scrolls the main lesson to unit 3 and moves focus to it.
    - The main thread has no new messages.

### CUJ 3: Return still works after a reload

*   **Given**: CUJ 2 has finished, with a tutor thread open at depth 2.
*   **When**: The learner reloads the page.
*   **Then**:
    - The lesson renders with the same unit IDs.
    - The tutor thread and breadcrumb are restorable with their messages.
    - Return lands on unit 3.

### CUJ 4: Continue adapts the next stretch

*   **Given**: In the tutor, the learner asked "what exactly is a parameter?" and then "is a weight the same thing?".
*   **When**: The learner presses Continue.
*   **Then**:
    - The next stretch arrives as a normal turn.
    - Its request carried a summary of at most 300 tokens recording those two questions as explored items.
    - The stretch builds on the clarified meaning instead of re-explaining "parameter" from scratch.
    - No mastery claim appears.

### CUJ 5: A direct question stays direct

*   **Given**: The lesson feature is on, and a lesson is in progress in the same session.
*   **When**: The learner asks "What is 2 + 2?", "Translate 'good morning' into French" or "Write a Python function that reverses a string".
*   **Then**: Each gets a short, direct answer with no next-stretch line and no Continue control.

### CUJ 6: The source changes under an exploration

*   **Given**: A tutor thread is anchored to unit 3 of a message.
*   **When**: The learner regenerates that message, deletes it, or switches to another edit branch.
*   **Then**:
    - The thread is not attached to the new content.
    - Opening it shows the original quoted text and a clear "source no longer available" state, with its messages still readable.
    - Return to lesson is disabled with an explanation.

### CUJ 7: Cancel mid-stretch, then select during streaming

*   **Given**: A stretch is streaming.
*   **When**: The learner selects text in a settled unit and opens the tutor. Then they cancel the stretch.
*   **Then**:
    - The tutor opens anchored to the settled unit.
    - After the cancel, the units that had settled keep their IDs.
    - The unsettled tail is never offered as an anchor.
    - The tutor thread remains valid.

### CUJ 8: Annotation failure falls back

*   **Given**: Grouping or anchoring throws for a message, for example because of malformed Markdown.
*   **When**: The message renders.
*   **Then**:
    - It renders as plain Markdown, exactly as today.
    - Free selection still opens the tutor, using today's text-only anchor.
    - A reason code is recorded.

--------------------------------------------------------------------------------

## Technical Plan (Architecture)

### TP0. Evidence base

The plan rests on four investigation records. Each one cites file and line, and the Elephant spot-checked the claims marked as such:

- [research/selection_tutor_lifecycle.md](research/selection_tutor_lifecycle.md): how a Selection Tutor thread is created, anchored, reloaded and deleted.
- [research/answer_stream_persistence.md](research/answer_stream_persistence.md): how an answer streams, is stored, reloads, and survives cancel, regenerate and branching.
- [research/scope_surfaces_stores.md](research/scope_surfaces_stores.md): which surfaces share the chat prompt, and PocketBase.
- [spike_report.md](spike_report.md): model behaviour on the configured deployment.

The facts the design depends on most:

| # | Fact | Label |
|---|---|---|
| F1 | Selection Tutor tabs, their threads and the child-session id live only in React memory. A reload gives an empty tab, and the next message creates a second child session, orphaning the first (`SessionViewerPanel.tsx:288, 355-361, 503`; `QuizFollowupTabBody.tsx:91-96`). | [Verified, spot-checked] |
| F2 | A child session is created on the first tutor message. It stores only `parent_session_id`, `session_kind: "selection_tutor"`, course and workspace in `preferences_json`. The source message id and selected text are **not** stored (`request_preparer.py:641-692`). | [Verified] |
| F3 | Every tutor turn re-reads the source message from the parent session and requires the selected text to occur in it, ignoring whitespace. Otherwise it fails with "source message was not found" or "Selected text was not found…" (`_turn_runtime_shared.py:1272-1334`). | [Verified] |
| F4 | Tutor turns run in the child session, so they can run while the parent session streams. They cannot ground on a message that is not yet stored. | [Verified] |
| F5 | Deleting the parent session hard-deletes descendants at any depth (`api/routers/sessions.py:619-651`). Deleting a message does nothing to its tutor threads (`:714`). Regenerate deletes the old assistant row and creates a new id and a new turn id (`request_preparer.py:894-897`). Edit-branching leaves the other branch's rows unchanged. | [Verified] |
| F6 | The stored answer is the streamed text after think-tag cleaning and `.strip()`. Chinese answers additionally get emphasis spacing. The streamed text is not byte-identical to the stored text, and the display text is normalised further (`executor.py:158-163, 1110-1113`; `markdown-display.ts:957-979`). | [Verified, spot-checked] |
| F7 | No persisted message id exists while streaming. `turn_id` is known from the first event. The assistant message id arrives on DONE. A cancelled turn stores its partial text, but the client does not learn its id until it reloads the session. A turn that fails with an exception stores no assistant row. | [Verified] |
| F8 | Message metadata can be written only at insert, on two separate paths: normal and cancel (`executor.py:1100-1109, 1300-1320`). The web client discards assistant metadata on reload apart from two keys (`ChatStateAdapter.tsx:2004-2008`). | [Verified, spot-checked] |
| F9 | Partner/IM, cron, CLI, SDK and web all reach the same chat prompt assembly. Partner and cron set `context.metadata["source"]`; web, CLI and SDK do not. Gated prompt blocks already exist as `LoopExtension.is_active` plus `system_block` (mastery, reading). | [Verified] |
| F10 | PocketBase is an optional, single-user store. It shares child sessions, `preferences_json`, message metadata and the event preview with SQLite. It lacks branch-aware context, submission replay, and the branch-selection route. | [Verified] |
| F11 | No direct-versus-lesson evaluation exists. `tests/services/rag/eval/` is a structural precedent for one. Playwright exists, with a `critical-turns` project (`web/package.json:31`). | [Verified] |
| S1 | The lesson rule alone yields bounded stretches (6 of 6) and no direct-answer regressions (0 of 6), on one run per prompt. | [Spike] |
| S2 | **Grouping v1 is not enough; v2 plus the scope rule meets the target in a small sample.** With TP4.2's scope rule and grouping v2 (TP2.1), 24 of 24 lesson stretches had 3–6 units (median 4). No unit was over 1,200 characters, and no unit joined unrelated concepts on qualitative review. With v1 the same outputs gave a median of 6.5–7, and 6 of 24 were over 8. Original C with v1 gave a median of 9. Sample: 6 prompts × 2 runs, tuned on the same prompts, so E1 must confirm on held-out prompts (spike_report.md, Addendum). | [Spike, re-run] |
| S3 | **The scope rule raised the ambiguous-lesson rate.** It went from 0 of 3 (original C) to 4 of 6 (P1) and 2 of 6 (P2, after a clarification tuned on the same prompts). Direct prompts stayed at 0 of 24. | [Spike, re-run] |

### TP1. Architecture overview

```text
 learner ──► web /chat ─────────────────────────────────────────────────────────┐
   │  lesson_mode (session opt-in)                                               │
   │                                                                             ▼
   │   ┌──────────── WS /ws start_turn ───────────┐                    unit renderer
   │   │ TurnRequest + lesson_mode               │      (splits Markdown → units,
   │   │            + lesson_continue (Continue) │       stable IDs, explore button)
   │   └──────────────────┬──────────────────────┘                        │
   │                      ▼                                               │ select / focus / tap
   │   executor ──► UnifiedContext.metadata.lesson = {mode, summary}      ▼
   │                      │                                    Selection Tutor tab
   │                      ▼                                    (existing, extended:
   │   chat capability ─► AgentLoop ─► prompt blocks           anchor, lookup, hydrate,
   │                      │   + `lesson` LoopExtension block   nesting, breadcrumb)
   │                      ▼                                               │
   │   stored assistant message (Markdown, canonical)                     │ start_turn(child)
   │     + metadata.lesson = {stretch, next_marker}                       ▼
   │                      ▲                              child session (selection_tutor)
   │  Continue ───────────┘  server builds summary   ◄── preferences_json.anchor
   │                         from child sessions          {source_message_id, unit_id, …}
   └──────────────────────────────────────────────────────────────────────────────┘
```

Three properties hold the design together:
1. **The stored Markdown is the only content.** Units are a deterministic reading of it, never a second copy.
2. **The Selection Tutor child session is the only exploration record.** Its anchor is the only link back to the lesson.
3. **The Continue summary is computed from those records at request time.** It is stored once, on the Continue user message, for audit.

### TP2. Content contract: instructional units

#### TP2.1 Splitting and grouping rule [Proposed; measured offline, S2]

Input: the **stored** assistant Markdown (F6). While streaming, the input is the live raw text instead (TP2.4). The splitter never reads display-normalised text.

1. **Blocks.** Split into blocks: fenced code, display maths (`$$…$$` and `\[…\]`), ATX headings, top-level list items, tables, block quotes, and paragraphs. A paragraph is a run of consecutive non-blank lines. A thematic break (`---`) is a separator, not a block. A paragraph made only of bold text, at most 80 characters, optionally ending in `:`, counts as a heading (the model writes `**1. What is a Language Model?**`). A paragraph that *starts* with such a bold line followed by a line break is "heading-led".
2. **R0: next line.** The final non-empty line, if it matches `^(Next|下一步)\s*[:：]`, is always its own unit of kind `next`. It is not explorable and is not counted for G2.
3. **R1: headings.** A heading joins the block that follows it. A heading at the very end stays a unit on its own.
4. **R2: formulas.**
   - **Lead-in.** A display-maths block joins the paragraph before it when that paragraph ends in `:`, `：`, "where", "gives" or "which gives", or is a short connective line (≤ 60 chars: "Then,", "So,", "Thus", "Hence", "Therefore", "This is …", "Rearranging", "Substituting", "We get").
   - **Follow-on.** A paragraph after a display-maths block joins it when it begins with "where", "here,", "in words" or "this means".
   - **zh.** These word lists are localised for zh.
5. **R3: lists.** A run of consecutive list items is one block, cut every 6 items.
6. **R4: standalone units.** Code blocks, tables and block quotes are units on their own.
7. **R6: sections.** A unit that begins at a heading or a heading-led paragraph absorbs the following non-heading blocks, while the whole unit stays within 1,200 characters (Unicode code points). It never absorbs another heading, another heading-led paragraph, or the R0 `next` unit.
8. **R5: no other merging.** Nothing is reordered or rewritten.

**Version and evidence.**
- The rule is a pure function of the text, versioned as `unit_contract: "lu1"`. Any change bumps the version (TP2.6).
- Evidence for v2 (R0, R2 connectives, R6): S2. The 1,200-character cap is the over-grouping guard. A longer worked example splits at its next block, never mid-block.
- Free selection inside a unit stays available for finer exploration.

#### TP2.2 Unit identity [Proposed]

- `unit_id = "{ordinal}-{h8}"`.
  - `ordinal` is the unit's 1-based position.
  - `h8` is the first 8 hex digits of SHA-256 over the unit's source text after normalising: Unicode NFC, `<think>…</think>` removed, **all whitespace removed**.
- Removing whitespace makes the id identical whether it is computed on the live streamed text or on the stored text. That covers `.strip()` and the zh emphasis spacing (F6).
- `unit_hash` is the full SHA-256 of the same normalised text. It is an **integrity check** on the anchored unit: "is this still the text the exploration was about?" It is **not** an identity that carries across messages.
- **Ids are scoped to one message.** An exploration is never moved to another message, whether a regenerated reply, an edit branch or any other message, because its text matches. Relocation happens only inside the **same** message, and only when the saved quote is grounded in exactly one unit (TP3.5).
- Ids are scoped to one message. A full anchor is `(session_id, message_id, unit_contract, unit_id, unit_hash)`. Message ids are opaque strings, because PocketBase uses strings (F10).
- The ordinal is part of the id, so two identical paragraphs in one answer get different ids.

#### TP2.3 Where units are computed — **Owner decision (2026-10-29): Option 2, server writes units at insert**

The owner chose between three defensible options. The table is kept as the record of that choice; the chosen design follows it.

| | Option 1: browser only | Option 2: server writes units at insert | Option 3: server computes units on read |
|---|---|---|---|
| **Mechanism** | One TypeScript splitter runs in the browser, on the live raw text while streaming and on the stored content after reload. The server stores nothing about units. Anchors carry `unit_id`, `unit_hash` and the quote. The server checks only the quote, as today (F3). | A Python splitter runs on the final stored content in the executor, on both the normal and cancel insert paths. It writes `metadata.lesson_units = {v, status, units:[{id, start, end, kind}]}`. The browser renders settled messages from that metadata and uses a TypeScript port only for provisional units while streaming. | A Python splitter runs when messages are served (`GET /sessions/{id}`) and adds `units` to each assistant message in the response. Nothing is stored. The browser uses a TypeScript port while streaming. |
| **Gains** | One implementation. No backend content or metadata change. Works on every existing message. | One authoritative identity for settled messages. The server records failures and unit counts. The server can verify an anchor by id. The Continue summary can quote whole units. | Works on old messages. No stored data, so the contract version can change freely. The server can verify anchors and see failures when serving. |
| **Costs** | The server cannot see grouping failures or unit counts. That needs a client signal, which the brief deferred. Anchor-drift checks happen only in the browser. The summary relies on the stored quote. | Two implementations, so a cross-language fixture test is needed (precedent: `tests/core/test_answer_call_kinds.py`). Writes on two insert paths. Messages created before the feature have no units, so they still need the browser splitter. The client hydrate must copy the key (F8). | Two implementations, plus the fixture test. Every session load runs the splitter (small cost). The session response contract changes for every assistant message. |
| **Fails when** | The browser and any later server-side feature (for example summaries quoting units) disagree on boundaries. | Provisional units while streaming differ from stored units, so the layout visibly shifts at DONE. A bug on the cancel path leaves cancelled stretches without units. | Same layout-shift risk at DONE. A splitter error on the server breaks loading for that message unless it is caught per message. |

**Chosen design (Option 2) [Proposed]:**
- **Server writes.** One Python splitter (`deeptutor/capabilities/lesson/units.py`) runs in the executor on the **final stored content**, after think-tag cleaning, `.strip()` and the zh emphasis repair (F6). It runs on both insert paths: normal and cancel (F8). It writes:

  ```text
  metadata.lesson_units = {
    v: "lu1",
    status: "ok" | "fallback",
    reason: null | "<code>",
    units: [{id, start, end, kind}]   # start/end are character offsets into the stored content
  }
  ```

  It runs for assistant messages in sessions where `lesson_mode` is on, in both the main lesson and its tutor child sessions.
- **The browser port.** A TypeScript port of the same rule (`web/lib/lesson-units.ts`) produces **provisional** units while streaming. It is also the fallback for messages that have no `lesson_units`: messages stored before the feature, or failed turns. A shared fixture set, checked by a cross-language parity test (AT1), keeps the two implementations identical.
- **The server's settled units are authoritative.** The browser's provisional units are reconciled to them under the contract in TP2.6.
- **Settled messages render from metadata.** The client renders settled messages from `lesson_units` spans over the **raw** stored content. Hydration therefore keeps a raw copy alongside the display-normalised text (F6, `ChatStateAdapter.tsx:1993`) and copies `metadata.lesson_units` (F8).
- **Old messages (no `lesson_units`).** The browser port gives them provisional units for display and exploration. Every anchor check still uses the Python splitter: when an anchor on a legacy message is created or checked, the server runs the same splitter on the stored content on demand and compares ids and hashes. Only Python decides whether an anchor is valid. Nothing is written back to the legacy message, because metadata is insert-only (F8).
- **No second copy of lesson text** is stored. `lesson_units` holds only spans, ids, kinds and the status.

#### TP2.4 Streaming lifecycle [Proposed, constrained by F4 and F7]

| State | When | What the learner sees and can do |
|---|---|---|
| `streaming` | Content events are arriving. | Text renders as units as it streams. The last unit is open until a later block starts or the turn ends. Text can be selected, but the explore button shows "Available when this part finishes". An anchored thread cannot open, because the tutor grounds on a **stored** message (F3, F4) and none exists yet (F7). |
| `settled` | DONE has arrived with `assistant_message_id`, and the server's `lesson_units` has been applied (TP2.6). | Every non-`next` unit can be explored. |
| `cancelled` | The learner cancelled. | The partial text is stored server-side with `lesson_units` (cancel insert path, F7 and F8), but the client lacks its id. The client refetches the session's messages after cancelling and applies the stored units (TP2.6). Until the refetch finishes, exploration is disabled. |
| `failed` | The turn failed with an exception. | Nothing is stored (F7). The partial text is shown as it is today and is never explorable. After reload it is gone, as it is today. |
| `fallback` | The splitter throws, or yields 0 units, for a message. | Plain Markdown, exactly as today. Free selection still opens the tutor with today's text-only anchor. A reason code is recorded (TP10). |

Exploring a unit "as it streams" therefore means exploring it **after the turn settles**. That is the only behaviour the current grounding can support safely.

#### TP2.5 Character-span coordinates and rendering [Proposed]

- **Coordinate system.** `start` and `end` are **Unicode code-point offsets** (half-open `[start, end)`) into the assistant message's `content` string exactly as stored and as returned by the REST API.
  - Python `str` indices are code points natively.
  - Not UTF-16 code units, not bytes.
  - No newline normalisation: `\r\n` counts as two code points.
  - No Unicode normalisation of the content: NFC is applied only inside the id hash (TP2.2), never to offsets.
- **Span extent.** A span starts at the unit's first non-whitespace code point and ends after its last non-whitespace code point. Blank lines inside a merged unit (R1, R2, R6) are included. Blank lines between units are not part of any span.
- **Browser conversion.** JavaScript string indices are UTF-16 code units, which differ from code points for astral characters (emoji, mathematical alphanumerics such as 𝑥). `web/lib/lesson-units.ts` exposes `sliceByCodePoints(content, start, end)`. It walks code points once per message and caches the code-point-to-UTF-16 index map. Using `String.prototype.slice` directly on span values is not allowed. Code review enforces this, and test AT15 covers it.
- **Where offsets point.** Offsets index the **raw** stored content, which hydration keeps beside the display-normalised text (F6). They never index display text.
- **Rendering.**
  - Each unit's raw slice is passed to the existing display normaliser and Markdown renderer **on its own**. Display transforms (newline collapsing, HTML escaping, citation links) never feed back into spans or ids.
  - **Fallback triggers.** If the message contains reference-style link definitions, footnote definitions, or HTML blocks that span units, per-unit rendering could change meaning. The server writes `status: "fallback"`, `reason: "cross_unit_refs"` at insert, and the message renders whole as today.
- **Two independent test families.**
  - **AT15: spans.** Astral characters, combining marks, CJK, zh emphasis spacing, CRLF, a leading BOM, `$$` blocks, and empty units. Python and TS must agree on code-point spans, and `sliceByCodePoints` must return the exact Python slice.
  - **AT16: rendering.** For fixtures without cross-unit references, rendering the units one by one and concatenating the visible text equals the whole-message render's visible text. This compares text, not markup. It is tested separately from id matching (AT2).

#### TP2.6 Streamed-to-stored reconciliation contract [Proposed]

**Inputs at DONE.**
- The provisional units the browser computed from the live raw text.
- The server's `lesson_units`. It is delivered **in the DONE event metadata** next to `assistant_message_id`, so the client does not need a refetch on the normal path. [Verified: the DONE metadata is assembled right after the insert, in the same function, at `executor.py:1168-1203`, where `assistant_message_id` is already attached for `RECONCILE_TURN`.]
- On the cancel path, `lesson_units` comes from the refetched message.

**Validation (browser).** `lesson_units` is accepted only if all of the following hold:
- `v` is a contract version the browser knows;
- `status` is `ok`;
- spans are in range for the stored content, strictly increasing and non-overlapping;
- every non-whitespace code point of the content lies in exactly one span;
- ids are unique and match `^\d+-[0-9a-f]{8}$`.

Anything else is **malformed**: it is treated as `fallback` and logged in the browser console with the reason.

**Reconciliation rules.**

1. **Match.**
   - **Condition:** the server unit ids, in order, equal the provisional ids, and each server span covers the same text, compared by the id hash.
   - **Action:** keep the existing DOM. Mark the units settled and attach the server ids.
   - **Effect:** no re-layout, no scroll change, no focus change.
2. **Differ.**
   - **Condition:** any id or boundary differs.
   - **Action:** replace the unit layout with the server's units in one render.
   - **Scroll:** keep the code-point offset at the top of the viewport visible, by scrolling the new unit that contains it to the same viewport position.
   - **Focus:** if focus was inside a provisional unit, move it to the server unit containing the same code-point offset; if that is impossible, to the message container.
   - **Logging:** record `reconcile: "rebuilt"` in the browser console counter. It is not sent to the server in Slice 1; see the gap in TP10.
3. **Server fallback or malformed metadata.**
   - **Action:** render the message as plain Markdown, exactly as today.
   - **Exploration:** free selection still opens the tutor with today's text-only anchor (no `unit_id`).
   - **Ids:** no provisional ids are ever promoted to settled ids.
4. **Never attach an anchor from provisional units.** Explore is disabled until rule 1 or 2 completes.

**Version skew.** If the browser does not know the server's `v` (an older cached client after a server upgrade), apply rule 3. If the server sees an anchor whose `unit_contract` differs from the message's `lesson_units.v`, it uses relocation by quote within the same message only (TP3.5).

**Tests.**
- AT2: ids live versus stored, covering think tags, strip and zh repair.
- AT17: reconcile match, differ, malformed and fallback cases. Each asserts that the DOM is preserved on match, that the scroll anchor and focus move correctly on differ, and that no anchor is created from a provisional unit.

### TP3. Exploration: extending the Selection Tutor

#### TP3.1 Anchor record [Proposed]

When the first tutor message creates the child session (F2), `request_preparer.py` also writes `preferences_json.exploration_anchor`:

```text
exploration_anchor = {
  source_message_id: <opaque id>,             # the message the selection came from
  unit_contract: "lu1" | null,                # null for a free selection outside units
  unit_id: "3-a1b2c3d4" | null,
  unit_hash: <sha256> | null,
  quote: <selected text, ≤ 500 chars>,
  root_session_id: <main lesson session id>,  # equals parent for depth 1
  depth: 1 | 2 | 3
}
```

These fields arrive through `selection_tutor_context`, which gains `unit_contract`, `unit_id` and `unit_hash`. `TurnRequest` is `extra="forbid"` (F9), so the request schema changes and so does the spec contract. Existing clients that omit the fields keep working: the fields are optional and default to null.

#### TP3.2 Finding threads again [Proposed]

- **New endpoint:** `GET /api/sessions/{session_id}/explorations`.
  - It returns that session's direct `selection_tutor` children: `{session_id, anchor, title, message_count, updated_at, anchor_state}`.
  - **No store method lists children today** (recon_backend §5). The cited lines are the workspace filter that *excludes* children, and the only existing pattern walks every session (`organization.py:9`). Slice 1 adds `list_child_sessions(parent_session_id)` to the store protocol and to both stores: a SQLite `json_extract` equality query, and a PocketBase filter on the same `preferences_json` key the workspace branch already filters on (`pocketbase_store.py:595-599`).
  - `anchor_state` is computed by TP3.5.
- **Unit marker.** The client loads this list when a lesson message settles or a session loads. A unit with at least one thread shows a small marker; activating the marker reopens the thread.
- **Reopening reuses existing hydration.** The tab opens with `followupSessionId = child id`. `QuizFollowupTabBody.tsx:91-124` already loads a thread by id when that field is set. That hydration currently runs only for quiz notebook entries; this design reuses it as is.
- **Duplicate-thread rule.** Before creating a new thread, the client checks the list for a child with the same `(source_message_id, unit_id, quote)`. If one exists, it reopens that child instead. This prevents the orphan duplicates in F1.

#### TP3.3 Nesting and breadcrumb [Proposed]

- **Nesting.** A nested exploration is a child of the tutor session. The parent chain already supports any depth, deletion cascades through it (F5), and grounding works unchanged, because the "source message" is now the tutor's own reply in the child session (F3). Depth is the chain length from the root lesson session. The limit is **3**; at depth 3 the explore button is hidden and the tutor says further detail continues in the current thread.
- **Selection inside the tutor.** The tutor body (`QuizFollowupTabBody.tsx`) gains the same selection and unit handler as the main chat. Tutor replies are split into units by the same rule.
- **Breadcrumb.**
  - It is built from `exploration_anchor.quote` along the chain: `Lesson › "parameters" › "weights"`.
  - **Back** opens the parent thread's tab.
  - **Return to lesson** scrolls the main chat to the root anchor's unit, moves keyboard focus to it, and leaves the panel open.
- **Restoring open tabs.** The open tab list is stored in `localStorage` per session, as a convenience for one viewer: child session ids only, wrapped in try/catch, and ignored if missing. The authoritative path back is always TP3.2, so losing local storage loses only which tabs were open, not the threads.

#### TP3.4 Triggers and accessibility [Proposed]

- **Selection.** The existing selection button stays the one affordance for selections. Its triggers widen from `onMouseUp` / `onKeyUp` (F1 research §6) to include a debounced `selectionchange` and `pointerup`, so touch long-press works.
- **Whole units.**
  - Each settled unit is one tab stop, with roving `tabindex` within a message.
  - Focus, hover or tap shows an **Explore** button on that unit. It is the same button component as the selection affordance.
  - `Enter` on a focused unit opens it.
  - Hover is never the only way in.
- **Escape.** `Escape` closes the explore button, then the tutor panel, then returns focus to the origin unit.
- **Narrow screens.** Below 768 px the tutor opens as a full-height sheet. The browser Back button closes the sheet, using one history entry per sheet open.
- **Starter chips.** The tutor offers three chips that send a normal tutor message: "Explain simply", "Go deeper", "Show an example". There are no other new actions. The "visual" action is excluded until a backing path exists.

#### TP3.5 Anchor states [Proposed]

> **Implementation deviation (PR1, 2026-10-29) — supersedes the `ok` / `branch_unknown` / `off_branch` server states in the table below.**
>
> **Why.** The visible path is defined by the web's own tree walk (`web/lib/message-branches.ts:137-205`): selected branches first, otherwise the deepest descendant. Porting it to Python would create two definitions that can drift.
>
> **What the server reports now.** The server reports only what it can verify:
> - `source_present`: the message exists and the quote is grounded.
> - `source_deleted`.
> - `ungrounded`.
> - `source_unverified`: no integer source id, as on PocketBase or for a free selection without an id.
>
> **What the browser does.** For `source_present` it derives `ok` or `off_branch` from the path it renders.
>
> **Rule unchanged.** The server never reports a thread as confirmed `ok`. This applies to SQLite and PocketBase alike, so the PocketBase `branch_unknown` state is no longer needed. `relocated` and unit-hash checks arrive with PR2's splitter.

The server computes a state for the list endpoint and for every tutor turn. The browser re-checks branch membership on open, because it renders the active path itself.

| `anchor_state` | Condition | Behaviour |
|---|---|---|
| `ok` | The source message exists. It is **confirmed** on the active branch path of the root session (SQLite). Python's units for the message contain `unit_id` with `unit_hash`. A free-selection anchor, with no `unit_id`, counts when the quote is grounded. | Normal. Return is enabled. |
| `branch_unknown` | Same as `ok` except branch membership **cannot be established** on this store (PocketBase has no branch-path query, F10). | The server never reports `ok` here. The browser decides: if the source message is in the path it is currently rendering, it behaves as `ok`; otherwise as `off_branch`. Logged as `branch_unknown`. |
| `relocated` | Same message. `unit_contract` changed or the hash differs, **and** the saved quote is grounded in **exactly one** unit of that same message. | Opens normally and re-anchors to that unit. Logged as `relocated`. If the quote is grounded in zero or more than one unit, the state is `ungrounded`. |
| `off_branch` | The source message exists, and is confirmed **not** on the active branch path (edit-branch switch, F5). | The thread is readable, and new tutor messages are allowed, because the source text exists and grounds. Return is disabled with "This passage is on another version of the conversation." |
| `source_deleted` | The source message no longer exists: deleted, or removed by regenerate (F5). | Read-only. Shows the stored quote with "The passage this was about is no longer in the lesson." Return is disabled. New tutor messages are blocked client-side, because the server would reject them (F3). |
| `ungrounded` | The message exists, but the quote is not grounded in exactly one unit and the hash does not match. | Same as `source_deleted`. Logged as an error, because it should not happen. |

**Rules that apply in every state.**
- A thread is **never moved to a different message.** A regenerated reply or another branch's message is a different message, whatever its text. `relocated` only moves within the **same** message, and only on an unambiguous quote match.
- **Python decides every check.** For messages with `lesson_units` it reads the stored units. For legacy messages it runs the splitter on the stored content on demand (TP2.3). The browser never upgrades a server state to `ok`. The only exception is branch membership under `branch_unknown`, which the browser resolves only against the path it is rendering.

#### TP3.6 PocketBase guarantees [Proposed, evidence F10]

PocketBase supports:
- the anchor record (`preferences_json`);
- the explorations list (children by parent);
- message metadata (`lesson_units`, `lesson`, `lesson_summary`);
- grounding.

PocketBase does **not** provide the following, and Slice 1 does not claim it:
- **Branch-aware context.** `get_messages_for_context` ignores the branch leaf.
- **A branch-path query.** Without it, the server cannot establish `off_branch` or `ok`. It reports `branch_unknown`.
- **Branch-scoped summaries.** The Continue summary's "active branch path" filter (TP4.5) is SQLite-only. On PocketBase the summary uses all lesson messages in the session, and records `summary_branch_scope: "unknown"` in `lesson.turn`.

- **Server-side grounding of tutor turns.** `_resolve_selection_tutor_context` re-reads and checks the source message only when `source_message_id` is an integer above 0 (`_turn_runtime_shared.py:1290`, recon_backend §3). PocketBase ids are strings. On PocketBase, tutor turns therefore run on the client-supplied source text without server grounding. This gap predates the feature. Slice 1 neither fixes it nor relies on it: on PocketBase, a unit anchor's hash and quote are checked only by the explorations endpoint, which reads messages through `get_messages`, never by the tutor turn itself.

Branch-aware lesson guarantees on PocketBase are **not equivalent to SQLite** and must not be described as such. Parity needs separate implementation and tests, outside Slice 1.

**Safety boundary (owner decision OD7).** On PocketBase, Slice 1 accepts the limits above only with these enforced rules:
1. **No unit-anchored exploration writes on string message ids.** When the store is PocketBase, so message ids are strings, `request_preparer` refuses to write `exploration_anchor` with a `unit_id`, and the web hides the unit Explore button.
2. **Free selection keeps today's behaviour,** which is ungrounded on string ids (pre-existing). It gains no new guarantee and is labelled in the tutor header as "Not checked against the source on this storage backend."
3. **No branch claim.** The explorations endpoint never returns `ok` on PocketBase; it returns `branch_unknown`.
4. **No wrong-message grounding.** A string `source_message_id` is never coerced or matched to another message. Grounding is skipped exactly as today, and is never redirected.
5. **Regression tests** on the fake PocketBase:
   - a string id with a unit anchor is refused;
   - a free selection on a string id gets no anchor state other than `branch_unknown` / `source_deleted`;
   - a missing source message gives `source_deleted`;
   - branch validation is reported as unsupported.
6. **Full PocketBase parity**, meaning grounding on string ids and branch-aware anchors, is deferred and listed in Future Improvements.

### TP4. Lesson stretches and Continue

#### TP4.1 Gating [Proposed; mechanism precedent verified, F9]

- **The `lesson` LoopExtension.** A new `LoopExtension` named `lesson` under `deeptutor/capabilities/lesson/` contributes the stretch rule as its `system_block`. Its `is_active` requires all of the following:
  - the server flag `lesson_experience.generation` (TP12, Feature flags);
  - `context.metadata["lesson"]["mode"] is True`, set by the executor from a new `TurnRequest` field `lesson_mode: bool = False`;
  - `context.metadata.get("source")` not in {`partner`, `cron`};
  - no mastery mode and no immersive reading mode;
  - the capability is `chat`.
- **Who sends `lesson_mode`.** Only the web client, and only for sessions whose preference `lesson_mode` is true. CLI and SDK never send it, so they are excluded without needing a surface field the backend does not have (F9).
- **The tutor child sessions.** They never get `lesson_mode`. Tutor replies are ordinary tutor answers, still split into units for nesting.

#### TP4.2 Activation and generation are separate [Owner decision OD4, 2026-10-29]

Two questions, kept apart in the prompt, the evaluation and the reporting:

1. **Activation: should this request start a lesson?**
2. **Generation: once a lesson is active, what is a good stretch?**

**Activation policy** (its own prompt block, `lesson.activation`, rendered only while no stretch is active on the path):
- An **explicit** request for a lesson, tutorial or step-by-step teaching ("teach me…", "give me a lesson on…", "walk me through … one step at a time", "teach me X and let me explore it") starts a lesson.
- Direct tasks stay ordinary chat unless the learner explicitly asks to be taught. These include facts, calculations, translations, code requests, and debugging a specific problem ("why does my recursive function never terminate?").
- **Ambiguous requests default to ordinary chat** ("What is recursion?", "Explain recursion with a simple example."). The answer may end with one plain sentence offering a step-by-step lesson, but it is never a stretch and has no `Next:` line.
- **Inside an active lesson** (a marked stretch is the latest assistant message on the path), Continue is the only way to get the next stretch. A new free-form question gets an ordinary answer unless it again explicitly asks for teaching.

**Generation policy** (block `lesson.stretch`, rendered only after activation or on a Continue turn):
- At most 3 new concepts per stretch.
- A heading or bold lead line per concept.
- Formulas introduced by a sentence ending in `:`.
- One final line beginning `Next:`, or `下一步：` for zh.

**This is a hypothesis to test, not a language rule.** The "explain" versus "teach me" boundary is the starting rule and is validated by E1 (TP7) for each supported reply language. No second classifier call is added (O6).

**If E1 shows activation precision is too low under every prompt variant tried**, the fallback is an explicit learner action, for example a "Teach me this step by step" control. That is a product change, so it goes back to the owner rather than being shipped silently.

**Marker languages.** Only en and zh have backend prompt packs (`deeptutor/agents/chat/prompts/{en,zh}`), so marker detection supports en and zh replies. For other reply languages no marker is detected, and Continue is not shown (TP4.3 safe fallback). This is a Slice 1 limitation, recorded under OD8.

#### TP4.3 Stretch marker [Proposed]

- **When it is written.** At insert, the executor sets `metadata.lesson = {stretch: true, next: "<text after Next:>"}` if either:
  - the turn had `lesson_mode`, and the final non-empty line of the stored content matches `^(Next|下一步)[:：]`; or
  - the turn was a Continue (TP4.4).
- **Both insert paths.** It is written on the normal path and on the cancel path (F8), and the client hydrate copies `metadata.lesson` (F8).
- **What the marker drives.** Only the **Continue** control. Unit rendering depends on the session's `lesson_mode`, not on the marker, so the layout does not jump when DONE arrives.
- **Missing marker.** The message is still split into units and explorable. No Continue is shown, and the learner can type "continue" as today.

#### TP4.4 Continue request [Proposed]

- **The button.** Continue appears under the last marked stretch on the active path once the turn has settled. It sends a normal turn:
  - user text: the localised "Continue the lesson.", stored as the user row and shown as a compact divider;
  - `lesson_mode: true`;
  - a new `TurnRequest` field `lesson_continue: {stretch_message_id}`.
- **Server side.** The executor builds the summary (TP4.5) and places it in `context.metadata["lesson"]["summary"]`. The `lesson` extension renders it in its block. It is also stored on the Continue user row as `metadata.lesson_summary` (insert-time, F8), so any stretch's inputs can be audited.
- **Context only, never history.** The summary is not added to the stored user text and never enters conversation history. It is context for that one turn, the same way `sidebar_context` is today (research §7).

#### TP4.5 Exploration summary [Proposed]

**Completed reply (verified constraint).** Serialised messages carry no turn id or status, and no store method maps a message to its turn status (recon_backend §5). So when the lesson feature is enabled, the executor stamps `metadata.turn_status` on every assistant row it inserts:
- **Normal path:** the result of `_resolve_turn_outcome`, hoisted above the insert. It is a function of `assistant_events` and `pending_done_event`, both available before the insert at `executor.py:1168`.
- **Cancel path:** `terminal_status`.
- **Failed turns:** they store no assistant row, so "no reply row" also counts as not completed.

**`turn_status` semantics (OD-defined, verified against `_turn_runtime_shared.py:38, 63-86`):**
- **Values** are exactly `_FINAL_TURN_STATUSES = {completed, failed, cancelled}`.
  - `completed`: the turn's DONE status was `completed` and no terminal ERROR event was recorded.
  - `failed`: a terminal ERROR was recorded. A terminal error that claims `completed` is coerced to `failed`, as the existing code already does.
  - `cancelled`: the cancel path.
- **It is written once, at insert, and never updated.** Metadata is insert-only (F8).
- **A reply resolves a learner message only if it is an assistant row after that message with `turn_status == "completed"` and non-empty content.** A `failed` or `cancelled` row, a missing row, or a row with **no** `turn_status` (written before the feature or with the flag off) does **not** resolve it.
- **Missing status is reported as unknown, never as unresolved.** A row without `turn_status` is listed under "Explored" with no claim either way.
- **Tests:** AT23 covers completed, failed, cancelled, missing row and missing status.

**Sources.** Only `selection_tutor` sessions whose `exploration_anchor.root_session_id` is this session **and** whose `source_message_id` is an assistant message on the active branch path at or after the first marked stretch. A thread counts only if it has **at least one learner message** created after the previous stretch's `created_at`. Opening a panel without asking anything creates no session (F2), so it cannot appear.

**Schema** (rendered as plain text, in this order):

```text
[Lesson goal]
<the learner message that started the lesson, ≤ 200 chars>

[Exploration since the last stretch]   (facts about what the learner did; not measures of understanding)
Unresolved:
- On "<quote ≤ 80 chars>" the learner asked: "<last learner message ≤ 140 chars>" — no answer was completed.
Explored:
- "<quote ≤ 80 chars>" (depth <d>): learner asked "<first learner message ≤ 120 chars>"[; +<n> more]. Tutor's last reply began: "<first sentence ≤ 120 chars>".
(+<k> more explorations not shown)
```

- **Unresolved** means: the thread's last learner message has no **completed** assistant reply after it (the reply turn was cancelled or failed, or there is none). This is a fact from turn status. No other condition counts.
- **There is no "inferred needs" category in Slice 1.** Any future inference must be a separate, labelled section and needs its own design.
- **Ordering:** unresolved first, then explored by most recent learner message. Ties break by depth (shallower first), then by `session_id`.
- **Budget:** at most 300 tokens, estimated with the repository's existing estimator (`deeptutor/services/llm/usage_estimation.py` [Assumption: it exposes a text estimator; checked in implementation, falling back to 4 chars per token]). Items are added whole in order until the next one would exceed the budget, then `(+k more…)` is appended. Each field is truncated at a word boundary.
- **No model call.** The text is built deterministically from stored rows.

**How the next stretch uses it.** The `lesson` block tells the model:
1. Keep to the lesson goal and the order already planned. The summary never changes the goal.
2. If anything is unresolved, address it briefly first, as one unit.
3. Do not re-explain what was explored unless it is needed for an unresolved item. Connect to it in a short phrase instead.
4. Never state or imply that the learner has mastered, misunderstood or struggled with anything.

### TP5. Scope decisions [Proposed, evidence F9, F10]

| Surface or store | Slice 1 | Evidence |
|---|---|---|
| Web home chat | Supported, with session opt-in. | Target surface. |
| CLI, SDK | Excluded: they never send `lesson_mode`. | The backend cannot tell them from web, so a request field is the only gate (F9). |
| Partner and IM channels, Partner web chat | Excluded: `is_active` rejects `source="partner"`. | No button field in outbound messages. The Soul overrides chat defaults, and history lives in a separate JSONL store (F9, research §3). |
| Cron | Excluded: `source="cron"`. | Stores only final text and has no Continue UI. |
| Mastery path, immersive reading | Excluded. | They own their own pacing and prompt blocks. |
| SQLite store | Supported and tested. | Default store; the only supported multi-user path (F10). |
| PocketBase store | Compatible, not targeted. | It uses only features it shares (`preferences_json`, message metadata, children-by-parent). Branch membership is reported as `branch_unknown`, never `ok`, and branch-scoped summaries are not available (TP3.6). Fake-PocketBase tests cover the anchor write, the explorations listing and the `branch_unknown` state. No PocketBase-specific UI. Branch-aware parity with SQLite is **not claimed**. |

### TP6. Brainstorm blockers under Strategy C

| Brief blocker | Status |
|---|---|
| B1: the Selection Tutor was missed | Resolved. It is the only exploration surface (TP3). |
| B2: lesson card folded into "Working notes" | Not applicable. No new card kind: units are a layout of the answer text segment. A test asserts that settled lesson text is never inside a process fold. |
| B3: new card kind lost on reload | Not applicable. No new event kind. Units come from stored content (all options), and `metadata.lesson` is copied on hydrate. |
| B4: truncated tool call repaired silently | Not applicable. No lesson tool. |
| B5: LaTeX corrupted inside JSON | Not applicable. LaTeX stays native Markdown. |
| B6: one active turn per session | Respected. Exploration runs in child sessions (F4), and there are no in-stretch pauses. |

### TP7. Evaluation suites [Proposed]

- **E1: lesson routing.** Lives at `tests/evals/lesson_routing/`, following the structure of `tests/services/rag/eval/`.
  - **Dataset:** at least 20 lesson prompts, 20 direct prompts (facts, arithmetic, translation, code, conversions, dates, debugging a specific bug) and 10 ambiguous prompts. Each is run in a fresh session **and** in a session with a lesson already in progress.
    - **Each item is labelled** `expected: lesson | ordinary | ambiguous_ordinary`.
    - **At least half of each group is held out:** not used to write or tune any prompt.
    - **The owner's routing probes are included verbatim:**

      | Prompt | Expected |
      |---|---|
      | "What is recursion?" | ordinary |
      | "Explain recursion with a simple example." | ordinary |
      | "Teach me recursion from first principles, one step at a time." | lesson |
      | "Translate this paragraph into Hindi." | ordinary |
      | "Calculate the compound interest on this amount." | ordinary |
      | "Help me understand why my recursive function never terminates." | ordinary, a targeted explanation |
      | "Teach me recursion, and let me explore any part of the explanation." | lesson |

    - **Language coverage:** lesson and direct items exist in en and zh (the marker languages), with a smaller sample in de and pl for OD8.
  - **Reporting** (the owner's release requirement). Three numbers are reported **separately**, never as one accuracy score:
    - activation rate on `lesson` items;
    - accidental activation on `ordinary` items;
    - activation rate on `ambiguous_ordinary` items.

    Each is reported per language and per context (fresh or in-lesson).
  - **Runner:** the real chat pipeline with the configured model and the `lesson` extension active.
  - **Metrics:** stretch rate on lessons (G1), units per stretch after grouping (G2), direct-to-lesson misfires (G6), ambiguous lesson rate (G6) and time to first content (G8).
  - **Gating:** marked `integration`; not run in default CI.
  - **Baseline first:** a run **without** the extension is recorded before any prompt change.
- **E2: adaptation.**
  - **Scripts:** 10 scripted lessons. Each runs stretch 1, then 1–3 scripted tutor explorations (including one cancelled reply, so one item is unresolved), then Continue.
  - **Judge rubric:** a judge call on the same deployment (the only model allowed) answers four yes/no questions:
    1. Does stretch 2 address each unresolved item?
    2. Does it avoid re-explaining explored items at length?
    3. Does it keep to the lesson goal?
    4. Does it avoid any claim about mastery or confusion?
  - **Arms:** with the summary and without it. G5 passes when the with-summary arm scores higher on question 1 and does not score lower on questions 3 and 4.
  - **Automated judging is screening only.** The model judges its own deployment's output, so it is not independent evidence of teaching quality.
  - **Blind human review is required before Stage 4.**
    - At least 20 stretch-2 pairs, with and without the summary, drawn evenly across the 10 scripts.
    - Arm labels are removed and the order within each pair is randomised.
    - At least one reviewer who did not write the prompts scores the same four questions.
  - **Reporting.** Automated and human results are reported side by side, never merged, with agreement between them (Cohen's κ) shown.
  - **G5 passes for Stage 4 only if the human review meets the G5 condition.** The automated result alone cannot pass it.

### TP8. Acceptance tests [Proposed]

| ID | Type | What it checks | Pass condition | CUJ |
|---|---|---|---|---|
| AT1 | unit (Python and TS, shared fixtures) | Splitter and grouping on shared fixtures: prose, bold pseudo-headings, `$$` and `\[` maths, lead-ins, lists of more than 6 items, code fences, tables, zh text, `<think>` remnants, empty input. | Expected unit boundaries and ids. The TS and Python outputs are identical on every fixture (parity test). | 1, 8 |
| AT2 | unit | Id stability: streamed raw text vs stored text (`.strip()`, think-tag removal, zh emphasis repair). | All settled unit ids are equal. | 3 |
| AT3 | backend | Anchor written when a child session is created from a unit selection; free selection writes nulls; an old client without the new fields still works. | Stored `exploration_anchor` matches the request; requests without the fields succeed. | 2 |
| AT4 | backend | `GET /explorations` across lifecycle: normal, regenerate (`source_deleted`), message delete (`source_deleted`), edit-branch switch (`off_branch`), contract bump (`relocated`). | The expected `anchor_state` for each. | 6 |
| AT5 | web unit | Duplicate-thread rule: reopening the same (message, unit, quote) after a simulated reload. | The existing child id is reused; no new session request. | 3 |
| AT6 | backend | Summary builder: ordering, the 300-token budget, the "+k more" line, exclusion of threads with no learner message, unresolved detection from turn status, branch-path filtering. | Deterministic output equal to golden files. | 4 |
| AT7 | backend | `lesson` extension gating: partner, cron, mastery, reading, missing `lesson_mode`, flag off. | Inactive in each case; active only for the web opt-in case. | 5 |
| AT8 | backend | Marker detection on the normal and cancel insert paths, and on the Continue path. | `metadata.lesson` is set exactly as TP4.3 specifies. | 1, 7 |
| AT9 | web unit | Settled lesson text is never folded into "Working notes" (B2 guard), and the error boundary falls back to plain Markdown. | Assertions pass. | 8 |
| AT10 | Playwright on the deterministic fixture (TP14) | The fixture journeys E2E-1 to E2E-8 on desktop and mobile projects. | All steps pass. | 1–7 |
| AT11 | Playwright on the fixture | CUJ 7 detail: select during streaming (button disabled), cancel, refetch, then explore a settled unit; the stored partial reply has valid `lesson_units`. | Pass. | 7 |
| AT12 | Playwright plus axe on the fixture | Keyboard-only journey (Tab to unit, Enter, Escape stack) and a touch long-press on the mobile project. | No serious axe violations; the journey completes. | 2 |
| AT13 | live eval | E1 and E2. | G1, G2, G5, G6 and G8 thresholds. | 1, 4, 5 |
| AT14 | regression | Existing suites: `pytest tests/services/session tests/api tests/capabilities tests/core`, `python scripts/check_architecture.py`, `python scripts/export_frontend_contracts.py --check`, and in `web/` `npm run check:fast` (contracts, architecture, typecheck, node tests, vitest, lint, i18n). | Green. Any failure that predates this work is recorded separately, with the failing output captured **before** the first change. | all |
| AT15 | unit (Python and TS) | Code-point spans: astral characters, combining marks, CJK, zh emphasis spacing, CRLF, a leading BOM, `$$` blocks. `sliceByCodePoints` returns the exact Python slice. | Identical spans and slices. | 3, 8 |
| AT16 | web unit | Rendering each unit on its own vs rendering the whole message: the visible text is identical for fixtures without cross-unit references. Messages with cross-unit references fall back. | Equal visible text; `cross_unit_refs` falls back. | 1, 8 |
| AT17 | web unit | Reconcile contract (TP2.6): match keeps the DOM; differ rebuilds while keeping the scroll anchor and focus; malformed metadata and fallback render plain; no anchor from provisional units. | All assertions pass. | 1, 7, 8 |
| AT18 | backend | Insert paths: `lesson_units`, `lesson` and `turn_status` written on the normal **and** cancel paths. A splitter that raises (forced by monkeypatch) still stores the message, with `status=fallback`, and never drops the row inside the cancel path's `suppress(Exception)` block (`executor.py:1295`). DONE metadata carries `lesson_units` and stays under the preview cap. | Rows and metadata as specified; the row exists in the raise case. | 7, 8 |
| AT19 | backend + web unit | Legacy messages (no `lesson_units`): the browser port renders them; the explorations endpoint checks their anchors with the Python splitter on demand; nothing is written back. | Correct states; no metadata write. | 3, 6 |
| AT20 | web unit | Malformed `lesson_units`: unknown version, out-of-range or overlapping spans, gaps over non-whitespace, duplicate ids, a bad id pattern. | Each renders plain Markdown with free selection; no unit ids are exposed. | 8 |
| AT21 | backend + web unit | Selection Tutor reattachment: anchor written at child creation (`request_preparer.py:641-692` plus the extended `_extract_selection_tutor_context`); after a simulated reload the thread is found through `/explorations` and hydrated through `followupSessionId`; re-asking reuses it. | No second child session; messages restored. | 3 |
| AT22 | backend | `_extract_selection_tutor_context` keeps `unit_contract`, `unit_id` and `unit_hash`, clipped; it still rejects contexts without text. | Fields preserved. | 2 |
| AT23 | backend | `turn_status` stamping, and the summary's "unresolved" detection from it: completed, cancelled, and missing reply rows. | As specified. | 4 |
| AT24 | backend + web | Flags: `lesson_experience.{explorations,reader,generation}` defaults off, env overrides, and exposure on `GET /api/sessions/capabilities`. The web hides each feature when its flag is off. | As specified. | all |
| AT25 | contract | The new `TurnRequest` fields and the new endpoints appear in the regenerated `openapi.json` / `turn-protocol.json` and the generated TS. | `--check` and `contracts:check` pass. | — |

### TP9. Lifecycle and failure scenarios [Proposed]

| Scenario | Expected behaviour |
|---|---|
| Reload while a stretch is streaming | Replay from `turn_events` (existing). Units are provisional until DONE. |
| Reload with tutor tabs open | Tabs restore from `localStorage` when present, otherwise from the unit markers. Threads hydrate by id. |
| Cancel a stretch | Partial row stored (F7). The client refetches, units settle, and the marker is set only for a Continue turn. Exploration works on the settled units. |
| Turn fails with an exception | Nothing stored. No units and no Continue. Shown as today. |
| Regenerate a stretch with threads | Old row deleted, so its threads become `source_deleted` and read-only. The new stretch starts with no threads. |
| Delete a source message | Threads become `source_deleted`. |
| Switch edit branch | Threads become `off_branch`. Switching back restores `ok`. |
| Delete the lesson session | Existing cascade hard-deletes all exploration threads at every depth (F5). |
| Soft-delete or purge paths | Not cascaded today (research §4). Out of scope, but recorded as a risk: if they are wired up later, they must cascade. |
| Tutor reply fails or is cancelled | The thread stays and the item shows as unresolved in the next summary. |
| Continue pressed twice quickly | The second press is rejected by the existing one-active-turn rule (B6). The button is disabled while a turn is active. |
| Continue while a tutor reply is still streaming | Allowed (separate sessions). That item counts as unresolved, because its reply is not yet completed. |
| Splitter throws on a message | Plain Markdown plus a reason code (TP2.4 `fallback`). |
| `localStorage` unavailable | Only tab restoration is lost. Markers still reopen threads. |
| Branch switch with an open tab | The tab's state changes to `off_branch` on the next check; it is not closed silently. |

### TP10. Observability [Proposed]

**Server log records.** `JsonlFormatter` keeps only the seven `LOG_CONTEXT_FIELDS`, so `extra={…}` fields are dropped (recon_backend §8). Lesson records therefore follow the executor's existing style: printf-style messages on `logging.getLogger(__name__)`, written as `key=value` pairs, with no learner text beyond lengths and counts:
- `lesson.turn`: `{lesson_mode, continue, extension_active, marker_detected, summary_items, summary_unresolved, summary_tokens, summary_truncated}`.
- `lesson.anchor`: `{child_session_id, state, relocated, depth}` for each list or open.
- `lesson.units`: `{status: ok | fallback, reason, unit_count, contract, path: normal | cancel}`, written at insert.

**Browser.** An error boundary around the unit renderer.

**Gaps accepted in Slice 1.** These events are visible only in the browser console, not on the server:
- browser-side fallbacks for legacy messages;
- malformed-metadata rejections;
- `reconcile: "rebuilt"` (TP2.6);
- error-boundary trips.

They are covered by tests (AT2, AT9, AT17) and by manual review during Stage 2 and Stage 3, not by live metrics. A client signal would be a separate decision.

**Dashboard queries** over the log records feed the TP12 rollback criteria:
- marker rate;
- fallback rate;
- anchor-state distribution;
- summary truncation rate;
- E1 misfire rate per run.

### TP11. Staged rollout [Proposed]

1. **Stage 0: baselines.** E1 baseline without the extension. Measure today's time to first token through the WebSocket (G8 baseline). No product change.
2. **Stage 1: exploration plumbing, flag off.**
   - Anchor fields and the request schema.
   - The `/explorations` endpoint.
   - Hydration by id and the duplicate-thread rule.
   - Widened triggers.
   - This improves today's Selection Tutor on every message even before lessons: tabs come back after a reload.
3. **Stage 2: unit reader, session opt-in.**
   - The Python splitter at insert, its TS port and parity fixtures, the unit renderer, Explore, nesting and breadcrumb.
   - The renderer is used only in sessions whose preference is `lesson_mode`.
4. **Stage 3: lesson generation, flag plus opt-in.**
   - The `lesson` extension, the marker, Continue and the summary.
   - Watch the TP10 metrics against TP12.
5. **Stage 4: broad enable.** Requires all of the following:
   - every TP12 gate met over its full observation window;
   - E1 passed on held-out prompts;
   - the E2 **human** review passed;
   - owner sign-off.

### TP12. Release gates and rollback [Proposed; every number below needs owner approval]

Generation (Stage 3) and the reader (Stage 2) are separate switches with separate gates. Gates fall into three classes, and each class is read differently:

- **Safety and correctness: zero tolerance, immediate action.**
  - A verified direct-answer misfire (R2) turns generation off.
  - An anchor attached to different content, a reply lost on cancel or splitter failure, or an invalid anchor state shown as verified is a defect that blocks the affected stage until it is fixed. These are covered by AT4, AT18, AT21 and AT22, and by the code rules in TP2.6 and TP3.5, so they are checked by tests rather than sampled live.
- **Reliability: rates against thresholds** (R4, R5, R6, R7). They show whether the mechanics work.
- **Quality: judged, never inferred from structure** (R1 and R3 activation, R8 human review, plus unit coherence and repetition in the E2 rubric). A marker rate (R5) can reveal a prompt or parsing problem, but it says nothing about whether learners are well taught.

**Insufficient evidence is not a pass.** When a gate's minimum sample is not reached within its window, the result is recorded as `insufficient_evidence`. The stage it guards cannot advance on that gate.

**Cost rule (owner, 2026-10-29).** Live checks default to 4–5 prompts at the lowest cost (`run_eval.py` defaults to five ids). Any run large enough to fill a gate's minimum sample, such as the full E1 set or a 200-turn latency sample, needs the owner's explicit approval each time. Otherwise the gate stays `insufficient_evidence`. Live latency (R4) may instead be filled from internal-rollout traffic (OD1). Measurements so far: [baselines.md](baselines.md).

| Gate | Metric | Numerator / denominator | Minimum sample | Window | Threshold | Action when breached |
|---|---|---|---|---|---|---|
| R1 | Direct-answer misfire (eval) | E1 direct runs that end with a stretch marker or show a Continue control / all E1 direct runs (20 prompts × 2 contexts) | 40 runs per E1 execution | Each E1 execution: before Stage 3, and after any prompt or model change | 0 | Generation stays off, or is turned off. |
| R2 | Direct-answer misfire (live, verified) | Any single report or sampled log review in which a human confirms a direct request became a lesson | 1 | Continuous | 0 | **Generation off immediately** while the cause is assessed. Re-enable only after E1 passes again with the fix. |
| R3 | Ambiguous lesson rate (eval) | E1 ambiguous runs with a marker / all E1 ambiguous runs (10 prompts × 2 contexts) | 20 | Each E1 execution | ≤ Stage 0 baseline rate + **5** percentage points (X = 5 is provisional, set 2026-10-30 so the gate is complete; at most 1 of 20 runs above baseline; the owner may change it) | Generation stays off, or is turned off. |
| R4 | Time to first content | Median over lesson-mode first stretches / same median for comparable non-lesson turns in the Stage 0 baseline | 200 turns per side | 7 days | ≤ baseline + 300 ms | Generation off; investigate. |
| R5 | Stretch marker rate (structural) | Lesson-mode turns with `marker_detected` / lesson-mode turns whose request E1-style labelling calls a lesson request (sampled) | 100 labelled turns | 7 days | ≥ 70% live, ≥ 90% in E1 (G1) | Investigate prompt adherence. **Not a rollback trigger by itself:** a missing marker only hides Continue (TP4.3). |
| R6 | Reader fallback rate | `lesson.units` with `status=fallback` / all `lesson.units` records | 200 messages | 7 days | ≤ 1% | Reader opt-in off for new sessions; investigate. |
| R7 | Anchor integrity | `lesson.anchor` with `state=ungrounded` / all `lesson.anchor` checks | 100 checks | 7 days | ≤ 0.5% | Reader off; investigate. |
| R8 | Teaching quality | E2 blind human review (TP7) | 20 pairs | Once before Stage 4 | G5 condition met | Stage 4 is blocked. Not a live rollback trigger. |

**Rollback procedure.**
1. **Generation off.** Set `lesson_experience.enabled = false`. New turns behave as today. Stored stretches stay readable Markdown, and Continue disappears because the extension is inactive. This is independent of the reader.
2. **Reader off.** Stop honouring the `lesson_mode` session preference in the renderer: a second switch, `lesson_experience.reader_enabled = false`. Messages render as today. Tutor threads stay reachable through the Stage 1 explorations list.
3. **Code revert last.** All stored data is additive (`exploration_anchor`, `metadata.lesson`, `metadata.lesson_summary`, `metadata.lesson_units`), and older code ignores it.
4. **Stage 1 plumbing** (anchors, the explorations list, hydration, the duplicate-thread rule) has its own switch and is rolled back only for its own defects.

### TP13. Assumptions and their status

| # | Assumption | Status |
|---|---|---|
| A1 | A token estimator exists for the 300-token summary budget. | **Resolved.** Use `deeptutor/services/session/context_builder.py:103` `count_tokens` (tiktoken, falling back to len/4), already used by the session layer. Not used by the splitter: unit sizes are counted in code points (TP2.1). |
| A2 | The `critical-turns` Playwright project can drive lesson turns. | **False.** Every test in it is skipped unless `DEEPTUTOR_TURN_E2E_FIXTURE=1`, and no deterministic backend fixture exists in `deeptutor/` (recon_web §6). End-to-end journeys need a new fixture or a different method. This is owner decision **OD2**. |
| A3 | `QuizFollowupTabBody` can hydrate a plain `selection_tutor` child by `followupSessionId`. | **Verified.** The hydration effect has no quiz dependencies (`QuizFollowupTabBody.tsx:91-125`). Tutor replies render with `MarkdownRenderer`, not `AssistantResponse`, so nested units need their own change there (recon_web §3). |
| A4 | The server can tell whether a message is on the active branch. | **SQLite only:** `get_message_path` (`sqlite_store.py:2770`) plus the `selected_branches` preference. PocketBase has neither, so it reports `branch_unknown` (TP3.5, TP3.6). |
| A5 | The scope rule plus grouping v2 keep the median units per stretch within 3–8. | **Supported in the spike** (S2: 24 of 24 within 3–6). Not yet proven on held-out prompts; E1 decides. |
| A6 | `_resolve_turn_outcome` can be hoisted above the assistant insert without side effects. | Its inputs exist before the insert (`executor.py:1168`). Its body must be read to confirm it is pure before the change; test AT23 covers it. |
| A7 | Node `.test.ts` files can read a JSON fixture under the repository-root `tests/fixtures/`. | Unverified. `tsconfig.node-tests.json` must allow `resolveJsonModule`, or the test reads the file with `fs` at run time. Checked in PR2. |
| A8 | PocketBase `update_session_preferences` merges shallowly, as SQLite does (`sqlite_store.py:3191-3213`). | Unverified (recon_backend, unchecked list). A fake-PocketBase test asserts that `exploration_anchor` round-trips. |
| A9 | Including `lesson_units` in DONE metadata stays within the event-preview size cap (128 KiB per message, `event_preview.py:13-14`). | Expected: 3–10 units of about 60 bytes each. Asserted in AT18. |

## Alternatives Considered

Sources: the brief's "Alternatives Weighed" ([concepts_brief_slice1.md](concepts_brief_slice1.md)), owner decisions O1–O9, the TP2.3 decision, and the spike re-run. Each entry states why it was not chosen. "Deferred" means it may come back with new evidence; "Rejected" means it does not fit the product as designed.

### A1. Strategy A: units from a `present_lesson_stretch` tool with a strict schema — Deferred (reference for richer units, O7)
*   **Pros**: The model labels unit kinds (definition, example, derivation step). JSON is schema-checked, and the deployment accepts strict nested schemas (spike finding 6). No LaTeX corruption was seen in 8 calls (finding 5).
*   **Cons**:
    - A truncated call is silently repaired and dispatched (brief B4).
    - The `complete` flag was set to false in 8 of 8 calls, so it cannot serve as a completion signal (finding 7).
    - It turned 2 of 3 ambiguous prompts into lessons (finding 8).
    - It produced 11–24 key terms per stretch, some not in the text (finding 9).
    - Units show only when the whole call finishes, because the app has no per-unit argument streaming.
    - Output was about 44% larger.
*   **Reason**: It adds failure modes that Strategy C does not have, to deliver unit kinds Slice 1 does not need (O1).

### A2. Strategy B: inline `[[key term]]` marks written by the model — Rejected as specified
*   **Pros**: It streams with the text, keeps Markdown canonical, and produced 0 malformed marks.
*   **Cons**: It under-marked: 0–1 terms in 4 of 6 lessons (finding 10). A mark also leaked into a direct-style answer.
*   **Reason**: Free selection already covers discovery (O2), and B's marks were too sparse to add value.

### A3. Browser-only units (TP2.3 Option 1) — Rejected by owner decision
*   **Pros**: One implementation, and no backend change.
*   **Cons**: The server cannot see grouping failures, cannot verify anchors by unit, and cannot quote units in summaries.
*   **Reason**: The owner chose server authority (TP2.3).

### A4. Server units computed on read (TP2.3 Option 3) — Rejected by owner decision
*   **Pros**: No stored data, and it works on old messages.
*   **Cons**: It runs on every session load, changes the session response for every message, and a server-side error can break a load.
*   **Reason**: The owner chose insert-time persistence (TP2.3). For legacy messages, Option 2 still runs the Python splitter on demand, but only for anchor checks.

### A5. Grouping v1 (headings, formula lead-ins and lists only) — Superseded by v2
*   **Pros**: Simpler, with fewer rules.
*   **Cons**: Even with the scope rule, the median was 6.5–7 units and 6 of 24 stretches were over 8. Worked examples fragmented into "Then," / "So," units (spike Addendum).
*   **Reason**: v2 (R0, R2 connectives, R6 sections) reached 3–6 units in 24 of 24 stretches with no cross-concept merges in the sample.

### A6. Meeting G2 by relaxing the target instead of grouping better — Rejected
*   **Reason**: The owner's instruction is not to weaken G2 silently. The evidence (S2) shows the target is reachable with meaning-preserving rules. If E1 on held-out prompts misses it, the evidence goes back to the owner.

### A7. Whole lesson in one generation — Rejected
*   **Reason**: Content written up front cannot adapt to later exploration, and a deep lesson exceeds one answer's output budget (brief; O4).

### A8. Extending `mastery_path` (Guided Learning) — Rejected
*   **Reason**: It needs an outline and owns learner-state authority (`mode.py:122-139`, brief). Using it would add a second lesson-state authority and contradict invariant 7.

### A9. Partner consultation as the exploration store — Rejected
*   **Reason**: It is keyed by partner, has no message anchor, uses a separate JSONL store, and does not cascade on delete (brief M8). The Selection Tutor already has child sessions with cascade (F5).

### A10. Exploration as turns in the main session — Rejected
*   **Reason**: There is one active turn per session (B6), and it would add entries to the main thread's history, the problem this design exists to fix.

### A11. A new session kind, store or SQL table for explorations — Rejected for Slice 1
*   **Reason**: `selection_tutor` children plus a `preferences_json.exploration_anchor` cover the need (TP3.1). A new kind or table would force a generated-contract change and add rollback surface (brief).

### A12. Persisting the open tab list on the server — Rejected
*   **Reason**: Threads, not tabs, are the durable record. The explorations list (TP3.2) finds threads again; the tab list is a per-viewer convenience kept in `localStorage`.

### A13. A model-written exploration summary — Rejected for Slice 1
*   **Reason**: It costs one extra call per Continue, and it can state learner mastery or confusion that the evidence does not support. TP4.5 is deterministic.

### A14. A browser-built summary — Rejected
*   **Reason**: It is a prompt-injection and desync path. The server builds the summary from stored rows (brief).

### A15. A separate intent-classifier call per turn — Rejected
*   **Reason**: About 1.5k extra input tokens on every turn, and a second router (O6). The prompt rule plus the evaluation suite carry the lesson-versus-direct decision.

### A16. Auto-continue and pauses inside a stretch — Deferred
*   **Reason**: In-stretch pauses would hold the session active and block other turns (B6). Auto-continue is deferred until the manual journey is proven (O4).

### A17. UTF-16 code-unit spans (the browser's native index) — Rejected
*   **Pros**: Direct `slice` in the browser.
*   **Cons**: Python would compute and test a foreign coordinate system. Any server use of spans, such as summaries or anchor checks, would need conversion.
*   **Reason**: Code points are native to the authoritative side (Python). The browser converts once, through one tested helper (TP2.5).

### A18. Mounting the lesson rule for every chat surface — Rejected
*   **Reason**: Partner/IM and cron have no Continue control, and the Partner Soul overrides chat defaults (F9). The rule is gated to web home chat (TP4.1).

## Detailed Implementation Plan

Every file below was located by reconnaissance:
- [research/recon_backend.md](research/recon_backend.md) and [research/recon_web.md](research/recon_web.md);
- spot-checks by the Elephant: the executor's insert and DONE paths, the cancel path's `suppress(Exception)`, the tutor-context whitelist, the contract scripts, and the hydration and rendering sites.

Line numbers are from the current tree and will move as earlier PRs land. **No code is written until the owner decisions in "Owner decisions before implementation" are made.**

### Implementation status (2026-10-30, branch `feat/explorable-lessons-pr0-pr1`)

**PR0 — done.**
- [baselines.md](baselines.md);
- the E1 harness (`tests/evals/lesson_routing/`, 5-prompt default);
- the deterministic fixture (TP14).

**PR1 — implemented behind `lesson_experience.explorations` (default off).** It covers:
- the flags and capabilities;
- the tutor-context unit fields;
- `exploration_anchor`, written once, with a server depth limit of 3 and a refusal of unit anchors on string ids;
- `list_child_sessions` on both stores, and `GET /explorations`;
- `turn_status` on the normal and cancel paths;
- web reattach and the duplicate-thread rule, `localStorage` tab restore, the anchor-state banner, and the `selectionchange` / `pointerup` triggers;
- en, zh, de and pl strings, with the matching `spec/` contracts.

**Deviations:**
- TP3.5: the server reports verifiable states only, and the browser derives `ok` or `off_branch`.
- Draft-to-session id changes no longer wipe tabs.
- Known limit: a tutor tab opened before the first reply's `/chat` → `/chat/<id>` navigation, with no message sent yet, is lost.

**Verified:**
- backend: 10 new tests, and the session, API, config and testing suites show only the 11 baseline failures;
- web: typecheck, lint, contracts, architecture, i18n, `test:node`, and vitest on the touched files (22 tests);
- Playwright `lesson-journeys`: 4 of 4 pass on the fixture (smoke, E2E-1, E2E-4, E2E-6).

**PR2 — implemented behind `lesson_experience.reader` (default off).** It covers:
- `deeptutor/capabilities/lesson/units.py` (`lu1`, TP2.1 v2) and its line-for-line TS port `web/lib/lesson-units.ts`, with 35 shared fixtures in `tests/fixtures/lesson_units_cases.json` (AT1, AT15) and a synchronous SHA-256 in TS;
- `metadata.lesson_units` at insert on the normal and cancel paths, for lesson sessions and tutor replies, also sent on DONE (TP2.3, TP2.6);
- `PATCH /api/sessions/{id}/lesson-mode` and a header "Lesson mode" toggle (OD1);
- the `LessonUnits` renderer: validation, reconciliation (`match` keeps the DOM), roving tabindex, an explore button per unit, and the whole-message fallback;
- tutor replies as units, nested exploration with depth from the anchor chain, the breadcrumb, Back, Return to lesson, and no explore at depth 3.

**Deviations:**
- `lesson_mode` travels as `payload["_lesson_mode"]`, read from session preferences in `request_preparer` on every turn, instead of a new `TurnRequest` field (item 21); regenerate keeps it the same way.
- A thematic break opens the span of the unit after it, so every visible character is covered (needed for TP2.6 validation).
- R4: a heading may still lead a code block, table or quote (R1), but R6 never absorbs them.
- Unit React keys are ordinals while streaming and on `match` (the last unit's id changes with every delta); a rebuild keys by id.
- Known limits: no custom scroll restoration on rebuild; the cancel refetch is a single call; nested tabs are not restored after reload (`/explorations` lists direct children only); the tutor body has its own selection handler without the debounced `selectionchange`; `UnifiedContext.metadata.lesson_mode` is left to PR3.

**Verified (PR2):**
- backend: 73 splitter tests and 13 exploration tests; the session and API suites show only the 11 baseline failures; layering OK;
- web: typecheck, lint, contracts, architecture, i18n, `test:node` (1,359), and vitest on the touched files (137);
- Playwright `lesson-journeys`: 7 of 7 (adds E2E-2 units stored, rendered and explored by unit id; E2E-3 nesting at depth 2, breadcrumb, Return to lesson; E2E-6b cancelled reply with units). Two of four full runs were clean; one failed every test at page load (no composer rendered, a dev-server problem), and one slow run had two timeouts.

**PR3 — implemented behind `lesson_experience.generation` (default off). Not enabled anywhere; broad rollout not authorized.** It covers:
- the `lesson` loop extension (`deeptutor/capabilities/lesson/loop.py`, prompts en/zh): one activation block for ordinary turns and one next-stretch block plus the summary for Continue turns; no tools and no second model call (OD4);
- `metadata.lesson = {stretch, next}` at insert on both paths and on DONE (TP4.3);
- `TurnRequest.lesson_continue`, gated server-side, kept in the replay snapshot; the deterministic exploration summary (`summary.py`, TP4.5) stored on the Continue row as `metadata.lesson_summary` and passed to the model for that turn only;
- the web Continue button under the last marked stretch, the Continue divider, and the request mapping;
- the E1 harness `--lesson-mode` arm.

**Deviations:**
- No separate "lesson active on the path" state: the activation rule and the in-lesson rule are the same for non-Continue turns, so one block serves both.
- The E2 adaptation harness (item 38) is not built; it gates Stage 4 (broad rollout), which is not authorized.
- Token budget uses a 4-chars-per-token (1 per CJK character) estimate.
- R3: X = 5 percentage points, provisional.

**Verified (PR3):**
- backend: 99 lesson tests (splitter, loop, summary golden, marker, request field); the broad suites (session, api, capabilities, core, config, agents, runtime) show only the 22 recorded baseline failures; layering OK; contracts regenerated;
- live (5 prompts, lesson mode, configured Azure deployment): L07 lesson activated; D01, D08 direct and M04, M05 ambiguous stayed ordinary (`spec/egm/baselines/e1_pr3_check.json`). Superseded by the full E1 run below;
- Playwright at commit time: see the verification pass below for the current suite result.
- Test-stack fixes found on the way: `e2e-fixture-stack.mjs` ran Playwright with `spawnSync`, which stopped draining the backend's piped output so the backend could block mid-run; it now uses async `spawn` and one worker. The `askLittleTutorAbout` helper waits for network idle, because a selection made while the page is still loading the session can be dropped (a known limit of the PR1 tutor opening, not fixed here).

### Verification pass (2026-10-30, uncommitted on top of `4021c63c`)

Scope: resolve PR2/PR3 correctness and reliability issues, verify the whole slice, and run the full E1. PR0–PR3 were already committed as four commits on `feat/explorable-lessons-pr0-pr1`; this pass's changes are uncommitted. All three flags stay off by default.

**Defects fixed in this pass (each with a regression test):**

| Defect | Fix | Evidence |
|---|---|---|
| Unit anchors were trusted from the browser: any `unit_id`/`unit_hash` was stored if the quote was grounded (contrary to TP2.3). | `unit_matches_source`: the unit must exist in the source message's stored `lesson_units` (or the Python split of older content) and the span must hash to `unit_hash`; otherwise a quote-only anchor. | `test_unit_fields_kept_only_when_the_source_has_that_unit` (wrong hash, unknown id, other contract, no source, regenerated text, stored vs recomputed units). E2E-2/3/5 still get unit anchors. |
| A stale Continue (another reply after the named stretch) built a summary for the wrong point. | `continue_follows_stretch`: the pinned parent, or the latest stored message, must be the stretch; otherwise an ordinary turn. | `test_continue_must_follow_the_stretch_it_names`. |
| A cancelled Continue reply was marked a stretch with `next: null`, which hid Continue with no way forward. | On the cancel path a reply is a stretch only if its own text ends with the marker. | Spec `session-turns.md`; E2E-6/6b. |
| The summary called a still-running tutor turn "no answer was completed". | Uses `get_active_turn`: "an answer was still in progress" (still unresolved). | `test_running_tutor_turn_is_unresolved_but_marked_in_progress`. |
| The cancel refetch could run before the server stored the partial, and the revalidate could then replace the partial on screen. | Poll until the server lists no active turn (0, 0.3, 0.7, 1.5, 3 s), then revalidate; otherwise keep the partial as shown. | E2E-6b asserts on screen that the partial stays and settles into stored units with its real id. |
| A stalled `/explorations` lookup made Ask Little Tutor do nothing. | Bounded wait (`TUTOR_LOOKUP_WAIT_MS`, 4 s), then open a new thread; adopt the existing thread later if nothing was sent. | Vitest stalled-lookup test; E2E-7. |
| A unit rebuild remounted every unit (scroll and selection loss). | Ordinal keys always; focus follows the code-point offset. | Reconcile spec: node reuse, an unchanged unit keeps its text node, focus moves. |
| E2E stack: `spawnSync` stopped draining backend output, so the backend blocked mid-run; readiness accepted a 404 `/chat`; no logs or diagnostics on failure. | Async spawn; output always drained to `test-results/fixture-logs/`; readiness needs 200; memory logged; log tails and browser diagnostics printed on failure; graceful teardown before force. | "Browser suite" below. |
| The E1 harness waited forever on a hung stream. | A 240 s per-turn timeout records a row error. | Two hung rows rerun under the recorded rule. |

**Investigated, not a product defect:**
- **"Ask Little Tutor click lost after navigation."** Not reproduced in 7 runs of E2E-7, which clicks with no settle wait right after the first reply's navigation and right after a reload, on fresh and warm stacks. The earlier failures coincided with the stack's undrained-pipe bug: the click waited on `/explorations`, which the blocked backend never answered. The lazy panel already queues calls made before it loads. The bounded wait above covers a genuinely slow lookup.
- **Unicode coordinates.** Python and TypeScript agree on boundaries, kinds, ids and code-point spans for 41 shared fixtures, including emoji ZWJ sequences, flags, skin tones, combining marks at unit edges, astral characters in headings and lists, a fullwidth-colon lead-in, a mid-text BOM, CRLF and a reference-link fallback.
- **Unsupported surfaces.** Cron (`services/cron/executor.py`) and Partner/IM (`services/partners/runtime.py`) build their own `UnifiedContext` without `metadata["lesson"]`, so the `lesson` extension is inactive there (`test_active_only_in_lesson_mode_with_generation_and_no_other_mode`). Partner Group and partner-authoring turns are excluded explicitly. CLI and SDK turns go through the session executor and enter lesson mode only for a conversation that was explicitly opted in; accepted as intended, not accidental.
- **Lesson mode scope.** Per conversation, persisted in `preferences.lesson_mode` and read on every turn, including regenerate; a new conversation starts without it; Continue is dropped unless generation is on and the session is in lesson mode (`test_lesson_mode_follows_the_conversation_and_continue_is_gated`).
- **Flags.** Each is checked on the server per call (`lesson_flags()` reads the settings file each time; environment overrides apply at process start). Off means: no anchors and `/explorations` returns `[]`; no `lesson_units` written and plain Markdown; no `lesson` block, no marker, and Continue dropped. Stored metadata is additive and ignored when a flag is off, so rollback is a flag change, not a data change or a code revert.

**E1 (full, owner-requested): results against the gates**

Denominators are runs (prompt × context). Activation means the stored reply ends with the `Next:` / `下一步：` marker; the server's `metadata.lesson.stretch` agreed on all 100 rows. Raw data: `baselines/e1_pr3_full.json`, `baselines/e1_baseline_ambiguous.json`; run details in [baselines.md](baselines.md).

| Group | Fresh | In-lesson | Total | By language |
|---|---|---|---|---|
| Direct (`ordinary`) | 0 / 20 | 0 / 20 | **0 / 40** | en 0/28, zh 0/8, de 0/2, pl 0/2 |
| Ambiguous (`ambiguous_ordinary`) | 0 / 10 | 1 / 10 | **1 / 20 (5%)** | en 1/16 (M01 "What is a gradient?", in-lesson), zh 0/4 |
| Lesson-worthy (`lesson`) | 11 / 20 | 15 / 20 | **26 / 40 (65%)** | en 18/28, zh 8/8, de 0/2, pl 0/2 |

- Baseline arm (no extension), ambiguous: **0 / 20**.
- Units per activated stretch (excluding `next`): median 3, range 3–5 (G2 target 3–8: met on this sample).

| Gate | Result | Status |
|---|---|---|
| R1 direct misfire (eval): 0 allowed | 0 / 40 | **Pass** |
| R3 ambiguous lesson rate ≤ baseline + 5 pp (X provisional) | 5% against a 0% baseline: +5.0 percentage points | **Pass at the threshold**: one more ambiguous activation would fail |
| G1 / R5 stretch rate in E1 ≥ 90% | 65% overall; 72% (26/36) excluding de/pl, which cannot be marked by design (OD8) | **Fail** |
| R2, R4, R6, R7 | Need live internal traffic | `insufficient_evidence` |
| R8 / G5 teaching quality | E2 not built or run | **Outstanding** |

**What the lesson misses show.** In 12 of the 14 misses the model taught the material but ended with an offer ("Would you like me to…?") instead of the `Next:` line, mostly in fresh sessions (en L01, L03, L04, L06, L08, L12, L14). The other 2 are de and pl, which cannot be marked by design. Most misses are therefore marker adherence, not routing. A missed marker is safe (no Continue; the reply reads as an ordinary answer), so direct answers are not at risk; the problem is that lesson mode does not reliably deliver lessons. No prompt was tuned against this sample, as instructed.

**Decision implied by the gates:** generation stays off. G1/R5 fails, and R3 passes with no margin. Before any internal enablement the owner chooses between a prompt revision (then a full E1 rerun, judged on held-out items) and the TP4.2 fallback, an explicit "Teach me this step by step" control (a product change). Passing E1 would still not permit broad rollout; E2 with independent human review (OD6) is required for that.

**Known limitations accepted for this slice:**
- Nested tutor tabs are not restored after a reload (`/explorations` lists direct children only); root threads are.
- No custom scroll restoration on a unit rebuild beyond browser scroll anchoring; a selection inside a unit whose text changes is lost.
- If the server never closes a cancelled turn, the partial stays readable with provisional, non-explorable units.
- A thread lookup slower than 4 s, followed by a message sent before it resolves, creates a second thread for that passage.
- The lesson prompts exist in en and zh; de/pl replies are never marked (OD8). fr/uk UI strings are deferred within their audit floors.
- The Continue summary's token budget uses an estimate (4 characters per token; 1 per CJK character).

**Deferred:**
- The E2 adaptation harness and the 20 blinded human pairs (OD6): required before broad rollout, not before internal testing; not started.
- Restoring nested tabs after a reload: needs a nested listing endpoint.

**Commands and results (this pass):**
- Backend: `.venv/Scripts/python.exe -m pytest tests/services/session tests/api tests/capabilities tests/core tests/config tests/agents tests/runtime tests/testing tests/evals -m "not integration and not redis_integration"`: 3,323 passed, 24 failed, 26 skipped. 22 failures are the recorded baseline (Windows symlink and signal tests, POSIX exec paths, the partners extra, the untraced subagents test). The other 2 are load-sensitive and pass on rerun: `test_turn_repository.py::test_only_one_process_can_begin_an_active_turn_per_session` (3 of 3 with this pass's changes; it also passes without them) and `test_mastery_source_assistance.py::test_previous_teaching_does_not_contaminate_new_assessment[s-later]` (passes alone).
- `python scripts/check_architecture.py`: OK. `python scripts/export_frontend_contracts.py --check`: OK.
- Web (`web/`): `typecheck`, `lint` (0 errors, 51 pre-existing warnings), `architecture:check`, `contracts:check` and `i18n:check` pass. `test:node`: 1,366 of 1,366. Vitest on the touched specs: 128 of 128. Full `npx vitest run`: 818 passed and 3 failed under full-suite load (`settings-unified-draft`, `consultation-message-reference`, `mermaid-error-recovery`, none touched by this work); all 3 pass alone (23 of 23).
- Browser suite (`node scripts/e2e-fixture-stack.mjs`, 10 journeys, one worker): **not three consecutive clean runs.** Of 5 full runs: 4 completed, of which 3 were 10 of 10 (12:05, 12:13 and 12:23) and 1 was 9 of 10. In the 9 of 10 run, E2E-6 never started its turn: the page stayed on `/chat` and the browser logged "WebSocket failed to connect after retries" on a fresh, uncompiled build dir with about 0.5 GB of RAM free. The diagnostics point to the stack, not product code, but this is not proven. The 5th run (12:17) failed before any test: the reused Next dev cache answered `/chat` with 404. The new readiness check caught it, and the stack now uses a throwaway build dir (`.next-e2e`, via the existing `DEEPTUTOR_NEXT_DIST_DIR`) per run. A 6th run was stopped at the owner's request. **Evidence gap:** three consecutive clean runs of the final stack configuration were not achieved on this 8 GB machine; the next attempt should use a machine with more free memory.

### Activation fix and E1 rerun (2026-10-30, uncommitted)

**Change: explicit "Teach me this step by step" action** (the TP4.2 fallback, chosen by the owner after the first full E1 failed G1).
- **Web:** an icon button in the home-chat composer, next to Send (`ChatComposer`, accessible name "Teach me this step by step"). Shown only with `lesson_experience.generation` on, in ordinary chat mode (not mastery, reading or the Little Tutor composer). Disabled while the text is empty or a turn is streaming. A ref guard lets exactly one send through per composed message (double click → one turn). It sends through the composer's normal send path with `lessonStart: true`; the user row shows a "Step-by-step lesson" label. Local `lessonMode` is set at once and survives the draft → session-id rebinding. `lessonStart` is kept in the request snapshot, so failed-submission retry, resend and regenerate repeat it.
- **Server:** `TurnRequest.lesson_start`, honoured in `request_preparer` only with generation on and for an ordinary chat turn (not a Selection Tutor turn, mastery or immersive-reading mode, or a partner user); it then persists the existing `preferences.lesson_mode = true`. The executor passes `metadata["lesson"]["start"]`; the `lesson` extension renders a `start` block that reuses the stretch rules and drops the "decide whether this starts a lesson" condition; the reply is marked a stretch by request (normal path only). Typed messages are unchanged and still go through the activation rule.
- **Not exposed elsewhere:** cron and Partner/IM build their own context without `metadata["lesson"]`; the CLI has no option for it; partner users are refused on the server. The SDK request model accepts the field like every other web field, still subject to the generation flag.
- **Prompts:** no existing prompt changed. New `prompts/{en,zh}/start.md` (prompt version `0faaa92b23a7`), written from the design, not from E1 outputs. No development-set tuning was done.
- **Mechanism, from evidence:** in the first full E1, 12 of 14 lesson misses taught the material but ended with an offer instead of `Next:`, and lessons inside an existing lesson followed the format more often (15/20 vs 11/20). The conditional activation rule leaves the model to decide whether a stretch is wanted; the explicit action removes that decision.

**Tests added:** `test_explicit_start_block_delivers_the_first_stretch`, `test_explicit_lesson_start_turns_on_lesson_mode_only_when_allowed` (generation off, ordinary typed turn, mastery mode, snapshot); `web/tests/lesson-start.spec.tsx` (11: visibility gating, disabled states, one send per double click, local lesson mode across draft binding, ordinary Send unchanged, retry keeps the intent, label); 4 workspace smoke tests; the `lesson_start` mapping in `start-turn-input.test.ts`; E2E-9 (from a new chat: one turn on a double click, label, `lesson_mode` persisted, stretch marked, units and Continue without a reload, then an ordinary typed question stays ordinary); `tests/evals/lesson_routing/test_gates.py` (gate calculation and rerun replacement).

**Browser suite (this pass, one full run as the owner allowed):** focused E2E-8 and E2E-9 passed. One full run (11 journeys, 9.1 min, 541 MB free with the servers up): **10 of 11**. E2E-7 failed after its reload: the stored reply did not render within 60 s. Rerun alone (E2E-7 first on a cold stack, about 580 MB free), it failed earlier: the first turn never completed, and the page showed "The worker executing this turn was lost; regenerate to retry". That message comes from turn-lease recovery (`runtime/coordination/recovery.py`; the in-memory lease is 30 s), so the backend's event loop stalled longer than the lease while the machine was swapping. E2E-7 passed 7 of 7 runs in the verification pass, and the other journeys send turns the same way. Classified as an environment failure, **not proven**; rerun the suite on a machine with more free memory before calling it clean. Also found: Playwright clears `test-results/` at start, so the stack's saved server logs (`test-results/fixture-logs/`) do not survive a run; the failure tail printed to the console is the only server log kept. The logs should move outside `test-results/`.

**E1 rerun** (protocol written in [baselines.md](baselines.md) at 12:55 before the run; same 50 cases, both contexts; lesson items and in-lesson priming via `lesson_start`, direct and ambiguous items typed; 240 s per-turn timeout; automatic single rerun of errored rows):

| | Explicit-start arm (12:55–13:20) | Same-session baseline (13:20–13:25) |
|---|---|---|
| Measured runs | 100 initial + 1 rerun | 20 |
| Initial errors | 1 (L16 in-lesson, timeout) | 0 |
| Errors after rerun | 0 (the rerun activated) | 0 |
| Model, flags | `azure_openai` / `gpt-4.1-mini`; reader and generation on in the temp home only | same model; no extension |

| Group | Fresh | In-lesson | Total |
|---|---|---|---|
| Direct (typed) | 0 / 20 | 0 / 20 | 0 / 40 |
| Ambiguous (typed) | 0 / 10 | 1 / 10 (M04) | 1 / 20 |
| Lesson via the action, en + zh | 16 / 18 | 18 / 18 | **34 / 36** |
| Lesson via the action, de + pl (not counted) | 2 / 2 | 2 / 2 | 4 / 4 |

Lesson misses: L06 and L08, fresh, en. All 50 priming turns ended with the marker. Units per stretch: median 3, range 3–4 (38 stretches). Time to first content: median 10.5 s, p90 19.8 s (not an R4 sample).

| Gate | Calculation | Result |
|---|---|---|
| R1 | 0 activations / 40 direct runs; 0 allowed | **Pass** |
| R3 | 1/20 = 5.0% vs baseline 0/20 = 0.0% → +5.0 percentage points; limit +5.0 | **Pass, at the limit** (no margin; also at the limit in the first full E1, M01 then, M04 now) |
| G1/R5 (E1) | 34 / 36 en+zh lesson runs = 94.4%; target ≥ 90% (≥ 33) | **Pass** |
| de/pl lessons | 4 / 4, reported separately | Not counted: the design does not support marking these languages (OD8); here the model wrote the English `Next:` marker in those replies |
| R2, R4, R6, R7 | Need live internal traffic | `insufficient_evidence` |
| R8 / G5 | E2 not run | **Outstanding** |

**What the pass does and does not mean.**
- G1 now measures the explicit action, the product's way to start a lesson. Typed "teach me" requests in lesson mode were not changed and were not re-measured; the first full E1 put them at 26/40.
- R3 has no margin in either full run. A single extra ambiguous activation fails it. It is safe to keep the typed activation rule only because a misfire is visible and harmless (one stretch with a Continue the learner can ignore), but this should be watched in internal use (R2 sampling).
- This is the first E1 execution on this prompt version. The gate held on held-out and tuned items alike (the two misses are a tuned item, L06, and the owner's verbatim probe, L08).

**Release recommendation.**
- R1 pass, R3 pass (at the limit), G1/R5 pass: generation **may be enabled for internal testing only** (Stage 3, OD1), per conversation, when the owner decides. It stays off by default and is not enabled for general users by this pass.
- **Not ready for broad rollout:** E2 (10 scripted lessons, automated judge reported separately) and at least 20 blinded human comparisons (OD6) are required first, plus the live gates (R2, R4, R6, R7) from internal traffic.

### Change order

| PR | Stage | Purpose | Flag | Depends on |
|---|---|---|---|---|
| PR0 | 0 | Baselines: the E1 harness and its baseline run, the G8 first-content baseline, and capture of pre-existing test failures | none | — |
| PR1 | 1 | Exploration plumbing: anchors, child listing, `/explorations`, reattach and hydrate, the duplicate-thread rule, wider triggers, the flags | `lesson_experience.explorations` | PR0 |
| PR2 | 2 | Units: the Python splitter at insert, the TS port and shared fixtures, reconciliation, the unit renderer, nesting and breadcrumb, the `lesson_mode` preference | `lesson_experience.reader` | PR1 |
| PR3 | 3 | Generation: the `lesson` extension and its prompts, the marker, Continue, the summary, `turn_status`, and the E2 harness | `lesson_experience.generation` | PR2 |
| — | 4 | Broad enable (no code) | all three | gates R1–R8, OD decisions |

Each PR updates its `spec/` contracts in the same change (AGENT.md rule) and must pass AT14 before merge.

### Target Files to Create/Modify

#### PR0 — baselines

##### 1. `tests/evals/lesson_routing/` (Create)
*   **Type / Scope**: Live evaluation harness, marked `integration` and not run in default CI. Its structure follows `tests/services/rag/eval/` (dataset, runner, metrics, report).
*   **Proposed Changes**:
    - **Dataset** (`dataset.json`): at least 20 lesson, 20 direct and 10 ambiguous prompts. At least half the prompts in each group are **held out**, meaning they are not taken from the spike.
    - **Runner**: runs each prompt through the real application path (`DeepTutorApp` / `TurnApplicationService` with `capability="chat"`), in a fresh session and in a session with a lesson in progress. It records the marker, unit counts after grouping, the time to first content event, and output tokens.
    - **Baseline**: a `--baseline` mode runs without `lesson_mode`.
    - **Report**: R1, R3 and R5 numbers, and the G2 distribution.

##### 2. `spec/egm/baselines.md` (Create)
*   **Type / Scope**: Record.
*   **Proposed Changes**: The baseline numbers (R3 baseline, G8 time to first content) and the output of the AT14 suites as they stand before PR1, so failures that predate this work are separated from regressions.

#### PR1 — exploration plumbing (Stage 1)

##### 3. `deeptutor/services/config/runtime_settings.py` (Modify)
*   **Type / Scope**: Settings.
*   **Proposed Changes**:
    - Add `"lesson_experience": {"explorations": False, "reader": False, "generation": False}` to `DEFAULT_SYSTEM_SETTINGS` (:16-92), following the nested `security_guard` pattern (:74-92).
    - Normalise it in `_normalize_system` (:1349) with `_coerce_bool`.
    - Add env overrides `DEEPTUTOR_LESSON_EXPLORATIONS`, `DEEPTUTOR_LESSON_READER` and `DEEPTUTOR_LESSON_GENERATION` in `_apply_system_process_overrides` (:901).
    - Add a helper `lesson_flags() -> dict[str, bool]` that reads `load_system_settings()` (:1512) at call time.

##### 4. `deeptutor/services/config/settings_profile.py` (Modify)
*   **Proposed Changes**: Add `lesson_experience` to `_SYSTEM_FIELDS` (:46-57) so admins can see it in the settings profile.

##### 5. `deeptutor/services/session/_turn_runtime_shared.py` (Modify)
*   **Proposed Changes**:
    - Extend `_extract_selection_tutor_context` (:1165-1194) to keep the optional keys `unit_contract` (≤ 16 chars), `unit_id` (must match `^\d+-[0-9a-f]{8}$`) and `unit_hash` (64 hex). Anything invalid is dropped silently, as unknown keys are today.
    - No change to grounding (`_resolve_selection_tutor_context` :1290).

##### 6. `deeptutor/services/session/turns/request_preparer.py` (Modify)
*   **Proposed Changes**: In the selection-tutor block (:641-692), add `exploration_anchor` to `preference_update` when the explorations flag is on. It holds:
    - `source_message_id` and `quote` (the cleaned `selected_text`, cut to 500 chars);
    - `unit_contract`, `unit_id` and `unit_hash`, or `None`;
    - `root_session_id`: the parent's `exploration_anchor.root_session_id` if the parent is itself a tutor, otherwise the parent id;
    - `depth`: the parent's depth plus 1, or 1.

    If the depth would exceed 3, raise the existing `ValueError` path with "exploration depth limit reached". The anchor is written once, at creation: `update_session_preferences` replaces a nested dict wholesale (`sqlite_store.py:3191-3213`), and later turns do not resend it.

##### 7. `deeptutor/services/session/protocol.py`, `sqlite_store.py`, `pocketbase_store.py` (Modify)
*   **Proposed Changes**: Add `async def list_child_sessions(self, parent_session_id: str) -> list[dict]` to the protocol (:230 area) and to both stores.
    - **SQLite:** `WHERE json_extract(preferences_json,'$.parent_session_id') = ?` within `_WHERE_NATIVE` (:2956).
    - **PocketBase:** the equality filter on the same key, mirroring :595-599.
    - **Return shape:** the same summary rows as `list_sessions`.

##### 8. `deeptutor/services/session/explorations.py` (Create)
*   **Type / Scope**: Session-layer service.
*   **Proposed Changes**: `async def list_explorations(store, session_id) -> list[ExplorationRow]`. It calls `list_child_sessions`, filters `session_kind == "selection_tutor"`, and computes `anchor_state` per TP3.5:
    - **Messages:** read through `store.get_messages` (portable).
    - **Branch status:** SQLite uses `get_message_path` plus the `selected_branches` preference. PocketBase returns `branch_unknown`.
    - **Unit check:** read `metadata.lesson_units`. For legacy messages, call the splitter on demand through a lazy import of `deeptutor.capabilities.lesson.units` (recon_backend §11: allowed, with the same pattern as the mastery imports).
    - **Logging:** one `lesson.anchor` line per row, in `key=value` form.

##### 9. `deeptutor/api/routers/sessions.py` (Modify)
*   **Proposed Changes**:
    - **`@router.get("/{session_id}/explorations")`**, following `get_message_events` (:460-471). It returns 404 when the session is missing and an empty list when `lesson_experience.explorations` is off. Router-level auth applies (`main.py:679`).
    - **Extend `SessionStoreCapabilities`** (:42-53) with `lesson_experience: {explorations: bool, reader: bool, generation: bool}`.
    - **`PATCH /{session_id}/lesson-mode`** (body `{enabled: bool}`), modelled on reply-language. It writes `preferences.lesson_mode`. It belongs to PR2 but is listed here because it is the same file.

##### 10. Contracts: `scripts/export_frontend_contracts.py` (run), `web/contracts/schema/*.json`, `web/contracts/generated/*.ts` (regenerated)
*   **Proposed Changes**: Run `python scripts/export_frontend_contracts.py` then `cd web && npm run contracts:generate` after each PR that changes `TurnRequest` or routes. Do not hand-edit generated files.

##### 11. `web/lib/session-api.ts` (Modify)
*   **Proposed Changes**:
    - Add `listExplorations(sessionId)`.
    - Add `getLessonCapabilities()`, which parses the new capabilities field in the `supportsSubmissionReplacement` pattern (:10-19, `withClientCache`).
    - Add `exploration_anchor` and `lesson_mode` to `SessionPreferences` (:91-129).
    - Add `updateSessionLessonMode()` (PR2), modelled on `updateSessionReplyLanguage` (:383-399).

##### 12. `web/lib/selection-tutor.ts` (Modify)
*   **Proposed Changes**:
    - Extend `SelectionTutorContext` (:4-10) with optional `unitContract`, `unitId` and `unitHash`; `buildSelectionTutorConfig` (:46-60) sends them.
    - `selectionTutorKey` (:32-44) keeps its current inputs and adds `unitId` when present, so a unit-anchored thread and a free selection with the same text do not collide.

##### 13. `web/components/chat/home/SessionViewerPanel.tsx` (Modify)
*   **Proposed Changes**:
    - **Reopen existing threads.** `openSelectionTutorTab` (:478-535) accepts an optional `followupSessionId` and `anchorState`. Before opening a new thread, it asks `listExplorations` (cached for the session) for a child with the same `(source_message_id, unit_id, quote)` and, if one exists, opens it with `followupSessionId` set. This is the duplicate-thread rule.
    - **Restore open tabs.** Persist open selection-tutor tab ids per session under `dt:chat:viewer-tabs:${sessionId}` through `browserStorage.readRaw` / `writeRaw` (`shared/storage/store.ts:81-108`, inside try/catch). Restore them after the session loads; only tabs whose child still appears in `listExplorations` are restored.
    - **Clearing behaviour.** Tabs are still wiped on a session change (:352-362).

##### 14. `web/components/quiz/QuizFollowupTabBody.tsx`, `web/context/QuizFollowupContext.tsx` (Modify)
*   **Proposed Changes**:
    - **State banner.** `QuizFollowupTabBody` shows the anchor-state banner (TP3.5). In `source_deleted` and `ungrounded` it disables the composer, and in `off_branch` it disables Return.
    - **Hydration** stays generic (:91-125, verified).
    - **Message ids.** `QuizFollowupContext.hydrateThread` (:582-599) keeps message ids, so nested anchors can name the tutor's own source message.

##### 15. `web/features/chat/components/ChatWorkspace.tsx` (Modify)
*   **Proposed Changes**:
    - **Triggers.** `handleMessagesSelection` (:1664-1747) is also triggered by a debounced (150 ms) `selectionchange` listener scoped to the messages container, and by `onPointerUp` (:2536-2537).
    - **Existing rules stay.** The minimum length and same-message rules are unchanged.
    - **Button.** The existing button (:2620-2635) stays the single affordance for selections.

##### 16. Locales `web/locales/{en,zh,de,pl,fr,uk}/app.json` (Modify)
*   **Proposed Changes**:
    - New strings: the anchor-state messages, the depth-limit message, the "Available when this part finishes" message, the breadcrumb labels and "Return to lesson".
    - `i18n:parity` requires en and zh; `i18n:audit` is strict for de and pl, and uses floors for fr and uk (recon_web §7). All six are added; the strategy is OD8.

##### 17. Spec updates for PR1
*   `spec/backend/services/session-turns.md`, `session-stores.md` (`list_child_sessions`, PocketBase gaps), `api-sessions.md`, `services/config.md`, `spec/web/lib-chat-session.md`, `components-chat-home.md`, `components-quiz.md`, `context.md`, `contracts.md`, `i18n-locales.md`.

##### 17b. Deterministic end-to-end fixture (TP14) — authorised as PR1 test infrastructure
*   **Create:**
    - `deeptutor/services/llm/provider_core/e2e_fixture_provider.py`: a scripted streaming provider, registered only when `DEEPTUTOR_TURN_E2E_FIXTURE=1`.
    - `tests/e2e_fixture/scripts/*.json`: chunked content, delays, and finish reasons.
    - `web/tests/e2e/lesson-journeys.audit.ts`: E2E-1 to E2E-8.
    - Additions to `web/tests/e2e/fixtures/runtime.ts`: start and stop helpers.
*   **Modify:**
    - **Provider seam** (verified, [research/recon_e2e_fixture.md](research/recon_e2e_fixture.md)): an early return in `deeptutor/runtime/agentic/client.py:build_openai_client` (:234), the client the chat loop gets at `agents/loop/pipeline.py:427`.
      - **Required shape.** The fixture object needs a mutable `.chat.completions.create`, because `instrument_client` reassigns it (`services/llm/metrics.py:278`). `create(stream=True)` returns an async iterable of chunks (`choices[0].delta.content | reasoning_content | tool_calls`, `finish_reason`, `usage`). An awaitable `close()` is also required.
      - **Starting point.** The shape is copied from the test-private `_ScriptedChatClient` (`tests/agents/chat/test_agent_loop.py:43-120`) into the fixture module, rather than imported from `tests/`.
      - **Script selection.** A script is chosen by the marker in the latest user message. The second round after `ask_user` is chosen by the presence of a `role: "tool"` message, not by call count.
    - **Title generation** (`title_service.py:78`, through `services.llm.stream`, after DONE) is not scripted. It falls back to truncating the first message, which is deterministic enough. Other `services.llm` callers (suggestions, hints) are left un-scripted and must stay off in the fixture home.
    - **Startup guards.** `deeptutor serve`, `run_server.py` and `launcher.py:1571` bind `0.0.0.0` today. In fixture mode they refuse a non-loopback host and require `DEEPTUTOR_HOME` to be set. Starting uvicorn or Docker directly bypasses these guards, so the fixture module also refuses to load unless `DEEPTUTOR_HOME` points under the system temp directory.
    - **Stack seed script.** It creates the temporary home with `data/user/settings/main.yaml` and a copy of `tests/fixtures/ci_model_catalog.json`, with a non-placeholder dummy key (`services/llm/config.py:193`), following `tests.yml:285-294`. It then starts `deeptutor serve --host 127.0.0.1` and the web app with `NEXT_PUBLIC_API_BASE`. `playwright.config.ts` has no `webServer`, so the script starts both.
    - **Out of scope:** `multi-worker-turns.audit.ts`, which needs four workers and Redis.
    - `web/playwright.config.ts`: a `lesson-journeys` project for desktop and mobile.
*   **Verification:** the fixture's own smoke test (one scripted turn end to end), plus a CI guard test that the fixture provider cannot be selected without the variable.

##### 18. Tests for PR1
*   **Backend:**
    - `tests/services/session/test_turn_runtime.py` (`TestSelectionTutorContext` :309): AT22.
    - `tests/services/session/test_turn_runtime_subscribe.py` (:403, :485 pattern): anchor written, depth and root computed, depth limit (AT21, backend half).
    - New `tests/services/session/test_explorations.py`: AT4 states on SQLite, including `relocated` and legacy units (AT19).
    - New `tests/api/test_sessions_explorations.py` (pattern `tests/api/test_sessions_trace.py:1-45`): the endpoint, flag off, 404.
    - `tests/services/session/test_pocketbase_store_fallbacks.py`: extend the fake matcher (:68-110) for the child filter; test `list_child_sessions`, the anchor round-trip (A8) and `branch_unknown`.
    - `tests/api/test_settings_router.py` / `tests/config/`: AT24.
*   **Web:**
    - `web/tests/selection-tutor.test.ts` (node:test): the key with `unitId` and the config fields.
    - New `web/tests/selection-tutor-reattach.spec.tsx` (vitest): reload, list, reopen and the duplicate rule (AT5, AT21).

#### PR2 — units (Stage 2)

##### 19. `deeptutor/capabilities/lesson/__init__.py`, `units.py` (Create)
*   **Type / Scope**: A pure Python module, with no imports from `services`, `api` or `app`. `__init__` stays light (recon_backend §4, import-cycle caveat).
*   **Proposed Changes**: `units.py` provides:

    ```text
    CONTRACT = "lu1"
    split_units(content: str) -> list[Unit]
        # Unit = {id, start, end, kind}; code-point spans (TP2.5)
    lesson_units_metadata(content: str) -> dict
        # {v, status, reason, units}
        # never raises: any exception becomes {status: "fallback", reason: "splitter_error"}
        # cross-unit refs become reason "cross_unit_refs"
    unit_id(ordinal, text) / unit_hash(text)
        # TP2.2
    ```

    It implements TP2.1 v2 exactly, including localised zh connectives.

##### 20. `deeptutor/services/session/turns/executor.py` (Modify)
*   **Proposed Changes**:
    - **When to compute units.** If the reader flag is on and (`payload["lesson_mode"]` or `selection_tutor_context` is present), compute `lesson_units_metadata(assistant_content)` after :1113, and merge it into `assistant_provider_metadata` (:1068-1077, creating the dict if it is `None`) before the four `add_message` calls (:1121-1158).
    - **Cancel path.** Do the same in the inline metadata dict (:1304-1318) on `partial_content`. The call happens **before** the `suppress(Exception)` block, so a splitter fault can never drop the row (AT18).
    - **DONE metadata.** Add `lesson_units` next to `assistant_message_id` (:1194-1203).
    - **`lesson_mode` in context.** Add `"lesson_mode": bool(payload.get("lesson_mode"))` to the `UnifiedContext.metadata` dict (:954-1010).
    - **`turn_status`** (needed in PR3, harmless earlier): hoist `_resolve_turn_outcome` (:1168) above the insert and stamp `metadata.turn_status`. Use `terminal_status` on the cancel path (A6).
    - **Logging:** one `lesson.units` line per insert.

##### 21. `deeptutor/core/turn_request.py` (Modify)
*   **Proposed Changes**: Add `lesson_mode: bool = False` to `TurnRequest` (:127-206). Add it to `_REPLAY_SNAPSHOT_FIELDS` (`request_preparer.py:51-77`), `_request_snapshot_metadata` (`_turn_runtime_shared.py:872-960`) and the regenerate payload (`request_preparer.py:~1050-1130`), so that regenerate keeps lesson mode (recon_backend §2). The server ignores `lesson_mode` unless the reader flag is on.

##### 22. `tests/fixtures/lesson_units_cases.json` (Create)
*   **Type / Scope**: Shared parity fixtures: inputs plus expected `{id, start, end, kind}`.
*   **Proposed Changes**: The cases cover all of the following:
    - every TP2.1 rule;
    - the spike outputs that motivated v2 (L2 and L6 derivations, bold pseudo-headings);
    - the AT15 span cases;
    - cross-unit references;
    - empty input and zh input.

##### 23. `tests/capabilities/test_lesson_units.py` (Create)
*   **Proposed Changes**: Python against the fixtures (AT1, AT15), the "never raises" check, and the id stability cases (AT2: strip, think tags, zh repair).

##### 24. `web/lib/lesson-units.ts` (Create)
*   **Type / Scope**: A pure TS module that imports only from `lib/` and `shared/` (dependency-cruiser `lib-does-not-depend-on-ui`, recon_web §9).
*   **Proposed Changes**: `splitUnits(content)` (the TS port of TP2.1), `sliceByCodePoints`, `validateLessonUnits(meta, content)` (the TP2.6 validation), and `reconcileUnits(provisional, settled)`, which returns `match` or `rebuild`.

##### 25. `web/tests/lesson-units.test.ts` (Create, node:test)
*   **Proposed Changes**: Reads `../../tests/fixtures/lesson_units_cases.json` (A7) and asserts identical output (AT1, AT15); covers validation (AT20) and reconciliation decisions.

##### 26. `web/features/chat/ChatStateAdapter.tsx` (Modify)
*   **Proposed Changes**:
    - **`MessageItem`** (:325-347) gains `lessonUnits?`, `lesson?` and `lessonSummary?`.
    - **Hydration.** `hydrateMessages` (:1962-2012) stores `rawContent: raw` for assistant rows. Today raw is dropped after the display normalisation at :1990-1994. It also copies the three metadata keys.
    - **`RECONCILE_TURN`** (:446-452, :1287-1311) also carries `lessonUnits` from the DONE metadata read at :2177-2187.
    - **Cancel.** `cancelStreamingTurn` (:3251-3290) calls `loadSessionRef.current?.(sessionId, {revalidate: true})` after `STREAM_END(cancelled)`. The callback has empty dependencies, so it uses the ref (recon_web §1). Exploration stays disabled until the refetch lands.

##### 27. `web/components/chat/home/LessonUnits.tsx` (Create)
*   **Type / Scope**: React component under `components/`, as dependency-cruiser requires.
*   **Proposed Changes**:
    - Renders units from `rawContent` plus spans. Each unit's slice goes through `AssistantResponse`, so the existing transforms (`components/common/AssistantResponse.tsx`) apply per unit (TP2.5).
    - Explore button revealed on focus, hover or tap; roving `tabindex`; `Enter` to explore; Escape stack.
    - The `next` unit is not explorable.
    - Provisional state while streaming.
    - Reconciliation (TP2.6).
    - An error boundary that falls back to `<AssistantResponse content={msg.content}>`.

##### 28. `web/features/chat/messages/ChatMessageList.tsx` (Modify)
*   **Proposed Changes**:
    - At the two text-rendering sites, the segment-layout answer block (:1181-1190) and the plain body (:1193-1200), render `LessonUnits` instead of `AssistantResponse` only when the reader flag is on, the session has `lesson_mode`, and the message is a settled or streaming assistant answer.
    - The segment case passes the segment's start offset within `rawContent`.
    - All other branches stay unchanged: process fold (:296), research (:1112), quiz (:1138) and visualise (:1053).
    - AT9 asserts that lesson text never lands in `ProcessBody`.

##### 29. `web/components/quiz/QuizFollowupTabBody.tsx`, `ChatWorkspace.tsx` (Modify)
*   **Proposed Changes**:
    - **Units in tutor replies.** Tutor replies with `lesson_units` render through `LessonUnits` instead of `MarkdownRenderer` (:368, :389).
    - **Nested selection.** The tutor body gets its own selection handler, reusing the ChatWorkspace handler logic, now extracted to a shared hook in `hooks/`. It opens a nested tab whose `parentSessionId` is the tutor's child session.
    - **Breadcrumb** from the anchor chain, with Back and **Return to lesson**: scroll the main container to `[data-chat-message-id=<root source>]` and the unit `[data-unit-id]`, then `focus()`.
    - **Depth.** At depth 3 the Explore button is hidden (TP3.3).

##### 30. Lesson-mode opt-in control (Create or Modify; location is OD1)
*   **Proposed Changes**: Writes `preferences.lesson_mode` through `updateSessionLessonMode`. It is shown only when the reader flag is on.

##### 31. Spec and test updates for PR2
*   **Specs:** `spec/backend/capabilities-index.md` and a new `capabilities-lesson.md`, `core-core.md`, `api-contracts.md`, `services/session-turns.md`, `spec/web/lib-rendering-utilities.md`, `components-common.md`, `features-chat.md`, `tests.md`.
*   **Tests:**
    - AT2, AT9, AT16, AT17, AT18 (new `tests/services/session/test_lesson_insert_paths.py`, using `SQLiteSessionStore(tmp_path)` as `test_turn_runtime_subscribe.py` does), AT19 and AT20.
    - Vitest `web/tests/lesson-units-render.spec.tsx` and `lesson-units-reconcile.spec.tsx`.

#### PR3 — generation (Stage 3)

##### 32. `deeptutor/capabilities/lesson/loop.py`, `prompts/{en,zh}/lesson.yaml` (Create)
*   **Proposed Changes**: `LessonLoopCapability` with `name = "lesson"` and `owned_tools = ()`, and all five protocol methods (`protocol.py:38-135`; the pipeline calls `pre_loop_seed` and `augment_kwargs` unconditionally, `pipeline.py:875-880`).
    - **`is_active`** requires all of: the generation flag; `metadata["lesson_mode"]`; not `mastery_mode`; not `immersive_reading_mode`; no `partner_group`; and not a partner-authoring turn.
    - **`system_block`** renders the TP4.2 rule (prompt P2 from the spike Addendum, unless OD4 changes it) plus the TP4.5 summary when it is present.
    - **Prompts** are loaded with `importlib.resources`, following the reading pattern (`reading/capability.py:~75`).

##### 33. `deeptutor/capabilities/registry.py` (Modify)
*   **Proposed Changes**: Add `LoopCapabilitySpec("lesson", "deeptutor.capabilities.lesson.loop:LessonLoopCapability")` to `BUILTIN_LOOP_CAPABILITY_SPECS` (:46-87).

##### 34. `deeptutor/capabilities/lesson/summary.py` (Create)
*   **Proposed Changes**: `async def build_exploration_summary(store, session_id, stretch_message_id) -> SummaryResult` implements TP4.5:
    - **Sources:** `list_child_sessions`, recursing for depth; `turn_status` stamps; and the active path (SQLite) or `summary_branch_scope = "unknown"` (PocketBase).
    - **Budget:** `count_tokens` (`context_builder.py:103`).
    - **Output:** text plus counts. It is deterministic, and golden-file tested (AT6).

##### 35. `deeptutor/core/turn_request.py`, `executor.py`, `request_preparer.py` (Modify)
*   **Proposed Changes**:
    - **Request field.** Add `lesson_continue: LessonContinue | None` (`{stretch_message_id: str}`) to `TurnRequest`.
    - **Building the summary.** In the executor, when it is set and the generation flag is on, build the summary and put it in `UnifiedContext.metadata["lesson_summary"]`. Store it on the Continue user row's metadata (the dict at `executor.py:884-904`).
    - **Marker.** Detect the TP4.3 marker on both insert paths, then set `metadata.lesson`.
    - **Server-side gate.** If the generation flag is off, both fields are ignored, at `request_preparer.py:~167` next to the existing settings read.

##### 36. `web/features/chat/model/start-turn.ts`, `controllers/buildStartTurnInput.ts` (Modify)
*   **Proposed Changes**: Add `lessonMode` and `lessonContinue` to `StartTurnInput` (:14-65), and map them to snake_case in `buildStartTurnInput` (:51-122). The tutor thread's hand-built `start_turn` (`QuizFollowupContext.tsx:488-496`) does not send them.

##### 37. `web/components/chat/home/LessonContinue.tsx` (Create), `ChatMessageList.tsx` (Modify)
*   **Proposed Changes**:
    - The Continue control renders under the last marked stretch on the active path once the turn has settled. It is disabled while a turn is active.
    - It sends "Continue the lesson." (i18n) with `lessonMode: true` and `lessonContinue`.
    - The Continue user row renders as a compact divider.

##### 38. `tests/evals/lesson_adaptation/` (Create)
*   **Proposed Changes**: The E2 harness: 10 scripts, two arms, the judge rubric, and blind export files for the human review (TP7). Automated and human results are reported separately.

##### 39. Spec and test updates for PR3
*   **Specs:**
    - `spec/backend/agents-loop.md`;
    - `capabilities-lesson.md`;
    - `capabilities-prompts.md`;
    - `spec/README.md` (loop extensions 14 → 15);
    - `api-contracts.md`;
    - `spec/web/features-chat.md`.
*   **Tests:**
    - AT6 (`tests/capabilities/test_lesson_summary.py`);
    - AT7 (`tests/capabilities/test_lesson_loop.py`, pattern `tests/capabilities/test_loop_registry.py:30-40`);
    - AT8;
    - AT23;
    - AT13 (E1 and E2 runs, recorded in `spec/egm/`).

### Feature flags

| Flag | Default | Turns on | Off means |
|---|---|---|---|
| `lesson_experience.explorations` | false | Anchors, `/explorations`, reattach, the duplicate rule, wider triggers | Today's Selection Tutor behaviour |
| `lesson_experience.reader` | false | Units at insert, the unit renderer, nesting, the `lesson_mode` preference control | Plain Markdown; no `lesson_units` written |
| `lesson_experience.generation` | false | The `lesson` extension, the marker, Continue, the summary | Lesson requests answered as today |

The flags are exposed to the web on `GET /api/sessions/capabilities`. The server re-checks each one, so the web flag only hides UI.

### Rollback procedure (operational)
1. **Generation:** set `lesson_experience.generation=false`, or the env override `DEEPTUTOR_LESSON_GENERATION=0`. No restart is needed, because settings are read per call (recon_backend §7).
2. **Reader:** set `lesson_experience.reader=false`. Existing `lesson_units` stay in metadata and are ignored.
3. **Explorations:** set `lesson_experience.explorations=false`, only for defects in that area. Anchors stay in `preferences_json` and are ignored.
4. **Code revert** of PR3, PR2 or PR1 in reverse order. All stored keys are additive and unread by older code. Regenerating contracts is part of the revert.

### Verification Plan

*   **Before PR1:** run and record AT14 (`spec/egm/baselines.md`).
*   **Per PR, backend:** `pytest tests/services/session tests/api tests/capabilities tests/core tests/config`, `python scripts/check_architecture.py`, `python scripts/export_frontend_contracts.py --check`.
*   **Per PR, web:** `cd web && npm run check:fast`, which runs contracts, architecture, typecheck, node tests, vitest, lint and i18n.
*   **End to end:** AT10–AT12 per OD2.
*   **Live evaluations:** E1 at Stage 0 and before Stage 3, E2 before Stage 4, with human review.
*   **Reporting:** results are reported as actual command output. Failures that predate this work are listed separately, with their pre-PR1 output.

--------------------------------------------------------------------------------

## Owner decisions (recorded 2026-10-29)

| # | Decision | Recorded choice | Where it lands |
|---|---|---|---|
| OD1 | Rollout control | Per-session opt-in, at first only in development and internal testing. The three server flags stay independent and off by default. | TP4.1, PR2 item 30 (the control is shown only when the reader flag is on and the deployment is marked internal) |
| OD2 | End-to-end tests | Build the smallest deterministic fixture that runs the real web app and backend with scripted model output and stream timing (TP14). Live-Azure runs (E1, E2) are kept as additional evidence and never replace the fixture. | TP14, AT10–AT12, PR1 test infrastructure |
| OD3 | Release gates | The TP12 thresholds are kept provisionally. Every gate states its numerator, denominator, minimum sample, window and action. Too little data counts as `insufficient_evidence`, not a pass. | TP12 |
| OD4 | Activation | Activation and generation are separated, routing is conservative, and ambiguous requests stay ordinary. The current stretch wording does not ship until E1 shows activation separately on lesson, ordinary and ambiguous prompts. | TP4.2, TP7 E1 |
| OD5 | Exploration depth | A maximum of 3, enforced on the server (`request_preparer`). | TP3.3, PR1 item 6 |
| OD6 | Human review | At least 20 blinded pairs before broad rollout, with the review criteria fixed in advance (the four E2 questions). The reviewer has not written the prompts, where practical. Human results are reported separately from automated ones. | TP7 E2, R8 |
| OD7 | PocketBase | Limits are accepted only with enforced safety rules: no unit-anchored writes on string ids, no branch claims, no wrong-message grounding, and tests. Full parity is deferred. | TP3.6 |
| OD8 | Translations | en, zh, de and pl for Slice 1; fr and uk are explicitly deferred. **Verified compatible with the product's language contract:** the UI offers all six, but its own code marks fr and uk as "deliberately partial" with English fallback and coverage floors (`web/i18n/languages.ts`, `web/scripts/i18n_audit.mjs:94-100`). Marker detection is limited to en and zh replies (TP4.2). | PR1 and PR2 locale items |

**What is authorised now (owner, 2026-10-29):**
- PR0 in full.
- Non-destructive reconnaissance and test infrastructure for PR1, including the deterministic fixture.

All feature flags stay off. PR1's product behaviour, PR2, PR3 and any rollout are **not** authorised until routing behaviour, anchor safety and the release criteria are shown to be explicit in this document and the owner approves.

**Decision status:**
- OD1, OD2, OD4 and OD7 gate the behaviour they affect.
- OD3, OD5, OD6 and OD8 are bounded defaults, to be reviewed against evidence.

### TP14. Deterministic end-to-end fixture [OD2; smoke implemented 2026-10-29]

**Status.**
- **Implemented:** `deeptutor/testing/turn_fixture.py`; the seam in `build_openai_client`; the title fallback; the bind guards in `serve`, `run_server` and `launcher`; `web/scripts/e2e-fixture-stack.mjs`; the `lesson-journeys` Playwright project; and one smoke test in `web/tests/e2e/lesson-journeys.audit.ts`, in which a scripted stretch streams and a Selection Tutor thread is served by the same fixture.
- **Verified:** `tests/testing/test_turn_fixture.py` passes (5 tests). The Playwright smoke passed in 12.7 s. Teardown leaves no listening port and no temp home. Lint, typecheck and `check_architecture` pass.
- **Not yet built:** E2E-1 to E2E-8 depend on PR1–PR3 product behaviour.

- **What it is.** A backend test mode, enabled only when `DEEPTUTOR_TURN_E2E_FIXTURE=1` (the switch the existing `critical-turns` project already checks, recon_web §6), that replaces the chat model with a scripted provider.
  - The script is chosen by a marker in the user message, for example `[[e2e:lesson-recursion]]`.
  - It streams fixed content in fixed chunks with fixed delays.
  - Everything else is the real path: the web app, the WebSocket, `TurnApplicationService`, the executor, the store (a temporary `DEEPTUTOR_HOME`), the Selection Tutor and the explorations endpoint.
- **Safety.** It is never active unless the environment variable is set. The server refuses to start in fixture mode with a non-loopback bind address, and the fixture provider is not registered in the normal provider catalog.
- **Journeys** (each one is a Playwright test):
  - **E2E-1:** start a lesson; receive a streamed stretch; units become explorable at DONE.
  - **E2E-2:** select a unit and open the Selection Tutor.
  - **E2E-3:** select inside the tutor's reply, open a nested thread, go Back, then Return to lesson. Nested units render in `QuizFollowupTabBody`.
  - **E2E-4:** reload; the thread is recovered through `/explorations` with no duplicate child session.
  - **E2E-5:** Continue; the request carries the expected server-built summary, asserted through the stored user-row metadata.
  - **E2E-6:** cancel mid-stretch; the stored partial reply has valid `lesson_units` and `turn_status=cancelled`.
  - **E2E-7:** regenerate and delete the source; the anchor becomes `source_deleted` and never attaches to the new reply.
  - **E2E-8:** direct-answer scripts stay ordinary chat, with no marker and no Continue.
- **What it does not show.** It proves mechanics, not model behaviour or teaching quality. Those stay with E1 and E2 on the live deployment.

## Evidence behind the acceptance criteria

| Goal / test | Evidence available now | Still unproven, and how it gets proven |
|---|---|---|
| G1 stretches (AT13) | S1, P1 and P2: 12 of 12 and 12 of 12 lesson prompts ended with `Next:` (spike Addendum) | Held-out E1 at ≥ 90% |
| G2 units 3–8 (AT1, AT13) | S2: 24 of 24 stretches within 3–6 with v2; qualitative review found no cross-concept merges | Held-out E1 distribution, over-8 rate and a qualitative sample |
| G3 identity (AT2, AT15, AT17, AT18) | F6/F7 verified sources of stream-to-store differences; TP2.2 removes whitespace from the hash | Fixture and insert-path tests, not yet written |
| G4 explore and return (AT10, AT21) | F1–F3 verified the current gaps; the hydration path is reusable (A3 verified) | Component tests plus OD2 end-to-end |
| G5 adaptation (AT6, AT13) | None yet. The summary is specified deterministically (TP4.5) | E2 automated screening plus blind human review (OD6) |
| G6 ordinary chat (AT13, R1, R3) | 0 of 24 direct prompts marked (P1 and P2); ambiguous risk shown (S3) | Held-out E1 against the Stage 0 baseline, using the OD4 threshold |
| G7 safe failure (AT9, AT18, AT20) | Cancel-path `suppress(Exception)` verified (`executor.py:1295`); fallback design (TP2.4, TP2.6) | Tests, not yet written |
| G8 latency (AT13, R4) | Spike first token for lessons: 2.4 s median, direct model call only | Stage 0 baseline over WebSocket, then R4 |

--------------------------------------------------------------------------------

*Drafted with EGM*

--------------------------------------------------------------------------------

*Drafted with EGM*
