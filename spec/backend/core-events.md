# Completion event bus

## Overview

The singleton EventBus queues intermodule completion events and invokes subscribers sequentially in a background async processor. It is separate from per-turn StreamBus delivery and durable turn journaling.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/events/__init__.py](../../deeptutor/events/__init__.py) | Application event bus utilities. |
| [deeptutor/events/event_bus.py](../../deeptutor/events/event_bus.py) | Event Bus |

## Interface

- `class EventType(str, Enum)` [deeptutor/events/event_bus.py:EventType] — Supported event types.
- `class Event()` [deeptutor/events/event_bus.py:Event] — Event data structure for the event bus.
- `class EventBus()` [deeptutor/events/event_bus.py:EventBus] — Singleton asynchronous event bus. Provides publish/subscribe functionality with non-blocking event delivery. Events are processed in the background without blocking the publisher.
- `subscribe(self, event_type: EventType, handler: EventHandler) -> None` [deeptutor/events/event_bus.py:EventBus.subscribe].
- `async publish(self, event: Event) -> None` [deeptutor/events/event_bus.py:EventBus.publish].
- `async start(self) -> None` [deeptutor/events/event_bus.py:EventBus.start].
- `async stop(self) -> None` [deeptutor/events/event_bus.py:EventBus.stop].
- `get_event_bus() -> EventBus` [deeptutor/events/event_bus.py:get_event_bus] — Get the singleton EventBus instance.

## Depends on / used by

No absolute `deeptutor.*` import outside this boundary is declared by the owned Python files; resource consumers are described in the overview.

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/runtime/orchestrator.py](../../deeptutor/runtime/orchestrator.py).

## Invariants

- Event types are `SOLVE_COMPLETE`, `QUESTION_COMPLETE`, `CAPABILITY_COMPLETE`. Duplicate subscription of the same handler is ignored.
- Handler exceptions are logged and do not abort delivery to subsequent handlers. `flush` waits on queue accounting; stop drains for up to ten seconds before cancelling processing. [deeptutor/events/event_bus.py:EventBus]

## Side Effects

- Mutates process-global subscribers and an asyncio queue, creates/cancels a processor task and logs delivery failures. No persistent event store is implemented here.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/events/__init__.py deeptutor/events/event_bus.py`. These commands are documented, not executed here.
