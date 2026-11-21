# Conversational Explainer — I8 results and release status

Date: 2026-11-01 (Asia/Calcutta). **WebSocket starvation is resolved; I8 is
incomplete and release remains held.** Quiet production flags remain off, with
no rollout. Interactive remains unsupported and hard disabled on client/server.
This is a status snapshot, not a claim that all
[approved T1–T10 and quality gates](conversational_explainer_implementation_design_v1.md)
have passed. The [execution record](conversational_explainer_i8_plan.md) retains
chronology and earlier unsuccessful stages.
The later owner-requested [local home-chat preview](conversational_explainer_local_preview.md)
enables teaching/Quiet only in the existing development runtime. Interactive
remains disabled, and this does not pass or change the release gates below.

## Repairs and bounded verification

| Boundary | Result and scope |
| --- | --- |
| Backend event loop | Blocking capability discovery, tools metadata/prompt work and lazy SDK resource resolution moved off the loop. Actual SDK requests/streams stay on their original loop. The measured connection starvation and later policy-preparation stalls were diagnosed independently; client retry limits and policy deadlines were not increased. [Connection record](conversational_explainer_i8_websocket_validation.md). |
| Shared UI ownership | StrictMode first-open lookup, first Quiet session route binding, canonical child identity, explicit live DONE proof, narration-ledger retirement identity and desktop/breakpoint focus defects received bounded regressions. Reload remains silent; one coordinator, input owner and player remain authoritative. [Execution record](conversational_explainer_i8_plan.md). |
| Post-DONE title lease | Exact scoped, correlated, retryable pre-admission `active_turn_conflict` uses the existing bounded I2 retry with the same immutable submission ID/payload. The title lease remains intact; other failures stay fatal. Offline title-held checks passed 68 backend and 24 client cases; actual held-title browser evidence is below. |
| Build and size | Browser validation artifact `jr3MR1F2VNHkPFWT3yRCq` passed production build/TypeScript and every unchanged route budget: chat **1,003/1,020 KB**, reading **1,027/1,160 KB**. Optional display imports and unchanged language-option data were separated; source display, admission and delivery validation remain eager. |

Selected stage results also include 262 distinct backend cases in the initial
[deterministic selection](conversational_explainer_i8_deterministic_evaluation.md),
145 rendered tests, 93 Node tests and 139 provider tests. Later regressions and
86 narrator-boundary cases overlap earlier selections and concern different
stages; these counts are **not summed into a grand total or whole-gate pass**.
Interrupted builds/checks and failed setup attempts are retained as such.

## Recorded browser and speech evidence

| Evidence | Actual result | Limit |
| --- | --- | --- |
| [Held-title F19](research/i8-2026-11-01/f19-held-title/README.md) | Both generation/audio interruption journeys passed, 2.2 min. Each encountered four actual busy replies while the root title tail was held for 1,800 ms, retried identical ID/payload and generated/admitted initial Home A/B exactly once. Unfinished B, floating promotion, typed input, Close, recap/full return, Continue and silent reload passed; errors and microphone calls were zero. | Scripted content and silent PCM/native Audio at 4×. The earlier [unheld F19](research/i8-2026-11-01/f19/README.md) is a separate stage, not two additional distinct acceptance cases. |
| [Foreground policy/recovery](research/i8-2026-11-01/foreground/README.md) | 12 flag/phase plus four network-failure conditions passed; one strict-TTS recovery case passed. Maximum observed local native-media stop was **3,472.2 ms**, within the unchanged four-second bound. | Earlier/later backend stages are labeled per case. These are local silent-media control measurements, not acoustic cutoff. Failed preparations did not start a revocation clock. |
| [Layouts](research/i8-2026-11-01/layouts/summary.json) and [popup Escape](research/i8-2026-11-01/popup-escape/summary.json) | Four themes × four viewports: 16 passed, plus three explicit popup-Escape/source-focus cases. Whole Home playback/checkpoint, foreground visibility, exact dialog focus and zero dispatch-guard refusals were checked. | Headed Chrome 156 with emulated viewport/touch geometry; not physical-device, cross-browser, screen-reader, measured-contrast or actual browser-zoom qualification. |
| [Authentic Gemini speech](conversational_explainer_i7_gemini_validation.md) | Real TTS and completed-clip STT succeeded through application routes, including recognized human clips. The owner heard output on the Bluetooth headset. Direct Live speech-to-speech returned input/output transcription and PCM. | Functional provider/device results, not an integrated hands-free tutor or a passing S-VOICE matrix. Recorded failures, quota limits and latency bounds remain in the supplement. |

## Teaching status and remaining release gates

At the final settled stop, cumulative accounting was **40 distinct logical
starts, 93 wire attempts and 10,150 observed account output tokens**, retaining
the original zero baseline and 30,000-output stop, including titles and measured
failed/rewrite output. Logical starts, wire attempts and completion measurements
are different quantities; none establishes billable-call counts. The
[teaching record](conversational_explainer_i8_teaching_evaluation.md) owns current
accounting and subsequent outcomes.
The [durable corpus and partial reviewer packets](research/i8-2026-11-01/teaching/README.md)
retain exact outputs, stage provenance and failed attempts.

