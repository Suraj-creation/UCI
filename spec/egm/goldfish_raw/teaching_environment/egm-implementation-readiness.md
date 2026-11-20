<!-- Raw reviewer report. Reviewer: egm-implementation-readiness (Implementation Readiness Brainstormer). Task/agent id: ad91e08bdba4faf7d. tool_uses: 26, duration_ms: 485208. Status: completed. Written verbatim by synthesizer. -->

# Implementation Readiness (BRAINSTORM) review: concepts_brief_teaching_environment.md

Reviewer lens: migration, backward compatibility, rollout and rollback. The owner asked for a wider review, so Part B covers the rest.

**What I read.** The brief, all three evidence files, and the repo files listed below. I never opened `.env` or `data/`. I did not read `ChatMessageList.tsx`, `ChatWorkspace.tsx`, `SessionViewerPanel.tsx` or `FREE_TIER_DEPLOYMENT.md` myself. Claims about them rest on `repo_evidence.md`, which I treat as PARTIAL.

**Repo files read for verification**
- `explanation.ts:147-175` and `explanation-types.ts:6-22` (web/features/chat/model)
- `deeptutor/services/session/learning_experience.py` (full) and `learning_mode.py:9-115`
- `deeptutor/capabilities/lesson/explainer.py` (full) and `deeptutor/capabilities/lesson/units.py:1-80`
- `deeptutor/services/session/event_preview.py:14-47`
- `deeptutor/visualizers/protocol.py:1-60`
- `web/scripts/route_budgets.mjs:13-14` and `web/package.json`
- `runtime_settings.py:34-55`
- `spec/egm/conversational_explainer_i8_results.md:1-40`
- `sqlite_store.py` schema and migration lines

---

## Part A. Migration and backward-compatibility risks

### A1. Major. Adding a board target kind to the checkpoint breaks rollback silently
**Dimension:** Migration & Backward Compatibility.

**Hazard:**
- The checkpoint is closed. `CheckpointTarget.kind: Literal["home_unit"]`, `extra="forbid", strict=True`, and `v: Literal[1]` (`learning_experience.py:38,49,119`).
- `_checkpoint()` swallows any validation failure and returns `None` (`learning_mode.py:72-76`).
- The checkpoint already carries only `home_unit`. `exploration_answer` exists in the coordinator but not in the durable slice. This is the existing precedent.
- The brief (section 2, "Where does the learner point?") treats the target kind as touching "four places", checkpoint included. If a board kind or board field is written into `preferences.learning_experience`, an older build reading it returns `None`. The learner silently loses Quiet or Interactive mode and resume position.
- The write is a compare-and-swap, so a rolled-back build may also overwrite it.

**Requirement for the brief or PRD:**
- State that the board never enters `learning_experience`. The checkpoint stays `v:1` and `home_unit`-only. A board target is client-session state only, like `exploration_answer` today.
- If a durable board pointer is ever needed, use a separate preferences key.
- Alternatively, ship a tolerant reader first (older builds ignore unknown keys) and the writer in a later release.
- Rollback is "feature flag off". It must leave every existing checkpoint valid.

### A2. Major. Concept ids are unstable, and the brief ties board operations to them
**Dimension:** Migration & Backward Compatibility.

**Hazard:**
- Section 5 ties proposals to `lu1` ids [V]. That fact is real but incomplete.
- `unit_id = "{ordinal}-{sha256(normalized text)[:8]}"` and `lu1` is a pure function of the stored message text (`units.py:1-12,69-75`).
- Regeneration, edit-branching (`parent_message_id`), or any `lu1` change (`CONTRACT` bump, "mirror in TS port") gives different ids. Board operations or element metadata keyed to the old ids become orphaned or mis-attached.
- The brief's "log of accepted operations tied to concept ids" has no behavior for this case.

**Requirement:**
- Key board data to `(sessionId, messageId, contentRevision, unitId)`, which is exactly what `ExplanationSource` already carries (`explanation-types.ts:5`).
- State that a revision mismatch means the board is shown as archived or read-only.
- Never remap ids across revisions. Any `lu1` bump must declare board data stale.

### A3. Major. Storage has no schema versioning, so the board payload needs its own
**Dimension:** Migration & Backward Compatibility.

