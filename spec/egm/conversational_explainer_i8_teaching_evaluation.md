# Conversational Explainer — I8 teaching-content evaluation

Date: 2026-11-01 (Asia/Calcutta). Status: **scripted sample journey complete;
16 revocation, one recovery, 16 final layout and three popup-Escape conditions
passed; full unfinished-B journeys passed separately; five configured-model
journeys completed, Bayes remains incomplete; both independent partial-content
reviews FAIL. Technical findings remain unresolved; no rollout, S-VOICE or
Interactive qualification**. Authority:
[approved design](conversational_explainer_implementation_design_v1.md) and
[I8 execution record](conversational_explainer_i8_plan.md). No release decision.

## Declared sample and budget

Six fixed English topics from `tests/evals/lesson_routing/dataset.json`: L05 TCP
and L13 photosynthesis (prose); L06 Bayes and L10 vectors (mathematics); L07
recursion and L14 SQL joins (code). Each initial prompt requests one foundational
concept in the first stretch: exactly one heading and one paragraph, notation
inline, without lists, fenced code or display math, then waits for Continue.
The evaluation coordinator chose this formatting constraint before any live call because code
blocks naturally form separate `lu1` units. Source is never cropped or rewritten
to fit; the actual source must satisfy the one-unit contract or collection stops.
The six seed topics and later clarification requests remain unchanged. This is a bounded content
sample, not full-topic coverage or a learning-outcome study.

Each journey uses the actual browser Quiet lesson action, real durable root
admission and persisted `lu1` source, actual rendered-source callbacks, richer
derived narration, an anchored Analogy, floating-to-panel promotion, a typed
worked-example follow-up and explicit Close viewer return. The one Home concept
finishes before exploration, so return retains its completed source without
additional recap/replay generations. Unfinished-B return and Continue remain
separate deterministic journey requirements; this sample does not replace them.

The initial declared budget was **36 logical operations**: six journeys × three ordinary
turns and three derived narration jobs. The collector blocks a seventh distinct
start per journey before WebSocket dispatch. It stops on failure, uncertain
admission, quota failure or **30,000 cumulative observed account output tokens,
including titles**, without outer automatic reruns. Per-turn output summaries
are retained independently. Actual narration rewrite/provider-call counts and title usage
must be reconciled separately from the isolated usage ledger and reported;
logical operations are not a provider-call count. No billing price is inferred.

## Transport declaration

In real collection mode, configured-model outputs and rich scripts must pass the shared
application, I2 guarded admission, source validation, I3 checkpoint writer and I4
derived completion path. For teaching content, only TTS is replaced inside the isolated test process:
an existing `BaseTTSAdapter` registry binding returns a complete silent PCM WAV
of sufficient duration. The unmodified strict facade still prepares the script,
validates media and source authorization, and generates hashes/receipts. Native
browser `Audio` runs at 8×, with no seeking, fabricated end event or completion
receipt. An intentionally interrupted clarification is not marked whole.

This fixture supplies **no spoken delivery, pronunciation, acoustic cutoff or
physical-device evidence**. Earlier actual provider/device/acoustic evidence is
recorded separately; a silent fixture neither repeats nor promotes that evidence.
Interactive remains disabled.

## Harness and readiness evidence

All executable harness files are outside Git at
`C:\Users\Govin\AppData\Local\Temp\deeptutor-i8-evaluation`:

- `i8_transport_fixture.py`: verified-temp-home guard, existing TTS binding
  replacement and loopback/nonce-only fixture policy controls.
- `browser-common.mjs`: real browser transports, source selection, operation
  budget guard, media observation and bounded evidence capture.
- `collect-quality.mjs`: six-topic actual-model collector; a separately labeled
  `--rehearsal` accepts only a scripted runtime and is not teaching evidence.
- `check-foreground.mjs`: refuses real-model runtimes; six prerequisite flags ×
  pending-TTS/playing foreground revocation, settlement drain/no-resume, plus
  active Quiet keyboard/focus/announcement semantics and four themes × four
  viewports using scripted content.
- `prepare-review.mjs`: accepts only a complete six-topic real-model manifest,
  produces identical readable packets and blank independent score templates.

For scripted rehearsals only, the helper also supplies a typed deterministic
completion through the existing `runtime.narration_completion` injection seam.
The older ordinary-model fixture does not cover this separate derived factory.
Real mode rejects the legacy ordinary fixture switch; it does not install the
scripted completion. A fresh temporary store/coordinator/registry selfcheck
verified that separation without any provider call.

Readiness checks actually run: JavaScript syntax checks and both `--check-only`
commands passed. In an independent fresh temporary home, FastAPI TestClient
checks passed for unauthorized control rejection, stored Quiet revocation and
restoration, rejection of Interactive enablement, and acceptance of the 3,000
character fixture WAV by the actual strict media validator. No provider calls
were made by those checks. Subsequent browser evidence is recorded below.

Parent supplies the loopback web/API URLs and local control nonce after its
WebSocket/browser validation. The helper is installed after `DEEPTUTOR_HOME` is
set and before serving. Positive lesson process overrides must remain absent so
stored flags can be revoked. Production source and operator settings are not
modified by this harness.

## Evidence and independent assessment

Per-topic reviewer packets retain only synthetic prompts/generated content,
canonical root/child messages and immutable anchors, actual start/terminal/result
identities, source/script hashes, speech-receipt metadata and native media event
traces. They exclude provider credentials, request headers and audio base64.
Operational logs contain IDs/reason codes/timings rather than raw passages.

Two independent reviewers must receive the same frozen six packets without
seeing each other's scores. Rate factual/technical accuracy, necessary
prerequisites, intuition-to-precision, terminology, responsive depth and continuity
on 0/1/2 (fail/partial/pass). Record both scores and disagreements. Required
criterion: no factual/formula/source-grounding failure, every dimension at 2 on
at least five topics, with documented resolution for the sixth.

