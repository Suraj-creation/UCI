# Companion interaction design and implementation approval

Date: 2026-11-12, Asia/Calcutta. Worktree: `DeepTutor-work`, branch `work`.

## Explicit owner response

The owner was presented with the written design, implementation plan and file inventory, together with this scope:

> Approve this design and six-task/47-file plan for your selected global launcher + workspace panel? It reuses existing chat/STT/TTS, keeps utility/settings handoff and one chat runtime, adds scoped voice-selection checks and explicit send/cancel outcomes, and includes six locales/tests/docs. It adds no automatic mic/send, provider, or responsibility execution. Coding would start after Slice 1's final review.

The owner selected:

> Approve design and plan for coding (Recommended)

This follows the [hosting choice](../research/2026-11-12/avatar-delivery-choice.md). It approves the exact artifacts below and authorizes their scoped C1–C6 implementation **after the existing Slice 1 final review**. The established subagent-driven, test-first task/review workflow continues without another execution-method choice.

## Exact approved bytes

| Artifact | Bytes | SHA256 |
| --- | ---: | --- |
| [Design](companion_interaction_design_2026-11-12.md) | 13,573 | `457a6ccad8ce3b779b835893f9a94ec5ac55082743e0fae4b4ff0a576260b1ea` |
| [Six-task plan](companion_interaction_plan_2026-11-12.md) | 69,003 | `a20469dcaaa07bca641fcd3b7ffb96c8ce335df717cdb1cb3686fe4a64f69cc5` |
| [47-file inventory](companion_interaction_file_inventory_2026-11-12.json) | 17,248 | `7fe42fdcfc098af35fe79d058dea0b5fc571239f56f45fab05b3f0f5823baf75` |

Their earlier candidate labels record their presentation-time status; this later explicit receipt supplies approval. Preserve these bytes. Necessary corrections or inventory amendments must be documented and reviewed without silently rewriting approved artifacts.

## Preserved boundaries

One existing workspace chat runtime; global supported-shell presence with explicit utility/settings handoff. Existing providers and native voice/chat transports; explicit recording, transcript review/send and manual playback. Scope/generation-bound cleanup, honest local versus remote cancellation outcomes, and the exact planned optional voice-selection checks. No duplicate chat provider, app-wide runtime lift, automatic microphone/send/speech, new provider account, external-action authority, background responsibility execution or production activation follows from this approval.

The canonical responsibility owner, deployment-wide SQLite/G boundary, current authorization, separate responsibility-v1 API, turn-v2 compatibility and all remaining AVEN requirements/gates retain their definitions. No stage, commit, push, merge, deployment, full specification/Step 5, U2/A–G or GF closure is authorized or claimed by this receipt. Actual voice-provider quality, billing, physical microphones and remote cancellation require their stated qualification evidence. Slice 1's unfinished finalization is not waived.
