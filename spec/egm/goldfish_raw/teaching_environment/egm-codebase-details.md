<!-- Raw reviewer report. Reviewer: egm-codebase-details (Codebase Details Brainstormer). Task/agent id: a9302c3c13afb87c4. tool_uses: 20, duration_ms: 414597. Status: completed. Written verbatim by synthesizer. -->

REVIEW OF `spec/egm/concepts_brief_teaching_environment.md` (BRAINSTORM, Codebase Details Brainstormer)

Lens: observability and 3 AM debuggability, plus code-vs-brief fidelity. I also answered the owner's wider questions where my reading supports it.

**Verified directly in the repo**
- `explanation.ts`: `isCurrentExplanationJob` at line 163, `createExplanationCoordinator` at 175, the stale-token drop at 319, and `INPUT_RETAINED` at 416.
- `event_preview.py`: 200 events and 128 KB at lines 14-15, and `_CARD_METADATA_KEYS = ("ask_user", "mastery_question")` at line 36.
- `route_budgets.mjs:13-14`: the budget is 1,020 KB for both chat routes.
- `web/package.json`: chart.js, cytoscape, mermaid and rehype-katex are declared.
- `narration.py:328-425` and `llm/metrics.py:19-26`.

**Relied on the evidence file, not re-read by me**
- The 1020/1020 KB current usage.
- Cytoscape being unused. My import grep timed out.
- `ChatMessageList.tsx:832` gating the visualization renderer.
- The `/sessions` PocketBase limits.
- The lines cited for lesson units and the narration input.

**Overall:** the brief is honest and mostly well labelled. The repo claims I checked are accurate. Its main weaknesses are these:
- It never says where the single writer lives.
- It never says which component "the Explainer" is.
- It has no runtime telemetry plan.
- It over-weights an Excalidraw spike.
- It treats "reuse existing renderers" as cheaper than it is.

---

## A. Observability and operational debuggability (persona dimension)

**A1. Blocker. Single-writer location and Explainer identity are undefined, so there is no single place to debug.**
- Operational risk:
  - The brief says "the Explainer" plans visuals and "the coordinator" fences stale operations (§2 row 3, §4, §5).
  - In the repo these are three different things.
  - The lesson text comes from the chat loop's `lesson` extension.
  - The narration generator is a tool-less completion that sees only the text target (`explainer.py:21-26`) and takes a closed, references-only `ExplanationRequest` (`turn_request.py:148-166`, `extra="forbid"`).
  - The coordinator is a page-local client reducer (`explanation.ts:21`, "performs no I/O").
  - A client-side executor that fences with coordinator tokens cannot also be the server-side writer that persists to SQLite (§7).
  - That split means one accepted or rejected board step could be recorded in two places that disagree. No server record would exist of an operation the client dropped as stale (`explanation.ts:319`).
- Mitigation requirement:
  - The brief must state, before any design, where plan generation runs: at lesson generation, in narration, or in a new derived turn.
  - It must also state where the executor runs, and which side is authoritative for "accepted".
  - Every accepted or rejected operation needs a server-visible record with a reason code (`stale_intent`, `schema_invalid`, `cap_exceeded`, `unresolved_ref`, `unverified`). Client-only drops would otherwise leave no trace.

**A2. Major. No telemetry or success-metric section.**
- The brief has E1-E5, but no runtime signals.
- Mitigation requirement. Name these minimum signals in the brief:
  - Counters: proposals received, accepted and rejected (by reason); stale drops; validator retries per plan; elements per step; fallback-to-text count.
  - Rates and latency: share of steps shown "unverified"; and the latency from step request to applied.
  - Budgets: model tokens per lesson unit (via `TurnUsage`, `llm/metrics.py:19-26`, which already carries `session_id`, `turn_id`, `source`); and the share of steps delivered when the board surface fails to load.

**A3. Major. Correlation identity is missing.**
- The fence token `{experienceId, epoch, intentId, targetKey, targetRevision, jobId, attemptId}` (`explanation.ts:34-40`) exists only in the browser.
- Journaled server events do not carry it.
- Mitigation requirement. Every board operation record must carry `session_id`, `turn_id`, unit id, `targetRevision`, `intentId`, `attemptId`, the board revision, and the author. Without these you cannot join "learner interrupted at 14:02" to "board op 37 dropped".

