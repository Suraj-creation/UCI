<!-- Raw reviewer report. Reviewer: egm-comprehension. Task id (agentId): abc704a4db1354ded. Status: completed (second launch; first launch died on a rate limit with no report). Saved verbatim from the SubagentHandback message. -->

# Comprehension review (revision 2): lesson figures, Rungs 0 to 2

## Read receipt

Files I read in full:
- Persona file `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/agents/comprehension.md`.
- Target `spec/egm/design_draft_teaching_board_rung0_2.md`, lines 1 to 555.
- `spec/egm/teaching_board_rung0_2/review_brief.md`.
- In the same directory: `adr_lesson_figures.md`, `experiment_protocol.md`, `acceptance_spec.md`, `interruption_walkthrough.md`, `traceability.md`, `owner_decisions.md`.

Files I read in part:
- `goldfish_raw/teaching_board_rung0_2_review_report.md`: only the R01 to R03 entries, read after I had formed my own findings.
- `.importlinter`: whole file.

I did not read the annotated resolution file, revision 1, or the recon files.

Code I read:
- `deeptutor/capabilities/lesson/loop.py`, lines 30 to 99.
- `deeptutor/capabilities/lesson/units.py`: grep only, lines 66 to 75 and 233.
- `deeptutor/services/config/runtime_settings.py`: lines 38 to 57 and grep hits at 956 to 962 and 1548.
- `deeptutor/services/session/sqlite_store.py`: grep for `metadata_json` and the `add_message` signature.
- `web/lib/lesson-units.ts`: grep, lines 78 to 132 and 336.
- `web/components/chat/home/LessonUnits.tsx`: lines 25 to 238.
- `web/features/chat/messages/ChatMessageList.tsx`: lines 925 to 970.
- Grep over the web tree for `lessonUnits` and `lesson_units`.
- `web/components/chat/home/SelectionLearningLayer.tsx`: grep only.
- `web/features/chat/components/InteractiveLessonControls.tsx`: lines 20 to 80.
- `web/lib/selection-tutor.ts`: grep.
- `web/scripts/route_budgets.mjs`: grep.
- `web/.dependency-cruiser.cjs`: grep.

## Paraphrase

**What this proposes.**
- It is a three-rung experiment ladder to decide whether visual teaching is worth building further. Rung 0 is an authored text, KaTeX and Mermaid lesson with no audio and no live model. It is not the shipped audio Explainer.
- Rung 1 attaches one typed figure plan to a lesson unit. A deterministic browser renderer draws it. Every displayed number comes from reviewed calculator code. Each step has a text equivalent, and the lesson text is the fallback when the figure is absent or invalid.
- Rung 2 reveals the same figure step by step under learner control, with stable element ids. The learner can select an element and press "Ask about this", which becomes an ordinary Little Aven (Selection Tutor) question.
- Plans are authored fixtures. A test-support helper inserts the whole assistant message, including `lesson_units` and `lesson_figures`, through `store.add_message`. The browser re-validates on every render and binds the plan to the unit through `(unit_id, unit_hash)`. A new server flag, `lesson_experience.figures` (default off), gates everything.
- Arms A (no figure), B (completed figure) and C (stepwise figure) are compared in a within-subject study with pre-registered stop rules. A live planner, the shared board, Excalidraw and a registry entry are deferred or excluded.
- Ask stays in Rung 2, with its mechanism left to owner gate O14.

**How the existing system works, per this document.**
- A lesson is an ordinary chat turn. The lesson extension owns no tools. Units are stamped into `metadata.lesson_units` at message insert, using `{ordinal}-{8 hex of the hash}` ids plus a full SHA-256 `unit_hash`. Nothing updates message metadata after insert.
- The server returns message metadata unchanged. The web adapters copy `lesson_units` next to the message and `LessonUnits` renders per-unit DOM. A browser-only coordinator sequences narration. It is disabled when audio is off, has two target kinds, and completes a unit only on a matching speech receipt.
- The existing Selection Tutor path needs a DOM `Range` and sends a fixed action string. It keeps only whitelisted context keys, and `selected_text` must be grounded in the stored message. Tutor turns have no tools.
- The visualizer registry, envelope and viewer exist but are deliberately not used. Flags default to true in code, and some docs wrongly say they default off.

My paraphrase of the revised sections held together. Where it did not, I report below that the document does not say what a part is. Those places are F1 to F3 and F6.

## Findings

All findings rest on the document text unless I mark them "code".

### Zero-decision rule and vocabulary (Appendix A)

