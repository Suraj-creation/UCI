# Conversational Explainer: working notes

Date: 2026-10-31
Branch: `explainer`
Status: the user approved Goldfish review on 2026-10-31, limited to the five
unresolved design risks below. No implementation approval for a resulting
design is implied by review readiness.

These notes record the current request, confirmed decisions, and source inspection.
The earlier brief is preserved byte-for-byte at
`spec/egm/concepts_brief_slice2.md`; the earlier `design_draft.md` is unchanged.

## Requested scope

- Upgrade the concept-block graduation-cap action to open or reuse Little Aven
  and automatically explain the selected concept. Keep its text input, source
  checks, existing exploration identities, history, and depth limit.
- Keep ordinary Home chat unchanged apart from that intentional expansion
  behavior. Its expanded explanation is textual.
- Add explicitly selected Quiet Mode and Interactive Mode through the existing
  lesson launcher, sharing one instructional model and Explainer Agent.
- In both modes, show concise, coherent reference material and speak the fuller
  teaching. Quiet Mode requires no microphone. Interactive Mode adds spoken
  questions and interruption handling.
- Preserve the floating selection-action window as a view over the same
  exploration history. Coordinate it with Little Aven and lesson playback.
- Preserve server-owned lesson splitting, canonical content, existing sessions,
  feature flags, and rollout gates. Do not add a second teaching pipeline.
- Automatically explain the rendered concepts in the current small batch in
  sequence, unless the learner interrupts or changes the target. Only the
  existing Continue interaction advances the lesson to another batch. Finished
  audio is not evidence of understanding.

## Confirmed interruption rule

The user confirmed the following behavior for text questions in both modes,
and for spoken interruptions in Interactive Mode:

1. A new learner input takes control immediately.
2. Stop the current explanation and cancel speech queued for it.
3. Answer in the existing Little Aven side panel, with concise text focused on
   the learner's question and relevant concept.
4. The Explainer Agent speaks a fuller explanation of that newly rendered answer.
5. Only after explaining the answer, continue the lesson from the appropriate
   point, avoiding unnecessary repetition.
6. A further learner input interrupts that process and takes priority instead.

Continuing an explanation within the current batch and advancing to a new batch
must be distinguished. Exact return-point tracking remains a design question;
the current playback infrastructure does not establish it.

## Confirmed presentation and ownership rules

The second attachment settles the initial-presentation question:

- Preserve the existing small-batch lesson generation, concept blocks,
  graduation-cap buttons, and Continue button. Do not generate a separate whole
  course or replace Continue with autonomous lesson generation.
- In the two audio-led modes, render concise definitions, formulas,
  relationships, and necessary derivation steps. Start teaching when the batch
  is rendered and ready, grounded in what the learner can actually see.
- Explain that batch in sequence without requiring a separate action for each
  concept. On Continue, use the existing continuation mechanism, render the next
  batch, and explain it without replaying the old batch.
- One shared coordinator identifies the current explanation owner: the Home
  batch and its current unit, or a Little Aven exploration and its latest answer.
  Keep the original source concept distinct from the latest answer being taught.
- A graduation-cap click is an instruction to explain. Stop the previous
  target's speech, open or reuse the selected exploration, render its contextual
  expansion, and explain that newly rendered content. Do not require a first
  typed question.
- A selected passage remains distinct from its broader parent concept; preserve
  both identities and explain the passage in context.
- Switching between explorations transfers ownership. Old audio and delayed
  answers must not take attention back from the newer target.
- Closing Little Aven requires an explicit return policy. Use only confirmed
  explanation progress; if the return point is unknown, offer a clear fallback
  rather than claim exact resumption. The user delegates defining this policy
  to the design; no particular fallback has been chosen yet.
- New input supersedes the current explanation even while a response is still
  being generated. The existing busy-thread behavior cannot silently discard it.
  Cancellation, queuing, and transport ordering need a deliberate policy that
  preserves the latest input's priority.
- Spoken teaching adds intuition, prerequisites where needed, examples, and
  precise domain language. It must be paced and grounded, not merely read the
  concise text aloud or assume knowledge about the learner without evidence.
- Keep ordinary Home chat unchanged when neither mode is selected. The original
  request's independent cap upgrade remains textual in default mode; the new
  concise-and-spoken behavior applies to the two selected learning modes.

## Anchored working hypothesis

Extend the current small-batch lesson and Little Aven infrastructure with one
shared Explainer Agent that teaches rendered content through speech in explicitly
selected Quiet and Interactive modes, while ordinary chat keeps its existing
presentation and gains automatic textual concept expansion. Within an audio-led
lesson, explain the visible batch in sequence, let Continue alone request the
next batch, and transfer explanation ownership to the selected Little Aven
content when the learner explores or asks a question. Every new input or target
change stops superseded speech and invalidates stale work; explain the new
concise answer before continuing from a supported return point, with Interactive
Mode adding only voice interaction that can be verified end to end.

