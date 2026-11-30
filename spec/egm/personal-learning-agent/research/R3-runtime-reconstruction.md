# R3 — AVEN runtime and system ownership at HEAD

**Scope.** Reconstruction of process lifecycle, identity, interactive admission, turn durability, background work, storage, deployment and layering for the personal-learning-agent architecture. Read-only investigation.
**Revision analysed.** `d5c45ac9847825fe6f66d95a0bcca4561b3591bd` (branch `work`) = code at `b63d235e9` + handoff docs. Audit baseline `e796dd104a`. `git diff --stat e796dd1 HEAD -- deeptutor deeptutor_cli scripts` touches only 8 files: `api/routers/{continue_targets,responsibilities,study_reviews}.py`, `services/responsibility/{ledger,study_review_guidance (new),study_review_ledger}.py`, `workers/synthetic_u2/run.py`, `scripts/verify_responsibility_slice.py`. **Every runtime, coordination, session, cron, partner, auth and container file is byte-identical to the audit base**, so audit line links for those files remain valid; the material post-audit change is guided review / unaided recall.
**Date.** 2026-11-25.

**Evidence tags.** [code] read at HEAD · [test-run] executed here · [test-exists] present, not run · [doc] spec/audit only · [inference] reasoning from code · [synthetic-run] an isolated script I wrote in the scratchpad that imports product modules and exercises them (no product edits). Three evidence levels are kept apart throughout: *affordance exists* (route/UI/flag), *controlled/fixture receiver passes*, *live capability in a deployed topology*. Nothing in this report reached the third level.

**Test environment limit (gap).** The local interpreter (CPython 3.13.18, SQLite 3.53.1) lacks `httpx`, `fastapi`, `pytest-asyncio`, `loguru`, `pydantic_settings`. `tests/conftest.py` imports `httpx`, and `pyproject.toml` sets `--strict-config` with `asyncio_default_fixture_loop_scope`, so **no repository pytest file could be collected** (`python -m pytest tests/app/test_waiting_turn_recovery.py ...` → `ModuleNotFoundError: No module named 'httpx'`; cron tests → same). Packages were not installed (rule). I substituted (a) `python scripts/check_architecture.py` (stdlib-only) and (b) three synthetic scripts that load stdlib-only product modules directly. Results in §"Verification runs".

---

## 0. Ten-line summary

1. One FastAPI process = one `ApplicationContainer` (capability registry, `TurnEngine`, store provider, coordinator, `ResponsibilityOwner`, `StudyReviewService`, `LearningOfferService`) built at lifespan start; singleton services (Partners, cron, GitHub/web-source sync, turn recovery) run only under a coordinator **leader lease** via `BackgroundLeaderSupervisor` [code].
2. Chat turns have durable identity (SQLite `turns`/`turn_events`, fencing token, one-active-turn unique index) and a lease in a **coordinator** (in-process memory, or Redis). Turn **replay** is real; **suspended execution resumption is not**: a lost coroutine (incl. one parked on `ask_user`) is failed `worker_lost`, retryable, and the user regenerates [code].
3. In the default single-process memory topology, a crash erases all lease evidence; the periodic recovery pass then has nothing to recover, so orphan `running` rows are only reaped **when the next message in that session is admitted** (request-time reclaim) [code + synthetic-run].
4. Legacy cron **does rearm a recurring job cancelled while it is executing** (`_run_job` upserts after the callback) [synthetic-run]; cron chat jobs also bypass the interactive model-grant, tool-whitelist and learning-policy gates, carry no workspace id, and write to SQLite even when PocketBase is the session store [code].
5. Partners are process-global, admin-configured agents with a per-partner model, per-actor history only for linked accounts, process-local in/out queues, and a lazy start path (`/chat`, `/chat/execute-stream`, `/ws/partners/{id}`) that bypasses the leader in multi-worker mode [code].
6. The only post-chat durable work paths with checkpoints, attempt fencing and bounded retries are the **Private Study Review ledger** (stage-level resume) and the **responsibility owner** (evaluation/inspection only, default off) [code + synthetic-run].
7. Both pilot services and the responsibility owner require native auth (not PocketBase), exactly one backend worker, no reload; they reject `preset == "learner"` and any `learning_policy` grant — i.e. the student population [code].
8. Guided review (post-audit) stores practice answers, scheduled recall `due_at` and the unaided check answer only in `study_review_guidance` inside `study-reviews-v1.sqlite3`; nothing reaches native Mastery/Practice evidence [code].
9. Roles `teacher`/`student` exist as labels only; "only admin elevates". Teacher-like authority today is the explicit **guardian** record (`assign_materials`, `manage_restrictions`, `view_reports`, `reset_credentials`) [code].
10. `TurnEventJournal` — named by the spec and audit as the live publication path — is **not used in production**; publication/persistence is `TurnLifecycle._publish_live_event` + `_flush_buffered_events` [code].

---

## 1. Process startup and shutdown

### 1.1 Import-time side effects (before lifespan)
- `deeptutor/api/main.py:22-24` — `ensure_runtime_settings_files()`, `export_runtime_settings_to_env(overwrite=True)`, `configure_logging()` run at module import [code]. `deeptutor/services/auth.py:39-59` reads auth settings once at import (`AUTH_ENABLED`, `POCKETBASE_ENABLED = bool(pocketbase_url) and AUTH_ENABLED`) and loads/creates `AUTH_SECRET` from identity storage when native auth is on [code]. Consequence: auth mode is frozen per process; changing it requires restart [inference].

### 1.2 Lifespan start order (`lifespan`, `main.py:107-148`; `_running_application`, `main.py:173-392`)
| # | Step | Citation | Failure behaviour |
|---|---|---|---|
| 1 | `app.state.ready=False`; `validate_tool_consistency()` (capability manifests vs `ToolRegistry`) | `main.py:114-117`, `47-71` | raises → startup aborts [code] |
| 2 | `get_application_container()` → `ApplicationContainer.build()` (coordination settings validated, Memory or Redis coordinator, `worker_id = host:pid:uuid8`) | `main.py:126`; `app/container.py:333-350` | invalid settings raise `RuntimeConfigurationError` [code] |
| 3 | `StreamRegistry()` for responsibility SSE | `main.py:128-131` | — |
| 4 | `container.start()`: coordinator `health()` must be true, then `responsibility_owner.start()` (no thread when mode `off`) | `container.py:352-364`; `services/responsibility/owner.py:321-330` | coordinator down → "refusing to start" (fail-closed) [code] |
| 5 | Private responsibility worker listener on 127.0.0.1, only if `owner.handoff_enabled` | `main.py:151-163,175` | port conflict raises → app fails closed [code] |
| 6 | Install knowledge progress ports | `main.py:176-183` | — |
| 7 | `run_startup_data_migrations()` — legacy chat import, workspace preference upgrade, legacy session bindings, for admin + every local user | `main.py:184`; `container.py:526-551` | per-user `WorkspaceError` recorded as skipped [code] |
| 8 | `study_reviews.start()`, `learning_offers.start()` — **in every worker process**, not leader-gated; both no-op unless `NativeResponsibilityAccess.enabled()` | `main.py:185-186`; `app/study_review.py:333-335`; `app/learning_offers.py:177-179` | — |
| 9 | `reconcile_linked_assessments()` (learning) | `main.py:206-212` | logged only |
| 10 | `get_llm_client()` warm-up; `EventBus.start()` | `main.py:216-231` | warning only |
| 11 | Cron change notifier → `submit_background_command(CRON_RELOAD)` | `main.py:320-338` | logged |
| 12 | `BackgroundLeaderSupervisor(start=[partners, cron, github_sync, web_source_sync], stop=[...], recovery_callback=container.recover_once, control_callback=_handle_background_command)` and `.start()` | `main.py:340-363`; `runtime/background_leader.py:22-56` | leader loop retries election every 1 s [code] |
| 13 | `ping_pocketbase()` (warning only), v1 memory migrations | `main.py:365-390` | warning only |
| 14 | `app.state.ready=True` | `main.py:392` | `/health/ready` also requires `coordinator.health()` (`main.py:894-904`) |

