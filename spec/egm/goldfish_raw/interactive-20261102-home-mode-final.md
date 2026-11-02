# Mounted Home mode review: final raw return

Reviewer `/root/interactive_mode_review`; bounded follow-up to its isolated
source review. The complete final return follows. This is not the full EGM macro.

---

No remaining actionable defect found in this bounded fix review.

- Hidden Quiet/Interactive choices no longer suppress ordinary dictation: [ChatComposer.tsx:665](../../../web/components/chat/home/ChatComposer.tsx#L665) scopes `audioChoice` to `showLearningModes`, and both recorder guards use it.
- Capability changes cancel pending audio activation through [ChatWorkspace.tsx:1561](../../../web/features/chat/components/ChatWorkspace.tsx#L1561). Radio changes likewise call `quiet.exit` unconditionally.
- Preparation is fenced by activation identity and an abort controller; unmount cleanup revokes both at [useQuietFoundation.ts:278](../../../web/hooks/useQuietFoundation.ts#L278).
- The new regression cases cover hidden-choice dictation restoration, mode changes during authorization, and unmount during authorization.

**Read receipt:** Re-read the changed guards and handlers in `ChatComposer.tsx`, `ChatWorkspace.tsx`, and `useQuietFoundation.ts`, plus the corresponding cases in `composer-keyboard-admission.spec.tsx`, `ChatWorkspace.smoke.spec.tsx`, and `explainer-quiet-foundation.spec.tsx`. No tests or edits performed; the reported 55-test pass was not independently rerun. This verification establishes no physical S-VOICE qualification.
