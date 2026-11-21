# Conversational Explainer — Gemini speech validation supplement

Date: 2026-11-01 (Asia/Calcutta). Branch `explainer`, HEAD
`bcb8d7236da64d21aa65c1e60f6b303a1ec68913`.
Authority: the approved implementation design, section 8, and the owner's new
authorization to save `GEMINI_API_KEY` in local `.env` and test Gemini speech.
This supplements the historical I7 reports; it does not replace their evidence.

**S-VOICE: NOT PASSED. I7 remains partial. Interactive remains unavailable.**
Successful provider smoke tests now exist. The required interruption experiment
and integrated voice adapter do not yet exist.

## Configuration and bounded implementation

- Saved only the supplied Gemini field in Git-ignored project `.env`, preserving
  other fields and suppressing values. The application intentionally ignores
  project `.env`; saving the key does not configure the running application.
- Used a separate test catalog/home under
  `C:\Users\Govin\Desktop\deeptutor\.tmp\voice-validation-20261101\isolated-home`.
  All three new Explainer flags were process-only false. Operator settings,
  default provider selections and production flags were not changed.
- Existing native Gemini TTS required no replacement implementation. Added the
  missing native completed-clip Gemini STT adapter and its catalog/adapter
  registrations, reusing `transcribe_audio` and `/api/voice/stt`. No streaming,
  onset/VAD dependency, admission path, tutor or player was added.
- Dedicated `gemini-3.5-transcribe` uses native `generateContent`, original audio
  bytes, codec-stripped MIME, VERBATIM transcription and optional language codes.
  Complete ordered native/plain text parts are accepted; incomplete/malformed
  output raises a safe error. Explicit empty transcription remains empty.
  HTTP error bodies are discarded so credentials or request material cannot be
  echoed into route logs or response details.

