# Owner Decisions and Fallback Defaults (revision 2)

* **Author:** Claude (Sonnet 5.5)
* **Date:** 2026-11-05
* **Status:** Revision 2, after the six-reviewer review and the owner's "auto accept" with two overrides. Gates marked Open still need the owner.
* **Design:** [design_draft_teaching_board_rung0_2.md](../design_draft_teaching_board_rung0_2.md). **ADR:** [adr_lesson_figures.md](adr_lesson_figures.md). Revision 1: `spec/egm/teaching_board_rung0_2_v1_reviewed/`.

**How to read this file.** The EGM draft rules say that where several answers are defensible (data model, storage, protocols, component boundaries) the owner chooses from up to three options, and the drafter does not rank, mark a default, or pick. This file follows that rule: options are unranked. The owner also asked for "recommended defaults". Each **fallback default** is the safest reversible choice if no decision arrives; it is not a recommendation among the options and not an EGM selection. **Status** shows what the owner has already decided.

**Labels.** **[V]** re-read by the author; **[V\*]** read by an agent or reviewer; **[P]** proposed; **[U]** unverified; **[H]** hypothesis.

## What the owner has decided

| Decision | When |
| --- | --- |
| Extend the same Explainer and coordinator; no second explanation owner | 2026-11-04 |
| Rungs 0 to 2 only; Rung 3, shared board and Excalidraw deferred until a specific learner-drawing requirement is evidenced | 2026-11-04 |
| Azure gpt-4.1-mini only; free-tier objective | 2026-11-04 |
| Backpropagation is the feasibility scenario; circle geometry is the sketch-need probe; photosynthesis tests a process diagram; a negative control is included | 2026-11-05 |
| Branch `teaching-environment` from `explainer`; no commits made by the assistant | 2026-11-04 |
| **"Auto accept"** of the review's 38 fixes with the fallback defaults for O5, O15, O16 (the other fallbacks apply where marked below) | 2026-11-05 |
| **Override 1: "Ask about this" stays in Rung 2** as an ordinary contextual question carrying unit, step and element identity (the fallback to defer it is rejected) | 2026-11-05 |
| **Override 2: a server flag `lesson_experience.figures`, default off, respecting the existing release gates, is built** (the fallback of a client-only slice is rejected; this is **O13 option B**) | 2026-11-05 |

## OWNER GATES

### O1. Approve the design, ADR and protocol (G0) — Open

* **Options:** Approve as written; approve with named changes; do not approve.
* **Fallback default:** No implementation starts until G0 is given. The branch stays documentation-only. The revised design needs another fresh review first (the process below).

### O2. Where a live figure planner runs (needed only after E0) — Open

Not needed for E3, E4, E5, E2 or E0. Options, not ranked:

| Option | Mechanism | Cost | Fails when |
| --- | --- | --- | --- |
| 1. Tool in the lesson loop | Mount `submit_visualization` in the lesson extension; inject its context; add a prompt block; define a discard policy for tool-only rounds (a hook exists in three other capabilities **[V\*]**) | Several backend files and a prompt; registry entry or its own plugin work | Unit ids are unknown at call time **[V]**; the plan competes with prose in an 8000-token round **[V\*]**; waiting if called first; usage not separable (`source=chat`) **[V\*]**; failures not logged **[V\*]**; the full chat tool surface stays available **[V\*]** |
| 2. Derived execution turn like narration | New turn kind with its own lease, journal, cancellation and `TurnUsage` source | Large: request model, preparer, executor, lifecycle, app service, store exclusions, web client, contracts **[V\*]** | The lease conflicts with a learner's next message until cancelled **[V\*]**; provider retries run minutes **[V\*]**; PocketBase unsupported **[V\*]** |
| 3. Lease-free enrichment call | A client-started bounded completion after the message settles; a new narrow store method writes `lesson_figures` | Small router, module and store method; no turn type or contract change | No turn journal, no lease-based cancellation, no replay; usage attributed by hand; PocketBase unsupported |

* **Fallback default:** Build no live planner. Keep authored fixtures only until E0 passes and the owner chooses.

### O3. Relation of figure steps to lesson units (needed before G1) — Open (design assumes R2-a)

