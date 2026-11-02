# Conversational Explainer

Date: 2026-10-31. Status: reviewed brainstorm, updated with the user's amendments; implementation design pending.

Author: Codex, synthesizing the user-provided requirements and six Goldfish reviews.

Source baseline: `bcb8d7236da64d21aa65c1e60f6b303a1ec68913` on `explainer`. This brief replaces the earlier Slice 2 brief, preserved byte-for-byte in [concepts_brief_slice2.md](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/concepts_brief_slice2.md). The existing design draft is unchanged and is not an implementation design for this expanded scope.

## Overview

Extend AVEN's current lesson and Little Aven infrastructure with one shared Explainer Agent that teaches the content currently rendered to the learner. The visual surface in explicitly selected Quiet and Interactive modes contains concise, coherent definitions, formulas, relationships and necessary derivation steps; richer speech supplies the teaching, examples, prerequisites and precise terminology. Ordinary Home chat retains its current presentation. Its graduation-cap action gains automatic contextual textual expansion in the existing Little Aven panel.

The product behavior is settled in the [working notes](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/conversational_explainer_working_notes.md), the [original mission](<C:/Users/Govin/.codex/attachments/2ce92ae7-07ad-41b0-912e-167dd0a4df95/Pasted text.txt>) and the [batch clarification](<C:/Users/Govin/.codex/attachments/8f3823a4-56d2-4126-b7db-553b0f13388e/Pasted text.txt>). Keep the existing small batches, concept blocks, cap buttons and Continue. Once a batch is rendered and ready, explain its concepts in sequence. Only Continue requests another batch through the existing lesson mechanism. Completed audio does not establish understanding.

Each new learner input or explicit target change immediately stops superseded teaching and queued speech. A question is answered concisely in Little Aven, then the Explainer speaks a fuller explanation of that newly rendered answer before returning to a supported point in the current batch. A further input takes priority again. Quiet Mode requires no microphone; Interactive Mode adds the requested hands-free spoken interruption behavior, subject to its own end-to-end release gate.

Six independent native Goldfish reviewers completed the authorized brainstorm. Their original reports, exact task identifiers, read receipts, disagreements and source evidence are in the [synthesis](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/goldfish_raw/explainer_brainstorm_synthesis.md). The review produced 41 raw findings, consolidated into one conditional Interactive release Blocker and nine Major risks. No application, provider, browser, microphone, speaker or end-to-end tests were run. Recommendations below still need an approved design.

The user's subsequent [recommendations attachment](<C:/Users/Govin/.codex/attachments/6d48b66a-2b2a-41da-8f44-7de9610dc05d/Pasted text.txt>) is incorporated here and recorded in the [owner amendments](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/conversational_explainer_owner_amendments.md). It keeps the settled product scope and adopts more explicit ownership, input, return, evaluation and staging rules. In particular, closing Little Aven now returns to the current batch automatically when supported, using a brief recap when its position is uncertain. This supersedes the earlier review recommendation to require a Resume/Replay action on every panel close. The original reviewer reports remain historical evidence; they did not review these subsequent amendments.

## Analysis

The main challenge is coordinating existing work across surfaces and asynchronous boundaries. One shared explanation coordinator is a central requirement: it owns attention, cancellation and progression, while the shared Explainer owns the teaching of the selected rendered content. Extend the existing playback protections through this small, explicit state-management layer. It does not require another tutor, playback engine, conversation store, lesson generator or autonomous agent framework. Existing server-owned lesson units remain the structural source of identity, without being treated as a validated semantic concept map.

### Shared explanation state

The coordinator must distinguish at least the following. This is the required information model, not a claim that these fields already exist or a final storage schema.

| State | Required distinction |
| --- | --- |
| Learning experience | Current session, selected learning mode and rendered batch. A legacy lesson flag alone is not audio authorization. |
| Active surface and view | Home chat or Little Aven owns the explanation. A floating window and side panel can display the same exploration without becoming competing owners. |
| Active target | The exact concept, selected passage or latest rendered answer being explained, including its content revision. |
| Source context | Original lesson concept, source message, structural unit where available, selected passage and exploration identity. Keep the source distinct from the current answer. |
| Current task | Explaining a concept, answering a question, preparing speech or returning after an interruption. |
| Playback state | Pending, playing, paused, stopped, completed or failed. Stopping, failing and completing are different outcomes. |
| Supersession identity | Which learner intent and explanation task may still affect foreground content, playback or progression. Old tasks lose this authority even if cancellation is delayed or unsupported. |
| Retained input | The submitted question, attachments/references, target, order and current acceptance or supersession outcome. |
| Confirmed progress | What actually finished playing for the relevant concept and narration revision, separately from generated, prepared or queued content. |