**F1. The `mlp_backprop_v1` plan has no place for node or edge labels, so the Ask contract and the digit rule have nothing to act on. Major. Lines 373, 375, 378, 382 to 399.**
- The plan fields are only `template`, `title`, `alt_text`, `steps` and `preset`.
- The text says element ids are `fig:<figure_id>:<kind>:<local>`. It never gives the `<local>` names for mlp nodes and edges (for example x1, h2, o1). It never says whether the 1-based or 0-based index convention is used in `w1_{j}_{i}` and `zh_j`.
- It never says where an MLP node "label" comes from. The digit rule requires a label like `^\p{L}{1,3}[0-9]{0,2}$`. The Ask text uses `element "output node"`. The mlp plan has no label field.
- An engineer has to invent these names, and they feed the fixtures and the question text.
- Recommendation: add a table per template listing every element id, its label and its text-version sentence key.

**F2. Reveal and highlight contents per canonical step are not specified. Major. Lines 373, 398, 399, 409.**
- Steps must be a canonical prefix with fixed names. Yet each step still carries a free `reveal` list and a `highlight` list.
- The design never says which groups a canonical step reveals. For example, what does `network` reveal, and which groups does `forward_hidden` reveal?
- It never says whether an author may deviate from the canonical reveal. It never says what happens to elements that no step reveals. "Complete" mode shows "all steps' elements".
- The `circle_parts_v1` plan has an optional `chord`. It never says whether step `chord` is then forbidden, so the prefix length is 4 or 5.
- Recommendation: either make `reveal` and `highlight` derived, or give a per-step table.

**F3. "1 to 4 groups per step as a soft limit" contradicts "over-limit values are rejected". It is also undefined for `process_flow_v1`. Major. Lines 373, 405.**
- No consequence of a soft limit is stated.
- `process_flow_v1` reveals node and edge ids and defines no groups, so "group" is unclear there. If a group is one id, a 12-node, 24-edge graph cannot be revealed in 8 steps.
- Traceability S25 and R13 claim the soft limit is "now defined on reveal groups" with an `[H]` label. The cited text has no `[H]` and no definition for `process_flow_v1`. **Those two "applied" rows are not resolved.**

**F4. The text charset rule conflicts with placeholder syntax and with legitimate labels. Major. Lines 374 to 376, 413, 416.**
- Allowed characters exclude `{`, `}` and `_`, but placeholders are written `{value:zh_1}`. The order of checks is not given: extract placeholders first, then check charset, then check the digit rule.
- Characters `%`, `=`, `+`, `^` and quotation marks are rejected. A caption or a photosynthesis label like "CO2 + H2O" cannot be written.
- This is a real expressiveness limit, and it is not stated as one in the Alternative F discussion.
- The "no `Nd` in captions" rule applies to "calculator templates only". The text names `process_flow_v1` as exempt. It does not name `circle_parts_v1`, which has calculators. ADR-4 line 113 says circle labels may carry digits. The design says nothing about circle labels, and the circle plan has no label field.

**F5. Layout is under-specified. Minor to Major. Line 413.**
- It does not say whether `y` is a box top or a box centre.
- It does not say what `rank_count` is for process graphs with gaps in ranks.
- It does not give the vertical order of mlp rows ("node appearance" is undefined for a template).
- It does not say where values sit relative to nodes. For edge midpoints it does not say how weight, gradient and new-weight values avoid overlapping at one point.
- For the circle it does not say the chord's side or the 30-degree direction.
- A competent engineer would have to choose these, so the zero-decision claim does not hold.

**F6. Several corruption tests cannot be made from a stored record. Major. Lines 240, 544, protocol 144.**
- The plan holds parameters, not results, and the text version is built from `t()` keys. A record therefore has no field for a "changed displayed value", a "text equivalent disagreeing with the drawing", a "missing step text" or a "swapped node label" (for mlp).
- The design does not say how T-C01 to T-C12 inject these faults. It does not say whether they are faults injected into calculator or text output, or what runtime check `verify_failed` actually performs on a record that carries no text.
- The runtime check "numbers drawn equal numbers in the text" compares two outputs of the same code. This is exactly the self-check ADR-4 says R36 removed.
- Recommendation: state the fault-injection mechanism, or reduce T-C to cases a record can express.

