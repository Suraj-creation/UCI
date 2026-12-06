# Evaluate the tracking-only responsibility slice

Current instructions: 2026-11-12. [Results](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/egm/persistent-personal-agent/implementation/slice_01_results.md), [service](../deeptutor/services/responsibility/), [API](../deeptutor/api/routers/responsibilities.py), [web](../web/features/responsibilities/). T1–T7 scoped reviews approved; final whole-slice review pending. Evaluation is synthetic, local and opt-in; normal runtime remains off and production activation closed.

## Prerequisites and runtime boundary

Use the existing declared server/dev Python and locked frontend dependencies, an ordinary clean evaluation checkout without actual root/web dotenv candidates, installed Node and the installed pinned Playwright Chromium. The public runner does not install/download dependencies or browsers. Select the executable of 64-bit CPython with stdlib SQLite >=3.51.3. Older runtimes refuse before connecting to the database. The original run used CPython 3.13.15/SQLite 3.53.1 on Windows 11 build 26200 fixed local NTFS, Node 24.14.1/npm 11.11.0, and Chromium 143.0.7499.4 build 1200. See the later Linux walkthrough below for its profile and evidence. These are scoped evaluation runs.

Run from repository root in PowerShell. Replace the example path with the path to your qualified Python interpreter.

```powershell
$qualifiedPython = '.\.venv\Scripts\python.exe'
& $qualifiedPython scripts/verify_responsibility_slice.py --phase model --qualified-python $qualifiedPython
& $qualifiedPython scripts/verify_responsibility_slice.py --phase storage --qualified-python $qualifiedPython
& $qualifiedPython scripts/verify_responsibility_slice.py --phase http --qualified-python $qualifiedPython
& $qualifiedPython scripts/verify_responsibility_slice.py --phase contracts --qualified-python $qualifiedPython
& $qualifiedPython scripts/verify_responsibility_slice.py --phase contracts --check --qualified-python $qualifiedPython
& $qualifiedPython scripts/verify_responsibility_slice.py --phase browser --qualified-python $qualifiedPython
```

Every command must exit 0. --check applies only to contracts. The implementation is standalone `scripts/verify_responsibility_slice.py` using public test/harness paths, with no dependency on private execution scratch. It creates a pre-existing owned temporary DEEPTUTOR_HOME before any app import, passes only PATH, SystemRoot, WINDIR, COMSPEC, PATHEXT, TEMP, TMP, USERPROFILE, APPDATA, LOCALAPPDATA, LANG and LC_ALL when present, plus fixed DEEPTUTOR_HOME/repo PYTHONPATH/PYTHONUNBUFFERED=1/PYTHONDONTWRITEBYTECODE=1/NEXT_TELEMETRY_DISABLED=1 settings, and rejects arbitrary inherited app/provider/Node flags. Storage/http/browser first perform metadata and qualified-local path preflight with a sqlite-connect audit hook, before opening any DB. The negative Python 3.12.10/SQLite 3.49.1 case must fail at that preflight, not become a skipped acceptance result.

| Phase | Actual selected work | Recorded pass |
| --- | --- | --- |
| model | test_lifecycle.py + test_runtime_profile.py, dedicated --confcutdir; excludes only fresh_marker_cannot_reuse_consumed_authority and real_profile_after_write_expiry here; then architecture/test_import_boundaries.py with its own --confcutdir. |125 model/profile +27 architecture; both excluded real-storage cases run in storage. |
| storage | test_ledger.py, test_owner.py, test_access.py, test_runtime_profile.py with dedicated --confcutdir and --require-qualified-storage. |171, 0 skipped. |
| http | test_http.py, test_stream.py, test_integration.py with the same qualified gate. |Final 33, 0 skipped (prior 27 plus six harness-cut regressions). |
| contracts | Real backend exporter then installed npm contracts:generate; --check runs both check modes; raw turn hashes checked before/finally. |Direct actual-worktree export/generate/check passes; only responsibility OpenAPI/API additions, turn bytes unchanged. |
| browser | Real native bootstrap/auth/manual board/lifecycle ASGI, owned Next project, installed Playwright responsibilities-desktop + responsibilities-mobile, one worker/retries 0. |Final 2 expected, 0 skipped/flaky/unexpected/retries; 149.04s PW/202.50s runner. |

Pytest results are inspected via JUnit: no cases or a required skipped case fails the public runner. Model-only success cannot qualify storage/browser. Reports/logs are evidence, not a promise that a different host/runtime will pass.

## Additional compatibility and frontend checks

Run these serially through a sanitized fresh-home wrapper before importing app/test modules. This public example reuses only public runner helpers; it never reads the private run_isolated.py. It uses the same explicitly selected interpreter for pytest children:

