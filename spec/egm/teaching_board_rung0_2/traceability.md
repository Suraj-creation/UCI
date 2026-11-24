# Traceability Matrix: Review Findings S01 to S26 and R01 to R38 (revision 2)

* **Author:** Claude (Sonnet 5.5)
* **Date:** 2026-11-05
* **Status:** Revision 2, after the six-reviewer review of revision 1 and the owner's "auto accept" with two overrides. Revision 1 is in `spec/egm/teaching_board_rung0_2_v1_reviewed/`.
* **Sources:** the brainstorm review [synthesis S01 to S26](../goldfish_raw/teaching_environment_brainstorm_synthesis.md) (3 Blockers, 17 Major, 4 Minor, 1 Nit, 1 unscored idea) and the design review [report R01 to R38](../goldfish_raw/teaching_board_rung0_2_review_report.md) with the [annotated resolution](../goldfish_review_report_teaching_board_rung0_2.md). Both are records of reviewer conclusions, not proof that every cited repository claim was independently reverified.
* **Status values:** **Resolved in design** means the revised text addresses the finding on paper; it does not mean implemented or accepted by fresh reviewers. **Deferred** is intentionally out of Rungs 0 to 2 with a trigger. **Accepted risk** is a stated residual the owner is asked to accept. **Awaiting review** means the author cannot judge it (a reader or reviewer must). **Open** is a missing decision or fact.

This matrix does not claim that the earlier deferred Generative UI proposal's findings are resolved. It is a separate record.

## S01 to S26 (brainstorm review)

