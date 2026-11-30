# R8: Gap fill for memory, opportunities, branching, files and stale test tags

**Scope.** This report closes the gaps that R7 (`R7-completeness-critic.md`) found: L6 memory, H4 `architecture-opportunities.md`, R-9 branching, L7 files and knowledge retrieval, and the stale [test-exists] tags (§2.1). It is read-only apart from this file.

**Revision.** HEAD is `06cadbd` (`work`). Commits after `d5c45ac` add research docs only, so the code is the same as `b63d235e`. All `path:line` citations refer to this tree. Paths are relative to `deeptutor/` unless they start with `web/`, `tests/` or `spec/`.

**Evidence tags.**

| Tag | Meaning |
|---|---|
| [code] | Read in source at HEAD |
| [test-run] | Ran here; the result is in §5 |
| [synthetic-run] | An isolated scratch script ran here |
| [test-exists] | A test exists but was not run |
| [doc] | Stated only in a doc or spec |
| [inference] | Reasoned from code, not executed |
| [decision] | A design choice of this proposal |

Capability levels: **L1** frontend affordance, **L2** controlled receiver or fixture pass, **L3** live capability in a deployed topology.

**Vocabulary.** This report uses R6 §5 terms. One new term is defined here. A **memory layer** is any durable store whose content is replayed into later model context as a statement about the user. It is distinct from task evidence (D11) and from the session transcript.

---

## 1. Memory path in code (closes L6)

### 1.1 Layer inventory

AVEN has **nine** memory layers, not one. The "three-layer" docstring (`services/memory/__init__.py:1-12`) describes only rows A–C.