```powershell
$checks = @'
import runpy, sys
v = runpy.run_path('scripts/verify_responsibility_slice.py')
with v['fresh_home']() as home:
    env = v['environment'](home)
    v['tests'](sys.executable, env,
        'tests/services/config/test_runtime_settings.py',
        'tests/runtime/test_run_server_memory_mode.py',
        'tests/api/test_canonical_route_surface.py',
        'tests/multi_user/test_identity_and_paths.py',
        'tests/multi_user/test_grants_and_settings.py',
        'tests/multi_user/test_learning_surface_map.py',
        'tests/services/workspace/test_data_scope.py')
    v['run']([sys.executable, 'scripts/check_architecture.py'], env)
    v['npm'](['run', 'test:unit', '--',
        'tests/responsibility-api.spec.ts', 'tests/responsibility-sync.spec.tsx',
        'tests/responsibilities-page.spec.tsx', 'tests/sidebar-defaults.spec.tsx',
        'tests/learner-navigation.spec.tsx', 'tests/sidebar-prefetch.spec.tsx'], env)
    v['npm'](['run', 'test:node'], env)
    v['npm'](['run', 'check:fast'], env)
'@
$checks | & $qualifiedPython -
```

Expected named compatibility 141 passed; focused 60 cases in six files at recorded T7; full actual-worktree check:fast contracts, frontend architecture 924 modules/2926 deps, types, 1323 Node, 0 skipped, 835 Vitest, 172 files, 0 skipped, lint 0 errors and locale parity/audit. 51 ordered lint warnings match the baseline; broader locale fallback output is disclosed in logs. Node test runner runs the full suite and does not forward file arguments. The recorded full frontend run set VITEST_MAX_WORKERS=1 only in a private outer sanitized verification environment on the 8 GiB host; to reproduce that resource profile explicitly add `env['VITEST_MAX_WORKERS']='1'` before check:fast. This changes throughput only; all assertions/timeouts/files remain. It is not public-runner/default production configuration. Final harness fixes have fresh 33 HTTP/type/focused audit lint/contracts/root architecture evidence; the 835 result belongs to the preceding unchanged app/unit-code full run, not a post-fix rerun.

## Browser ownership and actual acceptance

Browser bootstrap writes isolated native auth/system settings before imports and creates synthetic ordinary Alice/Bob with real native identity/workspace services, then the exact two-hour evaluation/30-minute inspection marker with actual UIDs and finite caps. It never connects a real account/provider, installs a turn executor, issues external effects or reads real dotenv/data/keys. Disabled legacy shell responses alone are labelled fixtures; canonical auth/Task Board/lifecycle are real HTTP/SQLite.

Backend and Next bind separate owned loopback ports; direct/proxied random instance+ASGI PID checks precede actions. The runner uses a validated byte-identical snapshot of tracked working-tree frontend inputs plus app version, exact installed node_modules link, nonce dist/tsconfig in its home and a constructed heap-only Node cap 1536MiB. No shared next-env/config write occurs. Ordinary ancestors, file identity, single links and hashes are checked; concurrent edits survive and fail qualification. Final evidence selected 1032 entries/14, 655, 235 bytes. Direct contract/type/check:fast checks still run on the actual worktree.

Installed Chromium is required with Desktop 1280×720 and Pixel 7 emulation 412×839; this is not a phone device test. HTTP/WS routing blocks foreign origins before dispatch, includes redirect/ServiceWorker safeguards, and permits only actual same-origin API/HMR traffic. Separate foreign loopback HTTP and HMR-shaped WS canaries must each observe zero listener connections (WS 1008). No fallback browser, skipped project or retry pass is accepted.

Each project must perform six UI operations: admit, pause, revise staying paused, resume, cancel, explicit reopen; record actual IDs/versions, current scope/history and manual board unchanged. The postcommit pause response is deliberately lost with 503. A scoped SQLite authorizer denies the actual original receipt SELECT. While that fault is active, the audit pins the route's open CDP EventSource whose starting cursor equals the admission receipt and proves a matching pause command/parent/state/cursor frame on that SAME request before reload or separately opened replay. Later explicit GET with the original ID recovers after release; unknown GET may be explicitly retried read-only, never another POST. Separate six-event replay spans retained-store paused/cancelled restarts. Cross-workspace and Bob denial applies to detail, receipts, mutation and feed.

Four actual whole-backend restarts use five ASGI generations with unchanged ready-marker/store/epoch/expiry/limits; no marker reset or fresh-store recreation. Windows launcher is assigned suspended to its private kill-on-close job before resume. Probe identifies the actual member ASGI process; independent handles wait for both launcher and ASGI. Each generation must report actual lifespan.shutdown.complete, successful owner close, its one-use matching PID proof, natural process exit and job 0 before transfer. Forced backend cleanup fails qualification; unconfirmed ownership retains its home. Linux keeps its group leader unreaped through cleanup but was not run here. Never terminate a historical PID or unrelated process.

