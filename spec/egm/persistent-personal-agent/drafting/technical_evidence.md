# Q1-Q3 Technical Plan: evidence, decisions and validation scope

Date: 2026-11-03 (Asia/Calcutta). Repository inspection HEAD: `4c1365183339dc8c0ceaa8434ab239abeb613d90`, branch `work`. [Technical Plan](../../design_draft.md#technical-plan-architecture) and [verification record](technical_validation.json).

## Owner authorization, organization and frozen approval

The owner approved Overview & Goals at `4c1365183` and authorized the Technical Plan only. The full original body beginning at `## Overview`, including the original open-question register and provenance line, is preserved byte-for-byte. Its SHA256 is `d734d3e838cf7426e2070717596c5f8ce6cdeca19c921c1547ff1e5fef39bf63`. The concept at `5f8616af0faa0cd411be270742f2790b50ab01e6`, SHA256 `44ade9029745456288caf520554370363ed189086795a773eb6867589cf303db`, also remains unchanged.

A bounded `git grep` at the approved Overview commit found no Q1/Q2/Q3 labels in `design_draft.md` or the personal-agent packet. This is not a search of unavailable cloud history. The owner then explicitly supplied the current organization: **Q1 — Responsibility, Canonical Data and Ownership; Q2 — Bounded Execution and Architectural Alternatives; Q3 — Recovery, Security and End-to-End Assurance**. These are current connected drafting questions, not reconstructed historical architecture decisions or separate subsystem proposals.

The installed `egm-draft` Step 3 requires architecture, component/data-flow and interface/change descriptions plus a section approval gate. Its owner-decides-architecture rule remains in force: multiple defensible choices are presented without a rank/default/winner. The new section proposes common contracts and an open decision register; architecture selection, the separate Alternatives Considered section, Detailed Implementation and finalization remain later gated work. No implementation or deployment is authorized.

## Source inspection method

Two fresh-context native source-inspection tasks examined distinct, read-only areas: state/data/recovery and execution/grants/integration. They were source investigators, not Goldfish reviewers or owner-approval delegates. The coordinator synthesized their observations with its own selected reads and pinned upstream inspection. [State inspection](source_inspections/state_inspection.md) and [execution inspection](source_inspections/execution_inspection.md) preserve their reports; exact file hashes and read scopes are in verification. Neither task ran application code or qualification tests, and their reports do not approve the draft.

**E** below denotes bounded source observation. **P** denotes a proposed interpretation or required extension. Existing contract documents remain historical descriptions; source/configuration presence alone does not prove deployed isolation, persistence, protocol compatibility or successful provider effects. No secret/runtime-data files were read.

## E1: canonical data and store boundaries

- **E:** [Application service](../../../../deeptutor/app/service.py), `_submission_digest` and `start_turn` at lines 22-31 and 112-200, resolves scope and optionally uses submission reservation. Preferences/dependencies are updated after runtime admission. This is not one responsibility-plus-outbox transaction.
- **E:** [Session protocol](../../../../deeptutor/services/session/protocol.py), lines 85-127 and 149-258, exposes turn/message/event operations with optional expected status/fence, not an expected record-version command contract, resource allowance ledger or exact-action/effect/outbox transaction.
- **E:** [SQLite store](../../../../deeptutor/services/session/sqlite_store.py), submission reservation at 1184-1235, turn admission at 1459-1586, transition at 1688-1759 and events at 1761-1877, uses concrete transactions. Its incremented state counter is not an expected-version parameter, and a saved turn token is not a current coordinator lookup. Existing uniqueness/reservation is reusable machinery with narrower semantics.
- **E:** [PocketBase store](../../../../deeptutor/services/session/pocketbase_store.py), 1250-1327, 1450-1504 and 1650-1772, performs client read/check/update and individual event operations. These calls do not express a server-side encompassing conditional transaction. Deployed hooks/schema constraints were not inspected; no universal claim of server incapability is made.
- **P:** Qualify the selected responsibility commit boundary and explicit store-capability support instead of claiming conversation backend parity. Keep canonical placement an owner decision. These reads support the three unranked Q1 store options, not adoption of a database.

## E2: coordination, recovery and observation

- **E:** [Coordinator protocol](../../../../deeptutor/runtime/coordination/protocol.py), 10-71, separates lease and event/command operations. Event publication takes no lease/fence parameter. [Memory coordinator](../../../../deeptutor/runtime/coordination/memory.py), selected lease/index/health paths, is process-local. [Redis coordinator](../../../../deeptutor/runtime/coordination/redis.py), 16-122, 218-260 and 278-411, uses Redis lease scripts/fence keys; expired-ID scanning also uses the caller's clock. Persistence/failover/counter restoration was not qualified.
- **E:** [Request preparation](../../../../deeptutor/services/session/turns/request_preparer.py), 733-795 and 880-929, acquires coordination, writes a turn, publishes and creates an asynchronous execution task in distinct steps. It is not a single durable-dispatch commit.
- **E:** [Recovery](../../../../deeptutor/runtime/coordination/recovery.py), 25-101, discovers expired coordinator IDs and fails the lost-worker turn. The application reaper at [service.py](../../../../deeptutor/app/service.py), 458-569, uses a different operation order. Coordinator loss can remove discovery information without erasing durable rows; responsibility recovery therefore needs canonical durable discovery and explicit reconciliation.
- **E:** [Active lifecycle](../../../../deeptutor/services/session/turns/lifecycle.py), 228-303 and 655-795, renews/cancels cooperatively and publishes before durable event batching. [Terminal executor](../../../../deeptutor/services/session/turns/executor.py), 1204-1221 and selected cancellation paths, uses separate flush/status/DONE operations. A bounded investigator search under app/runtime/session found no instantiation of the separately defined [TurnEventJournal](../../../../deeptutor/runtime/coordination/journal.py) helper. This is a bounded call-site observation, not a repository-wide absence proof.
- **P:** Distinguish provisional activity, committed checkpoints, canonical state and effect receipts. Turn-level cancellation ACK/replay and health do not certify parent completion or useful progress. A responsibility protocol must qualify clock/expiry, restored epochs and the enforcing handoff separately.

## E3: execution grants and specialist boundaries

- **E:** [Scoped registry](../../../../deeptutor/runtime/registry/scoped_registry.py), 137-162, enforces a captured allowlist for overlay/deferred provider tools. [Provider view](../../../../deeptutor/runtime/providers/view.py), 134-187, supplies scoped overlays. This is actual execution enforcement, not merely prompt filtering, but it does not query live parent control/fence/allowance on every effect.
- **E:** [Tool composition](../../../../deeptutor/agents/_shared/tool_composition.py), selected 73-81 and 146-277, has mandatory/capability/forced tool paths distinct from optional selections. Restricting the optional tool list alone cannot implement every assignment's effective envelope. The actual common dispatcher is [runtime/agentic/tool_dispatch.py](../../../../deeptutor/runtime/agentic/tool_dispatch.py).
- **E:** [Subagent interface](../../../../deeptutor/services/subagent/base.py), `consult`; [value types](../../../../deeptutor/services/subagent/types.py), `ConsultResult`; [configuration](../../../../deeptutor/services/subagent/config.py), 38-83 and 142-168; and [Codex adapter](../../../../deeptutor/services/subagent/codex.py), 81-120, expose useful backend/session surfaces and broad headless permission/argument choices. [Process invocation](../../../../deeptutor/services/subagent/process.py), 62-83 and 116-149, inherits process environment and terminates its immediate child on cleanup. Configuration and a local working directory are not inherited resource/account/effect authority.
- **E:** [Subagent router](../../../../deeptutor/api/routers/subagents.py), selected direct consult path, is another callable ingress. [Partner consultation](../../../../deeptutor/services/subagent/partner.py) checks current use permission for its own operation. Neither is automatically a qualified long-lived autonomous mutation path. Human consultation behavior is not classified as unauthorized by this inspection.
- **P:** Preserve existing scoping and human paths, while adding a qualified responsibility-specific request/envelope/receipt and mandatory current-authority dispatch. Do not make a denied operation retry with a more privileged runner. No blanket claim that existing UCI lacks permissions is justified.

## E4: sandbox, background work and control

- **E:** [Sandbox service](../../../../deeptutor/services/sandbox/service.py), 108-129, attempts a live exec grant check but logs and continues on lookup exception. [Quota](../../../../deeptutor/services/sandbox/quota.py) provides local user concurrency/rate guards; [backends](../../../../deeptutor/services/sandbox/backends.py) and [runner](../../../../deeptutor/services/sandbox/runner/server.py) enforce different timeout/resource boundaries. Declared limits need actual backend-specific qualification. This was not an exploit or resource-limit test.
- **E:** [MCP manager](../../../../deeptutor/services/mcp/manager.py), 153-173, 423-479 and 545-573, maps result content to strings and retries selected transport failures. It also checks current connection/tool/private-origin configuration. Error text, timeout or local call cancellation is not confirmed no-effect.
- **E:** [Partner runner](../../../../deeptutor/services/partners/runtime.py), primary/backup branch at 378-418, assigns returned local result/trace variables to the backup result. This does not prove every other copy of the primary trace is lost. [Cron service](../../../../deeptutor/services/cron/service.py), selected 40-115, 232-318 and 367-400, schedules owner work and records bounded history after callback execution. [Cron executor](../../../../deeptutor/services/cron/executor.py), 77-195, uses Partner or direct engine/SQLite paths. Existing recursion/owner/streamed-delivery guards are useful, not crash-atomic occurrence/attempt/delivery ownership.
- **P:** Extend/qualify effect certainty, attempts, parent allowances and opportunity/delivery identities. Scheduled, event-driven and contextual responsibility admission must be explicit. Cancellation/teardown cannot imply remote rollback or confirmed no-effect.

## E5: artifacts, memory and manual planning

- **E:** [ContentWorkspaceService.publish](../../../../deeptutor/services/workspace/service.py), 616-689, hashes/fsyncs copied blob bytes, uses stable workspace/path/content item identity and writes a manifest. [Workspace item fields](../../../../deeptutor/services/workspace/models.py) distinguish presentation/content and data workspace identity. This is an artifact reuse seam worth qualifying before selecting new storage.
- **E:** [Attachment store](../../../../deeptutor/services/storage/attachment_store.py), selected protocol/put/write paths, has session-scoped publication/deletion semantics distinct from immutable presentations. [Output serving](../../../../deeptutor/api/routers/outputs.py), 21-39 and 77-88, resolves authenticated scoped paths; a path URL is not by itself the version checked by a verifier. Broader serving/preview/isolation is not certified by these reads.
- **E:** [Memory store](../../../../deeptutor/services/memory/store.py), selected read/write and 319-325, uses process-local locks and file publication. [Task Board](../../../../deeptutor/services/task_board.py) is a single file implementing independent manual card/link state, not an outcome verifier. Memory correction and board projections need explicit lifecycle/authority mappings.
- **P:** Add responsibility correlation, version-bound assurance, provenance, delivery and retention/restore contracts around eligible existing artifact/memory/manual surfaces. Do not create a new blob store or promote memory/cards to canonical responsibility merely for convenience.

## E6: interfaces and scoped result access

- **E:** [WebSocket router](../../../../deeptutor/api/routers/unified_ws.py), selected ACK/subscription/replay/cancel/reply branches, addresses turns and defined commands. [Command parser](../../../../web/contracts/parse/turn-command.ts), selected builders, and [event parser](../../../../web/contracts/parse/turn-event.ts), selected version/ACK/envelope checks, recognize defined wire shapes. Existing transport continuity does not establish parent action/scope-version commands.
- **E:** The execution investigator also inspected the active turn transport client and generated types: stable command IDs, ACK matching, pending commands, duplicate suppression and sequence-gap probes are reusable. Its report lists exact scopes. Those mechanisms still address turn identity, not the proposed parent lifecycle.
- **P:** Add a qualified versioned responsibility mapping or a separate linked API, retaining existing clients. Scope each view/command and expose committed versions plus freshness. Preserve desktop/phone continuity without claiming native mobile or automatic third-party channel compatibility.

## Upstream evidence and version boundaries

The prior [source study](../source_study.md) and its exact pins are preserved. New selected primary reads deepen that evidence; they are not latest-head, build, deployment, service-terms or runtime qualification claims.

| Reference | New observation and limits |
| --- | --- |
| [OpenMuse bootstrap](https://github.com/CopilotKit/openmuse/blob/a4944f4c471d3dc93b8bfc060b5da309b5216ab2/apps/server/src/index.ts) | Calls `recoverInterruptedActions` before app/optional worker startup. This resolves the earlier study's limited question about this entrypoint invoking the method; it does not qualify all effects or entrypoints |
| [OpenDuet work queue](https://github.com/CopilotKit/OpenDuet/blob/f52288fff5ccdbd3de428d573d9f026fce5ff480/openbot/server/src/work/queue.ts) | Selected offer/claim/renew/finish paths use SQL transactions, database-time lease guards and retained finished keys. Work kind/key/worker ownership are not automatically UCI tenant/parent/effect authority |
| [OpenDuet approval service](https://github.com/CopilotKit/OpenDuet/blob/f52288fff5ccdbd3de428d573d9f026fce5ff480/openbot/server/src/approvals/service.ts) | Selected resume code validates current action/digest, consumes approval and records consumed-without-result as unknown; full policy/store/provider behavior remains unqualified |
| [OpenDuet toolkit ports](https://github.com/CopilotKit/OpenDuet/blob/f52288fff5ccdbd3de428d573d9f026fce5ff480/openbot/toolkit/src/ports.ts) and [headless tools](https://github.com/CopilotKit/OpenDuet/blob/f52288fff5ccdbd3de428d573d9f026fce5ff480/openbot/toolkit/src/headless-tools.ts) | Expose admission/thread locks and waiting/continuation behavior. Selected middleware notes that AG-UI result encoding does not itself carry the same error field; adapter mappings must retain domain/effect semantics |
| [Bundled computer barrier](https://github.com/CopilotKit/OpenDuet/blob/f52288fff5ccdbd3de428d573d9f026fce5ff480/openbot/agent-computer/src/action-barrier.ts) and [authorization](https://github.com/CopilotKit/OpenDuet/blob/f52288fff5ccdbd3de428d573d9f026fce5ff480/openbot/agent-computer/src/authorisation.ts) | In-process admission/drain and token/action/takeover classification are useful control mechanisms, but these functions do not accept a UCI parent epoch/envelope. A complete integration must mediate the actual direct paths |
| [OpenBot pinned barrier](https://github.com/CopilotKit/OpenBot/blob/b6932d31a8d6e7896c15139dfc27a6c6911deb27/agent-computer/src/action-barrier.ts) and [authorization](https://github.com/CopilotKit/OpenBot/blob/b6932d31a8d6e7896c15139dfc27a6c6911deb27/agent-computer/src/authorisation.ts) | This standalone pin is the build source recorded by OpenDots. The selected barrier blob matches the bundled barrier, while authorization blobs differ. Equality of one helper is not equality/compatibility of the distributions; the differing action lists are not by themselves a demonstrated vulnerability |

OpenDots remains a distinct coworker/computer-adapter reference at `3e10a7b5fb546aa760111fffba492c0fec1628a7`; its previously read computer-service identity/permission/takeover logic is retained. OpenMuse remains an outcome/task reference at `a4944f4c471d3dc93b8bfc060b5da309b5216ab2`. OpenDuet and its ordinary bundled OpenBot tree remain a governed-proactivity/platform reference at `f52288fff5ccdbd3de428d573d9f026fce5ff480`. Standalone OpenBot `b6932d31a8d6e7896c15139dfc27a6c6911deb27` is inspected only for the selected computer helpers. No platform is selected by this evidence.

## Bounded design validation

A standard-library scratch analysis enumerated four serial placements of cancellation relative to `read authority -> handoff -> remote apply` for one worker. It performed no UCI import, network call, model/provider execution or production write.

| Variant / observed trace | Finding | What it does not prove |
| --- | --- | --- |
| Cached read, then cancel, then handoff/apply | One stale-new-handoff counterexample among the four placements; a fresh action has no duplicate-idempotency receipt to suppress it | That any specific deployed provider follows this exact abstract model |
| Current-authority handoff serialized against cancel | No stale-new-handoff counterexample in these four traces under the stated atomic-boundary assumption | That existing UCI/adapters implement that boundary, or all multi-worker/network/clock cases are covered |
| Valid handoff, then cancel, then remote apply | One allowed late completion in the guarded variant | Immediate remote stop, rollback or universal exactly-once behavior |

The testable design requirement is to enforce current authority at an actual non-bypassable handoff, while retaining uncertainty after legitimate handoff. A permission row, cached permit or advertised cancellation API alone is not proof. [Technical verification](technical_validation.json) retains the exact analysis output, script hash and limits. These are finite design traces, not application tests, a full formal proof, an independent Goldfish review or acceptance evidence for A-G.

## Remaining decisions, evidence and next gate

| Historical obligation | Technical Plan coverage and evidence still required | Closure state |
| --- | --- | --- |
| GF-01 | Q2 common alternative comparison and Q3 separate A-G journeys; U2 cannot stand in for the whole platform | Open; no runtime or independent closure |
| GF-02 | Q1 explicit admission/data authority and Q2/Q3 manual-card/interface mapping | Open |
| GF-03 | Q1 logical records/roles and Q2 replaceable adapters without one service per concept | Open |
| GF-04 | Q1 action/attempt ownership and Q2/Q3 error, handoff, retry/fallback and reconciliation | Open |
| GF-05 | Q1 trusted typed identity and Q2/Q3 capability enforcement, real isolation and adversarial qualification | Open |
| GF-06 | Q1 atomic reservations and Q2/Q3 whole-parent/unknown consumption, including monitoring and maintenance | Open |
| GF-07 | Q1 store qualification, command/commit boundaries and Q3 durable discovery/repair/restore | Open |
| GF-08 | Q1 memory ownership and Q2/Q3 audience, conflict, provenance/correction/deletion controls | Open |
| GF-09 | Q1 persistence ownership and Q2/Q3 placement, truthful availability, fencing and restore | Open |
| GF-10 | Q2 native/computer/platform comparison, precise upstream pins and Q3 common computer/recovery evidence | Open |
| GF-11 | Q1 canonical correlation/cursors and Q3 meaningful progress, uncertainty and operator evidence | Open |
| GF-12 | Q1 parent/control and Q2/Q3 assurance, delivery, partial/failure and human acceptance | Open |

The Q1 store options, three Q2 execution alternatives, worker placement, current-authority handoff, protocol, memory conflict/retention and Q3 operations/policy choices remain open. They have mechanisms, consequences and failure conditions in the draft rather than a default winner. The approved scope and all historical obligations are retained. Live pricing/terms, host durability, isolation, current service capabilities and source/deployment compatibility still require qualification at explicit versions; source presence is insufficient.

The next gate is owner review of the Q1-Q3 Technical Plan. The owner may approve the analysis/contracts for continued drafting or request revisions. That gate is not approval of a store/platform winner, the complete design, implementation readiness, A-G/GF closure, production changes or deployment.

## Checkpoint formatting and scope note

The verbatim state-inspection report contains seven standard Markdown two-space hard breaks. A strict staged Git whitespace check reported those lines; the shell continued and created the documentation checkpoint before that output was accounted for. The investigator report remains byte-identical. [Final checkpoint verification](technical_checkpoint_validation.json) records the seven exact exceptions, checks all author-owned artifacts and the other report strictly, and checks the preserved report for other whitespace errors. This is a formatting exception for recorded evidence, not an application-test result or a waiver of unexpected whitespace. The earlier technical validation remains the historical pre-staging investigation snapshot; the final checkpoint record carries current artifact hashes and final scope.