**F7. The pinned hand values hold. Verified by me, no finding.**
- For `p111_sigmoid`: zh = 0.400, ah = 0.5987, zo = -0.3592, ao = 0.4110, L = 0.02227, do = 0.05109, gw2 = 0.03059, dh = -0.007365, gw1 = -0.003682, nw1 = 0.80184, nw2 = -0.61529.
- All round to the stated 3-decimal values.
- Relu preset `p221_relu`: hidden pre-activations are 0.5 and 0.1, so the kink rule holds.
- The node and edge counts (7 and 12) match.
- The layout width check (node box 120 inside a 160 column) holds.

### Ask and owner gate O14

**F8. The "Ask contract both mechanisms must meet" cannot be met by Option 2. It therefore silently favours Option 1. Major. ADR-6 contract items 2 to 4 and option 2; design 143, 260, 514 to 517.**
- Contract item 2 puts the question field inside the figure. Option 2 puts the text in a composer for the learner to edit, so editing happens twice.
- Contract items 3 and 4 need the unit anchor in whitelisted fields and a `begin()` interrupt. A "prefill the main composer" path sends an ordinary chat message with neither.
- ADR line 197 itself says the learner may delete the figure identity.
- So the contract, which is "fixed in advance", is in effect Option 1 or nothing. The owner is being offered a choice that is not a choice.
- Recommendation: either relax the contract per option, or drop Option 2 or restate it so it can meet the contract.

**F9. The Option 1 file list is incomplete. Major. Lines 514 to 517, ADR-6.**
- The text says `FigureView` calls `prepareSelectionTutorTab`. I verified in code that this function lives on the `SessionViewerPanel` handle, with a lazy wrapper in `LazySessionViewerPanel.tsx`. It is reached through a `viewerPanelRef`, which `LessonUnits` does not have.
- Neither file, nor the ref threading, is in item 28 or the "blocked by O14" list.
- Item 28 also does not say how the figure learns that the anchor's thread is streaming, which Ask needs in order to disable itself. That state is not in the file list or the props list.
- Code: `InteractiveLessonControls.tsx` (lines 29 to 74) already sends a learner-typed question through this path using a captured selection object. It is not a DOM `Range`: it calls `begin(selection, "panel")`, then `prepareSelectionTutorTab`, then `retainRecoveredVoice` with `content: question.text`.
- The ADR evidence says the path "needs a Range". It never mentions this existing second consumer. That consumer could shrink the new builder, or show where `Range` is truly needed.

**F10. Gate separation is mostly clean but leaks in four places. Major. Lines 120, 447, 449, 499 to 501, 246.**
- S1.4 builds an Ask button "wired in S1.7". Between S1.4 and S1.7 the design does not say whether the button is hidden or shown disabled.
- The ADR says S1.1 to S1.5 do not depend on O14. The design says S1.1 to S1.6.
- The A11Y-2 and A11Y-9 acceptance rows list Ask as Auto, but Ask does not exist until O14.
- E0's arms B and C are defined "Ask per O14". Gate G3's prerequisites do not list O14. Without Ask, B and C are not what the owner required.
- The mount rule requires `explorations`. ADR-6 item 7 also requires `grounded_exploration_anchors`, but the design's mount rule and ADR-8 do not.
- Verdict on the owner overrides:
  - Ask is not deferred.
  - The flag is built (S1.1; code check: it is absent at HEAD and the seven-key dict is exactly as cited).
  - S1.1 to S1.6 do not truly need O14, but the points above blur it.

### Cross-file mismatches (item 5 of the revision 2 specifics)

**F11. `layer` versus `rank`, and range 0 to 7 versus 0 to 5. Minor. Lines 404, 413, ADR-4 line 107, acceptance SEC-2.**
- ADR-4 says `layer`, 0 to 7. The design says `rank`, 0 to 5. SEC-2 names both.
- Traceability R14 says "wording clarified", but ADR-4 still says `layer`. **That row is not fully applied.**

**F12. The store-boundary size check contradicts "no store change". Major. ADR-3 line 92, design line 478, SEC-8.**
- ADR-3 says limits are enforced "at write (helper) and at the store boundary". The file list says "No change: ... the store". SEC-8 says write is the helper only.
- Either a store change is missing from the file list, or the sentence is wrong. The consequence is the same for the `import_session` bypass.

**F13. The pointer key and the inert-record text rule disagree. Major. Walkthrough rule 2 and sections 5 and 6, design lines 149, 246, 256, acceptance F1.**
- The walkthrough keys the pointer by `(session_id, message_id, unit_id, unit_hash, figure_id)`. The design and ADR omit `session_id`.
- CUJ 4 and F1 say an inert record shows "lesson text only, no figure text". Walkthrough section 5 says "Text version is also shown on the inert fallback when the unit text allows". Section 6 says an inert record shows "Text and a short note".
- CUJ 5 and F1 disagree on whether a note appears for an invalid record.

