# Conversational Explainer — I6 implementation and validation

Date: 2026-11-01 (Asia/Calcutta). Branch: `explainer`. Scope: I6 only.
No commit, merge, push, deployment, runtime-setting write or feature activation.

References: [approved design](conversational_explainer_implementation_design_v1.md),
[I6 plan](conversational_explainer_i6_plan.md),
[I5 handoff](conversational_explainer_i5_implementation.md).

## Resulting behavior

The existing floating selection layer now begins a scoped activation through the
same tutor observer, coordinator, I2 retention/admission pump and I4 speech ports
used by Little Aven. The follow-up provider remains the only conversation/history
owner, and the existing arbiter remains the only media owner. Presentation choice
is local; no new field is sent in server turn requests or persisted checkpoints.

Floating/panel handoff emits VIEW_HANDOFF for the current exact target/revision.
It preserves the answer, job token, narration, audio instance/attempt, progress
and checkpoint. Promotion never sends another question, requests another narration,
synthesizes again, restarts playback, retires the active answer or returns Home.
Matching live passage/action presentation can also transfer back to floating;
a different action takes the existing replacement boundary. Stopped/failed work
requires a fresh explicit activation, without silently restoring audio authority.

Lookup, hydration, answer display and view controls carry separate ownership
checks. Duplicate delivery is coalesced. Source replacement, scope change and
unmount invalidate pending preparation; old callbacks cannot hydrate, send,
reveal, dismiss or promote a newer view. An ordinary floating activation cannot
control a later Quiet experience. Closing a background panel declares its origin
view and cannot cancel a floating owner. Promotion, dismissal and supersession
are distinct paths. Explicit dismissal and clarification completion use I3/I5
return and retirement behavior; only Continue requests another batch.

The selected passage remains separate from its containing unit and immutable
stored exploration anchor. Unit fields are supplied only when both DOM endpoints
belong to one validated authoritative rendered lu1 unit. Missing, provisional,
invalid or cross-unit metadata produces no guessed unit. Existing source/quote
normalization, thread keys, 500-character matching and depth limits are unchanged.
Quote-only/unverifiable narration fails safely while the committed answer remains
readable with a limitation. Unsupported preparation offers the existing text
tutor path. A retained uncertain request is not blindly resent by floating Retry.

Ordinary action requests keep their legacy path and behavior. New narration/input
ownership remains default-off behind the existing Quiet/Explainer capabilities.
Interactive, microphone behavior and production rollout were not activated.

## Source and contract inventory

- Presentation: `web/components/chat/home/SelectionLearningLayer.tsx`,
  `SelectionAnswerWindow.tsx`, `SessionViewerPanel.tsx`;
  `web/features/chat/components/ChatWorkspace.tsx`.
- Shared ports/ownership: `web/context/QuizFollowupContext.tsx`,
  `web/context/ExplanationContext.tsx`,
  `web/features/chat/controllers/LittleAvenExplanation.ts`,
  `web/features/chat/model/explanation.ts`.
- Source grounding: `web/lib/selection-tutor.ts`.
- Focused additions to existing tests: `web/tests/explainer-little-aven.spec.tsx`,
  `web/tests/selection-learning-layer.spec.tsx`; the existing
  `web/tests/explainer-quiet-pipeline.spec.tsx` now includes floating/handoff/return.
- Matching contracts: `spec/web/{features-chat,components-chat-home,context,lib-chat-session,tests}.md`.
- No backend, schema, generated contract, locale catalog or runtime configuration
  changes were needed in I6. No additional conversation or player store was added.

## Actual verification and review

| Check actually run | Result |
| --- | --- |
| Selected rendered integration/compatibility suites | **11 files / 80 passed** |
| Coordinator, retention, settlement and selection Node suites | **77 passed**, no failures/skips |
| Final targeted rerun after stale UI callback guards | **3 files / 17 passed**, overlapping the selected suites above |
| Frontend typecheck | Passed, including final post-guard run |
| Targeted frontend ESLint | **0 errors / 2 existing ChatWorkspace warnings**; final single-file rerun passed |
| Web dependency boundaries | Passed: **937 modules / 3,003 dependencies** |
| Generated contract check | Passed; no regeneration required |
| Localization parity/audit | Passed: **4,066/4,066** used keys in en/zh/de/pl; existing partial-locale notices remain |
| Historical preservation | All **89** preexisting EGM files byte-identical; branch and HEAD unchanged |
| Whitespace | Tracked diff and explicit touched/new-file checks passed |

The rendered command used `node ./node_modules/vitest/vitest.mjs run --maxWorkers=1`
with Little Aven, Quiet pipeline, selection layer, selection reattach/nested,
follow-up admission/input, checkpoint bridge, autoplay compatibility, recorder
exclusion and ChatWorkspace smoke suites. Node tests compiled through
`tsconfig.node-tests.json`, then ran only `explanation-coordinator`,
`retained-input`, `submission-settlement-client` and `selection-tutor`.
The existing typecheck, architecture, contracts and i18n scripts ran. ESLint
targeted the nine changed client files and three changed test files.

The extended Quiet journey uses the real mounted provider, bridge, coordinator,
turn clients, retention/admission, checkpoint CAS client, narration receipt
verification and playback arbiter with controlled WebSocket/HTTP/media adapters.
It teaches A, starts B, opens a contextual clarification, sends one guarded
canonical question, derives/synthesizes it, promotes the same playing audio,
then returns through recap/full B while preserving A. It asserts no new question,
narration, audio instance or checkpoint write on promotion, and no automatic next
batch. It also checks supported versus unverified/cross-unit source context.
The fixture's persisted identities and remote results are controlled data; this
is not a live backend/provider or acoustic test.

Focused fresh source review exposed valid-text hiding, wrong-action reuse,
inactive-window ownership over a later experience and stopped-view reuse issues.
The fixes preserve text, match action/source, fence experience/scope, and require
fresh activation after Stop/failure. Regressions cover those risks; final narrow
rereview reported no remaining high-confidence blockers in the default-off I6
scope. This was a focused implementation review, not a repeated full EGM design
review pipeline.

## Remaining limits and next slice

This establishes deterministic default-off I6 integration, not release acceptance.
No production build, browser fixture-stack journey, live provider/TTS call,
real audio/microphone/acoustic timing, teaching-quality sample or rollout ran.
Backend code was unchanged and backend tests were not rerun in I6; earlier backend
evidence is historical, not newly claimed. Existing quote-only or unverifiable
sources remain text-accessible without invented speech grounding. Restore does
not reconstruct floating windows, transient players or automatic speech.

I7 feasibility work is unblocked by this integration. Interactive integration and
release still require the separate passing S-VOICE environment evidence and later
release gates. I7 has not started. All work stays uncommitted on `explainer`, with
I1–I5 and historical EGM artifacts preserved.