At successful end all identified handles/launchers and Playwright/Next/backend jobs are 0, the exact dependency link is removed before owned home deletion, and source before/after hashes match. Browser evidence is retained separately in the printed aven-browser-evidence-* directory (screenshots/JSON/logs/markers/frontend-source.json); copy it with a size/hash manifest before disposing of temporary evidence. Runtime homes are removed only after ownership/path/process/link confirmation. Any missing confirmation fails; do not claim green, delete uncertain data or retry writes. Final historical bundle and failures are linked in [results](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/egm/persistent-personal-agent/implementation/slice_01_results.md).

These checks establish tracking controls and intact local restart in the stated profile. They do not establish useful autonomous work, provider effects, actual computer C, worker recovery, complete U2/A–G/GF closure or production availability. Final whole-slice review and owner inspection remain separate.


## November 12, 2026 correction to the initial Slice 1 evidence

If the first submission loses its reply, use **Check saved result**. The browser checks the saved command ID and retains its request ID. An empty lookup, even after a restart, cannot establish whether the original will arrive later. A never-arriving original can remain pending indefinitely. The evaluation keeps replacement admission blocked while the earlier one is unresolved.

Each submitted form and private read carries the account, workspace, instance and epoch from its verified availability. If the native session changes while the form is open, the stale view loses qualification. Use the read-only retry to establish the current context and review it again. The browser and backend must both implement this correction for matched-version write qualification.

Enter each completion criterion in its own numbered field. Use **Add criterion** for a new item. A newline stays within the current item. Review or remove individual items before submitting. Title-only revisions retain the accepted criteria, including all 20 entries.

The final review returned three findings. The A4 correction and its dated test record are in the [evaluation results](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/egm/persistent-personal-agent/implementation/slice_01_results.md). The original evidence above describes the earlier implementation.


## Slice 2 (2026-11-15): enable the synthetic planner handoff for an evaluation

This section is additive; the instructions above are unchanged. The handoff lets a separately run synthetic planner worker take one planning unit of an admitted responsibility and propose a plan. The plan is a synthetic exercise: it is never adopted, nothing is executed, and the responsibility stays `waiting` with blocker `execution_unavailable`. The independent implementation review and the results record (`slice_02_results.md`) are still being completed. See the [worker contract](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/backend/core-workers.md), [service](../deeptutor/services/responsibility/) and [HTTP contract](../deeptutor/api/routers/responsibilities.py).

**Decide before the store exists.** The handoff exists only for a store that was created together with its registration file. A store created without one stays a plain tracking store for life, and adding a file to it later is refused at start; so is removing or changing the file of a handoff store (any change, including a secret, is refused). To change workers, issue a new evaluation store. The application never creates or edits this file; you do.

**Registration file.** Create it before the first start of the evaluation, in a directory beside the evaluation marker's (`data/system/aven`):

```
<DEEPTUTOR_HOME>/data/system/aven-handoff/registration.json
```

The directory must be mode `0700` and the file mode `0600`, both owned by the user running the backend, regular and not symbolic links; otherwise start is refused (`unsupported_storage_path`). On Windows no permission check is made. The file is at most 64 KiB, has exactly these keys, and no duplicate keys:

```json
{
  "profile": "evaluation-v1-handoff",
  "store_id": "<store_id from evaluation.json>",
  "instance_id": "<instance_id from evaluation.json>",
  "listener_port": 48731,
  "workers": [{"worker_id": "w_planner-1", "secret": "<64 lowercase hex characters>"}],
  "limits": {
    "attempts_per_assignment": 3, "checkpoints_per_attempt": 16, "checkpoint_bytes": 16384,
    "proposal_bytes": 32768, "lease_ms": 30000, "registered_workers_max": 2,
    "worker_commands_in_flight": 1, "worker_transaction_ms": 250, "discovery_rows": 8,
    "discovery_interval_ms": 500, "handoff_bytes": 8388608, "sweep_interval_ms": 5000,
    "handoff_read_interval_ms": 2000
  }
}
```

`store_id` and `instance_id` must equal the marker's. `listener_port` is 1024–65535 and must be free on `127.0.0.1`. One or two workers; each `worker_id` matches `w_` followed by 1–32 of `a-z`, `0-9` or `-`; each secret is 64 lowercase hex characters (for example from `python -c "import secrets; print(secrets.token_hex(32))"`), and ids and secrets must be unique. The `limits` object must equal the values shown exactly; other values are refused. Never commit this file.

**Start the backend.** Start it as for Slice 1 (one worker, no reload, evaluation or inspection mode). For a handoff store it also opens a private listener on `127.0.0.1:<listener_port>`, after the owner is ready and for the life of the process (also in inspection mode, where no new work is accepted). If the port is taken the backend does not start (`handoff_listener_port_unavailable`). A missing, changed or unreadable registration also stops the start. The listener serves only signed worker requests; user tokens are refused there and worker signatures are refused on the user API.

**Start a worker.** Run it as its own process from an empty directory outside `data/`, with `PYTHONPATH` set to the repository root, an environment containing only the OS basics plus the three worker variables, and no `DEEPTUTOR_HOME`:

