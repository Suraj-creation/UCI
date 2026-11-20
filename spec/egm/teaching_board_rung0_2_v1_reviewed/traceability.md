# Traceability Matrix: Review Findings S01 to S26

* **Author:** Claude (Sonnet 5.5)
* **Date:** 2026-11-05
* **Source of findings:** [goldfish_raw/teaching_environment_brainstorm_synthesis.md](../goldfish_raw/teaching_environment_brainstorm_synthesis.md), six raw reports in `spec/egm/goldfish_raw/teaching_environment/`. The synthesis records reviewer conclusions. It is not proof that every cited repository claim was independently reverified; the claims used by this design were re-checked as stated in the design's labels.
* **Status values:** **Resolved in design** means the design now addresses the finding on paper. It does not mean implemented or accepted by fresh reviewers. **Deferred** means intentionally out of Rungs 0 to 2 with a stated trigger. **Accepted risk** means the owner is asked to accept a stated residual. **Open** means a decision or fact is still missing.
* **Count:** 3 Blockers, 17 Major, 4 Minor, 1 Nit, 1 unscored idea (as reported by the synthesis).

This matrix does not claim that the earlier deferred Generative UI proposal's findings are resolved. It is a separate record.

| ID | Sev | Finding | Status | Where addressed | Residual or what remains |
| --- | --- | --- | --- | --- | --- |
| S01 | Blocker | "The Explainer plans and owns the sequence" has no home in the code | **Resolved in design** | Design "The Problem" (the Explainer is three pieces **[V]**); ADR-2, ADR-7 | Where a live planner runs is **Deferred** to owner gate O2 after E0 |
| S02 | Blocker | Location and authority of the single writer or executor undefined | **Resolved by removal** | ADR-1, ADR-3, ADR-5: no executor, no board revision; server validates schema at write; the browser holds view state | None for Rungs 1 and 2. Cross-device resume is a non-goal |
| S03 | Blocker | No baseline, kill criterion, or power; E5 could not isolate each rung | **Resolved in design** | Protocol sections 1 to 9: arms A, B, C; D deferred; pre-registered hard stops and effect thresholds; sample size reasoning | **Accepted risk:** pilot cannot confirm effects below d_z about 0.8; authored content is a best case; thresholds are provisional until O7 |
| S04 | Major | Backpropagation tests the deterministic lane, not Excalidraw or sketching | **Resolved in design** | Protocol section 4 (roles per scenario); circle as sketch-need probe; admission test section 11; E2 fixed-template lower rung | **Open:** the sketch-need measurement depends on E0 data |
| S05 | Major | Existing typed-visualization machinery absent from the brief | **Resolved in design** | ADR-2 (reuse plugin, manifest, validator, envelope; not the tool or the viewer) | **[U]** whether non-agentic core entries appear in `/api/visualizers` |
| S06 | Major | Operation log, executor and revision counter exceed the flagship's need | **Resolved by removal** | ADR-1, ADR-3: per-unit stored plan, step index, no log | Revisit only with a Claim 3 admission |
| S07 | Major | Seven roles; at most one is a model call; parallel work unjustified | **Resolved in design** | No new agent; code components (validator, layout, calculator, verifier); parallel specialist calls deferred; the figure code can write only the `lesson_figures` key and never touches checkpoint, mastery or grading | The restricted-tool-set mechanism for a live planner is part of gate O2 **[P]** |
| S08 | Major | Excalidraw is "only a lane" but the first spike | **Deferred** | E1 removed from the current phase; admission test (protocol section 11) | Trigger: a named teaching act that survives the cheaper alternatives with measured benefit |
| S09 | Major | Deterministic rendering rule unstated | **Resolved in design** | ADR-4 (rendering authority table, numeric rule, digit rule); protocol section 4 | None |
| S10 | Major | Step-level sync is one step per unit clip, not narration segments | **Resolved in design** | ADR-5, walkthrough (no sync claim beyond clip start); E5 timing | **Open:** O3 chooses R2-a, R2-b or R2-c; R2-a is assumed |
| S11 | Major | A new target kind is costly; the checkpoint must not carry it | **Resolved in design** | ADR-5 and ADR-6: no new target kind, no request field, checkpoint untouched, element identity in the question text | None for Rungs 1 and 2 |
| S12 | Major | Persistence: truncation, versioning, PocketBase, growth | **Resolved in design** | ADR-3: `metadata_json` untruncated **[V]**; version fields; inert on mismatch; no regeneration on reload; PocketBase declared unsupported; size bounds | **[U]** older readers ignoring an unknown key; PocketBase metadata size limit; message-level growth |
| S13 | Major | Unit ids are content hashes; board data can orphan | **Resolved in design** | ADR-3 identity tuple `(session, message, source_revision, unit_id, unit_hash)`; mismatch is inert; no remapping; an `lu1` change makes records stale | None |
| S14 | Major | No observability, correlation, failure logging or kill switch | **Resolved in design (specification)** | Acceptance spec section 4 | Implementation pending. Server logging only matters once a producer exists |
| S15 | Major | Cost, quota and free-tier budget not quantified | **Resolved in design** | Acceptance spec section 3; protocol E2 decision rules | **Open:** Azure quotas unknown; thresholds provisional (O7) |
| S16 | Major | Security covers only raw Excalidraw elements | **Resolved in design** | Acceptance spec section 1 (SEC-1 to SEC-16) | **Accepted risk:** factual accuracy of non-calculator labels; label text carried into the Ask question |
| S17 | Major | Accessibility is a mitigation, not a requirement | **Resolved in design** | Acceptance spec section 2 (A11Y-1 to A11Y-10) and the manual audit gate H2 | **Open:** audio-only learner without a screen reader gets no figure information; CJK and long-label rendering **[U]** |
| S18 | Major | Base unreleased; docs and code disagree on flags; board needs its own flag | **Resolved in design; Accepted risk** | ADR-8: default-off `figures` flag, depends on `reader` and `explorations`; stale docs fixed in the same change; primary arms avoid audio; the figure code never starts or gates audio | **Accepted risk:** the Explainer base is unreleased and the figure ships on top of it. Other stale statements in historical `spec/egm` records are left and listed below |
| S19 | Major | Interruption flow and placement unspecified | **Resolved in design** | [interruption_walkthrough.md](interruption_walkthrough.md); the figure is inline in the lesson unit, so no new route or panel | **[U]** existing busy-thread behavior of `sendMessage` (E5) |
| S20 | Major | Label audit: mislabeled or unlabeled claims | **Resolved in the new documents; re-audit requested of reviewers** | Labels `[V]`, `[V*]`, `[X]`, `[P]`, `[U]`, `[H]` on major claims. `rehype-katex` is declared and `katex` is transitive **[V\*]**. The diagram-error study is not used as a rate for gpt-4.1-mini. Route-budget figure is labeled historical **[U]** | The `[V*]` label means a recon agent read the line and the author did not re-read it; reviewers should re-check consequential ones |
| S21 | Minor | The "1020 of 1020 KB" claim is documentary and its effect is misdescribed | **Resolved in design** | Design NFRs, acceptance spec section 3: lazy `next/dynamic`; measure `perf:check` before and after; report chunk size and first-open latency | **[U]** whether lazy chunks are counted |
| S22 | Minor | Cytoscape is a dead dependency | **Accepted** | Design "Detailed Implementation Plan": not counted as an asset; no cleanup in this change | Cleanup is a separate decision |
| S23 | Minor | The verifier must be reviewed fixed code | **Resolved in design** | ADR-4: finite-difference check and Python reference in tests; no `exec`; SEC-13 | None |
| S24 | Minor | Readability for a cold reader | **Resolved in design, to be tested** | Plain-English headings, labels, and the owner's questions in one place; the comprehension reviewer tests it | The reviewer's paraphrase decides |
| S25 | Nit | Smaller inconsistencies (authorization rule, overload cap, wording) | **Resolved in design** | One gate table (protocol section 7); a limit of 4 newly revealed elements per step **[H]** is added to the design limits; the coordinator is not called an agent | None |
| S26 | Idea | Ideas not in the brief | See the idea list below | | |

