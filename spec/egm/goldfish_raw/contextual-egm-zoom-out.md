# Zoom-out (YAGNI) brainstorm: contextual learning controls and semantic styling

Reviewer: egm-zoom-out (Sonnet, high effort). Raw report, saved verbatim as returned (2026-10-30).

Verdict: the owner's goal is mostly reachable without a floating explanation surface, a new server action list, or a semantic-colour system. Build the smallest step first: an action menu that opens the existing side panel with the action already chosen. Measure that before building anything bigger.

**What the code already does (verified in code)**

1. Home chat selection already works on every message, not just lesson mode.
   - `ChatWorkspace.tsx:1699-1766` reads the selection and finds the message via `[data-chat-message-id]`.
   - It rejects selections that span two messages (1727-1732).
   - It already handles edge clamping and flips the button above the selection when there is no room below (1747-1757).
   - Nothing there checks lesson mode.

2. Little Aven's replies already have the same single affordance.
   - `QuizFollowupTabBody.tsx:203-229` provides "Ask Little Aven" inside the tutor body.
   - It is gated by `canNest`, which includes `depth < MAX_EXPLORATION_DEPTH` (174-180).
   - At the depth limit the affordance simply does not appear.

3. Duplicate threads are already prevented.
   - `selection-tutor.ts:73-95` keys a thread on (message id, quote, unit id).
   - `SessionViewerPanel.tsx:643-656` reuses the existing child session.
   - Several actions on one passage therefore already land in one thread.

4. "Actions as turns" needs no new infrastructure.
   - Little Aven threads are ordinary chat sessions, and `QuizFollowupContext.tsx:203` exposes `sendMessage(input)`.
   - Assumption, not checked: the tab can auto-send a first message and still attach `selection_tutor_context`, which is built in `SessionViewerPanel.tsx:613-628`. The tab body would need a small "initial message" hook.

5. The reader already has a fixed action list, and it lives in the client.
   - `reading-passage-prompts.ts:85-115` defines Explain, Translate and Guide as localised message strings.
   - `ReaderPane.tsx:814-850` turns them into `PopoverAiAction` chips (`key`, `label`, `title`, `onClick`).
   - `AnnotationPopover.tsx:49,92-93` shows 3 chips inline and the rest behind ⋯.
   - There is no server-side action registry. The server sees an ordinary user turn.

6. Formula selection grounding is already built.
   - `selection-tutor.ts:135-147`: a selection inside one KaTeX root becomes the whole formula's TeX, wrapped in `$`/`$$`.
   - The owner's "approve as a requirement" is mostly done. Only multi-formula and partial-edge cases need tests.

7. Unit kinds are already structural and are the only roles the app reliably knows.
   - `LessonUnits.tsx:179` emits `data-unit-kind`.
   - Per `spec/egm/design_draft.md`, Slice 1 deferred model-typed roles.
   - `globals.css` has `--success-surface`, `--warning-surface` and `--info-surface` (12 matches). I did not check which are used for what.

**Findings**

**F1. Floating explanation surface that expands into the side panel (Major, probably cut).**
- Why it needs to exist: it protects "not losing place". But in Home chat the side panel is already beside the message, so the learner's place is not lost. The reading experience that panel would replace is a separate surface.
- What it costs: a second renderer for streaming Markdown, KaTeX and Mermaid replies, and two views of one thread (latest answer versus history). Challenge 1 asks about "no duplicate conversation state", and the cheapest way to meet it is to have only one view.
- Alternative: the menu opens or focuses the existing tutor tab and sends the action. The panel's thread is the history.
- The real gap is on narrow screens, where the panel may cover the message. That is a layout problem, solved by the existing mobile sheet behaviour. Assumption: I did not verify how the panel behaves at narrow widths. Check this before deciding the floating surface is needed.
- Defer the floating surface until a usability check shows the panel round-trip loses the learner's place. Do not build it speculatively. Also, no evidence has been established that the current flow is inadequate, so the owner's own brief gives no mandate for the heavier version.

