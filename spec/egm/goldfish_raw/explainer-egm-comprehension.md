Reviewer: `egm-comprehension` — Naive-Reader-Brainstormer, `BRAINSTORM`.

Seven Major findings; no Blocker or Nit findings. These concern the five authorized risks and keep the settled product behavior fixed.

1. **Major — “Takes control” needs a visible input-acceptance contract.**  
   **Dimension:** UX & Developer Ergonomics. **Risk:** preserving learner input during generation.

   The learner needs to distinguish “AVEN retained my question while stopping the previous task” from “my question was rejected” and “a later question superseded this one.” Otherwise, stopping speech immediately can appear to acknowledge a question that the conversation transport never accepted.

   **Verified:** The target requires immediate priority and preservation during generation ([working notes](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/conversational_explainer_working_notes.md:39), lines 39–46 and 80–83). Existing [`sendMessage`](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/context/QuizFollowupContext.tsx:504), lines 504–518, returns while streaming and returns no acceptance result. [`FollowupChatComposer`](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/quiz/FollowupChatComposer.tsx:60), lines 60–72, also rejects busy-thread submissions; lines 142–146 make its cancellation handler a no-op. When an `ask_user` card is pending, lines 62–70 route typed input into the existing turn instead. The shared composer clears text after invoking its send callback ([`ChatComposer`](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/ChatComposer.tsx:709), lines 709–728).

   **Inferred hazard:** Merely removing a busy guard would not establish reliable acceptance. Draft clearing, cancellation, submission, and an old turn’s completion could disagree about which question is active. Source inspection does not establish that these races currently occur.

   **Ergonomic requirement / mitigation:** Retain the submitted question and its context before starting cancellation. Expose clear states such as retained, sending, accepted, superseded, and failed; clear the editable draft only once responsibility has transferred. A latest-pending-input policy fits the settled priority rule better than a FIFO queue that answers obsolete questions first. A superseded pending question should remain visibly recoverable rather than disappear. Explicitly distinguish a new interruption question from an answer to an existing `ask_user` request.

   **Falsifiable verification:** While Q1 generates, submit Q2 and then Q3; delay cancellation acknowledgement and deliver Q1’s terminal event late. Q3 remains visible and is answered exactly once. Q2 has an explicit superseded/recoverable state. Neither Q1 nor Q2 can resume speech. If cancellation or submission fails, Q3 remains available with an actionable recovery path.

2. **Major — “Spoken interruption” needs an explicit trigger and ordering rule.**  
   **Dimension:** UX & Developer Ergonomics. **Risk:** verifiable Interactive Mode interruption.

   A learner cannot infer whether speaking alone interrupts AVEN, pressing a microphone control interrupts it, or finishing transcription interrupts it. Those are materially different experiences. The concept should also specify which input wins when an older utterance finishes transcription after a newer typed question.

   **Verified:** [`useVoiceRecorder`](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/hooks/useVoiceRecorder.ts:29), lines 29–95, starts explicit clip recording and submits STT only in `onstop`. Lines 83–85 deliver the result to the current callback; the hook exposes no captured explanation identity or utterance-priority identifier. The existing composer appends transcripts to the draft rather than submitting a question ([`ChatComposer`](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/ChatComposer.tsx:635), lines 635–642), and disables its recording control while streaming (lines 1432–1440). The inspected [`voice.py`](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/api/routers/voice.py:40), lines 40–94, provides completed TTS responses and uploaded-clip transcription.

   **Inferred hazard:** Reusing this dictation flow alone would not make speech onset stop teaching. A late transcript could also be mistaken for the newest intention or be interpreted against a target selected after recording began. This is a limit of the inspected path, not proof that every possible repository voice path lacks live support.

   **Ergonomic requirement / alternatives:** Choose and communicate the interruption trigger. Explicit press-to-interrupt can stop playback immediately and then reuse clip transcription; hands-free interruption requires a separately demonstrated detection path. Bind the utterance to the target and priority event established at capture/interruption time, then reject a late transcript if newer learner intent superseded it. Show recording, transcribing, and answering as distinct states.

   **Falsifiable verification:** During audible teaching, use the advertised interruption gesture and measure playback stop from that gesture—not from STT completion. Delay STT, type a newer question, then release the old transcript. It must not reclaim attention. Also verify denied microphone permission, empty transcription, speaker audio leaking into capture, and a second interruption during the spoken answer. Until this complete path is demonstrated, Interactive interruption remains unverified; default textual expansion and Quiet Mode need not be blocked.

