# Companion interaction: C6 controlled verification results

Date: 2026-11-14. Branch `work`. Written only from commands executed in this session; every number below is in a retained log. No production status is claimed, no change is made to the signed Slice 1 results or its default browser acceptance, and the delivery gate is left for owner review.

## Deviation statement (read first)

This is **not the Windows qualification**. Everything ran in a Linux container (4 cores, 15 GiB; Python 3.13.18 with stdlib SQLite 3.53.1; Node 24.22.1, npm 11.19.1) with Playwright 1.57.0, which pins Chromium 143 build 1200. That build is not installed and was not downloaded. The browser was **Chrome for Testing 153.0.8010.12** supplied through the optional `PW_CHROMIUM_PATH` pass-through as `launchOptions.executablePath`. The results qualify that configuration only. Pixel 7 is Chromium device emulation, not a physical device. No physical keyboard or microphone, speech provider, billing, remote cancellation or production deployment is part of this evidence.

## What ran against what

- **Real:** native accounts (temporary Alice, Bob and a bootstrap admin) and login, native model catalog and Alice's exact grant, real settings, workspace-settings, sessions, voice (guarded, never called) and unified WebSocket routers on their native mounts and dependencies, `WorkspaceActivityMiddleware`, scoped identity and workspace registration, the canonical responsibility routers and Task Board ownership of the default fixture, a real `TurnApplicationService(StoreProvider(), RuntimeRegistry(MemoryCoordinator(), "companion-eval", turn_engine=<leaf>), coordinator)`, SQLite session storage, the real Next development server, real Chromium and real IndexedDB.
- **Deterministic test code:** only the engine leaf, which yields one CONTENT (a fixed sentence that says a test-only engine wrote it) then DONE, plus two scoped patches (session-title generation and the history context builder, restored at teardown). Its output is test evidence only and maps to no responsibility outcome. Nothing is a fake canonical API, feed, identity, WebSocket turn or voice provider.
- **Native receipt versus synthetic leaf:** the persisted evidence is native (authenticated `GET /api/sessions/<id>` shows exactly one user row with the typed text and one assistant row, `preferences.llm_selection` equal to the granted pair, status completed; the same text is in the ordinary chat transcript). The reply content is the leaf's sentence.
- **Fixture mode:** `--mode companion` is passed explicitly by the runner to `bootstrap` and `serve` and only by `--phase companion-browser`. The default responsibility fixture is unchanged and its 38 HTTP/SSE/integration tests and two-project browser acceptance pass.
- **Speech:** speech-to-text and text-to-speech are unset. The panel shows "Recording is unavailable for this account" and "Speech playback is unavailable for this account". Voice requests: 0. Microphone calls (a call-through counter on `getUserMedia`): 0.
- **No network:** session proxy variables stay out of every child. The fixture process refuses and counts non-loopback `connect`, `sendto` and name resolution (counted 0). The browser blocks and counts requests to other origins (0, with a local canary listener that received 0 connections). The Next development worker is started with `NEXT_FONT_GOOGLE_MOCKED_RESPONSES` set to an empty table so `next/font` makes no network request in the companion phase.

## Commands and results

Heavy commands were serialized. Every child had a fresh existing isolated home and the allowlisted environment (`PATH`, `TMPDIR`, `PW_CHROMIUM_PATH`, locale keys; no `HOME`, proxies or tokens).

