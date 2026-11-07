# Recon: evaluation instruments, test infrastructure, flags, quotas, specs, observability

Read-only reconnaissance for the three-arm experiment (A = existing Explainer with text/KaTeX/Mermaid; B = A plus static completed deterministic figure; C = same figure revealed stepwise, no shared canvas) and the no-model-cost deterministic checks. Source code is the authority; prior `spec/egm` reports are leads. Labels: VERIFIED / PARTIAL / NOT FOUND / CONFLICT. Paths are relative to `C:\Users\Govin\Desktop\deeptutor\DeepTutor` unless noted. Nothing was run; no `.env`, `data/` or `azure-openai-setup.json` was opened.

## 0. Repository state (Q8)

- VERIFIED `git rev-parse HEAD` = `d29ff1789143e4d689b8fcfa301c5bba44b67a3b`; branch `teaching-environment`.
- VERIFIED `git status --short` (no modified or staged tracked files, only untracked):
  - `?? azure-openai-setup.json`
  - `?? docs-for-user/FREE_TIER_DEPLOYMENT.md`
  - `?? spec/egm/concepts_brief_teaching_environment.md`
  - `?? spec/egm/concepts_brief_teaching_environment_v0_pre_review.md`
  - `?? spec/egm/goldfish_raw/teaching_environment/`
  - `?? spec/egm/goldfish_raw/teaching_environment_brainstorm_synthesis.md`
  - `?? spec/egm/research/teaching-environment/`
  - `?? the-inevitable-vision-capabilities/`
  - (this report adds `spec/egm/research/rung0-2-design/`)
- VERIFIED the branch does not differ from `explainer`: `git log --oneline explainer..HEAD` is empty (0 commits); `git diff --stat explainer..HEAD` is empty.
- VERIFIED `git rev-parse main explainer teaching-environment HEAD` prints `d29ff1789...` four times, so `main`, `explainer`, `teaching-environment` and HEAD are the same commit; `git rev-list --count main..explainer` = 0. `git log -1 --format=%H main explainer` prints the same single hash (it is a log over both revs, not one line per ref).
- VERIFIED other local branches: `Excalidraw`, `feat/explorable-lessons-pr0-pr1`, `openui`, `work` (a worktree branch, marked `+`).
- CONFLICT (provenance): the I8 reports cite HEAD `bcb8d7236da64d21aa65c1e60f6b303a1ec68913` plus a dirty working tree (`spec/egm/conversational_explainer_i8_plan.md:185-186`, `..._i8_results.md:125-127`, `..._i8_websocket_validation.md:3-4`). The current HEAD `d29ff1789` is the later commit "feat(lessons): implement conversational explainer and interactive learning modes" (parent `bcb8d7236`). The evaluated code is therefore the uncommitted tree that became `d29ff1789`; whether it is byte-identical to what was evaluated is NOT established by any file I read. Treat I8 counts as evidence about a near ancestor, not about this commit.

## 1. Existing evaluation work (Q1)

### 1.1 Release status of the Explainer (exact lines)

- `spec/egm/conversational_explainer_i8_results.md:3-6`: "Date: 2026-11-01 (Asia/Calcutta). **WebSocket starvation is resolved; I8 is incomplete and release remains held.** Quiet production flags remain off, with no rollout. Interactive remains unsupported and hard disabled on client/server."
- `..._i8_results.md:6-9`: "This is a status snapshot, not a claim that all approved T1-T10 and quality gates have passed."
- `..._i8_results.md:87-89`: "Quiet remains held until the six-topic evidence and two independent reviews meet the approved factual/formula/source-grounding and 0/1/2 rubric criteria: every dimension at 2 on at least five topics, with the sixth resolved explicitly."
- `..._i8_results.md:69-71`: both fresh-context independent reviews "returned **qualityGatePass=false**."
- `..._i8_results.md:85`: "These are AI engineering content reviews, not a human learning-outcome study."
- `..._i8_results.md:97-100`: next work is "to correct and re-evaluate teaching precision and Bayes narration in a separately declared bounded experiment, then obtain the required physical typed-input and S-VOICE evidence."
- `..._i8_teaching_evaluation.md:3-10`: "scripted sample journey complete; ... five configured-model journeys completed, Bayes remains incomplete; both independent partial-content reviews FAIL. Technical findings remain unresolved; no rollout, S-VOICE or Interactive qualification". The Explainer stays "code-enabled, ungated by release criteria, unqualified" (the same characterisation is in `spec/egm/research/teaching-environment/repo_evidence.md:33,280`, which I confirmed against the code in section 3).
- Later documents explicitly supersede the "flags off" wording: `spec/egm/quiet_audio_verification_20261102.md:22-24` (flags default on, local), `spec/egm/interactive_20261102_gap_analysis.md:22-23` ("The November 2 Quiet recovery/default changes supersede the older default-off reports"). They change availability, not the release verdict.
- VERIFIED nothing in the files shows any T-gate, quality gate, S-VOICE or typed-audible-stop gate as passed for release. Subsets passed only: see 1.2.

### 1.2 What was measured, instruments, sizes, thresholds

| Evaluation | What / instrument | Size | Threshold | Outcome per file | Cite |
| --- | --- | --- | --- | --- | --- |
| Deterministic backend | 18 pytest files + 9 SQLite cases, fixtures swap policy/completion/engine/TTS, flags forced `0` | 253 + 9 = 262 passed | T1-T9 matrix; counts are "not independent gate passes" | passed, 0 failures | `..._i8_deterministic_evaluation.md:22-34` |
| Frontend rendered | 21 vitest files | 145 passed (+31 neighbourhood) | n/a | passed | `..._i8_plan.md:190-195` |
| Frontend Node | coordinator, retained-input, settlement, failed-resend, turn-runtime | 93 passed | n/a | passed | `..._i8_plan.md:195-196,215-219` |
| Provider format | isolated suite | 7 passed; later 139 provider tests | n/a | passed | `..._i8_plan.md:199-203`, `:102-104` |
| Browser journeys | scripted Playwright fixture, silent PCM | 13 journeys; 16 layout cases (4 themes x 4 viewports); 3 popup-Escape; 12 flag/phase foreground + 4 network-failure + 1 TTS-503 recovery; 2 held-title F19 | foreground revocation bound <= 4 s (max measured 3,472.2 ms) | passed (scripted, headed Chrome 156) | `..._i8_results.md:30-37`, `..._i8_plan.md:224-230` |
| Route budgets | `web/scripts/route_budgets.mjs` | chat 1,003/1,020 KB; reading 1,027/1,160 KB | no budget raised | passed | `..._i8_results.md:21`, `..._i8_plan.md:163-170` |
| Real-model teaching sample | Azure `gpt-4.1-mini`, 6 fixed topics (L05 TCP, L13 photosynthesis, L06 Bayes, L10 vectors, L07 recursion, L14 SQL joins) from `tests/evals/lesson_routing/dataset.json`; one concept per journey; 3 ordinary + 3 derived-narration starts each | 40 logical starts, 93 wire attempts, 10,150 output tokens, 60 completion measurements, none estimated | budget 36 logical ops, stop at 30,000 cumulative output tokens incl. titles, no outer reruns | 5 journeys completed, Bayes incomplete (strict narration validation failed repeatedly) | `..._i8_teaching_evaluation.md:12-40`, `..._i8_results.md:41-67`, `..._i8_plan.md:229` |
| AI content review | 2 fresh independent AI reviewers, identical frozen packets, 6 dimensions scored 0/1/2/null | 6 packets, 2 reviewers | no factual/formula/grounding failure; every dimension 2 on >= 5 topics, sixth resolved | FAIL both; 4 technical-precision findings (TCP ACK trace, photosynthesis product, scalar direction, recursion unwinding) remain; Bayes null | `..._i8_teaching_evaluation.md:104-109`, `..._i8_results.md:69-85`, `:787-812` |
| Real Gemini speech | I7 supplement | functional smoke | not a gate | route-level pass; not S-VOICE | `..._i8_results.md:37` |
| S-VOICE / typed audible stop | not run | none | p95 <= 100 ms / max <= 250 ms typed stop; 100 interruptions per browser | NOT FOUND (no acoustic evidence) | `..._i8_results.md:90-95`, `..._i8_deterministic_evaluation.md:102-111` |
| E1 routing (earlier slice, lesson activation, not the Explainer) | `tests/evals/lesson_routing` harness against Azure `gpt-4.1-mini` | 100 measured runs + 20 baseline; 50 items x 2 contexts | R1 0/40 activations, R3 <= +5.0 pp over baseline, G1/R5 >= 90% on en/zh lesson runs (>= 33/36) | R1 pass, R3 pass at the limit, G1/R5 34/36 = 94.4% | `spec/egm/baselines.md:70-108` |

