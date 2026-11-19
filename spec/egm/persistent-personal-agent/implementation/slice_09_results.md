# N9 Scenario C supervision results

Verified 2026-11-20 on the existing `work` checkout. The starting local and live remote ref was `ccdd2ed0218b75719f4cf160302afd8a877c7311`. The closed worksheet now has qualification-based native admission, runtime visibility, protection against stale UI and stale input, and stronger same-host stop and cleanup. Scenario C remains open. [Design](slice_09_design.md) · [Capability qualification and handoff](slice_09_qualification.md) · [Infrastructure research](slice_09_runtime_research.md)

## Implementation

- `computer_runtime.py` prepares and locks the one qualified image and owns execute, reap and close. `computer_config.py` checks the native AMD64 host and Windows build, and `computer_browser.py` checks Chromium's actual product version. Safe canonical reads and original-job reaping can proceed during a staged-image outage.
- The native `/computer/runtime` read adds readiness, qualification, start refusal and missing-capability information. `computer_store.py` and the existing owner and ledger enforce selection and receipts. The SQLite schema stays at level 8 with its existing pin and counters. Legacy read shape, original command fingerprints and level-7 denial are preserved.
- `computer_owner.py` checks the complete local binding chain and terminal state at protected input under G. `computer_sandbox.py` tracks creation ownership. Mandatory reaping follows failed graceful close, known identity conflicts retain the reservation, and replacement preserves cancellation or expiry. Cleanup state is retained through a failed reconciliation write.
- The native panel displays runtime and network scope, fences invalidated views and downloads, keeps the same-holder draft during revalidation, and exposes both original receipt lookups. Protected cancellation can proceed while one forward command is unresolved. Confirmed commands and stopped jobs have separate UI states. Withdrawal is available under its own authority during image loss.
- The original KVM preflight now also accepts an exact running domain UUID for the first disconnected configuration. The check is read-only and refuses extra devices, unexpected images, software emulation, missing matching sVirt labels and out-of-policy compute declarations.

## Actual browser evidence

`python scripts/verify_responsibility_slice.py --phase n8-browser` passed **2/2** in 112.69 seconds of Playwright, with zero skips, flaky outcomes or failures. The harness launched the actual loopback Next.js and native API with a fresh level-8 owner and synthetic authenticated accounts.

Both desktop Chromium and Pixel 7 emulation inspected the selected runtime and network scope, interacted with the page by keyboard, observed a real worksheet step, took over, and entered an explicit unknown receipt state after a successful takeover response was dropped. Each recovered the original ID with a successful GET and one takeover POST total. Both saved the owner's worksheet values in the actual sandbox, downloaded the exact report, verified SHA-256, reopened after a confirmed native owner shutdown and replacement, withdrew the original URL and rejected a second account. A fresh run was cancelled in flight and settled at the blank checkpoint. Each verified German localization and the HTML language state. The two screenshots are attached under `worksheet-runtime`.

Both report digests were `c5597ccbc131d5361728fe9de47758495a68ffcb24a943e7f25f2c298626b1a6`. The runtime qualification digest was `1b8eefbd20035cbb078ab3b175bbe9454ed647b5e40798b745a57925ce2aefcf`. The harness saw zero browser requests outside the application origin and zero fake receiver operations. It confirmed all owned trees reaped and the N8 scratch root empty, and verified all 1,084 private frontend inputs against the unchanged worktree bytes. The browser routing evidence concerns the tested UI journey. Kernel network denial is separately exercised by the native AppContainer test.

Private evidence is retained at `C:/Users/Govin/AppData/Local/Temp/aven-browser-evidence-v5nwxv6v`. The report SHA-256 is `bc2c964a7512153642930c76821ebb14668f9d109211bc69a984ae1fed39d4f3` for `playwright.json` and `bf0421dbae3171cc3b6d1778b054c12cad3a0ce519d144d7060a45805e927f1a` for `frontend-source.json`.

Two earlier browser attempts failed and their reports were retained. The first encountered a transient native read/availability refusal while reloading with an unknown takeover receipt. The second reached backend replacement in both projects. Desktop correctly showed a pending stop at the original five-second test cutoff, and mobile did not switch locale through the outdated storage key. The final audit witnesses a same-ID receipt response, waits for the canonical stop, and uses the app's locale update event. Restart and page reload are exercised after report publication.

## Native evidence