Protocol references checked against primary documentation:
[Gemini transcription](https://ai.google.dev/gemini-api/docs/generate-content/transcribe),
[speech generation](https://ai.google.dev/gemini-api/docs/speech-generation),
[Live API](https://ai.google.dev/gemini-api/docs/live-api/capabilities).

## Actual provider and device results

Route probes mounted the real voice router in a small FastAPI test application,
using the real catalog resolver, facade, adapter and external provider. They did
not substitute provider responses. They do not establish full application auth,
an admitted explanation turn or `/api/voice/narration` delivery.

| Probe | Actual result | Limit |
| --- | --- | --- |
| Model discovery | HTTP 200 | Discovery only. |
| Existing `/api/voice/tts`, `gemini-2.5-flash-preview-tts`, Kore | HTTP 200, 6,578 ms; 257,850-byte valid mono PCM16 WAV, 24 kHz, 5.371 s | One short synthesis, no latency percentile. |
| Direct STT, discovered `gemini-2.5-flash` | HTTP 404 `NOT_FOUND` | Listed model did not establish inference availability; failure preserved. |
| Native dedicated STT, generated WAV | HTTP 200, `STOP`; native `audioTranscription.text` contained the expected phrase | Initial exploratory parser read only ordinary text and displayed empty; this was a parser observation, not a recognition failure. |
| Existing `/api/voice/stt`, dedicated model, generated WAV | HTTP 200, 3,731 ms, exact expected phrase | Synthetic input fixture, not human-quality evidence. |
| First Chrome microphone trial | Native HTTP 200 with no transcript parts; app route HTTP 502 in 3,113 ms | Low average recorded level, -49.2 dBFS RMS; no successful human transcript claimed for this trial. |
| Two later human microphone clips | Native HTTP 200/`STOP` in 3,191 and 5,608 ms; app route HTTP 200 in 4,745 and 4,156 ms with recognized human speech | Two clips, spoken content differed from fixed prompt; no formal intended-transcript scoring or percentile. |
| Captured tab-output clips | Two clips transcribed through app route HTTP 200 in 6,883 and 4,642 ms, matching generated sample | Confirms this tab's digital output capture, not physical audible cutoff or synchronized mic/output capture. |
| Later tab-output transcription | App HTTP 502, provider HTTP 429; free-tier request metric reported limit 3 | No automatic retry, billing change or quota bypass. Exact reset interval not established from this result. |
| Direct Live `gemini-3.8-live`, generated audio input | Setup complete; turn complete; input and output transcription plus 360,002 PCM bytes; endpoint-to-first-audio 903 ms | Provider transport experiment, no shared tutor/admission/playback integration. |
| Direct Live, actual recorded human input | Setup complete; turn complete; input/output transcription plus 159,362 PCM bytes; endpoint-to-first-audio 2,960 ms | Uploaded recorded clip, not a live hands-free browser conversation. |

The owner participated in a visible Chrome localhost test at
`http://127.0.0.1:8017`, explicitly starting finite eight-second recordings.
Captured user agent reports Windows desktop Chrome 156; origin was foreground.
The microphone reported **Headset (Noise Airwave Max 4) (Bluetooth)**, 48 kHz,
mono, echo cancellation/noise suppression/automatic gain enabled. The owner
confirmed Bluetooth use and that the generated sample was audible in the headset.
This does not validate the proposed wired-headset support environment.

The output track was labelled `Tab audio`; ffprobe verified Opus/48 kHz/mono.
One initial output capture had -14.8 dBFS RMS, unlike the low-level initial mic
clip. Later recognition of its known sample verifies useful captured content.
Tab audio is not a verified post-device loopback. Separate recordings have no
established common acoustic clock or calibrated device-buffer delay.

Local raw clips, temporary scripts and detailed provider results are under
`C:\Users\Govin\Desktop\deeptutor\.tmp\voice-validation-20261101`.
They are outside the Git repository. Do not publish the temporary catalog or raw
human speech. Repository evidence intentionally omits human transcripts,
device/group identifiers and credentials.

## Quiet timeout resolution

The original simulated Quiet journey reproduced once in eight baseline runs.
Boundary traces showed child completion followed by a 1,218 ms cold floating-view
load/display delay. Source/answer digests took at most 19 ms in that trace;
clarification frames arrived correctly. The one-second narration wait could
expire while the real lazy view was still loading. The generic dynamic mock also
delayed the Home markdown renderer.

A forced 1,200 ms cold load reproduced failure. Awaiting the same loader and
committed display passed. The retained fixture preloads real dynamic modules
during module setup, then explicitly holds floating display after child completion
and verifies that narration cannot begin before display. Original narration
assertions, real WebCrypto and timeouts remain unchanged. No production pipeline
fix was necessary from this evidence.

Final serial check: **5 files / 31 tests passed**, with matching ESLint and
contract whitespace checks passing. Intermediate concurrent runs also hit one
Home wait and two five-second whole-test deadlines before setup preload; those
runs are not represented as passes. Logs are in
`C:\Users\Govin\AppData\Local\Temp\deeptutor-quiet-timeout`.

## Gate consequence and validation

No 100-interruption-per-browser matrix, onset detector, 200 ms pre-roll/700 ms
endpoint/15-second bound experiment, synchronized acoustic cutoff, echo/silence
observation, routing score, stale-control measurement or full human transcript
score has been established. Completed-clip STT samples above exceed the proposed
two-second transcript target. Their sample size cannot establish a p95.
No hands-free mechanism is selected from these smoke tests.

The former OpenAI synthesis-quota blocker has a working **authorized Gemini test
alternative**. The operator application was not switched. Gemini request limits,
speech latency, candidate environment and genuine acoustic/integration evidence
remain prerequisites. Interactive cannot be enabled by these results.

Focused voice/config verification before the HTTP-error hardening: **134 passed,
21 subtests passed**. Final Gemini verification after the hardening: **16 passed,
21 subtests passed**. Ruff passed. The error-echo regression failed before the fix
and passed afterward; independent scoped review marked the finding addressed.
Existing eight Gemini TTS tests remained unchanged and passed.

No commit, merge, push, deployment, operator-provider switch or production
activation occurred. See the separate I8 evaluation notes for deterministic
coverage and outstanding release work.
