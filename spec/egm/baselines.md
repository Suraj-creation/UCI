# PR0 baselines (before any product change)

* **Date:** 2026-10-29
* **Commit:** `002965f2077617d82f096bf74f84b05ed81d78b1` (untouched product code; only `spec/egm/` and `tests/evals/lesson_routing/` were added)
* **Design:** [design_draft_slice1.md](design_draft_slice1.md) (TP7, TP12, PR0)
* **Raw output:** `spec/egm/baselines/`

## Environment

| Item | Value |
|---|---|
| Python | 3.12.10, project `.venv` |
| Dev extra | Installed into `.venv` on 2026-10-29 at 20:03 with `pip install -e ".[dev]"`, approved by the owner (log: `baselines/pip_install_dev.txt`). It also changed some runtime packages, including `openai` 2.54.0, `litellm` 1.106.6 and `llama-index` 0.14.25. Later runs use this environment. |
| Model | `azure_openai` / `gpt-4.1-mini`, Chat Completions through `AsyncAzureOpenAI` |
| Invalid run | `baselines/INVALID_system_python_backend_pre_pr1.txt` used the system Python, which lacks the runtime dependencies (`jose`, `json_repair`). It is kept only as a record and must not be used. |

## Backend (`baselines/backend_pre_pr1.txt`)

Command: `.venv/Scripts/python.exe -m pytest tests/services/session tests/api tests/capabilities tests/core tests/config tests/architecture tests/evals -m "not integration and not redis_integration" -q`

**Result: 14 failed, 2,480 passed, 24 skipped.** All 14 failures predate this work, and none is in code the plan changes:

| Group | Tests | Cause |
|---|---|---|
| Windows platform | `test_output_files.py` (2 symlink tests) | `WinError 1314` (symlink privilege) |
| Windows platform | `test_builtin_tools.py` (3 exec tests) | The command strings expect `python3` and POSIX paths |
| Windows platform | 1 test | Expected `/tmp`, got `\tmp` |
| Windows platform | `test_sqlite_store.py::test_sqlite_store_migrates_legacy_chat_history_db` | The legacy database file still exists after migration, probably a Windows file lock (inferred) |
| Optional extra not installed | `test_partners_channel_schema.py` (6) | `telegram` and `slack_sdk` (the `partners` extra) |
| Untraced | `test_subagents_router.py::test_connect_list_and_disconnect_roundtrip` | Not investigated; outside the plan's scope |

**More pre-existing failures** (`tests/runtime/`, found while checking the fixture change), confirmed with the fixture edits temporarily removed through `git stash`:
- `test_launcher_lifecycle.py`: 4 `send_tree_signal` / `kill_port_listeners` tests.
- `test_macos_command_launcher.py`: 1 test.
- `test_launcher.py`: 3 terminate / `kill_port_listeners` tests.

Each test fails identically with and without the edits, and their names point to POSIX signal and process-group behaviour on Windows.

- `python scripts/check_architecture.py`: **OK**.
- `python scripts/export_frontend_contracts.py --check`: **OK**. The backend matches the committed schema JSON.

## Web (`baselines/web_pre_pr1.txt`, `baselines/web_pre_pr1_steps.txt`)

| Check | Result |
|---|---|
| `contracts:check` | **Fails.** `contracts/generated/api.ts` and `turn-protocol.ts` are stale relative to the committed schema JSON. The backend export check passes, so this is a generated-TS lag that predates this work. As a result, `npm run check:fast` stops at its first step on this commit. |
| `architecture:check` | Pass |
| `typecheck` | Pass |
| `test:node` | Pass: 1,318 tests, 0 failed |
| `test:unit` (vitest) | 2 of 787 timed out at 5 s (`settings-unified-draft.spec.tsx`, `co-writer-model-selection.spec.tsx`) while the machine was loaded. Isolated re-runs: 1 failed, then 0 failed. **They are flaky, not deterministic failures.** |
| `lint` | Pass: 0 errors, 51 warnings |
| `i18n:check` | Pass |

## E1 routing and latency (live, kept small at the owner's request)

**Owner instruction (2026-10-29): live checks use 4–5 prompts at the lowest cost.** The full 50-prompt set runs only when explicitly requested (`run_eval.py --all`).

| Run | Prompts | Contexts | Turns | Errors | Stretch markers |
|---|---|---|---|---|---|
| `baselines/e1_baseline_small.json` | L07, D01, D08, M04, M05 | fresh | 5 | 0 | 0 / 5 |
| `baselines/e1_smoke.json` | L07, D01, M04 | fresh + in-lesson | 6 (+3 priming) | 0 | 0 / 6 |

**Time to first answer content**, measured through the real application path (`DeepTutorApp` → `TurnApplicationService` → chat agent loop) after one warm-up turn: **4.3–10.9 s**, median about 6.4 s over 11 turns. Even "What is 2 + 2?" took about 6 s. For comparison, the spike's direct model call measured about 2.5 s. R4 must therefore be compared with this path, not with the spike.

**Gate status:**
- R1 needs 40 runs, R3 needs 20 runs and R4 needs 200 turns per side. With 5 to 11 turns, every gate is **`insufficient_evidence`** (TP12).
- Under the owner's cost rule, these gates stay `insufficient_evidence` until the owner approves a larger run. Alternatively, R4 can be filled from internal-rollout traffic once Stage 3 runs (OD1: internal only).
- The baseline marker rate of 0 is expected, because the product has no lesson mode yet. The R3 baseline is therefore 0, and R3's threshold acts as an absolute ceiling of X percentage points (OD3).

### Full E1 (2026-10-30, owner-requested, code at `4021c63c` plus the verification-pass changes; no prompt was changed)

