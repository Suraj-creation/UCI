# Conversational Explainer — I3 implementation plan

Date: 2026-10-31. Branch: `explainer`. Owner authorization: I3 only.

The [approved design](conversational_explainer_implementation_design_v1.md),
[I1 report](conversational_explainer_i1_implementation.md),
[I2 report](conversational_explainer_i2_implementation.md) and admission proof
define the existing ownership and persistence boundaries. SQLite session
preferences remain authoritative; the page coordinator remains the single local
teaching authority. I2 supplies no checkpoint interface yet.

1. Add a bounded, versioned `learning_experience` DTO and optional store CAS.
   Acquire `BEGIN IMMEDIATE` before every preference read/modify/write, preserve
   the protected namespace against ordinary, migration and import writers, and
   prove real two-instance concurrency with deterministic tests. Expose the
   scoped PATCH and additive capability; regenerate canonical contracts.
2. Extend the pure coordinator with ordered verified Home units, coarse delivery
   progress and first-unfinished return. Recap cannot complete missing teaching.
   Explicit pause/stop, failures, conflicts and restoration suppress automatic
   return. Continue alone requests another batch.
3. Add a scoped serialized checkpoint client and an injected persistence bridge.
   Recheck experience/intent/epoch and scope after awaits. A write failure keeps
   live state without claiming it was saved; conflicts pause instead of merging
   stale completion. Restoration requires verified current sources and stays
   paused. Component replacement cannot grant old callbacks new authority.
4. Run targeted database/API, model and rendered bridge regressions; inspect
   compatibility and dependency boundaries, then obtain independent review and
   record exact final evidence in a new I3 report.

Checkpoint outer keys use the design's snake case; nested batch/target/narration
identities reuse I1 camel-case types. The server owns increasing revision. The
explicit `default` mode records exit through CAS rather than deleting state.
Maximum 128 ordered current-batch units and 64 KiB JSON. No audio, microphone,
playing flag, cursor, raw content or comprehension claim is persisted.

I4 is required for production whole narration receipts. I3 uses I1's simulated
delivery boundary in deterministic tests and does not implement or fabricate
those receipts. Missing verifiable receipt evidence on reload invalidates
completion conservatively. The production workspace remains default-disabled
and portless. I4–I8, rollout and provider/media calls remain outside this task.
