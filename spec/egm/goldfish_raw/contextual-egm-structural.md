# Structure and long-term maintenance review (brainstorm)

Reviewer: egm-structural (Sonnet, high effort). Raw report, saved verbatim as returned (2026-10-30).

Verdict: the direction is sound. No Blocker. Five Majors need a decision in the Concepts Brief, mostly where the framing contradicts itself or the Slice 1 decisions.

All sources named in the task were read. The design_draft.md was read only to line 550 of 1459 (TP0 to TP4.3). Anything beyond that is not used, so the draft's later sections (including eval and rollout) were not checked here.

## Findings

**F1. Major. Shared selection primitives have no home yet, and the host code is welded to one host.**
- Verified in code: `web/components/reading/AnnotationPopover.tsx` mixes generic parts with reading-annotation parts. The reusable parts are the chip row, `INLINE_AI_ACTIONS = 3` (:49), window-edge clamp (:125-142), bottom sheet with drag-to-close (:96-123), and Escape dismiss (:144-150). The reading-only parts are `onHighlight/onUnderline/onNote/onCitation` and `ANNOTATION_COLORS` from `@/lib/reading-api` (:16-30).
- Verified: the popover already imports `@/shared/ui/Tooltip` (:14). Reader code already depends downward on `shared/`.
- Verified in `.dependency-cruiser.cjs`:
  - `shared-does-not-depend-up` stops `shared/` importing `app|components|context|features`.
  - `lib-does-not-depend-on-ui` stops `lib/` importing `app|components|context`.
  - `no-circular` applies everywhere.
  - So the only placement that lets the reader, Home chat and Little Aven all use the primitives without importing each other is `shared/`. Putting them in `components/reading` or `components/common` would force Home chat and Little Aven to import reader code, or the reverse.
- Verified: `shared/` already imports `@/lib/...` (`shared/api/client.ts:3`), so it may use `lib` helpers.
- Requirement: primitives must hold no tutoring knowledge (sessions, anchors, depth, flags). The hosts supply a `resolveTarget(range)` adapter. Primitives only own geometry, dismiss and selection-survival.

**F2. Major. The "selection survives choosing an action" fix must live inside the primitive.**
- Verified: `ReaderPane.tsx` records a fixed bug where dismissing the popover cleared the selection before a toolbar click landed. The popover comment explains why dismissal is not on blur (:70-73).
- If each host re-implements this, one will regress.
- Requirement: the primitive owns "pointerdown outside dismisses, blur does not, the selection is not cleared until the action fires". It needs its own test.
- Safety net, verified: `web/tests/reading-selection-sheet.spec.tsx` already tests the 5-chip overflow, dismiss and the sheet (lines 45-138). Keep it passing unchanged during extraction. This answers the "reader regression tests" condition and the extraction part of Challenge 1.

**F3. Major. The action list is not in any contract today, and the owner's "server-validated" cannot be met as is.**
- Verified: `_extract_selection_tutor_context` (`_turn_runtime_shared.py:1170-1206`) pops a free-form dict from `config`. It validates unit fields by regex in code (:1204-1209), not by schema.
- Verified: the reader sends its actions as client-composed free text (`ReaderPane.tsx:818-825`, `passagePrompts`). Nothing server-checked exists for any action.
- The frontend's generated types come from OpenAPI (`web/contracts/generated/*`, guarded by `contracts:check`). That is the existing drift guard.
- Requirement:
  - Yes, the action list belongs in a shared contract. Put it in a typed `SelectionAction` Literal/enum in the request model so it flows through OpenAPI into generated TS.
  - The server owns the id set and the prompt text for each action, because prompts must exist in `en` and `zh` backend packs (draft TP4.2 notes only en and zh exist). It also validates the id against that set.
  - The web owns labels, icons, order and which actions show for which target. That is presentation, not contract.
  - Do not send client-composed prompt text for the new actions. That is what makes the list "fixed".