| # | Layer and storage | Writer(s) | Trigger | Provenance on each item | User correction or delete | Enters a turn via | Rebuildable from sources? |
|---|---|---|---|---|---|---|---|
| A | **L1 trace**: `memory/trace/<surface>/<day>.jsonl`, append-only (`services/memory/paths.py:1-9`, `trace.py:65-77`) | `write_memory` (`tools/builtin/__init__.py:1225-1230`); `partner_memorize` (`tools/partner_memory.py:196-201`); RAG search (`services/rag/service.py:231-247`, `kb/query`) | Tool call, KB query | `id`, `ts`, `surface`, `kind`, `payload`. `session_id` and `turn_id` exist (`trace.py:35-43`) but **no caller sets them**. | Delete a surface's trace or one day of it (`api/routers/memory.py:695-725`) | Only the Suggestions recall `recent_queries` (`services/memory/recall.py:195-237`). The consolidator never reads the trace (grep: no `trace` import under `consolidator/` or `snapshot/`). | n/a (the trace is the source) |
| A′ | **L1 snapshot**: a computed view over the source stores (chat SQLite, notebook, book, KB list, quiz, partner, co-writer) (`snapshot/adapters.py:639-647`), plus `state.json` and `changes.jsonl` per surface (`snapshot/__init__.py:69-88`) | none; read-only adapter (`mode=ro`, `adapters.py:473`) | Read on demand; `POST /snapshot/{s}/refresh` (`memory.py:750-756`) | Entity `id`, `label`, `ts`, `fingerprint` (`snapshot/entity.py:19-26`). A chat fingerprint is `sha1(last_msg_id, updated_at)` (`adapters.py:509`). | n/a; follows the sources | Input to L2 update and audit | Yes, by definition |
| B | **L2 per surface**: `memory/L2/<surface>.md` plus `<surface>.meta.json` | LLM consolidator `run_update`, `run_audit`, `run_dedup`, `run_merge` (`consolidator/__init__.py:35-42`); workbench preview→apply (`store.py:166-193`) | **User only**: workbench `POST /runs/start`, `/doc/{l}/{k}/update` (`memory.py:308, 529`; `web/components/memory/useMemoryRun.ts:347`). No scheduler calls these (grep). | Entry id `m_<ULID>` and refs `<surface>:<entity_id>` (`document.py:1-30`; `references.py:175-190`). **No fingerprint, message id or revision.** | Edit the whole doc (`PUT /doc`, `memory.py:151-156`); delete one entry (`:159-166`); reset doc and meta (`:169-226`); undo a run edit (`:373-395`) | Not directly. Only through L3. | **Partly.** Reset then update re-ingests every *current* entity (`memory.py:174-176`). The LLM output is not deterministic. |
| C | **L3 slots** `recent`, `profile`, `scope` | Consolidator over L2 entries (`update.py:363-420`) | User only, as for B | Refs are L2 entry ids (`references.py:269-292`) | As B | `read_l3_concat` when the client sends any `memory_references` (`executor.py:579-580`; `_turn_runtime_shared.py:410-427`); `read_memory` tool, auto-mounted when any L3 is non-empty (`tool_composition.py:299-317`; `builtin/__init__.py:1129-1157`); Suggestions prompt (`services/suggestions.py:299-345`) | Partly, from B |
| C′ | **L3 `preferences`** | `write_memory` (Chat; always mounted, `tool_composition.py:266-275`); workbench `PUT` | Model call "when the user clearly states a preference" (`builtin/__init__.py:1170-1176`) | One ref = the trace id of a `preference_stated` event that carries no session or turn (`builtin/__init__.py:1225-1238`) | `PUT` doc; delete entry; `edit` op via the model (`store.py:195-262`) | As C | **No.** It is never auto-consolidated (`store.py:154-155`), and no code replays `preference_stated` events. |
| D | **Partner relationship memory**: the same files under `data/partners/<id>/users/<uid>/workspace/memory` (`tools/partner_memory.py:1-16`) | `partner_memorize` (`partner_memory.py:170-208`) | Partner turn | As C′, with surface `partner` | Through the owner's workbench only (inference: same router) | `partner_read` concatenates the partner's memory with the human's read-only L3 (`partner_memory.py:1-16`; `paths.py:26-46` override) | No |
| E | **Course `agent_notes`**: a string field in the course record (`services/courses.py:150`), capped and trimmed from the front (`:475-504`) | Model via `course_edit action=note` (`capabilities/course_study/tools.py:451-458`) | Turn inside a course | **None**: no turn, session, time or evidence | **None.** `update_course` has no `agent_notes` parameter (`courses.py:373-405`), and the UI shows it read-only (`web/components/courses/CourseConventions.tsx:15-19, 97-106`). It disappears only with the course or by trimming. | Course capability context (`course_study/capability.py:208`; `tools.py:171`) | No |
| F | **Learning journal**: mission, session note and ADR-style records (`services/learning_journal/models.py:15-95`); a cross-process file lock (`store.py:326-345`) | Model via `learning_update` (`set_mission`, `note_session`, `add_record`; `tools/learning_journal_tools.py:55-72`); always mounted (`tool_composition.py:268-269`) | Turn | Record `id` and `created_at` only; no turn or source | **None.** The router has only `GET` (`api/routers/learning_journal.py:10`). | Injected into **every** turn unless selection tutoring is active (`executor.py:583-589`) | No |
| G | **Mastery teaching profile**: per-path `teaching_preferences` (≤6) and `teaching_observations` (≤12) (`learning/teaching.py:68-109`) | `LearningService` via a Mastery tool (`learning/service.py:2155`; `capabilities/mastery/tools.py:2559`) | Mastery turn | `session_id`, `turn_id`, `updated_at`. `evidence` must be a literal quote from the current learner message (`teaching.py:55-65`). An observation must name a current objective (`:83-84`). | A `remove` op by the model (`:80-82`); no user route found [inference] | `teaching_guidance` (`teaching.py:112-135`) | No |
| H | **Learner profile** (learner preset only) | The user, `PUT /profile/learner-profile` (`api/routers/auth.py:1578-1600`) | User | Usage log only | Yes, by the user | `prompt_block` into the `learner_profile` prompt block (`executor.py:603-610`; `agents/loop/prompt_blocks.py:163-165`) | n/a (user-authored) |
| I | **N7 governed memory**: `n7_reviews`, `n7_versions`, `n7_commands`, `n7_withdrawals`; append-only triggers (`services/responsibility/memory_schema.py:18-66`) | Responsibility owner: propose, approve, reject, delete, withdraw (`memory_store.py:308-532`) | Owner command | `scope_version`, `previous_id`, `series_id`, `digest`, `source_run` + `source_name` → `u2_artifacts`, `basis` = owner_statement or owner_interpretation (`memory_store.py:236-264`) | Delete, withdraw and expiry scrub the body (`:495-548`) | **Not into Chat turns.** Only `POST /responsibilities/{id}/memory/recall` (`api/routers/responsibility_memory.py:69-76` → `ledger.py:3983-3988`). It requires an operator file and the occurrence level (`memory_config.py:24-48`). The product container cannot open it (R5: `owner.py:405-406`). | n/a (approved versions are the source of truth) |

