# Phase 4 readiness: progressive reveal for `process_flow_v1`

* **Date:** 2026-11-06. **Branch:** `teaching-environment`, HEAD `d29ff1789`. The static slice is unchanged and still uncommitted. This assessment changed no production code. It used temporary copies of the budget script, deleted afterwards, and read-only Python calls.
* **Inputs read:** [rev3_resolution.md](rev3_resolution.md), [figure_slice_spec.md](figure_slice_spec.md), [rung2_backlog.md](rung2_backlog.md), [technical_validation_report.md](technical_validation_report.md), the slice code, `web/scripts/route_budgets.mjs`, `web/features/chat/model/explanation.ts`, `explanation-types.ts`, `web/context/ExplanationContext.tsx`, and the current production build in `web/.next` (built after the last source edit).
* **Tags:** **measured** (I ran it), **code** (read in current code), **estimate** (not built or measured).

## 1. Verdict

**CONDITIONAL GO.** The stepper can be added as a small extension that lives entirely in the existing lazy chunk, leaves the static figure and every default unchanged, and needs no change to the coordinator. Do not start until the three blocking owner decisions in section 7 are made. The first of them is whether a cheap check of teaching value comes first. Two facts limit what progressive reveal can do here. Both should be weighed before deciding it is worth building:

1. **It only works while the lesson is narrated.** The coordinator is the only source of "which unit is being taught now", and it is disabled with audio off (**code**). A learner who reads gets the complete figure, exactly as today.
2. **One step per narration clip means one step per lesson unit.** The lesson must therefore be written as several units. Paragraphs under one heading merge into a single unit, and so into a single clip (**measured**: a heading plus three paragraphs gave one `section` unit; the same paragraphs without a heading gave three `paragraph` units). Steps that span units become possible only through authoring.

## 2. Concrete step mapping (`process_flow_v1`)

Lesson text, written as three units (**measured** split: `1-6705da59`, `2-28777074`, `3-c4732150`, then a `next` unit):

| Unit | Text |
|---|---|
| U1 | Light energy and water reach the chloroplast inside the leaf. |
| U2 | Carbon dioxide enters the leaf through tiny pores and also reaches the chloroplast. |
| U3 | The chloroplast turns these into glucose, which feeds the plant, and oxygen, which leaves the leaf. |

The figure has 6 nodes: column 0 holds Light energy (`le`), Water (`w`) and Carbon dioxide (`co2`); column 1 holds Chloroplast (`c`); column 2 holds Glucose (`g`) and Oxygen (`o`). It has 5 edges: `le→c`, `w→c`, `co2→c`, `c→g`, `c→o`. The figure is bound to U1 and drawn inside U1, as today.

| Step | Narration clip of | Reveals | Highlights | Edges shown (both ends revealed) | Text version adds |
|---|---|---|---|---|---|
| 1 | U1 | `le`, `w`, `c` | `c` | `le→c`, `w→c` | "Light energy leads to Chloroplast", "Water leads to Chloroplast" |
| 2 | U2 | `co2` | `co2` | `co2→c` | "Carbon dioxide leads to Chloroplast" |
| 3 | U3 | `g`, `o` | `g`, `o` | `c→g`, `c→o` | the last two relations |

**Grounding gets stronger:** each node's label must occur in the text of the unit whose step reveals it. Today a label only has to occur in the figure's own unit.

**States.**
* **Initial** (narration not started, or not running, or audio off): the complete figure, identical to today's static slice.
* **Intermediate** (narrating U*k*): steps 1..*k* are drawn and step *k*'s nodes are highlighted. Unrevealed nodes and edges are absent from the DOM, not merely transparent.
* **Completed** (U3 narrated, or narration completed): the complete figure with no highlight.

**How the step is derived.** It is pure presentation state, read from the coordinator snapshot through `useSyncExternalStore`; nothing is written back.
* `step = max k` such that `progress[unit k]` is `started` or `completed`, or such that `target.source.unitId` is unit *k* while the phase is `narrating`, `synthesizing`, `ready` or `playing`.
* This applies only when `target.source.messageId` (and the session) is this message.
* `progress` is durable checkpoint state (`ExplanationCheckpointState.progress`, **code**), so after a reload the step matches what was actually narrated. That is the coherent replacement for the `sessionStorage` pointer that RR28 objected to.

