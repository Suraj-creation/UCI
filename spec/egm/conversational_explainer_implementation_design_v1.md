# Conversational Explainer — implementation design v1

Author: Codex, from the accepted owner requirements and focused EGM source reviews.
Date: 2026-10-31 (Asia/Calcutta). Status: Proposed; four focused reviews completed, with documented post-review design revisions.
Decision: **Conditionally ready for incremental implementation; not release-ready.**

## Overview

Implement one explanation coordinator over the existing lesson, exploration,
turn and voice systems. This document specifies engineering contracts rather
than repeat the [accepted concept](concepts_brief.md). The
[owner amendments](research/conversational_explainer_owner_amendments.md),
including automatic panel-close return with a grounded recap, control over
earlier review recommendations. The
[new mission](<C:/Users/Govin/.codex/attachments/82d9031c-77ca-4f92-a8d8-a486ac0097a8/Pasted text.txt>)
authorizes this separate design package and explicitly excludes application
implementation during this phase. Historical `design_draft_slice1.md` is unchanged.

Confidence is high in the inspected integration points and medium in the
unimplemented end-to-end contracts. Start with the ownership foundation and the
bounded admission/narration experiments specified below. Quiet implementation
must not be declared unconditionally ready until derived narration proves
accounting, cancellation, replay and zero canonical transcript writes.
Hands-free Interactive release has a separate live-media gate.

### Repository baseline and evidence

Branch and HEAD were freshly verified as `explainer` and
`bcb8d7236da64d21aa65c1e60f6b303a1ec68913`. Five tracked specification changes and
the earlier untracked artifacts were already present. They are not reset,
committed or attributed to this phase. The
[source ledger](research/conversational_explainer_design_v1_sources.md) records
59 initial working-file hashes, input precedence, instructions and evidence
limits. Additional cited dependencies are verified in the final validation.

Use the following evidence labels throughout:

- **Source fact:** inspected declaration/control flow at the cited location.
- **Inference:** a consequence requiring tests, not a demonstrated current bug.
- **Inspected test:** an existing assertion, not a test passed in this phase.
- **Proposed:** all new contracts, files, budgets and implementation behavior.
- **Spike:** a bounded future experiment; none was executed in this phase.

## The Problem

Current cap opening can wait for input; follow-up sends reject a busy thread;
reply audio owns only one button's work. Extending these independently would
leave ownership gaps between lookup, generation, admission and playback.
Fresh source also establishes two less obvious constraints:

1. [Cancellation acceptance](../../deeptutor/api/routers/unified_ws.py:288) is
   separate from [terminal state and lease release](../../deeptutor/app/service.py:395).
   The preparer [acquires a lease before inserting the turn](../../deeptutor/services/session/turns/request_preparer.py:822).
   An obsolete first submission can therefore lack an observable turn ID.
2. [Normal success](../../deeptutor/services/session/turns/executor.py:1204) and
   [cancellation](../../deeptutor/services/session/turns/executor.py:1374) can
   write assistant rows even without user-message persistence. Rich narration
   cannot be implemented safely by sending an ordinary hidden chat question.

## Goals

- Specify one active explanation, immediate local input retention, safe
  replacement admission and rejection of every stale foreground effect.
- Make a complete Quiet journey actionable: concise rendered batch, richer
  teaching, contextual cap/follow-up, supported return and explicit Continue.
- Establish truthful narration coverage and coarse progress using existing
  persistence, with unchanged ordinary chat and legacy lessons.
- Define separate implementation, evaluation and release gates; expose
  consequential unknowns with owners and bounded resolution methods.

## Non-Goals

No new conversation database, autonomous agent framework, mode-specific tutor,
frontend lesson splitter, sentence-level resume requirement or learning-mastery
claim. No application code, live provider call or runtime test in this phase.
V1 proposes SQLite-backed support for the new admission/checkpoint guarantees;
ordinary behavior on other stores remains available under its existing rules.

## Open Questions

| ID | Consequential issue | Owner and resolution | What it blocks |
| --- | --- | --- | --- |
| S-ADMIT | Prove retirement across unknown session/turn, pre-begin lease, natural completion and reconnect. | Backend implementer; one engineer-day deterministic SQLite/fake-coordinator experiment using section 3's exact protocol. | Enabling replacement submission; not the pure ownership reducer. |
| S-NARRATE | Prove derived generation does not mutate transcript/preferences/branches and retains usage, finish metadata and durable replay. | Backend/LLM implementer; one engineer-day fake-LLM integration experiment in section 4. | Unconditional readiness of Quiet narration. |
| S-VOICE | Establish hands-free onset, decoding, echo behavior and measured audible cutoff with the configured providers. | Voice implementer; two engineer-day live spike, section 8. | Interactive release only. |
| D-APPROVAL | Accept or revise this proposed engineering design and the first implementation task. | Owner, after reviewing this concrete package. | Production implementation authorization; concept approval alone is not design approval. |

These are bounded gates, not unnamed choices delegated to an implementer. If a
spike fails, record the failure and revise the relevant contract; do not silently
substitute push-to-record, ordinary chat narration or guessed resumption.

## Critical User Journeys

| Journey | Given / When | Required result |
| --- | --- | --- |
| Default cap | Verified persisted concept; no audio mode; learner clicks cap. | Reuse its existing exploration, show deeper textual expansion automatically, retain input and ordinary Home presentation. |
| Quiet batch | Learner selects Quiet and starts the existing lesson action. | Concise current batch renders; only displayed settled units are taught in order; no microphone request; Continue alone obtains another batch. |
| Newest question | A is generating or speaking; B then C are submitted. | Stop old speech immediately; retain B/C; C is next runnable; B is recoverably superseded; older events cannot clear, speak over or advance C. |
| Explore and return | A finished, B interrupted by a cap/follow-up; learner closes Little Aven. | Resume the current Home batch at unfinished B, with a brief recap if uncertain; respect pause/failure; preserve A and require Continue for another batch. |
| Same-answer handoff | A floating answer is speaking; learner promotes it to Little Aven. | Same history, answer, task and audio instance; no restart or Home return. |
| Restore/failure | Reload or fail TTS after concise text exists. | Restore context silently; preserve text/input; report incomplete audio and allow retry/text recovery without false completion. |
| Interactive | Candidate environment passes S-VOICE; learner speaks during teaching. | Measured cutoff, correctly anchored capture/transcript, concise answer and richer speech, repeated interruption and supported return. |

## Technical Plan (Architecture)

### 1. Component ownership and dependency boundaries

```mermaid
flowchart TD
  UI[Home / Little Aven / floating views] --> Bridge[ExplanationBridge: typed ports]
  Bridge --> Model[Pure explanation coordinator]
  Model --> Inputs[Retained input + settlement adapter]
  Inputs --> App[Existing TurnApplicationService / scoped store / leases]
  App --> Visible[Existing lesson and tutor generation]
  Visible --> Ready[Persisted result + renderer-ready receipt]
  Ready --> Model
  Model --> Narration[Admitted derived narration operation]
  Narration --> Journal[Existing durable turn journal]
  Journal --> StrictTTS[Strict preparation + configured TTS]
  StrictTTS --> Player[Extracted shared playback arbiter]
  Player --> Coverage[Matching playback coverage]
  Coverage --> Model
  Continue[Existing Continue action] --> App
```

