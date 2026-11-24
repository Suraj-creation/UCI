# Selected source study for the local concept

Date: 2026-11-03. UCI baseline: `163b9d2df699a03f88bccab3158966e92e6aea3a` on `work`. Observations below are bounded static reads. Proposed requirements are distinguished from behavior that exists. [The evidence manifest](evidence_manifest.json) records local hashes and upstream blob identities.

## Local implementation seams

| Source and read scope | Observed behavior | Consequence for the concept |
| --- | --- | --- |
| [Application service](../../../deeptutor/app/service.py), `start_turn`, lines 112-180 | Resolves workspace before stores/runtime; submission reservation depends on optional store methods; prior nonterminal submission can be returned | Reuse scope/admission seams, but specify responsibility-level idempotency and backend capability explicitly |
| [Worker-loss recovery](../../../deeptutor/runtime/coordination/recovery.py), lines 25-104 | Publishes worker-loss error and done events, appends events and transitions an active turn to failed with a retry message | Recoverable turn history is not automatic continuation of an accepted multi-attempt outcome |
| [MCP adapter/manager](../../../deeptutor/services/mcp/manager.py), lines 153-173, 423-479, 545-573; [tool result](../../../deeptutor/core/tool_protocol.py), lines 166-204 | Wraps text in a result with default success true; some transport failures receive another call; `_call_once` joins content without carrying `isError` | Preserve transport, tool and effect outcome separately; qualify mutation and retry before using this path for autonomous effects |
| [Partner fallback](../../../deeptutor/services/partners/runtime.py), lines 378-479 | Empty primary answer plus errors and configured backup causes another execution; local event/attachment result variables are assigned the backup result | Preserve both attempts and reconcile effects before responsibility retry/fallback. This is a return-path observation, not proof every other trace copy is destroyed |
| [Memory lock](../../../deeptutor/services/memory/store.py), lines 310-325 | Lookup creates an `asyncio.Lock` in the store's process-local mapping | Adding background processes needs a cross-process write discipline; this lock alone is insufficient |
| [Subagent interface](../../../deeptutor/services/subagent/base.py), `consult`; [value types](../../../deeptutor/services/subagent/types.py), `ConsultResult`; [configuration](../../../deeptutor/services/subagent/config.py), selected permission/timeout fields | Consult takes a backend session and returns session/success/error/event count; permission knobs differ by backend | Backend continuity is reusable, but is not a responsibility, effect-reconciliation or uniform isolation contract. Configuration flags require actual enforcement qualification |
| [Sandbox selection](../../../deeptutor/services/sandbox/config.py), lines 1-100 | Chooses sidecar, functional Linux bwrap candidate, opt-in restricted subprocess, or no backend; health/isolation qualifications are separate | Native shell presence or configuration shape cannot pass the actual computer/isolation requirement |

The five narrow safety-seam files and ToolResult observations align with the earlier handoff's source inventory. This pass reads selected implementations, not every provider or runtime branch. No runtime failure or fix is asserted.

## Existing contracts used for integration mapping

The [architecture blueprint](../../README.md), [verification report](../../VERIFICATION_REPORT.md) and [drift report](../../DRIFT_REPORT.md) distinguish source contracts from runtime acceptance. Their historical inventory counts are not new test counts.

Consult the [session store](../../backend/services/session-stores.md), [turn runtime](../../backend/services/session-turns.md) and [coordination](../../backend/runtime-coordination.md) contracts for existing ownership and store-specific behavior. The [Partners](../../backend/services/partners.md) and [cron](../../backend/services/cron.md) contracts identify direct-engine/background paths distinct from interactive admission. A new opt-in responsibility path must cover each supported entry explicitly; there is no blanket claim that a wrapper around the interactive service governs cron or IM.

[Subagent](../../backend/services/subagent.md), [memory](../../backend/services/memory.md), [storage](../../backend/services/storage.md), [multi-user](../../backend/multi-user.md), [Task Board](../../backend/api-task_board.md) and [mobile](../../web/mobile.md) contracts supply current seams and limits. These documents were inspected for the relevant interfaces and overview, not freshly audited in their entirety. The source mapping does not promise storage parity, hostile-tenant isolation, native mobile, or authenticated external-channel continuity.

## Pinned upstream observations

The handoff's three repository pins are retained deliberately for comparable evidence; they are not claimed to be latest heads. GitHub connector file reads supplied exact UTF-8 content and blob IDs. Ordinary Git fetch in scratch timed out; no clone/import success is claimed. Initial web fetch could not retrieve the pinned pages; the connected GitHub reader supplied the successful reads. No repository code, install/build script or provider service was executed.

### OpenDots: coworkers, background work and computer boundary

Pin: `3e10a7b5fb546aa760111fffba492c0fec1628a7`.