Browser playback cancellation and server-side generation cancellation are distinct operations. Stop playback promptly, request server cancellation where supported, and reject stale results regardless of whether the old task can be stopped. A new target owns attention immediately; it begins teaching once its relevant content is ready. While preparing it, show a clear preparation state rather than continue the old explanation or add a long transition narration.

Useful existing infrastructure is visible in source:

| Existing seam | What source establishes | What still needs extending or proving |
| --- | --- | --- |
| [Little Aven controller](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/context/QuizFollowupContext.tsx:504) and [turn reconciliation](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/lib/turn-reconcile.ts:72) | Shared thread state, normal turn transport and reconciliation primitives. | Busy-thread submission currently returns; the new priority rule needs retained input, admission outcomes and turn-specific event handling. |
| [Strict exploration preparation](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/SessionViewerPanel.tsx:731) and [floating actions](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/SelectionLearningLayer.tsx:133) | Existing prepare/load/send flow, source grounding, shared histories and action guards. | Automatic cap expansion must use resolved identity, distinguish failed lookup from no existing thread, and avoid mount-driven duplicate generation. |
| [Reply playback](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/messages/ChatMessageList.tsx:1389) | Audio ownership among reply buttons, abort, pause and stale-generation checks. | Ownership must begin at input/selection, cover Home and exploration teaching, and gate delayed UI, speech and progress effects. |
| [Cancellation barrier](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/app/service.py:395) | `cancel_turn_and_wait` checks terminal state and lease release. | The [WebSocket ACK](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/api/routers/unified_ws.py:288) acknowledges cancellation acceptance, so the controller needs a safe route to settlement/admission rather than assuming the ACK frees the session. |
| [Autoplay preferences](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/hooks/useVoiceAutoplay.ts:117) and [legacy lesson preference](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/turns/request_preparer.py:208) | Session override wins over ordinary global autoplay; old lessons use a Boolean lesson flag. | An audio mode needs explicit scoped authorization. Old lesson sessions and ordinary preferences must retain their current meanings. |
| [Voice recorder](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/hooks/useVoiceRecorder.ts:53) and [voice API](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/api/routers/voice.py:40) | Completed-clip transcription and completed-audio synthesis are reusable. | Hands-free onset detection, immediate cutoff, contextual submission and the complete interruption loop remain unverified. |

The five authorized risks have the following disposition:

| Risk | Recommendation | Design and proof still required |
| --- | --- | --- |
| Cancellation and stale responses | Establish one explanation intent at the learner action; extend existing guards through lookup, turn reduction, playback and progression. | Old content, errors, DONE, TTS and playback callbacks cannot refocus a previous target, clear newer work or advance the wrong batch. |
| Input while a thread generates | Accept and retain the full submission locally immediately; cancel superseded work where supported, process the newest input when transport reuse is safe, and retain older questions recoverably. | Implement the supersession contract through the existing settlement/admission boundary; specify retry, cancellation failure and uncertain-delivery outcomes. |
| Truthful return | Use lightweight concept-level playback evidence. On panel close, continue the first unfinished concept when known; if position is uncertain, briefly recap the last known concept and continue the current batch from a supported boundary. | Define checkpoint persistence and recap composition without making sentence-level resumption a first-release requirement or silently marking unfinished teaching complete. |
| Autoplay and voice compatibility | Treat explicit mode start as authorization for that learning experience, with one playback owner and mode-local pause. | Preserve ordinary preferences and legacy sessions; define restoration, failure recovery and full speech coverage. |
| Interactive interruption | Prove a hands-free capture-to-answer-to-speech loop feeding the same coordinator. | This is a conditional release blocker for Interactive Mode, with no claim that current dictation already satisfies it. |