Create a pure model at `web/features/chat/model/explanation.ts`; instantiate it
once in `ChatWorkspace`. Mount `ExplanationContext` immediately inside the
existing `QuizFollowupProvider` at
[the actual shared subtree](../../web/features/chat/components/ChatWorkspace.tsx:2498).
`ExplanationBridge`, beside the current follow-up bridge, registers ports for
retention/admission, renderer readiness, navigation, narration and playback.

The context imports React and the pure model. The bridge may import both
contexts; `QuizFollowupContext` exposes optional callback/observer setters and
does not import the new context or bridge. The pure model imports no UI,
context or transport. This obeys
[the frontend dependency rules](../../web/.dependency-cruiser.cjs:21) and avoids
context/feature cycles. Extract existing player operations into
`web/lib/speech-playback.ts`; the new hook adapts them, rather than create a
competing audio engine. Scope is one active learning controller per mounted
workspace; cross-device audio arbitration is not claimed.

The bridge enables new question-retention, concise-generation and automatic
speech behavior only for an explicitly active audio experience. Ordinary Home
and legacy free-text tutor behavior retain their existing paths. The separately
gated default cap upgrade adds only its intended automatic textual expansion.

#### I1 event and effect boundary

The pure model exposes `dispatch(event)`, `getSnapshot()` and `subscribe(listener)`.
Dispatch returns effect descriptors; it does not directly call UI, transport,
storage or providers. Every asynchronous effect carries the immutable intent,
target revision and run/attempt identity that its result must match.

| Event family | Required payload / permitted effects |
| --- | --- |
| `START_AUDIO`, `RESTORE` | Experience/mode and supported checkpoint; restore sets run authorization false. |
| `RENDER_READY` | Persisted batch/answer, successful turn and exact displayed units/revision. May request narration only for a current authorized target. |
| `SELECT_TARGET`, `INPUT_RETAINED` | Explicit target or complete retained envelope; increment intent first, then emit stop/abort and preparation/retirement effects. |
| `ADMISSION_RESULT`, `ANSWER_READY`, `NARRATION_READY` | Matching submission/run/turn/target identities and typed outcome; only matching current work can change foreground state. |
| `PLAYBACK_STARTED`, `PLAYBACK_ENDED`, `PLAYBACK_FAILED` | Matching narration/attempt and coverage receipt; error/stop never implies completion. |
| `VIEW_HANDOFF`, `RETURN_HOME` | Same target/view change, or explicit return destination; promotion does not create a new teaching intent. |
| `PAUSE`, `STOP`, `RESUME`, `POLICY_CHANGED` | Explicit control or fresh policy; revoke/stop invalidates attempts; resume requires valid source and authorization. |
| `CONTINUE_REQUESTED` | Current Home batch plus explicit learner action; the only event allowed to emit `REQUEST_BATCH`. |

Injected ports implement preparation/hydration, retained-input acceptance,
submission settlement/admission, derived narration, strict synthesis, arbiter
commands, checkpoint CAS and navigation. They return typed receipts/events to
the model. I1 tests use fake ports and establish these boundaries with all new
feature flags off; later slices implement the real ports.

### 2. Minimal identity and state contracts

All structures below are proposed, versioned values, not current APIs.

| Value | Required fields / invariant |
| --- | --- |
| Experience | `v=1`, random `experience_id`, authenticated owner/workspace scope, root Home session, mode `quiet` or `interactive`, run authorization and checkpoint revision. Draft-to-server binding preserves the experience ID. |
| Batch | Root session, persisted assistant message and originating turn IDs, exact stored-content SHA-256, authoritative unit contract and displayed ordered unit IDs; exclude `next`. |
| Target | Kind `home_unit` or `exploration_answer`, exact source session/message/unit and revision; optional selected passage separate from its parent concept; exploration session and latest answer/turn/revision when applicable. |
| Intent | Monotonic page-local epoch plus random intent ID, experience ID and target revision. Every new input/target increments it before any asynchronous preparation. |
| Narration | Derived turn/submission IDs, target revision, delivery role `full`, `recap` or `clarification`, language, model binding and prompt version, complete script digest, preparation version/receipt and audio digest. Cache keys include authenticated scope. |
| Retained submission | Stable UUID `client_submission_id`, local sequence, original scope, target/intent, complete immutable outgoing payload, fidelity and kind `new_question` or `ask_user_reply`. |
| Playback | One of `pending`, `playing`, `paused`, `stopped`, `completed`, `failed`; narration revision and attempt ID. Stop/failure never implies completion. |
| Progress | Per current-batch unit: `not_started`, `started`, `completed` or `uncertain`; exact content/narration revision and confirmed whole-delivery receipt. No mastery field. |

Use existing unit and anchor identity for exploration reuse. The current
[unit hash](../../web/lib/lesson-units.ts:125) normalizes whitespace and the
[tab key](../../web/lib/selection-tutor.ts:38) is a UI key; neither substitutes
for an exact content revision. A full passage digest may distinguish teaching
tasks, but V1 does **not** silently migrate existing 500-character quote/anchor
matching or re-key existing threads. Narrate only the server-verifiable passage
or stored unit. A broader selection that cannot be verified is a limitation to
show, not permission to invent a new identity rule.

Accept delayed effects only when experience, epoch, target revision, job and
playback attempt still match. Historical events may update their own turn's
record; they may not change active focus, current busy state, another runner,
speech or progression. Recheck after each awaited lookup, fetch and play promise.

#### Lifecycle table

| Trigger | Immediate action | Completion authority / next action |
| --- | --- | --- |
| Start audio lesson | Retain mode choice; create experience; existing lesson-start request. | After successful turn, positive persisted IDs, valid units and renderer-ready receipt, narrate displayed units in order. |
| Cap / another passage | Increment intent, stop/abort queued old speech, show preparation. | Strict lookup/hydration resolves the existing thread before expansion; failed lookup permits no speculative send. |
| Typed question / spoken onset | Retain input, increment intent and stop audio synchronously. | Settle/fence any dispatched obsolete input, then admit only the latest current input. |
| Matching answer ready | Verify persisted answer and displayed content revision. | Request derived narration, strict TTS, then playback; only full delivery enables supported return. |
| Promote floating answer | Change view only. | Preserve target, answer and audio instance. Ordinary floating close during promotion is not a Home-return event. |
| Back / active tab close | Explicit destination event. | Existing parent/surviving explanation becomes target; an Activity/non-explanation destination returns Home. No mount-driven generation. |
| Panel/floating dismissal | Cancel obsolete exploration speech. | In an active run, automatically return to first unfinished Home unit; recap when uncertain. Explicit pause/stop/failure overrides. |
| Pause | Pause current audio; disable automatic sequencing. | Explicit resume may reuse the current in-memory position if identity is unchanged. |
| Stop | Stop audio, invalidate pending attempts and disable automatic teaching. | Explicit restart uses a supported concept boundary. |
| Continue | New intent; stop previous batch work. | Existing continuation obtains another batch. No audio callback invokes Continue. |
| Reload / session exit | Invalidate tasks; release late mic tracks and discard transient player objects. | Restore verified context paused; require explicit playback action. |

### 3. Retention, cancellation and admission protocol

#### Retain before clearing the composer

