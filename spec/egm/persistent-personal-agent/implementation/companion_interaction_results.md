# Companion interaction: C6 controlled verification results

Date: 2026-11-14. Branch `work`. This file is the C6 evidence after **fix round 1** against HEAD 9f00a33e (the independent review `task-6-review.md` returned NEEDS FIXES: 0 Critical, 2 Important, 7 Minor). It is written only from commands executed in this session; every number is in a retained log. No production status is claimed, the signed Slice 1 results and its default browser acceptance are unchanged, and the delivery gate is left for owner review. The earlier run (commit e77efc41) is kept below as history.

## Deviation statement (read first)

This is **not the Windows qualification**. Everything ran in a Linux container (4 cores, 15 GiB; Python 3.13.18 with stdlib SQLite 3.53.1; Node 24.22.1, npm 11.19.1) with Playwright 1.57.0, which pins Chromium 143 build 1200. That build is not installed and was not downloaded. The browser was **Chrome for Testing 153.0.8010.12** supplied through the optional `PW_CHROMIUM_PATH` pass-through as `launchOptions.executablePath`. The production build and the companion-phase development server use `next/font`'s offline hook because there is no network, so **layout evidence is on fallback fonts**. Pixel 7 is Chromium device emulation, not a physical device. No physical keyboard or microphone, speech provider, billing, remote cancellation or production deployment is part of this evidence.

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
| Exact `npm run check` through the full projection, offline font hook | private driver `task-6-check-driver.py --offline-fonts` (SHA-256 of the driver with that option: see the report) | `task-6-fix1-full-check-offline-fonts.log` | **exit 1.** check:fast passed; `npm run build` passed; `npm run perf:check` failed one row only: the reading session route, 1199 KB / budget 1160 KB |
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

Attribution, stated plainly: the reading route had 1 KB of headroom (1159 of 1160) before any AVEN work; Slice 1 added about 13 KB (already over budget at 2328e546); the companion's layout-level chat adapter adds about 27 KB after lazy loading of the panel (1172 to 1199). The other five rows that failed in the earlier run now pass because the panel is loaded after hydration (controller commit f62ad903). **The reading-route budget is an open owner decision: it is not fixed or re-budgeted here, and `npm run check` does not exit 0 on this machine because of it.** The pre-Slice-1 column is from the controller's `final-baseline-perf-410c8290-01.log`; the 2328e546 column is from this task's `task-6-baseline-perf-2328e546-01.log`; both use the same build, budgets and offline fonts.

## Companion scenario evidence (final run `task-6-fix1-companion-browser.log`)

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

Screenshots (login inputs masked, synthetic data, scoped output paths, Next development badge hidden, **fallback font**) and observation files are retained privately in `task-6-evidence-companion-fix1/results/*`. Every capture now first requires a visible landmark of the real content (login form, loaded settings heading and selector, dialog, transcript text, lock message). All 54 pictures were checked programmatically for blank or near-uniform content (none) and the login-denied and saved-settings pictures were viewed. Hashes:

