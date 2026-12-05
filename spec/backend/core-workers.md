# Separately run workers

Implementation contract, 2026-11-15 (Slice 2). The independent implementation review and the results record (`slice_02_results.md`) are still being completed. [Service](services/responsibility.md), [HTTP and listener](api-responsibilities.md), [evaluation guide](../../docs-for-user/responsibility-lifecycle-evaluation.md).

## Overview

`deeptutor/workers/` holds processes that are run on their own, never imported by the application. Today it holds one: a synthetic planner that claims an admitted responsibility's planning unit, writes checkpoints and proposes a fixed-shape plan, all through the private loopback listener of the ledger owner. It is an evaluation exercise: its plan is not adopted, it dispatches no effect and it changes no parent state. It is outside the responsibility package and has no storage path.

## Key files

| File | Role |
| --- | --- |
| [deeptutor/workers/\_\_init\_\_.py](../../deeptutor/workers/__init__.py) | Inert namespace; imports nothing and starts nothing. |
| [deeptutor/workers/handoff_wire.py](../../deeptutor/workers/handoff_wire.py) | Stdlib-only signed-string builders, HMAC-SHA-256 `sign`/`verify` (constant time, hex only), `body_digest` and `strict_json` (rejects duplicate keys, non-finite numbers, BOM). Shared by the worker and by `deeptutor/api/responsibility_worker_listener.py`. |
| [deeptutor/workers/synthetic_planner/\_\_init\_\_.py](../../deeptutor/workers/synthetic_planner/__init__.py) | Inert package. |
| [deeptutor/workers/synthetic_planner/\_\_main\_\_.py](../../deeptutor/workers/synthetic_planner/__main__.py) | Entry point: read and check the environment, install the guard, then import and run the loop. |
| [deeptutor/workers/synthetic_planner/guard.py](../../deeptutor/workers/synthetic_planner/guard.py) | Audit-hook guard; the process exits 70 on any denied effect. |
| [deeptutor/workers/synthetic_planner/client.py](../../deeptutor/workers/synthetic_planner/client.py) | Signing `http.client` client for `127.0.0.1`: challenge/hello, response verification, bounded same-command-id retry. |
| [deeptutor/workers/synthetic_planner/planner.py](../../deeptutor/workers/synthetic_planner/planner.py) | Pure deterministic planner `synthetic-deterministic-v1`: four tracks (two research, one synthesis, one challenge) from the released scope, with the U2 author-proposed fixture limits carried as data; continues from verified prior checkpoints. |
| [deeptutor/workers/synthetic_planner/run.py](../../deeptutor/workers/synthetic_planner/run.py) | Bounded discover/claim/renew/checkpoint/propose/release loop with injectable fault hooks (no-ops in production). |

## Interface

Launch, from an empty working directory outside the data home, as `python -m deeptutor.workers.synthetic_planner [--once]` (`--once` makes one discovery pass). Environment: the OS keys the evaluation runner allows plus `PYTHONPATH` (repository root), `PYTHONUNBUFFERED=1`, `PYTHONDONTWRITEBYTECODE=1` and exactly `AVEN_WORKER_ID` (a registered `w_…` id), `AVEN_WORKER_SECRET` (64 lowercase hex characters) and `AVEN_LISTENER_PORT` (1024–65535). `DEEPTUTOR_HOME` and any storage path are not passed. SIGTERM and SIGINT release a held attempt and stop the loop.

| Exit | Meaning |
| --- | --- |
| 0 | Normal end (`--once` finished, or stopped by signal). |
| 64 | Missing or malformed environment or secret; nothing was started and the guard is not yet installed. |
| 70 | Guard denial, after a one-line stderr reason. |
| 71 | Terminal refusal: owner read-only or evaluation or inspection window ended; do not retry. |
| 72 | The listener's response was unsigned or signed wrongly (impostor). |
| 73 | Listener unavailable after bounded retries, or a definite non-retryable refusal. |

Wire contract: [api-responsibilities.md](api-responsibilities.md). The worker retries a lost reply with the same `command_id` and a new sequence, re-says hello after `stale_instance`/`stale_incarnation` and then looks up the original with `result` before repeating anything. A reply shorter than its `Content-Length` is a lost reply; only a complete reply with a missing or wrong signature is an impostor (72). An applied claim that releases no scope (its attempt closed meanwhile) is not held: the loop returns to discovery.

## Depends on / used by

