# Pedagogy evidence, existing systems, and multi-agent write patterns

Research for the DeepTutor teaching-environment brainstorm: narration plus a synchronized visual workspace
(whiteboard / diagrams / math / code) built live by specialist agents.
Access date: 2026-11-04. Tools used: WebSearch + WebFetch only. Nothing installed, nothing cloned.

## 0. Labeling convention (read first)

- VERIFIED = I fetched the page in this session and read the claim in its text.
- UNVERIFIED-S = seen only in a web-search result summary or a secondary blog; the primary was not read.
- UNVERIFIED-M = recalled from background knowledge, no source opened this session.
- INFERENCE = my design reasoning built on the evidence; not a finding of any paper.
- Effect sizes appear only where a source showed one. Different reviews give different numbers for the
  same principle (coherence is 0.70 in one and 0.86 in another); always cite number + review + year.
- Several publisher pages (Springer, ScienceDirect) blocked fetches (redirect to a cookie/auth endpoint),
  so many meta-analytic numbers below are UNVERIFIED-S. That is a limitation of this pass, not of the literature.

---

# PART A. Learning science

## A1. Mayer's multimedia principles: what they say, and the numbers I could find

Source for the list of principles (VERIFIED as a secondary blog, definitions only):
https://lucidea.com/blog/mayers-12-principles-of-multimedia-learning

| Principle | One-line rule | Effect-size evidence found | Label |
|---|---|---|---|
| Multimedia | Words + pictures beat words alone | Text+diagrams "strong and consistent" across factual, inference, transfer outcomes; no per-principle number | UNVERIFIED-S (blog summary of a meta-analysis) https://carlhendrick.substack.com/p/which-multimedia-strategies-actually |
| Coherence | Cut extraneous material | Median d = 0.86 (Mayer, Cambridge Handbook ch., 2014 ed.; 23/23 or 16/16 tests positive, counts differ by edition). Mayer (2017) review: d = 0.70 | UNVERIFIED-S https://www.cambridge.org/core/services/aop-cambridge-core/content/view/CD5B7AE1279A9AB81F8EEBB53DBEC86E |
| Signaling | Cue the essential material and its organization | Median d = 0.41 (24/28 tests, Handbook ch.). Mayer 2017: d = 0.46. Alpizar, Adesope & Wong (2020) meta-analysis: d = .38, 29 studies, N = 2726. Richter, Scheiter & Eitel (2016): r = .17, moderated by prior knowledge | UNVERIFIED-S (search summaries) |
| Spatial contiguity | Put corresponding words and pictures near each other | Handbook ch. median d = 1.22 (9/9 tests). Ginns (2006) meta-analysis (50 studies): split-attention d = 0.85 [0.68, 1.02] as quoted by Beege et al. 2019 | UNVERIFIED-S https://www.frontiersin.org/journals/education/articles/10.3389/feduc.2019.00086/pdf |
| Temporal contiguity | Present narration and its picture simultaneously, not in sequence | Part of Ginns (2006) combined contiguity meta-analysis; no separate number seen | UNVERIFIED-S |
| Redundancy | Graphics + narration, not graphics + narration + identical on-screen text | Mayer 2017 review: d = 0.87 | UNVERIFIED-S |
| Segmenting | Break a continuous lesson into learner-paced parts | Mayer 2017: d = 0.70. Rey et al. (2019, Educ. Psych. Review 31, 389-419): 56 investigations, 88 comparisons, "small to medium" effects for retention and transfer; segmentation lowered overall cognitive load and raised learning time; high-prior-knowledge learners benefited more for retention | UNVERIFIED-S https://is.tuebingen.mpg.de/publications/rey2018segmenting (fetch failed: certificate error) |
| Pre-training | Teach key terms/components before the dynamic lesson | Mayer 2017: d = 0.46 | UNVERIFIED-S |
| Modality | Narration + graphics beats on-screen text + graphics | Mayer 2017: d = 0.72. Fiorella & Mayer (2022) median d = 0.65. Wang, Xie & Li (2016) report smaller: retention d = 0.24, transfer d = 0.25 | UNVERIFIED-S https://journal.psych.ac.cn/adps/EN/Y2016/V24/I3/335 |
| Personalization / Voice | Conversational wording; human-like voice | Personalization is among the largest effects in a corpus meta-analysis (no number extracted) | UNVERIFIED-S |

Meta-analysis of Mayer's own corpus (blog summary; the meta-analysis itself was not read):
- Overall g = 0.37, "medium", Mayer-lab multimedia studies 1990-2022. Larger for university/medical learners and
  STEM/medical content. Effects declined slightly by publication year. VR showed no significant advantage.
  Animation was "spottier" (helped more on inference and transfer). UNVERIFIED-S.
  https://carlhendrick.substack.com/p/which-multimedia-strategies-actually (page read: VERIFIED that the blog says this; the
  underlying meta-analysis authors/journal were NOT named on the page).
- A search summary of the same corpus work reports 92 articles / 591 effects, largest effects for removing seductive
  detail, modality, personalization, multimedia, sentence-level coherence, self-explanation. UNVERIFIED-S.
  https://par.nsf.gov/biblio/10637927

Important caveat on provenance: most principle effect sizes come from Mayer-lab experiments, small short-lab
studies with college students and immediate posttests. Treat as directional, not as production-grade predictions.

Boundary conditions reported alongside the numbers (UNVERIFIED-S): several principles are stronger for
low-prior-knowledge learners (Mayer 2017 summary; Richter et al. 2016 for signaling; Rey et al. 2019 reverse pattern for
segmenting retention, which is why "novices need X" is not uniform).

## A2. Split attention, cognitive load, and what they imply for a canvas + voice product

- Split-attention: when learners must mentally integrate two separated sources (diagram here, text there), extraneous load
  rises; fixing it means integrating or aligning them (spatial contiguity above, Ginns 2006). UNVERIFIED-M for Chandler &
  Sweller 1991 original; Ginns number UNVERIFIED-S above.
