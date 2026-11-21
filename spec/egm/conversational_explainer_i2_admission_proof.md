# Conversational Explainer — S-ADMIT protocol proof

Date: 2026-10-31. Branch: `explainer`.

Scope: [approved design section 3 / I2](conversational_explainer_implementation_design_v1.md)
and [the bounded implementation plan](conversational_explainer_i2_plan.md).
The owner's chat authorizes the proof **followed by I2 implementation**. The
attached design-only instruction was advisory; its evidence and race criteria
were retained. Historical Goldfish reviews and the approved design are unchanged.

## Authority and state

Local retention, network submission, server admission, retirement, turn
termination, lease release and teaching delivery are separate facts.

The durable admission boundary is SQLite's turn/reservation transaction, entered
by `TurnApplicationService.start_turn` through the existing turn runtime. A socket
send is not admission. A matching guarded SESSION receipt binds the client to its
submission/session/turn; reconnect/reconciliation may recover that evidence.
Browser abort and cancellation ACK do not establish non-admission or settlement.

The opt-in `TurnRequest.explanation_intent` contains `experience_id`, `intent_id`
and positive `epoch`. It requires a stable `client_submission_id`, a persisted new
question and no regeneration. It selects guarded admission only; it enables no
mode, lesson shortening, audio or microphone. Ordinary requests omit it.

The existing `turn_submissions` table owns durable submission identity. Retirement
uses `superseded_by = 'retired:' + retirement_id` and reserves the missing session
FK within the same `BEGIN IMMEDIATE`; no second store or table is introduced.
Matching retirement is idempotent. Conflicting scope/session/retirement/edit is
rejected without following or cancelling a replacement. A marker that also names
a real replacement reservation is ambiguous and fails closed.

| Settlement disposition | Authoritative evidence | Permitted next action |
| --- | --- | --- |
| `fenced_unadmitted` | The submission is durably fenced and has no committed turn ID. A pre-begin lease may still exist. | Retire its local runner/outbox; recheck the newest slot and attempt ordinary guarded admission. Keep input on named retryable busy. |
| `waiting` | The obsolete submission is fenced but its admitted turn is not both terminal and lease-free. | Preserve current input; observe with the same retirement ID. Do not start replacement generation. |
| `settled` | The fenced admitted turn is terminal in the store and its known turn lease is absent. | Recheck scope/intent/latest ID, then attempt current admission. This does not admit the new input. |

`TurnApplicationService.settle_submission` observes terminal state and lease
absence even when cancellation rejects an already-completed turn. An unknown
HTTP result remains unknown; retries reuse the immutable retirement ID.

The client ledger has one latest runnable slot and recoverable superseded records:

```mermaid
stateDiagram-v2
    [*] --> retained: complete immutable local capture
    retained --> awaiting_settlement: older dispatched work exists
    awaiting_settlement --> submitting: matching retirement evidence
    retained --> submitting: no older dispatched work
    submitting --> admitted: matching authoritative receipt
    submitting --> unconfirmed: lost / ambiguous receipt
    submitting --> failed: conclusive failure
    retained --> superseded: newer input
    submitting --> superseded: newer input; retirement required
    unconfirmed --> submitting: reconcile first; same ID and payload
    superseded --> retained: explicit recovery with a fresh ID
```

Superseded recovery is a new operation. Uncertain retry is the same operation.
A same-turn `ask_user` reply remains a stable-ID `submit_user_reply`, creates no
new user row and does not retire its waiting parent. A new interruption question
uses `start_turn` even while a card waits. The reply wire type has no attachments;
attached card media is refused with the draft intact rather than discarded.

## Persistence and scope

`retained-input.ts` copies and freezes the complete outgoing JSON DTO, preserving
attachments/base64/URLs, first-answer images, references, language/model/persona,
configuration and absent-versus-empty wire semantics. It rejects unsupported
ephemeral/invalid payloads rather than pretending their resources can be released.

The existing failed-submission storage remains the durable recovery mechanism.
`storeFailedSubmissionDetailed` exposes independent local/session `full|text|none`
fidelity while retaining the old string-or-null API. The full live capture remains
available when quota forces text-only or no durable storage. Text-only recovery
requires review and cannot silently become a runnable stripped request. Full
recovery is paused until explicit retry. This is not a promise of survival after
a crash when no full persistent copy exists.

Retention and HTTP requests pin both resolved principal and content workspace.
Every awaited settlement/reconciliation/start result rechecks scope, intent and
generation. A retained payload is not rebuilt from current UI preferences for an
uncertain retry. Known session/turn bindings must not be silently migrated by a
contradictory receipt. Account/workspace changes block automatic replay.

An explicitly matching failed/cancelled prior-turn proof may authorize another
attempt with the same immutable submission and pinned session. If that attempt's
SESSION is lost, its fresh retirement receipt may bind the new turn once; this
permission is consumed and does not permit arbitrary later binding changes.

## Pre-admission and dependency fences

The baseline S-ADMIT test reproduced a real preflight bug: while A was paused at
lease acquisition, its task link already existed. A tombstone stopping only the
LLM would therefore be insufficient.

Guarded preparation now computes preferences, source/anchor and resource
dependencies without applying them. `begin_explainer_turn` validates reservation,
scope, binding and retirement in one transaction and applies the allowed patch
only on fresh admission. Rejection and replay apply no patch. The application
skips its former post-runtime writers for this guarded flow. Task and Reading
links are deferred until fresh admission; guarded legacy Watching migration is
explicitly refused before its mutating preflight.

Startup holds and renews the existing coordinator lease through admitted local
effects, drains an already-running local write before cancellation teardown, and
releases ownership on failed/replayed/cancelled startup. A fresh ownership check
is required before execution handoff; no session-lease query is invented.