**F2. Server-validated fixed action list (Major, downscope).**
- The reader's precedent (item 5) validates nothing server-side. Actions are client strings sent as a normal turn.
- A server list adds a new payload field, a new `executor.py` branch and contract updates for little gain. Prompt injection through the selection text is the same risk with or without it.
- The "never offer an action the system cannot fulfil" rule is a client rule: show Derive only on formula units or a TeX selection, Practice only where the source allows it. That needs no server checks.
- Server validation becomes worthwhile only if actions need different server behaviour, such as a different capability, tools or model. A single action label in the request metadata for logging would be cheaper. Defer it.

**F3. Generic primitive extraction from `AnnotationPopover` (Major, defer extraction, copy the shape).**
- The popover is 408 lines and is coupled to annotations (`onHighlight`, `onUnderline`, `onNote`, `onCitation`, colours).
- Extraction touches the reader, which has a fixed, subtle bug (`ReaderPane.tsx` ~200-225). The owner already demands reader regression tests for it.
- The Home menu needs only chips, ⋯ overflow, clamping and a mobile sheet. For slice 1, reuse the `PopoverAiAction` type and the 3-chips-plus-⋯ rule. If the menu stays a simple chip row it needs no popover-internals extraction.
- Extract only when a third consumer exists. Today there are two selection UIs (Home chat and tutor body) with near-duplicate code, which is mild evidence for sharing a small hook (selection → text, message, rect). Do not make the reader depend on it yet.

**F4. Two features in one slice: contextual controls and semantic styling (Blocker for scope, split them).**
- They share no code path and no failure mode. Controls fail on interaction, such as lost selection and focus. Styling fails on contrast, themes (including translucent glass) and role accuracy.
- Bundling them makes the experiment unreadable: you could not tell which one changed the experience.
- Ship styling, if at all, as a separate slice.

**F5. Broad semantic taxonomy and "model-labelled" roles (Major, cut Layer C entirely now).**
- Layer A already exists as `data-unit-kind`, but only in lesson mode.
- Layer B (trusted application roles) is barely populated. Which roles does the app actually know outside lesson mode? In ordinary Home chat replies, almost none beyond Markdown structure such as code blocks, tables and formulas.
- Layer C has a stated precondition: a precision evaluation with thresholds set in advance. Do not build token scaffolding for roles with no producer.
- Smallest honest version: roughly 2-3 structural token groups (formula, code, table) that fit the existing surface/border pattern, if the owner wants any styling at all.
- Weigh the evidence in `contextual_learning_design_research.md` §2: signalling gains are modest, colour psychology is weak, and wrong or ubiquitous cues add noise. It supports restraint.
- Cost to avoid: four themes × several roles × surface/foreground/border/accent, plus contrast checks. Glass needs composited-colour checks (§1), which are expensive to prove. Even 3 roles × 4 themes is 12 contrast audits.
- Recommendation: defer all of it and revisit it as its own slice.

