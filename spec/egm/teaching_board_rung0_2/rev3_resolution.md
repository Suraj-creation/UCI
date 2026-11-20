# Revision 3: decisions and finding dispositions (RR01-RR42, D1-D10)

* **Date:** 2026-11-06. **Branch:** `teaching-environment`, HEAD `d29ff1789`, nothing committed.
* **Inputs:** [re-review report](../goldfish_raw/teaching_board_rung0_2_rev2_review_report.md) and its six raw reports; revision 2 [design](../design_draft_teaching_board_rung0_2.md) (unchanged, not overwritten); the owner's 2026-11-06 instruction to resolve what blocks safe implementation, simplify, and build and prove a first slice.
* **Companion files:** [figure_slice_spec.md](figure_slice_spec.md) (what was built), [rung2_backlog.md](rung2_backlog.md) (Phase 4 and 5, including Ask and O14), [technical_validation_report.md](technical_validation_report.md) (what was measured).
* **Not a re-review.** No second six-reviewer cycle was run. Findings are dispositioned by evidence, and uncertainty is kept where nothing was executed.

**Basis tags:** **code** = verified by reading current code at HEAD; **run** = verified by running a command in this session; **doc** = design text only; **arith** = arithmetic on the design's numbers; **inf** = inference nobody executed.

## 1. Decisions that change the plan

| # | Decision | Why |
|---|---|---|
| D-A | The first slice is **static**: one typed figure per unit, no stepper, no Ask, no display preference, no pointer, no coordinator read. | RR27: about 35 files preceded any evidence. The static slice touches the flag, one validator pair, one component pair and one prop path. |
| D-B | The first template is **`process_flow_v1`** (labelled boxes in columns, arrows between adjacent columns, no numbers). `mlp_backprop_v1` is **deferred** to Phase 4 and its Appendix A must be completed before then. | RR01-RR04, RR32 all concern numeric, stepwise or label-collision semantics that a number-free template does not have. The owner said to choose the smaller template if the mlp appendix is not zero-decision. It is not. |
| D-C | Figure text is **not** part of the lesson text and is **not** a selection-tutor anchor. Mechanism: a `data-selection-ignore` marker plus `selectionTouchesFigure(range, container)` in `ChatWorkspace.handleMessagesSelection`. Copying is unaffected. | RR09. A sibling mount was rejected: the figure belongs inside its unit for reading order and focus. |
| D-D | **One failure behaviour**: any figure problem (flag off, no record, invalid record, unit unusable, chunk or render failure) leaves the unit exactly as it was, with no note and no figure text. Only a reason code is logged (`console.info`, no learner text). | RR10, RR34. A note would need strings in six locales and a state the plain lesson never has. |
| D-E | The server flag is `lesson_experience.figures`, **default False**, reported by `/api/sessions/capabilities` only while `reader` is on. The browser mounts a figure only when `lessonReader && figures`. No registry entry, no Render Mode exposure. | RR18, RR30. |
| D-F | Lazy loading uses plain `React.lazy` + `Suspense` + the existing `UnitsBoundary` (given a `log` prop) inside `LessonUnits.tsx`, **not** `next/dynamic`. The **validator and the drawing code are both in the lazy chunk**; the static bundle holds only a gate (flag, settled, non-empty list) and the boundary. | `next/dynamic` has two implementations in Next 16.2.3 (`dist/shared/lib/dynamic.js` shows the `loading` component on error; the app-router one throws). Behaviour would differ between the test and the build **(code)**. RR19. |
| D-G | Ask stays in Rung 2 (Phase 5), O14 stays open, and nothing in the static slice renders an Ask control. | Owner override of 2026-11-05 and the 2026-11-06 instruction. |

## 2. Resolutions of the reviewer disagreements