Two more context stores behave like memory but are excluded. The session summary (`sessions.summary_up_to_msg_id`) is branch-scoped transcript compression; it is discarded when it points into a sibling branch (`services/session/context_builder.py:647-662`). The partner-group whiteboard is an explicit pin/unpin log (`services/partner_groups/memory.py:84-128`).

### 1.2 Write and consolidation sequence (rows A–C)

```mermaid
sequenceDiagram
  participant M as Chat model
  participant WM as write_memory tool
  participant T as L1 trace (JSONL)
  participant P as L3 preferences.md
  participant U as User (workbench)
  participant S as L1 snapshot adapters
  participant C as Consolidator (LLM)
  participant L2 as L2/<surface>.md + meta
  participant L3 as L3 recent/profile/scope
  M->>WM: op=add, text
  WM->>T: append preference_stated (no session/turn id)
  WM->>P: AddOp(refs=[trace_id]), duplicate text → no-op
  U->>C: POST /runs/start mode=update layer=L2 key=chat
  C->>S: read_snapshot(chat), all sessions, all messages, all branches
  C->>L2: meta.seen_entity_refs, keep only entities whose id is unseen
  C->>L2: append facts with refs chat:<session_id>; seen := all current ids
  U->>C: mode=update layer=L3
  C->>L2: entries not in seen_l2_entry_ids
  C->>L3: append facts with refs = L2 entry ids
  Note over M,L3: Next turn: read_l3_concat / read_memory / Suggestions read L3 only
```

### 1.3 Findings

**M-1. A correction made later in an already-consolidated conversation never reaches L2.** [code] [synthetic-run] `_run_update_l2` selects entities by id-set difference (`consolidator/modes/update.py:155-157`). It does not compare fingerprints. Once `chat:<session_id>` is in `seen_entity_refs`, new messages in that session are never consolidated. The only way to pick them up is a destructive reset (`memory.py:169-226`).

The scratch probe `scratchpad/r8/memory_seen_probe.py` stubs the LLM and the snapshot:
- Run 1 adds one fact from session `s1`.
- Then `s1` gains "Actually, stop using worked examples…", and its fingerprint changes.
- Run 2 returns `no_new_input=True`, makes 0 LLM calls and adds 0 facts.

This means the system keeps a stated preference and ignores the user's later reversal of it. For design domain 1 ("corrections propagate"), this is the main defect.

**M-2. Deleting a source does not reach derived memory.** [code] Deleting a session runs `DELETE FROM sessions` (`services/session/sqlite_store.py:2255-2259`). Cleanup touches mastery path membership, attachments and reading collections (`api/routers/sessions.py:859-872`). It does not touch L2 or L3.

L2 entries that cite `chat:<sid>` stay. The audit mode then labels them "entity not found in current workspace" (`references.py:257-261`). Removal happens only if the user runs audit and the LLM decides to delete. L3 entries cite L2 ids and are one more hop away. The same applies to deleted notebooks, books and KBs. The trace keeps `kb/query` text until the user clears it.

**M-3. Provenance stops at session granularity.** [code] L2 refs are `surface:entity_id` (`references.py:60, 78`), and a whole chat session is one entity (`adapters.py:460-515`). Refs carry no message id, fingerprint or source revision, so a memory item cannot be traced to the turn or branch that produced it.

`write_memory` preferences cite a trace event with `session_id=None, turn_id=None` (`builtin/__init__.py:1225-1229`). This contradicts the docstring "trace_id is the current chat turn's L1 id injected by runtime" (`store.py:204-206`). Rows E and F have no provenance. Only row G (Mastery) and row I (N7) bind items to a turn or a source revision.

**M-4. Abandoned branches feed memory.** [code] The chat adapter reads every message in a session with no `parent_message_id` filter (`adapters.py:478-492`). Answers the user regenerated away were already deleted (§3.2). Edited-away branches remain, and the consolidator ingests them.

