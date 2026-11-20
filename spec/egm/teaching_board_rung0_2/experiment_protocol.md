# Experiment Protocol: E0 to E5 for Lesson Figures (Rungs 0 to 2)

* **Author:** Claude (Sonnet 5.5)
* **Date:** 2026-11-05
* **Status:** Draft protocol, revision 2 (after review). Nothing here has been run. Every experiment needs the authorization named in its gate.
* **Design:** [design_draft_teaching_board_rung0_2.md](../design_draft_teaching_board_rung0_2.md). **Decisions:** [adr_lesson_figures.md](adr_lesson_figures.md). **Revision 1:** `spec/egm/teaching_board_rung0_2_v1_reviewed/`.
* **Revision 2 changes:** effect scale defined as d_z; the pilot no longer carries a "do not build further" rule from a point estimate; Phase L re-sized for 0.4; the sequences are written out; Arm A content and information parity fixed by an authoring rule; resumption defined in all arms; E0 hosting and seeding stated; case lists made explicit; cross-references fixed. Owner gates O13 (settled: client slice plus server flag) and O14 (Ask mechanism, open) apply.

**Labels.** **[V]** re-read by the author. **[V\*]** reported by a recon agent. **[X]** external. **[P]** proposed. **[U]** unverified. **[H]** hypothesis.

## 1. What the protocol must answer

> What is the smallest experiment that can reliably tell us whether visual teaching is worth building further, without committing DeepTutor to a shared-board architecture?

The protocol separates three claims and gives each its own comparison and stop rule:

| Claim | Statement | Comparison | Primary evidence |
| --- | --- | --- | --- |
| 1. Visual value | A typed deterministic figure attached to a lesson unit improves the learner outcome over the text-first Explainer | Arm B versus Arm A | Delayed transfer score |
| 2. Reveal value | Stepwise reveal of the same figure adds benefit over showing it completed | Arm C versus Arm B | Delayed transfer score, and interruption-and-resumption task |
| 3. Shared-board value | A learner-and-tutor board adds benefit over a tutor-controlled figure | Arm D versus Arm C | **Deferred. Not designed for execution here.** |

Pooling the claims into one metric is not allowed. Advancing from Claim 1 to Claim 2 requires Claim 1's stop rule to pass.

## 2. Rung 0: the baseline, defined so it does not depend on an unreleased product

**What exists today at HEAD `d29ff1789`** (source, not documents):

| Capability | State | Label |
| --- | --- | --- |
| Lesson text with `lu1` units, `Next:` Continue gate | Present, code-enabled by default | [V] `services/config/runtime_settings.py:44-52` |
| KaTeX, Mermaid, Chart.js, syntax highlighting in markdown | Present | [V\*] `recon_frontend.md` Q3 |
| Little Aven (Selection Tutor) for questions about a unit | Present | [V\*] |
| Quiet and Interactive audio lessons | Code-enabled; I8 evaluation incomplete; release held; Interactive is manual clip capture, not hands-free | [V\*] `conversational_explainer_i8_results.md:3-6`, `learning_mode.py:12-39` |
| Per-unit figure, step reveal, element highlight | Absent | [V] |

**Why the baseline is made convenient and reproducible, and what it is not.** Arm A is an **authored text baseline, not the shipped audio Explainer**. It is the same authored lesson, delivered in a local fixture instance, with no audio, no live model call and no Quiet or Interactive mode. It uses text, KaTeX and Mermaid only (Mermaid only where the lesson for that topic already uses it, fixed per topic in advance). Its content, order and scripted clarification answers are fixed and identical across arms. It therefore does not rely on the Explainer's release gate, on live model variance, or on provider latency. Costs of that choice: E0 estimates a **ceiling** of visual value under best-case authored, silent, learner-paced content, and **no E0 result transfers to audio lessons, live generation, an unscripted tutor, or learners who do not read**. If the ceiling is small, no live planner can justify itself. If it is large, E2 and later work test whether a live planner can approach it.

**Information parity rule (owner gate O15, fallback applied as an authoring rule).** Arm A stays as the owner defined it: the existing text, KaTeX and Mermaid lesson. To stop B minus A from measuring extra information, every fact and number that the figure shows, and that its text version restates, must also appear in the authored lesson text used in **all** arms. Fixture test T-P01 checks this. Authoring parity: the same author writes lesson, figure and transfer items, so a second reviewer checks that no transfer item is answerable only from the figure; no best-effort text-only "worked example" arm is run, and that absence is recorded as a limit.

