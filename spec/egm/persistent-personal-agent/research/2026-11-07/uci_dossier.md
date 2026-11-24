# DeepTutor/UCI: source-backed AVEN integration dossier

Date: 2026-11-07. Target: `DeepTutor-work`, branch `work`, HEAD `410c82902c9a7fd5cb5b8da32de0bae2af4b6d51`. Scope: bounded static reverse engineering of current tracked source, with the existing package contracts read first. No application import, test, database, container, provider or UI session was run.

## Identity, method and evidence limits

The root [LICENSE](../../../../../LICENSE) declares Apache-2.0. [pyproject.toml](../../../../../pyproject.toml), lines 10-44, declares the Python package, Python `>=3.11,<3.15`, core dependencies and MCP range. Dependency declarations are not an installed-version inventory or transitive license review. No reference implementation is imported or adopted here.

Lean REA was applied by inventorying tracked source before targeted reads, copying 3,686 tracked source/config/test files into a new external temporary directory, searching that copy with `rg -uu`, and following entry points through storage, execution and recovery. `.env` names, runtime data and unrelated checkouts were excluded. The copy has a SHA256 manifest; only cited/read source ranges form semantic evidence. The [provenance record](provenance.md) gives the extraction location, identities and limitations. A copied file is not automatically an examined file.

**Seen** below means source or test text was read. **Inference** is explicitly identified. Tests present in source have not been executed. Existing reports remain historical, not refreshed test results.

## Actual execution and storage structure

```mermaid
flowchart TD
    UI[WebSocket / SDK / CLI] --> APP[TurnApplicationService]
    APP --> SCOPE[Trusted account and content workspace]
    SCOPE --> TURN[Turn runtime and selected conversation store]
    TURN --> COORD[Turn lease / commands / event coordination]
    TURN --> ENGINE[TurnEngine -> ChatOrchestrator]
    PARTNER[PartnerRunner / JSONL history] --> ENGINE
    CRON[Cron chat job / explicit SQLite] --> ENGINE
    ENGINE --> CAP[Capability and tool composition]
    CAP --> TOOLS[Scoped tools / MCP / subagent / sandbox]
    TOOLS --> OUTPUT[Workspace artifacts / memory / provider effects]
```

This describes current entry paths, not a new approved AVEN topology. `TurnEngine.execute` constructs the orchestrator and yields its events ([turn_engine.py](../../../../../deeptutor/runtime/turn_engine.py), lines 11-28). The direct Partner and cron paths are deliberately separate in the diagram. A wrapper around interactive admission would not govern every background call automatically.

## Source-backed integration map

