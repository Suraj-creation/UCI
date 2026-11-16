# N4 investigation: existing authority, effects and resource seams

Date: 2026-11-16. Branch `work`. Recovered HEAD/upstream `a4b251ec219007761625c95c3637a6c02c01b559`, clean tracked tree before this investigation; fetch found 0 ahead/0 behind. No reset, new implementation branch or provider activation occurred. Initial reconnaissance read no secret files; later `.env` inspection was explicitly authorized by the owner as recorded below. The owner requests N4 on Windows and explicitly defers Linux-only checks.

## Prerequisites and limits

[N3 results](slice_03_results.md) and [current handoff](SESSION_HANDOFF_2026-11-16.md) exist and record implemented/reviewed corrections, not full Linux qualification. The earlier N3 prerequisite result was repeated at the recovered tip: domain, ledger, wire, HTTP and the level 1 re-read regression give **40 passed in 20.39 s**, using CPython 3.13.15 / SQLite 3.53.1 and external `DEEPTUTOR_HOME=C:/tmp/aven-n4/prerequisite-home`. This is focused implementation evidence, not a waiver of N3's baseline Python, companion-browser or Linux qualification limits.

N3's parent/payer accounting is implemented and separately reviewed; live cost control is unqualified. The owner’s current instruction permits the next fake-provider slice here while those environment qualifications remain deferred. The N4 fake path must test combined accounting and preserve every earlier limitation explicitly. Parent execution remains `waiting / execution_unavailable`, `execution_supported=false`; neither an accepted fake action nor an Azure diagnostic makes real AVEN execution available.

## Actual reuse and non-reuse

| Evidence | Consequence for N4 |
| --- | --- |
| `arbitration.py:ControlArbiter`, `owner.py:_perform/_perform_worker`, native identity/grant writers enter `CONTROL` | Reuse one guard and owner queue. A final unchecked call after releasing the guard would still be a TOCTOU gap. |
| `owner.py:_current_operation` revalidates the original native token/profile/workspace under G; worker operations use token-free current-account checks | Keep trusted native actor capture separate from untrusted request data; explicit human approval and later owner maintenance need distinct qualified authority paths. |
| `ledger.py:_transaction`, `owner.py:_ledger_context` | One owner-thread connection/transaction. A focused private effect store may use it, but no provider/worker/HTTP handler gets a database handle or commits independently. |
| Ordered schema registry, old DDL pins and immutable operator bindings | Add level 4 and a pinned effect configuration, fresh-only. Existing level 1–3 stores/traffic stay unchanged. |
| Planning kind is `synthetic_plan`; planning certainty is `not_dispatched`; N3 reservations FK to planning attempts; grant leg is CHECKed `not_applicable` | Do not widen old tables or pretend provider evidence is a synthetic worker report. New attributed effect/recovery rows are required. |
| N3 aggregates/triggers derive solely from planning rows and worker closure counts | Use combined planning + effect/recovery exposure against the existing allowance pins. All planning claims/discovery and effect/maintenance admissions must see the combined facts. An effect-only check would permit oversubscription. |
| Native HTTP responsibility route capture and deny-only reviewed context; worker HMAC listener has separate credentials and sequence | Reuse identity isolation. Qualify an exact-action presentation/decision protocol; do not trust a body/header assertion that a browser, worker or model is an approver. |
| Existing detail uses `PlanningHandoffSection`, `AccountingSection` and lazy locale bundles | Extend that selected-parent experience with a focused test-action section and separate lazy reader/strings. Do not grow the shared shell or invent an approval dashboard. |

A read-only specialist assessment is retained privately under `.superpowers/sdd/slice_04_effects/assessment/accounting-assessment.md`. It identified the frozen-FK/closure-evidence and payer-recovery gaps above. No production edits, model calls or tests were delegated to that assessment agent.

## Rechecked references

The GitHub connector read current upstream refs and relevant source on 2026-11-16. All heads equal the November 15 research heads; source was read, never installed or executed. The handoff's OpenDuet old-pin spelling is reconciled to the repository's recorded full pin `edb912666beb113ebeba65b2884faa4af26da8c6` rather than treating the shortened/misspelled mandate value as a new revision.

| Reference / current revision | Current source evidence | AVEN disposition |
| --- | --- | --- |
| OpenDots `0e706ab3686fee50e9f26befc6df2aac2c2b1422` | [connection-store.ts](https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/connection-store.ts#L190), lines 190–232: insert-or-ignore claim; result-less claim can be reclaimed after five minutes | Reuse durable identity as a concept; reject age-based resend. Missing result/expired lease is not proof of no effect. |
| OpenFuse (formerly OpenMuse) `7771e2db03a4b25d8bc8ee32f7a5c0dddafe3bfc` | [actions.ts](https://github.com/CopilotKit/openfuse/blob/7771e2db03a4b25d8bc8ee32f7a5c0dddafe3bfc/apps/server/src/actions.ts#L42), lines 42–112: idempotency-derived proposal, existing row returned before payload validation, review hash includes input/connection/target/version | Adopt exact target/version binding and prepare-only model role; validate conflicting replays, use canonical typed serialization and do not conflate saved approval with current dispatch authority. |
| OpenDuet `b32ec102d5ca9a872f09620e30076134c7b99621` | [approval store](https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/approvals/store.ts#L210), lines 210–245: row-locked consume and first-result writer; [executor](https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/approvals/execute.ts#L75), lines 75–155: reconstruct/re-enter tool context | Reuse one-time consumption and re-entry validation ideas. AVEN still needs its own complete final handoff, qualified provider evidence, no blind retry and bounded original-operation lookup. |

The raw current files are saved under ignored `.superpowers/sdd/slice_04_effects/references/`. Frozen 2026-11-07/12/13 and November 15 evidence remains unchanged. No upstream pattern replaces D01–D14 or imports an external framework into AVEN.

## Owner policy and next authorized work

[One decision round](slice_04_owner_decisions_2026-11-16.md) proposes guarded approve-and-run, explicit approval for the two typed fake mutations on the native responsibility web/HTTP surface, and an eight-unit protected payer recovery partition within the existing 48 total. It also states alternatives, retained recovery authority, current fixture limits and exclusions. The owner has now explicitly selected all three recommended choices; the decision receipt preserves the exact answers.

With those selections recorded, complete the durable N4 design/file-level plan and fixture catalogue, obtain a fresh independent design challenge, correct its load-bearing findings and implement with focused failing regressions before code. Use one implementer per overlapping area and one heavy workload at a time. The environment exposes fresh Codex specialists/reviewers; no Fable/Sonnet/Opus endpoint is assumed available.

The current message authorizes a small Azure OpenAI diagnostic after implementation; the visible attachment contains no usable Azure credentials/endpoint/deployment, and no Azure-named environment setting was present. At that initial check no `.env`/secret store had been read. The owner later explicitly authorized `.env`; the primary checkout file contains Azure setting names, and no value was echoed/copied/exported or used in a provider call. That diagnostic must remain separate from the deterministic fake-provider qualification and from product activation, with one paid synthetic request at most, no automatic retries and no credential logging or commits.