**What limitations the figure is meant to address [H]:**

1. The learner must keep several representations in mind: architecture, forward values, computation graph, equations, reverse gradient flow, and the mapping between them.
2. After an interruption the learner must reconstruct where they were.
3. A text answer cannot point at a part of the thing being explained.

**How the baseline is measured.** Arm A is run inside the same study (within-subject, Latin square). No separate historical baseline is used. The I8 instruments that carry over: the 0/1/2 six-dimension content rubric and reviewer packet format, and the blind pairwise protocol with Cohen's kappa **[V\*]** (`spec/egm/design_draft.md:660-670`). What does not carry over: I8 measured transport and AI-reviewed content and used silent PCM audio and a one-concept formatting rule; it has no learner outcome, no human review, no comprehension instrument, and its harness files no longer exist **[V\*]** (`recon_eval_and_specs.md` items 3 and 4).

## 3. Arms

| Arm | Display preference | Content |
| --- | --- | --- |
| A | `off` | Authored lesson: text, KaTeX, Mermaid where that topic's lesson uses them (fixed per topic in advance) |
| B | `complete` | A, plus the figure fully shown for its unit, with all steps' captions listed, the full text version and element selection; Ask per O14 |
| C | `stepwise` | B's figure, same data, revealed step by step under learner control (Next, Back, Restart); the text version lists **only revealed steps** (no reading ahead); element selection; Ask per O14 |
| D | n/a | A shared board. **Deferred research question.** No design here. |

Arms B and C use the same plan record, the same renderer and the same controls except the stepper and the read-ahead limit. The contrast B versus C is visible reveal with no look-ahead. The contrast A versus B is the drawing, with information held equal by the parity rule.

**Two interruption tasks, so modality is comparable and the element question is still tested.** **I1 (all arms):** the learner types a scripted concept question through the same input; the scripted answer is shown; this is the task behind the resumption measure and is identical across arms. **I2 (B and C only):** the learner selects a figure element and uses Ask (the owner requires an element-dependent clarification through an ordinary contextual question); the scripted answer is shown. I2 is **descriptive only**: use, time, learner comments, whether the question text carried the right identity. I2 needs Ask (owner gate O14); until it is built, E0 runs I1 only and I2 is exercised in E5.

**Switch.** The display preference is a product learner control (ADR-8) and is set per participant by the harness before each lesson.

## 4. Scenarios and their roles

| Scenario | Role | What it tests | What it does **not** test |
| --- | --- | --- | --- |
| Backpropagation, small fixed network | Structured-rendering feasibility | Layered network, computation graph, math consistency, code-computed values, progressive reveal, a figure-element clarification, interruption and resumption | Excalidraw, freehand drawing, a shared board |
| Photosynthesis process | Process diagram | Whether a process figure helps and whether Mermaid or the fixed template is sufficient | Spatial construction |
| Circle geometry (center, radius, diameter, chord) | Sketch-need probe | Whether learners need to draw or tutor-circle beyond deterministic SVG, stable-element highlight and existing GeoGebra. See the admission test in section 11. | Free-sketch generation |
| Negative control (definitional topic, for example the difference between "affect" and "effect") | "Choose not to draw" | Unnecessary visual frequency (E2) and learner reaction to an unneeded figure (exploratory arm in E0) | n/a |

Backpropagation **does not prove Excalidraw or freehand drawing is useful**. Nothing in a backpropagation result may be cited for Claim 3.

## 5. Outcomes and instruments

All instruments are specified before any data is collected. Raters are blind to arm where the material allows (rubric-scored written explanations are stripped of arm markers).

