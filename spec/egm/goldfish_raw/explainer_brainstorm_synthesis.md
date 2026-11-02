# Conversational Explainer: Goldfish brainstorm synthesis

Date: 2026-10-31. Mode: BRAINSTORM. Status: reviewed brainstorm; not an approved implementation design.

Target: [working notes](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/conversational_explainer_working_notes.md). Dispatch: [approved review scope](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/conversational_explainer_review_request.md). Source commit: `bcb8d7236da64d21aa65c1e60f6b303a1ec68913`, verified against HEAD before synthesis.

The agreed product remains intact: existing small batches and Continue, automatic teaching within the rendered batch, textual cap expansion in default mode, concise visual material with richer speech in explicitly selected Quiet and Interactive modes, existing Little Aven and floating actions, one shared instructional pipeline, and latest learner input taking priority. This review explores the five authorized risks. It does not reopen those decisions or treat the hypothesis as an unfinished implementation plan.

## Reviewer completion and original reports

All six native tasks returned final reports before synthesis began. Each was launched with `fork_turns: "none"`; no reviewer received another reviewer's findings. Two reviewer slots were used concurrently and refilled as tasks completed. There were no failures, retries, or not-run lenses. The native tool exposes canonical task names as identifiers; it did not return separate opaque IDs.

| Reviewer | Native task identifier | Status | Raw Blocker / Major / Nit | Original return |
| --- | --- | --- | --- | --- |
| egm-design | `/root/explainer_goldfish_synthesis/explainer_design` | completed, first attempt | 1 conditional / 7 / 0 | [design](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/goldfish_raw/explainer-egm-design.md) |
| egm-codebase-details | `/root/explainer_goldfish_synthesis/explainer_codebase_details` | completed, first attempt | 0 / 7 / 0 | [codebase details](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/goldfish_raw/explainer-egm-codebase-details.md) |
| egm-zoom-out | `/root/explainer_goldfish_synthesis/explainer_zoom_out` | completed, first attempt | 0 / 6 / 0 | [zoom out](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/goldfish_raw/explainer-egm-zoom-out.md) |
| egm-comprehension | `/root/explainer_goldfish_synthesis/explainer_comprehension` | completed, first attempt | 0 / 7 / 0 | [comprehension](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/goldfish_raw/explainer-egm-comprehension.md) |
| egm-implementation-readiness | `/root/explainer_goldfish_synthesis/explainer_implementation_readiness` | completed, first attempt | 0 / 7 / 0 | [readiness](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/goldfish_raw/explainer-egm-implementation-readiness.md) |
| egm-structural | `/root/explainer_goldfish_synthesis/explainer_structural` | completed, first attempt | 0 / 6 / 0 | [structural](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/goldfish_raw/explainer-egm-structural.md) |

Raw total: **41 findings: 1 conditional Blocker, 40 Major, 0 Nit**. Deduplicated disposition: **10 risks: 1 conditional Blocker, 9 Major, 0 Nit**. The Blocker is scoped to claiming/releasing the requested hands-free Interactive interruption experience. It does not block default textual expansion or Quiet Mode. The major risks need design resolution and proof in their affected slices; they are not demonstrated bugs in an implemented feature.

The raw files preserve the actual reviewer returns, including their wording, severity choices, evidence qualifications and complete read receipts. The normalized findings below combine overlapping reports rather than count agreement as runtime proof.

## Five-risk disposition

| Authorized risk | Disposition | Recommended direction | Remaining design choice / proof |
| --- | --- | --- | --- |
| 1. Cancellation and stale work across Home, Little Aven and floating explanations | Major; source-supported reuse exists. R3–R5. | One explanation owner established at learner intent; reuse playback cancellation; reconcile historic events by their own turn. | Define semantic handoffs, close/Back transitions, and guards through lookup, rendering, speech and progress. Reverse-order completion tests must leave the latest owner intact. |
| 2. Input submitted while its thread generates | Major; busy guards cannot implement the new rule unchanged. R2. | Retain the submitted envelope immediately; give the latest pending input priority; wait for safe admission after cancellation. | Choose terminal/release observation through the existing boundary or server-owned supersession, plus explicit retained/admitted/superseded/failed outcomes and store-specific retry guarantees. |
| 3. Truthful return without exact explanation progress | Major; exact resumption is unestablished. R6, R7, R9. | Versioned concept-level coverage first; never skip an interrupted concept; pause with replay/recap when the return identity is unknown. | Resolve automatic restart versus offered replay for a known interrupted concept, closure behavior, and completeness accounting. |
| 4. Autoplay and current voice compatibility | Major; useful voice primitives are partial infrastructure. R7–R9. | Mode-scoped speech authorization and one playback arbiter; preserve ordinary preferences and legacy lesson behavior. | Specify mode entry/exit, restoration, manual playback, audio failure and narration-budget policies. Cross-preference and legacy-session gates are required. |
| 5. Verifiable Interactive interruption | Conditional release Blocker. R1, R10. | Capture-time intent ordering and a separately proven hands-free detection path feeding the shared text/answer pipeline. | A gesture-based engineering slice cannot close the hands-free gate. Prove real audible cutoff, capture, transcription, contextual answer, new speech and supported return. |

