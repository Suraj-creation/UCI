# Responsibility lifecycle service

Implementation contract, 2026-11-12. Sources are the actual tracking implementation, not an SDK execution promise. [Evaluation](../../../docs-for-user/responsibility-lifecycle-evaluation.md), [HTTP contract](../api-responsibilities.md), [results](../../egm/persistent-personal-agent/implementation/slice_01_results.md).

## Owned files and responsibilities

| Source | Ownership |
| --- | --- |
| `deeptutor/services/responsibility/__init__.py` | Inert package boundary; no import-time owner, database or provider. |
| `models.py` in that package | Frozen strict v1 values, tracking commands, scopes, versions, receipts, snapshots and detached change envelopes; private ActorProof/CheckedActor/MutationPlan never become request bodies. Private validation failures remove token/input detail, including structured exceptions. |
| `lifecycle.py` | Pure transition relation, fingerprints and immutable mutation plans. It owns no auth, clock, IDs, storage or execution. |
| `ledger.py` | One owner-thread SQLite connection, exact schema/identity checks, bounded transactions, immutable original outcomes, scope/history/intents/change bundle, scoped snapshot/detail/change reads, cursor and capacity enforcement. |
| `arbitration.py` | Process-wide reentrant G and thread-local canonical-operation ownership; participating native source writers acquire G before existing source locks/activity. |
| `access.py` | Private trusted native actor capture and current-source port; no admin fallback. |
| `config.py` | Closed operator-issued evaluation profile, strict metadata/storage/topology admission, initialization marker and finite limits. |
| `owner.py` | One serial lifetime thread/connection behind bounded admission, native lifetime lock, current-source checks under G and actual shutdown/cleanup confirmation. |
| `stream.py` | Per-application bounded subscription registry, detached owner reads, replay/poll/heartbeat and release. No canonical store or execution loop. |

All filenames after the first share `deeptutor/services/responsibility/`. Tests are `tests/responsibility/{test_lifecycle, test_ledger, test_owner, test_access, test_runtime_profile, test_stream, test_http, test_integration}.py` with dedicated `conftest.py`; `evaluation_app.py` is synthetic qualification assembly. `scripts/verify_responsibility_slice.py` owns the public isolated runner. [Backend test contract](../../tests/backend-tests.md) owns these test/harness paths.

## State and transaction contract

Admission requires explicit `accept_tracking: true`, tracking_only scope, title/outcome/criteria and a new command UUID plus admission request UUID. It commits proposed→accepted→waiting, blocker `execution_unavailable`, scope v1, record v2/control v1. Pause, resume, cancel and revise compare expected record/scope/control versions. Resume returns to waiting; paused revision stays paused unless explicitly resumed; cancelled revision needs explicit reopening. Revision retains original profile identity, fingerprint and expiry. No public command requests running, completion, failure, assignment or external execution. The wider ten-state relation is represented for future contracts; it does not implement those capabilities.

An applied mutation atomically stores its parent, immutable accepted scope/history, blocked or withdrawn planning intent, projection intent, original disposition (including its delivery-withdrawal flag) and one final change. A canonical rejection stores the immutable rejected disposition without adding a transition/change. An identical admission request under a new wrapper ID records an alias receipt using the original admission facts, without another parent/change. Intents are durable records, not workers or actual Task Board projection. Identical command replay returns the stored original result; wrapper/fingerprint conflict refuses. The duplicate bit is transport metadata. Current authority is rechecked before returning originals; a failed original lookup is unknown, never evidence of absence. Real missing original after successful authorized lookup is not_applied. Statement/cursor/transaction work ends before network delivery; the lifetime connection remains owned by its thread until shutdown.

## Qualified fault and operation boundary

Default mode is off with profile null; it creates no lifecycle thread/store. Opt-in is restart-bound evaluation-v1, native auth, one worker, no reload, 64-bit CPython with linked stdlib SQLite >=3.51.3 (older releases/backports rejected). Local fixed NTFS on Windows or listed local Linux mounts are source-admitted; only Windows/NTFS was exercised. Network/UNC, symlink/reparse paths and unsupported platforms/topologies refuse. WAL, synchronous FULL and busy_timeout 0 are checked; no alternative driver, distributed-store parity, arbitrary filesystem or power-loss guarantee follows.

The immutable operator marker binds store/instance, synthetic UIDs, times and exact limits. Evaluation lasts two hours, followed by thirty minutes of inspection. Mode/initialization diagnostics do not rotate accepted authority. Fresh→pending is durably consumed under native ownership before DB creation; only matching incomplete initialization can retry. Missing retained, foreign, incompatible or corrupt stores refuse instead of silently recreating accepted work. Native process lock and G are separate controls: supported transfer requires whole previous backend exit or independently effective native-source fencing, not merely closing a component. Unconfirmed connection close retains the lifetime lock; `LedgerOpenCleanupError.ledger` permits same-thread cleanup, and terminal ledger state prevents continued availability.

Queues are total 32/per UID 4 with 8 reserved, queue wait 2 s, transaction 1 s; capacities are finite, not a production budget. A waiter timeout/cancellation does not release unfinished owner work or establish rollback. Ambiguous commit/failed unwind remains unknown. No canonical timeout, source ordering or approval rule was relaxed for test throughput. No external effect can be issued here. Single-host intact-store restart evidence does not qualify worker claims/checkpoints, provider reconciliation, backup/restore, memory/blob publication, autonomous proactivity or production availability.


## November 12, 2026 correction to the initial Slice 1 evidence

An empty receipt read establishes only the state at that read. A later POST can still commit, including after replacement of the owner on the retained store. The HTTP owner path reports an absent original as unresolved throughout evaluation and inspection. A recovery GET never writes a negative receipt, reserves the ID or stops a later submission.

For a supplied HTTP review condition, the owner acquires G, revalidates native access and compares the canonical encoding of the actual native UID, workspace, instance and ledger epoch. It compares before calling the ledger method. Account selection, current grant/archive checks, lifetime locking, transaction limits and stream cursor matching use their established sources.