Replace void-send assumptions with an explicit local retention result. Capture
text, attachments/URLs/bytes, first-send answer images, references, language,
model selection and omitted-versus-empty request semantics before clearing input
or releasing resources. State is
`retained → awaiting_settlement → submitting → admitted`, with distinct
`superseded`, `unconfirmed` and `failed` outcomes.

Maintain one runnable latest slot and recoverable superseded submissions, not a
FIFO generation queue. If B was never dispatched, superseding it with C is
local. If its start was sent or delivery is uncertain, retire B server-side.
Recovering an intentionally superseded question creates a new submission ID;
retrying uncertain delivery reuses its original immutable ID and payload.

Reuse [failed-submission retention](../../web/lib/failed-submissions.ts:162),
but expose its fidelity. Quota fallback can strip attachments/context: retain the
full live snapshot, mark durable recovery degraded and require review before a
stripped payload is resent. Do not advertise text-only fallback as complete
recovery. Scope changes block automatic replay under another account/workspace.

#### Proposed HTTP settlement boundary

Add `POST /api/sessions/submission-settlement`, before dynamic session routes,
with `{submission_id, retirement_id, session_id?}`. IDs are 1–100 characters;
the stable retirement ID belongs to one obsolete submission. Use existing
authenticated writer/scope checks and reject a known session outside that scope.

Add optional SQLite `retire_submission` support. Under **one BEGIN IMMEDIATE**:

1. Find the submission ID within the resolved store, validate workspace and any
   known session binding, and preserve its bound session/turn if present.
2. If absent, validate the supplied session or reserve one scoped empty session
   inside the same transaction. Insert the required session FK, empty request
   digest, nullable turn ID and `superseded_by='retired:'+retirement_id`.
3. If present, set the same retirement fence without rewinding branch history.
   Repeating this retirement succeeds; an incompatible prior edit/retirement is
   a conflict, not a reason to follow and cancel a replacement submission.

This reuses [existing reservation storage](../../deeptutor/services/session/sqlite_store.py:350)
and its migrated `superseded_by` field; it is not a second database or the
[edit-replacement operation](../../deeptutor/app/service.py:34). Existing reserve
and begin checks reject nonempty fences. Validate that property in S-ADMIT.

Response is `{disposition, session_id, turn_id?}`:

| Disposition | Evidence / permitted client behavior |
| --- | --- |
| `waiting` | Obsolete submission is fenced, but its admitted turn is not both terminal and lease-free. Keep latest input pending. |
| `settled` | Fenced admitted turn is terminal in the store and its lease is absent. Recheck latest intent, then attempt ordinary admission. |
| `fenced_unadmitted` | No committed turn ID exists. Old execution is fenced; lease release is **not** asserted. Retire old runner/outbox and attempt current input through normal admission, retaining it on a retryable busy rejection. |

For an admitted turn, request cancellation through the existing service and
observe status plus lease absence even if cancellation was rejected because the
turn naturally completed. `cancel_turn_and_wait` currently returns false for an
already-terminal turn, so the new idempotent adapter must still inspect it.
Never equate a cancel ACK, browser abort or an empty `turn_id` with settlement.

The `fenced_unadmitted` case handles the pre-begin lease window without inventing
a nonexistent coordinator session-lease query. Normal atomic lease admission is
the final arbiter. Add a named retryable `ActiveTurnConflict`/wire error rather
than parse strings. Busy retries preserve the same input ID, recheck the epoch,
and back off at 100, 200, 400, 800 then 1,000 ms up to a 15-second observation
budget; afterward show retained Retry, not success. These are proposed bounds.

An empty reservation is not an exploration anchor. C uses the returned session
and its complete original selection context with ordinary preference updates
enabled. The [preparer resolves anchors on existing sessions too](../../deeptutor/services/session/turns/request_preparer.py:683).
Do not separately create a session before the transaction. Do not garbage-collect
the reserved session while its fence is needed: its deletion cascades away the
submission tombstone. V1 retains the one reservation until materialization;
bounded empty-session cleanup is an explicit residual risk, not an existing
guarantee.

#### Fence pre-admission side effects as well as execution

Retirement-aware preflight is read-only after scope/session reservation: compute
source/anchor, mode and preference patches without applying them. The current
[preference write before begin](../../deeptutor/services/session/turns/request_preparer.py:833)
and [early task link](../../deeptutor/services/session/turns/request_preparer.py:637)
must not run for an obsolete explainer submission. A tombstone that only stops
LLM execution would still allow delayed A to overwrite C's saved context.

Add optional SQLite `begin_explainer_turn` semantics: in one `BEGIN IMMEDIATE`,
validate the submission fence/binding, perform existing turn admission/reservation
updates, and apply the computed allowed preference/anchor patch using a
transaction-aware merge helper. Rejected or replay-only admission applies no
patch. Defer task links and other durable side effects until admission succeeds,
while retaining execution ownership; new-flow preflight must not mutate session
dependencies before that boundary. A retired A cannot write after C even if it
acquires a pre-begin lease late. Derived narration supplies no preference patch.
Keep ordinary callers on their prior interface; advertise the guarded-admission
capability only for stores implementing this atomic path.

S-ADMIT explicitly delays A before the preference/link steps, retires A, admits
and finishes C, then releases A. Assert C's preferences, immutable anchor and
task links remain unchanged, A never runs, and all acquired leases are released.

#### Receipt, retry and reducer rules

After settlement/fencing, compare the retained slot again: only current C may
start. Admission is established by C's own matching session/turn receipt, not
socket send success. Bind a runner first to submission ID and run generation,
then authoritative turn ID; deduplicate `(turn_id, seq)` and reduce into that
turn's assistant record. A late A DONE cannot disconnect C's runner. Keep old
history; suppress its foreground effects. The
[current reducer](../../web/context/QuizFollowupContext.tsx:327) and
[transport cursor adoption](../../web/features/chat/transport/TurnRuntimeClient.ts:350)
must be extended deliberately.

On reconnect, reattach only the matching intent/submission receipt; uncertain
delivery is reconciled before resend. SQLite can preserve one logical user row
while failed/cancelled attempts run again; neither exactly-once model generation
nor exactly-once billing is promised. Advertise a new optional
`atomic_submission_retirement` capability. Do not infer it from edit support or
enable the new admission guarantee on PocketBase.

Preserve `ask_user` semantics: card replies remain `submit_user_reply` with a
stable command ID and no new user row. Explicit new interruption questions use
`new_question` even while a card waits. Since the reply schema has no attachments,
media input must be retained as a new question or visibly rejected for the card,
never silently consumed as a same-turn text reply.

### 4. Rich narration generation and completeness

#### Derived output through existing application ownership

Add an optional typed `explanation_request` to `TurnRequest`; absence preserves
all ordinary behavior. It names an existing session and exact stored target,
source revision, current question, language and prompt version. The server
re-resolves scope, source/branch/anchor validity and model grants; it never trusts
a browser-supplied script or source body. Force tools/memory access off and use
only bounded current target, batch/objective and relevant question context.

The proposed internal operation is `explanation_narration`, persisted using the
existing turn capability discriminator and result journal. It is not exposed as
another learner-selectable tutor and does not create another conversation. A
typed purpose marker in SESSION/RESULT/DONE metadata lets ordinary reducers and
session-active recovery distinguish derived output from visible answers.

