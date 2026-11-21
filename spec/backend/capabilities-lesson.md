# Explorable lessons

## Shared staged audio presentation (2026-11-02)

A trusted `quiet` or `interactive` mode selects the same concise fragment after
fresh checks of its own mode flag, explainer, generation and reader. Ordinary
stretch prompts and server splitting remain unchanged. Request mode resolution
and narration policy additionally enforce store/scope/root authority; Interactive
cannot reach production activation because mechanism qualification is still
false. Browser context properties alone remain unable to authorize concise mode.

### I4 Quiet presentation and narration foundation

Ordinary lesson stretch prompts remain unchanged. A server-resolved guarded
Quiet experience selects separate en/zh concise reference fragments: essential
concept headings, definitions, formulas and necessary derivations. Existing
lesson sequencing, unit splitting and explicit Continue remain authoritative.
The tutor context takes a separate trusted mode argument and rechecks fresh
flags; a browser-supplied context property cannot shorten its response.

Derived narration is an admitted journal result outside normal orchestration,
history, memory and tool execution. The whole accepted spoken script includes
intuition and examples with one bounded rewrite at most; incomplete or unsupported
outcomes fail explicitly. See the current I4 proof and session-turn contracts.
Question, target and any previous rejected whole script are serialized as JSON
context data. The en/zh narrator instructions explicitly reject learner/source
display-format and Next/Continue commands; the single whole rewrite retains the
same data boundary. Strict preparation, the two-completion maximum, exact source
identity and whole-script usage accounting are unchanged.

## Overview

A pure, import-light module that splits a stored assistant reply into instructional units (contract `lu1`, spec/egm/design_draft.md TP2). The session executor calls it at insert through `deeptutor/services/session/explorations.py:lesson_units_for_insert`. PR3 adds the `lesson` loop extension and the deterministic exploration summary for Continue turns.

## Key files

| File | Role |
| --- | --- |
| [deeptutor/capabilities/lesson/__init__.py](../../deeptutor/capabilities/lesson/__init__.py) | Package marker; imports nothing. |
| [deeptutor/capabilities/lesson/units.py](../../deeptutor/capabilities/lesson/units.py) | `split_units`, `lesson_units_metadata`, `unit_id`, `unit_hash`, `CONTRACT`. |
| [deeptutor/capabilities/lesson/figures.py](../../deeptutor/capabilities/lesson/figures.py) | Typed lesson figures, contract `fig1`: `validate_lesson_figures(figures, content) -> (accepted, rejections)`, `wrap_label`, `fold`. A closed vocabulary with two templates, each with its own checks: `process_flow_v1` (optional node `role` input/process/output, positioned by `role_layout`) and `sequence_lanes_v1` (2-3 lanes, 1-8 ordered messages, codes `lane_count`, `lane_invalid`, `message_count`, `message_invalid`, `message_unknown_lane`, `message_self`); optional `steps` (2-4, one per consecutive concept unit, each node grounded in the text of the unit that reveals it; bad steps drop only the steps); it imports only `units.py`, writes nothing and draws nothing. Spec: `spec/egm/teaching_board_rung0_2/figure_slice_spec.md`. |
| [deeptutor/capabilities/lesson/figure_writer.py](../../deeptutor/capabilities/lesson/figure_writer.py) | Live figure writer (O2): `write_lesson_figure(content, units_meta, *, config, language, completion=None, timeout=8.0) -> (figures | None, reason)`. The timeout is per call (O2a). A stepped proposal that is rejected or loses its steps gets one retry (O2d). The retry sends the earlier proposal and `rejection: {reason, labels_not_in_their_unit}` (computed with `figures.label_in_text`). The result reason is then `<retry reason>_after_retry`, or `<first reason>_retry_<retry reason>` when the first static figure is kept. Sends the concept units as JSON data with `prompts/{en,zh}/figure.md`; the model proposes `{unit_id, title, plan}` (plus `template: "sequence_lanes_v1"` for an exchange; absent means `process_flow_v1`) or `{"figure": null}`. The server renumbers node ids to `n1..nk`, or lanes to `l1..lk` and messages to `m1..mk` (edges, `from`/`to` and steps follow), attaches `v` and `unit_hash`, then `validate_lesson_figures` decides. Grounding ignores `*` and backtick in both the text and the label. Reasons: `ok`, `no_units`, `timeout`, `error`, `incomplete`, `bad_json`, `no_figure`, `bad_shape` or a validator code. Raises only on outer cancellation. Plan: `spec/egm/teaching_board_rung0_2/figure_writer_plan.md`. |
| [deeptutor/capabilities/lesson/loop.py](../../deeptutor/capabilities/lesson/loop.py) | `LessonLoopCapability` (`name="lesson"`, no tools): one prompt block. |
| [deeptutor/capabilities/lesson/summary.py](../../deeptutor/capabilities/lesson/summary.py) | `build_exploration_summary(store, session_id, stretch_message_id)`. |
| `deeptutor/capabilities/lesson/prompts/{en,zh}/{activation,start,stretch,continue}.md` | The activation rule, the explicit-start rule, the stretch rules, and the Continue rule with `{stretch}` and `{summary}` placeholders. |