### 1.3 Leader supervisor semantics (`runtime/background_leader.py`)
- Election: `acquire_leader` → on success start heartbeat (`renew_leader` every `renew_interval_seconds`, default 10 s) and run all start callbacks (`:71-82`, `:131-150`). Loss of renewal sets `_leadership_lost`; `_while_leader` cancels in-flight operations (`:152-176`), then `_lose_leadership` stops services and releases the lease (`:107-118`) [code].
- Each loop: drain background commands from the coordinator stream with leader-fenced acknowledgement (`:178-188`), run `recovery_callback` every `recovery_interval_seconds` (default 10 s) (`:86-89`) [code].
- Memory coordinator: the single process always becomes leader; Redis: exactly one worker across processes [code: `coordination/memory.py:223-229`; `redis.py:127-139`].

### 1.4 Shutdown order
1. Outer `finally` (`main.py:136-142`): `ready=False`; close worker listener; `streams.close()`; `learning_offers.close()`, `study_reviews.close()` (task cancel), `responsibility_owner.close()` (thread join) [code].
2. `_running_application` post-yield (`main.py:396-450`): clear progress ports; `background_supervisor.close()` (cancel loop → stop partners/cron/sync → release leader) ; `container.close()` → `runtime_registry.close(drain_timeout_seconds=60.0)` → `coordinator.close()` (`container.py:366-375, 265-275`); MCP shutdown; close LLM provider pool and agentic client pool; `EventBus.stop()` [code].
3. In-flight chat turns: `TurnLifecycle.close` stops admission, signals subscribers, sets `execution.shutdown_requested`, waits up to 60 s, then cancels (`services/session/turns/lifecycle.py:73-108`). The executor then persists `failed` / `server_shutdown` / `retryable=True`, keeping partial answer text (`turns/executor.py:1381-1394`) [code].
4. Cron job in flight when leadership is lost or shutdown: `CronService.stop()` cancels the timer task (`services/cron/service.py:321-329`); `CancelledError` is not caught by `_run_job` (`:367-376` catches `Exception`), so no run record and no `next_run_at` advance → the job re-fires on the next leader (at-least-once) [code + inference].
5. Study review in flight: `close()` cancels the task; `_work` does not catch `CancelledError`, so no `finish`; the attempt's 180 s lease expires and the next claim resumes from the last checkpoint (`app/study_review.py:31-33, 337-375`) [code + synthetic-run].
6. Edge: if the lifespan body raises after `yield`, `_running_application`'s post-yield code (incl. `background_supervisor.close()`) is not executed because it is not in `try/finally`; only `container.close()` runs from `except BaseException` (`main.py:143-148`) [code/inference — minor].

---

## 2. Authentication, account, workspace and session identity

### 2.1 Modes
| Mode | Selector | Principal | Citation |
|---|---|---|---|
| Auth disabled (default) | `auth.enabled=false` | Every request → `local_admin_user()` | `api/routers/auth.py:425-444,472-475`; `multi_user/paths.py:98-104` [code] |
| Native auth | `auth.enabled=true`, no PocketBase URL | HS256 JWT (`uid`,`sub`,`role`, optional device claims) from `Authorization` or `dt_token` cookie; WS via `?token=` or cookie | `services/auth.py:43-59,286`; `auth.py:398-424,572-616` [code] |
| PocketBase auth | `auth.enabled=true` + `integrations.pocketbase_url` | PocketBase auth-refresh, cached | `services/auth.py:49-53,353-414` [code] |

### 2.2 Identity objects
- `CurrentUser(id, username, role, scope: UserScope)`; `Role ∈ {admin, teacher, student, user}`; `AccountPreset ∈ {standard, learner, custom}` is a configuration preset, explicitly "not a third identity role"; "authorization itself stays least-privilege — only 'admin' elevates" (`multi_user/models.py:9-56,58-86`) [code]. A grep of `deeptutor/` for `"teacher"`/`"student"` role checks finds no authorization branch on those roles [code].
- `UserScope(kind ∈ {admin,user}, user_id, root)`; admin root = `<home>/data`, user root = `<home>/data/users/<id>` (`multi_user/paths.py:36-39,94-112`) [code].
- Installed per request in a `ContextVar` (`multi_user/context.py:14-28`); `get_current_user()` **falls back to local admin** when unset (`:22-23`) — background code that forgets `user_context()` silently runs as admin [code]. `_resolve_owner` documents the same fallback for CLI/background (`paths.py:175-204`).
- Learning accounts: effective `learning_policy` from grant or `preset == "learner"` (`multi_user/learning_access.py:15-34`); `require_learning_surface` is a second-stage default-deny guard mapping URL prefixes to surfaces `chat|reading|books` (`auth.py:681-776`), applied as `_auth` to most routers (`main.py:677`) [code]. Turn payloads pass through `apply_learning_policy` only in `TurnRequestPreparer` (`turns/request_preparer.py:399-401`) [code].
- Guardians: `data/system/guardians.json`, permissions `assign_materials, manage_restrictions, view_reports, reset_credentials` (`multi_user/guardians.py`) — the only teacher-like delegation primitive [code].

### 2.3 Workspace
- `WorkspaceScope(workspace_id, account_root, content_root, archived)` in a `ContextVar` (`services/workspace/context.py:22-34`). Resolved from header `x-deeptutor-workspace` or query `dt_workspace` (conflict → 400), management prefixes (`/api/settings`, `/api/auth`, `/api/multi-user`, `/api/task-board`) force the account default scope (`auth.py:499-562`) [code].
- `""` / built-in `general` = account default workspace; other ids validated against the account's workspace catalog (`workspaces.sqlite3`) and must be `kind == "workspace"` (`workspace/context.py:65-81`) [code].
- Archived workspace → writes refused (`auth.py:540-545`; `request_preparer.py:152-153`) [code].
- **Workspace activity lease**: every non-management HTTP request and every turn task holds a shared SQLite read transaction on `<account runtime_state>/workspace-activity.sqlite3`; maintenance takes `BEGIN EXCLUSIVE` (`services/workspace/activity.py:1-35`; `auth.py:546-560`; `request_preparer.py:1112-1119`) [code]. This is a cross-process *maintenance exclusion*, not an ownership lease.

### 2.4 Session and turn identity
- Session store per **(account, workspace)**: SQLite file `chat_history.db` under the scoped path service (`services/path_service.py:134-135, 516-521`; `sqlite_store.py:5067-5072`); PocketBase store keyed by `url#workspace=<id>` + owner (`services/session/scope.py:29-36`) [code].
- `session_id` (row in `sessions`), `turn_id` = `turn_<ms>_<hex10>` minted at admission (`request_preparer.py:837`), `client_submission_id` (browser idempotency key, `turn_submissions` table), message ids with `parent_message_id` for edit branches (`sqlite_store.py:306-321, 356-362`) [code].
- WebSocket guarded mode pins `expected_principal` and `expected_workspace` for the socket lifetime (`api/routers/unified_ws.py:53-79`) [code].

### 2.5 Background identity reconstruction
- `NativeResponsibilityAccess.current_account(account_id, workspace_id)` re-reads the native identity record and grant, rebuilds `CurrentUser`, enters `user_context` + `data_activity` + `workspace_context`, and rejects disabled, `preset=="learner"` or `learning_policy` accounts and archived-for-write workspaces — **token-free** (`app/container.py:185-232`) [code]. Foreground `current(proof)` additionally re-decodes the original JWT and rejects device credentials (`:80-149`) [code]. This is the strongest existing "act later on behalf of a user" seam.
- Cron restores only `user_id` + `is_admin` (`services/cron/executor.py:132-144`); web-source sync restores owner by id (`services/web_source/scheduler.py:216-226`) [code].

---

## 3. Interactive admission, model selection, tools and capabilities