**F14. Wrong file paths in the "file by file" list. Major. Lines 504, 506.**
- `web/features/chat/ChatWorkspace.tsx` does not exist. The file is `web/features/chat/components/ChatWorkspace.tsx`. Verified by grep.
- `web/components/chat/home/QuizFollowupTabBody.tsx` is wrong. The file is `web/components/quiz/QuizFollowupTabBody.tsx`. Verified.
- Line 198 gives bare names without directories. An engineer could not follow it.
- Code, otherwise consistent: `lesson_units` is copied at `ChatStateAdapter.tsx` lines 357, 2108 to 2110 and 2308 to 2323, `ChatMessageList.tsx` lines 182, 712 and 954, `QuizFollowupContext`, and `QuizFollowupTabBody` (which renders `LessonUnits`). No other copy point found in what I searched. The grep was cut off by a timeout, so "no third place" is not fully verified.

**F15. Reason-code and test counts do not line up. Nit. Lines 418 to 437, 538.**
- T-V01 to T-V20 are described as "one fixture per validator rule and reason code". There are 17 listed codes. Of these, `flag_off`, `chunk_load_failed` and `render_error` are not validator results in Python, and not all can run "in both languages".
- The exact case-to-code mapping is not given.
- T-P01 says a parity check confirms "each label relationship" appears in the lesson text. A machine check cannot do that for relationships, so it is presumably manual.

### Protocol and statistics

**F16. The statistics hold arithmetically but the effect scale is not coherent with the analysis model. Major. Protocol sections 6 and 9.**
- Verified: n = 49 for one comparison at d_z 0.4. n = 59.3, rounded to 60, for two at alpha 0.025. Power is about 0.80 at 0.4 and 0.95 at 0.5. The pilot standard error is 0.29 to 0.30. The "below 0.3 about 1 time in 4" figure is correct. The 45% upper bound for zero failures in five is correct.
- The thresholds "0.4 d_z" are defined on the SD of a paired difference. The analysis is a mixed model with topic and order terms. Participants see different topics in different arms, so "B minus A" is not a paired difference on the same material. The text does not say what SD converts the model's contrast to d_z.
- The decision rule needs this conversion because it compares a CI bound to 0.4.
- Section 1 says "Advancing from Claim 1 to Claim 2 requires Claim 1's stop rule to pass". Phase L runs both contrasts at once with split alpha. These two statements are inconsistent.
- The pilot futility rule says a CI upper bound below 0.4 needs "a point estimate near or below zero". At n = 12 the half-width is about 0.65, so it needs about -0.25 or lower.
- The twelve sequences balance topic, position and arm. They do not balance first-order carry-over, which the threats section cites.

**F17. The baseline is stable only because it is convenient. Major (accepted risk). Protocol sections 2 and 3, design lines 54, 234.**
- This is owner challenge question 1 below. The information parity rule means the authored lesson text for Arm A must contain every figure number. Arm A is therefore a best-case numeric text.
- B minus A therefore understates the figure's value against a normal lesson, and the rule's own note says the representation still differs.

**F18. The design uses terms it does not define. Major (Nit each). Lines 98, 120, 177, 246, 143, 463, 482.**
- R2-a, R2-b and R2-c appear at O3 (line 98) and again at lines 314 and 355 with no meaning in the design. They are defined only in the ADR.
- "Phase L", "d_z", the twelve sequences and "I1/I2" appear in the design (Risks row 11, line 177) without definition. Glossary entry "I8" collides in look with I1 and I2.
- `WholeMessage`, `begin()`, "unit anchor", "whitelisted fields" and `selected_text` are used without a short definition.
- "Little Aven" is defined only as "the side panel and turn type".
- PocketBase is never explained (it is an alternative session store backend).
- "First slice" does not say which steps it means. The text uses it for S1.1 to S1.6, while the plan has S1.1 to S1.8.
- Line 113 lists "older reader ignores an unknown key" under unverified items but tags it `[V]`. This is a mislabel or a confusing sentence.
- `web/lib/figure-text.ts` is both the text builder and the Ask question builder, but the design leaves unstated whether the Ask builder exists before O14.

### Former blockers and traceability audit