| Check | Command | Log (SHA-256 in the list below) | Result |
| --- | --- | --- | --- |
| Interpreter symlink RED (before runner fix) | `--phase storage --qualified-python /home/user/venv-uci/bin/python` | `task-6-red-runner-symlink-01.log` | exit 1: `No module named pytest` (the venv link was dereferenced to the base interpreter) |
| Interpreter symlink GREEN | same | `task-6-green-runner-storage-01.log` | exit 0, 171 passed |
| Storage group (final code) | `--phase storage` | `task-6-storage-01.log` | exit 0, 171 passed |
| HTTP group, first run | `--phase http` | `task-6-http-01.log` | exit 1, 1 failed / 37 passed: `test_evaluation_lifespan_shutdown_failure_rejects_generation` replaces `make_app` with a one-argument lambda and the changed `serve` always passed three arguments (a regression caused by this task) |
| HTTP group after the fix (default mode calls `make_app(home)` exactly as before) | `--phase http` | `task-6-http-02.log` | exit 0, 38 passed |
| Model group | `--phase model` | `task-6-model-01.log` | exit 0, 125 passed (2 deselected by the runner) + 27 architecture passed |
| HTTP contract drift | `--phase contracts --check` | `task-6-contracts-check-01.log` | exit 0 (runner verifies both raw turn-protocol hashes before and after) |
| Companion phase RED: audit file temporarily moved aside, then restored byte-identical (`cmp`) | `--phase companion-browser` | `task-6-companion-browser-red-01.log` | exit 1: Playwright `expected 0` -> `Browser acceptance failed` |
| Companion phase, first complete run | `--phase companion-browser` | `task-6-companion-browser-green-01.log` | exit 0: expected 2, unexpected 0, skipped 0, flaky 0, 401.7 s; fixture summary outbound 0, engine turns 8, patches restored |
| Companion phase, run with the final fixture code | `--phase companion-browser` | `task-6-companion-browser-green-02-final.log` | exit 1: expected 1, unexpected 1. companion-mobile passed. companion-desktop passed every step and failed the final isolation assertion on two `GET /api/settings/workspace/resources 400` (a real WorkspaceError of a legacy workspace-settings route while the workspace was busy). The audit was corrected to count such 400s separately. Kept as a real failure. |
| Companion phase, final | `--phase companion-browser` | `task-6-companion-browser-green-03-final.log` | exit 0: expected 2, unexpected 0, skipped 0, flaky 0, retries 0, one worker, 383.2 s; fixture summary outbound 0, engine turns 8 (4 per project), patches restored true; backend exit confirmed; 1,036 projected inputs verified unchanged; home removed |
| Original responsibility browser regression (first) | `--phase browser` | `task-6-browser-regression-01.log` | exit 0: expected 2, unexpected 0, skipped 0, flaky 0, 92.1 s |
| Original responsibility browser regression (final code) | `--phase browser` | `task-6-browser-regression-02-final.log` | exit 0: expected 2, unexpected 0, skipped 0, flaky 0, 93.3 s |
| Typecheck | `npx tsc --noEmit -p tsconfig.json` in `web/` | `task-6-tsc-02.log` | exit 0 (task-6-tsc-01.log was the earlier equal result) |
| Lint of the new/changed TypeScript | `npx eslint tests/e2e/companion.audit.ts playwright.config.ts` | `task-6-eslint-02.log` | exit 0, no findings (task-6-eslint-01.log: one unused-directive warning, since removed) |
| Architecture | `python scripts/check_architecture.py` | `task-6-architecture-01.log` | exit 0, `Architecture boundaries: OK` |
| Exact `npm run check`, projection, no accommodation | private driver `task-6-check-driver.py` (SHA-256 `2bca622eee052932c1fb45f163dca93dd92a1ef3a63b2620d9204f97bfd63e96` without the later `--offline-fonts` option) calling `next_inputs(env, evidence, full=True)` then `npm --prefix <private project> run check` | `task-6-full-check-01.log` | exit 1. check:fast passed (below). `npm run build` failed: `next/font` could not fetch Geist and Lora from Google Fonts (no network) -> `Build failed because of webpack errors`. |
| Exact `npm run check`, projection, offline font hook | same driver with `--offline-fonts` (`NEXT_FONT_GOOGLE_MOCKED_RESPONSES` set to a private file with two placeholder CSS entries; no source, budget or script change) | `task-6-full-check-02-offline-fonts.log` | exit 1. check:fast passed; `npm run build` passed; `npm run perf:check` FAILED six budgets (below). |
| Pre-companion baseline for the same build and budgets (`git archive` of 2328e546, private script `task-6-baseline-perf.py`) | build + `perf:check`, offline font hook | `task-6-baseline-perf-2328e546-01.log` | exit 1: only the reading route fails (1172 KB / 1160 KB) |

### The exact `npm run check`

Run only through the runner's projection (whole tracked tree plus approved creates, private `git init`, symlinked installed dependencies, ordinary `.next`, home removed afterwards; 4,646 projected inputs verified unchanged at teardown). Inside it, `check:fast` passed in both attempts: contracts check, architecture (928 modules, 2,972 dependencies, no violations), typecheck, Node tests 1,329 passed / 0 failed / 0 skipped, Vitest 176 files / 1,228 tests passed, lint 0 errors / 51 warnings (the count recorded at the C4/C5 baselines), i18n parity and audit OK. The check as a whole did **not** pass:

