# Owner Decisions and Fallback Defaults

* **Author:** Claude (Sonnet 5.5)
* **Date:** 2026-11-05
* **Status:** Open. Nothing here is decided by the owner.
* **Design:** [design_draft_teaching_board_rung0_2.md](../design_draft_teaching_board_rung0_2.md). **ADR:** [adr_lesson_figures.md](adr_lesson_figures.md).

**How to read this file.** The EGM drafting rules say that where several answers are defensible (data model, storage, protocols, component boundaries) the owner chooses from up to three options, and the drafter does not rank, mark a default, or pick. This file follows that rule for the gates marked **OWNER GATE**: options are listed without ranking. The owner also asked for "recommended defaults" for unresolved decisions. The **Fallback default** line on each item is provided for that request. It is the safest reversible choice if no decision arrives, not a recommendation among the options and not an EGM selection. The owner can override any fallback.

**Labels.** **[V]** re-read by the author; **[V\*]** recon agent reading; **[P]** proposed; **[U]** unverified; **[H]** hypothesis.

## Decisions settled by repository evidence (no owner gate)

| Decision | Choice | Evidence | Reverse by |
| --- | --- | --- | --- |
| Storage of the figure plan | `messages.metadata_json.lesson_figures` | Metadata is returned unchanged and is not truncated **[V]** (`sqlite_store.py:2794-2814`); the event preview applies to events only **[V]** (`event_preview.py:14-15`); no migration is needed for a JSON key **[V\*]** | Copying records to a new store later is a data move with no format change |
| Target kind and checkpoint | None added | Checkpoint is strict with silent read failure **[V\*]** (`learning_mode.py:69-76`); the selection-tutor path carries the question **[V]/[V\*]** | A later typed path if E0 or E5 shows the text path fails |
| Rendering authority | Deterministic layout, code-computed numbers, React-built SVG | ADR-4; no coordinates or markup from the model | Not recommended to reverse |
| Reuse of the visualizer protocol | Plugin, manifest, validator and envelope; not the tool transport or viewer | ADR-2 | A standalone validator module if registry coupling costs too much |

## OWNER GATES

### O1. Confirm Rungs 0 to 2 with authored stimuli first, and approve G0

* **Question:** Approve the design, ADR and protocol as the basis for gate G1, after fresh review and reconciliation?
* **Options:** Approve as written; approve with named changes; do not approve.
* **Fallback default:** Do not start any implementation until G0 is given. The branch stays documentation-only.

### O2. Where a live figure planner runs (needed only after E0)

Not needed for E3, E4, E5, E2 or E0. Options, not ranked:

| Option | Mechanism | Cost | Fails when |
| --- | --- | --- | --- |
| 1. Tool in the lesson loop | Mount `submit_visualization` in the lesson extension; inject its context; add a prompt block; define a discard policy for tool-only rounds | Four backend files and a prompt. Smallest diff | Prose around the call enters the stored answer, units, `Next:` marker and narration source unless discarded **[V]** (`agent_loop.py:750-762`); unit ids unknown at call time **[V]**; the plan competes with prose in an 8000-token round **[V\*]**; if the call comes first, learners wait; usage is not separable (`source=chat`) **[V\*]**; failures not logged **[V\*]**; the full chat tool surface stays available **[V\*]** |
| 2. Derived execution turn like narration | New turn kind with its own lease, journal, cancellation and `TurnUsage` source | Large: request model, preparer, executor, lifecycle, app service, store exclusions, web client, contract regeneration **[V\*]** | The lease conflicts with a learner's next message until cancelled **[V\*]**; provider retries can run minutes **[V\*]**; PocketBase unsupported **[V\*]** |
| 3. Lease-free enrichment call | A client-started bounded completion after the message settles; a new narrow store method writes `lesson_figures` | Small router, module and store method; no turn type or contract change | No turn journal, no lease-based cancellation, no replay model; usage attributed by hand; PocketBase unsupported |

* **Fallback default:** Build no live planner. Keep authored fixtures only until E0 passes and the owner chooses.

### O3. Relation of figure steps to lesson units (needed before G1)

| Option | Mechanism | Fails when |
| --- | --- | --- |
| R2-a | One figure per unit; steps inside the unit are learner-paced; step 1 visible when the unit's clip starts | The learner never steps, so Claim 2 reduces to "figure available" |
| R2-b | One figure spans N consecutive units; step *i* appears when unit *i*'s clip starts | Lesson text is not one idea per unit; cross-unit state and reload break; needs cross-unit identity in the record |
| R2-c | One figure per unit; steps advance on timers from clip duration | Duration is not exposed today; seeks, rate changes and different recap or full scripts drift **[V\*]** |

* **Fallback default:** R2-a (smallest; keeps Claim 2 testable as "stepwise versus completed"). The design, E4 and E5 assume R2-a.

