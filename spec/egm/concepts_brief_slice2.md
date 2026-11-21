# Contextual learning controls and semantic content styling (Slice 2)

* **Author:** shuva.b@dsetconsulting.com
* **Date:** 2026-10-30
* **Status:** brainstorm brief, after a six-lens Goldfish review. Not approved for implementation.
* **Predecessor:** Slice 1 brief, preserved at [concepts_brief_slice1.md](concepts_brief_slice1.md); Slice 1 design at [design_draft_slice1.md](design_draft_slice1.md).
* **Evidence:** review context [research/contextual_learning_review_context.md](research/contextual_learning_review_context.md); design research [research/contextual_learning_design_research.md](research/contextual_learning_design_research.md); six raw reviews `goldfish_raw/contextual-egm-*.md`; synthesis [goldfish_raw/contextual_learning_brainstorm_synthesis.md](goldfish_raw/contextual_learning_brainstorm_synthesis.md).

## Overview

**What it is.** When a learner selects text in a Home chat reply, a small menu appears beside the selection. It offers a few learning actions that fit what was selected: Explain, Simplify, Example, Analogy, and "Derive step by step" when the selection is a formula. The free-text "Ask Little Aven" stays as the last item. Choosing an action sends one turn to Little Aven, the existing exploration tutor, about exactly that passage. The answer appears in the passage's existing Little Aven thread, and the learner returns to the same place in the lesson.

The second part is a semantic content system: one shared set of design tokens that gives each kind of educational content a consistent, accessible look in all four themes. It only styles content whose type the application actually knows.

**Who it is for.** Learners in Home chat, in lesson mode or in ordinary chat. Later, Little Aven's own replies get the same menu.

**Why.** This is a product-direction choice, not a fix for a proven problem. The aim is to give learners finer control over what gets explained, how, and how deeply, while they keep their place. Nobody has shown that today's "Ask Little Aven" button plus typing is inadequate, and this brief does not claim it. Whether one-click actions change how learners explore is the first thing the slice should measure.

**What it is not.** It is not a second tutor, and it does not add a new conversation store. It does not change the Slice 1 decision against model-chosen unit types. It does not colour content by guessing what that content is.

## Analysis

Six Goldfish reviewers (design, codebase details, zoom-out, comprehension, implementation readiness, structure) read the code and the Slice 1 decisions. All six support extending the existing tutor; none found a Blocker in the direction. Their main findings, after deduplication and the owner's own checks, follow. "Verified" means read in the code with file and line; everything else is marked as an assumption.

### What already exists (verified)

- **Selection in Home chat.** Any selection of two or more characters inside one message shows one "Ask Little Aven" button (`web/features/chat/components/ChatWorkspace.tsx:1699-1766`, button at 2737-2752). Mouseup, pointerup, keyup and a 150 ms debounced `selectionchange` trigger it.
  - It works on every message role, including the learner's own messages. It is not limited to lesson mode.
  - Clicking it clears the selection (1805-1806).
- **Selection in Little Aven replies already works.** A near-copy of the same button sits in the tutor body (`web/components/quiz/QuizFollowupTabBody.tsx:203-245`, 513-530). It has no `selectionchange` listener, so touch long-press and keyboard selection do not trigger it there.
- **One tutor path, end to end.**
  1. The selection opens a tab (`SessionViewerPanel.tsx:636-715`).
  2. The first message the learner types creates the child session.
  3. On the server, `request_preparer.py:670-745` resolves the selection, checks that the quote occurs in the stored source message (`_turn_runtime_shared.py:1306-1352`), and writes the `exploration_anchor` once (`explorations.py:164-196`).
  4. Thread state lives in one React context keyed by `questionKey` (`QuizFollowupContext.tsx`), which wraps the whole chat workspace. A second view of a thread can read the same state.
- **Thread reuse is keyed on the exact quote.** A thread is reused when the source message, the normalised quote (first 500 characters) and the unit id all match (`web/lib/selection-tutor.ts:73-95`).
  - Several actions on an identical selection already land in one thread.
  - A slightly different selection of the same sentence opens a new thread.