## Prioritized findings

### R1 — Hands-free Interactive interruption needs independent end-to-end evidence — Blocker, conditional

**Lenses:** design #1; codebase #7; zoom-out #6; comprehension #2; readiness #6; structural #6. **Risk:** 5.

**Verified:** [useVoiceRecorder.ts:53](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/hooks/useVoiceRecorder.ts:53) transcribes from a completed recording. [ChatComposer.tsx:635](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/ChatComposer.tsx:635) places its transcript into a draft, and the mic is disabled during generation at line 1440. The inspected [voice endpoints](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/api/routers/voice.py:40) expose completed-audio TTS and uploaded-clip STT. These paths do not establish hands-free speech-onset detection or stop-before-transcription behavior.

**Inferred hazard:** dictation alone could leave obsolete teaching audible until STT finishes. This is an evidence gap for the requested experience, not proof that a particular provider or every uninspected voice path is incapable.

**Recommendation:** first use an explicit interrupt-and-record engineering slice to prove common cancellation, contextual answering and return. Keep that slice accurately labelled and unreleased as complete Interactive Mode. Separately choose and prove hands-free onset/endpoint detection, speaker-echo handling and capture lifecycle. Local detection with existing STT/TTS and a real-time voice transport are technical alternatives; neither warrants a second teaching pipeline. Set the supported device/browser matrix and a measurable cutoff bound before release.

**Falsifiable gate:** while actual teaching is audible, speak without touching a control. Old speech stops within the declared bound and before transcription completion; the anchored question appears in Little Aven, only its fuller explanation plays, and the declared return follows. Repeat during answer speech, with speaker feedback, denied permission and failed/empty transcription. No such gate was run here.

### R2 — Retain input until replacement admission is established — Major

**Lenses:** design #2; codebase #1; zoom-out #3; comprehension #1; readiness #2; structural #2. **Risk:** 2.

**Verified:** [QuizFollowupContext.tsx:504](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/context/QuizFollowupContext.tsx:504) returns on a streaming thread and exposes a void send operation. The [follow-up composer](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/quiz/FollowupChatComposer.tsx:60) also guards busy submission and has a no-op cancel callback at line 142. [WebSocket cancellation](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/api/routers/unified_ws.py:288) acknowledges command acceptance. Existing [cancel_turn_and_wait](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/app/service.py:395) separately checks terminal state and lease release. [Admission](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/turns/request_preparer.py:822) can reject while ownership remains.

**Inferred hazard:** simply removing busy guards, clearing the draft and sending after an ACK can lose a question. Current guards and serialization limit the present exposure; this is a proposed-extension risk.

**Recommendation:** synchronously retain text, attachments, references, target and submission order before stopping/cancelling older work. Keep one latest runnable pending input, with older submitted inputs visibly superseded and recoverable. Distinguish retained, cancellation accepted, teardown complete, submitted, admitted and failed. Reuse the existing cancellation-wait primitive through the established service/transport boundary, or weigh an atomic server-owned supersession operation. Do not invent a duplicate wait service or reuse submission editing to overwrite a prior question. Retries need stable submission identity; [reservation support is conditional](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/turns/request_preparer.py:835), so universal exactly-once behavior cannot be assumed. Distinguish an interruption question from an answer to a pending `ask_user` card.

**Falsifiable gate:** A generates; submit B and then C with an attachment. Delay owner release, lose the first cancel ACK, reconnect, and race natural completion with cancellation. C stays visible and actionable until admitted, has one intended visible answer, and keeps its anchor/attachment. B has a recoverable superseded disposition. Failed or uncertain delivery never clears C as handled.

