# Quiet audio investigation and verification

Date: 2026-11-02 (Asia/Calcutta). Local development preview only.

## Follow-up: recoverable policy failure and persistent defaults

The owner's API lesson screenshot was caused by an unavailable/timed-out fresh
capability request being collapsed into permanent policy denial, before speech
could proceed. Both `session-api` and the policy monitor contributed to this:
the API swallowed transport failures and the monitor disabled the coordinator.
Retry consequently stayed disabled even after a healthy response.

Fresh network/5xx/deadline failures now stop and fence work with
`policy_unavailable`, preserving the last enabled policy and exact target for
explicit Retry. Definite denial still disables work. Every retry still requires
checkpoint persistence and fresh affirmative authorization before narration,
synthesis and playback. The 2s poll / 2s deadline bound is retained, duplicate
background checks are suppressed, and obsolete replies cannot disable newer
intents. Checkpoint failures have a separate recovery code. Initial capability
discovery retries temporary failures and refreshes on online/focus.

At the owner's request, six supported lesson features now default on in source
and normalization; explicit false/operator overrides remain respected. Both the
preview home and normal project home have those flags saved. The normal home
also now has the configured Azure Realtime TTS profile active and Gemini as a
selectable fallback. Other services and histories were preserved. Availability
does not auto-start audio or make unrelated capabilities into Quiet hosts.

Interactive remains unavailable in both API and frontend; mode resolution still
rejects it. The recorder is manual clip capture, not an integrated hands-free
listening/barge-in/turn-taking state machine. The Azure TTS adapter does not
implement those missing application behaviors.

Focused validation: 57 backend tests, 61 frontend tests across seven files
(including the final added policy and startup-recovery regressions), and 29
standalone coordinator tests passed. Scoped ESLint has no errors (two existing
ChatWorkspace image/alt warnings), Ruff and whitespace checks passed, and web
architecture / i18n checks passed. A heavily memory-constrained first pipeline
run exceeded its UI wait; the same pipeline passed after stopping the dev
services for the focused run.

Browser observation on the affected API lesson confirmed paused restoration
with enabled Resume, followed by the recoverable connection-failure message
and enabled Retry during resource pressure. This is recovery-state evidence;
it does not itself claim new acoustic playback or whole-delivery completion.

After restarting, backend and frontend-proxied capabilities both returned 200
with the six supported flags true and Interactive false. TypeScript checking
passed after regenerating stale Next route types. The final browser attempt
was blocked by the browser URL policy on its connection-error data page left
from the restart; no post-restart acoustic or whole-delivery pass is claimed.

## Root cause and configuration

The original Quiet preview uses runtime home
`C:\Users\Govin\AppData\Local\Temp\explainer-i7-1aa9619ae0e7480f9a6d81725aa1a41a\runtime`.
The earlier application restart mistakenly used repository defaults, which have
no TTS service and all lesson flags disabled. The documented preview home was
restored; no feature defaults or Interactive release gates were changed.

The preview selected Azure `gpt-4.1-mini` for text and OpenAI
`gpt-4o-mini-tts` for speech. A fresh real synthesis returned app HTTP 502;
upstream HTTP 429 identified `insufficient_quota` / `credit_balance_exhausted`.
No audio was returned. This was provider credit exhaustion, independent of
microphone permission or headset availability.

With explicit owner authorization, environment credentials were used privately
to inspect Azure deployments. No dedicated TTS deployment was present. A real
request for `gpt-4o-mini-tts` returned 404 `DeploymentNotFound`; listed Realtime
models were not repurposed as strict TTS. No Azure model was deployed.

The owner then explicitly chose the existing Gemini credential. A real native
`gemini-2.5-flash-preview-tts` / Kore probe returned a valid 307,770-byte WAV,
24 kHz mono PCM, duration 6.410958333 seconds. Only the preview's TTS selection
was applied through the Settings service API. The former OpenAI profile was
preserved; the Azure text model and STT selection were not changed. No credential
values are included in repository evidence. `.env` was not made an automatic
application configuration source.

## Real integrated delivery

A new browser conversation explicitly requested Quiet teaching of one concept:
why one half equals two quarters. No subsequent question, concept-cap click,
recording or microphone permission was required to start teaching.

- Root session: `unified_1793591525405_022bb07c`.
- Source turn: `turn_1793591525795_99ff398864`, message 24.
- Rendered source unit: `1-020a1bdd`.
- Derived narration turn: `turn_052496d29f104dfc8c83b501ecb3e4c8`.
- Narration: 773 raw/prepared characters; `spoken_prose_v1`; full, untruncated.
- Narration SHA-256: `44de4c19a0ca81ac1ef3b6a77048c676348ba577da1146242b49a669e44e09b9`.
- Delivered WAV SHA-256: `2a9315389e0508101d5b79444e92f121e1073b59d7df3cddcc1cfe76e267100c`.
- The browser displayed Preparing audio, then Playing explanation, then Completed.
- Persisted checkpoint revision 4 marked the unit completed with its speech
  receipt and `wholeDelivery`: attempt `playback-4`, whole coverage,
  `startedFromZero: true`, `naturalEnd: true`, `unskipped: true`.
- Only two ordinary conversation messages were stored; derived narration did
  not become a duplicate conversation message.