### 3.1 Container wiring
`ApplicationContainer.__init__` (`container.py:282-331`): `CapabilityRegistry(get_capability_catalog())` with `load_builtins()` + `load_plugins()`; `TurnEngine(capability_registry)`; `StoreProvider.get()` → `get_session_store()` (PocketBase if configured else scoped SQLite: `services/session/__init__.py:15-37`); `RuntimeRegistry` caching one `TurnRuntimeManager` per `StoreScope.cache_key` (`container.py:240-278`); `TurnApplicationService(store_provider, runtime_registry, coordinator)` [code].

`TurnRuntimeManager` is a mixin composition: `TurnRequestPreparer, TurnContextAssembler, LearningTurnAdapter, TurnExecutor, TurnLifecycle, SessionTitleService` (`services/session/turn_runtime.py:26-34`). A legacy `get_turn_runtime_manager()` builds one **without coordinator** (`:43-52`); no production caller found by grep [code].

### 3.2 Admission sequence (`TurnApplicationService.start_turn`, `app/service.py:147-278`)
1. `@workspace_writer`; if no workspace scope and payload names one, re-enter under `workspace_context` (`:155-162`).
2. Narration and guarded-explainer variants require store seams (`reserve_submission`, `begin_explainer_turn`, …) — SQLite only (`:163-209`).
3. Submission reservation (`reserve_submission(client_submission_id, digest, session_id)`) and duplicate short-circuit to the prior non-failed turn (`:210-224`) [code].
4. `runtime.start_turn(payload)`; on `ActiveTurnConflict`, return the prior submission's turn if any, else `_reclaim_unowned_active_turn` and retry once (`:225-236`) [code].
5. Non-guarded: preferences and `workspace_dependencies` are written in **two further separate store calls** after admission (`:240-278`) — not atomic with the turn row [code].

### 3.3 Preparer (`TurnRequestPreparer.start_turn`, `turns/request_preparer.py:142-1158`)
- Archive check, `TurnRequest` validation, selection-tutor forcing `chat` with no tools (`:148-195`).
- Session ensure + conversation-level preferences (language override, lesson mode, persona, skills, MCP) (`:211-561`).
- Learning policy (`:399-401`), learning mode (`:563-565`).
- **Model selection** `resolve_turn_model_selection` (`:566-570`; `turns/model_selection.py:6-69`): explicit selection filtered through `apply_allowed_llm_selection`; for non-admin with none, pin the first granted-and-available LLM or fail "No LLM model is assigned"; validate against catalog merged with owner-bound personal profiles [code].
- **Tools**: back-fill from saved optional-tool settings; intersect with admin per-user whitelist `allowed_optional_tools()` — commented as "the single enforcement point for every capability's turn" (`:571-598`); auto-routed capabilities restrict to `manifest.tools_used` (`:599-611`) [code].
- **Lease then row**: `coordinator.acquire_turn(turn_id, "<coordination_scope>:<session_id>", owner_id)` → `None` ⇒ `ActiveTurnConflict` (`:836-844`); then `store.begin_turn(..., turn_id, owner_id, fencing_token)` (or `create_turn` if no coordinator) (`:905-918`) inside SQLite `BEGIN IMMEDIATE` with partial unique index `idx_turns_one_active_session` on `status IN ('queued','running','waiting_input')` (`sqlite_store.py:1542-1600, 666-675`) [code].
- Mastery path lease and card-answer commit before the task starts (`:961-1009`); SESSION event published; regenerate deletes the old assistant message only after admission (`:1094-1107`); then under the runtime lock: acquire workspace activity, `asyncio.create_task(_run_turn)`, `create_task(_coordinate_execution)` (`:1108-1126`) [code].

### 3.4 Execution
- `TurnExecutor._run_turn` (`turns/executor.py:139-1613`) builds history, attachments, memory/journal/task-board context, learner profile prompt (`:603-610` of preparer feeding executor), activates the per-turn LLM config `activate_llm_selection(payload["llm_selection"])` (`executor.py:560`), and iterates `self.turn_engine.execute(context)` (`:1088`) [code].
- `TurnEngine.execute` → new `ChatOrchestrator(capability_registry)` per turn (`runtime/turn_engine.py:21-32`). Orchestrator picks `context.active_capability or "chat"`, unknown → terminal error+DONE, runs the capability in its own task on a per-turn `StreamBus`, cancels it if the consumer stops, then publishes `CAPABILITY_COMPLETE` to the global `EventBus` (`runtime/orchestrator.py:63-250`) [code]. A grep found **no production subscriber** registered on `EventBus` — completion events are effectively unobserved [code/inference].
- Tool composition inside capabilities: `compose_enabled_tools` = user toggles ∩ optional whitelist, conditional mounts (KB→`rag`, etc.), capability-owned tools, always-on `write_memory, learning_status, learning_update, web_fetch, github, ask_user, cron`; knowledge-exclusive mode = owned + `ask_user` (+ `rag` for co-selected KBs) (`agents/_shared/tool_composition.py:174-277`) [code].
- `cron` tool owner is injected server-side from the turn context: `{kind:"chat", user_id, is_admin, session_id, language}` or partner routing (`agents/loop/pipeline.py:1425-1453`) — **no workspace_id** [code].

### 3.5 Capability registry
`CapabilityRegistry` resolves turn capabilities and loop extensions, lazy-loaded from the catalog plus plugins (`runtime/registry/capability_registry.py:57-224`); the spec counts 11 built-in turn capabilities and 15 loop extensions [doc: `spec/README.md`]. A second, process-global registry/engine exists: `get_turn_engine()` (`turn_engine.py:59-66`) constructs `TurnEngine()` with no registry, so the orchestrator falls back to `get_capability_registry()` — used by cron and Partners [code].

---

## 4. Leases, journals, branching, replay and orphan recovery

### 4.1 Coordinator contract (`runtime/coordination/protocol.py:10-71`)
Turn leases (`acquire/renew/release/get_lease`, `list_expired_turn_ids`, `acknowledge_expired_turn`), per-turn event stream (`publish_event` assigns `seq`, `read_events`), per-turn command stream with idempotent `command_id`, background command stream with leader-fenced ack, leader lease, `health`.
- Settings (`coordination/settings.py:18-69`): `lease_ttl_seconds=30` (min 10), `renew_interval_seconds=10` (< ttl), `recovery_interval_seconds=10`, `stream_retention_seconds=86400`; `backend_workers>1` requires `backend=redis` [code].
- **Memory** (`memory.py:13-262`): dicts in process; fencing counter starts at 0 per process; `list_expired_turn_ids` only knows turns acquired in this process (`:90-96`) [code].
- **Redis** (`redis.py`): Lua scripts for atomic lease (session key + turn key + `leases:turns` ZSET), event publish (`INCR` seq, `HSET` payload, `XADD`, `EXPIRE retention`), deduped commands (`SET NX EX`), leader (`INCR` fence) (`redis.py:20-180, 218-560`). Compose runs Redis with AOF `everysec` (`docker-compose.yml:30-40`) [code].

### 4.2 Lease renewal and loss
`TurnLifecycle._coordinate_execution` (`turns/lifecycle.py:228-303`) polls commands every 100 ms (`cancel` → cancel task; `submit_user_reply` → local queue; `user_input` → StreamBus) and renews every `min(10, ttl/3)` s. Renewal failure or coordinator exception sets `lease_lost` and cancels the task; executor then **writes nothing further** ("leader recovery preserves the shared stream and writes worker_lost") (`executor.py:1381-1386`) [code]. Admission-phase renewal exists only for guarded explainer admission (`request_preparer.py:846-874`) [code].

