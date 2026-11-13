# Evaluate the tracking-only responsibility slice

Current instructions: 2026-11-12. [Results](../spec/egm/persistent-personal-agent/implementation/slice_01_results.md), [service](../spec/backend/services/responsibility.md), [API](../spec/backend/api-responsibilities.md), [web](../spec/web/features-responsibilities.md). T1–T7 scoped reviews approved; final whole-slice review pending. Evaluation is synthetic, local and opt-in; normal runtime remains off and production activation closed.

## Prerequisites and runtime boundary

Use the existing declared server/dev Python and locked frontend dependencies, an ordinary clean evaluation checkout without actual root/web dotenv candidates, installed Node and the installed pinned Playwright Chromium. The public runner does not install/download dependencies or browsers. Select the explicit executable of 64-bit CPython with stdlib SQLite >=3.51.3; older/backported runtimes refuse before DB connection. A path is an argument, never a shell command string. The exercised interpreter was CPython 3.13.15/SQLite 3.53.1 on Windows 11 build 26200 fixed local NTFS, Node 24.14.1/npm 11.11.0, Chromium 143.0.7499.4 build 1200. Linux local mount support is source-reviewed, not run here; no physical-phone, provider or production qualification.

Run from repository root in PowerShell. Replace the first path with a qualified interpreter; the tested local executable is shown only as an example, not a required .superpowers dependency:

```powershell
$qualifiedPython = 'C:/Users/Govin/Desktop/deeptutor/DeepTutor-work/.superpowers/sdd/slice_01_lifecycle_plan/.venv/Scripts/python.exe'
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

At successful end all identified handles/launchers and Playwright/Next/backend jobs are 0, the exact dependency link is removed before owned home deletion, and source before/after hashes match. Browser evidence is retained separately in the printed aven-browser-evidence-* directory (screenshots/JSON/logs/markers/frontend-source.json); copy it with a size/hash manifest before disposing of temporary evidence. Runtime homes are removed only after ownership/path/process/link confirmation. Any missing confirmation fails; do not claim green, delete uncertain data or retry writes. Final historical bundle and failures are linked in [results](../spec/egm/persistent-personal-agent/implementation/slice_01_results.md).

These checks establish tracking controls and intact local restart in the stated profile. They do not establish useful autonomous work, provider effects, actual computer C, worker recovery, complete U2/A–G/GF closure or production availability. Final whole-slice review and owner inspection remain separate.


## November 12, 2026 correction to the initial Slice 1 evidence

If the first submission loses its reply, use **Check saved result**. The browser checks the saved command ID and retains its request ID. An empty lookup, even after a restart, cannot establish whether the original will arrive later. A never-arriving original can remain pending indefinitely. The evaluation keeps replacement admission blocked while the earlier one is unresolved.

Each submitted form and private read carries the account, workspace, instance and epoch from its verified availability. If the native session changes while the form is open, the stale view loses qualification. Use the read-only retry to establish the current context and review it again. The browser and backend must both implement this correction for matched-version write qualification.

Enter each completion criterion in its own numbered field. Use **Add criterion** for a new item. A newline stays within the current item. Review or remove individual items before submitting. Title-only revisions retain the accepted criteria, including all 20 entries.

The final review returned three findings. The A4 correction and its dated test record are in the [evaluation results](../spec/egm/persistent-personal-agent/implementation/slice_01_results.md). The original evidence above describes the earlier implementation.