**Hazard:**
- `sqlite_store.py` migrates ad hoc with `CREATE TABLE IF NOT EXISTS` and `ALTER TABLE ADD COLUMN`. There is no `user_version` or version table.
- A new additive table is safe on SQLite. PocketBase lacks narration and CAS operations, so the Explainer, and therefore the board, cannot run there (`sessions.py:87-92` per evidence). The brief does not say so.
- The operation vocabulary (add shape, connect, reveal step and so on) will change. Logs written under vocabulary v1 and replayed by v2 code, or the reverse after rollback, will break unless versioned.

**Requirement:**
- Every stored board record carries `schema_version` and `vocab_version`.
- Replay tolerates unknown ops by skipping them and showing the text equivalent.
- Validate on read as well as on write.
- Add the table additively. A rollback leaves the table in place and ignored.
- Declare the PocketBase non-support explicitly.

### A4. Major. Board payload transport and preview truncation
**Dimension:** Migration & Backward Compatibility.

**Hazard:**
- The brief correctly notes the 200-event / 128 KB preview and that only `ask_user` and `mastery_question` are protected (`event_preview.py:14-15,36`) [V, I confirmed].
- It leaves open the choice between riding in events and a separate read path.
- Adding a stream event type means editing `core/stream.py` and `turn_protocol.py` (both `extra="forbid"`) and regenerating contracts. Older cached web bundles then break on the unknown type.

**Requirement:**
- Do not add a stream event type.
- Use `metadata` keys, or the precedent already in the repo: lesson units are stored in message metadata (`lesson_units_metadata`, `units.py:233`; `explorations.py:44`).
- Store the board plan beside the units, per message.
- Verify that message `metadata_json` is not preview-truncated. I mark that [U].
- Old clients must ignore the metadata key and show the transcript text.

### A5. Major. Rollout flags: the brief inherits a contradictory base-state picture
**Dimension:** Migration & Backward Compatibility.

**Hazard:**
- The brief says "base not released [V]", citing `i8_results.md`. That doc says Quiet production flags remain off and Interactive is "hard disabled".
- Code says otherwise. All seven `lesson_experience` flags default `True`, including `quiet` and `interactive` (`runtime_settings.py:44-52`). `learning_mode.py` accepts both modes. The repo evidence already records this.
- The base is code-enabled for everyone and not release-qualified. The brief reports only half of that.
- A board stacked on default-on flags would ship to every deployment unless it has its own flag.

**Requirement:**
- The board gets its own flag, default OFF, under `lesson_experience` or a sibling key.
- Say in the brief that it depends on the `explainer` and `generation` flags.
- State the rollback as "flag off leaves transcripts and narration unchanged".
- List the doc/code conflict (i8 vs `runtime_settings.py`) as an open item rather than citing the doc as fact.

### A6. Major. Where does the single writer live? The brief and the coordinator conflict
**Dimension:** Rollout & Rollback Safety.

**Hazard:**
- The coordinator is page-local and client-authoritative ("Page-local ownership only... performs no I/O", `explanation.ts:21`). Intent tokens and epochs exist only in the browser.
- The brief puts supersession on a "board executor" (section 2) and describes it as deterministic code that records revisions (section 4), with persistence in server SQLite.
- A server-side executor cannot see the epoch or intent token. A client-side executor means the server log is written by the browser. That creates two authorities, and multi-tab and reload cases with no server-side CAS for the board. The checkpoint's CAS is 64 KB and cannot hold it.

**Requirement:**
- Split the roles explicitly. The server validates schema and size at plan time. The client applies the reveal, fenced by the coordinator token. Server storage holds only the immutable plan.
- A mutable revisioned log appears only if learner drawing is adopted (see B6).
- Define reload behavior. Existing behavior: reload "remains silent" and never auto-resumes. The board should come back to the last-accepted step, not replay.

### A7. Nit. "/chat at 1020/1020" is labeled [V] but is documentation
- `route_budgets.mjs:13-14` verifies the budget (1,020 KB). The current usage figure comes from `interactive_20261102_implementation.md`. The i8 doc says 1,003.
- The script counts only chunks present in server HTML, so a lazy Excalidraw chunk is not counted. The budget mainly constrains static changes: the mount point, target-kind plumbing, and any eager import of the plan validator.
- Relabel it [V-doc, PARTIAL]. Reword the risk as "static code added to ChatWorkspace has no headroom".

---

## Part B. Broader findings (owner review questions)