### 4.3 Event persistence (actual path)
- `TurnLifecycle._publish_live_event` (`lifecycle.py:655-702`): publish to coordinator (assigns `seq`), append to in-memory `execution.events`, fan out to local subscriber queues; DONE or ≥25 unpersisted events → synchronous `_flush_buffered_events`; otherwise a background `_flush_live_prefix` retries every 0.25 s (backoff to 5 s) (`:704-721`) [code].
- `_flush_buffered_events_once` → `store.append_events(turn_id, pending, fencing_token)` in one `BEGIN IMMEDIATE` transaction; fencing mismatch → `RuntimeError("Turn lease lost")`; existing `(turn_id, seq)` with different content rejected (`sqlite_store.py:1995-2060`) [code].
- **DONE is never shown to a local subscriber before the prefix is durable** (comment `lifecycle.py:688-692`) [code]. Crash-loss window: events published but not flushed (≤ ~0.25 s or <25 events) survive in Redis (24 h retention) but are lost in memory mode [inference].
- `TurnEventJournal` (`coordination/journal.py`) implements the same semantics but is referenced only by `coordination/__init__.py` and `tests/runtime/coordination/test_journal_recovery.py` [code — grep].

### 4.4 Terminal transition
`store.transition_turn(turn_id, status, expected_status, fencing_token, ...)` — CAS on status and fencing token in `BEGIN IMMEDIATE`; terminal states are sticky (`sqlite_store.py:1900-1945`) [code]. Statuses: `queued, running, waiting_input, completed, failed, cancelled`; failure codes include `worker_lost`, `server_shutdown`, `rejected`, `migration_duplicate_running` [code].

### 4.5 Branching and regeneration
Messages form a tree via `parent_message_id` (siblings = alternate branches) (`sqlite_store.py:306-321`); `regenerate_last_turn` (`request_preparer.py:1160`), `replace_submission` for edited messages with retirement/fencing of the obsolete submission (`app/service.py:34-96, 113-145`) [code]. Branch-scoped source inventory exists (`services/session/source_inventory.py`) [doc/audit].

### 4.6 Replay (what a reconnecting client gets)
`TurnApplicationService.subscribe_turn` (`app/service.py:326-440`): durable `store.get_events(turn_id, after_seq)` first, then coordinator live tail; if no live events and no lease, re-read store; post-DONE tail allowed up to `_POST_DONE_MAX_SECONDS=30` while lease exists; a terminal row with no DONE in the journal gets a synthesized DONE [code]. `check_active_turn` reports `"recovering"` when a row is active but has no lease (`:454-466`) [code].
- Consequence: a subscriber to a `running` row whose owner died and whose lease evidence vanished (memory mode restart) **polls every 100 ms indefinitely** until something terminates the row [inference from `:404-440`].

### 4.7 Orphan recovery — two mechanisms
| Mechanism | Trigger | Scope | Writes | Citation |
|---|---|---|---|---|
| Periodic leader recovery | Every 10 s on the leader: `container.recover_once()` iterates admin + every **native** user (`list_user_info`) × every workspace dir, builds `TurnRecoveryService(coordinator, store)` per store scope | Only turn ids the coordinator lists as expired | publish error+DONE (`worker_lost`, retryable) to coordinator, append all coordinator events to store under the row's fencing token, CAS → `failed`; acknowledge only when the owning repository is found | `container.py:377-449`; `coordination/recovery.py:25-101` [code] |
| Request-time reclaim | `ActiveTurnConflict` on start or regenerate | Rows of that session in `queued/running/waiting_input` with **no live lease** | CAS → `failed`/`worker_lost`, append error+DONE, publish best-effort; caller retries admission once | `app/service.py:225-236, 280-292, 604-715` [code] |

- Memory mode after a crash: new coordinator has no record → periodic recovery lists nothing; only request-time reclaim (next message in that session) or an explicit user reply (`submit_user_reply` reaps synchronously when no lease, `:575-602`) clears the row [code + synthetic-run §V2].
- Redis mode: expired ZSET entries survive the process, so the new leader recovers them — provided the user is in `list_user_info()`. PocketBase-authenticated users are not obviously in that list [inference; open question].

### 4.8 Replay vs suspended-execution resumption — verdict
- **Chat turns: replay only.** The coroutine, in-flight provider call and tool call die with the process. `ask_user` parks the coroutine on a process-local `asyncio.Queue` registered in `_reply_queues` (`executor.py:185-221`); after owner loss the row becomes `failed/worker_lost` ("resend your answer as a new message", `service.py:667`). Persisted events let the UI re-render the question card, but the answer cannot reach a new process [code]. Cross-worker reply is acknowledged at enqueue (Redis command) even when no waiter exists; the owner then cancels the turn (`lifecycle.py:251-279`) [code; test-exists `tests/app/test_multiworker_turn_reply_after_queue_drop.py`].
- **Private Study Review: stage-level resumption.** Ledger checkpoints phase (`reading→drafting→verifying→verified`) and the draft; a new claim after lease expiry resumes at `verifying` if a draft exists; the stale holder's writes are rejected; max 3 attempts then `failed/attempts_exhausted` (`study_review_ledger.py:669-760, 909-963`) [code + synthetic-run §V3]. Model calls inside a stage are repeated on resume (reservation per stage) [inference].
- **Responsibility owner**: owner-mediated assignments with fenced leases and original command identity; re-offer after expiry only for owner-mediated kinds [doc: `spec/backend/core-workers.md`; code `services/responsibility/owner.py`].

---

## 5. Background and scheduled work