Extend the application service with an admitted derived branch using the same
scoped reservation, lease, cancellation and event journal. It must bypass normal
session-dependency/preference writes. Extend runtime preparation so derived
requests keep stable submission identity even though no user message is inserted.
Require existing source sessions; this branch never creates a source conversation.

Create `services/session/turns/narration.py` for lifecycle/result handling and
`capabilities/lesson/explainer.py` for bounded teaching generation. Refactor common
model selection into a side-effect-free seam; branch **before every normal
message/history/system-seed write**, context-memory injection and normal
orchestrator path. The current system-seed write can occur
[before model activation](../../deeptutor/services/session/turns/executor.py:536),
so inserting a branch only after line 554 is insufficient. Explicit success,
failure and cancellation branches publish journal events and release ownership
without adding user/assistant/system messages, changing ancestry, stamping lesson
units/markers or relinking a canonical assistant row.

Reuse the configured completion path shown by
[audio-overview generation](../../deeptutor/capabilities/audio_overview/pipeline.py:363).
Add an additive typed completion receipt to the
[LLM factory](../../deeptutor/services/llm/factory.py:398): content, finish reason
and reported usage, preserving the existing string-returning API for old callers.
Establish an explicit `TurnUsage/current_usage` scope for this derived operation;
the normal [orchestrator lifetime](../../deeptutor/runtime/orchestrator.py:135)
cannot be assumed to remain active afterward.

A completed RESULT contains immutable `{v, target_revision, delivery_role, script, script_hash,
language, prompt_version, model_binding, finish_reason, usage}`. Incomplete,
length-limited, empty, hidden-reasoning-only or unknown completion outcomes fail
closed. Persist the result in existing turn events, not a canonical assistant
row. Cache reuse is scoped to user/workspace, exact source revision, language,
prompt version and model binding. Retry does not regenerate a visible answer.
General session projection/orphan-error synthesis must exclude derived turns;
only the derived consumer renders its progress. Finalization/cancellation still
flush durable events and accounting before a terminal receipt.

Stored turn identity is authoritative for purpose isolation: a derived job uses
the immutable existing `turns.capability` marker `explanation_narration`, while
its validated internal executor branch owns generation. Do not infer purpose
from the latest browser intent or require that an original SESSION was seen.
At the application subscription boundary, load that marker once per turn and
normalize live, replayed and synthesized SESSION/CONTENT/RESULT/ERROR/DONE events
with `metadata.execution_kind`; unclassifiable derived events fail closed.
This includes [leader recovery](../../deeptutor/runtime/coordination/recovery.py:45)
and [synthesized subscription completion](../../deeptutor/app/service.py:325).
Normalization lives in `app/service.py`, so no recovery-worker rewrite is
required, but its output is included in the experiment.

Make active-turn recovery purpose-aware in the application service, WebSocket
adapter and canonical wire models. Ordinary session subscribers, projections
and active-turn queries exclude derived jobs by default; a negotiated derived
consumer explicitly includes/subscribes to its known job and gets its purpose.
Purpose filtering remains active after feature flags are disabled. Failed-start
errors without a stored turn are isolated by their request/submission and
runner generation; they cannot clear another run. Test worker loss followed by
reconnect directly into ERROR/DONE recovery, with no preceding SESSION observed.

S-NARRATE must prove these invariants using a fake completion adapter before
production integration is considered ready. It must cover session broadcasts,
active-turn recovery and failed-turn projection as well as direct consumers.

#### One bounded whole narration first

Choose one whole script per concept or newly rendered answer. V1 does not add
speech segmentation. The proposed prepared-text cap is
`min(3000, positive configured max_input_chars)`; invalid/nonpositive strict-path
configuration produces a recoverable configuration error, while ordinary TTS
keeps its prior behavior. One bounded rewrite may fit an over-budget or
unsupported-format script; another failure
retains the concise text and offers recovery. Do not omit essential reasoning
merely to label the script complete.

Define strict format `spoken_prose_v1`: ordinary spoken paragraphs, with code,
tables, diagrams and mathematics explained in words by the generator. Reject
fenced/inline code markup, tables/pipes, images, links/HTML, raw TeX delimiters
or commands and unsupported mathematical notation before synthesis. The
generator's prompt requests this format; validation, not prompt compliance
alone, controls acceptance. A rejected construct is rewritten or exposed as
unsupported, never silently removed.

The strict path bypasses `strip_markdown_for_speech` and its math-cleaning
fallback. Permitted preparation transformations are NFC normalization, CRLF to
LF, trimming outer whitespace and collapsing runs of equivalent whitespace;
no word, code, table, formula or image description may be deleted. Synthesize
the resulting already-spoken text without invoking a second lossy cleanup.
The ordinary [normalizer deletes substantive structures](../../deeptutor/services/voice/base.py:219),
and [unknown math commands can be removed](../../deeptutor/services/voice/speech_text.py:636),
so removing only its character limit is insufficient. Add fixtures whose key
reasoning occurs in code/table/unsupported formula syntax: they must fail strict
validation rather than produce a valid whole receipt for the remaining prefix.
Correctness of the generator's verbal explanation remains a separate teaching
quality assessment; the receipt proves delivery of the accepted script only.

Add `POST /api/voice/narration` to the existing voice router. Request references
the admitted narration turn and expected script/target revisions; the application
service retrieves its authorized completed result and revalidates the source.
The strict voice service resolves configuration once and synthesizes the exact
fully prepared text. Return a typed JSON envelope with base64 audio, media type
and a receipt; keep `/tts` unchanged. JSON avoids relying on a new custom-header
exposure path through existing browser proxies. Bound decoded audio to 20 MiB;
an oversized/empty/unusable result fails explicitly. This is a proposed memory
limit, not a measured provider limit.

Receipt fields: version, narration/target revisions, raw and prepared script
SHA-256/count, preparation policy/version and effective budget, `coverage=whole`,
`truncated=false`, audio SHA-256 and media type. Match the decoded audio digest
before playback. A receipt proves synthesis input coverage, not perfect provider
pronunciation: each supported provider also needs an audible end-clause test.
The existing [facade](../../deeptutor/services/voice/__init__.py:55) and
[prefix truncation](../../deeptutor/services/voice/base.py:253) cannot prove that
contract unchanged.

Allow one active generation/synthesis for the current owner, no speculative
prefetch initially. Browser abort limits local work but does not prove provider
computation or billing stopped. Account for cancelled/failed requests honestly.

### 5. Playback, progress, persistence and return

The shared arbiter owns the audio object, URL, request abort and playback attempt.
Manual ordinary playback uses the same arbiter. While an audio-led experience
owns teaching, suppress ordinary fresh-reply autoplay; do not modify its saved
global/session preferences. On exit, existing ordinary behavior resumes. The
[ordinary preference hierarchy](../../web/hooks/useVoiceAutoplay.ts:154) remains.
Mark a fresh reply handled by coordinator teaching as already consumed for
ordinary autoplay, so mode exit or policy revocation cannot backfill a reading
of old concise text. Only genuinely new ordinary replies use the restored
ordinary preference behavior.

Completion of a Home unit additionally requires delivery role `full` for that
exact Home target. Finishing a `recap` or a separate clarification answer cannot
mark the source Home unit complete. Completion requires a matching whole receipt, playback beginning from zero,
continuous played-range coverage through natural end, unchanged revisions and
no stale attempt. Pause/resume of the same audio is allowed; seeking/skipped
ranges, abort, error or an unmatched receipt cannot complete the concept. Recaps
and optional text continuation do not count as whole narration delivery.