**Interrupt and resume.**
* PAUSE, an interruption, or the learner asking something elsewhere: the step stays where it is, because progress is unchanged.
* RESUME: the step continues as the next clip starts.
* RETURN_HOME to an earlier unit: the step does not go backwards, because "started" progress is kept. Re-narrating U1 does not hide U2's nodes.
* Supersession, meaning a new batch or another message: the snapshot no longer names this message, so the figure shows complete. Stale work cannot move a step, because nothing is pushed into the figure; it only reads the current snapshot.

**Failure.**
* An invalid `steps` block drops only the steps. The figure is drawn complete and the log carries one reason code (`steps_*`).
* An invalid base plan behaves exactly as today: no figure.
* A missing coordinator (no provider) or a failed read: complete figure.
* Lazy-chunk or render failure: as today (the unit is unchanged, `[lesson-figure] render_failed`).

## 3. Performance and bundle budget (measured)

**What the gate is** (`web/scripts/route_budgets.mjs`, **code**):
* It starts `next start` on `.next`, fetches each route's HTML, and collects only the `<script src>` chunks in it.
* It subtracts the framework chunks and the "root app shell" (chunks shared with `/login`).
* It sums the **raw, uncompressed bytes** and converts with `Math.round(bytes / 1024)`.
* The route fails only when that rounded number is greater than the budget.

**The reconciliation.** `/chat` passes while the earlier report said "1020.43 KB of 1020 KB" because 1020.43 rounds to 1020.
* The real pass threshold is **bytes < 1,044,992** (1020.5 × 1024).
* Current `/chat` = **1,044,917 bytes**, so the headroom is **75 bytes** (**measured**, final build, built after the last source edit). `/chat/[sessionId]` is identical.

**What is counted** (**measured**, by listing the chunks the script counts for `/chat`):
| Chunk | Bytes | Counted in | Holds |
|---|---|---|---|
| `5413-*.js` | 116,287 | `/chat` | `LessonUnits` (the figure gate and boundary) |
| `7157-*.js` | 175,012 | `/chat` | `ChatWorkspace` (selection guard) and `ExplanationContext` |
| `9428-*.js` | 215,767 | root app shell (298,821 B ≈ 292 KB of a 390 KB budget, **about 98 KB headroom**) | the English locale, including the figure strings |
| `3969.*.js` | 7,155 raw / 3,271 gzip | **not counted** (on-demand) | figure validator, layout, view |
| other locales | n/a | not counted (on-demand) | zh, de, pl, fr, uk |

**Stepper cost (estimate).**
* About +2.5 to 4 KB raw (roughly +1 to 1.5 KB gzip) in the **lazy** chunk: steps validation, the derivation function, the coordinator read, reveal and highlight drawing, and a live region.
* About +40 bytes in the root app shell for two or three English keys.
* **0 bytes in `/chat`** if no static file changes. This is possible because:
  * the coordinator context module already sits in a counted static chunk, so a lazy import of `useOptionalExplanationCoordinator` references it rather than copying it;
  * the message id the derivation needs can be read inside the lazy component from the existing `data-chat-message-id` attribute of the message element.
* Threading a `messageId` prop through `LessonUnits` instead would cost an estimated 30 to 60 static bytes, against 75 of headroom. Avoid it.

**Effect on loading** (estimate):
* Initial route load: unchanged.
* Figure load: one chunk about 1.5 KB gzip larger. On localhost the current chunk fetches in 4.5 to 9.2 ms with the cache bypassed (**measured**).
* Lessons without figures, or with the flag off: still no figure chunk at all.

**No budget increase is needed or proposed.** The gate only sees static chunks, and the stepper does not need any.

## 4. Proposed implementation boundary

* **Data:** one optional key on the existing plan, `steps: [{unit_id, reveal: [node ids], highlight: [node ids]}]`. Plans without `steps` are exactly today's static figures. Rules, each with a reason code and a shared fixture case:
  * 2 to 4 steps;
  * step 1's `unit_id` is the figure's unit;
  * step units are consecutive non-`next` units of the same message;
  * every node is revealed exactly once, and step 1 is non-empty;
  * at most 3 highlights, and only nodes revealed in that step;
  * each label must occur in the text of the unit where it is revealed.
* **No change:** coordinator, target kinds, checkpoint, server flag, store, Selection Tutor, `LessonUnits.tsx`, `ChatMessageList.tsx`, `ChatWorkspace.tsx`.
* **Layout:** computed from the complete plan, so revealing a step moves nothing. There is no layout shift between steps, and narrow-screen behaviour is unchanged.
* **Visual:** a highlight is a thicker outline plus a small "new" text marker, never colour alone. There is no animation, so reduced motion needs nothing.