```sh
cd "$(mktemp -d)"   # an empty directory outside the data home
env -i PATH="$PATH" PYTHONPATH=/path/to/repository PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
  AVEN_WORKER_ID=w_planner-1 AVEN_WORKER_SECRET=<the 64-hex secret> AVEN_LISTENER_PORT=48731 \
  python -m deeptutor.workers.synthetic_planner
```

Add `--once` for a single discovery pass. The worker prints only `aven-worker:` lines to standard error. It refuses to run without all three variables and exits with: 0 normal, 64 bad environment, 70 its own guard stopped it, 71 the owner is read-only or the window ended, 72 the listener failed authentication, 73 the listener was unavailable. Stop it with SIGTERM to release its work cleanly; SIGKILL leaves its attempt to lapse.

**What happens.** When a responsibility is accepted its planning unit is queued. The worker discovers it, claims it (an attempt with a fence number), writes up to three progress checkpoints and proposes a four-track plan (two research, one synthesis, one challenge). If a worker dies, its attempt lapses after the 30 s lease and the owner closes it; the next claim gets attempt 2, receives the verified checkpoints and continues. At most 3 attempts are made per scope; then the assignment shows blocked. Pause, cancel or a revision close the open attempt and stop new work; resume requeues work, reusing checkpoints, and a recorded proposal is never planned again. If the account is disabled or removed, the attempt is closed and no new claim is made. Owner restart closes every earlier attempt before any worker command is accepted. At most one worker command runs at a time, so a worker cannot starve a pause or cancel.

**What the page shows.** In a selected responsibility's detail, a section titled as a synthetic planning exercise says the plan is not adopted or executed and the state above is unchanged. It lists, per scope version: assignment status, ownership (`active`, `expired`, `absent` or `unknown`), the fence number, the holder, last contact, last checkpoint, attempts with status, closing basis and usage, and any proposal marked "not adopted" with its four tracks and the U2 fixture limits labelled as author-proposed values. It shows when it was observed, re-reads about every 2 seconds while open (never faster), and marks a failed refresh as stale. `expired` means the lease lapsed and the owner has not yet recorded the closure; `unknown` is shown for an attempt still open after the evaluation window closed. With a plain tracking store the section is simply absent. The page offers no control for the handoff.

**Run the handoff checks (Linux).** After Slice 1's prerequisites, from the repository root with the same qualified interpreter:

```sh
python scripts/verify_responsibility_slice.py --phase handoff-model --qualified-python "$(command -v python)"
python scripts/verify_responsibility_slice.py --phase handoff-storage --qualified-python "$(command -v python)"
python scripts/verify_responsibility_slice.py --phase handoff-http --qualified-python "$(command -v python)"
python scripts/verify_responsibility_slice.py --phase handoff-process --qualified-python "$(command -v python)"
```

`--phase handoff` runs all four in order. `handoff-process` kills real processes and runs only on Linux; elsewhere it prints NOT RUN and exits non-zero, never a pass. It also tries an unprivileged-user probe and reports `run: passed`, `run: failed` or `not run: <reason>`, depending on whether the host allows it. No handoff browser audit is part of these instructions.

**Limits of this evidence.**

- The synthetic plan is not adopted. It proves a fenced, attributable handoff and recovery, not useful planning or any execution.
- The shared secret is evaluation-grade: plain text in a file and in the worker's environment, readable by anyone who can read them as the same host user, with no revocation short of a new store. Connections are local only and are not encrypted; a local process that is not registered cannot sign, but this is not an operating-system isolation boundary.
- The worker's import rules and audit hook show that it does not and is given no means to open the store or another host. Only the optional unprivileged probe shows it cannot open the store, and only where it ran.
- Fencing and re-offering work after a lease expires is valid for owner-mediated work only, which is all this worker does. Work that can act outside the owner will need real stop evidence, and none exists yet.
- Single host, one backend process, the Slice 1 qualified runtime. Not covered: unmediated workers, provider effects, plan adoption, other-channel parity, backup and restore, production availability.


## Slice 3 (2026-11-16): enable whole-parent accounting for an evaluation

This section is additive; the instructions above are unchanged. Accounting meters and bounds the synthetic planner: it reserves a worst case when a worker claims a planning unit, records what is used, and settles when the attempt ends. It is synthetic only: no provider, token, money, tool or effect exists, and every number below is an evaluation-only value, not production policy and not a cost forecast. The independent implementation review and the results record (`slice_03_results.md`) are still being completed. See the [design](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/egm/persistent-personal-agent/implementation/slice_03_accounting_design_and_plan_2026-11-15.md), [owner decisions](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/egm/persistent-personal-agent/implementation/slice_03_owner_decisions_2026-11-15.md), [service](../deeptutor/services/responsibility/), [HTTP contract](../deeptutor/api/routers/responsibilities.py) and [worker contract](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/backend/core-workers.md).

