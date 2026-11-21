# Experiment Protocol: E0 to E5 for Lesson Figures (Rungs 0 to 2)

* **Author:** Claude (Sonnet 5.5)
* **Date:** 2026-11-05
* **Status:** Draft protocol. Nothing here has been run. Every experiment needs the authorization named in its gate.
* **Design:** [design_draft_teaching_board_rung0_2.md](../design_draft_teaching_board_rung0_2.md). **Decisions:** [adr_lesson_figures.md](adr_lesson_figures.md).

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

**Why the baseline is made stable.** Arm A is the same authored lesson, delivered in a local fixture instance, with no audio, no live model call and no Quiet or Interactive mode. It uses text, KaTeX and Mermaid only. Its content, order and scripted clarification answers are fixed and identical across arms. It therefore does not rely on the Explainer's release gate, on live model variance, or on provider latency. A consequence: E0 estimates the **ceiling** of visual value under best-case authored content. If the ceiling is small, no live planner can justify itself. If the ceiling is large, E2 and later work test whether a live planner can approach it.

**What limitations the figure is meant to address [H]:**

1. The learner must keep several representations in mind: architecture, forward values, computation graph, equations, reverse gradient flow, and the mapping between them.
2. After an interruption the learner must reconstruct where they were.
3. A text answer cannot point at a part of the thing being explained.

**How the baseline is measured.** Arm A is run inside the same study (within-subject, Latin square). No separate historical baseline is used. The I8 instruments that carry over: the 0/1/2 six-dimension content rubric and reviewer packet format, and the blind pairwise protocol with Cohen's kappa **[V\*]** (`spec/egm/design_draft.md:660-670`). What does not carry over: I8 measured transport and AI-reviewed content and used silent PCM audio and a one-concept formatting rule; it has no learner outcome, no human review, no comprehension instrument, and its harness files no longer exist **[V\*]** (`recon_eval_and_specs.md` items 3 and 4).

## 3. Arms

| Arm | Display preference | Content |
| --- | --- | --- |
| A | `off` | Authored lesson: text, KaTeX, Mermaid where the authored lesson uses them |
| B | `complete` | A, plus the figure fully shown for its unit, with the text version and element selection and Ask |
| C | `stepwise` | B's figure, same data, revealed step by step under learner control (Next, Back, Restart), with the same text version, selection and Ask |
| D | n/a | A shared board. **Deferred research question.** No design here. |

Arms B and C use the same plan record, the same renderer and the same controls except the stepper. The only difference is reveal. The text version is available in both, so the contrast is the visible reveal, not access to the information. A figure present in B or C but not A is the Claim 1 contrast; the stepper is the Claim 2 contrast.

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
| Interruption-and-resumption task | At a scripted point (after step 3 of 5), the learner asks the scripted clarification about an element (arm B and C: select element and Ask; arm A: type the question naming the concept). A fixed scripted answer is shown. The learner continues. | (a) Resumption accuracy: learner states or points to the next unseen step, scored 0/1 by a rater. (b) Log: steps skipped, steps repeated, time to resume. (c) Perceived continuity, one item 1 to 7 | Same session |
| Figure accuracy and comprehension check | Rater checks each authored stimulus against code (E3) and a subject-matter reviewer; learner answers two literal questions about the figure | Binary correctness; reviewer sign-off recorded | Before study; during |
| Time to first useful visual | Time from the unit becoming visible to step 1 visible | Client performance mark in `dt:figure` events | Every lesson |
| Unnecessary visual frequency | Share of units where a visual is shown that two raters judge not needed | Rater judgement on E2 outputs and the negative-control lesson | E2, E0 exploratory |
| Learner control and perceived continuity | Preference changes, Restart use; SUS (10 items, usability) and a single Paas mental-effort item (1 to 9) after each lesson | SUS, Paas | After each lesson |
| Invalid-plan and fallback rates | Share of plans that fail validation, share of lessons shown with the text fallback | Server and client reason-code counts | E2, E0 |
| Model token and tool-call cost | Prompt and completion tokens, completions per plan, latency | `TurnUsage` records with a dedicated `source` **[P]** | E2 |
| Accessibility failures | P0 defects found in the manual audit and automated lint | Checklist in [acceptance_spec.md](acceptance_spec.md) section 3 | Before E0 and during |

The SUS and Paas items are standard instruments. The one-item continuity rating and the resumption rubric are custom and unvalidated; they are used descriptively.

## 6. Sample size reasoning and what each experiment can conclude

Planning numbers use a normal approximation (two-sided alpha 0.05, power 0.80) and are computed, not observed. A t-based calculation adds a few participants.