**File impact (estimate):**
| File | Static? | Change |
|---|---|---|
| `deeptutor/capabilities/lesson/figures.py` | backend | steps rules |
| `web/lib/lesson-figures.ts` | lazy | port of the rules |
| `web/lib/figure-steps.ts` (new) | lazy | pure `deriveStep(plan, snapshot, messageId)` |
| `web/components/chat/home/FigureForUnit.tsx` | lazy | read the coordinator snapshot, pass the step |
| `web/components/chat/home/FigureView.tsx` | lazy | reveal, highlight, live region, text version follows the step |
| `web/locales/*/app.json` (6) | app shell (en), lazy (others) | "Step {{current}} of {{total}}", "New" |
| `tests/fixtures/lesson_figure_cases.json` | test | about 15 cases |
| `tests/capabilities/test_lesson_figures.py`, `web/tests/lesson-figures.test.ts` | test | run automatically from the fixture; plus `deriveStep` table tests |
| `web/tests/lesson-figures-steps.spec.tsx` (new) | test | fake coordinator via `ExplanationProvider` |
| spec files | docs | slice spec, backend and web contracts |

About 8 code and test files plus docs. No static source file changes.

## 5. Accessibility and interaction

* **Keyboard:** no new controls in the minimal scope; the region and "Text version" stay as today. Manual stepping (Back and Next buttons for reading mode) is an option, not in scope.
* **Screen reader:**
  * The SVG `<desc>` and the text version list the revealed relations only, so text and drawing agree at every step.
  * A polite live region inside the figure says "Step 2 of 3".
  * **Open:** whether to announce at all while narration audio is playing, since the two may talk over each other (section 7).
* **Focus:** a step change never moves focus or scrolls.
* **Reduced motion:** no motion exists.
* **Small screen:** unchanged, because positions come from the complete plan.
* **Static fallback:** every failure of the progressive part draws the complete static figure (section 2).
* **Known interaction risk:** the figure sits in U1. While U2 and U3 are narrated it may be scrolled above the viewport. This is not measured; the browser check below covers it.

## 6. Test and browser verification plan

* **Unit (Python and node, from the shared fixture):** every steps rule and reason code; each step's grounding; plans without steps unchanged (all 64 existing cases must still pass untouched).
* **`deriveStep` table:**
  * progress states × target phase × other message × other session × no coordinator;
  * RETURN_HOME does not go backwards;
  * a new batch shows complete.
* **Vitest:**
  * the existing figure specs unchanged and passing;
  * a fake coordinator drives steps 1 to 3 and checks the DOM node count, highlight, `<desc>` and live-region text;
  * pause, then resume;
  * an invalid steps block draws complete with one log line;
  * flag off still leaves the unit DOM identical.
* **Build:** `npm run build` then `perf:check` must stay OK. Record the exact `/chat` bytes (must stay 1,044,917 if no static file changed) and the new lazy chunk size.
* **Browser (production build):**
  * This needs the explainer fixture stack (`e2e-fixture-stack.mjs --explainer`: scripted narration and silent fixture audio). The plain stack used for the static slice has no narration.
  * Check: Quiet mode steps advance one per unit clip; pause and resume; reload mid-lesson restores the step; reading mode shows the complete figure; 375 px; keyboard; the "figure scrolled away" risk.
* **Regression:** the full vitest run must show only the 4 known baseline failures; the backend suite as before.

## 7. Owner decisions

**Blocking Phase 4:**
1. **Value first?** Should a cheap value check precede building? For example, the owner or a teacher walks through three hand-made step images of the example above against the complete figure, in Quiet mode, before any code. The technical work cannot show that reveal teaches better.
2. **O3, step-to-unit relation:** one step per unit clip across consecutive units (the mapping above), accepting that reveal exists only in narrated modes and only for lessons written as several units. The alternative is learner-paced steps inside one unit, which breaks the "one step per clip" rule.
3. **After narration stops part-way:** show the complete figure (recommended for reading) or keep the partial state.

**Not blocking (proposed defaults, owner may override):**
* The contract shape in section 4.
* Highlight style.
* Live-region announcements during audio (proposed: announce only when no clip is playing).
* Manual stepping deferred.

**Unrelated outstanding decisions:**
* O14 (Ask mechanism). There is no genuine dependency in either direction. Ask needs stable element ids, which nodes already have, and could add the step to its question once Phase 4 exists. Phase 4 needs nothing from Ask.
* O1 approval.
* O2 live planner.
* O6/O7 study.
* O9 native translations.
* O11 content authorship, now with the extra rule that lessons with reveal must be written as separate units.

