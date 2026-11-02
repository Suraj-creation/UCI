# Conversational Explainer — I8 connection and first-open validation

Date: 2026-11-01 (Asia/Calcutta). Branch `explainer`, HEAD
`bcb8d7236da64d21aa65c1e60f6b303a1ec68913` unchanged.
This continues the earlier incomplete I8 record. Interactive remains disabled.

## WebSocket failure: cause and fix

The ordinary client deliberately leaves an initial submission unsent when a
connection has not opened within its existing 60 × 200 ms retry window. No
client retry limit, timeout, outbox, admission or replay semantics were changed.

Instrumented the actual `.venv` backend with an external ASGI wrapper, event-loop
lag ticker and concurrent direct health requests. The wrapper/logs live outside
Git under `C:\Users\Govin\Desktop\deeptutor\.tmp\i8-websocket-diagnostics`.

The cold `/api/capabilities/registered` request began at Unix epoch milliseconds
1793519561638, took **28,369 ms**, and coincided with **28,260 ms** event-loop lag.
Direct backend health probes also timed out during this interval, establishing
backend starvation independently of Next's proxy. The preceding mastery-index
request completed in 758 ms. A separate system-Python metadata benchmark found
409 distributions/102,568 file entries and 45.2 seconds reading distribution
file metadata; that benchmark supports the mechanism but is not the backend's
measured request duration.

The capabilities handler was `async` yet synchronously called registry/plugin
discovery, which reads installed distribution file metadata. Changed this handler
to a synchronous FastAPI endpoint so the existing worker pool owns that blocking
work. Payload, authorization and registry discovery remain unchanged. No metadata
cache, stale plugin state or alternate connection path was introduced.

Regression: hold `get_manifests` pending while opening a WebSocket on the same
TestClient application/event-loop portal. Before the fix, acceptance happened
only after the discovery watchdog released it; the assertion failed. After the
fix, acceptance occurred while discovery was still pending. **4 capabilities
route tests passed** in a fresh temporary home; Ruff passed. Independent focused
review found no actionable issue. Discovery still occupies worker time.

## First-open Selection Tutor: cause and fix

The next browser boundary exposed a separate defect. A queued imperative first
open starts during layout/ref delivery, before React StrictMode replays passive
effects. The old effect cleanup incremented `activationRef`, irreversibly
invalidating that valid lookup. The lookup returned HTTP 200 in 141 ms but its
completion was discarded, leaving Activity with “Preparing explanation…”.

`SessionViewerPanel` now fences actual unmount with a mounted ref. StrictMode
cleanup/setup restores the mounted fence while retaining the current activation;
actual unmount keeps the old closure fenced. Existing activation, target and
scope checks continue to reject superseded work.

The rendered queued-first-open StrictMode regression failed before the fix.
Final focused lifecycle suite: **10 passed**. Related viewer/nested/lazy/Quiet/
Little Aven group: **6 files / 27 passed**; targeted ESLint passed. Independent
focused review found no actionable issue. Logs are preserved in
`C:\Users\Govin\AppData\Local\Temp\deeptutor-quiet-timeout` with prefix
`i8-tutor-`.

## Second event-loop blocker: lazy SDK resources

Later foreground preparations correctly disarmed when fresh capability requests
missed the unchanged two-second policy deadline. The completed assistant, source
unit and active experience were present; this was not a missing display receipt.
No revocation measurement had begun in those failed preparations.

An external ASGI timing wrapper plus event-loop ticker/thread watchdog captured
the main thread at epoch milliseconds 1793527526906 in background suggestions:
`suggestions._generate` → `factory.complete` → `OpenAICompatProvider.chat` →
the SDK's synchronous cached `client.chat` resource property. It was importing
OpenAI resource/beta/realtime modules from disk. Measured loop lag was
**3,619 ms** at 1793527528996; the initial cached capability request took
**4,733 ms**. Concurrent registry discovery was already on the worker thread.