| D | Resolution |
|---|---|
| D1 (severity of RR01) | Blocker **for `mlp_backprop_v1`**, which is therefore out of the slice (D-B). Not a blocker for `process_flow_v1`, whose vocabulary is closed and fully listed in the validator and spec. |
| D2 (is the Ask contract a silent pick of Option 1?) | Treat as **yes in effect**: Option 2 as written cannot meet the contract. Fix in Phase 5: write mechanism-neutral requirements, then one numbered lifecycle per option (see backlog). Not a slice dependency. |
| D3 (do the twelve sequences separate topic from position?) | **Re-read by me:** two six-permutation blocks with topic order T1T2T3 and T3T2T1 keep T2 in position 2 in both blocks, so topic T2 and position are collinear (**arith**). Treat DE and IR as right. Fix before any study: a topic-by-position Latin square. Study design is outside this slice. |
| D4 (does `scripts/export_frontend_contracts.py` exist?) | **Exists** (**run**): a 12-line wrapper around `deeptutor/api/contracts/export.py`. The synthesizer's glob missed it. `--check` exited 0 at baseline, exited 1 ("drift: openapi.json") after the flag was added, and 0 after regeneration. |
| D5 (are there "two places" copying `lesson_units`?) | The count is wrong as stated; sites are listed in the slice spec (adapter hydration, `ChatMessageList` row and list, `ChatWorkspace`, `QuizFollowupContext`, `QuizFollowupTabBody`). The slice adds `lessonFigures` at the first three only; Little Aven threads (`QuizFollowup*`) intentionally get no figures (**code**). |
| D6 (what `UnitsBoundary` does) | `WholeMessage` fallback: text stays, per-unit DOM is lost (**code**, `LessonUnits.tsx:72-86,231-236`). The new boundary sits **inside** the unit so a figure failure does not trip it. Tested. |
| D7 (what `selected_text` is) | Phase 5. Whatever the rule, the server clips at 4000 characters and the client at 12,000. |
| D8 (severity of "store boundary") | Wording removed. The store accepts any metadata (`add_message`, `import_session`); the real enforcement points are the seed helper (Python) and the browser (TypeScript). |
| D9 (rounded values) | Moot for the slice (no numbers). Recorded as a Phase 4 requirement for `mlp_backprop_v1`. |
| D10 (pointer persistence) | Removed. Phase 4 starts at step 1 on reload unless a claim justifies persistence. |

## 3. Finding dispositions

Disposition codes: **S** resolved in the static slice (code, test or spec exists now); **P4** resolve before Phase 4 (stepper); **P5** resolve before Phase 5 (Ask); **L** later, outside the slice (study or documentation); **A** accepted with rationale; **R** rejected with evidence.

