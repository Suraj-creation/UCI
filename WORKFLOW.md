# Personal Engineering Orchestrator Workflow

Design specification for a standalone system that can drive approved engineering work across projects. This document defines the workflow and the order in which to build it.

**North Star.** I talk to one agent about what I want. It researches, plans, coordinates implementation, verifies the result and keeps going within the scope I approved. It brings me decisions that change the outcome, require authority, or remain blocked after reasonable recovery. I can leave, return to a named session, and see exactly what is done, working, or pending.

**Starting configuration.** Use one active feature, **one primary checkout**, and **at most one extra local worktree when needed**. Use the existing local Codex runner first. Keep the orchestrator and its records in a personal workspace outside the repositories it works on. AVEN names below are examples of a registered project.

## Invoke the workflow

In Codex, select `$engineering-workflow` and give the brief. In Claude Code, use `/engineering-workflow` followed by the brief. In another harness, say “Use `WORKFLOW.md` for this request” and point to the file if it is outside the repository. The skill is the entry point and this file supplies the phase rules.

Give the goal in plain language. Add any constraints you already know, such as the target project or branch, the desired behavior, or a requirement to stop after the spec. The agent reads the existing context, states the chosen route, and carries delivery through verification and any authorized integration. Research, status, and plan-only requests end with the corresponding answer or artifact.

**Ordinary delivery**

~~~text
$engineering-workflow Fix the empty History message after a search. Verify the relevant test and keep the result local.
~~~

**Full delivery with separate chats**

~~~text
$engineering-workflow Design and deliver a way to resume an interrupted study task. Use the full three-chat route. Start a fresh named Plan chat and have it launch separate standalone Implement and Review chats in order. Integrate the approved result locally into main.
~~~

**Planning without edits**

~~~text
$engineering-workflow Investigate the next AVEN capability and write the spec. Stop before implementation.
~~~

**Continue an existing run**

~~~text
$engineering-workflow Resume the named run from its recorded checkpoint. Check the current branch and session before retrying any operation.
~~~

Follow the authorized scope and destination. Use the actual project and runtime capabilities. For a full Codex Desktop run, explicitly authorize standalone chat creation in the brief. The Plan chat can then use the app’s supported actions for the Implement and Review launches. A host with different tools must qualify its equivalent or report the blocked phase.

## Contents