## S26 idea dispositions

| # | Idea | Disposition |
| --- | --- | --- |
| 1 | Parametric computation-graph visualizer type through the registry | **Adopted** as the `mlp_backprop_v1` template (model-chosen preset and wording; code computes values) |
| 2 | Board step attached to a unit so Continue gives pacing | **Adopted in part:** a figure is attached to a unit; Continue is unchanged and not gated on figure state |
| 3 | Pointing as stable-id highlight with a text cue and no canvas | **Adopted** (ADR-6, E5) |
| 4 | Read-only mastery input into the "draw or not" decision; "skip visual" control | **Deferred** (needs a live planner); the display preference `off` is the skip control |
| 5 | Derived execution turn for the planner | **Option 2 at owner gate O2** |
| 6 | Typed scene in a lesson-unit markdown fence | **Rejected for now:** splitter and narration effects unverified **[U]** |
| 7 | Use `targetRevision` as the revision fence | **Not needed:** no board revision exists |
| 8 | Vision critic that renders and looks | **Out of scope:** model vision configuration unknown **[U]** |

## Flag documentation conflicts found (not all are edited)

| Location | Statement | Plan |
| --- | --- | --- |
| `deeptutor/services/config/runtime_settings.py:1548` | Docstring: "all off by default" while `:44-52` defaults all seven to true **[V]** | **Fix in the same change** |
| `spec/backend/services/config.md:240` | Four flags false; `:23` says all seven true **[V\*]** | **Fix in the same change** |
| `spec/egm/design_draft_slice1.md:700,904,923,942,1370-1372` | "default off" **[V\*]** | Historical record of an earlier design; not edited; the owner is told |
| `spec/egm/conversational_explainer_i8_results.md:4-5` | Quiet remains off, Interactive hard disabled **[V\*]** | Historical evaluation record; not edited. Code and `learning_mode.py:12-39` enable both **[V\*]** |
| `spec/web/components-chat-home.md:277`, `spec/web/features-chat.md:440` | Still say default-off **[V\*]** | Updated in the same change as the web spec edits |
| `docs-for-user/` | No mention found **[V\*]** | None |

## Counts by status (S01 to S25)

| Status | Count | IDs |
| --- | --- | --- |
| Resolved in design (including by removal) | 23 | S01 to S07, S09 to S21, S23 to S25 (S01 notes a deferral and S18 an accepted risk) |
| Deferred | 1 | S08 |
| Accepted | 1 | S22 |
| Open items remaining inside resolved findings | S03 (thresholds), S04 (sketch need), S10 (O3), S12 (older reader and PocketBase size), S15 (Azure quotas), S17 (audio-only gap, CJK), S19 (busy-thread behavior), S21 (lazy chunk count) | |

No finding is marked fully closed: each "Resolved in design" depends on fresh review and, where noted, on measurements that do not yet exist.
