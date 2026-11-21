# Conversational Explainer — I5 implementation and validation

Date: 2026-11-01 (Asia/Calcutta). Branch: `explainer`.
Scope: approved roadmap I5, Little Aven integration. I6–I8 have not started.
No commit, merge, push, deployment, runtime-setting change or feature activation.

References: [approved design](conversational_explainer_implementation_design_v1.md),
[I5 plan](conversational_explainer_i5_plan.md),
[I4 handoff](conversational_explainer_i4_implementation.md).

## Resulting behavior

The gated cap path resolves real existing/absent/failed/unsupported lookup
outcomes, hydrates before deciding to generate, reuses completed or pending
answers and otherwise sends one server-owned `explain` action. Pending activation
coalesces. Nested lookup uses the immediate tutor parent. Unknown capabilities
and failed strict lookup never open a speculative child. The known legacy-off
manual path retains its passive timeout/failure fallback. Unsupported automatic
expansion preserves text access with a reason; failures expose Retry.

`LittleAvenExplanationBridge` and its controller adapt the existing follow-up
history, I2 retention/admission and I4 source/narration/player ports to the one
coordinator. Default expansion remains textual. Quiet questions retain their
complete immutable request before clearing, preserve superseded inputs and wait
for obsolete work to settle. Different passages cannot inherit each other's
child session. Unknown admission stays retained instead of being blindly resent.

Persisted pending turns are observed through the existing journal. Retirement
references use captured scope, exact turn/session and an authoritative submission
binding from that turn's user row/replay; a newer optimistic bubble cannot supply
the binding. Legacy jobs without one wait for matching terminal evidence.
Retirement snapshots its observations before awaiting and cannot acquire authority
over a newer cap's pending answer. Failed or unconfirmed drain blocks replacement.

Only a committed completed persisted answer can register narration. It rechecks
the child history, immutable source anchor, immediate parent, source revision,
current question and exact answer/turn/revision. Early displayed receipts may be
reconsidered after explicit activation readiness. Quote-only/unverifiable anchors
stay text-only; no anchor migration is introduced. Derived narration runs in the
answer's child session through the shared strict synthesis and playback path.
Clarification cannot complete a source Home concept.

Panel dismissal, Back, active-tab close and non-explanation destinations return
through the coordinator. Pause/failure remain respected, and return stays within
the current batch. Only explicit Continue can request another batch. Home input,
mode reselection, return narration and Continue await child retirement as well as
derived narration retirement. New child intents invalidate older pending Home
sends, including first Quiet startup while its policy lookup is still pending.
Scope changes fence delayed history and callbacks. Translation changes preserve
controller/ledger ownership; mount-only subscription and deferred disposal handle
React effect replay. Quiet composers keep ordinary microphone capture excluded.

Backend source isolation now rejects a recycled immediate source parent. SQLite
session detail includes `deleted_at`, making source/target/root deletion checks
effective. The nested regression verifies both completed-result retrieval and
new narration admission after deletion without canonical or reservation writes.

## Source inventory

- New client controller/bridge: `web/features/chat/controllers/LittleAvenExplanation.ts`,
  `web/features/chat/components/LittleAvenExplanationBridge.tsx`.
- Shared boundaries: `web/context/QuizFollowupContext.tsx`,
  `web/hooks/useQuietFoundation.ts`, `web/features/chat/components/ChatWorkspace.tsx`,
  `web/features/chat/model/retained-input.ts`,
  `web/features/chat/transport/SubmissionSettlementClient.ts`.
- Presentation: `web/components/chat/home/{SessionViewerPanel,LazySessionViewerPanel,StandaloneComposer,SelectionLearningLayer}.tsx`,
  `web/components/quiz/{QuizFollowupTabBody,FollowupChatComposer}.tsx`, and five
  strings in each strict `web/locales/{en,zh,de,pl}/app.json` catalog.