The coordinator needs to distinguish the source concept or selected passage from the latest answer being taught, and logical ownership from the view displaying it. Existing source-message, structural-unit, exploration and turn identities should be reused; narration and confirmed delivery must also be tied to the particular content revision. A delayed historical answer can remain in its own thread without reclaiming the learner's attention.

The following transition rules are recommended for the design:

| Event | Proposed ownership behavior |
| --- | --- |
| Cap or new passage selected | Stop/invalidate old teaching immediately, resolve and reuse the correct exploration, then explain its rendered content. Keep the passage distinct from the parent concept. |
| New text question or spoken interruption | Accept and retain input first; invalidate previous teaching; request cancellation of obsolete generation where supported; admit the latest question safely; render and explain its answer. Preserve all submitted questions even when cancellation or delivery is uncertain. |
| Floating answer promoted into Little Aven | Preserve the same exploration, answer and explanation task; change its displaying view. Do not restart speech or resume Home. |
| Another exploration, active-tab close or nested Back | Apply an explicit target transition; individual view lifecycles must not infer a return policy. |
| Panel close or dismissal back to Home | Stop obsolete exploration speech and return within the current batch: continue from the known unfinished concept, or briefly recap the last known concept before continuing from a supported boundary. Respect an explicit pause/stop and audio failure. |
| Session exit or restoration | Exit invalidates microphone/transcription work as well as speech. Restore the selected mode and supported context without unexpectedly restarting speech. |
| Continue | Invalidate old batch work, use the existing continuation mechanism, and teach the newly rendered batch once ready. |

[Existing floating promotion](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/SelectionLearningLayer.tsx:232) already reveals the same thread before closing its floating view. [Tab close and panel close](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/SessionViewerPanel.tsx:954) are separate events. That distinction should be preserved in the new coordination contract.

### Learner-input supersession contract

1. Immediately accept responsibility for the submitted question by retaining its complete input and target. This local acceptance must be visible; it does not falsely claim that the server has admitted a new turn.
2. Make that input the highest-priority intent, stop current audio and invalidate speech queued for the superseded explanation.
3. If an earlier answer is generating, request cancellation where supported and prevent every late result from taking foreground or playback control. If it cannot be cancelled immediately, retain the new question while safe transport reuse is established.
4. Once the existing conversation transport is safe to reuse, process the newest retained question and render its concise answer in the correct Little Aven exploration.
5. Speak the fuller explanation of that answer, then return to the current lesson batch from a supported point unless newer input takes priority.

For rapid B-then-C submissions, C is the next runnable intent. Keep B visible and recoverable with an explicit superseded state rather than silently overwriting it. If B was already being answered, invalidate its speech and request cancellation of that turn; a safe handoff is a transport-cleanup boundary, not permission to continue teaching B over C. Preserve B's existing history under its own turn. A small retained-latest-input mechanism is sufficient unless repository-level planning proves a more complex queue necessary. Keep interruption questions distinct from replies to an existing `ask_user` request.

## Goals vs. Non-Goals

Goals:

- Make each supported cap activation open or reuse Little Aven and explain the exact selected context automatically, preserving text input, history, source checks and depth limits. Default-mode expansion is textual.
- Share one teaching model across Quiet and Interactive modes, explain the visible batch sequentially, and keep Continue as the only next-batch request.
- Preserve the learner's latest input during generation and speech, with observable pending, admitted, superseded and failed outcomes.
- Coordinate Home, Little Aven and floating actions through one current explanation owner while retaining their existing histories and presentation roles.
- State playback, failure and return progress truthfully; release Interactive Mode only after the requested hands-free behavior is demonstrated.
- Evaluate the teaching itself: appropriate starting level, necessary prerequisites, accurate terminology and reasoning, responsive depth, and conceptual continuity through exploration and return.

Non-goals:

- A separate course generator, tutor, conversation database, playback engine, orchestration framework or frontend lesson splitter.
- Global shortening of ordinary chat, automatic lesson advancement after audio, or automatic audio/microphone activation for legacy lessons.
- Making precise sentence- or word-level resumption a first-release prerequisite, inferring learner mastery from playback, or assuming a semantic concept map without supporting evidence.
- Declaring dictation, fixture tests or successful TTS to be proof of live interruption, instructional quality or improved learning outcomes.

## Alternatives Weighed