What failed or is incomplete (all per the files, none reinterpreted):
- Bayes narration failed the unchanged strict spoken-prose check; a vectors diagnostic found scripts copying a Markdown heading and `Next: Continue` from the learner's format request; after a boundary fix (86 related tests) a fresh Bayes still failed (`..._i8_results.md:51-58`, `..._i8_plan.md:19-31`).
- Rejected raw scripts were not captured: "The first experiment's omitted protocol-error reason and uncaptured rejected scripts cannot be reconstructed" (`..._i8_teaching_evaluation.md:832-834`). Relevant to the experiment's logging design (section 6).
- The very first browser run failed at a 60,000 ms assertion with a WebSocket "failed to connect after retries" attributed (unproven) to memory pressure: free RAM 693-732 MB of 7,975 MB at start (`..._i8_plan.md:243-264`). A later cause was isolated: capabilities discovery blocked the event loop for 28,369 ms (`..._i8_websocket_validation.md:17-30`). Resource contention on the owner's machine is a standing risk for any browser run.
- Foreground preparations twice disarmed because fresh capability requests exceeded the unchanged 2 s deadline (`..._i8_plan.md:99-111`).
- 37 failed + 18 completed fixture-derived completion records came from unexcluded background suggestion/hint calls (`..._i8_plan.md:113-118`); the fixture now excludes only `CHAT_STARTERS` and `CHAT_ASK_HINT` (`web/tests/e2e/fixtures/explainer-README.md:11-18`).
- Baseline suite state before any of this work: 14 backend failures (Windows symlink, `python3` path, Telegram/Slack extras), 8 more in `tests/runtime`, web `contracts:check` failing on stale generated TS at commit `002965f2` (`spec/egm/baselines.md:21-52`). Current state of those is NOT FOUND (not re-run); do not assume green.

### 1.3 Reusable instruments for the three-arm comparison