## 7a. Owner decision recorded (2026-11-06)

The owner chose **value check first** (blocking decision 1). Phase 4 code stays unauthorised until the check is done.

* **Material:** a private comparison page, https://claude.ai/artifact/7eWLeL2VTxkXJetUX6wTKi.
  * It shows the section 2 lesson with the whole figure (A) and part by part (B).
  * The figure uses the same layout numbers as `figure-layout.ts`.
  * "Next part" or browser read-aloud stands in for narration clips.
  * An optional comparison puts the figure beside the part being narrated. This tests the "figure scrolled away" risk; it is not proposed.
  * Six questions; answers come back as pasted text.
* **Checked (measured, jsdom):** A shows 6 boxes and 5 edges. B shows nothing before part 1, then 3 boxes / 2 edges, 4 / 3, and 6 / 5. The highlights and the text version follow each step, and B returns to the whole figure at the end.
* **Decision rule, set before any answers:**
  * **Build Phase 4** if every reviewer (or two of three) prefers B or rates it 4-5, says the parts matched, says it is worth building on the narrated-only terms, and nobody reports the figure hard to see during parts 2-3.
  * **Stop at the static figure** if most prefer A or no preference, or say it is not worth building.
  * **Revisit placement first** if B is preferred but the figure was hard to see in part 1.
* **Limits:** a judgement check by one to three people who teach. It is not evidence of learning, and it uses browser speech rather than AVEN narration.
* **Design point the mock surfaced (adds to decision 3):**
  * The mock shows no figure before part 1 starts. Section 2 instead says the figure is complete whenever narration is not running.
  * In the product, a narrated lesson would therefore show the complete figure first, then drop back to step 1 when narration begins.
  * Proposed: when the lesson is opened in a narrated mode, start at step 1. Show the complete figure only in reading mode or after narration ends.

## 7b. Value check result (2026-11-06)

**Answers.** One reviewer, the product owner:

| Question | Answer |
|---|---|
| Role | owner |
| 1. Parts appeared with their text | yes |
| 2. B easier to follow (1-5) | 5 |
| 3. What got in the way | "it's good but we can have more control and use more visuals not just limit to rectangular boxes or arrows etc" |
| 4. Would use | B |
| 5. What B adds | "it has control and pace as and when the explainer is explaining things it renders the next topics and builds and continue which is good" |
| 6. Worth building on these terms | yes ("because it has pace and control and explains concept steps by step") |
| Placement comparison on at the end | no |

**Applying the rule set in 7a: the outcome is "Build Phase 4".** Every condition held for the one reviewer: B preferred, rated 5, the parts matched, worth building on narrated-only terms, and no report of the figure being hard to see during parts 2-3.

**Limits:**
* One reviewer, who is also the person deciding. No teacher or subject expert has looked.
* Whether the figure-beside-the-part comparison was tried is unknown; it was off when the answers were copied.
* This is a judgement of the experience, not of learning.

**What the answers settle:**
* Blocking decision 1 is done.
* Blocking decision 2 (O3) is answered by question 6: one step per narrated unit, narrated lessons written as separate parts.

**What the answers raise but do not settle (not in the Phase 4 scope of section 4 unless the owner says so):**
* **"More control."** The minimal scope has no learner controls; steps follow narration only. Learner Back and Next buttons (and pausing on a step) would add an estimated 0.5-1 KB to the lazy chunk, still 0 static bytes. They would also add a small interaction rule: where a manual step and narration disagree, which one wins.
* **"More visuals, not just boxes and arrows."** This is a vocabulary question, separate from reveal. It can stay inside the closed, validated design through:
  * a fixed set of node shapes per role (input, process, output, store);
  * a fixed icon set referenced by name;
  * grouping containers;
  * further templates, such as a cycle or a labelled diagram.
  Each would be a reviewed template change with its own fixtures. It cannot be model-drawn shapes or arbitrary SVG, which the security principles rule out. Proposed as a separate item after Phase 4, not folded into it.

## 7c. Phase 4 built (2026-11-07)

**Owner answers:** implement; narration only; keep the current step after a stop; richer visuals as a separate later item. The specification is in [figure_slice_spec.md](figure_slice_spec.md) section 8a.