| ID / existing component | Seen behavior and source range | AVEN requirement / exact gap | Disposition for further design |
| --- | --- | --- | --- |
| UCI-01 interactive admission | [service.py](../../../../../deeptutor/app/service.py), 113-172: resolves content workspace before store/runtime; submission deduplication is conditional on store methods; may return an existing nonfailed/noncancelled turn | D01/D08, CAP-01/09, LOCAL-W01/02: no complete parent/scope/reservation/projection bundle is established by this method | Adapt the authenticated facade and explicit opt-in adoption; keep ordinary chat semantics |
| UCI-02 SQLite transaction primitives | [sqlite_store.py](../../../../../deeptutor/services/session/sqlite_store.py), 1121-1139, 1184-1238, 1459-1563, 1688-1757: effective FK/busy settings in connection helper; submission reservation and active-turn creation are separate `BEGIN IMMEDIATE` operations; transition checks expected status and stored fence, then increments state version | D03/T1/T2, GF-07: separate methods are not one parent commit; expected status is not expected record-version validation; no AVEN ledger qualification follows | Reuse SQL/connection knowledge and selected tests, not conversation lifecycle or this store as the canonical ledger |
| UCI-03 account/workspace storage | [multi_user/paths.py](../../../../../deeptutor/multi_user/paths.py), 1-40; [workspace/context.py](../../../../../deeptutor/services/workspace/context.py), 20-45, 65-94, 105-160: account roots and content workspace scopes are distinct; explicit workspaces receive private feature/session paths while settings, runtime state and memory remain account-owned | D03/D10, F: putting parent and shared account counters in each existing workspace DB would split required cross-workspace atomic reservations | Resolve physical canonical transaction domain explicitly; do not inherit conversation partitioning silently |
| UCI-04 claim/start sequence | [request_preparer.py](../../../../../deeptutor/services/session/turns/request_preparer.py), 731-783, 902-911: acquire coordinator lease, then store `begin_turn`, then create execution/coordination tasks | D05/D07, B, GF-09: useful turn admission, not a durable multi-attempt parent claim/checkpoint contract; coordinator and store are separate operations | Adapt with exact command/attempt and interrupted-command dispositions |
| UCI-05 recovery | [recovery.py](../../../../../deeptutor/runtime/coordination/recovery.py), 25-104: discovers expired coordinator IDs, emits worker-loss events, appends available events and transitions turn to retryable failure | D02/D03/D07, B-LR03, GF-11: does not prove canonical discovery independent of coordinator indexes or autonomous continuation of a responsibility | Keep turn recovery; add a distinct parent recovery contract without interpreting turn failure as parent failure |
| UCI-06 scoped tool enforcement | [scoped_registry.py](../../../../../deeptutor/runtime/registry/scoped_registry.py), 1-24, 136-163: owner overlay avoids global provider collision; execution rejects disallowed deferred tools; built-ins have separate mount rules | D06, SEC-01, B-LR02: useful actual dispatch denial, but per-turn captured allowlist is narrower than current parent control/action/reservation validation at provider handoff | Preserve this protection; extend the responsibility path with non-bypassable current authority, including built-ins and alternate routes |
| UCI-07 MCP error/effect boundary | [manager.py](../../../../../deeptutor/services/mcp/manager.py), 423-479, 545-573: current connection tool/private-origin checks; one transient transport retry; returns joined content text rather than preserving native `isError` and effect certainty in this mapping | D06/T4, B/D, GF-04: timeout or transport retry cannot establish no effect; text is not an effect receipt | Adapt structured outcomes and mutation-specific retry/lookup policy before autonomous mutation |
| UCI-08 sandbox policy failure | [sandbox/service.py](../../../../../deeptutor/services/sandbox/service.py), 108-139: health gate, exec grant backstop and quota; policy-check exception logs and continues before backend execution | D04/D06, CAP-05, SEC-01, C/F: this exception branch cannot satisfy fail-closed AVEN mutation authority; per-user quota is not durable parent/grant/account accounting | Preserve existing configured behavior for its current contract; a qualified AVEN path must close the policy/egress/envelope gap explicitly |
| UCI-09 specialist interface | [subagent/base.py](../../../../../deeptutor/services/subagent/base.py), 24-76: detect and consult with question, working directory, backend session/config/images and streamed events | CAP-02, D05/T5, GF-05/06: signature has no parent/scope/action/reservation envelope or durable attempt/checkpoint contract | Reuse replaceable backend/event adapters; do not advertise this interface as the complete AVEN specialist lifecycle |
| UCI-10 learned memory | [memory/store.py](../../../../../deeptutor/services/memory/store.py), 73-125: stateless facade, lazily scoped paths, per-instance `asyncio.Lock` map and atomic text writes | D11/D12, GF-08: a process-local lock/file replacement is not a durable fenced logical write owner or accepted/publication/ACK recovery protocol | Preserve memory content/UI; workers propose to the separately specified D11 owner; define correction/deletion precedence and derived-copy governance |
| UCI-11 immutable presentation | [workspace/service.py](../../../../../deeptutor/services/workspace/service.py), 630-698: copy bytes into a temporary blob, hash, flush/fsync, replace into digest path, derive item identity and write a separate item manifest | D01/D12/D14, T7, LOCAL-W13/20: useful versioned bytes; blob, manifest, future canonical assurance and delivery are not one transaction | Reuse immutable items with explicit publication/repair states and backup participants; a hash does not establish substantive review or delivery |
| UCI-12 background compatibility | [cron/executor.py](../../../../../deeptutor/services/cron/executor.py), 123-196: constructs context, explicitly selects SQLite, invokes engine and appends messages; [partners/runtime.py](../../../../../deeptutor/services/partners/runtime.py), 378-419: backup execution replaces returned local event/attachment variables | D04/D05/D09, CAP-07/09: direct-engine and fallback paths do not inherit interactive durable admission, complete retained attempts or effect reconciliation | Keep legacy paths; add explicit responsibility admission for adopted work and preserve both attempts/uncertainty before any fallback |
| UCI-13 authenticated turn protocol | [unified_ws.py](../../../../../deeptutor/api/routers/unified_ws.py), 42-64; [turn_protocol.py](../../../../../deeptutor/api/contracts/turn_protocol.py), 1-35, 69-175: auth before accept; versioned turn commands/status types | D08/D13, G/F: turn states/ACKs are not the parent lifecycle/durable parent dispositions; cross-surface action approvals remain unqualified | Preserve old parsers and clients; implement separately versioned responsibility contract after its own architecture gate |
| UCI-14 mobile continuity | [useDevice.ts](../../../../../web/hooks/useDevice.ts), 1-78: responsive browser classification and shared media subscriptions; existing [mobile contract](../../../../web/mobile.md) describes drawer and browser test projects | CAP-08/09, G: this is responsive web evidence, not a native-mobile implementation or tested AVEN continuity | Preserve responsive shell; map same-parent snapshots/decisions to it instead of importing a second native application |

