# Goldfish Review Report

**Target:** `C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\design_draft_teaching_board_rung0_2.md` (full file, lines 1-367; FeatureRange 1-279, DetailedRange 280-367, boundary `## Detailed Implementation Plan` at line 280)

**Repository:** `C:\Users\Govin\Desktop\deeptutor\DeepTutor`, branch `teaching-environment`, HEAD `d29ff1789143e4d689b8fcfa301c5bba44b67a3b`.

**Mode:** REVIEW, six fresh Goldfish reviewers in parallel, no remediation between lenses, no file edited. **This report does not approve the design.** Six reviewers finishing is not an approval. Every reviewer's verdict on its own range was "does not meet the standard" or "not approvable as written".

**Raw reports (verbatim, one per reviewer):** `C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\goldfish_raw\teaching_board_rung0_2\<reviewer>.md`

Reviewer abbreviations used below: **Z** = egm-zoom-out, **C** = egm-comprehension, **D** = egm-design, **S** = egm-structural, **I** = egm-implementation-readiness, **B** = egm-codebase-details.

## Reviewer Status

| Reviewer | Range | Standard | Task id | Status |
| --- | --- | --- | --- | --- |
| `egm-zoom-out` | 1-367 | zoom-out-standard.md | ab1210f77c8833df0 | completed |
| `egm-comprehension` | 1-279 and 280-367 | none | a20c4e11c527d8848 | completed |
| `egm-design` | 1-279 | feature-spec-standard.md | a80450197d68fdbc2 | completed |
| `egm-structural` | 1-279 | feature-spec-standard.md | a686cfaab6a5b166e | completed |
| `egm-implementation-readiness` | 280-367 | implementation-readiness-standard.md | aaf3b517123289c63 | completed |
| `egm-codebase-details` | 280-367 | implementation-readiness-standard.md | a3e12867da99fc011 | completed |

No reviewer timed out or failed, so no retry was needed and none is `not run`.

Notes on process, stated so they can be weighed:
- Reviewers Z, C, D, S, I and B each report that the persona file `agents\egm-<name>.md` did not exist and that they read the equivalent legacy-named persona (`zoom_out.md`, `comprehension.md`, `design_critic.md`, `structural.md`, `implementation_readiness.md`, `codebase_details.md`). Persona wording was therefore the legacy file in every case.
- The reports reached the synthesizer as hand-back messages from the reviewer tasks, and were written verbatim to the raw folder with the indentation of the hand-back frame removed. Read receipts are at the end of each raw report.
- None of the six reviewers read the three recon files (`recon_backend.md`, `recon_frontend.md`, `recon_eval_and_specs.md`) or the research folder. Every code-based finding below is from the reviewers' own reading of the repository, not from the recon files. Reviewers could not open URLs, so no `[X]` web claim was checked.
- Reviewer coverage of supporting files differs: C did not read `traceability.md`; I read only parts of `owner_decisions.md`, `experiment_protocol.md`, `acceptance_spec.md` and did not read `interruption_walkthrough.md` or `traceability.md`; B read the protocol lines 1-60 and ADR-6 only; D, S and Z read all supporting files.

## Finding counts by severity

Severity shown is the highest any reviewer gave. Where reviewers rated the same finding differently, the split is preserved in the section "Disagreements between reviewers" and is not hidden by the single label.

| Severity | Count |
| --- | --- |
| Blocker | 3 (R01, R02, R03) |
| Major | 25 (R04 to R28) |
| Nit | 10 (R29 to R38) |
| Total consolidated findings | 38 |

Raw counts by reviewer (before deduplication): Z 8 Major, 5 Nit, 0 Blocker; C 0 Blocker, 11 Major, 4 Nit; D 0 Blocker, 11 Major (F1-F8, F10, F13, F14, F15), 2 Nit (F9, F11, F12 as nit group), plus notes F16-F19; S 0 Blocker, 12 Major, 5 Nit; I 2 Blocker, 9 Major plus 1 minor-to-major, 1 Nit group; B 2 Blocker, 10 Major, 4 Nit. Counts by reviewer are approximate where a reviewer merged items.

---

## Prioritized Findings (Blockers -> Major -> Nits)

### R01. No mechanism puts `lesson_figures` into a stored message; "validate on write" has no caller - Severity: Blocker (I) / Major (D, C, S, Z)
* **Reviewer Lens:** `egm-implementation-readiness` (F1, Blocker), `egm-design` (F1), `egm-comprehension` (F5), `egm-structural` (F8), `egm-zoom-out` (F1, F8). `egm-codebase-details` (F8) raises the seeding choice but not the circular id.
* **Affected Scope:** lines 35, 40, 142, 161, 196, 289-293, 330-341 (items 3, 19, 24); `acceptance_spec.md` SEC-5, SEC-7, section 4; `owner_decisions.md` O5.
* **Discrepancy Description:** The stored record carries `session_id`, `message_id` and `source_revision`. The `message_id` does not exist until the row is inserted, and the `lesson_units` metadata merge happens before insert. The plan names no production writer. The design defers any live planner and SEC-7 forbids an endpoint, so in slice S1 the only writer is a test seeder whose mechanism is "store or fixture-server level" with no file or function named. "Validate on write" is therefore a test-time property in S1, not a production gate. C found one existing unvalidated writer: `import_session` writes arbitrary `metadata`.
* **Evidence cited (reviewer read the code):**
  * `deeptutor/services/session/turns/executor.py:1184-1212` builds metadata before `store.add_message` (D, I).
  * `sqlite_store.py`: `metadata_json` appears only in INSERTs (about 2350, 2499) and SELECT; the only `UPDATE messages` statements touch `parent_message_id` (521, 2715); no method updates metadata after insert (D, C, I, Z).
  * `sqlite_store.py:2494-2510` `import_session` writes caller metadata (C).
  * `web/tests/e2e/fixtures/explainer-server.py:201-216` `seed_home` seeds settings only (D, I, S, Z, B).
  * `deeptutor/testing/turn_fixture.py:137,184` `tool_calls=None` (D, I, S, B).
  * `acceptance_spec.md` section 4: "in slice S1 the server runs only flag exposure and no figure code path" (Z, S).
* **Rationale & Recommendation:** Decide the attach path in the plan: either a test-only store helper that inserts a whole assistant message with `lesson_units` and `lesson_figures` together, or a narrow metadata-merge method. Drop `message_id` and `session_id` from the stored record or state who fills them (I, D). Describe write-time validation as "the seeding helper calls the validator", not as a production control. State that read-time validation is the real defence (C). Verified by reviewers in code: yes.

### R02. The "Ask about this" path is not designed and does not fit the Selection Tutor path it claims to reuse - Severity: Blocker (B, I) / Major (Z, S, D, C)
* **Reviewer Lens:** `egm-codebase-details` (F2, Blocker), `egm-implementation-readiness` (F2, Blocker), `egm-zoom-out` (F4), `egm-structural` (F5), `egm-design` (F3d), `egm-comprehension` (F4, F6).
* **Affected Scope:** line 88, CUJ 3, ADR-6 (lines 188-192), item 18 (lines 325-326), E4 case 3, E5, walkthrough section 4.
* **Discrepancy Description:** Item 18 says the attachment point "is decided during implementation". The existing path needs a DOM `Range` and sends a fixed action string. A figure element has no `Range`. The plan does not say: who owns the send, which callbacks carry it from `FigureView` through `LessonUnits`, `ChatMessageList` and `ChatWorkspace`, where the learner types the question (ADR-6 shows `<learner question>` and the walkthrough shows "What does this value mean?" with no input), what `selected_text` is, whether a figure-specific tab key is used (the existing key means every figure question in a unit shares a thread with ordinary selections of that passage), and how the coordinator epoch is bumped. Z adds that walkthrough B step 3 is true only if the Ask handler calls the observer's `begin()`. The busy-thread behaviour that the design marks `[U]` is readable in code.
* **Evidence cited:**
  * `SelectionLearningLayer.tsx:150-216`: `run` is a closure; sends `content: t(SELECTION_ACTION_REQUESTS[action])`; `prepareSelectionTutorTab` needs `viewerPanelRef` and `controller` (`SessionViewerPanel.tsx:834-866`, returns `unsupported` unless `explorations` and `grounded_exploration_anchors`) (B, I, S, Z).
  * `web/lib/selection-tutor.ts:22-31` `verifiedSelectionUnit(range, ...)` and `selectionTutorKey` at `:53-66`; `ChatWorkspace.tsx:1853` (B, I, C, S, Z).
  * `SelectionLearningLayer.tsx:184-186`: a streaming thread without a retention handler produces an error string and drops the send (S, Z).
  * `SelectionLearningLayer.tsx:254,277`: `begin(selection, "floating", ...)` is the only interrupt path (Z).
  * `_turn_runtime_shared.py:1195-1225, 1307-1371`: whitelist and grounding; `request_preparer.py:674-696`: with no `action`, the learner text stays the content (Z).
  * `ChatMessageList.tsx:721` `onExploreUnit(messageId, unit, text)` has no question parameter (D).
* **Rationale & Recommendation:** Write the Ask contract as a numbered call chain: files, functions, signatures, the new Range-free selection builder, the free-text input location, the exact `selected_text` rule, tab-key policy, disabled state when capabilities are off, and that `begin()` is called. Re-label ADR-6's reuse `[U]`, not `[V*]`. If this is too heavy for Rung 2, say so and offer the prefilled-composer alternative (Z). Replace the `[U]` busy-thread note with the observed behaviour (S). Verified in code by reviewers: yes.