| Measure | Definition | Instrument | When |
| --- | --- | --- | --- |
| **Primary: delayed transfer** | Score on 4 to 6 items per topic that require applying the idea to a new case (for backpropagation: predict the effect on a gradient of changing a weight in a network the learner has not seen; for photosynthesis: predict the effect of removing an input) | Rubric 0 to 2 per item, summed, scored by two raters; target Cohen's kappa >= 0.7, otherwise adjudicate | >= 24 hours after the lesson |
| Immediate post-test | Same item format, different items | Same | End of lesson |
| Independent explanation | "Explain in your own words why [relationship]" (for backpropagation: why the gradient at a hidden node multiplies by the derivative of the activation) | Rubric 0 to 4 on three pre-stated components, two raters | End of lesson and delayed |
| Interruption-and-resumption task I1 (all arms) | At a scripted point (after the third of five ideas in the lesson), the learner types the scripted concept question; a fixed scripted answer is shown; the learner continues. | (a) **Resumption, defined in every arm:** a short free response, "state the last relationship covered and what comes next", scored 0 to 2 by two blind raters (no "unseen step" concept is needed, so it exists in arms A, B and C). (b) Log (B and C): steps skipped, steps repeated, time to resume. (c) Perceived continuity, one item 1 to 7 | Same session |
| Element task I2 (B and C only; needs Ask, gate O14) | The learner selects a figure element and uses Ask; the scripted answer is shown | Descriptive: used or not, time, comments, question text identity | Same session |
| Figure accuracy and comprehension check | Rater checks each authored stimulus against code (E3) and a subject-matter reviewer; learner answers two literal questions about the figure | Binary correctness; reviewer sign-off recorded | Before study; during |
| Time to first useful visual | Time from the unit becoming visible to step 1 visible | Client performance mark in `dt:figure` events | Every lesson |
| Unnecessary visual frequency | Share of units where a visual is shown that two raters judge not needed | Rater judgement on E2 outputs and the negative-control lesson | E2, E0 exploratory |
| Learner control and perceived continuity | Preference changes, Restart use; SUS (10 items, usability) and a single Paas mental-effort item (1 to 9) after each lesson | SUS, Paas | After each lesson |
| Invalid-plan and fallback rates | Share of plans that fail validation, share of lessons shown with the text fallback | Server and client reason-code counts | E2, E0 |
| Model token and tool-call cost | Prompt and completion tokens, completions per plan, latency | `TurnUsage` records with a dedicated `source` **[P]** | E2 |
| Accessibility failures | P0 defects found in the manual audit and automated lint | Checklist in [acceptance_spec.md](acceptance_spec.md) section 3 | Before E0 and during |

The SUS and Paas items are standard instruments. The one-item continuity rating and the resumption rubric are custom and unvalidated; they are used descriptively.

## 6. Sample size reasoning and what each experiment can conclude

Planning numbers use a normal approximation (two-sided alpha 0.05, power 0.80) and are computed, not observed. A t-based calculation adds a few participants. **The effect scale is d_z**: the mean of the within-participant difference divided by the standard deviation of that difference (a standardized paired effect). Every "SD" threshold below means d_z.

| Design | Effect to detect | Participants needed |
| --- | --- | --- |
| Paired (within-subject) | d_z = 0.8 | about 12 |
| Paired | d_z = 0.5 | about 32 |
| Paired | d_z = 0.3 | about 87 |
| Between-subject, per arm | d = 0.5 | about 63 (about 189 for three arms) |
| Paired, two primary comparisons (alpha 0.025 each) | d_z = 0.5 | about 38 |

Smallest effect detectable with 80% power in a paired design: n = 6 gives d_z about 1.14; n = 8 gives 0.99; n = 12 gives 0.81; n = 32 gives 0.50.

**Sequences (explicit).** Three topics (T1 backpropagation, T2 photosynthesis, T3 circle) and three arms (A, B, C). Each participant sees each topic once and each arm once. The six sequences assign (arm for T1, arm for T2, arm for T3) as the six permutations of (A, B, C): ABC, ACB, BAC, BCA, CAB, CBA. With topic order fixed at T1, T2, T3, every topic appears in every arm equally often and each arm appears first, second and third equally often, but **topic and position are collinear**. A second block with the topic order reversed (T3, T2, T1) gives twelve sequences and separates them. At the pilot size of 12 (one participant per sequence) topic, position and arm are still only partly separable, so the pilot reports arm contrasts as estimates conditional on that confound.

**Delayed tests.** To limit interference, each topic's delayed test is scheduled separately (one topic per day, in lesson order). Each pretest is acknowledged as an exposure to its topic.

**Phase P (pilot, usability and estimation).** Within-subject, 3 arms x 3 topics, the twelve sequences above, n = 12. The standard error of d_z at n = 12 is about 0.30. A pilot can find large effects and usability failures and **cannot confirm an effect smaller than d_z of about 0.8**; a true effect of 0.5 gives a point estimate below 0.3 about one time in four. Pilot reporting: effect estimates with 95% confidence intervals, descriptive statistics and every usability problem. **No claim of a learning effect, and no "do not build further" conclusion, is drawn from a pilot point estimate.**