## Interface

- `split_units(content) -> list[{id, start, end, kind}]`.
  - Kinds: `section`, `paragraph`, `list`, `formula`, `code`, `table`, `quote`, `next`.
  - `start`/`end` are half-open Unicode code-point offsets into `content` exactly as stored, trimmed to the first and last non-whitespace code point.
- `lesson_units_metadata(content) -> {v, status, reason, units}`.
  - `status: "ok"`, or `"fallback"` with `reason` `empty`, `cross_unit_refs` (reference-style link or footnote definitions, or an HTML block line) or `splitter_error`.
  - Never raises.
- `unit_id(ordinal, text)` is `"{ordinal}-{h8}"`; `unit_hash(text)` is the SHA-256 of the text after NFC, removing `<think>…</think>` and removing all whitespace.

## Grouping rule (`lu1`)

- **Blocks:** fenced code, display maths (`$$`, `\[`), ATX headings, top-level list items (0–1 space indent; deeper-indented lines continue the item, also after blank lines), tables (`|`), block quotes (`>`), paragraphs. A bold-only line of at most 80 code points is a heading; a paragraph that starts with one is heading-led.
- **R0:** a final non-empty line matching `^(Next|下一步)[ \t]*[:：]` is its own `next` unit.
- **R1:** a heading joins the next block (any kind except another heading, a heading-led paragraph or `next`).
- **R2:** a formula joins a preceding paragraph that ends with `:`, `：`, "where", "gives", 其中, 得到 or 可得, or is a short connective line (≤ 60 code points: "Then", "So", "Thus", …, 于是, 所以, 因此 …). A paragraph starting with "where", "here,", "in words", "this means", 其中, 这里, 换句话说 or 这意味着 joins a preceding formula.
- **R3:** consecutive list items form one unit, cut every 6.
- **R4:** code, tables and quotes are never absorbed into a section (a heading may still lead them under R1).
- **R6:** a unit that starts with a heading or heading-led paragraph absorbs following paragraphs, lists and formulas while the unit stays within 1,200 code points.
- **Thematic breaks** (`---`, `***`, `___`) are never merged across; the break line opens the span of the unit after it, so every visible character is in a span.

## Loop extension (PR3, design TP4.2)