| RR | Disp. | Phase | Source of truth | Validation | Basis | Note |
|---|---|---|---|---|---|---|
| RR01 | S + P4 | 2 / 4 | `figures.py` docstring and constants; `figure_slice_spec.md` for `process_flow_v1`. mlp appendix deferred | shared fixture (61 cases), layout pins | doc, code | The slice's vocabulary is complete; `mlp_backprop_v1` is not and is not built. |
| RR02 | S + P4 | 2 / 4 | `figure-layout.ts` constants: box 152x48, gaps 56 and 24, pad 16, centred columns, edges right-middle to left-middle | pinned coordinates; overlap and bounds test on every accepted plan; browser text-fit check | arith, run | Edge labels do not exist in this template, so the collision cannot occur. Edges join adjacent columns only, so they never cross a box. Real glyph width is checked in the browser, not assumed. |
| RR03 | S | 2 | Order of checks in both validator docstrings; `_text_ok`; `_MARKUP = "<>&{}"` | fixture cases for each reason | code, run | No placeholder syntax exists. Labels must occur in the unit text (grounding), which also covers digits. `ADR-4` amended (below). |
| RR04 | S + P4 | 2 / 4 | Hard limits: 2-8 nodes, columns 0-3, at most 3 per column, 1-12 edges; each over-limit value is a reason code | fixture cases `node_count_*`, `column_layout_*`, `edge_count_*` | run | No "soft" limits anywhere. Reveal groups belong to Phase 4. |
| RR05 | P5 | 5 | Backlog | n/a now | doc, code | See D2. |
| RR06 | P5 | 5 | Backlog (file chain) | n/a now | code | `prepareSelectionTutorTab` lives on `SessionViewerPanel`; `InteractiveLessonControls.tsx` is a second consumer of the same path. |
| RR07 | S + P5 | 2 / 5 | No Ask control is rendered by the figure code | `lesson-figures-render.spec.tsx` (no buttons inside the figure) | run | An inert Ask button cannot ship because none exists. |
| RR08 | P5 | 5 | Backlog: any statement that validates Rung 2 interaction requires Ask built or an owner waiver recorded | n/a | doc | Accepted as written by the reviewers. |
| RR09 | S | 2 | D-C | 2 vitest cases (spanning, inside, lesson text only) plus browser selection check | run | The keyboard stop-propagation rule is dropped: the unit host already ignores events whose target is not the host (**code**, `LessonUnits.tsx:156`; test pressing ArrowDown on the figure region). |
| RR10 | S | 2 | D-D | tests: flag off (DOM identical), invalid, malformed, streaming, whole-message, chunk failure | run | The whole-message case is not logged by the figure layer; the existing `[lesson-units]` log covers it. |
| RR11 | S (partly) | 2 | `deeptutor/testing/figure_seed.py` | 4 pytest cases incl. read-back over the real route | run | Sets lesson mode, `turn_status`, parent chain, validates by default, refuses non-temporary homes. Not exposed over HTTP. It does not replicate the live reader-flag gating; said so in the module. |
| RR12 | L | study | n/a | n/a | code | No e2e project was added: the slice was verified in a real browser by hand (see the validation report). A Playwright journey is in the backlog. |
| RR13 | L | study | n/a | n/a | code | Scripted I1/I2 answers and per-participant homes belong to E0/E4, not built. |
| RR14 | S | 2 | Real paths used (below) | `typecheck`, `architecture:check`, `lint`, vitest | run | `web/features/chat/components/ChatWorkspace.tsx`, `web/components/quiz/QuizFollowupTabBody.tsx`, prop sites listed in the slice spec. |
| RR15 | S | 2 | "Store boundary" claim removed | n/a | code | Size check: stringify, then UTF-8 length. **Not measured**, and the browser does one `JSON.stringify` of whatever the store returned before the count check. |
| RR16 | S | 2 | Validator docstrings: `validate_lesson_figures(figures, content) -> (accepted, rejections)`; TS takes validated units; code order; hash = existing `unit_hash` | fixture `unit_hash_mismatch_*` and `unit_not_found_*` | code, run | `unit_hash_mismatch` is reachable only when the id matches and the 64-hex differs; changed text gives `unit_not_found`. Both tested. |
| RR17 | S | 2 | `verify_failed` and uninjectable corruption cases are **not built**. Every fixture case has an expected reason | `test_every_reason_code_has_a_case` fails if a code lacks a case; drift test for unit ids and hashes | run | The fixture file is its own schema (`contents`, `units`, `cases[{name, content, figures, expect}]`). |
| RR18 | S | 1 | `figures: bool = False` in both defaults and model; docstrings fixed | pytest (flag, capabilities, stale test fixed), exporter `--check` | run | The failing test was a real baseline failure (**run**: 1 failed, 918 passed before any change). |
| RR19 | S | 2 | `LessonUnits.tsx` (lazy import and boundary, static) | `lesson-figures-failure.spec.tsx` | run | A rejected `React.lazy` import is cached until reload (React behaviour, **inf**). |
| RR20 | P4 | 4 | The preference is not built. When it is, its control must live outside the lazy view | n/a | doc | Nothing can be turned off in the static slice. |
| RR21 | S (partly) | 2 | TS interfaces: `FigureForUnit({figures, content, units, unitId})`, `FigureView({figure})`, `LessonUnits` props `lessonFigures`, `figuresEnabled` | typecheck | code | Store and preference interfaces are Phase 4. No space is reserved while the chunk loads, so a figure can move the text below it when it arrives (not eliminated; noted as a limitation). |
| RR22 | S | 2 | Two literal keys, six locales | `i18n:check` (exit 0, my keys not flagged) | run | zh, de, pl, fr and uk strings are drafts needing native review (O9). |
| RR23 | L | study | n/a | n/a | arith | See D3. |
| RR24 | L | study | n/a | n/a | arith, doc | |
| RR25 | L | study | n/a | n/a | doc | Wording rule for any future result: "figure plus its text version", and "these figures". |
| RR26 | L | study | n/a | n/a | doc | |
| RR27 | S | plan | Section 4 below | n/a | doc | |
| RR28 | S | 2 | No pointer, no `sessionStorage`, no coordinator read | grep | code | |
| RR29 | S | plan | Section 4 below | n/a | doc | |
| RR30 | S | 2 | `figuresEnabled = lessonReader && figures`; `lessonReader` already includes lesson mode | vitest flag-off identity test | code, run | |
| RR31 | L | study | The E2 vocabulary requirement (P2) is removed from scope until E2 is planned, or the schema is extended first | n/a | doc | |
| RR32 | P4 | 4 | Display policy for derived numbers | n/a | arith | |
| RR33 | S | 2 | `column` only, 0-3, in all new code | fixture | code | |
| RR34 | S | 2 | D-D and D6 | failure spec | code, run | |
| RR35 | A | plan | Labels in this file | n/a | code | The old design file is left as written; do not cite its `[V]` tags for items listed in the re-review report. |
| RR36 | L | docs | Glossary lives in the slice spec | n/a | doc | |
| RR37 | L | docs | Structural tidy of revision 2 not done | n/a | doc | Revision 2 stays as the historical record. |
| RR38 | S | plan | Section 5 below | n/a | doc | |
| RR39 | S | 2 | No theme CSS imported; classes are Tailwind tokens already used in `LessonUnits.tsx`; no transition anywhere in the figure | `grep` | code | |
| RR40 | A | 2 | Frame sentence follows the UI language; labels are the lesson's own words, so a German UI over an English lesson mixes the two | n/a | inf | Accepted limit. |
| RR41 | S | 3 | Measure with the build output, not the route-budget script | validation report | run | The script reads only `<script src>` chunks in the served HTML, so an on-demand chunk is invisible to it (**code**). |
| RR42 | S | 2 | ADR-3 amendment below | n/a | code | |