## Runtime sequence and failure cuts

```mermaid
sequenceDiagram
    participant Client
    participant App as Application service
    participant SQL as Scoped conversation SQLite
    participant Coord as Coordinator
    participant Run as Turn runtime
    Client->>App: start turn + scoped submission identity
    App->>SQL: reserve submission / conversation (own transaction)
    App->>Run: start turn
    Run->>Coord: acquire turn lease
    Run->>SQL: begin turn (separate transaction)
    Run->>Run: create execution task
    Note over SQL,Run: This is the observed turn flow, not D01 parent admission
    Coord-->>Run: owner lease expires
    Run->>SQL: recover events / mark turn failed
    Note over App,SQL: AVEN needs original command/effect recovery, not blind repeat
```

**Inference from the observed calls:** adopting these operations unchanged would leave cuts between submission reservation, lease acquisition, durable turn creation and task start. D01's accepted parent bundle and original durable disposition must have their own defined boundary; a later projection can link the turn. No crash experiment was performed here.

## Tests, deployment and unexamined boundaries

Read [test_scoped_registry.py](../../../../../tests/runtime/registry/test_scoped_registry.py), lines 1-96: fake tools count calls, and the denial test requires an empty call list. Read [test_data_scope.py](../../../../../tests/services/workspace/test_data_scope.py), lines 1-63: temporary account/workspace fixture asserts distinct feature DB paths and shared account settings/memory. These are concrete test assertions in source; they were not run. [test_journal_recovery.py](../../../../../tests/runtime/coordination/test_journal_recovery.py) contains journal/recovery tests; its discovered names do not establish passing results.

The existing package map describes optional Redis coordination, SQLite/PocketBase conversation backends, HTTP runner/bubblewrap/subprocess execution, and backend/frontend packaging. That is navigation, not a fresh deployment audit. Full router auth coverage, every tool/backend, transitive dependency licenses/telemetry, real browser/computer isolation, supervisor startup/stop attestation, storage corruption/migrations, every memory writer, full frontend flows and production operations have not been qualified by this bounded report. Their readiness rows remain open. Do not turn this dossier into a claim of comprehensive application certification.

## Consequences for the next gate

The next owner choice is physical canonical transaction/accounting domain, not another engine, journal or placement vote. Account-wide and deployment-wide ledger domains can both preserve account/workspace authorization but have different contention, backup, maintenance and cross-account resource-sharing limits. Existing content workspace directories do not decide that question. Whatever domain is chosen must contain the complete D01/T2 bundles and every applicable D10 parent/grant/shared-resource reservation. Memory publication and artifact bytes remain separately owned and require coordinated repair/restore rather than invented cross-store atomicity. The [next gate](../../drafting/canonical_transaction_domain_gate_2026-11-07.md) prepares the bounded alternatives without selecting one.