## Existing code inspected

These findings come from reading source and contracts, not runtime verification.

- `deeptutor/capabilities/lesson/loop.py` and its contract
  `spec/backend/capabilities-lesson.md`: the current lesson extension supplies
  start/continue prompt blocks. A stretch introduces at most three new concepts.
  It does not establish a complete, persisted instructional plan with a spoken
  explanation position.
- `deeptutor/capabilities/lesson/units.py`: stable structural units and the `lu1`
  contract are existing infrastructure. These units are structural groupings;
  they must not be assumed to be a validated semantic concept map.
- `web/components/chat/home/SessionViewerPanel.tsx`: selection tutor tabs carry
  source message, unit identity where grounded, nesting, and child-session
  context. Existing explorations are loaded for reuse.
- `web/context/QuizFollowupContext.tsx`: shared follow-up thread state and the
  normal turn transport already exist. `sendMessage` currently returns while
  that thread is streaming. The new input-priority rule therefore requires
  deliberate handling of a question submitted during generation, as well as
  during playback.
- `web/components/chat/home/SelectionLearningLayer.tsx`: existing selection
  actions load or prepare the passage's thread, send through the existing
  controller, and hand the same thread to the side panel. A busy thread currently
  produces a wait-and-retry message for this action flow.
- `web/features/chat/messages/ChatMessageList.tsx`, `PlayAudioButton`: existing
  playback posts text to `/api/voice/tts`, plays the returned audio blob, stops
  the prior playback owned by another such button, aborts requests, and uses a
  generation counter to reject stale results. This is reusable cancellation
  behavior, not evidence of lesson-aware resumption or live interruption.
- `web/hooks/useVoiceAutoplay.ts`: existing per-user defaults and session
  overrides apply to ordinary reply playback. New learning-mode behavior must
  define its interaction with those preferences without changing ordinary chat.
- `web/hooks/useVoiceRecorder.ts`: the current recorder captures a clip, sends
  it to `/api/voice/stt` after recording stops, then returns a transcript.
  This is not itself evidence of hands-free interruption detection.
- `deeptutor/api/routers/voice.py` and
  `deeptutor/services/voice/base.py`: separate speech-synthesis and transcription
  services exist. The inspected TTS endpoint returns the completed audio;
  live conversational voice support remains unverified.

## Design questions for review

Review scope explicitly approved by the user (settled product decisions above
must not be reopened):

- How to extend existing cancellation and playback ownership across Home,
  Little Aven, and floating explanations without a competing playback system.
- How to preserve the latest submitted question when an earlier turn is still
  generating, including cancellation acknowledgement and stale completion races.
- What progress can be confirmed from actual speech playback, and what explicit
  return policy to use when the panel closes or the return point is uncertain.
- How the selected learning mode interacts with ordinary autoplay preferences,
  audio failures, browser permissions, and session restoration.
- Whether existing voice transport can support live interruptions, and what
  additional work and verification are required if it cannot.

## Intake sources

- Original mission attachment:
  `C:/Users/Govin/.codex/attachments/2ce92ae7-07ad-41b0-912e-167dd0a4df95/Pasted text.txt`.
- User's text-and-speech interruption decision in this chat.
- Batch presentation and ownership clarification attachment:
  `C:/Users/Govin/.codex/attachments/8f3823a4-56d2-4126-b7db-553b0f13388e/Pasted text.txt`.

## Verification limits

- No application code or runtime settings changed.
- No live model, microphone, speaker, browser, or end-to-end test run.
- Existing baselines and spike reports describe earlier experiments. They do
  not verify this proposed experience.
- Review readiness was explicitly confirmed. Reviewer completion and artifacts
  must be checked separately; permission to launch is not a completed review.

## Post-review owner amendments (2026-10-31)

All six reviews subsequently completed. The user then supplied a
[recommendations attachment](<C:/Users/Govin/.codex/attachments/6d48b66a-2b2a-41da-8f44-7de9610dc05d/Pasted text.txt>)
and instructed that its refinements be incorporated. The
[owner amendments](conversational_explainer_owner_amendments.md) and
[current brief](../concepts_brief.md) record the adopted coordinator state,
input-supersession contract, lightweight progress, automatic close/return rule,
speech authorization, teaching-quality criteria, experience measures and phase
order. They supersede the earlier open return-policy question in these intake
notes; the earlier line positions are retained for historical reviewer citations.
The original review reports and synthesis remain unchanged. No new review,
application implementation or runtime verification is implied by this update.
