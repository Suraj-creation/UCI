# Fresh Goldfish Review Brief: Lesson Figures, Rungs 0 to 2 (revision 2, for the re-review)

* **Author:** Claude (Sonnet 5.5), prepared for six independent reviewers
* **Date:** 2026-11-05
* **Status of this brief:** Revision 2. The first review (revision 1 of the design, 367 lines) found 38 issues, R01 to R38; the author accepted them with two owner overrides (Ask stays in Rung 2; a server flag is added). A **fresh** set of reviewers must now review revision 2. Use fresh subagents; do not reuse the first six. Revision 1 and its review are in `spec/egm/teaching_board_rung0_2_v1_reviewed/` and `spec/egm/goldfish_raw/teaching_board_rung0_2*`; read them only to check that each fix really resolves its finding (see the last section).
* **Target (review this):** `C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\design_draft_teaching_board_rung0_2.md` (555 lines; `## Detailed Implementation Plan` begins at line 364; FeatureRange = lines 1 to 363, DetailedRange = lines 364 to 555)
* **Repository:** `C:\Users\Govin\Desktop\deeptutor\DeepTutor`, branch `teaching-environment`, HEAD `d29ff1789143e4d689b8fcfa301c5bba44b67a3b` (same as `explainer` and `main`). Source code is the authority for implementation facts. Never read `.env`, `data/`, `azure-openai-setup.json`, or any file with keys.

## What you are reviewing

A design for the smallest experiment ladder that can show whether visual teaching is worth building further, without committing DeepTutor to a shared-board architecture:

* **Rung 0:** the existing text, KaTeX and Mermaid Explainer as baseline.
* **Rung 1:** one typed, validated, deterministically drawn figure per lesson unit, with a text equivalent and a no-figure fallback.
* **Rung 2:** the same figure revealed step by step under learner control, with stable element ids for highlighting and for asking about an element.

Claim 3 (shared board, operation log, Excalidraw) is deferred by owner decision. The design must not bring it back.

## Read these (absolute paths)

Primary and supporting design files:

* `C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\design_draft_teaching_board_rung0_2.md` (target)
* `C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\teaching_board_rung0_2\adr_lesson_figures.md`
* `C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\teaching_board_rung0_2\experiment_protocol.md`
* `C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\teaching_board_rung0_2\acceptance_spec.md`
* `C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\teaching_board_rung0_2\interruption_walkthrough.md`
* `C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\teaching_board_rung0_2\traceability.md`
* `C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\teaching_board_rung0_2\owner_decisions.md`

Evidence the design relies on (re-check against code where a claim is consequential):