### B1. Blocker. The brief misdescribes the "Explainer" and never says where visual intent is decided
**Evidence:**
- Section 5 says "The Explainer decides what to teach and when to ask for a visual". Section 4 says the Explainer "acts as planner: its output says which representation, if any, a concept needs".
- In the repo, the narration "Explainer" (`explainer.py:1-55`) is one bounded completion with no tools and 1800 max tokens. Its only inputs are `language, delivery_role, maximum_characters, question, target`, where `target` is the text.
- Lesson sequence and concepts come from the lesson loop prompt that generates the markdown (`lesson/loop.py`), then from the pure-text `lu1` splitter.
- `ExplanationRequest` is references-only and `extra="forbid"`.
- So the narrator cannot see a board and cannot decide a visual. Nothing owns the decision "this unit needs a diagram". "Preserve the existing Explainer architecture" and "Explainer as planner" are in tension.

**Recommendation:**
- Rewrite sections 4 and 5 against the real structure: lesson generation, `lu1` units, narration, coordinator.
- Pick where the visual directive comes from. The cheapest option is the lesson generation call, which emits a typed plan block per unit. Otherwise it is a second call. This must be decided before E2 can be specified.
- Label the current statements [P] or [U].
- State how the narrator learns what is on the board. Without that, "point at this element" cannot work. Evidence section 1.3 item 3 already notes the blindness.

### B2. Major. The brief does not mention the existing typed-visualization machinery, which is the nearest competitor to the board
**Evidence:**
- The repo has a `visualize` capability and `submit_visualization` tool. `deeptutor/visualizers/protocol.py` holds a manifest registry and schema validation with a retry loop.
- It has built-ins for svg, mermaid, mindmap, chartjs, html, geogebra and manim, plus sandboxed-iframe plugins.
- Rendering is by `VisualizationViewer.tsx` (per `repo_evidence.md` section 3). It is gated by `msg.capability === "visualize"` (`ChatMessageList.tsx:831-834`, per evidence).
- The brief searches for "visualiz" only as the unrelated Generative UI mention. Concept B ("typed representation panel") and the "deterministic graph and equation lane" in Concept C re-describe this registry without saying so.
- There is a repo-vs-doc conflict to report. `FREE_TIER_DEPLOYMENT.md:17` says Generative UI is "design work, not shipped runtime", yet visualizer code exists in the repo. I cannot tell from the brief whether the owner counts it as part of the deferred proposal. The brief must not assume either way. I treat none of the 27 findings as resolved.

**Recommendation:**
- Add a section answering "what does the board lane do that `submit_visualization` plus the validated envelope does not?" Candidate answers: step-wise reveal bound to units, persistence beside units, and highlight/pointing.
- Name explicitly what is reused versus new. Keep the Generative UI separation honest: say "the existing visualizer registry is in the repo; its relationship to the deferred proposal is unresolved".

### B3. Major. The flagship scenario tests the structured lane, not Excalidraw, and the benefit test has a confound
**Evidence:**
- Brief section 2 and section 13: backpropagation is mostly graph plus equations. Excalidraw has no math and no layout (evidence file section 3 and 5.1).
- Backprop is a good teaching test for a deterministic graph. It cannot show that a live board beats alternatives.
- Section 14's E5 compares only "board vs existing Explainer". That confounds "has a diagram" with "diagram built live". The pedagogy file says drawing-in-sync benefits are subtle and short-lab (A5: Fiorella and Mayer, one topic). Hand-visible only helped in one condition.

**Recommendation:**
- Use three arms: (a) the existing Explainer with text, KaTeX and Mermaid; (b) the same plus a pre-built static diagram, step-highlighted per unit; (c) the live board.
- Pre-register a kill condition: if (b) matches (c) on a comprehension check and on interruption recovery, ship (b) and stop.
- Add falsifiers for backprop specifically. Arithmetic error rate caught by code. Rate of "board not drawn when it should be". Number of broken or stale steps after interruption.
- Admit E5 cannot reach statistical power on a free-tier project. Describe it as a qualitative trial with a small participant set, and say so up front.