**M-5. Only N7 enforces write fencing, single ownership or approval.** [code] The writes in rows B, C and C′ serialise on process-local `asyncio.Lock`s (`store.py:319-325`; `trace.py:24-32`). Under `--workers>1`, two processes can interleave read-modify-write on `preferences.md`. Each write uses `atomic_write_text`, so the file is never torn, but one update can be lost [inference].

**M-6. Learner policy does not gate memory.** [code] There is no hit for `memory`, `read_memory` or `write_memory` in `multi_user/learning_access.py`, `learner_profile.py` or `grants.py`. `write_memory` and `learning_update` are always mounted (`tool_composition.py:266-275`). So a learning-policy account aged 6–15 (R4 L15) writes model-authored statements about itself into rows C′, E and F. It has no user-facing correction path for E and F.

**M-7. Derived-view rebuild.**
- Row A′ is fully rebuildable.
- Rows B and C can be rebuilt approximately by reset and re-run, but the result depends on the LLM and the deletion is not reversible.
- Rows C′, D, E and F cannot be rebuilt. They are primary records written by the model.
- Row I keeps approved versions as the source of truth, with an append-only history.

### 1.4 Cross-check with D11 / R6 M5

R6 M5 says "Ordinary Chat still mounts `write_memory` … N7 is a separate fixture-only owner". That is **correct but understated**. Counting rows with a model or system writer:

| Writer | Rows |
|---|---|
| Chat model | C′, E, F |
| Partner model | D |
| Mastery model | G |
| LLM consolidator (user-triggered) | B, C |
| RAG side effect | A |
| User | B, C, C′ (workbench), H |
| N7 owner | I |

That is **seven distinct writers across six storage mechanisms**. None of them proposes to another. D11 ("one durable, scoped logical learned-memory write owner; workers only propose; writes fenced") holds only inside row I, and row I does not reach Chat turns. [code] [decision: the design must name which of rows C′/E/F/G become proposals to one owner, and which are task evidence that D11 excludes from memory]

---

## 2. `architecture-opportunities.md` reconciled against HEAD (closes H4)

The document is dated 2026-11-21 at baseline `b16f374` (2026-11-21 17:02 +0530). The analysed code `b63d235` (2026-11-25) changed 12 responsibility files since then. Notable changes: exact outbound test messages and their single dispatch owner (`63330b5`, `81571bf`), hard-refusal explanations (`0a2416a`), quiet-hours holds (`1b9812c`), and the study-review ledger and guidance (`git log b16f374..b63d235`). The document's opening claim that "Companion-to-native review, the owner, worker, effect and memory paths already exist in the qualified evaluation profile" is accurate **only at L2**. Every one of them depends on evaluation-only bindings (R5 §2f; `owner.py:405-406`).

Verdict key:
- **Valid**: the gap still exists.
- **Partly done**: the mechanism exists at L2, or in the fixture only.
- **Done**: shipped.
- **Contradicted**: HEAD disagrees with the card's premise.

