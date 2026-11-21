# Recommended Capability Roadmap for AVEN

**Reviewed** 2026-11-21 · **Implementation baseline** `b16f374f78972e348d2e5270d06f994eee3b07d7`. This roadmap proposes build order. See the [implemented Coworker spec](../aven-coworker-implemented-capabilities.md) for current behavior and the [gap analysis](agent-capability-gap-analysis.md) for evidence and missing contracts.

| Order | User outcome to prove | Main things to reuse |
|---|---|---|
| **First** | Ask for a study review from one selected AVEN session. Leave, then reopen the same work on another browser and see a verified private result. | Coworker, accepted responsibility scope, turn replay, owner and receipt contracts, existing learning context and artifact paths. |
| **Next** | Receive one timely offer to revisit a concept, then choose to review, snooze or dismiss. | Mastery and Practice review evidence, occurrence rules, governed memory, and Inbox. |
| **Then** | Continue a research question from an earlier conversation and reuse a verified result across formats. | Deep Research, citation IDs, workspace attachments, U2 file custody, Co-writer and existing renderers. |
| **Then** | Delegate approved work to a supported CLI and return to its original session and result. | My Agents, subagent registry, existing adapter/session handling, scoped work and receipts. |
| **Expand selectively** | Support additional learning cohorts, work and institutional workflows, approved provider actions and more execution environments. | Native learning policy, exact reviews, delivery evidence, scoped retention and runtime tests. |

## 0. Finish the product and UX specification