**Decide before the store exists.** A store's level is fixed when it is first created, by which operator files exist: no registration, a plain tracking store (level 1); a registration only, the Slice 2 handoff store (level 2, which still claims and runs the synthetic planner exactly as before, with no accounting); a registration and an accounting file, an accounting store (level 3). A store is never upgraded (owner decision S3-D2). Adding an accounting file to an existing level 2 home is refused at start (`accounting_binding_mismatch`) and removing or changing the file of a level 3 store is refused too; to get accounting, issue a new evaluation store. In-place upgrade is deferred to the operations slice, together with backup and restore fencing. Any later assignment kind with a real cost will need an accounting store or better; a lower-level store will report it unsupported and never run it without limits. The application never creates or edits the accounting file; you do.

**Accounting file.** Create it after the marker and the registration and before the first start, beside them:

```
<DEEPTUTOR_HOME>/data/system/aven-accounting/accounting.json
```

The directory must be mode `0700` and the file mode `0600`, both owned by the user running the backend, regular and not symbolic links (`unsupported_storage_path` otherwise); on Windows no permission check is made. The file is at most 64 KiB, has exactly these keys and no duplicate keys or non-finite numbers:

```json
{
  "profile": "evaluation-v1-accounting",
  "store_id": "<store_id from evaluation.json>",
  "instance_id": "<instance_id from evaluation.json>",
  "registration_digest": "<64 lowercase hex characters, see below>",
  "parent": {"attempts": 4, "checkpoint_bytes": 1048576, "fixture_units": 40, "fixture_units_recovery_reserve": 8},
  "attempt": {"attempts": 1, "checkpoint_bytes": 278528, "fixture_units": 16},
  "payers": [
    {"payer_id": "p_shared", "member_account_ids": ["<native account id>", "<another native account id>"],
     "ceilings": {"open_attempts": 1, "fixture_units": 48}}
  ]
}
```

`store_id` and `instance_id` must equal the marker's. **`registration_digest`** binds this file to the registration it extends: it is the SHA-256 of the registration file's canonical JSON (keys sorted, compact separators, secrets included), which this command prints for `<DEEPTUTOR_HOME>/data/system/aven-handoff/registration.json` (give it that full path); a different registration, even one that differs only in a secret, is refused:

```sh
python -c "import hashlib,json,sys; d=json.load(open(sys.argv[1], encoding='utf-8')); print(hashlib.sha256(json.dumps(d, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest())" <DEEPTUTOR_HOME>/data/system/aven-handoff/registration.json
```

**Payers.** A payer is an operator-defined group that shares ceilings: every responsibility charges its account's payer. `payer_id` matches `p_` followed by 1–32 of `a-z`, `0-9` or `-`, and ids are unique. `member_account_ids` are native account ids that appear in the marker's `synthetic_uids` (not user names); each payer needs at least one distinct member. Payers are pinned for the life of the store. An account that is in no payer cannot claim work, and neither can one listed in two payers (it is ambiguous); the page tells that user to ask the operator. Membership grants no visibility. An empty `payers` list is accepted and then every claim is refused as having no payer.

**Validation.** The numbers are operator inputs, not required to equal code constants, but the file is refused (`invalid_accounting_file`, the owner does not start and availability reports the code) unless every number is an integer from 1 to 2^53−1 (no zero, float, text or boolean); `attempt.attempts` is 1; `attempt.checkpoint_bytes` is at least what one attempt can write under the registration's limits (`max(n×c, (n−1)×c + p)` for `n` checkpoints of `c` bytes and a proposal of `p` bytes, 278,528 for the Slice 2 limits); the recovery reserve is at least 1 and below the parent's fixture-unit allowance; one attempt fits what the parent can still reserve (the allowance minus the reserve for fixture units); each payer's fixture-unit ceiling covers that forward capacity (32 ≤ 48) and its open-attempt ceiling is at least 1; and every member is in the marker's allowlist. The four codes you may see: `unsupported_storage_path` (mode, owner or link), `invalid_accounting_file` (shape or bounds), `accounting_binding_mismatch` (a `store_id`, `instance_id` or `registration_digest` that does not match, or the file missing, added or changed after the store was created; every operation is re-checked against the digest the owner started with) and `accounting_requires_handoff` (an accounting file with no registration).

**Accepted evaluation numbers (S3-D3).** These are the values the example file and the test fixtures use; they also confirm the Slice 2 limits (3 attempts per assignment, 16 checkpoints per attempt, 16 KiB per checkpoint, 32 KiB proposal, 30 s lease, 8 MiB handoff storage). They exist only for evaluation.

| Level | Unit | Value |
| --- | --- | --- |
| Per responsibility, across all its scope versions | attempts | 4 |
| | checkpoint bytes | 1,048,576 (1 MiB) |
| | fixture units | 40, of which 8 are a protected recovery reserve |
| Per attempt, reserved at claim | attempts | 1 |
| | checkpoint bytes | 278,528 |
| | fixture units | 16 |
| Per payer | open attempts at one time | 1 |
| | fixture units | 48 |

A fixture unit is a labelled test unit that only the planning exercise reports, one per planning step it writes in the attempt; it is not tokens or money. Attempts and checkpoint bytes are counted by the system itself.