The [runner](https://github.com/CopilotKit/OpenDots/blob/3e10a7b5fb546aa760111fffba492c0fec1628a7/src/server/runner.ts) has a background tick, store claim, ownership polling and timeout. Stop records interruption for active claims; finish/fail goes through the store. This is an observed execution pattern; store atomicity and provider effects are not established by reading this file.

The [computer service](https://github.com/CopilotKit/OpenDots/blob/3e10a7b5fb546aa760111fffba492c0fec1628a7/src/server/computer-service.ts) derives a per-Dot token, checks configured permissions and pause state, validates returned computer identity/endpoints, tracks action receipts and implements takeover calls. Long action dispatch polls permission state and propagates cancellation. Its audit wrapper marks exceptions failed; a network exception alone does not establish that a remote effect never occurred. UCI would still need explicit uncertain-effect semantics and authenticated account/workspace mapping.

The [computer Compose file](https://github.com/CopilotKit/OpenDots/blob/3e10a7b5fb546aa760111fffba492c0fec1628a7/compose.computers.yml) pins OpenBot build contexts to `b6932d31a8d6e7896c15139dfc27a6c6911deb27`. The [supervisor Dockerfile](https://github.com/CopilotKit/OpenDots/blob/3e10a7b5fb546aa760111fffba492c0fec1628a7/deployment/computers/supervisor.Dockerfile) copies that context and runs a hardening patch. The [bundling note](https://github.com/CopilotKit/OpenDots/blob/3e10a7b5fb546aa760111fffba492c0fec1628a7/deployment/computers/README.md) explains the intended credential separation. These reads establish packaging intent and the local adapter, not a built image, sandbox guarantee or full audit of that OpenBot revision.

### OpenMuse: outcome tasks, leases and uncertain actions

Pin: `a4944f4c471d3dc93b8bfc060b5da309b5216ab2`.

The [task worker](https://github.com/CopilotKit/openmuse/blob/a4944f4c471d3dc93b8bfc060b5da309b5216ab2/apps/server/src/engine/worker.ts) uses lease IDs, conditional claims/checkpoints, renewal and attempt/run records. It handles queued/scheduled/expired-running/waiting-approval tasks, limits in-flight work, and treats lost authority differently from execution errors. These are useful reference mechanisms, not proof its arbitrary handlers reconcile external actions.

The [store](https://github.com/CopilotKit/openmuse/blob/a4944f4c471d3dc93b8bfc060b5da309b5216ab2/apps/server/src/db.ts) implements owner/kind/id keys and conditional updates, supports Postgres or PGlite, and contains `recoverInterruptedActions`, which changes executing actions to an unknown outcome. A method's presence does not establish every boot path invokes it, nor atomic multi-record transitions.

The [authentication implementation](https://github.com/CopilotKit/openmuse/blob/a4944f4c471d3dc93b8bfc060b5da309b5216ab2/apps/server/src/auth.ts) issues sessions for `local-user` after the configured live access-key check and signs artifact links. That concrete mode does not supply UCI's distinct multi-user accounts. Reusing this whole server requires identity and storage integration, rather than passing a UCI user ID into a single-owner deployment.

### OpenDuet and its bundled OpenBot: review and proactivity

Pin: `f52288fff5ccdbd3de428d573d9f026fce5ff480`. At that commit, `openbot/` is an ordinary tracked tree with identity `6e3a5bf69501e854413d3fd7ed9eb66c264d87f4`, not a submodule commit. No separate upstream commit is inferred from this tree ID, and it is not assumed equivalent to the OpenDots OpenBot pin.

The [approval types](https://github.com/CopilotKit/OpenDuet/blob/f52288fff5ccdbd3de428d573d9f026fce5ff480/openbot/server/src/approvals/types.ts) include action/account/target data, canonical digest construction, continuation validation and decisions including handled-by-human. The [executor](https://github.com/CopilotKit/OpenDuet/blob/f52288fff5ccdbd3de428d573d9f026fce5ff480/openbot/server/src/approvals/execute.ts) resolves the source conversation and current tool availability on re-entry, distinguishes computer/host/coordination/connector paths, and resolves the credential actor. These reads are not a whole-system audit of policy, consumption, expiry, unknown-effect handling or multi-user enforcement.

The [routine runner](https://github.com/CopilotKit/OpenDuet/blob/f52288fff5ccdbd3de428d573d9f026fce5ff480/openbot/server/src/routines/runner.ts) separates retries of one occurrence from consecutive failed occurrences, checks routine/Bot pause and channel availability, records waiting/failed/succeeded outcomes, and limits repeated failure notifications with a disable threshold. The [granted-tool type](https://github.com/CopilotKit/OpenDuet/blob/f52288fff5ccdbd3de428d573d9f026fce5ff480/openbot/toolkit/src/granted-tool.ts) carries both model-facing name and grant reference. Neither type metadata nor the selected runner proves that all grants are enforced or notifications are globally exactly-once.

## What remains to qualify

Full adapter protocols, service terms, actual pricing, licensing scope, account grants, storage transactions, external-effect idempotency windows, computer isolation, performance, backup/restore, deletion and end-user usefulness remain open. No hosted service recommendation is made from these reads. The [common acceptance plan](acceptance_plan.md) and [traceability](requirements_traceability.md) define what evidence is still required. Research here advances the concept without importing unavailable historical artifacts or treating a README as a compatibility certificate.