| ID | Sev | Finding | Status | Where addressed | Residual or what remains |
| --- | --- | --- | --- | --- | --- |
| S01 | Blocker | "The Explainer plans and owns the sequence" has no home in the code | **Resolved in design** | Design "The Problem" and glossary (the Explainer is three pieces **[V]**); ADR-2, ADR-7 | Where a live planner runs is **Deferred** to gate O2 after E0 |
| S02 | Blocker | Location and authority of the single writer or executor undefined | **Resolved by removal** | ADR-1, ADR-3, ADR-5: no executor, no board revision; the browser holds view state; the only writer in Rungs 1 and 2 is the test-support helper | None for Rungs 1 and 2. Cross-device resume is a non-goal |
| S03 | Blocker | No baseline, kill criterion or power; E5 could not isolate each rung | **Resolved in design; Accepted risk** | Protocol sections 1 to 9: arms A, B, C; D deferred; information parity rule; sequences written out; CI-based stop rules; sample size reasoning with d_z | **Accepted risk:** Arm A is an authored text baseline, not the audio Explainer; a pilot cannot confirm effects below d_z about 0.8; thresholds provisional until O7 |
| S04 | Major | Backpropagation tests the deterministic lane, not Excalidraw or sketching | **Resolved in design** | Protocol section 4 (roles per scenario), circle as sketch-need probe, admission test section 11, E2 matrix | **Open:** the sketch-need measurement depends on E0 data |
| S05 | Major | Existing typed-visualization machinery absent from the brief | **Resolved in design** (reopened and revised) | ADR-2 revision 2: the registry, envelope, tool and viewer are examined and **not used**, with the catalog, readiness row and Render Mode UI exposure as evidence | Owner gate O2 may reintroduce the tool path for a live planner |
| S06 | Major | Operation log, executor and revision counter exceed the flagship's need | **Resolved by removal** | ADR-1, ADR-3 | Revisit only with a Claim 3 admission |
| S07 | Major | Seven roles; at most one is a model call; parallel work unjustified | **Resolved in design** (reopened and revised) | No new agent; code components; parallel specialist calls deferred; in Rungs 1 and 2 only the test-support helper writes `lesson_figures`, and it can write only that key; the restricted-tool-set mechanism for a live planner belongs to gate O2 | **[P]** for a live planner |
| S08 | Major | Excalidraw is "only a lane" but the first spike | **Deferred** | E1 removed from the phase; admission test (protocol section 11) | Trigger: a named teaching act that survives the cheaper alternatives with measured benefit |
| S09 | Major | Deterministic rendering rule unstated | **Resolved in design** | ADR-4 (authority table, numeric rule, digit rule); design appendix A; protocol section 4 | None |
| S10 | Major | Step-level sync is one step per unit clip, not narration segments | **Resolved in design** | ADR-5, walkthrough, E5 timing (production build) | **Open:** O3 chooses R2-a, R2-b or R2-c; R2-a assumed |
| S11 | Major | A new target kind is costly; the checkpoint must not carry it | **Resolved in design** | ADR-5, ADR-6: no target kind, no request field, checkpoint untouched; Ask kept in Rung 2 (owner override) with its mechanism an open gate | O14 |
| S12 | Major | Persistence: truncation, versioning, PocketBase, growth | **Resolved in design** (reopened and revised) | ADR-3: untruncated **[V]**; minimal record; attach path named and tested; older web readers read named keys **[V]**; PocketBase fails closed; size bounds | **[U]** PocketBase metadata size limit; `import_session` can bypass the helper **[V\*]**, so read-time validation is the production control |
| S13 | Major | Unit ids are content hashes; board data can orphan | **Resolved in design** | ADR-3: binding `(unit_id, unit_hash)` recomputed with the existing helpers (Python `lesson_units_metadata`; web `unitHash`); mismatch inert; no remapping; an `lu1` change makes records stale | None |
| S14 | Major | No observability, correlation, failure logging or kill switch | **Resolved in design (specification)** | Acceptance spec section 4; scope reduced to what exists in Rungs 1 and 2 (helper logs, browser events, flag) | Producer-side logs and counters are **Later** |
| S15 | Major | Cost, quota and free-tier budget not quantified | **Resolved in design** | Acceptance spec section 3; protocol E2 rules | **Open:** Azure quotas unknown; thresholds provisional (O7) |
| S16 | Major | Security covers only raw Excalidraw elements | **Resolved in design** | Acceptance spec section 1 with enforcement classes; SEC-14 to SEC-16 marked Later or Manual | **Accepted risk:** accuracy of non-calculator labels; label text carried into the Ask question |
| S17 | Major | Accessibility is a mitigation, not a requirement | **Resolved in design** | Acceptance spec section 2 and the manual audit gate H2 | **Open:** audio-only learner without a screen reader gets no figure information (known gap); CJK rendering **[U]** |
| S18 | Major | Base unreleased; docs and code disagree on flags; board needs its own flag | **Resolved in design; Accepted risk** | ADR-8: server flag `lesson_experience.figures`, default off (restored by the owner), requires `reader` and for Ask `explorations`; stale docs corrected in the same change; primary arms avoid audio | **Accepted risk:** the figure ships on an unreleased Explainer base. Other stale statements in historical `spec/egm` records are left (listed below) |
| S19 | Major | Interruption flow and placement unspecified | **Resolved in design** (reopened and revised) | [Walkthrough](interruption_walkthrough.md); the figure is inline in the unit; busy-thread behaviour is now the **observed** drop-with-error **[V]**; two tabs and reload are accepted limits | Ask path per O14; the audio-return path is untested by a human until the deferred audio session |
| S20 | Major | Label audit: mislabeled or unlabeled claims | **Awaiting review** | New documents carry `[V]`, `[V*]`, `[X]`, `[P]`, `[U]`, `[H]` in tables; wrong labels from the review were corrected (copy points, "content hash", answerable `[U]`s) | A reviewer must re-audit; `[V*]` claims are not author-verified |
| S21 | Minor | The "1020 of 1020 KB" claim is documentary and its effect misdescribed | **Resolved in design** (reopened and revised) | Acceptance spec section 3: static versus lazy split fixed; "2 KB delta" removed (the script rounds to whole KB); one build confirms the lazy-chunk question; budget raise is an owner decision | **[U]** whether lazy chunks are counted |
| S22 | Minor | Cytoscape is a dead dependency | **Accepted** | Not counted as an asset; no cleanup (O12) | Separate decision |
| S23 | Minor | The verifier must be reviewed fixed code | **Resolved in design** | ADR-4: finite-difference and Python reference in E3 only; runtime checks are structural; no `exec` | None |
| S24 | Minor | Readability for a cold reader | **Awaiting review** | Glossary, one-sentence experiments, gates table, risks table added to the design | The comprehension reviewer's paraphrase decides |
| S25 | Nit | Smaller inconsistencies | **Resolved in design** (reopened and revised) | One gates table; soft limit "4 newly revealed groups per step **[H]**" now defined on reveal groups; coordinator not called an agent | E0 may tune the limit |
| S26 | Idea | Ideas not in the brief | See below | | |

