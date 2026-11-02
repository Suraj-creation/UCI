# Conversational Explainer I2 implementation plan

> Agent execution: use test-driven implementation with independent backend-store,
> backend-application and client-retention tasks; integrate and review in this chat.

**Goal:** Prove retirement at the real admission boundary, then preserve and admit
the newest learner input without losing payload fidelity or accepting stale events.

**Architecture:** Extend the existing SQLite submission reservation and ordinary
turn runtime. An opt-in typed intent selects atomic guarded admission; an HTTP
settlement adapter reports evidence rather than interpreting abort as settlement.
The client retains complete immutable requests before clearing input and keeps a
single latest runnable slot with recoverable superseded records.

**Spec:** [Approved design, section 3 and I2](conversational_explainer_implementation_design_v1.md).
The owner's chat explicitly authorizes proof followed by implementation. The
attachment's design-only restriction is advisory and does not override that scope.

## Constraints

- No parallel conversation store, I3 checkpoint CAS, narration/TTS, voice input,
  Quiet/Interactive enablement, or change to existing exploration anchor identity.
- Preserve ordinary callers and unsupported-store behavior; capability negotiation
  is additive and false unless retirement, guarded admission and the admitted-effect
  transaction gate are supported.
- Keep I1's host disabled and portless. Preserve all earlier uncommitted work.
- Use temporary databases/fake engines, deterministic gates and no live providers.
- Run heavyweight checks serially; use one rendered-test worker on this machine.

## Tasks and gates

### 1. S-ADMIT at SQLite and runtime boundaries

Files: `deeptutor/services/session/{sqlite_store,protocol}.py`,
`deeptutor/app/service.py`, `deeptutor/services/session/turns/request_preparer.py`,
`tests/services/session/test_explainer_retirement.py`,
`tests/app/test_explainer_admission.py`.

- [x] Write failing deterministic tests around actual store/runtime operations.
- [x] Add optional `retire_submission(submission_id, retirement_id, session_id=None)`
  using one `BEGIN IMMEDIATE`, existing reservation FK and `superseded_by` fence.
- [x] Add `begin_explainer_turn(..., submission_id, preference_patch=None)`; validate
  binding/fence and commit admission plus preferences together; no patch on replay.
- [x] Make guarded preflight compute context without preference/dependency writes;
  defer task and reading links until successful admission while retaining the lease.
- [x] Fence admitted local dependency callbacks in a session writer transaction so
  lease loss cannot let an old native write overtake replacement admission.
- [x] Add `settle_submission(...)`: fence first, cancel admitted old work, then
  independently inspect terminal status and absence of the known turn's lease.
- [x] Run the proof matrix below; only then integrate client submission behavior.

### 2. Typed API and protocol boundary

Files: `core/turn_request.py`, `app/contracts.py`, `api/routers/{sessions,unified_ws}.py`,
`tests/api/test_explainer_sessions.py`, `tests/api/test_unified_ws_protocol.py`,
canonical schema exports and regenerated `web/contracts/`.

- [x] Test and add optional `explanation_intent` with experience/intent IDs and epoch;
  it requires a new-question submission ID and does not enable a learning mode.
- [x] Test and add `POST /api/sessions/submission-settlement` before dynamic routes,
  typed `waiting|settled|fenced_unadmitted` receipt and capability advertisement.
- [x] Emit a named retryable `active_turn_conflict` wire error, not parsed text.
- [x] Regenerate schemas/types using the existing Python exporter and JS generator.

### 3. Retention, settlement client and fenced follow-up delivery

Files: `web/features/chat/model/retained-input.ts`,
`web/features/chat/transport/SubmissionSettlementClient.ts`, existing
`failed-submissions.ts`, follow-up context/composers, and turn transports.

- [x] Test complete live retention and explicit persistent fidelity, quota failure,
  media-only input, immutable fields and omitted-versus-empty semantics.
- [x] Implement one latest slot, recoverable superseded records and same-ID uncertain
  retry; deliberately recovered superseded input gets a fresh ID.
- [x] Settle any dispatched obsolete input before sending current work; recheck
  current scope/intent after every await. Busy retry uses the same ID and bounded
  backoff (100/200/400/800/1000 ms; 15-second observation budget).
- [x] Add opt-in retained-send callbacks and acceptance receipts; clear only after
  retention. Keep card replies as stable-ID same-turn commands and refuse attached
  media instead of consuming it as an unsupported card reply.
- [x] Fence runner generation, expected submission/turn, cursor adoption and
  per-turn reduction so old CONTENT/ERROR/DONE cannot mutate newer ownership.

### 4. Verification, independent review and contracts

- [x] Run targeted Python admission/retirement/API and existing compatibility tests.
- [x] Run deterministic client retention/settlement/transport and rendered input tests.
- [x] Run typecheck, architecture, generated-contract, lint/localization checks.
- [x] Resolve independent code-review findings and update matching architecture docs.
- [x] Record exact proof evidence, commands, limitations and next-slice boundaries.

## S-ADMIT test matrix

| ID | Exact interleaving / expected evidence | Boundary |
| --- | --- | --- |
| A1 | Retire A before first reserve with unknown session; late A reserve/begin fails; C materializes the returned reservation. | Two SQLite instances + runtime |
| A2 | A owns a pre-begin lease but no committed turn; retirement returns fenced_unadmitted; C stays retained on named busy; same-ID retry succeeds after A releases. | Store + fake coordinator/runtime |
| A3 | Delay A before preference/task effects, retire A, finish C, then release A; C preferences/anchor/dependencies/task links remain intact and all A leases release. | Actual preparer + atomic begin |
| A4 | A naturally completes before cancellation; terminal plus lease-free returns settled even when cancel rejects an already-terminal turn. | Application + coordinator |
| A5 | Running/terminal-but-leased A returns waiting; cancellation/abort alone is insufficient. | Application + coordinator |
| A6 | Repeat same retirement succeeds; conflicting retirement/edit never follows and cancels a replacement; scope/session mismatch writes nothing. | Atomic SQLite + HTTP |
| A7 | Lose C's start receipt; retry unchanged immutable ID/payload yields one logical user row; conflicting content is rejected. | Actual reservation/runtime + transport |
| A8 | B/C arrive during settlement; B remains recoverable and only current C can run; old success/error/DONE and abort reentry cannot take C's authority. | Ledger + client + follow-up reducer |
| A9 | Media/first-answer images/context survive live retention and quota degradation is visible; no stripped silent replay; scope change blocks recovery. | Retention storage + input |
| A10 | Waiting ask_user reply keeps stable command identity/no new user row; attached media is explicitly refused or retained as a new question. | Composer/controller + existing reply API |
| A11 | Unsupported store advertises false and guarded start/settlement refuse without partial writes; ordinary chat remains available. | Application/API compatibility |

All rows start as **planned**, not passing evidence. Executed results belong in
the separate S-ADMIT proof/change report; no exactly-once model execution or
billing guarantee is claimed. Retained empty reservation cleanup remains a
documented residual risk because deleting it would delete its retirement fence.