### R3 — Protect current attention and thread reduction with the same intent lineage — Major

**Lenses:** design #3; codebase #2–#3; zoom-out #1; comprehension #3; readiness #3; structural #1. **Risk:** 1.

**Verified:** [reply playback](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/messages/ChatMessageList.tsx:1389) has an owner, abort controller and generation checks. [Follow-up DONE reduction](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/context/QuizFollowupContext.tsx:351) updates the last assistant message and disconnects a runner by thread key; ordinary content reduction likewise uses the latest assistant message. [turn-reconcile.ts:72](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/lib/turn-reconcile.ts:72) already demonstrates reconciliation by turn identity. Transport sequencing is not a cross-surface teaching owner.

**Inferred hazard:** enabling supersession can make formerly serialized callbacks affect a replacement message, runner, focus, audio or progression. Source alone does not demonstrate the eventual interleaving.

**Recommendation:** establish an explanation intent before asynchronous preparation. Keep its attention generation separate from server turn identity; bind source concept/passage, current answer revision and playback to that lineage. Historical events may reconcile into their original history, but may not take current attention, stop a newer runner or advance a newer batch. Reuse playback primitives behind the coordinator rather than adding another audio engine. Guard before and after asynchronous playback start as the existing player does. Record existing-style diagnostics with identifiers and discard/stop reasons rather than adding another telemetry system.

**Falsifiable gate:** hold Home TTS, A's response, error and DONE; select B or Continue into a newer batch, then release old callbacks in reverse order. The current answer identity, busy state, runner, focus and progress remain correct; old work never speaks or advances the new batch.

### R4 — Resolve exploration identity before automatic cap generation — Major

**Lenses:** design #4; codebase #4; zoom-out #2; comprehension #3; readiness #1; structural #1. **Risks:** 1 and 2.

**Verified:** the [cap route](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/components/ChatWorkspace.tsx:1831) uses the passive opening path. [Its timeout fallback](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/SessionViewerPanel.tsx:699) may open a provisional new thread and adopts an existing child only while nothing has been sent. [prepareSelectionTutorTab](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/SessionViewerPanel.tsx:731) is the existing immediate-action seam; [floating actions](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/SelectionLearningLayer.tsx:133) already guard preparation with action identity. The [lookup loader](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/SessionViewerPanel.tsx:555) currently returns empty rows after a listing failure.

**Inferred hazard:** adding send-on-open can create a duplicate child before reuse resolves. Strict preparation alone still needs to distinguish failed lookup from confirmed absence.

**Recommendation:** associate automatic expansion with an explicit cap intent; reuse strict preparation, source checks and hydration before send/reveal. Allow a loading panel while identity resolves. Represent lookup failure separately and expose retry rather than creating a child from inconclusive lookup. Deduplicate repeated delivery of the same intent; mounts, reopening and restoration must not submit. Preserve nested context and the selected passage separately from its parent concept.

**Falsifiable gate:** seed an existing exploration; delay lookup beyond the timeout, fail it, double-click, and switch targets. An inconclusive lookup produces no new child. A successful retry reuses the saved history, and an old lookup cannot refocus or speak. Reload/reopen produces no automatic duplicate expansion.

### R5 — Separate logical explanation ownership from view handoff and closure — Major

**Lenses:** codebase #3; comprehension #4; structural #3. **Risk:** 1.

**Verified:** [SelectionAnswerWindow](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/SelectionAnswerWindow.tsx:140) reads the shared thread. [Promotion to Little Aven](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/SelectionLearningLayer.tsx:232) reveals the existing tab and then calls the ordinary floating close function. [Tab close and panel close](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/SessionViewerPanel.tsx:954) have distinct existing consequences.

**Inferred hazard:** deriving audio effects from view mounting or treating every close as a Home return can restart teaching or resume Home during promotion of the same answer.

**Recommendation:** represent the explanation target and its displaying view separately. Specify semantic transitions for new target, same-answer promotion, dismissal, active-tab close, panel close, nested Back, Continue and session exit. Views request transitions; their mount/close effects do not independently decide resumption. A newer answer in the same exploration is a new teaching intent; a view change for the same answer is not.

**Falsifiable gate:** promote a speaking floating answer into Little Aven with both views mounted during the handoff. Child session, answer and speech task survive without restart, duplicate generation or Home speech. Each subsequent close/Back event follows its declared transition once.