* `C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\research\rung0-2-design\recon_backend.md`
* `C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\research\rung0-2-design\recon_frontend.md`
* `C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\research\rung0-2-design\recon_eval_and_specs.md`
* `C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\research\teaching-environment\` (`repo_evidence.md`, `excalidraw_and_alternatives.md`, `pedagogy_and_patterns.md`; web claims there cannot be re-checked by you because reviewers cannot open URLs)
* The brainstorm record: `...\spec\egm\concepts_brief_teaching_environment.md`, `...\goldfish_raw\teaching_environment_brainstorm_synthesis.md`, and the six raw reports in `...\goldfish_raw\teaching_environment\`.
* The unchanged Explainer brief: `...\spec\egm\concepts_brief.md`.

**Treat the synthesis as a record of earlier reviewers' conclusions, not as proof.** The recon files were written by agents that read the code; the design marks their claims `[V*]` where the author did not re-read the line. You must independently re-read at least the claims listed below.

## Label meanings in the design

`[V]` the author re-read the code at this HEAD. `[V*]` a recon agent read it; the author did not. `[X]` external evidence. `[P]` proposed design. `[U]` unverified assumption. `[H]` product hypothesis. Report any claim that carries the wrong label, or none.

## Claims you must re-check in the code yourself (the most consequential `[V*]` and `[V]` items)

1. Lesson turns own no tools and `augment_kwargs` is a no-op: `deeptutor/capabilities/lesson/loop.py` (around lines 37 to 95).
2. A lesson tool round's prose is published unless a discard policy exists: `deeptutor/agents/loop/agent_loop.py` (around lines 745 to 765) and the lesson extension's lack of a `tool_round_output_policy`.
3. Units are stamped at message insert from the final stored text, and the insert merge point: `deeptutor/services/session/turns/executor.py` (around 1184 to 1206) and the cancel path (around 1390 to 1411); unit id format in `deeptutor/capabilities/lesson/units.py`.
4. Message metadata is read unchanged and untruncated: `deeptutor/services/session/sqlite_store.py` (`_serialize_message`, insert path); event preview limits in `deeptutor/services/session/event_preview.py`. Check whether any other route (API serializers, `sessions.py`, web adapters) drops or caps `metadata` keys.
5. The Selection Tutor whitelist and the grounding requirement for `selected_text`: `deeptutor/services/session/_turn_runtime_shared.py` (around 1195 to 1225 and 1307 to 1371); tutor turns are tool-free.
6. The coordinator is disabled when audio is off; target kinds; interrupt and return behavior; completion rule: `web/features/chat/model/explanation.ts`, `explanation-types.ts`. Check that nothing in the figure design requires editing them.
7. Speech playback exposes only start, end, error and stop: `web/lib/speech-playback.ts`.
8. The two places that copy `lesson_units` in the web: `web/features/chat/ChatStateAdapter.tsx` and `web/context/QuizFollowupContext.tsx`; whether a third place exists (for example the history list or the viewer panel).
9. `LessonUnits.tsx` (`web/components/chat/home/LessonUnits.tsx`): where a per-unit figure could mount, its error boundary, and what happens when units do not render.
10. Flag defaults and the stale documentation: `deeptutor/services/config/runtime_settings.py` (lines 41 to 53, 1545 to 1551), `deeptutor/api/routers/sessions.py` (`LessonExperienceFlags`), `web/lib/session-api.ts`.
11. The visualizer registry, catalog and UI exposure that ADR-2 uses as the reason **not** to register a figure plugin: `deeptutor/visualizers/protocol.py`, `registry.py` (`public_catalog`), `deeptutor/api/routers/visualizers.py`, `deeptutor/services/.../readiness.py`, `web/components/.../VisualizeConfigPanel.tsx`. Verify the exposure claims and that the design's standalone validator is not a second general-purpose protocol.
12. The route budget script mechanism: `web/scripts/route_budgets.mjs` (does a `next/dynamic` chunk count?).
13. Checkpoint strictness and silent read failure: `deeptutor/services/session/learning_experience.py`, `learning_mode.py`.
14. The e2e fixture stack capabilities (canned lesson, seeding, tool results): `deeptutor/testing/turn_fixture.py`, `web/scripts/e2e-fixture-stack.mjs`, `web/tests/e2e/fixtures/explainer-server.py`.
15. The unit-test and layering gates the plan names: `web/.dependency-cruiser.cjs`, `.importlinter`, `web/scripts/i18n_audit.mjs`, `web/package.json` scripts.

## Questions the owner requires every reviewer to challenge (apply each through your own lens)

1. **Is the baseline stable?** Arm A is an authored lesson in a fixture instance with no audio and no live model, defined to avoid the unreleased Explainer. Does that make the baseline stable or merely convenient? What does the comparison then fail to tell us?
2. **Does the comparison isolate each rung?** A to B isolates the figure; B to C isolates the reveal. Check confounds: topic difficulty, order, carry-over, authored best case, the text version available in both B and C, scripted clarification identical across arms.
3. **Is the fixed-template lower rung sufficient?** Challenge `mlp_backprop_v1`, `process_flow_v1`, `circle_parts_v1`. What can the flexible kind express that templates cannot, and does the design justify deferring it?
4. **Does the design reuse existing visualization machinery** (plugin protocol, manifest, validator, envelope), or does it introduce a second protocol? Check ADR-2 against the code.
5. **Does it introduce unnecessary agents, state or persistence?** Look for anything beyond the plan record in message metadata, a validator, calculators, layout, a component and a preference.
6. **Are interruption and replay correctly specified?** Walk the two scenarios in `interruption_walkthrough.md` against the coordinator code. Look for skipped, duplicated and falsely completed steps, stale records, reload, two tabs, a narrow screen, and the busy Little Aven thread.
7. **Can the educational evaluation support its conclusions?** Sample size reasoning, outcome definitions, rater plan, stop rules, thresholds, the pilot's limits, the E2 five-prompt cap. Which conclusions are over-claimed?
8. **Are security, accessibility and cost controls enforceable?** Each ID in the acceptance spec needs a mechanism and a test. Find IDs whose enforcement is a hope, and gaps.
9. **Is Excalidraw, or Claim 3 infrastructure, still being smuggled in?** Look for any operation log, executor, board target, revision counter, coordinate-bearing plan field, canvas dependency, or freehand requirement, direct or indirect.

## Additional checks

* **Over- or under-reach:** does the design stay within Rungs 0 to 2, or does it commit the product to more than it needs? Does it silently resolve owner decisions that EGM requires the owner to make?
* **Authorization boundaries:** the design must not authorize code, installs, live model runs, participant recruitment or commits. Check that the gates are consistent across files.
* **Internal consistency:** the same limits, ids, reason codes, case counts and file paths must agree across the design, ADR, protocol, acceptance spec, walkthrough and owner decisions. List each mismatch.
* **File-by-file completeness:** the Detailed Implementation Plan must list every file changed, with rationale. Look for missing files (for example, a third `lesson_units` copy point, API serializers, spec contracts, tests, locale files, `.dependency-cruiser.cjs`).
* **No code:** the design must contain no production code. Pseudocode and schemas are allowed.
* **Plain English:** no promotional adjectives or decorative adverbs; mechanisms explained directly.
* **Traceability:** does `traceability.md` honestly map S01 to S26? A finding marked resolved must be resolved in the text it cites.
* **Do not reopen** the deferred Generative UI investigation and do not treat any of its findings as resolved. If the design leans on it, report that.

## Standards and ranges per reviewer

| Reviewer | Range | Standard (in `C:\Users\Govin\.claude\plugins\cache\egm\egm\0.1.0\resources\document_standards\`) |
| --- | --- | --- |
| `egm-zoom-out` | Full file (1 to 555) | `zoom-out-standard.md` |
| `egm-comprehension` | FeatureRange (1 to 363) and DetailedRange (364 to 555); read the linked supporting files only as the document links them | none |
| `egm-design` | FeatureRange (1 to 363) | `feature-spec-standard.md` |
| `egm-structural` | FeatureRange (1 to 363) | `feature-spec-standard.md` |
| `egm-implementation-readiness` | DetailedRange (364 to 555) | `implementation-readiness-standard.md` |
| `egm-codebase-details` | DetailedRange (364 to 555) | `implementation-readiness-standard.md` |

The owner asked for the six lenses to run **independently and in parallel**. The `egm-review` pipeline normally runs stages in sequence with remediation between them; this run does not remediate between lenses, and the author reconciles the six reports afterward. A design is not approved because six reviewers finished.

## Output requested from each reviewer

For every finding: a short title, severity (Blocker, Major, Nit), the affected lines or section, what is wrong, the evidence (file and line you re-read, not a claim from the recon files), and a concrete recommendation. Separate **verified in code by you** from **inferred**. List which of the 15 listed claims you re-checked and whether each held. State explicitly which owner challenge questions you answered and your answer. Do not flatter; critique first. Do not edit any file.

## Disagreement handling

If two reviewers disagree, keep both findings. The author will reconcile explicitly and will not hide a disagreement.

## Revision 2 specifics to test

1. **Owner overrides.** Ask stays in Rung 2 with its mechanism an open owner gate (O14); a server flag `lesson_experience.figures` (default off) is built (O13 option B). Check that nothing in the design silently picks an Ask mechanism, silently defers Ask, or drops the flag; and that the first slice's steps S1.1 to S1.6 do not depend on O14.
2. **Does each fix resolve its finding?** The mapping is `teaching_board_rung0_2/traceability.md` (R01 to R38, "where applied"). Check at least the three former Blockers (R01 attach path, R02 Ask path, R03 validator signature and hash) and report any "applied" row whose cited text does not resolve it.
3. **Zero-decision rule.** Appendix A (the vocabulary specification) now fixes presets, formulas, placeholders, layout and the charset rule. Does a competent engineer need to make any design choice? Verify the pinned hand values for `p111_sigmoid` by hand.
4. **Information parity rule** (O15 fallback applied as an authoring rule) and the **twelve sequences** of the protocol (section 6): do they isolate each rung, and is the arithmetic right (d_z 0.4 needs about n = 49 for one comparison and n = 60 for two; check)?
5. **New surface.** Check that revision 2 introduced no new contradictions between the design, ADR, protocol, acceptance spec, walkthrough, traceability and owner decisions (limits, case ids, reason codes, file paths).