**F6. Depth limit, Challenge 3 (Nit; the owner's framing overstates the problem).**
- Verified: the server limit is `explorations.py:28,167-169` (depth > 3 raises). The client already hides nesting at the limit (`QuizFollowupTabBody.tsx:174-180`).
- The owner's "removing the menu feels broken" is the current behaviour, but nothing breaks silently.
- Minimal graceful boundary: at the limit, show one disabled line such as "Depth limit reached: continue in this thread by typing", which goes through the existing composer. Plus a 4.1.3 live announcement.
- Do not add a new depth tier or silent re-parenting.
- Strongest counter-argument to the minimal path: a disabled affordance on a selection is still an affordance. Hiding it may feel "broken", and that is the owner's point.

**F7. One thread per passage, Challenge 2 (Nit, mostly satisfied).**
- Same quote and message means the same thread (`selection-tutor.ts:85-94`). Two passages in the same message are independent threads.
- Gap: the key is the exact normalised quote capped at 500 characters. A slightly different selection of the same sentence opens a different thread. This is existing behaviour and is acceptable. Do not widen it into fuzzy matching.
- "Latest versus full history" only matters if you build the floating surface (F1).

**F8. Challenge 5, interaction states (Major, check before building).**
- Selection loss: `ChatWorkspace.tsx:1805-1806` clears selection on action. That is correct for opening the panel, but a menu with several actions must not clear it until one is chosen.
- Keep in mind the known bug in `ReaderPane.tsx` ~200-225, where dismissal cleared the selection before a click landed.
- Debounced `selectionchange` (`ChatWorkspace.tsx:1770-1791`) is the existing mobile path. Long-press competes with the native menu, so the existing reader approach (a bottom sheet below 768px) should be copied, not reinvented.
- Keyboard and screen-reader support has no analogue in the current button beyond a plain focusable element. A menu needs Escape, arrow keys and focus return. I did not verify the reader popover's keyboard behaviour past its header comment.

**F9. Challenge 6, outcomes and cost (Major, keep it small).**
- Interaction reliability can be tested with automated unit and interaction tests. These are deterministic and free: selection to menu to action to correct thread, with no duplicate session, correct TeX, depth limit, and no selection loss.
- Explanation quality needs a human or LLM judge. Under the project cost rule (live evals default to 4-5 prompts; larger runs need owner approval each time), use 4-5 fixed prompts: one formula, one code block, one table, one plain paragraph, and one Little Aven reply. Run each action once. Do not widen it.
- Learner experience: report engagement (actions per message) and any feedback separately. Per the owner and research §3, more explorations may mean confusion, so never present it as learning gain.
- Anti-pattern to avoid: designing measurement for the floating surface and Layer C colours that will not exist in slice 1.

**Strongest counter-argument to my own recommendation**

The owner's goal is "finer control without losing place". A menu that opens a side panel and sends a message is barely different from today's "Ask Little Aven" button plus typing. If that is true, the experiment may show no improvement and stall the initiative.
- My answer is that the menu still reduces effort to one click per action (research §3, hypothesis only, untested).
- A floating answer in place may feel better, but that is a hypothesis too, and it is not safe to build the expensive version to test it.
- The cheap version tells you whether one-click actions change usage. The floating surface can then be a measured second step.

**Minimum viable slice**

1. A flag-gated action menu in Home chat and in the Little Aven body. It replaces the single "Ask Little Aven" button only when the flag is on. It uses the `PopoverAiAction` shape, 3 inline chips plus ⋯, and the reader's mobile sheet approach.
2. A client-side action list of roughly 4 actions: Explain, Simplify, Example, plus Derive when the selection resolves to TeX. Practice is optional and not in slice 1. Messages are localised strings, like `passagePrompts`.
3. Choosing an action opens or focuses the existing tutor tab through `openSelectionTutorTab` and auto-sends the action message as a normal turn. No new server payload. Reuse the existing thread rule.
4. Depth-limit boundary: a single disabled line with a live announcement. Escape and focus return for keyboard users.
5. Tests: the formula-TeX cases, selection-not-lost-until-action, no duplicate thread on repeated actions, and the depth limit. Then 4-5 live prompts for explanation quality.
6. Flag: new, off by default. Check whether it must depend on `lesson_experience.explorations`, which gates the tutor tab and its thread lookup. That is probably required, so keep the owner's dependency.

**Defer**

- The floating answer surface and its expansion into the side panel.
- Server-side action list and validation.
- Extracting `AnnotationPopover` primitives. At most share a small selection hook, without touching the reader.
- Practice, since it implies a generated problem with no grading or mastery record. Its scope is bounded, but it can wait.
- The whole semantic colour system, Layer C, and the per-role four-theme token matrix. If styling goes ahead, start with 2-3 structural groups as a separate slice.
- Fuzzy thread matching and any new depth tier.

**Files relevant (all verified)**
- `web/features/chat/components/ChatWorkspace.tsx` (1699-1829)
- `web/components/chat/home/SessionViewerPanel.tsx` (566-720)
- `web/components/quiz/QuizFollowupTabBody.tsx` (163-229)
- `web/lib/selection-tutor.ts`
- `web/lib/reading-passage-prompts.ts`
- `web/components/reading/AnnotationPopover.tsx`
- `web/components/reading/ReaderPane.tsx`
- `deeptutor/services/session/explorations.py` (28, 167-169)
- `deeptutor/services/session/turns/request_preparer.py` (722-745)