Independent review reproduced a second real failure: expire A's lease while its
native task-link thread is paused, settle A, finish C, then release A. A could
overwrite C's links despite never executing its engine. Renewal alone is not a
durable write fence. The bounded resolution is a session SQLite transaction gate
over the admitted dependency callbacks, validating the submission/turn/owner/token
before either local write. Retirement and new admission must wait for that gate
even if coordinator ownership disappears. The callback path uses only separate
TaskBoard/Reading stores and must not recursively access the session store.

This gate prioritizes safety over unconditional liveness: a blocked admitted
dependency writer can delay retirement/replacement. Separate-store writes are not
claimed to roll back if a later callback fails. The relevant guarantee is that
an older callback cannot land after newer admission and overwrite its context.

The final S-ADMIT/store/compatibility run passed **63 tests**, including both the
actual expiry-during-callback overwrite and the callback-completion expiry edge.
An independent source reread closed that P1. The complete executed client/API/UI
evidence is in the implementation report linked below.

## Deterministic test matrix

Evidence owners: [store cases](../../tests/services/session/test_explainer_retirement.py),
[application/runtime cases](../../tests/app/test_explainer_admission.py),
[HTTP cases](../../tests/api/test_explainer_sessions.py),
[client ledger](../../web/tests/retained-input.test.ts),
[client settlement/pump](../../web/tests/submission-settlement-client.test.ts),
and [follow-up delivery](../../web/tests/explainer-followup-admission.spec.tsx).

| ID | Adversarial ordering / required assertion | Implemented observation point |
| --- | --- | --- |
| A1 | Retire unknown A before first reserve; late A rejects and C materializes the same scoped reservation. | `test_explainer_retirement.py::test_unknown_first_submission_retirement_reserves_only_one_empty_session`; `test_explainer_admission.py::test_unknown_start_is_fenced_and_current_input_materializes_same_session` |
| A2 | A owns a rowless pre-begin lease; retirement never claims lease release; C is busy until A rejects/releases, then same-ID C succeeds. | `test_rowless_old_lease_is_fenced_but_new_input_gets_named_busy_until_released` |
| A3 | Pause A before admission, retire A, finish C, release A; C prefs/anchor/dependencies/tasks survive and A never executes. | `test_retired_preflight_cannot_overwrite_current_anchor_preferences_or_tasks` |
| A4 | A naturally finishes before cancellation; terminal plus no lease is settled. | `test_natural_completion_settles_even_when_cancel_is_rejected` |
| A5 | Terminal A still owns its title-tail lease; return waiting until teardown. | `test_terminal_row_with_live_lease_is_waiting_until_teardown` |
| A6 | Repeat/conflicting retirement, edit-marker collision, different session/workspace; no speculative tombstone or replacement cancellation. | Store retirement/conflict/scope tests and HTTP validation tests |
| A7 | Lost ACK / stale preliminary lookup / completed replay / conflicting payload; one logical user row, no replay patch or dependency write. | New replay tests plus existing lost-ACK and application-service tests |
| A8 | B/C during delayed settlement; reverse result/error/DONE and old close/abort; only current C owns focus/busy/runner. | Ledger, admission-pump, runtime-client and follow-up-admission tests |
| A9 | Media-only input, first-answer images, storage quota and recovery; whole payload/fidelity, no stripped auto-send or cross-scope replay. | `retained-input.test.ts`, `explainer-input.spec.tsx`, `explainer-followup-input.spec.tsx` |
| A10 | Waiting card text reuses uncertain command ID; media refuses or explicit interruption becomes a new question. | Pump card tests, wrapper input tests and `explainer-followup-admission.spec.tsx` |
| A11 | Missing optional store/coordinator operations reject before writes; ordinary calls still work. | Guard/capability tests and existing admission/multiworker compatibility suites |
| A12 | Lose lease during an already-running dependency callback, then request replacement; C must not be admitted before A's fenced effect drains, and A must not execute after ownership loss. | `test_lost_lease_during_task_link_cannot_overwrite_newer_admitted_links`; `test_lease_expiring_at_local_write_completion_cannot_launch_execution` |

Executed results and any still-open review findings are recorded in the
[I2 implementation/change report](conversational_explainer_i2_implementation.md).
The matrix is not a substitute for those runtime results.

## Safety, liveness and readiness

Safety requires matching immutable submission/run/turn identities, retirement
before replacement, atomic admission preferences, fenced dependency effects,
recoverable latest input and generation-aware foreground reduction. Each maps to
the matrix above. Busy observations use the named `active_turn_conflict`, not
message parsing; backoff is 100/200/400/800/1000 ms within a 15-second observation
budget, followed by retained explicit Retry. A timer alone is not sufficient for
a tight microtask loop; ambiguous port outcomes must stop or yield within bounds.

Liveness depends on available storage/network/coordinator and completion of local
dependency writes. A failed or conclusively retired operation releases local
busy ownership; ambiguous delivery is reconciled before same-ID resend. No
exactly-once model execution, provider billing or physical audible cutoff is
established here.

The protocol is ready for bounded I2 implementation only after A1–A12 and all
critical review findings pass. It does not authorize I3 persistence/CAS or full
return behavior, I4 narration/TTS, I5/I6 experience integration, I7 microphones or
I8 rollout. Empty reserved sessions must not be deleted while their tombstones
are needed; bounded cleanup remains an explicit residual risk.

**Final readiness:** the gate passed and I2 was implemented. Backend and client
review findings are resolved; final verification is **63 backend proof/compatibility,
29 API/export, 1,433 Node and 150 targeted rendered tests passed**, with the static
checks and limits recorded in the linked implementation report.