**A4. Major. Replay and rebuild claim is not reproducible as written.**
- §7 says "visual state rebuilt from the log".
- If the log stores intents and a layout compiler computes positions, any compiler change silently changes old sessions.
- If it stores resolved geometry, say so.
- Narration already stores `prompt_version` and `model_binding` (`narration.py:376-377`), which is the right precedent.
- Mitigation requirement. Each log row records the validated typed plan, prompt version, model binding, vocabulary version and layout-compiler version, plus either resolved geometry or a pinned compiler. Reload must not regenerate anything with the model.

**A5. Major. Silent truncation on reload.**
- The brief notes the preview caps (§7). It does not say what an engineer sees when the cap bites.
- `event_preview.py` drops events beyond 200 events or 128 KB, and only the two named card keys are protected (line 36).
- The evidence file reports no per-event size cap in the journal; I did not re-verify that.
- Mitigation requirement. Give the board its own read path with an explicit "truncated, N missing" marker. A board that reloads partly drawn with no signal looks like a model error, not a platform limit.

**A6. Major. Narration-style failure handling would hide board failures.**
- `run_narration` catches `Exception` and reports only `str(exc)` in an `ERROR` event (`narration.py:394-395`). I found no logger call in that path.
- If the board copies this pattern, an invalid-plan failure leaves nothing in server logs and nothing in a metric.
- Mitigation requirement. Board execution must log structured failures (reason code, ids, size) and not rely on the event stream alone.

**A7. Major. Cost attribution for parallel specialists.**
- `current_usage` is a context variable set per turn (`narration.py:333`).
- Parallel tool calls run through `asyncio.gather` (per the evidence file, `tool_dispatch.py:331`). That the context variable behaves correctly across them is [U].
- Mitigation requirement. Tag each specialist call with its own `source` so a lesson's token cost can be summed and an over-budget unit identified. Set a per-unit cap, and a degrade-to-text path when it is hit. For scale, narration uses `max_tokens=1800` (`explainer.py:39`).

**A8. Minor. No kill switch or degradation rule.**
- Lesson features sit behind seven runtime flags (`runtime_settings.py:44-52` per the evidence file).
- The brief should require a board flag so an on-call can turn it off.
- On or off, the lesson must still be complete as text and KaTeX.

**A9. Minor. Frontend failure visibility.**
- The coordinator model files I searched contain no diagnostics or telemetry hooks.
- Chunk-load failure for a lazy lane, or a canvas crash, would be invisible.
- Require a client error boundary and a counter for lane load failures, with the text fallback shown.

**A10. Nit. Free-tier storage.**
- An operation log grows SQLite on a single-worker, single-VM deployment (`FREE_TIER_DEPLOYMENT.md:30`).
- It also grows backups.
- State a retention or size cap.

---

## B. Does it improve teaching, and does it duplicate what exists?

**B1. Major. The brief cannot tell "board" benefit from "deterministic stepped rendering" benefit.**
- Concept C bundles three things: a shared space, step-by-step reveal, and deterministic rendering. E5 compares one board against the existing Explainer.
- A win would not show which of the three helped.
- Recommendation. E5 should have three arms:
  - the existing Explainer with KaTeX;
  - Concept B, a stepped typed panel without a log or shared canvas;
  - the full board.
- Falsifier: if arm 2 matches arm 3 on comprehension and on an interruption task, the log, the executor and Excalidraw add nothing.
- Add a pre-registered threshold and sample size. E5 has neither.

**B2. Major. Backpropagation is the right stress test for representation and a weak test for the board.**
- It is deterministic, with ground truth that exec can compute. That suits typed graph plus KaTeX plus numbers.
- It does not exercise the places a shared drawing space should matter, which are free sketch and learner annotation.
- The two smaller scenarios do.
- Recommendation. Keep backprop as the structured-lane test. Add one interruption question whose answer depends on board state, such as "why is this gradient negative?". Add one learner-drawing check. Without both, E5 cannot show the board helps.

