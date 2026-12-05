> Preserved Desktop draft from November 30, 2026. See the [consolidated document](implementation-status.md) for the current version.

# AVEN Coworker and personal-agent implementation status

This status is based on `work` through `d372af20d`, checked on November 22, 2026. **✓ Done** applies only to the stated scope. **Pending** covers missing implementation, verification or approval, including work in progress. An enrollment requirement tells you who can use a completed pilot. A pending approval tells you a planned step is still open.

## What AVEN can do today

| Status | Capability | Scope and evidence |
|---|---|---|
| ✓ Done | Chat with Coworker, dictate a draft, play a reply, and start a responsibility draft | Signed-in web conversation with current account, workspace and conversation checks. [Walkthrough](../aven-coworker-implemented-capabilities.md#1-talk-to-coworker-in-the-current-conversation) |
| ✓ Done | Accept and track work, pause or revise it, and find the original receipt or Inbox item | Gated native responsibility evaluation. This covers tracking, controls and recovery. [Programme ledger](../../../spec/egm/persistent-personal-agent/programme/PROGRAMME_LEDGER.md#3-capability-status) |
| ✓ Done | Keep a chat or review place and return from another signed-in browser | Continue covers exact chat replies, replay and sign-in return. Review places require pilot access. Packaged Windows and Linux runs include phone-sized browser coverage. [Continue evidence](coworker-implementation-plan.md#step-1b--continue) |
| ✓ Done | Ask for a private study review and reopen the same result from Chat and Inbox | Enrolled adults can select messages from one conversation, review a cited result and download Markdown. Native restart and access checks, packaged Windows and Linux, a physical Android return check and one live model run are recorded. [Review evidence](coworker-implementation-plan.md#5-return-to-the-same-result) |
| ✓ Done | Suggest a due Mastery objective or unresolved Practice mistake | Enrolled adults can opt in per workspace, open the exact learning item, and snooze, dismiss or correct suggestions. Background selection uses no model. Windows packaged evidence covers desktop and a phone-sized browser. [Study Suggestions evidence](coworker-implementation-plan.md#step-2a-and-2b--study-suggestions) |
| ✓ Done | Refuse local My Agents runs on shared sign-in servers and bound allowed local runs | Shared-host guard, local timeout, and process-tree stop evidence. [My Agents safeguards](coworker-implementation-plan.md#1-shared-server-my-agents-safety) |
| ✓ Done | Exercise bounded worker recovery, accounting, approval, offline research, routines, reviewed memory and computer takeover | Closed evaluation with controlled inputs, a test receiver where applicable, and a pinned Windows worksheet. [Evaluation capabilities](../../../spec/egm/persistent-personal-agent/programme/PROGRAMME_LEDGER.md#3-capability-status) |

## What still needs work

| Status | Capability | What remains |
|---|---|---|
| Pending | Finish the pilot checks | Run Study Suggestions on a qualified packaged Linux build. Measure timing, relevance and learning outcomes with consenting participants. Verify Continue on a physical phone. [Release checks](coworker-implementation-plan.md#6-build-on-the-same-boundaries) |
| Pending | Expand learning help | Add prepare-for-later offers, objective-based guided review and later unaided checks, more sources, daily briefs and time-based plans. [Learning roadmap](recommended-capability-roadmap.md#milestone-2--proactive-adaptive-learning-help) |
| Pending | Run broader research and reuse its results | Build an approved research brief that can use more sources and restart safely. Save one checked result revision for PDF, DOCX and reviewed slide editions. [Research and formats](recommended-capability-roadmap.md#milestone-3--contextual-research-and-reusable-results) |
| Pending | Delegate work to an agent on a named host | Prove one per-user host, identity-bound resume, action limits and stop. General hosted browser, desktop and terminal work also need their own verification. [CLI delegation](recommended-capability-roadmap.md#milestone-4--user-authorized-cli-delegation) |
| Pending | Deliver real effects, notices and linked controls | Qualify a live connector action, independent decision notices, and authorized control from another channel. [Gap register](agent-capability-gap-analysis.md#46-build-status-by-gap) |
| Pending | Widen access and finish production recovery | Approve learner and institution rules, qualify broader rollout, and prove coordinated backup and writable restore, including revoked access and unresolved actions. [Cohort rollout](recommended-capability-roadmap.md#milestone-5--widen-by-cohort-provider-and-channel) · [Personal-agent acceptance](../../../spec/egm/persistent-personal-agent/acceptance_plan.md#current-acceptance-status) |

## Feature-by-feature records

| Use this when you need | Status source |
|---|---|
| The 50 research capabilities | [AVEN capability inventory](existing-capability-inventory.md#capability-inventory-across-the-50-taxonomy-rows) |
| The 53 changes the provider comparison surfaced | [Gap register and next acceptance check](agent-capability-gap-analysis.md#46-build-status-by-gap) |
| Coworker journeys, decisions and acceptance checks | [Product and UX specification](coworker-product-and-ux-spec.md#implementation-status-by-experience) |
| Delivery order and implementation checks | [Roadmap](recommended-capability-roadmap.md#recommended-order-and-why-it-changed) · [Implementation plan](coworker-implementation-plan.md#implementation-status) |
| Personal-agent requirements, evaluation slices and acceptance scenarios | [Requirements](../../../spec/egm/persistent-personal-agent/requirements_traceability.md#requested-capabilities) · [Programme ledger](../../../spec/egm/persistent-personal-agent/programme/PROGRAMME_LEDGER.md#3-capability-status) · [Acceptance](../../../spec/egm/persistent-personal-agent/acceptance_plan.md#current-acceptance-status) |
| Status of ideas proposed in the provider specs | [Provider specs](../README.md#provider-specifications) and their AVEN acceptance rows, backed by the [gap register](agent-capability-gap-analysis.md#46-build-status-by-gap) |

These records overlap. Count items within the checklist the user asked about so one feature appearing in several records is counted once.