3. **Major — Explanation ownership must be granted by learner intent, not by a delayed lookup finishing.**  
   **Dimension:** UX & Developer Ergonomics. **Risk:** stale responses and target changes.

   The concept promises that an old exploration cannot take attention back, but “target changed” must cover the preparation period before a thread or answer exists.

   **Verified:** The target makes cap clicks instructions to explain and forbids delayed work reclaiming attention ([working notes](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/conversational_explainer_working_notes.md:68), lines 68–75). [`openTutorTab`](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/SessionViewerPanel.tsx:651), lines 651–727, performs asynchronous lookup; its `place` function selects the tab and opens the panel (lines 672–696), and its timeout or later lookup can call that function (lines 699–710). The floating action path already uses a request identity to reject superseded preparation ([`SelectionLearningLayer`](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/SelectionLearningLayer.tsx:133), lines 133–170).

   **Inferred hazard:** Adding automatic cap explanation to the existing opening path without a shared intent check could let slow selection A open, explain, or regain focus after the learner selected B. The source establishes the integration hazard, not a discovered runtime bug in the proposed feature.

   **Ergonomic requirement / mitigation:** Establish the selected target immediately at the learner action, before lookup, hydration, text generation, or TTS. Every later result must demonstrate that it still belongs to that intention before changing focus or starting speech. Reuse the floating flow’s preparation guard as a pattern, extended across surfaces. Clearly retain or report a failed current selection rather than silently returning to an earlier one.

   **Falsifiable verification:** Delay A’s lookup, select B, let B become active, and then complete A’s lookup and TTS. A may be retained in its own exploration if the chosen persistence policy allows it, but must not reopen the panel, become active, or speak.

4. **Major — Moving an explanation between views must be distinguished from changing its target.**  
   **Dimension:** UX & Developer Ergonomics. **Risk:** cancellation and ownership across floating explanations and Little Aven.

   “Follow the active surface” can be misread as granting each mounted view a separate explanation lifecycle. A floating answer moving into Little Aven is still the same exploration and answer.

   **Verified:** The floating window reads the shared thread and selects its latest assistant answer ([`SelectionAnswerWindow`](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/SelectionAnswerWindow.tsx:140), lines 140–157). “Continue in Little Aven” calls `revealTab` and then closes the floating answer ([`SelectionLearningLayer`](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/SelectionLearningLayer.tsx:232), lines 232–250). The same close function also handles dismissal; outside pointer presses invoke it (lines 287–297). Panel tab closing selects another tab, while panel closing is a separate callback ([`SessionViewerPanel`](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/SessionViewerPanel.tsx:954), lines 954–985).

   **Inferred hazard:** A generic “window closed → return to Home” rule would conflict with floating-to-panel promotion. Starting speech independently on either view’s mount could repeat an explanation or allow the two views to compete.

   **Ergonomic requirement / mitigation:** Define explanation ownership using exploration/answer identity, with presentation location tracked separately. Treat promotion to Little Aven as a handoff that preserves the current explanation. Distinguish explicit dismissal, panel closure, active-tab change, and session change when applying cancellation and return policies.

   **Falsifiable verification:** Promote a speaking floating answer into Little Aven. It neither restarts nor triggers Home resumption, and the same answer/history remains active. Then close the panel or choose another exploration and verify that the documented transition occurs exactly once, with no late playback from the previous owner.