| # | Opportunity (summary) | Verdict | Evidence at HEAD |
|---|---|---|---|
| 1 | One qualified dispatch boundary per external effect. Same operation ID from proposal to result. Unknown disposition after acceptance. | **Partly done (L2)** | `TrustedDispatcher` is the single boundary for `message.send` and `document.update` (`effects_dispatcher.py:66-143`). `effect_attempts.operation_id` is UNIQUE, and an `unknown` outcome is recorded separately (R5 §1.5 citing `effects_store.py`). **No provider adapter**: the receiver is `fake_effect_receiver.py:1-7`. Chat tools, MCP, shell and Partners bypass it (R5:165). Still valid for L3. |
| 2 | Initiator and audience as part of authority, independently queryable | **Valid (mostly)** | `audience` exists only on effect permissions (`effects_schema.py:79`) and occurrence notices (`occurrence_policy.py:81-85`). The `responsibilities` row has no origin, initiator or source-event column (`ledger.py:261-269`), and grep finds no `origin` field in responsibility models. |
| 3 | Lifecycle with evidence: separate parent, attempt, approval, verified result and notice records; keep the Companion draft while admission is uncertain | **Partly done (L1/L2)** | The draft handoff `stageResponsibilityDraft` exists (R5:63). Attempts, artifacts, approvals and notices are separate tables (R5 §1.3–1.5). Source revision for accepted outcomes is only on N7/U2 artifacts. |
| 4 | Extend the owning worker and recovery path: fenced claims, verified checkpoints, owner replacement | **Partly done; premise weakened** | The study-review ledger has fenced claims with a 180 s lease and no renew (R7 V5). The responsibility `LeaseTable` is in memory (`leases.py:1-7`). The memory coordinator's fencing counter resets per process (R3 V2). Legacy cron still rearms after cancel (R3 V4, R5 §2b). Generic turns are not promoted. |
| 5 | Governed memory at write and retrieval: predecessor binding, expiry, withdrawal, provenance including backups; preserve the general memory lane | **Partly done; the scope premise is now a risk** | N7 has predecessor (`previous_id`), expiry, withdrawal and source binding (`memory_schema.py:18-66`; `memory_store.py:495-548`). Recall re-verifies source bytes (`:266-281`). Backups are not modelled. The general lane (rows A–F, §1) has none of these and is what Chat uses. "Preserve both scopes" conflicts with D11 (§1.4). |
| 6 | Measure discovery separately from execution: shadow a signal stream, source-linked offers | **Done for learning (L2), as Study Suggestions** | Shadow and visible cohorts, stale detection (`app/learning_offers.py:220-247`) and exact revision/evidence recheck at accept (`:404-412`). Tests pass (§5, `test_non_visible_cohort_checks_signals_without_exposing_records`). Not done for non-learning signals. |
| 7 | One occurrence identity across clock and event wakeups | **Partly done (fixture)** | `n6_occurrences UNIQUE(key, slot_at)` (R5:419). The product container injects no clock (`owner.py:405-406`; R5:243). The cron executor stays separate and has the rearm defect. |
| 8 | Unattended outbound becomes a reviewable draft; separate resolved and delivered evidence; notices bound to an action revision | **Partly done (L2)** | Exact outbound **test** messages with one dispatch owner were added after the baseline (`63330b5`, `81571bf`). `notice_draft` binds a notice to a digest (`occurrence_policy.py:81-85`). The receiver is fake. |
| 9 | Controls at their correct scope with a reason and remediation | **Partly done (L2)** | Hard refusals and quiet-hours holds are explained (`0a2416a`, `1b9812c`). The catalogue has two operations (R5:149). Network egress policy is qualified only in the Windows computer worksheet (R5:245). |
| 10 | Qualify the execution environment by capability | **Valid** | `computer_runtime.py:17-19` supports Windows AppContainer only. Linux is NOT RUN (R5:245, 369). |
| 11 | Human takeover with confirmed control | **Partly done (fixture)** | `n8_*` statuses include `stopping` and `cleanup_required` (`computer_schema.py:50-70`, R5:245). Windows only. |
| 12 | Type delegation by accepted contribution: scope, budget, deadline, result schema | **Valid** | `services/subagent/registry.py:1-10, 47-64` is a backend detection registry for external CLI agents. No contribution contract fields exist. |
| 13 | Owner-reviewed, versioned workflow skills with rollback | **Valid** | `services/skill/service.py` has create, update, delete and install. `version` is passed through untouched (`:750`). The only "previous" copy is a transient swap during `install_tree` (`:698-708`). There is no version history or replayable example. |
| 14 | Evidence at the operation level: precise labels and an experiment-linked ledger | **Partly done** | The effect outcome vocabulary includes `unknown` (R6 §5). The Inbox has 3 filters, and "Ready" relabels Results (R5:368). The product-state docs separate L1/L2/L3 (R5 §4). No user-facing label exists for "recipient confirmed". |
| Combined workflow | A study plan to an exam as one responsibility, with source change, versioned checklist and reconciliation | **Not reachable** | It needs 5, 7 and a real adapter, plus a learner-preset gate. Learner and learning-policy accounts are denied by the native access adapter (`app/container.py:124-125, 206-207`; R7 V1). |

**Net.** None of the cards is contradicted outright. Card 6 is done for learning. Cards 1, 3, 7, 8, 9, 11 and 14 are L2/fixture. Cards 2, 10, 12 and 13 are still open. Card 5's "preserve both scopes" should be treated as superseded by D11 [decision pending].

---

## 3. Turn branching in depth (closes R-9)

### 3.1 Data model

