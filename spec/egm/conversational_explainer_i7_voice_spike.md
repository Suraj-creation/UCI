# Conversational Explainer — S-VOICE feasibility evidence

Date: 2026-11-01 (Asia/Calcutta). Scope: approved I7, not I8.
Branch `explainer`, HEAD `bcb8d7236da64d21aa65c1e60f6b303a1ec68913`.
Authority: [approved design, section 8](conversational_explainer_implementation_design_v1.md).

**Decision: NOT PASSED.** This is a prerequisite investigation, not a completed
hands-free spike or evidence that the detection proposal failed acoustically.
Do not enable Interactive from this document, a flag, API presence, synthetic
audio, or deterministic media tests. No onset mechanism or VAD dependency has
been selected. F21 integration remains blocked; Quiet remains independent.

## What the existing implementation actually supports

- `web/hooks/useVoiceRecorder.ts`: explicit Start/Stop, whole-clip MediaRecorder
  capture and upload to the existing `/api/voice/stt`; one transcript callback.
  The I7 F22 change adds safe cancellation and obsolete callback fencing.
- `deeptutor/api/routers/voice.py` and `services/voice/{__init__,base}.py`:
  configured STT accepts completed bytes; the facade/adapter contract has no
  streaming recognition, onset event, pre-roll or automatic endpoint guarantee.
- `web/lib/speech-playback.ts` and the I4 narration client/receipts already own
  local playback authority. They remain the only Explainer playback path.
- I2 retention/admission, I3 checkpoint ownership, I4 delivery evidence and I5/I6
  shared child/derived-work retirement remain the integration boundaries.
  Cancelling an STT HTTP request is not an admission-retirement receipt.
- Effective server capabilities still advertise `interactive=false`, even with
  the raw flag true; `resolve_learning_mode` rejects Interactive. There is no
  Interactive UI, automatic capture or restored-session speech activation.

## Actual environment observations

| Observation | Result and limit |
| --- | --- |
| OS inventory | Windows 11 Home Single Language, version 10.0.26200, build 26200 |
| Installed Chrome | 156.0.8078.79 |
| Installed Edge | 156.0.4314.50 |
| Initial audio inventory | Microphone Array (Intel Smart Sound Technology), Realtek speakers |
| Later audio inventory | Also Noise Airwave Max 4 headset/headphones and hands-free endpoints; user reports a wired-headset setup is available |
| DirectShow enumeration | Built-in microphone and Noise Airwave Max 4 headset capture endpoints; no output-loopback endpoint listed by this probe |
| Physical routing | Endpoint inventory does not establish which input/output is selected, that the connection is wired, echo performance or actual capture |
| Existing application | User selected localhost:3000; TCP/HTTP probes initially found it unavailable |

The device enumeration used `Get-PnpDevice -Class AudioEndpoint` and
`ffmpeg -hide_banner -list_devices true -f dshow -i dummy`. The intentional dummy
input ends with an open-input error; it enumerates devices and records nothing.
Absence from this DirectShow list does not prove that Windows loopback is
unavailable through other mechanisms. No loopback method has been verified.

Both installed candidate browsers were launched in isolated **headless**
Playwright contexts against a temporary localhost page. Each reported secure
context, `getUserMedia`, MediaRecorder, WebM/Opus recording-format support,
AudioContext and AudioWorkletNode present, with microphone permission `prompt`.
No permission was requested or granted, and no capture, playback or provider
request occurred in that browser probe. These are API-presence observations,
not real foreground support or latency evidence. The temporary probe required
a Windows `file:///` import URL correction before it ran successfully.

An isolated temporary application runtime was subsequently started for local
testing, with all three Explainer/audio-mode flags explicitly off. It uses
temporary storage/settings rather than the learner's runtime data. It must not
be treated as proof that the intended providers or teaching configuration are
present. No credentials, raw runtime settings or stored conversations were
inspected or copied during initial setup. The user subsequently explicitly
authorized the Azure credentials in `.env` and supplied a direct OpenAI speech
credential. Only the named Azure credential fields were parsed from `.env`;
neither those values nor the supplied key were printed, embedded in a repository
file or included in evidence logs. The supplied speech key was entered through
a non-echoing process input. The test scope, physical routing and output capture
remain prerequisites for live acceptance.