| Choice | Alternatives and trade-off | Recommended direction |
| --- | --- | --- |
| Coordination | Independent speech effects on Home, floating answer and panel are locally simple but make mounts and delayed completions compete. A new tutor/player duplicates existing state and cancellation. | Extend current playback and turn seams behind one deterministic coordinator; keep teaching generation in the existing pipeline. |
| Replacement admission | Retain latest input and wait for confirmed settlement using current infrastructure; alternatively add an atomic server supersession operation. The latter can simplify the client contract but adds a server protocol decision. Cancel ACK alone is insufficient. | Start from existing `cancel_turn_and_wait` and receipts; choose the adapter contract in design. Do not repurpose user-message editing, which has different history semantics. |
| Pending input order | FIFO answering preserves submission order but teaches obsolete questions before the newest one. Overwriting pending text loses learner input. | Keep the latest runnable intent, with explicit recoverable supersession for older submitted questions. Separate retained input from accepted server execution. |
| Return position | Model reconstruction from history or estimated audio time adds unsupported precision. Whole-batch replay repeats completed teaching. Requiring a resume click on every close adds learner bookkeeping. Segment checkpoints offer finer recovery but need coverage/version accounting. | Use lightweight concept-level coverage. Return automatically within the current batch when teaching is active; use a brief grounded recap when position is uncertain, with replay or text recovery available. Respect explicit pause/stop. |
| Narration coverage | One bounded explanation is simpler; coherent speech segments support longer teaching and finer checkpoints but need ordering/completeness. Silent truncation makes both progress and return dishonest. | Choose bounded narration or complete segment accounting against the prepared speech budget; explicit rejection is preferable to false completion. |
| Speech authorization | Inheriting ordinary autoplay may silence selected modes; enabling its existing preference changes later ordinary behavior; allowing both triggers duplicates speech. | Explicit mode-scoped authorization, unchanged ordinary preferences and one playback arbiter. |
| Voice transport | An explicit interrupt-and-record gesture can prove local stop, clip STT and the shared answer path. Local hands-free detection with existing STT/TTS or a real-time voice adapter can address the requested experience, with different echo, endpointing and lifecycle work. | Use the gesture only as an engineering stage. Select and demonstrate the hands-free mechanism before declaring Interactive Mode complete. Keep the same lesson and conversation ownership whichever transport is chosen. |

The [current speech preparation path](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/voice/__init__.py:55) applies a character budget, and [can retain a prefix](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/voice/base.py:253). The [source default](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/voice/config.py:23) is 4,096 characters; configured values were not inspected. An ended audio blob therefore cannot alone prove the entire richer narration was delivered. Speech segmentation, if chosen, is derived audio preparation and must preserve server-owned lesson boundaries.

## Key Decisions & Staging for Next Steps

The product decisions in Overview and the incorporated owner amendments are settled at the concept level. The implementation design still needs to specify the following mechanics:

1. Define one owner and intent lifecycle across selection preparation, conversation events, narration, playback and current-batch progression. Map the adopted close/return behavior, Back, same-answer handoff and mode transitions in a compact transition table. A current intent must be checked before every delayed foreground effect.
2. Choose the input retention and admission contract, including cancellation rejection, natural completion races, unavailable turn identity, reconnect, attachments/references, `ask_user` replies and actionable recovery. Retry identity and supported-store guarantees must be explicit; source [submission reservation](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/turns/request_preparer.py:835) is conditional.
3. Implement the adopted return policy below using versioned coverage evidence. Specify which existing persistence seam retains supported checkpoints and how missing, stale or changed content invalidates them. Fine-grained sentence recovery is optional; no new conversation store is justified by this review.
4. Define mode-scoped speech authorization, optional audio-mode identity, restoration into a paused state, manual playback, mode-local stop/pause, rollback and audio failure recovery. An absent or unsupported new mode value preserves ordinary behavior; existing `lesson_mode=true` is not audio consent.
5. Select narration bounds/completeness and the hands-free capture/transport mechanism. Declare the supported environments and audible-cutoff bound before testing it. Do not assume an aborted browser fetch proves provider work or billing stopped.

### Adopted progress and return policy

Start with the following lightweight progress model. It describes the proposed feature, not existing verified behavior.