| Option | Mechanism | Fails when |
| --- | --- | --- |
| R2-a | One figure per unit; steps inside the unit are learner-paced; step 1 visible when the unit's clip starts | The learner never steps, so Claim 2 reduces to "figure available" |
| R2-b | One figure spans N consecutive units; step *i* appears when unit *i*'s clip starts | Lesson text is not one idea per unit; cross-unit state and reload break; needs cross-unit identity |
| R2-c | One figure per unit; steps advance on timers from clip duration | The wrapper surfaces no duration; seeks, rate changes and recap or full scripts drift **[U]** |

* **Fallback default:** R2-a. The design, E4 and the walkthrough assume it.

### O4. Default display preference when the flag is on — Fallback applied

| Option | Effect |
| --- | --- |
| `stepwise` | Learners start at step 1 |
| `complete` | Learners see the whole figure |
| `off` | Learners opt in |

* **Fallback default (applied):** `complete`, because Claim 1 is tested before Claim 2. The E0 launcher sets the preference per participant regardless.

### O5. Seeding and attach mechanism for E0 and E4 — Fallback applied (sharpened by review)

Facts: nothing updates `metadata_json` after insert; only INSERTs write it **[V]** (`sqlite_store.py:2350,2499`); the fixture server `seed_home` seeds settings only **[V\*]** (`explainer-server.py:201-216`); the scripted model streams text only **[V\*]** (`turn_fixture.py:137,184`). A valid path therefore inserts the whole assistant message (text, `lesson_units`, `lesson_figures`).

| Option | Cost |
| --- | --- |
| (a) Extend `explainer-server.py` to insert messages itself | Test-only code; duplicates the unit computation |
| (b) A helper in `deeptutor/testing/` that computes units with `lesson_units_metadata`, validates, and inserts through `store.add_message` | New test-support module; reused by the fixture server |
| (c) A test-only API route | Adds an endpoint; conflicts with SEC-7; not offered unless the owner waives it |

* **Fallback default (applied):** (b), with the fixture server calling it.

### O6. Study logistics (needed before G3) — Open

The owner decides: participants and how many; recruitment and incentives; consent text and approvals; the two blind raters and the subject-matter reviewer; test administration (paper or a form tool); the launcher's hosting; retention; whether to fund Phase L (n = 60); whether to run the optional Quiet audio session and with which voice provider. The repository has no participant, consent or retention procedure **[V\*]**.

| Participant option | Notes |
| --- | --- |
| Internal volunteers | Fast; likely not naive to the topic |
| Recruited adult learners | Closer to the target; needs consent and incentive handling |
| Paid panel | Largest n; cost and platform terms |

* **Fallback default:** Pilot of 12 adult learners with no working knowledge of backpropagation, screened by pretest; written consent; pseudonymous ids; no audio or screen recording; 90-day retention; no Phase L until the pilot's rule is met; no audio session until the Explainer's release decision.

### O7. Thresholds and quotas (needed before G2) — Open

Provisional values in the protocol: effect of interest 0.4 d_z on delayed transfer; at most 2 completions per plan; at most 1,500 output tokens each; 45 s deadline; plan cost at most 30% of the host lesson turn; invalid-plan decision rules on five prompts; client time to step 1 at most 200 ms p95; step render at most 50 ms p95. Azure tokens-per-minute and requests-per-minute quotas are not stated in any readable file **[V\*]**; the owner supplies them.

* **Fallback default:** The provisional values as written; E2 stops on any 429 and records it.

### O8. Does the five-prompt cap count repair completions? — Fallback

| Reading | Effect |
| --- | --- |
| Cap counts prompts | Up to 10 completions |
| Cap counts calls | Up to 5 completions; no repair; first-attempt validity only |

* **Fallback default:** The cap counts prompts; at most five additional repair completions; stop early on repeated provider errors.

### O9. Interface strings in six languages — Fallback applied

`i18n:check` needs keys in en, zh, de and pl, with coverage floors for fr and uk **[V\*]**. Step phrase frames also go through `t()`.

| Option | Effect |
| --- | --- |
| Draft all six, owner reviews | Meets the check; review burden |
| English plus machine drafts for others, flagged | Meets the check; quality unknown |
| Owner supplies translations | Slowest; best control |

* **Fallback default (applied):** Draft all six; flag zh, de, pl, fr, uk for native review before any learner-facing use.