The runtime was verified reachable at `http://localhost:3000/` (HTTP 200), with
backend `http://127.0.0.1:8001`. Its capabilities endpoint returned HTTP 200 and
all `lesson_experience` flags false, including `interactive`. A real HTTP call to
`/api/voice/tts` with the short phrase "Voice feasibility probe." returned HTTP
400 for missing model configuration. This is an actual local service result,
not a successful provider call, synthesis, playback or acoustic result. No
microphone clip was captured/uploaded by that initial probe.

## Actual provider prerequisite checks after user configuration authorization

| Probe | Actual result | Meaning |
| --- | --- | --- |
| Azure configured `gpt-4.1-mini` deployment | HTTP 200, `finish_reason=stop`, one tiny chat response | Chat authentication/completion works; this was a direct prerequisite probe, not an admitted Explainer teaching turn |
| Supplied OpenAI credential, model discovery | HTTP 200; `gpt-4o-mini-transcribe` and `gpt-4o-mini-tts` listed | Discovery access only, not speech quota or successful inference |
| Existing catalog setup service | Configured temporary Azure LLM and OpenAI STT/TTS profiles through `apply_setup`; TTS voice `alloy`, 30-second request timeout | Same existing catalog/voice adapters; no new provider implementation or feature activation |
| Existing `/api/voice/tts`, short probe phrase | **HTTP 502**, underlying provider category **`insufficient_quota`**, elapsed **2,160 ms** | Real speech synthesis prerequisite failed; no audio returned |
| STT and human microphone | Not attempted after speech quota failure | No transcript, human recognition quality or endpoint-latency evidence |

The 2,160 ms value is one failed request duration, not an accepted latency sample
or percentile. Model listing and Azure chat success do not override the speech
quota failure. No alternative provider, model substitution, billing change,
automatic retry or production feature was used to conceal this blocker.

## Required live evidence still absent

Per candidate browser, run **100 real interruptions** across generation and
playback using the same configured STT/TTS and admitted teaching path. Record OS,
browser versions, provider/model/configuration identifiers without credentials,
selected physical input/output, headset connection, foreground origin, onset
mechanism, echo processing, and synchronized input/output capture references.

| Required measurement | Approved bound | Observed here |
| --- | --- | --- |
| Onset to audible cutoff | p95 ≤250 ms; max ≤400 ms | Not measured |
| Endpoint to transcript | p95 ≤2 s | Not measured |
| Endpoint to visible answer | p95 ≤10 s | Not measured |
| Completed answer to richer audio | p95 ≤8 s | Not measured |
| Usable intended transcripts | ≥95% | Not measured |
| Correct original exploration routing | 100% | Not measured with real voice |
| Stale speech/control | Zero | Not measured with real voice |
| Autonomous submissions during TTS-only/silence | Zero during 10 minutes per browser | Not measured |

Prototype the approved 200 ms pre-roll, 700 ms silence endpoint and 15-second
utterance bound only in the feasibility experiment. Create the input intent at
onset and stop the existing arbiter locally before STT. Keep the original
source/target/scope when decoding finishes; await I2 child/derived retirement
before replacement or resumption. A newer typed input or target wins. Disarm on
exit/reconnect; release late permission streams. Explicit interrupt-and-record
alone cannot pass the hands-free gate.

Measure audible cutoff using captured output/loopback and known input onset,
including capture synchronization; a `pause()` timestamp is insufficient. Repeat
mixed typed/spoken input, repeated interruptions, delayed STT, echo, denied
permission, disconnect, silence and service failures. Preserve recognized input
and uncertain dispatch identity; do not blindly resend or auto-resume speech.

## Gate consequence

No real microphone/acoustic or successful speech result is claimed. The user
has confirmed headset/browser availability; the actual provider checks above
establish a speech-quota blocker. Resume the live spike with working speech
quota and a verified output-capture method in the configured test application.
Select/implement the
F21 adapter only from that experiment's evidence. Keep Interactive disabled and
I7 partial until the required real matrix passes. I8 has not begun and its
Interactive release path is blocked by S-VOICE.