- **Formula selections already resolve to TeX.** `textFromDomSelection` (`selection-tutor.ts:126-174`) returns the whole formula's TeX when the selection is inside one KaTeX root, and replaces each formula with its TeX in mixed selections. A selection that starts or ends inside a formula has no test.
- **Depth limit.** Depth is capped at 3 on the server (`explorations.py:28, 167-169`, a bare `RuntimeError`) and mirrored on the client (`QuizFollowupTabBody.tsx:58, 174-180`). At depth 3 the button simply never appears and nothing explains why.
- **Reader popover.** `web/components/reading/AnnotationPopover.tsx` (408 lines) has the parts this feature needs:
  - an action-chip row (3 inline chips, the rest behind ⋯);
  - window-edge clamping;
  - a mobile bottom sheet with drag-to-close;
  - Escape and outside-click dismissal.

  But its annotation tools render unconditionally (172-220), so the chip row cannot be used alone. `ReaderPane.tsx:205-214` records a fixed bug in which dismissing the popover cleared the selection before a click landed. Four reader test files cover it, two of which may pin source text.
- **Units and kinds.** Lesson units carry structural kinds only: section, paragraph, list, formula, code, table, quote, and `next` (`deeptutor/capabilities/lesson/units.py`). Units exist on Home replies only in lesson mode, and on Little Aven replies when the reader flag is on. Ordinary Home replies have no units, so their structure is known only from the rendered page (KaTeX, code blocks, tables, Mermaid).
- **Themes and tokens.** Four theme blocks in `web/app/globals.css`: cream (`:root`, line 91), `.dark` (127), `.theme-snow` (166) and `.theme-glass` (203). Glass surfaces are translucent `rgba`. Only status tokens (`--success`, `--warning`, `--info`, with `-foreground` and `-surface`) exist; there are no content-role tokens. Tailwind maps tokens in `web/tailwind.config.js` and scans only one file in `lib/`, so class strings built elsewhere in `lib/` are purged.

### Gaps the review found

| # | Finding | Evidence | Severity |
|---|---|---|---|
| 1 | **Dead ends.** A second action while a thread streams is dropped with no message (`QuizFollowupContext.tsx:503`, verified). Selecting inside a not-yet-saved tutor reply shows a button that does nothing (`QuizFollowupTabBody.tsx:184`). At depth 3 the control vanishes. | Verified | Blocker for the interaction |
| 2 | **The new flag must be enforced on the server and depend on `explorations`.** With `explorations` off, `build_exploration_anchor` returns before the depth check (`explorations.py:164-169`, verified), so there is no anchor, no depth cap, and no thread reuse. The capabilities model `LessonExperienceFlags` is hand-written (`deeptutor/api/routers/sessions.py:42-45`, verified), so a new key is silently dropped from `GET /api/sessions/capabilities` unless it is added there. | Verified | Blocker |
| 3 | **How the action travels is undecided.** `TurnRequest` rejects unknown top-level fields (`turn_request.py:147`, verified): a new top-level field is typed and guarded by the contract check, but an older server rejects it. `selection_tutor_context` is an untyped dict (`turn_request.py:222`, verified) whose unknown keys are dropped by a whitelist (`_turn_runtime_shared.py:1170-1206`): safe across versions, but untyped. | Verified | Blocker (decision) |
| 4 | **Tutor turns are not tool-free.** The tutor blocks auto-mounted built-ins (`allowed_builtin_tools=[]`, `executor.py:962`), but still passes `enabled_tools=payload.get("tools")`. The tool composer says the whitelist "never adds tools… User-toggled tools… are unaffected" (`deeptutor/agents/_shared/tool_composition.py:214-221`, verified). The web sends `tools: []` (`QuizFollowupContext.tsx:526`), but the server does not enforce it. A crafted request could mount tools on a turn whose context includes learner-selected text. | Verified by the owner's check | Major (security) |
| 5 | **Selected text is not fenced.** `_format_selection_tutor_context` (`_turn_runtime_shared.py:1515-1571`) puts the source message and the selection into the system context under bracket headings, with no delimiters and no "this is data" rule. On PocketBase and draft ids, the source text comes from the client. | Verified | Major (security) |
| 6 | **No keyboard route, no announcements, and a mobile conflict.** The Home button has no focus handling, no Escape handling and no live region. It renders after the messages, so Tab order probably reaches it last (assumption). On touch, the debounced trigger can show the menu while the learner is still dragging handles, and it competes with the native selection menu. The reader solved this with a bottom sheet below 768 px; Home chat did not. | Mostly verified | Major |
| 7 | **"One thread per passage" is really one thread per exact quote.** The learner cannot tell whether a slightly different selection continues or starts a thread. | Verified | Major (design) |
| 8 | **Uncommitted activation pass.** The previous pass touches the same files (`turn_request.py`, `request_preparer.py`, executor, generated contracts). Building on it makes contract checks and rollback unattributable. | Verified | Precondition (one reviewer: Blocker) |
| 9 | **No contrast tooling** exists in `web/tests`, and axe is not a dependency. Glass needs composited-colour or rendered-pixel checks. | Partial search | Major for the colour slice |
| 10 | **No fan-out cap.** Each tutor turn carries up to a 12,000-character source excerpt (`_turn_runtime_shared.py:1213-1241`). One-click actions make parallel threads cheap. Slice 1 M14 (an in-flight and hourly cap) is still unbuilt (assumption). | Partly verified | Major |