**Start the backend and workers** exactly as for Slice 2 (the registration is still required). At a level 3 store the worker is told to report: it sends its running fixture-unit count with each checkpoint, its proposal and any release, and, if the owner closes its attempt under it (a pause, an expired lease), one last release with its count. A Slice 2 worker that does not report is refused (`worker_protocol_mismatch`). A worker cannot reserve, release or settle anything itself.

**What happens.** A claim reserves the worst case for one attempt (1 attempt, 278,528 bytes, 16 test units, one open-attempt slot of the payer) against three limits at once: the attempt, the responsibility's own allowance, and the payer's ceiling. If any would be exceeded the claim is refused with a recorded reason and nothing is reserved; discovery then stops offering that work, so it is not retried every half second. When an attempt ends, what it used is settled and the rest is released. If the worker ended it, its last report is final. If the owner ended it (a crash, an expired lease, a pause or cancel, a restart, a lost account), the unreported part of the test units is **kept as uncertain**: it stays counted against both the responsibility and the payer and is never refunded on the strength of time alone. Only a later report from the same worker process that ran that attempt can correct it, once; after an owner restart no report is accepted, and a worker that was killed sends none, so that amount stays uncertain for the life of the store. No operator or user action clears it. A report above what was set aside is recorded in full, not cut down: the attempt is closed, the responsibility takes no new work, and the payer carries the actual amount. A scope revision does **not** refill the allowance; it belongs to the responsibility, not to its scope. The 8 reserved test units are a protected portion of the 40: no claim can use them. Nothing spends them in this slice.

**What the page shows.** In a selected responsibility's detail, after the planning-handoff section, a section "Usage and limits (test exercise)" says that test units are a stand-in measure reported by the planning exercise and are not tokens or money. For tries, saved progress and test units it shows **Used**, **In use now**, **Uncertain**, **Set aside for recovery** (test units only) and **Remaining for new work**, with whether the system counted it or the planning exercise reported it. Below it, each try is listed (newest first) as in progress, finished and reported, stopped before reporting everything, reported after it was stopped, or reported more than was set aside, with what was set aside, used, uncertain and given back. When new work cannot start it says why in plain sentences: all tries used, saved-progress space used up, all test units used, earlier work stopped before reporting everything so not enough is left for another try, a step reported more than was set aside, shared capacity currently at its limit (with no promise that work will resume), no account for usage set up for you, or more than one set up. It distinguishes the responsibility's own allowance, shared capacity and account setup. It never names the payer, other responsibilities or other people. It shows when it was observed, re-reads about every 2 seconds while open (never faster), marks a failed refresh as stale, offers no control and is absent for a level 1 or 2 store. With the accepted numbers, an illustration from the design (not a recorded result): after one worker is killed having reported 1 test unit and the owner closes its attempt, the test-unit row shows Used 1, Uncertain 15, Set aside for recovery 8 and Remaining for new work 16 (of an allowance of 40); a next attempt that resumes, reports three units and finishes leaves Used 4, Uncertain 15 and Remaining 13.

**Shared capacity.** Because a payer's capacity is shared, a user who shares a payer can learn from "shared capacity is in use by other work" that someone else's work exists and roughly when it starts and stops. Nothing more (whose work, which responsibility, how much) is shown. That is a stated, permitted fact, not zero disclosure.

**Run the accounting checks (Linux).** After the earlier prerequisites, from the repository root with the same qualified interpreter:

```sh
python scripts/verify_responsibility_slice.py --phase accounting --qualified-python "$(command -v python)"
python scripts/verify_responsibility_slice.py --phase accounting-process --qualified-python "$(command -v python)"
```

`accounting` runs the pure, ledger, owner, wire and HTTP files on qualified storage; a skip fails it. `accounting-process` kills real processes and runs only on Linux (elsewhere it prints NOT RUN and exits non-zero, never a pass), then runs the unchanged Slice 2 `handoff-process` group on a level 2 store. The optional browser check, on Linux with the installed Chromium and Playwright of the earlier prerequisites, is `python scripts/verify_responsibility_slice.py --phase accounting-browser --qualified-python "$(command -v python)"`: two projects (desktop and Pixel 7) each sign in under their own payer, watch the section through a real worker kill, and fail on any inconsistent arithmetic or any worker, lease, fence or payer word on the page. No result of any of these runs is recorded in this guide.

**Limits of this evidence.**

