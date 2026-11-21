# Conversational Explainer — I8 deterministic backend evaluation

Date: 2026-11-01 (Asia/Calcutta). Evaluation only, on the dirty `explainer`
checkout at HEAD `bcb8d7236da64d21aa65c1e60f6b303a1ec68913`.
Authority: [approved design](conversational_explainer_implementation_design_v1.md),
especially its test/evaluation matrix, active policy revocation and I8 definition.
No standalone I8 implementation plan exists. This note is evidence and proposed
gate accounting, not authorization to enable a mode or a claim that I8 is complete.

## Actual verification

Python 3.12.10 from `.venv/Scripts/python.exe`. Each invocation set
`DEEPTUTOR_HOME` to a newly created temporary directory **before Python imports**,
created a fresh workspace beneath it, and set process-only
`DEEPTUTOR_LESSON_EXPLAINER=0`, `DEEPTUTOR_LESSON_QUIET=0` and
`DEEPTUTOR_LESSON_INTERACTIVE=0`. Existing fixtures temporarily substitute policy,
completion, engine and TTS implementations; no live provider journey was run.
No `.env`, operator `data/`, keys or runtime credentials were read for this work.
No application source, production settings or prior implementation reports were
edited by this evaluation. No commit, merge, push, deploy or flag rollout occurred.

| Executed selection | Result |
| --- | --- |
| 18 focused files below | **253 passed**, 2 warnings, 0 failed/errors/skipped; 43.73 s; exit 0 |
| 9 selected existing SQLite compatibility cases below | **9 passed**, 40 deselected, 0 failed/errors/skipped; 2.54 s; exit 0 |
| Total distinct executed cases | **262 passed** |

Focused per-file counts: application admission 18; retirement 21; admission lease
3; lost ACK 4; same-process multiworker 3; checkpoint store 20; checkpoint API 10;
checkpoint delivery 7; derived narration 36; learning-mode policy 8; explainer
request/settlement API 19; strict narration voice API 6; narration preparation 47;
provider completion parsing 15; explorations 18; lesson-mode scope 2; WebSocket
protocol 7; ordinary voice API 9. These are case counts, not independent gate
passes, and should not be added repeatedly across the matrix below.

The exact pytest argument selections executed from the repository root were:

```powershell
.venv/Scripts/python.exe -m pytest tests/app/test_explainer_admission.py tests/services/session/test_explainer_retirement.py tests/services/session/test_turn_admission_lease.py tests/app/test_lost_ack_resend_reuses_session.py tests/app/test_multiworker_turn_application.py tests/services/session/test_explainer_checkpoint.py tests/api/test_explainer_checkpoint.py tests/services/session/test_explainer_checkpoint_delivery.py tests/services/session/test_explainer_narration.py tests/services/session/test_learning_mode.py tests/api/test_explainer_sessions.py tests/api/test_narration_voice.py tests/services/test_narration_preparation.py tests/services/llm/test_narration_completion_evidence.py tests/services/session/test_explorations.py tests/services/session/test_lesson_mode_scope.py tests/api/test_unified_ws_protocol.py tests/api/test_voice_routes.py -q --disable-warnings --junitxml="$i8Home\backend-results.xml"

.venv/Scripts/python.exe -m pytest tests/services/session/test_sqlite_store.py -k 'submission_reservation_and_admission_are_atomic_across_workers or submission_identity_does_not_cross_accounts_or_workspaces or resend_does_not_recreate_a_recycled_conversation or store_migrates_legacy_workspace_ownership_without_reordering or explicit_workspace_migration_is_idempotent or get_session_summaries_batches_counts_and_latest_visible_message or generic_history_lists_immersive_reading_sessions_with_their_collection or context_messages_carry_private_metadata or branch_context_messages_carry_private_metadata' -q --disable-warnings --junitxml="$i8CompatHome\compat-results.xml"
```

The process setup before the first command was:

```powershell
$i8Home = Join-Path ([IO.Path]::GetTempPath()) ('deeptutor-i8-backend-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $i8Home | Out-Null
$env:DEEPTUTOR_HOME = $i8Home
$env:DEEPTUTOR_WORKSPACE_ROOT = Join-Path $i8Home 'workspace'
New-Item -ItemType Directory -Path $env:DEEPTUTOR_WORKSPACE_ROOT | Out-Null
$env:DEEPTUTOR_LESSON_EXPLAINER = '0'
$env:DEEPTUTOR_LESSON_QUIET = '0'
$env:DEEPTUTOR_LESSON_INTERACTIVE = '0'
```

The second process used the same setup with `$i8CompatHome` and prefix
`deeptutor-i8-compat-`. Its home was created independently, not reused.
JUnit XML was read to verify aggregate counts and zero errors/failures/skips:

- `C:\Users\Govin\AppData\Local\Temp\deeptutor-i8-backend-e7a511576f524097a8b2d6bc9d90e0bb\backend-results.xml`
- `C:\Users\Govin\AppData\Local\Temp\deeptutor-i8-compat-a8030bcbf0744d0995c9fd852950cc8e\compat-results.xml`

Temporary evidence paths are local run artifacts, not durable repository assets.

## Proposed gate matrix