### R03. `validate_lesson_figures(metadata, units)` cannot check `unit_hash` or `source_revision`; no synchronous hash is exported in the web - Severity: Blocker (B) / Major (I, same defect in part)
* **Reviewer Lens:** `egm-codebase-details` (F1, Blocker), `egm-implementation-readiness` (F4, Major, web side only). C notes the validator signature mismatch from the registry side (F8). No other reviewer raised the Python signature problem.
* **Affected Scope:** line 293 (item 3), items 7 and 12, SEC-5 ("validated every render").
* **Discrepancy Description:** A stored unit is `{id, start, end, kind}` only; the hash and `source_revision` depend on the message text, which the `units` argument does not carry. On the web, `sha256Hex` is module-private; the only exported sha256 is async and uses `crypto.subtle`, which needs a secure context. The `LessonUnits` memo is synchronous and the free-tier VM may serve plain http. `lesson-units.ts` is not in the file list.
* **Evidence cited:** `deeptutor/capabilities/lesson/units.py:225-245, 69-71, 74-75`; `deeptutor/services/session/turns/narration.py:100`; `web/lib/lesson-units.ts:79,126`; `web/lib/narration-audio.ts:3-7`; `web/features/chat/controllers/LittleAvenExplanation.ts:284` (B, I).
* **Rationale & Recommendation:** Give the real signature `validate_lesson_figures(metadata, message_content)` and say it recomputes units. For the web, list `web/lib/lesson-units.ts` as Modify to export a synchronous helper, or drop `source_revision` and bind on `unit_hash` (Z F9 also calls `source_revision` redundant). If an async path stays, state the insecure-context behaviour and which text is hashed (stored raw content, not the display-normalised text, per I).

---

### R04. The `lesson_units` copy-point claim is wrong and the file list omits files; live-streamed lessons will not show figures without a refetch - Severity: Major
* **Reviewer Lens:** `egm-design` (F2), `egm-comprehension` (F4), `egm-structural` (F6), `egm-zoom-out` (F5), `egm-implementation-readiness` (F3), `egm-codebase-details` (F3, F4).
* **Affected Scope:** line 125 (label `[V]`), line 145, items 12-14 (lines 313-316), CUJ 1.
* **Discrepancy Description:** The design says two copy points. Reviewers found the metadata path in more places, including both DONE-event paths (a figure attached after the turn cannot arrive in the DONE payload), reducer and type declarations, `ChatMessageList.tsx` prop chain, `ChatWorkspace.tsx`, and a second `<LessonUnits>` mount in `QuizFollowupTabBody.tsx`. `LessonUnitsProps` has no props for figure data, ids, flag, preference or an Ask callback, and item 12 names none. The `[V]` label on line 125 is wrong. B recommends dropping the `QuizFollowupContext.tsx` copy because nothing writes `lesson_figures` onto a tutor reply; other reviewers list it as a site that needs a decision (see Disagreement D4).
* **Evidence cited:** `ChatStateAdapter.tsx:357,489,1370-1384,2108-2110,2308-2323`; `QuizFollowupContext.tsx:65,204,495-502,852,976-977`; `ChatMessageList.tsx:182,712,954,2074,2151,2513`; `QuizFollowupTabBody.tsx:611-620`; `ChatWorkspace.tsx:374,418,1853,2861`; `LessonUnits.tsx:29-48`; `executor.py:1185-1189` (tutor reply stamping).
* **Rationale & Recommendation:** Correct the label and the count. Rewrite items 12-13 with each file, type, reducer and prop. State whether figures appear after the live DONE path or only after refetch or reload, and add that to CUJ 1 and E4. State whether the quiz follow-up surface shows or hides figures.

### R05. `LessonUnits` mount rules are unspecified - Severity: Major
* **Reviewer Lens:** `egm-design` (F3), `egm-comprehension` (F9), `egm-implementation-readiness` (F11), `egm-structural` (claim 9), `egm-zoom-out` (F10, Nit), `egm-codebase-details` (claim 9).
* **Affected Scope:** lines 100, 145, 313-314; CUJ 4, CUJ 5.
* **Discrepancy Description:** When units are not usable (streaming, think tags, invalid units, fallback status) `LessonUnits` renders `WholeMessage` and no per-unit DOM, so neither the figure nor the "Figure unavailable" note of CUJ 4 has a place to render. Units are provisional while streaming; the gating list omits `!streaming` and `!plan.provisional`. Per-unit DOM is keyed by ordinal (`u-${index}`) and reused on rebuild, so figure step state held in a child can leak to a regenerated unit. Messages with interleaved tool segments never mount units. The unit `div` handles arrow keys and Enter, so figure keys need `stopPropagation` or the existing target guard. Text selected inside the figure caption or text version sits inside a `data-unit-id` host, and the selection popover would offer to ask about it and the server would reject it (inferred by C). The mount placement (inside the unit div or as a sibling) is open.
* **Evidence cited:** `LessonUnits.tsx:58-70, 72-86, 88-145, 149-167, 196-222, 231-237`; `ChatMessageList.tsx:949-970, 1243-1260`; `_turn_runtime_shared.py:1307-1322`.
* **Rationale & Recommendation:** Add a numbered mount-rule list (flag, reader, settled, not provisional, valid units, record present, preference) with a key built from plan identity, a keyboard-event rule, a selection-exclusion rule and tests (flag off, no record, streaming, rebuild). Say that no figure and no note appear when units do not render.

