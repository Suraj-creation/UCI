# Conversational Explainer v1: implementation-design review protocol

Date: 2026-10-31. Scope: design only.
Current branch and HEAD verified: `explainer`,
`bcb8d7236da64d21aa65c1e60f6b303a1ec68913`.

## Authorization and inputs

The user approved moving beyond the accepted concept and supplied this mission:

`C:/Users/Govin/.codex/attachments/82d9031c-77ca-4f92-a8d8-a486ac0097a8/Pasted text.txt`

Read that mission in full. It requires a separate versioned implementation design,
focused fresh-context reviews, falsifiable acceptance gates and an explicit
readiness decision. It expressly prohibits application implementation in this
phase and preserves `design_draft.md` and all historical reports.

Mandatory concept inputs (read in full):

- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/concepts_brief.md`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/conversational_explainer_owner_amendments.md`

The root also reads the prior working notes and historical synthesis. They are
not fresh verification and are not supplied as reviewer answers. Do not read
another new reviewer's findings before returning an independent conclusion.

## Native protocol

Use native `spawn_agent` with `fork_turns: "none"`. No parent conversation,
private reasoning or memory is supplied. Use these installed personas and
standards, reading each assigned file in full before findings:

- Ownership and voice: `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/agents/design_critic.md`
- Transport: `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/agents/codebase_details.md`
- Final readiness: `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/agents/implementation_readiness.md`
- All: `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/resources/document_standards/feature-spec-standard.md`
- Final readiness additionally: `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/resources/document_standards/implementation-readiness-standard.md`
- Integration: `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/docs/codex.md`

This is a focused design-readiness exercise using installed EGM personas, not a
claim that the entire `egm-review` macro or the previous six-lens brainstorm ran
again. The first three reviewers independently inspect source and advise on
concrete implementation contracts. A fourth fresh reviewer examines the produced
design for consequential omissions and unsafe races.

Reviewers remain read-only and return reports to the root, which saves their
actual final returns. Do not write files, run builds/application tests, import
the application, install dependencies, call providers, or access `.env`, `data/`,
credentials, stored conversations or memory. The local sandbox launcher currently
fails before process creation; narrowly scoped read-only shell calls may require
the host's normal escalation review. Do not treat a failed launch as a file read.

Read repository instructions:

- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/AGENTS.md`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/AGENT.md`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/CODEX.md`

Report actual full reads separately from targeted line reads/searches. Missing
required reads make a review incomplete. Cite source path and line for existing
behavior; distinguish static inference, tests merely inspected, proposed changes
and unknowns requiring a spike. No runtime success is implied.

## Three independent source questions

All paths below are relative to the verified repository root
`C:/Users/Govin/Desktop/deeptutor/DeepTutor`; resolve them to absolute paths in
the reviewer prompt. Search dependencies as necessary without broad repository
audits. Do not reopen the accepted product behavior.

### Ownership, lesson and exploration integration

Inspect `web/features/chat/components/ChatWorkspace.tsx`,
`web/components/chat/home/SessionViewerPanel.tsx`,
`web/components/chat/home/SelectionLearningLayer.tsx`,
`web/components/chat/home/SelectionAnswerWindow.tsx`,
`web/components/quiz/QuizFollowupTabBody.tsx`,
`web/lib/selection-tutor.ts`, `web/lib/lesson-units.ts`,
`deeptutor/capabilities/lesson/loop.py`,
`deeptutor/services/session/explorations.py`,
`web/.dependency-cruiser.cjs` and relevant lesson/selection tests and contracts.

Identify the smallest coordinator placement allowed by dependency boundaries;
the exact source/passage/answer and batch identities; trigger/readiness rules;
cap lookup reuse/failure policy; default textual expansion; floating promotion;
close/Back/Continue transitions; and concise generation versus unchanged ordinary
chat. Return a concrete proposed contract, exact Create/Modify paths, trade-offs
and no more than five substantive hazards with falsifiable tests.

### Conversation admission, persistence and restoration

Inspect `web/context/QuizFollowupContext.tsx`,
`web/components/quiz/FollowupChatComposer.tsx`,
`web/features/chat/transport/UnifiedTurnClient.ts`,
`web/features/chat/transport/TurnRuntimeClient.ts`,
`web/features/chat/model/protocol.ts`,
`deeptutor/app/service.py`, `deeptutor/app/contracts.py`,
`deeptutor/api/routers/unified_ws.py`, `deeptutor/api/routers/sessions.py`,
`deeptutor/services/session/turns/request_preparer.py`,
`deeptutor/services/session/protocol.py`,
`spec/backend/services/session-stores.md`, `spec/web/contracts.md`,
and relevant admission/reconnect/session tests.

Propose the exact retained-input and cancellation-to-admission protocol, covering
unknown turn/session identity, B-then-C, lost ACK/natural completion, turn-specific
reduction, store idempotency, attachments and ask_user. Identify the smallest
existing persistence seam for explicit learning mode and coarse progress, including
schema/API/flag compatibility and rollback. Give source-backed Create/Modify paths,
alternatives and no more than five consequential hazards/tests. Do not invent
store guarantees or treat a cancel ACK as lease release.

### Narration, playback, progress and Interactive feasibility

Inspect `web/features/chat/messages/ChatMessageList.tsx`,
`web/hooks/useVoiceAutoplay.ts`, `web/hooks/useVoiceRecorder.ts`,
`web/components/reading/use-read-aloud-speech.ts`,
`deeptutor/api/routers/voice.py`, `deeptutor/services/voice/__init__.py`,
`deeptutor/services/voice/base.py`, `deeptutor/services/voice/config.py`,
`spec/backend/services/voice.md`, `spec/backend/api-voice.md`,
and relevant playback/voice tests and deterministic E2E fixtures.

Choose the smallest defensible narration-completeness strategy and identify
concrete preparation/coverage receipts, playback ownership, pause/stop/retry,
concept progress, recap and restore behavior. Identify what hands-free input
requires beyond current dictation, propose a bounded no-provider-selection spike,
supported initial environments and explicitly proposed latency/pass-fail budgets.
Quiet Mode must remain independent. Return Create/Modify paths, alternatives and
no more than five consequential hazards/tests; do not claim the spike ran.

## Final readiness review

After the initial design is written, a fresh reviewer reads:

`C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/conversational_explainer_implementation_design_v1.md`

Audit implementation actionability, source-backed integration, acceptance-gate
coverage, admission races, narration completeness, recovery, compatibility,
feature flags and file/task inventories. Identify only consequential gaps that
would force an implementer to guess or violate the accepted concept. Check
source where needed. Treat future files marked Create as proposed, not missing
existing references. Assess the initial slice separately from Interactive release.

## Outputs and evidence

Keep reports concise: a concrete proposed contract plus at most five prioritized
hazards, source citations, tests and actual read receipts, about 1,200 words.
The root saves each final return at
`spec/egm/goldfish_raw/explainer-design-v1-<scope>.md` without rewriting findings.

The versioned design will cover all 15 requested package items, with an evidence
ledger, exact source/doc hashes, reviewer task identifiers/statuses, explicit
disagreement resolution and a falsifiable test/task matrix. Its readiness and
implementation authorization are separate decisions. No application code or
historical artifact changes are authorized in this phase.