“Passed subset” means the named backend assertions passed in this run. It does
not promote an entire cross-layer T gate. Frontend and speech work is evaluated
separately by the coordinating task; this note records no fresh frontend pass.

| Gate | Actual backend evidence in this run | Remaining gate evidence |
| --- | --- | --- |
| T1 ownership | Passed subset: intent-bound admission/retirement, late startup, lease loss and stored derived-purpose isolation. | Client Home→A→B reverse resolution, playback promises, focus/busy/progression and zero stale control require web evidence. |
| T2 admission | Passed subset: delayed preflight/begin/link writes, B/C fencing, rowless lease drain, natural completion, replay/lost ACK, cancellation and same-DB independent store instances; DTO/settlement/WS errors. | Cross-layer latest-input behavior requires web evidence. Worker loss is injected; MemoryCoordinator “multiworker” cases run in one Python process, not Redis or separate OS workers. |
| T3 retention/replies | Passed subset: stable request identities, omitted ordinary fields and invalid guarded-request rejection. | Media-only/first-send images, exact missing/empty payload fidelity, quota failure, retained drafts and waiting-card behavior require web evidence. |
| T4 source/reuse | Passed subset: immutable anchors/depth limits, source lifecycle, exact unit/revision/branch/question validation, exact exploration-answer links, deleted nested parent rejection; no canonical mutation on invalid source. | Delayed/failed real listExplorations, repeated activation/reload, depth-three UI and shared-prefix reuse require web evidence; backend source validation is not duplicate-child prevention proof. |
| T5 derived output | Passed subset: success/length/unknown finish/failure/cancel preserve canonical sessions/messages; journal usage/replay and crash/worker-loss recovery; derived projections and authoritative ERROR/DONE without SESSION stay filtered. | Ordinary browser reducer behavior across reconnect/disconnect requires web evidence; no live provider or real process-crash experiment is established. |
| T6 whole speech | Passed subset: over-budget and unsupported essential syntax reject without lossy prefixes; one whole rewrite; finish provenance; exact prepared input/final clause; malformed/empty/short media, receipt mismatch and pre/post-synthesis source/grant revocation. | Browser seek/natural-end coverage, retry answer retention and stale-source silence require web evidence. Fake adapter bytes/input assertions do not establish pronunciation, every audible clause or teaching quality. |
| T7 progress/return | Passed subset: checkpoint DTO/CAS/API conflict, two-store concurrent winner, generic/migration/import writer interleaving, current unrelated fields, rollback, unknown version and explicit exit. | A→B interrupted progression, batch-bound return, pause/failure/reload, close/recap and no automatic next batch require coordinator/browser evidence. |
| T8 compatibility | Passed subset: default-false flags, explicit intent/store support, unknown checkpoint version, fresh server policy, server-approved regeneration, ordinary prompt/voice compatibility, uncached capabilities, Interactive still unsupported, synthesis revocation. | Full global/session autoplay × mode matrix, pending/active local media/capture revocation, foreground ≤4 s bound and settlement drain require web/environment evidence. |
| T9 full Quiet journey | Backend primitives above pass individually. | A complete topic/material→mode/start→batch→audio→typed follow-up→floating promotion→close/return→Continue browser journey, with correct source/coherent teaching and no mic, is not established by this backend run. |

Static source inspection supports the matrix: `learning_mode.py` requires fresh
flags plus atomic retirement/admission/effect/checkpoint/grounding store seams;
the capabilities route returns `Cache-Control: no-store` and hard-codes
Interactive unavailable. `explanation-policy.ts` declares a 2 s poll plus 2 s
refresh deadline. These inspections are not foreground wall-clock measurements.

## Unmet release evidence and budget boundaries

- Quiet remains disabled. This run does not establish all T1–T9, accessibility,
  keyboard/focus/announcement behavior or responsive layouts. No broad frontend,
  Node, build or typecheck command was run by this evaluator.
- The six fixed topics across prose/mathematics/code, two clarification styles
  each, complete explore/follow-up/return journeys and declared configured-model
  runs have not been executed here. Budget those six model journeys explicitly
  before live calls. Two independent reviewers must rate accuracy, prerequisites,
  intuition-to-precision, terminology, depth and continuity on 0/1/2; release
  requires no factual/formula/grounding failure and each dimension at 2 on at
  least five topics, with documented resolution for the sixth.
- No typed-input audible-stop measurement establishes p95 ≤100 ms/max ≤250 ms.
  No foreground wall-clock test establishes the ≤4 s active policy-revocation
  bound during pending TTS/playback/permission/capture while settlement drains.
  Fake-timer/pause-call evidence cannot supply acoustic/environment proof.
- S-VOICE and Interactive remain blocked. Neither speech smoke tests nor these
  fixtures replace genuine 100-interruption trials **per candidate browser**,
  captured audible-cutoff p95 ≤250 ms/max ≤400 ms, transcript/answer/audio timing,
  ≥95% usable transcript, 100% correct routing, zero stale control and ten minutes
  of TTS-only/silence with zero autonomous submissions. Browser/OS/providers,
  wired-headset setup and capture synchronization must be recorded with results.
- Production feature flags remain disabled. Later enablement requires the
  approved gate evidence; a deterministic test count alone cannot authorize it.