- Backend: `deeptutor/services/session/turns/narration.py`,
  `deeptutor/services/session/sqlite_store.py` (projection plus import spacing).
- Tests: new `web/tests/explainer-little-aven.spec.tsx`; focused additions to
  existing reattach, Quiet-foundation and settlement tests; typed lazy-viewer
  fixture update; one nested backend narration regression.
- Matching contracts: `spec/web/{features-chat,components-chat-home,components-quiz,context,hooks,tests}.md`
  and `spec/backend/services/{session-turns,session-stores}.md`.

## Actual verification and review

| Check actually run | Result |
| --- | --- |
| Backend narration/mode/scope and selected SQLite regressions | **50 passed** |
| Node coordinator, retention, settlement and selection suites | **77 passed**, no failures/skips |
| Selected rendered integration/compatibility regression | **13 files / 70 passed** |
| Final frontend typecheck | Passed |
| Targeted frontend ESLint | Passed: **0 errors / 2 existing ChatWorkspace warnings** |
| Targeted backend Ruff | Passed, using the installed `ruff` command |
| Backend architecture | Passed |
| Web dependency boundaries | Passed, **937 modules / 2,998 dependencies** |
| Generated contract check | Passed; no canonical schema change or regeneration needed |
| Localization parity/audit | Passed; **4,066/4,066** used keys in en/zh/de/pl; existing partial-locale notices remain |
| Historical preservation | All **87** EGM files present at I5 start remained byte-identical; same branch and HEAD |
| Whitespace | Tracked diff check passed; all five new I5 source/test/EGM files passed explicit whitespace checks |

Backend tests ran in a child `.venv/Scripts/python.exe` process with
`DEEPTUTOR_HOME` set to a fresh temporary directory before application imports.
The selection was `test_explainer_narration.py`, `test_learning_mode.py`,
`test_lesson_mode_scope.py` and the existing SQLite workspace-migration,
session-summary, private-context-metadata and recycled-resend regressions.
The same isolated child ran `scripts/check_architecture.py`.

Node tests compiled with `tsconfig.node-tests.json` and executed only
`explanation-coordinator`, `retained-input`, `submission-settlement-client` and
`selection-tutor`. Vitest ran with `--maxWorkers=1`: the new Little Aven suite,
Quiet foundation/pipeline, selection reattach/nested/learning layer, lazy viewer,
ordinary viewer, follow-up admission/input/writeback, recorder exclusion and
`chat/ChatWorkspace.smoke` suites. Existing suites supplied progress, whole
delivery, pause/failure return and compatibility coverage; no broad test matrix
was added. Full frontend typecheck, architecture, contracts and i18n scripts ran;
ESLint targeted the changed client and test paths.

Fresh focused backend/frontend source reviews exposed real source-deletion,
hydration, capability, retirement, observation-binding, scope and startup races.
Regressions reproduced the critical failures; fixes were rereviewed. The final
narrow frontend rereview reported no remaining high-confidence blockers within
default-off I5. These are source reviews, not a claim that the full EGM design
review pipeline or live product release evaluation was repeated.

## Remaining limits and next slice

I5 acceptance is limited to the deterministic default-off integration. I6 floating
ownership/handoff remains separate; an unsupported floating/quiz send during
Quiet preserves its draft and shows a reason. Quote-only or unverifiable sources
do not receive strict narration. Unknown dispatch/retirement requires explicit
recovery; lost authenticated scope cannot authorize a request under another user.

No production build, browser fixture-stack journey, live model/provider/TTS call,
real audio/microphone/acoustic timing, teaching-quality sample or production
rollout ran. Controlled adapters and receipts do not prove those properties.
Interactive remains separately disabled pending S-VOICE and its release criteria.

I6 implementation is unblocked. It must preserve
this ownership/retirement boundary while adding same-answer floating handoff.
Production activation remains gated by I8 evidence. This pass stops at I5 as
requested, retaining all work uncommitted on the existing branch.