5. **Major — “Appropriate return point” must not conceal a skipped unfinished concept.**  
   **Dimension:** UX & Developer Ergonomics. **Risk:** truthful return policy.

   A fresh reader can understand the proposed flow but cannot yet predict what happens after interrupting the middle of concept B. “Next known uncompleted concept” must include B unless its explanation actually finished; it must not mean C simply because B’s audio was generated or partially played.

   **Verified:** The target explicitly leaves the return policy unresolved and disclaims exact tracking ([working notes](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/conversational_explainer_working_notes.md:44), lines 44–50 and 76–79). Existing [`PlayAudioButton`](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/messages/ChatMessageList.tsx:1424), lines 1424–1441, stops and disposes its audio reference and blob URL. Its public state is idle/loading/playing (line 1416); `onended` returns it to idle (lines 1480–1484). This inspected component exposes neither a lesson checkpoint nor resumable explanation position.

   **Inferred hazard:** Reusing idle or generation-complete as “explained” could silently skip unfinished teaching. Calling a restart “resume” would overstate what is supported.

   **Ergonomic requirement / alternatives:** Track explanation delivery separately from learner understanding. Automatically return only from a confirmed boundary. When position is unknown, explicitly offer replay of the interrupted concept or a clearly identified recap; do not claim exact resumption. Reserve the existing Continue action for obtaining the next batch. A restored session with no trustworthy playback checkpoint should use the same honest fallback.

   **Falsifiable verification:** Interrupt B halfway through a three-concept batch, ask nested questions, and close Little Aven. With no precise cursor available, the UI identifies the uncertainty and offers the documented B fallback; it does not silently skip B, replay completed A, or request a new batch. Repeat after reload with no saved playback progress.

6. **Major — Selected learning modes need explicit precedence over ordinary autoplay preferences.**  
   **Dimension:** UX & Developer Ergonomics. **Risk:** autoplay compatibility.

   The settled modes must teach through speech, yet the existing playback preference can explicitly disable automatic reply audio. Learners need to know what starting a mode authorizes, what stopping audio means, and what happens after session restoration.

   **Verified:** Existing autoplay resolves `sessionOverride ?? globalDefault` ([`useVoiceAutoplay`](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/hooks/useVoiceAutoplay.ts:117), lines 117–164), including explicit session-off overrides. Existing reply audio starts only when both `autoPlayFresh` and `autoplayEnabled` are true ([`ChatMessageList`](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/messages/ChatMessageList.tsx:1517), lines 1517–1525). Ordinary history hydration deliberately does not trigger fresh-reply autoplay (lines 2345–2364). The target requires automatic teaching in selected modes while retaining ordinary-chat behavior.

   **Inferred hazard:** Direct reuse could leave a selected audio-led lesson unexpectedly silent. Enabling the existing session preference as a shortcut could also make later ordinary replies speak unexpectedly.

   **Ergonomic requirement / recommendation:** Treat explicitly starting an audio-led mode as speech authorization scoped to that active learning experience, with a clear stop/pause control. Preserve the ordinary global and session preferences. Restoring the selected mode should restore its visible state without claiming that speech has resumed; require an explicit recovery action when playback or browser permission is unavailable.

   **Falsifiable verification:** Exercise global on/off crossed with session on/off, start each selected mode, then exit to ordinary chat. Mode speech follows the documented rule and ordinary preferences retain their values. Reloading does not unexpectedly replay old teaching. A blocked `audio.play()` produces an understandable action to start audio.