- `companion-desktop/bob-locked.png`: `59a76860987b142416dcbe006be31409a74e3eb811aadc851e2dbb9400fe545b`
- `companion-desktop/denied-private-route.png`: `35bd6962e01e35dacd7155a7b1c7b9d813bb3992f25fef5707b14152cf686f8c`
- `companion-desktop/draft.png`: `7b07cfe77171f85361193c15da654f5887cfc215ff30620a021022cd93b110e4`
- `companion-desktop/layout-project.png`: `e5be15e4f94464395e01f3f714c02464e60aa9de4659c2858fe558cc0d63fe03`
- `companion-desktop/layout-safe-area.png`: `fe2afdaaa7971353e6a5ccff7370bedf8098b902fe28b4eb224da0636fcdce52`
- `companion-desktop/layout-visual-viewport.png`: `0f3a348ea97e28820bbca05e5ffd3ae9d3087562e40e3d0d558cebdc08e60e00`
- `companion-desktop/layout-zoom200.png`: `cd5679637ffed15438cb5e5915195372ee4408f2bfb900daa02a663a5bd5852b`
- `companion-desktop/login-denied.png`: `d43f534fa6ae00c790e97cee377c49966ddb9716689695525054bea5658b7882`
- `companion-desktop/ordinary-chat.png`: `e81314a9028a2cea2ef3d3d1f8e8a93f3d3d7ac2936848be7b4f376cb5700c41`
- `companion-desktop/reply-promoted.png`: `a2883cf303e1e5ba1237b5fa0052d41f27b62eabd7b4b8f07d7f80fa6cba516d`
- `companion-desktop/settings-handoff.png`: `667ece37b9b0245c2a38c46047ae1a553061a43ae310d154e4c0c07fddd1e1ea`
- `companion-desktop/settings-saved-de.png`: `06c3298130ed2c7d1cfc3b8f59da7be12c7b45fa7c398ac563ab65ba12174e4a`
- `companion-desktop/settings-saved-en.png`: `c84bc874601f4a85dbb5c0201b08669d655b9317d3af59925015c4e74e4a4e5a`
- `companion-desktop/settings-saved-pl.png`: `da21ae13ba89a7df9ac97246105c83ad39b54a947dae1ef996d2d0dd37ec46ec`
- `companion-desktop/settings-saved-uk.png`: `bb948c2694cc0d3436f484037bc6130d1858457fdf5d477d48b8b51519eb9617`
- `companion-desktop/settings-unsaved-de.png`: `d45f719c3f03380c1bed35e6702b617e6617885f949eb6dcb77c414ee73de34a`
- `companion-desktop/settings-unsaved-en.png`: `52ea533e7883f87efdd58aa447bb6b58601d6d15fc101274b17c8e85a977a535`
- `companion-desktop/settings-unsaved-pl.png`: `c73130c5fe0ae30ddf0fa4b0121bba8838d13e36ba532fccddc06d2038786438`
- `companion-desktop/settings-unsaved-uk.png`: `3594a4af368d400c41db176345718d5e741ff6f7ead0bccefdb2c84cae355c6c`
- `companion-desktop/translated-de-1280.png`: `2c9bea8808b9f1fe479d8c3de33f175f47ddcbf97cf1a5d1935785b66f153b42`
- `companion-desktop/translated-de-640.png`: `9f3d3b2743b2eecfb43a784b0e83f4c186453758dab7285868da2a2f7763d11e`
- `companion-desktop/translated-pl-1280.png`: `9bf20ff80bc6ecf1eacfe7d51f44b24bc7a115cc679a5c18a4ee47888b41c6f4`
- `companion-desktop/translated-pl-640.png`: `5016b914f9c46409e914dd8ac06166f343647af51517149104c017fabc0ca6c8`
- `companion-desktop/translated-uk-1280.png`: `7c517400bc80defd78c010eb9bd5bb60de5b99334b818f8459b0536d75196ced`
- `companion-desktop/translated-uk-640.png`: `21e90a1ef9f0d3eea63e0e0499561ccdfe8796945614deac27c317f14f413145`
- `companion-desktop/unsent-native-row.png`: `a04c3db595b7dbbef2b52b54406015c135e1801e6d5e2a9150337865ca25fe51`
- `companion-desktop/utility-handoff.png`: `83d0cee39147c13d97d9e86d2526c55799a57d8e3f871e19f5a10e920fc701d5`
- `companion-mobile/bob-locked.png`: `f13ad211ed5d54d1f4da51a78d04dd57a76804ea4887dd42ee57690a9c164b2a`
- `companion-mobile/denied-private-route.png`: `f13ad211ed5d54d1f4da51a78d04dd57a76804ea4887dd42ee57690a9c164b2a`
- `companion-mobile/draft.png`: `8452d9dd2a46e8cab0c94651bf9f035b5211302af4b794c3bdf0cc266573abde`
- `companion-mobile/layout-project.png`: `899e3430acf087a0b59c1226648512e6d65a4b1046c0bc6e7df9d3a0783a3d59`
- `companion-mobile/layout-safe-area.png`: `5203988f8835dbafc0fcc697e928669161013b93f48d38273aff053649c3198f`
- `companion-mobile/layout-visual-viewport.png`: `6cc74d7ae8e7ab14fc22ac56e05f84f642ab76e3035a81bc970fafe5fa7890a7`
- `companion-mobile/layout-zoom200.png`: `d14c13fc6c75fb9976b39fdd825103ca73a587961103e00f3795cd5a5631e48a`
- `companion-mobile/login-denied.png`: `a2dc37603801116c869bc54175388a9b15d6e9e782394fe460cb60b944e80177`
- `companion-mobile/ordinary-chat.png`: `ea171545f387a822da46f405af5b20d53d172cc2d871f61d18a426f481ba874c`
- `companion-mobile/reply-promoted.png`: `0d4d5ea6380a613fce73110856b0ae235fab901f4f66e25706418c2af159aa3f`
- `companion-mobile/settings-handoff.png`: `46202ed8ccd80f4bfa4bdd34515f144e4868f029a47f9791133faff86228fcca`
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
- `companion-mobile/unsent-native-row.png`: `04bf46f69afa65dcefb5ec5c121ff11283a341e68f1a25dd11c340b2e662a727`
- `companion-mobile/utility-handoff.png`: `37d004c474cd28ca993643d433ee8b4ae1a69b1f7538d5efab84001f0a82218f`