| Design | Effect to detect | Participants needed |
| --- | --- | --- |
| Paired (within-subject) | d_z = 0.8 | about 12 |
| Paired | d_z = 0.5 | about 32 |
| Paired | d_z = 0.3 | about 87 |
| Between-subject, per arm | d = 0.5 | about 63 (about 189 for three arms) |
| Paired, two primary comparisons (alpha 0.025 each) | d_z = 0.5 | about 38 |

Smallest effect detectable with 80% power in a paired design: n = 6 gives d_z about 1.14; n = 8 gives 0.99; n = 12 gives 0.81; n = 32 gives 0.50.

**Phase P (pilot, usability and estimation).** Within-subject, 3 arms x 3 topics, Latin square. n = 12 (2 per sequence) is the recommended pilot; n = 6 is the minimum balanced design. A pilot at n = 12 can find large effects and usability failures. It cannot confirm an effect smaller than d_z of about 0.8. Pilot reporting: effect estimates with 95% confidence intervals, descriptive statistics and every usability problem. No claim of statistical significance for a learning effect is made from the pilot.

**Phase L (learning-effect study).** Only if the pilot passes the futility rule and the owner funds it. n = 36 (six per sequence) gives power of about 0.85 for d_z = 0.5 for one comparison at alpha 0.05, and about 0.78 for each of two comparisons at alpha 0.025 (normal approximation, computed by the author, not observed). If the owner wants each of the two comparisons at 0.80 or more, use n = 42 (a multiple of six; power about 0.84 each). The analysis is a linear mixed model: score ~ arm + topic + order + pretest + (1 | participant), with arm contrasts B minus A and C minus B. Report confidence intervals and the planning assumption about correlation of scores across topics, which is unmeasured **[U]**.

**E2 (five live prompts).** Zero failures in five trials bounds the true failure rate below 45% (one-sided 95%). E2 supplies a feasibility signal and cost and latency observations. It cannot estimate rates. Any "rate ceiling" in E2 is a decision rule on the observed outcomes, not an estimate.

**E3, E4, E5** are deterministic or fixture tests. They have no sampling error. A fixture count is stated; a fixture pass means the stated cases pass, nothing more.

## 7. Authorization gates and sequence

The sequence from the revised brainstorm is preserved, with explicit gates.

| Gate | Authorizes | Before it |
| --- | --- | --- |
| **G0** | The design, the ADR and this protocol | Owner approval after fresh review and reconciliation |
| **G1** | Code for slice S1 (flag, validator, calculators, layout, text, `FigureView`, plumbing, tests, fixtures), behind the default-off flag. Allows E3, E4, E5. No model cost. | G0; owner decisions O1, O3 |
| **G2** | A maximum of five live prompts through the existing Azure gpt-4.1-mini binding, run from a scratch script outside the repository, using the repository's validator. Allows E2. | G1 complete; owner decisions O7 |
| **G3** | Participant recruitment, consent, data handling and rater time. Allows E0. | Written protocol finalized; O6 |
| **G4** | E1, an Excalidraw spike | Admission test in section 11 passed. **Not part of the current phase.** |

Order: **E3, E4, E5, E2, E0.** E1 is not part of this phase. No gate is implied by writing this document.

## 8. The experiments

### E3. Deterministic correctness (no model cost)

* **Question:** Do the calculators produce correct numbers, and does the verifier reject wrong ones?
* **Method:** For the `mlp_backprop_v1` presets (each combination of activation x loss x preset, at least 24 cases) compare the browser calculator against the independent pure-Python reference (`tests/visualizers/mlp_reference.py`) within 1e-9 relative. Check analytic gradients against central finite differences (h = 1e-5) within 1e-6 x max(1, |g|). Run 12 deliberate corruptions through the verifier: a changed displayed value, a swapped node label, a label pointing to an absent node, a duplicate id, a step referencing an undeclared id, a caption containing a digit run, a text equivalent that disagrees with the displayed number, an unknown vocabulary version, a hash mismatch, an oversize payload, a forbidden field, a missing step text. Geometry cases for `circle_parts_v1`: d = 2r for a fixed set of radii.
* **Pass:** All calculator cases within tolerance. **Every** corruption is rejected (zero tolerance; one miss fails the experiment).
* **Authorization:** G1 (needs code).
* **What it concludes:** The stated cases only.

### E4. Coordinator and step pointer (no model cost)