[code]
- **Messages** form a tree on `messages.parent_message_id` (`sqlite_store.py:320, 504-530`, migrated with an index on `(session_id, parent_message_id)`).
- The `_PARENT_AUTO` sentinel separates "attach to the latest message" from "attach at the root" (`:80-90`).
- **Turns** are separate rows. A turn is linked to its assistant message through `link_turn_message`, and to its user message by `metadata.turn_id` (`:2620-2655`).
- **turn_events** are keyed by `turn_id`.
- The **active branch** is chosen by the client. `PUT /sessions/{id}/branch-selection` stores `preferences.selected_branches` (`api/routers/sessions.py:902-914`), and no backend code reads it (grep).
- Server-side history follows the explicit `parent_message_id` that the client sends. `branch_parent_explicit` is computed at `executor.py:280-298`. `get_message_path` walks ancestors only (`sqlite_store.py:2972-3002`).
- The context builder discards a summary that points into a sibling branch (`context_builder.py:647-662`).
- The source inventory is branch-isolated by the same walk (`services/session/source_inventory.py:1-27`).
- PocketBase ids cannot travel in `parent_message_id`, so explicit branching is SQLite-only (`executor.py:1264-1268`).

### 3.2 Operations

```mermaid
sequenceDiagram
  participant C as Client
  participant RP as RequestPreparer
  participant S as SQLite store
  participant X as Executor
  Note over C,X: Regenerate (WS type=regenerate)
  C->>RP: regenerate_last_turn(session)
  RP->>S: active turn? → regenerate_busy
  RP->>RP: rebuild payload (snapshot or session prefs), validate TurnRequest
  RP->>RP: start_turn(..., replace_assistant_message_id=last assistant)
  RP->>S: after admission: delete_message(old assistant) — message row only
  X->>S: add assistant(parent=regenerated_from_message_id)
  Note over S: old turn + turn_events remain; old turn's assistant link dangles
  Note over C,X: Edit (replace_submission)
  C->>RP: replace_submission(original_id, new client_submission_id)
  RP->>S: store.replace_submission (fence original, superseded_by)
  RP->>X: if original active: cancel_turn_and_wait, else error "not stopped yet"
  RP->>X: start_turn(parent_message_id = original.parent)
  X->>S: new user row = sibling of original, new assistant under it
  Note over S: original branch, its turn and events remain intact
  Note over C,X: Delete turn (DELETE /sessions/{id}/messages/{mid})
  C->>S: delete_turn_by_message: refuse if active; delete turn_events + turn; splice children up
```

Line references:
- Regenerate: `request_preparer.py:1160-1400` (the payload sets `persist_user_message=False`, `regenerate=True`, `regenerated_from_message_id`, `superseded_turn_id`). The delete happens after admission (`:1095-1107`). The message-only delete is at `sqlite_store.py:2578-2582`.
- Submission replay that turns into a regenerate: `request_preparer.py:926-941`.
- Edit: `app/service.py:34-96`.
- Turn deletion: `sqlite_store.py:2586-2760`. It keeps a shared user row when sibling answers exist (`:2694-2708`) and resets the summary watermark when needed (`:2746-2756`).
- Title generation is skipped on regenerate (`executor.py:1348`).

### 3.3 Effects on the event journal

- Regenerate leaves the **superseded turn row and all its `turn_events`** in place [code]. The only reference to it is `superseded_turn_id`. That value is copied into stream metadata (`request_preparer.py:1025-1027`) and the request model (`core/turn_request.py:294`). **No code consumes it** (grep: no other reader).
- Edit leaves the original turn and its events intact on the sibling branch.
- Only `delete_turn_by_message` removes `turns` and `turn_events` rows.
- The `TurnEventJournal` abstraction is unused in production (R3 M1). Recovery tests act on the coordinator and store path, and they pass (§5).

### 3.4 Effects on learning evidence and side effects from the abandoned branch

[code] [inference] Nothing in the learning, practice, memory, journal, course or cron stores reacts to a regenerate, edit or turn delete:
- `delete_turn_by_message` cleans only attachments (`sessions.py:916-933`).
- Regenerate deletes one message row.
- Mastery records carry `session_id` and `turn_id`: `LearningEvidence`, `MasteryInteraction`, `MasteryEvent` and the teaching profile (`learning/models.py:196-197, 376-377, 395-396`; `teaching.py:91`). The only turn-keyed read releases `mastery_path_leases` (`learning/storage.py:2111-2120`). No query filters evidence by turn liveness.