No complete six-topic reviewer packets have been collected or rated. The later
foreground results below apply only to their declared deterministic conditions;
no teaching-quality pass, complete T1–T9 pass or rollout is claimed.

## First actual-browser rehearsal result

Two separate scripted one-topic rehearsals exited 1 at the bounded 120-second
Home-rich-script assertion. Each performed one actual ordinary admission and
persisted its completed one-unit `lu1` source and server-approved Quiet intent.
Neither dispatched a derived narration or created audio; no checkpoint existed.
These are failed transport rehearsals, not actual-model quality attempts.

The second run's DOM timeline recorded Quiet controls present at 7,907/7,975 ms
on `/chat`, absent at 8,738 ms when the URL bound to the new session, then a real
authoritative lesson unit at 9,419 ms and persisted message IDs at 9,632 ms while
Quiet controls remained absent. This excludes absent lesson metadata as the
immediate blocker. The mount-local Quiet ownership/first-route-bind diagnosis and
production repair are handled separately; this evaluator changed no production
source. Foreground checks remain blocked until first-start integration works.

Preserved local evidence:
`C:\Users\Govin\AppData\Local\Temp\deeptutor-i8-evaluation\rehearsal-first\L05.json`
and `rehearsal-dom\L05-home-debug.json`, `L05-home.png`, `L05-failure.png`, `L05.json`
beneath the same temporary harness directory. No failed attempt is counted as a
pass, and no real-model call has been made by the collector.

After the first route fix was rebuilt, a third one-topic rehearsal
(`rehearsal-fixed`) again exited 1 at Home rich narration. The retained composer
and Quiet-control nodes stayed connected across the route bind, verifying that
the first ownership issue was repaired in that browser artifact; narration still
did not start.

A separate short **home-only scripted diagnostic**, not a journey acceptance
test, exited 0 after capturing read-only live UI state. The user retained its
Quiet request intent. The assistant had persisted IDs, the correct parent,
canonical trace turn, unchanged raw content and valid units, but neither a live
`turnStatus` nor a DONE event: its event list ended at RESULT. The coordinator
was enabled/stopped with no experience, so the displayed-source completion guard
refused it. Evidence is `rehearsal-state-diagnostic/L05-home-debug.json` beneath
the same harness directory. Its diagnostic reads invoked only immutable
`getSnapshot`; no event, receipt or completion was injected. The separate worker
owns the production terminal-state repair and its verification.

The next rebuilt rehearsal (`rehearsal-terminal`) exited 1 after progressing
through the real Home boundary: completed source 10, its derived script, a native
`ended` event with the complete played interval `[0, 1.63]`, and a saved completed
checkpoint. The anchored Analogy persisted child answer 12 with matching canonical
trace/terminal identity. The coordinator accepted that exact answer target but
entered `failed` before another derived start. The captured settlement responses
included a 409 for an already-retired submission, followed by settled child
cleanup. The separate worker is diagnosing the retirement-owner boundary. This
partial progress establishes neither a completed journey nor a foreground pass;
the foreground suite and actual-model collector remain unrun. The temporary
collector now stops immediately on an actual failed Quiet phase and captures
settlement request identities in subsequent attempts, without changing guards or
injecting application state.

The output budget reader was checked against the actual ordinary RESULT shape
`metadata.metadata.cost_summary.completion_tokens` and derived
`DONE.metadata.usage_summary`. It preserves complete summaries, lets DONE
supersede a result snapshot, and reports unknown completed-turn usage as unknown
rather than zero. A pure boundary selfcheck covered these cases; no billing
price or monetary budget is inferred from legacy summaries.

The actual-model collector additionally snapshots the existing isolated
`/api/settings/usage` numeric totals before opening an app page and refreshes
them during collection and after each topic. Its cumulative 30,000 completion
token stop therefore includes accounted background titles as well as visible
ordinary/derived turns. Missing output counts, a reset counter or newly estimated
usage stop collection for ledger reconciliation. Baseline/latest full numeric
summaries are retained separately; source-specific title/rewrite attribution
still requires the owner's isolated ledger reconciliation. A mocked-fetch
boundary selfcheck accepted valid totals and refused missing output counts,
without making network or model calls.

The fixed corpus selects no optional tools through the ordinary
`/settings/tools` switchboard and Apply action, then verifies the existing
`/api/tools` response. A pre-dispatch guard refuses missing or nonempty `tools`
arrays rather than rewriting a frame. If disabled/unavailable switches preserve
an enabled preference, the explicitly authorized setup uses that same ordinary
`PUT /api/settings/enabled-tools` service with an empty selection, after rechecking
the isolated content mode and disabled Interactive flag. It records that UI
limitation/API step, reloads the normal UI and verifies the saved empty selection.
Actual start frames
must retain `tools: []` as evidence. The completed-Home quality sample remains
separate from F19's unfinished-B/retained-input/return/Continue browser contract.

## Scripted completed journey and partial foreground measurements

`rehearsal-final` completed one full actual-browser scripted journey (exit 0):
three ordinary and three derived starts, each with `tools: []`; completed Home
native playback; anchored Analogy and unchanged floating-to-panel thread;
typed worked example and rich script; real Close viewer return preserving the
completed Home checkpoint. All observed app settlements returned 200; microphone
calls were zero. Its 184 scripted output tokens are not model-quality evidence.
The normal Tools UI cleared eight enabled switches and applied the selection,
without the standard-service fallback.

The initial headed preflight could not find Playwright's bundled headed binary;
it ran no case. Subsequent runs use the installed desktop Chrome channel,
recording version, visible/focused state and native media. Two early harness
assertions incorrectly required a duplicate terminal retirement and lesson-only
metadata on an ordinary text fallback. Those failed attempts are retained and
are not counted as passes. The corrected fallback binds the actual submission
to persisted user metadata and the canonical assistant trace/DONE, and observes
the app's own settlement while the prerequisite flag is false.