1. `npm run build` cannot run offline: `next/font` fetches Geist and Lora (log 1). With Next's own offline hook the build passes (log 2).
2. `npm run perf:check` fails six budgets, unchanged budgets and unchanged build/perf sources:

| Route | Budget KB | Companion HEAD KB | Pre-companion 2328e546 KB |
| --- | ---: | ---: | ---: |
| /chat and /chat/[sessionId] | 1020 | 1088 | 970 |
| /co-writer | 320 | 412 | 296 |
| /co-writer/[docId] | 515 | 516 | 399 |
| reading session | 1160 | 1287 | 1172 (already over) |
| mastery session | 980 | 1058 | 943 |
| /settings | 840 | 172 (OK) | 120 |
| /knowledge-bases | 550 | 475 (OK) | 357 |
| root app shell | 390 | 295 (OK) | 293 |

The companion work adds roughly 115 to 118 KB of raw production JavaScript to each workspace-layout route. This is a finding about C1-C5 source and is not resolved here: no budget or source was changed. It is open for a controller ruling (for example lazy-loading the panel body or an explicit budget amendment).

The check ran on a tree whose `companion.audit.ts` differed from the final file by a later small edit (counting a legacy 400 separately); typecheck and lint were rerun on the final file (logs above).

## Companion scenario evidence (final run, `task-6-companion-browser-green-03-final.log`)