A module under `deeptutor.workers` may import only `deeptutor.workers.*` and this standard-library allowlist: `__future__, argparse, base64, collections, contextlib, dataclasses, enum, errno, functools, hashlib, hmac, http.client, io, json, math, os, pathlib, re, secrets, signal, struct, sys, time, typing, uuid`. `scripts/check_architecture.py` enforces it (no SQLite, `socket`, `ssl`, `asyncio`, `subprocess`, `multiprocessing`, `ctypes`, HTTP third-party client, model or provider SDK, nor any other `deeptutor` package), and `.importlinter` adds the forbidden contract `worker-isolation`. Also enforced: `deeptutor.workers.handoff_wire` imports only the standard library and is imported only by workers and the listener; `deeptutor.workers.synthetic_planner` is imported only from inside itself; `deeptutor.services.responsibility` never imports `deeptutor.workers`. Tests: `tests/architecture/test_import_boundaries.py`, `tests/responsibility/test_handoff_wire.py`, `test_planner_worker.py`, `test_handoff_process.py`.

## Invariants

- The guard is installed before the loop and planner code run and cannot be removed. It exits 70 (via `os._exit`, fail closed on its own errors) on `sqlite3.connect`, any file open for writing, any open outside its read roots (`sys.base_prefix`, `sys.prefix`, `sys.base_exec_prefix`, `deeptutor/workers`, the working directory), any socket other than `127.0.0.1:<listener port>`, bind, name lookup, process creation, exec, fork and `ctypes`; at any path, delete, rename, link, truncate, chmod/chown/utime, mkdir/rmdir and the matching `shutil.*` events; and directory listing outside its read roots. Its module docstring lists exactly this set. Effects that raise no audit event are not seen.
- Strength: the import rule and the guard show the worker does not and is given no means to open storage or reach another host. Only an unprivileged-user probe, where the harness has the privilege, shows it cannot open the store; where that probe cannot run it is recorded as not run.
- Every mutating command carries a canonical UUIDv4 `command_id`; it holds one command in flight; leases are renewed before a third of their length has passed.
- A response is accepted only if signed over the request signature; an unsigned or wrongly signed reply is never retried.
- The secret lives only in the registration file and the worker's environment; it is shared per worker, plain text and evaluation-grade, with no revocation short of a new store. A same-host user who can read either can impersonate the worker.

## Side Effects

Importing the package does nothing. Running a worker opens loopback connections to the registered port and writes only stderr lines prefixed `aven-worker:`. It creates no file, database, child process or other socket. It must never read `data/`, `.env` or keys, hold a user token, call a provider, adopt or execute a plan, or act outside the owner's mediation: Slice 2's lease-expiry fencing is valid only because every action of this worker is owner-mediated ([service contract](services/responsibility.md)).


## Slice 3 implementation delta — 2026-11-16

The preceding text remains unchanged. This dated addition describes the worker's usage report at protocol 1.1; the independent implementation review and the results record (`slice_03_results.md`) are still being completed. [Service](services/responsibility.md), [HTTP and listener](api-responsibilities.md), [evaluation guide](../../docs-for-user/responsibility-lifecycle-evaluation.md).

`client.py` and `run.py` gain the report; no other file under `deeptutor/workers/` changes, the import allowlist, the guard and the launch interface and environment are unchanged, and the worker is given no payer, accounting file or storage path. The worker can **only report**: it cannot reserve, release or settle consumption, name a payer, lower a count (the owner refuses `fixture_report_regressed`) or speak for another attempt or instance. Its influence on settlement is the trust it already has, that its highest report on its own attempt is evidence ([service](services/responsibility.md)).

**Protocol.** The `hello` request stays `1.0`; the client keeps the protocol the store announces in the answer (`1.0` from a level 2 store, `1.1` from a level 3 store; anything else is `worker_protocol_unsupported`) and sends command envelopes at it. `challenge`, `hello`, `discover`, `renew` and `result` stay `1.0`. At 1.1 `checkpoint`, `propose-plan` and `release` carry the cumulative `fixture_units`; at 1.0 no such key is sent, not even `null`, so a Slice 2 store sees byte-identical traffic. `worker_protocol_mismatch` and `worker_protocol_unsupported` are definite refusals, not retried (a refused `claim` or `hello` ends the process with 73, as any non-retryable refusal); the exit codes are unchanged.

