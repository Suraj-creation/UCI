# OpenDots: pinned static reverse-engineering dossier

Repository `CopilotKit/OpenDots`, commit `3e10a7b5fb546aa760111fffba492c0fec1628a7`, reviewed 2026-11-07. **Seen** means visible in source or metadata; **inferred** means a static consequence; **unknown** means not established. No repository code/tests/services/containers were executed, no dependencies installed, no databases opened, no provider accounts accessed, no git edits/commits. All writes confined to assigned temporary scratch. Static traces below are not observed runtime executions.

Source citation convention: `path:lines` resolves beneath [this pinned source tree](https://github.com/CopilotKit/OpenDots/tree/3e10a7b5fb546aa760111fffba492c0fec1628a7). Each inspected file has its SHA256, line count, read ranges and pinned source URL in `evidence.json`. Specific links are provided for the critical claims. Test declarations and selected assertion bodies are distinguished there.

## 1. Identity, provenance, license

**Seen.** Package `opendots` version `0.1.0`, private ESM, self-hosted personal-agent template. GitHub connector confirms exact commit, timestamp `2026-11-03T09:17:11Z`, subject “fix: keep the owner screen refresh out of the Computer activity log (#94).” Diff touches ComputerService, ComputerStore, computer tests. Main source MIT copyright Atai Barkai; carried OpenBot notice MIT copyright 2026 CopilotKit (`package.json:1-26`, `LICENSE:1-21`, `deployment/computers/LICENSE.openbot:1-21`). This is inventory, not legal analysis of the dependency closure.

Pinned codeload archive SHA256 `f044e925af52e1ab98866bf3fed79cc58daa3098216dfbaeb7584ac3f1baa8ae`, 207 regular files extracted. Python stdlib extraction rejected absolute/traversal paths, skipped non-regular entries, checked resolved destinations. `provenance.json` records acquisition. This does not independently authenticate a signed upstream tree.

## 2. Dependency pins and actual OpenBot lineage

**Seen.** Node engine >=24. Checked-in package-lock resolves AG-UI client/core `0.0.59`; CopilotKit core/react-core/runtime `1.75.0`, channels `0.11.0`; Composio `0.22.0`; MCP SDK `1.31.0`; TanStack AI `0.63.0`, AI OpenAI `0.25.1`; Hono `4.13.11`; Playwright `1.63.0`; React `19.3.0`; Zod `4.6.5`; Vitest `4.1.11`; TypeScript `6.0.3`. Tiptap manifest pins `3.31.3`. Exact lock entry ranges, tarball URLs/integrities are in evidence.json. Dependency implementations were not installed/read.

**Seen, crucial.** OpenDots builds OpenBot **`b6932d31a8d6e7896c15139dfc27a6c6911deb27`**, both computer image and supervisor additional context. Images `opendots-computer:b6932d3`, `opendots-supervisor:b6932d3-dot-auth`; supervisor uses Bun `1.3.14-alpine`, upstream frozen bun.lock, then narrow local patch. Do not attribute another OpenBot revision/latest to this dependency. [compose.computers.yml:1-30](https://github.com/CopilotKit/OpenDots/blob/3e10a7b5fb546aa760111fffba492c0fec1628a7/compose.computers.yml#L1-L30).

**Seen.** `hardenSupervisorEnvironment` requires exactly one literal upstream `const computerToken = env.COMPUTER_TOKEN?.trim() || undefined;`; fails on missing/ambiguous contract. Requires trimmed master >=24 characters, substitutes HMAC-SHA256(master, `opendots-computer:` + botId), so children receive per-Dot credential. Upstream retains container/volume/lifecycle ownership. [harden-supervisor.mjs:4-18](https://github.com/CopilotKit/OpenDots/blob/3e10a7b5fb546aa760111fffba492c0fec1628a7/deployment/computers/harden-supervisor.mjs#L4-L18). **Unknown here:** exact b693 upstream implementation, separately examined by coordinating research.

## 3. Process boundaries and module map

**Seen.** Main Node process instantiates Store, WorkspaceStore, Platform, Runner, Hono and HTTP server (`index.ts:18-125`). It handles local ledger, model tools, MCP, Composio, voice control, scheduler and Channels registration. Optional public-read research browser is separate Node/Playwright; optional Bun supervisor gets Docker socket and creates computers. Main modules: Store=settings/tasks/runs/events/preferences/telemetry; WorkspaceStore=spaces/dots/thread bindings/calls/captures/shared sub-stores; Platform=SDK and surface coordination; DotAgent=per-turn model/tools; ComputerService=gateway; ConnectionService=MCP sessions; Pages/PageService=revision/thread coordination; VoiceService=voice lifecycle.

**Inferred.** This Runner is in-process with direct Store access, not evidence of independently operated workers using an owner-mediated ledger. Hosted Intelligence is an external dependency, not proof of local parent authority. No AVEN design decision follows.

## 4. Data, persistence ownership and transaction domain

**Seen.** Store and WorkspaceStore each open independent `DatabaseSync(database)` handles on **the same pathname** (`index.ts:28-33`). Both issue WAL and busy_timeout=5000. Neither examined constructor explicitly sets synchronous=FULL. Actual runtime pragma/defaults unknown: no DB was opened. [store.ts:25-71](https://github.com/CopilotKit/OpenDots/blob/3e10a7b5fb546aa760111fffba492c0fec1628a7/src/server/store.ts#L25-L71), [workspace.ts:10-69](https://github.com/CopilotKit/OpenDots/blob/3e10a7b5fb546aa760111fffba492c0fec1628a7/src/server/workspace.ts#L10-L69).

Store owns setup_telemetry/settings/tasks/runs/events/memories. Workspace handle owns spaces/dots/dot_spaces/thread_bindings/task_threads/calls/captures and is passed to ComputerStore, ConnectionStore and Pages; their tables include computer permissions/audit, MCP connections/approvals/actions, pages/reviews/page_threads. Store transactions use synchronous closure and BEGIN IMMEDIATE; Workspace/Pages have their own transactions.

**Inferred.** A common SQLite file does not make operations across these two handles one application transaction. Task insertion/event and subsequent workspace.bindTask are sequential, with no common transaction in route; binding failure can leave queued task. Remote createThread then local bindThread also crosses independent domains. [app.ts:149-155](https://github.com/CopilotKit/OpenDots/blob/3e10a7b5fb546aa760111fffba492c0fec1628a7/src/server/app.ts#L149-L155). Page local mutations/receipts *can* share the Workspace handle transaction. Remote computer, model, MCP, voice and Intelligence effects are not SQLite-atomic.

**Seen.** Conversation history is fetched from Intelligence, not persisted as message rows in these local bindings (`platform.ts:168-183`). OpenBot persistent volumes own computer files/browser profiles. **Unknown:** hosted retention/encryption/atomicity. No shared-payer financial budget ledger was identified in the examined modules; token/time/attempt caps are execution limits, not financial accounting evidence.

## 5. End-to-end chat trace

**Seen static trace:** Chat useAgent(UI id chat-thread, runtimeAgentId Dot, threadId) -> connectAgent -> add contextual user message -> copilotkit.runAgent -> API middleware -> workspace `/copilotkit/*` -> Platform.handle -> validateRuntimeScope -> SDK handler -> runtime agents map -> DotAgent verifies Dot/thread/config -> initial policy snapshot/watchers -> tool/memory selection -> OpenAI-compatible Chat Completions adapter(maxRetries1) -> BuiltInAgent(type tanstack) -> convert input -> TanStack chat -> AG-UI events/UI. `Chat.tsx:64-69,132-178`; `workspace-routes.ts:226`; `platform.ts:81-112,185-210`; `dot-agent.ts:102-168,301-467`.

**Seen.** Client system/developer messages filtered, forwardedProps cleared, only canonical page/connection review tools accepted. Completion cap2200 tokens, maxIterations10 with Composio/learned delivery otherwise5. [dot-agent.ts:375-427](https://github.com/CopilotKit/OpenDots/blob/3e10a7b5fb546aa760111fffba492c0fec1628a7/src/server/dot-agent.ts#L375-L427). **Unknown:** SDK internal event persistence/websocket guarantees.

## 6. Owner authentication, scope and permissions

**Seen.** Defaults loopback:4310; external bind requires OWNER_TOKEN >=24. API body cap1MB, origin/cross-site checks, recognized-host protection tokenless, timing-safe bearer comparison tokened, JSON mutations (`index.ts:18-27`; `app.ts:30-92`). One configured owner; UI stores token in sessionStorage (`api.ts:1-30`). Runtime allowlist matches whole path and method, reconciles Dot/thread body/query/path, denies inspector/reserved suffixes and misleading prefixes (`runtime-scope.ts:1-81`). requireThread binds owner and optional Dot (`workspace.ts:294-298`).

Global research/memory default on, apps off; Dot policy and Space grants; computer enabled/browser/files/shell all off. DotAgent compares initial/current selected settings, Dot flags, Space IDs and connection fingerprint each100ms and wrapper calls; aborts changes (`store.ts:18-24`; `dot-agent.ts:133-168`; `computer-store.ts:12-18`). Role instructions/name are not compared fields. SECURITY.md calls this a single-owner prototype requiring additional multi-user enforcement (`SECURITY.md:1-16`).

## 7. Current authority, external handoff, uncertain effects

**Seen.** Computer action checks before discovery, polls50ms, rechecks after awaited running(), checks abort then enters json/fetch without intervening await or open DB transaction; checks after response too. This is concrete final-boundary recheck placement. Abort/failed audit does **not** prove remote action stopped/no effect. [computer-service.ts:324-378](https://github.com/CopilotKit/OpenDots/blob/3e10a7b5fb546aa760111fffba492c0fec1628a7/src/server/computer-service.ts#L324-L378).

**Seen static risk.** MCP wrapper checks/re-resolves tool, then ConnectionService.call awaits client.connect before callTool with no new policy callback at actual tool handoff. Approval route checks bound approval/tool then claims, but same async-connect gap exists; route deliberately ignores tab-close and does not check global paused in examined implementation. Permission changes during connect are not revalidated by this adapter at callTool dispatch. Not a runtime exploit claim or claim about unseen SDK behavior. [connection-tools.ts:24-49](https://github.com/CopilotKit/OpenDots/blob/3e10a7b5fb546aa760111fffba492c0fec1628a7/src/server/connection-tools.ts#L24-L49), [connections.ts:152-168,281-300](https://github.com/CopilotKit/OpenDots/blob/3e10a7b5fb546aa760111fffba492c0fec1628a7/src/server/connections.ts#L281-L300), [connection-routes.ts:136-175](https://github.com/CopilotKit/OpenDots/blob/3e10a7b5fb546aa760111fffba492c0fec1628a7/src/server/connection-routes.ts#L136-L175).

**Seen.** Composio wrapper check at execute entry -> await session.execute(signal) -> return data/error; no durable per-action gate there (`composio-tools.ts:19-54`). Unauthorized sends/purchases forbidden in prompt (`dot-agent.ts:364`), not universal executable effect classifier. Idempotency/session instant:false/prompt rules cannot establish current authority or no effect.

## 8. Computer capabilities, identity and audit

**Seen static trace:** computer_* wrapper/check -> action(agent)/schema -> pending audit -> allowed -> supervisor GET /computers -> exact Dot endpoint -> recheck -> child call with HMAC bearer+x-openbot-bot-id -> bounded/redacted result -> recheck -> finish audit. Agent enumeration excludes human_* and exposes no lifecycle/policy controls (`computer-tools.ts:4-29`; `computer-service.ts:41-63,152-196,230-267,324-395`).

Dot/namespace identifier validation; expected namespace-computer-Dot identity; endpoint must exact child DNS:4100 or matching supervisor-local loopback port, HTTP root/no credentials/query/hash. Redirects error; response4MB, deadline70s, tokens redacted, exec result command removed. Schemas bound relative paths, exec1-60s, click/type refs+snapshotId (`computer-service.ts:64-183`; `computer-types.ts:33-105`). Upstream sandbox/cancellation strength unknown here.

Audit action/actor/outcome/time only; retains1000 completed per Dot plus pending, serves50 with rowid ties. Failed includes unavailable/cancelled/timed out, not no-effect. Pin intentionally suppresses successful owner screenshot refresh audit, preserving failed refresh (`computer-store.ts:7-49`; `computer-service.ts:380-395`).

## 9. Supervisor, egress, takeover

**Seen.** Supervisor gets Docker socket, supervisor token, master computer token, namespace/image, default2GiB memory/runtime; host port loopback4312. Container overlay removes port, internal control network plus named computers network. Declarations alone do not prove full egress restrictions (`compose.computers.yml:19-54`; `compose.computers-app.yml:3-22`).

Owner control reads control, creates/reuses request and posts take/release with requestId. Take checks browser grant before and after resolving endpoint; release remains possible after revocation. Contract exposes holder/requested/transitioning/resumeSnapshotRequired; HTTP409 instructs snapshot refresh/wait, no bypass. Actual serialized enforcement is upstream (`computer-service.ts:88-91,269-322`).

Separate research browser: GET only allowed resource types, JS off/serviceWorkers blocked/no downloads,50 requests,40s, one busy session, public DNS validation/pinning/no redirects/5MB resource. These controls **are not evidence of interactive computer policy** (`src/browser/index.ts:27-127`; `security.ts:3-60`; `transport.ts:4-79`).

## 10. Specialists and orchestration

**Seen.** Dot record has name/instructions/default Space, grants, research/memory/apps flags, Composio toolkit/session policy hash, learning settings. Runtime enumerates Dot agents; clone creates wrapper sharing same Dot ID (`workspace.ts:104-182,196-253`; `platform.ts:89-104`; `dot-agent.ts:37-63`). No autonomous child specialist process/planner hierarchy is established by this inspected DotAgent loop. “Specialist” here means selected configured agent. This is a scoped observation, not global absence certification.

## 11. Background job trace, claims and scheduling

**Seen static trace:** POST tasks validates config/research/owned thread -> create queued task -> bindTask -> Runner1s single-active tick -> Store.claim BEGIN IMMEDIATE -> reject paused/research-disabled -> expire old running into interrupted -> select queued/due completed -> UUID lease+running run+event -> callback taskThread -> Platform.turn -> runThreadTurn /info discovery -> Node IntelligenceAgent -> marked scheduled user message -> runAgent/current assistant text -> abort check -> Store.finish owns guard -> result,nextRun after success. `app.ts:110-155`; `runner.ts:20-112`; `store.ts:210-275`; `index.ts:75-91`; `headless.ts:24-83`.

Lease max(180s, twice run timeout), timeout90s default, ownership poll100ms. owns checks running status and lease equality, not leaseUntil/time. Pause/cancel/re-run invalidate lease; stale finish/fail cannot replace newer state. Repeat interval60s-one year, next run after successful completion (`store.ts:167-208,247-297`). This is local available-server scheduling, not distributed execution proof.

## 12. Crash/restart/recovery

**Seen.** Expired task becomes interrupted, owner told review effects before retry; not auto-requeued. Explicit run yields fresh lease and rejects old result. Runner.stop marks active interrupted then aborts; shutdown concurrently stops Channels/closes HTTP, maximum8s then exit. No external-action stop-confirmed join established (`store.ts:152-186,217-225`; `runner.ts:26-43`; `shutdown.ts:9-45`).

**Seen different MCP path.** Resultless running MCP claim becomes interrupted at age>=5min; same approval/toolCallId may conditional-reclaim claimedAt and execute again. finishAction updates thread/toolCallId without claimedAt/attempt generation. **Inferred risk:** age alone cannot prove old effect stopped/didn't happen; old result publication is not attempt-fenced. Test advances fake Date on a manually created claim then races retries; it proves expected new-retry dedup, not remote no-effect. [connection-store.ts:147-232](https://github.com/CopilotKit/OpenDots/blob/3e10a7b5fb546aa760111fffba492c0fec1628a7/src/server/connection-store.ts#L147-L232), [connections.test.ts:495-595](https://github.com/CopilotKit/OpenDots/blob/3e10a7b5fb546aa760111fffba492c0fec1628a7/tests/connections.test.ts#L495-L595).

## 13. Artifacts, pages, revisions and review

**Seen.** Markdown Space pages title160/content100k; same-Space parent/cycle validation. Update expectedRevision within BEGIN IMMEDIATE, stale409. Review receipt(threadId,toolCallId) binds full draft/destination, creates page+receipt in same Workspace handle transaction, rejects changed reuse; deletion retains receipt preventing retry resurrection (`pages.ts:8-21,96-107,156-237,285-311`).

Page tools resolve current thread/Dot Space permission before synchronous local mutation; reviewed-page route checks current grant (`page-tools.ts:5-44`; `page-routes.ts:29-50`). Page conversation reserves stable ID60s lease -> remote getOrCreateThread with30s Promise.race -> recheck page/access -> local binding/ready. Promise.race does not cancel remote creation (`page-service.ts:16-98`). Stable retry identity helps dedup, not authority.

## 14. Memory and learned skills

**Seen.** Memories owner-wide text CRUD; when global+Dot memoryAllowed, all memory text inserted as JSON prompt preferences. No per-Dot ranking/retrieval established in inspected Store (`store.ts:299-317`; `dot-agent.ts:328-330,364`). Thread binding freezes learningContainerId on creation; learning selector verifies owner/thread/Dot, restricts first channel binding to configured channel Dot (`workspace.ts:269-291`; `learning.ts:10-33`). Dot container changes do not enroll old threads automatically.

Learned-skill adapter only load_skill/read_skill_file, validates skill_name/path, current check+abortSignal; SDK supplies snapshot-bound catalog/executors (`tanstack-tools.ts:19-47`). Hosted learning algorithm/snapshot verification/retention unknown.

## 15. MCP, approvals and connected apps

**Seen.** HTTP(S) user-configured MCP with optional token stored local SQLite. Views omit token; server transport reads credentials. URL schema excludes embedded credentials/nonHTTP but not private/loopback endpoints. Discovery <=100 tools,16k schemas,1k description; new enabled tools require approval unless server readOnlyHint true; owner can override (`connections.ts:14-52,171-203`; `connection-store.ts:17-76`). readOnly explicitly a hint.

Approval trace: exact connection/tool/args stored -> canonical HITL request -> UI fetches server preview -> owner POST approvalId/toolCallId -> owned thread,1h TTL,current tool -> claim -> MCP -> text normalized<=20k -> durable result -> UI responds. Saved result requires same approval; application precheck rejects fresh toolCallId reuse. Schema PK(threadId,toolCallId), **no unique approvalId in examined schema**. UI decline responds to model but its branch does not revoke stored approval (`connection-routes.ts:70-176`; `ConnectionActionCard.tsx:96-124`; `connection-store.ts:17-20`).

Gated tools unavailable to channel/headless lacking client HITL tool; ungated wrapper lacks action receipt. Composio separate path creates/reuses owner session with toolkit-policy SHA256/manageConnections:true/instant:false; returned functions exposed. Do not import MCP approval guarantees into Composio (`dot-agent.ts:301-320`; `composio.ts:18-44`).

## 16. Voice lifecycle and delegation

**Seen trace:** browser getUserMedia/RTCPeerConnection/datachannel -> begin owned thread/setup/pause/SDP/no concurrent call -> durable connecting receipt+in-memory job -> history -> OpenAI Realtime POST calls with ask_compute -> providerId stored job/SDP checked -> activation -> compute Platform.turn same thread -> end aborts, saves transcript, requests remote hangup, settles calls, headless receipt sync (`useVoice.ts:140-250`; `voice.ts:26-248`).

20s begin timeout,30s connection expiry,15min active expiry, six attempts; in-memory toolCallId dedup caches in-flight/success, failures permit retry and count. Durable call/transcript but providerId/controller/dedup map only in memory. Hangup5s records rejected/failed/timeout uncertainty separately from local stop, accepts404. Paused transcript sync deferred/resumed. **Unknown:** remote peer cleanup after crash, no durable providerId/restart reconciliation established in VoiceService. [voice.ts:164-299](https://github.com/CopilotKit/OpenDots/blob/3e10a7b5fb546aa760111fffba492c0fec1628a7/src/server/voice.ts#L164-L299).

## 17. Channels, AG-UI, UI and egress

**Seen.** Slack requires provider/slack tenant/exact human actor allowlist, maps single owner; created messages only. Mention subscribes+runs, ordinary messages only subscribed; SDK store serial. Pause notice; sanitized errors, DotAgent replaces full channel RUN_ERROR (`slack-channel.ts:31-160`; `dot-agent.ts:428-449`). SDK delivery/dedup internals unknown.

React views chat/tasks/memories/Space; canonical HITL cards and tool rendering; ComputerPanel polls4s visible/running and screenshot refresh, owner takeover/return. UI not launched/visually reviewed (`App.tsx:60-107`; `Chat.tsx:193-212`; `ComputerPanel.tsx:40-120`). AG-UI transports events, not authority proof.

Egress in adapters: Intelligence API/ws; configured OpenAI-compatible model; OpenAI Realtime; Parallel MCP research; configured MCP; Composio SDK; Slack SDK; browser/computer hosts; telemetry.copilotkit.ai/ingest. Parallel objective/query/URLs/session_id rather than memories/full transcript,<=5 sources6k each (`parallel.ts:144-236`). Setup telemetry strict closed schema, installation identity,durable<=256 queue,1.5s send timeout/env opt-out (`setup-telemetry.ts:1-94,113-200`). Dependency-internal egress/telemetry unknown.

## 18. Deployment, tests and confidence limits

**Seen.** Node24-bookworm-slim build npm ci,Vite+TS; app USER node,/data,loopback published port/owner token,no-new-privileges/cap_drop ALL. Research browser read_only/tmpfs,separate link+egress networks. Supervisor socket remains operational trust boundary despite cap drops. Base image version tags not digest pins (`Dockerfile:1-26`; `compose.yml:1-74`; `compose.computers.yml:31-39`). No deployment performed.

CI declares npm ci,format/lint/typecheck/Vitest/build; Knip report-only (`.github/workflows/ci.yml:1-26`). **Tests present, not run:** selected assertion bodies Store24-155 (two connections,late result,cancel/expiry/manual retry,retained page effect), computer94-217 (default-off,HMAC,pre-dispatch audit,invalid target/path,revocation abort), connections495-595 (age reclaim/racing retries), deployment1-32 (synthetic upstream patch/HMAC/contract drift). Other searched declarations cover runner/runtime scope/learning/voice/channel/transport/timeout/shutdown. Declaration inventory is evidence, not passing assertion.

**Unexamined/unknown:** unread UI/editor/autosave remainder, complete useVoice/research fallback, telemetry delivery remainder, uninspected test assertions, installed dependencies/hosted services, exact OpenBot implementation here, live behavior/deployment. Evidence does not certify whole repository or deployment.

## 19. Reusable patterns and must-not-copy constraints

**Inferred patterns worth studying:** fail-closed narrow upstream patch; per-child HMAC+identity endpoint binding; default-off grants; recheck after awaited discovery at fetch boundary; metadata audit before dispatch/redaction; server-stored exact-request approval preview; optimistic document revisions; review receipts surviving page deletion; stable remote thread retry IDs; expired jobs held for review; explicit local-stop/remote-hangup uncertainty; restricted client tools/untrusted content treatment. Separate validation required for reuse.

**Must not copy as AVEN-compliance evidence:** same-file two handles as one transaction/owner discipline; WAL as FULL durability; direct in-process Store access as independently operated worker isolation; expiry/abort as stop confirmation; idempotency as authority/no effect; MCP pre-connect check as final handoff gate; approval application precheck as multi-dispatcher DB uniqueness/fencing; age-only MCP reclaim/unfenced finish; Composio prompt prohibition as executable send/purchase gate; research browser policy as computer egress; failed status as no effect; in-memory voice handles as restart-safe cleanup.

AVEN constraints supplied in brief remain constraints, not derived decisions: UCI sole parent authority; dedicated owner-mediated SQLite WAL FULL ledger; separately operated workers; ledger+trusted dispatcher same UCI process; single-host stop-confirmed recovery; every mutation needs current authority at actual handoff outside DB transactions. This dossier makes **no AVEN architecture decisions** and establishes no end-to-end equivalence.
