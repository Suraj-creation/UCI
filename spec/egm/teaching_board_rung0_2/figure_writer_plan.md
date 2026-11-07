# Live figure writer (O2): plan

Status: **built 2026-11-07 with the recommended defaults (O2 = A, O2a 6 s, O2b stretches only, O2c one figure, O2d no rewrite); nothing committed.** Results are in section 8. Builds on the static slice ([figure_slice_spec.md](figure_slice_spec.md)) and Phase 4 stepwise reveal (section 8a there; [phase4_readiness.md](phase4_readiness.md) 7c).

## 1. Problem

Today a figure exists only when a test seeds `metadata.lesson_figures`. No lesson the model writes ever carries one, so the stepped figure has never been seen with real narration. The writer is the precondition for a real Quiet run, a committed Playwright journey and any learner study ([rung2_backlog.md](rung2_backlog.md)).

## 2. Where it fits (traced in code)

| Fact | Where |
|---|---|
| After streaming, the executor computes `lesson_units` and the stretch marker over the final stored text, merges them into the assistant row's metadata at insert, and copies the same dict onto the DONE event | `deeptutor/services/session/turns/executor.py:1184-1204`, `:1294-1298` |
| The client copies `lesson_units` and `lesson` from DONE onto the live message (`RECONCILE_TURN`) | `web/features/chat/ChatStateAdapter.tsx:2310-2330`, `:1372-1389` |
| On reload the client already hydrates `metadata.lesson_figures` | `ChatStateAdapter.tsx:2114` |
| The narration path already makes one bounded completion outside the orchestrator, with an injectable `completion` for tests | `deeptutor/capabilities/lesson/explainer.py`, `runtime.narration_completion` |
| The store has no method to patch a message's metadata after insert | `sqlite_store.py` (only `add_message`) |
| Narration of a unit requires the stored source row (`turn_status == "completed"`, units `ok`) | `turns/narration.py:96-104` |

## 3. Options

| | A. Before insert (recommended) | B. After DONE, as a derived job | C. Inside the lesson reply |
|---|---|---|---|
| Mechanism | One extra completion between "content final" and insert; result validated and merged into `lesson_insert_meta` | Insert and DONE as today; a narration-style job writes the figure later | The stretch prompt asks the model to append a figure block, stripped before storing |
| New surface | One function, one prompt pair, one executor line, one client field | New store method on SQLite **and** PocketBase, a new live event, client merge path, a race with narration and reloads | Changes every lesson prompt; JSON visible while streaming; content and hashes change |
| Atomic with the message | Yes | No | Yes |
| Cost to the learner | DONE (and so the first narration) waits for the writer, bounded by a timeout | None on DONE; the figure pops in later | Longer generation for every stretch |
| Failure | Timeout, error or rejection → no figure, turn unaffected | Same, plus partial-write and stale-row cases | A malformed block can corrupt the reply |

**Recommendation: A**, with a hard timeout. It is the smallest diff and needs no store or protocol change. Its only cost is DONE latency, which is measured in step 6 below. If the measured latency is unacceptable, B is the fallback, and A's writer function and prompt carry over unchanged. C is rejected.

## 4. Design (option A)

**When it runs.** All of these must hold, checked in this order (cheap first; no completion otherwise):
1. `lesson_flags()` has `figures` and `reader` on.
2. The turn is a lesson stretch, meaning `lesson_marker_for_insert` returned `lesson.stretch`.
3. The turn is not a Selection Tutor turn and not cancelled; the cancelled path at `executor.py:1388` is untouched.
4. `lesson_units.status == "ok"` and there are at least 2 concept units (non-`next`).
5. The reply language is en or zh; other languages get no figure.

**What it asks.**
- New `deeptutor/capabilities/lesson/figure_writer.py`: `async write_lesson_figure(content, units_meta, *, config, language, completion=None) -> (figures | None, reason)`.
- Prompts `prompts/{en,zh}/figure.md` describe the closed `process_flow_v1` vocabulary and its limits (2–8 nodes, columns 0–3, adjacent-column edges, labels copied verbatim from the unit text, optional 2–4 steps over consecutive units).
- Input: JSON data `{units: [{unit_id, text}]}` covering concept units only.
- Output: `{"figure": null}` or `{"unit_id", "title", "plan"}`.
- "No figure" is a valid, expected answer. A lesson where a figure adds nothing gets none (the negative control in the study notes).

**Trust.**
- The server, not the model, attaches `contract: fig1`, `template` and `unit_hash` (looked up by `unit_id`).
- The result passes through the existing `validate_lesson_figures` unchanged. Any rejection means no figure; the reason code is logged.
- At most one figure per stretch.
- No rewrite attempt in v1. Add one only if measured acceptance is low (section 6).

