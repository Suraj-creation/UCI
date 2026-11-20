# Live lesson figures: status, evidence and next gate (2026-11-07)

Branch `teaching-environment`, HEAD `d29ff1789`. Everything below is uncommitted working-tree change; nothing was committed, reset or discarded. Scratch evidence files are in the session scratchpad: `live_results2.json`, `replay_*.json`, `browser_*.json` and `tcp_*.json`.

## 1. What exists, reconciled against the code

| Capability | State | Evidence |
|---|---|---|
| Flag `lesson_experience.figures`, default off, reader-gated | Implemented | Config tests; capabilities returned `figures:true` only with `DEEPTUTOR_LESSON_FIGURES=1` |
| Static `process_flow_v1` figure: validators (Python and TS), layout, lazy renderer, selection guard | Implemented, **live-verified** | Section 3 |
| Live figure writer before insert (stored with the reply, sent on DONE) | Implemented, **live-verified in the browser** | Section 3 |
| Server node-id renumbering; emphasis-insensitive grounding | Implemented | Fixture (84 cases, both languages); renumbering rescued a real figure |
| Optional `steps` (Phase 4): contract, both validators, `figure-steps.ts`, stepped `FigureView` | **Implemented** (built 2026-11-07 after the owner's value check and decisions), but **fixture-only** | Synthetic-coordinator browser check (`phase4_readiness.md` 7c). No live stepped figure has been accepted, and no stepped figure has been seen with real narration audio |
| Narrated Quiet playback | **Blocked in this environment** | Section 3, audio |
| Ask about this (Phase 5) | Not implemented; O14 open | `rung2_backlog.md` |

Earlier documents describe Phase 4 as "not authorised". `phase4_readiness.md` 7c and `rung2_backlog.md` record that it was built. This file supersedes both on current state.

## 2. Stage A: live figure quality

**Method.** The writer was replayed on the 5 lesson texts saved from the second live run, so prompt versions are compared on identical lessons. Raw proposals and reason codes are kept. Prompt versions:
- **v1:** the writer as built.
- **v2:** labels must be terms, not clauses; "a comparison/definition/list of features is not a flow".
- **v3:** "inputs a process turns into outputs are a flow"; an edge only where the text says so; a process node in the middle instead of every input linked to every output.
- **v4:** short ids (`n1, n2`), since the server renumbers them anyway.
- **v5:** a flow spread over 2–4 consecutive units *must* use steps.

The current prompts are v5.

**Per-lesson quality** (same lesson texts):

| Lesson | v1 (as built) | v2–v5 |
|---|---|---|
| Photosynthesis | Accepted, but **wrong**: every input linked to every output, which claims "carbon dioxide → oxygen". The text never says that, and it is chemically wrong. Labels carry formulas ("Glucose (C₆H₁₂O₆)") | v2: no figure. v3+: when it completes, it draws the correct shape, CO₂, water, light energy → Photosynthesis → glucose, oxygen, with short labels in 2 of 3 cases. **It timed out at the 6 s cap in 3 of 4 capped attempts**; untimed it takes 3.8–6.4 s |
| TCP (3 steps, one unit) | SYN → SYN-ACK → ACK; accepted, good | Same, accepted 5/5. The labels duplicate the lesson's own step headings |
| Vaccines | Accepted only because of renumbering; **crowded, clause-like labels** ("specialized cells called lymphocytes", "B cells produce antibodies") | Labels are now terms ("Vaccines", "antigens", "memory cells"). Accepted 2 of 5; rejected 3 times correctly ("immune system response" is not in the text; an edge skipping a column). One accepted version draws "parts of a pathogen → Vaccines", which is weak: the text says vaccines *contain* those parts |
| Water cycle (zh) | 蒸发 → 凝结 → 降水 (→ 径流); good | Same, 5/5. Partly duplicates a text summary line |
| Simile vs metaphor (negative control) | The model proposed a figure; the **validator** rejected it (`label_invalid`, `label_unfit`) | The **model itself** declined, 6/6 |

**Reading.** The prompt changes improved what reaches the learner:
- no unsupported photosynthesis edges;
- short labels;
- the control declined at the source rather than caught by the validator.

Raw acceptance fell, though. On the four process lessons it went from 4/4 (v1) to 10/16 over v3–v5. The failures:
- **Timeouts** (3), all photosynthesis. That is provider latency variance; the figure is the same size under every prompt.
- **Correct validator rejections of vaccines** (3).

Accepted is not the same as good: v1's 4/4 included one factually wrong figure and one crowded one. No server-side label rewriting or grounding relaxation was added.

**Live Quiet lessons** use a different shape: 5–8 units, often one stage per unit. In the TCP Quiet lesson, SYN, SYN-ACK and ACK are units 4, 5 and 6. Results:
- **v4:** all 3 attempts put every node on one unit, and were rejected.
- **v5:** all 3 attempts used correct steps over units 4–7, but added an invented final node, "Connection Established". The text says "the connection is established", so all 3 were rejected (`steps_label_not_in_unit`).

So the live writer has **not** yet produced an accepted stepped figure. The remaining defect is one paraphrased label that a validator-reason rewrite (O2d) would very likely fix.

**Latency** (47 writer calls today, all prompt versions; not a production estimate):

| Measure | Value |
|---|---|
| Median / p95 / max | 3.7 s / 6.3 s / 7.4 s |
| Timeouts | 3 of the 36 calls made with the 6 s cap |
| Untimed calls (30 s cap) | 3 of 11 over 6 s, 0 over 8 s |
| Errors | 0 |
| Outcomes | 24 accepted, 7 no figure, 13 validator rejections, 3 timeouts |

**Whole-turn time** (live): 7.4–8.9 s for typical stretches, and 17–25 s for the first turn of a fresh process. The writer is about half of a typical 8 s turn. In the browser, Quiet lessons settled at 9.0 s, 12.5 s and 14.2 s after sending.

## 3. Stage B: a real narrated static figure, end to end

**Setup:**
- production build (`next start`) and backend on ports 3011/8011;
- a throwaway home holding a byte copy of the owner's settings (never opened here), with INFO logging in the copy only;
- figures on via environment only;
- the home was deleted afterwards.

| Check | Result |
|---|---|
| 1. Generated during a real lesson stretch | Yes. "Teach me how the water cycle works." (Quiet). Log: `lesson.figure reason=ok accepted=True ms=3686` |
| 2. Attached to the stored message | Yes. `metadata.lesson_figures[0]`: unit `3-6b6435c7`, Evaporation, Transpiration → Condensation → Precipitation → Collection, ids `n1..n5` (renumbered), hash attached by the server |
| 3. Arrives through DONE | Yes. The figure rendered 80 ms after the units settled (12.45 s → 12.53 s from send), with no reload |
| 4. Appears in the browser | Yes, under unit 3, with title, 5 nodes and "Text version"; screenshot taken |
| 5. Present after reload | Yes, same unit and nodes |
| 6. Narration not disrupted beyond writer latency | DONE was later by the writer time (3.7 s). Narration scripts were generated after DONE (narrator calls 200). **Audio playback could not be verified**: the speech service returned 502 (`tts_unavailable`) or audio failing the client's receipt check (`audio_invalid`). This was reproduced in both lessons over 5 attempts. It is the existing narration pipeline, not figure code; fixing it needs a provider or config check by the owner |
| 7. Safe fallback | Two Quiet lessons (TCP; water cycle, first run) produced no figure. The lessons were intact, and Quiet continued with "Concept 1 of n". The first water lesson's replays took 3.2 and 6.4 s, so a 6 s timeout is the likely cause. Its live reason was not logged, because INFO logging was only turned on for the second stack |

## 4. Stage C: value-check material (owner review, not passed)

The artifact "TCP Handshake Reveal Check" is at https://claude.ai/artifact/5M4hu3FtWPA7af9m6SDWat. It contains:
- the complete figure and three states drawn with the app's real layout (600×80; unrevealed nodes absent);
- the exact lesson text of units 4, 5 and 6, and the app narrator's real scripts for them (254, 302 and 250 words);
- what each reveal contributes, and the known weaknesses.

**Why TCP, not photosynthesis:** the live photosynthesis lesson puts all inputs and outputs in one unit, so a 3-step reveal would need timing inside one narration clip, which O3 excludes.

**The one deviation:** the writer's own proposal, minus its invented node. That record passes the real validator with steps kept.

**Main weakness the material exposes:** the figure duplicates the lesson's numbered headings and cannot show the client/server back-and-forth (the richer-visuals item).

## 5. Stage D: Phase 4 design against the code

| Principle | Code |
|---|---|
| Optional `steps` on the existing plan; static plans unchanged | `figures.py` `_check_steps`, `lesson-figures.ts`; a static record is drawn by the same `FigureView` with `step=null` |
| Step derived from the coordinator snapshot; no persistence, checkpoint format or target kind | `figure-steps.ts` `deriveFigureStep` reads `batch`, `homeTargets`, `progress`, `target` and `phase`, and writes nothing |
| No executor, op log, agents, Excalidraw, Back/Next or word-level sync | None present |
| One step per narrated unit (O3) | Step k once unit k's clip has started or is the active target |
| Layout from the complete figure | `layoutFigure(figure.plan)` always runs on the full plan |
| Unrevealed elements absent from the DOM | Nodes and edges are filtered before rendering |
| Invalid steps → complete static figure | The validator drops only the steps (`steps_*` reason logged) |
| No coordinator, other message, reading mode → complete figure | `deriveFigureStep` returns `null` |
| Failed progress read → complete figure | **Fixed (2026-11-07).** `readNarration` in `SteppedFigure` guards `subscribe`, `getSnapshot` and `deriveFigureStep`; `FigureView` errors still reach the boundary. Tests in `lesson-figures-steps.spec.tsx` (4 new: throwing snapshot, throwing subscribe, malformed snapshot, recovery; plus a static figure never reading narration) fail on the old code and pass on the new. `lesson-figures-render-error.spec.tsx` keeps genuine render errors at the boundary. /chat stays at 1,044,982 B; the lazy chunk is 10,727 B raw / 4,530 gzip |
| Lazy, flag-gated; /chat budget | Stepper code is in the lazy chunk. /chat is 1,044,982 B on the current build (gate < 1,044,992) |

**Accessibility, as built:**
- The SVG `desc` and the text version follow the shown step.
- "Step k of n" is a polite live region, switched off (`aria-live="off"`) while a clip is playing, so it never talks over the narration.
- A highlight is a 3 px outline plus the word "New", not colour alone.
- The figure never takes focus; its scroll region is focusable (`tabIndex=0`) and scrolls sideways on narrow screens, with text unchanged.
- No figure animation.
- Not done: a screen-reader pass.

## 6. Owner decisions

| Gate | Recommendation |
|---|---|
| O3: one step per narrated unit; reading mode shows the complete figure | Keep, as decided on 2026-11-07. Evidence: Quiet lessons do split stages into units (TCP), but not always (water cycle lists all stages in one unit, where the figure is correctly static) |
| Narration stopped part-way | Keep the current step, as decided on 2026-11-07 |
| Value of progressive reveal | **Owner to judge** from the TCP material. The earlier value check (seeded photosynthesis, rated 5) used hand-written content; this is the first live-content check |
| O2a writer timeout | **Raise to 8 s.** All 11 untimed calls finished within 8 s, and 3 of the 36 capped calls were lost at 6 s. Cost: up to 2 s more before DONE on slow calls. The alternative is option B (after DONE), which removes the delay but adds a store method and a client merge path |
| O2d one rewrite on rejection | **Now justified for steps only.** The single remaining stepped failure is one ungrounded label, 6/6 on the same lesson. Cost: a second ~4 s call on rejected proposals only. Measure before enabling generally |
| Speech provider | The owner checks the voice settings (Settings → voice preview). Narrated verification is blocked until then |
| O14 Ask about this | Separate; not a dependency of anything here |

## 6a. O2a and O2d applied (owner approved, 2026-11-07)

**Changes:**
* The writer timeout is 8 s per call.
* One retry, only for a **stepped** proposal that was rejected or lost its steps. It sends the earlier proposal, the reason, and the labels that are not in their step's unit. The worst case before DONE is 16 s, and only on that path.
* The prompts (en, zh) explain the retry fields.
* 5 new writer tests: retry with the failing labels; no retry for a static rejection; retry failures; the retry's own timeout.

**Replay** on real stored lessons, current prompts, all raw output kept (`replay_o2d.json`):

| Lesson | Result | Time |
|---|---|---|
| TCP Quiet lesson (7 units) | **Stepped figure accepted after one retry**, 2 of 3 attempts: SYN → SYN-ACK → ACK → Result, one step per unit 4–7 | 6.8 s and 7.4 s total (two calls of about 3.5 s) |
| TCP Quiet lesson, third attempt | Proposed no steps and an ungrounded label; rejected, no retry (by design) | 7.4 s |
| Photosynthesis | Accepted, correct shape (inputs → Photosynthesis → outputs) | 3.2 s |
| TCP (3 steps, one unit) | Accepted | 4.5 s |
| Vaccines | Accepted: Pathogen → Antigens → Lymphocytes → Antibodies | 3.5 s |
| Water cycle (zh) | Accepted | 3.3 s |
| Simile vs metaphor (control) | `no_figure` | 3.0 s |

**Quality note.** The retry fixed the invented "Connection Established" by using the unit's heading word "Result". That is grounded, but weak as a concept: the box names a section, not a state.

**Browser** (production build, real model, throwaway home):
* Two fresh TCP Quiet lessons produced no figure. One was a static proposal with an ungrounded label (`label_not_in_unit`, 3.3 s, no retry by design); the other was `no_figure` (1.8 s, an 11-unit lesson). Both lessons were intact.
* The accepted live-writer stepped record (from the replay) was inserted with its real lesson through the temp-home seed helper and opened in the browser. It rendered under unit 4, complete, as reading mode requires: 4 nodes, 3 edges, with matching description text.
* A step-by-step reveal driven by real narration remains unverified, because the speech provider fails (section 3).

## 7. Stage E status and what remains

The Phase 4 code exists. Still to do after the gates above:
- a live stepped figure generated inside a browser lesson (done in replay on a real lesson, section 6a);
- the real Quiet journey with audio, covering pause, resume, an earlier unit, supersession and reload;
- a committed Playwright journey;
- a screen-reader pass.

Owner decisions after this section was written (2026-11-07):
- **Back/Next controls: built.** See [rung2_backlog.md](rung2_backlog.md) Phase 4.
- **Ask about this (O14 option 1, range-free): built.** See [rung2_backlog.md](rung2_backlog.md) Phase 5.
- **Richer visuals:** design only, in [visual_vocabulary_proposal.md](visual_vocabulary_proposal.md); it waits for owner approval.
- **The crawler user agent is now `AVEN/1.0`.** The GitHub client and the video endpoint still send their own `DeepTutor/1.0` agents; they were not changed.

### 7a. Verification of the controls and Ask build

Each item below was run, and its output inspected:
- **Typecheck and ESLint** on the changed files: 0 errors. The 3 warnings are in `ChatWorkspace.tsx` lines the change did not touch.
- **`npm run build` and `perf:check`:** OK.
  - `/chat` is **1,044,970 bytes**, against the gate of under 1,044,992, which leaves a 22-byte margin. Before the static Ask forwarding it was 1,044,941.
  - The next static addition to `/chat` needs an offset first.
- **Focused tests:**
  - `selection-tutor-figure-question.spec.tsx`, 4 tests: the question is sent as a follow-up on an answered thread, with no `action`; it does not need the explain capability; automatic explain is unchanged; Retry keeps the question.
  - `lesson-figures-steps.spec.tsx`: learner step controls and Ask.
- **Not verified:** Back/Next and Ask in a production browser session with a real model, and a screen-reader pass on the live region and the Ask form.


## 8. Richer vocabulary: Proposals A (roles) and B (`sequence_lanes_v1`), 2026-11-07

Owner approved A and B, and kept icons out. Contract: [figure_slice_spec.md](figure_slice_spec.md) section 8b. Raw material (scratchpad, not committed):
- `live_results_b.json`: nine real lesson turns, every raw proposal, reason and latency;
- `replay_b1.json`: the same nine lesson texts with the revised prompt.

### 8.1 Live writer, nine real lessons (first prompt version)

| Lesson | Expected | Template | Result | Writer ms |
|---|---|---|---|---|
| Photosynthesis | flow with roles | flow | **accepted**: Light energy, Carbon dioxide, Water (input) → Photosynthesis (process) → Glucose, Oxygen (output) | 10,297 |
| Cellular respiration | flow with roles | flow | `label_unfit`: "Krebs cycle (Citric Acid Cycle)" needs three lines | 7,500 |
| TCP handshake | exchange | **flow** | accepted SYN → SYN-ACK → ACK, the old shape; a template miss | 4,110 |
| HTTP request/response | exchange | **flow** | `label_not_in_unit`: "Server Processing", with roles misused (request as input) | 3,640 |
| DNS lookup | exchange | exchange | `label_not_in_unit`: "IP address response" is not in the text | 3,750 |
| Simile vs metaphor (control) | none | none | `no_figure` | 3,406 |
| Client vs server (control) | no exchange | exchange | accepted request/response. The generated lesson does say "the client sends a request to the server … sends back a response", so this control did not test what it was meant to. | 4,157 |
| Prime number (control) | none | none | `no_figure` | 2,953 |
| Peer-to-peer (control) | none | flow | `label_not_in_unit`: a weak "Peers → Direct Connection → Data Exchange", refused by grounding | 3,469 |

Every turn completed, including all four rejections, so a figure failure never blocked a lesson.

### 8.2 One prompt revision, replayed on the same nine texts

The finding was that the writer drew message names as a flow even when the text said who sends what to whom. The revision adds one rule to both prompts: when the text names sender and recipient, draw the exchange, not a flow of message names, and a request or a response is never an input, process or output.

| Lesson | Before | After |
|---|---|---|
| Photosynthesis | roles, accepted | the same, accepted (7,531 ms) |
| Cellular respiration | `label_unfit` | `label_unfit` |
| TCP | flow, accepted | **exchange, accepted**: client → server SYN, server → client SYN-ACK, client → server ACK. The model gave all three steps the same unit (`steps_units`); the retry repeated it, so the static exchange was kept by design. |
| HTTP | flow, rejected | flow again, rejected (`label_not_in_unit`): the new sentence was ignored |
| DNS | exchange, rejected | exchange, accepted, but only one message (computer → DNS resolver: DNS query). Grounded but thin. |
| Simile, prime | `no_figure` | `no_figure` |
| Client vs server | exchange | exchange (same as before) |
| Peer-to-peer | weak flow, rejected | **`no_figure`** |

**Quality, kept apart from acceptance:**
- **Photosynthesis roles:** semantically right and useful; the roles match the text.
- **TCP exchange:** right, and it carries the one fact the old flow lost, who sends each message. In the live lesson, the server-to-client direction of SYN-ACK is implied ("the server responds"), not stated with a recipient.
- **DNS:** one arrow adds little beyond the sentence.
- **Client vs server:** two arrows that restate one sentence; low added value.
- **Text versions:** each states the same meaning as the drawing.

No learning effect is claimed.

**Not fixed, recommended next:**
- The model still repeats one unit across steps for a lesson that explains everything in one unit. A sentence such as "each step has a different unit_id" would be one more prompt change and needs its own replay.
- HTTP is still mis-templated.
- A stepped live exchange has not been produced yet.

### 8.3 Browser (production build, real stack, throwaway home, figures flag by environment)

Seeded with the live-generated records and their real lessons, plus fixtures for stepped reveal:
- **Live photosynthesis:** notched inputs, a double-bordered process, pointed outputs and a key ("Input / Process / Output"). The description and the text version name each role once. No line needed compression.
- **Live TCP exchange:** two lanes with dashed lifelines; arrows at x 92 → 300, 300 → 92, 92 → 300, matching sender and recipient. The text version reads "Participants: Client and Server; Client sends SYN to Server; …".
- **Stepped exchange (fixture):** through the learner controls, steps 1 → 2 → 3 → complete. Only revealed messages are in the DOM; no lane or message moved, and the SVG height stayed fixed. "New" and a heavier arrow mark the step's message, and the live region reads "Step k of 3" (polite). A real Enter on the focused Next button advanced the step, and focus stayed on Next.
- **375 px:** no page-level horizontal scroll. A three-lane exchange (600 px) scrolls sideways inside its region, so the middle rows are off-screen until scrolled. This is the existing "scroll, never shrink" rule, and the text version lists every message.
- **Defect found and fixed:** the Ask picker listed "query" and "answer" twice for the three-lane lookup. Messages are now named by their sentence ("browser sends query to resolver"), which also frames the question. This is covered by the lanes spec; the browser check of the picker predates the fix.
- **Unrelated observation:** a direct load of a session URL sometimes showed "Failed to load session" until Retry, at desktop and phone sizes. Not investigated.

**Not verified:** a screen-reader pass (only DOM semantics were checked), narration-driven reveal with real audio (the speech provider still fails), and a live browser lesson that generates an exchange end to end. The live writer ran through real turns in-process (8.1), and its records were then shown in the browser.

### 8.4 One more prompt rule: a different unit for every step (2026-11-07)

The rule added to both prompts (en, zh): every step has a different `unit_id`, in lesson order, and two steps never share a unit. It addresses 8.2's open item: TCP's three steps all named one unit (`steps_units`), and the retry repeated the mistake. The replay uses the same nine texts; raw output is in `replay_b2.json` in the scratchpad.

| Lesson | 8.2 | 8.4 |
|---|---|---|
| Photosynthesis | roles, accepted | roles, accepted (6,922 ms) |
| Cellular respiration | `label_unfit` | `column_range` (a 7-column chain; a different wrong answer, not caused by this rule) |
| TCP | exchange, accepted after a wasted retry (steps dropped) | **exchange, accepted on the first call** with no `steps`, which is right because the lesson explains all three messages in one unit (2,688 ms, down from two calls) |
| HTTP | `label_not_in_unit` | `label_not_in_unit` |
| DNS | exchange, one message | the same |
| Simile, prime, peer-to-peer | `no_figure` | `no_figure` |
| Client vs server | exchange, request/response | the same |

Result: the rule removed the repeated-unit steps and the retry they caused, and changed no other outcome. A stepped live exchange still has not appeared, because none of these lessons spreads an exchange across units. That depends on the lesson text, not on the writer. HTTP is still mis-templated.