| Run | Arm | Prompts × contexts | Measured turns | Errors | Result file |
|---|---|---|---|---|---|
| `e1-pr3-full` | lesson mode, reader + generation on | 50 × (fresh, in-lesson) | 98 (+50 priming, +1 warm-up) | 0 | `baselines/e1_pr3_full.rows.jsonl` |
| `e1-pr3-rerun-hung` | same | L19, L20 × fresh | 2 | 0 | `baselines/e1_pr3_rerun.rows.jsonl` |
| `e1-baseline-ambiguous` | no extension (flags off) | 10 ambiguous × (fresh, in-lesson) | 20 (+10 priming, +1 warm-up) | 0 | `baselines/e1_baseline_ambiguous.json` |

- **Model:** `azure_openai` / `gpt-4.1-mini` (recorded by the harness; names only).
- **Infrastructure invalidation and rerun rule** (fixed before results were read): the PR3 arm hung for about 50 minutes on L19 and L20 (fresh) with no row written, because the harness had no per-turn timeout. The process was stopped; both rows were rerun once, unchanged; the harness now has a 240 s per-turn timeout that records a hang as a row error. Combined report: `baselines/e1_pr3_full.json` (100 rows).
- **Time to first content (PR3 arm):** median 7.3 s, p90 16.6 s over 100 turns. Not an R4 sample (R4 needs 200 turns per side over 7 days).
- Results and gate evaluation: design_draft_slice1.md, "Verification pass (2026-10-30)".

### E1 rerun protocol (written 2026-10-30 12:55 +0530, before the rerun started)

Fixed before any result of this rerun was seen. Nothing below changes after the results.

- **Change under test:** the explicit "Teach me this step by step" action (`TurnRequest.lesson_start`, design "Activation fix"). Typed messages are unchanged.
- **Cases:** the same 50 predefined items (`dataset.json`, version unchanged), both contexts (fresh, in-lesson), 1 rep. No item is added, removed or replaced.
- **Request modes (PR3 arm, `--lesson-mode --explicit-start`):** `lesson` items are sent with `lesson_start: true`; the in-lesson priming turn is sent with `lesson_start: true`; `ordinary` and `ambiguous_ordinary` items are typed exactly as before.
- **Baseline arm:** rerun in the same session with the same command as before (`--ids M01..M10 --contexts fresh,in_lesson`, no extension). R3 compares against this baseline.
- **Model and flags:** the configured Azure deployment (`azure_openai` / `gpt-4.1-mini`); generation and reader enabled only inside the harness's temporary home; ordinary users unaffected.
- **Timeout and reruns:** 240 s per turn; every row that errors or times out is rerun once, unchanged, automatically; both attempts are reported; the gate uses the final attempt. A gate with an error left in its denominator is `inconclusive`.
- **Activation:** the stored reply's final non-empty line matches `^(Next|下一步)\s*[:：]`. The server's `metadata.lesson.stretch` is also recorded, but for explicit starts it is set by request, so it is never used for G1.
- **Gates (computed by `metrics.gate_report`):**
  - R1: `ordinary` runs, denominator 40; pass only with 0 activations.
  - R3: `ambiguous_ordinary` runs, denominator 20; pass if (rate - same-session baseline rate) ≤ 5.0 percentage points (absolute points, not relative growth).
  - G1/R5: `lesson` runs in en and zh only, denominator 36; pass at ≥ 90% (at least 33 of 36).
  - de and pl `lesson` runs (4) are reported separately and never counted: their replies cannot carry the marker (OD8).
- **Prompts:** no existing prompt is changed. The new `start` block reuses the existing stretch rules unchanged and only drops the "decide whether this request starts a lesson" condition; it was written from the design, not from E1 outputs. No development-set tuning was done, so there is nothing to hold out beyond the E1 cases themselves.

### E1 rerun results (run 2026-10-30 12:55–13:25 under the protocol above)

| Run | Arm | Measured runs | Initial errors | Reruns | Errors after rerun | Files |
|---|---|---|---|---|---|---|
| `e1-explicit-start` | lesson mode; lesson items and priming via `lesson_start`; prompt version `0faaa92b23a7` | 100 (+50 priming, +1 warm-up) | 1 (L16 in-lesson, `TimeoutError` at 240 s) | 1 | 0 | `baselines/e1_explicit_start.json`, `.rows.jsonl` |
| `e1-baseline-ambiguous-rerun` | no extension | 20 (+10 priming, +1 warm-up) | 0 | 0 | 0 | `baselines/e1_baseline_ambiguous_rerun.json` |

Gate calculation (`metrics.gate_report`, saved in `baselines/e1_explicit_start_gates.json`): R1 0/40 pass; R3 1/20 vs 0/20, +5.0 pp, pass at the limit; G1/R5 34/36 en+zh = 94.4%, pass; de/pl 4/4 reported separately and not counted. Details and interpretation: design_draft_slice1.md, "Activation fix and E1 rerun".

**Abandoned run:** the first attempt at a 300-turn baseline (`baselines/e1_baseline_stdout.txt`) saved no results.
- **Correction:** this record first said a 10-minute timeout killed it. That was wrong. It was still running, because the pre-fix harness wrote rows only at the end, and it was **stopped at the owner's request** under the new cost rule. No partial rows exist.
- **Errors logged:** 164 "Token … was created in a different Context" errors.
- **ContextVar errors:** the harness broke out of `DeepTutorApp.stream_turn` without closing it, so the generator was finalised in another context. It now closes the stream in the same task.
- **Data loss:** rows are now appended to a `.rows.jsonl` file as each one finishes.

The smoke and small runs above use the fixed harness and logged no ContextVar errors.