| Unit | Admission / owner | Durability | Idempotency | Failure / restart | Citation |
|---|---|---|---|---|---|
| **Legacy cron** | Model calls always-on `cron` tool; owner injected server-side; `CronService` singleton anchored at admin workspace; scheduler runs only on leader | `data/workspace/cron/jobs.sqlite3` (`cron_jobs`, `cron_meta.revision`) | Job id random; **no run/occurrence id**; run history last 10 in payload | Executes inline, sequentially, in leader loop; state written **after** the run; cancel during run → **rearmed** by `upsert`; shutdown mid-run → re-run (at-least-once); expired one-shots dropped at start; missed recurring runs coalesce to one | `tools/cron_tool.py:76-110`; `services/cron/service.py:178-430`; `repository.py:164-210` [code, synthetic-run] |
| Cron chat job | `_execute_chat_job`: `user_context(owner)` **without workspace_context**; `get_sqlite_session_store()` (ignores PocketBase); global `get_turn_engine()`; `UnifiedContext` without `llm_selection` or tool list | Appends user+assistant messages to the session; no `turns` row, no events, no lease | none | Session in a non-default workspace resolves against the default workspace DB → "session no longer exists" [inference]; bypasses model grants, tool whitelist, learning policy, active-turn exclusion | `services/cron/executor.py:123-196` [code] |
| Cron partner job | `InboundMessage(sender_id="cron")` into running partner runner; skipped if partner not running | Partner JSONL history | none | `skipped` if partner stopped | `executor.py:77-120` [code] |
| **Partners** | `PartnerManager` per process; auto-start under leader; explicit start/stop/reload routed to leader via background commands when `backend_workers>1`; lazy start from `/api/partners/{id}/chat`, `/chat/execute-stream`, `/ws/partners/{id}` uses a process-local `asyncio.Lock` | Config + per-partner data under partners data dir; history `PartnerSessionStore` JSONL per session key, per **actor** if the channel sender is linked to an account, shared otherwise; runtime status `_runtime/status.sqlite3` (leader-written projection) | Per (actor, session_key) asyncio lock; no admission receipt | In/out `MessageBus` = two `asyncio.Queue`s (lost on crash); bounded final-message retries; model = partner config `llm_selection` + backup, activated before partner scope; turns use global `get_turn_engine()` | `services/partners/manager.py:480-505, 689-760, 1438-1456`; `partners/bus/queue.py:9-63`; `services/partners/runtime.py:274-299, 388-389, 420-545`; `api/routers/partners.py:136-211, 1633-1811` [code] |
| **Web-source sync** | Leader scheduler; per-source job | `data/system/web-source-sync.sqlite` | Claim with `lease_until` (60 s) + renewal task | `mark_interrupted/cancelled/failure/success`; owner rebuilt per job | `services/web_source/scheduler.py:19-39, 189-271` [code]; audit reports a short-lease renewal test failing [doc] |
| GitHub source sync | Leader; periodic `check_interval_s=3600` | Source state files | — | restarts with leader | `services/github_source/sync_service.py:19-68` [code] |
| KB indexing | Request-admitted; per-KB run journal | KB dir manifest/run journal | parser outputs reused | uncheckpointed chunk/embed restart | [doc: audit §5, `knowledge/indexing_run.py`] |
| **Study Suggestions** (`LearningOfferService`) | Every process, every 60 s or on `notify()`; pilot file `data/system/aven/learning-offers-pilot.json` (adult-confirmed members, active window) | `<workspace>/learning-offers-v1.sqlite3` per member | Versioned offers, dispositions | Per-member `current_account` recheck; errors isolated per member; **runs in every worker** (duplicate evaluation in multi-worker; store presumably tolerant) [inference] | `app/learning_offers.py:120-216` [code] |
| **Private Study Review** (`StudyReviewService`) | Explicit admission (`POST /api/study-reviews`, `/offers/{id}`) by an eligible adult; worker loop polls 2 s; one review at a time per process | `data/system/aven/study-reviews-v1.sqlite3` (`items, revisions, attempts, usage, receipts, guidance`) | `command_id` receipts with request fingerprint; replay returns original | lease 180 s, provider timeout 65 s/stage, ≤3 attempts, checkpoint resume, `fence_ineligible` on profile change, `retire_expired` scrubs content; requires `workers==1`, no reload, admissible SQLite | `app/study_review.py:31-33, 333-520`; `services/responsibility/owner.py:292-319`; `study_review_ledger.py` [code, synthetic-run] |
| Guided review / unaided recall (post-audit) | `GET/POST /api/study-reviews/{id}/guided` | `study_review_guidance` (phase `question→comparison→scheduled→checked→finished`, `due_at`, `check_answer`, `version`, `last_command`) | optimistic `version` + same-fingerprint replay | Due recall surfaced via `guided_targets` (Continue); **no write to Mastery/Practice**; scrubbed with review retention | `study_review_ledger.py:145-157, 505-631`; `api/routers/study_reviews.py:573-640`; `services/responsibility/study_review_guidance.py` [code] |
| **Responsibility owner** | Container-owned thread; `mode ∈ {off (default), inspection, evaluation}`; profile + operator files select levels (handoff, accounting, effects, U2, occurrences, memory, computer) | `data/system/aven/responsibilities.sqlite3` + `owner.lock` (kernel lock) + `evaluation.json` | Command receipts, fenced leases, exact decisions | Preflight: single worker, no reload, native auth, admissible SQLite; occurrences require an `occurrence_clock` the production container never passes → `occurrence_clock_unavailable` | `owner.py:204-440`; `config.py:110-200`; `container.py:291-304` [code] |
| Separately run workers | `python -m deeptutor.workers.{synthetic_planner,synthetic_effect_preparer,synthetic_u2}` over signed 127.0.0.1 listener | none (stdlib-only, audit-hook guard) | `command_id` + sequence | exit codes 64/70-73; evaluation-grade shared secret | `spec/backend/core-workers.md` [doc]; `.importlinter` `worker-isolation` [code] |
| EventBus | Process singleton queue | memory | — | no production subscribers found | `events/event_bus.py:61-130` [code] |

---

## 6. Storage map (code references only; `data/` was not read)

Paths are relative to runtime home `<H>` (`DEEPTUTOR_HOME` or install root; `runtime/home.py`). Admin root `<H>/data`, user root `<H>/data/users/<uid>`, system root `<H>/data/system` (`multi_user/paths.py:36-39`).

| Store | Location | Owner module | Contents | Durability / txn | If lost |
|---|---|---|---|---|---|
| Runtime settings | `<H>/data/user/settings/*.json` (system, auth, integrations, model_catalog…) | `services/config/runtime_settings.py` | worker count, auth, pocketbase_url, turn_coordination, responsibility_lifecycle, feature flags | atomic JSON writes | deployment reconfigured to defaults |
| Native identity | `<H>/data/system/auth/users.json`; auth secret | `multi_user/identity.py:43-46` | accounts, roles, presets, learner profile | file + lock | all logins/JWTs invalid |
| Grants | `<H>/data/system/grants/<uid>.json` | `multi_user/grants.py:21,163` | model/tool/MCP/learning_policy grants | file | access widens/narrows to defaults |
| Guardians | `<H>/data/system/guardians.json` | `multi_user/guardians.py` | guardian→learner permissions | file | delegation lost |
| Session handoff | `session_handoff.sqlite3` | `multi_user/session_handoff.py:35` | cross-device handoff | SQLite | in-flight handoffs |
| Workspace catalog | `<account runtime_state>/workspaces.sqlite3` | `services/workspace/catalog.py:61` | workspace ids, kind, archived | SQLite | workspaces unresolvable |
| Workspace activity | `<account runtime_state>/workspace-activity.sqlite3` | `services/workspace/activity.py:19` | none (lock only) | SQLite lock | nothing |
| **Chat sessions** | `<scope>/…/chat_history.db` per account×workspace | `services/session/sqlite_store.py` | `sessions, messages, turns, turn_submissions, turn_events`, Practice `notebook_entries`, `assessment_attempts`, reading quiz tables | WAL, `BEGIN IMMEDIATE`, fenced writes | conversations, turn journals, Practice items |
| PocketBase (optional) | external `pocketbase_url` | `services/session/pocketbase_store.py`; `scripts/pb_setup.py:162-280` | collections `sessions, messages, turns, turn_events, knowledge_bases` | separate remote reads/writes, no cross-collection txn (`pocketbase_store.py:384`) | same as above |
| Mastery | `<workspace>/learning/mastery/mastery.sqlite3` | `learning/storage.py:398` | paths, objectives, evidence, review schedule, path leases | SQLite | assessed progress |
| Reading | `<reading root>/_catalog.sqlite3` + files | `reading/catalog_store.py:62`; `reading/store.py:204` | materials, positions, annotations | SQLite | positions/highlights |
| Task board | `<account runtime_state>/task-board/tasks.sqlite` | `services/task_board.py:422` | cards, session links | SQLite | intents |
| Continue places | `<chat workspace>/continue.sqlite3` | `api/routers/continue_targets.py:83` | saved resume places | SQLite | resume pointers |
| Usage ledger | `<owner user root>/usage.sqlite3` | `services/llm/usage_ledger.py:40` | per-call usage | SQLite | cost history |
| File library | `library.db` | `services/storage/file_library.py:472` | artifacts | SQLite | artifact index |
| Memory | account memory files (trace/snapshot/L3) | `services/memory/*` | consolidated memory | files | continuity context |
| Learning offers | `<workspace>/learning-offers-v1.sqlite3` | `app/learning_offers.py:170-175`; `services/learning_offer_store.py` | offers, versions, dispositions | SQLite | suggestions history |
| Study reviews | `<H>/data/system/aven/study-reviews-v1.sqlite3` | `services/responsibility/study_review_ledger.py` (via `owner.study_review_ledger()`) | items, revisions, attempts, usage, receipts, guidance | SQLite STRICT tables, single process | reviews, guided progress, recall schedule |
| Responsibilities | `<H>/data/system/aven/responsibilities.sqlite3`, `owner.lock`, `evaluation.json`, operator files | `services/responsibility/ledger.py`, `owner.py` | tracked parents, revisions, receipts, assignments, effects, accounting | single-writer thread + kernel lock | tracked work, receipts |
| Cron | `<H>/data/workspace/cron/jobs.sqlite3` | `services/cron/repository.py` | job payloads + revision | SQLite | schedules |
| Partners | partners data dir: config, JSONL sessions, `_runtime/status.sqlite3` | `services/partners/*`; `partners/config/paths.py:21` | partner config, channel history, runtime status | files/SQLite | channels/history |
| Web-source sync | `<H>/data/system/web-source-sync.sqlite` | `services/web_source/scheduler.py:36-39` | jobs + leases | SQLite | sync schedule |
| Redis (optional) | `turn_coordination.redis_url`, prefix `deeptutor` | `runtime/coordination/redis.py` | leases, live events (24 h), commands, background commands, leader | AOF everysec in compose | live tails <24 h; expired-lease evidence → orphans need request-time reclaim |
| In-process | `MemoryCoordinator`, `_executions`, `_reply_queues`, Partner `MessageBus`, `EventBus`, provider pools, StreamBus registry | various | live state | none | all live work |