The shared HTTP helper now resolves the SDK `create` method through
`asyncio.to_thread`. OpenAI-compatible/Azure initial and compatibility-retry
branches use it; the actual async request, streaming and callbacks remain on the
original event loop. Cancellation while resolution is pending cannot dispatch a
request after resolution completes. Copilot receives an explicit internal wire
resource label, avoiding a second cached-property read and wrapper-identity race
under Python 3.12's unlocked `cached_property`. No client lock/cache was added.

Regression phases: nine original responsiveness/cancellation failures, three
Copilot cold-resource failures, then two deterministic concurrent-wrapper
failures. Final regression file: **14 passed**. Full seven-file provider group:
**139 passed** in 13.70 seconds, in a fresh temporary home without network calls.
PATH Ruff, whitespace checks and fresh bounded source review passed; the
concurrency finding was explicitly re-reviewed and closed. A fresh backend
architecture check also passed. No policy/client deadline was increased.

Diagnostic files are outside Git under
`C:\Users\Govin\AppData\Local\Temp\deeptutor-i8-evaluation`: the original
`backend-diagnostic.log`, watchdog `backend-lag-stacks.log`, and the post-fix
`backend-diagnostic-fixed.log`. Only paths/timestamps/status and Python stacks
were logged; request bodies, queries and headers were excluded.

## Tools metadata: remaining synchronous route work

A subsequent preparation correctly failed closed at its two-second policy
deadline. Browser capability request start was 1793528805774; backend ASGI
admission was 1793528807716 (1,942 ms later), response headers 1793528807774,
and browser abort 1793528807796. The same window had 1,400 ms event-loop lag,
below the watchdog threshold, so its exact blocking stack was not captured.

The same process's earlier watchdog at 1793528785527 independently captured the
main loop in `/api/tools`: `list_builtin_tools` → `_build_tool_payload` →
`get_prompt_hints` → prompt-path/filesystem work. The async endpoint constructed
and serialized every localized tool descriptor synchronously. This is a proven
separate blocking path, not a claim that the missed-window stack is identical.

The public async endpoint and docstring now delegate the entire unchanged
synchronous build to Starlette's worker pool. Payload order, availability,
grant filtering and exception behavior stay in that helper; no cache or deadline
was introduced. A same-portal regression held prompt hints while opening a
WebSocket. It failed before the fix and passed afterward, also checking worker
execution, copied user/workspace ContextVars, denied-tool filtering and localized
payload. **Seven tools-router tests passed** in a fresh temporary home; PATH
Ruff, whitespace and fresh bounded review passed. The public schema is unchanged.

The post-fix external log is `backend-diagnostic-tools.log` in the same temporary
evaluation directory. Browser deadline/recovery/layout checks continue there.

## Actual browser verification and setup corrections

Ran the unchanged lesson journey project against a fresh scripted backend and
the locally built production web server. This avoids counting development route
compilation as learner-action latency. Both servers were loopback-only; no real
teacher/speech provider responses or operator settings were used for these
journeys. A later foreground diagnostic found that the original scripted
fixture did not isolate auxiliary suggestion/hint factory calls; see the
correction in the I8 execution record. This is not a zero-outbound-attempt claim.

The initial run passed **11 cases**, then a direct HTTP request near the final
assertion of E2E-10 encountered a socket reset. The temporary direct-Uvicorn
launch had omitted the application's existing `HTTP_KEEP_ALIVE_TIMEOUT=300` and
used Uvicorn's five-second default. Restored the existing application setting in
the test launch. An immediate rerun then encountered `ECONNREFUSED` while that
replacement backend was still starting; that is an invalid readiness setup,
not a product pass. Verified backend health and proxied capabilities/resources
HTTP 200 before the final affected-case run. No product timeout/assertion changed.

