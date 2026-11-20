# Conversational Explainer: Goldfish dispatch

Date: 2026-10-31
Mode: BRAINSTORM
Repository: `C:/Users/Govin/Desktop/deeptutor/DeepTutor`
Branch: `explainer`
Source commit: `bcb8d7236da64d21aa65c1e60f6b303a1ec68913`
Authorization: user explicitly confirmed readiness for Goldfish review.

## Target and settled decisions

Read this target in full:

`C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/conversational_explainer_working_notes.md`

It contains the anchored hypothesis and confirmed product requirements. Review
the five unresolved risks below, not whether to build the agreed product.
Recommend a different technical approach when justified, without discarding
the agreed small batches, Continue button, mode behavior, existing Little Aven,
floating actions, or latest-input priority.

Original user documents, also read in full:

- `C:/Users/Govin/.codex/attachments/2ce92ae7-07ad-41b0-912e-167dd0a4df95/Pasted text.txt`
- `C:/Users/Govin/.codex/attachments/8f3823a4-56d2-4126-b7db-553b0f13388e/Pasted text.txt`

The newer batch clarification and the confirmed interruption rule in the target
resolve earlier ambiguity. Automatically teach the current rendered batch in
sequence; only Continue requests the next batch. Default-mode cap expansion is
textual; the new concise visual and richer spoken teaching is mode-specific.

## Authorized focus

1. Cancellation and stale-response races across Home chat, Little Aven, and
   floating explanations.
2. Preserving learner input when an existing thread is still generating.
3. A truthful return policy when exact explanation progress is unavailable.
4. Compatibility with autoplay preferences and existing voice infrastructure.
5. Verifiable end-to-end interruption behavior in Interactive Mode.

This is design exploration, not an audit of a finished implementation plan.
Identify concrete hazards, reuse opportunities, technical alternatives, necessary
decisions, and tests that would prove the mitigations. Do not flag missing
low-level implementation detail merely because this is a hypothesis.

## Synthesizer instructions

Read the synthesizer persona and integration guide:

- `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/agents/synthesizer.md`
- `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/docs/codex.md`

Conduct multi-lens brainstorm for feature concept at the target path. Mode:
`BRAINSTORM`. Reviewers: `egm-design`, `egm-codebase-details`, `egm-zoom-out`,
`egm-comprehension`, `egm-implementation-readiness`, `egm-structural`.

The environment has four active agent slots including the root and synthesizer.
Run two reviewers concurrently, then refill freed slots, until all six have
completed. All reviewer contexts must be fresh (`fork_turns: "none"`). Each is
independent: do not show earlier reviewers' findings to later reviewers. Do not
substitute a parent-written review for an actual completed child. Retry a failed
reviewer once; mark any repeat failure as not run.

Map personas using these verified absolute paths:

- `egm-design`: `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/agents/design_critic.md`
- `egm-codebase-details`: `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/agents/codebase_details.md`
- `egm-zoom-out`: `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/agents/zoom_out.md`
- `egm-comprehension`: `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/agents/comprehension.md`
- `egm-implementation-readiness`: `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/agents/implementation_readiness.md`
- `egm-structural`: `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/agents/structural.md`

Standards (all reviewers read the feature standard; the corresponding lens also
reads its own standard):

- All: `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/resources/document_standards/feature-spec-standard.md`
- Zoom-out: `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/resources/document_standards/zoom-out-standard.md`
- Readiness: `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/resources/document_standards/implementation-readiness-standard.md`

Pass absolute paths to this request, target, persona, assigned standards, and
selected source reading list. Do not pass chat history or private reasoning.
Reviewers must read their persona, target, source documents, and every assigned
standard before findings. In the report, list what they actually read and any
inaccessible or missing file. Inspect native child completions, not merely launch
status. Keep reviewers read-only, as their personas require.

## Explicit source reading list

All reviewers read repository instructions:

- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/AGENTS.md`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/AGENT.md`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/CODEX.md`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/README.md`

Select relevant implementation and contract files per lens; expand by searching
source when a dependency is needed. Existing-state statements require source
verification, not reliance on earlier briefs or this target's summary.

- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/context/QuizFollowupContext.tsx`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/quiz/QuizFollowupTabBody.tsx`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/SessionViewerPanel.tsx`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/SelectionLearningLayer.tsx`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/SelectionAnswerWindow.tsx`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/components/ChatWorkspace.tsx`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/messages/ChatMessageList.tsx`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/ChatComposer.tsx`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/hooks/useVoiceAutoplay.ts`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/hooks/useVoiceRecorder.ts`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/reading/use-read-aloud-speech.ts`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/lib/selection-tutor.ts`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/lib/turn-reconcile.ts`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/api/routers/voice.py`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/voice/base.py`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/turns/request_preparer.py`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/explorations.py`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/capabilities/lesson/loop.py`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/capabilities/lesson/summary.py`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/backend/capabilities-lesson.md`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/backend/services/session-turns.md`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/tests/e2e/lesson-journeys.audit.ts`
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/tests/e2e/turn-lifecycle.audit.ts`

Do not read `.env`, `data/`, credentials, user settings contents, conversation
history, or configured memory services. Do not run live provider calls, install
dependencies, alter runtime settings, or implement the feature. No browser
testing is required for this design review; identify missing end-to-end evidence
honestly. Do not fetch provider documentation unless a technical conclusion
requires it; if needed, use official primary sources and cite the exact page.

## Findings and deliverables

Each reviewer returns up to eight substantive findings, sorted by severity:
Blocker, Major, Nit. For each, include the focused risk, source path and line
evidence, an explicit verified-versus-inferred distinction, a mitigation or
technical alternative, and a falsifiable verification case. Scope blockers to
the affected slice; lack of live interruption does not block default textual
expansion. Do not assert a discovered bug from source alone if behavior depends
on uninspected transport or runtime conditions.

Reviewers return findings to the synthesizer; they do not write files. The
synthesizer saves the actual child results without rewriting the raw findings:

`C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/goldfish_raw/explainer-egm-<lens>.md`

The synthesizer writes a deduplicated risk report, retaining disagreements,
evidence limits, reviewer ids/statuses, and the read receipts:

`C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/goldfish_raw/explainer_brainstorm_synthesis.md`

Then write the new brief at:

`C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/concepts_brief.md`

Its required sections are Overview, Analysis, Goals vs. Non-Goals, Alternatives
Weighed, and Key Decisions & Staging for Next Steps. Keep it in plain English,
with settled product decisions clearly separated from recommendations needing
design resolution. Include the five-risk disposition, honest return-policy
recommendation, concrete acceptance gates, and useful links to actual source.
Status: reviewed brainstorm; not an approved implementation design. Do not invent
author identity, performance measurements, learning-outcome evidence, or passed
tests. The previous brief has already been archived byte-for-byte at
`C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/concepts_brief_slice2.md`.
Do not edit that archive, application code, or the existing design draft.

Return artifact paths, actual reviewer completion statuses and ids, severity
breakdown, the most consequential unresolved technical choices, and any failure
or verification limitation. Do not claim completion until all requested native
reviewer tasks have actually returned or been marked not run after retry.
