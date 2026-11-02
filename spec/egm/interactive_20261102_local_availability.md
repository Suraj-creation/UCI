# Owner amendment: explicit local learning choices, 2026-11-02

The owner requested: “interactive mode is not even visible there in home chat
also make all of these features default, all should be activated depends on user
on what to go with while learning”. They previously deferred physical speech
tests: “Continue implementation; live speech tests later”.

This supersedes the candidate-only visibility hold for local use. All seven
lesson feature settings default true and the owner’s preview and normal runtime
homes have those flags saved. Explicit false settings and operator overrides are
still respected. The backend checks compatible guarded store interfaces and
fresh mode policy; the frontend uses the returned Interactive capability instead
of unconditionally replacing it with false.

Home offers labeled Chat, Step by step, Quiet and Interactive choices. Choosing
a radio option starts no work; Send starts the chosen lesson through the one
shared foundation. Interactive listening requires a separate explicit Enable
listening action after a verified source is displayed. Quiet never requests a
microphone. Mount, reload, restored checkpoints, reconnect and healthy policy
refresh never arm listening or authorize playback. Pause/Stop/Exit revoke capture.
Both modes share canonical Little Aven history, immutable final I2 requests,
settlement, CAS, narration and the player; only Continue requests another batch.

Availability is not S-VOICE qualification. No actual learner microphone or
acoustic cutoff measurements were collected in this continuation. The energy
detector, echo handling and completed-clip latency remain unqualified against
the original release thresholds. Historical I7/I8 reviews and results are
preserved; their outstanding teaching/acoustic gates are not silently passed.

The original preview runtime is
`C:\Users\Govin\AppData\Local\Temp\explainer-i7-1aa9619ae0e7480f9a6d81725aa1a41a\runtime`.
Servers use that home to preserve the earlier preview conversations. Provider
credentials stay in runtime settings and are not included in this evidence.

## Bounded synthetic STT readiness

Budget declared before calls: at most two completed-clip STT calls; no microphone
capture. A Windows SAPI-generated WAV says “Why is one half equal to two quarters?”
The configured OpenAI `gpt-4o-mini-transcribe` failed with upstream HTTP 429 in
1710 ms. The existing Gemini credential with `gemini-3.5-transcribe` returned
“Why is 1/2 equal to 2/4?” in 3180 ms. This is successful equivalent synthetic
recognition, not a human accuracy or latency distribution. The preview’s STT
service alone was changed through `/api/settings/apply/service` to the tested
Gemini profile, preserving the OpenAI profile, TTS, text model and history.
The normal checkout runtime also received this STT selection through its catalog
service after privately verifying that its existing Gemini credential and endpoint
match the tested profile. That save made no additional provider call and preserved
the other services and all histories.

The existing completed-clip adapter follows Google’s
[dedicated transcription protocol](https://ai.google.dev/gemini-api/docs/generate-content/transcribe),
verified on 2026-11-02. There is no provider-owned conversation or tutor pipeline.

Local non-secret evidence is under the sibling `.tmp/interactive-20261102`
directory. Two calls consumed the declared STT budget; no automatic retries or
new provider transport are authorized by this result.