Across the preserved runs, twelve distinct flag/phase cases passed in installed headed Chrome
`156.0.8078.79` (`channel: chrome`, Windows 10/64-bit user agent), each with
visible/focused state, no microphone, drained pending synthesis and no automatic
media restart after restoration:

| Disabled flag | Pending TTS local stop (ms) | Playing local stop (ms) |
| --- | ---: | ---: |
| explorations | 962.1 | 231.7 |
| reader | 885.2 | 1464.7 |
| generation | 542.5 | 1450.2 |
| selection_actions | 2033.0 | 298.6 |
| explainer | 370.9 | 2083.5 |
| quiet | 1991.5 | 1182.8 |

Evidence is preserved under `foreground-complete` (first four passes) and
`foreground-remaining` (next six), with the two later Quiet passes under
`foreground-isolated` in the same temporary harness directory.
The latter explicitly skipped the first two already-measured flags. The
ordinary text fallback also completed while explorations was false, using a
matching app-owned settlement receipt and gaining no new Quiet intent.

One earlier generation setup had a five-second control-read timeout before its
measurement clock; the measured case later passed after concurrent direct
health/status and proxied capabilities all returned 200 in 305–349 ms. A later
Quiet setup did not dispatch I4. Its captured live assistant had completed
terminal proof and an authoritative unit; the coordinator had the actual
experience and Home target, then stopped with policy disabled. Four capability
requests were aborted and the displayed status changed to paused. This is an
unresolved refresh/setup failure, not a measured four-second-bound violation or
a missing renderer receipt. No further browser run or real-model call is
authorized by this partial evidence.

The two Quiet cases subsequently passed in `foreground-isolated` with both
background exclusions and the separate backend SDK repair installed. The ten
earlier control measurements retain their stated earlier configuration. Two
immediate network-failure cases also passed at 167.0 ms (pending synthesis) and
1967.6 ms (playing). These fixtures intercept only post-activation capability
refresh and restore healthy networking before checking no automatic resume.

The two held-to-deadline cases, one healthy-policy transport-error/explicit-Resume
case and sixteen active theme/viewport/touch/focus conditions remain unmeasured.
The next deadline/pending case stopped during ordinary setup **before** its
network fixture or measurement clock: a fresh request started at
1793528805774 and was aborted 2022 ms later. It reached backend ASGI at
1793528807716, returned headers 58 ms later, and ended after the browser's
deadline. The backend recorded 1400 ms loop lag in that interval; a nearby
watchdog stack showed synchronous `/api/tools` prompt-description work on the
event loop. The source and coordinator target were valid, and policy correctly
disarmed; no deadline-fixture pass or four-second violation is inferred.
Existing shell/layout
evidence is separate. These silent-PCM measurements make no acoustic, physical
cutoff, pronunciation, actual browser zoom, screen-reader or Interactive claim.

## Background-call correction and scoped isolation

The instrumented `quiet-setup-diagnostic` reached actual pending synthesis and
exited 0 as **diagnostic-only**. Its initial cached capability read took 4733 ms;
subsequent fresh reads took 234, 32 and 31 ms. The external backend watchdog
captured 3619 ms loop lag during synchronous SDK initialization from the
non-teaching starter-suggestions completion path. This correlation does not
establish the cause of every earlier intermittent setup failure.

The owner's isolated-ledger reconciliation found **37 failed OpenAI-compatible
completion measurements**, with estimated usage, empty source attribution and
no completed output, plus 18 completed fixture-derived records. The isolated
credential and base URL matched the checked-in CI fixture. These measurements
do not establish 37 HTTP dispatches or billable calls: some may have failed or
cancelled during SDK loading. Earlier scripted runs cannot be described as
having zero outbound provider attempts. At that stage, the actual Azure teacher
corpus had not started. The ten measured local-control timings remain evidence for those
conditions, with this incomplete background isolation disclosed.

For subsequent scripted and real evaluation runtimes, the temporary helper now
excludes exactly `CHAT_STARTERS` and `CHAT_ASK_HINT` through the existing task
scope/completion seam. It tags the delegated `task_llm_scope` with a context-local
kind and returns an empty deterministic UI suggestion/hint only for those two
kinds. Every other completion delegates to the original function. In REAL mode,
title generation stays real and counted. In SCRIPTED mode, the existing
`title_service` deliberately uses its fixture fallback; the helper preserves
that original path. Ordinary teaching and typed derived
completion/stream ports are unchanged. No shared production service is patched
to skip these features, and browser routing alone would not isolate their
server-scheduled tasks.

Runtime status exposes the exact exclusions and counters. The collectors refuse
an unisolated status before opening the app, and run plans/original packets and
review instructions declare these non-teaching exclusions. A fresh-home
pure-port selfcheck verified concurrent `wait_for` propagation, nested scope
reset, original title/untagged delegation, and unchanged typed/stream function
identities without any provider or network calls. These checks validate fixture
scope, not teaching quality or the separate SDK initialization repair.

## Remaining foreground progress and focus blocker

After the separate `/api/tools` offload repair, both actual held-to-deadline
refresh conditions passed: 3472.2 ms during pending TTS and 2281.6 ms while
playing. The unchanged two-second policy deadline and four-second local cutoff
were retained. All **16 distinct revocation conditions** (12 flag/phase and four
network-failure/deadline/phase) now have passing measurements across their
declared run configurations. Evidence for the last two is
`foreground-final-remaining`; no earlier valid measurement was rerun.

The single healthy-policy strict-narration HTTP 503 condition passed in
`foreground-ux-recovery`: readable original source, visible paused/retry status,
no automatic retry for 4200 ms, then explicit Resume producing a valid strict
receipt and native playback, with no microphone. A preceding attempt failed
only because a test URL pattern did not include the application's normal scope
query; that un-intercepted transport returned 200 and is not a recovery pass.