### O4. Default display preference when the flag is on

| Option | Effect |
| --- | --- |
| `stepwise` | Learners start at step 1 |
| `complete` | Learners see the whole figure |
| `off` | Learners opt in |

* **Fallback default:** `complete`, because Claim 1 is tested before Claim 2. The E0 harness sets the preference per participant regardless.

### O5. Fixture seeding mechanism for E0 and E4

| Option | Mechanism | Cost |
| --- | --- | --- |
| a | Extend `web/tests/e2e/fixtures/explainer-server.py` (already serves typed narration and silent TTS **[V\*]**) | Test-only code |
| b | A seeding helper under `deeptutor/testing/` | New test-support module |
| c | A test-only API route | Adds an endpoint, which conflicts with SEC-7, so not offered unless the owner waives SEC-7 |

* **Fallback default:** (a). Decide at G1 preparation; the scripted model streams text only and has no canned tool result **[V\*]** (`turn_fixture.py:137,184`), so seeding does not go through the model.

### O6. Study logistics (needed before G3)

Decisions required from the owner: who the participants are and how many; recruitment and incentives; consent text and approvals; who the two blind raters and the subject-matter reviewer are; retention; whether to fund Phase L; whether to run the optional Quiet audio session and with which voice provider. The repository has no participant, consent or retention procedure **[V\*]**.

| Participant option | Notes |
| --- | --- |
| Internal volunteers | Fast; likely not naive to the topic; risk of bias |
| Recruited adult learners | Closer to the target; needs consent and incentive handling |
| Paid panel | Largest n; cost and platform terms |

* **Fallback default:** Pilot of 12 adult learners with no working knowledge of backpropagation, screened by pretest; written consent; pseudonymous ids; no audio or screen recording; 90-day retention; no Phase L until the pilot passes the futility rule; no audio session until the Explainer's release decision.

### O7. Thresholds and quotas (needed before G2)

Provisional values in the protocol: effect of interest 0.4 SD on delayed transfer, or +15 percentage points in resumption; futility below 0.3 SD; at most 2 completions per plan; at most 1,500 output tokens each; 45 s deadline; plan cost at most 30% of the host lesson turn; invalid-plan decision rules on five prompts; client time to step 1 at most 200 ms p95; step render at most 50 ms p95. The Azure tokens-per-minute and requests-per-minute quotas are not stated in any readable file **[V\*]**; the owner supplies them.

* **Fallback default:** The provisional values as written; E2 stops on any 429 and records it.

### O8. Does the five-prompt cap count repair completions?

E2 allows one repair completion per prompt (validator failure text returned to the model). That can make up to ten provider calls from five prompts.

| Reading | Effect |
| --- | --- |
| Cap counts prompts | Up to 10 completions |
| Cap counts calls | Up to 5 completions; no repair; validity measured on the first attempt only |

* **Fallback default:** The cap counts prompts; at most five additional repair completions; stop early on repeated provider errors.

### O9. Interface strings in six languages

`i18n:check` needs keys in en, zh, de and pl, with coverage floors for fr and uk **[V\*]**.

| Option | Effect |
| --- | --- |
| Draft all six, owner reviews | Meets the check; review burden |
| English plus machine drafts for others, flagged | Meets the check; quality unknown |
| Owner supplies translations | Slowest; best control |

* **Fallback default:** Draft all six; flag zh, de, pl, fr, uk for native review before any learner-facing use.

### O10. Stale flag documentation

| Option | Effect |
| --- | --- |
| Fix `runtime_settings.py:1548` and `spec/backend/services/config.md:240` in the same change | Small, tied to the new flag |
| Separate documentation-only change first | Cleaner history; delays the flag |
| Leave as is | Misleads owners that every lesson flag defaults off |

* **Fallback default:** Fix in the same change. Historical `spec/egm` records stay unedited and are listed in the traceability file.

### O11. Authorship and sign-off of the stimulus content

Who writes the backpropagation, photosynthesis, circle and negative-control lessons and plans, and who signs off subject accuracy. A signed-off fixture is the only source of E0 content.

* **Fallback default:** The owner or a named subject-matter reviewer writes the content; a second reviewer checks it; sign-off is recorded next to each fixture file.

### O12. Cytoscape dead dependency

* **Fallback default:** Leave it; not counted as an asset; out of scope for this change **[V\*]**.

## Decisions the owner has already made (for the record)

Extend the same Explainer and coordinator; no second explanation owner. Rungs 0 to 2 only; Rung 3, a shared board and Excalidraw deferred until a specific learner-drawing requirement is evidenced. Azure gpt-4.1-mini only; free-tier objective. Backpropagation is the feasibility scenario; circle geometry is the sketch-need probe; photosynthesis tests a process diagram; a negative control is included. Branch `teaching-environment` from `explainer`. No commits made by the assistant.
