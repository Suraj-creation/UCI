# Services: Evidence, durable turns, and workspace execution

## Overview

Evidence, durable turns, and workspace execution. These are package contracts; each source file has one Key files owner. Durable application/transport orchestration sits outside this service area, while the contracts record its service dependencies.

## Subdirectories & Boundaries

- [research](research.md) — Read-only, bounded "primary-source evidence" primitives for scientific research (issue #1629).
- [sandbox](sandbox.md) — Sandboxed shell/argv execution for the model-facing `exec` tool and CLI-app runners.
- [search](search.md) — Web-search service.
- [session](session.md) — Session services build bounded conversation/model context and expose a backend-neutral public facade.
- [session-turns](session-turns.md) — TurnRuntimeManager composes focused request preparation, context assembly, learning adaptation, execution, lifecycle and title services.
- [session-stores](session-stores.md) — SessionRepository, TurnRepository and MessageRepository define backend-neutral async storage shapes.
- [settings](settings.md) — Settings helpers expose per-user interface preferences and provider probes.
- [setup](setup.md) — Setup creates missing user directories/essential files, resolves frontend/backend ports and checks container data-volume writability before startup.
- [skill](skill.md) — Skills are on-demand capability packages with local CRUD, manifests/tags/imports and external hub lifecycle.
- [storage](storage.md) — Session attachments and the reusable File Library have separate storage lifetimes.
- [subagent](subagent.md) — Subagent drivers connect to authorized local agent CLIs/remote agents.
- [videogen](videogen.md) — Text-to-video generation resolves an active catalog profile and submits/polls/materializes provider output.
- [voice](voice.md) — Voice normalizes TTS/STT provider calls.
- [web_source](web_source.md) — Documentation-source synchronization crawls bounded pages, extracts article Markdown/navigation/headings and reconciles KB content.
- [workspace](workspace.md) — Content workspaces bind sessions/services to user-selected roots.
- [shared](shared.md) — Loose modules own common provider/path/auth/persistence plumbing and cross-surface application services: updates/diagnostics, courses/task board, hints/suggestions, media HTTP, key rotation and PocketBase access.

## Related service indexes

- [Services A](index-a.md).
- [Services B](index-b.md).

## Verification

All linked contracts exist. Owned Python file inventory and selectors are validated statically; application imports, providers and test suites were not executed. Test commands in individual contracts are proposed checks, not passing results.


## Slice 1 implementation delta — 2026-11-12

The preceding source snapshot and historical claims remain unchanged. This dated addition describes the reviewed tracking slice; final whole-slice review is pending.

Register [responsibility.md](responsibility.md) for `deeptutor/services/responsibility/` (nine modules): inert package, models/lifecycle, ledger, config, arbitration/access, owner and stream. It is container-owned independently of turns, default off, tracking-only, with one qualified local owner/store; no executor/provider or shared Task Board replacement.


## Slice 2 implementation delta — 2026-11-15

The preceding text and the Slice 1 delta remain unchanged. This dated addition registers three further modules; the independent implementation review and results record are still being completed.

[responsibility.md](responsibility.md) now owns twelve modules of `deeptutor/services/responsibility/`: the nine of Slice 1 plus `handoff_models.py`, `handoff.py` and `leases.py` (handoff values, pure decisions, in-memory leases). `ledger.py`, `config.py`, `owner.py` and `access.py` gain schema version 2, the operator registration, worker jobs and the token-free recheck. The separately run worker is owned by [core-workers.md](../core-workers.md). Still tracking-only: a synthetic plan is not adopted and no executor or provider is added.


## Slice 3 module-count correction — 2026-11-16

The Slice 2 count of twelve above is historical. The current [responsibility service](responsibility.md) owns **fourteen modules**, adding `accounting.py` and `accounting_models.py`. Accounting, schema level 3, payer pins and review corrections are described there; [Slice 3 results](../../egm/persistent-personal-agent/implementation/slice_03_results.md) owns verification and limits. This remains synthetic planning with parent `waiting / execution_unavailable`.

## Slice 4 service ownership addition — 2026-11-16

The current responsibility package has 23 modules: the fourteen historical modules plus `effects_models.py`, `effects.py`, `effects_config.py`, `effects_schema.py`, `effects_store.py`, `effects_accounting.py`, `effects_owner.py`, `effects_dispatcher.py` and `fake_effect_receiver.py`. [responsibility.md](responsibility.md) owns their contracts. They compose fresh-only level 4 into the existing owner/ledger/G and fake receiver; no live provider or new canonical authority is added. Historical counts above remain dated snapshots.

The service contract now also owns final-permit ordering, separately metered original lookup work, bounded range qualification/raw incidents, parent-local privacy projections and native historical reads. Its fresh level-4 DDL pin is `e0756535611548381eb1789dcead588a0eaceef59dab57d5a1ff879163eb4f17`; old levels retain their pins. [N4 results](../../egm/persistent-personal-agent/implementation/slice_04_results.md) remains an in-progress gate/review record.
