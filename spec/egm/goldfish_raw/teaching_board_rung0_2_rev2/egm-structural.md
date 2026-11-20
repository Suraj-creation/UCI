<!-- Raw reviewer report. Reviewer: egm-structural. Task id (agentId): a80a75e65d0da322b. Status: completed (second launch; first launch died on a rate limit with no report). Saved verbatim from the SubagentHandback message. -->

egm-structural REVIEW of FeatureRange (lines 1-363) of design_draft_teaching_board_rung0_2.md. Standard: feature-spec-standard.md. Revision 2.

## Read receipt
Read in full:
- Persona `...\agents\structural.md`.
- Standard `...\resources\document_standards\feature-spec-standard.md`.
- EGM template `...\skills\egm-draft\references\design_doc.md`, which I used as the structure blueprint.
- The target, lines 1-555. I read the Detailed Implementation Plan only to check cross-references.
- `teaching_board_rung0_2\`: review_brief.md, adr_lesson_figures.md, owner_decisions.md, traceability.md, acceptance_spec.md, interruption_walkthrough.md, experiment_protocol.md.
- `goldfish_raw\teaching_board_rung0_2_review_report.md`: R01-R03 and R28 sections only, read after my own findings.
- `goldfish_review_report_teaching_board_rung0_2.md`: grep of the R-rows only.

Not read: the v1_reviewed folder, the recon files, the research folder, and the brainstorm records.

Code read, all at the repository root:
- `deeptutor/capabilities/lesson/loop.py` and `units.py`.
- `deeptutor/agents/loop/agent_loop.py` (738-772).
- `deeptutor/services/session/turns/executor.py` (1170-1219), `explorations.py` (44-185), `sqlite_store.py` (2310-2480 plus a grep), `_turn_runtime_shared.py` (1190-1229, 1295-1371), and a grep of `request_preparer.py`.
- `deeptutor/services/config/runtime_settings.py` (38-57, 954-966, 1547-1550), `deeptutor/api/routers/sessions.py` (44-108), and `deeptutor/visualizers` (registry, protocol, builtin, router grep).
- `web/lib/lesson-units.ts`, `selection-tutor.ts`, `speech-playback.ts` (1-30), `session-api.ts` (20-80), and `web/scripts/route_budgets.mjs`.
- `web/components/chat/home/LessonUnits.tsx` and `SelectionLearningLayer.tsx` (165-275).
- `web/features/chat/messages/ChatMessageList.tsx` (940-970, 1225-1270), `web/features/chat/components/ChatWorkspace.tsx` (1785-1885, plus greps), `web/features/chat/ChatStateAdapter.tsx` (1365-1395, 2085-2125, plus greps), and `explanation.ts` (308-320).

## Verdict
There are no Blockers. Required headings are present and the hierarchy is clean. The Alternatives Rule and Risks and Limits sections are satisfied.

There are 7 Majors, mostly zero-decision gaps and internal contradictions that revision 2 introduced or left behind. Two are Majors the owner overrides touch: Ask is not truly an open choice (F5), and S1.1-S1.6 are not cleanly independent of O14 (F4).

The three former Blockers are resolved on paper. R03 is fully verified. R01 and R02 resolve with gaps, listed under "Former Blockers".

## Structure audit (FeatureRange)
- **Hierarchy.** H1, then H2, then H3. Nothing is skipped. CUJs and Alternatives use H3, as the template does. Additional Resources and Future Improvements sit under Non-Functional Requirements as H3, which matches the template. This is not a defect.
- **Required content.** All five standard areas are present: Problem, Goals and Non-Goals, Technical Plan, Alternatives (11), and Risks (11 rows).
- **Links.** Every relative link in lines 7-9 resolves. I checked these files:
  - the brainstorm and its pre-review draft
  - the synthesis
  - both review reports
  - the seven supporting files
- No code and no URLs in the range.

## Findings

### F1. Appendix A does not meet the zero-decision rule for `mlp_backprop_v1` (Major)
Scope: lines 232-241 (rendering, layout, text); the appendix lines 380-416 are the evidence.

Gaps an engineer would have to decide:
- **Labels and ids.**
  - The appendix gives no node labels (x1, h1, y?), no element `<local>` names, and no edge or value element ids.
  - The label rule `^\p{L}{1,3}[0-9]{0,2}$` (line 375, SEC-4) forbids spaces. Yet CUJ 3 (line 142) and walkthrough steps 2-3 select an element called "output node". Either the label comes from a template (unstated) or the example is invalid.
- **Placeholder names.** The index base is not stated. "w1_{j}_{i}" could start at 0 or 1, and `{value:zh_1}` could be 0- or 1-based.
- **Charset rule against placeholders.**
  - The charset rule (line 374) rejects `{`, `}` and `_`. The placeholders `{value:zh_1}` contain all three.
  - Appendix A does not say the placeholder strip happens before the charset check. SEC-3 and SEC-4 do not either.
- **Step-to-group mapping.**
  - Canonical step names are fixed, but nothing maps a step such as `forward_hidden` to required reveal ids or highlights.
  - The group list has no group for the input values `x_i`. Line 399 says `x_i` comes from step `inputs`, but the groups are `inputs` (nodes), `values_hidden`, `values_output` and `values_edges`.
- **Soft limit.**
  - Line 373 says "1 to 4 groups per step as a soft limit". The same bullet says over-limit values are rejected.
  - Step `network` reveals nodes and edges. By the group list that is 5 groups: inputs, hidden_nodes, output_nodes, edges_l1, edges_l2. That exceeds the limit.
  - A soft limit has no stated consequence: warning, rejection, or reason code. This is the R13 contradiction, still open for the flagship template.
- **Layout.**
  - Line 413 does not say whether `y` is the box top or its centre.
  - The inter-column gap is 40 px (box edge to box edge), yet edge labels sit at edge midpoints. Weight and gradient labels are both drawn there, and three converging edges are likely to overlap them. No collision rule exists.

Recommendation: add a per-template element table (id, label source, group membership). State the order of checks (strip placeholders, then charset, then digit rule). Define "group" and say whether the limit is a reject or a warn. Fix the `network` step.

### F2. Mount rules and the seeding helper omit a precondition the code requires (Major)
Scope: Mount rules (line 246), CUJ 1 (line 129), Detailed Plan item 9 as cross-reference. Verified in code.

- `ChatWorkspace.tsx:418` sets `lessonReader = lessonReaderFlag && state.lessonMode === true`. `ChatMessageList.tsx:1243/1259` mounts `LessonUnits` only when `lessonReader` is true.
- `state.lessonMode` comes from `session.preferences?.lesson_mode === true` (`ChatStateAdapter.tsx:2792`).
- The mount rules and CUJ 1 never mention lesson mode. The helper (item 9) takes "a session id", so nothing says it creates or flags the session with `lesson_mode`.
- Tests in the repository store `turn_status: "completed"` beside `lesson_units`. The helper's contract does not say it sets that field.
- The production insert path uses `lesson_units_for_insert` (`explorations.py:44-69`: lesson mode or tutor, reader flag on). The helper calls `lesson_units_metadata` directly, so risk 10 ("seeding does not diverge from production") overstates parity.

Recommendation: add `lesson_mode` and `turn_status` to the helper contract and the mount rules. Reword risk 10.

### F3. "Figure text excluded from the selection popover" has no mechanism and no file (Major)
Scope: line 246; Detailed Plan items 21 and 23. Verified in code.

- The popover is created in `ChatWorkspace.handleMessagesSelection` (`ChatWorkspace.tsx:1788-1858`). It accepts any non-collapsed selection inside a `[data-chat-message-id]` element.
- `verifiedSelectionUnit` (`selection-tutor.ts:22-31`) resolves a unit from the nearest `[data-unit-id]` host. The figure sits inside that host, so figure captions would produce a prompt with an unit anchor.
- The server then rejects the question because the text is not in the stored message (`_turn_runtime_shared.py:1307-1371`).
- A search of `web/` finds no existing ignore marker or `user-select` rule.
- Item 23 cites `ChatWorkspace.tsx:1853` as the place to thread `lessonFigures`. That line is the selection code, not the `ChatMessageList` props site (`lessonReader={lessonReader}` is near line 2861).

Recommendation: name the mechanism (for example a `data-` attribute checked in `handleMessagesSelection`, or `user-select: none` with its accessibility cost). Add the file to the list. Correct the line reference. Add a test case (T-U09).

### F4. S1.1-S1.6 independence from O14 is stated inconsistently and not enforced (Major, owner override)
Scope: lines 120, 366; ADR-6 line 199; owner_decisions O14; plan items 20-21.

- **Step range.** ADR-6 line 199 says S1.1 to S1.5 do not depend on O14. The design (lines 120, 366), the protocol (G1) and owner_decisions say S1.1 to S1.6.
- **Ask in S1.4-S1.6.** FigureView is built in S1.4 with "Ask button (wired in S1.7)". Item 21 adds "the Ask callback after O14" to `LessonUnits` in S1.5. S1.6 runs the e2e journeys.
  - No text says the Ask control is hidden when no handler exists. A visible, unwired control in a learner-facing build would be a defect.
  - If it is hidden, A11Y-2 and A11Y-9 are "Auto" and list Ask, yet they cannot run before O14. They should carry a "Later (Ask)" class, as SEC-14 does.
- I did not find the design silently deferring Ask, dropping the flag, or choosing a mechanism in the step list. The issue is the unstated hide rule and the 5-versus-6 mismatch.

Recommendation: state "Ask renders only when an `onAsk` handler prop is supplied; none is supplied until S1.7." Fix ADR-6 to S1.6. Class the Ask parts of A11Y-2 and A11Y-9 as Later.

### F5. The "fixed" Ask contract already leans to O14 option 1 (Major, owner override)
Scope: lines 143, 260; ADR-6 contract items 2, 3, 5, 7; walkthrough A step 3.

- **Option 2 cannot meet the contract.**
  - The contract requires the learner to type in a field inside the figure (item 2). Option 2 as written places the text in a composer to edit.
  - It requires a unit anchor in the whitelisted Selection Tutor fields (item 3). A main-composer message carries no `selection_tutor_context`, so the anchor cannot be satisfied there (inferred from ADR-6's own description of the composer path).
  - CUJ 3 says "an ordinary Selection Tutor question is created by the Ask contract". That wording fixes the Selection Tutor path.
  - So O14 is not an open choice between two mechanisms that meet the same contract. Option 1 is built into the contract text.
- **Gaps in the contract itself, verified in `SelectionLearningLayer.tsx`:**
  - `begin()` returns an activation object. The existing path calls `activation.ready`, `.failed` and `.ownsView` (lines 171, 209, 201). The contract names only `begin()`.
  - `controller.sendMessage` can return `false` (line 205: "Open this passage in Little Aven or exit Quiet Mode…"). That is a third failure state beyond streaming-busy and capabilities-off.
  - The streaming drop applies only when no input-retention handler exists (line 184), not "a streaming thread" in general (design line 192).
  - The server clips `selected_text` at 4000 characters (`_turn_runtime_shared.py:308-312`), and the client slices at 12,000. A long unit used as `selected_text` would fail grounding. The contract should say "a bounded excerpt of the unit".
  - `selectionTutorKey` takes the selected text and unit id (`selection-tutor.ts:53-66`). Every element question on a unit with the same `selected_text` shares one thread. ADR-6 item 6 accepts this, but the cost is not stated: Ask is disabled for all elements while any one answer streams.

Recommendation: split the contract into mechanism-neutral requirements and option-specific details. Add the activation lifecycle and the `sendMessage` rejection state. Bound `selected_text`.

### F6. Inert-record behaviour is contradictory across files (R16 applied row not resolved) (Major)
Scope: CUJ 4 and 5 (lines 149, 155); Mount rules (line 246); F1/F5 in the acceptance spec; walkthrough lines 78 and 98.

| Source | What it says about an inert record |
| --- | --- |
| CUJ 4 (line 149) | Lesson text only, no figure text |
| F1 (acceptance) | Lesson text only, no figure and no figure text |
| Mount rules (line 246) | On `WholeMessage` fallback: no figure and no note |
| Walkthrough edge row (line 98) | "Text and a short note; no stepper; no Ask" |
| Walkthrough guarantees (line 78) | "Text version is also shown on the inert fallback when the unit text allows" |

- That is three incompatible outcomes (no note, a note, and a text version). The text generator is in the lazy chunk (acceptance section 3), and an inert record means no figure view exists to show a text version.
- When `validateLessonUnits` rejects, `LessonUnits` renders `WholeMessage` silently (`LessonUnits.tsx:101-105`). No `figure_inert` event or reason code is possible, because the figure code is never reached. The closed reason list has no code for "units unavailable". The E0 log cannot tell this from "no record".

Recommendation: pick one behaviour per case and propagate it. Add a unit-level reason, or state that this case is intentionally unlogged.

### F7. Cross-file mismatches (Major as a group; each item is individually Minor or Nit)
1. **Store boundary.** ADR-3 "Size" says limits are enforced "at the store boundary". The plan states "No change: … the store". The acceptance spec (SEC-8) says write (helper) plus a render guard. One of these is wrong.
2. **Rank range.** ADR-4 says the plan holds `layer` ranks 0 to 7. Appendix A has `rank` 0 to 5 for `process_flow_v1`, and the template assigns ranks 0 to 2 for mlp. There is no `layer` field. SEC-2 says "`layer` and `rank`".
3. **Pointer key.** Walkthrough rule 2 keys the pointer by `(session_id, message_id, unit_id, unit_hash, figure_id)`. ADR-5 and the design key it without `session_id`. The `sessionStorage` key also omits it.
4. **Protocol cross-reference.** Protocol section 5 (line 92) points to "acceptance_spec.md section 3" for the accessibility checklist. Accessibility is section 2. Protocol H2 correctly says section 2.
5. **Rollback case ids.** The rollback row "Explainer release decision changes" cites E4-9. Protocol E4-9 is "audio off: coordinator disabled; figure still works", which does not test release decoupling. The row for the kill switch cites E4-8, which only checks "no mount, no chunk request".
6. **Mount rules versus ADR-6.** Mount rules require `explorations` for Ask. ADR-6 item 7 also requires `grounded_exploration_anchors`. CUJ 1 lists `explorations` as a precondition for a plain figure.
7. **Gate prerequisites.** The Open Questions table and the G1 prerequisites row disagree on which gates are needed. G1 lists O3, O5, O9, O11. The table also marks O4, O10, O15 and O16 as needed before G1.

### F8. T-P01 parity test over-claims; the rule shapes arm A (Minor)
Scope: lines 232-234.

- The design says E3 confirms "each `{value:...}` number and each label relationship … appears in the lesson text". A test can match numbers as strings. A "label relationship" cannot be machine-checked, so that part is manual.
- Numbers are formatted at 3 decimals. Every intermediate value (zh, ah, zo, ao, L, do, gw2, dh, gw1, nw1, nw2, and the rest) must therefore appear in arm A's lesson text. That makes arm A number-dense and less like a natural text lesson. It narrows what A-to-B can say, which is relevant to owner question 1.

### F9. Label and claim accuracy (Nit)
- **Line 113.** It lists "whether an older reader ignores an unknown `lesson_figures` key… **[V]**" under "Other unverified items". A [V] label contradicts the list heading. The adapter reads named keys (`ChatStateAdapter.tsx:2108-2112`), but I did not run the rollback test.
- **Line 246.** It says the unit host "handles arrow keys and Enter", so figure events must stop propagation. `LessonUnits.tsx:156` shows the host handler returns early unless `event.target === event.currentTarget`. Child events are already ignored. The rule is harmless but its stated reason is wrong.
- **Acceptance F9 (PocketBase).** It says "units already fail closed there". `lesson_units_for_insert` (`explorations.py:44-69`) has no store check, and the capabilities endpoint (`sessions.py:91`) does not gate `reader` on the store. Units are stamped on any store. It is moot while nothing writes figures in production, and still wrong as written.
- **ADR-2 table.** It does not mention that non-agentic core entries already exist in the catalog (`builtin.py:290,308`, `manim_video` and `manim_image`). The unit-binding argument stands. The "catalog or UI exposure" argument is weaker than presented.
- **Display values.** The pinned values do not compose from displayed values: dh −0.007 × x 0.5 = −0.0035, shown as gw1 −0.004. The design says all displayed numbers come from code, so a learner cannot reproduce them from the displayed ones. Integer radius would print as "5.000" under the one-formatter rule.

### F10. Structure nits (Nit)
- A Glossary and a change log precede Overview. The template starts with Overview.
- The template says remove answered questions from Open Questions. The table keeps O4, O5, O9, O10, O13 and O15 as "applied" or "settled", for traceability.
- A `--------` separator is missing before "Additional Resources" (template line 119). Separators otherwise appear at lines 46, 334 and 362.
- "Appendix A" is cited at least 8 times in FeatureRange. It lives inside the Detailed Implementation Plan under a heading that does not say "Appendix". There is no anchor link.
- Alternatives B and C give "no live planner before E0" as the rejection reason. That is a deferral rather than a design reason. Alternative J's reason is an owner mandate. Both are acceptable as stated, but not "specific, documented reasons" in the standard's sense.
- The proposed solution is a bold paragraph inside "The Problem". The template says to summarise it there, so this is acceptable.
- "d_z" is defined only in the protocol, not in the glossary.

## Former Blockers (R01, R02, R03) and traceability rows

### R03: validator signature and hash. Resolved. Verified in code.
- `unitHash` and `unitId` are exported synchronously at `web/lib/lesson-units.ts:126,130`. Python has `unit_hash` and `unit_id` at `units.py:69-75`.
- Both normalise identically: strip think tags, NFC, strip whitespace.
- ADR-3 gives `validate_lesson_figures(metadata, message_content)`. This is accurate.
- **Residual.** The Python validator recomputes units from the text. The web validator checks stored units with `validateLessonUnits`. They can disagree on `unit_not_found` when stored units differ from recomputed ones (for example after a splitter change). Shared fixtures cannot reveal that unless they include such a case.

### R01: attach path. Resolved on paper, with gaps.
- Verified: nothing updates `metadata_json` after insert. `_add_message_sync` accepts `metadata` (`sqlite_store.py:2310-2376`).
- The helper (item 9) is a valid insert path. The gaps are in F2: session `lesson_mode`, `turn_status`, and parity with `lesson_units_for_insert`.
- `import_session` writes unvalidated metadata (`sqlite_store.py:2447-2510`), confirming that read-time validation is the control.

### R02: Ask. Contract written; mechanism open by owner choice.
- This matches the owner override. It does not fully satisfy zero-decision (see F5).
- The traceability row says "Ask files blocked by O14". The ADR "S1.1-S1.5" versus design "S1.1-S1.6" mismatch undermines the independence claim (F4).

### Traceability rows that overstate their resolution
- **R05 (mount rules).** Partly resolved. Lesson-mode precondition (F2) and the selection exclusion mechanism (F3) are missing.
- **R13 (limits).** The soft limit of 4 contradicts the `network` step's 5 groups (F1).
- **R16 (inert fallbacks).** Not resolved. See F6.
- **R04 (copy points).** The design lists the adapter sites, but the DONE-path reducer at `ChatStateAdapter.tsx:1370-1387` and the QuizFollowupContext sites (`:204, :495, :852`) are not mentioned. Item 24 says "no change", which is defensible, but the reasoning is not recorded for those sites.
- **R22 (gate prerequisites).** The prerequisites table is still inconsistent (F7, item 7).
- **S25.** The "soft limit now defined on reveal groups" resolution fails because the soft limit has no stated consequence (F1).
- **S11 and S19.** Marked "Resolved in design" while the Ask half hangs on O14. The residual column is honest about it.
- **S01-S26 mapping.** The counts are arithmetically right: 21 resolved, 1 deferred, 1 accepted, 2 awaiting review. The S26 ideas are listed separately. No row maps to a different finding.

## Checks on revision 2 specifics

**Owner overrides**
- Nothing drops the flag. The flag registration points exist in the plan (items 1-3, 12-13).
- No silent deferral of Ask.
- Ask mechanism: leaning to option 1 (F5).
- S1.1-S1.6 independence: inconsistently stated (F4).

**Hand-check of `p111_sigmoid`.** I computed these from the appendix formulas, with the same rounding to 3 decimals as the design.

| Quantity | My value | Pinned |
| --- | --- | --- |
| zh | 0.4000 | 0.400 |
| ah | 0.59869 | 0.599 |
| zo | −0.35921 | −0.359 |
| ao | 0.41115 | 0.411 |
| L | 0.02228 | 0.022 |
| do | 0.05112 | 0.051 |
| gw2 | 0.03061 | 0.031 |
| dh | −0.00737 | −0.007 |
| gw1 | −0.003685 | −0.004 |
| nw1 | 0.80184 | 0.802 |
| nw2 | −0.61530 | −0.615 |

All pinned values are correct. The other three presets stay within the stated bounds. `p221_relu` hidden pre-activations are 0.5 and 0.1, so the kink rule holds. `p231_tanh` has 6 nodes and 9 edges, within 7 and 12.

**Protocol arithmetic**
- n for d_z 0.4 at alpha 0.05 and power 0.80 is ((1.960 + 0.842) / 0.4)², which is 49.0. The design's "about 49" is right.
- For two comparisons at alpha 0.025 each, n = ((2.241 + 0.842) / 0.4)² = 59.4, so about 60. Right.
- Power at n = 60 and d_z 0.5 is about 0.95. Right.
- The paired table and the minimal detectable effects check out within rounding.
- SE of d_z at n = 12 is about 0.30, and "below 0.3 about one time in four" is right.
- The twelve sequences are balanced for arm and topic. I did not audit them against the owner's confound question beyond what the protocol itself says.

**Claim 3 smuggling.** None found. `rank` and `layer` are integer ranks. The pointer is view state. There is no operation log, revision counter, board target, or coordinate field. SEC-2 forbids `x`, `y`, `width`, `height` and `points`.

## The 15 claims
- **1. Lesson turns own no tools; `augment_kwargs` is a no-op.** Held. `loop.py:40,87-94`.
- **2. A tool round's prose is published unless a discard policy exists.** Held. `agent_loop.py:750-762`. The lesson extension has no policy hook.
- **3. Units stamped at insert from the final text; id format.** Held, partly. I read the executor merge (`executor.py:1184-1204`) and `units.py`. I did not read the cancel path (1390-1411). New observation: units are stamped only when `lesson_mode or tutor` and the reader flag is on (`explorations.py:44-69`).
- **4. Metadata returned unchanged.** Held, partly. `sqlite_store.py:2810` and the insert at 2346-2364 show no truncation. I did not read `event_preview.py` or other serializer routes.
- **5. Selection Tutor whitelist and grounding.** Held. `_turn_runtime_shared.py:1195-1225, 1307-1371`. Tutor turns have no tools (`request_preparer.py:181-189`). New detail: the server clips `selected_text` at 4000 characters.
- **6. Coordinator disabled with audio off.** Held. `explanation.ts:314-315`. I did not check target kinds, interrupt or completion rules.
- **7. Speech playback exposes only start, end, error, stop.** Held. `speech-playback.ts:6-11`.
- **8. Two places copy `lesson_units`.** Not as stated. More sites exist (F, R04 row). Not exhaustive; I did not search for a third copy in the history list or the viewer panel.
- **9. `LessonUnits` mount point and error boundary.** Held. The figure can sit inside the unit wrapper after `AssistantResponse`. The boundary falls back to the whole message (`LessonUnits.tsx:72-86, 231-237`). Ordinal keys at line 152 confirm R05's rationale.
- **10. Flag defaults and stale documentation.** Held. `runtime_settings.py:44-52` all true, docstring at 1548 says "all off by default", `LessonExperienceFlags` at `sessions.py:47-54`, web mapper at `session-api.ts:44-58`. `lesson_flags()` ignores unknown keys, so adding `figures` to the defaults dict is enough.
- **11. Visualizer registry and exposure.** Partly held. `validate_payload(raw_payload) -> tuple[bool, Any, str]` (`protocol.py:124,136`), and `public_catalog()` does not filter on `agentic` (`registry.py:72-80`). The `fig1` validator is not a general protocol. See F9 on the manim precedent.
- **12. Route budget script.** Held, partly. The script sums only chunks named in `<script src>` tags of the server HTML (`route_budgets.mjs:100-108`). A `next/dynamic` chunk with `ssr:false` is not in that HTML (inferred), so it probably is not counted. I did not run a build.
- **13-15.** Not re-checked: checkpoint strictness, e2e fixture stack, layering gates.

## Owner challenge questions answered, through a structural lens
1. **Baseline stability.** Arm A is stable but not representative. The authoring parity rule makes A's text number-dense (F8). The comparison cannot say anything about audio, a live tutor, or learners who do not read.
2. **Isolation.** A-to-B isolation depends on the parity rule, which is only partly testable (F8). B-to-C isolates reveal plus the read-ahead block. Topic and position are collinear at n = 12 (protocol section 6). Three lessons in one sitting raise carry-over risk.
3. **Template sufficiency.** The fixed templates are not shown sufficient. The design says so (ADR-4). My structural concern is that the templates are not fully specified (F1).
4. **Reuse of existing machinery.** The registry is correctly not used, for unit-binding reasons. The `fig1` validator is a second, lesson-scoped validator in two languages. It is not a general protocol.
5. **Unnecessary state.** The plan record in metadata, a validator, calculators, layout, a component, and a preference are the stated surface. Additional items: a `sessionStorage` pointer store and a test-support helper. Reading the coordinator snapshot for event fields (acceptance section 4) adds mild coupling to a component the design says never touches the coordinator.
6. **Interruption and replay.** The walkthrough matches the code for `begin()` and the audio-off no-op. Gaps: inert-state behaviour (F6), the activation lifecycle and the `sendMessage` rejection state (F5), and PocketBase (F9). Two tabs, reload and narrow screens are stated as accepted limits, not tested.
7. **Evaluation.** The arithmetic is right. Over-claim risk: the pilot disclaimer is good. Phase L at n = 60 assumes a within-person correlation the design says is unmeasured.
8. **Security, accessibility, cost.** Each ID has a mechanism class. Weak: A11Y-2 and A11Y-9 include Ask while labelled Auto (F4). SEC-10 lint is "[U]".
9. **Claim 3 smuggling.** None found.

## Rest only on design text or inference (not verified in code by me)
F1 (design text), F4, F5 contract-leaning (inference from ADR-6 text), F6, F7, F8, F9 PocketBase (inferred from reading one gating function), the `selected_text` 4000-character clip consequence (code read, consequence inferred), and the lazy-chunk budget conclusion.

Verified in code: F2, F3, the `LessonUnits` keyboard observation, the R03 hash facts, the R01 write-path facts, and the `begin()` and `sendMessage` details in F5.