Final affected selection `--grep=E2E-10`: **2 passed**, including phone bottom
sheets, in 1.3 minutes. Across the completed selections, **13 distinct existing
browser journeys passed**: first send, reload/reuse, persistence/cancellation,
lesson units, nested return, Continue, immediate navigation/reload exploration,
explicit lesson start, direct-answer compatibility, shared-thread Analogy/
Example/promotion/follow-up and phone sheets. Repeated cases are not summed.

Commands from `web/`, with `WEB_BASE_URL=http://127.0.0.1:3011`,
`E2E_API_BASE=http://127.0.0.1:8011` and the scripted fixture enabled only in the
temporary backend/test process:

```powershell
node ./node_modules/@playwright/test/cli.js test --project=lesson-journeys --workers=1 --retries=0 --max-failures=1 --trace=on --reporter=list
node ./node_modules/@playwright/test/cli.js test --project=lesson-journeys --workers=1 --retries=0 --max-failures=1 --trace=on --reporter=list --grep=E2E-10
```

Final logs:
`C:\Users\Govin\AppData\Local\Temp\deeptutor-i8-evaluation\lesson-journeys.log`
and `lesson-journeys-affected-ready.log`. The intervening failed setup run is
retained as `lesson-journeys-affected.log`.

Production build completed successfully, including a fresh incremental build
after the first-open source change. An isolated `.next-i8-build` directory was
used; normal generated configuration was restored. Its existing route budgets
initially reported chat 1,074/1,020 KB and reading 1,214/1,160 KB. Those failures
were repaired by bounded display-only lazy imports, reuse of the existing lazy
viewer in Reading, and a pure language-options module. The final production
build includes subsequent Quiet ownership/identity/terminal fixes. All unchanged
route budgets passed: chat and chat/session 1,002/1,020 KB; reading
1,027/1,160 KB; settings 120/840 KB; knowledge 345/550 KB; co-writer 283/320 KB;
co-writer/document 398/515 KB; mastery 927/980 KB; root shell 290/390 KB.

The budget runner is an external copy of the existing runner with only web root
and `.next-i8-build` output-path configuration changed. Thresholds and assertions
are unchanged. Final log:
`C:\Users\Govin\AppData\Local\Temp\deeptutor-i8-evaluation\route-budgets-explicit.log`.
This final rerun includes the shared retirement-ledger repair and raw explicit
DONE-status proof guard. The previous `route-budgets-pure.log` remains the
intermediate measured artifact. The fresh serial production build log is
`C:\Users\Govin\Desktop\deeptutor\.tmp\i8-websocket-diagnostics\production-build-explicit.log`.
The thirteen original browser cases above preceded the additional Quiet fixes;
they are not represented as a rerun of all cases against the final artifact.

This establishes the bounded connection and view fixes, not completion of all
I8 gates. Active Quiet foreground policy/layout checks, configured-model
teaching evaluation and acoustic qualification are recorded
separately. No commit, merge, push, deployment or production activation occurred.

## Post-DONE title lease: correlated admission repair

The first configured-model attempt completed its ordinary source, then received
an unadmitted derived protocol error. Its original observer omitted the
protocol's top-level error fields, so the exact historic rejection cannot be
recovered. Source, question, branch, hashes, model and workspace were checked;
none established a source mismatch. The ordinary turn's real title completed
about 5.95 seconds after its answer. The executor publishes DONE before awaiting
that title and retains its session lease until cleanup.

An offline held-title experiment reproduced the independent admission race.
Derived admission now exposes the existing scoped `active_turn_conflict` code;
the narration client enters its existing bounded I2 busy pump only for an exact
retryable match on submission ID, session and execution kind, before any admitted
turn/cursor. It closes each attempt before retrying the identical submission ID
and payload. Unknown, mismatched or post-admission errors remain failures with
no automatic resend. The lease is not released early, and no deadline increased.