Active-layout preparation now waits for actual native Home completion and its
persisted completed checkpoint before exploration, uses a bounded six-start
scripted allowance, and requires zero pre-dispatch guard refusals. Earlier
layout attempts with a four-start allowance and interrupted Home remain
provisional. Snow/mobile and snow/narrow-reflow passed the corrected setup,
including actual visible “preparing an explanation” and later polite ready
status. The full final matrix remains pending a rebuild.

Snow/tablet (820 × 1180 with touch) repeatedly failed initial dialog focus after
completed Home and with zero guards. In the focused diagnostic, the dialog was
visible/flex at 400 × 169.2 pixels, but `document.activeElement` was BODY, exact
dialog focus was false and no dialog focus-in event had occurred. Mobile and
narrow layouts take the different, initially visible presentation branch.
Evidence is `foreground-tablet-focus-diagnostic/layout-snow-tablet.json` and its
screenshot. This exact element-focus check did not record `document.hasFocus`;
the final matrix will explicitly bring the page forward and separately require
visible/focused document state, exact dialog focus and focus containment.

The separate worker owns the bounded visibility-aware focus repair. This
evaluator changed no production source and will not replace real focus with a
test-injected focus event. Active-theme/layout acceptance, real teaching quality,
independent ratings, S-VOICE and Interactive remain unpassed.

The 16 valid revocation records and one recovery record are now frozen under
`frozen-foreground-evidence/`: 17 byte-for-byte source JSON copies, per-case
SHA-256, original paths and manifest hashes, explicit runtime/source-stage
labels, and a write-once summary. The freeze command exited 0 and verified every
copy. `summary.json` SHA-256 is
`58854e3168d776662c91d10c8fb937587a4a83eb1e8b3dc6df94340d3d786d30`.
No invalid or provisional layout attempt is included in that subset.
After credential-field scanning and hash verification, the owner archived the
same bytes in the durable [foreground evidence summary](research/i8-2026-11-01/foreground/summary.json)
and its companion `cases/` directory. The durable summary retains the same hash.

## Final active layout and popup-Escape evidence

After the visibility-ready/breakpoint focus repair was rebuilt, the final matrix
passed **16/16**: snow/light/dark/glass × mobile 390 × 844, narrow reflow
720 × 500, tablet 820 × 1180 and desktop 1440 × 1000. Each case brought the page
forward, required a visible/focused document, natural Home playback end and its
persisted completed checkpoint, exact initial dialog focus, non-modal semantics,
keyboard menu navigation, polite ready status, bounded page width, source-focus
return through the real close control, zero microphone calls and zero
pre-dispatch guard refusals. Mobile/tablet used actual browser touch events.

Three separate snow mobile/tablet/desktop cases then passed explicit popup
Escape/source-focus return. The real first Escape dismissed a still-open action
menu, matching the existing hierarchy; the popup remained visible and focused.
Only the subsequent key counted as popup Escape. Exact dialog focus/containment
and document focus were recorded immediately before it, followed by popup
closure and source focus. A declared 30-second silent PCM fixture at native 8×
playback provided keyboard setup time; no fabricated end/progress event was used.

`freeze-layouts.mjs` exited 0 and verified 19 exact byte copies with source hashes,
origin-manifest hashes and explicit source/runtime labels, in two separate local
subsets under the temporary harness directory:

- `frozen-layout-matrix/summary.json` (16 cases), SHA-256
  `67c3ae6580822def4f938f12744c048b0e9e21a7a24369f699b12f11e31ea177`.
- `frozen-popup-escape/summary.json` (three cases), SHA-256
  `c68d9cd13a9469525fae594beb790e51cfcb27aa5ced84132648ff008d95226e`.

The owner archived identical bytes in the durable [layout matrix](research/i8-2026-11-01/layouts/summary.json)
and [popup-Escape subset](research/i8-2026-11-01/popup-escape/summary.json).
Both durable summary hashes were independently rechecked against these values.

Earlier/provisional layout attempts are excluded. These checks establish browser
DOM/control behavior in the declared Chrome setup; they do not establish
physical audio, screen-reader operation, measured contrast, actual browser zoom,
cross-browser support, teaching quality, S-VOICE or Interactive eligibility.

The parent separately reports F19 **2/2 passing** actual-browser deterministic
journeys (51.4 s generation interruption and 59.1 s audio interruption): real
two-unit source, retained input/retirement, same child, native full Home-B return,
Continue and a 4200 ms silent reload observation. Its finite resource-readiness
amendment changed test setup, retaining live policy deadlines and positive source
assertions. That separate F19 record is not teaching-quality or acoustic evidence.

## First REAL experiment: stopped partial, not a quality pass

After explicit owner authorization, the collector ran once against the isolated
REAL Azure `gpt-4.1-mini` runtime and stopped on L05. The original evidence is
preserved in the temporary `quality-real-20261101/` directory. No outer retry,
second topic, narration provider call, TTS request or native playback followed.
The initial source was admitted through the real shared owner and persisted as
question 1 / assistant 2: 657 characters, completed status and exactly one
authoritative instructional unit. Its source SHA-256 matched the derived
request, as did its unit hash. Both actual starts had `tools: []`, the six
prerequisites were enabled in the isolated runtime, Interactive was false and
both declared background exclusions were installed.

The first derived start received a `protocol_error` before admission: no derived
turn ID, result or speech receipt was observed. The original watcher retained
only its type and empty turn ID because it looked in metadata rather than the
protocol's top-level error fields. The exact old error code/message cannot be
recovered from that artifact, and no code is inferred retrospectively. This
stopped experiment has **two distinct submitted logical starts, one completed
ordinary turn, and zero completed journeys**. It does not supply a reviewable
six-topic corpus or a teaching-quality pass.

