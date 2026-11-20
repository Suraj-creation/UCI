Reviewer: `egm-structural`. Mode: `BRAINSTORM`. Dimension: long-term tech debt and maintainability.

Six Major findings; no Blocker or Nit findings. These are design risks and reuse constraints, not claims that the proposed feature is already implemented or demonstrably broken.

1. **Major — Fence the entire explanation intent, including delayed tab resolution and turn completion.**

   **Verified evidence:** [The working hypothesis](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/conversational_explainer_working_notes.md:93) requires new input or target changes to invalidate stale work. Existing audio requests have local generation guards in [ChatMessageList.tsx:1437–1471](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/messages/ChatMessageList.tsx:1437). Other asynchronous work has different ownership: [SessionViewerPanel.tsx:672–727](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/SessionViewerPanel.tsx:672) places and focuses a tutor tab after lookup or timeout; [QuizFollowupContext.tsx:351–380](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/context/QuizFollowupContext.tsx:351) handles DONE by updating the thread and disconnecting the runner currently stored under its question key. The latter callback does not compare an expected request generation before performing those actions.

   **Inferred risk:** Adding supersession to the existing busy-thread model can expose callbacks that were safe under one active turn. An old lookup could refocus a previous exploration; an old completion could clear the replacement turn’s streaming state or disconnect its runner. Source alone does not establish that those races occur today.

   **Maintainability requirement / alternative:** Give each explanation intent an identity spanning target resolution, answer generation and playback. Preserve server turn IDs and thread identities, and require callbacks to establish that they still own the affected state before changing active attention or playback. Superseded answers can remain associated with their original history without becoming eligible for teaching. Extend the existing transport and playback protections through explicit adapters rather than adding unrelated cancellation counters to every surface.

   **Falsifiable verification:** Delay exploration A’s lookup, select B, then release A. B must retain attention. Separately, admit replacement turn B and deliver A’s delayed content/DONE callbacks: B’s message identity, streaming state, runner and playback must remain intact.

2. **Major — Preserve new input through an admission barrier; cancellation acceptance does not establish that the conversation slot is free.**

   **Verified evidence:** [QuizFollowupContext.tsx:504–519](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/context/QuizFollowupContext.tsx:504) returns immediately for a streaming thread and exposes `sendMessage` as a void operation. [FollowupChatComposer.tsx:60–72](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/quiz/FollowupChatComposer.tsx:60) also guards streaming submissions, and its cancel handler is currently a no-op at [142–146](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/quiz/FollowupChatComposer.tsx:142). On the backend, [service.py:372–392](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/app/service.py:372) accepts cancellation by submitting a coordinator command; the separately defined [cancel_turn_and_wait:395–426](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/app/service.py:395) waits for terminal state and lease release. The WebSocket adapter calls the first operation and acknowledges it at [unified_ws.py:288–302](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/api/routers/unified_ws.py:288). Admission can reject an occupied coordinated session at [request_preparer.py:822–831](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/turns/request_preparer.py:822).

   **Inferred risk:** Simply enabling the composer, stopping speech, acknowledging cancellation and submitting the replacement can lose the learner’s latest question to an admission rejection. Current UI guards may preserve an unsent draft; that is different from implementing the newly required immediate input-priority behavior.

   **Maintainability requirement / alternative:** Define a retained submission envelope containing the question, attachments, references, target identity and input order. Keep it until admission is established or an actionable failure is shown. Stop obsolete speech immediately, then use terminal/release observation or a bounded backend cancellation barrier before admission. Give submission APIs explicit retained/admitted/rejected outcomes. If several inputs arrive, preserve the latest priority and make older pending inputs’ supersession explicit; a FIFO queue that teaches every obsolete question would violate the settled behavior.

   **Falsifiable verification:** Delay cancellation teardown and lose its first ACK. Submit B, then C with an attachment, and reconnect. C must remain visible as pending/retryable until admitted, retain its attachment and contextual anchor, and eventually control the answer. Dispatch alone must never clear C as successfully handled.

3. **Major — Model floating-window handoff, target change and dismissal as distinct ownership transitions.**

   **Verified evidence:** The floating window reads the same thread as the side panel in [SelectionAnswerWindow.tsx:74–77,140–150](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/SelectionAnswerWindow.tsx:74). Handoff currently calls `revealTab` and then the ordinary floating-window close function in [SelectionLearningLayer.tsx:232–250](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/SelectionLearningLayer.tsx:232). Closing an active viewer tab instead selects a neighbouring tab or Activity home while leaving the panel open in [SessionViewerPanel.tsx:954–969](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/SessionViewerPanel.tsx:954). Panel closing is another event at [975–985](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/SessionViewerPanel.tsx:975).

   **Inferred risk:** If teaching ownership is derived independently from mounting, visibility or close handlers, “Continue in Little Aven” can accidentally trigger Home resumption, explanation restart or cancellation during a handoff of the same answer. “Closing Little Aven” also spans several existing UI events with different consequences.

   **Maintainability requirement / alternative:** Keep logical target/answer ownership separate from its displaying views. Document a compact transition table covering a new passage, same-thread handoff, active-tab close, panel close, nested Back and session change. The floating window and panel should issue semantic actions to the coordinator; their individual lifecycles should not infer lesson-return decisions. Teach an accepted answer once per explanation intent, independently of how many views render it.

   **Falsifiable verification:** While a floating answer is speaking, transfer it to Little Aven. The same child session, answer and explanation task must survive, with no extra generation or Home speech. Then exercise tab close, panel close and nested Back and check each against the chosen return transition.

