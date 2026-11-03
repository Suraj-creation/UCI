# Handoff: integrate persistent personal-agent capabilities into UCI

Date: 2026-11-03 (Asia/Calcutta). Prepared on branch `work`, starting from `002965f2077617d82f096bf74f84b05ed81d78b1`. Read this with the [continuation prompt](CONTINUE_PROMPT.md) and [evidence inventory](evidence.json).

## 1. What we wanted to achieve

The owner's goal is to bring the capabilities of **OpenDots, OpenMuse and OpenDuet into the existing UCI/DeepTutor product**: a personal agent that accepts an outcome, keeps responsibility while the user is away, delegates bounded specialist work, uses a browser/terminal/files when needed, asks for consequential decisions, and returns inspectable evidence and useful results. The existing application is referred to as AVEN in the previous investigation; its current shell displays “The Inevitable.” These names do not imply separate implementations.

The three sources contribute different ideas:

| Repository | Desired contribution to investigate | What must not be assumed |
| --- | --- | --- |
| [OpenDots](https://github.com/CopilotKit/OpenDots) | Persistent specialist coworkers; configurable roles and permissions; text/calls/Slack continuity; computer takeover; inspectable work and saved documents | Every specialist needs a computer immediately; automatic multi-specialist coordination is already complete; its single-owner template supplies UCI multi-user guarantees |
| [OpenMuse](https://github.com/CopilotKit/openmuse) | Outcome-first personal agent; durable plans/tasks/attempts; visible progress, review and receipts; browser/terminal/file work; return-to-results experience; native/web interaction patterns | Its “any harness” description proves compatibility with every UCI runtime; replay safely repeats unknown provider effects; native mobile can be transplanted into Next.js without a separate product decision |
| [OpenDuet](https://github.com/CopilotKit/OpenDuet) | Proactive briefs and routines; attention management; exact-action review; computer work while away; communication across supported channels | Scheduled turns alone establish a durable responsibility lifecycle; marketing descriptions establish independently verified privacy or approval guarantees |

This is capability integration and architecture investigation. A monolithic merger of three applications has not been selected. Retaining UCI's valuable learning, identity, memory, artifact and conversation features matters. The owner has not approved deleting those foundations or silently replacing them with another platform.

**OpenBot is a supporting dependency/alternative**, not a replacement for the owner's three named sources. OpenDuet is built on it and OpenDots uses its computer service. Any serious comparison must include its pinned interfaces, permissions, identity mapping, persistence, service terms and operations cost. Integrating the three sources does not mean running three independent primary agents or databases that each declare the same outcome complete.

## 2. What this branch actually contains

There are two histories to keep separate: available Git history on `work`, and later work reported in another cloud session that is missing here. Publishing `work` does not recover or publish the missing history.

| Available checkpoint | Work recorded | Interpretation |
| --- | --- | --- |
| `a31d82624c27d75f4e771d4fcb78dce16470b383` | DeepTutor v1.6.15 upstream baseline used by the architecture report | Existing product implementation, not the three-repository integration |
| `fc1bdcddfcac5ebd1ac67711e0698de5646ea838` | EGM package architecture specifications and lean agent guides | Static architecture foundation for future changes |
| `7698b851c5a8c3d9932a0b15f07e570533bca665` | UCI repository initialization | Separate root joined by the merge below |
| `93c0a17f856b603e3f586fe139077b7d9e2dbcb7` | Merge joining the UCI root and DeepTutor history | Repository lineage, not implementation of durable agents |
| `002965f2077617d82f096bf74f84b05ed81d78b1` | A3 logos/favicons, “The Inevitable” shell wordmark, brand explorations, EGM guide wiring | Branding and workflow setup; no evidence that durable-agent integration was implemented |
| This handoff checkpoint | Existing owner-alignment recovery records plus this handoff, prompt and evidence inventory | Documentation preservation and continuation context only |

The branding change updates `web/app/layout.tsx`, `web/components/layout/AppShell.tsx`, `web/components/sidebar/SidebarShell.tsx` and public logo/favicon assets. Exploration materials are in [brand exploration](../../../docs/brand/logo-exploration-wild/README.md) and [earlier logo concepts](../../../docs/brand/logo-concepts/README.md). The shell uses `logo-a3.png`, a text wordmark and dark-mode inversion. Do not mistake those already-committed UI changes for work introduced by this handoff or rerun brand generation to continue the agent integration.

The available architecture foundation has **228 tracked Markdown specification files**, including 207 component contracts in the historical verification report. The [file manifest](../../FILE_MANIFEST.md) maps the foundation; the new evidence inventory lists paths/hashes/headings read during this handoff. Historical reports describe 2,102 relative links and 2,012 owned code files. Those are historical static-check results, not fresh runtime results. The prior cloud investigation's reported **464-file** foundation is a different snapshot and is unavailable here.

The repository's [preparation plan](../../EGM_PREPARATION.md), [initial audit](../../EGM_EXISTING_AUDIT.md), [package scope](../../EGM_PACKAGE_SCOPE.md) and [old handoff](../../CODEX_HANDOFF.md) preserve how the original documentation was produced. Some carry old Windows paths and historical no-commit instructions. Preserve them as historical evidence. The current owner explicitly authorized committing and pushing this branch; that authorization does not approve implementing the proposed agent.

## 3. Existing UCI architecture and the actual integration problem

Start with the [root blueprint](../../README.md), [verification report](../../VERIFICATION_REPORT.md) and [drift report](../../DRIFT_REPORT.md). The blueprint is based on the upstream baseline, so recheck source before changing behavior. It explicitly records discrepancies in older `AGENTS.md` prose, including the real SDK package location and toggle counts.

Interactive CLI, WebSocket and Python SDK work enters `deeptutor/app/service.py:TurnApplicationService`, then the scoped turn runtime, `TurnEngine` and `ChatOrchestrator`. Tools are individual calls; capabilities own multi-stage turns. Existing coordination provides leases, event journals, persistence and replay. These are useful pieces, but a persistent transcript and a recoverable **outcome responsibility** have different lifetimes.

Partners and cron have distinct admission/history paths. Partners can call the engine directly with JSONL history, while cron has its own execution path and SQLite use. Wiring a new queue above one entry point does not automatically govern all of them. A manual Task Board card is planning state; moving it to “done” cannot certify a verified external result.

| Integration seam | Local reference | Consequence for later design |
| --- | --- | --- |
| Execution ownership/replay | [coordination](../../backend/runtime-coordination.md), [turn runtime](../../backend/services/session-turns.md), [stores](../../backend/services/session-stores.md) | Qualify exactly which state survives a restart, what is merely replayed and what is retried |
| Tool mounts and delegation | [composition](../../backend/agents-_shared.md), [subagent connectors](../../backend/services/subagent.md) | Map owner, permitted tools, assignment, backend session and attempt; a reusable specialist definition is not an execution attempt |
| Research/evidence | [research agents](../../backend/agents-research.md), [research service](../../backend/services/research.md), [search](../../backend/services/search.md) | Reuse acquisition and citation seams while adding durable evidence provenance and substantive verification |
| Scheduled/proactive work | [cron](../../backend/services/cron.md), [Partners](../../backend/services/partners.md), [channels](../../backend/domain-partners.md) | Explicit admission, deduplication, notification policy and authenticated identity are still needed |
| Memory/context | [memory](../../backend/services/memory.md) | Scoped recall is useful; cross-process writes, context selection, correction and deletion need explicit contracts |
| Computers/isolation | [sandbox](../../backend/services/sandbox.md), [workspace](../../backend/services/workspace.md) | Native shell availability is not a qualified persistent browser/computer or hostile-tenant isolation guarantee |
| Artifact delivery | [outputs API](../../backend/api-outputs.md), [file library](../../backend/api-file_library.md), [file previews](../../backend/api-file_preview.md) | Preserve owner scope, immutable bytes/version, accessible links, verification and delivery state |
| User-visible control | [chat](../../web/features-chat.md), [Task Board](../../backend/api-task_board.md), [tasks UI](../../web/components-tasks.md) | One coherent progress/approval/completion account without competing product authority |
| Mobile and protocols | [mobile](../../web/mobile.md), [wire contracts](../../web/contracts.md) | Current mobile delivery is responsive web; native apps and AG-UI transport replacement are open choices |

### Selected source observations rechecked during this handoff

These are bounded static observations, not live failures or newly fixed bugs:

1. `deeptutor/runtime/coordination/recovery.py` records lost-worker failure with “regenerate to retry.” That does not establish automatic continuation of arbitrary responsibilities without duplicated effects.
2. `deeptutor/services/mcp/manager.py:MCPToolAdapter.execute` wraps returned text in `ToolResult`; `deeptutor/core/tool_protocol.py:ToolResult` defaults `success=True`. `call_tool` retries selected transient failures and can return failure text. `_call_once` converts result content to text without preserving a structured MCP error flag. Outcome/effect uncertainty must survive these layers; a successful envelope alone cannot certify an external effect.
3. `deeptutor/services/partners/runtime.py:PartnerRunner._run_turn` can call the backup selection after primary errors with no final text and replace returned event/attachment variables. A responsibility integration must retain each attempt's evidence and reconcile possible effects before fallback.
4. `deeptutor/services/memory/store.py:MemoryStore._lock_for` uses an in-process dictionary of `asyncio.Lock`s. This is not cross-process conflict prevention when a background worker is added.

Hashes of these source files are in the evidence inventory. They are evidence for the selected branches only. No assertion is made that every provider produces a duplicate effect or that all current code has been behaviorally audited.

## 4. Prior cloud investigation: findings worth preserving, missing artifacts

The earlier chat was **Set up UCI**, thread `01a19cc2-291b-73f0-99a9-d844b949c052`, host `durable`. Its reported branch was `durable-agent`. The [owner alignment/recovery record](../recovery/owner_alignment_2026-11-03.md) contains retrieval identifiers, explicit owner authorization and recovery limits; its [validation JSON](../recovery/owner_alignment_2026-11-03_validation.json) is a snapshot of that earlier recovery check, not this handoff's final Git state.

Reported checkpoints include `192df887` (initial preservation), `d45c57e3` (anchored hypothesis/evidence), `eef82138` (independent hypothesis review) and `136bd41c` (U2 workload decision). None is available as a local Git object in this workspace. Earlier GitHub lookups did not resolve `durable-agent` or `136bd41c`; a later recovery should recheck rather than assume permanent absence.

The prior recorded review had six fresh-context reviewers, **37 Major findings** grouped into twelve requirements, with **four** reviewers ready for owner alignment and **two** requesting revisions first. That is a historical report, not a new review or unanimous architecture approval. Neither incorporation into prose nor the owner's selected workload resolves those findings.

The twelve requirements recovered from recorded report output are:

| ID | Finding to carry forward | Practical obligation |
| --- | --- | --- |
| GF-01 | A convenient research demo could bias architecture choice | Select a valuable outcome; preserve computer scenarios and evaluation limits |
| GF-02 | Admission and Task Board authority are ambiguous | Explicitly accept responsibility; preserve manual planning/history; avoid automatic activation of old work |
| GF-03 | Too many lifecycle nouns can become unnecessary services | Distinguish responsibility, assignment, attempt, turn and effect; justify each independent lifecycle |
| GF-04 | Retry/fallback can erase effect uncertainty | Retain immutable intent and every attempt; reconcile rather than blindly resend |
| GF-05 | Identity, capability and isolation are not implied by a runner | Check current grants; deny missing authority; qualify runner versions and real execution boundaries |
| GF-06 | Per-turn limits do not bound a whole responsibility | Shared reservations and usage across children, retries, polling, storage and backends |
| GF-07 | Conversation stores do not establish responsibility-store guarantees | Qualify atomic claims, retention, deduplication and cross-store consistency |
| GF-08 | Memory has concurrency/audience/deletion risks | One write owner or conflict discipline; distinguish task facts, derived memory and audit retention |
| GF-09 | Durability is confused with availability and migration | Sleeping hosts cannot progress; fence the old authority; preserve unknown effects on restore |
| GF-10 | Computer capability and full platform adoption are different | Compare narrow computer reuse and broader OpenBot on the same workload and lifecycle cost |
| GF-11 | Process health does not establish useful progress | Durable owner/task/attempt/action/artifact/delivery correlation and meaningful diagnostics |
| GF-12 | Produced, verified, accepted, paused and cancelled are unclear | Explain each assurance/control and its limits to the user |

Do not invent the raw reports, their read receipts or exact acceptance text from this summary. Restore the originals before refining their concept artifact. Prior 63/155-test reports and other probes mentioned in the old chat are historical, unavailable evidence; they are not freshly passing tests on `work`.

## 5. Owner decisions already made

The owner has accepted the first evaluation outcome:

> Compare three Python API learning resources and deliver an evidence-backed recommendation and actionable study plan.

The accepted criteria are durable responsibility and attempt history across interruption, bounded delegation, traceable evidence, accessible and verified artifacts, supported conclusions, explicit uncertainty, and safe recovery without blind repetition of unknown effects. **Do not ask for this alignment again.**

This is an evaluation workload within a broader personal-agent integration goal. It does not narrow the entire product to education, authorize a real course-research run now, select a native architecture, or establish that any acceptance scenario passed. An illustrative learner profile, four weeks at five hours/week, a specific course shortlist, cost targets and service SLA are not confirmed personal requirements.

The recovered U2 proposal describes two bounded research tracks (curriculum/exercise fit and access/cost/accessibility/maintenance), synthesis and independent challenge, with proposed `decision_report.md`, `comparison.csv`, `sources.jsonl` and `verification.md` outputs plus scoped delivery. These names describe future deliverables, not generated artifacts in this branch. The missing record reportedly contains W01–W20; their exact text must be recovered rather than reconstructed as though original.

When the brief can safely be refined, express measurable checks: one parent identity after restart; retained failed and replacement attempts; no erased completed evidence; bounded assignments/retries/consumption; all required artifacts readable by the owner with integrity checks; all decision-critical claims linked to evidence and reviewed; visible conflicts/uncertainty; no unconditional success with unresolved decisive facts; coherent deduplicated delivery. Record produced, mechanically checked, substantively reviewed and human-accepted states separately. A hash proves bytes; a reachable citation proves accessibility; neither establishes correctness or usefulness.

The future interruption exercise should checkpoint completed research, interrupt a second bounded assignment using a controlled fixture, restore the same responsibility and record the failed attempt, then resume/reconcile safely. An unknown-effect variant must simulate missing receipts and show lookup/idempotency or an informed decision before another effect. A safe partial/blocked result can satisfy safety checks while failing the requested outcome. No production outage or live external write is needed for this concept exercise.

## 6. A–G remain mandatory and unpassed

This is an abbreviated index from recovered output. Restore the original acceptance plan for full prerequisites/assertions.

| Scenario | Required capability | Current evidence status |
| --- | --- | --- |
| A | Multi-specialist research and verified artifact | Not executed by this work |
| B | Interruption recovery without silently repeated effects | Not executed by this work |
| C | Actual isolated computer/browser/file execution | Not executed; native shell is insufficient proof |
| D | Exact-action approval and audit | Not executed by this work |
| E | Deduplicated proactive work | Not executed by this work |
| F | Cross-user denial with non-admin fixtures | Not executed by this work |
| G | Same responsibility across authenticated interfaces | Not executed by this work |

## 7. What the three upstreams say today

README files were retrieved and read at pinned commits on 2026-11-03. These are **upstream documentation claims**, not our own live verification. Pins and README blob hashes are in the evidence inventory. Do not conflate these new observations with the prior investigation's pins, especially OpenDots, which has advanced.

- [OpenDots pinned README](https://github.com/CopilotKit/OpenDots/blob/3e10a7b5fb546aa760111fffba492c0fec1628a7/README.md): TanStack AI, CopilotKit/AG-UI, Intelligence Threads, Channels SDK and OpenBot computers. SQLite holds pages/metadata separately from conversation history. Scheduled interrupted runs wait for explicit review/retry. It identifies itself as a single-owner starting point; automatic multi-Dot delegation and a persistent responsibility lifecycle remain extension work. Slack and spoken compute delegation still need connected-service verification in its stated verification scope. Hosted/local-evaluation/licensed self-hosted Intelligence have different conditions.
- [OpenMuse pinned README](https://github.com/CopilotKit/openmuse/blob/a4944f4c471d3dc93b8bfc060b5da309b5216ab2/README.md): its own server/task/browser workers, durable plans and SQL leases, persistent Chromium and optional Linux computer, review/receipts, tracking and in-app notifications, Expo/React Native delivery. Intelligence Threads require configuration; live Google/model/computer behavior has separate setup. Its shared-key owner deployment is not multi-tenant authentication. Graphical desktops, autonomous checkout, voice and other advertised future areas must not be treated as delivered UCI capabilities.
- [OpenDuet pinned README](https://github.com/CopilotKit/OpenDuet/blob/f52288fff5ccdbd3de428d573d9f026fce5ff480/README.md): an OpenBot-based distribution with configuration in `openbot/examples/openduet`; proactive briefs/routines, governance, memory/Threads, messaging and computer work. Inspect its bundled OpenBot revision independently of standalone OpenBot. “Self-hosted” application code does not remove configured Intelligence/model/channel dependencies or settle data/retention/service terms.

The next technical comparison should inspect source and protocol versions at agreed pins, not infer integration correctness from the READMEs. Public research may need no persistent browser. Identify a real source-acquisition/interactive step that a narrow tool cannot support before using this workload to argue for or against a computer. Compare all candidates on the same sources, effect policy, verifier and recovery exercise.

## 8. Decisions still open

| Area | Open decision / evidence needed |
| --- | --- |
| Architecture | UCI-native bounded execution, UCI plus narrow persistent computer, or bounded external platform; broader authority migration remains an alternative, not silent dual ownership |
| U1 | First users, host placement, availability and private-resource access; progress during host sleep cannot be promised |
| U2 remainder | Exact evaluation profile and release exclusions around the already accepted outcome |
| U3 | Hosted service/account/data/terms and full operating cost; source licenses do not settle service terms |
| U4 | Responsibility-store support alongside SQLite/PocketBase conversations; transaction, backup and deletion guarantees |
| U5 | Aggregate spend/quota/time/concurrency/retry/storage limits; notification and retention/correction/deletion promises |
| U6 | Named providers/accounts and grants for later live external effects; current concept work grants none |
| U7 | Supported channels, audience, account linking/revocation, replay and approval interfaces |
| Engineering | Claim fencing, intent/effect model, approval binding, cancellation semantics, cross-process memory writes, migration/restore, protocol mapping and provenance |

One canonical responsibility/effect/approval account is a proposed design invariant. Subordinate backend queues can still have execution state. A migration to another authority may be justified; two independent product authorities silently certifying the same task cannot be treated as a solved integration.

## 9. Exact continuation sequence and gates

1. Verify current branch/remote/status and read [project rules](../../../AGENT.md), [Codex rules](../../../CODEX.md), this handoff and recovery record. Publishing this branch was explicitly authorized; no force push or source replacement is implied.
2. Recover the original `durable-agent` Git objects/full artifact packet at `136bd41c` or a verified descendant. Inspect other available refs, original cloud workspace or a verified archive. Do not reset `work` or overwrite either history. Verify provenance before deciding how to bring documents forward. If unavailable, report the exact missing material and retain this handoff; do not regenerate historical evidence as original.
3. Locate the actual installed EGM bundle and read its brainstorm `SKILL.md`, Codex integration and referenced execution instructions. The prior reported pin was `a119668d7dc5d558664ba711d4671d11fb7270a8`, version 0.1.0. That installation is missing here. Do not claim native invocation or a fresh Goldfish review from old chat output.
4. Read restored `concepts_brief.md`, `working_hypothesis.md`, `u2_workload_decision.md`, `workflow_state.md`, `requirements_traceability.md`, `goldfish_hypothesis_review.md`, original directives, frozen review input, raw reports and evidence manifests. Preserve historical bytes/checkpoints. Verify every factual closure against evidence.
5. Resume brainstorm Step 3 concept refinement using the owner alignment already given. Add the workload, measurable criteria, interruption fixture and comparison implications; retain alternatives, dissent, uncertainty and A–G. Update workflow/discovery records and add a fresh scoped verification record without rewriting historical reports.
6. Validate links/anchors/source references, semantic consistency, historical preservation and Git boundaries. Report exactly what changed and what was checked. Documentation checks are not application/acceptance test results.
7. **Next approval gate: owner reviews and aligns with the concrete refined concepts brief (brainstorm Step 4).** After that, present the separate prescribed handoff choices: RFC, `egm-draft`, further refinement or keep for later. Only an explicit selection authorizes that handoff. Formal drafting, section approvals, full design review, resolution and implementation remain later stages.

The present request authorizes committing/pushing the current branch and producing this comprehensive handoff. It does not supply the missing final-brief approval or authorize implementation, deployment, new provider writes, Slack/email messages, account connection or a live evaluation run.

## 10. Verification scope and publication

This handoff reads the existing documentation inventory, reviews the relevant architecture/report/branding history, checks selected source seams and reads three pinned upstream READMEs. It is not a line-by-line semantic audit of every historical implementation file. Application tests, builds, service launches and A–G runs were not performed for this documentation change.

The evidence inventory records foundation hashes/headings, selected source hashes, upstream pins and the documentation/link/preservation checks. The two earlier recovery records are preserved unchanged. Their old HEAD/clean-state observations remain historical rather than being rewritten after this commit.

An initial normal push created `origin/work` at the starting commit; the completed documentation checkpoint is pushed afterward and remote HEAD is checked against local HEAD. Final publication success is reported in the chat only after that verification. No PR, merge or deployment is part of this handoff.