The pre-dispatch isolated usage baseline was zero. The manifest at immediate
stop recorded 119 output tokens for the completed answer. A separate read-only
snapshot after the original title finished records **127 cumulative output
tokens**: 119 for the answer and eight for the title, with 7495 input tokens,
two completed measurements and no estimated measurements. These are completion
measurements, not an independently verified HTTP-dispatch or billable-call
count. The original manifest remains unchanged; `usage-after-stop.json`
supplements it rather than resetting the baseline. Titles count toward the
original 30,000-output bound.

Read-only source inspection identified a possible REAL-only admission race:
the ordinary executor publishes DONE, then awaits the title while retaining its
session lease; the immediate derived request acquires that same lease. The
recorded title took about 5.95 seconds. Existing SCRIPTED title fallback avoids
that real completion interval. An independent worker is reproducing the race
with a held title port, without additional real calls; the missing old error
code means this remains a candidate explanation for this particular rejection
until correlated evidence establishes it.

The exact three harness files used before dispatch were reconstructed in
`quality-real-20261101/harness-at-start/` and verified against all three original
`run-plan.json` SHA-256 values. Later watcher amendments do not alter this
partial: they retain top-level safe error fields, distinguish only strictly
correlated retryable `active_turn_conflict` from fatal errors, and record every
wire attempt separately from immutable logical submission IDs and payload
hashes. The harness never resends a start itself. Nineteen event-emitter checks
of that classification passed without a browser, server or model call.

Further REAL execution is held until the post-fix review, scripted held-title
journey and server readiness gates pass and the coordinator gives execution GO.
The original two starts and 127 observed output tokens remain in cumulative
accounting. Independent rubric reviews, S-QUALITY, S-VOICE and Interactive
remain unpassed.

The prepared collector now rejects a nonzero fresh REAL usage baseline unless
an explicitly authorized carry-forward experiment is supplied. Its prepared
`--prior-run=.../quality-real-20261101 --approved-total-ops=38` mode retains the
original baseline of zero and hashes the earlier manifest, plan, baseline,
post-stop usage and partial topic. It allows 36 new distinct starts only with
explicit cumulative approval for the original two plus those 36; repeated wire
attempts using one immutable submission remain separately visible. The
read-only carry-forward loader verified two earlier starts, two wire attempts,
127 cumulative account output and 119 turn output. No new REAL dispatch has
occurred.

The coordinator authorized **one deliberate fresh six-topic post-fix experiment**
under the user's existing broad instruction to continue I8 and fix the remaining
work. This adjusts the experiment plan from 36 starts to **38 cumulative starts**
(the preserved two plus 36 new), while retaining the **original 30,000 cumulative
account-output bound**, including the 127 already spent. The 36-start figure was
the declared plan, not a separate maximum imposed by the user. This record does
not claim that the user explicitly approved the numeric 38. The adjustment is
bounded and transparent: it requires a proven fix, review, scripted held-title
journey and readiness before GO, preserves the stopped partial and original
baseline, and permits no further automatic outer reruns. The next run plan
records this rationale and the prior evidence hashes before any new dispatch.

## Post-fix REAL experiment: two completed topics, Bayes preparation failure

The single authorized fresh experiment ran in `quality-real-busy-fixed/` and
stopped without an outer retry. TCP (L05) completed six distinct starts with 14
wire attempts/eight correlated busy replies; photosynthesis (L13) completed six
starts with 16 attempts/ten busy replies. Both retained real ordinary content,
three accepted richer scripts, actual anchored child promotion/follow-up and
Close/return, with zero guards and microphone calls. Their cumulative accounted
output snapshots were 1787 and 3250 tokens respectively, including the original
127. These completed records remain unchanged.

Bayes (L06) persisted a completed 668-character, one-unit source. Its first
derived request passed admission after four correctly correlated busy replies,
then failed before any speech receipt or native playback. Read-only normal
WebSocket `subscribe_turn` replay recovered the exact application-authored
message: “Rewrite the complete explanation as spoken prose, including every
reasoning step.” The source maps that message to `unsupported_format`; this is
an inferred application classification, not a wire error-code field. The replay
includes explicit failed DONE. Strict whole-script preparation correctly refused
the output; no parser, transcript, prompt or model setting was changed to accept
it. Invalid script text is not in the accepted result, so the precise rejected
syntax is not established from these artifacts.

The immediate stopped manifest records **16 cumulative distinct starts**
(two original plus 14 new), 38 wire attempts and 3596 accounted output tokens.
A separate settled read-only snapshot records **3826 cumulative output tokens**,
40810 input tokens, 24 completion measurements and zero estimated measurements.
The later 230 tokens supplement the immutable immediate manifest. All titles,
measured failed-generation/rewrite output and the earlier experiment remain
within the original zero-baseline, 30,000-output account bound. Measurements are
not independently verified HTTP dispatches or billable-call counts.

The coordinator authorized preparation of one deliberate continuation under the
same broad user task authority: preserve TCP/photosynthesis byte-for-byte,
restore the exact Bayes source and its not-started checkpoint, observe at least
4200 ms with zero starts/native play/microphone use, then click normal Resume
**once**. Successful recovery needs five new logical starts; the three untouched
topics need 18, giving **23 new / 39 cumulative** at most. This is a documented
adjustment of the experiment plan, not a claim of explicit numeric user approval
or a new token budget. The two earlier directories and source/failed-turn/error
provenance remain linked by hashes.