| Progress state | Evidence | Behavior |
| --- | --- | --- |
| Concept not started | Its explanation has not begun playing. | Explain it normally when it becomes current. |
| Concept explanation started | Playback began, but complete delivery is unconfirmed. | Keep it unfinished; use a supported boundary or a brief recap before continuing that concept. |
| Concept explanation completed | All required narration coverage for its current revision finished playing. | Continue to the next unfinished concept within the current rendered batch. |
| Position uncertain | Reliable playback position or coverage cannot be established. | Briefly recap the last verifiable concept and continue cautiously within the batch; offer replay when helpful. Do not claim exact resumption. |

- Track complete playback coverage against an unchanged batch/unit and narration revision. Generation completion, text-turn completion and [the exploration summary](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/capabilities/lesson/summary.py:54) do not establish that teaching was heard.
- After the latest clarification answer is fully explained, continue the current batch from its first known unfinished concept. If A finished and B was interrupted, continue B from a supported boundary, with a brief recap or clearly identified restart if only concept-level recovery is available. Preserve A's completed status and B's unfinished status until B's required narration is delivered.
- On panel closure, stop exploration speech and use the previous Home context automatically while the learning experience remains active. If the return position is known, continue with the first unfinished concept in that batch. If position is uncertain, briefly recap the last verifiable concept and continue from a supported boundary without replaying the entire batch. A recap alone is not evidence that unheard material was delivered and must not silently skip the interrupted concept.
- Explicit pause/stop overrides automatic return. Blocked or failed audio requires a recoverable enable/retry or text-continuation action. If no source concept or current batch can be verified at all, retain context and offer an explicit recovery choice rather than invent a recap. Session restoration recovers mode/context under the persistence rules and waits for an explicit playback action; it does not inherit the automatic close-in-an-active-lesson behavior.
- If answer speech fails or is blocked, retain the concise answer and derived explanation, show audio-specific retry and an explicit text-based recovery choice, and do not count delivery complete or return automatically. Retry must not regenerate duplicate text and must remain cancellable by newer input.
- Only Continue requests the next batch. Natural audio end is never a mastery signal.

Reviewers originally differed on automatic replay versus an offered replay and recommended a paused choice on panel closure. The user's later attachment resolves the default: automatic return within an active batch, with a brief grounded recap when position is uncertain. The pause, failure, restoration and unverifiable-source exceptions above preserve explicit learner control and truthful progress.

### Teaching-quality and continuity acceptance

Engineering correctness and successful TTS calls are not sufficient. The Explainer must teach beyond the concise visible text while remaining grounded in that content and available lesson context:

- Establish an appropriate starting point from available evidence, without pretending to know the learner's level.
- Introduce prerequisites when needed, then connect intuition to precise definitions, examples, formulas and derivations appropriate to the subject.
- Maintain consistent terminology and logical continuity across the batch, explain why the ideas matter, and preserve essential reasoning.
- Adapt depth and pacing to the learner's questions, with empathetic explanations that avoid patronizing language, unnecessary verbosity and repetition.
- Distinguish clarification of the current concept from advancement to another concept. Structural lesson units identify content; they are not assumed to be a complete semantic concept map.

Evaluate a complete journey: listen to a batch, open one concept in Little Aven, ask a follow-up, hear its explanation, and return to the lesson. Assess accuracy, clarity, appropriate prerequisites, concept relationships, pacing, unnecessary repetition and whether the conceptual thread survives. Report teaching quality and learner-reported continuity separately from transport reliability. No new independent teaching agent, mandatory quiz or elaborate pedagogical framework is required for this evaluation.

### Experience measures

Use existing test and observability infrastructure. Declare supported environments, latency budgets and assessment criteria before testing; this brief provides no measured values or passing results.

| Measure | What to observe |
| --- | --- |
| Input-to-speech-stop time | From typed submission or the defined spoken-interruption onset to actual audible cutoff, not merely invocation of a stop method or completion of STT. |
| Question-to-visible-answer time | From submission to the concise answer appearing in the correct active exploration. Distinguish retained input from server admission. |
| Stale-control frequency | Old responses, transcripts or audio reclaiming attention; include intentionally delayed completion tests. |
| Sequencing and advancement correctness | Correct concept order within the batch and a new batch only through Continue. |
| Unnecessary repetition | Whether return/recap repeats already adequately explained material or loses the conceptual thread. |
| Failure recovery | Successful recovery from audio, transcription and network failures while preserving input, content and truthful progress. |
| Learner-reported experience | Clarity, control and continuity, assessed separately from listening duration or playback completion. |

