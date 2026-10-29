# Domain engines

## Overview

Package contracts describe source boundaries, exact interfaces, invariants and effects. File inventories include nested source/prompt assets. The shared runtime executes admitted turns; standalone Book/Co-Writer and domain engines are consumed by API/CLI/services.

## Subdirectories & Boundaries

- [Book Engine (`deeptutor/book`)](domain-book.md) — 72 owned source/resource files.
- [Co-Writer (`deeptutor/co_writer`)](domain-co_writer.md) — 8 owned source/resource files.
- [Knowledge-base lifecycle](domain-knowledge.md) — 10 owned source/resource files.
- [Mastery learning domain](domain-learning.md) — 27 owned source/resource files.
- [Partners IM channel domain](domain-partners.md) — 32 owned source/resource files.
- [Locator-based reading domain](domain-reading.md) — 23 owned source/resource files.
- [Timed-media compatibility and provider boundary](domain-video_learning.md) — 8 owned source/resource files.
- [Declarative visualization domain](domain-visualizers.md) — 8 owned source/resource files.

Cross-area boundaries: [core/runtime](core-platform-index.md), [agents/tools](agents-tools-index.md), [capabilities](capabilities-index.md), [domain](domain-index.md).

## Verification

All linked child files exist. Registry completeness and mount policy are consolidated in [builtin tools](tools-builtin.md), [shared agent policies](agents-_shared.md) and [capability registration/envelopes](capabilities-shared.md). Source inventories exclude ignored/generated/test trees and symlinks; static validation does not establish runtime test results.