So answers, Mastery interactions, practice receipts, `write_memory`, journal entries, course notes and cron jobs created during an abandoned branch **remain authoritative**. Their turn may be deleted, superseded or on a non-selected branch. The memory consolidator also ingests edited-away branches (M-4). Session deletion detaches Mastery path membership (`learning/storage.py:1975-2000`), but it does not withdraw evidence.

[decision pending] The design must say whether branch abandonment is a **withdrawal** (R6 §5 vocabulary) for evidence and memory, or just a display choice. If it is a display choice, the design must state that learning evidence is turn-independent.

---

## 4. Files and knowledge retrieval (closes L7)

| Source kind | Identity and version | How it enters a turn | On deletion | Learning-side effect |
|---|---|---|---|---|
| Chat attachment | `at-<attachment_id>`. `extracted_text` is persisted **inside the message row** at upload (`source_inventory.py:482-523`). No content version. | Fresh: full preview. Later turns on the same branch: a historical row and the full text through the Context Investigator (`source_inventory.py:1-27, 446-523`). | `DELETE` turn or session removes the stored blobs (`sessions.py:926-931, 866`). Text stays in surviving message rows, so on other branches the content survives the "deletion" [inference]. | None |
| File library | `file_id`; soft delete with `is_deleted=1` and restore (`api/routers/file_library.py:148-169`) | Via attachments, KBs or topic sources | Soft delete only | None |
| Knowledge base | `kb_name` / KB id, resolved per call through `resolve_for_rag` (`multi_user/knowledge_access.py:337-345`). **No index or document version** is pinned on the turn. | `knowledge_bases` selection → RAG tool. Each query also writes an L1 `kb/query` trace (`rag/service.py:231-247`). | File delete calls `pipeline.remove_document` and removes visual assets (`api/routers/knowledge.py:3302-3335`). KB delete calls `manager.delete_knowledge_base` (`:3338-3355`). Neither notifies learning or memory (grep). | Topic sources keep `available=1` (below). |
| Notebook record | `nb-<record_id>`. **Re-resolved live** each turn (`source_inventory.py:525-560`). No version. | Notebook references | `DELETE /notebooks/...` (`notebook.py:306, 375`); a missing record silently drops from later manifests [code] | A study-review practice pin is withdrawn when its notebook entry is deleted (R4; test passed, §5) |
| Reading material | `material_id` + **content revision** + locators. Text is re-resolved from `ReadingStore`; deleted materials and unknown revisions **fail closed** (`reading/references.py:1-8, 98-119`). Regenerate restores `reading_material_revision` (`request_preparer.py:1343-1347`). | Reading references | `delete_material` with shared-content handling (`api/routers/reading.py:1177-1200`). Learner policy blocks deletion of assigned material (`multi_user/learning_access.py:142-150`). | Reading progress is separate (R4 §1.3) |
| Mastery topic source | `mastery_topic_sources(source_id, kind, external_id, available, …)`, rewritten wholesale on topic save (`learning/storage.py:338-362`) | Lesson grounding: `lesson_evidence.py:225-245` refuses an unavailable source and resolves KBs through `learning_source_access` | **`available` becomes 0 only when grounding fails during route generation** (`learning/topic_generation.py:180-192, 225-236`; `topic_materials.py:120, 142`). No delete path flips it (grep: no other writer). | See below |

**Consequence for offers and review pins.** [code] [inference]
- Due-review offer signals require `available_sources ⊇ topic_source_ids` (`app/learning_offer_signals.py:54-63`, reading `learning/storage.py:1687-1740`).
- Study-review admission requires `sources_available` (`app/study_review_learning_source.py:62-71`, from `storage.py:1745-1781`).

Deleting a KB or KB file does not change `available`. So a Study Suggestion for that objective is still offered, and a private study review can still be admitted. The failure surfaces only when a lesson actually resolves the KB (`lesson_evidence.py:238-245`, "A selected material is unavailable").

Offers are revalidated by `signal.revision` and `evidence_id` at evaluate and at accept (`app/learning_offers.py:220-247, 404-412`). Those values come from Mastery and Practice state, not from file state. Practice-derived pins are the exception: deleting the notebook entry withdraws them [test-run].