Other retained evidence hashes: `task-6-evidence-companion-fix1-hashes.txt` (observations, `playwright.json`, `companion-fixture-summary.json`, `next.log`, `backend-1.log`).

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

Each run created a new owned home that was verified, torn down and removed (`Removed owned evaluation home` in every log); process groups for backend, Next and Playwright were confirmed stopped with no forced backend cleanup. Working-tree frontend inputs were hashed before and after (1,036 for the browser phases, 4,646 for the full check) and were unchanged. No real `.env`, `data/`, `multi-user/` or credential was read; no dependency, `package.json` or lockfile change; no install or download. Chromium's temporary profile used the operating system's default temporary directory and was removed by Playwright. Installed `node_modules` caches may have been written through the symlink (ignored directories).


## Earlier run (commit e77efc41), kept as history

The first complete result: companion phase `task-6-companion-browser-green-03-final.log` exit 0 (expected 2, 383.2 s), after `task-6-companion-browser-green-02-final.log` failed on two `workspace/resources` 400s; the full check then failed `perf:check` on six rows (/chat 1088, /co-writer 412, /co-writer/[docId] 516, reading 1287, mastery 1058 and the shared layout growth of about +115 KB), which the lazy loading corrected except the reading row. Those logs are retained and are not superseded as evidence of what happened then.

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

Every `progress.md` line containing `Ruling:`, in order, verbatim (22 lines). Where a line states a cost it is part of the line; no cost was added or removed here.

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

Controller rulings in `task-6-cloud-supplement.md` for this resume (summaries): browser evidence is on Chrome for Testing 153.0.8010.12 under Playwright 1.57.0, not the pinned Chromium 143 build 1200 (cost: a newer engine than the recorded qualification); no network, with the fixture and browser counting refusals (required count zero); commits are made by the controller only; real-Chromium IndexedDB (A7) runs inside the same single companion scenario per project, itemised with `test.step`.

Proposed for `progress.md` (not written there; for the controller): (a) the Playwright child of both browser phases runs without `TMPDIR`; the companion phase additionally uses a 3,072 MiB Next worker heap and an empty font mock (cost: the companion phase differs from the original phase in those settings; the original phase differs only by `TMPDIR`); (b) the audit has no reload recovery and fails on any unexplained non-2xx answer (cost: a persistent projection 503 now fails the run instead of being masked); (c) `npm run check` is reported only as run, exit 1.

## Review dispositions and what remains

C1 to C5 have independent reviews recorded by the controller; the only review text read for this file besides the C6 review is `task-5-fix1-review.md` (C5 round 1: approved, 0 Critical, 0 Important, 3 Minor). The C6 review (`task-6-review.md`, e77efc41) findings are dispositioned in `task-6-report.md` (fix round 1). This fix round has not had an independent re-review yet. Remaining AVEN execution, Step 5 and qualification gates, speech hardware, provider quality, billing and remote cancellation are outside this evidence. Stop for owner review at the delivery gate.