### R6 — Use versioned playback coverage and a truthful return fallback — Major

**Lenses:** design #5; codebase #5; zoom-out #4; comprehension #5; readiness #4; structural #4. **Risk:** 3.

**Verified:** [playback cleanup](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/messages/ChatMessageList.tsx:1424) discards the audio object; idle is reachable through stop, completion and error. Existing [Return to lesson](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/quiz/QuizFollowupTabBody.tsx:225) scrolls/focuses a source. The [Continue summary](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/capabilities/lesson/summary.py:54) records text/turn facts, not played teaching or understanding.

**Inferred hazard:** a generated message, TTS response, idle state, stored exploration summary or elapsed time could be mistaken for completed teaching. Regeneration makes an old timestamp especially unreliable.

**Recommendation:** begin with confirmed complete delivery for a particular batch, unit/content revision and narration revision. Mark interrupted, failed and unknown coverage separately. After a clarification is fully spoken, a known first unfinished concept can be replayed from its beginning with an honest cue, then the remaining current batch explained. Skip only unchanged concepts with complete coverage. If the identity/checkpoint is unavailable, pause and offer replay/recap or unit selection. Panel closure should stop the active exploration and use an explicit return transition; recommend a paused Resume/Replay choice on closure, especially for unfinished clarification. Continue alone requests another batch. The automatic-restart versus offered-replay choice remains open, as recorded below.

**Falsifiable gate:** A finishes, B is interrupted midway, then a clarification is taught. The chosen policy neither replays A nor silently skips B. Source/narration changes, failure and reload invalidate incompatible checkpoints. No exact mid-sentence resumption or understanding is claimed, and no next batch is generated automatically.

### R7 — Successful audio end is insufficient if narration was silently truncated — Major

**Lenses:** design #8; codebase #5. **Risks:** 3 and 4.

**Verified:** [synthesize_speech](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/voice/__init__.py:55) prepares speech using `max_input_chars`; [speech preparation](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/voice/base.py:253) can keep only a prefix. [The source default](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/voice/config.py:23) is 4,096 characters; runtime configured values were not inspected. The [HTTP response](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/api/routers/voice.py:61) contains audio without a coverage/truncation receipt.

**Inferred hazard:** richer narration could finish playing a prefix and incorrectly mark the concept explained. Browser abort also does not prove provider computation or billing stopped.

**Recommendation:** weigh bounded whole-concept narration against coherent derived speech segments with explicit complete-coverage accounting. Bound the prepared speech input, including speech normalization, rather than assume raw script length fits. Fail explicitly instead of silently claiming complete delivery when coverage is incomplete. Speech segmentation must preserve server-owned lesson units; it is not a new lesson splitter. Bound synthesis/prefetch work and invalidate queued segments on every ownership change.

**Falsifiable gate:** exceed the effective preparation ceiling with a recognizable final clause. Completion is forbidden until coverage includes that clause or an explicit unsupported/shorten outcome is shown. Interrupt during synthesis and confirm the declared bound on outstanding work and zero stale playback. No provider cost or cancellation guarantee was measured.

### R8 — Keep mode speech authority separate from ordinary autoplay and legacy lesson flags — Major

**Lenses:** design #6; codebase #6; zoom-out #5; comprehension #6; readiness #5; structural #5. **Risk:** 4.

**Verified:** [autoplay](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/hooks/useVoiceAutoplay.ts:117) resolves session override before global default. [Fresh-reply playback](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/messages/ChatMessageList.tsx:1517) independently reads visible message text. [Legacy lesson restoration](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/turns/request_preparer.py:208) reads a Boolean `lesson_mode`, and [lesson start](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/turns/request_preparer.py:643) persists it.

**Inferred hazard:** inheriting ordinary autoplay could silence an explicitly selected mode, while running both paths could play concise text alongside richer teaching. Treating a legacy lesson Boolean as audio consent would change old sessions.

**Recommendation:** explicit audio-mode launch authorizes coordinated speech only for that learning experience. Preserve ordinary preferences and Boolean lesson semantics; use an explicit optional mode identity whose absent/unsupported value retains ordinary behavior. Suppress ordinary fresh-reply autoplay for mode-owned content and arbitrate manual playback through the same owner. Define a mode-local pause that stops queued teaching, restoration into a paused state, explicit transitions and feature rollback. Quiet Mode never requests a microphone.