Only if that one Resume again ends in the exact correlated application
preparation failure may Bayes remain unresolved while the three untouched
topics proceed. It requires matching protocol/session/purpose/submission and
failed DONE, unchanged authoritative source/checkpoint, healthy isolated policy,
known nonestimated usage and zero other errors/dispatches/media/guards. Provider,
unknown, identity or usage failures stop the whole continuation. The predicate
is rechecked after browser-context closure, retaining late wire evidence; there
is no second Resume or automatic outer retry. An unresolved topic cannot produce
a complete six-topic reviewer packet or quality pass. If recovery succeeds, its
packet explicitly retains the first failure, silent restoration and new I4 ID;
accepted content is not described as a clean first attempt.

Prepared-only verification: 61 copied-JSON accounting/source/exception checks,
23 event-emitter watcher checks and JavaScript syntax checks passed without any
model dispatch. Independent review is required before the execution GO. The
normal read-only public source preflight confirmed exact question/source/trace,
`lu1` target/batch revisions, selected model and empty tools; it did not change
application state or generate content.

## Bounded continuation: Bayes unresolved, vectors stopped

After independent source review and 61 pure guard checks passed, the owner gave
GO for the prepared continuation in `quality-real-continuation/`. Its exact
Bayes source reloaded silently for **4210 ms**, with zero starts, native play or
microphone calls. One normal Resume produced one new derived start, one wire
attempt and no busy reply. That admitted job again ended with the exact strict
`unsupported_format` message and explicit failed DONE. The collector verified
the full exception guard, numeric usage, unchanged source and checkpoint and
healthy policy before proceeding to the independent untouched topics. There
was **no second Resume**. Bayes remains unresolved rather than a recovered pass.

Vectors (L10) then persisted a completed 808-character one-unit source. Its two
distinct starts used five wire attempts with three correctly correlated busy
replies. The admitted derived job again failed strict whole-script preparation,
before a speech receipt or native playback. A normal read-only journal replay
confirmed the same application-authored message, explicit failed DONE and two
measured completions totaling 414 output tokens, with no estimate. This was
outside the Bayes-only exception, so the collector stopped the whole continuation
with exit 1. Recursion and SQL were **not dispatched**. No prompt, model output,
parser or production behavior was changed to accept either failed script.

The final settled read-only usage is **4815 cumulative output tokens**, 48460
input tokens, 30 completion measurements and zero estimated measurements. This
supplements the immediate continuation manifest's 4607 output snapshot. All
three experiments together submitted **19 distinct logical starts and 44 wire
attempts**. Earlier 127-token and 3826-token checkpoints remain linked to the
original zero baseline; none is reset. Neither a complete six-topic corpus nor
independent quality ratings exist, and a full teaching-quality gate remains
unpassed. The two completed prose records are preserved without representing
missing mathematics/code evidence as a pass.

All three stopped experiments, their source/turn identities and settled usage
were frozen in 56 byte-for-byte artifact/harness copies under the temporary
`frozen-real-partials-20261101/` directory. The freeze verified every copy and
each stopped harness against its pre-dispatch run-plan hashes, including the
unchanged carried TCP/photosynthesis records. Its `summary.json` SHA-256 is
`da73d554c81de2935f95eb10c7e9a4328f2730c51720d52dbdcab9e8b9034a57`.
No incomplete six-topic reviewer packet was generated.

Repeated mathematics-format rejection establishes a pattern, but accepted-result
artifacts do not contain the rejected raw scripts or identify the offending
syntax. A **new, separately bounded diagnostic** is therefore prepared in
`probe-format.mjs`: one exact vector-Home Resume, at most one new logical start
(20 cumulative), original 30,000-output account bound, unchanged strict
preparation and faithful typed-completion observation in the isolated server.
It requires the exact fresh one-turn/two-receipt observer marker and records
server/probe/prior-artifact hashes before calls. This collects new diagnostic
information rather than automatically rerunning the corpus. It is not a
teaching journey, a quality pass or an acoustic qualification. Execution remains
held until joint review and explicit owner GO.

## Instrumented vector diagnostic

Joint source review passed and the owner authorized that one diagnostic. It
completed in `format-diagnostic-vector/` with exit 0 **as evidence capture**;
the underlying derived turn failed strict preparation. The exact vector source
reloaded silently for 4300 ms, then one normal Resume produced one distinct
start and one wire attempt, with no busy replies. The observer pinned that same
admitted turn and recorded two faithful completion receipts. Both the model and
strict parser were unchanged. The browser/context closed with zero microphone
calls, guard refusals or native plays; the private capture body was not read by
this evaluator.

The diagnostic added 463 measured output tokens across two completions, without
an estimate. The final read-only cumulative snapshot is **5278 output / 49431
input tokens, 32 completion measurements, 20 distinct logical starts and 45 wire
attempts**, retaining the original zero baseline and 30,000-output bound. This
does not turn vector content into an accepted journey or fill missing quality
evidence. The owner will inspect the captured syntax privately before deciding
whether any repair or further experiment is warranted; no additional call or
retry is authorized by this result.

Eleven diagnostic JSON/source files were copied byte-for-byte to the temporary
`frozen-format-diagnostic-vector/` directory, excluding private capture bodies.
The freeze verified the probe, shared helpers and observer-server module against
their pre-dispatch hashes. Its `summary.json` SHA-256 is
`4846f08faa14700180992ce641cdb40ea2d4de92af8b0bba7ead324db4c9b983`.
The earlier 56-file freeze is unchanged.

## Last bounded post-fix corpus plan

The owner's private receipt inspection found headings and `Next: Continue` in
both rejected vector scripts: narration had followed the learner's visual
reference-format request. The sanitized [format diagnostic summary](research/i8-2026-11-01/narration-format-diagnostic/summary.json)
records this cause without publishing the raw private capture. Its SHA-256 is
`c1be3da6e8780c19e662bad817bd342a1432a35237d250659e9ee90ef2a2f67f`.
The production repair separates question/target/prior-script JSON data from
system narration instructions in both languages. Strict prose validation and
the existing two-completion limit remain unchanged. The owner reports the
red/green boundary regression, 86 related passing tests, Ruff and clean source
review; this evaluator did not rerun those checks.