---

## 7. Deployment configurations and topologies

| Topology | How selected | Runs | Cannot run |
|---|---|---|---|
| **T1 Local single process, memory coordination, SQLite** (default) | `system.backend_workers=1`, `turn_coordination.backend=memory`, no `pocketbase_url`; `scripts/start_web.py` / launcher (`runtime/launcher.py:1451-1606`) or Docker `start-backend.sh` | Chat, all domain routes, cron, Partners, leader recovery (useless after crash, §4.7) | — |
| T1a + native auth | `auth.enabled=true` | **Only topology that can run Study Suggestions, Private Study Review, guided review and the responsibility owner** (plus pilot/profile files, `workers==1`, no `DEEPTUTOR_DEV_RELOAD`) | learner-preset / learning-policy accounts are refused by those services |
| T2 Multi-worker, Redis | `backend_workers>1` requires `turn_coordination.backend=redis` + `redis_url` (`settings.py:55-69`); Docker `--workers ${BACKEND_WORKERS}` from system.json (`Dockerfile:274-303, 337-366`) | Cross-worker leases/commands/tails, leader-gated services, durable expired-lease recovery | Study review (`unsupported_topology`), responsibility owner (preflight), learning offers evaluate in every worker; lazy Partner start can duplicate channel listeners [inference] |
| T3 PocketBase store/auth | `integrations.pocketbase_url` (+auth for PB auth) | Sessions/turns in PB collections | Submission reservation, guarded explainer, narration (SQLite-only seams, `service.py:163-209`); native responsibility access (`container.py:46-49` requires `not POCKETBASE_ENABLED`); cron chat still writes SQLite |
| T4 Docker Compose | `docker-compose.yml`: `deeptutor` (supervisord: uvicorn + Next.js), `redis` (AOF), `pocketbase`, `sandbox-runner` sidecar; `depends_on` healthy redis/pocketbase/runner | Whatever settings select; Redis/PB **containers run but are used only if configured** (`docker-compose.yml:26-29, 47-49`) | — |
| CLI / SDK in-process | `DeepTutorApp()` → same `ApplicationContainer.build()` in the CLI process (`app/facade.py:60-68`; `deeptutor_cli/common.py:129-148`) | Turns with its own coordinator; no leader supervisor, no periodic recovery, no cron/Partners | Sharing a SQLite DB with a running memory-mode server: the CLI's coordinator sees no lease for the server's live turn, so a conflict would reap it [inference — risk] |

Runtime dependency needs: Redis only for `backend_workers>1` (startup fails closed if unhealthy, `container.py:355-358`); PocketBase optional (warning-only ping, `main.py:365-371`); sandbox runner optional (`DEEPTUTOR_SANDBOX_RUNNER_URL`, else bwrap or explicitly allowed subprocess) [code/compose comments]. `DEEPTUTOR_DEV_RELOAD` disables the responsibility owner (`container.py:301-303`).

---

## 8. Layering rules relevant to a durable work coordinator

- `.importlinter`: `core-purity` (core ↛ app/api/runtime/services); `no-api-backimports` (runtime/services/knowledge/learning/multi_user/capabilities/agents ↛ api); `app-adapter-direction` (app ↛ api); `responsibility-tracking-boundary` (`services.responsibility` ↛ api, app, turn_engine, orchestrator, registry, tools, agents, capabilities, llm, embedding, search, sandbox, subagent, provider_registry, mcp, partners, cron, videogen, voice); `worker-isolation` (`deeptutor.workers` ↛ every other deeptutor package) (`.importlinter:4-96`) [code].
- `scripts/check_architecture.py`: layers core / domain_runtime / application(app) / adapter(api); domain/runtime ↛ api and ↛ app (`:232-242`); only `responsibility.ledger` and `responsibility.study_review_ledger` may import `sqlite3` inside the responsibility package; nobody outside may import those ledgers ("adapters must use the owner port"); api/app code may not touch `_ledger`, `_conn`, `_connection`, `raw_connection` attributes (`:257-330`); worker stdlib allowlist; layer cycle detection [code]. **Ran: `Architecture boundaries: OK`, exit 0** [test-run].
- Web: `web/.dependency-cruiser.cjs` rules `no-circular`, `contracts-are-leaves`, `shared-does-not-depend-up`, `feature-domain-does-not-render`, `lib-does-not-depend-on-ui`, `no-route-page-imports` [code].
- Implications [inference]: a coordinator that must call the turn engine/capabilities/LLM **cannot live in `services/responsibility`**; the existing pattern is: pure ledger + owner port in `services/responsibility`, execution adapters in `deeptutor/app` (e.g. `StudyReviewService` calls `TurnEngine.complete_private_study_review`), HTTP in `api/routers`. Any new storage module must not be reachable from api/app by raw connection; separately run workers must stay stdlib-only and talk via the signed listener.

---

## Request traces

1. **WebSocket `/ws` (browser chat).** `unified_websocket` → `ws_require_auth` before accept (JWT/cookie or local admin; install user + workspace; failures close 4001/4004/1013) (`unified_ws.py:45-52`; `auth.py:572-616`) → optional guarded principal/workspace pin (`unified_ws.py:53-79`) → `_serve_connection` uses `app.state.application_container.turns` (`:86-99`) → `start_turn`/`message` → `TurnApplicationService.start_turn` (`:275-296` → `service.py:147`) → submission reservation → `TurnRequestPreparer.start_turn` (policy, model, tools, lease, `begin_turn`, task) → `TurnExecutor._run_turn` → `TurnEngine.execute` → `ChatOrchestrator.handle` → capability (`chat` → agent loop → `compose_enabled_tools` → `ToolRegistry`) → events via `_publish_live_event` → coordinator + store → `subscribe_turn` forwarding task on the socket (`unified_ws.py:184-206`) → DONE after durable flush. Socket close stops forwarding only; the turn keeps running (`spec/README.md` flow step 8 [doc]; consistent with code: subscription tasks are separate) [code].
2. **HTTP — domain route (e.g. `POST /api/reading/...`).** `include_router(..., dependencies=_auth)` → `require_learning_surface` → `require_auth` installs user + workspace + activity lease (`main.py:677-730`; `auth.py:446-562, 744-776`) → handler calls domain service directly (no turn, no coordinator). Durable effect = that domain's store only [code].
3. **HTTP — background admission (`POST /api/study-reviews`).** Router mounted **without** `_auth` (`main.py:658`), each route depends on `require_auth` and `_private` (no-store headers) (`study_reviews.py:158, 403-437`) → `_actor` → `NativeResponsibilityAccess.capture_actor/current` (native JWT, not device, not learner preset, not learning policy) → `ledger.command(command_id)` replay check → `_selected` pins settled messages + digest → `_queue` → `ledger.admit` → `service.notify()` → worker loop `claim` → `current_account` → pinned model completion via `TurnEngine.complete_private_study_review` (no history/tools) → checkpoint → verify → `finish` (`app/study_review.py:344-520`) [code].
4. **CLI (`deeptutor run` / `chat`).** `DeepTutorApp(workspace_id?)` (`deeptutor_cli/main.py:124`, `chat.py:88-90`) → `get_application_container()` in the CLI process → `container.start()` (starts responsibility owner if configured) → `workspace_context(workspace_id)` → `TurnApplicationService.start_turn` (same path as 1, but principal = **local admin** because no user is installed; `context.py:22-23`) → `run_turn_and_render` streams via `stream_turn` → `subscribe_turn`; SIGINT → `cancel_turn` (`deeptutor_cli/common.py:129-270`). No leader, no recovery, no cron in this process [code].
5. **SDK.** Same as 4: `DeepTutorApp.start_turn` resolves capability alias, workspace, then `turns.start_turn` and remembers `turn_id → workspace` for later `stream_turn`/`cancel_turn` (`app/facade.py:131-200`). Embedders inherit whichever `CurrentUser` ContextVar they set; otherwise local admin [code].
6. *(Non-normal, for contrast)* **Cron chat fire.** Leader `_tick` → `_run_job` → `execute_job` → `user_context(owner)` (no workspace) → `get_sqlite_session_store()` → `get_turn_engine().execute(UnifiedContext(...))` → append two messages → upsert schedule (`service.py:357-403`; `executor.py:123-196`). No turn row, lease, events, model grant, tool whitelist or learning policy [code].
7. *(Non-normal)* **Partner channel message.** Channel adapter → `MessageBus.inbound` → `PartnerRunner.process_message` (per actor/session asyncio lock) → `_identify` (linked account → actor) → `activate_llm_selection(partner selection)` → `partner_content_context` → `get_turn_engine().execute` → `PartnerSessionStore` JSONL → `MessageBus.outbound` → `_outbound_router` with retries (`runtime.py:274-545`; `manager.py:735-830`) [code].