**Falsifiable gate:** cross global on/off, session override unset/on/off, default/Quiet/Interactive, legacy Boolean-only sessions, reload, mode exit and rollback. Each mode-owned answer has one richer speech producer; ordinary preferences retain their values; restoration does not replay history or acquire a mic.

### R9 — Keep answer readiness, audio failure and completed teaching distinct — Major

**Lenses:** comprehension #7; related design #6, codebase #6 and zoom-out #5. **Risks:** 3 and 4.

**Verified:** the floating [ready status](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/SelectionAnswerWindow.tsx:147) concerns text streaming. [TTS and browser playback failures](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/messages/ChatMessageList.tsx:1460) notify and stop; they do not define lesson return. The agreed interruption sequence requires teaching the new answer before continuing.

**Inferred hazard:** interpreting an audio error as completion can resume before the question is taught; permanent waiting can strand a valid answer.

**Recommendation:** preserve the rendered answer and explanation artifact, expose audio-specific retry and an explicit text-based recovery choice, and keep progress incomplete. Retry audio without regenerating duplicate answers. A new input or target invalidates that retry. Define whether an explicit learner recovery action may leave the audio-led sequence; do not silently record failed speech as success.

**Falsifiable gate:** fail TTS or reject `audio.play()` after concise text arrives. The answer survives, no automatic return occurs, and retry does not create another text answer. Switch targets while retry is pending; the old speech remains silent.

### R10 — Order voice input at capture/onset, not at transcript completion — Major

**Lenses:** design #7; codebase #7; zoom-out #6; comprehension #2; readiness #7; structural #6. **Risks:** 1, 2 and 5.

**Verified:** [useVoiceRecorder.ts:21](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/hooks/useVoiceRecorder.ts:21) updates its transcript callback to the latest render. [STT completion](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/hooks/useVoiceRecorder.ts:71) has no capture generation or abort signal and calls that current callback. [Unmount cleanup](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/hooks/useVoiceRecorder.ts:109) stops recording and can trigger the same transcription-producing handler.

**Inferred hazard:** adapting the hook to auto-submit could let an older utterance answer against a newer concept or outrank newer text. The current dictation flow is not itself proof of this future failure.

**Recommendation:** create an anchored input intent at interruption onset/capture initiation and carry its session, target and priority through permission acquisition, recording, STT, submission and answer speech. Abort obsolete work where supported and still reject stale completions. A late transcript remains recoverable under its original context; it does not become a new priority event merely by finishing late. Release late-acquired mic tracks after supersession or session exit.

**Falsifiable gate:** start voice A, delay permission or STT, select B and submit newer text C, then release A. C/B retain attention; A neither changes the current draft nor submits/speaks against B. Repeat after unmount and during a second spoken answer.

## Disagreements and technical alternatives retained

| Choice | Review positions | Synthesis recommendation; still needs design resolution |
| --- | --- | --- |
| Severity of missing live interruption proof | Design calls it a conditional Blocker; other lenses use Major or explicitly report no whole-feature blocker. | Normalize to an Interactive release Blocker only. All agree source-only dictation is insufficient evidence; no entire-feature rejection is justified. |
| Returning to known interrupted concept B | Zoom-out, readiness and structural favor replaying B from its beginning after the clarification; design and comprehension favor offered replay/recap when the position is unknown. | Automatically restart B only after successful answer teaching when its immutable identity and completed predecessors are known; label the restart. On closure, missing identity, changed content or uncertain checkpoint, pause with a clear replay/recap choice. The final design must approve this policy explicitly. |
| Safe replacement admission | Most lenses favor retained latest input plus cancellation/settlement; readiness also proposes atomic server supersession. | Reuse `cancel_turn_and_wait` and existing receipts as the starting point. Choose how the established adapter exposes/observes settlement. Atomic supersession is viable if it materially simplifies correctness; a duplicate cancellation service and edit-message semantics are unnecessary. |
| Voice delivery approach | Reviewers propose explicit interrupt-and-record as a minimal proof and separate hands-free detection as additional work. | Preserve the requested hands-free product gate. A control-gesture slice validates shared engineering only. Compare local detection plus existing STT/TTS with a real-time voice I/O adapter using the same instructional state; provider capability remains unverified. |
| Complete narration | Design/codebase offer bounded narration, complete speech segmentation or explicit rejection. | Prefer the smallest approach that proves full coverage. The design must choose its budget/completeness contract before playback can mark a concept complete. |