* **Question:** Does the learner-paced step pointer behave correctly next to the existing coordinator, using only the existing `home_unit` identity?
* **Method:** Vitest and fixture-stack tests for these cases, with a spy that records any coordinator dispatch from the figure:
  1. Ordering: Next, Back, Restart move the pointer within [1, N]; N-th Next is a no-op.
  2. Replay: Restart returns to step 1; text version unchanged.
  3. Little Aven open and close preserves the pointer; the coordinator's return policy runs unchanged **[V\*]** (`explanation.ts:227-293`).
  4. A new epoch, pause, resume (replays from zero **[V\*]**) does not reset the pointer.
  5. Plan replaced (hash change) resets to step 1.
  6. Stale record (`unit_hash` or `source_revision` mismatch) renders nothing; no model call; text fallback.
  7. Reaching the last step never changes `progress[...]` or marks the unit complete.
  8. Flag off: no mount, no network request for the chunk.
  9. Audio off: coordinator disabled; figure still works.
  10. Reload: pointer restored from `sessionStorage`; storage failure gives step 1.
  11. Component throw: the unit's text remains; the other units remain.
  12. Two figures in one message do not share a pointer.
* **Pass:** All 12 cases pass; the spy records zero coordinator dispatches from the figure.
* **Authorization:** G1.
* **What it concludes:** The listed cases at this HEAD under R2-a. R2-b or R2-c need a different case list.

### E5. Pointing without a canvas (no model cost)

* **Question:** Do stable element ids, a text cue and a separate Ask action suffice for "point at this", and how does reveal timing relate to whole-clip playback events?
* **Method:**
  1. DOM tests: each step highlights exactly its `highlight` ids; highlighted state uses weight and a glyph, not only colour; keyboard selection and Enter select; Ask sends the ADR-6 question form with the unit anchor in whitelisted fields and `selected_text` grounded in the unit text.
  2. Server acceptance: a scripted Selection Tutor turn with the question text is accepted and the `selected_text` grounding check passes.
  3. Timing with the e2e fixture's silent 4x audio: record the delta from `onStarted` to step 1 visible (design target: <= 200 ms p95 locally), and from the last `onEnded` to the figure state. Also log how far through the clip the learner would be when reaching the last step (needs a human; collected in E0).
* **Pass:** DOM and server cases pass; timing within the target; no case needs a field outside the existing whitelist.
* **Authorization:** G1.
* **What it concludes:** Pointing can be done without a canvas at whole-clip granularity. It says nothing about sentence-level sync, which is not claimed.

### E2. Typed-plan feasibility (at most five live prompts)

* **Question:** Can gpt-4.1-mini produce a valid typed plan, and is the fixed-template lower rung enough?
* **Method:** A scratch script outside the repository calls `complete_with_config_receipt` through the existing Azure binding with a system prompt that supplies the schema, the unit list (ids and texts) and the rules. It validates each output with the repository's validator and allows **one** repair completion with the validator's failure text. Five prompts, one run each, temperature as configured:

  | # | Scenario | Variant |
  | --- | --- | --- |
  | P1 | Backpropagation lesson | Flexible plan (option B) |
  | P2 | Backpropagation lesson | Fixed template (option A): template id, preset, steps, captions |
  | P3 | Photosynthesis lesson | Flexible plan |
  | P4 | Circle geometry lesson | Fixed template |
  | P5 | Negative control lesson | Either; the valid answer is "no figure" |

* **Record per prompt:** valid after first try, valid after repair, schema errors list, completions used, prompt and completion tokens, wall-clock latency, caption digit-rule violations, id or reference errors, binding to units correct (the plan names a real unit id), factual match to a hand-built reference (rubric 0 to 2 on five criteria, one subject-matter reviewer), numeric disagreement count (structurally zero for calculator templates; counted anyway), and for P5 whether a figure was proposed.
* **Pass (decision rules on observed outcomes, provisional, owner to confirm at O7):**
  * P2 valid after at most one repair, with zero numeric disagreement.
  * P5 proposes no figure.
  * P1 valid after at most one repair. If P1 fails and P2 passes, the flexible kind is not built and only the fixed templates continue (S04).
  * No completion above 1,500 output tokens; at most 2 completions per plan; every prompt completes within 45 seconds wall clock.
  * Total tokens for a plan at most 30% of the cost of the lesson turn it attaches to, measured from the ledger **[P]**.
* **Cap interpretation (owner gate O8):** the owner's cap is "four or five live prompts". One repair completion per prompt can raise the provider calls to ten. The fallback default counts prompts, not calls, and allows at most five repair completions; if the owner means calls, no repair is run and only first-attempt validity is measured.
* **Authorization:** G2. The scratch script is not committed. Provider keys stay in the existing settings; nothing is printed.
* **What it concludes:** Feasibility signal on five prompts. It does not estimate a failure rate (upper bound 45% at zero failures).
* **Offline extension at no cost:** replay the recorded outputs against validator changes without new calls.

### E0. Educational comparison