### O10. Stale flag documentation — Fallback applied

| Option | Effect |
| --- | --- |
| Fix `runtime_settings.py:1548` and `spec/backend/services/config.md:240` in the same change | Small, tied to the new flag |
| Separate documentation-only change first | Cleaner history; delays the flag |
| Leave as is | Misleads owners that every lesson flag defaults off |

* **Fallback default (applied):** Fix in the same change. Historical `spec/egm` records stay unedited and are listed in the traceability file.

### O11. Authorship and sign-off of the stimulus content — Open

Who writes the backpropagation, photosynthesis, circle and negative-control lessons, plans and transfer items, and who signs off subject accuracy. A signed-off fixture is the only source of E0 content and of the E3 fixtures' lesson text.

* **Fallback default:** The owner or a named subject-matter reviewer writes the content; a second reviewer checks it, including that no transfer item is answerable only from the figure (information parity rule); sign-off is recorded beside each fixture.

### O12. Cytoscape dead dependency — Fallback

* **Fallback default:** Leave it; not counted as an asset; out of scope **[V\*]**.

### O13. First-slice scope — **Settled by the owner (option B)**

Client slice plus the server flag `lesson_experience.figures` (default off) plus a standalone Python validator and shared fixtures. **No registry entry**, no envelope. The flag's registration points, the OpenAPI refresh and the affected tests are in the design's file list.

### O14. How "Ask about this" works in Rung 2 — **Open** (Ask itself is settled)

The Ask contract is fixed in ADR-6 (select then Ask; question text form; unit anchor in whitelisted fields; `selected_text` from the unit's stored text; `begin()` interrupt; disabled while the thread streams or capabilities are off). Options for the mechanism, not ranked:

| Option | Mechanism | Fails when |
| --- | --- | --- |
| 1. Range-free selection builder | A new builder produces the `selection_tutor_context` without a `Range`; `FigureView` calls `prepareSelectionTutorTab` and `controller.sendMessage`; the learner types the question in a field in the figure; threading through `LessonUnits`, `ChatMessageList`, `ChatWorkspace` | Several files to thread; the busy rule (`SelectionLearningLayer.tsx:176-187` **[V]**); the unsupported-tab state |
| 2. Prefill a composer | `FigureView` places the structured question text in the Little Aven or main composer for the learner to edit and send | The main composer path (`dt:visualize-prompt`, `ChatWorkspace.tsx:755` **[V\*]**) leaves the lesson unit; the learner may delete the figure identity |

* **Fallback default:** Neither. Step S1.7 stays blocked and S1.1 to S1.6 proceed; E0 runs interruption task I1 only until Ask exists.

### O15. Information parity in Arm A — **Fallback applied through an authoring rule**

The owner's arm definitions are kept (A = the existing text, KaTeX and Mermaid lesson; B = A plus a static completed figure). Information parity is held by an authoring rule: every figure fact and number also appears in the lesson text of all arms (test T-P01), and the text version restates, not adds. Not applied: adding the text version to Arm A (option 2 of the review) or a fourth arm (option 3).

| Option | Effect |
| --- | --- |
| 1. Lesson text only, no parity rule | B minus A includes extra information |
| 2. Add the code-generated text version to Arm A | Changes the owner's Arm A definition |
| 3. Both A and A-plus as arms | Sample grows by a third |
| **Applied:** parity by authoring rule | Keeps the owner's definition; B minus A still includes the representation change in how facts are shown |

* If the owner prefers a literal option 2 or 3, say so; the protocol changes in sections 3 and 6.

### O16. Storage form — Fallback applied

| Storage option | Fails when |
| --- | --- |
| `messages.metadata_json.lesson_figures` | Branch or export copies drop it; PocketBase size limit unknown |
| A new table with an artifact read path | New DDL with no version table; larger |
| A fence in the lesson text | Splitter and narration effects unverified |

* **Fallback default (applied):** `metadata_json`. Re-read evidence: untruncated and unprojected **[V]** (`sqlite_store.py:2794-2814`).

## Process for what comes next

1. The owner answers O14 (and any open gate) or leaves the fallbacks.
2. The revised design is sent to **fresh** Goldfish reviewers again; a revision is not approved because the author accepted the findings.
3. Only then does G0 (owner approval) apply.