Persist `preferences.learning_experience={v:1, revision, mode, experience_id,
batch, return_unit, units[]}` via a new bounded
`PATCH /api/sessions/{session_id}/learning-experience` contract. Units carry only
the four progress states and content/narration receipt identities; maximum 128
current-batch units and 64 KiB serialized state. Persist no raw audio, playing
flag, microphone permission or word cursor. Script results remain in turn events.

Add a narrow SQLite compare-and-swap operation on this preference object,
preserving other preferences. Require `expected_revision`; stale writes return
409/current revision. An absent object has revision 0; the first successful CAS
creates revision 1 and every accepted write increments by one. Current
[preference writes](../../deeptutor/services/session/sqlite_store.py:3207) merge
without checkpoint CAS. Reserve `learning_experience` for this dedicated API:
generic incoming preference patches cannot create, clear or restore it from a
stale snapshot. Preserve the latest protected object loaded inside the write
transaction; explicit mode exit also uses CAS.

Serialize every whole-preference read/modify/write family under
`BEGIN IMMEDIATE`, including ordinary updates, workspace-preference migration
and import-attribution backfill at the existing SQLite writer sites near lines
562, 2228 and 3207. Each must read current JSON after acquiring the transaction,
modify only its own namespace and preserve the latest protected object. Share a
connection-aware merge helper without nesting independent transactions. An
async lock on one store instance is not a multi-worker guarantee.

Test two independent store instances/processes: a generic writer's stale input
contains revision 1, CAS commits revision 2, then the generic writer completes.
Revision 2 and both unrelated preference updates must survive. Also interleave
migration/import metadata writes with CAS. This closes a race that a narrow CAS
alone cannot prevent. Flush one checkpoint write at a time, recheck its owning
intent, and reconcile conflicts into a safe paused state instead of merging a
stale completed mark. Client playback evidence is restoration information, not
an authorization or mastery signal.

Mode selection persists only through explicit user actions. Restore current
mode and verified batch/checkpoints **paused**. Changed source/prompt/narration,
deleted/off-branch anchors or missing receipts invalidate incompatible coverage.
Missing newer versions preserve readable content and disable automatic teaching.
Storage unavailable keeps live state with a clear persistence limitation, not
an invented saved checkpoint.

After a clarification is fully spoken, or Little Aven is closed during an active
run, return automatically to the first unfinished Home unit. If A completed and
B only started, continue B from a supported boundary; with concept-only evidence,
give a short grounded recap and restart B's teaching, then remaining units. Keep
A completed. When position is uncertain, recap the last verifiable concept and
continue without replaying the whole batch or treating recap as delivered missing
material. If no source can be verified, stop and expose a recovery choice.
Explicit pause/stop, failed/blocked audio and restoration override automatic
return. Continue alone obtains another batch.

### 6. Quiet Mode vertical slice

1. Existing composer selects `quiet`; mode selection is distinct from the
   current graduation-cap start action. A new request carries explicit
   `learning_mode=quiet` plus `lesson_start=true`; ordinary/legacy requests omit
   the new field. Persist mode after session binding under the same experience ID.
2. Server validates flags/store support and keeps the existing lesson loop and
   server splitter. Add an audio-only concise prompt fragment in
   [LessonLoopCapability](../../deeptutor/capabilities/lesson/loop.py:42).
   Do not edit ordinary stretch behavior globally. The tutor remains excluded
   from this Home extension; use a separate mode-gated concise fragment in the
   [existing tutor formatter](../../deeptutor/services/session/_turn_runtime_shared.py:1530),
   resolving its mode from the validated root experience rather than browser claims.
3. Successful persisted batch plus renderer receipt identifies the units actually
   displayed. Cancelled/provisional/fallback units remain readable; no automatic
   audio or false completion starts from them. Exclude the `next` unit.
4. Derive and strictly synthesize each displayed concept in order. The same
   teaching prompt serves Quiet and Interactive. It moves from intuition to
   accurate terminology/examples/derivations using available evidence, without
   pretending to know the learner or inventing unrendered top-level lesson units.
5. Cap/follow-up uses section 7; input interrupts generation and audio through
   the same ownership/admission contract. Return and Continue follow section 5.

This slice needs S-ADMIT, S-NARRATE, strict speech, cap/tutor integration and
floating handoff tests before release. A concise batch with disconnected mode
controls is not releasable. Quiet never constructs a recorder or requests mic
permission. It can release independently of S-VOICE once its own gates pass.

### 7. Little Aven and floating integrations

Change automatic cap preparation to a discriminated result:
`resolved_existing|resolved_absent|failed|unsupported`. The actual
[lookup catch](../../web/components/chat/home/SessionViewerPanel.tsx:549) returns
empty rows today, so the [strict preparation helper](../../web/components/chat/home/SessionViewerPanel.tsx:731)
also needs correction. Failures show retry and do not create a speculative child.
Preserve the old passive-opening fallback only for its legacy manual path when
the new feature is off. Nested lookup uses the actual parent tutor session.

After verified lookup, hydrate the existing history and reuse an appropriate
answer/pending expansion; otherwise send one server-owned `explain` action using
the existing allow-listed action mechanism. Coalesce duplicate delivery of the
same explicit activation. Mount, reopen, restore and same-answer promotion do not
mint another generation intent. A deliberate replay uses existing teaching.
Source/depth restrictions and the current depth-three limit remain server-owned.
If `explain` is not advertised or the source cannot be grounded, retain the old
free-text path and explain why automatic expansion is unavailable.

Home source, selected passage, immutable exploration anchor and latest answer
remain distinct. Preserve current thread-reuse rules; no anchor migration in V1.
Default mode expands in fuller text with no new speech policy. Audio modes keep
the new answer concise and derive its richer narration. Floating actions and
panel read one thread; promotion sends `view_handoff`, not `close_to_home`.
Back/close destinations are explicit events, with no speech effects on mounting.

### 8. Interactive feasibility and release gate

The [current recorder](../../web/hooks/useVoiceRecorder.ts:29) is completed-clip
dictation, not established hands-free onset detection. Use the same retained
input/exploration/teaching pipeline and existing configured STT/TTS first. Do not
select a new provider or introduce another teaching model to conceal this gap.

S-VOICE is a proposed two engineer-day experiment after Quiet's common path is
proven. Candidate initial support: foreground Windows desktop Chrome and Edge,
HTTPS/localhost, wired headset. Record exact browser/OS/provider configuration in
the future test result; these environments are candidates, not verified support.
Responsive/default text behavior remains intact elsewhere; speaker and other
browser support need their own evidence before enablement.

Prototype local onset/endpoint detection with 200 ms pre-roll, a 700 ms silence
endpoint and 15-second utterance bound. Bind permission acquisition, capture,
STT and submission to the intent created at onset. Stop the arbiter locally
before transcription completes; late transcripts retain original context and
cannot outrank newer text or a target change. Exit/reconnect disarms capture and
late permission streams are released. An explicit interrupt-and-record control
can validate common plumbing but does not pass the hands-free gate.