The chosen final plan preserves the exact completed TCP/photosynthesis bytes and
collects **four fresh journeys** for Bayes, vectors, recursion and SQL with the
same fixed learner and clarification requests. Reusing the proven six-start
journey avoids new multi-source Resume machinery, at a cost of two additional
ordinary starts compared with restoring both older mathematics sources. This
requires **24 new / 44 cumulative distinct starts**, retaining all 20 previously
spent starts, 45 wire attempts, 5278 account output tokens and the original zero
baseline/30,000-output bound. The coordinator authorized this transparent
bounded adjustment under the broad instruction to finish I8; no explicit numeric
user approval is claimed. There is no further automatic outer retry or new
failure exception: **any new failure stops the entire run**.

New final collector/accounting/reviewer files preserve every frozen harness.
The loader verifies all 67 prior frozen files and both summary hashes, exact
entry usage of 5278 output/32 measurements/zero estimates, unchanged carried
topics and all earlier failure provenance. Before-call plans hash the reviewed
explainer, both prompts, boundary regression/spec, sanitized diagnostic and new
harness files. Twenty-two copied-artifact accounting/mutation checks and syntax
checks passed without a model call. Final packet stages distinguish unchanged
earlier prose evidence from new post-fix sources: accepted fresh mathematics
cannot be described as recovery of the old source or a clean overall first
attempt. Independent review and execution GO are still required at this point.

After GO, the first launch stopped in preflight before creating the output
directory, browser or any new model operation: the supplied diagnostic-summary
hash covered the owner's pre-write LF string rather than its actual Windows
CRLF file bytes. The owner confirmed identical normalized content and corrected
the byte hash above. Only that expected audit hash changed; the refusal is a
setup observation, not a new model attempt or corpus retry. All other source,
provenance and budget guards remain unchanged under the existing GO.

## Post-fix Bayes stop and remaining coverage assessment

The byte-hash-corrected run then made its first fresh Bayes attempt and stopped
with exit 1 at the first derived job. The completed reference was 728 characters
and one authoritative unit; two distinct starts used six wire attempts/four
known busy replies. The admitted job again emitted the exact strict
`unsupported_format` message. There was no native play, speech receipt,
microphone use or guard refusal. No later topic ran in that experiment, and no
new rejected-script body was inferred from the accepted journal.

The settled cumulative usage is **5796 output / 56426 input tokens, 36 completion
measurements, zero estimates, 22 distinct starts and 51 wire attempts**. The
latest partial, carried prose, stopped harness and reviewed production source
were frozen in 22 verified byte copies under `frozen-real-final-partial/`, whose
`summary.json` SHA-256 is
`62c98ed1ffd42773f03ab0f8ba11872da8d56b78feb393a4df9d4be412251b0a`.
Earlier freezes remain unchanged. The preflight LF/CRLF refusal spent no model
operation and is not counted as an additional corpus attempt.

The owner next authorized finishing **independently valid coverage assessment**
for vectors, recursion and SQL only: at most 18 new starts / 40 cumulative,
within the existing 44-start ceiling and original zero-baseline 30,000-output
bound. Accepted TCP/photosynthesis and the latest incomplete Bayes are carried
byte-for-byte; there is no further Bayes or prose rerun. Each untouched topic is
attempted once. Only an exactly correlated, numeric-usage, first-Home strict
preparation failure with unchanged source/model/tools/checkpoint, healthy policy,
no media/microphone/other error and a repeated post-close fence can advance to
the next unstarted topic. Any unknown/provider/identity/guard error stops all.
There is no within-topic retry and final status remains failed if any topic is
incomplete.

A faithful temporary observer records the receipts of the **already planned**
derived calls (nine turns, at most two completions each), without extra model
operations or changed outputs. Only safe turn/session/count markers are read by
this evaluator; private capture bodies are excluded. New plans hash that module,
require fresh zero counters and correlate every observed turn/session/count with
actual admitted browser starts. Unknown correlation stops the run. Eighteen pure
accounting/exact-failure checks and syntax checks passed; independent source
review is required before GO.

The planned final reviewer set is explicitly **partial six-topic evidence**.
It permits assessment of available factual content while marking missing richer
scripts, clarifications and return journeys unrateable. Reviewers use 0/1/2 plus
null/missing with scope limits. It cannot satisfy the final semantic criterion
without the missing required evidence/resolution; no accepted-six-corpus or
quality pass will be fabricated.

## Remaining-topic outcomes and frozen partial reviews

All three remaining attempts completed their actual shared-application
journeys. Each used six distinct starts, 14 wire attempts and eight properly
correlated busy replies. Cumulative output snapshots were 7447 after vectors,
8758 after recursion and **10150 after SQL**. All nine newly observed derived
jobs completed with one completion/receipt each; their actual turn/session sets
matched browser admissions. Native source/child playback, anchored Analogy,
promotion, typed example and real Close/return passed for each. Microphone calls
and guard refusals were zero. The evaluator did not read private receipt bodies.

The owner independently verified that those nine observer receipt hashes equal
the accepted journal script hashes. Final numeric usage is **10150 output /
96574 input tokens, 60 completion measurements, zero estimates, 40 distinct
starts and 93 wire attempts**. The original zero baseline and 30,000-output bound
remain intact. Exit 1 is the expected partial-set result because the carried
Bayes journey remains incomplete, not a failure of the three completed attempts.

Identical partial six-topic packets are frozen at
`reviewer-packets-partial-v1/`; `packet-manifest.json` SHA-256 is
`8bcd7c883a57247dac3ac1cf1f592433957345300e33905eaa84fea45145630f`.
Five topics have complete selected journey evidence. Bayes explicitly lacks the
three accepted rich scripts, anchored clarification/worked-example transcript,
complete return and completed journey. Scores remain blank for independent
review, with null/unrateable and missing evidence supported; `qualityGatePass`
is false. Raw result-bearing turns without explicit completed STOP/hash/source
proof are excluded from accepted scripts. No missing pass is inferred.