## 4. Ladder (replaces the G1 row)

| Phase | Content | Authorised now? | Exit evidence |
|---|---|---|---|
| 0 | Baseline | yes, done | Section 6 of the validation report |
| 1 | Flag, contract, docs | yes, done | `pytest`, exporter `--check`, `contracts:check` |
| 2 | One static figure | yes, done | validator tests (two languages), vitest, typecheck, lint, architecture, i18n |
| 3 | Browser, build, accessibility | yes, see report | real browser run, build output |
| 4 | Stepper (needs the mlp appendix or another template, O3, G1b) | **no** | owner approval after Phase 3 |
| 5 | Ask (needs O14) | **no** | owner decision on O14 |

## 4a. Owner decisions still needed

| Gate | Decision | Needed before |
|---|---|---|
| **O14** | Ask mechanism: range-free selection builder or prefilled composer, with the lifecycle written out for both ([rung2_backlog.md](rung2_backlog.md)) | Phase 5; and before any claim that validates the Rung 2 learner interaction |
| Phase 4 go / no-go | Whether to build the stepper after reading the [validation report](technical_validation_report.md); which template; O3 (step-to-unit relation) | Phase 4 |
| O1 | Approval of the design, ADR and protocol (G0) | any study, and Phase 4 |
| O11 | Who writes and signs off real lesson content for any evaluation | any evaluation |
| O6, O7 | Study logistics, thresholds and Azure quotas | any study |
| O2 | Where a live figure planner would run | only after a static or stepper result justifies it |
| Budget | `/chat` has under 0.1 KB of route-budget headroom. Whether Phase 4 may raise the 1020 KB budget, or must be lazy end to end | Phase 4 |
| O9 | Native review of the zh, de, pl, fr and uk strings for "Text version" and "{{from}} leads to {{to}}" | learner-facing use outside English |

## 5. ADR amendments

* **ADR-3 (storage and validation):** delete "and at the store boundary". The store writes any metadata. Enforcement is in the seed helper and the browser. The unit hash removes all whitespace and think tags, so a whitespace-only edit to the lesson text keeps both unit id and hash (**code**, `units.py:65-75`); harmless for binding.
* **ADR-4 (vocabulary):** `layer` is renamed `column`, range 0-3. No numeric template exists in the slice, so the digit rule is replaced by grounding: every node label must occur in the unit's own text. Markup characters `<>&{}` are refused.
* **ADR-5 (pointer):** not built; pointer persistence is removed.
* **ADR-6 (Ask):** unchanged and not built. See the backlog.
* **ADR-8 (display preference):** deferred to Phase 4.
