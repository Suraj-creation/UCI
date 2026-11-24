# Companion execution amendment 01 — native connection context

Date: 2026-11-12. This is a reviewed correctness amendment to the separately approved companion plan. The original design, six-task plan, 47-file inventory and owner approval receipt stay byte-identical. Companion coding still starts only after Slice 1's final review closes. This amendment grants no additional provider, execution or canonical responsibility authority.

Static preflight found that a new native WebSocket can authenticate a replacement shared cookie while the browser still associates a reviewed draft with its previous principal. An already accepted connection retains its installed identity. A browser-only write guard or a separate fresh auth request cannot bind the identity of a later upgrade. The existing native workspace check prevents execution in a conflicting workspace, but a fresh submission can already reserve a session before that late check.

The independent architecture preflight approved this bounded correction before code. Its source trace and future test criteria are retained in `.superpowers/sdd/companion_interaction_plan_2026-11-12/transport-scope-preflight-report.md`. Source owners include the native `/ws` authentication/install boundary, selected chat runner and transport, and `TurnApplicationService` reservation/request preparation. This is static design evidence; it claims no runtime qualification.

## Required C3 correction

Use optional `expected_principal` and `expected_workspace` equality preconditions on the existing `/ws` upgrade. Both absent preserves ordinary callers. Guarded connections require exactly one of each and one explicit `dt_workspace`, with a maximum of 256 characters per input. Empty canonical workspace represents General; empty principal, missing mates, repetition and invalid or oversized inputs deny. Native authentication and workspace installation independently choose actual identity and scope. Compare the expected values with the genuinely installed native user/mode and canonical workspace before accept or container/application access. They cannot select an actor, permission, model, scope or destination. Refuse generically and reset the installed user context on every successful-auth exit, including early denial and setup/accept failure.

For guarded starts, reject an explicitly conflicting payload workspace before `start_turn` can reserve any session/submission. Keep omitted/null/empty meanings and exact canonical General handling. The companion encodes its already-proved canonical target in the existing workspace field where required; a raw builtin General ID can still resolve through the native upgrade URL. No change to serialized turn-v2 artifacts or frames is required.

Pin the reviewed tuple to the runner and each socket generation. Reuse a matching guarded runner; atomically retire and replace a provably idle unbound runner or refuse an occupied one. Compare exact runner/socket generation, selected target and operation guard at the physical write. Retire stale callbacks/timers by identity. Retain one existing native chat runtime, existing ordinary queue behavior, no companion replay, and honest acknowledged versus unknown cancellation.

## Inventory and evidence

Add only these three existing modification paths to C3:

- `deeptutor/api/routers/unified_ws.py` — guarded upgrade, context cleanup and early start-scope refusal.
- `tests/api/test_unified_ws_workspace_binding.py` — native trust/write boundaries and existing omission/presence compatibility.
- `spec/backend/api-unified_ws.md` — own the optional upgrade contract and cleanup.

Effective inventory becomes 50 unique paths: 11 creates, 37 modifications and two regenerations. The original 47 rows remain frozen; controller supplemental metadata and task snapshots account for the three additions. Existing C3 client/adapter/test/spec paths and C6 fixture/browser paths cover the rest. No additional route, service, provider, command or acknowledgement is introduced.

Required later tests include real native matched/mismatched account and workspace upgrades; General aliases, single-user/native/learner behavior; absent/partial/repeated/oversized values; context reset; refusal before reservation; unbound/matching/occupied runner generations and physical frame counts; and actual Desktop Chrome/Pixel 7 traffic through the existing proxy with a mismatched upgrade and zero wrong-account effects. Original ordinary turn tests and both raw v2 contracts must remain compatible.

Ruling: implement this deny-only matched connection and early scope check as the minimal correction to C3's reviewed-context requirement. Cost: qualification applies to the coordinated amended backend/web pair; a backend that ignores the new query cannot qualify a mixed-version connection. Stale, unbound or mismatched connections may require explicit recovery or a safe idle replacement. No permission is inferred from opening a socket. Actual speech, billing, devices, production operation and all remaining AVEN gates retain their separate status.
