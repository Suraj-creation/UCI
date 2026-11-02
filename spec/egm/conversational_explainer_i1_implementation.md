# Conversational Explainer — I1 ownership foundation

Date: 2026-10-31. Branch: `explainer`.

Scope: the owner-approved **I1** row of
[implementation design v1](conversational_explainer_implementation_design_v1.md).
The approved design and its historical Goldfish reviews are preserved.

## Implemented

- `web/features/chat/model/explanation.ts`: pure immutable state, typed events
  and effects, synchronous effect subscription, intent/job/target/attempt fencing,
  renderer readiness, retained-envelope sequence guards, conservative delivery
  states and explicit Continue boundary.
- `web/context/ExplanationContext.tsx`: a stable coordinator context and optional
  snapshot subscription through `useSyncExternalStore`.
- `web/features/chat/components/ExplanationBridge.tsx`: injected typed ports,
  synchronous cancellation, abort signals, token-stamped completion callbacks,
  reentrancy guards and disposal of only the subscription's own current work.
- `web/features/chat/components/ChatWorkspace.tsx`: one lazily created
  coordinator; provider immediately inside the existing `QuizFollowupProvider`;
  bridge beside the follow-up bridge over the shared Home/panel/floating subtree.
- Deterministic pure-model and rendered bridge tests, plus matching web contracts.

The host uses the default-disabled coordinator and supplies **no real ports**.
No new flag/configuration, UI mode, microphone, audio/provider call, transport
message, persistence operation or backend behavior is activated.

## Review resolutions

The independent I1 code review found and verified fixes for:

1. Cancelling a live controller collection could abort a job installed by an
   abort callback. Controllers are now detached before cancellation.
2. A stop callback could install new playback and then have its ownership marker
   overwritten by the older stop. Ownership is cleared before external callbacks.
3. Bridge replacement could leave aborted work marked busy and prevent Resume.
   A job-fenced cancellation now revokes only owned current work.
4. An old cleanup error could be stamped with a newer intent's identity. Disposal
   contains that error without adopting or invalidating newer ownership.
5. Explicit Continue was blocked during narration/playback. It now supersedes
   current batch work while repeated pending Continue is ignored.

Each defect received a deterministic regression test. Final review reported no
unresolved critical or important findings. The reviewer made no file/Git changes.

## Verification

- Full Node runner: **1,390 passed**, including all **15 coordinator tests**.
- Final rendered regression run: **5 files / 34 tests passed** with one worker:
  bridge (**12 tests**), Home smoke, selection-learning, read-aloud and trace-math.
  Bridge/media receipts remain simulated; all **27 new I1 tests** passed.
- Generated contracts and dependency checks passed; no layering violations.
- Final repository-wide typecheck and lint passed. Lint reported **0 errors / 51
  warnings**, all outside the new I1 files; the two ChatWorkspace warnings are on
  unchanged image/alt markup. Localization parity/audit passed with existing notices.

Commands ran from `web/`:

```text
npm run contracts:check
npm run architecture:check
npm run typecheck
npm run test:node
npm run lint
npm run i18n:check
node ./node_modules/vitest/vitest.mjs run --maxWorkers=1 tests/explanation-bridge.spec.tsx tests/chat/ChatWorkspace.smoke.spec.tsx tests/chat-read-aloud-playback.spec.tsx tests/selection-learning-layer.spec.tsx tests/learner-card-math.spec.tsx
```

The initial broad frontend run overlapped the final cleanup refinement and was
stopped before completion. It observed the pre-fix regression and a trace-math
timeout; the trace-math file passed in isolation. It is not counted as a passing
`check:fast` run.

A final-code full rendered sweep with four workers was also stopped after
widespread timeouts across unrelated surfaces. Measured free physical RAM was
about **300 MB** on an 8 GB machine. The final type/lint checks and affected
rendered tests were then run serially and passed. **The entire rendered suite
has not been established green**; no production build or real-media E2E gate is
claimed by this slice.

## Remaining design work

I1 provides local ownership boundaries, not an end-to-end learning feature.
Durable retention and settlement/admission (I2), checkpoint CAS and complete return
policy (I3), grounded derived narration and strict TTS/playback (I4), Little Aven
and floating integration (I5/I6), Interactive voice feasibility (I7), and rollout
gates (I8) remain unimplemented. Real audible cutoff, autoplay compatibility and
Interactive interruption behavior still require their later integration tests.

Next design task: **I2**, beginning with the bounded **S-ADMIT** protocol proof.
