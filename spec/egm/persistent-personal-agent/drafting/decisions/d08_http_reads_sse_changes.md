# D08 follow-up: HTTP commands/reads with SSE changes

Date: 2026-11-07 (Asia/Calcutta). Branch: `work`. Context HEAD: `410c82902c9a7fd5cb5b8da32de0bae2af4b6d51`. Status: explicit owner-selected initial public transport profile; concrete interface drafting and qualification remain required.

## Exact owner choice

The owner answers the preceding public-transport gate with:

> **HTTP commands and reads, with [SSE changes](https://html.spec.whatwg.org/multipage/server-sent-events.html):** commands and inspection operate independently of the change subscription; requires snapshot/feed correlation and reconnect handling.

This selects Profile 1 of [the D08 client-facing transport gate](../interface_transport_gate_2026-11-07.md). The same message asks where the work stands and when implementation will begin. That progress question does not itself approve a new formal section, Step 5 or production implementation.

## Selected profile and retained boundary

Develop a separately versioned public responsibility interface with HTTP command submission and canonical snapshot/original-disposition reads, plus authenticated SSE change observation. Commands and inspection need not depend on a live change subscription. All use UCI's same trusted account/workspace/parent authority and qualified ledger-owner boundary; neither a request reply nor a feed event supplies independent execution authority.

The concrete contract must retain scoped command identity, original durable disposition, lost-reply recovery, snapshot/change correlation, restore-aware cursor/gap repair, current permissions/revocation, finite readers/buffers, exact-action binding and existing-client compatibility. HTTP error retry flags, an SSE event ID or browser reconnect cannot replace these application semantics. D07 canonical worker polling remains distinct.

Retain the dedicated bidirectional responsibility WebSocket alternative for explicit evidence-backed reconsideration if later requirements justify its correlation/reconnect/deployment obligations. It is not an automatic fallback. The existing turn WebSocket protocol and ordinary chat/learning/manual-task behavior remain unchanged.

This choice does not select private worker-to-owner transport, public adapter process/host, authentication or credential provider, actual issuing/clock/external-permission bridge, supervisor/confinement, schema/driver/executor, cross-store mechanism, numeric limits or native mobile parity. It does not install or activate SSE or create an endpoint. Required boundaries remain explicit before affected capability or implementation-ready claims.

## Current delivery stage and next work

The approved formal draft remains 175,817 bytes, SHA256 `f08a0721ae8e7e3b1c223dc4a778dd7d169caa635f584df6707b964f6aae80d2`. It contains approved logical architecture and bounded transaction/handoff contracts. This receipt records the selected public profile without appending another formal section.

The existing [readiness assessment](../implementation_readiness_2026-11-07.md#dependency-ordered-blocker-closure) still requires concrete design bindings, a coherent final specification, the unified file-complete Step 5 plan, EGM finalization/review and separate implementation authorization. Those gates are not already complete. Runtime tests need a specified design before coding; their passing results are not prerequisites that can be fabricated before code exists.

The first proposed coding slice remains authenticated canonical responsibility lifecycle end to end: acceptance/durable identity, guarded controls/revision, original command recovery, HTTP command/read path, user-visible status/SSE continuity, restart/deduplication and regression tests. It is a later implementation target, not a capability delivered by this receipt. Moving from the full-spec-first process to earlier bounded slice implementation would require an explicit workflow/scope decision and a reviewable slice plan; no such change is inferred here, and the complete AVEN requirements remain preserved.

All prior decisions/approvals/research/validations, the 81-row matrix and runtime/CAP/LOCAL-W/A-G/B-LR/GF statuses remain unchanged. [Current choice-record verification](../http_sse_choice_validation_2026-11-07.json) records preservation and current Git/document state. No application code, database operation, dependency/provider connection, activation, provisioning, deployment, staging or commit occurs.
