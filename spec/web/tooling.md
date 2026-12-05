# Web tooling

## Overview

Frontend scripts/configuration, dependency boundaries, Proxy entry point, lint extension and shipped public assets. This contract documents configuration without executing it.

## Key files

This contract owns 115 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/.dependency-cruiser.cjs` | Module/global declarations or configuration |
| `web/.prettierignore` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/.prettierrc.json` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/eslint.config.mjs` | Module/global declarations or configuration |
| `web/eslint/i18n-plugin.mjs` | Module/global declarations or configuration |
| `web/next-env.d.ts` | Module/global declarations or configuration |
| `web/next.config.js` | Module/global declarations or configuration |
| `web/package-lock.json` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/package.json` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/playwright.config.ts` | Module/global declarations or configuration |
| `web/postcss.config.js` | Module/global declarations or configuration |
| `web/proxy.ts` | `proxy`, `config` |
| `web/public/agent-icons/README.md` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/agent-icons/deepseek-harness.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/agent-icons/hermes.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/agent-icons/kimi.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/agent-icons/mimo-code.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/agent-icons/openclaw.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/agent-icons/opencode.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/apple-touch-icon.png` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/banner.png` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/favicon-16x16.png` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/favicon-32x32.png` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/knowledge-engine-icons/README.md` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/knowledge-engine-icons/graphrag.png` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/knowledge-engine-icons/lightrag.jpg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/knowledge-engine-icons/llamaindex.png` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/knowledge-engine-icons/marginnote.png` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/knowledge-engine-icons/obsidian.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/knowledge-engine-icons/pageindex.png` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/knowledge-engine-icons/tencent-ima.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/logo-ver2.png` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/logo.png` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/logo_black.png` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/LICENSE.llama-brand` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/LICENSE.lobehub` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/aihubmix-color.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/alibabacloud-color.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/anthropic.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/api-route.png` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/atlascloud.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/azure-color.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/baidu-color.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/baiducloud-color.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/bailian-color.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/bocha-color.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/brave.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/bytedance-color.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/byteplus.png` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/cheaperinference.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/codebuddy-official.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/cohere-color.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/deepseek-color.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/doubao.png` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/duckduckgo.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/edenai-dark.png` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/edenai.png` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/exa-color.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/firecrawl-color.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/futureinfra.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/gemini-color.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/githubcopilot.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/groq.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/jina.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/lemonade.ico` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/llama-BRAND-USAGE.txt` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/llama-cpp-dark.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/llama-cpp.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/lmstudio.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/minimax-color.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/mistral-color.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/moonshot.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/novita-official.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/nvidia-color.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/ollama.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/onomeo.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/openai.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/openrouter.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/openvino.ico` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/opper-dark.png` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/opper.png` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/orcarouter.png` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/perplexity-color.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/qwen-color.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/requesty.png` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/searxng.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/serper.png` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/serply.png` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/siliconcloud-color.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/sources.json` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/stepfun-color.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/tavily-color.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/unifically.webp` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/vllm-color.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/volcengine-color.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/xiaomimimo.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/public/provider-icons/zhipu-color.svg` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/scripts/build-brand-icons.mts` | Module/global declarations or configuration |
| `web/scripts/build.mjs` | `packageStandaloneAssets` |
| `web/scripts/compact-locale-loader.cjs` | Module/global declarations or configuration |
| `web/scripts/copy-pdfjs-assets.mjs` | `copyPdfjsAssets` |
| `web/scripts/dev.mjs` | Module/global declarations or configuration |
| `web/scripts/generate-contracts.mjs` | Module/global declarations or configuration |
| `web/scripts/i18n_audit.mjs` | Module/global declarations or configuration |
| `web/scripts/i18n_parity.mjs` | Module/global declarations or configuration |
| `web/scripts/next-type-includes.mjs` | `configureTypeIncludes`, `removeNextTypeIncludes` |
| `web/scripts/probe-right-edge.mjs` | Module/global declarations or configuration |
| `web/scripts/register-node-test-aliases.cjs` | Module/global declarations or configuration |
| `web/scripts/route_budgets.mjs` | Module/global declarations or configuration |
| `web/scripts/run-node-tests.mjs` | Module/global declarations or configuration |
| `web/scripts/typecheck.mjs` | Module/global declarations or configuration |
| `web/tailwind.config.js` | Module/global declarations or configuration |
| `web/tsconfig.json` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/tsconfig.node-tests.json` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/vitest.config.mts` | Module/global declarations or configuration |

## Interface

### Configured commands and build boundary

`web/package.json` declares dev/predev/dev:turbo/predev:turbo, build/start, lint/typecheck, test:node/test:unit/test:unit:watch, contracts:generate/contracts:check, check:fast/check, perf:check/build:perf, i18n:parity/i18n:audit/i18n:audit:strict/i18n:check, architecture:check, audit/audit:ui/audit:report, test:e2e:critical/test:e2e:multi-worker, build:brand-icons. This is the full script-name surface; each value remains authoritative in the manifest.

- `[web/scripts/build.mjs:packageStandaloneAssets]` verifies standalone server/static output, copies static assets under the active dist name and copies public assets. The entry wrapper snapshots/restores generated Next inputs, uses a process-specific build tsconfig, copies PDF.js WASM, and uses Webpack locally/Docker while leaving Vercel's builder choice intact.
- `[web/scripts/next-type-includes.mjs:configureTypeIncludes]` binds generated type globs to the active output directory; `[web/scripts/next-type-includes.mjs:removeNextTypeIncludes]` removes all historical Next generated globs for isolated source typecheck.
- `[web/scripts/copy-pdfjs-assets.mjs:copyPdfjsAssets]` requires the installed pdfjs-dist WASM source and replaces the public decoder destination; predev and build invoke it.
- `[web/next.config.js:nextConfig]` sets standalone output/tracing root, configurable dist/tsconfig paths, Mermaid transpilation, Cytoscape aliases, locale compaction loader, 210 MiB Proxy clone limit and 30-minute proxy timeout. Its configuration reads JSON settings and deployment environment overrides when executed; this task read only configuration source, never those runtime files.
- `[web/scripts/dev.mjs:memoryBudgetMB]` considers host/cgroup memory; the dev wrapper preserves explicit NODE_OPTIONS heap limits or uses half available memory capped at 4096 MiB, then forwards terminal signals to Next.
- `[web/scripts/route_budgets.mjs:main]` measures raw production client JS for eight routes plus root shell using a temporary Next server; it expects `.next` and checks root redirect. It is an executable performance check, not passive metadata.

### Dependency/lint contract

`web/.dependency-cruiser.cjs` rejects circular dependencies; contracts importing upward; shared importing app/components/context/features; feature model/store/transport importing UI (SettingsStore exception); lib importing UI; and any route-page imports. The configured command scans app/components/context/contracts/features/hooks/lib/shared using tsconfig resolution.

`web/eslint.config.mjs` enables the local i18n literal-text rule as warning, requires canonical shared Tooltip imports, disallows full `motion` imports under strict LazyMotion, and narrowly disables set-state-in-effect for vendored upstream hooks. Generated build/dependency/report/PDF assets are excluded. `web/eslint/i18n-plugin.mjs` checks human JSX text and literal title/placeholder/alt/aria-label strings.

- web/proxy.ts: `[web/proxy.ts:proxy]` — `proxy(req: NextRequest): NextResponse`; `[web/proxy.ts:config]`.
- web/scripts/build.mjs: `[web/scripts/build.mjs:packageStandaloneAssets]` — `packageStandaloneAssets(sourceRoot, distDir)`.
- `web/scripts/build.mjs` forwards `export { restoreAll };`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state.
- web/scripts/copy-pdfjs-assets.mjs: `[web/scripts/copy-pdfjs-assets.mjs:copyPdfjsAssets]` — `copyPdfjsAssets()`.
- web/scripts/next-type-includes.mjs: `[web/scripts/next-type-includes.mjs:configureTypeIncludes]` — `configureTypeIncludes(contents, distDir)`; `[web/scripts/next-type-includes.mjs:removeNextTypeIncludes]` — `removeNextTypeIncludes(contents)`.

## Depends on / used by

External imports: `@playwright/test`, `eslint-config-next`, `next/server`, `node:child_process`, `node:fs`, `node:net`, `node:os`, `node:path`, `node:url`, `playwright`, `prettier`, `simple-icons`, `typescript`, `vitest/config`.
Cross-contract implementation dependencies: `web/lib/api.ts`, `web/lib/backend-forward.ts`, `web/lib/backend-runtime-config.ts`, `web/lib/brand-slugs.ts`, `web/lib/proxy-policy.ts`.
Observed direct importers: No direct importer found in the eligible JS/TS inventory; framework discovery, dynamic import and asset use are separate mechanisms.

## Invariants

- `scripts/e2e-fixture-stack.mjs --explainer` explicitly selects the separate
  Quiet browser project and test-only Python server. The default invocation
  retains the legacy lesson project. The opt-in path refuses occupied ports,
  seeds a temporary synthetic TTS catalog, enables Quiet prerequisites only in
  that child process and keeps Interactive disabled. Completion timing/status
  routes exist only in the test server and require a loopback nonce. Playwright
  is spawned directly through Node so argument boundaries survive on Windows;
  existing teardown restores generated Next inputs and removes owned temporary
  home/build state.

- Build/typecheck wrappers use temporary process-specific tsconfig paths and restore generated inputs in finally. These safeguards apply when scripts execute; no such execution occurred during documentation.
- Generated contract checking compares formatted generated types against checked-in outputs using temporary files, exits nonzero for drift in check mode, and cleans temporary directories. It consumes saved schemas; it does not import the backend exporter.
- Configured `check:fast` sequences contract, architecture, type, Node/unit tests, lint and i18n checks; `check` adds build and performance budget check. A script's existence is not evidence of a passing check.

- `[web/scripts/build.mjs:packageStandaloneAssets]` has an explicit failure branch: `throw new Error( 'Next build did not produce a complete standalone bundle in ${distRoot}', );`.
- `[web/scripts/copy-pdfjs-assets.mjs:copyPdfjsAssets]` has an explicit failure branch: `throw new Error( 'Missing PDF.js decoder assets at ${sourceDir}. Run npm install first.', );`.
- `[web/scripts/route_budgets.mjs:assertBuildPresent]` has an explicit failure branch: `throw new Error("Missing .next build output. Run 'npm run build' before 'npm run perf:check'.");`.
- `[web/scripts/route_budgets.mjs:waitForServer]` has an explicit failure branch: `throw new Error('Next server exited before readiness:\n${processState.output}');`.
- `[web/scripts/route_budgets.mjs:waitForServer]` has an explicit failure branch: `throw new Error('Timed out waiting for the production server:\n${processState.output}');`.
- `[web/scripts/route_budgets.mjs:loadRouteChunks]` has an explicit failure branch: `throw new Error('${requestPath} returned HTTP ${response.status} during route measurement');`.
- `[web/scripts/route_budgets.mjs:assertRootRedirect]` has an explicit failure branch: `throw new Error('/ must redirect to /chat, got HTTP ${response.status} to ${location || "(none)"}');`.
- `[web/scripts/route_budgets.mjs:chunkSize]` has an explicit failure branch: `throw new Error('Build HTML references missing client chunk ${chunkPath}');`.

## Side Effects

- `web/scripts/route_budgets.mjs`: explicit calls to `server.close`, `fetch`, `setTimeout`.

## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.


## Slice 1 implementation delta — 2026-11-12

The preceding source snapshot and historical claims remain unchanged. This dated addition describes the reviewed tracking slice; final whole-slice review is pending.

`web/playwright.config.ts` adds responsibilities-desktop and responsibilities-mobile (Desktop Chrome/Pixel 7, reduced motion) selecting the dedicated audit, excluded from generic ui-audit. Public runner invokes installed pinned Playwright CLI directly with one worker/retries 0, never npx fetch/download/fallback. Existing `web/next.config.js` and `web/tests/next-config-runtime-home.test.ts` honor explicit isolated DEEPTUTOR_HOME when locating settings instead of silently reading repository data.

The final browser runner starts Next from its own validated byte-identical tracked working-tree frontend snapshot plus version metadata, with an exact link to installed ordinary web/node_modules. Source paths/ancestors/file identity/hardlinks/copy and teardown hashes are checked; concurrent edits are preserved and fail verification. Nonce dist/tsconfig/next-env outputs live only inside that project. All owned processes stop before unlink/home cleanup; uncertainty retains the home. Direct contracts/typecheck/check:fast still target the actual worktree. This supersedes the earlier shared declaration snapshot/restore setup for browser startup.

For a prebuilt frontend, `--packaged-runtime` starts the supplied standalone directory directly. The runner checks its build ID against the enclosing distribution and records the build ID and server SHA-256 in `next-runtime.json`. It still runs the checkout’s Playwright tests against a fresh local backend. The private source snapshot applies to runs that compile the frontend.

A2 `web/scripts/generate-contracts.mjs` compares only CRLF-pair/LF representation equivalence before deciding unchanged; both check/generate preserve equivalent raw bytes, and real content drift still fails. This supersedes LF-mirror-only verification; no .superpowers dependency in public runner. Test-only Next heap 1536MiB and private outer one Vitest worker are disclosed host resource choices, not app/canonical budget changes. [Evaluation](../../docs-for-user/responsibility-lifecycle-evaluation.md), [results](../egm/persistent-personal-agent/implementation/slice_01_results.md).


## Companion interaction C6 delta — 2026-11-14

The preceding text and the Slice 1 delta remain unchanged, including the default `--phase browser` acceptance (`responsibilities-desktop` and `responsibilities-mobile`, exactly two expected, zero flaky/skipped/unexpected).

`web/playwright.config.ts` adds two opt-in projects, `companion-desktop` (Desktop Chrome) and `companion-mobile` (Pixel 7), both with reduced motion and both selecting only `web/tests/e2e/companion.audit.ts`, which the general `ui-audit` project now ignores. When the optional environment variable `PW_CHROMIUM_PATH` is set, the responsibility and companion projects pass it as `launchOptions.executablePath`; when unset (the qualified host) launch behaviour is exactly as before. Most Chromium projects also read it, including the general `ui-audit` project, so their audits can run on a host without the pinned Playwright browser. The `lesson-journeys`, `explainer-journeys`, `figure-journeys`, `critical-turns`, `multi-worker-turns-desktop`, `multi-worker-turns-mobile`, `epub-reader-chromium` and `epub-reader-webkit` projects do not read it.

`scripts/verify_responsibility_slice.py` gains `--phase companion-browser`: the existing fresh-home, process-tree, private Next project and Playwright CLI path, with the separate fixture mode `--mode companion` passed explicitly to both `bootstrap` and `serve`, exactly the two companion projects (one worker, zero retries, exactly two expected, zero unexpected/skipped/flaky) and a post-exit check of the fixture's own summary (zero outbound attempts, scoped patches restored, expected engine turns). That phase starts the Next development worker with a 3072 MiB heap (the 1536 MiB bound used by the original phase restarted the worker while compiling /chat and /settings) and with `NEXT_FONT_GOOGLE_MOCKED_RESPONSES` pointing at an empty table in the owned home, so `next/font` makes no network request and uses its fallback font. The original phase keeps its 1536 MiB bound and its behaviour.

Runner additions that apply to every phase and keep Windows behaviour unchanged: a non-Windows qualified interpreter is checked for existence but its virtual-environment symlink is not dereferenced; `TMPDIR` joins the allowlisted keys (the evaluation app requires its home to sit in the process temporary directory), except for the Playwright child, which runs without it because Chromium's profile socket path is limited to 107 bytes; `PW_CHROMIUM_PATH` is the only added pass-through variable and must name an existing file. `project_files(env, full=False)` additionally selects the approved untracked `create` rows of the public companion inventory (an explicit list, no untracked-tree scan, same path, ancestor, opened-identity, hash and concurrent-edit checks, no Git staging). `next_inputs(env, evidence, full=True)` projects the whole tracked tree plus those creates into the owned home with a private `git init`/`add -f` (tests that run `git ls-files` need a repository) and does not create nonce Next outputs, so the exact `npm run check` runs in the private copy with its ordinary `.next`; production build and performance budgets are not changed. Next-mutated declarations stay in the private copy.

Observed on the Linux container (Chrome for Testing 153.0.8010.12 with Playwright 1.57.0, not the pinned Chromium 143 build 1200, not the Windows qualification): `--phase companion-browser` finished with exactly two expected, zero unexpected, skipped or flaky, one worker, zero retries; the original `--phase browser` still finished with two expected and zero otherwise. Through the full-tree projection the exact `npm run check` passed `check:fast` (Node 1,329, Vitest 1,228 in 176 files, lint 0 errors, i18n), the production build passes only with Next's offline font hook (no network), and `perf:check` fails six unchanged budgets that the same build at the pre-companion commit meets except the reading route. See the dated results for logs and hashes.

### C6 fix round 1 — 2026-11-14

Corrects and supersedes the observed-evidence paragraph above; earlier bytes are unchanged. After the controller's lazy loading of the companion panel (`web/features/companion/lazy.tsx`), the exact `npm run check` through the full-tree projection still exits 1: `check:fast` passes (Node 1,329, Vitest 176 files / 1,236 tests, lint 0 errors, i18n), the build passes only with Next's offline font hook, and `npm run perf:check` fails a single row, the reading session route (1,199 KB against an unchanged budget of 1,160 KB). That route had 1 KB of headroom before any AVEN work, about 13 KB were added by Slice 1 and about 27 KB by the companion's layout-level chat adapter; its budget is an open owner decision. The Playwright child of both browser phases (not only the companion phase) runs without `TMPDIR`. The runner now prints a `Companion counters` line per project taken from the audit (engine turns, outbound, voice, canonical commands, reload recoveries, projection 503s, console errors, non-2xx answers). Layout evidence of the companion phase uses the fallback font because the development server's font fetch is mocked off.

### Correction to the reading-route attribution — 2026-11-14

Corrects the previous paragraph's split; earlier bytes are unchanged. Only three route totals were measured on production builds (reading session route: 1,159 KB at 410c8290, 1,172 KB at 2328e546, 1,199 KB after lazy loading of the panel). The statements that the companion's layout-level chat adapter adds "about 27 KB" and Slice 1 "about 13 KB" are estimates read off those differentials, not measurements of those modules, and the differential also contains the other C2 to C5 shared components and a Slice 1 correction wave. An approximate rolldown bundle of the workspace layout's imports (not the production build; `final-layout-attribution-01.log`, script `final-layout-attribution.mjs`) lists `features/chat/ChatStateAdapter.tsx` and the Slice 1 responsibilities reader (`model.ts`, `useAvailability.ts`, `pending.ts`, `api.ts`) as the largest contributors to the growth since 410c8290, with indicative sizes only. Whether part of either could be deferred was not probed. The budget is unchanged and remains an open owner decision.


## Slice 2 implementation delta — 2026-11-15

The preceding text, the Slice 1 delta and the companion paragraphs remain unchanged. This dated addition describes the handoff runner phases; the independent implementation review and results record are still being completed.

`web/contracts/schema/openapi.json` and `web/contracts/generated/api.ts` gain the handoff operation and schemas by generation only; `npm run contracts:check` and the runner's contracts phase keep the turn-v2 hashes. `scripts/verify_responsibility_slice.py` adds the phases `handoff-model`, `handoff-storage`, `handoff-http`, `handoff-process` and `handoff` (all four in that order, each in its own fresh home); the existing `model`, `storage`, `http`, `contracts`, `browser` and `companion-browser` phases are unchanged. `handoff-storage` and `handoff-http` require the qualified storage gate; `handoff-process` needs Linux (SIGKILL and process-group evidence) and elsewhere prints NOT RUN and exits 2, never a pass. The phase also runs an unprivileged-user probe as a harness step rather than a test case, and reports `run: passed`, `run: failed` or `not run: <reason>`. The runner's reach into the private Next project includes the web creates of the Slice 2 inventory. The `handoff-desktop` and `handoff-mobile` Playwright projects, the handoff browser audit and a browser runner phase are the plan's T8 and are not described or claimed here; this record covers no browser evidence for the handoff section.


## Slice 3 tooling and gate correction — 2026-11-16

The runner now also projects creates listed in `slice_03_file_inventory.json`. Phase `accounting` runs the five N3 domain/ledger/owner/wire/HTTP files with qualified storage and rejects skipped cases. Phase `accounting-process` runs the Linux-only N3 process file and then the unchanged level 2 handoff-process group; it prints NOT RUN and exits nonzero on other hosts. Phase `accounting-browser` uses the accounting-desktop and accounting-mobile projects (Pixel 7) against one real level 3 store, with separate fixture payers, private listener and externally killed/replaced workers. It too requires Linux. The ordinary `browser` and `companion-browser` phases remain separate gates. `contracts` regenerates through the existing exporter/generator and preserves turn-v2 hashes.

`npm run check` is the required full gate, including production build and unchanged route budgets; `check:fast` cannot qualify the budgets. In particular `/co-writer` must fit its existing 320 KB limit. Actual final-tree outcomes, host/tool versions and any environment blockers are in [Slice 3 results](../egm/persistent-personal-agent/implementation/slice_03_results.md), superseding earlier pending-verification statements.

## Slice 4 verification entry points — 2026-11-16

The existing isolated responsibility runner gains additive `effects`, `effects-process` and `effects-browser` phases; it stages inventoried new web files in its private Next project and keeps existing phases unchanged. Playwright adds effects desktop and Pixel 7 projects, excluded from the broad unrelated ui-audit project. Lazy effects strings join parity/audit explicitly. Required full frontend verification remains exactly `npm run check`, with unchanged route budgets. On the current 8 GiB Windows host the controller bounds Vitest to two workers and Node heap to 3,072 MiB, one heavy workload at a time; these are runner resource settings, not relaxed assertions, timeouts or performance budgets. Actual source identity/results and any unresolved old companion failure are recorded in [N4 results](../egm/persistent-personal-agent/implementation/slice_04_results.md).

The scoped 32-case frontend run uses one worker and is a component/model check, not a replacement for that full gate. The first 17-case native process run was 10 passed/seven failed because a private fixture append wrapper dropped the receiver's byte-count return; preserving its return and acceptance-hook kwargs fixes the fixture without relaxing assertions. One later exact native success smoke passed, but it does not convert the unrepeated full phase into a pass. Browser projects and final backend/API/contracts/full frontend gates remain pending. Linux-only legacy phases retain NOT RUN behavior on this Windows host, and stronger OS containment/power-loss/restore remain outside the new native fixture's claim.

## Packaged Coworker browser audit — 2026-11-20

`--phase companion-browser` now builds the private frontend with the standard Webpack build wrapper and starts its packaged standalone server on loopback. `--companion-dev` selects the development worker with authenticated route warm-up. Packaged verification starts with a fresh browser context and runs without route warm-up. The build uses local fixture font fallbacks to keep browser layout checks offline. The source manifest, build log, build ID and server hash are retained with the Playwright report.

The audit records the scoped Profile document load, native Profile content and launcher readiness independently. It checks the exact workspace destination after the real Responsibilities link click, the destination heading, closure of the chat dialog, and the first route-owned event stream request. An explicit reply handoff opens the native review with the cited reply, blank outcome, and focus on the title. The audit verifies the opaque URL hint, keeps the reply out of browser storage, and returns to the original chat without reopening either dialog. Both projects require zero canonical tracking commands across these steps. A separate explicit acceptance checks one native command, its matching receipt, and the return link to the authorized source chat. The runner uses one worker, zero retries, and the original native fixture verification after shutdown.

`--phase n6-browser --packaged-browser` uses the same standalone build for the occurrence and Inbox audit. The N6 owner, worker, effect receiver and restart gates stay in that phase. The option avoids development compilation on the first authenticated route. The existing N6 development invocation remains available when running without the option.
