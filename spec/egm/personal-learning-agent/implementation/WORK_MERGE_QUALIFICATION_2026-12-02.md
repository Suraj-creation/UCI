# Coworker and Personal Agent integration checks, December 2, 2026

The integration baseline is `83ec5b67a` on `work`. Merge `06a89c21d` includes
`origin/main` at `bffea45e4`, its Little Aven walkthrough, and the branch's
installation and operating instructions. The two remote Coworker branches and
the local qualification, cloud-handoff and publication checkouts are ancestors
of `work`. The institution, document-renderer and separate CI-triage branches
have independent changes.

## Local checks

The Windows host ran build 26300. Browser checks used disposable accounts and
workspace data on loopback. Phone viewport results use browser emulation.

| Check | Evidence |
| --- | --- |
| Python imports and subprocess startup | The CI imports and isolated arithmetic worker passed on CPython 3.12.10 and 3.13.15. The 3.13.15 interpreter uses SQLite 3.53.1. The paired-notes helper imports without loading owner services. |
| Owner and worker contracts | All five import-linter contracts passed after moving shared wire values out of the owner services and moving the current-course check to native access. The paired-notes, classroom and effects HTTP groups passed 67 tests with qualified storage. The exported OpenAPI, generated TypeScript and pinned turn-contract checks passed. |
| Frontend | 1,626 Node tests and 2,087 Vitest tests passed. TypeScript, frontend dependency boundaries, and the translation checks passed. ESLint reported zero errors and 53 warnings. The course deletion tests exercise navigation with the new course panels mounted. The diagram recovery regression checks the debounce interval with a controlled clock. |
| Production build | The local Webpack production build generated 45 pages. All route budgets passed. Deferring the session list until history is available lowered the initial Co-Writer JavaScript measurement from 340 KB to 315 KB against a 320 KB budget. |
| Browser release matrix | Package `9VgNqcRwvQbcuRDK0HGxC` passed 72 cases in the single-user profile. Its conditional native login case passed in a second, signed-out profile with a seeded account. Both final reports recorded zero unexpected failures or retries. The generic matrix includes responsive and keyboard checks. |
| Coworker workload on the final package | All 11 cases passed on `9VgNqcRwvQbcuRDK0HGxC`, with zero skips or Playwright retries. Effects, governed memory, occurrences, the U2 worker, and Coworker each passed on desktop and phone emulation. Cross-device private study review passed in two browser contexts. All six harnesses exited successfully. With Planning and Usage collapsed, the Work page made one initial read per panel, then zero additional reads in 6.5 seconds. Reopening a panel triggered a fresh read. |
| Guardian and classroom | On the final package a guardian proposed private Practice, the learner accepted and reopened it, and revocation removed it from the learner's stale view. The guardian could see the check time but not the item. Three separate classroom contexts demonstrated a private draft, stale roster rejection, approved publication, learner return and removal, and denial to an unrelated teacher. |
| Managed brief and file specialist | On the final package, the enrolled worker finished its cited partial brief after the initiating laptop context closed. A second context reopened the original revision. The specialist proposed a folder from the selected file revision. The other workspace was denied, the source digest stayed identical, and the folder was never created. Worker and browser ran in distinct processes on one host. |
| Other packages exercised in this run | `LAQ9X-7JvRHW9NslWn-Vw` passed learning offers and offer review. `C1IM1Med0wf33JpAaZsLp` passed continuity, lifecycle, canonical study review, history search, course feed revision and revocation, calendar receipt recovery, and the paired Windows notes copy. |
| Release configuration | The Docker release targets the owning repository. Source, Docker and PyPI installs select their respective update channels. Local tests used mocked release metadata. No image, wheel or release was published. |

### Broad Python suite

The Windows collection contained 13,640 test IDs. A single-process run exited
before writing its final JUnit report. Twelve recovery batches covered the
remaining modules, including the last module boundary. After removing the overlap, the initial results
were 13,382 passes, 221 skips and 37 failures. A fresh invocation on the repaired
tree ran all 37 failing IDs. Of those, 29 passed and eight skipped for a specific
host limitation (six file-symlink checks and two POSIX process primitives).
Three additional failures from focused suites passed in the same invocation.
These counts describe the combined evidence across runs.

The repairs include refusing active SQLite reader and writer locks before a
Windows backup restore, checking learner eligibility before looking up source
metadata, and preserving Windows process initialization for plugin installation
and execution. The workspace migration suite passed 28 cases, with one
file-symlink case skipped in this environment.