### Preferred stages and acceptance gates

Follow the user's dependency order below, adjusting it only where repository-level planning justifies a complete, testable slice. Shared ownership, interruption semantics and honest progress precede elaborate voice behavior. The Quiet Mode work in stage 4 is an internal vertical slice until its required Little Aven/floating integrations and applicable rollout gates pass; mode controls alone are not a releasable feature. Quiet Mode can be the first audio-led release while incomplete Interactive work remains behind its feature flag.

| Stage | Concrete acceptance gate | Release meaning |
| --- | --- | --- |
| 1. Shared explanation ownership | One authority tracks surface, target, source, task, speech state, supersession and confirmed progress. Delay target A preparation, choose B, then release A: only B may take attention or produce speech. | Establishes the common coordination foundation using existing infrastructure. |
| 2. Cancellation and input priority | While A generates, submit B then C with an attachment; delay teardown, lose an ACK and release old content/error/DONE after C takes control. C stays retained until safely admitted; B is visibly recoverable as superseded; old work cannot mutate C, refocus another target or speak. | Proves input preservation and safe generation-time supersession before more voice behavior is added. |
| 3. Progress and return policy | Test not-started, started, completed and uncertain concept progress. After A finishes and B is interrupted, return to B at a supported boundary or through a brief recap. Closing Little Aven follows the adopted automatic return rule; explicit pause, failed audio and restoration retain their distinct recovery behavior. | Requires truthful coverage and a lightweight fallback, without sentence-level recovery or automatic next-batch generation. |
| 4. Quiet Mode foundation | Render concise current-batch concepts and teach them sequentially; Continue obtains the next batch. Cross ordinary autoplay states, legacy lessons, TTS failure, denied playback, reload and narration beyond the prepared speech budget. Quiet Mode makes no microphone request. | First audio-led candidate; general release waits for its complete exploration flow and applicable stage-8 gates. |
| 5. Little Aven integration | In default mode, cap activation automatically gives textual expansion; in audio-led modes, it renders concise contextual content and speaks deeper teaching. With slow/failed lookup, repeated activation, reopen and reload, reuse verified child/history and preserve source/passage/depth rules. Typed questions during speech or generation follow stages 1–3. | Completes the core exploration and text-follow-up journey; textual expansion remains independently releasable against its own gates. |
| 6. Floating explanation integration | Existing actions use the same exploration history and explanation owner. Promote a speaking floating answer into Little Aven without restarting speech, creating another answer or resuming Home during the handoff. Test target changes and dismissals separately. | Required integration coverage for audio-led flows using existing contextual actions. |
| 7. Interactive Mode | Prove hands-free speech cutoff within the declared latency budget, capture, transcription, routing to existing Little Aven, concise answer, richer speech and supported return. Repeat during answer generation/playback, rapid mixed inputs, delayed STT, speaker echo, silence, denied permission, network/TTS/transcription failures and reconnect. Text fallback remains available. | Do not advertise or enable hands-free interruption until real end-to-end evidence passes. An explicit interrupt-and-record proof may be an internal step, but does not close this gate. |
| 8. Evaluation and rollout | Run the full listen/explore/follow-up/return journey and assess teaching quality, continuity and the experience measures above. Verify sequencing, grounding, cancellation, input retention, source restrictions, feature flags, sessions/history, default behavior, accessibility, layouts, supported stores and rollback. Report actual results and remaining limitations. | Release Quiet Mode when its relevant gates pass; keep unfinished Interactive behavior gated independently. Neither playback completion nor listening time proves comprehension. |

The existing [lesson journey fixtures](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/tests/e2e/lesson-journeys.audit.ts:89), [shared floating-to-panel journey](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/tests/e2e/lesson-journeys.audit.ts:479), [turn lifecycle tests](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/tests/e2e/turn-lifecycle.audit.ts:44) and [playback tests](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/tests/chat-read-aloud-playback.spec.tsx) are useful starting points for deterministic regressions. Controlled delayed completions can prove ordering rules; actual microphone, provider and audible playback evidence is additionally required for the hands-free claim. None of these gates is reported as passed by this brainstorm.
