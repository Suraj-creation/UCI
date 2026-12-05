# Companion interaction: C6 controlled verification results

Date: 2026-11-14. Branch `work`, evidence round against HEAD 4c9fe88b (final evidence round after the whole-companion review; earlier rounds are kept below as evidence for earlier states: fix rounds 1 to 3 against 9f00a33e, e1de430d, e5c15f7e and ece7e893, and the first run at e77efc41). It is written only from commands executed in this session or cited from the named records; every number is in a retained log. No production status is claimed, the signed Slice 1 results and its default browser acceptance are unchanged, and the delivery gate is left for owner review. **At the time of writing the whole-review fixes (commit 4c9fe88b) have not yet had their scoped re-review.**

## Deviation statement (read first)

This is **not the Windows qualification**. Everything ran in a Linux container (4 cores, 15 GiB; Python 3.13.18 with stdlib SQLite 3.53.1; Node 24.22.1, npm 11.19.1) with Playwright 1.57.0, which pins Chromium 143 build 1200. That build is not installed and was not downloaded. The browser was **Chrome for Testing 153.0.8010.12** supplied through the optional `PW_CHROMIUM_PATH` pass-through as `launchOptions.executablePath`. The production build and the companion-phase development server use `next/font`'s offline hook because there is no network, so **layout evidence is on fallback fonts**. Pixel 7 is Chromium device emulation, not a physical device. No physical keyboard or microphone, speech provider, billing, remote cancellation or production deployment is part of this evidence.

## Evidence provenance (which evidence ran where)

| Work | Where and with what | Cited from | Re-run on Linux in this file? |
| --- | --- | --- | --- |
| Slice 1 (responsibility lifecycle) | Earlier sessions, owner's Windows machine, pinned toolchain (CPython 3.13.15, SQLite 3.53.1, Node 24.14.1, Chromium 143 build 1200) | `slice_01_results.md` | Backend groups storage 171, HTTP 38, model 125 + 27 and the original two-project browser phase were re-run here on Linux (logs below); not the Windows qualification |
| C1 (settings projection, voice guards), C2 (access), C3 (turn, WebSocket binding), C4 (media) | Earlier sessions on the owner's Windows machine with the pinned toolchain | the per-task reports and completion gates in the private plan workspace | Their web code is covered again by the full Vitest suite (176 files, 1,245 tests) and Node suite (1,329) inside the exact `npm run check`, and by the browser phases. Their backend suites (settings router, voice routes, learning-surface map, unified WebSocket, voice service) were **not** re-run in any log of this file |
| C5 (workspace conversation panel) | Linux cloud container | `task-5-*` reports and gate | Yes: same unit suites, browser phases |
| C6, the fix rounds, the final fix stage and both whole-review lenses | Linux cloud container: CPython 3.13.18 (stdlib SQLite 3.53.1), Node 24.22.1, npm 11.19.1, Chrome for Testing 153.0.8010.12 under Playwright 1.57.0, offline fonts | this file | This file |

No single environment ran C1 to C6 end to end, no Windows run of C5, C6, the runner edits or the whole tree exists, and Chromium 143 was never run on any companion code.

**Slice 1 preservation anchor.** The anchor for this delivery is the pushed checkpoint **9e441321**, which carries Slice 1's reviewed final-correction wave (including the optional `X-Responsibility-Context` header on four of the six responsibility paths: `commands`, `commands/{command_id}`, `snapshot`, `responsibilities/{id}`), and not commit 2328e546. Nothing in the responsibility paths, their schemas or the serialized turn contracts changed between the checkpoint and HEAD (verified by whole-review lens B; the runner additionally checks both raw turn-contract files by hash before and after each contracts run). In the responsibility area, commit 2328e546 differs from the checkpoint by that Slice 1 final-correction wave (owner and router changes, the four optional headers and their web and test counterparts).

## What ran against what

- **Real:** native accounts (temporary Alice, Bob and a bootstrap admin) and login, native model catalog and Alice's exact grant, real settings, workspace-settings, sessions, voice (guarded, never called) and unified WebSocket routers on their native mounts and dependencies, `WorkspaceActivityMiddleware`, scoped identity and workspace registration, the canonical responsibility routers and Task Board ownership of the default fixture, a real `TurnApplicationService(StoreProvider(), RuntimeRegistry(MemoryCoordinator(), "companion-eval", turn_engine=<leaf>), coordinator)`, SQLite session storage, the real Next development server, real Chromium and real IndexedDB.
- **Deterministic test code:** only the engine leaf, which yields one CONTENT (a fixed sentence that says a test-only engine wrote it) then DONE, plus two scoped patches (session-title generation and the history context builder, restored at teardown). Its output is test evidence only and maps to no responsibility outcome. Nothing is a fake canonical API, feed, identity, WebSocket turn or voice provider.
- **Native receipt versus synthetic leaf:** the persisted evidence is native (authenticated `GET /api/sessions/<id>` shows exactly one user row with the typed text and one assistant row, `preferences.llm_selection` equal to the granted pair, status completed; the same text is in the ordinary chat transcript). The reply content is the leaf's sentence.
- **Fixture mode:** `--mode companion` is passed explicitly by the runner to `bootstrap` and `serve` and only by `--phase companion-browser`. The default responsibility fixture is unchanged and its 38 HTTP/SSE/integration tests and two-project browser acceptance pass.
- **Speech:** speech-to-text and text-to-speech are unset. The panel shows "Recording is unavailable for this account" and "Speech playback is unavailable for this account". Voice requests: 0. Microphone calls (a call-through counter on `getUserMedia`): 0.
- **No network:** session proxy variables stay out of every child. The fixture process refuses and counts non-loopback `connect`, `sendto` and name resolution (counted 0). The browser blocks and counts requests to other origins (0, with a local canary listener that received 0 connections). The Next development worker is started with `NEXT_FONT_GOOGLE_MOCKED_RESPONSES` set to an empty table so `next/font` makes no network request in the companion phase. **Consequence: every layout, control-size, overlap, long-label and screenshot claim below was measured with the fallback font, not Geist or Lora.**


## Commands and results (fix round 1, HEAD 9f00a33e plus the audit/fixture/runner corrections)

Heavy commands were serialized. Every child had a fresh existing isolated home and the allowlisted environment (`PATH`, `TMPDIR`, `PW_CHROMIUM_PATH`, locale keys; no `HOME`, proxies or tokens).

| Check | Command | Log | Result |
| --- | --- | --- | --- |
| Model group | `--phase model` | `task-6-fix1-model.log` | exit 0: 125 passed (2 deselected) + 27 architecture passed |
| Storage group (fixture touched) | `--phase storage` | `task-6-fix1-storage.log` | exit 0: 171 passed |
| HTTP group (fixture touched) | `--phase http` | `task-6-fix1-http.log` | exit 0: 38 passed |
| Companion phase, final | `--phase companion-browser` | `task-6-fix1-companion-browser.log` | exit 0: Playwright expected 2, unexpected 0, skipped 0, flaky 0, one worker, zero retries, 270.4 s; fixture summary outbound 0, engine turns 8, patches restored true; 1,037 projected inputs verified unchanged; home removed |
| Original responsibility browser regression | `--phase browser` | `task-6-fix1-browser-regression.log` | exit 0: expected 2, unexpected 0, skipped 0, flaky 0, 89.3 s |
| Exact `npm run check` through the full projection, offline font hook | private driver `task-6-check-driver.py --offline-fonts` (SHA-256 `2bca622eee052932c1fb45f163dca93dd92a1ef3a63b2620d9204f97bfd63e96`) | `task-6-fix1-full-check-offline-fonts.log` | **exit 1.** check:fast passed; `npm run build` passed; `npm run perf:check` failed one row only: the reading session route, 1199 KB / budget 1160 KB |
| Typecheck | `npx tsc --noEmit -p tsconfig.json` in `web/` | `task-6-fix1-tsc.log` | exit 0 |
| Lint of the audit and the Playwright config | `npx eslint tests/e2e/companion.audit.ts playwright.config.ts` | `task-6-fix1-eslint.log` | exit 0, no findings |

### The exact `npm run check`: exit 1

Run only through the runner's projection (whole tracked tree plus approved creates, 4,649 inputs verified unchanged at teardown, private `git init`, ordinary `.next`, home removed). `check:fast` passed: contracts check; architecture (929 modules, 2,973 dependencies, no violations); typecheck; Node tests 1,329 passed / 0 failed / 0 skipped; Vitest 176 files / 1,236 tests passed (1,228 before the eight retry regressions); lint 0 errors / 51 warnings (same count as the C4/C5 baselines); i18n parity and audit OK. `npm run build` passed only with Next's offline font hook (without it `next/font` cannot fetch Geist and Lora and the build fails; see the earlier run). `npm run perf:check` then failed **one** row, with budgets, build and perf sources unchanged:

| Route | Budget KB | Now (HEAD + lazy panel) | 2328e546 (after Slice 1, before companion) | 410c8290 (before Slice 1; controller log) |
| --- | ---: | ---: | ---: | ---: |
| /chat and /chat/[sessionId] | 1020 | 1000 OK | 970 | 957 |
| /settings | 840 | 127 OK | 120 | 120 |
| /knowledge-bases | 550 | 374 OK | 357 | 344 |
| /co-writer | 320 | 317 OK | 296 | 283 |
| /co-writer/[docId] | 515 | 420 OK | 399 | 386 |
| **reading session** | **1160** | **1199 FAIL** | **1172 (FAIL)** | 1159 (OK) |
| mastery session | 980 | 970 OK | 943 | 930 |
| root app shell | 390 | 295 OK | 293 | 288 |

Attribution, stated with its limits: only three route totals were measured on production builds for the reading route: 1,159 KB at 410c8290 (1 KB of headroom before any AVEN work), 1,172 KB at 2328e546 (already over budget) and 1,199 KB after lazy loading of the panel. Any split of the growth between Slice 1, the companion's shared adapter and other components is an **estimate**, not a measurement: it is read off whole-build differentials, and the C2 to C5 shared components and a Slice 1 correction wave are all inside them. `final-layout-attribution-01.log` (script `final-layout-attribution.mjs`; hashes below) is an approximate rolldown bundle of the workspace layout's imports, not the production build; it lists `features/chat/ChatStateAdapter.tsx` and the Slice 1 responsibilities reader (`model.ts`, `useAvailability.ts`, `pending.ts`, `api.ts`) as the largest contributors, with indicative sizes only. Whether part of either could be deferred was not probed. The other five rows that failed in the earlier run now pass because the panel is loaded after hydration (controller commit f62ad903). **The reading-route budget is an open owner decision: it is not fixed or re-budgeted here, and `npm run check` does not exit 0 on this machine because of it.** The pre-Slice-1 column is from the controller's `final-baseline-perf-410c8290-01.log`; the 2328e546 column is from this task's `task-6-baseline-perf-2328e546-01.log`; both use the same build, budgets and offline fonts.

