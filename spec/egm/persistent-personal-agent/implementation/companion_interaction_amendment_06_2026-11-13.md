# Companion implementation amendment 06 — owning contracts

Date: November 13, 2026. This records the reviewed A10 and A11 documentation corrections to the approved continuation. The original design, plan, 47-file inventory and owner approval remain unchanged. C4 has completed its independent specification and quality gate; these additions establish no new execution authority or runtime qualification.

## A10: selected-route readiness owner

C5 also modifies the existing [chat contract](../../../web/features-chat.md), which owns ChatStateAdapter context and ChatWorkspace. It appends the already-approved route-ready tuple, publisher instance cleanup and selected-route synchronization contract, with the shell/panel lifetime remaining in [app.md](../../../web/app.md). Preserve the entire current chat contract, including C3 recovery history and C4 playback delegation. C5 has 15 authorized paths, up from 14; this shared owner adds no global path. The cost is one dated contract addition and its cross-contract review.

## A11: controlled verification owners

C6 also modifies three existing contracts: [tooling](../../../web/tooling.md), [web tests](../../../web/tests.md) and [backend tests](../../../tests/backend-tests.md). Dated additions describe the implemented opt-in companion project selection, current-source private projection, native account/TAS fixture, deterministic model leaf and observed evidence. Preserve every prior byte and signed Slice 1 result, and retain the default responsibility-browser behavior. C6 has eight authorized paths, up from five. The cost is three dated owner additions; the documentation itself adds no application behavior.

The effective source inventory is **76 paths: 11 creates, 63 modifications and two regenerations**. The original execution manifest and all earlier amendment records remain preserved. Current before bytes and hashes are captured before release, including the C5 shared chat owner after the actual C4 gate. A source-only independent review confirmed these owners and the same-change contract requirement in AGENT.md.

C6 must still solve and qualify the existing runner's tracked-only/minimal source projection within its already-approved runner path. The actual full `npm run check`, including build and unchanged performance budgets, and the actual browser scenarios must use current source bytes with owned Next outputs. No subset is an equivalent passing result. This amendment approves no unsafe copy, relaxed budget, provider call, dependency change or production activation.

All earlier AVEN decisions, scope/authentication boundaries, responsibility and turn protocols, remaining requirements and approval gates remain in force. These documentation additions do not approve Step 5, responsibility execution or deployment.