The combined corpus, packets, planned observer and pre-call harness/production
sources were frozen in 41 verified byte copies under
`frozen-teaching-partial-v1/`. Its `summary.json` SHA-256 is
`f805f43a4538f99be9078ee6259368131666b913927e69d001fc1231d9202dad`.
All three carried records, including latest incomplete Bayes, are unchanged.
The owner assigned two fresh independent reviewers to these identical packets,
with separate output directories and no access to each other's scores.

## Latest-source Bayes recovery plan — prepared, cancelled before GO

**Final disposition: PREPARED NOT EXECUTED.** The owner cancelled this pending
experiment before execution GO after both independent reviews identified
additional technical precision defects. No browser/model operation, new start,
measurement or output token was added. The normal Bayes observer's safe counters
remained zero, as confirmed by the owner. The prepared temporary
`collect-bayes-recovery.mjs`, `bayes-accounting.mjs`, `prepare-bayes-review.mjs`
and `i8_observed_bayes_server.py` remain preparation artifacts; the proposed
45-start ceiling was never used. Final totals remain 40 starts / 93 wire attempts
/ 10150 output tokens / 60 completion measurements / zero estimates.

Five other journeys now complete after the prompt-boundary repair, while the
latest Bayes rejection's actual syntax remains uncaptured. The owner therefore
authorized preparation of one **new-information targeted experiment**, replacing
the earlier no-further-retry plan explicitly rather than automatically rerunning
it. It reloads exact latest Bayes source message 20 in root
`unified_1793542639268_ea7a3a88`, observes at least 4200 ms of silent restoration,
then permits one normal Resume. If Home is accepted, the same anchored
Analogy/follow-up/return flow may finish; any failure stops immediately with
faithful receipt observation. There is no second Resume, provider/prompt/parser
change, completed-topic rerun or private-body read by this evaluator.

That unexecuted proposal would have permitted at most **five new / 45 cumulative starts**, retaining the original
zero baseline, all 10150 output tokens and the original 30,000-output bound.
The coordinator's bounded adjustment is under the broad user task authority;
no explicit numeric user approval is claimed. A new three-turn/two-receipt
observer records only the already planned derived calls. New plans hash all
prior freezes, unchanged production source and the faithful observer before
calls. Fifteen pure accounting/exact-source checks and syntax checks passed;
the normal read-only public preflight confirmed the exact latest source,
question, target/checkpoint, model and empty tools. Independent source review and
execution GO would have been required. It was cancelled before execution or any
new provider operation. The frozen partial packets/reviews remain unchanged.

## Final independent assessment and durable archive

Both independent AI reviews of the identical frozen partial packets returned
**FAIL**. Bayes remains null/unrateable across the six dimensions because its
required richer scripts and completed journey are absent. Both reviews also
reported unresolved technical precision findings involving:

| Topic | Reported finding retained for exact owner adjudication |
| --- | --- |
| TCP | Byte/ACK trace |
| Photosynthesis | Calvin-cycle product |
| Vectors | Unrestricted scalar direction |
| Recursion | Requirement to combine returning results |

The [original reviews and addenda](research/i8-2026-11-01/teaching-reviews/)
are archived separately by the owner; their [review summary](research/i8-2026-11-01/teaching-reviews/summary.json)
has SHA-256 `4270cf0fda45279422a79c2a0cec9f971915a023a8c98b023d36aea6138c31cc`.
The same scope clarification,
SHA-256 `fcba0d7432051d997b87b426e702c78b4efe9a58523cee3978d79b5fceb77232`,
established that separate `Next` units are excluded from narration targets.
Each reviewer independently corrected continuity from 1 to 2 for vectors,
recursion and SQL. Their original reviews remain unchanged. This scope
correction **does not resolve the four technical findings**, change other
dimensions or fill Bayes evidence. Exact adjudication remains with the owner;
no factual issue is treated as fixed here. The final quality gate is failed,
with no rollout and Interactive false throughout the isolated runs.

The safe actual six-topic corpus, byte-identical frozen partial packets, numeric
metadata and available historical app-journal failure/hash provenance are now in
the durable [teaching archive](research/i8-2026-11-01/teaching/). Before copying,
49 source files passed credential-field, token-pattern and audio/data-URI
quarantine scans with zero findings. Fifty listed files (including a new status
record), plus the hash manifest, were then verified byte-for-byte. This archive
contains no keys/catalogs, private provider receipt captures, raw human clips,
PNGs or reviewer-output copies. Original model passages were not corrected.

- [Archive manifest](research/i8-2026-11-01/teaching/archive-manifest.json),
  SHA-256 `6effc49317b3b66de2d6afba0ef7486535217d28838909df8fcd49ab95f41e84`.
- [Unchanged packet manifest](research/i8-2026-11-01/teaching/reviewer-packets/packet-manifest.json),
  SHA-256 `8bcd7c883a57247dac3ac1cf1f592433957345300e33905eaa84fea45145630f`.
- [Final evaluation status](research/i8-2026-11-01/teaching/evaluation-status.json),
  SHA-256 `e5a0cab17a6ca413f577091df605ebce94b11ae3193c3f88cc1da0de180bb193`.

The archive is a curated textual audit set rather than the entire temporary
runtime. Excluded private captures, screenshots and executable snapshots retain
their declared hashes/locations where available. The first experiment's omitted
protocol-error reason and uncaptured rejected scripts cannot be reconstructed
from accepted results; those limits remain explicit. Five completed journeys do
not establish the missing sixth or overcome the independent content findings.
All earlier deterministic/control results retain their declared scopes and do
not promote this failed semantic gate or the still-blocked physical-voice gate.
