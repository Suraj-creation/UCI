# Generative UI for controlled learning

* **Author:** Codex
* **Date:** 2026-11-03 (Asia/Calcutta)
* **Status:** Researched working hypothesis; awaiting the EGM readiness checkpoint. No Goldfish review, owner design approval, or implementation authorization is claimed.
* **Source baseline:** `explainer`, `d29ff1789143e4d689b8fcfa301c5bba44b67a3b`.

## Overview

DeepTutor can support agent-selected interactive UI through its existing turns and messages. The working recommendation is to start with a small DeepTutor-owned component allowlist, using the existing tool-result and progress events. Keep OpenUI Lang as a candidate for later composition work, subject to a measured need. Adopting another chat runtime is not necessary for this first step.

The purpose is to help the learner inspect a relationship, compare ideas, test an explanation, or answer a grounded question while keeping their place in the learning conversation. The agent chooses a useful representation and provides data. DeepTutor owns the implementation, teaching rules, validation, permissions, progression, and recovery. A generated interface does not grant the agent permission to run frontend code or change learning state.

The full [investigation package](research/generative-ui-2026-11-03/README.md) records source evidence, framework comparisons, the proposed contract, security and replay requirements, surface applicability, and acceptance criteria. This document preserves the existing Conversational Explainer `concepts_brief.md` and approved or historical designs.

## Analysis

The principal risks precede the framework decision:

1. **A live card can disappear on reload.** DeepTutor persists canonical events, but session-detail responses compact their event previews. Existing question cards receive special treatment; a new generic UI payload does not automatically inherit that treatment. The proposal gives settled UI a bounded message read projection derived from the same canonical journal.
2. **A visual answer can break lesson grounding.** Current lesson units index the raw stored text. Home uses those units only when an answer block represents the whole message. Interleaving new visual parts can bypass that route. The first slice must preserve the full companion text and unit receipts, and must not invent chart-to-lesson identities.
3. **Visible controls can imply authority they do not possess.** Existing reply commands resume a waiting turn; they are not a generic UI action API. Reading a chart, submitting an answer, requesting another explanation, advancing a lesson, and modifying a task require different treatment.
4. **Typed framework APIs are not a complete validation boundary.** CopilotKit's component hook passes partial arguments to renderers. OpenUI recovers some malformed values and does not enforce every JSON Schema constraint. DeepTutor needs its own complete validation and limits regardless of renderer.

### Learning interaction hypothesis

Use the current lesson goal, active concept, source passage, selected learning mode, and current learner request to constrain the component catalog. Prefer text for a simple factual answer. Use a comparison for meaningful contrasts, a chart for a quantitative relationship, and the existing question machinery when an answer is needed.

Keep an unrestricted text question path, Stop, and the existing return-to-lesson behavior available. Do not infer understanding from viewing, clicking, audio completion, or time spent. Do not advance a stretch without the existing explicit Continue action. Do not place hidden marking answers in browser props or disclosure traces. A UI can support a learning decision; the UI does not make that decision by itself.

These are proposed rules for this feature. The current code provides several of their ownership mechanisms, but it does not establish a universal enforced pedagogical policy for arbitrary generated components.

## Goals vs. Non-Goals

**In-scope goals:** determine feasibility; reuse current message, turn, scope, and lesson infrastructure; compare native components, OpenUI, CopilotKit, and declarative protocols; define a bounded initial catalog and action model; produce a reviewable research package and verification plan.

**Out-of-scope non-goals:** installing packages, changing dependencies, implementing UI, replacing the runtime, adding a conversation store, changing flags, enabling HTML execution, deploying, committing, or pushing. This work performs no live model, app, browser, voice, or learner experiment.

## Alternatives Weighed

| Option | Working disposition | Strongest counterargument |
| --- | --- | --- |
| A. Native controlled components | Preferred first implementation direction. Existing tool events, question cards, renderers, and persistence seams cover much of the required foundation. | DeepTutor must maintain its own bounded registry, schema synchronization, and replay projection. Keep it small rather than building a general UI language. |
| B. OpenUI Lang with a native catalog | Technically compatible as a rendering layer; defer until composition requirements justify a parser and language lifecycle. | It already solves streaming composition and prompt generation. Rebuilding those features later could cost more than adopting it early. Compare on real tasks before rejecting it permanently. |
| C. CopilotKit tool-driven UI | Reuse the pattern; do not adopt its provider/runtime for the initial slice. | Useful lifecycle and component registration support could justify an adapter if broader AG-UI interoperability becomes a product requirement. It is not a drop-in hook for the current WebSocket client. |
| D. A2UI / Open-JSON-UI | A2UI is a credible future interoperability route. No stable, current Open-JSON-UI adoption target was established from the supplied references. | Platform-independent catalogs are valuable if DeepTutor needs clients outside React. Version and lifecycle costs are harder to justify for the current first use case. |
| E. Native plus optional composition renderer | Preserve this as a later architecture direction, with one message journal and one action authority. | Supporting two formats too early doubles recovery and compatibility work. A potential hybrid does not mean installing both now. |

Detailed evidence and the proposed decision record are in [upstream comparison](research/generative-ui-2026-11-03/upstream-comparison.md) and [architecture proposal](research/generative-ui-2026-11-03/architecture-proposal.md).

## Key Decisions & Staging for Next Steps

These are recommendations for review, not owner-approved decisions.

- First prove one comparison component in Home and Little Aven, with local filtering or expansion, complete text, streaming preview, safe rejection, and refresh reconstruction. Do not add backend mutations in that slice.
- Keep a common UI part contract and registry. Each surface supplies its own authenticated context and permitted actions. Task Board updates, external subagent transcripts, and Partners have distinct existing lifecycles; support there requires adapters, not an assumption that every surface is already the same chat.
- Generate model-facing descriptions and schemas from the approved catalog. Do not advertise arbitrary HTML, arbitrary React props, raw Chart.js callbacks, external URLs, or the complete backend tool set.
- Resolve message projection, lesson-unit continuity, and action identity before implementation. Evaluate native versus OpenUI only if richer composition remains a concrete unmet need.
- Run the EGM Goldfish brainstorm after the owner confirms this anchored hypothesis. Then produce the formal design through the applicable EGM stage, review unresolved findings, and obtain explicit implementation authorization.

### Readiness checkpoint

The proposed hypothesis is: DeepTutor should provide agent-selected, approved learning components inside its existing conversations, beginning with a comparison that preserves lesson context and learner control. DeepTutor should continue to own execution, permissions, learning progression, and history, with no arbitrary frontend execution or parallel chat runtime.

The next EGM choice is **Review with Goldfishes** or **Clarify additional constraints or assumptions in chat**. The installed `egm-brainstorm` skill explicitly requires confirmation after the written hypothesis and before launching reviewers. No reviewers have been launched in this investigation.