**Bounds.**
- `max_tokens` about 700; the response is parsed with strict `json.loads` after stripping a single code fence.
- Timeout 6 s (owner decision O2a). The writer never raises into the turn: every failure path, including `CancelledError` from the timeout, returns `(None, reason)`.
- Model: the turn's own resolved LLM config (Azure gpt-4.1-mini). No provider, model or deployment change.
- Usage counts under the turn's existing usage collector.

**Executor change.** One awaited call before `lesson_insert_meta` is merged into the row metadata. On success, add `"lesson_figures": [...]` to `lesson_insert_meta`, so it goes to both the row and DONE.

**Client change.**
- `RECONCILE_TURN` carries `lesson_figures` from DONE onto the live message, next to `lesson_units`.
- Nothing else changes: `LessonUnits` already gates on `!streaming`, and the lazy chunk draws it.

## 5. Risks

| Risk | Mitigation |
|---|---|
| **/chat static budget.** The client field lands in `ChatStateAdapter.tsx`, which is in the static route. Headroom is 73 B (1,044,918 of < 1,044,992). | Write it as one more key in the existing spread; measure with `perf:check` before anything else (step 1). If it does not fit, use the levers already listed in [phase4_readiness.md](phase4_readiness.md), never a budget raise. |
| DONE delay pushes back the first narration in Quiet | Timeout; measure p50/p95 in step 6; fallback to option B |
| Model invents labels or copies them inexactly | Grounding check already rejects; logged reason codes give the acceptance rate |
| Figures on every stretch become noise | "No figure" allowed; acceptance and null rate are both reported |
| Cost | One extra small completion per stretch, only while the flag is on (default off) |

## 6. Build order (each step leaves everything passing)

1. **Client field first.** Add `lesson_figures` to `RECONCILE_TURN` and run `perf:check`. Stop and report if /chat fails.
2. `figure_writer.py` and its prompts, with unit tests using a fake completion. Cases:
   - accepted figure; accepted with steps; model says null;
   - invalid JSON; validator rejection; timeout; exception;
   - wrong `unit_id`;
   - server-attached hash is correct even when the model sends one.
3. Executor hook plus one executor test. Cases:
   - DONE and the stored row carry the same `lesson_figures`;
   - flag off → completion never called;
   - writer failure → turn completes normally without figures.
4. Contract and spec updates: `spec/backend/capabilities-lesson.md`, `figure_slice_spec.md`, `spec/web/lib-chat-session.md`.
5. Full checks: backend suite, vitest (baseline failures only), typecheck, lint, architecture, contracts, `perf:check`.
6. **Live check, 5 prompts max** (en physics/biology processes, one zh, one negative-control lesson that should get no figure). Record acceptance, null rate, reason codes and writer latency p50/max. Then one real Quiet run in the browser on a production build: the first end-to-end narrated stepped figure.

Not in this plan: learner Back/Next controls, richer visuals, Ask (O14), a Playwright journey (it follows step 6 once a real figure exists).

## 7. Owner decisions needed

| Id | Question | Recommended default |
|---|---|---|
| O2 | Option A (before insert) or B (after DONE) | A, fall back to B if step 6 latency is too high |
| O2a | Writer timeout, which is also the maximum delay added to DONE | 6 s |
| O2b | Which replies get a writer call | Lesson stretches only (start, Continue and marked replies) |
| O2c | Figures per stretch | At most 1 |
| O2d | Rewrite on rejection | No in v1; revisit if acceptance < 60% in step 6 |

## 8. As built

* **Code:**
  * `deeptutor/capabilities/lesson/figure_writer.py` and `prompts/{en,zh}/figure.md`;
  * `explorations.lesson_figures_for_insert` (flag checks, never raises, one log line);
  * one awaited call in `executor.py` before the row metadata merge;
  * `lessonFigures` on `RECONCILE_TURN` in `ChatStateAdapter.tsx`.
* **Deviation from section 4:** there is no language gate. The prompt follows the request language (zh for `zh*`, else en), the same rule narration uses. A label in the wrong language fails grounding, so the gate added nothing.
* **/chat static size:** 1,044,982 B after a fresh `npm run build`, measured with a scratch copy of `route_budgets.mjs` that prints raw bytes. That is +64 B, and 9 B under the gate (< 1,044,992). `perf:check` passes. Any further static byte in /chat now needs an offsetting cut.
* **Tests:**
  * `tests/capabilities/test_lesson_figure_writer.py`: 7 tests;
  * `tests/services/session/test_lesson_figure_insert.py`: 3 tests through a real turn.
* **Full checks and the live check:** see 8a.

## 8a. Results (2026-11-07, all executed and inspected)

**Checks:**
* `.venv` pytest over config, session, capabilities, testing, agents and the figure/explainer API tests: **2268 passed, 2 skipped**.
* The whole `tests/` tree does not collect, because optional `telegram` is missing from `.venv`. That is unrelated and was not changed.
* Full vitest: the same 4 baseline files and 10 tests fail; **1129 passed**.
* typecheck, eslint, ruff, architecture, `contracts:check` and `perf:check` (fresh build) all pass.