4. **Major — Give explanation progress its own meaning and an honest fallback policy.**

   **Verified evidence:** The target explicitly leaves return tracking unresolved at [working_notes.md:48–50,76–79](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/conversational_explainer_working_notes.md:48). Existing playback reaches `idle` through stop, completion and errors in [ChatMessageList.tsx:1437–1442,1480–1505](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/messages/ChatMessageList.tsx:1437); cleanup disposes the audio element without exposing a retained explanation position at [1424–1434](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/messages/ChatMessageList.tsx:1424). Existing “Return to lesson” is a source scroll/focus operation at [QuizFollowupTabBody.tsx:225–243](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/quiz/QuizFollowupTabBody.tsx:225). The Continue summary determines whether an answer completed from stored text and `turn_status` in [summary.py:54–72](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/capabilities/lesson/summary.py:54).

   **Inferred risk:** Reusing `idle`, a completed text turn, the exploration summary or source navigation as “explained” progress would silently skip unheard material or imply unsupported exact resumption. These signals describe different facts.

   **Maintainability requirement / alternative:** Keep generated content, confirmed playback completion, interrupted playback and unknown progress distinct. Store progress against the particular batch/unit and explanation revision. A conservative first policy is to resume at a confirmed unit boundary: replay an interrupted unit with a clear explanation, continue after a confirmed completed unit, and offer recap/unit selection when restoration has no trustworthy checkpoint. Preserve Continue as the sole request for another batch. Audio completion establishes playback completion, never understanding.

   **Falsifiable verification:** Interrupt unit 2 after unit 1 finishes, ask a clarification, then return. Unit 1 must not replay; unit 2 must follow the declared partial-progress fallback. Repeat after audio failure and reload: neither text completion nor restored history may produce an exact-resume claim or mark unit 2 played.

5. **Major — Separate mode-directed teaching policy from ordinary reply autoplay while sharing playback ownership.**

   **Verified evidence:** [useVoiceAutoplay.ts:9–17,117–164](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/hooks/useVoiceAutoplay.ts:117) defines a per-user default and session override. [ChatMessageList.tsx:2345–2364](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/messages/ChatMessageList.tsx:2345) marks a reply fresh when streaming ends, and [2595–2600](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/messages/ChatMessageList.tsx:2595) supplies its visible message content to `PlayAudioButton`. That button independently schedules playback when preferences allow it at [1517–1525](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/messages/ChatMessageList.tsx:1517). The selected modes require richer speech rather than reading that concise visible content.

   **Inferred risk:** Routing mode teaching through the preference flag could silence a deliberately started audio-led lesson. Running both triggers could instead read the concise answer and then interrupt or compete with its richer explanation. Altering the existing session override to implement modes could also change ordinary chat after mode exit.

   **Maintainability requirement / alternative:** Decide precedence explicitly: mode-directed teaching, ordinary reply autoplay and manual playback are distinct playback intents using one arbitration boundary. Suppress ordinary fresh-reply narration for content owned by the Explainer; keep the learner’s ordinary autoplay preferences unchanged. Define restoration and blocked-playback behavior separately from stored mode selection, with explicit recovery that cannot advance explanation progress.

   **Falsifiable verification:** Cover ordinary autoplay on/off and session overrides in default, Quiet and Interactive modes. Each rendered mode answer must produce one intended richer explanation, with no second reading of its concise text. Exiting the mode must preserve ordinary preferences; restoring a session or rejecting `audio.play()` must not replay history or mark teaching complete.