---

## State inventory table

| State | Store | Owner module | Durability | Recovery owner | Citation |
|---|---|---|---|---|---|
| Account, role, preset, disabled | users.json | `multi_user/identity.py` | file | admin | `identity.py:43-46` |
| Grants / learning policy | grants/<uid>.json | `multi_user/grants.py` | file | admin | `grants.py:21,163`; `learning_access.py:15-34` |
| Request principal | ContextVar | `multi_user/context.py` | request | n/a (falls back to admin) | `context.py:22-28` |
| Workspace scope | ContextVar + workspaces.sqlite3 | `services/workspace/context.py`, `catalog.py` | SQLite | n/a | `context.py:65-101` |
| Session, messages, branches | chat_history.db / PB | `sqlite_store.py` / `pocketbase_store.py` | durable | user (edit/regenerate) | `sqlite_store.py:296-321` |
| Submission idempotency | `turn_submissions` | `sqlite_store.py` | durable (SQLite only) | `settle_submission` | `sqlite_store.py:356-362`; `service.py:113-145` |
| Turn row + fencing | `turns` | `sqlite_store.py` | durable | leader recovery / request reclaim | `sqlite_store.py:333-348, 1900-1945` |
| Turn lease | Memory dict / Redis keys+ZSET | `coordination/memory.py`, `redis.py` | process / Redis | owner renews; leader acknowledges | `lifecycle.py:228-303` |
| Turn events | coordinator stream + `turn_events` | `lifecycle.py` | Redis 24 h; SQLite durable after flush | `flush`, recovery appends coordinator tail | `lifecycle.py:655-795`; `recovery.py:86-92` |
| Turn commands (cancel, reply) | coordinator stream | `lifecycle.py` | Redis 24 h / process | owner consumes | `lifecycle.py:240-279` |
| ask_user waiter | `_reply_queues` asyncio.Queue | `executor.py` | **process only** | none (turn failed) | `executor.py:185-221` |
| Leader lease, background commands | coordinator | `background_leader.py` | Redis / process | next leader | `background_leader.py:71-188` |
| Mastery path lease | mastery.sqlite3 | `learning/storage.py` | durable | released in executor `finally` per turn | `executor.py:1579-1590` |
| Cron jobs | jobs.sqlite3 | `services/cron` | durable; run state after effect | leader on restart (re-fires) | `service.py:301-403` |
| Partner queues | `MessageBus` | `partners/bus/queue.py` | **process only** | none | `queue.py:9-63` |
| Partner history | JSONL | `services/partners/sessions.py` | file | n/a | `sessions.py:59` |
| Partner runtime status | `_runtime/status.sqlite3` | `runtime_status.py` | durable projection | leader rewrites | `runtime_status.py:19` |
| Web-source job lease | web-source-sync.sqlite | `web_source/scheduler.py` | durable | lease expiry + reclaim | `scheduler.py:189-271` |
| Study offers | learning-offers-v1.sqlite3 | `learning_offer_store.py` | durable | evaluator rescan | `learning_offers.py:170-216` |
| Study review item/revision/attempt/usage/receipt | study-reviews-v1.sqlite3 | `study_review_ledger.py` | durable | worker claim after lease expiry (≤3) | `study_review_ledger.py:669-963` |
| Guided practice + recall due | `study_review_guidance` | `study_review_ledger.py` | durable until retention | n/a (user-driven) | `study_review_ledger.py:145-157, 572-631` |
| Responsibilities ledger | responsibilities.sqlite3 + owner.lock | `services/responsibility/owner.py`, `ledger.py` | durable, single writer | owner thread restart | `owner.py:355-440` |
| Usage per call | usage.sqlite3 | `services/llm/usage_ledger.py` | durable | n/a | `usage_ledger.py:40` |
| Runtime settings | settings/*.json | `runtime_settings.py` | file | operator | `runtime_settings.py:20-140` |

---

## Verification runs

| # | Command | Result | Qualifies |
|---|---|---|---|
| V0 | `python -m pytest tests/app/test_waiting_turn_recovery.py tests/app/test_blocked_session_reclaims_itself.py tests/runtime/coordination/test_journal_recovery.py -q -x -p no:cacheprovider` | **Error**: `ModuleNotFoundError: No module named 'httpx'` (conftest); `--strict-config` rejects `asyncio_default_fixture_loop_scope` without pytest-asyncio. Same for `tests/services/cron/test_cron_service.py`. | Gap: repository tests [test-exists] not run |
| V1 | `python scripts/check_architecture.py` | `Architecture boundaries: OK` (exit 0) | §8 [test-run] |
| V2 | Scratch `memcoord_restart.py`: load `coordination/types.py` + `memory.py` directly; acquire lease in coordinator A; discard A; new coordinator B | B: `get_lease → None`, `list_expired_turn_ids → []`, new lease on same session immediately granted with **fencing token 1 again** | §4.7: in memory mode periodic recovery cannot see crash orphans; fencing counter restarts per process [synthetic-run] |
| V3 | Scratch `review_ledger_crash.py`: load `study_review_ledger.py` with injected clock; admit twice same `command_id`; claim; checkpoint drafting + verifying(draft); advance 181 s; re-claim; stale writes; exhaust | Admit idempotent `True`; claim during live lease `None`; reclaim phase `verifying` with new lease; stale `checkpoint` `False`, stale `finish` `False`; 4th claim `None`; projection `failed / attempts_exhausted` | §4.8 stage resume, fencing, bounded retries [synthetic-run] |
| V4 | Scratch `cron_rearm.py`: two `CronService` instances on one temp SQLite; recurring job; second instance cancels during `on_job`; also same-process cancel | Cross-process: cancel `True`, job **present again after run** ("rearmed"). Same process: cancel `True`, row **persisted after run**, leader in-memory map lacks it (comes back on reload/restart) | §5 cron rearm [synthetic-run] |

Scripts and temp stores are under the session scratchpad (`/tmp/claude-0/-home-user-UCI/49ea7236-0992-542c-836b-78584d85bce4/scratchpad/r3scripts/`); `DEEPTUTOR_HOME` pointed to a scratch dir for V4.

---

## Mismatches vs audit (and spec)

| # | Claim | Source | Code at HEAD | Verdict |
|---|---|---|---|---|
| M1 | "The journal assigns event sequence positions through the coordinator and batches durable writes… Terminal handling flushes the journal" citing `coordination/journal.py#L15` | audit §2.3; `spec/README.md` flow 6; `spec/backend/runtime-coordination.md:14-26,56,68` | `TurnEventJournal` used only in tests; production path is `TurnLifecycle._publish_live_event`/`_flush_buffered_events` (`lifecycle.py:655-795`) with equivalent publish-first, 25-event/0.25 s batching, DONE-after-flush | Attribution wrong, semantics broadly right. Architects must extend `lifecycle.py`, not `journal.py`. |
| M2 | Audit §2.4/§9 implies periodic recovery follows expired leases; "when that evidence disappears along with the coordinator, an active row can need request-time reclamation" | audit | Confirmed and sharper: in the default memory topology the evidence **always** disappears on crash; no startup sweep exists; subscribers poll indefinitely (`service.py:404-440`) | Audit understated severity for T1. |
| M3 | Audit §7: guided review absent; "The review itself remains distinct from an unaided assessment in the native learning store" | audit §8.4 | Post-audit `study_review_guidance` adds practice, scheduled recall (`due_at`) and an unaided `check_answer`; still not written to Mastery/Practice | Audit outdated; its conclusion (no native outcome link) still holds. |
| M4 | Cron "can invoke ordinary model and tool work through the engine" | audit §6 | It uses the global `get_turn_engine()` (not container engine), no `llm_selection`, no tool whitelist, no learning policy, no workspace, SQLite even under PocketBase (`executor.py:123-196`) | Audit omits authorization bypasses; "ordinary" overstated. |
| M5 | Cron recurring cancel rearm | audit §10 (two-service experiment) | Reproduced (V4); root cause `service.py:397-399` upsert after `on_job` | Confirmed. |
| M6 | Startup "starts the offer and review services" | audit §1 | True, but they start in **every** worker, not leader-gated (`main.py:185-186`) | Detail added. |
| M7 | Spec: "`[deeptutor/api/main.py:_auth]` means require_learning_surface" applied broadly | `spec/README.md` invariants | Responsibility, study-review, continue and learning-offer routers are mounted **without** `_auth` (`main.py:652-660`); they rely on native access adapters | Spec generalisation incomplete. |
| M8 | Audit line cites for container gates `container.py#L117`, `#L199` | audit §7 | Gates are at `container.py:124-125` and `:206-207` (file unchanged; cites point at the enclosing blocks) | Cosmetic. |
| M9 | `spec/backend/core-workers.md` "Today it holds one: a synthetic planner" | spec | `deeptutor/workers/` also holds `synthetic_effect_preparer`, `synthetic_u2` (later deltas acknowledge) | Header stale. |

---

## Reusable seams for a durable personal-agent coordinator

| Seam | Exact symbol | Reuse | Caveat |
|---|---|---|---|
| Token-free background identity recheck | `NativeResponsibilityAccess.current_account(account_id, workspace_id, write=)` (`app/container.py:185-232`) | Re-resolve principal/workspace at every unattended step; rejects disabled/archived | Hard-codes rejection of learner preset and learning policy — the student eligibility barrier lives here (`:206-207`, `:124-125`) |
| Foreground exact proof | `capture_actor` / `current` / `current_approval` (`container.py:51-183`) | Bind an admission or approval to an exact native session | No PocketBase or device credentials |
| Fenced attempt ledger | `StudyReviewLedger.claim/checkpoint/reserve_usage/settle_usage/finish/fence_ineligible/retire_expired` (`study_review_ledger.py:669-963`) | Template for work/attempt/receipt with checkpoint resume, bounded retries, scope fencing, retention scrubbing | Single-process, file-local; claim scans all eligible members |
| Command receipts | `StudyReviewLedger._repeat/_receipt/command` (`:338-365, 653-668`); responsibility command receipts | Idempotent admission keyed by client `command_id` + fingerprint | — |
| Owner thread + kernel lock | `ResponsibilityOwner.start/_open/_Lifetime` (`owner.py:63-110, 321-440`) | Single-writer durable owner with fail-closed preflight | Requires `workers==1`; occurrence clock missing in production |
| Leader singleton | `BackgroundLeaderSupervisor` (`runtime/background_leader.py`) + `RuntimeCoordinator.acquire_leader/submit_background_command` | Host a scheduler/dispatcher exactly once across workers; fenced command ack | Leadership loss cancels in-flight work; needs durable occurrence ids to avoid at-least-once duplicates |
| Turn admission for agent-initiated chat | `TurnApplicationService.start_turn` with `client_submission_id` (`service.py:147-278`) | A coordinator should create tutor turns through this, not `TurnEngine` directly, to inherit model grants, tool whitelist, learning policy, leases, journal | Requires a `CurrentUser` + workspace context; preference writes not atomic |
| Turn lease & fencing | `RuntimeCoordinator.acquire_turn/renew_turn`, `store.begin_turn/transition_turn/append_events` | Fenced CAS terminal writes | Memory fencing restarts per process (V2) |
| Recovery | `TurnRecoveryService.recover_once`, `TurnApplicationService._reclaim_unowned_active_turn/_reap_unowned_live_turn` | Pattern for worker_lost terminalisation | No startup sweep in memory mode |
| Pinned completion | `TurnEngine.complete_private_study_review` (`turn_engine.py:34-56`) | Tool-less, history-less, grant-rechecked model call returning a receipt with usage | Single prompt; no tools |
| Native signal readers | `app/learning_offer_signals.py`, `app/study_review_learning_source.py`, `app/study_review_source.py` | Source-pinned, digest-checked inputs | Coverage: Mastery, Practice, settled chat |
| Re-entry projection | `api/routers/continue_targets.py`, `services/session/resume_places.py`, `StudyReviewLedger.guided_targets` | "Resume where you left off" + due recall | Due recall not linked to Mastery |
| Worker wire | `deeptutor/workers/handoff_wire.py`, `api/responsibility_worker_listener.py` | Signed loopback assignment protocol for out-of-process executors | Evaluation-grade shared secret; loopback only |
| Activity exclusion | `services/workspace/activity.acquire_activity/data_activity/workspace_writer` | Hold during unattended writes so maintenance/migration can exclude | Not an ownership lease |

---

## Gaps & risks

1. **No suspended-execution resumption for chat** — any personal-agent step that waits on the learner (ask_user, approval) must be a durable record, not a parked coroutine [code §4.8].
2. **Memory-mode orphan blindness** — crash leaves `running` rows that only a new message in that session clears; UI shows "recovering"/spinner indefinitely; fencing tokens restart at 1 per process [code + synthetic-run V2].
3. **Cron is not a safe base for proactivity**: cancel-during-run rearm (V4), at-least-once on leadership loss, no occurrence id, no workspace, global admin-scoped engine, no model grant/tool whitelist/learning policy, SQLite-only history, sequential inline execution blocks other jobs [code].
4. **Student eligibility barrier**: every durable-pilot access path rejects `preset=="learner"` and `learning_policy` (`container.py:124-125, 206-207`) while ordinary tutoring admits them [code].
5. **Topology lock-in**: study review / responsibility require one worker, native auth, no PocketBase, admissible SQLite; T2/T3 cannot run any durable learner work today [code].
6. **Partner singleton gap**: lazy start paths bypass leader routing; queues process-local; synthetic `sender_id="cron"` [code].
7. **Ambient-admin fallbacks**: `get_current_user()` and `_resolve_owner` default to local admin when no context is set; CLI/SDK act as admin [code].
8. **CLI + server sharing SQLite with memory coordination** could reap a live server turn on conflict [inference].
9. **PocketBase admission** is read-then-write without transaction and lacks submission reservation [code `pocketbase_store.py:1278-1300, 384`].
10. **Recovery user set**: `_local_users()` enumerates native identities; PocketBase-only users' expired Redis leases may never be acknowledged [inference].
11. **Learning offers duplicated per worker** in multi-worker mode [inference].
12. **EventBus has no consumers**; `CAPABILITY_COMPLETE` cannot be relied on as a learning-event trigger [code/grep].
13. **Guided recall outcome island**: unaided check answers never become Mastery evidence; retention scrub deletes them [code].
14. **Shutdown**: chat turns get ≤60 s drain then `server_shutdown`; partial answer kept; no resume [code].
15. **Test environment gap**: none of the repository's recovery/cron tests could be executed here; claims tagged [test-exists] remain unqualified locally.