- **Active** when `context.metadata["lesson"]["mode"]` (the session's `lesson_mode`) and `lesson_experience.generation` are on, and the turn is not mastery, immersive reading, a Selection Tutor turn, a partner group or partner authoring. A flag read error makes it inactive.
- **Ordinary turn:** the activation block. Only an explicit request to be taught starts a lesson; short "What is X?" / "Explain X" requests stay ordinary and may end with one sentence offering a lesson, with no `Next:` line. The same rule covers a new question inside an active lesson, so no separate "lesson active" state is computed. No second classifier call (OD4).
- **Continue turn** (`metadata["lesson"]["continue"]`): the next-stretch block plus the summary text.
- **Explicit start** (`metadata["lesson"]["start"]`, the "Teach me this step by step" action): the `start` block, which delivers the first stretch without the "decide whether this starts a lesson" condition; it reuses the stretch rules unchanged.
- **Stretch rules:** at most 3 new concepts, a bold lead line per concept, display formulas introduced by a sentence ending in `:`, and one final `Next:` (`下一步：`) line unless the lesson is complete.
- Prompts: en and zh; other reply languages use the en prompt, and a reply with no recognised marker simply gets no Continue (OD8).

## Exploration summary (PR3, design TP4.5)

- Deterministic text built from stored rows; no model call. Returns `{text, unresolved, explored, omitted, branch_scope}`, or `None` when the id is not a stored stretch (`metadata.lesson.stretch`) of the session.
- **Path:** `get_message_path` up to the stretch on SQLite (`branch_scope="active_path"`); on stores without it, messages up to the stretch in stored order (`"unknown"`).
- **Goal:** the user message before the first stretch on the path, clipped to 200 characters.
- **Threads:** `selection_tutor` children (recursively) whose anchor `root_session_id` is this session; a depth-1 thread must be anchored to an assistant message on the path at or after the first stretch, and deeper threads follow their parent. A thread counts only with a learner message created after the stretch being continued.
- **Unresolved:** the last learner message has no later assistant reply with `turn_status == "completed"` and content, and no later reply lacks `turn_status` (a missing status makes no claim and is listed under Explored). A thread whose tutor turn is still running (`get_active_turn`) is unresolved and rendered as "an answer was still in progress" instead of "no answer was completed".
- **Order:** unresolved first, then by most recent learner message, then depth, then session id.
- **Budget:** 300 tokens, estimated at 4 characters per token for Latin text and 1 per CJK character. Items are added whole; the rest become `(+k more explorations not shown)`. Fields are clipped at word boundaries.

## Invariants

- The Python module and `web/lib/lesson-units.ts` produce identical output; both are tested against `tests/fixtures/lesson_units_cases.json`. Regexes avoid `\s`, `\b`, `\d` and MULTILINE, whose Python and JS meanings differ, and whitespace is one explicit character set shared by both.
- Any rule change bumps `CONTRACT` and regenerates the fixtures.
- `units.py` and `summary.py` import nothing from `services`, `api` or `app`; the store is passed in. `loop.py` reads `lesson_flags` lazily.

## Verification

- `tests/capabilities/test_lesson_units.py`: fixture parity, span trimming/ordering/coverage, zh follow-on, id stability (strip, think tags, zh emphasis spacing), never raises.
- `web/tests/lesson-units.test.ts`: the same fixtures from TypeScript.
- `tests/capabilities/test_lesson_figures.py` and `web/tests/lesson-figures.test.ts`: both validators run `tests/fixtures/lesson_figure_cases.json` (every reason code has a case; a drift test pins the fixture's unit ids and hashes).
- `tests/capabilities/test_lesson_figure_writer.py`: fake completion. Covers accepted (static and stepped), steps-only drop, every failure reason, timeout, no call without 2 concept units and the zh prompt. Roles survive renumbering and a misplaced role is refused; a lanes proposal is renumbered and accepted; an unknown template is refused and a missing one means `process_flow_v1`; a stepped lanes retry names a lane label missing from the figure's unit. Retry cases: a stepped rejection is retried once with the failing labels; a static rejection is not retried; retry failures keep nothing or the first static figure; the retry has its own timeout. `tests/services/session/test_lesson_figure_insert.py`: a real turn stores the figure and sends the same list on DONE; writer failure keeps the turn complete; flag off makes no call.
- `tests/capabilities/test_lesson_loop.py` (AT7): registration, activation conditions, activation vs Continue block, zh prompt.
- `tests/capabilities/test_lesson_summary.py` (AT6, AT23): golden text, unresolved rules for each `turn_status` case, the cutoff, the budget and an invalid stretch id.