**Phase L (learning-effect study).** Only if the pilot does not meet the futility rule in section 9 and the owner funds it. The smallest effect of interest is **0.4 d_z**. At alpha 0.05 and power 0.80 one comparison needs about n = 49 (normal approximation; about 50 to 60 with a t-based calculation); two comparisons at alpha 0.025 each need about n = 60. Use **n = 60 (five per sequence of the twelve)**: power is then about 0.80 for each comparison at 0.4 and about 0.95 at 0.5 (planning estimates computed by the author, not observed). The analysis is a linear mixed model: score ~ arm + topic + order + pretest + (1 | participant), with arm contrasts B minus A and C minus B. Report confidence intervals and the planning assumption about correlation of scores across topics, which is unmeasured **[U]**.

**E2 (five live prompts).** Zero failures in five trials bounds the true failure rate below 45% (one-sided 95%). E2 supplies a feasibility signal and cost and latency observations. It cannot estimate rates. Any "rate ceiling" in E2 is a decision rule on the observed outcomes, not an estimate.

**E3, E4, E5** are deterministic or fixture tests. They have no sampling error. A fixture count is stated; a fixture pass means the stated cases pass, nothing more.

## 7. Authorization gates and sequence

The sequence from the revised brainstorm is preserved, with explicit gates.

| Gate | Authorizes | Before it |
| --- | --- | --- |
| **G0** | The design, the ADR and this protocol | Owner approval after fresh review and reconciliation |
| **G1** | Code for steps S1.1 to S1.6 of the design (flag and contract, validators and fixtures, calculators, layout and text, `FigureView`, plumbing and mount, seeding helper and e2e), behind the default-off flag; S1.7 (Ask) only after O14. Allows E3, E4, E5. No model cost. | G0; owner decisions O1, O3, O5, O9, O11 (for E3 fixtures) |
| **G2** | A maximum of five live prompts through the existing Azure gpt-4.1-mini binding, run from a scratch script outside the repository, using the repository's Python validator. Allows E2. | G1 complete (the validator exists); O7, O8 |
| **G3** | Participant recruitment, consent, data handling, rater time and the E0 harness. Allows E0. | Written protocol finalized; O6, O11; E3, E4, E5 passed; accessibility audit with zero P0 defects |
| **G4** | E1, an Excalidraw spike | Admission test in section 11 passed. **Not part of the current phase.** |

Order: **E3, E4, E5, E2, E0.** E1 is not part of this phase. No gate is implied by writing this document.

## 8. The experiments

### E3. Deterministic correctness (no model cost)