**Changed or added:**
* `deeptutor/capabilities/lesson/figures.py` and `web/lib/lesson-figures.ts`: steps rules, with the "drop only the steps" fallback.
* `web/lib/figure-steps.ts` (new).
* `FigureForUnit.tsx` and `FigureView.tsx` (lazy).
* The gate prop renamed `figuresEnabled` → `figureSource` in `LessonUnits.tsx`, `ChatMessageList.tsx` and `ChatWorkspace.tsx`.
* Fixture: 18 new cases (82 in total; the 64 earlier ones unchanged).
* Tests: `figure-steps.test.ts` and `lesson-figures-steps.spec.tsx` (new); longer waits in the two existing figure specs.
* No locale change: "Step {{current}} of {{total}}" and "New" already existed in all six languages.

**One deviation from section 3's estimate.**
* Importing the coordinator's context from the lazy chunk cost +184 bytes in the static `ChatWorkspace` chunk (**measured**: `/chat` went to 1,045,102 bytes and failed the gate). Webpack could no longer inline the module there.
* Fix: the existing gate prop now carries the coordinator, and was renamed shorter at the same time.
* Result: `/chat` = **1,044,918 bytes**, 1 byte above the pre-Phase-4 build, under the 1,044,992 limit. `perf:check` passes.

**Measured:**
| Check | Result |
|---|---|
| Python figure tests | 90 passed |
| `test:node` | 1,544 passed (TypeScript parity on all 82 cases; `deriveFigureStep` table) |
| Figure, units and selection vitest specs | 37 passed, three repeated runs |
| typecheck, eslint on changed files, `architecture:check` | pass (warnings only in code I did not write) |
| Production build, `perf:check` | pass; `/chat` 1,044,918 B |
| Lazy chunk | 10,334 B raw / 4,364 B gzip (was 7,155 / 3,271) |
| Full vitest | 4 files / 10 tests fail, the same four baseline files as a clean HEAD; 1,129 passed |
| Backend suite (config, session, capabilities, testing, figure and explainer API tests) | 1,781 passed, 2 skipped |
| `check_architecture.py`, exporter `--check`, `contracts:check`, `i18n:check` | pass |

**Browser (production build, real backend, real coordinator).** Live Quiet narration of a figure cannot be reached end to end yet. Narration starts only for a message produced by a live Quiet turn, and nothing on the live path writes `lesson_figures` (the live planner, O2, is unbuilt). So I drove the real coordinator in the production page instead:
* I sent `POLICY_CHANGED {enabled: true}`, which is what the app sends when audio is available; this stack has no voice provider.
* I then sent checkpoint-restore events (`RESTORE_CHECKPOINT`) for a seeded three-unit stepped lesson.

Observed:
* **Reading mode** (coordinator disabled, the audio-off path): the complete figure, in unit 1 only, no step text.
* **Wiring:** the figure gate prop is the same object as the page's coordinator.
* **Step 1** (no unit heard): nodes `le,w,c`, 2 edges, `c` highlighted, "Step 1 of 3", 2 text-version lines.
* **Step 2:** `le,w,co2,c`, 3 edges, `co2` highlighted.
* **Step 3:** all 6 nodes, 5 edges, `g,o` highlighted.
* **STOP part-way:** the step stays.
* **Real Quiet UI:** the lesson bar showed "Concept 1 of 3 · Paused".
* **Screenshot:** a heavier outline and "New" above Carbon dioxide; glucose and oxygen absent.
* **Static figure, same build:** unchanged (5 nodes, 4 edges, no step, normal outlines).

**Not verified in a browser:**
* the completed state, which needs a real whole-delivery audio receipt (covered by the unit tests);
* live narration advancing clip by clip;
* the live region with a screen reader;
* the "figure scrolled away during parts 2-3" risk with real audio.

## 8. What stays protected

* The static slice keeps working byte for byte when a plan has no `steps`.
* The flag default (`False`), the reader gate, the failure behaviour and the selection guard are untouched.
* No static source file changes, so the `/chat` budget does not move.
* Nothing is committed, and nothing was changed by this assessment.
* **Check run for this assessment (measured):**
  * Figure backend tests: 75 passed.
  * Figure and units vitest specs: 21 passed in 6 of 7 runs. The one failing run came right after the backend suite, while the machine was busy, and I did not capture which test failed.
  * Likely cause (unverified): a figure spec that waits for the lazy chunk with Testing Library's default 1-second `findBy` timeout. If so, the fix is a longer wait in that test, not a product change. Not applied, because this assessment changes no code.