- Synthetic only: no tokens, money or real providers. The fixture unit is a test unit.
- No grants: the grant leg is recorded as not applicable, because no grants exist.
- Nothing spends the recovery reserve (no maintenance path exists) and the payer has no reserve of its own; a later recovery call could be refused by the payer.
- An uncertain amount is cleared only by a late report from the original live worker process. A killed worker's or a restart-closed attempt's amount stays for the store's life (at most 2.5 hours). The accepted numbers make this costly: an attempt closed without its worker's report costs 16 test units at its responsibility and its payer, so two dead or silent workers block one responsibility and three block a payer. The saved-progress limit can also refuse a fourth attempt when earlier ones used much of it.
- Time, renewals, discovery polling and rejected commands are not charged units; no worst case exists for them.
- Under the accepted fixture a payer allows one open attempt, so reservations are sequential and limits are reached through history. Several reservations outstanding at once are exercised only by one storage test with a three-slot payer.
- The 8 MiB handoff budget can refuse ordinary worker writes. Newly recorded one-time overrun or late evidence and its bounded receipt remain charged and survive this operational cap; hard storage/transaction limits still apply. A failed settlement can stay hidden until the next sweep or worker command completes it.
- A budget cannot be changed by revising the scope. In-place upgrade, backup and restore, and Windows kill evidence are not covered.
- Single host, one backend process, the Slice 1 qualified runtime. Not covered: money or token caps, unmediated workers, provider effects, plan adoption, production availability.


## Accounting review corrections — 2026-11-16

The usage section distinguishes an account setup problem from a shared limit. Missing or ambiguous usage-account mapping asks the operator to fix setup; shared-capacity wording describes only the current limit, with no promise of resumption. These remain synthetic test units, not tokens or money.

Create a fresh evaluation store for the corrected level 3 schema. An earlier level 3 store is refused rather than upgraded; levels 1 and 2 retain their schemas. Essential one-time overrun/late evidence is counted even when the operational handoff budget is full. A still-alive original worker sends a final count when abandoning rejected work; a new worker instance cannot supply that evidence. Killed/restarted workers can still leave permanently uncertain units. This does not qualify real-cost controls or Windows handoff execution. [Slice 3 results](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/egm/persistent-personal-agent/implementation/slice_03_results.md) lists actual checks and limitations.

## Slice 4 fake test actions — 2026-11-16

This dated addition describes the new opt-in test exercise; the earlier Slice 1–3 instructions and evidence remain historical. N4 is still **in progress**: final independent implementation review, full backend/API/contracts/frontend gates and real desktop/Pixel 7 browser acceptance are not yet recorded as passed. See the [in-progress results](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/egm/persistent-personal-agent/implementation/slice_04_results.md) before treating any individual check as a complete gate. Stronger Linux isolation, Windows ACL qualification, hardware power loss, backup/restore and live product providers remain outside this evidence.

Only two fake actions exist: send exact subject/body to a declared test recipient/audience, or replace a declared test document's complete content at its expected version. No real message, document account, payment, credential change, arbitrary tool or live provider is enabled. Parent tracking still has `execution_supported=false`; a successful test action does not complete the responsibility. Existing pause/cancel controls still affect its tracking state.

**Fresh setup.** Level 4 requires the existing qualified evaluation profile, worker registration and accounting binding plus the closed operator-owned `data/system/aven-effects/effects.json`. It binds the same store/instance/accounting identity, a fixed account-scoped test catalogue, permitted preparer IDs, receiver identity/key fingerprint and finite limits. The private receiver key must differ from every worker key. The application does not create a production configuration or accept one from a worker. Use a fresh controlled evaluation home; adding the file to an old store does not upgrade it. Current level-4 schema pin is `e0756535611548381eb1789dcead588a0eaceef59dab57d5a1ff879163eb4f17`. The test harness generates synthetic keys and owns a separate derived receiver journal. A retained missing, corrupt or foreign receiver history is unavailable and is not recreated as empty.

**Request and review.** Open a selected responsibility's test-action section. A new intended occurrence explicitly accepts a named, bounded preparation permission for one operation/target/audience. A separate deterministic preparer returns the exact requested typed content; its work ends before you read the review. Review the complete account, target, audience, subject/body or document/version/content and digest. Nothing is silently trimmed or executed as markup. Every action needs a deliberate current native approve/reject decision; chat text or a worker cannot approve. Approval expires after at most five minutes and earlier on the permission, evaluation or original authenticated-session deadline. Changed authority, controls or a lost session witness require fresh current review. Approve-and-run has no second Send button.

The guarded final handoff rechecks current authority after its durable admission and at the actual fake mutation write. If a control commits first, it blocks the new handoff. If handoff wins, later cancel does not undo it. Local admission, observed receiver calls, committed effects, outcome, usage and definite stop are separate facts. A failure after the receiver records one invocation but before accepting a mutation can honestly show one call and zero effects; it is not a zero-call result. Missing or lost evidence remains unknown and never causes an automatic resend.

**History and recovery.** Action-version and review-history selectors show at most 100 saved metadata options each. A historical selection shows complete original content/digest/permission, recorded human decision and timestamps, while the parent/intent context stays current. It is inspection-only: all historical action/review/lookup controls are disabled, and returning to current performs a fresh GET before a decision is possible. The same native API can retrieve any known older action/review UUID within the owned intent; foreign or mismatched IDs return 404. Old rejected or unconsumed reviews cannot borrow a current attempt.