- The owner answered **“Yes, I can hear it”** during the actual lesson playback.

This establishes real synthesis, strict admission/media validation, native
browser playback, natural completion and owner-confirmed audible output for
this local run. Physical output-device identity was not collected, and separate
headset-connected/disconnected hardware trials were not claimed. Quiet's path
contains no microphone or headset prerequisite.

## Recovery changes and limits

Provider errors formerly collapsed to generic `port_failed` text. Strict speech
now returns safe recovery codes, preserved by the existing narration client,
bridge and coordinator. The player gives specific quota, deployment, credential,
rate, timeout, invalid-media and browser-playback guidance without exposing
provider text or secrets. The shared owner identifies browser autoplay denial;
ownership/progress/receipt rules are unchanged.

Hot recompilation restored the lesson paused, as required. A resume attempted
during concurrent compilation/typechecking then failed its policy deadline,
disabled Retry and retained uncertain progress. This was not counted as a
passing resume or new audio delivery. Policy deadlines were not weakened.

Interactive remains disabled. This work does not qualify S-VOICE or the full
I8 product/teaching release matrix. The configured runtime remains a local preview.

## Owner-requested provider checks and Azure extension

The owner explicitly supplied provider credentials, authorized bounded live
validation and requested saving authenticated credentials in the Git-ignored
project `.env`. Values were not printed or committed; existing unrelated fields
and the Gemini credential were preserved. OpenAI authenticated successfully but
its real speech request returned HTTP 429 `credit_balance_exhausted`, so it is
not a usable speech fallback until credit is restored.

Live results:

| Provider/model | Result |
| --- | --- |
| Azure `gpt-4.1-mini` | Real text inference HTTP 200. |
| Azure `gpt-realtime` | Real text-only audio generation completed. A strengthened verbatim read-aloud probe returned a matching transcript and 3-second PCM/WAV. |
| Anthropic `claude-haiku-5-5` | Model discovery and bounded real inference HTTP 200. |
| Sarvam `sarvam-105b-conversations` | Bounded real inference HTTP 200. |
| AWS STS | Credentials authenticated; account identifiers omitted. |
| Bedrock `google.gemma-3-27b-it`, `ap-south-1` | Bounded real Converse inference succeeded. |
| Bedrock `sarvam.sarvam-m:0`, `ap-south-1` | `ValidationException`; the regional foundation-model listing contains no Sarvam models. Not a validated inference fallback. |
| OpenAI `gpt-4o-mini-tts` | Authenticated; speech unavailable due to exhausted credit. |

An initial Azure read-aloud sample generated real audio but its transcript did
not match; it was not accepted as strict narration proof. The explicit adapter
now uses a fixed verbatim-reading instruction and checks every complete response
transcript before returning audio. Its real 552-character multi-segment sample
passed whole audio validation: 1,728,044-byte WAV, 36 seconds, no input audio.

Only TTS was switched to the explicit Azure Realtime profile. Gemini remains a
separately selectable fallback profile; no automatic cross-provider failover is
claimed. The supplied `VOICE_*` / `EXAM_VOICE_*` environment flags were saved as
requested; these names alone do not implement DeepTutor failover. Chat remains
on the Azure text profile. The Realtime deployment name is never used as the
chat model.

The nine new Azure adapter/config tests passed, including complete chunk
preservation, text-only requests, transcript mismatch, incomplete/empty/corrupt
media, disconnect, secret redaction and cancellation. The focused backend run
passed **92 tests and 21 subtests**. Earlier UI recovery/microphone exclusion
passed **49 tests** and coordinator ownership/progress passed **29 tests**.
Typecheck, scoped ESLint, architecture, i18n, Ruff and whitespace checks passed
for their recorded scopes.

Further native-browser control verification was stopped by the computer-use
tool because it could not confidently determine Chrome's current URL. No
subsequent browser control or Azure acoustic-playback pass is claimed from that
blocked automation. The earlier Gemini native browser/owner-heard/natural-end
proof remains valid and separate from real Azure server synthesis.

## Final Azure strict application-route proof

After activating the explicit Azure speech profile, a real POST to the running
application's `/api/voice/narration` referenced the original admitted narration
turn and exact source/script revisions listed above. It returned HTTP 200 with
the whole, untruncated 773-character script receipt and a 2,419,244-byte WAV,
duration 50.4 seconds. The decoded audio SHA-256 matched its receipt:
`7aafb09bca0ed10ae9c363529699f6f20dd2c1821c6c7578f8a47aaf4df94a40`.
All provider segments passed transcript verification before media was returned.
This is real Azure app-route synthesis and strict receipt verification; it does
not manufacture a new browser delivery checkpoint or claim a new acoustic test.

Local artifacts contain no credentials: `provider-validation.json`,
`azure-strict-narration-result.json` and `azure-quiet-lesson.wav` in this chat's
visualizations directory. The `.env` file remains ignored and untracked.

Additional voice-preview, ordinary voice and provider-runtime compatibility
checks passed **139 tests**, bringing the two disjoint focused backend scopes
to **231 tests plus 21 subtests**. Backend architecture boundaries, Ruff format/
lint and whitespace checks also passed. Custom Azure deployment aliases retain
the WAV-only speech defaults.
