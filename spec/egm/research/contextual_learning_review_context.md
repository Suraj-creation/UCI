# Review context: contextual learning controls and semantic content styling

Input for the Goldfish brainstorm review (2026-10-30). Product name: AVEN. The exploration tutor is "Little Aven" (code still says Selection Tutor / Little Tutor in places).

## Anchored hypothesis

In every Home chat assistant reply, and in Little Aven's own replies, a completed text selection opens a small floating action menu, built from primitives extracted from the reader's selection popover. A chosen action (from a fixed, server-checked list such as Explain, Simplify, Analogy, Example, Derive, Practice) runs as a turn in the passage's existing Little Aven child session; the answer appears in an anchored surface that can expand into the existing side panel. Educational content gets centralised semantic design tokens for all four themes (cream, dark, snow, glass), coloured only where the structure or the application reliably knows the role; ordinary prose stays neutral, and any model-labelled role waits for a separate precision experiment with thresholds set in advance.

## Product intent (owner)

- A product-direction initiative: give learners finer control over what is explained, how, and how deeply, while keeping their place in the original content. No evidence has been established that the current per-block Explore button or Ask Little Aven is inadequate; do not claim it.
- Scope: every supported Home chat assistant reply (not only lesson mode), and Little Aven's replies. Partners and Personalized Learning keep their current behaviour. Future learning interfaces should be able to reuse the parts, but are not changed now.
- Selection opens the menu; generation starts only when the learner picks an action. Show a few relevant actions first, more behind progressive disclosure. Never offer an action the system cannot fulfil; when a special type (for example an exercise) cannot be identified reliably, offer general actions instead of guessing.
- Structural type (what the component is: formula, code, table, paragraph, diagram) and semantic role (what it does: definition, example, misconception) are two separate dimensions.
- Owner's proposed semantic layering: Layer A reliable structural identity; Layer B roles from trusted application logic or validated metadata; Layer C experimental inferred roles, held behind a precision evaluation. Not every role needs its own colour: borders, icons, typography, spacing or labels may be better.
- Success is measured on three separate levels: interaction reliability, explanation quality (automated where reliable, human review where judgement is needed, reported separately), learner experience (interpreted carefully; engagement alone is not evidence of learning).

## Owner's provisional verdicts (to be challenged, not confirmed)

| Decision | Owner verdict |
|---|---|
| Fine-grained selection-based actions | Approve the direction |
| Every Home chat reply, including Little Aven's replies | Approve the scope |
| Reuse existing Selection Tutor child sessions | Approve, subject to verification |
| Extract generic floating-selection UI primitives | Approve, with reader regression tests |
| One thread per passage, actions as turns | Initial hypothesis; validate history usability |
| Floating explanation surface that expands into the side panel | Approve the goal; needs interaction design |
| Fixed, server-validated action list | Approve |
| Formula selections resolve to the whole formula's TeX | Approve as a grounding requirement |
| Practice generates a problem; no grading, no mastery record | Approve as bounded scope |
| Broad semantic taxonomy | Approve as extensible, not all active |
| Model-labelled semantic colours | Hold pending a precision evaluation |
| New feature flag, off by default, depends on `lesson_experience.explorations` | Approve |
| Multiple PRs | Possible, after architecture is verified |

## The six challenges the owner wants tested

1. **Extending the tutor or building a second one?** UI primitives (selection detection, chips, positioning, edge clamping, mobile sheet) are different from tutoring infrastructure (child sessions, grounding, thread identity, persistence, history). Establish: can generic primitives be extracted without breaking reading annotations; can passage + source message + action flow through the existing tutor infrastructure; can the answer appear in an anchored surface and expand into the side panel without duplicate conversation state; can side-panel history hold several actions on one passage.
2. **One thread per passage.** Four actions on one paragraph become four turns in one child session. Does the floating surface distinguish latest answer from full history? Can two passages in the same message be explored independently, and does switching restore the right context?
3. **Depth limit (3).** Paragraph → formula in the explanation → term in that explanation → wants more. Silently opening another conversation breaks the architecture; removing the menu feels broken. Specify a graceful boundary (keep the explanation, say the limit is reached, route back to the parent), or evaluate continuing in the current thread.
4. **Is the colour system really semantic?** A colour system cannot represent what the app does not reliably know. Evaluate the A/B/C layering; Slice 1 deferred model-chosen unit types on evidence.
5. **Will it feel better in use?** Exactly one affordance per selection; no selection loss when choosing an action; edge positioning; mobile (selection, long-press and native context menus compete); keyboard and screen readers; dismiss and return to the same place; expand to the side panel without losing anchor or history. Interaction-state analysis, not static UI critique.
6. **Right outcomes?** More exploration may mean engagement or confusion. Interaction reliability and explanation quality can be tested systematically; learner experience needs careful interpretation and direct feedback.

