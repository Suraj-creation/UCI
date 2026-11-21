# S-VOICE: deferred live experiment

Date: 2026-11-02 (Asia/Calcutta). Status: **not run; not qualified**.
The owner chose “Continue implementation; live speech tests later” in this chat.
No actual learner microphone permission, physical recording or acoustic
measurement was performed. Counts below are physical samples: zero, not passes.
Provider-only synthetic STT and browser lesson probes in the later availability
continuation are recorded separately in `interactive_20261102_local_availability.md`
and the final verification report.

## Isolated candidate available for qualification

The staged candidate uses Web Audio/AudioWorklet PCM with explicit microphone
consent, requested and checked echo cancellation, 200 ms primed pre-roll,
60 ms energy attack, 700 ms silence endpoint and a 15-second utterance bound.
It uploads a complete mono PCM16 WAV to the existing configured STT route. It
has no provider-owned tutor or conversation memory. Energy detection is only an
experimental onset signal; human speech/noise discrimination and TTS echo
rejection are **not established** by its amplitude fixtures.

The owner's later local availability amendment mounts the hook and explicit
controls in Home and enables all seven feature defaults. This supersedes the
candidate-only visibility hold without claiming physical qualification.
No operator flag can turn synthetic results into acoustic release evidence.
The synthetic integrated test uses injected policy/STT/transport/media and is
distinct from a live experiment. It does not constitute completed production F21.

The browser lifecycle follows the current primary specifications for
[AudioWorklet processing](https://www.w3.org/TR/webaudio-1.1/) and
[media capture and track state](https://www.w3.org/TR/mediacapture-streams/).
Requesting echo cancellation establishes neither physical echo suppression nor
the required silence/assistant-speech false-submission score.

## Preconditions for a future live run

1. Record the actual Windows, foreground Chrome/Edge versions, HTTPS/localhost
   origin, physical wired input/output route and selected echo settings. Installed
   devices or browser API presence do not certify that route.
2. Verify the active application/runtime home without altering learner history.
   Resolve STT independently of TTS; record model/profile identifiers without keys.
   Confirm funded inference and a finite STT latency sample before a large run.
3. Declare a new call/token/time budget. This pass makes zero provider calls and
   grants no inherited live experiment allowance or unbounded retry budget.
4. Establish synchronized microphone input and actual output/loopback capture.
   Calibrate its clock/device-buffer relationship. A `pause()` timestamp or an
   unsynchronized tab recording cannot measure audible cutoff.
5. Run the candidate only in an isolated foreground experiment. Preserve shared
   grounded admission, source histories, strict narration receipts and the public
   release hold. Record failure and exclusions before evaluating percentiles.

## Acceptance record

Per browser, require 100 real interruptions split across narration generation and
playback, plus repeated child interruption and mixed typed/spoken input. Record
permission denied/revoked, late permission, missing/disconnected mic, slow/failed
STT, unknown admission, target/scope/session changes, controls, reconnect and
teardown. Run ten minutes of TTS-only/silence per browser. Include all attempted
valid trials in failures; explain exclusions rather than dropping slow samples.

| Criterion | Approved bound | Chrome samples/result | Edge samples/result |
| --- | --- | --- | --- |
| Physical onset → actual audible cutoff | p95 <=250 ms; max <=400 ms | 0 / unverified | 0 / unverified |
| Endpoint → recognized transcript | p95 <=2 s | 0 / unverified | 0 / unverified |
| Endpoint → concise visible answer | p95 <=10 s | 0 / unverified | 0 / unverified |
| Completed answer → richer audio | p95 <=8 s | 0 / unverified | 0 / unverified |
| Usable intended human transcripts | >=95% | 0 / unverified | 0 / unverified |
| Original exploration/source routing | 100% | 0 / unverified | 0 / unverified |
| Stale speech/control | zero | 0 trials / unverified | 0 trials / unverified |
| Autonomous submission, TTS-only/silence | zero over 10 min | 0 min / unverified | 0 min / unverified |

Browser callback timestamps measure local plumbing only. Define endpoint as the
detector's completed utterance boundary; distinguish that from the final captured
speech sample and the transport upload start. The release result must keep those
timing definitions and actual audible measurements separate.

## Common release prerequisites remain

The prior I8 hold is unchanged: strict narration reliability, the rejected Bayes
case, precision findings for TCP/photosynthesis/vectors/recursion, the six-topic
two-reviewer teaching rubric and physical typed-input cutoff (p95 <=100 ms,
max <=250 ms) still require their recorded acceptance work. Successful synthetic
Interactive return, TTS or output receipt cannot qualify those gates.