The dedicated responsibility suite ran in one process with qualified
storage. Of 1,698 collected cases, 1,636 passed and 62 skipped, with zero
failures or errors. The skips comprised 45 Linux process-kill checks, nine
pinned or alternate AppContainer qualification cases, four file-symlink
checks, three POSIX signal/process primitives, and one opt-in live-model case.

Running the optional case separately exposed a native-access issue. A model
timeout raised inside an already authorized request or worker scope could be
reported as lost workspace access. Commit `213209668` confines that error
translation to scope acquisition. Both new regression cases failed before the
change and passed afterward. The post-change access, handoff and study-review
execution groups passed 105 tests.

### Live-model result

A separately executed localhost check used the CI-pinned Qwen2.5-1.5B-Instruct
Q4_K_M model with its verified SHA-256 digest and llama.cpp build 12608.
The uninstrumented test on the final adapter produced a 651-token draft in
40.92 seconds of inference, then ended with `verification_failed` before
reopening. A diagnostic run produced a schema-valid draft with five questions
but attributed a quotation to the wrong message and supplied examples absent
from the source. The citation check correctly rejected it.

After the provider-format and access repairs, 174 deterministic tests passed
across native access, handoff, study review, managed briefs, provider
compatibility and release guards. The packaged cross-device review also
passed again with its synthetic provider. End-to-end qualification of the
pinned live model remains open.

**Configured Azure deployment.** Two independent runs using the operator's
configured deployment completed the native review. A fresh application process
reopened revision 1 from both Chat and Inbox. The stored review contained five
distinct answered questions and eight exact quotations, each matched against
its named source message. Four questions were visible on return; the fifth
was reserved for the later private check. The source material and accounts were
synthetic, and the provider credential was supplied only to the local test
process. This qualifies the configured Azure path.

## Repeating the checks

Run the backend tests with a fresh `DEEPTUTOR_HOME`. For the responsibility
storage suite, use the qualified interpreter and
`python -m pytest -q --confcutdir=tests/responsibility --require-qualified-storage tests/responsibility`.
Run `python scripts/verify_responsibility_slice.py --phase contracts --check`
for the generated contracts. In `web`, `npm run check:fast` runs the
deterministic frontend checks and `npm run build:perf` checks the production
bundle. The browser harness accepts a specific production standalone package.

## Release scope

The sealed computer handback requires the pinned Windows 26200 evaluation host
and qualified Chromium image. Windows 26300 correctly reported the host
unavailable before worksheet entry in both browser projects. That run cannot
qualify controller handback or receipt recovery. The existing release
conditions for physical devices, separately hosted workers, real learners
and live external provider actions are recorded in
[the S3–S6 delivery record](S3_TO_S6_LOCAL_DELIVERY.md).

The governed-memory browser result applies to the evaluated native workload.
The [capability status index](../../../../research/research/aven/implementation-status.md)
tracks the broader A6 cross-store correction, withdrawal and writable-restore work.
The [work-to-main PR checks](https://github.com/Suraj-creation/UCI/pull/4/checks)
report the hosted OS/Python matrix and four-worker results for each head
revision. The four-worker job starts four distinct native API processes and
Redis on loopback and runs the desktop and mobile browser projects against
the production frontend.

On local build `9Hy5dz0-BSUG4iChBzpqN`, all six scenarios passed in both
desktop Chromium and iPhone 13-emulated WebKit without retries or skips.
Each browser project had four distinct native API worker processes and
Redis 7.4.11. On reload the second worker resumed at sequence 3; the complete
browser receipt matched SQLite sequences 1 through 7. Owner loss returned a
retryable terminal result, and a surviving worker completed the retry.

The separate S6.1 check requires the sealed Chromium 143.0.7499.4 image
on the qualified native AMD64 Windows client. The available local Windows host
is build 26300, and the repository reported zero self-hosted Actions runners
during this release check. Hosted Windows Server CI covers other Windows
tests. S6.1 handback and second-session receipt recovery are still pending.

### December 4 release decision

The owner approved merging the complete `work` history after the current
CI and integration checks pass, with S6.1 disabled in production and
explicitly unqualified. The sealed Windows evaluation remains a separate
qualification. Enabling production computer handback requires a new release
decision and successful evidence from the named host and browser.