### S26 idea dispositions

| # | Idea | Disposition |
| --- | --- | --- |
| 1 | Parametric computation-graph visualizer type | **Adopted** as `mlp_backprop_v1` (presets and code-computed values), not through the registry |
| 2 | Board step attached to a unit so Continue gives pacing | **Adopted in part:** a figure is attached to a unit; Continue is unchanged and not gated on figure state |
| 3 | Pointing as stable-id highlight with a text cue and no canvas | **Adopted** (ADR-6, E5) |
| 4 | Read-only mastery input into the "draw or not" decision; "skip visual" control | **Deferred** (needs a live planner); the display preference `off` is the skip control |
| 5 | Derived execution turn for the planner | **Option 2 at owner gate O2** |
| 6 | Typed scene in a lesson-unit markdown fence | **Rejected for now:** splitter and narration effects unverified |
| 7 | Use `targetRevision` as the revision fence | **Not needed:** no board revision |
| 8 | Vision critic that renders and looks | **Out of scope:** model vision configuration unknown |

## R01 to R38 (review of revision 1): where each was applied

| R | Sev | Applied in revision 2 | Note |
| --- | --- | --- | --- |
| R01 | Blocker | ADR-3 attach path (test-support helper, whole-message insert); `message_id` and `session_id` dropped; SEC-5 reworded; design items 9 and 10 | Verified: no metadata update after insert **[V]** |
| R02 | Blocker | ADR-6 contract plus the open mechanism gate O14; the Ask files are blocked by O14 (S1.7) | Owner override: Ask stays in Rung 2 |
| R03 | Blocker | Validator signature takes the message content; web uses the existing synchronous `unitHash`; `source_revision` dropped | **Partial contest:** the web already exports `unitHash` (`lesson-units.ts:126`) |
| R04 | Major | Design file list and label corrected; CUJ 1 states the live-DONE limit; quiz tab decision recorded | |
| R05 | Major | "Mount rules" section; pointer store keyed by plan identity; keyboard and selection rules; tests T-U01 to T-U08 | |
| R06 | Major | ADR-2 rewritten: registry not used; O13 settled (option B) | Owner-settled |
| R07 | Major | Ordered steps S1.1 to S1.8 with exit checks; S2 and S3 tags removed | |
| R08 | Major | Alternatives I to K added; O13 settled; SEC-14 and SEC-16 marked Later or Manual | |
| R09 | Major | "Authored text baseline, not the shipped audio Explainer" in the design and protocol | |
| R10 | Major | Information parity rule; I1 typed in all arms; I2 in B and C only | O15 fallback applied as an authoring rule |
| R11 | Major | Resumption defined as a free response in every arm; stepwise text version hides unrevealed steps | |
| R12 | Major | d_z defined; sequences written; pilot makes no stop or go claim; CI-based rules; Phase L re-sized to n = 60 | |
| R13 | Major | Limits re-derived from presets; "group" defined; relu kink rule; `circle_parts_v1` bounds written | |
| R14 | Major | Axes renamed; first slice builds one graph renderer and one calculator template; E2 matrix reworked; deferral stated as build cost | **Partial contest:** `layer` is a rank, not a position; wording clarified |
| R15 | Major | Static versus lazy split fixed; "2 KB" removed; one build to confirm; owner decides budget raises | |
| R16 | Major | CUJ 4 and CUJ 5 and failure rows separate invalid-or-stale from render-failed | |
| R17 | Major | Test, contract, Playwright, locale, spec files added; `openapi.json` refresh noted `[U]`; pytest scope widened | |
| R18 | Major | Seeding helper named; E0 hosting and launcher specified; E0 not runnable at the end of S1.6 | |
| R19 | Major | Test case table with ids and expected results; generator for TypeScript fixtures named | |
| R20 | Major | Display modes section | |
| R21 | Major | Appendix `fig1` with exact formulas, presets, placeholders, layout, charset, digit rule | Pinned hand values for one preset |
| R22 | Major | O13 and O16 are gates; Open Questions lists O1 to O16; prerequisites table | |
| R23 | Major | Risks and Mitigations section added | |
| R24 | Major | Glossary added | |
| R25 | Major | Walkthrough updated: observed busy behaviour, accepted limits, `begin()` requirement | |
| R26 | Major | Enforcement classes (Auto, Manual, Later) on every security, accessibility and budget ID | |
| R27 | Major | SEC-8 reworded: write-time size and a render-cost guard | |
| R28 | Major | This file: S05, S07, S12, S19, S21, S25 reopened and revised; S20 and S24 awaiting review | |
| R29 | Nit | Limits reordered; reject not truncate; 16 KiB per item including provenance | |
| R30 | Nit | Alternative B and ADR-2 state that a discard hook exists elsewhere | |
| R31 | Nit | "The wrapper does not surface duration or time" | |
| R32 | Nit | Labels corrected | |
| R33 | Nit | Template headings aligned (CUJs, Additional Resources, Future Improvements, status wording) | |
| R34 | Nit | Docstring text, sentence language (`t()` keys), `sessionStorage` key and owner file named; "per memory" replaced by repository facts where possible | One note still cites the owner's standing preference on e2e flakiness |
| R35 | Nit | Cross-references fixed; fields and codes with no first-slice consumer removed or marked live-planner only | |
| R36 | Nit | Runtime numeric re-check removed (E3 only); structural and text-number checks kept | **Declined** sub-point: detail stays where it is |
| R37 | Nit | Record reduced to `figure_id`, `unit_id`, `unit_hash`, `plan`, minimal provenance | |
| R38 | Nit | A sentence explains why the circle stimulus is an SVG template, not GeoGebra (CDN, non-commercial license) | |