TCP, photosynthesis, vectors, recursion and SQL joins completed their real-model
source/narration/child/return journeys. A vectors diagnostic
identified copied visual headings/`Next` instructions. JSON-boundary hardening
passed 86 related tests and review, but a **fresh post-fix Bayes narration still
failed unchanged strict preparation**. Its new rejected syntax is unknown. The
hardening therefore has **not** established reliable narration or a quality pass.
The sanitized [diagnostic](research/i8-2026-11-01/narration-format-diagnostic/README.md)
preserves that distinction; private captured model bodies are not published.

The three remaining topic attempts each completed six starts, with 14 wire
attempts/eight correlated busy replies. Their nine observed narration receipts
each matched its accepted journal script hash exactly, with one completion per
script, zero microphone calls and zero guard refusals. Observation added no
model calls. The final ledger contains 60 completion measurements, none
estimated; this is not a billable HTTP-call count. A further instrumented Bayes
attempt was prepared but **held before GO and never executed** after the quality
reviews returned; its observer remained empty and usage stayed unchanged.

Both fresh-context [independent reviews](research/i8-2026-11-01/teaching-reviews/README.md)
returned **qualityGatePass=false**. Bayes remains null/unrateable on all six
full-journey dimensions. Both reviewers identified the same precision problems:

- TCP's trace needs byte ranges and a clear distinction between a cumulative
  ACK that cannot advance and a repeated ACK sent for out-of-order data.
- The deeper photosynthesis explanation calls glucose the Calvin-cycle product
  rather than distinguishing exported triose phosphate from downstream sugars.
- The scalar-direction summary needs positive-scalar/nonzero-vector qualifications.
- Recursion need not combine results during unwinding in every recursive function.

The requested SQL example was correct. Both reviewers received the same
source-unit clarification: vectors/recursion/SQL have a separate Next unit
outside their narration target. They withdrew the corresponding omission
deductions and revised those continuity scores to 2 in separate addenda.
Original reviews remain unchanged; technical findings and other scores remain.
These are AI engineering content reviews, not a human learning-outcome study.

Quiet remains held until the six-topic evidence and two independent reviews meet
the approved factual/formula/source-grounding and 0/1/2 rubric criteria: every
dimension at 2 on at least five topics, with the sixth resolved explicitly.
Reliable strict narration and real typed-input audible-stop evidence
(**p95 ≤100 ms, maximum ≤250 ms**)
must not be inferred from fixtures. Interactive additionally requires the real
**100-interruption-per-browser S-VOICE matrix**, synchronized acoustic cutoff,
echo/silence/routing/stale-control and fallback evidence, and a proven integrated
capture mechanism. Gemini route smoke tests do not supply these gates.

The next work is to correct and re-evaluate teaching precision and Bayes
narration in a separately declared bounded experiment, then obtain the required
physical typed-input and S-VOICE evidence. The current failures cannot be
resolved by editing frozen answers, relaxing preparation or enabling modes.

## Durable evidence integrity

This report's local read-only audit verified exact stored bytes, without newline
normalization: **six summary sidecars, all 40 manifest-referenced case files and
both held-title case sidecars matched**. Source-stage labels remain intact. The
diagnostic digest below is the actual archived byte hash; the earlier pre-write
LF digest was an audit-metadata error, not a new model attempt or content repair.
Private diagnostic receipt/script references were not opened.

| Summary | Verified SHA-256 |
| --- | --- |
| [Foreground, 17 cases](research/i8-2026-11-01/foreground/summary.json) | `58854e3168d776662c91d10c8fb937587a4a83eb1e8b3dc6df94340d3d786d30` |
| [Layouts, 16 cases](research/i8-2026-11-01/layouts/summary.json) | `67c3ae6580822def4f938f12744c048b0e9e21a7a24369f699b12f11e31ea177` |
| [Popup Escape, 3 cases](research/i8-2026-11-01/popup-escape/summary.json) | `c68d9cd13a9469525fae594beb790e51cfcb27aa5ced84132648ff008d95226e` |
| [Earlier F19, 2 cases](research/i8-2026-11-01/f19/summary.json) | `ef5c44b2b37e35b410d420b22338e82711725dbe21eb7f3780475c324cadaf45` |
| [Held-title F19, 2 cases](research/i8-2026-11-01/f19-held-title/summary.json) | `1641f181ae9fcd349bc0af71b82c0e7daea9537d32687db3d654a50b0c79fdc6` |
| [Sanitized format diagnostic](research/i8-2026-11-01/narration-format-diagnostic/summary.json) | `c1be3da6e8780c19e662bad817bd342a1432a35237d250659e9ee90ef2a2f67f` |

The [independent-review archive](research/i8-2026-11-01/teaching-reviews/summary.json)
also verifies nine exact copied review/clarification files; summary SHA-256
`4270cf0fda45279422a79c2a0cec9f971915a023a8c98b023d36aea6138c31cc`.
No commit, merge, push, deployment or production feature activation occurred.
The verified owned loopback evaluation servers on ports 8011 and 3011 were
stopped after closeout. Branch/HEAD remain `explainer` /
`bcb8d7236da64d21aa65c1e60f6b303a1ec68913`; the authorized test key remains in
the ignored `.env` file and is omitted from the evidence.