### Answers to the six challenges

1. **Extending the tutor or building a second one?** Extend. The tutor path already carries the passage, source message, unit, anchor and depth through one context object and one server check. A floating surface can render from the same thread state the side panel uses, so neither view owns messages. The UI parts (chips, clamp, sheet) are a separate concern from the tutoring infrastructure, and the brief keeps them separate.
2. **One thread per passage.** It works for identical selections. Keep the exact-quote rule and make it visible:
   - mark explored passages on the source text;
   - show "continuing your earlier thread" when a selection matches;
   - show the latest answer plus a count of earlier answers wherever a single answer is shown.

   Keying on the lesson unit instead would be irreversible, because the anchor is written once, and units are absent from ordinary replies. It is deferred.
3. **Depth limit.** Today's silent disappearance is the failure the owner predicted. The menu should still appear at depth 3, with its actions replaced by a short statement of the limit and two routes: "Ask in this thread" (puts the quote into the thread's own text box as an ordinary message) and "Back to [parent]". It is announced to screen readers. Running menu actions as turns in the same thread is not free: every tutor turn must ground its selection in the thread's original source message (`_turn_runtime_shared.py:1343-1347`), and text from the tutor's own reply is not in that source. Deferred.
4. **Is the colour system semantic?** Only partly, and only where the app knows the type.
   - **Layer A (structure):** reliable from the renderer: code, formula, table, quote, diagram, and the lesson `Next:` line.
   - **Layer B (application-known roles):** has one honest source today, the action itself. A reply to "Example" is an example by request. It is labelled as what was requested, not as what the model achieved.
   - **Layer C (inferred roles):** stays out of tokens and renderer code until a separate precision experiment passes thresholds fixed in advance.
5. **Will it feel better in use?** Not yet demonstrable. Every reviewer flagged the same interaction states as unspecified: streaming, dead clicks, the keyboard route, touch, focus return, Escape order, and handing an answer to the side panel. They are specified in the interaction model below and must be shown working before the slice counts as done.
6. **Right outcomes?** Interaction reliability and explanation quality can be tested directly. Learner experience is reported separately and never as proof of learning. More exploration can mean engagement or confusion, so abandonment and repeat-selection signals are counted alongside usage.

### Where the reviewers disagreed (not settled by majority)

| Topic | Positions |
|---|---|
| Floating answer surface in the first slice | Zoom-out, codebase and readiness: side panel only. In Home chat the panel already sits beside the message, and one view avoids a second renderer and two views of one thread. Design: a latest-answer surface bound to the same thread state. Comprehension: a dialog with latest-plus-count that collapses to a pointer when the panel opens. |
| How the action travels | Client strings only (zoom-out, reader precedent); a key inside `selection_tutor_context` (design, codebase); a typed top-level field gated by capabilities (readiness); a typed enum through OpenAPI (structure). |
| When to extract popover primitives | First, with the reader recomposed (structure); a new shell with the reader untouched (design); after Home works (codebase); last, in its own PR (readiness); not until a third consumer (zoom-out). |
| Little Aven replies | Slice 1 (zoom-out) versus slice 2 (the other four that addressed it). |
| Ungrounded sources (PocketBase) | Allow with the existing warning label (design) versus refuse action turns (readiness). |