Proposed pass criteria, per candidate browser, for 100 interruptions across
generation and playback: actual onset-to-audible-cutoff p95 ≤250 ms, max ≤400 ms;
endpoint-to-transcript p95 ≤2 s; endpoint-to-visible-answer p95 ≤10 s; completed
answer-to-richer-audio p95 ≤8 s. Require ≥95% usable intended transcripts,
100% correct exploration routing, zero stale control and zero autonomous
submissions in ten minutes of TTS-only/silence. Measure audible cutoff through
captured output/loopback with a known onset, not just a `pause()` timestamp.
Repeat with mixed typed/spoken input, repeated interruptions, delayed STT, echo,
denied permission, disconnect, silence and service failures. These budgets are
design targets, not measurements. Failure keeps Interactive disabled and text
available; revise the detection/transport proposal explicitly if the spike fails.

## Alternatives Considered

| Decision | Alternative and failure condition | Proposed disposition |
| --- | --- | --- |
| One coordinator | Per-view speech effects are locally smaller but conflict at mount/handoff and delayed completion. | Use pure model plus injected ports over the existing player. |
| Submission retirement | Cancel-and-wait by known turn alone cannot fence an unknown/delayed first start; edit replacement can rewind history. | Narrow transactional retirement plus existing admission; keep late historical output isolated. |
| Checkpoint persistence | Whole preference replacement loses unrelated state; last-write-wins can restore stale completion. | Scoped CAS of one versioned preference object; no new conversation store. |
| Rich narration | Ordinary hidden chat turns still append assistant rows; generating dual outputs before display couples visible latency to narration. | Proposed derived admitted result; prove S-NARRATE before audio integration. |
| Narration length | Segments improve long-form delivery but add partial coverage/ordering; silent truncation lies about completeness. | One bounded whole narration first, one rewrite then explicit recovery. Revisit segments only if teaching evaluation fails. |
| Voice transport | Local detection plus existing STT/TTS may meet cutoff but needs echo/endpoint proof; real-time voice adapter adds dependency and lifecycle work. | Test the existing transport first; no provider/transport commitment beyond S-VOICE. |

## Non-Functional Requirements

### Test and evaluation matrix

All tests below are proposed. Existing
[lesson journeys](../../web/tests/e2e/lesson-journeys.audit.ts:89),
[turn lifecycle](../../web/tests/e2e/turn-lifecycle.audit.ts:44),
[lost-ACK tests](../../tests/app/test_lost_ack_resend_reuses_session.py:27),
[admission tests](../../tests/services/session/test_turn_admission_lease.py:14)
and [playback tests](../../web/tests/chat-read-aloud-playback.spec.tsx) were
inspected as infrastructure, not executed as evidence.

| Gate | Falsifying test / required result |
| --- | --- |
| T1 ownership | Delay lookup, content, error, DONE, TTS and play promises; switch Home→A→B and release in reverse order. Only current B may affect focus, busy state, playback and progression. |
| T2 admission | Delay reserve, lease acquire, preference/task writes and begin independently; submit B/C, lose ACK, race natural completion and restart workers. Fence obsolete execution and pre-admission mutations; preserve C's preferences/anchors/links; distinguish fenced-unadmitted from settled. |
| T3 retention/replies | Media-only input, first-send images, missing/empty fields, storage quota and waiting ask_user. Show fidelity; never clear unretained input or convert attachments into an unsupported card reply. |
| T4 source/reuse | Fail/delay actual listExplorations, repeat activation, reload, regenerate/delete/off-branch source, nested depth three and shared quote prefixes. No speculative duplicate child or migrated anchor. |
| T5 derived output | Success, token limit, failure, cancellation and worker-loss recovery produce no canonical user/system/assistant, branch, preference or lesson-marker change; correct usage and replay survive disconnect. Reconnect without SESSION: ordinary reducers still ignore authoritative derived ERROR/DONE/active-turn events. |
| T6 whole speech | Over-budget prose, code/table/image/raw or unknown formula syntax, unknown finish, malformed receipt, empty/short audio and seeking. No lossy prepared prefix or recap can complete a Home unit; retry preserves answer and old-source results stay silent. |
| T7 progress/return | A completes, B starts, question/closure/uncertainty/pause/failure/reload occur. Interleave generic/migration/import preference writers with CAS across two store instances. Preserve current revision and unrelated fields; return only within the batch and retain unfinished B. |
| T8 compatibility | Global autoplay on/off × session unset/on/off × default/legacy/Quiet/Interactive; mode exit, old/unknown version and unsupported store. Disable each flag during preparation/playback/capture: fresh revalidation stops local media within the declared foreground bound while settlement drains. No ordinary shortening or restored speech/mic. |
| T9 full Quiet journey | Topic/material→mode/start→concise batch→richer audio→cap→typed follow-up during generation/audio→floating promotion→close/return→Continue. Correct source and coherent teaching, no mic call. |
| T10 Interactive | Real S-VOICE matrix and acoustic cutoff; repeated question, echo, denied permission and network/STT/TTS failure preserve text fallback and latest input. |

Economical teaching evaluation: six fixed topics spanning prose, mathematics and
code, two clarification styles each, one complete explore/follow-up/return
journey per topic. Use deterministic fixtures for transport, then one declared
configured-model run per journey after implementation. Two reviewers independently
rate factual/technical accuracy, necessary prerequisites, intuition-to-precision,
terminology, responsive depth and continuity on 0/1/2 (fail/partial/pass).
Proposed release criterion: no factual/formula/source-grounding failure; every
dimension scores 2 on at least five of six topics, with documented resolution
for the sixth. This is an engineering quality sample, not a learning-outcome
study. Budget the 6 model journeys before running; no live calls are made here.

Use existing logging/test traces with intent/submission/turn/target IDs and reason
codes, not raw passages or credentials. Record local retention, retirement,
settlement/admission, stale discard, text ready, narration finish, synthesis,
audible start/end and recovery. Separate input-to-stop, question-to-visible-answer
and answer-to-speech timings. Proposed typed-input audible-stop target is p95
≤100 ms, max ≤250 ms on the declared foreground desktop setup. Require zero
stale-control/automatic-next-batch events in deterministic cases. Assess repeated
material and learner-reported clarity/control/continuity separately; listening
time or completed audio is not comprehension evidence.

### Feature flags, compatibility and rollback

Add default-false keys under existing `lesson_experience`: `explainer`, `quiet`
and `interactive`, with matching normalization, capability responses and
`DEEPTUTOR_LESSON_EXPLAINER`, `DEEPTUTOR_LESSON_QUIET` and
`DEEPTUTOR_LESSON_INTERACTIVE` environment overrides.
Effective default expansion requires existing reader/explorations/selection
actions plus `explainer` and grounded source support. Quiet additionally requires
generation, `quiet`, strict narration and atomic-retirement/guarded-admission/checkpoint-CAS store
capabilities. Interactive additionally requires `interactive` and a recorded
passing S-VOICE environment gate. Initially those new guarantees are SQLite-only.

Extend typed capability/schema responses additively. New clients send new fields
only when the server advertises them; old servers otherwise reject unknown
TurnRequest fields. Existing `lesson_mode=true` alone never authorizes speech.
Ordinary prompts, history and autoplay retain their meanings.

#### Active policy revocation