Exactly two Playwright projects, `companion-desktop` (Desktop Chrome, 1280x720) and `companion-mobile` (Pixel 7, 412x839), one worker, zero retries, one scenario each as `test.step` blocks. Per project: 4 engine turns (one panel Send and three ordinary-composer Sends used by the IndexedDB steps), outbound attempts 0, external requests 0, voice requests 0, canonical commands 0, one canonical events stream (opened only by the route the tracking link leads to), writes limited to login, logout and the Settings draft/ui calls. Failed reads: about 500 `404` from legacy shell routes the fixture does not mount (not stubbed), 1 `403` (Bob's denied read), and `503` on the companion projection (below). No `pageerror`.

Steps and what they establish:

- Probe of the loopback instance and the profile marker; foreign HTTP/WebSocket canaries refused; logged-out private route redirects to login with no launcher; unauthenticated options request is 401.
- Native login; Settings and one utility route (`/profile`) each show exactly one launcher and the explicit handoff dialog with no composer, no socket and no sessions write; the handoff opens the workspace dialog ready once (the `companion=open` hint is consumed) with the query `companion_workspace=<requested workspace>`.
- Model choice visible ("Deterministic model · Evaluation profile"), missing speech reasons, no Record or Play control, tracking link with the scoped href and zero extra canonical stream or command on open.
- Focus: autofocus on the draft, trapped Tab cycle, Escape closes; after a launcher click focus returns to the launcher, after a hint-opened panel it returns to the page composer (never to the document body).
- Type, edit and Send: exactly one real `start_turn` frame (content, workspace, `llm_selection`, submission id, no attachments), DONE received, one engine turn; own-BIND promotion to `/chat/<id>` reopens the panel with the reply and an empty editor.
- Responsibility link, workspace switch and return (panel draft dropped, never revived, not in any browser storage), account switch and back (Bob has the native "Feature locked" screen, no launcher, 403/404 on Alice's session and projection; Alice's saved draft untouched; Alice back sees a closed panel and the native reply).
- Layout at the project size and at the 200% equivalent (640x360 and 206x419): Close 44x44, Send 66x44, launcher 46x46 CSS px; each control inside the dialog and owning the point at its centre; no overlap at the project size; no horizontal page overflow; Chromium's safe-area override with a 34 px bottom inset gives dialog padding-bottom 34 px; a non-hardware visual-viewport reduction (height halved) leaves the dialog inside the viewport and the field and Send reachable by scrolling. Record's target is not measurable because the control is absent without speech-to-text.
- Saved and unsaved Settings toolbar beside the launcher (three buttons, no overlap, inside the viewport) in German, Polish and Ukrainian, and the translated panel at both sizes with no child outside the dialog and no horizontal scroll inside it.
- Send, then minimise at once, then leave the page before a deliberately gated physical write: no `start_turn` frame, no engine turn, no session row; the text stays in the native conversation as "Not sent / Retry / Discard unsent draft" and the user discards it.
- Real-Chromium IndexedDB (A7), draft store `deeptutor-workspace-drafts` v1: no write on a known-absent record; a real workspace switch produces one revisioned CAS put, one transfer put and one delete (revision is a UUID v4, source key absent); a later lifetime restores without patching; the round trip creates a new revision and one copy; a legacy unversioned record is restored unpatched and cleared by exactly one delete at admission; a second document's same-text rewrite (new revision) and a delete-and-recreate each leave the newer record untouched (0 deletes). Not exercised: failed or unknown IndexedDB restore, and a deferred replacement principal or path (these need timing control a real browser does not offer).

Screenshots (masked login inputs, synthetic data, scoped output paths, the Next development badge hidden) and observation files are retained privately under the plan workspace directory `task-6-evidence-companion-final/results/*`; hashes:

- `companion-desktop/bob-locked.png`: `59a76860987b142416dcbe006be31409a74e3eb811aadc851e2dbb9400fe545b`
- `companion-desktop/denied-private-route.png`: `35bd6962e01e35dacd7155a7b1c7b9d813bb3992f25fef5707b14152cf686f8c`
- `companion-desktop/draft.png`: `7b07cfe77171f85361193c15da654f5887cfc215ff30620a021022cd93b110e4`
- `companion-desktop/layout-project.png`: `b772efa4f75078ce4a7d8cf05dd3db6b7b00cf6451b186ab4bbb016f476fef9d`
- `companion-desktop/layout-safe-area.png`: `ca638f610512547a85d4f26dcc2c08cc65c23899eb651ba1653bfefef02b0aac`
- `companion-desktop/layout-visual-viewport.png`: `f0fbf791b5984ee56a517dd653276de605c6b8e402aa49153cc52b4c8823a960`
- `companion-desktop/layout-zoom200.png`: `cd5679637ffed15438cb5e5915195372ee4408f2bfb900daa02a663a5bd5852b`
- `companion-desktop/login-denied.png`: `3878570f4a62a0d65f57cf1754e0269e56ec797f4e36e26b44c172eb6e800401`
- `companion-desktop/ordinary-chat.png`: `9dae030ceae7f0db2d2a8159e487c1e281e73ef26daa9093ab6daa0abbe7676e`
- `companion-desktop/reply-promoted.png`: `621118aa104eddde4cd2ddfe54ba0a77f5963998cbe5624e295a701cb35b379d`
- `companion-desktop/settings-handoff.png`: `667ece37b9b0245c2a38c46047ae1a553061a43ae310d154e4c0c07fddd1e1ea`
- `companion-desktop/settings-saved-de.png`: `f5fc0f5b4fc193a1acd8e489e054a49c25bd998519060090a5db700e9c7d1b80`
- `companion-desktop/settings-saved-en.png`: `c84bc874601f4a85dbb5c0201b08669d655b9317d3af59925015c4e74e4a4e5a`
- `companion-desktop/settings-saved-pl.png`: `726dce99345f26960ebccb49e22b7ba64b005d3b7baf2f16452185994091ea81`
- `companion-desktop/settings-saved-uk.png`: `3878570f4a62a0d65f57cf1754e0269e56ec797f4e36e26b44c172eb6e800401`
- `companion-desktop/settings-unsaved-de.png`: `d45f719c3f03380c1bed35e6702b617e6617885f949eb6dcb77c414ee73de34a`
- `companion-desktop/settings-unsaved-en.png`: `52ea533e7883f87efdd58aa447bb6b58601d6d15fc101274b17c8e85a977a535`
- `companion-desktop/settings-unsaved-pl.png`: `c73130c5fe0ae30ddf0fa4b0121bba8838d13e36ba532fccddc06d2038786438`
- `companion-desktop/settings-unsaved-uk.png`: `3594a4af368d400c41db176345718d5e741ff6f7ead0bccefdb2c84cae355c6c`
- `companion-desktop/translated-de-1280.png`: `1f690d401385e5e48ac522034784fbea09ee76d8889f9096904786ac2ffe9a5b`
- `companion-desktop/translated-de-640.png`: `e4c17c06bee545da8bf12666ac64d4635d86cd612bac73529bca8ac59d9a58c1`
- `companion-desktop/translated-pl-1280.png`: `350278ed77dcad3f2c1d5d05c05084abae51ae44c1dcbb8f4c7d767c660df72c`
- `companion-desktop/translated-pl-640.png`: `35ee6d2824ffa145adf7d3ae3628c71d3000c2eee51627b7097ed132ae034fee`
- `companion-desktop/translated-uk-1280.png`: `7d61654c612914315614e5e32dc3efa807399bad92b4187683f2cb08a1dd9b8c`
- `companion-desktop/translated-uk-640.png`: `1759087d621c8941ca3c5f5f16dc59d5811c52e29b6ab29872770321acb7d7ef`
- `companion-desktop/unsent-native-row.png`: `be4faefa2bd4051566d6c4de4db186b7138754200953912c84638d8c2d24ba39`
- `companion-desktop/utility-handoff.png`: `83d0cee39147c13d97d9e86d2526c55799a57d8e3f871e19f5a10e920fc701d5`
- `companion-mobile/bob-locked.png`: `f13ad211ed5d54d1f4da51a78d04dd57a76804ea4887dd42ee57690a9c164b2a`
- `companion-mobile/denied-private-route.png`: `f13ad211ed5d54d1f4da51a78d04dd57a76804ea4887dd42ee57690a9c164b2a`
- `companion-mobile/draft.png`: `21fbcb95c85d61f611c70aa3845e368733e0645b0a8bed772acef8e0babc5851`
- `companion-mobile/layout-project.png`: `3076ec88e04c38da279426cf4826a6bb1a7fc8755749b35e95c5b9ea14543cbb`
- `companion-mobile/layout-safe-area.png`: `5203988f8835dbafc0fcc697e928669161013b93f48d38273aff053649c3198f`
- `companion-mobile/layout-visual-viewport.png`: `6cc74d7ae8e7ab14fc22ac56e05f84f642ab76e3035a81bc970fafe5fa7890a7`
- `companion-mobile/layout-zoom200.png`: `d14c13fc6c75fb9976b39fdd825103ca73a587961103e00f3795cd5a5631e48a`
- `companion-mobile/login-denied.png`: `92ccfe145c33302fd0dfdea8b1e9e27bb5a0ec5feba046073b27c17fa2e6c231`
- `companion-mobile/ordinary-chat.png`: `43248982e8139777fd620f9fa5f052dcf981737f5e9deb927682c5b1cd9ab0b3`
- `companion-mobile/reply-promoted.png`: `0d4d5ea6380a613fce73110856b0ae235fab901f4f66e25706418c2af159aa3f`
- `companion-mobile/settings-handoff.png`: `c6cc2784ebe9393ef9402b11a09034adade0c18c9eb375b787d7be0de59734a7`
- `companion-mobile/settings-saved-de.png`: `e97ea27b98c7a4f52f8d3bd5e7f171e02ecbab73365d03a4733c42caefffd0b4`
- `companion-mobile/settings-saved-en.png`: `e9c2494149db1194a017a13b19390c76a2b7bf129cd982ebf3dc4a287baf5909`
- `companion-mobile/settings-saved-pl.png`: `cfa06d1251d8b924ae4751e66043e3eb137ec2ccd186ebd2fa22ca1dd0ec1b3f`
- `companion-mobile/settings-saved-uk.png`: `8f00c2808ef6944ca51251153c27aabf9e9575d88fa6cef3d8b8dc3082b08378`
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
- `companion-mobile/unsent-native-row.png`: `04bf46f69afa65dcefb5ec5c121ff11283a341e68f1a25dd11c340b2e662a727`
- `companion-mobile/utility-handoff.png`: `37d004c474cd28ca993643d433ee8b4ae1a69b1f7538d5efab84001f0a82218f`

Other retained evidence hashes: `task-6-evidence-companion-final-hashes.txt` in the same directory (observations, `playwright.json`, `companion-fixture-summary.json`, `next.log`, `backend-1.log`).

## Observations and defects found (none fixed here; C1-C5 source is untouched)

1. **Projection 503 (C1/C2).** `GET /api/settings/llm-options?companion_workspace=` returns 503 ("Account policy unavailable") intermittently when the native control bus is busy: `inspect_learning_access` uses `CONTROL.source_update(blocking=False)` (`deeptutor/multi_user/learning_access.py`, the route in `deeptutor/api/routers/settings.py`). The page issues many concurrent requests on load, so it happened 2 or 3 times per project in the final run (and in about one in four hand-offs earlier). The companion then fails closed (no launcher) and the page has no retry until a focus or visibility event; on `/chat?companion=open` the hint stays in the URL and the panel never opens. The audit recovers with a user-equivalent reload (at most 3, counted: `reloadRecoveries` 2 desktop, 1 mobile) and reports the counts instead of hiding them.
2. **Perf budgets** above.
3. **Development-mode overlap.** Next's development badge is configured bottom-right and sits on the fixed launcher, intercepting its pointer events in development mode. It is hidden in the audit; production builds have no badge.
4. **Legacy 400.** `GET /api/settings/workspace/resources` answered 400 twice in one run while the workspace was busy (log `task-6-companion-browser-green-02-final.log`).
5. **Focus after a hint-opened panel** returns to the page composer, not to a launcher (the launcher was never clicked); not a defect, recorded.
6. Not practical in one scenario without bending the fixture rules: the denied-intermediate-route variant that needs a staged own-BIND record (the window before the page's own navigation is a few milliseconds and cannot be gated), a Record 44 px measurement (control absent), Cancel (the leaf completes immediately).

## Runner and fixture changes made for Linux and for the companion phase

`qualified_interpreter` keeps the existence check but does not dereference the virtual-environment link on POSIX; `TMPDIR` joins the allowlist (the fixture requires its home to sit in the process temporary directory) except for the Playwright child, which runs without it because Chromium's profile socket path is limited to 107 bytes; `PW_CHROMIUM_PATH` is the only added pass-through variable; `project_files(env, full=False)` adds the approved untracked `create` rows of the public inventory (no untracked-tree scan); `next_inputs(env, evidence, full=True)` projects the whole tracked tree for the exact check; the companion phase uses a 3,072 MiB Next worker heap (1,536 MiB restarted the worker while compiling /chat and /settings) and the empty font mock. Windows behaviour of the existing code paths is unchanged by construction but was not executed here.

## Isolation and cleanup

Each run created a new owned home that was verified, torn down and removed (`Removed owned evaluation home` in every log); process groups for backend, Next and Playwright were confirmed stopped with no forced backend cleanup. Working-tree frontend inputs were hashed before and after (1,036 for the browser phases, 4,646 for the full check) and were unchanged. No real `.env`, `data/`, `multi-user/` or credential was read; no dependency, `package.json` or lockfile change; no install or download. Chromium's temporary profile used the operating system's default temporary directory and was removed by Playwright. Installed `node_modules` caches may have been written through the symlink (ignored directories).

## Logs (SHA-256)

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

Every `progress.md` line containing `Ruling:`, in order, verbatim. Where a line states a cost it is part of the line; no cost was added or removed here.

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

Controller rulings in `task-6-cloud-supplement.md` for this resume (verbatim summaries):

- Browser evidence on this machine is on Chrome for Testing 153.0.8010.12 driven by Playwright 1.57.0, not the pinned Chromium 143 build 1200. Cost: a newer engine than the recorded qualification; results must state it prominently and must not be described as the pinned-browser or Windows qualification.
- No network. The session proxy variables stay out of the allowlist; the fixture must deny and count non-loopback connections and the browser must block and count external requests; required count zero.
- Commits are made by the controller only.
- Real Chromium IndexedDB qualification (A7) runs inside the same single companion scenario per project, itemised with `test.step`.

Proposed for `progress.md` (not written there; for the controller): (a) the Playwright child runs without `TMPDIR` and the Next companion worker uses a 3,072 MiB heap and an empty font mock, cost: the companion phase differs from the original phase in those three test-only settings; (b) `npm run check` was run only through the projection and its offline-font build uses a private font hook, cost: the build is not byte-identical to one with network fonts, though no budget or source differs; (c) the 503 and 400 transients are counted and recovered by reload in the audit, cost: a reload-recovered 503 hides nothing but does mean the audit tolerates up to three of them per wait.

## Review dispositions and what remains

C1 to C5 have independent reviews recorded by the controller. The only review text read for this file is `task-5-fix1-review.md` (C5 round 1: approved, 0 Critical, 0 Important, 3 Minor). This C6 slice has had no independent review yet. Remaining AVEN execution, Step 5 and qualification gates, speech hardware, provider quality, billing and remote cancellation are outside this evidence. Stop for owner review at the delivery gate.