**What it counts.** `deeptutor.workers.synthetic_planner` reports one fixture unit per planning step it writes in the current attempt, deterministically, through `fixture_units` equal to the number of steps sent so far. A fresh attempt reports 1, 2 and 3 with its checkpoints and 4 with the proposal; an attempt that resumes after verified checkpoint 1 reports 1, 2, 3, because it writes fewer steps. The fixture unit is a labelled test unit that exists only to exercise reported, evidenced and unknown consumption honestly; it is not tokens, invocations or money. `planner.py` stays pure and unchanged. SIGTERM and SIGINT release a held attempt with its current count.

**Final report.** When a renewal or write is refused or a write returns any rejected disposition, protocol 1.1 `run.py` sends one final `release` with its count and a new command id, provided the client still holds the original instance and incarnation. The rejected command may have left the attempt open; the release then closes it, or supplies late evidence if the owner already closed it. The release result and bounded `Refused`/`Unavailable` failure are ignored; authentication and terminal failures retain their existing exit paths. A re-hello prevents this final report, including a re-hello during its own retry: the client may recover the original receipt but never resends that release under a new instance. Protocol 1.0 traffic is unchanged, including its signal-triggered release. If the refused write already carried the same count the release adds nothing; after a refused renewal it is what delivers the late evidence. The owner accepts that count only from the same instance that opened the attempt, once, and never after an owner restart. A killed worker sends nothing, so its unreported remainder stays uncertain.

Tests: `tests/responsibility/test_accounting_wire.py` (`test_planner_reports_one_unit_per_step_written_in_the_attempt`, `test_level3_listener_requires_reports_and_level2_refuses_them` and `test_real_worker_counts_reach_the_ledger_and_survive_a_pause`) and `test_accounting_process.py` (real processes, Linux); `test_planner_worker.py`, `test_handoff_wire.py` and `test_handoff_listener.py` run unmodified.

## Slice 4 effect preparation worker — 2026-11-16

Ownership adds stdlib-only `deeptutor/workers/effects_wire.py` and `synthetic_effect_preparer/{__init__,__main__,client,prepare,run,guard}.py`. The effects-owned guard does not import the planner guard. The new worker deterministically proposes the already requested typed test action in one bounded step; it cannot create an occurrence, permission, approval or provider handoff. It receives only registered private-listener credentials and required OS environment, with no native session/store/home/Azure/provider credentials.

The existing listener's challenge/hello/current instance and global sequence state are reused, while `/aven-effects/v1/{discover,claim,renew,propose,release,result}` uses separate request/response HMAC domains. Cross-namespace signatures, malformed credentials, sequence replay and unsupported operations fail closed. Lost replies recover the original receipt; re-hello never transfers an old holder's lease/input/proposal authority. One current fence may adopt once and then preparation ends, independent of human review duration. Logical guard checks on Windows are evidence only for the tested operations; Linux unprivileged OS containment remains deferred. The architecture checker now enforces listener-only effects-wire reverse imports and preparer self-imports, preserving old worker/SQLite boundaries. [Service](services/responsibility.md), [results](../egm/persistent-personal-agent/implementation/slice_04_results.md).

Current native account, permission and evaluation availability also gate replay/result **input materialization**. Definite account denial fences/closes an open preparation and returns only its original metadata; unavailable source authority returns unknown without releasing draft or lease. Restored account access cannot revive the old holder. A matching live original holder may report its final count once; a re-hello'd instance cannot supply it. One deterministic preparation step reports one synthetic fixture unit and has no receiver credentials. The configured receiver key must differ from all registered worker keys.

At level 4 the owner additionally qualifies old planning reports against the bounded fake representation domain described in the [service](services/responsibility.md). A wire-valid outlier is retained raw with no aggregate promotion, preserves original uncertainty and quarantines affected forward work; no automatic late repair follows qualification loss. This does not change level 1–3 traffic or semantics. The earlier 179-test transport/architecture compatibility pass and the tested Windows guard/child behavior are intermediate evidence, not a final all-platform or N4 pass.

## Offline study worker recovery

The offline study specialist treats a signed `stale_incarnation` refusal as evidence that a replacement owner has answered. It gets a fresh, bounded 60-second window to register with that owner. A failed registration does not reset the window, and a reply naming the retired owner is terminal. The new registration leaves the old assignment fence closed. The owner still decides whether to issue another assignment. [Offline study contract](../egm/persistent-personal-agent/programme/PROGRAMME_LEDGER.md#n5-offline-u2-implementation-handoff--2026-11-19)