- Load types (intrinsic / extraneous / germane) per cognitive load theory: UNVERIFIED-M (Sweller; Mayer & Moreno 2003).
  The product-relevant point: intrinsic load is set by the content's element interactivity; the tutor controls
  extraneous load (layout, redundancy, timing) and can spend freed capacity on generative activity.
- Narration vs text: the modality principle exists because the visual channel is already loaded by the diagram.
  Narration + diagram uses both channels; narration + on-screen paragraph overloads the visual channel (redundancy).
- The canvas is therefore not "extra information"; every element added is a candidate source of extraneous load unless
  it is mentioned, cued, or needed for the next step (coherence).

## A3. Expertise-reversal effect

- Claim: instructional design that helps novices (e.g., full worked examples, redundant explanations, step-by-step visuals)
  loses value or hurts as learner knowledge grows; the usual remedy is fading or learner-tailored adaptivity.
  Sources: Kalyuga, Ayres, Chandler & Sweller (2003, Educational Psychologist) and Kalyuga (2007, Educ. Psych. Review 19,
  509-539), cited in https://en.wikipedia.org/wiki/Expertise_reversal_effect and a search summary. UNVERIFIED-S.
- Adaptive fading (adjusting fading to the learner) beat fixed fading in Salden et al. (2010, Instructional Science), as
  summarized in the search result. UNVERIFIED-S. https://link.springer.com/doi/10.1007/s11251-009-9107-8