### B4. Major. Excalidraw cannot be "only a lane" on the brief's own evidence
**Evidence:**
- By the brief's own table, every scenario has a better deterministic owner. Network graph: React Flow, or SVG with dagre/ELK. Equations: KaTeX. Flowchart and photosynthesis: Mermaid. Geometry circle: GeoGebra (existing component, license question) or JSXGraph. Plots: Chart.js. That leaves "circling, arrows, learner drawing".
- Circling and arrows are a highlight op on deterministic SVG nodes. They need no canvas dependency.
- Learner drawing has no read-back path. The brief's own open decision says "how a learner's drawing is read back by the Explainer". `pedagogy_and_patterns.md` A6 and A7 say unguided drawing is not reliably helpful and model reading of sketches is error-prone.
- Costs listed: 46.8 MB unpacked, Next 16 + Turbopack unknown (#9907 on Next 15.5), no screen-reader support, CDN fonts, and the `link`, `embeddable` and `image` risks.
- Also, E1 comes first in the owner's next decision, so the weakest-justified spike is proposed before the strongest.

**Recommendation:**
- Reclassify Excalidraw as "deferred until a learner-drawing requirement with a read-back design exists". Do not spend E1 now.
- Reorder experiments to E3 first (free, no model), then E2, then E4. E1 only if sketch/annotation survives the previous steps.

### B5. Major. The multi-agent and board-log machinery is more than the evidence supports
**Evidence:**
- The concurrency rule (sections 4 and 7: log, executor, revision counter, "author" field, source references) solves conflicting writes between parallel specialists. The brief itself rejects those writers. With the Explainer driving a single sequential reveal, the single writer is the renderer.
- Gpt-4.1-mini is the only model, so "specialists" are the same model with different prompts. Parallel research and drawing buy latency, not capability. Parallel tool calls inside one chat-loop round already exist (`tool_dispatch.py:331`) [V per evidence].
- The existing precedent for per-unit structured data stored beside the message is `lesson_units_metadata`.
- The real latency bottleneck is the whole-clip TTS pipeline, not drafting.

**Recommendation:**
- Make the first design "board plan per unit, stored in message metadata, validated server-side, rendered client-side, revealed up to unit k". The state is then a pure function of the current unit. Interruption is handled by the existing coordinator, with no executor, revision store or operation log.
- Reserve the log and revision counter for the day a learner drawing or a second writer exists.
- Say plainly that the "Verifier", "Layout compiler", "Board executor" and "Content specialists" rows are functions, not roles. Strike any language that implies agents.
- Cost: today each unit already costs a narration call (up to 1800 tokens, one retry). A separate board-plan call per unit, plus a verifier, multiplies Azure usage. `FREE_TIER_DEPLOYMENT.md:52` says AI calls are not free. Set a per-lesson call budget in the brief.

### B6. Major. Do not add a new explanation target kind for "learner points at an element"
**Evidence:**
- The brief marks it [P], and the evidence confirms it touches `validRender`, `sameTarget`, the checkpoint, and `ExplanationRequest.target_kind`. See A1.
- Existing seams already carry a selection into a question. `selection_actions` is a lesson flag, and the Little Aven selection-tutor path creates an `exploration_answer` from a text quote.

**Recommendation:**
- A click on a node should produce a text quote or reference ("node h2 in step 3") that goes through the selection path. This needs no new target kind, schema or contract regeneration.
- If that fails the test, justify the new kind with the A1 requirements.

### B7. Major. Security: the brief covers Excalidraw's raw elements but not the persisted-replay path or the non-Excalidraw lane
**Evidence:**
- The brief says "never accept raw elements from the model", which is correct. The evidence file lists more to forbid: `embeddable`, `iframe`, `freedraw`, `link`, `image`/`fileId` and raw `customData`. It also notes a Mermaid XSS history (CVE-2025-54881, fixed in 0.18.1) and `isLocalLink` substring matching. The brief mentions none of these.
- It does not address stored-then-replayed content. A board log or plan persists. A payload accepted under an old validator is replayed under a new one, and old data may bypass new rules.
- It does not address the structured lane: model-supplied labels and KaTeX strings rendered in SVG or React Flow nodes.
- The brief also misses owner scoping. Stores are per user (`StoreScope`, `data/users/<uid>`).

**Recommendation:**
- Validate on write and on read, with the allowed vocabulary pinned by `vocab_version`.
- Text only (no HTML) for labels.
- Run KaTeX with trust off and size limits.
- Per-user scoped storage, like attachments and workspace items.
- Cap ops per step, elements per scene, and text length.

### B8. Major. Accessibility and Quiet mode: the board adds visual dependence to an audio-first feature
**Evidence:**
- Quiet and Interactive are audio modes. `i8_results.md` records that screen-reader and physical-device qualification of the base is not done.
- The brief offers a transcript text equivalent as a mitigation for the Excalidraw gap.

**Recommendation:**
- Make "every board step has a text equivalent that the narration actually carries" a requirement, not a mitigation.
- Define the audio-only case: a learner who is not looking must lose nothing.
- Note that the deterministic SVG lane yields real DOM text for free, which is an argument against a canvas.

### B9. Major. Verification must be fixed server-side code, not model code run through `exec`
**Evidence:**
- The brief's verifier computes the forward and backward values in Python (sections 4 and 8). The `exec` tool defaults host subprocess allowed (`sandbox_allow_subprocess: True`, `runtime_settings.py:37`), with a deny-list (`exec_tool.py:15-24`).

**Recommendation:**
- Say the verifier is a hand-written, reviewed function that takes the plan's parameters. Model-written code is not run for verification.
- It should also run before reveal, with the unverified element shown flagged or not shown (the brief already says this).

### B10. Label audit
Repo evidence is authoritative where it conflicts.

| Location | Issue |
| --- | --- |
| Overview points 3 and 4 | Unlabeled. "Code does the geometry, the model does the meaning" is [H] and [U], because gpt-4.1-mini plan validity is untested (E2). The statement about Excalidraw's gaps is [X]. |
| Section 4, Explainer row | "Also acts as planner" is marked [P] but misdescribes [V] code. See B1. |
| Section 5 first sentence | Unlabeled and not true of the current code. See B1. |
| Section 3, Equations row | "KaTeX in `web/package.json`" is slightly wrong. `package.json` has `rehype-katex` only, and math is per-renderer opt-in (`enableMath`). KaTeX inside SVG or node labels is [U]. |
| Section 3, Charts and Flowcharts | The Chart.js [V] is true, but only through the one-shot `VisualizationViewer`. "Function plots via a small plotting library" is [P] and unlabeled. |
| Owner list of "Cytoscape" | Not an in-use component. It is declared in `package.json` and aliased in `next.config.js`, never imported. The brief does not claim it. Do not treat it as available. |
| Section 10 and 14, route budget | See A7. |
| Section 10, "Interactive mode is manual clip capture [V]" | The cited doc is accurate, but the base-state conflict (A5) is not reported. |
| Section 8, diagram error rates | "28 to 68 percent context-inconsistency, 4 to 20 percent hallucination" is a range across prompt configurations and two models, on Graphviz diagrams (GPT-4o and o3). The brief attributes it to model alone. It is [X]; keep, but fix the framing. |
| Section 7, persistence | [V] is true for SQLite. The PocketBase exclusion is omitted. |

Labels are otherwise used consistently. I found no external claim presented as [V] except those above.

### B11. Overlooked ideas worth adding to the brief
1. **Parametric widget instead of model drawing.** Register a "computation graph" visualizer through the existing plugin registry. The model supplies only layer sizes, weights and step labels. Forward and backward states are computed in code. This is the strongest "deterministic beats generated" answer for backpropagation.
2. **Units as the progression atom.** `lu1` already has formula and diagram kinds, and "Continue" already gates the next batch (`explanation.ts:507-516`). Make the board step an attachment to a unit, so pacing needs no new mechanism.
3. **Pointing as highlight.** Highlight by stable node id on SVG, with a text cue in the narration. This is the signaling guidance from the pedagogy file, at no dependency cost.
4. **"Often choose not to draw."** The brief says this in section 1 but proposes no mechanism or measure. Track the draw rate and include a no-draw arm.
5. **Expertise reversal.** The pedagogy file says over-scaffolding strong learners hurts. The brief has no learner model. Even a per-session "skip visual" control satisfies it.

---

## Summary
- **Blocker (1):** B1. The brief builds on a planner role the repo does not have, and does not locate the visual decision.
- **Major:** A1 to A6 and B2 to B9. The most important are:
  - Do not touch the checkpoint (A1).
  - Key board data to message revision, not bare ids (A2).
  - Resolve where the single writer lives given a client-authoritative coordinator (A6).
  - Name the existing visualizer registry (B2).
  - Use a three-arm test with a kill condition (B3).
  - Drop Excalidraw and E1 from the first step (B4).
  - Collapse the log and executor into per-unit stored plans (B5).
- **Nit:** A7 and part of B10.

The brief's core instincts hold up against the repo: one teacher, one writer, code does geometry, no new framework. Its weakest point is the claim that the current Explainer can act as planner and owner of the board. The repo's Explainer cannot. The cheapest consistent design is a per-unit, server-validated, message-attached plan revealed by the existing coordinator and Continue gate.