## Final evidence round (HEAD 4c9fe88b)

Product changes by the controller since the last audit state (not modified here): a refocus (window `focus`, or the tab becoming visible) no longer unmounts the companion: while the access recheck is pending the host is wrapped in an element that is `hidden` and `inert`, the same proof brings the same view back with its open panel, draft and any recording, a different proof rebuilds it, a denial retires it; `lazy.tsx` resolves a failed import to an empty component; the handoff dialog buttons are 44 px high. Audit changes this round: the longest streak of consecutive projection 503 answers must be below 3 (three would mean the page's retries were exhausted); stale comments and an unused constant removed; a new `test.step` (one scenario per project kept) that, with the workspace panel open and text typed, dispatches a real `window` `focus` event and then a `visibilitychange` with the document visible, waits for a new projection answer (the recheck really ran), and asserts the dialog is visible again, the draft text is unchanged and no start frame, socket or engine turn appeared; the two footer buttons of the handoff dialog are measured.

| Check | Log | Result |
| --- | --- | --- |
| Typecheck of the final audit | `task-6-final-tsc.log` | exit 0 |
| Lint of audit and config | `task-6-final-eslint.log` | exit 0, no findings |
| `--phase companion-browser`, run 1 | `task-6-final-companion-run1.log` | exit 0; Playwright expected 2, unexpected/skipped/flaky 0, 209.9 s; fixture summary outbound 0, engine turns 8, patches restored |
| `--phase companion-browser`, run 2 (consecutive) | `task-6-final-companion-run2.log` | exit 0; expected 2, 0/0/0, 226.4 s; same summary; 1,037 inputs unchanged, home removed |
| `--phase browser` (original regression) | `task-6-final-browser-regression.log` | exit 0; expected 2, 0/0/0, 82.2 s |
| Exact `npm run check` through the full projection, offline font hook | `task-6-final-full-check-offline-fonts.log` | **exit 1** (below) |

Per project, both runs: engine turns 4, outbound 0, external 0, voice 0, canonical commands 0, reload recoveries 0, `workspace/resources` 400 count 0, Bob denials 3 (1 unreadable body).

| Run | desktop: 503 / longest streak / projection answers / console errors | mobile: 503 / longest streak / projection answers / console errors |
| --- | --- | --- |
| 1 | 2 / 2 / 66 / 495 | 7 / 1 / 72 / 508 |
| 2 | 3 / 1 / 66 / 504 | 4 / 1 / 68 / 501 |

The longest streak was 2 once (desktop run 1): the page's retry absorbed it, a third consecutive 503 would have failed the run. Console errors are the browser's logs of the unrouted legacy 404 reads, as before.

**Refocus step outcome (both projects, both runs):** after the synthetic `window` focus and after the `visibilitychange` with the document visible, a new projection answer arrived, the dialog came back visible, the draft text was unchanged and there was no start frame, no new socket and no engine turn. This is real-browser evidence for the 4c9fe88b behaviour in the dev-server build under Chrome for Testing 153; a genuine OS-level alt-tab, a permission bubble stealing focus and a recording in progress were not exercised (events are dispatched, not produced by the window manager). **Handoff buttons:** "Open conversation" and the footer "Close coworker" measure 44 px high on both projects (the Pixel 7 emulation included).

### Exact `npm run check` at 4c9fe88b: exit 1

`check:fast` passed: contracts; architecture (929 modules, 2,973 dependencies); typecheck; Node tests 1,329 passed / 0 failed / 0 skipped; Vitest **176 files / 1,245 tests passed** (1,236 before the controller's new tests); lint 0 errors / 51 warnings; i18n parity and audit OK. `npm run build` passed (offline font hook). `npm run perf:check` failed one row only, budgets unchanged, 4,649 inputs verified unchanged:

| Route | Budget KB | 4c9fe88b | 2328e546 | 410c8290 (controller log) |
| --- | ---: | ---: | ---: | ---: |
| /chat and /chat/[sessionId] | 1020 | 1000 OK | 970 | 957 |
| /settings | 840 | 127 OK | 120 | 120 |
| /knowledge-bases | 550 | 374 OK | 357 | 344 |
| /co-writer | 320 | 317 OK | 296 | 283 |
| /co-writer/[docId] | 515 | 420 OK | 399 | 386 |
| **reading session** | **1160** | **1199 FAIL** | **1172 (FAIL)** | 1159 (OK) |
| mastery session | 980 | 971 OK | 943 | 930 |
| root app shell | 390 | 295 OK | 293 | 288 |

Exact `npm run check` therefore exits non-zero on this build, and it has never exited 0 on any AVEN state on this machine: Slice 1's own record shows `check:fast` only. The reading-route budget is an open owner decision.

Evidence-picture hashes of run 2 (the capture code is unchanged since fix round 2; all 54 pictures checked programmatically for blank content, none):

- `companion-desktop/bob-locked.png`: `59a76860987b142416dcbe006be31409a74e3eb811aadc851e2dbb9400fe545b`
- `companion-desktop/denied-private-route.png`: `35bd6962e01e35dacd7155a7b1c7b9d813bb3992f25fef5707b14152cf686f8c`
- `companion-desktop/draft.png`: `df5bd9fe64e36469917479e41dfe386134344e784362b718bd3ce41b8e8b4529`
- `companion-desktop/layout-project.png`: `ac2fc22a6ca241de46dba0cb5d247119e1440f0f16953810a5f8ae06acbbe7f6`
- `companion-desktop/layout-safe-area.png`: `2c8bd80103e7acb208296b95fc814e033e156c270d8a2e917a0954d75dfa03df`
- `companion-desktop/layout-visual-viewport.png`: `45c0e7ad2c8fe879abb77d509125984906dd9e5efb7976af2bccf790bfe40058`
- `companion-desktop/layout-zoom200.png`: `cd5679637ffed15438cb5e5915195372ee4408f2bfb900daa02a663a5bd5852b`
- `companion-desktop/login-denied.png`: `d43f534fa6ae00c790e97cee377c49966ddb9716689695525054bea5658b7882`
- `companion-desktop/ordinary-chat.png`: `8af122d1ffbc727b5dbca0a7d0858adf7ac679e9c7176fe6895ff33fec64416e`
- `companion-desktop/reply-promoted.png`: `721c045e5fd4712b972b390febdb2b6bbb332d315c14c0944c16867007747db4`
- `companion-desktop/settings-handoff.png`: `44b444228859aa9cd03ae27ddbe68032456e6d9087ce0a90dae6860519270e87`
- `companion-desktop/settings-saved-de.png`: `06c3298130ed2c7d1cfc3b8f59da7be12c7b45fa7c398ac563ab65ba12174e4a`
- `companion-desktop/settings-saved-en.png`: `b32bef06be2651162662af30504b6b9e9518ea5bb41d8c973e8b51edaf03fe24`
- `companion-desktop/settings-saved-pl.png`: `da21ae13ba89a7df9ac97246105c83ad39b54a947dae1ef996d2d0dd37ec46ec`
- `companion-desktop/settings-saved-uk.png`: `bb948c2694cc0d3436f484037bc6130d1858457fdf5d477d48b8b51519eb9617`
- `companion-desktop/settings-unsaved-de.png`: `d45f719c3f03380c1bed35e6702b617e6617885f949eb6dcb77c414ee73de34a`
- `companion-desktop/settings-unsaved-en.png`: `52ea533e7883f87efdd58aa447bb6b58601d6d15fc101274b17c8e85a977a535`
- `companion-desktop/settings-unsaved-pl.png`: `c73130c5fe0ae30ddf0fa4b0121bba8838d13e36ba532fccddc06d2038786438`
- `companion-desktop/settings-unsaved-uk.png`: `3594a4af368d400c41db176345718d5e741ff6f7ead0bccefdb2c84cae355c6c`
- `companion-desktop/translated-de-1280.png`: `57b6aecfeafb2d1951fe4e7183a51ed8cca51390f5395ed31de8b219416bbb02`
- `companion-desktop/translated-de-640.png`: `9f3d3b2743b2eecfb43a784b0e83f4c186453758dab7285868da2a2f7763d11e`
- `companion-desktop/translated-pl-1280.png`: `55171c832054881c037c44351e2e1d40434771b0f85693d1b0d20c755ae5534c`
- `companion-desktop/translated-pl-640.png`: `d4fbd15858dcd8bcc248a8b29b5855342932fa04190d7d5a00c48158ce3a2d46`
- `companion-desktop/translated-uk-1280.png`: `cf1e2717e040372dce8680ffdadc34e68915e9232470437229870ece034e3d62`
- `companion-desktop/translated-uk-640.png`: `1759087d621c8941ca3c5f5f16dc59d5811c52e29b6ab29872770321acb7d7ef`
- `companion-desktop/unsent-native-row.png`: `f1ff5628a6e20987482e3e253e7d2fec16160548cdfa397fdd149145cf2c8083`
- `companion-desktop/utility-handoff.png`: `355a105b215ce75bde38c3fde23fc18546e9f92f47afac937ba0be842942c60f`
- `companion-mobile/bob-locked.png`: `f13ad211ed5d54d1f4da51a78d04dd57a76804ea4887dd42ee57690a9c164b2a`
- `companion-mobile/denied-private-route.png`: `f13ad211ed5d54d1f4da51a78d04dd57a76804ea4887dd42ee57690a9c164b2a`
- `companion-mobile/draft.png`: `60a18303c9f620dcf5f0997e47b53b3f423396e266338881200e44b8b4a4a6b0`
- `companion-mobile/layout-project.png`: `899e3430acf087a0b59c1226648512e6d65a4b1046c0bc6e7df9d3a0783a3d59`
- `companion-mobile/layout-safe-area.png`: `5203988f8835dbafc0fcc697e928669161013b93f48d38273aff053649c3198f`
- `companion-mobile/layout-visual-viewport.png`: `6cc74d7ae8e7ab14fc22ac56e05f84f642ab76e3035a81bc970fafe5fa7890a7`
- `companion-mobile/layout-zoom200.png`: `d14c13fc6c75fb9976b39fdd825103ca73a587961103e00f3795cd5a5631e48a`
- `companion-mobile/login-denied.png`: `a2dc37603801116c869bc54175388a9b15d6e9e782394fe460cb60b944e80177`
- `companion-mobile/ordinary-chat.png`: `e046279bd9e6d62cab6703a7e135987779f7c2525f11e564c1d26f9c9148249a`
- `companion-mobile/reply-promoted.png`: `0d4d5ea6380a613fce73110856b0ae235fab901f4f66e25706418c2af159aa3f`
- `companion-mobile/settings-handoff.png`: `14ea0b78ea0d4f43747742b4edf91f74db161ef5b4da8318d5468452c747f5fd`
- `companion-mobile/settings-saved-de.png`: `957942a50e53d2fa77c8a75a87f122b34c51ac5f86f86b093139dd999dd9700e`
- `companion-mobile/settings-saved-en.png`: `e9c2494149db1194a017a13b19390c76a2b7bf129cd982ebf3dc4a287baf5909`
- `companion-mobile/settings-saved-pl.png`: `b94785922c5642fea7c91aa0240218387fa3a337d55aa6f7e0c10ac63031437b`
- `companion-mobile/settings-saved-uk.png`: `091a7657ea77ee2d691179660d6672acac811424e96e3d22770938be6f497e9d`
- `companion-mobile/settings-unsaved-de.png`: `e119d7ff21091e134d98bf05d4341d8506fbeebc7762fe8cd8d0ecde90f61bf4`
- `companion-mobile/settings-unsaved-en.png`: `31edd3fbea6e96192dd9e02e2cc7e7224a51175c346ec3abe7605e8ef5cae168`
- `companion-mobile/settings-unsaved-pl.png`: `c738acf399c7e9f30d777d4412d272ea4891ee0c9b68184ee40725c1bc17567b`
- `companion-mobile/settings-unsaved-uk.png`: `893a22d0731fb134fd3e619d2d10a4f7657610ef17934a561ff20ad99dca7d9a`
- `companion-mobile/translated-de-206.png`: `2c5f25187239a26c8d68be69d2655776563e15b14744ece36a77867efdcab027`
- `companion-mobile/translated-de-412.png`: `140d3a7f9ad7087ebc77218c21fcaea395593af6f1031408aea4600529df035f`
- `companion-mobile/translated-pl-206.png`: `c9bbeeb8f4a00a799bfd7be4b820df362210fd70ba93705f0867b3dd9c2bfa0a`
- `companion-mobile/translated-pl-412.png`: `73724c017f9020cb9782f329b047b67893432855200ab40c04718ed5a62b5d2f`
- `companion-mobile/translated-uk-206.png`: `ef406ed23552e62b3433d2774c5ed2535ed16d07ff4695bba358c251e0771700`
- `companion-mobile/translated-uk-412.png`: `a08584e301bfbdb1649969a0c1cf9ce0651962695aa944acb3d3fd48b5cb238f`
- `companion-mobile/unsent-native-row.png`: `511e735e7da895be0ae73dda5ad7cc82bff482115fe61850b73da7de143326a6`
- `companion-mobile/utility-handoff.png`: `0c97fb1d736acef51e7d5eeced05969f71a702d711237febe4c80070630eb776`

Hashes (final evidence round), and the two files cited by the attribution:

- `final-layout-attribution-01.log`: `7145c0be35572998310e421b9f948eca5c0d1bb9bb4ffad0082089e05cdaaf6f`
- `final-layout-attribution.mjs`: `3c494a6eda73297e62e212e8c01692acf4005ade67102c3328acd4b205179878`
- `task-6-final-browser-regression.log`: `eedee6d6fe5be0411edfd892877b1b5be18838fd054475a7e058d68c302a5bd2`
- `task-6-final-companion-run1.log`: `fbc6d87c4d850f3f62c423c2c0f3d5d4b9dc821bb2d35230cb894ebbdd62a1fd`
- `task-6-final-companion-run2.log`: `80b327cacbda140a6b44c8c81d121358b051578ddeb3099e6f578fabab6a6830`
- `task-6-final-eslint.log`: `c758901865ab5dc2634aa97f8c7b4e0f24429421dda1d52605ecfa991d70df96`
- `task-6-final-full-check-offline-fonts.log`: `ec38b1082be79521a99ea375c024ed88fb05e3e096b97256796362637348db0f`
- `task-6-final-tsc.log`: `29c11de0b5611c590a7869f3a6577793f3e60fe1d7a9f4b0bc5ae9ef565b93fe`

Retained evidence of run 2: `task-6-evidence-companion-final/` with `task-6-evidence-companion-final-hashes.txt`.

## Whole-companion review summary

Two independent reviewers by lens. **Lens A** (product, authority, seams; `whole-review-A.md`): NEEDS FIXES, 0 Critical, 1 Important, 7 Minor. The Important was that a window refocus or tab return unmounted the host and destroyed the open panel, the draft and any recording even when the proof was unchanged; it is fixed at 4c9fe88b (hidden-and-inert instead of unmounting) and exercised by the new refocus step above. Authority model, no automatic microphone, send or speech, the single provider and the A12 changes were found sound. **Lens B** (preservation, contracts, evidence, inventory, performance; `whole-review-B.md`): APPROVED WITH RESIDUALS, 0 Critical, 5 Important, 9 Minor. Its five Important: (I1) the lazy module had no failure path, fixed at 4c9fe88b (a failed import resolves to an empty component); (I2) no evidence-provenance table, fixed by this file's provenance section; (I3) the closing section was stale, fixed below; (I4) the budget attribution was stated as fact while only route totals were measured, reworded here and corrected in `spec/web/tooling.md` by a dated paragraph; (I5) the preservation anchor is checkpoint 9e441321 and not 2328e546, stated above. **The fixes have not yet had their scoped re-review at the time of writing.** Parked residuals (controller ruling): a pre-action verify that exhausts its busy retries withdraws the companion until the next focus, route or account change; voice routes answer a momentary lock with the same 409 as a real change, so the copy can mislead; the unscoped `dt:chat:capability-config:<session id>` key; C5 N1 to N3 and C6 M15; four contracts from C1 and C4 edited in place rather than appended.

## Fix round 3 (re-review `task-6-fix2-review.md`, HEAD e5c15f7e)

Only the audit changed (fixture and runner untouched, so nothing else was rerun). It supersedes the "Fix round 2" statements about caps and about Bob's request cause below, which remain as the record of the previous audit state; the three fix-round-2 runs are evidence for that previous state, not for this audit.

- **N9 (caps).** `MAX_PROJECTION_503` and `MAX_BOB_DENIALS` are removed as pass/fail thresholds. The gate is functional: every wait for the launcher or panel must succeed without a reload (the audit has no reload recovery), so a projection read that exhausts the page's own two retries fails the scenario by itself. Reported per project: the raw 503 count and the longest streak of consecutive 503 answers to the companion projection read. The only numeric guard left is `RUNAWAY_GUARD = 50` on each, whose purpose is to detect a loop and not quality. Bob's denials keep their exact phase, method, path, status and reason allowlist; a second completed session-detail answer no longer fails the run.
- **M8/M9 (cause assertions).** They can now fail: Bob's pages must have made traced requests before the audit's navigation (so the trace is live), none of them may name Alice's session, any request that does name it must carry the `/chat/<alice id>` document and come after the audit's navigation, and a session-detail denial in the response ledger requires such a traced request. What was and was not observed: in all traced runs (six project runs of fix round 2, four of fix round 3) the session-detail request **did not fire** (`sessionDetailRequestsTraced` 0); the allowance for `bob: GET /api/sessions/<alice id> 404` is therefore verified by reading the code and by the re-reviewer's one failing run, not by observation of the new audit.
- **M10.** The live probe of Bob's availability read asserts status 403 and the detail `access_denied`.
- **M11.** Corrected description of the persisted entry below.

### Two consecutive `--phase companion-browser` runs on the final audit

| Run | Log | Playwright | Fixture summary | desktop: 503 / longest streak / projection answers / Bob denials / console | mobile: 503 / longest streak / projection answers / Bob denials / console |
| --- | --- | --- | --- | --- | --- |
| 1 | `task-6-fix3-companion-run1.log` | exit 0, expected 2, unexpected/skipped/flaky 0, 201.3 s | outbound 0, engine turns 8, patches restored | 1 / 1 / 62 / 3 (1 unreadable) / 484 | 7 / 1 / 68 / 3 (1 unreadable) / 502 |
| 2 | `task-6-fix3-companion-run2.log` | exit 0, expected 2, 0/0/0, 215.5 s | same | 3 / 1 / 65 / 3 (1 unreadable) / 484 | 2 / 1 / 63 / 3 (1 unreadable) / 481 |

Every project: engine turns 4, outbound 0, external 0, voice 0, canonical commands 0, reloads 0, `workspace/resources` 400 count 0. The longest 503 streak was 1 in all four project runs: every 503 was followed by a successful answer. Mobile run 1 had 7 raw 503 answers (above the former cap of 6, which would have failed it). Typecheck and lint of the final audit: `task-6-fix3-tsc.log`, `task-6-fix3-eslint.log`, exit 0, no findings. Retained evidence of run 2: `task-6-evidence-companion-fix3/` (hashes in `task-6-evidence-companion-fix3-hashes.txt`; the capture code is unchanged, the picture list above is from fix round 2).

Hashes (fix round 3):

- `task-6-fix3-companion-run1.log`: `91c68f70c2c87e5f70d62e6c785ac47eff9cf7ededb6ac185e49dd0677369db1`
- `task-6-fix3-companion-run2.log`: `29eb110c545d57357a81cf3ab18d4acc21e91c8f43ca2537716d58db67722026`
- `task-6-fix3-eslint.log`: `22c395a18fb0433978257a8eae580de0ea5c049fa333b936beae7e64b12ec147`
- `task-6-fix3-tsc.log`: `2527f3df008b87a308416ba1cba8185241e7cf386c47a411d675ed360bba38a4`

## Fix round 2 (re-review `task-6-fix1-review.md`, HEAD e1de430d)

Only the audit (`companion.audit.ts`) and the fixture teardown changed; no product or web source outside the audit changed, so **the full `npm run check` was not rerun** and `task-6-fix1-full-check-offline-fonts.log` remains its evidence (exit 1, the reading-session row only). The audit lives under `tests/e2e`, outside Vitest, the build and the performance budgets, and its type check and lint were rerun.

### Three consecutive final `--phase companion-browser` runs

| Run | Log | Playwright | Fixture summary | desktop: 503 / Bob denials (unreadable detail) / console errors | mobile: 503 / Bob denials (unreadable) / console errors |
| --- | --- | --- | --- | --- | --- |
| 1 | `task-6-fix2-companion-final-run1.log` | exit 0, expected 2, unexpected/skipped/flaky 0, 210.4 s | outbound 0, engine turns 8, patches restored | 6 / 3 (1) / 479 | 3 / 3 (1) / 493 |
| 2 | `task-6-fix2-companion-final-run2.log` | exit 0, expected 2, 0/0/0, 203.7 s | same | 1 / 3 (1) / 486 | 2 / 3 (1) / 482 |
| 3 | `task-6-fix2-companion-final-run3.log` | exit 0, expected 2, 0/0/0, 203.0 s | same | 1 / 3 (1) / 481 | 2 / 3 (1) / 501 |

In every project of every run: engine turns 4, outbound 0, external requests 0, voice requests 0, canonical commands 0, `workspace/resources` 400 count 0, reload recoveries 0. Legacy unrouted 404 reads per project 464 to 491 (all 13 pinned paths).

Earlier attempts in this round, all kept and none counted as part of the series: `task-6-fix2-companion-run1.log` (both projects failed at a new storage assertion: Alice's session id remains in browser storage after the account switch, see N1), `task-6-fix2-companion-series2-run1.log` (both projects failed: the page-side detail of Bob's availability 403 was unreadable and was compared against a live probe), `task-6-fix2-companion-series2-run2.log` (aborted by me mid-run because I edited the audit; not a result). The series was restarted from run 1 on the final code.

Other phases this round (fixture touched): `--phase browser` `task-6-fix2-browser-regression.log` exit 0, expected 2, unexpected/skipped/flaky 0, 80.8 s; `--phase http` `task-6-fix2-http.log` 38 passed; `--phase storage` `task-6-fix2-storage.log` 171 passed; tsc `task-6-fix2-tsc-final.log` and eslint `task-6-fix2-eslint-final.log` exit 0, no findings. (An intermediate tsc/eslint pair for an earlier audit state was superseded and deleted by mistake; the final pair above covers the final file.)

### N1: why Bob's page asked for Alice's session, and the persisted state found on the way

Cause, from the request trace (CDP `Network.requestWillBeSent` with document URL and initiator, recorded as `bob request trace` in every run): every Bob-phase request to `/api/sessions` or `/api/responsibilities/v1/availability` is issued by `apiFetch` (`shared/api/client.ts`) from a script on the page's own document, and **all requests that name Alice's session come from the document `/chat/<alice session>` after the audit itself navigated Bob there** (`page.goto(chatUrl(sessionId))` in the account-switch step); the requests made earlier by Bob's own `/chat` pages (before that navigation) named none (asserted, so a state-driven request would fail the run). Whether the session-detail request (`GET /api/sessions/<id>`) fires before the lock screen replaces the page is timing: it fired in the re-reviewer's run and in none of the six traced project runs here. The server's 404 "The workspace is no longer registered for this user." is the correct denial (the live probe of Bob against the session list and detail routes returns that reason, asserted).

Persisted client state does cross principals, but it did not cause the requests. After the account switch `localStorage` still contains `dt:chat:capability-config:<alice session id>`, written by the legacy chat page (`web/features/chat/components/ChatWorkspace.tsx`, `capabilityConfigStorageKey`). It stores the Quiz, Visualize and Research form configuration and a confirmed flag; in general use that can include free-text fields such as `topic` and `paper_path` (`web/lib/quiz-types.ts`); in the audit run it held defaults (the audit only asserts that the sent message text is absent from storage, not that the value is default). The key is client-local, not scoped by principal and not cleared on logout; Alice's failed-submission markers, by contrast, are namespaced by her principal. It is pre-existing: introduced by commit 4910fcd0 (2026-09-01) and untouched by C1 to C5. **Defect outside the C6 paths, Low severity, recorded for the owner and not fixed here:** the next account on the same profile can read the key (naming an opaque session id) and, by opening that id, would be shown the earlier account's form selections, while the server still answers 404 for the session itself. Reproduction: sign in as account A, open a conversation (`/chat/<id>`), sign out, sign in as B, read `localStorage`. Suggested fix for the owner: namespace the key by principal and ignore the legacy key.

The audit allows exactly `bob: GET /api/sessions/<alice session> 404`, `bob: GET /api/sessions 404` (verbatim reason) and `bob: GET /api/responsibilities/v1/availability 403` (fix round 2 bounded them to 4 together; fix round 3 replaced that bound by a runaway guard of 50); page-side details that the browser could no longer read (the page navigated away; 1 per project per run) are counted and not compared, readable ones must equal the oracle.

### N2 to N8

- N2: the 13 expected unrouted legacy paths are pinned in the audit; a 14th unmounted call fails the run (it would be unexplained).
- N3: Bob's availability 403 is bounded (the four-denial cap) and its detail must equal what the real route answers Bob in a live probe (`access_denied`), when readable.
- N4: the remaining timers are four, all bounded and commented: three negative-proof settles ("nothing happened" has no completion signal: 1,000 ms for the known-absent draft write, 500 ms in each of two conditional-write proofs after a positive wait on the forced account check and a read barrier on the store, 500 ms after the gated socket opens) and one 300 ms plumbing wait before the final accounting. The gated-socket step now asserts that **no socket exists on the page while gated** and that exactly one appears after release; what that proves is that the gate held the connection until released and that the adapter then wrote no start frame, no engine turn and no session row. The native "Not sent" row remains the evidence that the text was kept.
- N5: the stale isolation numbers, the driver hash and the two controller logs are corrected in this file (hashes below).
- N6: the default teardown prints "owner closed" only after `owner.close()` succeeded, as before; storage 171 and HTTP 38 pass.
- N7: the identity wrapper `recover` is removed.
- N8 (superseded by fix round 3 above): the projection 503 count per project was capped at 6 (one access cycle can answer three times; two exhausted cycles); observed per project across runs: 1, 3, 4 (earlier) and 6, 3, 1, 2, 1, 2 (this series; the first desktop run reached the cap exactly). The count is reported each run (table above).

## Companion scenario evidence (fix round 1 run `task-6-fix1-companion-browser.log`)

Exactly two Playwright projects, `companion-desktop` (Desktop Chrome, 1280x720) and `companion-mobile` (Pixel 7, 412x839), one worker, zero retries, one scenario each as `test.step` blocks.

| Counter (per project) | desktop | mobile |
| --- | ---: | ---: |
| engine turns (1 panel Send + 3 ordinary-composer Sends for the IndexedDB steps) | 4 | 4 |
| outbound attempts / external requests / voice requests / canonical commands | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| **reload recoveries** (the audit has no reload recovery any more) | **0** | **0** |
| HTTP 503 on the companion projection (retried by the page itself, see below) | 1 | 3 |
| `workspace/resources` 400 (cap 4) | 0 | 0 |
| legacy unrouted 404 reads | 475 | 456 |
| console errors | 487 | 466 |

Every non-2xx answer is recorded with phase, method, path, status and detail and itemised in `observations.json` (`non-2xx responses itemised`). The audit fails on anything outside four explained classes: (a) a GET of a path no mounted router serves, **proven per distinct path after the scenario by probing it: all 13 return exactly `404 {"detail":"Not Found"}`** (`/api/capabilities/registered`, `/api/courses`, `/api/dashboard/suggestions`, `/api/knowledge-bases/list`, `/api/mastery-paths/topics/index`, `/api/partner-groups`, `/api/partners`, `/api/reading/workspaces/index`, `/api/subagents/connections`, `/api/subagents/settings`, `/api/system/status`, `/api/system/update`, `/api/tools`); (b) the projection 503; (c) the capped `workspace/resources` 400; (d) Bob's exact denials in the account-switch step: `GET /api/sessions` 404 twice with the native reason "The workspace is no longer registered for this user." (asserted verbatim) and `GET /api/responsibilities/v1/availability` 403 once. A 401, 403 or 404 on any mounted route during Alice's flow now fails the run.

Console errors: 487 (desktop) and 466 (mobile). The browser logs "Failed to load resource ... 404 (Not Found)" for each unrouted legacy read above; the eight most frequent kinds, all of that form, account for 378 (desktop) and 362 (mobile) of them (`/api/courses` 67/64, `/api/mastery-paths/topics/index` 63/61, `/api/reading/workspaces/index` 61/60, `/api/partners` and `/api/partner-groups` 53/51 each, then `/api/capabilities/registered`, `/api/knowledge-bases/list`, `/api/tools` or `/api/system/update` at 25 to 27). The itemised non-2xx API answers total 479 (desktop) and 462 (mobile); 8 and 4 console errors are not attributed to a listed kind because only the top eight kinds were retained. `pageerror` count 0. The fixture mounts only the five real routers, so the page's other shell reads 404; they are not stubbed.

HTTP 503 on `GET /api/settings/llm-options?companion_workspace=`: the server's non-blocking account-policy lock answers 503 when busy (deliberate, Slice 1 ruling 6). With controller commit f62ad903 the page repeats a 503 at most twice (300 ms, 1 s). In the final run the answer was seen 1 time (desktop) and 3 times (mobile) and **no wait needed a reload**; in the dev loop with the same code, 3 per project and again no reload. Mobile's 3 answers are not attributed to individual retry cycles by the audit; they are reported, not hidden.

Steps and what they establish:

- Probe of the loopback instance and the profile marker; foreign HTTP/WebSocket canaries refused; logged-out private route redirects to login with no launcher; unauthenticated options request is 401.
- Native login; Settings and one utility route (`/profile`) each show exactly one launcher and the explicit handoff dialog with no composer, no socket and no sessions write; the handoff opens the workspace dialog ready once (the `companion=open` hint is consumed) with the query `companion_workspace=<requested workspace>`.
- Model choice: the picker is natively preselected to the granted pair; the audit then chooses "Choose a model" (empty) with text typed and asserts Send is disabled, chooses the pair and asserts Send is enabled (`model choice required` observation). Model choice visible ("Deterministic model · Evaluation profile"), missing speech reasons, no Record or Play control, tracking link with the scoped href and zero extra canonical stream or command on open.
- Focus: autofocus on the draft, trapped Tab cycle, Escape closes; after a launcher click focus returns to the launcher, after a hint-opened panel it returns to the page composer (never to the document body).
- Type, edit and Send: exactly one real `start_turn` frame (content, workspace, `llm_selection`, submission id, no attachments), DONE received, one engine turn; own-BIND promotion to `/chat/<id>` reopens the panel with the reply and an empty editor.
- Responsibility link, workspace switch and return (panel draft dropped, never revived, not in any browser storage), account switch and back (Bob has the native "Feature locked" screen, no launcher, 403/404 on Alice's session and projection; Alice's saved draft untouched; Alice back sees a closed panel and the native reply).
- Layout at the project size and at the 200% equivalent (640x360 and 206x419): Close 44x44, Send 66x44, launcher 46x46 CSS px; each control inside the dialog and owning the point at its centre; no overlap at the project size; no horizontal page overflow; Chromium's safe-area override with a 34 px bottom inset gives dialog padding-bottom 34 px; a non-hardware visual-viewport reduction (height halved) leaves the dialog inside the viewport and the field and Send reachable by scrolling. Record's target is not measurable because the control is absent without speech-to-text.
- Saved and unsaved Settings toolbar beside the launcher (three buttons, no overlap, inside the viewport) in German, Polish and Ukrainian, and the translated panel at both sizes with no child outside the dialog and no horizontal scroll inside it.
- Send, then minimise at once, then leave the page before a deliberately gated physical write: no `start_turn` frame, no engine turn, no session row; the text stays in the native conversation as "Not sent / Retry / Discard unsent draft" and the user discards it.
- Real-Chromium IndexedDB (A7), draft store `deeptutor-workspace-drafts` v1: no write on a known-absent record; a real workspace switch produces one revisioned CAS put, one transfer put and one delete (revision is a UUID v4, source key absent); a later lifetime restores without patching; the round trip creates a new revision and one copy; a legacy unversioned record is restored unpatched and cleared by exactly one delete at admission; a second document's same-text rewrite (new revision) and a delete-and-recreate each leave the newer record untouched (0 deletes). Not exercised: failed or unknown IndexedDB restore, and a deferred replacement principal or path (these need timing control a real browser does not offer).

Screenshots (login inputs masked, synthetic data, scoped output paths, Next development badge hidden, **fallback font**) and observation files of the last of the three final runs are retained privately in `task-6-evidence-companion-fix2/results/*`. Every capture first requires a visible landmark of the real content. All 54 pictures were checked programmatically for blank or near-uniform content (none). Hashes (fix round 2, run 3):

- `companion-desktop/bob-locked.png`: `59a76860987b142416dcbe006be31409a74e3eb811aadc851e2dbb9400fe545b`
- `companion-desktop/denied-private-route.png`: `35bd6962e01e35dacd7155a7b1c7b9d813bb3992f25fef5707b14152cf686f8c`
- `companion-desktop/draft.png`: `7b07cfe77171f85361193c15da654f5887cfc215ff30620a021022cd93b110e4`
- `companion-desktop/layout-project.png`: `26afc3e0f3d639fd6bc65dc67e3e9ea54f06e06f4ef177c1ba30d7e4c21cd85c`
- `companion-desktop/layout-safe-area.png`: `019c45b906ba85951478df4f4e27a628d741d8320daaa95e74eab0c93a76a548`
- `companion-desktop/layout-visual-viewport.png`: `553d3d73a393f757a904991b9260a5a0a6e36d492ea8c42f5b2c10d323d71b48`
- `companion-desktop/layout-zoom200.png`: `cd5679637ffed15438cb5e5915195372ee4408f2bfb900daa02a663a5bd5852b`
- `companion-desktop/login-denied.png`: `d43f534fa6ae00c790e97cee377c49966ddb9716689695525054bea5658b7882`
- `companion-desktop/ordinary-chat.png`: `b4b8a3a15a8a5ce05215442d4f718375df2a19787f374a7ad2a344c81dfce963`
- `companion-desktop/reply-promoted.png`: `91352880245ee30c79532e00a3e995c15a7c3c780991739a5b827388aaaa1e64`
- `companion-desktop/settings-handoff.png`: `667ece37b9b0245c2a38c46047ae1a553061a43ae310d154e4c0c07fddd1e1ea`
- `companion-desktop/settings-saved-de.png`: `06c3298130ed2c7d1cfc3b8f59da7be12c7b45fa7c398ac563ab65ba12174e4a`
- `companion-desktop/settings-saved-en.png`: `c84bc874601f4a85dbb5c0201b08669d655b9317d3af59925015c4e74e4a4e5a`
- `companion-desktop/settings-saved-pl.png`: `da21ae13ba89a7df9ac97246105c83ad39b54a947dae1ef996d2d0dd37ec46ec`
- `companion-desktop/settings-saved-uk.png`: `bb948c2694cc0d3436f484037bc6130d1858457fdf5d477d48b8b51519eb9617`
- `companion-desktop/settings-unsaved-de.png`: `d45f719c3f03380c1bed35e6702b617e6617885f949eb6dcb77c414ee73de34a`
- `companion-desktop/settings-unsaved-en.png`: `52ea533e7883f87efdd58aa447bb6b58601d6d15fc101274b17c8e85a977a535`
- `companion-desktop/settings-unsaved-pl.png`: `c73130c5fe0ae30ddf0fa4b0121bba8838d13e36ba532fccddc06d2038786438`
- `companion-desktop/settings-unsaved-uk.png`: `3594a4af368d400c41db176345718d5e741ff6f7ead0bccefdb2c84cae355c6c`
- `companion-desktop/translated-de-1280.png`: `1bbc9a86415678ced3133ff327b51c108e9a19998d374ea21238e2121efb6f96`
- `companion-desktop/translated-de-640.png`: `e4c17c06bee545da8bf12666ac64d4635d86cd612bac73529bca8ac59d9a58c1`
- `companion-desktop/translated-pl-1280.png`: `6d9c5adf3cd409877a46038657f974d318bf237dda871e490d537a8ed41f328b`
- `companion-desktop/translated-pl-640.png`: `35ee6d2824ffa145adf7d3ae3628c71d3000c2eee51627b7097ed132ae034fee`
- `companion-desktop/translated-uk-1280.png`: `d63b2dc8e2f82b24b765784600e20d5b18ac845e77534fed155faca10e8495bd`
- `companion-desktop/translated-uk-640.png`: `1759087d621c8941ca3c5f5f16dc59d5811c52e29b6ab29872770321acb7d7ef`
- `companion-desktop/unsent-native-row.png`: `f1ff5628a6e20987482e3e253e7d2fec16160548cdfa397fdd149145cf2c8083`
- `companion-desktop/utility-handoff.png`: `83d0cee39147c13d97d9e86d2526c55799a57d8e3f871e19f5a10e920fc701d5`
- `companion-mobile/bob-locked.png`: `f13ad211ed5d54d1f4da51a78d04dd57a76804ea4887dd42ee57690a9c164b2a`
- `companion-mobile/denied-private-route.png`: `f13ad211ed5d54d1f4da51a78d04dd57a76804ea4887dd42ee57690a9c164b2a`
- `companion-mobile/draft.png`: `8a395e43c7c0ecc9a7189002045008398e82d493d2fa98718c0f7d108fc50fe0`
- `companion-mobile/layout-project.png`: `3076ec88e04c38da279426cf4826a6bb1a7fc8755749b35e95c5b9ea14543cbb`
- `companion-mobile/layout-safe-area.png`: `5203988f8835dbafc0fcc697e928669161013b93f48d38273aff053649c3198f`
- `companion-mobile/layout-visual-viewport.png`: `6cc74d7ae8e7ab14fc22ac56e05f84f642ab76e3035a81bc970fafe5fa7890a7`
- `companion-mobile/layout-zoom200.png`: `d14c13fc6c75fb9976b39fdd825103ca73a587961103e00f3795cd5a5631e48a`
- `companion-mobile/login-denied.png`: `a2dc37603801116c869bc54175388a9b15d6e9e782394fe460cb60b944e80177`
- `companion-mobile/ordinary-chat.png`: `3a35cf639930fd79cc30cbddf26ce20153a42a275b6bde3a25f3a92b9b3ebc59`
- `companion-mobile/reply-promoted.png`: `e3fb02c6eb1982309f4679bfd4a64a6d1dd264229a23c30d3e915d8cc288d8fb`
- `companion-mobile/settings-handoff.png`: `32f762d2ef8a5000ccc861d6594ce492f49cb3e4f1d479b055f000143a725d93`
- `companion-mobile/settings-saved-de.png`: `957942a50e53d2fa77c8a75a87f122b34c51ac5f86f86b093139dd999dd9700e`
- `companion-mobile/settings-saved-en.png`: `c586d00ac0870c3b4511c14e0b3b8888cea96c4f5a90ae3015189284199f1aff`
- `companion-mobile/settings-saved-pl.png`: `696e4cc65dd6ea9cfbd7b335a968391fe68c6fc1158016c267d486e32a47d15d`
- `companion-mobile/settings-saved-uk.png`: `091a7657ea77ee2d691179660d6672acac811424e96e3d22770938be6f497e9d`
- `companion-mobile/settings-unsaved-de.png`: `e119d7ff21091e134d98bf05d4341d8506fbeebc7762fe8cd8d0ecde90f61bf4`
- `companion-mobile/settings-unsaved-en.png`: `31edd3fbea6e96192dd9e02e2cc7e7224a51175c346ec3abe7605e8ef5cae168`
- `companion-mobile/settings-unsaved-pl.png`: `c738acf399c7e9f30d777d4412d272ea4891ee0c9b68184ee40725c1bc17567b`
- `companion-mobile/settings-unsaved-uk.png`: `893a22d0731fb134fd3e619d2d10a4f7657610ef17934a561ff20ad99dca7d9a`
- `companion-mobile/translated-de-206.png`: `2c5f25187239a26c8d68be69d2655776563e15b14744ece36a77867efdcab027`
- `companion-mobile/translated-de-412.png`: `140d3a7f9ad7087ebc77218c21fcaea395593af6f1031408aea4600529df035f`
- `companion-mobile/translated-pl-206.png`: `c9bbeeb8f4a00a799bfd7be4b820df362210fd70ba93705f0867b3dd9c2bfa0a`
- `companion-mobile/translated-pl-412.png`: `73724c017f9020cb9782f329b047b67893432855200ab40c04718ed5a62b5d2f`
- `companion-mobile/translated-uk-206.png`: `ef406ed23552e62b3433d2774c5ed2535ed16d07ff4695bba358c251e0771700`
- `companion-mobile/translated-uk-412.png`: `a08584e301bfbdb1649969a0c1cf9ce0651962695aa944acb3d3fd48b5cb238f`
- `companion-mobile/unsent-native-row.png`: `615869fafba4252b3a7cbc55d074f71831d6a2c96dfc81aebbb9782f47719180`
- `companion-mobile/utility-handoff.png`: `37d004c474cd28ca993643d433ee8b4ae1a69b1f7538d5efab84001f0a82218f`

Other retained evidence hashes: `task-6-evidence-companion-fix2-hashes.txt` (fix round 1 pictures: `task-6-evidence-companion-fix1-hashes.txt`) (observations, `playwright.json`, `companion-fixture-summary.json`, `next.log`, `backend-1.log`).

## RED and GREEN honesty

The recorded RED for the new phase was structural: with `companion.audit.ts` temporarily absent the phase exits 1 with Playwright `expected 0` (`task-6-companion-browser-red-01.log`). That demonstrates "a missing project or fixture is a failing run" as the brief requires; it is **not** a behavioural RED of a product assertion. Behavioural failures met while building the audit (a transient 503, hint-opened focus, strict-mode locators, a disabled-button hit test, scrolled-content overlap, Bob's lock screen, the final isolation assertion) were scratch-loop failures and, for the last, the retained log `task-6-companion-browser-green-02-final.log`. In fix round 1 the first runs of the strengthened audit failed at the new itemisation (unclassified 404 reads, Bob's real denials) before the exact rules were written; those scratch runs are not separate logs.

## Observations and open items (none fixed here; C1-C5 source is the controller's)

1. **Reading-session budget** above: open owner decision.
2. **Projection 503** retried by the page; still visible 1 to 3 times per project under ordinary load (above).
3. **Development-mode overlap.** Next's development badge is configured bottom-right and sits on the fixed launcher, intercepting pointer events in development mode only; the audit hides it. Production builds have no badge.
4. **`workspace/resources` 400.** It answered 400 twice in one earlier run (`task-6-companion-browser-green-02-final.log`) and was 0 in the later runs. The route turns any `WorkspaceError` into 400 (`deeptutor/api/routers/workspace.py`, `resource_catalog`); the cause was never captured then, so "workspace busy" was an inference, not evidence. The audit now records the response detail, caps the count at 4 and lists it separately; the cause remains unknown.
5. **Focus after a hint-opened panel** returns to the page composer, not to a launcher (none was clicked); after a launcher click it returns to the launcher.
6. Not verified (not practical without bending the fixture rules): the denied-intermediate-route variant that needs a staged own-BIND record (the window before the page's own navigation is a few milliseconds and cannot be gated); Record's 44 px target (the control is absent without speech-to-text); Cancel (the deterministic leaf completes immediately). Close 44x44, Send 66x44 and the launcher 46x46 CSS px are measured on both projects. Also not exercised: failed or unknown IndexedDB restore, a deferred replacement principal or path, the Windows behaviour of the runner edits, and the pinned Chromium 143 build.

## Runner and fixture changes made for Linux and for the companion phase

`qualified_interpreter` keeps the existence check but does not dereference the virtual-environment link on POSIX; `TMPDIR` joins the allowlist (the fixture requires its home to sit in the process temporary directory) except for the Playwright child of **both** browser phases (original and companion), which runs without it because Chromium's profile socket path is limited to 107 bytes; `PW_CHROMIUM_PATH` is the only added pass-through variable; `project_files(env, full=False)` adds the approved untracked `create` rows of the public inventory (no untracked-tree scan); `next_inputs(env, evidence, full=True)` projects the whole tracked tree for the exact check; the companion phase uses a 3,072 MiB Next worker heap (1,536 MiB restarted the worker while compiling /chat and /settings) and the empty font mock. Windows behaviour of the existing code paths is unchanged by construction but was not executed here.


## Isolation and cleanup

Each run created a new owned home that was verified, torn down and removed (`Removed owned evaluation home` in every log); process groups for backend, Next and Playwright were confirmed stopped with no forced backend cleanup. Working-tree frontend inputs were hashed before and after (1,037 for the browser phases, 4,649 for the full check) and were unchanged. No real `.env`, `data/`, `multi-user/` or credential was read; no dependency, `package.json` or lockfile change; no install or download. Chromium's temporary profile used the operating system's default temporary directory and was removed by Playwright. Installed `node_modules` caches may have been written through the symlink (ignored directories).


## Earlier run (commit e77efc41), kept as history

The first complete result: companion phase `task-6-companion-browser-green-03-final.log` exit 0 (expected 2, 383.2 s), after `task-6-companion-browser-green-02-final.log` failed on two `workspace/resources` 400s; the full check then failed `perf:check` on six rows (/chat 1088, /co-writer 412, /co-writer/[docId] 516, reading 1287, mastery 1058 and the shared layout growth of about +115 KB), which the lazy loading corrected except the reading row. Those logs are retained and are not superseded as evidence of what happened then.

## Logs (SHA-256), fix round 3

- `task-6-fix3-companion-run1.log`: `91c68f70c2c87e5f70d62e6c785ac47eff9cf7ededb6ac185e49dd0677369db1`
- `task-6-fix3-companion-run2.log`: `29eb110c545d57357a81cf3ab18d4acc21e91c8f43ca2537716d58db67722026`
- `task-6-fix3-eslint.log`: `22c395a18fb0433978257a8eae580de0ea5c049fa333b936beae7e64b12ec147`
- `task-6-fix3-tsc.log`: `2527f3df008b87a308416ba1cba8185241e7cf386c47a411d675ed360bba38a4`

## Logs (SHA-256), fix round 2

- `task-6-fix2-browser-regression.log`: `c311f8fe52a9ed3cd6bfda7f48fc8630727eef07b26b93f5bbf33e30e35933e8`
- `task-6-fix2-companion-final-run1.log`: `295d8549f81c51d453df6a0d38fe022706426d68dae956da8a4ac96ac2795d6d`
- `task-6-fix2-companion-final-run2.log`: `6904066197fc83d7d1bb67daa0be17b8145ff48d06242953bbc5c32a0280854f`
- `task-6-fix2-companion-final-run3.log`: `9d3ba918302e4b40af030fd4edce8d4c0309189b5cfb15a89f7932a5df5af425`
- `task-6-fix2-companion-run1.log`: `0f3c4f37cf597c0df7f8e9bccb2b76ce787265ba6f3688ad00a8bef6d3ad2dfb`
- `task-6-fix2-companion-series2-run1.log`: `85d80ae6709042183189a0ad94744b9c106f7edac2fa9c7e005427b8f93ef454`
- `task-6-fix2-companion-series2-run2.log`: `99ed6a94772a778f7204a5310d15c0021266b8cae379f59205fdf58ee81f51df`
- `task-6-fix2-eslint-final.log`: `6abfb8ff300592e06cd8a55e4ccea0c9deca24d0b6429af6745d9c4b6941a522`
- `task-6-fix2-http.log`: `cdefb1e403f59f812fa4eabfeb9b5ac5f64d9b12e7a62b7eb82aa2c4babc93a9`
- `task-6-fix2-storage.log`: `94c22837b6e31d7eeff10742283b18d413a29207fb67c672bb132295e54f4fae`
- `task-6-fix2-tsc-final.log`: `0d8a1f85d55dcdaeaa977e9bbbba6b5072f4b8638887d0430df48234a0eac5d8`

Controller logs cited and the private scripts:

- `final-baseline-perf-410c8290-01.log` (controller): `c8edffed57ec36350886ce87636c4532445464c1279b39665c62ddbb923ef1c9`
- `final-fixA-buildperf-01.log` (controller): `37b0f19acfb7c4ddd4463a650a641734f64a1ebfc07e3f404b4f97171faff1ad`
- `task-6-check-driver.py` (with `--offline-fonts`): `2bca622eee052932c1fb45f163dca93dd92a1ef3a63b2620d9204f97bfd63e96`; `task-6-baseline-perf.py`: `e61b27fb9f05001fcf2cb8e136f6d974967fd5403fe0c661687577a8ce8b930f`

## Logs (SHA-256), fix round 1

- `task-6-fix1-browser-regression.log`: `4cec1588523224f49b7c98fdaabf8ff90d39ee6584aa294fc084a326535ab8ed`
- `task-6-fix1-companion-browser.log`: `8cafbadf07b4609f7ecbc431ba451871686192958aca593604926f4359d5ebec`
- `task-6-fix1-eslint.log`: `719156f9282f8a4b64e25a919dfd99f8f299509d3901061d9ab626e709f64f94`
- `task-6-fix1-full-check-offline-fonts.log`: `8e01b32ecb8ab573fa3fb11150632460201548919d3574f6a86fc93a21c3ca73`
- `task-6-fix1-http.log`: `f1aeb50415fcfb32aee251fb596888e8247731192b88cffe684509a6ae3ecb2c`
- `task-6-fix1-model.log`: `e6f629b888f03f8926d4df1c8c069351723bf81f4eb3d12ba85d26cc33f27e75`
- `task-6-fix1-storage.log`: `0af17b2a2a365c1228dfbac40d157f511417cfe19d5e3553045282a290822eae`
- `task-6-fix1-tsc.log`: `2496a64ff30a1238e50fab402fdd3aca350ee65441ab3016dfc009122dcee613`

## Logs (SHA-256), earlier run

- `task-6-architecture-01.log`: `f17fa245e47a915008e4e3fc49ea6c4afc33639d0e49c5ed59cc8aaa5f2944d9`
- `task-6-baseline-perf-2328e546-01.log`: `4f75424ba9a06d77a191b0dec5e952b6285ee536930e3863152c90f4157395f1`
- `task-6-browser-regression-01.log`: `5c6dffe81102b6ec6c0631afbccf6f658fcf95c0e63690671367a96ff6eda177`
- `task-6-browser-regression-02-final.log`: `34c45cba03fceeb19ed8d7e89cac1e822fa248295bca095baad5f6bce92ccebc`
- `task-6-companion-browser-green-01.log`: `af6fd008d917caed04a8a9720cb8cbd193ff717d96bb45ae16401537d4956641`
- `task-6-companion-browser-green-02-final.log`: `34f94de29b9533de183869cc01cde7a51d6f3a8099509c885da10c69f6bc5fc0`
- `task-6-companion-browser-green-03-final.log`: `c33f3d3acc801dc931dc8dc6a00a7107f1952b86776059a4157048d95b62cb60`
- `task-6-companion-browser-red-01.log`: `a0f91d87a4d3c26f38bec9b646cb1b5c9bbfe0f040ec7f8cf829365c230d9bed`
- `task-6-contracts-check-01.log`: `ab89bf17750c8ed32ff0626a44bef1e9eed44e69278f16f6ceb5ce445e66f50b`
- `task-6-eslint-01.log`: `15e9beee3c70a93a1a23ab26437e50d2f70ce371fbd052b5bb09334a2e46fbcb`
- `task-6-eslint-02.log`: `51b908c8d4197885feec38cf32c08b0ed43d2159b624ffe49d4a8535bf705db5`
- `task-6-full-check-01.log`: `ef02e6d8e27ca7f0ccbd5065ba4900e7ab96a373c4e5834554bab809bfb090be`
- `task-6-full-check-02-offline-fonts.log`: `10edbb231a3e90c8615d824c764621da4de5184b7dc105a4f12150a957563d80`
- `task-6-green-runner-storage-01.log`: `659652bcc322c90fbfc620079c1ee3e6da165bd2c5310bd162d566a78331330b`
- `task-6-http-01.log`: `c4e8cc9e67714736136811f7283d131f2a808a4102dfabec99e7a3c2c3e7cb88`
- `task-6-http-02.log`: `8688b3bb46c0ae8a1cb9a100ed79d181b82a4e118221f825f5cdb1022b262e23`
- `task-6-model-01.log`: `295e567b2c59a15ef8440f50959009012bf63d23690916b315be2dfd3c8ee581`
- `task-6-red-runner-symlink-01.log`: `2d44cfabbb18a7c78eca22e074abd15e8174e17d93c2735eb4a5214820d20007`
- `task-6-storage-01.log`: `90039250ed71d3f83e0533a03647a2aedb79b16ff96b6969fd83ce0ca04df9bb`
- `task-6-tsc-01.log`: `aa3e5a6f027e0dc6b2cad8b3a14f3ec93945d331531f1b6b65659f5ad58c5d0c`
- `task-6-tsc-02.log`: `eddd05d9ab3e31d266083c513befcbb4b1e773996286693ad5ae9f37a6ae4af4`

## Rulings

Every `progress.md` line containing `Ruling:`, in order, verbatim (24 lines). Where a line states a cost it is part of the line; no cost was added or removed here.

1. Ruling: adapt the skill Task-N extraction privately because approved immutable plan headings are C1-C6; retain exact prose/globalconstraints/inventory/verification and attach the C3 physical-transport supplement to C3. Original approved artifact bytes remain exact. Cost: custom extraction must be checked against source task boundaries and paths before dispatch.
2. Ruling: reviewed A1 adds deny-only optional expected_principal/expected_workspace plus explicit raw dt_workspace upgrade binding, bounded256/multiplicity/current native equality before accept, and guarded explicit workspace check before reservation. Pin matching guarded runner/socket generation or safely replace idle unbound runner; no extra runtime or v2frame/schema change. Independent transport-scope-preflight-report.md approves from source; public companion_interaction_amendment_01_2026-11-12.md records rationale and3extraC3modifications. Effective50=11C37M2regenerate; frozen47/design/plan/approval exact. Cost: coordinatedbackend/webqualificationonly, stale/unboundconnection recovery, no mixed-version assurance. No code until Slice1gatecloses.
3. Ruling: A2 requires readonly owner/catalog/currentCodexaccount inspection across7additional existingpaths, replacingunapprovedv1two-pathproposal. Preserveoneownerdecision,lexicalunsafeancestorchecks,generation0andstablegenerationaccountmatching,protectedstorepriority/legacysettlementraces,eligiblepersonalrows andlegacydefaults; no ensuring/factory/relocation/authlock/chmod/client/probe. Independentv2pre-editreviewapproved, parentbeforebytescaptured; publicamendment02durable. Cost: unstable/unsafe/unreadable statecanwithholdpersonalmodelpendingfreshinspection; sampledunderexistingwriterprotocol,notnewcrossprocesstransaction.
4. Ruling: knownnativeOpenRouterTTSfallbackadapter is unsupportedforcompanioneligibilitybecauseitcanPOSTspeech thenautopostchat audioonerrors, violatingapprovedno-paidfallback. ReturnnullTTSproof/refuseguardedrequest; STTindependent andunguardedlegacyunchanged. Cost: thatTTSbindingrequiresseparatereviewedsingleattemptsupport/qualification; noautomaticreplacement/providerpreferencechange. Sourceadapters/openai_compat.py170-192verifiedparentandimplementer; withinoriginalC1selection/tests/docs scope.
5. Ruling: A3 adds only existing spec/backend/services/config.md toC1foractualModelCatalogService snapshot/exact-resolution ownership, confirmedsourceandindependentmodel-catalog-owner-amendment-review.md. Preservefullbeforebytes andappenddatedinterfacecontract; consumerAPI/voicedocsinsufficientowningboundary. Parentpinnedbeforecopyandpreserved19pathmanifestpre-A3. Cost: onedocupdateonly,noproduction/API/schema behavior; effective58=11C45M2regenerate/C1twenty. Original47andpriorA1/A2 frozenrecordsunchanged; publicamendment02datedsupplement recordslatestcount.
6. Ruling: A4 adds existing grants.py andlearning_access.py toC1forsharednativevalidatednon-ensuringgrant+identity/preset cut underNONBLOCKINGG, becausevoicecanholdactivity. Samecapturedgrantfeedspolicy/options; missing/disabled/unverifiableordinaryidentitywithholdsaccess, pureexistingidentityreadpreserveslearnerfallbackwithoutrepair. Legacyreaders/writersunchanged; owncontract/tests alreadyallowed. Independentfix1-grant-inspection-review.md approved; parentcopiedbothbeforebytes intoinitial/fix1/globalbaselines/preserved20manifests. Cost: busynativestatecanwithholduntilfreshcheck,noblockinglockorder/newauthority/schema; effective60=11C47M2R/C1twenty-two. Publicamendment02supplementrecords.
7. Ruling: A5adds optionalforce refresh toexistingfetchAuthStatus, bypasscompleted5scache withoutfalseprincipalnull boundary, sharingcurrentgenerationinflight/retainingrealboundaryretirement anddefaultbehavior. Additional3C2M auth.ts/auth-status-singleflight.spec.ts/actuallib-transport-auth.md owner; parentbeforebytescopiedpriorrelease, independentauth-refresh-amendment-review.md approved. Cost: extrafreshread aftercompletedcache, inflightsharescapturedcredentialscut; notfutureeffectauthority, C1/C3preconditionsremainmandatory. Publicamendment03 records; effective63=11C50M2R/C2eighteen, original47immutable.
8. Ruling: A6movesSettingshandoffhosttooptionalSettingsMainfloatslotpassedfromactualnestedlayout, underexistingouterGate, toclearfixedh-dvh/wrappingtoolbar andhideunderownmobile/leaveModals. ThreeadditionalC2M actualcomponent/nestedlayout/actualcomponents-settings owner approvedindependently; beforebytespinnedpriorrelease, original18manifestpre-A6 preserved. Groupoldmountrowsupersededandmayreturnunchanged,noartificialhunkrequired. Cost: optionalpresentationrail/safermount,currentdefaultsettingsbehavior retained,noAppShell/runtime/authority. Realnestedtests/C6geometryrequired. Effective66=11C53M2R/C2authorized21; publicamendment03datedsupplementrecords.
9. Ruling: A7ordinarycomposeradmission requires6C3shared/newM paths (WorkspacealreadyglobalC5+Composer/Input+actualchat-homeowner+workspace-drafts+actualsessionlibowner), independentv2reviewapprovedafterv1blocked asyncsavedDraftdeletionrace. Parentcapturedall6beforebytes/preservedoriginal10manifest; addC3taskownershiptoWorkspace onlyonce. LocalonAdmissionclaimedunderkeyslot+editorowner/revision/resources, notphysicalsend/delivery; managedsavedDraftread/write/clear capturedowner/key/currentguard andsingle-storeCAS/UUIDrevisions,no readpatch/newstore/schema. Bothnonemptywritesandclearsfenced, unknownrestore/ABAsurvive; legacydefaults/ask-useroutcomespreserved. Cost: longerdraftlifetime/conditionalmutationsmayrefuseleaveoldrecord, mixedoldbundlesunqualified. Publicamendment04records; effective71=11C58M2R/C3sixteen. Original47/fullAVENgatespreserved; all6nowreleased.
10. Ruling: A8guardedmanualTTS optsoutofnativeclippingusingdefaultedfacadeallow_truncation,prepareoncefullthenrefusebeforeadapterifoverknownmodelcap(includingGroq200/mathExpansion); typedlocalValueError→existing400voice_input_too_longandclientlocalizedlimit,no automaticclip/chunk/retry/paidfallback. Ordinaryomittedcallersunchanged. Independentmedia-input-preflightapproved;twoNEWglobalfacade/service-testpaths+foursharedC1route/APItests/owningdocs assignedC4,allbeforepinnednow. Cost: onecheck/safeinputrefusal,remotecompleteness/quality/billingstillunqualified,original47allgatesretained.Global73/C4seventeen.
11. Ruling: A9addsC4sharedtaskownershiptoalreadyglobalfeatures-chat.mdactualowner fordatedcurrentplaybackdelegationafterextraction. DoNOTrewritehistoricaldirectURL/APImechanicalroworC3history; supersedeclearlyappend. Currentbeforebytespinned/original17C4manifestpre-A9preserved, independentplayback-owner-doc-review approved. Cost onedocclarificationonly,nocode/APIchanges/globalpaths73unchanged/C4eighteen. Publicamendment05supplementrecords; all18nowreleased.
12. C4 independent task-4-review.md NEEDS FIXES five Important: deadline/Finish timing, exact8MiB, parameter-only MIME, retained initiation adopting successor options, passive unmount invalidation. A8/A9 approved; four Minor notes retained for same changed hooks/tests/report. Parent read full review, captured C4-fix1-base18; original author round1 pending reviewer completion/slot. No C5 code. Ruling: design line48 reaching recording cap discards; greater-than plan test never grants equality — exact-limit clip is discarded as approved, no chunk/auto transcription. Ruling: guarded raw4096-character count means Unicode code points, consistent native text semantics — supplementary text may use8192 UTF16 units; model-prepared caps/native request protections unchanged. Fix1 contract in task-4-fix1-controller.md. All original reports/69web105native passing history retained, not gate closure.
13. Ruling: A10 adds C5 shared chat-owner doc for already-approved route-ready tuple/context/disposer — actual adapter owner requires same-change contract, independent remaining-owner-doc-amendment-review.md approved; currentC4beforecapturedafteractualapproval — cost one dated append/cross-contract review, no new global/runtime/authority. C5 now15.
14. Ruling: A11 adds existing spec/web/tooling.md,spec/web/tests.md,spec/tests/backend-tests.md to C6 owning opt-in fixture/projects/projection evidence — same-change ownership confirmed independently, original prefixes/Slice1 results/default browser retained — cost3datedappendsonly, no behavior from documentation. Publicamendment06 published; beforecopies/receipts captured and oldmetadata preserved. Global76=11C63M2R/C6eight; original47/design/plan hashes unchanged. Protectedverify76/360immutable/377schemas6ops2rawzero. C5-start-base15 captured; next fresh implementer release all15. No C6 source yet.
15. Ruling: commit/push from this cloud session was attempted to a separate branch for durability and was refused by the session permission policy; no retry or bypass. Consistent with the standing no-commit instruction. Cost: all C5 work exists only in this container's working tree until the owner authorizes a commit.
16. Ruling: copy keys for new C5 strings are literal English keys (brief and the RED test's "Open conversation" link name require it); C2's existing dotted companion.* keys are reused where they already carry the copy. Cost: "Open conversation" exists under both a dotted and a literal key.
17. Ruling: owner instruction "commit to work and continue" supersedes the earlier no-commit ruling for this cloud session — commits and pushes go to `work` only, controller-authored; cost: the public branch carries intermediate C5 states (3be43456…b11c10f1) rather than one reviewed snapshot.
18. Ruling: implementation, test and review work is delegated to Sonnet-high subagents with this session as orchestrator, per owner instruction; reviewer independence preserved (fresh context, never forked) — cost: none to the evidence chain.
19. Ruling: A12 (controller, under the owner's standing liberty to go beyond the specification where it fixes the product) adds ONE new path, web/features/companion/lazy.tsx, a client-only next/dynamic wrapper for CompanionHost and CompanionConversation, and changes the import line in the three already-approved layouts — the companion renders nothing before its client-side access proof, so deferring its code changes no visible behaviour and removes it from every page's initial scripts. Effective inventory 77 = 12 create, 63 modify, 2 regenerate. Cost: one path beyond the owner-approved 76 that the owner has not individually approved; flagged for the delivery review. Route budgets are NOT changed.
20. Ruling: the companion access read (GET llm-options?companion_workspace=) retries only HTTP 503 at most twice (300 ms, 1 s), abort-aware, in web/features/companion/access.ts — the server's non-blocking account-policy lock (Slice 1 ruling 6) stays as designed; every other failure still fails closed at once. Cost: a pre-action verify can take up to about 1.3 s longer when the server is busy; no POST is ever retried.
21. Ruling: the reading-session route's budget overage that pre-dates the companion (1172 KB vs 1160 KB at 2328e546 on this Linux build) is reported to the owner and not fixed or re-budgeted here. Cost: exact `npm run check` may still exit 1 on that one row on this machine after the companion fix.
22. Ruling: browser evidence on this machine uses Chrome for Testing 153.0.8010.12 under Playwright 1.57.0 via optional PW_CHROMIUM_PATH, and the production build uses next/font's offline mock because there is no network. Cost: not the pinned Chromium 143 build 1200, not the Windows qualification, and layout evidence is on fallback fonts.
23. Ruling: a refocus recheck keeps an accepted companion mounted but hidden and inert, restores it on the same proof, rebuilds it on a different proof and retires it on denial or account change — the approved design says to hide private state during a pending refresh, and the draft may only be dropped on route close, authorization loss, another conversation or a workspace move; the C2 implementation unmounted instead. Cost: one C2 test case that pinned "an equal refocus retires the captured verifier" is replaced by "a changed-proof refocus retires it"; a verifier captured before an equal-proof refocus is valid again afterwards (it still performs a fresh read on every use).
24. Ruling: parked for the owner, not fixed in this delivery — (a) a pre-action verify that exhausts its busy retries withdraws the companion until the next focus, route or account change (lens A M1); (b) voice routes answer a momentary lock with the same 409 voice_selection_changed as a real change, so the copy can mislead (lens A M5); (c) the pre-existing unscoped localStorage key dt:chat:capability-config:<session id>; (d) C5 N1–N3 and C6 M15; (e) four contracts from C1/C4 were edited in place rather than appended (lens B Minor). Cost: each is a known, documented limitation at delivery; none crosses an account or starts media, a send or speech.

Controller rulings in `task-6-cloud-supplement.md` for this resume (summaries): browser evidence is on Chrome for Testing 153.0.8010.12 under Playwright 1.57.0, not the pinned Chromium 143 build 1200 (cost: a newer engine than the recorded qualification); no network, with the fixture and browser counting refusals (required count zero); commits are made by the controller only; real-Chromium IndexedDB (A7) runs inside the same single companion scenario per project, itemised with `test.step`.

Proposed for `progress.md` (not written there; for the controller): (a) the Playwright child of both browser phases runs without `TMPDIR`; the companion phase additionally uses a 3,072 MiB Next worker heap and an empty font mock (cost: the companion phase differs from the original phase in those settings; the original phase differs only by `TMPDIR`); (b) the audit has no reload recovery and fails on any unexplained non-2xx answer (cost: a persistent projection 503 now fails the run instead of being masked); (c) `npm run check` is reported only as run, exit 1.

## Review dispositions and what remains

Current HEAD: 4c9fe88b. The C6 review sequence was: `task-6-review.md` NEEDS FIXES (2 Important, 7 Minor) then fix round 1 (e1de430d); `task-6-fix1-review.md` NEEDS FIXES (1 Important, 7 Minor) then fix round 2 (e5c15f7e); `task-6-fix2-review.md` NEEDS FIXES (1 Important, 4 Minor) then fix round 3 (ece7e893); `task-6-fix3-review.md` **APPROVED** (0 Critical, 0 Important, 4 Minor). **C6 was therefore independently approved at task level**; each fix round was independently re-reviewed by the same reviewer. The whole-companion review followed (summary above); its fixes at 4c9fe88b and this evidence round have not yet had their scoped re-review.

Carried findings:
- C5 N1 to N3 (non-blocking notes from `task-5-fix1-review.md`): silent abort after a post-verify change (N1), a restored draft after a refused Send with a native unsent row can duplicate on a later explicit Send (N2), text after admission lives only in the native transcript or failed row across an account, workspace or path change by design (N3). Carried to the owner.
- C6 M12 to M15: M12 (assert the 503 streak) fixed this round (streak below 3 asserted); M13 (stale "capped" comment) fixed; M14 (unused `BOB_SESSION_DETAIL`) fixed; M15 (the session-detail allowance `bob: GET /api/sessions/<alice id> 404` was never observed live in any traced run, so it rests on reading the code and one failing run of the re-reviewer) remains open and carried to the owner.
- Parked for the owner (last `Ruling:` line of `progress.md`): the busy-retry withdrawal, the voice 409 copy, the unscoped localStorage key, C5 N1 to N3 with C6 M15, and four contracts from C1 and C4 edited in place.
- Open owner decision: the reading-session route budget (1,199 KB against 1,160 KB). Also not done: any Windows run, the pinned Chromium 143 build, a physical keyboard or microphone, speech providers, billing and remote cancellation; remaining AVEN execution and Step 5 gates are outside this evidence. Stop for owner review at the delivery gate.

## Addendum — owner-requested completion, 2026-11-15 (HEAD 2fca465b)

After the delivery record of 2026-11-14 the owner asked for the remaining work to be completed. The open decisions were closed in code rather than parked. Same environment as the rest of this record: a Linux cloud container, Chrome for Testing 153.0.8010.12 under Playwright 1.57.0 and offline fonts. This is not the pinned Chromium 143 build or the Windows qualification.

| Change | Commit |
| --- | --- |
| Reading companion loads the session viewer drawer lazily, as `/chat` and mastery already did; the reading-session route drops from 1199 KB to 1086 KB (budget 1160 KB, unchanged) | 95171a82 |
| Refocus recheck: 10 s deadline per attempt and retry of transient projection faults (after 2 s and 5 s) while the view stays hidden; worst case about 37 s. Escape is ignored while hidden, and focus is restored only if it was lost. The conversation chunk failure fallback offers the conversation. Guarded voice answers 503 `voice_access_unavailable` for an unreadable policy. The chat capability-config entry is keyed by account and unscoped entries are removed. | f25cd962, 7030bd03, 2fca465b |

An auth-status failure during a recheck is **not** retried. It clears the identity app-wide and retires the view; this is the existing fail-closed boundary.

| Evidence | Log (private, SHA-256) | Result |
| --- | --- | --- |
| Exact full `npm run check` in the private projection with offline fonts, at 7030bd03 | owner-fix-full-check-02.log `02583388ea28ab14bf0ed433324ceac8bd4b0e42c9d5d2e63d0ccb6dd360e6bc` | **exit 0**. Node 1,329 passed / 0 failed / 0 skipped; Vitest 1,254 passed; lint 0 errors / 51 warnings; build passed; **every route budget OK** (chat 1000/1020, co-writer 317/320, co-writer doc 420/515, reading 1086/1160, mastery 971/980, root 295/390) |
| `--phase companion-browser`, run 1 | owner-fix-companion-run1.log `efad59ddc0eede5dad30b7641f8f84cc96a734f9ca3086e637d7d04d3c1d72c2` | exit 0; expected 2, unexpected/skipped/flaky 0; outbound 0; engine turns 8 |
| `--phase companion-browser`, run 2 (consecutive) | owner-fix-companion-run2.log `93cccdae8939773dd0a40daa1ee9043e02d314dc88534fea504f604619027193` | exit 0; same; busy-503 longest streak 1 on both projects; no unscoped storage keys after the account switch |
| `--phase browser` (original responsibility scenarios) | owner-fix-browser-regression.log `c7db38ab4625c54e65c3e63f16bbd64b5cd82c18e960a2e9c16cc0fb669d1c95` | exit 0; expected 2, 0/0/0 |
| `--phase http` / `--phase storage` | owner-fix-http.log `13113fad5d9e67330697f961e2dcd1853c2290aa9413687afca06da8f84b9e84` / owner-fix-storage.log `6d499c3c2ff34bd5624d735f9995b5237a58a947793fff07cb9754c02648d10e` | 38 passed / 171 passed |
| `pytest tests/api tests/services/test_voice.py` | owner-fix-api-01.log `42c94463785f478847fd20ea4ec0f74c7bad6251a5a414f6c08af7135a1664fc` | 1214 passed, 7 failed, all in `test_partners_channel_schema.py`. The failures are environmental (`telegram` and `slack_sdk` are not installed); `voice.py`, the only backend source changed since 9e441321, is not on that path. The run before the settings-router expectation update had 1 more failure, which is fixed in 2fca465b. |
| RED on the previous code | owner-fix-red-01.log `98ade661e8700ffee33ed8b077869bf37887f09e8cd60e6ad0f9bd9fd3d8c99c`, owner-fix-voice-red-01.log `3725bcd64bc34b19e24addf3e3685280c454d9f140111ced1b0310ff9b49d26a` | the 5 new recheck/Escape/focus tests and the 2 voice tests fail without the fix |

Independent review: owner-fix-review.md returned NEEDS FIXES with 1 Important finding (the auth-status failure path) and 6 Minor findings. After the follow-up commits, the scoped re-review owner-fix-review-2.md returned **APPROVED** with no new findings. Remaining accepted minors:
- Escape edge cases bounded to the hidden window.
- The chat capability form is not reset on a direct account flip within a mounted page; in practice an account change unmounts the page.
- Some unit-test gaps (retry timer cleanup on unmount, the lazy fallback chain).

The ruling ledger in the private evidence now has two more `Ruling:` lines, which record the decisions above.

## Linux replay, 2026-11-23

This is still not the Windows qualification. The host ran Ubuntu 24.04.5 LTS (kernel 6.18.44 x86_64) with CPython 3.13.18, SQLite 3.53.1, Node 22.23.5 and Playwright 1.57.0. Chrome for Testing 153.0.8010.12 stood in for the pinned Chromium 143, so qualification on the pinned build remains Pending. Fonts were the runner's local fixture fallbacks.

At base `fc14458`, packaged `--phase companion-browser` failed both projects on an ambiguous composer status locator. After that was scoped, a second packaged run failed `companion-desktop` on unrouted pilot reads and `companion-mobile` on the German draft button at 206 px. The first two causes are stale audit expectations after `43c5ead`, `d372af2` and `4ce974e`; the third is a product defect. Each correction is in [web tests](../../../web/tests.md#companion-audit-linux-replay--2026-11-23). After them, `companion-browser` passed both projects in each of two packaged runs (standalone builds `gzMh7fRcTBQAARWnQlJjB` and `cdj6WrCPm91lTw-k7oN_k`), with 2 expected and zero skipped, unexpected or flaky results per run. The model leaf remained the deterministic fixture and off-origin requests stayed blocked. A physical keyboard, microphone, speech providers and devices remain outside this evidence.