**B3. Major. An operation log may be unnecessary for the flagship.**
- A reveal of "step k shows nodes and values up to k" can be N pre-validated frames of one deterministic figure.
- The repo already has a schema-validated typed-payload path with retry (`visualizers/tool.py:61-120`, envelope in the `result` event, payload cap 200,000 chars).
- It also has a tool-result metadata channel and a tab host (`SessionViewerPanel.tsx:969-996`).
- The brief says there is no per-session revision store (correct), then proposes one. Justify it with a case that frames cannot cover. The only candidate I see is learner or agent edits to a persistent shared board.
- Until that case exists, a per-unit stepped figure keyed by `unit_id` plus `revision` is the cheaper baseline to beat.

**B4. Major. "Reuse Mermaid, Chart.js, KaTeX, GeoGebra and exec before adding any library" (§11) overstates how cheap reuse is.**
- Per the evidence file, `VisualizationViewer` renders only when `msg.capability === "visualize"` (`ChatMessageList.tsx:832`).
- Lessons and Little Aven render markdown only.
- GeoGebra loads from geogebra.org (`Geogebra.tsx:37`). Mermaid is reachable only through fences.
- KaTeX is opt-in per renderer (`enableMath`).
- So every "existing" lane needs a new inline-artifact renderer.
- Cytoscape is declared (`package.json:39`) but, per the evidence file, never imported. Do not count it as an available renderer.
- Recommendation. Add a row to §3 or §11 that names this inline renderer as new work, and size it.

**B5. Major. Excalidraw "only a lane" is not applied consistently, and the spike ordering over-weights it.**
- §3 gives geometry to GeoGebra or JSXGraph ("Possible for static figures") and processes to Mermaid or SVG.
- §13 then sends geometry and photosynthesis to the Excalidraw lane.
- Excalidraw's remaining unique value is hand-drawn style, learner drawing and free circling.
- Circling or highlighting can be an SVG overlay on the deterministic lane.
- The evidence file says Excalidraw 0.18.1 has no programmatic laser, no screen-reader support and no math, and `updateScene` does not validate.
- Learner drawing is also weakly supported. The evidence file notes that models read hand-drawn sketches poorly (SketchJudge, unverified), and the brief leaves "how the learner's drawing is read back" as an open decision.
- Recommendation:
  - Move E1 out of the first batch.
  - Run E2, E3 and E4 first. They are model-light or cost-free and need no dependency.
  - Authorize E1 only if a learner-drawing requirement survives E5.
  - The brief's own §13 says the log and deterministic lane are not wasted if Excalidraw is dropped. Make the plan reflect that.

**B6. Minor. The "1020 of 1020 KB" figure is labelled [V] but comes from a doc.**
- It comes from `interactive_20261102_implementation.md:81`. I verified only the budget value.
- The measuring script counts script tags present in route HTML, so lazily imported chunks are not counted. That is per the evidence file's reading of the mechanism, marked PARTIAL there.
- If true, the budget will not catch Excalidraw's real weight.
- Relabel the figure, and add a separate size measurement to E1 or its successor.

---

## C. Agents and coordination

**C1. Major. The "specialists prepared in parallel" half of the anchor hypothesis has no demonstrated need.**
- For backprop, the numbers come from one exec call, the plan from one model call, and the research is not needed.
- Parallel preparation saves seconds at best.
- It costs shared CPU on a 2 OCPU, single-worker target.
- Anthropic's multi-agent research system is cited in the brief at about 15 times chat tokens.
- Recommendation. Pre-generate the plan with the lesson, or as a derived turn, and measure sequential latency. Add parallelism only if that measurement fails.
- The brief's §13 "no new agent roles until an experiment shows" is right. Make "parallel" in the anchor hypothesis subject to the same gate.

**C2. Major. "Specialists cannot change mastery, grading or progression" is labelled as fact in §5 but is policy ([P]).**
- If specialists are tool calls inside the chat loop, mastery and ask_questions tools live in the same loop through the `LoopExtension` registry (`capabilities/registry.py:52-90`, per the evidence file).
- Enforce the rule by giving the board step a restricted tool set. The `visualize` capability already does this by restricting to `submit_visualization`.
- Label the claim [P] and name the mechanism.