## Goals vs. Non-Goals

**In-scope goals.**
- **G1. One affordance per selection.** In Home chat replies (assistant messages only; learner messages are excluded), a stable selection shows exactly one small action menu. Selecting never starts generation; generation starts only when the learner picks an action.
- **G2. Content-aware actions from a fixed list.** The menu shows a few actions that fit the selected content, more behind "More", and always the free-text "Ask Little Aven". It never offers an action the server cannot fulfil. When the content type is unknown, it shows the general actions instead of guessing.
- **G3. One tutoring path.** Each action is one turn in the passage's existing Little Aven child session, with the same grounding, anchor, depth and thread-reuse rules. No new conversation store.
- **G4. Server-owned action instructions.**
  - The server holds the action registry (id, instruction text in en and zh, applicable content kinds). It rejects unknown ids and builds the instruction itself; no instruction text comes from the browser.
  - The thread shows a readable, localised label ("Simplify"); the action id is stored as additive metadata.
- **G5. Safe context.**
  - The source and the selection are fenced as data.
  - Tutor turns are forced tool-free on the server.
  - A canary test checks that instructions inside selected text are not followed.
- **G6. No dead ends.** Every enabled control works. Every disabled control says why ("Available when this reply finishes", "One answer at a time", "Exploration limit reached").
- **G7. Keep the place.** The selection survives until an action is chosen. The passage stays visibly marked. Escape and "Back" return focus and scroll to the passage.
- **G8. Accessible by keyboard, screen reader and touch.** Meets WCAG 2.2 AA:
  - 1.4.13: dismissible, hoverable, persistent.
  - 2.1.1: keyboard route to the menu.
  - 2.4.11: the menu never hides the focused element.
  - 2.5.8: targets at least 24 px.
  - 4.1.3: loading, ready, limit and error announced.
  - 1.4.10: works at 320 px.

  Below 768 px the menu is a bottom sheet (the reader's pattern).
- **G9. A semantic content system, as a separate workstream.**
  - Two separate dimensions, structural kind and semantic role, with separate token namespaces in all four themes.
  - Only roles with a reliable source get a token.
  - Every coloured role also has a text label or icon (1.4.1).
  - Contrast is measured on composited colours for glass.
- **G10. Evidence, reported in three separate levels:** interaction reliability, explanation quality (automated and human, reported side by side and never merged), and learner experience (never presented as learning gain).

**Out-of-scope non-goals.**
- A second tutor, a new session kind, or a new store.
- Model-labelled semantic roles, or any classifier call, until a precision experiment passes (Slice 1 A1, A2, A15 and O7 stand).
- Colouring ordinary prose, or colouring content whose role is uncertain.
- Practice grading, answer checking or any mastery record. "Check my understanding" is excluded for that reason.
- Running menu actions as turns in the same thread at the depth limit (needs a new grounding rule).
- Fuzzy or overlapping-quote thread merging.
- Partners, Personalized Learning, the reader, and other surfaces. The reader is changed only if primitives are extracted later, behind its own regression tests.
- Claims that any hue affects attention, mood or memory. Hues are chosen for distinguishability, contrast and fit with the existing palette (research note, section 2).

## Proposed interaction model

**States, per selection.**
1. **Selecting.** The selection is being changed. No menu appears until the selection has been stable for a short interval or the pointer is released. The interval is to be tuned on a real touch device; the current debounce is 150 ms, and the reviewers suggest about 400 ms on touch.
2. **Menu open.**
   - Desktop: anchored beside the selection and clamped to the window.
   - Below 768 px: a bottom sheet.
   - Shows up to three actions, "More", and "Ask Little Aven". Choosing an item does not clear the selection.
3. **Unavailable, with a reason.**
   - Source reply still streaming or not yet saved: "Available when this reply finishes".
   - Same thread already answering: "One answer at a time".
   - Depth 3: "Exploration limit reached", plus "Ask in this thread" and "Back to [parent]".
   - Source deleted or off-branch: the existing anchor-state wording.
4. **Running.** The passage's thread opens or is focused in the side panel and the action turn is sent. The passage gets a persistent marker (underline or number; not colour alone). "Explanation loading" and "Answer ready" are announced; individual tokens are not.
5. **Answered.** The answer is in the thread. Choosing another action on the same passage adds a turn; the thread shows each action label above its answer.
6. **Error.** The quote and the chosen action are kept, and Retry repeats the same action.
7. **Back.** Escape (menu first, then any floating view, then the panel) or "Back" returns focus and scroll to the passage marker. For free selections without a unit, the target is the marker, not the top of the message.

**Keyboard route.** After a keyboard selection, a documented shortcut opens the menu for the current selection, and the menu receives focus. The menu is a toolbar of labelled buttons (one pattern, chosen in the design). Escape closes it without losing the selection.

**Answer location.** The first slice uses the side panel (see Key Decisions, D-3). A floating latest-answer view is a later, measured step. If built, it reads the same thread state, shows the latest answer plus "N earlier answers", and collapses to a "Continued in the side panel" pointer while the panel is open.

## Content-to-action mapping

The content kind comes from one client resolver, `resolveTarget(range)`.
- On lesson messages it reads the stored units.
- Otherwise it reads the rendered page: a KaTeX root means formula; `pre > code` means code; a table cell means table; a Mermaid container means diagram.
- If unsure, it returns `general`.

The server re-checks the kind only when a unit anchor exists; elsewhere the kind is advisory. Both sides check that the action id is in the registry and that the quote is grounded.

| Selected content | First actions | Under "More" | Always |
|---|---|---|---|
| Word or short phrase (general, ≤ about 6 words) | Explain, Example, Analogy | Simplify | Ask Little Aven |
| Sentence or passage (general) | Explain, Simplify, Example | Analogy | Ask Little Aven |
| Formula (whole TeX resolved) | Explain symbols, Derive step by step, Worked example | Explain | Ask Little Aven |
| Code | Explain logic, Walk through execution, Common mistakes | Example | Ask Little Aven |
| Table or diagram | Explain, Explain relationships | Example | Ask Little Aven |
| Exercise or problem | Not detectable in chat replies: treated as "general". Hint, Similar problem and Harder problem wait until an exercise is a known structure (Layer B). | | Ask Little Aven |

The first slice ships a subset (see Key Decisions, D-5). Every action needs en and zh instruction text on the server, plus a row in the action-quality evaluation.

## Semantic content taxonomy and tokens

**Two dimensions, kept apart in data and code.**
- `kind`: structural, a closed set. paragraph, heading/section, list, formula, code, table, quote, diagram.
  - The lesson `next` marker is a pacing marker, not a structure. It keeps its existing styling and is not given a structural token.
- `role`: educational, open, optional, and carrying a provenance tag:
  - `structure` (implied by kind);
  - `app` (known by construction, for example "the learner asked for an example");
  - `validated` (a future source that passed a precision test);
  - `inferred` (never styled).

  A single function, `effectiveRole(target)`, returns a role only for `structure`, `app` or `validated`. `role` is never stored in `lesson_units`, because that metadata is written once at insert and cannot be updated later.

**Vocabulary and status.** The owner's 14 roles are kept as the extensible vocabulary. Only roles with a reliable source are active.

| Role | Source today | Status |
|---|---|---|
| Formula and derivation | Structure (KaTeX, formula unit); a "Derive" answer by request | Active (structure); request label |
| Code / procedure (code) | Structure (`pre > code`) | Active (structure) |
| Table, diagram | Structure | Active (structure) |
| Quotation / evidence (quote) | Structure (blockquote) | Active (structure, neutral treatment) |
| Example, Analogy, Simplified explanation | The action requested | Request label only (text and icon, no surface colour) |
| Summary and next step | The lesson `Next:` line | Existing styling |
| Core idea, Definition, Explanation, Intuition, Mechanism, Procedure (prose), Question and practice, Assessment, Misconception, Warning | No reliable source | Held: neutral prose |

**Token architecture.**
- In each of the four theme blocks of `globals.css`, next to the status tokens:
  - `--struct-{kind}-{surface,foreground,border,accent}` for active kinds;
  - `--role-{name}-…` only when a role becomes active.
- Not aliased to `--success`, `--warning` or `--info`, because status and content meaning must be free to diverge.
- Components emit `data-kind` and `data-role` attributes, and CSS in `globals.css` maps them to tokens. Components never choose colours, there is no class table in `lib/` (purge-safe), and theme switching needs no code.
- Restrained surfaces: low-saturation tints close to the cream and terracotta brand. Stronger accents are reserved for borders, icons and focus. Prose stays on the page background.
- The initial direction (warm, light surface with an amber border for formulas; a cool neutral for code) is a starting point for design. It is chosen for distinguishability from status colours and from each other, not for any claimed psychological effect.

**Validation.**
- A token test computes contrast for every active pair in every theme: text at least 4.5:1; borders, icons and focus at least 3:1. For glass, the `rgba` surface is composited over the worst realistic backdrop.
- A Playwright check renders real components per theme and confirms the rendered result.
- Reduced-motion and forced-colours modes keep the labels and borders.

## Acceptance criteria and evaluation

**Interaction reliability.** Deterministic: unit tests and the Slice 1 fixture stack.
- Selection to menu works for mouse, touch and keyboard.
- Zero enabled controls that do nothing.
- The selection is retained until an action is chosen.
- Two actions on one quote reuse one child session.
- A second action during streaming is disabled with its reason.
- The depth-3 boundary is shown, with no vanishing menu.
- Escape order and focus return.
- Reload restores the thread.
- The flag-off path shows today's button unchanged.
- The reader's existing tests pass unchanged.
- Partners and Personalized Learning never mount the menu.

**Explanation quality.** Live, under the cost rule.
- A default set of five prompts, one per risk: Explain on prose; Derive on a formula (must quote the whole TeX); Simplify on a Little Aven reply; Code walk-through; an injection canary.
- Automated checks where they are reliable: canary not obeyed, TeX present, reply language matches, no tool calls, the action's form present (for example, an analogy names a comparison).
- A model judge on the same deployment is screening only.
- A blinded human review, sized by the owner, is reported separately.
- Larger runs need the owner's approval each time (Slice 1 TP12).

**Learner experience.** Defined before data is collected.
- Time and steps from selection to first answer, menu versus typing.
- A think-aloud with at least five learners who have not used the feature. Can they say what each action does, where an earlier answer went, why the limit appeared, and can they return and press Continue unaided?
- Abandonment (answer closed unread) and repeat-selection rates.
- Never reported as learning improvement.

**Observability.** One server log record per action turn, in the existing `key=value` style: action, surface, depth, grounded, outcome (ok, rejected, depth_limit, ungrounded or error), and time to first byte, with no learner text. The menu funnel (shown, chosen, dismissed) has no client telemetry channel. It is accepted as a gap and proved in Playwright instead.

## Alternatives Weighed

- **A floating answer surface as the main view in the first slice.** Deferred. In Home chat the side panel already sits beside the message. A second view adds a streaming Markdown, KaTeX and Mermaid renderer, two views of one thread, and a Slice 1 O3 contradiction ("no competing panel"). It comes back as a measured second step if the usability check shows the panel round-trip loses the learner's place, especially on narrow screens (unchecked).
- **Client-composed action prompts (the reader's precedent).** Rejected for new actions. A fixed list must be enforced where the instructions are built, and client text in the instruction is an injection surface.
- **A new top-level `TurnRequest` field for the action.** Not chosen for the first slice. It is typed and contract-checked, but an older server rejects it (`extra="forbid"`). The alternative chosen keeps version skew safe and gets typing from the capabilities response instead.
- **One thread per (passage, action).** Rejected. It multiplies child sessions and Continue-summary items with no shown learner benefit.
- **Keying threads on the lesson unit instead of the quote.** Deferred. It cannot be undone once anchors are written, and ordinary replies have no units.
- **Same-thread menu actions at the depth limit.** Deferred. It needs grounding against the thread's own messages and breaks the anchor-written-once rule.
- **Removing the menu at the depth limit (today's behaviour).** Rejected. It reads as a broken feature.
- **Extracting `AnnotationPopover` first, with the reader recomposed.** Not first. It is the only step that can regress the reader, and nothing in the experience depends on it. A new shell in `web/shared/ui/selection/` is built first; the reader moves onto it later, behind characterization tests.
- **A broad colour taxonomy with every role active.** Rejected. Colour without a reliable source creates the look of precision without the evidence, and inconsistent colouring teaches mistrust.
- **Model-labelled roles (typed schema, inline marks) or a classifier call.** Held. Slice 1 evidence: inline marks under-marked in 4 of 6 lessons, the schema approach was deferred, and no extra classifier call is allowed. It may return only through a precision experiment with thresholds set first.
- **Reusing status tokens (`--info-surface`, `--warning-surface`) for content.** Rejected. Status and content meaning would be tied together.
- **Bundling the colour system with the controls in one slice.** Rejected. They share no code path or failure mode, and bundling makes the results unreadable.
- **Practice with grading or "Check my understanding".** Excluded. It drifts into assessment and mastery claims, which Slice 1 excluded.

## Key Decisions & Staging for Next Steps

**Recommended positions (to confirm or change).**
- **D-1. Precondition.** Commit or shelve the uncommitted activation pass before any code. Record the failing-test baseline (22 known backend failures, 3 load-sensitive vitest failures).
- **D-2. Flag.**
  - `lesson_experience.selection_actions`, default off.
  - Effective only when `explorations` is also on, computed on the server and exposed on `GET /api/sessions/capabilities`, with `LessonExperienceFlags` and the web type updated, plus a test that every default key is exposed.
  - A request sent from a stale tab after the flag is turned off is rejected, and the web falls back to today's button.
  - Today's button code stays until internal use proves the menu.
  - The name sits under `lesson_experience` for consistency, although the scope is all replies; renaming the namespace is a separate decision.
- **D-3. Answer location.** Side panel first; the floating latest-answer view is later and measured.
- **D-4. Action carrier.**
  - An `action` key inside `selection_tutor_context`, allow-listed in `_extract_selection_tutor_context` against the server registry. Unknown ids are rejected, not passed through as plain text.
  - The registry (ids and applicable kinds) is served on the typed capabilities response, so the web shows only actions the server supports, and the generated contract types the list.
  - The user row shows a localised label; `metadata.selection_action` holds the id.
  - The id is kept in the replay snapshot so retry and regenerate repeat it.
- **D-5. First action set.** Explain, Simplify and Example on general text; Explain symbols and "Derive step by step" on resolved formulas; "Ask Little Aven" always. Analogy and the code actions follow once the first evaluation passes. Practice comes later.
- **D-6. Security fixes, shipped with the slice.**
  - Force tutor turns tool-free on the server.
  - Fence the source and the selection.
  - Add the canary test.
  - Add one in-flight turn per thread (disabled chips) and a server cap on concurrent tutor turns per parent session.
- **D-7. Thread identity.** Keep exact-quote reuse. Add passage markers and a "continuing your earlier thread" cue.
- **D-8. Depth limit.** A visible boundary row with "Ask in this thread" and "Back to [parent]", announced; the server error stays as a backstop, and the selection and thread survive it.

**Decisions for the owner (open).**
1. Confirm or change D-1 to D-8.
2. Little Aven replies in the first slice or the second. Reviewers favour the second; the owner's scope includes them.
3. Ungrounded sources (PocketBase, draft ids): allow actions with today's warning label, or refuse action turns there.
4. The floating answer view: build only if the usability check shows lost place, or commit to it now (which supersedes Slice 1 O3).
5. Live-evaluation size (default five prompts) and human-review size.
6. Whether to fund client telemetry for the menu funnel, or rely on Playwright.
7. The colour workstream: start its token design in parallel, or after the controls slice.

**Staging.**
- **Stage 0. Preconditions.** D-1. Interaction-state sketch (menu, boundary row, panel handoff) reviewed. Evaluation sizes approved.
- **Stage 1. Server path.**
  - Flag and capabilities.
  - Action registry with en and zh instructions.
  - Allow-list, fencing, forced tool-free turns, in-flight cap, metadata label, log record, contracts regenerated.
  - Tests: unknown action rejected; flag-off rejected; same quote reuses one child; canary.
- **Stage 2. Home chat menu.**
  - A new selection-menu shell in `web/shared/ui/selection/`, with the selection trigger hook, chip row, clamp, bottom sheet, Escape and selection survival.
  - The Home button moves onto it when the flag is on; `resolveTarget` provides the kind; auto-send after the tab is placed.
  - Unavailable states with reasons; keyboard route; live announcements.
  - Fixture journey: select, Explain, answer in the panel, second action reuses the thread, reload restores it.
- **Stage 3. Little Aven replies** (if not in Stage 2). The same shell replaces the tutor-body copy and adds `selectionchange` parity. Depth boundary row.
- **Stage 4. Evidence.** Five-prompt live evaluation plus human review; think-aloud; then decide on the floating view.
- **Stage 5. Semantic content system** (separate workstream).
  - Structural tokens in four themes, `data-kind`/`data-role` mapping, contrast tests including composited glass.
  - Action-request labels.
  - Layer C only with a written precision protocol.
- **Stage 6. Reader extraction** (optional). Characterization tests first; the reader moves onto the shell; its four test files pass unchanged.

**Contradictions with Slice 1 that the design draft must record.**
- O3 ("no competing panel") holds while the side panel stays the only view, and is amended only if the floating view is approved.
- TP3.4 ("no other new actions") is superseded by the action registry.
- B1 and M23 keep the free-text Ask, as the last item of the menu.
- TP3.6: on PocketBase, free-selection actions are ungrounded and labelled as such.
- M14: the fan-out cap is built in Stage 1.
- M21: the document-level Escape needs the stacking order above.
- F8: action and role metadata are additive and written at insert only.

**Next step.** After the owner settles the open decisions, run `/egm-draft`. Before it runs, preserve the Slice 1 `design_draft.md` as `design_draft_slice1.md` and repoint its references, as was done for this brief.

## Implementation status (first slice, 2026-10-30, uncommitted)

**Owner decisions that changed this brief (2026-10-30 implementation instruction):**
- **D-3 reversed.** The floating answer window is part of the first slice, not a later step. It is a view over the passage's existing Little Aven thread (no new store), with "Continue in Little Aven" as the hand-off. Slice 1 O3 ("no competing panel") is amended accordingly: the side panel stays the full history surface.
- **D-5 widened.** First action set: Explain, Simplify, Example, Analogy, and Derive step by step only for a whole formula; "Ask Little Aven" stays.
- **Open decision 2:** Little Aven's own replies are deferred to the next slice.
- **Open decision 3:** actions are refused when the source cannot be verified (no PocketBase or unsaved sources); free-text Ask keeps today's behaviour there.
- **Other open decisions** (evaluation and human-review sizes, client telemetry, colour workstream timing) remain open.

**Built (flag `lesson_experience.selection_actions`, off by default, effective only with `explorations`):**
- Server: `deeptutor/services/session/selection_actions.py` (ids, en/zh labels and instructions, validation, one log record per request); `action` allow-listed in `_extract_selection_tutor_context`; validation in the request preparer (unknown, disabled, ungrounded or non-assistant source, Derive without a whole formula); the server label as the turn's content and `metadata.selection_action` on the user row; fenced source and selection in the tutor prompt with the action instruction after the data; tutor turns forced to tool-free plain chat in the preparer (`capability`, `tools`, `auto_route`, `workspace_mode`) and in the executor (`enabled_tools=[]`). Capabilities expose `selection_actions`.
- Web: `SelectionLearningLayer` (menu, keyboard route, Escape order, passage highlight, run flow) and `SelectionAnswerWindow` (lazy, non-modal dialog reading the shared thread); `prepareSelectionTutorTab` / `revealTab` on the viewer panel; `loadFollowupThread` shared by both views; `SendMessageInput.sessionId` (fixes a duplicate-thread race found by the tests); learning-content tokens for four themes, scoped to Little Aven answers; en, zh, de and pl strings.

**Gaps found and closed during implementation:** a tutor request without `tools` was back-filled with the learner's saved tools, and its `capability` was taken from the request as sent; both are now fixed on the server. Sending right after loading a stored thread read a stale session id and would have created a second thread; it now passes the id explicitly.

**Known limits:** selection inside Little Aven's replies is deferred (the tutor body keeps its single Ask button); a request refused on its first turn can leave an empty child session (pre-existing for grounding failures); the browser cannot know a selection's kind on non-lesson replies except from the rendered page, so the server checks only the action id, the grounding and the formula rule; the passage highlight uses the CSS Custom Highlight API and is skipped where it is unsupported; no client telemetry for the menu funnel (proved in Playwright instead); the injection fence reduces but does not remove prompt-injection risk, and a live canary run against the configured model is not done (cost rule).
