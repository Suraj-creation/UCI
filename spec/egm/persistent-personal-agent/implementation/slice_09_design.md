# N9 Scenario C supervision design

The assignment extends Scenario C on the existing `work` branch. The base was the clean and remotely verified `ccdd2ed0218b75719f4cf160302afd8a877c7311`, with the N8 product at `31e2ca55c`, the origin probe at `56a769e21`, the stopped-profile and terminal probe at `845f8771c`, and the KVM preflight at `ccdd2ed02`. The programme ledger also uses N9 for the planned authenticated surfaces milestone. That milestone and Scenario G retain their owner gates. [Programme ledger](../programme/PROGRAMME_LEDGER.md) · [Scenario C](../acceptance_plan.md#c-actual-isolated-computer-and-human-control)

## Programme and authority

| Slice | Capability and evidence boundary |
| --- | --- |
| Slice 1 and companion | Reviewed tracking, controls and known or unknown receipts, with a linked native Responsibilities view. Companion text and voice work has its own evidence and accepted open items. |
| N1 and N2 | Failure fixtures, synthetic planner claim, a bounded worker envelope, committed attempt, checkpoint and stop-confirmed worker recovery. |
| N3 | One account payer ceiling across parents and grants, with reservation, settlement and bounded recovery. Linux qualification was deferred by the owner. |
| N4 | Native per-action approval, an exact payload and original-operation reconciliation on a fake receiver. |
| N5 and N6 | Closed U2 research and specialist results, scoped artifacts, synthetic occurrences and owner notices. The N6 fake send still requires N4 approval. |
| N7 | One memory write owner, exact review, scoped recall, source/version checks, correction, deletion, withdrawal and a bounded inspection cut. |
| N8 | A fixed Chromium worksheet under Windows AppContainer, named Jobs, a private pipe, exact origin-private report export, owner takeover and same-host recovery. External HTTPS, stopped profile and KVM work were operator probes. |
| N9 Scenario C extension | Qualified worksheet selection, an owner-readable runtime identity, explicit refusal of broader capability sets and stronger fencing, cleanup and receipt recovery. |

Historical evidence and limits are in the linked reports. [Slice 1](slice_01_results.md) · [Companion](companion_interaction_delivery_2026-11-14.md) · [N1](../research/2026-11-15/failure-fixture-catalogue.md) · [N2](slice_02_results.md) · [N3](slice_03_results.md) · [N4](slice_04_results.md) · [N7](slice_07_results.md) · [N8](slice_08_results.md)

D01–D14 govern this slice. D01 owns independent admission. D02 keeps recovery host-dependent. D03 keeps a single owner process and canonical SQLite database. D04 bounds execution, D05 separates provisioned workers from canonical storage, D06 orders authority and input through G, D07 uses bounded canonical polling, and D08 keeps native authenticated HTTP reads/commands and SSE hints. D09 governs standing admission, D10 shared ceilings, D11 learned-memory ownership, D12 record-class lifetimes, D13 exact approval on qualified surfaces, and D14 coordinated backup and restore. No provider, UI, job name or report can grant authority. [Decisions and follow-ups](../drafting/decisions/) · [Execution contract](../execution_and_security.md)

## Runtime selection

`WorksheetRuntime` is the concrete lifecycle boundary for this fixture. The canonical owner prepares the image, executes a reserved job, reaps the original job or closes its image pin. There is one candidate. The selector admits the closed worksheet with a matching current qualification only, and refuses unsupported requested capabilities before it inserts a run or consumes its allowance. A caller cannot request a different program, URL, host path or recipe. Flat inputs also make it possible to compare future candidates without relying on a provider name.

The qualification fingerprints the runtime ID, pinned Chromium version, Windows build, image SHA-256, fixture policy revision, network policy and exact qualified capabilities. Preparation requires native AMD64 Windows build 26200 and the locked image tree. The Chromium step verifies its reported product version before fixture navigation. A new recipe, image, OS or material security policy needs new evidence. The original level-8 binding still pins the image to the store, native instance and memory binding. The runtime qualification is an admission precondition and public description of the current backend. Per-reservation version history across mixed backends would require a separate canonical design before introducing another candidate.

`GET /computer/runtime` projects current readiness, scoped run state, supported and missing capabilities and a start refusal. The original `GET /computer` keeps its exact shape. `start` accepts optional `requires` and `expected_runtime`. An omitted optional field preserves the historical command fingerprint. Exact receipt recovery takes precedence over a fresh selection decision. The panel submits the qualification it read and uses the scoped current view for control. Changes invalidate that observation immediately and coalesce one fresh read. Both receipt lookups retain their original IDs, and the stop command has a separate protected path.

## Execution and recovery

1. The owner admits an eligible parent and records the start and original receipt. The existing N8 scope, parent control versions, expiry and account/payer bounds apply.
2. The owner commits a fresh job identity and the N8 charge under G. Only then can the supervisor open Chromium. The trusted supervisor runs inside the canonical owner process, rechecks the full local registration and native account under G at protected input, and sends only bounded fixture operations to the AppContainer. The Chromium process receives no operator binding, credential, worker API or ledger handle.
3. The isolated browser loads the sealed fixture, records real form checkpoints, creates the report in origin-private storage and returns bounded data. Exact expected bytes are verified before publication. The AppContainer has zero network capability SIDs. The private pipe accepts the fixed intercepted document only. There is no live browser route.
4. Takeover and cancellation commit a fence under G. A graceful browser exit is optional. The named Job and scratch/profile cleanup supply the mandatory witness before a successor or artifact can appear. A witnessed takeover gets a fresh job at the last confirmed logical worksheet checkpoint. The owner can end the run and start another with a new run/job identity and the same shared account budget.
5. Recovery stops and reaps the original job and discards unconfirmed results. A committed cancellation survives restart. Expiry has its own disposition. Unknown cleanup retains the job and charged slot. A recorded identity collision is quarantined, since the name alone cannot establish ownership of the conflicting object.
6. A missing or unqualified browser image can block forward work while the valid level-8 owner continues reads, receipt recovery, withdrawal and safety cleanup. Recovery still requires the same supported Windows host, trusted marker files and an independently checkable job, scratch tree and profile. A crash before an identity conflict reaches the ledger can leave only the original reserved name. Qualification of stronger independent object identity is required before this can be used outside the controlled supervisor boundary.

SQLite contains the ordinary run, step, artifact, event and original receipt records. Launch, OS reaping, and browser operations stay outside transactions. A time-bounded private pipe, one active run, per-parent/deployment limits, 512 accounting bytes and one fixture unit per step, bounded browser results, a 12-process limit and 768 MiB Job memory are existing scoped controls. They supply no write-time disk quota or CPU consumption guarantee. Parent cancellation and scope changes continue to fence computer execution in the parent transaction. Exact artifact access and withdrawal are native governance operations. N4 alone dispatches consequential effects. The N7 selector excludes computer reports and requires separately approved memory text and source.

## Threats and remaining qualification

| Threat | Current controlled boundary | Required broader witness |
| --- | --- | --- |
| Stale authority or response | Scoped native context, parent versions, step revision, G, holder cancellation and a fresh browser read after an invalidation. | A guest/display relay with a generation-bound input lease and authoritative stop on host or provider loss. |
| Web content or private-network access | Sealed compiled worksheet, zero direct browser grant, exact bounded OPFS report. A separate operator GET can be rendered as inert text. | A runtime-controlled network boundary, destination validation, and actual browser/terminal traffic receipts. |
| Foreign files, credentials and profile | Disposable AppContainer and no host file bridge. Current profile persistence evidence is an operator stopped-tree probe. | A dedicated guest, exclusive scoped volume, write-time disk and metadata limits, and retained-profile recovery. |
| Host failure and restore | Stop-confirmed replacement on the same host and a coordinated read-only inspection cut with no active computer job. | Actual host-loss and writable restore drills with durable isolation, accounting and retention. |

The native suite covers admission and refusal, command replay, current permission checks, stop/cleanup evidence, exact report bytes, N4/N7 boundaries and kernel isolation probes. The real browser suite covers the same owner workflow on desktop Chromium and Pixel 7 emulation, with receipt, cancellation, withdrawal and runtime controls. The host and running-domain preflight supports the first disconnected KVM bring-up. The full Scenario C workflow requires an authorized provisioned host and separate live evidence. [Research and prerequisites](slice_09_runtime_research.md) · [Qualification record](slice_09_qualification.md)