Focused verification passed: 68 backend cases and 24 narration-client cases,
semantic TypeScript, Ruff/ESLint and independent bounded source review. The
permanent F19 browser fixture then held the title for 1,800 ms after DONE. Both
generation- and audio-interruption journeys passed on production build
`jr3MR1F2VNHkPFWT3yRCq` (2 cases, 2.2 minutes). Each observed actual correlated
busy responses, identical wire payload retries, exactly one initial generation
and admission per A/B job, then the real child/return/Continue/reload boundaries.
This proves the repaired race, not the missing historical error code. Exact
sanitized JSON attachments and provenance are in the durable
[held-title F19 archive](research/i8-2026-11-01/f19-held-title/README.md).

The same build passed every unchanged route budget: chat/chat-session
1,003/1,020 KB; reading 1,027/1,160 KB; settings 120/840 KB; knowledge
345/550 KB; co-writer 283/320 KB; co-writer/document 398/515 KB; mastery
927/980 KB; root 290/390 KB. Logs are `production-build-busy-final.log` under
the diagnostic directory and `route-budgets-busy-final.log` under the temporary
evaluation directory. Generated normal build configuration was restored.

In the subsequent real-model experiment, TCP and photosynthesis each completed
all six ordinary/derived starts and the actual native transport, child and
return boundaries. Bayes passed admission after four correlated busy retries,
then failed strict whole-script preparation after its allowed rewrite. Replay
recovered the application-authored `unsupported_format` message and failed
terminal status. That is a correctly closed narration-content failure, not a
WebSocket connection failure. The partial corpus and settled usage are retained
in the separate teaching-evaluation record; they do not establish six-topic
quality or acoustic qualification.

## Follow-up: visual instructions leaking into narration

The preserved Bayes Resume failed the same strict check; a vectors journey then
failed it too. Those rejected bodies were not accepted journal results, so their
exact syntax could not be reconstructed retrospectively. A separately declared
one-job diagnostic captured two real vectors completion receipts through a
faithful wrapper on the existing typed completion port. Both finished `stop`,
began with `### ` and ended with `Next: Continue`; neither contained rejected
Unicode math code points. The question contained the visual-reference heading
and Next instructions, and the old prompt embedded that question as raw text.
Both whole scripts remained rejected. No cleaner, extra rewrite or audio receipt
was substituted. See the sanitized [diagnostic record](research/i8-2026-11-01/narration-format-diagnostic/README.md).

The narrator now receives an exact JSON context record. English and Chinese
system instructions treat the question, target and previous rejected script as
data, reserve spoken-format authority, and explicitly reject visual headings,
lists and Next/Continue instructions. Whole-rewrite instructions stay in that
trusted system block, with the full old script and reason serialized as data.
Source strings, strict preparation, two-completion maximum, ownership checks,
provider and usage accounting are unchanged. Three serialization-boundary
regressions failed before the repair; the new cases and full narration/
preparation neighborhood passed **86 tests**, with Ruff, whitespace and fresh
bounded source review clean. Post-fix configured-model validation is separate;
passing these regressions alone is not a teaching-quality verdict.

The subsequent fresh Bayes request passed admission but again failed strict
preparation. That new rejected body's syntax was not retained; it cannot be
assumed identical to the captured vectors headings. The boundary change is
source-tested hardening, **not a verified resolution of real narration**.
This failed attempt is included in the teaching ledger (22 cumulative starts,
5,796 output tokens at that stop). No further Bayes retry or gate bypass follows.

The remaining vectors/recursion/SQL attempts subsequently passed all three
ordinary/derived/return flows, with nine faithful observed receipts matching
accepted script hashes. The final sample contains five complete journeys and
one incomplete Bayes journey. Independent reviews did not pass teaching quality;
see the [final results](conversational_explainer_i8_results.md). Forty cumulative
starts and 10,150 output tokens were retained; a later prepared Bayes attempt
was never authorized to execute. The connection repair is verified separately
from these content and physical-voice release blockers.
