# Agents and tools

## Overview

Package contracts describe source boundaries, exact interfaces, invariants and effects. File inventories include nested source/prompt assets. The shared runtime executes admitted turns; standalone Book/Co-Writer and domain engines are consumed by API/CLI/services.

## Subdirectories & Boundaries

- [Shared agent policies](agents-_shared.md) — 6 owned source/resource files.
- [Chat capability](agents-chat.md) — 7 owned source/resource files.
- [Generic agent-loop host](agents-loop.md) — 7 owned source/resource files.
- [Manim animation pipeline](agents-math_animator.md) — 28 owned source/resource files.
- [Notebook synthesis agents](agents-notebook.md) — 8 owned source/resource files.
- [Question generation pipeline](agents-question.md) — 17 owned source/resource files.
- [Deep research pipeline](agents-research.md) — 11 owned source/resource files.
- [Loose agent and tool implementations](agents-tools-shared.md) — 30 owned source/resource files.
- [Image-to-GeoGebra agent](agents-vision_solver.md) — 3 owned source/resource files.
- [Visualization turn capability](agents-visualize.md) — 17 owned source/resource files.
- [Builtin tool wrappers](tools-builtin.md) — 1 owned source/resource files.
- [Tool prompt hints](tools-prompting.md) — 59 owned source/resource files.
- [Question extraction and exam mimic](tools-question.md) — 3 owned source/resource files.
- [Vision parsing and geometry helpers](tools-vision.md) — 5 owned source/resource files.

Cross-area boundaries: [core/runtime](core-platform-index.md), [agents/tools](agents-tools-index.md), [capabilities](capabilities-index.md), [domain](domain-index.md).

## Verification

All linked child files exist. Registry completeness and mount policy are consolidated in [builtin tools](tools-builtin.md), [shared agent policies](agents-_shared.md) and [capability registration/envelopes](capabilities-shared.md). Source inventories exclude ignored/generated/test trees and symlinks; static validation does not establish runtime test results.