Start from the [implemented Coworker spec](../aven-coworker-implemented-capabilities.md), [inventory](existing-capability-inventory.md), [provider specs](../README.md#provider-specifications), and the [EGM convergence record](../../../spec/egm/persistent-personal-agent/implementation/coworker_convergence_2026-11-21.md). For each proposed experience, identify the current UI, code path and tests, closed-evaluation behavior, missing link, intended cohort and the smallest acceptance case. Use the [capability taxonomy](../agent-capability-taxonomy.md) consistently. A1 refers to persistent identity, while the Dots reference has its own F01–F24.

Specify the user journeys, exact states and decisions for private chat, the source picker, accepted scope, task progress, Inbox, Outputs and re-entry. Document what happens when the user leaves a device, edits stale state, declines an offer, changes the audience, loses access, or sees an unconfirmed result. This inventory and product spec precede visual design and implementation.

## 1. Build first — complete one source-scoped study review

**User outcome** After a class, reading session or AVEN chat, the person asks Coworker to help review one chosen concept. They can put down the laptop and return on phone web to the same chat, responsibility and result.

1. **Intake and consent.** Begin with an explicitly selected saved AVEN session or learning source and an eligible adult test cohort. Show the selected source, concept, expected recap and questions, delivery to the same user, criteria and limits. Confirm the work type and scoped access. Preserve the current user’s review state while recording the exact accepted intent.
2. **One actual workload.** Qualify a single read-only background job through an appropriate owner-controlled execution path. Reuse the native lease, checkpoint, original receipt, artifact and usage mechanisms where they support the case. Use the existing learning tools to read the selected input and prepare an evidence-linked explanation with a few retrieval questions. Check that the result uses the accepted scope, explains uncertainty, and actually satisfies the criteria.
3. **Return and control.** Link the same persisted thread, responsibility, result and relevant position. The initial experience is responsive web on laptop and phone with separately authenticated browser sessions. Show queued, running, needs input, blocked, partial, ready, verified, and cancelled where applicable. Present the source and the next action in the thread and the native result view. Keep artifact readiness and delivery evidence distinct.
4. **Admit the pilot deliberately.** The current responsibility modes are controlled evaluation, inspection and off. Qualify an approved workload and a clear eligibility policy for the pilot. Preserve existing learner restrictions and evaluate any proposed new learner operation through its own permissions. A user switching accounts or losing the source must see current access and a useful recovery state.

**Exit evidence** Prepare one real study review on permitted inputs. Lose the first admission response and recover the same responsibility. Restart the worker once without repeating completed work. Resolve a blocked or withdrawn source openly. Open the same result on a second browser and reject a stale or foreign-scope attempt. Document budget and latency on the named cohort.

**Gap coverage** GAP-14, GAP-17, GAP-20, GAP-22–24, GAP-27 and GAP-32. [Current native lifecycle](../../../spec/web/features-responsibilities.md) · [Readiness](production-readiness-assessment.md).

## 2. Make that same workflow proactive

**User outcome** The person has opted in and sees a private offer such as **Ready to review the concept you studied today?** The offer names the concept, cites the relevant source and presents **Review now**, **Snooze**, **Dismiss**, and an opt-out path.

- Begin with one reliable signal, such as a due item from the user’s selected Mastery or Practice queue. Use current permission, source revision, timezone, quiet hours, dedupe, age/cohort policy, and an interruption budget. A learner’s question, mistake or rating can inform relevance within approved scope. Keep inference correctable and avoid changing assessments from suggestion feedback.
- Distinguish explicit user requests, saved schedules, approved source events, and read-only opportunities. A permitted proactive offer should open the same reviewed workflow from stage 1. It carries the reason and a clear choice before any new operation is admitted.
- Specify further opportunities for retrieval practice, missed-lesson recovery, exam prep, intervention when stuck, an accessible explanation variant, study plans and useful changes to course material. Develop these after the first signal has measurable usefulness. Work and institution variants can use the same trust pattern with an authorized project, cohort or delivery scope.
- Begin with shadow evaluation and private notification. Measure accepted offers, meaningful review completion, false interruptions, misses, audience, cost and time to return. Treat source absence, no due work, quiet suppression, cap exhaustion, downtime and revoked access as distinct outcomes.

**Exit evidence** Replay the same source signal without a repeated offer. Snooze or dismiss it with no work created and no message sent to anyone else. A quiet or expired input yields an explainable state. A corrected source changes future offers while the original source and practice evidence maintain their history.

**Gap coverage** GAP-09–13, GAP-16, GAP-25, GAP-28 and GAP-32. [Candidate workflows](agent-capability-gap-analysis.md#candidate-proactive-assistance-by-user-need) · [Proactivity evaluation](../next-generation-capabilities.md#1-proactivity-as-a-distinct-measurable-skill).

## 3. Carry context into research and reuse the result across formats

**User outcome** On phone, the person says, “This morning we discussed this topic and I was concerned about X. Please research it and let me know.” They choose the exact earlier thread, notes or sources. On laptop, they open the same work, review evidence and get the format they need.

- Use the existing Deep Research capability under an accepted, source-scoped responsibility. Include the selected passage, the underlying concern, the research question, allowed sources, scope and budget. Make the source refs and recency visible. Show planning, needs access, findings, unresolved sources, citation/claim checks and result status. Keep human review optional for draft completion and explicit for any external action.
- Save a canonical, editable result and a version linked to its evidence. Keep headings, paragraphs, tables, values, claim IDs, citations and source/media links structured. Add **Export this version** for PDF and editable DOCX first. Existing Co-writer, office preview and artifact capture are reuse candidates. Qualify their exact conversion and handoff limits.
- Follow with presentation and infographic editions. Use layout/templates to carry the same approved topics, claims and sources. Where the format requires selection, compression or changed wording, show the coverage and let the owner review that edition. Changes to the canonical result create a new version. Export progress and retries run independently of research, and stale or unavailable source access is visible on older files.
- Cover narrow mobile preview, accessible reading and navigation, fonts, tables, long citations, images, unsupported files, export failures and redownload. Retain source/edition provenance in every representation.

**Exit evidence** Resume one contextual research job after leaving a device. Read conflicting and unavailable sources without overstating results. Export an approved result to two formats, verify claim and citation parity, and retry a failed render against the same accepted version. Opening a withdrawn artifact must follow the current policy.

**Gap coverage** GAP-14, GAP-19, GAP-24, GAP-27, GAP-29 and GAP-30. [Current research capability](../../../deeptutor/agents/research/capability.py) · [Co-writer export](../../../deeptutor/api/routers/co_writer.py) · [Evidence map](../next-generation-capabilities.md).

## 4. Connect user-authorized CLI and agent runtimes

**User outcome** A person can select an eligible connected tool, see what and where it will run, approve its scope, and return to the same AVEN responsibility and provider session.

- Trace the current registry, connection UI, native consult path and session store. Codex, Claude Code and Antigravity are registered at this revision. Check Gemini CLI as a separate candidate and qualify the exact product and version before claiming support. Make the adapter contract extensible to other verified CLIs and remote services without claiming identical capabilities.
- Design placement for a user-approved workstation or cloud environment. Live detection on a host and that person’s existing provider login are distinct from proof that AVEN can use the right authenticated account there. Define per-user connection ownership, approved working directory and files, tool allowlist, reauthentication, expiry, revocation, budget and visibility.
- Bind the AVEN responsibility and current scope to the external session and original working environment. Expose progress, requests for input, exact actions, status, cancellation and return artifacts. If that CLI can no longer be reached, show it as offline, blocked or needing sign-in and preserve the original identity. A migration to another host or account needs a reviewed, explicit change.
- Use signed or scoped receipts where needed and verify stop/cleanup independently from a cancelled display. A one-adapter pilot can use Codex CLI or Claude Code once its test environment demonstrates account binding, output scope and recovery. Keep existing normal My Agents consult behavior intact when its users stay on that path.

**Exit evidence** Connect one qualified account on one named host. Start a bounded task, reopen it on phone web, recover the original external session and files, and handle expiry, interruption and revocation. A wrong account, host or workspace cannot act on the prior session.

**Gap coverage** GAP-06–08, GAP-15, GAP-17, GAP-19, GAP-21, GAP-23, GAP-26 and GAP-31. [Current connection authority](../../../deeptutor/api/routers/subagents.py) · [Existing execution and session seams](../../../deeptutor/services/subagent/registry.py).

## 5. Extend cohorts, providers and computer use as each path qualifies

- Apply the confirmed product and permission model to adult learners, institution staff, younger or protected learner accounts, educators and professionals. Qualify additional classroom, group and organization audiences individually. Define teacher/guardian access, retention, preference correction, data handoff and offboarding in each role.
- Add one named provider write only for a concrete outcome that needs it. Finish subject-bound decision notices and exact authorization per surface. Keep shared recipients, approved payload and current scope visible. Retain provider receipt, uncertain outcome, original status lookup and no blind retry. Unattended sends and broad sharing require their own eligibility and evidence.
- Keep the narrow worksheet evidence scoped to that runtime. Design any broader browser, terminal, local-device or cloud environment with its current identity, sign-in/egress controls, process stop, artifact access, stale-response handling, restore and user takeover. Assess the approved environment before adding a host or external plugin.
- Before wider rollout, qualify observability and recovery for the real operation. Set ownership and support boundaries for sources, token/time/cost limits, stop evidence, approved effect receipts and coordinated backup and restore.

**Gap coverage** GAP-01–08, GAP-15, GAP-19, GAP-21–23, GAP-25–26, GAP-31–32. [Native production gap audit](../../../spec/egm/persistent-personal-agent/implementation/production_gap_audit_2026-11-20.md) · [Readiness cases](production-readiness-assessment.md).

## Architecture decisions to make before visual design

| Decision | Evidence and tradeoff |
|---|---|
| Extend existing ownership or add a bounded execution component | Start from the current owner, turn, workers and store paths. Compare direct extension, a narrow new adapter, and a separated execution component when current scope, isolation, concurrency or durability falls short. Show how identity, state and old consumers carry forward. |
| Which limits are intentional policy and which are implementation constraints | Cite the actual gate, its purpose and what breaks if it changes. Evaluate new targeted capabilities when the product requires them. Preserve current account/workspace checks, exact effect authority and original-result recovery. Define scoped admission and rollback for new cohorts. |
| What must the user see at every transition | Specify source, current authority, work status, placement, saved/unknown state, decision, result and return target. Use the details to choose the next design effort across chat, activity, Inbox and Outputs. |
| When to promote a provider pattern | Require a concrete AVEN user need, present reuse path, measured acceptance evidence, expected cost and safe recovery. Place candidates that lack those inputs in the later-review list. |

[Detailed gaps and proposed UX checks](agent-capability-gap-analysis.md) · [Existing architecture and evaluation contracts](../../../spec/backend/services/responsibility.md).
