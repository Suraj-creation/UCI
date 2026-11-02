# Interactive continuation: gap analysis

Date: 2026-11-02 (Asia/Calcutta). Checkout: `explainer`,
`bcb8d7236da64d21aa65c1e60f6b303a1ec68913`. Existing uncommitted I1–I8 work
is the starting point and is preserved. The owner requested continued
implementation and deferred live speech tests in this chat.

## Current boundaries

| Boundary | Inspected current behavior | Required continuation |
| --- | --- | --- |
| Capture | `useVoiceRecorder` safely cancels manual clips; no hands-free adapter exists | Isolated PCM/onset/endpoint candidate and cancellable voice-input adapter |
| Input identity | I2 freezes complete outgoing requests; no transcript exists at onset | Separate immutable capture intent; final request gets its own submission ID |
| Teaching ownership | Coordinator fences targets/jobs; input requires final retained payload | Synchronous onset event stops/invalidates teaching without submitting a placeholder |
| Source | Home renderer receipts and Little Aven selections own grounding | Capture exact source/scope/experience before asynchronous capture or transcription |
| Policy | Fresh authorization, 2 s polls/deadlines; polling requires `runAuthorized` | Include independent microphone authority in monitoring; revoke on paused playback too |
| Mode request | Canonical request, startup, continuation, child retention and recovery are Quiet-specific | Reconcile together before public Interactive activation; no Quiet alias for speech |
| Release | Server and client explicitly advertise Interactive false | Preserve until configured STT, environment, integrated journey and S-VOICE pass |
| Provider | Separate configured finite STT and strict TTS exist | No provider replacement or speech-owned tutor; no live calls in this deferred-media pass |
| UI | Shared player/composers exist; Quiet excludes ordinary recorder | Accessible isolated prototype states/recovery; public selection only when qualified |

The November 2 Quiet recovery/default changes supersede the older default-off
reports. Keep `policy_unavailable`, `checkpoint_unavailable`, explicit retry,
fresh positive authorization, the 4 s foreground bound, and silent restoration.

## Authorized implementation boundary

The approved design already specifies the candidate parameters (200 ms pre-roll,
700 ms silence endpoint, 15 s utterance bound), shared coordinator, I2 admission,
strict narration and return behavior. No replacement design or new provider is
selected here. Implement the candidate in isolation, deterministic source/intent
plumbing and independent microphone-policy monitoring. A detector candidate is
not a verified speech mechanism. Do not wire its output to autonomous public
submission or advertise support from synthetic fixtures.

F21 production integration and mode exposure remain dependent on S-VOICE's
mechanism selection. The existing I7 sequencing is not rewritten as a pass.
The capture experiment must demonstrate the missing behavior before its adapter
is enabled in the application. No raw audio or microphone permission is saved
in checkpoints or repository evidence.

## Remaining release prerequisites

Configured STT inference/latency, 100 physical interruptions in each foreground
Windows Chrome/Edge candidate with a wired headset, synchronized input/output
cutoff measurements, ten-minute echo/silence trials, transcript/routing scores,
and the common I8 narration/teaching and typed-cutoff gates remain unverified.
The owner deferred these live trials; deterministic checks cannot replace them.