- Counter-evidence: in a less-structured legal-case task, worked examples helped both novice and advanced students and no
  expertise reversal appeared (Nievelstein et al. 2013, https://research-portal.uu.nl/en/publications/the-worked-example-and-expertise-reversal-effect-in-less-structur/).
  UNVERIFIED-S (abstract-level only). So reversal is robust mainly for well-structured tasks (mechanics, math procedures).
- Directly relevant observation in the drawing literature: in Fiorella & Mayer's Doppler-effect study, watching an instructor
  draw helped low-prior-knowledge students; with only the hand visible it helped both low and high prior knowledge; high
  prior knowledge saw no benefit when the body was visible. VERIFIED (as described by the researcher)
  https://learningscientists.org/blog/2017/1/24-1
- INFERENCE: the tutor needs a learner model of prior knowledge (even a coarse one) to decide how much to draw, and should
  be able to skip scaffolds for learners who show competence. Systems that always narrate+draw everything are
  predicted to over-scaffold stronger learners.

## A4. Worked examples and fading

- Worked-example effect: studying solved problems beats equivalent problem-solving for novices (Sweller & Cooper 1985
  UNVERIFIED-M). Fading = progressively removing solved steps so the learner completes more of them (Renkl & Atkinson
  UNVERIFIED-M; Salden et al. 2010 above for adaptivity).
- One search summary notes a meta-analysis finding that instructional explanations added to example-based learning had
  minimal benefit (UNVERIFIED-S, source: https://link.springer.com/doi/10.1007/s10648-010-9136-5, abstract not read).
- INFERENCE for the product: a "tutor draws a worked example, then hands the pen back for the next step" cycle matches
  fading. The artifact to design for is the step boundary, not the full solution.

## A5. Dynamic (animation) vs static visualizations; pacing and learner control

Evidence on animation:
- Hoffler & Leutner (2007): first meta-analysis, 26 studies / 76 comparisons, overall d = 0.37 favoring animation/video.
  UNVERIFIED-S https://access.archive-ouverte.unige.ch/access/metadata/75bf6876-cb91-4e2c-8ac6-9d0767449449/download
- Berney & Betrancourt (2016): updated meta-analysis, overall Hedges g = 0.226 favoring animation; stated the question
  should be "when and why", not "whether". UNVERIFIED-S (same Geneva archive source and https://tecfa.unige.ch/perso/sandra/pdf/Earli2016_berney_betrancourt_FINAL.pdf)
- Ploetzner, Berney & Betrancourt re-analysis (Instructional Science 2021): animation beat static pictures when the learner had
  to learn the specifics of change: g = 0.340 (simple changes), g = 0.647 (complex changes); when change specifics did not
  matter, g = 0.043 (null). UNVERIFIED-S https://link.springer.com/article/10.1007/s11251-021-09541-w (fetch blocked).
- Takeaway (INFERENCE): animate/reveal progressively only when time/process/change is the thing being taught
  (Doppler wave, recursion call stack, proof development, force vectors changing). For static structure (a labelled
  anatomy diagram, a taxonomy), a static graphic plus cueing is likely as good, and cheaper.

Evidence on instructor drawing (closest analogue to "tutor draws live"):
- Fiorella & Mayer (2016): same narrated Doppler lesson; learners who watched the instructor draw the diagrams outperformed
  those who saw already-drawn diagrams on transfer tests ("dynamic drawing principle"). Drawn on a tablet with no hand visible:
  no better than pre-drawn. VERIFIED as relayed by the author: https://learningscientists.org/blog/2017/1/24-1.
  Authors note short lab studies, one topic, "relatively subtle" effects. The hand as an attention cue is a hypothesis,
  not a tested result.
- Mayer, Fiorella & Stull (2020) name the dynamic drawing principle; Fiorella, Stull, Kuhlmann & Mayer (2020, kidney lesson)
  found viewing dynamically generated drawings then explaining aloud worked best. UNVERIFIED-S
  https://ecrhub.org/publications/fostering-generative-learning-video-lessons-benefits-instructor-generated-drawings-and
- One variant (animation, Experiment 5 in Fiorella's dissertation work) did not significantly beat static diagrams.
  UNVERIFIED-S (same search result).

Evidence on pacing / learner control:
- Mayer & Chandler (2001, J. Educ. Psych. 93(2), 390-397): a ~140 s lightning lesson in segmented vs continuous form; the
  segmented-first group did better on transfer but not recall. UNVERIFIED-S (search summary). Caveat noted there: many
  segmenting studies compare system pauses with continuous video without user control, so "segmenting" and "learner
  control" are partly confounded.
- Rey et al. (2019) segmenting meta-analysis: small-to-medium retention/transfer effects (above). UNVERIFIED-S.
- INFERENCE: the safest default is system-chunked reveal with learner "continue / go back / slow down" affordances, with
  the tutor pausing at chunk boundaries and not speaking over an unfinished draw.

Evidence on video pacing in the wild (UNVERIFIED-S): arXiv 2505.01753 "From Formulas to Figures: How Visual Elements Impact
User Interactions in Educational Videos" (appeared in search; not opened) - candidate for platform-scale interaction data.

## A6. Drawing as a learning strategy (learner-generated drawing)

- Fiorella & Zhang (2018, Educ. Psych. Review 30(3), 1115-1137) frame drawing as a generative strategy whose benefit depends
  on the level of guidance; results mixed. Cited in the 2025 meta-analysis below. UNVERIFIED-S
  https://link.springer.com/article/10.1007/s10648-025-10067-7 (page blocked; abstract read via search summary only).
- 2025 meta-analysis (Educ. Psych. Review, 14 studies, 16 comparisons, N = 1,213): drawing support that facilitates integration
  (e.g., comparing the learner's drawing with a provided illustration) raised comprehension g = 0.35; support that did not aid
  integration g = -0.15 (i.e., drawing with the wrong kind of support can hurt). Reducing extraneous load or increasing germane
  load as moderators: not significant. UNVERIFIED-S.
- Memory-focused: Xie et al. (2024), pooled Cohen's d = 0.65 for generative drawing on item memory across 65 papers.
  UNVERIFIED-S https://devpsy.bnu.edu.cn/EN/Y2024/V40/I1/29
- Drawing in anatomy/histology: exploratory meta-analysis g = 0.18, "very low certainty". UNVERIFIED-S
  https://mdpi-res.com/d_attachment/ime/ime-05-00067/article_deploy/ime-05-00067.pdf
- INFERENCE: letting the student draw on the shared canvas (or complete the next step) is plausibly valuable, but the evidence
  says guidance matters: unguided drawing is not reliably helpful. The tutor should pair student drawing with a compare-to-
  reference step, not just "draw it yourself".

## A7. LLM-generated diagram accuracy as a risk

- Logacheva, Hellas, Mihaylova, Sorva, Heinonen & Leinonen (Aalto), arXiv 2601.20476 "When Looks Do Not Lie: Discourse Structure
  Guided In-Context Learning for Faithful Diagram Generation". VERIFIED (fetched, first 100k characters).
  https://arxiv.org/html/2601.20476
  - 150 Graphviz diagrams from 25 educational texts, GPT-4o and o3, three prompt pipelines, expert rubric.
  - Share of diagrams with factual hallucination: GPT-4o 0-shot 0.20, o3 0-shot 0.12; best config (RST2 or o3+RST1) 0.04.
  - Context inconsistency (diagram not matching the source text): GPT-4o 0-shot 0.68, o3 0-shot 0.60, best config o3+RST2 0.28.
  - Logical inconsistency: o3 RST1 0.00, but GPT-4o RST2 0.48 (worse than 0-shot 0.28).
  - Layout/example-following issues: 0.36 to 0.80 depending on config.
  - "High-quality" diagrams: GPT-4o 0-shot 0.64 down to 0.40 (RST2); o3 0.76-0.84.
  - Takeaway: even a strong model drew a flawed diagram in roughly 16-36% of cases (1 - high-quality share) and
    in-context structure helped some error types and hurt others. Small dataset; wide intervals (authors say so).
- TheoremExplainAgent (arXiv 2502.19400, ACL 2025): authors report most generated Manim videos "exhibit minor issues with visual
  element layout" and that multimodal explanations expose reasoning flaws text hides. VERIFIED (abstract fetched).
  https://arxiv.org/abs/2502.19400
- Khan Academy's own blog says Khanmigo sometimes errs when judging whether a student answer is right even when the arithmetic
  is right. UNVERIFIED-S (search summary of https://blog.khanacademy.org/why-were-deeply-invested-in-making-ai-better-at-math-tutoring-and-what-weve-been-up-to-lately/).
- SketchJudge (arXiv 2601.06944): multimodal LLMs lag humans at grading hand-drawn diagrams (geometry, physics...). UNVERIFIED-S.
  Implication: letting the model "read" the student's sketch is also error-prone.
- Interactive Sketchpad (arXiv 2503.16434) addresses accuracy by running code to produce diagrams (computed rather than
  free-hand generated). VERIFIED (abstract): https://arxiv.org/abs/2503.16434
- INFERENCE: wrong visuals are worse than wrong text because the visual feels authoritative and is processed alongside narration
  (multimedia principle works in both directions: coherent-but-wrong gets integrated into the mental model).
  Mitigations: generate diagrams from executable/structured sources (math library, Graphviz/Mermaid, plotted functions, code
  that is run) instead of free-hand coordinates; render and check (screenshot critic); cite when diagram is schematic.

## A8. Design rules that follow (all INFERENCE grounded in the evidence above)

### When to draw vs not draw
1. Draw when the learning goal involves spatial/temporal structure or change, or a multi-step derivation (animation evidence:
   g up to 0.647 for complex changes; null when change specifics do not matter).
2. Do not draw a decorative or restating visual (coherence, d about 0.7-0.86 in Mayer's reviews; seductive details hurt).
3. Do not draw when a sentence suffices and the learner is competent (expertise reversal; modality already carries it).
4. Draw a minimal skeleton first, then add. A fully-formed diagram dropped at once forfeits the "dynamic drawing" advantage
   and invites split attention.
5. Prefer exact/computed visuals (graphs from functions, code outputs, tables) over free-hand generated geometry
   where accuracy matters (A7).
6. Offer a text/spoken alternative for every drawn element (accessibility, and a fallback when a diagram fails to render).

### How fast to reveal
7. Sync to speech: element appears at, or just before, the clause that names it (temporal contiguity). Never show a visual
   > 1 sentence before it is discussed, never narrate a thing that is not yet drawn.
8. Chunk into segments of one idea (segmenting; Rey 2019). Pause at chunk boundaries. Offer next/back/replay.
9. Let the learner slow the reveal. For complex change, animations help more (A5), but only if the learner can control pace.
10. Dynamic drawing can be made hand-like: the Fiorella & Mayer result hints that a visible "drawing hand/pen" matters;
    untested for AI cursors, so treat as a hypothesis to A/B.

### How to reference canvas elements while talking (signaling / deixis)
11. Every spoken deictic ("this", "here", "that angle") needs a simultaneous visual cue on the referent: highlight, pulse, arrow,
    cursor move, color link. Signaling d = 0.38-0.46 (UNVERIFIED-S), bigger for low-prior-knowledge (Richter 2016).
12. Use stable names and colors: the word "red force" in narration matches the red arrow on the canvas, so verbal-visual
    mapping is maintained without re-reading labels (spatial contiguity: labels adjacent to referents, not in a legend).
13. Keep on-canvas text to labels; do not duplicate the narration as paragraphs (redundancy d = 0.87 in Mayer 2017).
14. Clear cues when done: de-emphasize after use so cue count does not grow (excess signaling is its own load; UNVERIFIED-M).

### How to handle interruptions
15. Learner speaks/types mid-draw: stop at the next safe point (finish the current element; do not leave half-drawn shapes or
    mid-sentence), acknowledge, answer, then offer to resume. tldraw's agent kit has cancel/interrupt/schedule primitives
    for this (VERIFIED, https://tldraw.dev/starter-kits/agent).
16. Interrupting should never destroy the board: operations must be undoable/replayable; a learner-initiated pause is a
    first-class state, not an error.
17. After an interruption, re-anchor: re-highlight the last referent before continuing so the learner can re-integrate.

### How much to show at once
18. One new idea per segment; a small number of new elements per segment. No empirical numeric limit was found;
    working-memory capacity literature suggests only a few simultaneous elements (UNVERIFIED-M, Cowan/Miller range).
    Product starting point: <= 3-4 new elements per segment, tuned by A/B.
19. Clear or fade resolved content (coherence) and keep a persistent "summary strip" for what must remain.
20. Use pre-training: name key components/terms before the dynamic sequence (pre-training d about 0.46, UNVERIFIED-S).

---

# PART B. Existing systems and prototypes

Format: what it does | notable interaction pattern | license/maturity | weaknesses | evaluation found.

## B1. tldraw Agent starter kit

- What: template for an AI agent that perceives and edits a tldraw canvas; `npm create tldraw@latest -- --template agent`.
  Multi-provider (Anthropic, OpenAI, Google), Anthropic recommended. VERIFIED https://tldraw.dev/starter-kits/agent
- Notable pattern: perception = viewport screenshot + structured shape data in three formats
  (BlurryShape in viewport, FocusedShape with most properties, PeripheralShapeCluster for off-screen), plus selection, viewport,
  recent actions and lints. Actions are typed `AgentActionUtil`s (create/update/delete shapes, pen strokes, align/distribute/
  stack/reorder, thinking+message, todo list, move viewport, count, schedule follow-up, external API calls). Streaming applies
  each action as it completes. Modes narrow what the agent sees/can do; `cancel()`, `reset()`, `interrupt()`, `schedule()`.
  VERIFIED (same page).
- Practical pitfalls (VERIFIED, https://tldraw.dev/docs/ai): models invent or reuse shape IDs (sanitization layer fixes);
  model coordinate space must be offset back to page space; send both image and structured data.
- License/maturity: SDK is dev-only without a license key; production needs trial (100 days), hobby (watermark) or commercial
  license; price not published in official docs; a third-party review claims $6,000 per year (unconfirmed).
  UNVERIFIED-S https://tldraw.dev/sdk-features/license-key and https://x-cmd.com/blog/250926
- Weaknesses: no documented concurrency control beyond scheduling/interrupting (the page points to a separate multiplayer
  starter kit); page states no numeric limits; no pedagogy layer; not audio-synchronized.
- Evaluation: none found.

## B2. tldraw "Make Real"

- What: Nov 2023 experiment; user draws UI on the canvas, canvas image sent to GPT-4V, returned single-file HTML/Tailwind shown
  as an iframe on the canvas; users annotate over the result and call again. UNVERIFIED-S
  https://tldraw.dev/blog/make-real-the-story-so-far (opened only via search summary); canvas-as-output pattern VERIFIED at
  https://tldraw.dev/docs/ai
- Pattern worth stealing: "annotate on top of the generated artifact, then regenerate" = learner/teacher corrections as
  a first-class input. Weakness: whole-artifact regeneration, hosted demo needed a user API key.

## B3. Excalidraw text-to-diagram and MCP servers

- Official excalidraw/excalidraw-mcp: MCP App that "streams hand-drawn Excalidraw diagrams with smooth viewport camera
  control and interactive fullscreen editing"; works in MCP-Apps-capable clients (Claude, ChatGPT, VS Code, Goose); remote at
  mcp.excalidraw.com; MIT; ~5.6k stars, 76 commits. VERIFIED https://github.com/excalidraw/excalidraw-mcp (README did not list tools
  or explain streaming internals).
- Community yctimlin/mcp_excalidraw: live canvas server with REST + WebSocket sync, 26 MCP tools (element CRUD, layout,
  scene description, screenshots, Mermaid conversion, snapshots, viewport), CLI, MIT, ~2.6k stars, v2.1.2. VERIFIED
  https://github.com/yctimlin/mcp_excalidraw. Notable: screenshot tool lets the agent check its own drawing. Weakness:
  "multiple agents on one canvas" is a feature but durable mode supports only one writer on local filesystems; no auth;
  Mermaid and viewport need an open browser tab; in-memory state is lost on restart.
- Excalidraw elements are plain JSON with ids/versions, which is why the 2026 whiteboard paper (B8) chose it for timestamps.
- Weaknesses relevant to tutoring: no narration sync; no pedagogy; hand-drawn style is good for approachable drawings but
  imprecise for geometry/math.

## B4. Claude artifacts / ChatGPT canvas

- Artifacts render and run code beside the chat; Canvas is a side-by-side text/code editor with targeted edits and revision
  history; Artifacts typically regenerate whole file; sources (SEO blogs) conflict on versioning. UNVERIFIED-S
  https://allthings.how/chatgpt-canvas-vs-claude-artifacts-how-do-they-differ/
- Pattern: chat + persistent side document the model and user both edit. No timing/synchronization with speech.
- Maturity: shipping products. Weakness for tutoring: not paced; whole-document revisions; no deixis.

## B5. Khan Academy Khanmigo

- Chat tutor that coaches rather than gives answers. Evidence: NBER WP 35620 (Oreopoulos & Low, 2026), two-year cluster RCT in
  18 Tennessee middle schools: +1.3 national percentile ranks per term, about 0.06-0.08 SD per school year, similar to Khan
  Academy practice without AI; 96% tried it once; median student messaged on about a third of practice days and only 17% of
  exercise sessions with a mistake; most messages were bare answers or clicks on suggested prompts. VERIFIED
  https://www.nber.org/papers/w35620 ("binding constraint appears to be engagement").
- Weakness: chat-only; students did not engage. INFERENCE: an environment that pushes visuals and tasks proactively, rather
  than waiting for questions, addresses the engagement bottleneck; no evidence yet that it does.
- Math reliability issues reported by Khan's own blog (UNVERIFIED-S above) and press (WSJ per a search summary, UNVERIFIED-S).

## B6. Google Learn Your Way / NotebookLM

- Learn Your Way (arXiv 2509.18664, Google + Bold Insight): transforms textbook chapters into dynamic visual and audio
  representations with assessment and learner choice among representations. Between-subjects, N = 60 US students vs digital
  textbook: more positive experience and better outcomes. Abstract gives no effect sizes. VERIFIED
  https://arxiv.org/abs/2509.18664. Press reports cite +11 percentage points on long-term recall or "8% better"; these conflict and
  were not checked in the paper: UNVERIFIED-S https://research.google/pubs/an-experimental-evaluation-of-an-ai-powered-interactive-learning-platform/
  Caveat from a summary: one chapter only; not clear which feature drove gains.
- NotebookLM Video Overviews: narrated slides generated from sources; Audio Overviews with an interactive "join" mode where
  a user can ask the hosts questions; reported limits include errors and awkward audio. UNVERIFIED-S
  https://www.engadget.com/ai/google-adds-video-overviews-to-notebooklm-181524866.html
- Pattern: pre-rendered narrated lesson with mid-stream "join" interruption. Weakness: slides, not a live board; fixed after
  generation.

## B7. Oak National Academy (Aila), Eedi, other AI tutors

- Oak Aila: AI lesson-planning assistant for teachers, code and prompts reported open source; EEF-commissioned trial found
  about 49 minutes saved per week on prep. Not a student tutor with a board. UNVERIFIED-S
  https://www.edtechinnovationhub.com/news/oaks-aila-saves-primary-teachers-49-minutes-a-week-on-lesson-planning-eef-trial-finds
  (README says internal use primarily; license type not confirmed).
- Eedi + Google DeepMind LearnLM (arXiv 2512.23633): exploratory RCT, 165 students in 5 UK secondary schools, LearnLM-drafted
  messages supervised and edited by expert tutors; supervisors approved 76.4% of drafts with zero/minimal edits; novel-problem
  success 66.2% vs 60.7% for human tutors alone (+5.5 points); "at least as well" on all outcomes; small, exploratory.
  VERIFIED https://arxiv.org/abs/2512.23633. (Eedi's press release gives 82.3% approval; the paper's abstract says 76.4%;
  prefer the paper.) Pattern: human-in-the-loop on every message. Not visual.
- "TutorGPT-like" / "Eureka-style" named products: no verified source found in this pass. (Not claimed.)

## B8. Research prototypes: whiteboard / drawing in sync with speech

1. Speech-Synchronized Whiteboard Generation via VLM-Driven Structured Drawing Representations (Prasad & Mahapatra, arXiv
   2603.25870, Mar 2026). VERIFIED https://arxiv.org/abs/2603.25870 and https://arxiv.org/html/2603.25870v1
   - Dataset: 24 narrated Excalidraw demonstrations across 8 STEM subjects, 877 elements, 1,201 transcript words,
     millisecond creation timestamps. Qwen2-VL-7B + LoRA (rank 16) predicts the next element as
     `TYPE | ONSET_T | x0,y0 | x1,y1 ...` given canvas image + transcript + prior elements. Alignment by 1D dynamic time warping.
   - Metrics: Temporal Alignment Error, Chamfer distance, type accuracy, Gemini judge (1-5), blind human preference.
   - Results: abstract says timestamp conditioning improves alignment; in the HTML I read, the tables rendered as zeros, so numbers
     are NOT verifiable. Ablation story: one-shot gives wrong layouts, no-transcript gives right layouts at wrong times.
   - Limitations (authors): tiny dataset, geometric drift in long rollouts, post-hoc ASR not live, no learning-gain measurement.
   - Most relevant design idea: element-level timestamps as the synchronization primitive.
2. DrawDash / Proactive Agentic Whiteboards (Ellawela, Gamage, Dissanayake, arXiv 2512.01234, Dec 2025). VERIFIED abstract
   https://arxiv.org/abs/2512.01234. Listens to an instructor's speech, suggests diagram refinements accepted with one keystroke,
   four demo scenarios (CS, web dev, biology); no formal evaluation. Shared canvas + diagram-generation agent taking transcript
   + canvas snapshot as input (search summary, UNVERIFIED-S). Inverse of our product (human draws, AI assists).
3. Interactive Sketchpad (Chen, Lee & Liang, arXiv 2503.16434). VERIFIED abstract https://arxiv.org/abs/2503.16434. Fine-tuned
   multimodal model gives step-by-step text+visual guidance; uses code execution so diagrams are accurate; interactive whiteboard
   where the user draws on the annotated diagram; user studies on geometry/calculus/trigonometry reported improved comprehension,
   problem-solving accuracy, engagement; no numbers in the abstract.
4. EduVisBench / EduVisAgent (Ji et al., arXiv 2505.16832). VERIFIED abstract https://arxiv.org/abs/2505.16832. Multi-agent
   (instructional planning, reasoning decomposition, metacognitive prompting, visualization design); claims 40.2% improvement
   over all baselines on the benchmark (metric not specified in the abstract); finds existing models fail to decompose reasoning
   into visuals matching human cognitive processes. Relevant: a "specialist agents" decomposition, but output is generated
   visualizations, not synchronized live drawing, and it is benchmark-evaluated, not learner-evaluated.
5. Awaking the Slides (arXiv 2409.07372): teacher/TA/system agents with a Scene Controller selecting which agent handles the
   lecture. UNVERIFIED-S (search summary only).
6. MultiTutor (PMLR 273): collaborative LLM agents for multimodal student support. UNVERIFIED-S.
   https://proceedings.mlr.press/v273/sun25a.html
7. BOOM (arXiv 2512.02817, KIT): lecture companion aligning slides, translated speech and text; no whiteboard, no human
   evaluation. VERIFIED https://arxiv.org/html/2512.02817v2. Included because it argues for aligned text/visual/audio outputs.
- Gap statement (INFERENCE from this search, not an exhaustive survey): I found no peer-reviewed study of a live LLM tutor
  that draws on a whiteboard in sync with speech and measures learning gains. Closest: B8.1 (sync data, no learning outcomes).

## B9. Manim / video-explainer generators

- TheoremExplainAgent (Ku, Chong, Leung, Shah, Yu, Chen; arXiv 2502.19400, ACL 2025): agent produces >5-minute Manim theorem
  videos; TheoremExplainBench has 240 theorems and 5 automated metrics; o3-mini agent 93.8% success, overall score 0.77; most
  videos have minor layout issues. VERIFIED https://arxiv.org/abs/2502.19400.
- Code2Video (Chen, Lin, Shou, Show Lab NUS; arXiv 2510.01174): Planner / Coder / Critic agents write Manim code; MMMC benchmark;
  metrics: VLM-as-judge aesthetics, code efficiency, TeachQuiz (how well a VLM recovers knowledge after "unlearning" by
  watching the video); headline +40% over direct code generation; "comparable to human-crafted tutorials". VERIFIED abstract
  https://arxiv.org/abs/2510.01174. Benchmark size unsettled across sources (456 vs 117) UNVERIFIED-S.
- Manimator (arXiv 2507.14306, ICML 2025 listing): prompt or paper to structured Markdown scene description to Manim code to
  render; no iterative refinement from user feedback; quality depends on the LLM. UNVERIFIED-S https://arxiv.org/abs/2507.14306
- Pattern: Planner -> Coder -> Critic (render and look). Weakness for tutoring: offline batch rendering (minutes), whole-video
  granularity, no interruption, evaluated by VLM judges not learners.
- Mapping to Part A: Manim output is typically animation with narration afterward, so temporal contiguity depends on a
  separate TTS alignment step; the 3Blue1Brown style is strong on cueing and progressive build-up (INFERENCE).

## B10. Miro AI, Figma Make, Desmos/GeoGebra

- Figma Make: prompt-to-app/interface generation, part of a broader Figma AI suite (Agent, Weave); usage highest of Figma's AI
  features per an earnings-call summary. UNVERIFIED-S https://www.banani.co/blog/figma-ai-features-review (vendor blog).
- Figma also ships an AI assistant that works on the canvas beside the user (headline only): UNVERIFIED-S
  https://thenextweb.com/news/figma-builds-its-own-ai-assistant-that-can-design-alongside-you-on-the-canvas
- Miro Sidekicks and AI Flows (multi-step workflows on a board): mentioned in release notes, details not read. UNVERIFIED-S
  https://community.miro.com/product-news-31/what-s-new-what-we-launched-in-february-2026-27745
- Desmos Classroom teacher dashboard: Pacing (hold the whole class on chosen slides, teacher stops at any point), Pause,
  Anonymize; framed as orchestrating discussion. UNVERIFIED-S https://blog.desmos.com/articles/introducing-the-new-desmos-activity-dashboard/
  and https://k20center.ou.edu/externalapps/pacing. Pattern worth stealing: teacher-controlled pacing as a shared state, plus
  "anonymized student work on screen for discussion". No research on learning effect found in this pass. GeoGebra: nothing
  verified this pass.
- Takeaway for us: none of these are narrated tutors; they contribute interaction patterns (pacing control, annotation over
  generated artifacts, canvas-side agents).

## B11. Summary matrix

| System | Visual | Voice sync | Interruptible | Learning-outcome evidence found |
|---|---|---|---|---|
| tldraw agent kit | live canvas via typed actions | no | cancel/interrupt/schedule | none |
| Make Real | HTML preview on canvas | no | re-call after annotation | none |
| Excalidraw MCP (official, community) | streamed diagrams, camera | no | edit in place | none |
| Claude artifacts / ChatGPT canvas | side doc/app | no | chat | none |
| Khanmigo | chat only | no | yes | NBER RCT: 0.06-0.08 SD per year, engagement low |
| Learn Your Way | generated visual+audio reps | partly (pre-rendered) | no | N=60, positive, effect sizes not read |
| NotebookLM Video/Audio | narrated slides; hosts | pre-rendered | join mode (Audio) | none found |
| Eedi + LearnLM | chat | no | yes | N=165, +5.5 points vs human tutor |
| Manim agents | animation video | separate TTS | no | VLM-judge benchmarks only |
| 2603.25870 whiteboard model | drawing strokes | timestamped | no | no learning measurement |
| Interactive Sketchpad | diagram + whiteboard | no | yes | user studies, no numbers seen |
| Desmos dashboard | teacher-paced slides | n/a | teacher pause | none found |

---

# PART C. Multi-agent coordination without conflicting writes

## C1. Primary sources on parallelism: reading vs writing

- Cognition, "Don't Build Multi-Agents" (June 2025). VERIFIED https://cognition.com/blog/dont-build-multi-agents
  - Principles: share context (full traces, not just messages); "actions carry implicit decisions", conflicting decisions yield
    bad results.
  - Flappy Bird example: one subagent built a Mario-style background, another a non-matching bird; a final agent had to
    reconcile both miscommunications. Even with shared context, mismatched visual styles still arose because each made
    assumptions the other could not see.
  - Cites Claude Code as restrained: subagents do not run in parallel with the main agent, usually answer narrow questions.
- Cognition, "Multi-Agents: What's Actually Working" (2026 follow-up). VERIFIED https://cognition.com/blog/multi-agents-working
  - Original observations "still hold for parallel-writer swarms"; most multi-agent setups in use are read-only subagents
    (search helpers) that act like tool calls.
  - What works: writes stay in a single thread while other agents add intelligence: code-review loop (fresh-context
    reviewer reading the diff), "smart friend" escalation to a stronger model, hierarchical map-reduce-and-manage delegation.
  - Child agents often wrongly assume they share state with their parent.
- Anthropic, "How we built our multi-agent research system". VERIFIED https://www.anthropic.com/engineering/multi-agent-research-system
  - Multi-agent excels at breadth-first queries with independent directions; lead Opus 4 + Sonnet 4 subagents beat single-agent
    Opus 4 by 90.2% on an internal research eval; token usage explained 80% of BrowseComp variance.
  - Cost: agents about 4x chat tokens; multi-agent about 15x chat tokens. Parallel subagents cut research time by up to 90%.
  - Poor fit: domains needing shared context or many inter-agent dependencies; "most coding tasks"; real-time
    coordination/delegation that LLM agents are "not yet great at".
- LangChain (Harrison Chase), "How and when to build multi-agent systems". VERIFIED
  https://www.langchain.com/blog/how-and-when-to-build-multi-agent-systems
  - Read tasks parallelize well; write tasks embed decisions that conflict; Anthropic's research system has one main agent write
    the final report in a single pass; vague delegation caused duplicated searches and gaps in Anthropic's system.
- Anthropic, "Building effective agents". VERIFIED https://www.anthropic.com/engineering/building-effective-agents
  - Parallelization = sectioning (independent subtasks) or voting; orchestrator-workers for subtasks not predefined; advice: simplest
    solution possible; frameworks can obscure prompts. The article does not address shared state or write conflicts.
- LangGraph graph API doc. VERIFIED https://docs.langchain.com/oss/python/langgraph/graph-api
  - Super-steps; each state key is a channel with a merge rule; "Most channels use last-write-wins"; reducers
    (`reducer(left=current, right=update)`) combine concurrent updates (e.g., list append); `Overwrite` bypasses a reducer.
  - Page does not state an error for parallel writes to the same key without a reducer (I recall one exists: UNVERIFIED-M).
- OpenAI "A practical guide to building agents" PDF: fetched but unreadable (compressed PDF). I recall it advises single agent
  first and manager vs decentralized patterns; UNVERIFIED-M. https://cdn.openai.com/business-guides-and-resources/a-practical-guide-to-building-agents.pdf
- AutoGen docs: not opened. No claim made.

Conclusion supported by these sources (VERIFIED, mostly consistent): parallel sub-agents are well supported for reading /
research / critique; parallel writers to one shared artifact are the recognized failure mode; the working pattern is
single-threaded writes with parallel read/advisory work feeding them.

## C2. Prior art on conflict-free shared state

- Figma multiplayer (VERIFIED https://www.figma.com/blog/how-figmas-multiplayer-technology-works/): CRDT-inspired but not a pure
  CRDT; central server decides order; property-level last-writer-wins (different properties or objects never conflict);
  atomic values (no merge of "AB" and "BC"); clients apply their own change optimistically and discard conflicting
  incoming changes until their change is acked; client-generated IDs; server rejects cycle-creating reparenting; fractional
  indexing for child order. Rejects OT as more complex.
- Yjs (VERIFIED https://docs.yjs.dev/): high-performance CRDT; no central source of truth needed; merges concurrent changes
  automatically regardless of arrival order as long as all changes eventually arrive.
- Operational Transformation (Ellis & Gibbs 1989), CRDT theory (Shapiro et al. 2011), local-first (Kleppmann et al. 2019):
  UNVERIFIED-M, general knowledge; https://crdt.tech is the usual index (not opened).
- Optimistic concurrency with revision numbers: HTTP ETag / If-Match (RFC 9110) is the standard analog; UNVERIFIED-M
  https://www.rfc-editor.org/rfc/rfc9110.
- tldraw agent kit sanitizes actions (fixes missing/duplicate IDs) before applying; no documented conflict control. VERIFIED
  https://tldraw.dev/starter-kits/agent

## C3. Pattern comparison for a shared canvas

Fit and cost are my INFERENCE for a tutoring canvas with a handful of LLM agents, one human, and a narration clock.

| Pattern | How it works | Fit for shared canvas | Cost |
|---|---|---|---|
| Single writer + ordered operation log | Only one component (the "board director" / reducer) applies ops; others emit intents; the log is the source of truth, replayable and time-stamped | Best fit. Gives deterministic order, replay, undo, sync to the narration clock, easy interrupt (stop appending). Matches Cognition "writes stay single-threaded". | One extra serialization point and latency; the writer needs enough context to merge intent from specialists. Low engineering cost. |
| Proposals + reducer | Specialist agents return structured proposals (diagram spec, equation, code block); a reducer validates, resolves layout/ids, orders, and commits | Very good fit; this is the same shape as LangGraph reducers and map-reduce-and-manage. Lets parallel agents work while the commit stays serial. Proposals can be rejected/rendered-and-checked before commit. | Reducer design (layout, id allocation, validation). Added latency to commit; proposals must be self-describing. |
| Optimistic concurrency (revision numbers) | Each write carries the base revision; stale writes are rejected or rebased | Good when more than one actor can write (agent + learner drawing). Cheap: one integer per scene/region. Agent must re-read and retry on conflict, which wastes tokens. | Retry token cost; needs explicit conflict handling in prompts. |
| Lock / lease per region (or per object) | An agent claims a canvas region or element ids before writing; others wait or pick another region | Good fit if layout is pre-partitioned (e.g., left=derivation, right=diagram, bottom=code). Prevents overlap by construction. Needs timeouts for stalled agents. | Planner must pre-allocate regions; underused space; deadlock/timeouts. Cross-region references still need coordination. |
| Property-level LWW with server order (Figma-style) | Server orders writes; last write per (object, property) wins | Good for human edits + a few agents on independent elements; not a semantic merger (no meaning-aware merge). | Low; but "last wins" can silently overwrite an agent's intended edit. |
| CRDT (e.g., Yjs) | Merge-by-construction; offline/peer friendly | Technically fits when the canvas is multi-user across devices (learner + tutor + classmates). Overkill for a single orchestrated tutor; merges can be syntactically valid but semantically wrong (two agents label the same axis). | Library dependency, doc-size growth/tombstones (UNVERIFIED-M), harder debugging; no semantic conflict resolution. |
| Operational Transformation | Transform concurrent ops against each other; needs a server | Mostly designed for text; for a scene graph, more complex than needed (Figma rejects OT). | High implementation complexity. |
| Unstructured parallel writers | Several agents write freely | Poor fit: Cognition and Anthropic both cite conflicting implicit decisions (style, layout, naming). | Cheap to build, expensive to fix. |

Where parallelism helps (consistent with C1, mapped to our product): research/retrieval of facts, drafting candidate
explanations, generating alternative diagrams, rendering/critiquing proposals (reviewer with clean context),
checking math/code (verifiers). Those are reads or advisory; none writes to the shared board directly.

---

# Implications for DeepTutor's design (10 bullets max)

1. One board writer: specialists (diagram, math, code) emit structured proposals; a single director/reducer validates, assigns ids/layout,
   and appends to an ordered, timestamped operation log (Cognition + Anthropic + LangGraph reducer evidence; C1/C3).
2. Make the log the synchronization primitive: every op carries an onset time on the narration clock (the 2603.25870 approach), so
   replay, pause, seek and "go back" work and speech/visual alignment (temporal contiguity) is by construction.
3. Chunk lessons into one-idea segments with pause points and learner controls (next / back / slower / replay); Mayer 2017 d about 0.70, Rey et al. 2019 small-to-medium
   (UNVERIFIED-S); system-paced with learner override is the safest default.
4. Reveal progressively, drawing a skeleton first, and only animate when the concept is change or process; animation showed g up to 0.647 for complex change but about 0 when
   change was irrelevant (Ploetzner re-analysis, UNVERIFIED-S).
5. Treat every spoken deictic as needing a simultaneous canvas cue (highlight/cursor/arrow) plus stable color/name mapping; keep canvas text to short labels (signaling d 0.38-0.46;
   redundancy d 0.87, UNVERIFIED-S). Test a visible "pen/hand" cursor as an A/B hypothesis, since Fiorella & Mayer found the hand mattered (VERIFIED as relayed).
6. Verify before drawing: prefer computed/structured visuals (plotted functions, executed code, Graphviz/Mermaid) over free-hand coordinates, and run a render-and-look critic
   before commit; LLM diagrams showed 4-20% factual hallucination and large context-inconsistency rates in the one study found (VERIFIED, 2601.20476).
7. Adaptive scaffolding: a coarse learner model drives how much to draw and when to fade worked-example steps (expertise reversal; adaptive fading beat fixed fading, UNVERIFIED-S).
8. Interruption is a first-class state: stop at the next element boundary, never leave half-drawn objects, answer, re-highlight the last referent, offer resume; all ops undoable.
   Borrow cancel/interrupt/schedule semantics from the tldraw agent kit (VERIFIED).
9. Use parallel sub-agents only for reads/advice (retrieval, candidate generation, verification, review) and budget for cost (about 15x chat tokens for multi-agent in
   Anthropic's measurement); add revision numbers or region leases only if learner drawing or a second writer is introduced.
10. Instrument engagement and learning from day one: Khanmigo's RCT shows engagement, not access, was the binding constraint (VERIFIED, NBER 35620), and no study found measured
   learning gains from a live narrated-drawing AI tutor, so the first evaluation (4-5 prompts per the minimal-cost rule, then a small learner study) is itself a contribution.

---

# Appendix: unresolved gaps and checks to run later

- Open primary papers behind UNVERIFIED-S numbers (Mayer 2017; Handbook chapter; Rey 2019; Ploetzner 2021; 2025 drawing meta-analysis) via institutional access.
- Whether the 2603.25870 tables contain real numbers (HTML showed zeros); read the PDF.
- Learn Your Way full paper for effect sizes; Interactive Sketchpad full paper for user-study sample sizes.
- No verified source for Eedi's whiteboard features, "TutorGPT", "Eureka" tutors, GeoGebra AI, or Miro AI details.
- Whether a visible AI pen/cursor reproduces the human-hand effect: untested; design an A/B.
- OpenAI agent guide and AutoGen docs not read; add if a citation is needed.