**F4. Major. "Never offer an action the system cannot fulfil" is only checkable on unit-anchored messages.**
- Verified (context file, and the draft's F3/TP3.1): the server verifies kind only for lesson units. `lesson_units` are written in lesson-mode sessions. The owner scope is every Home reply.
- So on a non-lesson reply, "this is a formula, so offer Derive" is a client DOM judgment. The server can check only the action id and that the quote is grounded.
- Requirement: say so in the brief. Server-checked means the id is in the list, the quote is grounded, and the kind is verified only when a unit anchor exists. Otherwise the kind is advisory.
- Implement the kind as one client resolver, `resolveTarget(range) -> {structuralKind, unitAnchor?}`. It reads lesson units when present and the rendered DOM (KaTeX, code, table, Mermaid) otherwise. When it is unsure it returns "paragraph/unknown", which gives the general actions. That matches the owner's "offer general actions instead of guessing".
- The formula-TeX grounding rule already has helpers in `web/lib/selection-tutor.ts` (`extractTexAnnotation`, `textFromDomSelection`, :105-126). Reuse them.

**F5. Major. "One thread per passage" has no definition of passage, and the existing key contradicts it.**
- Verified: `findExplorationForSelection` (`selection-tutor.ts:73-95`) reuses a thread by `(source_message_id, quote, unit_id)`.
- Two different selections in one paragraph give two threads, because the quote differs. The hypothesis, Challenge 2 ("four actions on one paragraph") and the verdict "one thread per passage" assume passage means unit or paragraph.
- Requirement: decide before implementation. Either passage = unit (key on `unit_id`, falling back to quote for free selections), or passage = selection (several threads per paragraph). Changing it later is a data-compat problem, because `exploration_anchor` is written once at child creation (context file).
- Lean: key on unit when a unit anchor exists, and on quote otherwise. This needs the owner's confirmation.

**F6. Major. A second answer surface risks duplicate conversation state and contradicts Slice 1 O3.**
- Slice 1 O3 (concepts_brief_slice1.md) says the Selection Tutor side panel is the only exploration surface, with "no competing panel". The hypothesis adds an anchored floating surface that expands into the side panel.
- Requirement: the floating surface is a view over the same child-session state the panel uses. It owns no messages. Expand moves the view and creates no new session or store.
- Assumption (I did not read `QuizFollowupContext.tsx`): that context is the single store for tutor thread state. Verify before design.
- Also, Slice 1 TP3.4 (Starter chips) says "There are no other new actions". The six-action list supersedes it. State that explicitly so the draft does not carry two action lists.

**F7. Major. The model has two homes for the same concept ("kind") and the roles dimension has nowhere to live.**
- Verified (draft TP2.1, R0): unit `kind` is `section | paragraph | list | formula | code | table | quote | next`. `next` is a pacing marker, not a structure type, and it already sits in the structural enum. It is also the only non-structural value.
- Requirement:
  - Keep `kind` strictly structural. In the TS port and Python, `kind` stays a closed type.
  - Add `role` as a separate optional field on the target and on the unit. It carries a provenance tag: `structure | app | validated | inferred`, matching owner Layers A, B, C.
  - `role` must never be encoded in `kind` values (no "definition-paragraph").
  - Unit ids and hashes cover text only (draft TP2.2). A role change must not alter ids.
  - Do not add `role` to `lesson_units` now. Metadata is insert-only (draft F8), so a role written later cannot be retrofitted to stored messages without a new write path and a `unit_contract` version bump.

**F8. Nit/Major. Flag and naming debt.**
- The new flag is placed under `lesson_experience.*` (verified: `lesson_flags()`, context file), yet it applies to every Home reply, not lessons. In two years `lesson_experience.explorations` gating a non-lesson feature misleads.
- Names today: Selection Tutor, Little Tutor, Little Aven, "Ask Little Tutor", `QuizFollowupTabBody`. Do not add a fourth. Name the shared module by function (`selection-actions`), not by product name. The product name changed once already.

## Challenge 1 (extend tutor or build a second one)
Extend. UI primitives and tutoring infrastructure separate cleanly, and the seam already exists in the code.
- Extract in place: clamp hook, sheet, chip row, dismiss/selection survival into `shared/`. `AnnotationPopover` becomes a composition of them.
- Introduce nothing in the backend except the `action` field plus the `SelectionAction` enum. Reuse child sessions, the anchor, grounding and duplicate-thread rule as they are.
- Open and unverified here: whether several actions on one passage render sensibly in the side-panel history. That is a UI check on `QuizFollowupTabBody`, not a data question.

## Challenge 4 (is the colour system really semantic)
- The A/B/C layering is correct, but Layer C is not a third tier of the same system. It is an experiment with its own gate. Keep it out of tokens and renderer code entirely until the precision experiment passes (owner already holds it; Slice 1 O7 and A15 agree).
- Layer B is almost empty today. The only application-known roles are things like ask-user and mastery question cards, which are already typed segments (concepts_brief_slice1.md, B2/B3). Do not define tokens for roles nothing can supply. Layer A (structure) plus a few app-known roles is the honest shipped set. This follows the research file's rule: roles that cannot be identified get no token (research §4).
- Not every role needs colour (owner): use a label or icon first. WCAG 1.4.1 already requires a non-colour cue.

## Contradictions found
1. Passage = unit versus selection (F5).
2. "Every Home reply" versus structural kind existing only on lesson messages (F4).
3. "Server-validated" action list versus client-composed free-text prompts (F3).
4. Floating surface versus Slice 1 O3 "no competing panel", and TP3.4 "no other new actions" (F6).
5. The hypothesis's action list omits free-text "Ask Little Aven", the existing affordance. Slice 1 B1 and M23 keep Ask as a free-text field, and the owner said do not claim the current button is inadequate. Keep Ask as a menu item, not dropped.
6. `next` inside a structural enum (F7).
7. Flag name says lesson, scope says all replies (F8).

## Recommended module placement
- `web/shared/ui/selection/` (new): `useSelectionTrigger` (mouseup/keyup plus debounced `selectionchange` and pointer, with a host-supplied "is inside container" predicate), `FloatingMenu` (position, edge-clamp, mobile sheet, Escape/outside dismiss, selection survival), `ActionChipRow` (3 inline, rest behind overflow). No session, anchor or flag knowledge.
- `web/lib/selection-actions.ts`: the action id type from generated contracts, plus the applicability table (action id by structural kind, general fallback). Pure, no UI.
- `web/lib/selection-tutor.ts`: stays the single place that builds the request config.
- Hosts (reader, `ChatWorkspace`, Little Aven tab body) each keep a small adapter that calls `resolveTarget` and `buildSelectionTutorConfig`. They never import each other.
- Backend: `SelectionAction` enum and per-action prompts beside the existing selection-tutor code; id validated in `_extract_selection_tutor_context`, schema-typed so OpenAPI carries it.
- The Home selection logic (~130 lines inside `ChatWorkspace.tsx`, per the context file) moves into the shared hook behind a feature-level thin wrapper in `features/chat/`.

## Token architecture
- Verified: four theme blocks in `web/app/globals.css` (status tokens at :113-121 cream, :149-157 dark, :188-196 snow, :225-233 glass; glass uses `rgba()`). Tailwind maps them through `alpha('--x')` with `color-mix` (`tailwind.config.js:15, 56-104`).
- Verified hazard: Tailwind `content` scans `components, features, shared, app`, and from `lib/` only `reading-age-presentation.ts` (`tailwind.config.js:19-26`). Class strings built in other `lib/` files are purged. Do not put role-to-class maps in `lib/`.
- Recommended:
  1. Define per-theme tokens directly in each of the four theme blocks, next to the status tokens: `--struct-{kind}-{surface,foreground,border}` for Layer A and `--role-{name}-{surface,foreground,border,accent}` for the few roles actually supplied. Two separate namespaces keep the two dimensions separate at the token level.
  2. Do not alias them to `--success/--warning/--info`. Status and learning roles will drift apart.
  3. Components never choose colours. They emit `data-kind` and `data-role` attributes, and the CSS in `globals.css` maps those to tokens. This is purge-safe and theme-safe, and adds no Tailwind class tables. Add Tailwind colour entries only if a utility class is genuinely needed.
  4. One function, `effectiveRole(target)`, returns a role only when provenance is `structure|app|validated`. `inferred` returns none, so ordinary prose stays neutral. This is the single gate for Layer C.
  5. One token test: compute contrast per theme for every active pair (4.5:1 text, 3:1 non-text). For glass, composite the rgba over the worst-case backdrop, as the research file requires. Assumption: no such test exists yet; I did not search `web/tests` for one.
- Palette values are a design task. Do not set them from colour-psychology claims (research §2).

## What to defer
- Layer C and any model-labelled role, plus its precision experiment (needs owner approval per TP12 cost rule).
- Any `role` field in `lesson_units` or `unit_contract` (insert-only metadata).
- Tokens for roles nothing can supply yet. Add one when its supplier exists.
- Practice grading or mastery records (owner already bounded this).
- Extending the floating surface to Partners, Personalized Learning, or other readers.
- Renaming the product-named components (Selection Tutor, Quiz followup). Do it separately from this feature.
- Depth-limit UX and Challenges 2, 3, 5, 6: outside this lens.

Ship order that limits regression risk: (1) extract primitives with the reader spec test unchanged, (2) add the typed action enum and server validation, (3) wire one host (Home chat), (4) then Little Aven, (5) tokens for Layer A only.

Key files: `web/components/reading/AnnotationPopover.tsx`, `web/lib/selection-tutor.ts`, `web/tailwind.config.js`, `web/app/globals.css`, `deeptutor/services/session/_turn_runtime_shared.py`, `web/tests/reading-selection-sheet.spec.tsx`.