### R06. ADR-2 "reuse the visualizer protocol" is nominal; the registry entry has no consumer and adds a user-visible surface - Severity: Major
* **Reviewer Lens:** `egm-design` (F8), `egm-comprehension` (F8), `egm-structural` (claim 11, Q4, F15), `egm-zoom-out` (F2), `egm-implementation-readiness` (F5), `egm-codebase-details` (F5).
* **Affected Scope:** ADR-2, lines 41, 65-66, 160-161, 196, 233-235, 294-295 (item 4), 335 (item 21); `owner_decisions.md` "settled by repository evidence".
* **Discrepancy Description:** The reused parts are the manifest class and a validator type `Callable[[str], tuple[bool, Any, str]]`, which takes a raw string and cannot carry the unit or row identity the design needs, so a second validator path exists regardless. Nothing in production calls the Python plugin in Rungs 1-2. The `[U]` about catalog exposure is answerable: `public_catalog()` does not filter on `agentic`, `/api/visualizers/list` returns it, `readiness.py` emits a `visualizer.figure_plan` row, and I adds that `VisualizeConfigPanel.tsx` builds the Render Mode select from every installed and enabled entry. Users can disable a core plugin and `registry.get` then returns None, with undefined effect on figures. The manifest needs a non-empty `prompt` for an entry no model sees, and the plan lists only `native_renderer` and `payload_kind`. The "add a manifest filter" branch touches shared protocol, registry and web catalog files and is not optional if the exposure is unwanted. Several reviewers conclude that ADR-2's own reversal condition (registry coupling costs more than a standalone module) is already met.
* **Evidence cited:** `protocol.py:23-85, 124, 136-143`; `registry.py:29-31, 59-70, 72-87, 125-131`; `builtin.py:279-314` (`manim_video` and `manim_image` precedent); `tool.py:91,114-134`; `routers/visualizers.py:39-45`; `readiness.py:541-580, 985-999`; `VisualizeConfigPanel.tsx:70-73,112-117`.
* **Rationale & Recommendation:** Adopt the standalone validator module (ADR-2's fallback) and skip `builtin.py` registration until a live producer exists (B, I, D, Z). If registration is kept, list the complete manifest fields, the catalog and UI filter files and tests, say that validation is by direct import and not `registry.get`, and state what disabling the plugin does. Resolve the `[U]` in the text. Reviewers disagree on how much the choice should go to the owner (see Disagreement D9).

### R07. S1 has no phasing or checkpoints; S2 and S3 are undefined - Severity: Major
* **Reviewer Lens:** `egm-codebase-details` (F9), `egm-implementation-readiness` (F9), `egm-comprehension` (F3).
* **Affected Scope:** line 282, items 1-27, `experiment_protocol.md` G1-G4.
* **Discrepancy Description:** S1 is one slice of about 27 items with no order and no buildable intermediate state. `[S2]` is defined but no item carries it, and `[S3]` is tagged on items 24 and 26 but not defined in the protocol. Line 4 says nothing is authorized while line 282 says S1 "marks the first authorized slice" (C).
* **Evidence cited:** the plan text itself (no code evidence needed).
* **Rationale & Recommendation:** Split S1 into ordered steps with an exit check for each (for example flag and contract; validator and fixtures; calculators, layout and text; `FigureView` unmounted; mount and prop chain; Ask wiring; e2e and spec). Define or remove S2 and S3, map S1-S3 onto G1-G3, and reconcile line 4 with line 282.

### R08. S1 builds model-hardening machinery before the experiment that decides whether it is worth building; the cheapest decisive alternatives are missing - Severity: Major
* **Reviewer Lens:** `egm-zoom-out` (F1, F12), `egm-structural` (F3), `egm-design` (F13).
* **Affected Scope:** line 35, Goals 2-3, items 1-6 and 19-21, protocol slice order E3, E4, E5, E2, E0; Alternatives A-H (lines 202-250).
* **Discrepancy Description:** Before E0, S1 builds a Python validator and schema, a registry plugin, a server flag with API and spec edits, a TS validator with parity fixture, 16 SEC rules aimed at model-written content, three calculators, a finite-difference verifier, layout, text generation and a stepper, for a producer that does not exist (no live planner until E0 passes). Alternatives A-H are all variants of the machinery. None asks whether Claims 1 and 2 could be tested with hand-authored static images per step, or client-only fixtures keyed by unit id with no server change, or an authored `svg` or Mermaid core visualizer with a reveal. Z and D suggest a browser-only S1 plus a seeding fixture, with the Python validator, registry entry, server flag and model-injection rules moved to S2. The client-side preference already works as a kill switch for E0.
* **Evidence cited:** `acceptance_spec.md` section 4; `sqlite_store._serialize_message` returns metadata unchanged (`sqlite_store.py:2794-2814`); `experiment_protocol.md:36` ("ceiling"). This is mostly reviewers' reading of the design's own plan, plus the code facts in R01.
* **Rationale & Recommendation:** Add alternatives for the cheaper variants and say explicitly why S1 backend work must precede E0, or give the owner a phased G1 that builds only the client renderer. Keep this as an owner choice: the design commits to the larger path without asking.

### R09. "Rung 0 is measured" overclaims: Arm A is not the shipped Explainer - Severity: Major
* **Reviewer Lens:** `egm-comprehension` (F2, Q1), `egm-structural` (F4, Q1), `egm-design` (F6, Q1), `egm-zoom-out` (F6, F7, Q1).
* **Affected Scope:** lines 20-21, 31, 35; `experiment_protocol.md` section 2 (line 36).
* **Discrepancy Description:** Arm A is an authored lesson in a fixture instance with no audio, no live model, no Quiet or Interactive mode and scripted clarification replies. It is stable and cheap but not the product baseline. The caveat that this is a "ceiling" under best-case authored content is in the protocol and not in the design body. A negative E0 result cannot speak to the owner's goal of drawing in step with speech, yet the pilot stop rule says "do not build further".
* **Evidence cited:** `experiment_protocol.md:36`; `loop.py:69-74` (the product Rung 0 switches on the concise-stretch prompt under Quiet or Interactive) (S).
* **Rationale & Recommendation:** Reword line 20 to "authored text baseline, not the shipped audio Explainer", state in the Overview that no result transfers to audio lessons, and carry the audio limit into the stop-rule wording. Reviewers' answer to challenge question 1 is in the question section below: all say convenient and not strong.

### R10. A-to-B contrast is not figure-only: arm content, information parity and authoring parity are undefined - Severity: Major
* **Reviewer Lens:** `egm-design` (F6, F18), `egm-comprehension` (F10, Q2), `egm-zoom-out` (F6), `egm-structural` (Q2).
* **Affected Scope:** line 35 ("A: no figure"), line 40; `experiment_protocol.md` sections 3-5 (lines 50, 79).
* **Discrepancy Description:** Line 35 says Arm A has "no figure". The protocol says Arm A has "Mermaid where the authored lesson uses them", so for photosynthesis the contrast may be "Mermaid versus typed figure". B and C add a code-generated text version with computed values; nothing says A's text carries the same numbers, so B minus A may measure extra content. The learner types the question in A and selects and clicks Ask in B and C, so "scripted clarification identical across arms" holds for the reply only. The same author writes the figure, the lesson and the transfer items, and no best-effort text-only control (worked example, step table) is defined. The scripted reply is authored, so tutor quality is not measured (S).
* **Evidence cited:** `experiment_protocol.md` lines 36, 50, 79, 233; inferred from the document text. No code evidence.
* **Rationale & Recommendation:** Fix Arm A's content rule per topic in advance (for example no diagram of any kind, with a separate exploratory Mermaid arm), give A the same numbers and relationships as the figure's text version, make the question modality identical, and define an equal-effort text control. State that the conclusion applies only to authored, audio-off lessons.

### R11. The Claim 2 resumption measure and the Ask question form assume a "step" that Arm B does not have; Arm C can read ahead - Severity: Major
* **Reviewer Lens:** `egm-design` (F5), `egm-comprehension` (F6), `egm-zoom-out` (F6.1, F6.4).
* **Affected Scope:** lines 21-22, 88, 188; ADR-6; protocol sections 5 and 9.
* **Discrepancy Description:** Resumption is "states or points to the next unseen step". In B the whole figure is visible, so nothing is unseen; in A there is no figure. The Claim 2 threshold (C minus B, +15 points on resumption) compares different objects and actions. The Ask form `Figure in <unit>, step <n> of <N>` is undefined in B. The full text version is available at any time in both B and C, so learners in C can read ahead, which removes the contrast the arm is meant to create and makes a null C-minus-B uninterpretable (Z). The pilot also promotes Claim 2 if C passes on transfer or resumption, a two-ways-to-pass rule (C).
* **Evidence cited:** `experiment_protocol.md` lines 79, 233 (design, comprehension); document text only.
* **Rationale & Recommendation:** Define resumption in terms that exist in all arms, or drop it from the Claim 2 stop rule and use transfer only. Define what step n means in B. Decide whether the text version is hidden until the learner reveals a step in C.

### R12. Statistical thresholds, stop rules and the "do not build further" conclusion are over-claimed - Severity: Major
* **Reviewer Lens:** `egm-design` (F7, F19), `egm-comprehension` (F10), `egm-zoom-out` (F7), `egm-structural` (Q2, Q7).
* **Affected Scope:** `experiment_protocol.md` sections 5, 6, 9; lines 21-22, 233-242.
* **Discrepancy Description:** At n=12 the standard error of d_z is about 0.30 (all four reviewers). The rule "point estimate below 0.3 SD, stop" stops a true d_z of 0.5 about one time in four, and the protocol itself says the pilot cannot confirm effects below about 0.8, yet attaches "Stop. Do not build further". No rule covers estimates between 0.3 and 0.4. Phase L is sized for d_z 0.5 while the smallest effect of interest is 0.4: power at 0.4 is about 0.67 at n=36 (D, Z), and D estimates about n=55 (D) or 49 to 59 (Z) is needed. "SD" is not defined as d or d_z. "Six sequences" is undefined; S states that three topics by three arms cannot balance both order and topic-to-arm pairing in six sequences, so topic and order are not separable at n=12. D adds that delayed tests for all topics fall in one window (interference) and each pretest is an exposure. Rater blinding is weak because figure arms are visible. Transfer items (4-6 per topic on a 0-2 rubric) are not examined for floor and ceiling or inter-rater reliability.
* **Evidence cited:** all power and error numbers are the reviewers' normal-approximation recomputation (inferred, not run). C recomputed the protocol's own sample-size table (n=12 for d_z 0.8, n=32 for 0.5, n=87 for 0.3, power 0.85 at n=36, 0.84 at n=42, and the 45% bound for 0 of 5) and found the table arithmetic correct.
* **Rationale & Recommendation:** Define the effect scale as d_z. Make the pilot report intervals and usability findings only, or use a CI-based futility rule. Re-size Phase L to the stated threshold or lower the threshold. Separate delayed tests by topic or session. State the sequence list. Say the pilot never supports "do not build further" on its own.

### R13. Plan limits contradict the flagship template - Severity: Major
* **Reviewer Lens:** `egm-design` (F4), `egm-structural` (F10), `egm-comprehension` (F7), `egm-codebase-details` (F6).
* **Affected Scope:** lines 163-181 (data-model table), line 176.
* **Discrepancy Description:** `mlp_backprop_v1` allows 4 layers by 6 nodes (24 nodes), a fully connected net of that size has 6x6x3 = 108 edges, and the hard cap is 48 edges. The "at most 4 newly revealed elements per step" soft limit has no definition of "element" (node, edge, label, group), and a natural forward-pass step reveals a whole layer plus its edges, so the validator would warn on the flagship scenario by construction. D adds that a relu finite-difference check can false-fail on a preset that lands on a kink, and that `circle_parts_v1` parameters, layout and calculator bounds are not stated; C notes preset counts and contents are not given (E3 asks for at least 24 cases, implying at least 6 presets and only `mse`). B notes the validator rule list (item 3) is shorter than the limits in the data model (16 KiB, 3 figures per message, 1 per unit, label 24, caption 140, node id regex, control and bidi characters, soft warning, unknown keys).
* **Evidence cited:** arithmetic on the document's own numbers (inferred); no code evidence except the swapped title limits in R29.
* **Rationale & Recommendation:** Re-derive the limits from the real presets, define "element" (S suggests a group such as a layer or edge bundle), state whether template-generated nodes and edges count, add a kink rule for relu, specify `circle_parts_v1`, and enumerate every validator rule with its reason code.

### R14. The "fixed template" lower rung is not fixed; the B-versus-templates framing is circular with E2 - Severity: Major
* **Reviewer Lens:** `egm-zoom-out` (F3), `egm-structural` (F9, Q3), `egm-design` (F17), `egm-comprehension` (F7, Q3).
* **Affected Scope:** lines 163-181, ADR-4, E2 prompts P1-P4, line 238.
* **Discrepancy Description:** `process_flow_v1` (and by Z's reading `circle_parts_v1`) carries model-supplied nodes, edges and `layer`, which is the flexible graph kind under another name; only `mlp_backprop_v1` is a true preset template. So ADR-4's statement that option B stays unbuilt unless E2 shows it valid cannot hold, because the node and edge validator and layered layout are built for `process_flow_v1` in S1. E2's P3 (flexible) and P4 (fixed template) compare nothing meaningful. The three templates map one-to-one to the three study scenarios, so E0 can show only that they work for those topics (C, S). Five E2 prompts cannot compare two kinds, so line 238's "E2 compares them" cannot be answered; the deferral rests on build cost, not evidence (D). Z and S say what templates cannot express: learner-chosen network shape or weights, branching or looping processes, geometry beyond circle parts, and more than the preset grid.
* **Evidence cited:** the design's own template table; ADR-4. No code evidence. Whether `layer` is a coordinate is disputed (see Disagreement D5).
* **Rationale & Recommendation:** State plainly that S1 builds one graph renderer plus one calculator template, rename the real axes ("calculator parameters from presets or from the model", "graph supplied by author or by model"), rework the E2 prompt matrix, and state that the deferral is on build cost.

### R15. The route-budget gate probably does not count the lazy chunk; the static and lazy split is undecided - Severity: Major
* **Reviewer Lens:** `egm-design` (F10), `egm-comprehension` (claim 12), `egm-structural` (F7, claim 12), `egm-zoom-out` (F11), `egm-implementation-readiness` (F10), `egm-codebase-details` (F12).
* **Affected Scope:** lines 66, 127, 261-262, 311-312, 359; `acceptance_spec.md` section 3 (lazy chunk gzip, "HTML-script delta <= 2 KB").
* **Discrepancy Description:** `route_budgets.mjs` sums only `<script src>` chunks found in the server HTML. A `next/dynamic` chunk, especially `ssr:false`, is probably not referenced there, so "any /chat budget failure blocks" can pass while the real download grows. The script also requests `/chat` against an unreachable backend, so no lesson message renders. Static imports (the TS validator, the hash, the `LessonUnits` edits, `lesson-figures.ts`) do count against a route budgeted at 1,020 KB that the design says is near its ceiling. Sizes are rounded to whole KB, so a 2 KB delta claim is not measurable with this script. The plan does not say which modules are lazy and which are eager.
* **Evidence cited:** `web/scripts/route_budgets.mjs:13-14, 82, 100-116, 152-158`. That a dynamic chunk is not counted is an inference by every reviewer; nobody ran a build.
* **Rationale & Recommendation:** Resolve the `[U]` as "probably not counted, confirm with one build". State the static and lazy module split, name an instrument for the lazy chunk's gzip size and first-open latency, and state what happens on a `perf:check` failure (raising a budget is an owner decision).

### R16. Chunk-failure and inert-record fallbacks promise text that the architecture cannot produce - Severity: Major
* **Reviewer Lens:** `egm-structural` (F7); related notes in `egm-zoom-out` (F10) and `egm-design` (F3a).
* **Affected Scope:** CUJ 4, CUJ 5, line 94, line 100; `acceptance_spec.md` failure row F6; walkthrough section 5.
* **Discrepancy Description:** A11Y-1 requires the text equivalent to contain every displayed number, and that text is built by `figure-text.ts` from the same render model as the calculators and layout, which sit in the lazy chunk. If the chunk fails, neither the numbers nor the text version can be produced. A record that failed validation or is stale for another unit has no trustworthy text to show, yet inert records are said to show "a text version if one can be shown".
* **Evidence cited:** document text and acceptance spec; evidence is the design's own text. Only one reviewer raised it.
* **Rationale & Recommendation:** Separate "invalid or stale record" (message text only, no figure text) from "valid plan, render failed" (static text from validated data). Decide where the text generator lives and count it against the `/chat` budget if it is in the main bundle.

### R17. Existing tests, contract sources and test infrastructure are missing from the file list - Severity: Major
* **Reviewer Lens:** `egm-implementation-readiness` (F6, F7), `egm-codebase-details` (F3, F7, F8), `egm-comprehension` (F4).
* **Affected Scope:** items 1, 2, 14, 15, 17, 21, 24; verification line 357.
* **Discrepancy Description:** `tests/services/config/test_runtime_settings.py:73-77` asserts the exact seven-key `lesson_experience` dict, so adding `figures` breaks it. `contracts:generate` reads only the committed `web/contracts/schema/openapi.json`, so regenerating `api.ts` after adding `figures` to `LessonExperienceFlags` does nothing until `openapi.json` is edited. The `ui-audit` Playwright project would pick up a new `*.audit.ts` and run it without the fixture backend; `e2e-fixture-stack.mjs:206` hardcodes two projects. `turn_fixture.py` `SCRIPTS` has only recursion lessons, so a backprop lesson needs an edit there. Item 17 names locale directories with no file (the audit reads `app.json`; strictness differs by language). Strings produced in `lib/figure-text.ts` are scanned by `i18n_audit` but the plan does not say whether they go through `t()`. `FigureView` needs the `.dt-svg-root` wrapper and CSS import for `svg-theme.css`. The verification command `pytest tests/visualizers tests/capabilities` skips `tests/services/config`, `tests/api` and `tests/services/session`. A11Y-10 needs a CI step that is not listed. C notes a web renderer-id type file and the `LessonCapabilities` type are not listed. I and B name spec files that were omitted (`spec/web/context.md`, `spec/web/components-quiz.md`, `spec/web/hooks.md`, `spec/backend/services/session-turns.md`, `spec/backend/api-contracts.md:88`, `spec/web/contracts.md:70`, and `spec/web/components-visualize.md` if a filter is added).
* **Evidence cited:** `test_runtime_settings.py:73-77`; `generate-contracts.mjs:15-27`; `web/contracts/schema/openapi.json:5666-5704, 10331`; `web/playwright.config.ts:22-32`; `e2e-fixture-stack.mjs:206`; `turn_fixture.py:58-79`; `i18n_audit.mjs:53-55, 94-100, 134-141, 177-196`; `svg-theme.css:11-96`.
* **Rationale & Recommendation:** Add each file with its edit, state how `openapi.json` is refreshed or delete item 15 and say the generated type is left unchanged (`session-api.ts` hand-maps the flags, so the step is harmless but wrong as written), widen the pytest scope, and list locale file names and key strings.

### R18. E0 delivery vehicle and seeding mechanism are not feasible as specified - Severity: Major
* **Reviewer Lens:** `egm-zoom-out` (F8), `egm-codebase-details` (F8), `egm-comprehension` (F10).
* **Affected Scope:** `experiment_protocol.md` E0 and Arm A; `owner_decisions.md` O5, O6; line 341; items 24 and 26.
* **Discrepancy Description:** `explainer-server.py` is opt-in, loopback-only test infrastructure that requires specific environment variables and `DEEPTUTOR_LESSON_INTERACTIVE=0`, registers only the recursion script, and refuses non-loopback binds. The fixture stack runs a Next dev server, which the design does not state and which affects the "200 ms p95" timing claim. The study harness is described as outside the repository, but how it sets each participant's `localStorage` preference, collects `dt:figure` events, and administers pre and delayed tests is not specified. Seeding needs the final stored text to compute `unit_id` and `unit_hash`, so it must happen after the turn stores the message or recompute the hash itself. The flag must be enabled in the fixture stack and the plan does not say how. E0 is not runnable at the end of S1.
* **Evidence cited:** `explainer-server.py:69-82, 97-101, 201-216`; `turn_fixture.py:89-103, 137, 184`; `e2e-fixture-stack.mjs:4-5`.
* **Rationale & Recommendation:** Pick one seeding path and name the script key, lesson text, the code computing `unit_id` and `unit_hash`, the flag env var and the Playwright project. Name the E0 hosting mechanism or mark it an open dependency of G3. State that E0 is not runnable at the end of S1.

### R19. The test plan is a list of categories, not cases - Severity: Major
* **Reviewer Lens:** `egm-codebase-details` (F10), `egm-implementation-readiness` (F12), `egm-comprehension` (F14), `egm-zoom-out` (F11).
* **Affected Scope:** items 19-23, lines 330-339 and 363.
* **Discrepancy Description:** Items name topics such as "fixture parity" and "hash mismatch inert" with no inputs, expected reason codes or expected numbers. Item 20 is Python only, so TypeScript tests need a generator that emits JSON, and none is named. E3's 12 corruptions omit classes the acceptance spec requires (source_revision mismatch, message identity mismatch, control and bidi characters, `__proto__` keys, URLs, forbidden coordinate fields). The plan does not map items to E3, E4, E5 cases of protocol G1. No test is planned for `LessonUnits` mount changes, `session-api.ts` or the capabilities response including `figures`. Item 25 lists "no change" as an item.
* **Evidence cited:** `experiment_protocol.md:131, 139-152` (12 corruptions, 12 E4 cases); `tsconfig.node-tests.json:20`, `run-node-tests.mjs` (naming convention is consistent).
* **Rationale & Recommendation:** Add a table of test id, input and expected reason code or value, name the generator that carries expected values to TS, and cover the missing corruption classes.

### R20. The `complete` display mode (Arm B) has no specified behaviour - Severity: Major
* **Reviewer Lens:** `egm-codebase-details` (F11).
* **Affected Scope:** items 11 and 16 (lines 311-312); the preference `off | complete | stepwise`.
* **Discrepancy Description:** The `FigureView` description covers the stepper only. The plan does not say whether `complete` shows all steps, step list or captions, highlight state, or whether Ask works. Arm B versus C is the Claim 2 contrast.
* **Evidence cited:** the plan text. One reviewer only; evidence is the design's own text.
* **Rationale & Recommendation:** Add one paragraph on the `complete` render path and its tests.

### R21. Core design values are missing, and two validators must agree without an exact algorithm - Severity: Major
* **Reviewer Lens:** `egm-implementation-readiness` (F8); related `egm-design` (F4e), `egm-structural` (F13).
* **Affected Scope:** items 7-10 (lines 303-310), line 174.
* **Discrepancy Description:** Not given: `mlp_backprop_v1` preset ids, sizes, weights, inputs and targets; `process_flow_v1` and `circle_parts_v1` contents and canonical step names; the loss definition (a 1/n mean and a 1/2 sum give different gradients); activation derivatives; the `{value:<id>}` placeholder catalogue; element-id `<kind>` values; the layout algorithm ("simple elbow routes"); text phrase frames; the digit rule ("identifier suffix"); the "short punctuation set". I adds that Python `re` has no `\p{L}` and `str.isalpha()` differs from JavaScript `\p{L}` on some scripts and marks, so the shared fixture can fail unless exact code-point rules are given, and that a shared wrong loss definition passes both the Python reference and the finite-difference check because finite differences test only consistency with the chosen loss.
* **Evidence cited:** the plan text; the Unicode parity point is I's inference, not run.
* **Rationale & Recommendation:** State the loss formula, presets, derivatives, placeholders, id kinds, layout algorithm, digit rule and charset in exact terms before implementation, and have the reference follow the stated loss.

### R22. Owner decisions are silently resolved in the body; gates and prerequisites are inconsistent - Severity: Major
* **Reviewer Lens:** `egm-structural` (F2, F11), `egm-comprehension` (F3, F11), `egm-zoom-out` (additional checks), `egm-design` (F16 note).
* **Affected Scope:** lines 4, 59-68, 61-63, 161, 188, 192, 199, 282; `owner_decisions.md` lines 8 and 12-19; protocol section 7.
* **Discrepancy Description:** `owner_decisions.md` line 8 says storage, protocol, data model and component-boundary choices go to the owner as up to three unranked options, yet storage in `metadata_json`, reuse of the visualizer protocol and "no target kind or checkpoint field" are labelled "settled by repository evidence (no owner gate)". The design calls R2-a "the default assumption", bakes it into CUJ 2, ADR-5, E4 and the walkthrough, and decides `complete` as the default preference (O4) while CUJ 1 assumes `stepwise`. The "Open Questions" list omits O1, O4, O5, O8, O9, O10 and O11. The prerequisites for G1 are listed as "G0; O1, O3" but S1 code also needs O4, O5 and O9, and E3 fixtures and E0 need O11. E3 needs `tests/visualizers/mlp_reference.py`, a new test file, despite "no model cost" wording. Line 4 says no implementation is authorized while line 282 says S1 "marks the first authorized slice". Z found the authorization boundaries consistent across files; the disagreement is recorded in section D10.
* **Evidence cited:** `owner_decisions.md` line 8 and lines 12-19 quoted by S and C; the design text.
* **Rationale & Recommendation:** Make storage and registry reuse owner gates with unranked options, or have the owner confirm in writing. Keep R2-a and the `complete` default labelled as fallbacks only. List every open O id in "Open Questions". Put the full prerequisite list for each gate in one table.

### R23. The design has no "Risks & Mitigations" section - Severity: Major
* **Reviewer Lens:** `egm-structural` (F1).
* **Affected Scope:** lines 254-262 (NFR block); `feature-spec-standard.md`.
* **Discrepancy Description:** The standard requires the spec to call out its own constraints, failure modes, security implications and scalability limits with mitigations. The NFR block is a one-line-per-topic summary pointing to `acceptance_spec.md`. The failure-mode table, residual risks and rollback table exist only in that supporting file. A reader of the design alone cannot see the top failure modes. No other reviewer flagged it as a standard gap; D said the range "meets the standard's headings" including an NFR summary (see Disagreement D11).
* **Evidence cited:** structural reviewer's template and standard comparison; no code.
* **Rationale & Recommendation:** Add a short Risks and Mitigations section listing 6-8 risks with mitigations and links (no learning effect, authored best case, lazy-chunk failure, stale record, audio-only gap, unreleased Explainer base, Ask-path rework, label injection into the tutor prompt).

### R24. Project vocabulary and labels are undefined in the body - Severity: Major
* **Reviewer Lens:** `egm-comprehension` (F1, F13).
* **Affected Scope:** lines 21-35, 82, 88, 100, 112-129, 282, 331.
* **Discrepancy Description:** Terms used without definition: "Little Aven", "Selection Tutor", "Quiet mode", "Interactive", "coordinator", "receipt rule", "unit", "unit_hash", "source_revision", "lu1", "narration", "the Next: marker", "I8", "Continue gate". E0-E5, G1-G4, O1-O12 and S01-S26 are used as hooks but not defined in the design. Nearly every sentence carries two or three evidence labels, which hurts a first reader.
* **Evidence cited:** comprehension reviewer's own paraphrase attempt (the paraphrase is kept verbatim in the raw report). Self-containment test: C could paraphrase every section but several parts "do not connect".
* **Rationale & Recommendation:** Add a short glossary table, one sentence per E-experiment, one sentence saying O-numbers live in `owner_decisions.md`, and keep evidence labels in tables rather than prose.

### R25. Interruption and replay specification gaps - Severity: Major
* **Reviewer Lens:** `egm-design` (F14, Q6), `egm-structural` (Q6, F16), `egm-zoom-out` (Q6), `egm-comprehension` (Q6).
* **Affected Scope:** lines 82, 88, 188, CUJ 2, CUJ 3; `interruption_walkthrough.md`.
* **Discrepancy Description:** All reviewers who walked the coordinator agree that the pointer is view state outside the coordinator, the coordinator ignores events when audio is off, and so no skipped, duplicated or falsely completed step arises from coordinator events. Gaps they found: (a) after `returnHome` the coordinator narrates the first non-completed unit, which may not be the unit whose figure the learner left, so the learner can see step 3 of one figure while hearing another unit, accepted as "not an error" with no test or E0 measure; (b) in an audio lesson the clip narrates the whole unit while the figure sits at step 1, listed as a failure mode with no mitigation, and E0 has no audio so this path is never exercised by a human; (c) the preference in `localStorage` has no cross-tab sync, and `sessionStorage` pointers are per tab, so two tabs diverge by design and this is not stated; (d) pointer state must not live in an ordinal-keyed child (see R05); (e) the busy Little Aven thread is `[U]` in the design but the code shows an error string and a dropped send; (f) after reload units restore as `uncertain` and resume at unit 0, so the figure pointer and audio position can disagree, acknowledged but not tested; (g) CUJ 3's promise to return to the same figure step is a state promise, not scroll or focus; (h) Z adds that Ask must call `begin()` or narration continues under the answer window (see R02).
* **Evidence cited:** `explanation.ts:205-335, 211-215, 227-236, 274-293, 314-315, 416-426, 464-472, 507-516`; `LessonUnits.tsx:152, 156, 191`; `SelectionLearningLayer.tsx:184-187`. Walkthrough claims were checked only against the coordinator, not run.
* **Rationale & Recommendation:** Add (a) and (b) to the E0 log analysis and a test for (d), state the two-tab and reload behaviour as accepted limits, and replace the busy-thread `[U]` with the observed behaviour. Reviewer coverage of this question is partial: I and B did not walk it.

### R26. Enforcement of several security, accessibility and cost IDs is a hope, not a mechanism - Severity: Major
* **Reviewer Lens:** `egm-design` (F15), `egm-structural` (Q8), `egm-comprehension` (F14, Q8), `egm-zoom-out` (Q8), `egm-implementation-readiness` (Q8), `egm-codebase-details` (Q8).
* **Affected Scope:** lines 258-262; `acceptance_spec.md` SEC-10, SEC-11, SEC-14, SEC-15, SEC-16, A11Y-4, A11Y-5, A11Y-6, A11Y-8, A11Y-10, section 3 cost rows.
* **Discrepancy Description:** SEC-10 and SEC-11 rely on a source-grep test and a lint rule that is itself `[U]` ("if enabled"); SVG uses `href` legitimately and a plan string can reach a React prop without matching a grep. SEC-14 (tutor prompt injection through labels) "reduces and does not remove" the risk and is not enforced until a live planner exists. A11Y-5 contrast automation "if tooling exists [U]"; A11Y-8 CJK check manual; A11Y-10 needs a CI step not planned (`--max-warnings 0` is not in `check:fast`); A11Y-4 and A11Y-5 refer to figure CSS that no file defines; A11Y-6 audio-only learners get no figure information (known gap). Cost: the browser path has no model calls so the cost section applies only to the scratch E2 script; "30% of lesson turn tokens" is provisional and unmeasured against a ledger that does not separate sources; the per-session and per-hour plan caps rely on "a counter in the producer when it exists" and are vacuous in S1; SEC-15 and SEC-16 are manual checklists. Mechanisms reviewers judged real: SEC-1 to SEC-6, SEC-9, SEC-13 (fixtures) and A11Y-1 to A11Y-4, A11Y-9 (component tests).
* **Evidence cited:** `acceptance_spec.md` entries; `package.json` scripts (`check:fast` contents); design text. No code evidence for the lint-rule claim.
* **Rationale & Recommendation:** Mark each ID as automated test, manual review or not enforced until a producer exists. Replace the grep test with a typed render model where plan strings reach only React text children plus a lint or type test. Keep the audio-only gap visible in the NFRs.

### R27. SEC-8 "byte limit before JSON parse on read" cannot hold as worded - Severity: Major
* **Reviewer Lens:** `egm-structural` (F12; outside its range, raised against the NFR summary at line 258).
* **Affected Scope:** line 258, `acceptance_spec.md` SEC-8.
* **Discrepancy Description:** The server already parses `metadata_json` and returns it as a JSON response, and the browser's `response.json()` parses it before any TS validator runs, so the check can only run on a re-serialized object or on the parsed structure. "A 5 MB blob costs no render time" is true for rendering, not for parsing.
* **Evidence cited:** `sqlite_store.py:2810` (`_json_loads`). Single reviewer; the web side is inferred.
* **Rationale & Recommendation:** Rewrite SEC-8: size is enforced at write and at the store boundary, and the read path bounds only render cost.

### R28. Traceability rows marked "Resolved in design" cite text that does not resolve them - Severity: Major
* **Reviewer Lens:** `egm-structural` (section 4); `egm-zoom-out` (additional checks, partly).
* **Affected Scope:** `traceability.md` rows S05, S07, S19, S20, S21, S24, S25, S12.
* **Discrepancy Description:** Counts add up (26 items, status counts cover S01-S25). Rows that do not hold: S19 relies on a busy-thread `[U]` that the code answers; S20 and S24 are marked resolved while asking reviewers to verify; S25's "limit of 4 newly revealed elements" is a warn-only `[H]` that conflicts with R13; S07's "can write only the key" has no write path in S1 (R01). Z adds that S05 and S21 depend on `[U]` items that the code answers (R06, R15) and that S12's PocketBase point is handled by fail-closed. Reviewers C, D, I and B did not cross-check traceability citations (C did not read the file; D read it and judged it internally consistent without re-verifying the source synthesis).
* **Evidence cited:** `traceability.md` against the design text. Z said it read the file once without cross-checking each citation.
* **Rationale & Recommendation:** Re-open the rows above, do not mark them resolved until the cited text resolves them, and mark S20 and S24 as awaiting review.

---

### R29. Title and alt_text limits are written in the wrong order at line 172 - Severity: Nit
* **Reviewer Lens:** `egm-design`, `egm-comprehension`, `egm-structural`, `egm-zoom-out`, `egm-implementation-readiness`, `egm-codebase-details` (all six).
* **Affected Scope:** line 172; `acceptance_spec.md` SEC-3 has it right.
* **Discrepancy Description:** The row reads "`alt_text`, `title` <= 160 and <= 2000". The code truncates `title[:160]` and `alt_text[:2000]` (and description at 1000). S and B add that `tool.py` truncates while the new validator must reject, that line 161 puts title and alt text in `envelope.presentation` while line 172 puts them in the plan payload, and line 174 says "figure payload <= 16 KiB" where ADR-3 and SEC-8 say 16 KiB per item including envelope and provenance.
* **Evidence cited:** `tool.py:124-128` (verified by all).
* **Rationale & Recommendation:** Reorder the row, state reject-not-truncate, and align the 16 KiB scope.

### R30. Alternative B's main objection is overstated: a discard policy already exists elsewhere - Severity: Nit
* **Reviewer Lens:** `egm-design` (F9), `egm-structural` (claim 2), `egm-codebase-details` (claim 2), `egm-comprehension` (claim 2), `egm-zoom-out` (claim 2).
* **Affected Scope:** line 213, ADR alternatives.
* **Discrepancy Description:** `tool_round_output_policy` is defined in `visualizers/loop_capability.py:109`, `partner_group/capability.py:122` and `course_study/capability.py:422`; the lesson extension has none. The hook is a short function. The remaining B objections (unit ids unknown at call time, token competition, usage not separable) stand. B's refinement: the real risk is mounting `submit_visualization` in a lesson turn.
* **Evidence cited:** `agent_loop.py:750-762`; `loop_capability.py:22, 109-116`.
* **Rationale & Recommendation:** State that this objection is cheap to remove and keep the others. The design's "four files" estimate for option 1 does not mention the existing precedent (C).

### R31. "No duration or time events exist" (Alternative H, ADR-5, R2-c) is imprecise - Severity: Nit
* **Reviewer Lens:** `egm-design` (F11), `egm-structural` (F17), `egm-comprehension` (claim 7), `egm-zoom-out` (F11), `egm-codebase-details` (claim 7), `egm-implementation-readiness` (claim 7).
* **Affected Scope:** line 249.
* **Discrepancy Description:** The callback surface is start, end, error and stop only (`speech-playback.ts:7-11`), but the internal `SpeechAudio` interface carries `currentTime`, `duration`, `played` and `onseeking` (`speech-playback.ts:2-6`). An additive callback for R2-c is a small change. Rejecting H on learner-pacing grounds still stands.
* **Evidence cited:** `web/lib/speech-playback.ts:2-11`.
* **Rationale & Recommendation:** Say "the wrapper does not surface them".

### R32. Evidence labels are wrong or stale in several places - Severity: Nit
* **Reviewer Lens:** `egm-design` (F12), `egm-comprehension` (F13), `egm-structural` (F13, F15), `egm-codebase-details` (F16), `egm-zoom-out` (labels note).
* **Affected Scope:** lines 66, 82, 116, 125, 127, ADR-3.
* **Discrepancy Description:** Line 125 "two copy points" `[V]` is wrong (R04). Line 116 says unit ids are "content hashes", but the id is `{ordinal}-{first 8 hex}` and `unit_hash` is the 64-hex SHA-256. `[U]` items the code answers: catalog exposure (R06), older reader ignoring an unknown key (web adapters read only named keys, so `[V]` for web), lazy-chunk counting (R15), busy-thread behaviour (R02). `[V*]` items reviewers re-read and confirmed and could become `[V]`: `sessions.py:47-54`, `session-api.ts:32-37,44-58`, `LessonUnits.tsx:198-206`, `turn_fixture.py:137,184`, `config.md:240`, `runtime_settings.py:1415-1418,1550`, the checkpoint strictness, the 1,020 KB `/chat` budget. D flags that line 82 cites `explanation.ts:464-472` for completion which D did not re-read (S and C did and it held).
* **Evidence cited:** `units.py:74-75`, the other lines named.
* **Rationale & Recommendation:** Correct labels. Keep labels in tables rather than prose (C).

### R33. Template deviations from the EGM draft template - Severity: Nit
* **Reviewer Lens:** `egm-structural` (F14).
* **Affected Scope:** headings, line 4.
* **Discrepancy Description:** "Critical User Journeys" lacks "(CUJs)"; headings use "CUJ 1." instead of "CUJ 1:"; Given/When/Then format differs; "Additional Resources" and "Future Improvements" are H2 where the template uses H3 and there is no separator; status is a paragraph where the template allows Draft, Proposed, In Review or Approved; Future Improvements bullets omit "The idea:".
* **Evidence cited:** `skills/egm-draft/references/design_doc.md`.
* **Rationale & Recommendation:** Align with the template.

### R34. Small plan-text gaps - Severity: Nit
* **Reviewer Lens:** `egm-codebase-details` (F13, F14, F15), `egm-implementation-readiness` (F13).
* **Affected Scope:** item 1 (line 289), items 10 and 17, line 357, ADR-5 item 4.
* **Discrepancy Description:** The corrected docstring text for `runtime_settings.py:1548` is not given (it is wrong today and stays wrong after a default-false key; `config.md:240` is also stale). The language of the Ask question and step sentences (`figure-text.ts` in `lib/`) is unspecified (English fixed or `t()` keys). Verification notes cite "per memory" (a private source) for the venv path and a flaky full suite. The `sessionStorage` pointer key format, prefix and cleanup, and the file owning that code, are unspecified. Item 18 is written as a file entry but names no file.
* **Evidence cited:** `runtime_settings.py:44-52, 1548`; `i18n_audit.mjs:53-55`.
* **Rationale & Recommendation:** Give the sentence, state the language rule, replace the private-memory notes with repository facts, and name the files.

### R35. Cross-reference and consistency slips - Severity: Nit
* **Reviewer Lens:** `egm-zoom-out` (F11), `egm-comprehension` (F12), `egm-structural` (F13).
* **Affected Scope:** `experiment_protocol.md` lines 86 and 217; acceptance spec reason list and failure row F10; design lines 168-169, 181.
* **Discrepancy Description:** The protocol cites "section 3 of the acceptance spec" for accessibility but accessibility is section 2 and section 3 is cost. `store_unsupported` has no emitter (PocketBase already fails closed because `grounded_exploration_anchors` is false there, `sessions.py:66,107`). The `lesson.figure` server log line has no emitter in S1. Line 168 says `circle_parts_v1` "carries nodes" while line 169 limits nodes and edges to `process_flow_v1` and the graph kind; `circle_parts_v1` has a calculator (line 181) but no stated bounds. `provenance.prompt_version` and `model_binding`, a 23-code reason enum including `timeout` and `provider_error`, and server logging exist for a producer that does not exist (S, I).
* **Evidence cited:** `sessions.py:66, 107`; the documents named.
* **Rationale & Recommendation:** Fix the cross-references and remove fields and codes with no S1 consumer or mark them "for the live planner".

### R36. Runtime verifier is tautological; detail leaks into the architecture section; observability scope - Severity: Nit
* **Reviewer Lens:** `egm-zoom-out` (F12), `egm-comprehension` (F15), `egm-design` (F13 part).
* **Affected Scope:** lines 130-196, ten `dt:figure` event types, element-id scheme and tolerances.
* **Discrepancy Description:** Re-checking analytic against finite-difference gradients on every read tests reviewed calculators against themselves because numbers come from code and the text equivalent comes from the same data; keep the Python reference and the finite-difference check in E3 and drop `verify_failed` and `calc_failed` from the runtime path. Element-id scheme, tolerances (`h=1e-5`, `1e-6`, `1e-9`) and the 3-decimal formatter belong in implementation notes. The ten `dt:figure` event types and the harness are bounded and local but are product code that exists only for the study. Z: do not let a server-side consumer appear.
* **Evidence cited:** design text; no code evidence.
* **Rationale & Recommendation:** Move the detail to the plan and decide whether the runtime verifier stays (D recommends calculators and verifier wait until E2 supports model-chosen parameters).

### R37. Binding fields are redundant - Severity: Nit
* **Reviewer Lens:** `egm-zoom-out` (F9), `egm-design` (F16 note).
* **Affected Scope:** line 161, ADR-3.
* **Discrepancy Description:** `unit_id` already embeds the ordinal and 8 hex of the hash; message content does not change after insert, so `source_revision` is redundant with `unit_hash` plus `message_id`, and it forces a message-level sha256 in the browser on every render. `session_id` and `message_id` duplicate row identity. A full `envelope`, `provenance`, `session_id` and `message_id` per record is a "miniature artifact store" (D).
* **Evidence cited:** `units.py:69-75`.
* **Rationale & Recommendation:** Bind on `(message_id, unit_id, unit_hash)` and drop `source_revision`, or justify keeping it. See R03.

### R38. Existing assets under-used (GeoGebra) - Severity: Nit
* **Reviewer Lens:** `egm-zoom-out` (F13).
* **Affected Scope:** the circle lesson probe, E2 P4, photosynthesis arm design.
* **Discrepancy Description:** GeoGebra (bundled, non-default) and Mermaid already exist. The circle lesson builds a bespoke SVG template where GeoGebra could be the stimulus; whether Mermaid or the template suffices for photosynthesis is stated but not designed into the arms (see R10).
* **Evidence cited:** design text; not re-checked in code.
* **Rationale & Recommendation:** Note why GeoGebra is not used for the circle probe, or use it.

---

## Disagreements between reviewers

Both sides are preserved. Where a disagreement is one of severity, the finding stays listed once above with the highest rating and the split is recorded here.

**D1. Severity of R01 (no attach path).** I rates it Blocker, because a plan with no way to produce the record cannot be executed. D, C, S and Z each rate the same defect Major, treating it as a design gap to state rather than an execution block. B raises the seeding choice as Major (F8) and does not raise the circular `message_id`.

**D2. Severity of R02 (Ask path).** B and I rate it Blocker (zero-decision rule). Z, S, D and C rate it Major or as part of larger findings.

**D3. Severity of R03 (validator signature and `source_revision`).** B rates it Blocker; I rates the web-side hash problem Major (F4) and does not raise the Python signature. D, C, S and Z did not raise the Python signature problem; C notes the signature mismatch only on the registry side. This finding has one Blocker rating from a single reviewer and no second reviewer's corroboration on the Python side.

**D4. How many `lesson_units` copy points exist, and what the figure plan should do about them.** Claim 8 results: Z, C, D and I say did not hold; S says partly held; B says "held, but incomplete". They agree that more than two places carry the units. They differ on action: B (F4) recommends dropping the `QuizFollowupContext.tsx` copy from item 13 because nothing writes `lesson_figures` onto a Little Aven reply, and says the "third copy place" is a type and props chain, not a metadata copy; D (F2), Z (F5), S (F6) and I (F3) list the context's DONE and history paths as sites the plan must handle or decide about. Neither side checked whether a figure can ever appear in a quiz follow-up thread.

**D5. Is `layer` a coordinate?** Z (F3, F12) says `layer` (integer 0-7) is "a coordinate by another name" and that line 180 ("No plan field supplies a coordinate") is overstated because SEC-2 does not forbid it. D (F16), S (Q9), I (Q9), C (Q9) and B (Q9) each judged `layer` a layout hint or integer index, not a coordinate and not Claim 3 infrastructure. No reviewer found any Claim 3 infrastructure.

**D6. Statistical design: can six sequences balance order?** D says "Latin square handles order balance" and notes only fatigue. S says three topics by three arms in six sequences cannot balance both order and topic-to-arm pairing, so topic and order are not separable at n=12. C says "six sequences" is undefined and topic and order may be collinear. These are reconcilable only by the protocol stating its sequences, which none of the reviewers could do from the text.

**D7. Walkthrough B on audio-on Ask.** D and S say the walkthrough matches the coordinator and nothing needs editing. Z says walkthrough B step 3 (epoch bump, narration stops on Ask) is true only if the figure's Ask path calls the observer's `begin()`, which the design does not state. S (F16) and D (F14a) agree the return target can be a different unit than the figure the learner left. C said the interrupt and return code was not opened. No reviewer ran the scenario.

**D8. Whether the baseline is "stable".** All six who answered Q1 say convenient, not strong. D and S say "convenient, deterministic, reproducible" is a real internal-validity benefit; Z and C stress that it is a ceiling that cannot speak to audio lessons. The split is one of emphasis, not of conclusion.

**D9. Is registry reuse acceptable?** Z, B, I, D, S recommend the standalone module (ADR-2's own fallback). C says "a standalone module would be about the same size" and treats ADR-2 as a lightly coupled reuse, true but thin. D adds that if the registry is kept, call the validator directly. Z and C also say the choice is an owner decision that the design labels "settled"; S agrees. No reviewer argued that the registry route is better.

**D10. Are the authorization gates consistent?** Z and D report them consistent across files. C reports a contradiction between line 4 and line 282 plus an undefined S2 (R07, R22). S reports inconsistent prerequisites per gate (R22). I and B found nothing inconsistent in their range beyond S2/S3 being undefined. The reviewers looked at different sets of files; I did not read the walkthrough or traceability, so it could not check gates there.

**D11. Does the design meet the feature-spec standard's risk section?** D says the range meets the standard's headings (problem, goals, architecture, alternatives, NFR summary). S says the required "Risks & Mitigations" area is missing. Both read `feature-spec-standard.md`.

**D12. Is the pilot's disclaimer adequate?** D says "a pilot result is never reported as a demonstrated learning effect" is good practice and appropriately cautious. Z, S and C say the "Stop. Do not build further" rule over-reaches from a point estimate. Both are true; the sentences address different statements.

**D13. Does `source_revision` belong in the record?** B says the web cannot compute it synchronously and gives two options (export a sync hash or drop it); Z says it is redundant and should be dropped; I says export the synchronous hash and say which text is hashed. No reviewer argued that it is necessary.

---

## Claims re-checked in code

Verdict key: **held** = the design's statement matches the code the reviewer read; **did not hold**; **not checked** = reviewer did not read it; **partly** = held with stated limits. Reviewer letters as above.

| # | Claim | Z | C | D | S | I | B | Evidence cited |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Lesson turns own no tools; `augment_kwargs` is a no-op | held | held | held | held | held | held | `deeptutor/capabilities/lesson/loop.py:40` (`owned_tools = ()`), `:87-94` |
| 2 | Tool-round prose is published unless a discard policy exists; lesson has none | held | held | held | held | held (did not search for a policy hook; inferred from `loop.py`) | held | `agent_loop.py:750-762`; discard hook defined only in `visualizers/loop_capability.py:109`, `partner_group/capability.py:122`, `course_study/capability.py:422` (Z, S, D, C, B). Precedent makes the B objection cheaper than stated (R30) |
| 3 | Units stamped at insert from final text; cancel path computes separately; id format | held | held | held | held | held | held | `executor.py:1184-1204`, `:1390-1411`; `units.py:69-75` (`{ordinal}-{hash[:8]}`, not a pure content hash) |
| 4 | Metadata unchanged and untruncated; no other route drops it | partly (insert path 2346-2364 not re-read; web adapters checked for `lesson_units` only) | mostly held (websocket DONE size and PocketBase not checked) | held for the store (other serializers and adapters not checked) | held | held (web adapters beyond lesson keys not checked) | held for SQLite, mostly otherwise (PocketBase and every adapter not read) | `sqlite_store.py:2794-2814`; `event_preview.py:14-15`; `provider_response_state.py:21,111-118` (only `provider_response_state` and `model_turn` are redacted) |
| 5 | Selection Tutor whitelist and grounding; tutor turns tool-free | held (tool-free verified at `request_preparer.py:181-192`) | held | held (lesson loop inactive on tutor turns, `loop.py:42-55`) | held (`request_preparer.py` tool-free not checked) | held (tool-free not re-checked) | held (tool-free not re-checked) | `_turn_runtime_shared.py:1195-1225, 1307-1371` |
| 6 | Coordinator disabled with audio off; target kinds; interrupt and return; completion rule; nothing needs editing | held for kinds, gate and interrupt; completion rule `:464-472` not read | partly (gate and completion read; `explanation-types.ts` and interrupt code not opened) | held (completion `:464-472` not read) | held (all read) | held (target kinds and interrupt not re-walked) | partly (target kinds and interrupt not re-read) | `explanation.ts:205-335, 211-215, 274-293, 314-315, 416-426, 464-472`; `explanation-types.ts:6-13` |
| 7 | Speech playback exposes only start, end, error, stop | held for callbacks (underlying object has `duration`) | held (same note) | held (same note) | held with qualification | held | held | `web/lib/speech-playback.ts:2-11` |
| 8 | Two places copy `lesson_units`; a third place may exist | did not hold | did not hold | did not hold | partly held | did not hold | held, but incomplete | See R04. Sites: `ChatStateAdapter.tsx:357,489,1370-1384,2108,2308-2323`; `QuizFollowupContext.tsx:65,204,495-502,852,976`; `ChatMessageList.tsx:182,712,954`; `QuizFollowupTabBody.tsx:611-620`; `ChatWorkspace.tsx:1853` |
| 9 | `LessonUnits` mount point, error boundary, behaviour when units do not render | held with caveat | held with gaps | partly held | held (with the no-host gap) | held with gaps | held (no-render case unspecified) | `LessonUnits.tsx:72-86, 97-114, 145, 152, 198-206, 231-237`; `ChatMessageList.tsx:1243-1260` (D: only when `lessonReader` and text block equals whole message) |
| 10 | Flag defaults and stale documentation | held | held | held | held | held | held | `runtime_settings.py:44-52` (seven keys all True), `:1548` docstring stale, `:954-966` env tuple, `:1415-1418, 1550`; `sessions.py:47-54` (all False, fixed model); `session-api.ts:32-37, 44-58`; `spec/backend/services/config.md:240`; `test_runtime_settings.py:73-77` breaks (I) |
| 11 | Visualizer protocol and registry; core non-agentic entry registrable; what the catalog exposes | held with correction | partly held | held with caveats | held | held for registrability, not as the design implies for exposure | held with caveats | `protocol.py:23-85, 124`; `registry.py:62-87, 72-80`; `builtin.py:279-314` precedent; `routers/visualizers.py:39-45`; `readiness.py:541-580, 985-999`; `VisualizeConfigPanel.tsx:70-73` (I). Registrable and listed in the public catalog; users can disable it |
| 12 | Route budget script: does a `next/dynamic` chunk count? | mechanism verified; effect inferred | held (inferred probably not counted) | mechanism verified; effect inferred | answered (V + I) | partly resolved | mechanism verified; effect inferred | `route_budgets.mjs:13-14, 82, 100-116, 152-158`. No reviewer built; "probably not counted" is inference |
| 13 | Checkpoint strictness and silent read failure | held | held | strictness held; silent read failure not checked (`learning_mode.py` not read) | held | held | held | `learning_experience.py:24, 37-38, 117-129`; `learning_mode.py:69-76` (returns None on validation error) |
| 14 | E2E fixture stack capabilities (canned lesson, seeding, tool results) | held for turn fixture and explainer-server; `e2e-fixture-stack.mjs` grep only | partly held | partly checked | partly checked (canned tool-result beyond this not checked) | held | held | `turn_fixture.py:58-79, 89-103, 137, 184`; `explainer-server.py:69-82, 97-101, 201-216`. Consensus: scripted model streams text only, fixture cannot seed message metadata, scripts are recursion only |
| 15 | Unit-test and layering gates the plan names | held in part | partly held | partly checked (`.importlinter`, `i18n_audit.mjs`, scripts not read) | partly checked (`i18n_audit.mjs` not read; `--max-warnings 0` not in `check:fast`) | mostly held | held | `web/.dependency-cruiser.cjs` (lib may not import components); `.importlinter` has no rule on `visualizers`; `package.json:12-27` scripts exist; `i18n_audit.mjs:53-55, 94-100, 134-141` scans `lib/`; Playwright and `generate-contracts.mjs` gaps (R17) |

**Claims that did not hold or need correction** (as the reviewers read them): claim 8 (two copy points; did not hold for Z, C, D, I; partly for S; held-but-incomplete for B). Claim 11 holds mechanically but the design's implied exposure ("what the catalog exposes") is wrong: the catalog, the readiness row and the Render Mode UI list a non-agentic core entry. Claim 12: no reviewer built the app, so "a dynamic chunk is not counted" is inference. No reviewer found claims 1, 2, 3, 5, 10 or 13 to be wrong. Claim 4's "no other route drops metadata" was not exhaustively checked by anyone (PocketBase, websocket DONE and all web adapters not read).

Not checked by any reviewer: `explanation-types.ts` fully (S read it, others did not), the websocket DONE serializer, PocketBase, `request_preparer.py` outside Z and B partially, `.importlinter` beyond grep for most, `scripts/check_architecture.py` beyond head, all `[X]` web evidence, and the recon files.

---

## Owner challenge questions

For each question: each reviewer's answer, and any split. "Not answered" means the reviewer said the question was outside its lens.

**Q1. Is the baseline stable?**
- Z: stable and convenient, not strong. It removes the Explainer's release gate and provider variance, and also the speech-coupled teaching that motivates figures. E0 estimates a ceiling for authored, silent, learner-paced figures and says nothing about the audio Explainer. No best-effort text-only control exists.
- C: stable but not the product. It tells nothing about the shipped Explainer, live generation, real tutor answers or the audio-off Home default with an unscripted tutor. The ceiling caveat is in the protocol only.
- D: convenient more than stable; reproducible; excludes audio, live-model variance, real lesson text and mastery context.
- S: convenient, not stable; deterministic and cheap; not the shipped Rung 0; cannot say whether a figure helps the audio Explainer or learners who will not read.
- I, B: not answered.
- Split: none on the conclusion; see Disagreement D8.

**Q2. Does the comparison isolate each rung?**
- Z: not yet. A to B confounded by the added text version and authoring parity. B to C confounded because the text version lets learners read ahead and resumption is undefined in B and A. Topic, order and carry-over controlled only by a Latin square at n=12 to 42.
- C: A to B is not figure-only (text version and computed numbers appear only in B, C). B to C is isolated on reveal. Topic and order not shown separable. Carry-over and interference across three delayed tests. Resumption meaningless in B.
- D: A to B not cleanly (topic per arm, Mermaid ambiguity, typed versus clicked question). B to C isolates the stepper only if the text version is identical (it is); resumption does not apply in B so transfer is the only clean measure. "Latin square handles order balance".
- S: A to B isolates representation but confounds information unless A carries the same values; six sequences cannot balance order and topic-to-arm pairing; B to C clean on visible reveal but stepping changes time on task; scripted clarification is authored, not a tutor answer.
- I, B: not answered.
- Split: D versus S on whether order is balanced (Disagreement D6).

**Q3. Is the fixed-template lower rung sufficient?**
- Z: sensible scope but not fixed; two of three templates are graph renderers; cannot express learner-chosen networks, branching or looping processes, geometry beyond circle parts; deferral defensible, the way it is built is not.
- C: templates map one-to-one to the study scenarios, so the study cannot show sufficiency; flexible kind can express any graph-shaped topic; deferral defensible on build cost; E2 on two prompts cannot establish sufficiency either.
- D: enough for the three authored scenarios, which is all Rungs 1-2 need; tells nothing about model-chosen figures; the line-238 justification cannot be answered by E2; say the deferral rests on build cost.
- S: template set built from the test scenarios so it will pass its own test; `process_flow_v1` already is a flexible graph; deferral justified for Rung 1 but not tested.
- I, B: not answered.
- Split: none on conclusion. Z says the design builds the generic path anyway; D says the templates suffice for Rungs 1-2.

**Q4. Does it reuse existing visualization machinery, or introduce a second protocol?**
- All six answered. None found a second protocol. All say the reuse is thin or nominal: only the manifest class and envelope shape, a validator signature that does not fit, no S1 consumer, and a catalog and settings exposure that the design has not accounted for (R06). Z, D, S, B, I recommend the standalone module (ADR-2's fallback); C says it would be about the same size.
- Split: only on how strongly (Disagreement D9).

**Q5. Does it introduce unnecessary agents, state or persistence?**
- Z: no agents, tables, turn types or checkpoint changes. The extras are the dual-language validators, schema, parity fixture, server flag and runtime verifier, all for a producer that does not exist.
- C: beyond the plan record, validator, calculators, layout, component and preference, `sessionStorage`, `localStorage`, the `dt:figure` event bus and the harness; all small and local; no new agent, table, endpoint or turn type.
- D: persistence is one metadata key (fine); the excess is code surface; a miniature artifact store in each record.
- S: no agent; extras are provenance fields, a 23-code reason enum, server logging with no code path, a registry entry nothing reads, optional sessionStorage, redundant ids.
- I: no agent, executor or table; fields with no S1 consumer are `provenance.prompt_version`, `model_binding` and the registered plugin.
- B: no new agent, table or checkpoint field; could drop the registry plugin and the `QuizFollowupContext` copy; the preference doubles as the study arm switch and a participant can change it unless the harness locks it (inferred).
- Split: none.

**Q6. Are interruption and replay correctly specified?**
- Z: principle holds (pointer is view state, coordinator disabled when audio off); walkthrough B step 3 depends on an undesigned Ask path (`begin()`); two tabs diverge by design and are not discussed; busy-thread is `[U]` while code drops the send with an error string.
- C: partly answered; pointer rule sound by construction; two tabs and busy thread not covered.
- D: coordinator events cannot skip or falsely complete steps; gaps (a) to (e) in R25.
- S: audio-off walkthrough coherent; audio-on matches coordinator code; not specified: Ask with no Range, two tabs, reload (pointer and audio can disagree), E0 never exercises the audio-return path; narrow-screen overlay tested at 320 and 768 px.
- I: partial, code path only. B: not answered.
- Split: D7.

**Q7. Can the educational evaluation support its conclusions?**
- Z, C, D, S: no at the stated sizes and thresholds (R12). Over-claimed: the pilot futility stop and "do not build further", the two ways to pass Claim 2, the 0.4 SD threshold against Phase L sized for 0.5. The E2 five-prompt cap and the zero-failures bound (below about 45%) are honestly framed (all four). Under-specified: sequences, d versus d_z, rater plan for resumption, scoring of 4-6 items on a 0-2 rubric, rater blinding. I and B: not answered.
- Split: D calls the pilot disclaimer good practice (Disagreement D12).

**Q8. Are security, accessibility and cost controls enforceable?**
- Z, D, S, C, I, B (in part): structural controls are enforced (React-built SVG, no URL fields, fixtures, component tests). Weak: SEC-10/11 grep and lint `[U]`, SEC-14, SEC-15/16 manual, A11Y-5 and A11Y-8 manual or `[U]`, A11Y-10 CI step not planned, A11Y-6 audio-only gap, cost rows provisional, per-hour plan caps vacuous in S1, SEC-5 write validation has no S1 caller, route-budget 2 KB limit has no instrument (R26, R15, R01).
- Split: none.

**Q9. Is Excalidraw or Claim 3 infrastructure being smuggled in?**
- All six: no operation log, executor, board target, revision counter, canvas dependency or freehand requirement found. Near-misses named: `layer` integer (Z calls it a coordinate by another name, the others do not; D5), `source_revision` (a content hash, not a board counter), local `dt:figure` events (an event log, harness-only; Z: do not let a server consumer appear), the per-record envelope and provenance (D: a miniature artifact store). None of the reviewers found the deferred Generative UI investigation relied on.

---

## Findings whose evidence is only the recon files or the design's own text

These cannot be treated as confirmed against code. No reviewer read the recon files, so "recon-only" evidence does not occur; what follows is evidence that rests only on the design and its supporting documents, on reviewers' inference, or on arithmetic that no one ran.

* **R08** (S1 builds machinery before E0; cheaper alternatives missing) rests on the design's own plan and protocol order, plus code facts that establish only that no writer exists (R01). Whether the cheaper alternatives would test Claims 1 and 2 is judgement.
* **R09, R10, R11** (baseline overclaim, arm content, resumption in B, read-ahead) rest on the protocol and design text. No code is involved. They are readings of the documents, not measurements.
* **R12** (power, stop rule, sequences): normal-approximation arithmetic by the reviewers, no simulation. C recomputed the protocol's table and found it correct; the power-at-0.4 and false-stop figures (about 25% and 8%) are from D, Z, S and C independently but unrun. The design of "six sequences" could not be checked because it is not in the text.
* **R13** (limits): arithmetic on the document's own numbers (24 nodes, 108 edges versus a 48-edge cap, 4 elements per step). The relu kink point is D's inference.
* **R14** (templates not fixed): rests on the design's template table and ADR-4. Whether `circle_parts_v1` carries nodes is contradicted inside the design (lines 168-169), so the finding partly reflects an internal inconsistency.
* **R15** (lazy chunk not counted): the script was read, but no one built the app, so "probably not counted" is inference.
* **R16** (chunk-failure fallback): single reviewer, from the design and acceptance-spec text.
* **R19, R20, R21** (test cases, `complete` mode, missing values): readings of the plan; R21's Python `re` versus JavaScript `\p{L}` parity point is I's inference and was not run.
* **R22, R23, R24** (owner decisions, no Risks section, vocabulary): readings of the standard, `owner_decisions.md` and the document; R23 and R24 each come from one reviewer.
* **R25** (interruption): the coordinator code was read, but no reviewer ran either walkthrough scenario. Gaps (a), (b), (c), (f) are inferred from code reading.
* **R26** (enforcement): lint-rule and CI-step claims rest on the acceptance spec's own `[U]` markers and on what `check:fast` contains; the grep-test weakness is D's reasoning.
* **R27** (SEC-8 pre-parse): single reviewer; the web-side `response.json()` timing is inferred.
* **R28** (traceability): one reviewer's partial cross-check; Z read once without cross-checking each citation; D did not re-verify the source synthesis; C, I and B did not read the file.
* **R36 to R38**: design-text readings.
* **Web claims `[X]`** in the research files could not be checked by anyone.

Findings whose evidence includes direct code reading by two or more reviewers (stronger): R01, R02, R03 (B and I on the web hash), R04, R05, R06, R17, R18, R29, R30, R31.

## What this report does not establish

* It does not approve the design. Three reviewers' standards conclusions were failure ("fails the standard" for I; "does not meet the standard" for B; "not approvable as written" for Z), and the others found Major defects without a go decision.
* It has not been reconciled against the author's own view; the author reconciles it, and no remediation has been done.
* Findings are not weighted by how many reviewers agreed; the same defect often appears in the raw reports in several wordings.
* The count of 38 consolidated findings is the synthesizer's deduplication; the grouping and the Blocker versus Major placement of R01 to R03 follow the rule of listing the highest severity any reviewer gave.