## Read receipts and evidence limits

All six reviewers reported full reads of their assigned persona, the target, dispatch, both original attachments, the feature standard, and the four repository instruction documents. Zoom-out also read the zoom-out standard; readiness also read the implementation-readiness standard. Required reads were reported complete, including narrower rereads after truncated output where necessary. No assigned file was missing or inaccessible.

Common full-read sources: [mission attachment](<C:/Users/Govin/.codex/attachments/2ce92ae7-07ad-41b0-912e-167dd0a4df95/Pasted text.txt>), [batch clarification](<C:/Users/Govin/.codex/attachments/8f3823a4-56d2-4126-b7db-553b0f13388e/Pasted text.txt>), [AGENTS.md](C:/Users/Govin/Desktop/deeptutor/DeepTutor/AGENTS.md), [AGENT.md](C:/Users/Govin/Desktop/deeptutor/DeepTutor/AGENT.md), [CODEX.md](C:/Users/Govin/Desktop/deeptutor/DeepTutor/CODEX.md), [spec README](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/README.md), [feature standard](C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/resources/document_standards/feature-spec-standard.md). Additional standards: [zoom-out](C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/resources/document_standards/zoom-out-standard.md), [implementation readiness](C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/resources/document_standards/implementation-readiness-standard.md).

| Reviewer | Persona actually read | Source-read receipt retained |
| --- | --- | --- |
| design | [design_critic.md](C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/agents/design_critic.md) | [Full/targeted files and ranges](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/goldfish_raw/explainer-egm-design.md) |
| codebase details | [codebase_details.md](C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/agents/codebase_details.md) | [Full/targeted files, ranges and exploratory miss](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/goldfish_raw/explainer-egm-codebase-details.md) |
| zoom out | [zoom_out.md](C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/agents/zoom_out.md) | [Full/targeted files and ranges](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/goldfish_raw/explainer-egm-zoom-out.md) |
| comprehension | [comprehension.md](C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/agents/comprehension.md) | [Full/targeted files and ranges](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/goldfish_raw/explainer-egm-comprehension.md) |
| readiness | [implementation_readiness.md](C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/agents/implementation_readiness.md) | [Full/targeted files, ranges and exploratory misses](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/goldfish_raw/explainer-egm-implementation-readiness.md) |
| structural | [structural.md](C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/agents/structural.md) | [Full/targeted files and ranges](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/goldfish_raw/explainer-egm-structural.md) |

Full and targeted reads are deliberately distinguished in those original receipts; search excerpts are not full-file audits. Guessed exploratory paths that were absent were resolved through actual source or excluded from conclusions. Native final returns establish task completion; reported read receipts are not a claim of independent runtime verification.

The synthesizer read the integration/persona instructions, all common concept inputs and standards, and directly checked the key cancellation barrier, WebSocket ACK, playback guards, voice hooks/endpoints, cap lookup failure/fallback, speech truncation, floating handoff and legacy lesson preference source. Existing [lesson fixtures](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/tests/e2e/lesson-journeys.audit.ts:89) and [turn lifecycle tests](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/tests/e2e/turn-lifecycle.audit.ts:44) were inspected; their presence is not passing evidence.

No application code, existing design draft, runtime settings, secrets, user data, or history was changed. Reviewers remained read-only. Review deliverables are the six raw returns, this synthesis and the replacement concept brief. The root also preserved the former brief byte-for-byte as [concepts_brief_slice2.md](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/concepts_brief_slice2.md) and repointed historical Slice 2 references in [components-chat-home.md](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/web/components-chat-home.md), [web/tests.md](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/web/tests.md), [api-sessions.md](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/backend/api-sessions.md), and [session-turns.md](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/backend/services/session-turns.md) to that archive. The preserved archive remains unchanged. No application import, dependency install, live provider call, browser, microphone, speaker or executable application test was run. Latency, provider cancellation/cost, instructional quality and learning outcomes remain unmeasured. All verification cases above are proposed acceptance gates.

## Handoff

The resulting [concept brief](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/concepts_brief.md) carries the settled requirements, technical alternatives, recommended return policy and staged acceptance gates. The next step is a design that explicitly resolves the listed choices, followed by its own approval and implementation checks. This brainstorm does not approve implementation or establish any release gate as passed.