**C3. Minor. "Coordinator / state agent" in the roles table (§4) is not an agent.**
- It is a pure client reducer. Rename the row to avoid implying a runtime.
- Likewise, "Verifier" and "Layout compiler" are code, which the brief says. Call them functions, not roles.

**C4. Idea worth evaluating (not in the brief).**
- A derived execution turn, like narration (`KIND` at `narration.py:15`), gives a board-plan generator its own `turn_id`, lease, cancellation barrier (`app/service.py:541-571` per the evidence file), `TurnUsage` and replay for free.
- That is the strongest existing observability fit for "specialist work".
- Cost: `ExplanationRequest` is closed (`extra="forbid"`), and a new target kind touches four places, as the brief notes.
- Weigh it against a tool-metadata path (evidence file path B), which is cheaper but gives no lease or cancellation.

---

## D. Label and accuracy audit

Repo claims I checked are correct: the coordinator, fencing, the preview caps, the budget value, and the narration and usage details.

Mislabelled or unlabelled items:
- **§4 concurrency rule and §5 as a whole:** the rule and most of §5 are proposals. Label them [P]. Mark the mastery statement as policy (see C2).
- **§7 "Persistence uses the existing per-user SQLite history database [V]":** this is proposed use of an existing store. The brief omits that PocketBase deployments cannot run the Explainer, per the evidence file (`sessions.py:87-92`). Add it.
- **§6 and §10 "1020 of 1020 KB [V]":** see B6.
- **§8 "28 to 68 percent context-inconsistency":** the pedagogy file puts the 28% best-case and 68% worst-case figures from different configurations of GPT-4o and o3. State that the range spans pipelines, not models.
- **§2 sync row:** correctly [V] for coarse playback.
- **GeoGebra:** [V] component, [X] license, [U] fit. This is correct. Add that it is a runtime CDN dependency, which matters on the free tier and for offline use.
- **§13 and §14:** the brief says sync is "step-level". The word-level non-goal is correct, since TTS word timing is not found in the repo (evidence file).

Doc-versus-code conflict carried from the evidence file: three docs disagree about whether Interactive mode is enabled. The code (`learning_mode.py:12-39`) says it is enabled, and the evidence file treats it as "code-enabled, ungated, unqualified". The brief's §10 wording is safe.

---

## E. Risks the brief under-states

- **Security of model-supplied content in the deterministic lane.**
  - The brief covers raw Excalidraw elements.
  - It does not cover node labels and KaTeX strings in an SVG or React Flow lane.
  - Render text as text, not HTML, and cap the length.
  - Mermaid already runs at `securityLevel: "strict"` (`Mermaid.tsx:55`).
  - The existing sandbox and CSP pattern (`visualizers.py:20-26`) is the isolation precedent if untrusted payloads are ever mounted.
- **Accessibility.**
  - The brief requires a transcript text equivalent. That is the right minimum.
  - Add reduced-motion handling for any reveal animation.
  - A deterministic SVG or DOM lane also gives real text nodes, which Excalidraw's canvas cannot.
- **Release state.** The base is held. `i8_results.md:3-6` says "incomplete and release remains held". The brief says this (§10). Make it a gate: no board work beyond E2-E4 until the Explainer base is released, or accept the dependency explicitly.
- **Model capability.** E2 tests it, which is right. Add a pass criterion (valid-plan rate and a factual-match threshold) in the brief, not later.

## F. Recommended changes to the brief, in priority order

1. State where plan generation and the executor run, and which side is authoritative (A1).
2. Add a telemetry and degradation section covering A2-A9.
3. Make E5 three-armed with a falsifier, and add a board-dependent interruption question (B1, B2).
4. Justify the log against per-unit stepped figures (B3). Size the inline renderer (B4).
5. Reorder experiments: E2, E3 and E4 first. Defer E1 (B5).
6. Gate "parallel specialists" on measured latency (C1). Fix the labels (D).

Relevant files:
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\concepts_brief_teaching_environment.md`
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\deeptutor\services\session\turns\narration.py`
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\deeptutor\services\session\event_preview.py`
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\deeptutor\services\llm\metrics.py`
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\web\features\chat\model\explanation.ts`
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\web\scripts\route_budgets.mjs`