The mounted bridge revalidates capabilities while an audio experience is active,
using uncached `getLessonCapabilities({fresh:true, signal})` semantics in the
existing session client. Bypass both client memoization and HTTP caching. Poll
every 2 seconds with a 2-second request deadline; the declared foreground
revocation bound is 4 seconds, including a failed refresh. A false/unknown
capability or refresh failure invalidates the intent, pauses local media,
disarms capture and retains inputs/context. Do not resume automatically when a
later refresh succeeds. Recheck fresh policy before generation, synthesis,
playback and capture authorization as well as immediately server-side on new
requests. Settlement/drain remains available for already-dispatched operations.

This adds an actual revocation path: current
[capability loading](../../web/features/chat/components/ChatWorkspace.tsx:325)
and [cache expiry](../../web/lib/client-cache.ts:16) alone do not notify a mounted
player. Test toggles during pending TTS, active speech, permission acquisition
and capture. The 4-second bound is a future foreground test target; background
and additional environment claims require their own timing evidence. This is
not a claim that current feature flags already stop playing media.

Disable flags to stop narration/capture through that path, invalidate pending intents and retain
readable history/checkpoints. Keep settlement/retirement reconciliation available
for already-dispatched work during drain even when new activation is disabled.
Do not remove fences or rewrite anchors. Code downgrade requires draining jobs
and proving derived-turn projection/reservation compatibility; flag rollback is
the supported first recovery action, not an untested binary downgrade promise.
Empty reserved-session cleanup remains deferred because deleting its FK can
remove a required fence. Keyboard/focus return, announcements, visible loading
and error/retry states, touch layouts and all four themes remain acceptance gates.

## Detailed Implementation Plan

### Exact file inventory

Paths are repository-relative from the verified root. **Create** denotes future
files, not missing current references. No source file listed here is changed in
this design phase. No deletion is proposed.

| ID | Action | Exact paths | Change and reason |
| --- | --- | --- | --- |
| F1 | Create | `web/features/chat/model/explanation.ts`; `web/context/ExplanationContext.tsx`; `web/features/chat/components/ExplanationBridge.tsx` | Pure state/events, React scope and injected ports; single authority without cycles. |
| F2 | Create | `web/features/chat/model/retained-input.ts`; `web/features/chat/transport/SubmissionSettlementClient.ts` | Immutable input ledger, fidelity and scoped idempotent settlement/retry client. |
| F3 | Modify | `web/context/QuizFollowupContext.tsx`; `web/components/quiz/FollowupChatComposer.tsx`; `web/components/chat/home/StandaloneComposer.tsx` | Retention receipts, explicit new-question/card-reply paths, busy input, per-turn reduction and optional bridge observers. |
| F4 | Modify | `web/features/chat/transport/UnifiedTurnClient.ts`; `web/features/chat/transport/TurnRuntimeClient.ts`; `web/features/chat/model/protocol.ts` | Expected submission/run/turn and purpose fencing, structured busy outcomes, resume and ACK reconciliation. |
| F5 | Modify | `deeptutor/app/service.py`; `deeptutor/services/session/protocol.py`; `deeptutor/services/session/sqlite_store.py` | Transactional retirement and admission/preference commit, protected checkpoint namespace and all preference-writer families, CAS, settlement and authoritative derived event/recovery normalization. |
| F6 | Modify | `deeptutor/core/turn_request.py`; `deeptutor/app/contracts.py`; `deeptutor/api/contracts/turn_protocol.py`; `deeptutor/api/routers/unified_ws.py`; `deeptutor/api/routers/sessions.py` | Optional explicit mode/derived target, typed capabilities and REST models, named conflicts, purpose-aware active-turn/replay recovery and canonical projection isolation. |
| F7 | Create | `deeptutor/services/session/turns/narration.py`; `deeptutor/capabilities/lesson/explainer.py` | Derived operation lifecycle and bounded teaching generator; no alternate conversation/agent framework. |
| F8 | Modify | `deeptutor/services/session/turns/request_preparer.py`; `deeptutor/services/session/turns/executor.py`; `deeptutor/services/session/turns/lifecycle.py`; `deeptutor/services/llm/factory.py` | Source/grant resolution, no-history success/cancel branch, stable admission identity, usage and typed finish/usage receipt. |
| F9 | Modify | `deeptutor/capabilities/lesson/loop.py`; `deeptutor/services/session/_turn_runtime_shared.py` | Separate Home/tutor concise gates; resolve mode server-side without changing ordinary prompts. |
| F10 | Create | `deeptutor/capabilities/lesson/prompts/en/concise.md`; `deeptutor/capabilities/lesson/prompts/zh/concise.md`; `deeptutor/capabilities/lesson/prompts/en/explainer_narration.md`; `deeptutor/capabilities/lesson/prompts/zh/explainer_narration.md` | Localized concise and shared narration instructions, with bounded source-grounded teaching. |
| F11 | Create | `deeptutor/services/voice/preparation.py`; `web/lib/speech-playback.ts`; `web/hooks/useExplainerPlayback.ts` | Spoken-prose validation and nonlossy strict preparation/receipt; extracted arbiter with attempt, delivery-role coverage and pause handling. |
| F12 | Modify | `deeptutor/api/routers/voice.py`; `deeptutor/services/voice/__init__.py`; `deeptutor/services/voice/base.py`; `web/features/chat/messages/ChatMessageList.tsx` | Strict receipt-backed narration route and unchanged ordinary TTS; route message playback through the same arbiter. |
| F13 | Modify | `web/features/chat/ChatStateAdapter.tsx`; `web/features/chat/components/ChatWorkspace.tsx`; `web/components/chat/home/ChatComposer.tsx`; `web/lib/session-api.ts` | Mode/start/binding, coordinator mount, retained input, CAS, renderer-ready/Continue events and uncached active policy revalidation with revocation deadline. |
| F14 | Modify | `web/components/chat/home/SessionViewerPanel.tsx`; `web/components/chat/home/LazySessionViewerPanel.tsx`; `web/components/chat/home/SelectionLearningLayer.tsx`; `web/components/chat/home/SelectionAnswerWindow.tsx`; `web/components/quiz/QuizFollowupTabBody.tsx`; `web/components/chat/home/LessonUnits.tsx` | Discriminated lookup/hydration, target and navigation ports, same-answer promotion, displayed-unit receipts and accessible controls. |
| F15 | Modify | `deeptutor/services/config/runtime_settings.py`; `web/locales/en/app.json`; `web/locales/zh/app.json`; `web/locales/de/app.json`; `web/locales/pl/app.json` | Default-off flag configuration and complete UI/error/retention/playback strings. |
| F16 | Regenerate | `web/contracts/schema/openapi.json`; `web/contracts/schema/turn-protocol.json`; `web/contracts/generated/api.ts`; `web/contracts/generated/turn-protocol.ts` | Reflect canonical Python models using existing exporter/generator; never hand-edit generated fields. |
| F17 | Create | `tests/services/session/test_explainer_retirement.py`; `tests/services/session/test_explainer_checkpoint.py`; `tests/services/session/test_explainer_narration.py`; `tests/api/test_explainer_sessions.py`; `tests/services/test_narration_preparation.py` | T2/T5/CAS/strict coverage API and storage tests, including failure and cancellation. |
| F18 | Modify | `tests/app/test_turn_application_service.py`; `tests/app/test_lost_ack_resend_reuses_session.py`; `tests/app/test_multiworker_turn_application.py`; `tests/services/session/test_turn_admission_lease.py`; `tests/api/test_voice_routes.py`; `tests/capabilities/test_lesson_loop.py` | Existing compatibility, admission, independent-worker/preference races, recovery-purpose, voice and prompt-gating regressions. |
| F19 | Create | `web/tests/explanation-coordinator.test.ts`; `web/tests/explanation-bridge.spec.tsx`; `web/tests/explainer-input.spec.tsx`; `web/tests/explainer-playback.spec.tsx`; `web/tests/e2e/explainer-journeys.audit.ts` | T1–T9 reducer, integration, delayed-event and complete Quiet browser journeys. |
| F20 | Modify | `web/tests/chat-read-aloud-playback.spec.tsx`; `web/tests/selection-learning-layer.spec.tsx`; `web/tests/e2e/lesson-journeys.audit.ts`; `deeptutor/testing/turn_fixture.py`; `web/playwright.config.ts`; `web/scripts/e2e-fixture-stack.mjs` | Reuse fixtures; add deterministic narration/slow/error cases and include the new journey in fixture project only, excluding unrelated UI audit. |
| F21 | Create | `web/hooks/useInteractiveVoiceInput.ts`; `web/tests/interactive-voice.spec.tsx` | S-VOICE capture/epoch adapter and deterministic media lifecycle tests after the spike selects its mechanism. No VAD dependency is authorized before evidence. |
| F22 | Modify | `web/hooks/useVoiceRecorder.ts` | Expose safe capture/transcription cancellation or share its lower-level capture seam; preserve ordinary dictation behavior. |
| F23 | Modify | `spec/backend/api-contracts.md`; `spec/backend/api-sessions.md`; `spec/backend/api-voice.md`; `spec/backend/services/session-stores.md`; `spec/backend/services/session-turns.md`; `spec/backend/services/voice.md`; `spec/backend/capabilities-lesson.md`; `spec/web/contracts.md`; `spec/web/features-chat.md`; `spec/web/components-chat-home.md`; `spec/web/components-quiz.md`; `spec/web/tests.md` | Update matching architecture/contracts in the same implementation slices; preserve historical EGM reports. |