## Flag documentation conflicts found

| Location | Statement | Plan |
| --- | --- | --- |
| `deeptutor/services/config/runtime_settings.py:1548` | Docstring: "all off by default" while `:44-52` defaults all seven to true **[V]** | **Fix in the same change** |
| `spec/backend/services/config.md:240` | Four flags false; `:23` says all seven true **[V\*]** | **Fix in the same change** |
| `spec/egm/design_draft_slice1.md:700,904,923,942,1370-1372` | "default off" **[V\*]** | Historical record of an earlier design; not edited; the owner is told |
| `spec/egm/conversational_explainer_i8_results.md:4-5` | Quiet remains off, Interactive hard disabled **[V\*]** | Historical evaluation record; not edited. Code and `learning_mode.py:12-39` enable both **[V\*]** |
| `spec/web/components-chat-home.md:277`, `spec/web/features-chat.md:440` | Still say default-off **[V\*]** | Updated in the same change as the web spec edits |
| `docs-for-user/` | No mention found **[V\*]** | None |

## Counts (S01 to S25)

| Status | Count | IDs |
| --- | --- | --- |
| Resolved in design (including by removal) | 21 | S01 to S07, S09 to S19, S21, S23, S25 (S01 notes a deferral; S03 and S18 an accepted risk) |
| Deferred | 1 | S08 |
| Accepted | 1 | S22 |
| Awaiting review | 2 | S20, S24 |

No finding is marked fully closed: each "Resolved in design" depends on fresh re-review and, where noted, on measurements that do not yet exist. Open items inside resolved findings: S03 (thresholds), S04 (sketch need), S10 (O3), S12 (PocketBase size), S11 and S19 (O14), S15 (Azure quotas), S17 (audio-only gap, CJK), S21 (lazy chunk).