- `python scripts/verify_responsibility_slice.py --phase n8-native` passed **35/35** in 39.18 seconds. This includes real report and takeover, local kernel boundaries, original-receipt recovery with the image missing, and same-host replacement that cleaned actual retained scratch with the original outcome unknown. It also covers capability and mismatched-qualification refusals, expiry with a retained reservation, and an injected canonical registration change before protected browser input.
- `python scripts/verify_responsibility_slice.py --phase effects` passed **113/113** in 27.03 seconds, serially, with exact approval and original-operation assertions.
- The final backend regression passed **405/405** in 138.44 seconds with zero skips. Its first pass recorded 403 passes and two OpenAPI enumeration failures. Independent review verified the corrections allow exactly the new route and two schemas and strengthen the legacy worksheet GET/model checks with original digests. The unchanged pre-Slice-2 digest still matches.
- `python scripts/verify_responsibility_slice.py --phase contracts --check` passed. OpenAPI and TypeScript generation are identical to the checked-in output, and both Turn v2 hashes match. `lint-imports` kept all five boundaries over 1,119 files and 4,222 dependencies.
- `python scripts/check_architecture.py` passed. Scoped Ruff passed for the computer, route, preflight and test modules. The wider Ruff invocation reported four diagnostics in the canonical owner and ledger. The same four diagnostics were reproduced directly on the base source, on imports and pre-existing callback declarations.
- From `web/`, `npm run test:unit -- --maxWorkers=1 responsibility responsibilities` passed **152/152** across 11 files, and `npm run typecheck` passed. ESLint on the changed TypeScript and Playwright files had zero errors and one warning for the locale-invariant SHA-256 label.
- `npm run architecture:check` found zero dependency violations over 976 modules and 3,130 dependencies. `npm run i18n:check` passed across the six locales, with existing audit observations and the locale-invariant SHA-256 algorithm label.

The backend regression uses a fresh evaluation home and `python -m pytest -q --confcutdir=tests/responsibility --require-qualified-storage -p no:cacheprovider`. The responsibility module suffixes are `memory_http`, `occurrence_policy`, `occurrence_store`, `occurrences_http`, `occurrence_effect_deadline`, `u2_http`, `u2_occurrence_store`, `u2_workload`, `u2_worker`, `accounting_ledger`, `handoff_compat`, `http`, `integration`, `access` and `ledger`, plus `tests/architecture/test_import_boundaries.py`.

## Operator probes

- `python -m pytest -q --confcutdir=tests/responsibility -p no:cacheprovider tests/responsibility/test_computer_profile_probe.py tests/responsibility/test_computer_live_probe.py tests/responsibility/test_kvm_preflight.py` passed **35/35** in 1.20 seconds in a fresh evaluation home.
- `python -m scripts.n8_readonly_probe --synthetic` confirmed 81 inert bytes and cleanup. The approved `python -m scripts.n8_readonly_probe` made one anonymous `GET https://example.com/`, verified 577 bytes at SHA-256 `25ddf2c883e0d1958ea971d279a7e4f0fd446724ee3db7db19dadabd4a62e484` through offline Chromium and confirmed cleanup.
- `python -m scripts.n8_profile_probe` passed. Three fresh stopped/replaced browser jobs observed the same staged profile state. The fixed Node process read the scoped report with SHA-256 `9c6f4244e7b33eba9262071c5344be802d187b806ec9948413ce3b37bd38fff2`, was denied the foreign profile file and completed cleanup.
- `python -m scripts.n8_kvm_preflight unprovisioned-guest.raw --sha256 ('0' * 64) --domain 51b58110-727a-43d6-b196-94e3cea6ce90` returned exit 1 before opening an image. The current host is Windows. A real Linux guest, stronger isolation, live desktop, profile handback, real-device testing, and host-loss and writable restore drills were outside the available environment.

## Independent review

Three independent reviewers inspected runtime/OS containment, canonical authority and recovery, and the native owner workflow. Their findings drove the following changes.

| Severity | Finding | Disposition |
| --- | --- | --- |
| High | A failed graceful pipe close could bypass mandatory job stop. | Mandatory reaping runs even after the graceful close fails. The failing close is exercised independently of the kernel witness. |
| High | Last-mile input could miss changed pinned prerequisites or a terminal owner. | The in-process supervisor rechecks the canonical bindings and terminal owner state under G. The AppContainer receives no credentials. |
| High | Failed profile creation could lead to deletion by name and a recognised collision could be reaped by a later owner. | Explicit creation tracking and durable collision quarantine. Expiry keeps its result until the canonical write succeeds. A crash before recording the conflict still has the original reserved name and needs stronger identity evidence for broader isolation. |
| Medium | Restart rewrote accepted cancellation and obscured expiry. | Preserve the terminal cancellation disposition and original receipt. An unconfirmed step remains unknown. |
| High | An invalidated computer read or download could publish stale state, and one busy latch could suppress protected cancellation. | Coalesced invalidation, guarded success and error completion, separate stop lane and separate original receipt lookups. |
| Medium | An unavailable image blocked authorized withdrawal in the panel and quarantined jobs offered an impossible retry. | Scoped governance is independent of forward runtime readiness. The panel suppresses the retry and explains operator cleanup. |

The current product uses one runtime and one qualified worksheet recipe. The source and records preserve the pending Scenario G authenticated-surfaces milestone. Host loss, writable coordinated restore, independently witnessed live egress, desktop, interactive terminal, profile return and production qualification require additional infrastructure and evidence.

The final rereview confirmed same-store original receipt replay while the image was missing, and reaping of retained scratch with an unavailable image. Legacy fingerprint compatibility and alternate-architecture refusal were reviewed in source. The owner pane has independent receipt lookups with one shared result message. Hiding the tab or losing the scoped read can still discard an unsaved draft. The German browser assertion exercises the application locale event and real localized bundle. Persistence of the locale setting itself was outside the audit.

## Delivery

The tested implementation and matching API/service/web contracts are committed on `work` at `43a301f7bdb6cf8578643e548670f4bf96cda041`. This verification record accompanies that commit. The baseline remote was verified before editing. Remote delivery is conditional on owner authorization.