- [Invoke the workflow](#invoke-the-workflow)
- [Architecture and packaging](#1-architecture-and-packaging)
- [The engineering graph](#2-the-engineering-graph)
- [Plan, Implement, and Review](#3-plan-implement-and-review)
- [Session names, history, and control](#4-session-names-history-and-control)
- [Local and remote harness support](#5-local-and-remote-harness-support)
- [Project files and durable records](#6-project-files-and-durable-records)
- [Branches, worktrees, and disk budget](#7-branches-worktrees-and-disk-budget)
- [Skills and tool selection](#8-skills-and-tool-selection)
- [Implementation sequence and acceptance](#9-implementation-sequence-and-acceptance)

## 1. Architecture and packaging

Use a **versioned workflow, a small coordinator, and harness adapters**. Package the user-facing entry as a skill after the first loop works. The skill explains how to register a project, start work, query progress, decide, and resume. The coordinator handles durable state, approvals, session routing, and recovery. Existing harnesses run the agents.

| Piece | Responsibility |
| --- | --- |
| Master Orchestrator | Maintains one conversational entry point. Routes engineering questions to Plan. Stores the decision and advances authorized graph transitions. |
| Session broker | Resolves names to IDs, checks access and capabilities, routes operations to the correct host, and returns results with provenance. |
| Durable project and run records | Preserve original intent, decisions, slice dependencies, session IDs, workspace ownership, test evidence, and integration receipts across restarts. |
| Harness adapter | Maps a small set of operations to the configured Codex, Claude Code, T3 Code, Orca, Herdr, or other runtime. Reports which operations are available for the actual session. |
| Git and verification | Give the coordinator the starting and candidate revisions, diff, checks, and integration evidence. The same checks apply when a runtime changes. |

The Master gives me one point of contact. A substantial feature starts in a fresh named **Plan** chat. That Plan chat gathers context, writes the spec, and launches standalone **Implement** and **Review** chats in order. Small, well-defined work can stay in the current chat under the route below.

Run the loop manually from this document first. For automation on one machine, start with one controller process and one transactional local store with a unique operation ID for each external action. Use a single local adapter. Pin every run to the version of the workflow it started with. Add other adapters one at a time after qualifying their capabilities. A lightweight skill can call the coordinator through a stable CLI or an MCP tool if the chosen harness needs it. Use an always-available host only when work must keep advancing while the local machine is asleep. A paused local run can still resume from its saved state.

[Agent Skills format](https://agentskills.io/specification) · [Codex App Server](https://learn.chatgpt.com/docs/app-server) · [Symphony reference design](https://github.com/openai/symphony/blob/main/SPEC.md)

## 2. The engineering graph

### Choose the execution route

Classify the request before changing product files. Use the **same-chat route** when all of these conditions hold:

- The outcome is small, explicit, and well defined. An existing behavior, contract, or test can explain what success looks like.
- The project already provides the required design and architecture. The work fits the current boundaries and needs no material user decision about requirements, experience, or approach.
- The scope and verification can be stated briefly. Examples include a targeted regression fix, a focused test, or a small improvement to an existing feature.

**Pause and tell me the decision before editing.** State why the task qualifies, what you will change, and how you will verify it. For example, “This is a small, well-defined fix in the existing search flow. I’ll keep it in this chat and check it with the focused search tests.” Continue in the current chat within the existing authorization. If a helper or an independent check adds value, it can run as a fresh native subagent from this chat. In Codex, use `fork_turns: "none"` and pass a written handoff with the user intent, scope, relevant files or evidence, starting revision, acceptance checks, and expected result. Record that it was a subagent and record its identity.

For delivery, use the **full three-chat route** when the owner explicitly requests it, or when the task requires significant intent discovery, experience design, architectural decisions, or coordination across systems. An explicit request for the full route takes priority over task size. Reclassify if same-chat delivery expands into that scope. A research, status, or plan-only request ends at the requested artifact or answer.

1. Start a new standalone **Plan** chat and record its title and chat ID. In that chat, inspect the current product and relevant history, understand the owner’s intent, evaluate the experience and architecture, and write a spec with scope, decisions, and verifiable acceptance criteria. Use existing verified requirements and solutions where they fit. Bring material unresolved decisions to the owner through the Master.
2. After saving the spec and recording the applicable approval, **Plan itself** launches a new standalone **Implement** chat with the spec and exact starting revision. Capture the new chat ID. Wait for the candidate commit, verification evidence, and release of the writer slot.
3. **Plan itself** then launches a separate standalone **Review** chat with the original intent, approved spec, exact candidate, and requested independent checks. Capture the new chat ID. Plan coordinates rework and authorized integration, verifies the resulting revision, and updates status.

On Codex Desktop, use the app's project discovery and `create_thread` actions for authorized standalone launches. Carry the user's intent and launch authorization in the Plan handoff. Plan uses the same actions for Implement and Review. Follow progress with `wait_threads` and the run record. Send a cross-chat follow-up only with authorization for that target.

Record the chosen route and why. A full-route run requires three distinct top-level chat IDs and evidence that Plan launched Implement before Review. Native subagents are optional helpers on that route. If standalone chat creation is unavailable, record the blocker and keep the handoff ready for recovery.

### Selecting the work

The project backlog is a dependency graph. Give every feature and independently deliverable slice a stable ID, an intended outcome, a size, acceptance criteria, and explicit IDs for required predecessors. A slice should prove a real user journey or a distinct engineering capability. A large feature can contain several slices. Mark the feature Done when its required slices and feature-level acceptance checks are complete.

Before scheduling, reject dependency cycles and surface the chain that causes the cycle. A Pending slice becomes eligible when its required predecessors are Done and its workspace can be used. Order eligible slices by owner priority, then by the recorded backlog order, then by stable slice ID. The owner can reprioritize the next slice. When a feature approval already covers its ordered slices, the coordinator can continue within that grant. For a new feature outside that grant, Plan gets the owner’s direction and approved scope before dispatching implementation. Parallel reads within a phase are allowed. A second feature runs only when explicitly selected for the extra slot and its dependencies, file ownership, and tests can be isolated.

### Running one feature or slice

~~~mermaid
flowchart TD
    Pending["Pending"] --> Planning["Planning"]
    Planning --> Decision["Awaiting decision"]
    Decision -->|"Scope approved"| Implementing["Implementing"]
    Decision -->|"Revise scope"| Planning
    Implementing -->|"Candidate and evidence ready"| Reviewing["Reviewing"]
    Reviewing -->|"Changes required"| Implementing
    Reviewing -->|"Clarification required"| Decision
    Implementing -->|"Product decision needed"| Decision
    Decision -->|"Clarified, same scope"| Reviewing
    Decision -->|"Clarified, same scope"| Implementing
    Reviewing -->|"Approved"| Ready["Ready to integrate"]
    Ready -->|"Integration authority needed"| Decision
    Decision -->|"Integration authorized"| Ready
    Ready -->|"Approved revision and destination verified"| Integrating["Integrating"]
    Integrating -->|"Integration receipt and status recorded"| Done["Done"]
    Ready -->|"Destination or candidate changed"| Implementing
    Done -->|"Select next eligible slice"| Pending
~~~

The delivery graph describes the full route and the shared guards. Apply the checks needed for the requested artifact. A conforming same-chat task can use the user's existing brief as its approved scope. If the request is for local edits, a verified working diff is a valid finish. Use commit and integration gates when the request or project calls for them.

The arrows to Pending start a **new slice or run**. Recoverable errors and stops apply to every active phase as specified below. Those edges are omitted from the diagram for readability.

| Current state | Event and authority | Guard and next state |
| --- | --- | --- |
| Pending | Master selects a slice | Dependencies are Done and the slice is selected under the owner’s priority and concurrency settings. Record the route. A full run creates or recovers its dedicated Plan chat. A same-chat run records its scope and announces the route before changes. Move to **Planning**. |
| Planning | Plan has a decision or an actionable spec | Record the decision question or spec version, evidence, and recommendation. Move to **Awaiting decision**. A scope the owner already explicitly approved can use that approval if it binds the same spec and action. |
| Awaiting decision | Owner confirms, clarifies, requests revision, or declines | Bind scope approval to the recorded scope or spec digest. On approval, acquire the writer slot. In a full run, Plan launches the standalone Implement chat. In a same-chat run, continue the implementation in the current chat or dispatch an authorized helper. On clarification within the same approved scope, resume the saved phase. Material changes to requirements return to **Planning** for a new spec version. Integration permission resumes **Ready to integrate**. A deferred decision stays pending with its reason. An explicit cancellation enters **Canceled**. |
| Implementing | Implement submits candidate evidence | Validate the exact base and candidate revisions and the required implementation checks. Record touched paths and release the writer slot. For a full run, Plan launches the standalone Review chat against that candidate. For a same-chat run, verify the scope in this chat or use an independent helper as appropriate. Move to **Reviewing**. |
| Reviewing | Review returns one verdict for the current spec and candidate | **Approved** enters **Ready to integrate** if required evidence is present. The verdict binds the run, spec digest, assessed base, candidate, and required evidence. **Changes Required** returns the specific findings to **Implementing**. **Clarification Required** opens an owner decision through Plan and saves the review checkpoint. |
| Ready to integrate | Plan checks the integration gate under the owner’s authority | Require the approved spec, current candidate and target, complete required checks, and authority for the destination and operation. If only permission is missing, go to **Awaiting decision**. If the diff, intended target, or assessed base changed, return to **Implementing** to reconcile and get the affected revision reviewed. Otherwise enter **Integrating**. |
| Integrating | Authorized integration operation settles | Read the Git ref or PR state and record proof that this candidate was integrated. Record the status update and move to **Done**. If the result is uncertain, keep the operation and reconcile it before another attempt. |
| Any active state | Scope, capability, resources, or required evidence blocks progress | Save the current phase, latest evidence, and concrete next action. Enter **Blocked**. Resume the saved phase once the blocker is resolved. An unavailable host can be replaced only when the existing operation and workspace ownership are settled. |
| Any nonterminal state | Owner stops or cancels | Request stop for active agents and confirm completion before releasing their write claims. Preserve the latest checkpoint. An owner pause becomes **Blocked** with reason *Paused by owner*. Confirmed cancellation becomes **Canceled**. A stop that the host cannot confirm remains Blocked. |

**Deterministic boundaries.** Plan, implementation choices, and review judgments benefit from model reasoning. The coordinator enforces the graph using explicit events and evidence. A chat message that says “done” is useful progress information. The next phase starts only after its guard passes. Run one focused repair for each set of findings. Pause for a decision if the same blocker returns with the same cause or if two unsuccessful repair rounds fail to produce approval. A transport retry and an engineering rework round have separate counters.

**Owner decisions.** Ask for a material scope decision, mandatory approval, a consequential trade-off, or a blocker the system cannot resolve. Keep routine coding and testing decisions in the owning phase. An approval record includes the decision, scope, spec revision, actor, and timestamp. If an owner authorizes integration at planning time, reuse that authority for the specified branch and operation when the gate passes. Ask again when the operation is outside what was granted. The Master gives short milestone updates with what was requested, what passed, what remains, and any decision needed.

## 3. Plan, Implement, and Review

| Role | Input and access | Output and completion |
| --- | --- | --- |
| **Plan** | Original user intent, the project vision and agent rules, relevant status rows, and the current Git baseline. Read and research the target. Own the scope, design, and approval conversation. | Produce a versioned brief with desired behavior, constraints, assumptions, scope, dependency slices, acceptance checks, and a recommendation. For user-facing work, define the experience and reference existing patterns before choosing a technical approach. Gather approval through the Master. |
| **Implement** | Approved spec, exact baseline, branch, project commands, and the writer slot. Own source changes and coordinate any approved helpers. | Return a candidate commit, changed paths, acceptance evidence, known gaps, and decisions that matter to Review. Return material changes to approved intent to Plan. Run targeted regression checks, integration checks at changed boundaries, and any required user journeys. |
| **Review** | Fresh context with original intent, approved spec, exact base and candidate commits, relevant project rules, and access to required test environments. Start by reading the diff and the acceptance criteria. | Reproduce high-risk behavior independently. Return **Approved**, **Changes Required**, or **Clarification Required** against the spec and candidate. Give each blocking finding a criterion ID, observed result, expected result, and a file reference or reproducible check. Keep advisory findings separate from release blockers. |

Plan and Review can read and run scoped checks without editing tracked product files. Implement owns the tracked working directory during edits. Review uses the same checkout after the writer releases it, or the already authorized additional worktree when the approved test needs isolation. Use test output directories and test accounts appropriate to the project. Review may request relevant historical evidence after forming its initial view. Its input packet starts with the user’s intent and the candidate, which preserves independence from the Implement conversation.

### Models, effort, and delegation

| Work | Default model preference | When to delegate |
| --- | --- | --- |
| Master and Plan | GPT-6.2 Sol Extra High for Plan. Use Max in the user-facing Plan session for hard decisions when the host offers it. | Independent primary-source research, architecture inspection, or UX research that can return a cited answer. |
| Implement | GPT-6.2 Sol Extra High for substantial delivery. | Separate tests, platforms, or owned components with an agreed contract and an independently verifiable result. |
| Review | GPT-6.2 Sol Extra High in a fresh session. | Independent checks of a product journey, migration, or relevant quality risk. Review owns the verdict and reproduces any blocker before it gates work. |
| Helpers | Use a qualified model at medium or high effort for bounded work. Use extra high effort when the question needs it. | Give the helper one outcome, owned paths or read scope, the relevant spec, allowed tools, a time budget, and a checkable return format. |

Resolve the requested model and effort against the chosen runtime’s available catalog. Record the chosen provider, model and effort, including any configured substitution. If the requested configuration is unavailable, try an already approved equivalent for that role. Surface unavailability when an equivalent is missing. A different provider can help test review independence after the baseline workflow works.

Each primary role can request helpers. Default to **at most two concurrent helpers across the active feature**, one level deep, and one expensive local build at a time. Prefer read-only helpers on the same checkout. A helper proposing more work sends the request to its parent. Reserve a separate writer slot only for independently implementable work with a known integration point. The owning phase checks its results and decides what advances.

[OpenAI model guidance](https://learn.chatgpt.com/docs/whats-new/gpt-62-astra-sol) · [Codex subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents) · [Claude Code subagents](https://code.claude.com/docs/en/sub-agents) · [Anthropic’s planner, builder, and evaluator](https://www.anthropic.com/research/harness-design-long-running-apps)

## 4. Session names, history, and control

### Names people can use

Use the names below in chats, handoffs, and status rows. Reserve the short name for the active phase of a specific project and feature.

| Kind | Form | Example |
| --- | --- | --- |
| Project key | Uppercase letters and digits, beginning with a letter. Assign once at registration. | `AVEN` |
| Feature or slice ID | Uppercase words separated by hyphens. Unique within the project. A slice can add a short outcome suffix. | `CONTINUE`, `CONTINUE-HANDSET` |
| Active phase alias | `<ROLE>-<PROJECT>-<FEATURE-OR-SLICE>` | `PLAN-AVEN-CONTINUE`, `IMPLEMENT-AVEN-CONTINUE`, `REVIEW-AVEN-CONTINUE` |
| Session display title | Alias plus `-R<run number>`, starting at `R01`. A replacement for the same role and run adds `-A<attempt number>`, starting at `A02`. | `REVIEW-AVEN-CONTINUE-R01`, `REVIEW-AVEN-CONTINUE-R01-A02` |
| Helper display title | Parent display title plus `-S<ordinal>-<task>`, starting at `S01`. | `PLAN-AVEN-CONTINUE-R01-S01-RESEARCH` |

Reserve `R##`, `A##` and `S##` tokens for generated suffixes. Increase ordinals monotonically and extend their width as needed. A normal follow-up or rework turn keeps its phase’s ID. A new session receives its own ID and attempt suffix. Keep aliases in the registry even when the runtime displays a shorter title or the operator renames a chat.

**Resolve before acting.** Store an immutable orchestrator session ID and a runtime locator consisting of the harness, account or environment, host, and native ID. A spawned worker or terminal pane can have its own dispatch or pane ID in addition to any native conversation ID.

1. Accept an explicit session ID or a human-readable name. Trim the name and use case-insensitive exact matching for orchestration aliases. Filter results to the caller’s project, run, and host scope when those are supplied or established by the current task.
2. Treat an active phase alias as a scoped pointer. Use a full title, run, host, or native link for historical and duplicate sessions. Use partial names for listing candidates only.
3. On a unique authorized match, bind the operation to its stable ID and return the current title and host. On zero matches, report the missing name and offer discovery. On multiple matches, return the matching titles, IDs, hosts, and states. Wait for a unique selection before a write or spawn that depends on the target.
4. Revalidate the resolved ID and the expected state before sending, resuming, or canceling. A rename or a new session with the same title leaves existing references tied to their original IDs.

### The four visibility levels

Every enrolled session may request the same operations for eligible targets, local or remote. Register an existing chat against its verified project, host and native ID so new and historical sessions use the same lookup. Keep archived sessions discoverable through the history view where the host retains them. The broker checks the caller’s role, project scope, and the adapter’s actual capabilities. Report the supported operations independently because a terminal host can support prompting without a structured transcript.

| Level | What the broker exposes | What the caller receives |
| --- | --- | --- |
| **1. Discover** | List and find sessions by project, alias, title, host, or role. | Stable ID, display name, role, linked feature or slice, host, and capabilities. Indicate which hosts responded. |
| **2. Read progress** | Read state, last observed activity, current task, recent update, and feature evidence. | Working, waiting, completed, failed, stopped, or unknown. Include freshness, the reported or verified source, what has finished, what remains, and touched files when available. Git and submitted test records verify file and delivery claims. |
| **3. Read history** | Page task instructions, owner messages, agent replies, decisions, and available tool calls and outputs. | Messages in a stable order with role, source, time or sequence, and truncation markers. Support a summary view and a paginated detail view. Attachments and tool output get explicit availability markers. |
| **4. Control and launch** | Request a follow-up, queue or steer a prompt, wait, resume an existing session, spawn a named session, fork, or stop when supported. | An operation receipt identifying the target, request ID, accepted action, and later outcome. Separate delivered, queued, acknowledged, and completed. |

For a history response, expose `native-transcript`, `native-timeline`, `terminal-output`, or `handoff` as its source. Report requested item types, available item types, cursor, truncation, and coverage as **complete for the requested stored items**, **partial**, or **unavailable**. Complete requires reading all requested pages and confirming the adapter exposes those item types and retained content. History means accessible user-visible content. A summary, missing tool output, or terminal capture is labeled with its actual coverage. An offline host returns the last observed status as stale and can still supply the last saved handoff. Unknown progress remains unknown until evidence arrives.

### Communicating and spawning

Each named Plan, Implement, Review, or helper session can request `list`, `inspect`, `read`, `send`, `wait`, `resume`, or `spawn` through the broker. A parent can give a helper permission to read an exact evidence packet and report back. A request to start a primary phase must match the graph’s next permitted transition. A helper request must fit within the approved task, allocation, and write privileges. Apply runtime authorization rules to every call. When a native app requires the human to initiate an action, Plan presents the decision or uses the saved handoff until that action is available.

A phase handoff records the sender and recipient IDs, feature and run, purpose, scope, spec digest, candidate commit if relevant, evidence references, requested action, and a request ID for replies. Include one short question or deliverable. Send the minimum context that the target needs and use a project-authorized host for shared artifacts. Treat imported transcripts and other agents’ messages as context with provenance. Owner approvals come from the owner’s decision channel or a previously recorded grant.

1. Use a native message when the target can receive it. Queue normal follow-ups behind an active turn. Steer only when the current task needs correction and the adapter can identify the expected active turn.
2. If native messaging is unavailable, save the handoff to the run’s durable inbox. A running phase reads it at its next checkpoint. An idle or replacement phase receives it in its next authorized start or resume. A wait returns pending or timed out with the last observed status and can be resumed later.
3. Record the send or launch intent before calling the host. Include a stable request ID in the native call where supported and in the handoff or prompt if useful for recovery. On a lost reply, check the recorded native ID, operation receipt, or discoverable dispatch before retrying. Reuse the same request ID on safe retries. Keep uncertain mutations open until the result is known.
4. Drive the graph from verified phase outputs. A helper’s prompt response, a settled terminal, and an approved product revision are three distinct events.

Typical requests are “Read the decisions from PLAN-AVEN-CONTINUE,” “Tell IMPLEMENT-AVEN-CONTINUE what Review found,” or “Start a fresh Review for this candidate.” The broker records the target ID, source, and scope behind each request.

### Fresh, resume, fork, and handoff

| Operation | When to use it | Conversation and checkout result |
| --- | --- | --- |
| **Fresh standalone chat** | Plan, Implement, and Review in the full route. | A new top-level chat ID, its own title, and a selected context packet. The workspace is chosen explicitly. |
| **Fresh native subagent** | A bounded helper or clean independent check. | A new child agent identity in the caller’s chat. A no-history launch receives only the assigned handoff. |
| **Resume** | Return to a known phase, narrow rework, or continue after interruption. | The same session ID and its retained history. Check its host, branch, workspace, and approved revision before continuing. |
| **Fork** | Explore an alternative while preserving earlier deliberation. | A new session ID starts with inherited history up to the fork point. The original survives. Later messages diverge. The current checkout is shared unless the runtime is also instructed to provision or bind a separate checkout. |
| **Artifact handoff** | Move work to a fresh phase or another harness. | The next session reads the selected brief and evidence. It uses the specified checkout or remote revision. |
| **Native workspace handoff** | Move the same conversation when the host supports it, such as from a Codex worktree to Local. | Follow the host’s operation and reconcile the resulting workspace and branch. Review independence still requires a fresh session. |

A cross-harness continuation starts from the durable checkpoint and uses the target runner’s own session ID. Fresh phases receive a packet with the registered project, approved intent and spec or decision, relevant paths, required checks, expected output, and access boundaries. Delivery is a single small prompt with durable references. If a native conversation fork is unavailable, offer a fresh session with selected context and report it as a handoff. [Codex thread lifecycle](https://learn.chatgpt.com/docs/app-server) · [Codex workspace handoff](https://learn.chatgpt.com/docs/environments/git-worktrees) · [Claude session browsing and forking](https://platform.claude.com/cookbook/claude-agent-sdk-05-building-a-session-browser)

## 5. Local and remote harness support

Use the actual adapter, host, and session capabilities. Each adapter accepts the operation, registered host and repo, actor, target ID, and stable request ID. It returns the result, native IDs or cursor, and any limits or ambiguity. The coordinator normalizes the result and owns the transition. A terminal-host integration can pair its pane or dispatch record with a provider’s native conversation ID when both are available. Pin the adapter capability check to the installed version and authenticated context before adopting it for unattended work.

| Harness | Documented route | Coverage and limits to test |
| --- | --- | --- |
| **Codex Desktop and local CLI** | Desktop chat tools discover, inspect and wait on reachable chats. Use supported native chat actions under their explicit authorization. A programmable local route is App Server `thread/list`, `thread/read`, `thread/turns/list`, `thread/items/list`, `thread/name/set`, and turn events. It exposes fresh start, resume, fork, start or steer, and interrupt. | Test title round-trip and cursor traversal on the same authorized runtime profile. Record output limits and native thread ID. Codex Desktop discovery, Codex CLI/App Server profiles, and cloud listings each have their own visibility. [App Server](https://learn.chatgpt.com/docs/app-server) |
| **Codex Cloud** | Launch on a configured environment and pass a reachable Git ref or artifact. Use the available cloud and app APIs for task status and results. | Qualify discovery, history, and follow-up per account and environment. An isolated cloud task starts from its configured checkout and available files. Remote baseline and test environment must be verified before execution. [Cloud environments](https://learn.chatgpt.com/docs/environments/cloud-environments) |
| **Claude Code** | On the execution host, Agent SDK session listing, paged message reads, naming and forking work with the stored CLI transcript. Use `claude -p` or the SDK to launch a bounded job, and resume by exact ID. | Read the native transcript for older user and assistant turns. Verify live progress, tool output, and active steering separately. Pair remote and cloud sessions through their supported entry points. [Claude session browser](https://platform.claude.com/cookbook/claude-agent-sdk-05-building-a-session-browser) · [Programmatic execution](https://code.claude.com/docs/en/headless) · [Claude Code in the cloud](https://code.claude.com/docs/en/claude-code-on-the-web) |
| **T3 Code** | Its documented orchestration MCP exposes `t3_thread_list`, `t3_thread_read`, `t3_thread_launch`, `t3_thread_send`, and delegation. Bind the T3 environment and thread IDs. Use linked environments for reachable remote targets. | Test managed thread visibility, message versus activity history, truncation, native or delegated thread type, supported sends, and linked-environment authentication. Active steering and same-child follow-ups depend on eligibility. Use stable client request IDs. [T3 orchestration tools](https://github.com/pingdotgg/t3code/blob/main/docs/orchestration-v2/orchestrator-mcp-server.md) · [T3 remote access](https://github.com/pingdotgg/t3code/blob/main/docs/user/remote-access.md) |
| **Orca** | Use supervised tasks and dispatches with worker show/read, messaging, and wait or recovery. Federated placement uses configured hosts and dispatch IDs. | Worker output can be inspected through the supported retained output surface. Check whether a specific agent also exposes its native history. Verify exact host, provider, and checkout placement with the version-matched skills. [Orca orchestration](https://orca.dev/docs/cli/orchestration) · [Supported agents](https://orca.dev/docs/agents/supported) |
| **Herdr** | Its CLI and socket expose agent list, get, start, rename, read, prompt, and wait. Saved SSH machine forwarding gives a route to configured remote servers. | Treat terminal output as partial history. Resolve the reported native session reference through a provider adapter when available. A terminal settle signal identifies readiness. Verify the intended prompt’s result before advancing the graph, especially after a timeout. [Herdr agent automation](https://herdr.dev/tui/docs/agent-automation/) · [Remote CLI routing](https://herdr.dev/tui/docs/cli-reference/#saved-ssh-machines) |
| **PandaCode** | Use its managed tasks and mixed-provider worker teams as a host. The project documents provider session IDs and task controls. | Qualify the available history and control interface for the installed version. Use Git and the feature record as the portable handoff. [PandaCode](https://github.com/aicodeking/pandacode) · [Provider integrations](https://github.com/aicodeking/pandacode/blob/main/docs/providers.md) |
| **OpenCode and Hermes** | OpenCode documents headless JSON events and explicit session selection. Hermes documents one-shot runs, session resume, and native delegation. | Start with a bounded review or investigation. Qualify naming, progress, history, and return evidence separately before promoting either to a primary role. [OpenCode CLI](https://opencode.ai/docs/cli/commands/) · [Hermes sessions](https://hermes-agent.nousresearch.com/docs/user-guide/sessions) |

Start with one supported local route. Choose a structured, documented native interface when available. A remote adapter uses a configured host with repository access and its own authentication. Record the host and checkout explicitly. Adding multiple UIs can give different ways to operate the same run. Keep one coordinator responsible for writer ownership, approval, and completion.

## 6. Project files and durable records

A project registration names the repo, local checkout, any remote mappings, integration target, and the authoritative location of its vision, agent instructions, and status. Reuse existing documents at registration. The personal workspace can hold these documents for projects that keep operational notes outside Git. Give each kind of information one source.

| File | What it owns | Who changes it and when |
| --- | --- | --- |
| **`VISION.md`** | North Star, who the project serves, what outcomes matter, core capabilities, non-negotiable constraints, and how to recognize progress. Link to detailed product and architecture decisions. | The owner owns direction. Plan proposes a revision when a decision affects the vision and records the owner’s approval. Each feature spec cites the relevant vision paragraphs or principles and version. |
| **`AGENT.md`** | Stable operating guidance such as how to find code and contracts, approved tools, test commands, architecture rules, Git policy, and the expected report format. | Plan or Review proposes reusable lessons. Implement applies an agreed source change through normal review, or the coordinator updates the personal copy if authorized. Use the base revision’s guidance for a candidate review and inspect any guidance edits in the diff. Codex can find a shared `AGENT.md` through a short reference in `AGENTS.md`. Claude Code can use an appropriate `CLAUDE.md` reference or import. Respect existing repository conventions and scoped instructions. |
| **`STATUS.md`** | Concise, human-readable view of feature and slice progress, dependencies, active session, evidence, and next action. | The Master updates the mapped status file at a verified state transition or reconciles it from the state store. Agents submit results to the run. This keeps one writer for status. |
| **Feature spec** | The original request, approved behavior, scope, constraints, dependencies, acceptance criteria, and intentional design choices. | Plan writes versions and records decisions. Implement and Review reference the exact approved version. |
| **Run record and evidence** | Session identities, operation receipts, exact revisions, approvals, findings, and recovery checkpoint. | The coordinator writes structured state. Agents provide structured phase outputs and linked evidence. Use selected user-visible history when it adds context. |

For the manual pilot, the written run record carries authoritative progress. Once the coordinator is in use, `STATUS.md` is a view of its accepted state. If the project also tracks a status document in Git, make updates through its authorized writer and review process. Keep evidence references portable across the local and remote hosts. Link durable artifacts and exact commits or PRs, and record host-local logs with their origin and coverage. Store needed approvals as structured decisions. A native chat ID is a useful location for additional context.

### Feature and slice status

Each row shows the ID, outcome in plain English, dependencies, state, active phase or last session, verified evidence, and next action. Use the state labels in [the graph](#2-the-engineering-graph). A worker waiting on a missing test host, an owner decision, or another slice has a visible reason. Show **Done** for a slice once its approved checks are complete. When integration is in scope, also require the integration receipt. Track optional checks or follow-ups under separately identified scope. An unchecked required criterion keeps the work open.

| ID | Outcome | Depends on | State | Session | Evidence | Next action |
| --- | --- | --- | --- | --- | --- | --- |
| CONTINUE-SAVED-PLACE | Reopen the exact saved reply after sign-in | — | Done | REVIEW-AVEN-CONTINUE-SAVED-PLACE-R01 | Integrated revision and browser proof | — |
| CONTINUE-HANDSET | Confirm the same return path on a physical phone | CONTINUE-SAVED-PLACE | Reviewing | REVIEW-AVEN-CONTINUE-HANDSET-R01 | Candidate and browser proof recorded | Exercise the signed-in handset journey |
| CONTINUE-REVOKED | Handle a saved destination when access changes | CONTINUE-SAVED-PLACE | Pending | — | — | Plan the revoked-access path |

The table is illustrative. Roll up a larger feature by required slices and count criteria by the same approved list. Prefer a report such as “You asked for three outcomes. One is integrated, one is under review on the phone, and one is pending.”

### Minimum record for recovery

| Record | Required identity and state |
| --- | --- |
| Project | Stable project ID and name, worktree root by host, repository identity, target ref, mapped project files, and authorized runner configurations. |
| Feature and run | Feature or slice ID, dependencies, original intent reference, workflow version, spec digest, run ordinal, current state and version, resume point, active role, approved scope and integration permission. |
| Session | Orchestrator session ID, role and title, host and native IDs, parent ID for a helper or fork, selected model, access capabilities, last status and time observed. |
| Handoff and verification | Requirement IDs, spec digest, base and candidate revisions, commands with environment and results, evidence locations, verdict or known gaps, and the next requested action. |
| External operation | Stable request ID, expected state, action and exact target, confirmation or unresolved condition, and any returned native IDs. Derive retry identity from the original operation. |

Persist each state and its queued operation as one write before sending externally. Record the observation that settles it as another write. On restart, load the latest record, inspect the target host, check the checkout and Git ref, settle any outstanding operation, and resume from the last valid transition. Apply state changes only if the expected version still matches. This keeps delayed agent replies from overwriting a newer candidate or approval. If a provider cannot confirm a launch or stop, keep the relevant slot held and escalate through Plan when recovery is exhausted.

[Codex repository instructions](https://learn.chatgpt.com/docs/agent-configuration/agents-md) · [Claude Code repository instructions](https://code.claude.com/docs/en/memory) · [LangGraph replay and effect guidance](https://docs.langchain.com/oss/python/langgraph/interrupts#side-effects-called-before-interrupt-must-be-idempotent)

## 7. Branches, worktrees, and disk budget

**Primary checkout.** Use the project’s existing Git working directory. Plan researches from a known baseline. After approval, Implement uses the feature branch in that checkout and holds the writer slot. Review inspects the immutable candidate and runs verification after the writer releases it. Share the existing build environment where the project supports it.

**One optional extra worktree.** The coordinator may allocate one additional local slot across active work when there is a parallel independent feature or component, an isolated experiment, or an environmental check that genuinely cannot run in the primary checkout. Confirm the independence and required space first. Prefer reusing a suitable existing worktree. Charge any worktree used for extra local work to that slot. Keep existing unrelated worktrees under their owners. If the slot or disk is unavailable, sequence the work or use a separately approved remote runner with sufficient resources.

| Git object | Rule | Example |
| --- | --- | --- |
| Integration branch | Set at registration or in the feature approval. Use the project’s actual target and policy. | `main`, `work` |
| Feature branch | One per coherent deliverable. Use `agent/<project>/<feature>-r<run number>` in lowercase. Several dependent slices can share a branch if they integrate together. | `agent/aven/continue-r01` |
| Independent slice branch | Use the same pattern with the slice ID when it integrates on its own. | `agent/aven/continue-handset-r01` |
| Experiment branch | Use `experiment/<project>/<feature>-r<run number>-<purpose>` for throwaway or exploratory code. | `experiment/aven/continue-r01-device-check` |
| Worktree directory | Project’s existing root for primary. Use a short unique sibling path for extra, owned by the run. | `UCI`, `UCI-continue-r01` |

Read-only investigation and review of an existing revision use the existing branch. Use a standalone branch for reviewable feature code unless the approved project workflow designates an existing feature branch. Share one branch across role handoffs. Two active working directories use distinct branches or a pinned read-only detached checkout.

1. **Before claiming a checkout**, resolve the actual Git root, HEAD, status including untracked files, workspace owner, target ref, and existing worktrees. Pin the base commit. If the primary checkout contains unrelated edits or a live writer, wait, use the optional slot when allowed, or choose a remote. Preserve existing work.
2. **Before allocating the extra slot**, verify the registered project’s minimum free space for checkout, dependencies, and build output. Plan sets that number from this repo’s measured or documented needs before allocation. Reuse verified download caches where the toolchain supports it. Keep per-run test data, outputs, and ports separate for simultaneous checks. Default to one expensive local build at a time.
3. **Before review**, verify that the source being tested matches the candidate commit, with any test-only files isolated. Confirm that no active editor can change the source during verification, and that tests can use their own scratch output. Record any product source writes the test itself needs as implementation work with a new candidate.
4. **Before integration**, verify the expected destination, reviewed source revision, and required checks. Use an integration operation that checks the expected destination at the write when the host supports it. Otherwise ensure exclusive control of the destination through the write, and recheck immediately before the write and after it settles. Keep integration blocked while ownership is unresolved. Reconcile an unexpected revision before retrying. Human or automated integration uses the approved method and target. Review evidence is bound to the candidate and its assessed base. If integration produces a merge or squash commit, record the native receipt and confirm the resulting content and required checks.
5. **After integration**, record the integrated commit and reclaim a coordinator-owned auxiliary checkout when it is clean, unused, and cleanup is within the authorized scope. Preserve unmerged results and logs wherever needed for recovery. Keep branch cleanup consistent with the project’s policy.

[Git worktree behavior](https://git-scm.com/docs/git-worktree) · [Codex managed worktrees and handoff](https://learn.chatgpt.com/docs/environments/git-worktrees)

## 8. Skills and tool selection

Use the capability the current decision calls for. Resolve a skill by **runtime and package or path**, then read its metadata and only the needed instructions and references. Skills with the same name can have different effects. Honor explicit-invocation flags and project rules, and check that the required tools are exposed. For example, the installed `to-spec` and `to-tickets` skills can publish to a tracker. Select them when that publication is authorized. A local Markdown spec can be written directly from Plan’s brief.

| Role | Existing skills to route to | Trigger |
| --- | --- | --- |
| **Plan** | Shared `brainstorming` and `writing-plans`. Claude `research`, `codebase-design`, `domain-modeling`, `grill-me`, and `grill-with-docs`. | Use brainstorming for unclear requirements or alternatives. Use research for unfamiliar technical claims. Use the architecture skills when interfaces or enduring decisions matter. Use the explicit grilling skills on owner invocation. |
| **Plan, for product changes** | Shared `shape` and `design-taste-frontend`. Use the linked `design-research`, `refero-design-usage`, or `mobile-app-design` skill when that domain and its tools are available. Claude `plan-design-review` or `plan-eng-review` when a second lens is worthwhile. Optional EGM `egm-brainstorm`, `egm-draft`, and `egm-review` on projects using it. | Inspect the actual user flow first, then design references and architecture. Use an independent design critique for consequential specs. Select one overlapping design workflow for the main job. |
| **Implement** | Shared `executing-plans`, `test-driven-development`, `systematic-debugging`, and `receiving-code-review`. Claude `implement`, `implement-spec`, `tdd`, and `diagnosing-bugs`. | Begin from an approved spec. Use a focused failing acceptance or regression check when it can verify a new behavior or bug. Diagnose failing tests before retrying. Apply review findings against their criterion and reproduction. |
| **Implement, for isolation and coordination** | Shared `using-git-worktrees`, `dispatching-parallel-agents`, `subagent-driven-development`, `orca-cli` and `orchestration`. | Use worktree isolation when an eligible extra slot is needed. Use delegation skills for independently owned work. Use the version-matched Orca skills when Orca is the selected runner. Review authorization and available space before allocating. |
| **Review** | Shared `requesting-code-review`, `verification-before-completion`, `audit`, and `web-design-guidelines`. Codex `review-agent`. Claude `code-review`, `review`, and `qa-only`. EGM `egm-drift-report` on participating projects. | Use a clean-context review of the pinned candidate. Choose read-only review variants and rerun important checks. Use UI, architecture, or spec drift checks when the change has that risk. |
| **Shared operation** | Shared `finishing-a-development-branch`, Codex `openai-docs`, and Claude `handoff`, `context-save` and `context-restore` when applicable. | Use integration guidance after review and authority. Use official runtime docs for uncertain capabilities. Context helpers can prepare the evidence handoff. The durable run record still supplies state. |

Load current project and domain skills only as needed. For example, a React change may use `vercel-react-best-practices`, a motion change may use `design-motion-principles` or a GSAP skill, and a Stripe integration may use `stripe-best-practices`. Treat runtime tools, browser access, and MCP connectors as separate capabilities. Give the role only the tools it needs for its assignment. Skills and scoped subagents support the workflow. The coordinator remains the authority for state, scope, and writer ownership.

Use `engineering-workflow` as the short entry point. The workflow document holds the state and phase rules. The existing `loop-me` skill can help with a requirements interview when invoked.

## 9. Implementation sequence and acceptance

Each increment should leave a usable path. Keep the first executable version small enough to run from a single process on the local machine.

| Increment | Deliverable | Proof required to advance |
| --- | --- | --- |
| **1. Manual pilot** | Register a test project and run one feature by the full route using this document and a durable run note. Record all three standalone chat IDs and Plan’s two launch receipts. Use the primary checkout and the configured integration target. | A second session can recover the original intent, approved scope, working branch, current revision, and next action from the note. Review reproduces one required behavior and reports a verdict on the exact revision. |
| **2. Durable local controller** | Implement graph transitions, one state store, approved scope and integration records, a session index, and Git workspace claims. Give the coordinator `status`, `decide`, `resume`, and `stop` operations. Build a fake runner that can delay or lose replies. Render status from accepted state. | Tests replay the same events to the same state, reject stale spec approvals and out-of-order results, preserve writer ownership, and recover from a restart between an external request and its receipt. |
| **3. One real adapter** | Connect local Codex using the supported desktop actions for the supervised pilot or App Server for the persistent controller. Implement discovery, progress, paged history, named fresh sessions, and resume. Bind exact model and effort when available. | A live test creates or registers three named sessions and verifies name lookup, rename, paged reads, scoped messaging, and one permitted rework loop. The controller recovers one intentional interruption. Each verified capability is recorded with the runtime version. |
| **4. Cross-harness and remote** | Add Claude Code for a bounded role, then qualify one of Codex Cloud, T3 Code, Orca, or Herdr on a configured remote. Map repository and runtime identity and add the least interface needed for that host. | One local-to-remote handoff uses a reachable commit and exact approved spec. The remote agent returns evidence to the originating run. Test a missing history capability, a lost send receipt, and a duplicate name across two hosts. A host that passes only some checks is advertised with only those capabilities. |
| **5. Skill and everyday use** | Use the existing short entry skill in the daily harness. When a controller is available, let the skill invoke it, read `STATUS.md`, and surface owner decisions. Keep release and deployment actions in the project’s existing authorized workflow. | From one conversation, the owner starts or selects a feature, approves it, receives a concise verified outcome, and confirms the next feature without manually transferring the transcript. |

A later implementation can choose the controller technology based on these proofs. A native runner can own job execution where it already offers verified operations. Introduce a separate always-on queue or graph engine when uptime, cross-host scheduling, or concurrency actually requires it.

### Acceptance cases

| Case | Action | Expected result |
| --- | --- | --- |
| **A1. Intent and approval** | Submit a feature with a consequential ambiguity. Approve one version of the spec. Change a required behavior afterward. | Plan asks for the material decision. Implement starts with the approved digest. A changed requirement produces a new approval request before work under the new scope. |
| **A2. Fresh review and rework** | Submit a candidate that passes implementation checks and fails a second acceptance check owned by Review. Return a corrected candidate. | Review starts fresh, reproduces the failure, and routes the finding to Implement. The corrected candidate gets an explicit new verdict on its commit. Only the approved revision is eligible to integrate. |
| **A3. Large feature and status** | Make a three-slice feature with one dependency and one missing required check. | The dependent slice waits. Status shows the active, done, and pending slices with evidence. The parent remains open until the required checks and integrations settle. |
| **A4. Names and history** | Read a Plan session by short alias, rename it, and introduce a duplicate display title in another host. Retrieve two pages of history. | The original stable ID still resolves within its run. The unqualified duplicate returns candidates. History includes its source, coverage, and cursors. A truncated tool log is marked partial. |
| **A5. Messaging and permissions** | Send routine feedback to a working Implement session, then try a scope change and an ungranted cross-project read. | The routine message queues or lands in the durable inbox with a receipt. Plan handles the material scope change. The cross-project read requires an authorized target scope. |
| **A6. Crash and idempotency** | Stop the controller after dispatch and again after integrating but before the local receipt is stored. Resume both. | It reconciles the native session or exact Git or PR state before retry. The recovered record points to one worker and one integration. Unknown remote work retains its claim. |
| **A7. Worktree and disk** | Start with a dirty primary checkout. Use a qualifying extra slot once, then request another writer or exceed the free-space requirement. | Original edits are preserved. One approved extra worktree is used. Additional local writes queue. Cleanup applies only to settled, clean worktrees within the run’s authorized scope. |
| **A8. Fork and handoff** | Fork a Plan chat inside the same directory. Start Review fresh on the same feature candidate. | The fork keeps the prior context and a new ID, with the same checkout until separately changed. Review uses the selected context and exact candidate. There is no parallel writer by default. |
| **A9. Local and remote evidence** | Use a configured remote terminal adapter with scrollback and a provider adapter with a native transcript. | Both are addressable by a scoped name and stable ID. Each read reports its actual coverage. Terminal readiness alone leaves the graph in its current phase until the expected result is present. |
| **A10. Owner interruption and continuation** | Pause during implementation, restart the controller, then provide the next authorized direction. | The owner sees why work is paused, the exact last checkpoint, and whether stop was confirmed. Resumption continues the correct phase. The next full-route feature gets new Plan, Implement, and Review chat IDs. |
| **A11. Same-chat route** | Request a small change with clear acceptance and existing architecture. | The agent announces the route and reason before any edit, records the scoped checks, and continues in the existing chat. Any fresh helper receives only its written handoff. |
| **A12. Standalone phase ownership** | Request a substantial feature through the full route. | A fresh Plan chat writes and records the spec. Plan creates a standalone Implement chat, waits for a pinned candidate, then creates a standalone Review chat. Three distinct chat IDs and the two launch receipts establish the order and ownership. |

### What the owner sees

A normal interaction can be as short as “Plan the next AVEN slice,” “Approve this spec and integrate it into work after review,” or “Show me what REVIEW-AVEN-CONTINUE checked.” The Master answers with the verified result and the next decision. It includes the relevant branch or evidence link so the owner can inspect the details when they want.

A successful run can be reconstructed from the feature record, the review and integration evidence, and the project status without replaying every chat. A user can still inspect the underlying conversations when their harness exposes them.
