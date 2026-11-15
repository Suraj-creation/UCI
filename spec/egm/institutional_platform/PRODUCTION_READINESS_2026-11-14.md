# Cohort Azure tutor: readiness assessment and test evidence

## Verdict

The adult, text-only local-demo onboarding and cohort-chat flow works through
the UI with the existing Azure OpenAI gpt-4.1-mini deployment. This is not a
production launch approval. Concrete accounting, embedding and operational
gates below remain open; the localhost mode discloses unverified metadata.

Validation continued into 2026-11-15 (Asia/Calcutta); the filename records the
task's starting date.

## Completed checks

- Full institution, missing-context and import/access-policy suites: 318 passed.
- Full institution browser project: 40 passed, including launch and learner races.
- Azure adapter tests: 37 passed; related model/KB configuration/import tests: 46 passed.
- Focused quota/preparation/stream/disconnect regressions: 21 passed (overlapping
  the broader suites, not additional independent totals).
- Real header regression reproduced gzip buffering before the fix and passed
  with no-transform. Paced diagnosis made no Azure calls.
- TypeScript, scoped ESLint, Ruff, architecture, five import contracts and
  five-language translation checks passed.
- Optimized production build passed: compilation, TypeScript, 57 static pages,
  dynamic institution routes and standalone packaging. Packaged standalone
  smoke passed login, anonymous institutional auth gate, API proxy health and
  public assets, on an isolated temporary port.
- The build used `.next-production-readiness-20261115`, preserving the live dev
  output. 3,834 text/code artifacts were checked for the actual Azure credential;
  none contained it. Generated config inputs were restored by the build wrapper.

## Implemented and exercised

| Area | Evidence |
| --- | --- |
| Azure routing | Isolated application provider factory receives the pinned model, server credential reference, API format/version, timeout and output cap. No personal model resolver or personal user scope is installed. |
| Real provider behavior | Synthetic streaming and strict JSON evaluation both succeeded against Azure. SDK-level mocked HTTP tests cover the actual Responses surface and Azure's JSON-input directive requirement. |
| Owner workflow | UI creates institution details, programme, sessions and cohort; preview rolls back; human explicitly submits, approves and applies; launch declarations and route/quotas approval are explicit. |
| Activation | Published configuration, actual template requirements, valid route-bound approval and quotas gate activation. Learners cannot approve routes or activate cohorts. |
| Model changes | Approval stores a fingerprint of route metadata. Changing model/provider/API settings/price/reference requires fresh approval; a free-text readiness value cannot bypass it. |
| Student workflow | UI previews/commits an adult student roster; real local worker writes the invitation; student accepts, chooses a password, signs in and enters a released session. |
| Real cohort reply | Browser received terminal SSE done with a genuine Azure reply, then reloaded history. PostgreSQL stored the completed turn, student/context-bound messages and one route-attributed usage row. |
| Isolation | A stolen student context is refused to the owner; the owner's own context cannot read an unshared student conversation. Cross-context share/unshare calls return404 even for the same Person. |
| UI streaming | History/share controls coordinate with streaming/loading; route/person/run/node generations reject stale results; deltas target their own reply identifier. |
| Concurrent admission | Check and increment are one ledger critical section. Deterministic simultaneous-admission regression permits one caller at cap1. |
| Preparation failures | User-message/preparation failures terminalize the turn; an already-running conversation returns safe409 rather than an unhandled error. |
| Disconnects | ASGI2.0/2.4 tests cover disconnect before headers, after a delta and while awaiting a blocked provider chunk. Producer closure and cancellation finalization are explicit and bounded. |
| Partial failures | Missing final usage receipts receive conservative UTF-8 prompt/output-cap accounting; completed receipts are counted once. Provider exceptions expose generic messages. |
| Cold workers | Importing the real provider stack after fail-closed is enabled does not install an identity or touch administrator paths. Scoped getters still refuse missing identity. |
| Process topology | Real-app startup refuses configured API worker counts above1 while quota state remains process-local. |

The first isolated full-stack run used a test-only browser API bridge that
buffered SSE. It established the real backend terminal events, UI parsing and
persistence, not browser-visible incremental transport/backpressure timing.
The subsequent direct-network run below closes that incremental-delivery gap;
no model response was mocked in either real-provider run.

## Direct Next-proxy streaming result

A copied frontend and isolated real API/database/worker exercised the same UI
without Playwright request interception. A copied Turbopack routing-cache issue
required a bounded fallback to Webpack in that test frontend only; original
source/configuration/generated files and the main demo were unchanged.

The direct run exposed real gzip buffering: `no-store` alone delivered session,
all deltas and done together in one chunk at6908.1ms. A paced synthetic endpoint
reproduced it without Azure calls. `no-store, no-transform` disabled compression
and delivered four paced chunks through Next. The actual tutor response now
uses this header, with an HTTP regression that failed before the change.