An outcome check looks up only an original admitted operation. Revoking forward permission can retain this bounded read-only recovery; stopping outcome checks prevents new queries. Current account access and the retained deadline always apply. Each admitted check consumes one nonrefundable synthetic owner-work/check unit even if a later guard refuses it; this is not measured provider usage or a bill. A failed synchronous query closes unknown rather than remaining permanently in progress. A missing result does not release unknown effect use, free its provider slot or authorize resend. A qualified reply meters the compact query request, request-bound response and canonical fact copy separately from the original effect's workload bytes.

**Shared finite limits.** Preparation reserves one attempt, 16 KiB, one test unit and one fenced preparation slot. Dispatch reserves one attempt, 278,528 bytes, 16 units and one provider slot. A lookup reserves one recovery unit/16 KiB with no new forward attempt or execution slot. All planning, retained intent/action content, preparation, effects and recovery share the same parent four attempts/1 MiB/40 units, including eight protected for recovery. The payer retains 48 total units/one slot, with eight protected and at most 40 forward. New permissions, revisions and retries never refill these allowances.

The combined usage view has four exact units and five attribution sources, including old planning's held slot. Its label is **Remaining within allowance**, because that amount can include protected recovery. Recovery remaining is the selected responsibility's own remainder, not a payer member's balance; shared shortage uses a generic capacity-in-use message. Public audit numbers do not count another parent's events. Conflicting qualified cost/stop evidence can restore liability above apparent caps; an attributed incident remains and affected new forward work is quarantined. No automatic repair, refund or clearing is offered.

Level 4 also imposes a bounded fake-report representation domain. Raw absurd signed amounts remain saved as unqualified evidence rather than overflowing arithmetic or being presented as a qualified actual cost. Prior qualified use and uncertainty stay conservative, and affected new work is quarantined. Moderate qualified overruns remain visible in full. This is a synthetic representation qualification; it does not claim production spend control. The [service contract](../deeptutor/services/responsibility/) gives the page-cap/headroom argument.

**Controlled checks.** The runner owns fresh external homes and sanitized child environments, including required Windows system variables but no native-user, home, Azure or provider secrets. With the qualified interpreter selected above, the additive phases are:

```powershell
& $qualifiedPython scripts/verify_responsibility_slice.py --phase effects --qualified-python $qualifiedPython
& $qualifiedPython scripts/verify_responsibility_slice.py --phase effects-process --qualified-python $qualifiedPython
& $qualifiedPython scripts/verify_responsibility_slice.py --phase effects-browser --qualified-python $qualifiedPython
```

These commands are entry points, not results claimed by this guide. Keep one heavy workload at a time on the evaluation host. The first full native phase had ten passes/seven failures from a private fixture wrapper that discarded a byte-count return; its corrected success smoke is one separate pass, not a final full-phase pass. Both lost-preparer reply smokes and the scoped UI/model checks have their own evidence. Legacy Linux-only phases remain NOT RUN on Windows; logical guard probes do not qualify hostile-worker OS containment.

`scripts/smoke_effects_azure.py` is a separate manual diagnostic, currently **NOT RUN**. Its offline mode does not read credentials. A later live diagnostic requires the owner's explicit credential-file authorization after implementation gates, uses one bounded synthetic request with automatic retries disabled, and does not register a product provider or start N5. Keep real credentials out of fixture homes, child environments and logs.

## Inspecting retained U2 sources

In Responsibilities, open the selected responsibility's **Outputs** view. A completed U2 study can show **Inspect source evidence** beneath the `sources.jsonl` download. The preview identifies the study run and displays the retained curated paraphrases with their evidence IDs and source locations. Recorded references appear as text, and the preview reports that retrieval details were not recorded. When access is rechecked, the preview closes. Choose **Inspect source evidence** again if the current result offers it.

Run `scripts/verify_responsibility_slice.py --phase u2-browser` with the qualified interpreter for the signed-in browser, owner and worker check. The optional `--packaged-browser` flag runs the same audit against the standalone frontend. `--phase n7-browser` exercises owner withdrawal in a separate synthetic evaluation. [G11 U2 preview](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/egm/persistent-personal-agent/coworker-programme/U2_SOURCE_EVIDENCE.md)

## Which runtime to use

The tracking page and each Work tool use the setup for the selected workspace. Usage and attempt allowances vary by store level. The offline study uses its fixed Python comparison and publishes its own files. The wording of the responsibility stays in the saved scope.

The test routines and reviewed-memory profiles require the evaluation runtime's injected clock. A normal product server with those bindings reports `occurrence_clock_unavailable` and cannot open that responsibility setup. Use the repository's evaluation fixture for the clock-driven profiles. Keep the store and its matched settings together. Existing stores pin their level at creation.

See the [November 24 Linux walkthrough](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/egm/persistent-personal-agent/implementation/coworker_personal_agent_claims_audit_2026-11-24.md#8-how-to-reproduce) for the tested setup through the offline study and the separate fixture run through routines and reviewed memory.