* **Question:** Do arms B and C improve learning and continuity over A, and does C improve on B?
* **Preconditions:** E3, E4 and E5 passed; accessibility audit has zero P0 defects; stimuli reviewed and signed off; protocol, consent text and data-handling rules finalized; G3 granted.
* **Design:** Within-subject Latin square over three topics (backpropagation, photosynthesis, circle) and three arms (A, B, C). Six sequences; each topic appears in each arm equally often across participants. Content, text and scripted clarification are authored and identical across arms. **No live model call and no audio** in the primary protocol, so the contrast is the figure and the reveal, not provider variance or the unreleased audio base. An optional secondary session with the Quiet audio lesson is deferred until the Explainer release decision.
* **Participants:** Adult learners with no prior working knowledge of backpropagation (pretest of three items per topic; exclude a pretest score of 80% or more for a topic). Recruitment, consent and incentives: owner decision O6; the repository has no participant, consent or retention procedure **[V\*]** (`recon_eval_and_specs.md` item 11).
* **Procedure per lesson:** pretest, lesson (self-paced, with the arm's display), scripted interruption task, immediate post-test, SUS and Paas. Delayed test at least 24 hours later. Think-aloud for the first three participants only, to find usability problems; their scores stay in the data but are flagged.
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
| H2 | Any P0 accessibility defect found before E0 stops E0 (section 3 of the acceptance spec). |
| H3 | A figure failure that blocks, hides or invalidates the lesson text, the Continue gate, Little Aven, narration or the stored transcript stops the rollout. The no-figure fallback must always work. |
| H4 | A stored plan that a model must regenerate on reload to display stops the design (ADR-3). |

**Provisional ceilings (owner confirms at O7):**

| Quantity | Ceiling | Source of the number |
| --- | --- | --- |
| Invalid-plan rate (E2, after at most one repair) | No failure in P2 and P5; P1 at most one failure | Decision rule on five prompts; no rate estimable |
| Figure plan generation latency (E2) | Each prompt <= 45 s wall clock; target median <= 15 s | Narration worst case runs for minutes under retries **[V\*]** (`recon_backend.md` Q2), so a hard deadline is needed; the numbers are provisional **[U]** |
| Added latency to lesson text or narration | 0 s in the Rungs 1 and 2 design (no producer runs in the lesson turn) | Design property **[P]** |
| Client time to step 1 | <= 200 ms p95 after the unit is visible (local, excluding chunk fetch) plus a measured chunk fetch time | Provisional **[U]** |
| Cost per figure plan | <= 2 completions, <= 1,500 output tokens each, <= 30% of the host lesson turn's tokens | Provisional **[U]**; compared with measured ledger values |
| Lazy chunk | A measured before/after `build:perf` report and first-open latency; any `/chat` budget failure blocks | **[U]** whether lazy chunks are counted |
| Accessibility | Zero P0; P1 defects listed with owners | See acceptance spec |

**Effect thresholds (provisional; owner confirms at O7):** the smallest effect worth building for is **0.4 SD** on the delayed transfer score for Claim 1 (B minus A) and for Claim 2 (C minus B), or **+15 percentage points** in resumption accuracy for Claim 2.

**Decision rules:**

| Outcome | Action |
| --- | --- |
| Pilot: B minus A point estimate < 0.3 SD, or B worse than A on transfer or resumption beyond 0.2 SD | **Stop. Do not build further.** Keep Rung 0. Do not continue merely because the renderer works. |
| Pilot: B minus A >= 0.4 SD (point estimate) and no usability blocker | Proceed to Phase L for Claim 1 (and to a live planner decision at gate O2 only after Phase L) |
| Pilot or Phase L: C does not exceed B by 0.4 SD on transfer **and** does not exceed B by 15 points on resumption, and neither is clearly worse | **Stop at Rung 1.** Ship B's static completed figure as the design; do not build the stepper further. |
| C exceeds B on either threshold and is not worse than B by more than 0.2 SD or 5 points on the other | Claim 2 supported at pilot level; run or confirm in Phase L before relying on it |
| Interruption task: C loses place, skips or repeats steps more often than B, or the figure marks a unit complete | Defect (H3 family); fix before any further use |

A pilot result is never reported as a demonstrated learning effect.

## 10. Threats to validity

* **Authored best case.** Authored content is better than a model's, so E0 overstates what a live planner will deliver. E2 and a later study address that.
* **Different topics, different difficulty.** Latin square and topic as a model term mitigate but a small n cannot separate topic from arm.
* **Carry-over and fatigue.** Three lessons in one sitting; delayed tests in a separate session. Order is a model term.
* **Rater bias.** Blind rating and kappa; the owner is unlikely to be blind to arm for the interruption log.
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