[decision pending] Either:
- source deletion must publish a withdrawal that flips `available` and gates offers and pins; or
- availability must be computed at read time.

---

## 5. Test re-runs (closes R7 §2.1 stale tags)

**Command.**

```
cd /home/user/UCI && export DEEPTUTOR_HOME=$(mktemp -d) && timeout 300 python -m pytest <file> -q -p no:cacheprovider
```

The responsibility files also need `--require-qualified-storage --confcutdir=tests/responsibility`. Each file got a fresh home.

| Claim previously tagged [test-exists] | Test file (selected cases) | Result |
|---|---|---|
| R3 V0: waiting-turn recovery or orphan reap | `tests/app/test_waiting_turn_recovery.py`: zombie waiting turn reaped on submission; a live lease blocks the reap; terminal turns untouched; live owner still receives replies | **4 passed** |
| R3 V0: blocked session reclaims itself | `tests/app/test_blocked_session_reclaims_itself.py`: a parked turn with an expired lease is reclaimed; an executing turn is left alone | **6 passed** |
| R3 V0: journal recovery | `tests/runtime/coordination/test_journal_recovery.py`: unflushed events preserved and marked retryable; wrong-user repository does not acknowledge an expired turn | **3 passed** |
| R3 §5: cron | `tests/services/cron/test_cron_service.py` (17 cases: schedule parsing, add/list/cancel persist, owner scoping, two instances observe changes, one-shot removal, failed run) | **17 passed**. **No test covers cancel during `on_job`**, so the rearm defect (R3 V4, R5 §2b) has no regression test. |
| R4: Continue targets | `tests/api/test_continue.py`: exact revisions and anchor; exact branch with recovery; review projection hides a revocation; reopens guided progress and a due check without clues; due check stays in Continue | **6 passed** |
| R4: offer pin not consumed | `tests/api/test_learning_offers.py::test_prepare_review_pins_the_exact_offer_without_consuming_it`, plus shadow/visible separation and a failed recheck that hides titles | **9 passed** |
| R4: deletion withdraws the pin | `tests/responsibility/test_study_review_source.py::test_deleted_selection_and_confirmed_soft_delete_are_withdrawn`; `test_study_review_learning_source.py::test_withdrawn_mastery_pin_loses_access_to_derived_content` (parametrised) | **8 passed** |
| §3: edit fencing | `tests/services/session/test_submission_replacement.py`: delayed original fenced; single winner; no cross-workspace replacement | **4 passed** |
| §1: memory store and adapters | `tests/services/memory/test_store.py`, `test_snapshot_adapters.py`, `tests/api/test_memory_router_contract.py`, `tests/services/partners/test_partner_memory_tools.py` | **16, 10, 24 and 10 passed** |

**Total: 117 passed, 0 failed.** R5 already ran `test_study_review_guidance.py` (part of its 225-pass batch). R4's guided-review route claims therefore move to [test-run] by R5.

These passes are **L2 only**. They use in-process stores and stubbed models.

Grep finds no test that asserts:
- L2 re-consolidation of a changed session (M-1; disproved by the synthetic run);
- memory or evidence withdrawal on source deletion (M-2, §4);
- consumption of `superseded_turn_id` (§3.3).

---

## 6. Corrections and carry-forward

1. **Supersede R4 §1.4 "Memory" [doc: spec]** with §1.1 here. The spec's three-layer description omits rows D–I.
2. **Restate R6 M5** as "seven writers, six mechanisms; D11 holds only in N7, which cannot reach Chat" (§1.4).
3. **Re-tag stale claims.**
   - R3 V0 (all three files) → [test-run] (§5).
   - R4 offer-pin, withdrawal and Continue claims → [test-run].
   - R3 §5 cron behaviour stays [synthetic-run] because the suite has no rearm test.
4. **Add to the design's open questions**:
   - M-1: the seen-set bug blocks correction propagation.
   - M-6: no learner gate on memory writers.
   - §3.4: branch abandonment vs evidence.
   - §4: `available` is never recomputed on deletion.
5. **Limits of this report.**
   - PocketBase session, branch and deletion behaviour was not traced.
   - The partner relationship-memory delete path is inferred, not run.
   - No L3 evidence was gathered.
   - The synthetic probe stubs the LLM, so it shows selection behaviour, not extraction quality.
