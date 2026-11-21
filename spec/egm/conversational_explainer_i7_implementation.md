# Conversational Explainer — I7 partial implementation and validation

Date: 2026-11-01 (Asia/Calcutta). Branch `explainer`, HEAD
`bcb8d7236da64d21aa65c1e60f6b303a1ec68913`, unchanged.
Scope: approved I7 only. **I7 remains partial; S-VOICE has not passed.**
References: [approved design](conversational_explainer_implementation_design_v1.md),
[execution plan](conversational_explainer_i7_plan.md),
[actual S-VOICE prerequisite evidence](conversational_explainer_i7_voice_spike.md).

## What changed

Completed the independently verifiable F22 cancellation seam in the existing
`web/hooks/useVoiceRecorder.ts`. `cancel()` discards capture, invalidates its
generation, aborts pending STT and releases tracks. Disable and unmount use the
same cleanup, detaching handlers before stopping the recorder. This fixes the
existing unmount path that could upload a discarded recording for transcription.
Late permission streams are released. Obsolete media callbacks, transcript
results, errors and final state updates cannot affect a newer attempt. Pending
permission is deduplicated, and device setup/errors recover through explicit
retry. Ordinary Start/Stop-to-transcribe and the three existing recorder states
remain intact; cancelling does not clear a transcript already delivered to the
composer.

Added four focused lifecycle tests in `web/tests/voice-recorder.spec.tsx` and
updated `spec/web/hooks.md` and `spec/web/tests.md`, including the older interface
inventory and Side Effects statement. No second conversation, admission path,
tutor, playback engine, dependency or voice provider implementation was added.
I2–I6 coordination, source identity, checkpoint and delivery code is unchanged.

F21, hands-free onset, pre-roll/endpoint detection, onset-bound spoken intent,
recognition/dispatch/recovery UI and Interactive activation are deliberately
unimplemented because the approved gate has not passed. HTTP abort alone is not
server/provider retirement or uncertain-admission evidence. Spoken questions have
not been integrated with the ledger; future integration must reuse I2 and await
child/derived retirement through the existing coordinator ports.

## Actual checks and results

| Check actually run | Result |
| --- | --- |
| New lifecycle regressions before implementation | Three expected failures: missing Cancel API and unmount uploading the discarded clip; ordinary retry/delivery already passed |
| Final focused rendered suites | **6 files / 36 passed**, no final failures |
| Backend learning-mode policy and voice-route suites | **17 passed** in a fresh temporary `DEEPTUTOR_HOME` |
| Frontend typecheck | Passed |
| ESLint on recorder and its new test file | Passed, zero errors/warnings |
| Generated contracts | Check passed; no schema/source contract changes required |
| Web architecture | Passed: **937 modules / 3,003 dependencies** |
| Historical artifacts | All **91** preexisting EGM files byte-identical; branch and HEAD unchanged |
| Whitespace | Tracked diff check passed; existing line-ending notices only |

Rendered command, from `web/`:

```text
node ./node_modules/vitest/vitest.mjs run tests/voice-recorder.spec.tsx tests/explainer-recorder-exclusion.spec.tsx tests/chat-read-aloud-playback.spec.tsx tests/explainer-autoplay-compatibility.spec.tsx tests/explainer-policy.spec.ts tests/explainer-quiet-pipeline.spec.tsx --maxWorkers=1
```

Backend command, with `DEEPTUTOR_HOME` set before Python imports:

```text
.venv/Scripts/python.exe -m pytest tests/services/session/test_learning_mode.py tests/api/test_voice_routes.py -q --disable-warnings
```

The new tests use simulated permission/media/HTTP adapters: cancelled permission,
STT cancellation with stale success/failure during newer capture, permission
denial followed by explicit retry and one ordinary transcript, and unmount
without upload. Existing checks cover Quiet recorder exclusion, shared playback,
autoplay compatibility including unsupported Interactive, policy revocation and
the Quiet floating/handoff/return journey. Backend voice adapters are mocked in
those tests. These results are not physical microphone or provider evidence.

Earlier runs repeatedly hit the existing Quiet journey's narration wait timeout,
including a standalone run. Source review confirmed this Host does not call the
recorder. Temporary command/frame diagnostics passed; the original fixture was
then restored byte-for-byte, and the final six-suite command above passed without
changed assertions or timeouts. **The intermittent timeout's root cause remains
unresolved.** No diagnostic edits or speculative I6 fixes are retained, and this
result does not establish release-level reliability.

Fresh focused source review found no high-confidence F22 code blocker and
identified outdated hook documentation, which was corrected. Review of the
S-VOICE evidence found no blocking consistency issue. This is a bounded source
review, not a repeated full EGM design pipeline or a runtime/acoustic review.

## Real feasibility result, limitations and next boundary

An isolated temporary local application is available at `http://localhost:3000`
with backend port 8001 and all Explainer/audio-mode flags off. Per the user's
explicit credential instruction, its catalog uses Azure `gpt-4.1-mini` for chat
and OpenAI `gpt-4o-mini-transcribe` / `gpt-4o-mini-tts` for speech through the
existing services. No repository settings or `.env` were modified. Credentials
are confined to the temporary runtime's normal catalog storage and were not
printed or added to repository/evidence files.

Actual prerequisite calls verified Azure chat HTTP 200/completed and OpenAI
model discovery HTTP 200. **Actual TTS synthesis failed with `insufficient_quota`
(app HTTP 502)**. No audio was returned. No successful TTS, STT, microphone,
foreground voice journey, loopback/acoustic cutoff, human transcript quality,
echo/silence matrix or teaching-quality evidence was obtained. Browser API
presence was verified only in isolated headless localhost contexts. Full build,
Node suites and I8 evaluation were not run or newly claimed.

S-VOICE remains **NOT PASSED**: usable speech quota, a verified output-capture
method and the approved 100-interruption-per-browser matrix are required before
selecting/integrating F21 or enabling Interactive. Restored sessions, Quiet and
ordinary chat gain no automatic microphone or speech behavior from this slice.
I8's Interactive release path is blocked; I8 has not begun. No commit, merge,
push, production activation or deployment occurred.