| Instrument | Where | Reuse for experiment |
| --- | --- | --- |
| 0/1/2 rubric, six dimensions (factual/technical accuracy; necessary prerequisites; intuition-to-precision; terminology; responsive depth; continuity), null/unrateable, cite exact excerpts | `spec/egm/research/i8-2026-11-01/teaching/reviewer-packets/REVIEW-INSTRUCTIONS.md:1-14`, `review-score-template.json`; originals under `teaching-reviews/` | Reuse as the content-quality screen on the generated text of arms A/B/C (is the explanation correct). It is a content rubric, not a learning measure. Partial text (L05..L14 packets, `packet-manifest.json`) shows packet format. |
| Blind pairwise human review protocol (strip arm labels, randomise order within pair, reviewer who did not write prompts, report auto vs human side by side with Cohen's kappa) | `spec/egm/design_draft.md:660-670` (E2 adaptation) | Template for reviewing paired A/B/C items. It is a paper protocol; no code. |
| Fixed-prompt dataset with ids, language, expected class | `tests/evals/lesson_routing/dataset.json`; L02 is a backpropagation prompt (line 12) | Source for the backprop topic prompt. Loader/validator `tests/evals/lesson_routing/metrics.py:23-57`; CLI flags `--ids --all --contexts --reps --warmup --out` in `run_eval.py:214-232`. Harness pre-defines a 240 s per-turn timeout and rerun-once rule (`baselines.md:79,92`). |
| Pre-registration style (protocol written before results; gates computed by code) | `baselines.md:83-99`, `metrics.gate_report` (`metrics.py:117-147`) | Pattern to copy for a pre-registered stop rule. Gate numbers (R1/R3/G1) do not carry over. |
| Token/usage ledger and budget stop | `deeptutor/services/llm/usage_ledger.py` (`usage.sqlite3`, per-call `call_id, source, session_id, turn_id, usage_json`); budget guard concept `..._i8_teaching_evaluation.md:33-40,175-185` | Counting model spend per arm. The Node/Python collectors themselves are not in the repo (below). |
| Frozen-evidence habit: SHA-256 manifests of summaries and byte copies | `..._i8_results.md:102-122`; `spec/egm/research/i8-2026-11-01/**/summary.json` | Pattern for freezing stimulus text and figure specs. |
| Deterministic scripted-model stack (section 2) | `deeptutor/testing/turn_fixture.py`, `web/scripts/e2e-fixture-stack.mjs`, `web/tests/e2e/fixtures/explainer-server.py` | Reuse for the no-cost checks and for canned arm A text. |
| `tests/fixtures/lesson_units_cases.json` (`lu1` splitter parity, includes `spike_L2_backprop` at line 800) | `tests/capabilities/test_lesson_units.py:19`, `web/tests/lesson-units.test.ts:18` | Shared Python/TS fixture is the closest existing "same cases, two languages" pattern; usable for unit/step identity of the backprop text. |
| `spec/egm/spike/unit_strategy_spike.py` + `spike/results/*.json` | live-model spike with Bayes, backprop, Fourier | Past real output for the backprop topic (8 tool calls, no LaTeX corruption under strict mode, `spike_report.md:43`). Not a figure instrument. |
| Concept-level plan already names the arms | `spec/egm/concepts_brief_teaching_environment.md:171-176`: E0 arms (a) text+KaTeX/Mermaid, (b) plus static figure, (c) same figure stepwise; pre-registered stop; E3 "fixture test, no model cost" for backprop numbers; E4 step pointer in coordinator "using `home_unit` plus step index"; E5 stable-id highlight timing "against clip start" | Direct source of the experiment spec. Brief is untracked and unreviewed by human approval per CLAUDE.md flow. |

NOT FOUND in the repo: the I8 harness (`collect-quality.mjs`, `browser-common.mjs`, `check-foreground.mjs`, `prepare-review.mjs`, `i8_transport_fixture.py`, `i8_observed_*_server.py`). `..._i8_teaching_evaluation.md:58-74` says they live in `C:\Users\Govin\AppData\Local\Temp\deeptutor-i8-evaluation`; that directory does not exist now. Only their frozen outputs survive under `spec/egm/research/i8-2026-11-01/`. The six-topic corpus (`teaching/corpus/L05.json ...`) and reviewer packets are kept.

### 1.4 Assumptions that do NOT carry over

- Unit of evidence: I8 measures transport/control correctness and AI-reviewed content correctness. There is no learner outcome measure (explicitly "not a human learning-outcome study", `i8_results.md:85`), no comprehension questions, no pre/post test, no transfer item, no time-on-task. The comprehension instrument must be built.
- Audio: I8 teaching evidence is narration with silent PCM through a replaced TTS adapter ("no spoken delivery, pronunciation, acoustic cutoff", `i8_teaching_evaluation.md:53-55`). Arms A/B/C are text/figure; whether narration is on at all is an open design choice. Step-reveal timing against "whole-clip" events inherits that the only playback signals are start and whole/partial end (section 2.4).
- Mode: I8 targets Quiet (paced, one concept then Continue). Arm A is "existing Explainer"; I8's one-concept-per-turn formatting constraint ("exactly one heading and one paragraph ... without lists, fenced code or display math", `i8_teaching_evaluation.md:16-20`) removes exactly the KaTeX/Mermaid content arm A needs. Do not reuse those prompts unchanged.
- Gate semantics: I8 thresholds (dimension 2 on >= 5 of 6 topics; p95 <= 100 ms typed stop; 4 s revocation) are release gates; an experiment with a handful of participants cannot meet statistical power, as the brainstorm reviews already note: "E5 cannot reach statistical power on a free-tier project. Describe it as a qualitative trial" (`spec/egm/goldfish_raw/teaching_environment/egm-implementation-readiness.md:157`), "E5 with a handful of participants cannot detect effects of d about 0.3. Label them as feasibility and usability checks" (`.../egm-zoom-out.md:48`).
- Budget: 30,000 output tokens / 36 logical ops was sized for 6 topics x 6 starts. New arms need a new declared budget; the owner rule is "live checks use 4-5 prompts at the lowest cost" (`baselines.md:56`; memory file `minimal-cost-testing.md` listed in MEMORY.md).
- Environment: I8 ran on the owner's Windows machine with headed Chrome 156 and ~700 MB free RAM; results are not portable (section 4 for the free-tier VM).
- Reviewers: both "independent" reviewers were AI agents. Human reviewers/participants have no existing procedure.
- Topics: I8 six topics do not include a figure-dependent check; the backprop lesson exists only as a routing prompt (`dataset.json` L02) and `lu1` splitter fixture.

## 2. Test infrastructure (Q2)

### 2.1 Backend tests relevant to lessons, narration, visualizers

VERIFIED present (file names):
- Lessons: `tests/capabilities/test_lesson_loop.py`, `test_lesson_summary.py`, `test_lesson_units.py`, `test_narration_prompt_boundary.py`; `tests/services/session/test_lesson_mode_scope.py`, `test_explorations.py`, `test_selection_actions.py`, `test_learning_mode.py`; `tests/api/test_explainer_sessions.py`, `test_explainer_checkpoint.py`, `test_narration_voice.py`; `tests/app/test_explainer_admission.py`.
- Narration/explainer: `tests/services/test_narration_preparation.py`, `tests/services/llm/test_narration_completion_evidence.py`, `tests/services/session/test_explainer_narration.py`, `test_explainer_retirement.py`, `test_explainer_checkpoint.py`, `test_explainer_checkpoint_delivery.py`.
- Visualizers: `tests/visualizers/test_ggb_validator.py`, `tests/visualizers/test_registry_and_tool.py`, `tests/agents/visualize/test_validate_visualization.py`, `tests/api/test_visualizers_router.py`, `tests/services/config/test_visualize_params.py`.
- Fixture itself: `tests/testing/test_turn_fixture.py` (73 lines).
- Layout/config: `pyproject.toml` pytest roots `tests` and `deeptutor/learning/tests`, `--strict-markers`, markers `integration`, `redis_integration`, `real_llm_resolver` (`spec/tests/backend-tests.md:11-18`). CI model catalog for no-key runs: `tests/fixtures/ci_model_catalog.json`.
- Eval harness (not a pytest suite of the product): `tests/evals/lesson_routing/` (`dataset.json`, `metrics.py`, `run_eval.py`, `test_dataset.py`, `test_gates.py`).

### 2.2 Canned model output at no model cost

VERIFIED yes, three layered mechanisms:
1. Ordinary chat turn: `deeptutor/testing/turn_fixture.py` (202 lines). Gate `DEEPTUTOR_TURN_E2E_FIXTURE == "1"` exactly (`turn_fixture.py:85`, `ENV_VAR` at `:29`); refuses a home outside the system temp dir (`:89`) and non-loopback bind (`:100`). `ScriptedClient` (`:189`) replaces the OpenAI-compatible client seam in `build_openai_client` (`deeptutor/runtime/agentic/client.py`; unit-tested at `tests/testing/test_turn_fixture.py:20-28`). Script chosen by a `[[e2e:<name>]]` marker in the latest user message (`:106-129`). Scripts in `SCRIPTS` (`:58-`): `lesson-recursion` (contains `$$ n! = n \cdot (n-1)! $$`, a `Next:` line), `direct`, `slow` (~20 s), `default`, `lesson-continue`, `action-analogy`, `action-example`. It streams 40-character chunks with a per-script delay, then a usage-only chunk (`spec/backend/testing.md:17`). Adding a script means adding a dictionary entry; there is no script for backprop, Mermaid, or a figure.
2. Derived narration (Explainer): `runtime.narration_completion` injection seam (`deeptutor/services/session/turns/lifecycle.py:41,53`; used at `turns/narration.py:361`; exercised in `tests/services/session/test_explainer_narration.py:550,577,601`) plus `BaseTTSAdapter` replacement. `web/tests/e2e/fixtures/explainer-server.py` installs a typed completion (`:109,133`), a `SilentPCMAdapter` (`:159`) and nonce-guarded status/timing endpoints `/__e2e_explainer__/status|timing` (`:197-198`).
3. Background UI tasks: `explainer-server.py:31-66` intercepts `llm.complete` only for `CHAT_STARTERS` and `CHAT_ASK_HINT` scopes; titles use the ordinary fixture fallback.
- VERIFIED stack launcher: `web/scripts/e2e-fixture-stack.mjs` (225 lines), usage `node scripts/e2e-fixture-stack.mjs [--explainer] [playwright args]` from `web/` (`:8`). Owns backend (loopback, ports 8011 backend / 3011 web in the I8 runs) + web build, temp settings, refuses occupied ports, tears down (`explainer-README.md:1-6`). Default project `lesson-journeys`; `--explainer` selects project `explainer-journeys` (`e2e-fixture-stack.mjs:186-206`).
- Playwright projects (`web/playwright.config.ts`, 73 lines): `ui-audit`, `lesson-journeys` (`:36`), `explainer-journeys` (`:42`), `critical-turns` (`:48`), `multi-worker-turns-desktop|mobile`, `epub-reader-chromium|webkit`. The explainer project is default-off ("excluded from the general UI audit", `spec/web/tests.md:774-776`).
- Existing e2e specs: `web/tests/e2e/lesson-journeys.audit.ts` (28.7 KB, E2E-1..10b: reload reopens thread, cancelled reply persisted, units rendering, Continue, analogy/example), `explainer-journeys.audit.ts` (35.9 KB, 2 F19 cases, serial).
- `spec/backend/testing.md:17` states SCRIPTS holds "`lesson-recursion`, `direct`, `slow` and `default`": CONFLICT (stale) with code, which also has `lesson-continue`, `action-analogy`, `action-example`.
- The earlier lead `spec/egm/research/recon_e2e_fixture.md` described the fixture as unbuilt ("NOTHING implements `DEEPTUTOR_TURN_E2E_FIXTURE`"); that is now OUTDATED, the fixture exists (section above).

### 2.3 Web unit / node tests

- `web/package.json` scripts (VERIFIED): `test:node` (`scripts/run-node-tests.mjs`, compiles `tsconfig.node-tests.json` into `dist/node-tests`, runs `*.test.js` with the `register-node-test-aliases.cjs` loader), `test:unit` (vitest), `contracts:check`, `architecture:check`, `typecheck`, `lint`, `i18n:check` (= `i18n:parity` + `i18n:audit`), `check:fast`, `check` (adds build + `perf:check` route budgets), `audit`, `test:e2e:critical`, `test:e2e:multi-worker`.
- ~422 files in `web/tests`. Relevant: `explanation-coordinator.test.ts` (Node:test, pure coordinator), `explainer-*.spec.ts(x)` (about 20), `explanation-*.spec.tsx`, `quiet-lesson-player.spec.tsx`, `lesson-*.spec.tsx|ts`, `lesson-units.test.ts`, `mermaid-error-recovery.spec.tsx`, `visualize/`, `visualize-types.test.ts`, `video-player-controller.test.ts`.
- Playback/timing seam: `web/lib/speech-playback.ts` (94 lines). `createSpeechPlayback({createAudio, createObjectURL, revokeObjectURL})` accepts an injected audio object (`:14-17`), and `tests/explainer-speech-playback.spec.ts:13,36` supplies fake audio with `currentTime`, `duration`, `played` TimeRanges. The `SpeechAudio` interface (`:2-6`) exposes only `onended`, `onerror`, `onseeking`, `play`, `pause`; callbacks are `onStarted`, `onEnded(coverage "whole"|"partial")`, `onError`, `onStopped` (`:7-10`). There is NO `timeupdate`/progress event anywhere in this path. A highlight timed "against whole-clip playback events" can only be anchored to `PLAYBACK_STARTED` and `PLAYBACK_ENDED{coverage}` (`web/features/chat/model/explanation.ts:72-73`); anything between needs a new signal or a wall-clock timer measured in the fixture.
- Coordinator (VERIFIED `web/features/chat/model/explanation.ts`, 520 lines; types `explanation-types.ts`, 57 lines; checkpoint `explanation-checkpoint.ts`, 126 lines): pure reducer `createExplanationCoordinator({enabled})` (`:175`) with event vocabulary including `PREPARE_TARGET, REQUEST_NARRATION, SYNTHESIZE, PLAY, STOP_PLAYBACK, REQUEST_BATCH, RENDER_READY, ANSWER_READY, NARRATION_READY, AUDIO_READY, PLAYBACK_STARTED/ENDED/FAILED, WORK_FAILED/CANCELLED, POLICY_CHANGED, CHECKPOINT_SAVED/FAILED/CONFLICT, SELECT_TARGET, VOICE_ONSET, RETURN_HOME, CONTINUE_REQUESTED, PAUSE, RESUME, EXIT_MODE` (`:53-105`). Tokens (`ExplanationToken`, `:34`) and `isCurrentExplanationJob/Owner` (`:163,171`) implement the stale-drop rule. A "step pointer" has no representation: targets are `home_unit` only (`explanation-checkpoint.ts:13,53-57`; checkpoint units `not_started|started|completed|uncertain`, `:91`; max 128 units `:80`). So the E4 test needs a new target kind or an index field; the Node test pattern (dispatch events, assert returned effects, e.g. `explanation-coordinator.test.ts:226-228`) is directly reusable and costs no model.

### 2.4 Numeric / determinism test patterns

- VERIFIED shared-fixture determinism: `tests/fixtures/lesson_units_cases.json` with `contract: "lu1"`, golden `expected` objects (ids like `1-5a7bacd2`), read by both `tests/capabilities/test_lesson_units.py:19` and `web/tests/lesson-units.test.ts:18`; module docstring says any splitter change bumps `CONTRACT` (`deeptutor/capabilities/lesson/units.py:10`).
- PARTIAL numeric precedent: `pytest.approx`/`isclose` appear in unrelated tests (`tests/services/rag/eval/test_eval_metrics.py`, `tests/logging/test_llm_stats.py`, ...). NOT FOUND: any backpropagation, gradient, or ML-numeric computation in `deeptutor/` or `tests/`; `grep -i backprop` hits only `deeptutor/services/suggestions.py` and test text in `tests/services/test_suggestions.py`, `tests/services/memory/test_recall.py`, `tests/agents/question/test_mimic_source.py`, `tests/evals/lesson_routing/dataset.json:12`, `tests/fixtures/lesson_units_cases.json:800`. So the backprop numbers verifier is greenfield.
- VERIFIED existing deterministic validator-with-rejection pattern: `deeptutor/visualizers/tool.py:98-106` (`plugin.validate_payload` returning `(ok, data, error)`; failure becomes `ToolResult(success=False, metadata={visualizer, validation_error})`), tested in `tests/visualizers/test_registry_and_tool.py`. Mermaid and a `text/vnd.mermaid` payload are registered in `deeptutor/visualizers/builtin.py:185-214` (`id="mermaid"`, `native_renderer="mermaid"`). A new figure kind would fit this registry (declarative, JSON-schema validated, iframe sandbox per `deeptutor/visualizers/README.md`) or be a separate typed message.
- Sandbox warning relevant to "numbers computed by code": exec of model code is deny-list based (`concepts_brief_teaching_environment.md:119`); a hand-written pure function needs no sandbox.
- Timing determinism: the fake-audio injection and fake timers in `tests/explainer-speech-playback.spec.ts` are the existing pattern; the I8 evidence repeatedly notes that "fake-timer/pause-call evidence cannot supply acoustic/environment proof" (`..._i8_deterministic_evaluation.md:104-105`). Any highlight-timing claim must be labelled functional-ordering only.

## 3. Feature-flag documentation versus code (Q3)

Code truth (VERIFIED, `deeptutor/services/config/runtime_settings.py`):
- `:41-52`: comment "Supported lesson features are available by default. Explicit disable is respected." and `"lesson_experience": {explorations: True, reader: True, generation: True, selection_actions: True, explainer: True, quiet: True, interactive: True}`. All seven default True.
- `:954-966`: env overrides `DEEPTUTOR_LESSON_EXPLORATIONS|READER|GENERATION|SELECTION_ACTIONS|EXPLAINER|QUIET|INTERACTIVE`.
- `:1415-1417`: normalisation coerces each key with the same defaults. `:1547-1550` `lesson_flags()` reads per call.
- `deeptutor/services/session/learning_mode.py:12-35`: `audio_policy_enabled` requires flags `explorations, reader, generation, selection_actions, explainer` plus the mode flag and store methods; accepts `quiet` and `interactive` identically. So with defaults Interactive policy is enabled when the store supports it (`deeptutor/api/routers/sessions.py:92`: `"interactive": narration_supported and interactive_policy_enabled(store)`). Note the response model `LessonExperienceFlags` defaults are all `False` (`sessions.py:47-54`), which are schema defaults, not runtime defaults.

Conflicting statements (CONFLICT unless noted):
1. `deeptutor/services/config/runtime_settings.py:1548` docstring: "The explorable-lesson switches, read at call time (all off by default)." vs `:44-52` all True. Stale code comment.
2. `spec/backend/services/config.md:240`: `DEFAULT_SYSTEM_SETTINGS["lesson_experience"] = {"explorations": False, "reader": False, "generation": False, "selection_actions": False}` vs `spec/backend/services/config.md:23-24` "defaults explorations, reader, generation, selection actions, explainer, Quiet and Interactive to true" and the code. The spec contradicts itself.
3. `spec/web/components-chat-home.md:277`: "Automatic expansion requires the default-off Explainer flag, reader, explorations, grounding and advertised `explain`" vs `explainer: True` at `runtime_settings.py:49`.
4. `spec/web/features-chat.md:440`: heading "## I4 Quiet foundation (default off)" vs `quiet: True` at `:50`.
5. `spec/egm/conversational_explainer_i8_results.md:4-5`: "Quiet production flags remain off ... Interactive remains unsupported and hard disabled on client/server." and `..._i8_deterministic_evaluation.md:112`: "Production feature flags remain disabled."; `:81` "default-false flags". Written 2026-11-01 against `bcb8d7236`; superseded for defaults by `quiet_audio_verification_20261102.md:22-24` and by `spec/backend/api-sessions.md:12`.
6. `spec/egm/conversational_explainer_local_preview.md:7-9`: "Six implemented lesson capabilities now default on in source ...; Interactive remains disabled." and `spec/egm/quiet_audio_verification_20261102.md:22-23` "six supported lesson features now default on", `:29-30` "Interactive remains unavailable in both API and frontend; mode resolution still rejects it." vs code: seven keys True including `interactive` (`runtime_settings.py:51`) and `learning_mode.py:21,101` accepting `interactive`. Also `spec/web/contracts.md:10` "All seven features default on" and `spec/backend/api-sessions.md:12` "All seven lesson features default on" agree with code, so the specs disagree with each other.
7. `deeptutor/core/turn_request.py:225-226` comment: "Schema recognition is not activation: Interactive still fails server policy until its separately recorded S-VOICE mechanism/environment qualification." vs `learning_mode.py:101` which authorises `interactive` whenever its flag and the store seams are present, and flag default True. Later `spec/egm/interactive_20261102_implementation.md:9` says Home offers "Chat, Step by step, Quiet and Interactive". The comment is stale or the "false" path is outside what I read; flag as unresolved.
8. `spec/backend/capabilities-lesson.md:8-9` "Interactive cannot reach production activation because mechanism qualification is still false." Same tension as 7 (policy statement, not a code gate I could find).
9. Historical default-off statements that are correct for their date but stale now (not conflicts if read as history): `spec/egm/concepts_brief_slice2.md:335` ("`selection_actions`, off by default"), `spec/egm/design_draft.md:963,1075,1397,1410`, `spec/egm/conversational_explainer_implementation_design_v1.md:693` ("Add default-false keys"), `..._i4_implementation.md:83` ("All new flags default false").
10. Test-default usage is a different meaning, no conflict: `spec/web/tests.md:106` (coordinator default-off = `enabled` option false), `:774` (Playwright project default-off), `spec/backend/testing.md:32` (fixture off unless `"1"`).
- Effective-state caveat (VERIFIED): the `explainer-server.py` fixture and the I8 deterministic runs set process env overrides `DEEPTUTOR_LESSON_*`; positive overrides must be absent for stored flags to be revocable (`..._i8_teaching_evaluation.md:90-92`). For an experiment, arm assignment should not rely on these globals (they are per-process, per-call reads: `spec/backend/services/config.md:242`).

## 4. Deployment, quota and timeout facts (Q4)

Azure model:
- VERIFIED `spec/egm/spike_report.md:9`: "`azure_openai` binding, deployment `gpt-4.1-mini`, `api_version` `2025-04-01-preview` ... streamed Chat Completions". `spec/egm/baselines.md:14`: "`azure_openai` / `gpt-4.1-mini`, Chat Completions through `AsyncAzureOpenAI`". `spec/egm/concepts_brief_teaching_environment.md:37`: "Azure gpt-4.1-mini only". `quiet_audio_verification_20261102.md:61,137`: "Azure `gpt-4.1-mini` | Real text inference HTTP 200."
- NOT FOUND: any stated Azure deployment limit, TPM/RPM, concurrency or quota for the `gpt-4.1-mini` deployment in the files I was allowed to read. (The file that may hold the endpoint/limits is the untracked `azure-openai-setup.json`; deliberately not opened.) No document states Azure rate limits.
- Quota facts that are documented are for other providers: OpenAI `gpt-4o-mini-tts` returned 429 `insufficient_quota` / `credit_balance_exhausted` (`quiet_audio_verification_20261102.md:62-64,130,144`); `gpt-4o-mini-tts` on the Azure resource returned 404 `DeploymentNotFound` (`:69`); Gemini free tier "request metric reported limit 3" with HTTP 429 (`conversational_explainer_i7_gemini_validation.md:55`); OpenAI STT 429 (`interactive_20261102_local_availability.md:39`).

`docs-for-user/FREE_TIER_DEPLOYMENT.md` (untracked, dated 3 November 2026, baseline `7addfd359`; 57 lines) quotes:
- `:5` "**Recommendation: run AVEN on one Oracle Cloud Always Free Linux VM, using the existing Docker build, persistent storage, and Caddy for HTTPS.** ... Start with a small private pilot; capacity must be measured before expanding."
- `:21` "Use one Ubuntu ARM64 VM with **2 OCPUs, 12 GB RAM**, and initially **100 GB disk** ... Oracle currently documents 1,500 OCPU-hours, 9,000 GB-hours, and 200 GB total block storage ... idle instances may be reclaimed."
- `:30` "Run **one backend worker with memory coordination** initially; Redis becomes necessary for multiple workers."
- `:17` "**Keep SQLite for the initial deployment.**" PocketBase lacks store operations needed for grounded selections, narration and checkpoints.
- `:52` "A strict zero-cost pilot must use verified free provider quotas or disable affected features; free hosting alone does not make AI calls free." Interactive microphone needs HTTPS (`:53`).
- `:53` "Start with basic parsing and limited document sizes/concurrency; defer heavy OCR, local model inference, Manim, and media generation until dependencies and memory are measured."
- `:55` "No deployment or application test run is established by this source review." Ports `:24`: Next.js 3782, FastAPI 8001.
- Not stated there: model name, token/rate limits, request timeouts.

Timeouts and bounds in code/docs (VERIFIED):
- Agent loop stream idle timeout 90 s: `deeptutor/agents/loop/agent_loop.py:112` (`_STREAM_IDLE_TIMEOUT_SECONDS = 90.0`), provider retry delays `(0.5, 1.5)` at `:111`.
- Session title generation timeout 20 s: `deeptutor/services/session/turns/title_service.py:127`.
- Chat response timeout setting default 180 s, range 30-1800: `deeptutor/api/routers/settings.py:160,165-166`.
- Derived narration: `max_tokens=1800` per completion, up to 2 completions (one rewrite), 12,000-character output cap (`deeptutor/capabilities/lesson/explainer.py:33-54`). Visualize default `max_tokens` 16000 and `max_rounds=5` (`deeptutor/agents/visualize/capability.py:~190-195`).
- Policy refresh: 2 s poll + 2 s deadline, 4 s foreground revocation bound (`..._i8_deterministic_evaluation.md:84-88`, `..._i8_results.md:35`).
- E1 harness per-turn timeout 240 s (`baselines.md:79`).
- Security guard sliding-window rate limit default 300 requests / 60 s, disabled by default (`docs-for-user/SECURITY_GUARD.md:12`; `deeptutor/api/security_guard.py:3`).
- Measured model latency on this path: time to first content 4.3-10.9 s, median ~6.4 s (`baselines.md:63`); PR3 arm median 7.3 s, p90 16.6 s over 100 turns (`:79`).
- Busy/lease behaviour: held-title lease 1,800 ms in fixture; four busy replies per journey in F19 (`..._i8_results.md:34`).

Where provider/model configuration is read (file names only):
- Per-home settings directory `data/user/settings/` (`spec/README.md:119`; `RuntimeSettingsService.path_for(name)` at `runtime_settings.py:562-564`). JSON documents: `system.json` (carries `lesson_experience`, `web_search_source_filtering`, etc.), `auth.json`, `integrations.json` (`runtime_settings.py:568-608`), `model_catalog.json` (LLM/embedding/TTS profiles and active selection; `deeptutor/services/llm/config.py:6`), `main.yaml` (language/logging, written by CI at `.github/workflows/tests.yml:285-294` per recon). Also `usage.sqlite3` under the user root (`usage_ledger.py:~40`).
- The fixture-safe synthetic catalog is `tests/fixtures/ci_model_catalog.json` (`explainer-README.md:56-60`: `--seed` "copies only the checked-in synthetic CI model catalog").
- Env override `DEEPTUTOR_HOME` isolates a run; `.env` is ignored by design (`AGENT.md`, `spec/README.md:119`).
- The untracked `azure-openai-setup.json` at repo root is not part of this read-path (not opened).

## 5. Specs affected by a figure feature (Q5)

`spec/README.md` convention (VERIFIED): the file contains no contract-update procedure. Its relevant statements are: package-level contracts, "[All files and change status](FILE_MANIFEST.md)" (`:3`), "Every contract is reachable through the area indexes below. [The file manifest] provides a direct link to every spec document" (`:48`), and settings JSON is documented at `:119`. The requirement lives in `AGENT.md:20`: "`spec/` is the source of truth. Read the matching contract before changing a package; update it in the same change." and `CLAUDE.md`: "Read `spec/README.md` and the relevant package contract before exploring code." Flow: brainstorm -> draft -> review -> resolve -> implement -> drift report, "Approved designs are final only after the human approves" (`AGENT.md:23-31`). Also required in the same change (from existing checks): `npm run contracts:check` (generated TS vs `web/contracts/schema/*.json`, stale at baseline), `python scripts/export_frontend_contracts.py --check`, `python scripts/check_architecture.py`, `.importlinter`, `web/.dependency-cruiser.cjs`, i18n parity (`npm run i18n:check`, `scripts/i18n_parity.mjs` compares `web/locales/en` vs `zh`; locale dirs present: `de en fr pl uk zh`). New spec files should be added to `spec/FILE_MANIFEST.md` (inference from `README.md:48`; not stated as a rule). `.github/pull_request_template.md` requires "I have updated the documentation (if necessary)" and a Module(s) checklist.

Contract files likely to need updates if a figure were added (one line each):
- Backend
  - `spec/backend/capabilities-lesson.md`: lesson loop, `lu1` unit splitting, stretch prompts, narration fragments; where a figure/step list would be attached to units.
  - `spec/backend/services/session-turns.md`: turn preparer/executor, `metadata.lesson_units`, derived narration journal, selection actions; message-metadata additions would be listed here (`:177`).
  - `spec/backend/services/session-stores.md`: SQLite/PocketBase session store seams (checkpoint CAS, retirement); needed if figure/step state persists.
  - `spec/backend/api-sessions.md`: `/api/sessions/capabilities` flags, checkpoint API, `LessonExperienceFlags` (`sessions.py:47`).
  - `spec/backend/api-contracts.md`: `TurnRequest` fields (`lesson_start`, `lesson_continue`, `learning_mode`, `explanation_*`) and the wire protocol.
  - `spec/backend/api-unified_ws.md`: `/ws` protocol 2.0 commands and events.
  - `spec/backend/api-visualizers.md`, `spec/backend/domain-visualizers.md`: visualizer registry, payload validation, store, iframe renderers (`deeptutor/visualizers/*`).
  - `spec/backend/agents-visualize.md`: visualize capability, validation result envelope, `max_tokens`/rounds.
  - `spec/backend/tools-builtin.md`, `spec/backend/agents-tools-shared.md`: tool descriptors and tool-result shape if a figure tool were added.
  - `spec/backend/services/config.md`: `lesson_experience` flags and defaults (`:23`, `:240` already inconsistent).
  - `spec/backend/services/llm-streaming-usage.md`, `spec/backend/services/llm.md`: usage/ledger, `TurnUsage`.
  - `spec/backend/core-i18n.md`, `spec/backend/capabilities-prompts.md`, `spec/backend/services/prompt.md`: backend i18n/prompt strings for any new instruction text.
  - `spec/backend/testing.md`: `deeptutor/testing` fixture and scripts (stale script list).
  - `spec/backend/core-core.md`: core value types (message/metadata types).
- Tests
  - `spec/tests/backend-tests.md`: pytest layout, markers and CI.
  - `spec/web/tests.md`: web unit, Node, F19 e2e, route budgets (explainer sections at `:106`, `:774`).
- Web
  - `spec/web/features-chat.md`: chat feature, coordinator, quiet foundation, retained input (the I4-I6 sections at `:440-562`).
  - `spec/web/components-chat-home.md`: Home host, Selection Tutor panel, explain actions.
  - `spec/web/components-chat.md`, `spec/web/components-chat-preview.md`: message rendering components.
  - `spec/web/components-visualize.md`, `spec/web/lib-rendering-utilities.md`: Mermaid/KaTeX/visualization rendering.
  - `spec/web/lib-chat-session.md`: `session-api`, `explanation-policy`, `lesson-units`, `speech-playback`, `narration-audio` modules.
  - `spec/web/contracts.md`: generated contracts and flag defaults (`:10`).
  - `spec/web/i18n-locales.md`: locale files and key baseline.
  - `spec/web/hooks.md`, `spec/web/context.md`: hooks and contexts that carry lesson/explainer state.
  - `spec/web/tooling.md`: build, route budgets, Playwright config.
- Egm (design process, not contracts): `spec/egm/concepts_brief_teaching_environment.md` (current brief, untracked), `spec/egm/research/teaching-environment/*`.

## 6. Observability (Q6)

Logger usage (VERIFIED, `logging.getLogger`):
- Lessons: `deeptutor/capabilities/lesson/loop.py:20,29` (`logger.warning("lesson flags unreadable; lesson extension inactive")`), `deeptutor/capabilities/lesson/units.py:22,244` (`"lesson units splitter failed"`). `explainer.py`, `summary.py` have no logger.
- Turn code: `deeptutor/services/session/turns/executor.py:64`, `lifecycle.py:29`, `learning_adapter.py:19` (3 warnings at `:112,163,300`), `title_service.py:18`. `turns/narration.py` has no logger (`getLogger` not found in it).
- Visualizers: `deeptutor/agents/visualize/capability.py:30` (warnings at `:186`, debug at `:267`), `deeptutor/agents/visualize/models.py:10` (warnings at `:98,102` for unknown genre/render type). `deeptutor/visualizers/*.py` (tool, registry, builtin, store) contain no logger.
- Agent loop: `deeptutor/agents/loop/agent_loop.py:1735-1764` logs `agent_loop_round_complete model=... call_id=... finish_reason=... requested_max_tokens=... prompt_tokens=... completion_tokens=... output_chars=... tool_call_chars=... tool_call_count=...` at INFO, or WARNING when truncated, reasoning budget exhausted, or an empty round. Provider-retry warnings at `:513,555,633,1528,1849`.
- Learning evidence: `deeptutor/learning/lesson_evidence.py:439` (separate path; narration-like `max_tokens=1800`).

Telemetry / analytics:
- NOT FOUND product analytics or event telemetry in `deeptutor/` or `web/` for lesson/explainer (grep hits only `deeptutor/services/llm/telemetry.py` (`track_llm_call` decorator, logging only), `deeptutor/services/practice/analytics.py` (practice domain), `web/lib/practice-api.ts`).
- Usage accounting: `deeptutor/services/llm/metrics.py:19-67` `TurnUsage(session_id, turn_id, source)` collects `calls` and `summary()` fields: prompt/completion/total tokens, cache read/creation, reasoning tokens, `duration_seconds`, `total_calls`, `ttft_seconds`, `generation_seconds`, `tokens_per_second`, `estimated_calls`, `call_details`. Persisted per call to `usage.sqlite3` table `llm_calls(call_id, started_at, session_id, turn_id, source, usage_json)` via `usage_ledger.record_call` (`usage_ledger.py:42-73`); `_CALL_FIELDS` allowlist at `:15-`; read back by `usage_records` (`:76`) and exposed at `/api/settings/usage` (used by the I8 collector, `..._i8_teaching_evaluation.md:175-185`).
- Per-turn "source" tag: set in `deeptutor/services/session/turns/executor.py:233-235` as `TurnUsage(..., source=capability_name)` and in `deeptutor/runtime/orchestrator.py:146-148` as `source=cap_name` when no matching collector exists; other literals: `"attachment_parsing"` (`executor.py:399`), `"mastery"` (`learning_adapter.py:191-341`), `"turn_runtime"` (`lifecycle.py:625,652`, `request_preparer.py:1078`, `title_service.py:161`). There is no experiment arm tag; `source` is a free string, so a new literal or a metadata field would be needed to attribute usage to arm A/B/C. Narration derived turns carry usage in `DONE.metadata.usage_summary` (`..._i8_teaching_evaluation.md:168-173`).
- Rejected tool payloads: PARTIAL. `deeptutor/visualizers/tool.py:98-106` returns `ToolResult(success=False, content="<Name> payload validation failed: <error>...", metadata={"visualizer": id, "validation_error": error})` to the model loop. There is no `logger` call in that file, so the rejected payload text is not written to application logs by the tool. It reaches the model as a tool message and is surfaced in the turn's trace events (StreamBus/journal, persisted by `TurnEventJournal`; `spec/README.md:85`), but the raw submitted payload is not echoed in the result (only the error string). `deeptutor/agents/visualize/capability.py:~200-206` raises `RuntimeError` ("no payload", or tool-calling disabled message) when no valid envelope was produced; nothing logs the last rejected payload. For narration, strict-preparation rejections are application errors (code `unsupported_format|over_budget`, `explainer.py:51-54`) with no body logging; I8 had to build a separate "observer" server to capture receipts because "rejected raw scripts were not captured" (`..._i8_teaching_evaluation.md:832-834`; `..._i8_results.md:57-59,64-66`). So there is no existing place that records rejected model payloads; an experiment that needs them must add logging (and decide on retention/PII).
- Fixture-side counters: `/__e2e_explainer__/status` and `/timing` expose logical-start/wire-attempt counters, hold times, completion-call counts (`explainer-README.md:30-38`, `explainer-server.py:180-198`); these exist only under the fixture.
- Browser: DOM/timeline captured by Playwright traces (`--trace=on`), `quiet-journey-evidence` JSON (`explainer-README.md:75-77`). No in-product timing beacon.

## 7. Human-evaluation prior art (Q7)

- NOT FOUND any learner-study protocol, participant recruitment, informed-consent, ethics/IRB, data-retention, or participant-identifier handling in `spec/`, `docs/`, `docs-for-user/`, `CONTRIBUTING.md`. (grep for `participant|consent|IRB|ethics|pre-test|post-test|counterbalanc|within-subject|between-subject` over `spec/egm` returned only the planning mentions below plus an unrelated microphone-consent matter.)
- `the-inevitable-vision-capabilities/` (names only): `REFERENCE_REPOSITORY_ADAPTATION_PLAN.md`, and `archaeology/{Deepseek-Harness,Eve,Hermes-Agent,Opencode,OpenHands,Prime-Agent,SWE-Agent,SYNTHESIS}.md`. These are agent-harness reference notes. No learner-study material. NOT FOUND.
- Planned but unbuilt human work exists on paper:
  - `spec/egm/concepts_brief_teaching_environment.md:171` (E0, arms a/b/c, "Small paired check ... Pre-registered stop: no gain of (c) over (b) on a transfer item and an interrupt-then-resume task means ship (b) and stop. A negative-control topic ... Treat E0 as feasibility and usability, not proof of benefit"; Required row: "Protocol and participants"). Pre-review v0: `concepts_brief_teaching_environment_v0_pre_review.md:166` (E5 "Small paired comparison with a short comprehension check and an interruption task ... needs participants and protocol").
  - `spec/egm/concepts_brief_slice2.md:239,308`: think-aloud with at least five naive learners (can they say what each action does, where an earlier answer went, can they return and press Continue unaided); "Never reported as learning improvement."
  - `spec/egm/design_draft.md:660-670`: blind human review protocol with Cohen's kappa for model outputs (reviewers, not learners).
  - `spec/egm/research/teaching-environment/pedagogy_and_patterns.md:51,504`: cited multimedia studies are "directional"; "the first evaluation (4-5 prompts ... then a small learner study) is itself a contribution."
  - `spec/egm/goldfish_raw/contextual_learning_brainstorm_synthesis.md:193`: "set targets before data is seen; think-aloud with 5 or more naive learners; report engagement separately and never as learning."
- Adjacent but not a study protocol: `docs/verification/mastery-semantic-assessment.md` (grading of learner answers inside the product), `deeptutor/learning/` (mastery/practice features), usable only as an in-product answer-grader, not as a research instrument.
- Data-handling facts that matter for a study: sessions, messages and usage are stored per account/workspace in SQLite under `DEEPTUTOR_HOME/data` (`spec/README.md:121`); auth is disabled by default (`runtime_settings.py:101-103` per recon, `deeptutor/services/auth.py:4`), so participants would share one local-admin identity unless auth is enabled. The I8 evidence archive scanned for credentials/audio and excluded private captures (`..._i8_teaching_evaluation.md:818-831`), a precedent for sanitising artifacts, not a consent procedure.

## 8. Cross-checks of the prior lead reports

- `spec/egm/research/teaching-environment/repo_evidence.md:33`: "all 7 lesson flags default `True` `runtime_settings.py:44-52`; docstring at `:1548` stale" -> VERIFIED.
- `spec/egm/research/recon_e2e_fixture.md`: VERIFIED accurate for seams (`build_openai_client`, SimpleNamespace chunk shape, 90 s idle) but OUTDATED on "nothing implements the fixture".
- `i8_results.md:21` "chat 1,003/1,020 KB" - not re-measured (NOT FOUND, no build run). Route budgets are enforced by `web/scripts/route_budgets.mjs`; a new figure component in the chat route would count against them.
- `docs-for-user/FREE_TIER_DEPLOYMENT.md:13` says recent commits "add ... conversational explanations, and quiet/interactive audio modes": consistent with `d29ff1789`.

## What the protocol can reuse

1. Arm A content path: existing Explainer (`lesson` capability, `lu1` units, KaTeX via markdown, Mermaid via visualizer/`mermaid` renderer), no change needed.
2. No-cost scripted stack: `DEEPTUTOR_TURN_E2E_FIXTURE=1` `ScriptedClient` (`deeptutor/testing/turn_fixture.py`), `[[e2e:<name>]]` markers, `web/scripts/e2e-fixture-stack.mjs [--explainer]`, `web/tests/e2e/fixtures/explainer-server.py` (typed narration completion, SilentPCM TTS, nonce-guarded status/timing), `lesson-journeys` and `explainer-journeys` Playwright projects as templates.
3. Coordinator test pattern: Node:test over `createExplanationCoordinator` dispatch/effects (`web/tests/explanation-coordinator.test.ts`), token/stale-drop helpers `isCurrentExplanationJob/Owner`.
4. Playback test pattern: injectable `createAudio` in `createSpeechPlayback` and `tests/explainer-speech-playback.spec.ts` fakes (start and whole/partial end events only).
5. Shared golden-fixture pattern (`tests/fixtures/lesson_units_cases.json` read from Python and TS) for deterministic backprop numbers and step ids.
6. Validator-with-rejection pattern (`deeptutor/visualizers/protocol.py`/`tool.py` `validate_payload` and `ToolResult(success=False)`) and the visualizer registry/README (declarative JSON-schema payload, sandboxed iframe) if the figure is a registered renderer.
7. Content rubric and review packaging: six-dimension 0/1/2 rubric, `REVIEW-INSTRUCTIONS.md`, `review-score-template.json`, blind pair/kappa protocol from `design_draft.md:660-670`.
8. Pre-registration and cost discipline: `baselines.md` rerun protocol style, owner rule of 4-5 live prompts, 240 s per-turn timeout/rerun-once, `usage.sqlite3` ledger and `/api/settings/usage` for spend, SHA-256 frozen-evidence manifests.
9. Prompt dataset: `tests/evals/lesson_routing/dataset.json` (L02 backprop prompt) and `run_eval.py` CLI.
10. Model/config facts: Azure `gpt-4.1-mini` only, `api_version 2025-04-01-preview` (spike), 90 s idle stream timeout, narration cap 1,800 tokens, free-tier VM sizing (`FREE_TIER_DEPLOYMENT.md`) as the deployment target.
11. Existing planning text for the three arms and checks: `concepts_brief_teaching_environment.md:171-176` (E0, E3, E4, E5).

## What the protocol must build

1. The learner outcome instrument: comprehension and transfer questions, interrupt-then-resume task, scoring key, pre-registered stop rule, negative-control topic, counterbalancing/assignment of arm per participant. None exists.
2. Participant handling: recruitment, informed consent text, data retention and anonymisation, participant ids, whether auth is enabled, sanitising of stored sessions/usage; the repo has no precedent. Declared as feasibility/usability only given tiny N (per the brainstorm reviews).
3. The figure itself: a pure, hand-written backprop calculator (numbers computed by code), the figure template/renderer (static completed SVG for B; stepwise reveal for C), step list schema, and validator that rejects a wrong label (E3). Greenfield; no backprop numeric code exists.
4. Arm routing: a way to run A, B and C from the same lesson source with identical text, assigned per participant, without relying on process-wide `lesson_experience` flags; plus canned scripts in `turn_fixture.SCRIPTS` (backprop text with KaTeX/Mermaid and, for B/C, figure references) so the arms are deterministic and costless.
5. Step pointer in the coordinator (E4): a target kind or step index (current checkpoint supports only `home_unit`, 128 units max, states `not_started|started|completed|uncertain`), reducer events, supersession/stale-drop tests, and the checkpoint DTO/schema/generated-contract updates.
6. Highlight timing check (E5): the playback path emits only start and whole/partial end (no `timeupdate`); a fixture must measure reveal timing against `PLAYBACK_STARTED`/`PLAYBACK_ENDED` or add an explicit progress signal; scope the claim to functional ordering, not acoustic sync.
7. Logging for the experiment: arm tag on `TurnUsage.source` or message metadata; logging of rejected tool/narration payloads (currently none: `visualizers/tool.py:98-106` returns the error only; I8 failed to capture rejected scripts); timing events per reveal; a place and format for per-participant records.
8. Replacement for the lost I8 harness pieces if live runs are wanted (collector with operation budget, usage snapshot, review packet builder): the originals were in `AppData\Local\Temp\deeptutor-i8-evaluation`, now missing.
9. Spec and contract updates in the same change (section 5 list), generated contracts regeneration, i18n keys for en and zh at minimum (parity check) plus de/pl/fr/uk fallbacks as the repo handles them, route-budget check if a figure component lands in the chat bundle (chat budget was 1,003/1,020 KB, 17 KB headroom).
10. A declared model budget for any live arm-text generation (separate from I8's 30,000 tokens), within the 4-5 prompt rule unless the owner approves more; Azure limits are unknown and must be measured, not assumed.
11. Reconciliation of flag documentation (section 3 conflicts) before the protocol cites "what the default Explainer does", and a check that the d29ff1789 tree behaves as the I8 evidence describes (re-run the deterministic subsets, not done here).
12. A human reviewer plan for content correctness of generated text and figure labels (the I8 technical-precision findings show gpt-4.1-mini errors in explanation text), since AI review alone was how I8 judged correctness.