* **Question:** Do the calculators produce correct numbers, and are wrong or malformed records rejected?
* **Method (case ids as in the design's Verification Plan):**
  1. **T-N01 to T-N05:** the four presets of `mlp_backprop_v1`. The Python reference (`tests/capabilities/mlp_reference.py`, loss `L = 1/2 * sum (ao - t)^2`, exact formulas in the design's appendix A) first reproduces the pinned hand values for `p111_sigmoid` (zh 0.400, ah 0.599, zo -0.359, ao 0.411, L 0.022, do 0.051, gw2 0.031, dh -0.007, gw1 -0.004, nw1 0.802, nw2 -0.615), then generates `tests/fixtures/lesson_figure_numbers.json`; the browser calculator must match within 1e-9 relative.
  2. **T-N06:** 20 seeded perturbations of the weights within [-2, 2] (a perturbation that puts any relu pre-activation within 1e-3 of zero is skipped); analytic gradients must equal central finite differences (h = 1e-5) within 1e-6 x max(1, |g|). This is a test of the reviewed code, not a runtime check.
  3. **T-C01 to T-C12:** 12 corruptions of a valid record: a changed displayed value, a swapped node label, a label pointing to an absent node, a duplicate id, a step referencing an undeclared id, a caption with a digit run, a text equivalent that disagrees with the drawing, an unknown vocabulary version, a `unit_hash` mismatch, an oversize payload, a forbidden field, a missing step text. **T-C13:** `circle_parts_v1` gives `d = 2r` for radii 1 to 10 and rejects chord values outside (0, 2r).
  4. **T-V01 to T-V22:** the validator cases for every reason code in both languages, including control and bidirectional characters, `__proto__`, URL strings and coordinate fields.
  5. **T-P01:** information parity: every figure fact and number appears in the lesson text of the authored fixture.
* **Pass:** All calculator cases within tolerance. **Every** corruption and validator case is rejected with the stated reason code (zero tolerance; one miss fails the experiment).
* **Authorization:** G1 (needs code).
* **What it concludes:** The stated cases only.

### E4. Coordinator and step pointer (no model cost)

* **Question:** Does the learner-paced step pointer behave correctly next to the existing coordinator, using only the existing `home_unit` identity?
* **Method:** Vitest and fixture-stack tests for these cases, with a spy that records any coordinator dispatch from the figure:
  1. Ordering: Next, Back, Restart move the pointer within [1, N]; N-th Next is a no-op.
  2. Replay: Restart returns to step 1; text version unchanged.
  3. Little Aven open and close (opened by an ordinary text selection, so this case does not need Ask) preserves the pointer; the coordinator's return policy runs unchanged **[V\*]** (`explanation.ts:227-293`).
  4. A new epoch, pause, resume (replays from zero **[V\*]**) does not reset the pointer.
  5. Plan replaced (hash change) resets to step 1; the pointer state is held by a store keyed by the plan identity, so a rebuild of the unit DOM (keyed by ordinal) does not carry a pointer to another plan.
  6. Stale record (`unit_hash` mismatch) renders nothing; no model call; lesson text only.
  7. Reaching the last step never changes `progress[...]` or marks the unit complete.
  8. Flag off: no mount, no network request for the chunk.
  9. Audio off: coordinator disabled; figure still works.
  10. Reload: pointer restored from `sessionStorage`; storage failure gives step 1.
  11. Component throw: the unit's text remains; the other units remain.
  12. Two figures in one message do not share a pointer.
  The mount cases T-U01 to T-U08 (flag off, no record, streaming, unit rebuild, `WholeMessage` fallback, message with tool segments, quiz follow-up tab, stale hash) run in the same suite. **Accepted limits, documented and not tested for a fix:** two tabs diverge; after reload the pointer and the audio position can disagree; the live DONE path shows no figure until history reload.
* **Pass:** All cases pass; the spy records zero coordinator dispatches from the figure.
* **Authorization:** G1.
* **What it concludes:** The listed cases at this HEAD under R2-a. R2-b or R2-c need a different case list.

### E5. Pointing without a canvas (no model cost)

* **Question:** Do stable element ids, a text cue and a separate Ask action suffice for "point at this", and how does reveal timing relate to whole-clip playback events?
* **Method:**
  1. **E5-1 (no dependency on O14):** DOM tests: each step highlights exactly its `highlight` ids; highlighted state uses weight and a glyph, not only colour; keyboard selection (list buttons and Enter) selects; selection announces; a selected element that is no longer visible after Back is cleared.
  2. **E5-2 (needs Ask, owner gate O14):** Ask sends the question form fixed in ADR-6: unit anchor in whitelisted fields, `selected_text` a passage present in the unit's stored text, step, element label and code-generated facts in the question text inside a delimited block; a scripted Selection Tutor turn with that text is accepted and the grounding check passes; the coordinator's `begin()` interrupt fires; Ask is disabled while the anchor's thread is streaming (the existing behaviour drops the send with an error string **[V]**, `SelectionLearningLayer.tsx:176-187`) and no question is silently lost.
  3. **E5-3 (timing):** Measure against whole-clip events only. With the fixture's silent 4x audio, record the delta from `onStarted` to step 1 visible and from the last whole `onEnded` to the figure state. The fixture stack runs a Next **development** server, so timing is also measured on a production build (`next build` then `next start`) with the same seeded data; the 200 ms p95 design target applies to the production build. How far through the clip a learner is when they reach the last step needs a human and is collected in E0.
* **Pass:** E5-1 and (when built) E5-2 pass; timing within the target; no case needs a field outside the existing whitelist.
* **Authorization:** G1.
* **What it concludes:** Pointing can be done without a canvas at whole-clip granularity. It says nothing about sentence-level sync, which is not claimed.

### E2. Typed-plan feasibility (at most five live prompts)

* **Question:** Can gpt-4.1-mini fill the typed templates validly, and does giving it more freedom (its own calculator parameters, its own graph) still validate? E2 **cannot decide whether templates suffice**: five prompts cannot show sufficiency, and the deferral of a model-supplied graph or parameters in production rests on build cost.
* **Method:** A scratch script outside the repository calls `complete_with_config_receipt` through the existing Azure binding with a system prompt that supplies the schema, the unit list (ids and texts) and the rules, treating the lesson text as data. It validates each output with the repository's Python validator (`figures.py`) and allows **one** repair completion with the validator's failure text. Five prompts, one run each, temperature as configured. The two axes are who supplies the graph (template or model) and who supplies the calculator parameters (named preset or model):

  | # | Scenario | Variant (graph from; calculator parameters from) |
  | --- | --- | --- |
  | P1 | Backpropagation lesson | `mlp_backprop_v1`: template; **named preset** chosen by the model, prefix length and captions |
  | P2 | Backpropagation lesson | `mlp_backprop_v1`: template; **model-supplied weights, inputs and target** within bounds |
  | P3 | Photosynthesis lesson | `process_flow_v1`: **model-supplied nodes, edges and ranks**; no calculators |
  | P4 | Circle geometry lesson | `circle_parts_v1`: template; model-chosen radius and chord within bounds |
  | P5 | Negative control lesson | Either template; the valid answer is "no figure" |

* **Record per prompt:** valid after first try, valid after repair, schema errors list, completions used, prompt and completion tokens, wall-clock latency, caption digit-rule violations, id or reference errors, binding to units correct (the plan names a real unit id), factual match to a hand-built reference (rubric 0 to 2 on five criteria, one subject-matter reviewer), numeric disagreement count (structurally zero for calculator templates; counted anyway), and for P5 whether a figure was proposed.
* **Pass (decision rules on observed outcomes, provisional, owner to confirm at O7):**
  * P1 (preset choice) and P4 valid after at most one repair, with zero numeric disagreement (numbers come from code, so a disagreement means a code or authoring defect).
  * P5 proposes no figure.
  * P2 and P3 (more freedom) each valid after at most one repair. If P2 or P3 fails and P1 and P4 pass, model-supplied parameters or graphs are not used and only the named presets and authored graphs continue (S04).
  * No completion above 1,500 output tokens; at most 2 completions per plan; every prompt completes within 45 seconds wall clock.
  * Total tokens for a plan at most 30% of the cost of the lesson turn it attaches to, measured from the ledger **[P]**.
* **Cap interpretation (owner gate O8):** the owner's cap is "four or five live prompts". One repair completion per prompt can raise the provider calls to ten. The fallback default counts prompts, not calls, and allows at most five repair completions; if the owner means calls, no repair is run and only first-attempt validity is measured.
* **Authorization:** G2. The scratch script is not committed. Provider keys stay in the existing settings; nothing is printed.
* **What it concludes:** Feasibility signal on five prompts. It does not estimate a failure rate (upper bound 45% at zero failures).
* **Offline extension at no cost:** replay the recorded outputs against validator changes without new calls.

### E0. Educational comparison

* **Question:** Do arms B and C improve learning and continuity over A, and does C improve on B?
* **Preconditions:** E3, E4 and E5 passed; accessibility audit has zero P0 defects; stimuli reviewed and signed off; protocol, consent text and data-handling rules finalized; G3 granted.
* **Design:** Within-subject over three topics (backpropagation, photosynthesis, circle) and three arms (A, B, C), twelve sequences as in section 6. Content, text and scripted answers are authored and identical across arms; the information parity rule holds. **No live model call and no audio** in the primary protocol, so the contrast is the figure and the reveal, not provider variance or the unreleased audio base. An optional secondary session with the Quiet audio lesson, which would also exercise the audio-return path and the clip-versus-figure mismatch, is deferred until the Explainer release decision.
* **Hosting and seeding (specified, and an open dependency of G3):** a local instance of the e2e fixture stack (a Next development server, or a production build for timing) with lessons seeded by the test-support helper (`deeptutor/testing/figure_seed.py`), which inserts the whole assistant message with units and figure records. The seeded flag is on. A small **launcher outside the repository** starts the stack, sets each participant's display preference (`localStorage`) per the sequence, locks it for the session, listens for `dt:figure` events, and writes pseudonymous JSONL; how it sets the preference (a Playwright `storageState` or a page-injected script) is **[U]** and is part of G3. Pre- and post-tests are administered on paper or in a separate form tool chosen by the owner (O6). **E0 is not runnable at the end of S1.6**: it also needs the launcher, the approved content (O11), participants and consent.
* **Participants:** Adult learners with no prior working knowledge of backpropagation (pretest of three items per topic; exclude a pretest score of 80% or more for a topic). Recruitment, consent and incentives: owner decision O6; the repository has no participant, consent or retention procedure **[V\*]** (`recon_eval_and_specs.md` item 11).
* **Procedure per lesson:** pretest, lesson (self-paced, with the arm's display), interruption task I1 (and I2 in B and C when Ask exists), immediate post-test, SUS and Paas. Delayed test at least 24 hours later, one topic per day. Think-aloud for the first three participants only, to find usability problems; their scores stay in the data but are flagged. Transfer items are scored on a 0 to 2 rubric by two blind raters; before E0 the owner checks floor and ceiling effects on a dry run and confirms inter-rater agreement (kappa 0.7 or higher on a calibration set). Rater blinding is weak where the figure is visible in a screenshot; scripts are stripped of arm markers.
* **Exploratory add-ons (not part of any stop rule):** an "unneeded figure" lesson on the negative-control topic in arms B and C to see whether learners rate it as distracting; a sketch-need probe on the circle lesson (section 11).
* **Analysis:** Pre-registered in section 9. Mixed model as in section 6 for Phase L; descriptive for Phase P.
* **Authorization:** G3.
* **What it concludes:** Phase P: usability, effect-size estimates with wide intervals, and a futility decision. Phase L: whether Claim 1 and Claim 2 are supported at the measured effect size. Neither phase supports claims about Claim 3, live generation, audio lessons, or learners unlike the sample.

### E1. Excalidraw spike (not authorized; not part of this phase)

May be proposed only after the admission test in section 11. It would be a throwaway project outside the repository measuring Next 16 plus Turbopack compatibility, dynamic loading, production size, first-open latency and `customData` round trip **[X]** (`excalidraw_and_alternatives.md`).

## 9. Pre-registered stop rules and interpretation

Fixed before data is collected. The owner may change provisional numbers at gate G0 or G2 but not after seeing E2 or E0 data.

**Hard stops (any one stops the affected work):**

| # | Rule |
| --- | --- |
| H1 | Any numeric disagreement between a displayed figure value and the independent calculation (E3, E2, E0 stimuli) stops the experiment until fixed. Zero tolerance. |
| H2 | Any P0 accessibility defect found before E0 stops E0 (section 2 of the acceptance spec). |
| H3 | A figure failure that blocks, hides or invalidates the lesson text, the Continue gate, Little Aven, narration or the stored transcript stops the rollout. The no-figure fallback must always work. |
| H4 | A stored plan that a model must regenerate on reload to display stops the design (ADR-3). |

**Provisional ceilings (owner confirms at O7):**

| Quantity | Ceiling | Source of the number |
| --- | --- | --- |
| Invalid-plan rate (E2, after at most one repair) | No failure in P1, P4 and P5; P2 and P3 at most one failure each | Decision rule on five prompts; no rate estimable |
| Figure plan generation latency (E2) | Each prompt <= 45 s wall clock; target median <= 15 s | Narration worst case runs for minutes under retries **[V\*]** (`recon_backend.md` Q2), so a hard deadline is needed; the numbers are provisional **[U]** |
| Added latency to lesson text or narration | 0 s in the Rungs 1 and 2 design (no producer runs in the lesson turn) | Design property **[P]** |
| Client time to step 1 | <= 200 ms p95 after the unit is visible (local, excluding chunk fetch) plus a measured chunk fetch time | Provisional **[U]** |
| Cost per figure plan | <= 2 completions, <= 1,500 output tokens each, <= 30% of the host lesson turn's tokens | Provisional **[U]**; compared with measured ledger values |
| Lazy chunk | A measured before/after `build:perf` report and first-open latency; any `/chat` budget failure blocks | **[U]** whether lazy chunks are counted |
| Accessibility | Zero P0; P1 defects listed with owners | See acceptance spec |

**Effect scale and threshold (provisional; owner confirms at O7):** all thresholds are on **d_z** (section 6). The smallest effect worth building for is **0.4 d_z** on the **delayed transfer score**, for Claim 1 (B minus A) and for Claim 2 (C minus B). Claim 2's stop rule uses transfer only. Resumption (the 0 to 2 free response) is reported descriptively; a gain of about 15 percentage points in the share scoring 2 is a guide for discussion, not a stop rule, because the measure is custom and unvalidated.

**Decision rules.** A pilot (n = 12) cannot stop or promote the work on a point estimate. A rule applies to a **confidence interval**, to Phase L, or to a defect.

| Outcome | Action |
| --- | --- |
| Pilot: usability blocker (a P0 defect, a crash, a learner who cannot use the stepper) | Fix before any further use (H2, H3 family) |
| Pilot: the upper 95% bound of B minus A on delayed transfer is below 0.4 | **Futility: stop.** Keep Rung 0. Do not continue merely because the renderer works. (At n = 12 this needs a point estimate near or below zero, so a pilot will rarely meet it) |
| Pilot: point estimate of B minus A is 0.4 or more and no usability blocker | The owner may fund Phase L for Claim 1. Not a learning-effect claim |
| Pilot: anything between | The owner decides whether to fund Phase L; no build-further and no do-not-build conclusion is drawn |
| Phase L: the upper 95% bound of B minus A is below 0.4 | **Stop. Do not build further** for Claim 1 |
| Phase L: B minus A has a lower 95% bound above 0 and a point estimate of 0.4 or more | Claim 1 supported at the measured size |
| Phase L: the upper 95% bound of C minus B on delayed transfer is below 0.4 | **Stop at Rung 1.** Ship B's static completed figure as the design; do not build the stepper further |
| Phase L: C minus B has a lower bound above 0 and a point estimate of 0.4 or more, and C is not worse than B on resumption by more than 0.2 d_z | Claim 2 supported at the measured size |
| Any phase: C loses place, skips or repeats steps more often than B, or the figure marks a unit complete | Defect (H3 family); fix before any further use |

A pilot result is never reported as a demonstrated learning effect. Every conclusion applies only to **authored, audio-off lessons** and to learners like the sample.

## 10. Threats to validity

* **Authored best case.** Authored content is better than a model's, so E0 overstates what a live planner will deliver. E2 and a later study address that.
* **Different topics, different difficulty.** The twelve sequences and a topic term mitigate; at n = 12 topic, position and arm are only partly separable (section 6).
* **Carry-over and fatigue.** Three lessons in one sitting; delayed tests one topic per day; each pretest is an exposure. Order is a model term.
* **Reading ahead in C.** The text version in C lists only revealed steps; in B the full figure is visible by design.
* **Rater bias.** Blind rating and kappa; blinding is weak where a figure is visible; the owner is unlikely to be blind to arm for the interruption log.
* **Instrument weakness.** Four to six transfer items on a 0 to 2 scale may show floor or ceiling effects; checked on a dry run before E0.
* **Novelty effect.** Figures are new to the product. Not controllable at this scale **[H]**.
* **Learners who ignore the stepper.** Logged; reported as per-protocol and intention-to-treat.
* **Audio absent.** The primary protocol does not test synchronization with narration. That is E5's timing check plus a deferred audio session.
* **No prior learner-outcome evidence from this repository** for the baseline; the effect sizes in the research file are secondary-source and unverified **[X]**.

## 11. Admission test for any Claim 3 work (E1 gate)

A shared-board proposal must name a **teaching act** and show all of the following:

1. The act cannot be done with deterministic SVG plus stable-element highlight plus a limited typed interaction (for example "draw a line between two existing elements" through a typed form), plus existing GeoGebra.
2. A measurable benefit, in the units of section 5, from a pre-registered comparison against Arm C.
3. The tutor can read the learner's input back as a **typed summary** (for example "circled element h2"), not from pixels (models read hand sketches poorly **[X]**, unverified effect sizes).
4. Accessibility parity: the act has a text equivalent and keyboard path.
5. A cost estimate against the route budget and the free tier.

**Sources of evidence in this protocol:** the circle lesson's sketch-need probe records (a) whether learners attempt to mark or draw outside the available controls, (b) what they say they wanted to draw, and (c) whether the act in (b) could have been done with the typed controls. If (a) is rare or (c) is "yes", no E1.

## 12. Data handling

Pseudonymous participant ids; no names or contact details in logs; no audio or screen recording by default; study event logs (`dt:figure` listener) stored on the owner's device; retention bounded and set by the owner at O6; raw rubric sheets kept separate from the id-to-person key. The repository has no existing procedure **[V\*]**, so this section is a proposal **[P]**.