One final tiny real Azure call then passed through the actual Next proxy:

- Headers437.20ms; session438.10ms; first delta6506.40ms; done6790.90ms.
- Six decoded network chunks; no Content-Encoding header; no interception/stubs.
- Completed turn and exact receipt:113 prompt +5 completion =118 tokens,
  USD0.000053 **reference** estimated cost, demo-azure-chat/gpt-4.1-mini.
- History reload, owner stolen-context403/own-context404, safe provider audit and
  final health/fallback0 all passed. The fixture has two usage rows: buffered
  before-fix call and incremental after-fix call. No silent retry was substituted.
- Original copied-config source hashes and credential safety were checked.

Before/after timing, paced-probe, database and screenshot evidence is retained
under `.tmp/cohort-e2e/direct/`. These are single synthetic-call measurements,
not production latency or capacity guarantees.

## Real isolated run

- Azure model: `gpt-4.1-mini`, route `demo-azure-chat`.
- Exactly one real chat usage row:116 prompt +5 completion =121 tokens.
- Reference estimated cost:USD0.000054. This is not an Azure invoice.
- Outbound test-only audit: personal user absent, institutional context present;
  no student name/email, credentials, invitation token, personal context or
  personal model options in the prompt; explicit terminal stop observed.
- History survived reload; final institution health was HTTP200 with zero
  context fallbacks. Initial401/404 auth/profile probes were expected; deliberate
  cross-person access tests produced403/404.
- Only synthetic data was used. The uniquely named scratch database, API and
  local worker were removed after artifacts were inspected. Main demo records
  were not replaced by test curriculum/student records.

Artifacts remain outside Git in `.tmp/cohort-e2e/` beside this checkout:
`browser-summary.json`, `database-summary.json`, `provider-audit.json`,
`artifact-safety.json` and four screenshots. These contain safe evidence, not
provider keys or invitation tokens.

## Production blockers and release conditions

1. **Durable receipt reconciliation.** A failed usage write pauses the process
   and a later unrelated successful write no longer clears that pause. However,
   the missing-receipt marker is in memory. Crash/restart cannot reconstruct an
   unpersisted receipt. Add a durable pre-call journal/reservation and operator
   reconciliation; restarting is not safe reconciliation.
2. **Hard budget reservations.** Token/cost thresholds are checked before calls
   and usage is charged afterwards. Bounded in-flight calls can overshoot those
   thresholds. Reserve prompt/output budget atomically before sending requests,
   then settle actual receipts, before claiming hard financial/token ceilings.
3. **Approved embedding execution.** KB ingestion/retrieval currently checks for
   an embedding route but enters generic engine configuration. Explicitly bind
   its model, credential and endpoint to the approved route and add mismatch
   tests before enabling institutional KB grounding in production. The verified
   demo is text-only; no embedding route or KB grounding was fabricated.
4. **Shared coordination.** Keep one API process/replica for this pilot. API and
   evaluation workers do not have a distributed ledger/reservation lock. Prove
   shared limits before replicas or parallel model-evaluation workers are used.
5. **Provider/data approval.** Verify the actual Azure resource region, retention,
   processing agreement and deployment-specific prices. Local-demo metadata
   explicitly says unverified region/retention; it is not a compliance claim.
6. **Operations.** Real email/SES delivery, HTTPS/security headers/CSP, backup
   restore/RPO/RTO drills, secrets rotation, monitoring and cohort-sized load/
   outage tests require the deployment environment. They were not certified by
   these local tests. Windows symlink-only tests may be skipped by the host.

The inspected local HTTP login response had no CSP, X-Frame-Options,
X-Content-Type-Options, Referrer-Policy or HSTS headers. A production TLS/proxy
configuration and a nonce-compatible application CSP must be demonstrated;
the localhost development response is not evidence of those protections.

Personal-space model grants are a separate policy from institutional tutor
routes and quotas; the cohort results do not certify personal-space spending
limits or arbitrary personal tools.

Application `tutor_ready` and cohort activation are configuration gates, not
certification of the unresolved production conditions above. In particular,
do not enable institutional KB grounding in production while the approved
embedding-execution blocker remains open.

## Pricing/reference sources

The demo uses explicitly labelled reference estimates from the
[OpenAI GPT-4.1 mini model page](https://developers.openai.com/api/docs/models/gpt-4.1-mini).
[OpenAI pricing](https://developers.openai.com/api/docs/pricing) notes that Azure
models are billed through Azure. The provider request surface is documented in
[Microsoft's Azure OpenAI chat reference](https://learn.microsoft.com/en-us/rest/api/aifoundry/azureopenai/chat).
Actual Azure contract/rate/retention verification is still required.