**The owner asks the review to return three things:** (1) a verdict on the intended learner experience; (2) an evidence-based architecture recommendation: what to reuse, extract, introduce, or defer; (3) the smallest end-to-end, testable delivery plan that proves the experience without compromising the reader, Home chat or Little Aven. Resolve disagreements with code or research evidence, not majority vote.

## Facts established in the code (verify, do not assume)

- Home chat selection: `web/features/chat/components/ChatWorkspace.tsx` (~lines 1700–1830): `handleMessagesSelection` on mouseup/keyup plus a debounced (150 ms) `selectionchange` inside the messages container; shows one floating "Ask Little Aven" button; `openSelectionTutor` calls `viewerPanelRef.current?.openSelectionTutorTab({selectedText, parentSessionId, sourceMessageId, sourceMessageText, ...})`.
- Side panel and tutor threads: `web/components/chat/home/SessionViewerPanel.tsx`, `web/components/quiz/QuizFollowupTabBody.tsx`, `web/context/QuizFollowupContext.tsx`, `web/lib/selection-tutor.ts`. Duplicate-thread rule: reopening the same (message, unit, quote) reuses the existing child session. Thread lookup via `GET /api/sessions/{id}/explorations` (`deeptutor/api/routers/sessions.py`, `deeptutor/services/session/explorations.py`). Depth limit 3 enforced server-side in `deeptutor/services/session/turns/request_preparer.py`; the anchor (`exploration_anchor`: source_message_id, quote, unit fields, depth) is written once at child creation; unit fields are kept only if the server verifies them against the source message.
- Lesson units: `deeptutor/capabilities/lesson/units.py` and the TS port `web/lib/lesson-units.ts`. Unit kinds are structural only: section, paragraph, list, formula, code, table, quote, next. Renderer: `web/components/chat/home/LessonUnits.tsx` (per-unit explore button, roving tabindex). Units are only rendered in lesson-mode sessions (reader flag).
- Reader selection popover: `web/components/reading/AnnotationPopover.tsx` (408 lines). Its props couple it to reading annotations (`onHighlight`, `onUnderline`, `onNote`, `onCitation`, `ANNOTATION_COLORS` from `@/lib/reading-api`); the reusable parts are the optional `aiActions` chip row (3 inline chips, the rest behind ⋯), window-edge clamping, and a mobile bottom sheet with drag-to-close. `web/components/reading/ReadingExtensionBar.tsx` (578 lines) defines selection-gated actions (`requires: ["selection"]`). `web/components/reading/ReaderPane.tsx` (~lines 200–225) records a fixed bug: dismissing the popover cleared the selection before a toolbar click could land.
- Markdown and renderers: `web/components/common/MarkdownRenderer.tsx`, `RichMarkdownRenderer.tsx`, `RichCodeBlock.tsx`, `markdown-renderer-core.ts`; KaTeX renders formulas (a DOM selection inside a formula returns duplicated MathML+HTML text), Mermaid renders diagrams.
- Themes and tokens: `web/app/globals.css` defines CSS custom properties for four themes: cream (`:root`, default), `.dark`, `.theme-snow`, `.theme-glass` (translucent, purple on near-black). Existing status tokens include `--success/--warning/--info` with `-foreground` and `-surface` variants. Tailwind maps tokens in `web/tailwind.config.*`.
- Flags: `lesson_experience.{explorations,reader,generation}`, default off, read per call (`deeptutor/services/config/runtime_settings.py`, `lesson_flags()`), exposed on `GET /api/sessions/capabilities`.
- Prior decisions (Slice 1): `spec/egm/design_draft.md` (Non-Goals; Alternatives A1 typed-schema Strategy A deferred, A2 inline marks Strategy B rejected after under-marking in 4 of 6 lessons, A15 no extra classifier call; TP3 exploration architecture; TP12 cost rule: live evals default to 4–5 prompts, larger runs need owner approval each time). Slice 1 brief preserved at `spec/egm/concepts_brief_slice1.md`.
- Project constraints: a Slice 1 activation pass is still uncommitted; generation flag off by default; only the configured Azure deployment may be used; no new classifier call per turn.