6. **Major — Order spoken input at interruption onset and bind its eventual transcript to that intent.**

   **Verified evidence:** [useVoiceRecorder.ts:29–95](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/hooks/useVoiceRecorder.ts:29) records a clip, uploads it after recording stops and eventually calls the latest transcript callback; it exposes no interruption-onset event or request cancellation identity. Unmount cleanup can stop recording at [109–115](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/hooks/useVoiceRecorder.ts:109), which invokes the same stop/transcription path. The current composer appends transcription to a draft at [ChatComposer.tsx:635–642](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/ChatComposer.tsx:635). The inspected voice endpoint returns a completed transcript at [voice.py:68–94](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/api/routers/voice.py:68). Existing deterministic tests cover scripted lesson turns, cancellation and shared-thread handoff—for example [lesson-journeys.audit.ts:187–204,479–539](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/tests/e2e/lesson-journeys.audit.ts:479)—and do not establish the proposed media interaction.

   **Inferred risk:** Treating transcript arrival as a fresh input can give an older utterance priority over a newer typed question or target change. Waiting for transcription to stop obsolete speech would also violate immediate control transfer.

   **Maintainability requirement / alternative:** Define the supported interruption mechanism before claiming Interactive readiness. An explicit press-to-interrupt control can stop speech locally and create an anchored input intent before using the existing clip recorder. Hands-free onset detection requires separate end-to-end evidence. In either case, retain the input’s order and source context through capture and STT; stale transcripts must not retarget or supersede newer input merely because they finish later.

   **Falsifiable verification:** Begin voice input on A, submit a newer typed question on B, then release A’s delayed transcript. B must retain priority and context. Separately test the selected mechanism through actual capture, STT, contextual answer, TTS and playback: verify speech cutoff against a declared bound, latest-answer ownership, permission failure and absence of obsolete speech resumption. Keep this release gate scoped to the Interactive behavior being claimed; it does not block textual cap expansion or Quiet Mode.

**Read receipts**

Full reads:

- `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/agents/structural.md` — lines 1–65.
- `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/resources/document_standards/feature-spec-standard.md` — 1–36.
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/conversational_explainer_review_request.md` — 1–169.
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/conversational_explainer_working_notes.md` — 1–175.
- Both original attachments: `C:/Users/Govin/.codex/attachments/2ce92ae7-07ad-41b0-912e-167dd0a4df95/Pasted text.txt` — 1–619; `C:/Users/Govin/.codex/attachments/8f3823a4-56d2-4126-b7db-553b0f13388e/Pasted text.txt` — 1–155.
- Repository instructions: `AGENTS.md` — 1–158; `AGENT.md` — 1–32; `CODEX.md` — 1–8; `spec/README.md` — 1–150, all under `C:/Users/Govin/Desktop/deeptutor/DeepTutor/`.
- Source files under that repository: `web/context/QuizFollowupContext.tsx` — 1–762; `web/components/chat/home/SelectionLearningLayer.tsx` — 1–397; `web/components/chat/home/SelectionAnswerWindow.tsx` — 1–296; `web/hooks/useVoiceAutoplay.ts` — 1–204; `web/hooks/useVoiceRecorder.ts` — 1–119; `web/lib/selection-tutor.ts` — 1–224; `deeptutor/capabilities/lesson/loop.py` — 1–95; `spec/backend/capabilities-lesson.md` — 1–68.
- Expanded dependencies: `web/components/quiz/FollowupChatComposer.tsx` — 1–171; `web/features/chat/transport/UnifiedTurnClient.ts` — 1–141; `web/components/reading/use-read-aloud-speech.ts` — 1–94; `deeptutor/api/routers/voice.py` — 1–94; `web/tests/e2e/turn-lifecycle.audit.ts` — 1–54.

Targeted reads under `C:/Users/Govin/Desktop/deeptutor/DeepTutor/`:

- `web/components/chat/home/SessionViewerPanel.tsx` — 1–180, 400–840, 890–1058, 1060–1140.
- `web/components/quiz/QuizFollowupTabBody.tsx` — 1–155, 220–410, 475–625.
- `web/features/chat/messages/ChatMessageList.tsx` — 1370–1570, 2310–2400, 2580–2608.
- `web/tests/e2e/lesson-journeys.audit.ts` — 1–220, 330–558; full-file search for voice/audio/interruption terms.
- `web/features/chat/transport/TurnRuntimeClient.ts` — 45–90, 155–270, 290–405.
- `deeptutor/app/service.py` — 350–430.
- `deeptutor/services/session/turns/request_preparer.py` — 794–841, 1027–1074.
- `deeptutor/services/voice/base.py` — 45–138.
- `web/components/chat/home/ChatComposer.tsx` — 631–646, 705–739, 1415–1463.
- `web/components/chat/home/StandaloneComposer.tsx` — 700–802.
- `web/features/chat/components/ChatWorkspace.tsx` — 1795–1845, plus targeted ownership/cancellation searches.
- `deeptutor/capabilities/lesson/summary.py` — 1–85, plus progress/status searches.
- Search-only supplementary inspection: `spec/backend/services/session-turns.md`; targeted source searches in the transport and WebSocket adapter.

No assigned file was missing or inaccessible. Initial combined output truncation was corrected by narrower reads for the required full-read material. No earlier review artifacts were read. No files were written; no application, browser, microphone, provider or test execution was performed.