### Ordered tasks, dependencies and definitions of done

| Task | Depends on | Files | Definition of done |
| --- | --- | --- | --- |
| I1 ownership foundation | Owner accepts this task/design boundary | F1; F13 mount only; F19 pure/bridge tests; matching F23 | One coordinator and cycle-free ports; deterministic delayed effects cannot change newer ownership. Flags remain off; no provider calls or mode rollout. |
| I2 admission/retention proof and implementation | I1; S-ADMIT passes | F2–F6, F8 admission portions, F17–F18 | Unknown first start, B/C, lost ACK, natural completion and pre-begin/preference/task-link races pass T2/T3; payloads and C context survive; unsupported stores negotiate false. |
| I3 coarse progress/CAS/return | I1/I2 | F5/F6/F13, F17/F19 | Whole-delivery states and cross-writer CAS conflicts pass; automatic close/recap and pause/failure/restore pass T7 without another batch request. |
| I4 narration proof and Quiet foundation | I1/I2; S-NARRATE passes | F7–F13, F15–F18, F20 | No canonical writes or purpose leakage on success/cancel/crash/recovery; typed completion and nonlossy script receipt pass T5/T6; concise units teach sequentially; T8 passes. Internal flag only. |
| I5 Little Aven integration | I2–I4 | F3/F13/F14, F18–F20/F23 | Cap/default expansion and concise/spoken audio-mode answers reuse history; real lookup failures never create speculative children; nested/typed flows pass T4/T9. |
| I6 floating integration | I5 | F14/F19/F20/F23 | Shared history and audio survive promotion; dismissal/target change are distinct; complete Quiet journey passes. |
| I7 Interactive feasibility/integration | I6; S-VOICE passes | F21/F22 plus F15/F20/F23 | Declared live matrix passes with text fallback and zero stale control. Keep disabled if spike fails; Quiet does not wait for it. |
| I8 evaluation and rollout | Relevant prior slices and gates | F13/F15/F16/F18–F20/F23 | Report actual tests, budgets, teaching sample, accessibility/layouts and revocation-bound/drain tests. Enable Quiet only after T1–T9 and its quality gates; Interactive also requires T10. |

Implementation commands, to run **later** in the appropriate configured task:
targeted `python -m pytest` on F17/F18, then existing architecture checks;
`npm run contracts:check`, `npm run architecture:check`, `npm run typecheck`,
targeted Vitest/node suites, `npm run i18n:check` and the fixture journey command
`node scripts/e2e-fixture-stack.mjs` from `web/`. Regenerate schemas through
`scripts/export_frontend_contracts.py` and `web/scripts/generate-contracts.mjs`
only during implementation in an isolated configured environment; schema export
can initialize application imports. No such application command ran here.

## Verification, review disposition and authorization

The three source advisories are preserved with their actual read receipts:
[ownership](goldfish_raw/explainer-design-v1-ownership.md),
[turn protocol](goldfish_raw/explainer-design-v1-turn-protocol.md) and
[voice](goldfish_raw/explainer-design-v1-voice.md). The fourth fresh
[implementation-readiness review](goldfish_raw/explainer-design-v1-readiness.md)
completed on the recorded pre-revision draft. Its five Major findings were
addressed in this design: atomic admission/preference effects, protection against
all preference-writer races, a strict spoken-prose contract, authoritative purpose
normalization through recovery, and bounded client policy revocation. These are
documented remedies, not implemented or runtime-verified fixes. Exact native
task identifiers, original read receipts, adjudication, acceptance coverage and
document validation are in the
[review synthesis](goldfish_raw/explainer_design_v1_review_synthesis.md).
The post-review revision is root-validated and is not claimed as a second
independent review of the final bytes.

All proposed contracts above trace to the accepted concept. The only narrowed
initial enablement is source-justified SQLite/candidate-browser support; it does
not change the product's intended behavior. Review advice to change existing
thread matching is not adopted in V1; exact teaching revisions remain separate
from preserved exploration reuse. Whole narration versus segmentation is an
explicit engineering trade-off; live voice transport remains a bounded spike.

This phase validates documentation, source references, inventory, acceptance
coverage and preservation only. Source reasoning is not runtime proof. The
executive decision remains conditional on S-ADMIT/S-NARRATE and owner design
acceptance; Interactive additionally remains release-blocked by S-VOICE.
**First implementation slice to authorize: I1 ownership foundation**, followed
by the named deterministic integration experiments. No application
implementation is performed or implicitly approved by this design-only mission.

### Actual design-phase validation

Read-only documentation checks passed across all eight package artifacts:
219 local links/source-line targets, Markdown table/heading/fence structure,
94 planned file paths (26 future Create, 64 existing Modify, 4 Regenerate), eight
ordered tasks and ten falsifiable test gates. All 92 recorded source/input and
historical-document snapshots remained byte-identical. Git confirmed the same
branch/HEAD, unchanged earlier contract-reference edits and no additional tracked
changes; `git diff --check` passed.

Four native focused reviews completed on their first attempts. The final review
was against its recorded earlier draft; the five root design resolutions are
identified in the synthesis. No application test, build/import, provider,
microphone or acoustic check ran, so no implementation or release gate is claimed
passed. The design's readiness decision and its named future experiments remain
as stated above.

*Drafted with EGM.*
