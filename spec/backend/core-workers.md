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