- **R01 (attach path): resolved.**
  - The helper, the whole-message insert, `add_message(session_id, role, content, capability, events, attachments, metadata, ...)` and the removal of `session_id`/`message_id` from the record all hold in code.
  - Residual: the document does not say what a seeded lesson message needs to look like to render (for example the `capability` value and whether `lesson` session settings are needed). I inferred only that the reader gate and `lessonUnits` decide rendering.
- **R02 (Ask path): only partly resolved on paper.** See F8 to F10.
  - The traceability row cites ADR-6 plus gate O14. The contract and options do not close the gap the original finding described, because the contract is unsatisfiable by Option 2 and the file list is incomplete.
- **R03 (validator signature and hash): resolved.**
  - Verified: `unitHash(text)` and `unitId(ordinal, text)` are exported, synchronous and full SHA-256. The id is `ordinal-` plus the first 8 hex.
  - Python `unit_hash` uses the same normalisation (NFC, think tags removed, whitespace removed).
  - The signature `validate_lesson_figures(metadata, message_content)` is stated and matches the web's `validateLessonUnits`.
- **"Applied" rows that do not hold:** S25 and R13 (F3), R14 (F11).
- **R04 is only partly applied:** F14 shows the file list still has wrong paths.

## Owner challenge questions I applied

- **Q1, baseline stable?** Convenient rather than stable. Arm A is authored, silent and scripted, and the parity rule makes it best-case on numbers. It does not say anything about the shipped audio Explainer, live text or the audio return path.
- **Q2, rung isolation?** A to B isolates the figure, with the parity caveat. B to C isolates reveal plus the read-ahead limit. The read-ahead limit is a second variable, and the protocol states it. Remaining confounds: topic and position (only partly separable at n = 12), carry-over (unbalanced), and the same author writing lesson, figure and test items.
- **Q3, fixed templates sufficient?** The design honestly says the deferral rests on build cost, not evidence. The charset rule (F4) and missing label fields (F1) are further limits the design does not name.
- **Q4, reuse of visualization machinery?** I checked ADR-2's claim that the registry validator cannot receive message text. The `fig1` validator is single-purpose and not a second general protocol. I did not re-read the registry code.
- **Q5, unnecessary state?** None found beyond the plan record, validator, calculators, layout, component, preference, `sessionStorage` pointer and the test helper.
- **Q6, interruption and replay?** The walkthrough logic is coherent. Problems are the pointer key (F13) and Ask under audio-off (F8, F10). I did not run the coordinator code.
- **Q7, can the study support its conclusions?** Arithmetic is right. The effect scale is inconsistent with the mixed model (F16).
- **Q9, is Claim 3 smuggled in?** No board, log, executor or coordinate field found. `layer` and `rank` are ranks, not positions, but the naming split (F11) invites doubt.

## Claim checks (my own code reads)

- **Claim 1** (lesson loop owns no tools, `augment_kwargs` no-op): held.
- **Claim 2:** not re-read.
- **Claim 3:** not re-read. `units.py` id format only: held.
- **Claim 4:** metadata is serialised as `_json_loads(metadata_json)` at the cited spot. I did not check the API serializers.
- **Claim 5:** I did not read `_turn_runtime_shared.py`.
- **Claim 6:** not re-read.
- **Claim 7:** not re-read.
- **Claim 8:** partly checked. Copy points are as in F14. The grep timed out.
- **Claim 9:** held. `UnitsBoundary` falls back to `WholeMessage`, the unit wrapper handles arrow keys and Enter only when `event.target === event.currentTarget`, and `LessonUnits` has no `messageId` today.
- **Claim 10:** held. All seven flags default true, the env tuple is at lines 956 to 962, and the docstring says "all off by default" at line 1548.
- **Claim 11:** not re-read.
- **Claim 12:** partly checked. The budget script counts `<script src>` chunks in the route HTML, so a `next/dynamic` chunk loaded on demand is likely not counted. This is inferred and still `[U]`.
- **Claim 13:** not re-read.
- **Claim 14:** not re-read.
- **Claim 15:** `.importlinter` has no contract blocking `deeptutor.testing` importing capabilities. The dependency-cruiser rules do not forbid the new `lib` and `components` imports, as far as I saw.

## Findings resting only on design text or inference

F1, F2, F3, F4, F5, F6, F10, F11, F12, F13, F15, F16, F17 and F18 are design-text findings. F8 is design text plus the document's own ADR evidence. F9 is verified in code for the missing handle files and the second consumer, and inferred for the unlisted streaming-state source. F14 paths are verified by grep. The Option 2 inability to meet the contract in F8 is inferred from the ADR wording and the walkthrough, not from code.