7. **Major — “Answer ready” must remain distinct from “answer explained” when audio fails.**  
   **Dimension:** UX & Developer Ergonomics. **Risk:** voice failures and continuity.

   The interruption sequence promises to explain the new answer before returning to the lesson. If concise text succeeds but richer speech fails, a generic idle/error state leaves the learner unsure whether to wait, retry, or continue.

   **Verified:** The target requires fuller spoken teaching after rendering the concise answer and before lesson return ([working notes](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/conversational_explainer_working_notes.md:41), lines 41–45). The floating view’s existing “Explanation ready” status is based on text preparation/streaming ([`SelectionAnswerWindow`](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/SelectionAnswerWindow.tsx:147), lines 147–157). Existing TTS/playback failures notify and stop playback ([`ChatMessageList`](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/messages/ChatMessageList.tsx:1460), lines 1460–1468 and 1486–1505); they do not encode lesson-return behavior.

   **Inferred hazard:** Treating audio failure like successful completion could resume the lesson before the question has been taught. Treating it as permanent waiting could strand the lesson despite successful text generation.

   **Ergonomic requirement / alternatives:** Retain the successful contextual answer, identify speech as unavailable, and provide retry plus an explicit text-based recovery option where appropriate. Failed or blocked speech must not count as completed delivery. A retry must still belong to the current question; newer input cancels it. This preserves the concise primary presentation while allowing access to the missing teaching when needed.

   **Falsifiable verification:** Fail TTS after the concise answer appears. AVEN reports that text is ready and speech failed, preserves the answer, and does not silently resume. Retry succeeds without regenerating duplicate answers. If the learner selects B before the retry finishes, the old audio cannot start or resume.

Actual read receipts:

- **Full reads:**  
  `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/agents/comprehension.md` — 1–69.  
  `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/resources/document_standards/feature-spec-standard.md` — 1–36.  
  `C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/conversational_explainer_review_request.md` — 1–169.  
  `C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/conversational_explainer_working_notes.md` — 1–175.  
  `C:/Users/Govin/.codex/attachments/2ce92ae7-07ad-41b0-912e-167dd0a4df95/Pasted text.txt` — 1–619.  
  `C:/Users/Govin/.codex/attachments/8f3823a4-56d2-4126-b7db-553b0f13388e/Pasted text.txt` — 1–155.  
  `C:/Users/Govin/Desktop/deeptutor/DeepTutor/AGENTS.md` — 1–158.  
  `C:/Users/Govin/Desktop/deeptutor/DeepTutor/AGENT.md` — 1–32.  
  `C:/Users/Govin/Desktop/deeptutor/DeepTutor/CODEX.md` — 1–8.  
  `C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/README.md` — 1–150.  
  `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/hooks/useVoiceAutoplay.ts` — 1–204.  
  `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/hooks/useVoiceRecorder.ts` — 1–119.  
  `C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/api/routers/voice.py` — 1–94.  
  `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/quiz/FollowupChatComposer.tsx` — 1–171.  
  `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/SelectionAnswerWindow.tsx` — 1–296.

- **Targeted source reads:**  
  `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/context/QuizFollowupContext.tsx` — 1–115, 175–223, 265–500, 504–660.  
  `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/quiz/QuizFollowupTabBody.tsx` — 1–130, 320–531, 533–624.  
  `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/SessionViewerPanel.tsx` — 196–245, 325–359, 400–421, 537–792, 870–930, 944–1048, 1087–1220.  
  `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/SelectionLearningLayer.tsx` — 1–82, 115–299, 375–397.  
  `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/messages/ChatMessageList.tsx` — 1387–1560, 2335–2387, 2580–2611.  
  `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/StandaloneComposer.tsx` — 140–165, 700–806.  
  `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/ChatComposer.tsx` — 622–645, 698–732, 775–781, 890–906, 1426–1457.

No assigned file was missing or inaccessible. Earlier review artifacts and other reviewers’ findings were not read. No writes, provider calls, installs, browser runs, runtime tests, settings contents, secrets, stored conversations, or memory services were accessed. Source findings establish integration risks; they do not establish passed or failed end-to-end interruption behavior.