**Live check** (`live_figure_check.py`): 5 real lesson-start turns with the configured model, a temporary SQLite store, memory writes stubbed and the figures flag on in-process only. Every turn completed and was a stretch; the writer ran on every turn.

| Lesson | Writer result | Writer ms | Turn ms |
|---|---|---|---|
| Photosynthesis (en) | `no_figure` | 4265 | 24813 |
| TCP handshake (en) | `label_not_in_unit` | 3406 | 7375 |
| Vaccines (en) | `node_id` | 4125 | 7969 |
| Water cycle (zh) | **ok** (蒸发, 凝结, 降水; static) | 3750 | 8657 |
| Simile vs metaphor (negative control) | `label_invalid` (a figure was proposed; the validator kept it out) | 4781 | 8922 |

**Reading:**
* Acceptance is **1 of 4** process lessons, below the 60% O2d bar. The negative control got no figure, but only because the validator rejected it, not because the model declined.
* **Photosynthesis:** `no_figure` is defensible. That stretch covers only the definition and ingredients; the flow is promised for the next stretch.
* **TCP:** the text is a clear 3-step flow. Grounding matches labels against raw Markdown, and the lesson bolds its terms (`**SYN**`), so a multi-word label such as "SYN packet" cannot match. This is likely, but not confirmed: the raw proposals were not captured.
* **Vaccines:** `node_id` is a model formatting slip that the server could fix deterministically by renumbering ids.
* **Latency:** the writer adds 3.4–4.8 s to DONE, about half of a typical 8 s turn. That delays the first Quiet narration by the same amount. It stayed under the 6 s timeout in every case.

**Not done:**
* the browser Quiet run with real narration, which needs the owner's real home with TTS;
* a stepped (`steps`) figure from a live lesson, since none was produced;
* capture of the raw rejected proposals.

**Next levers, in order of cost:**
1. Renumber node ids on the server.
2. Ground labels against the unit text with inline Markdown emphasis removed. This changes the shared validator, so it needs a Python and TS change plus fixture cases.
3. One rewrite carrying the reason code (O2d). This roughly doubles the worst-case latency.
4. Move to option B (after DONE) if the DONE delay is unacceptable.

## 8b. Levers 1 and 2 applied and re-measured (2026-11-07, owner approved)

**Changes:**
* `figure_writer._renumber` replaces the model's node ids with `n1..nk` and follows them through edges and steps. Duplicate ids and unexpected shapes are passed through unchanged, so the validator still rejects them.
* Grounding (`_grounded` in `figures.py`, `grounded` in `lesson-figures.ts`) removes `*` and backtick from both the text and the label before `fold`. `fold` itself is unchanged, so the duplicate-label check is unaffected. Contract stays `fig1`: the rule only accepts more, and a stored figure that passed before still passes.
* Fixture: new content `c6` (a bolded handshake list) with `valid_grounding_ignores_emphasis` and `label_not_in_unit_emphasis_is_no_wildcard` (84 cases).
* Writer tests: renumbering through edges and steps; duplicate ids, unknown edge ends and a bad plan are still rejected.

**Checks:**
* Python figure, writer, insert and seed tests: 104 passed.
* Node runner (TS parity): 1546 passed, 0 failed.
* Figure vitest specs: 17 passed.
* ruff (this also fixed a pre-existing import-order issue in `figures.py`), architecture and eslint all pass.

**Live re-run:** the same 5 prompts, now capturing the raw writer output.

| Lesson | Result | Writer ms |
|---|---|---|
| Photosynthesis | **ok**: CO₂, H₂O, light energy → glucose, O₂ | 4234 |
| TCP handshake | **ok**: SYN → SYN-ACK → ACK | 3328 |
| Vaccines | **ok**, but only because of renumbering: the model's ids such as `pathogen_encounter` exceed 16 characters | 3750 |
| Water cycle (zh) | **ok**: 蒸发, 凝结, 降水, 径流 | 3078 |
| Simile vs metaphor (control) | `label_unfit`: a 6-box comparison was proposed and the validator kept it out | 4218 |

**Reading:**
* Accepted on **4 of 4** process lessons, up from 1 of 4. The model writes a new lesson on every run, so part of the gain is a different sample. Of the two fixes, only renumbering visibly made the difference here. No accepted label needed emphasis stripping in this run, so that fix is proven by the fixture, not yet by a live lesson.
* Quality note: the vaccines labels are phrases ("specialized cells called lymphocytes") rather than the 1–3 word terms the prompt asks for. They are valid, but the boxes are wordy.
* The control lesson is kept out by the validator, not by the model declining.
* No stepped figure was produced on any run.
* Writer latency is unchanged at 3.1–4.2 s.
* O2d (rewrite) is no longer needed by the 60% rule.
