# Explorable lessons: instructional units

## Overview

A pure, import-light module that splits a stored assistant reply into instructional units (contract `lu1`, spec/egm/design_draft.md TP2). It is not a loop capability yet; PR3 adds `loop.py`. The session executor calls it at insert through `deeptutor/services/session/explorations.py:lesson_units_for_insert`.

## Key files

| File | Role |
| --- | --- |
| [deeptutor/capabilities/lesson/__init__.py](../../deeptutor/capabilities/lesson/__init__.py) | Package marker; imports nothing. |
| [deeptutor/capabilities/lesson/units.py](../../deeptutor/capabilities/lesson/units.py) | `split_units`, `lesson_units_metadata`, `unit_id`, `unit_hash`, `CONTRACT`. |

## Interface

- `split_units(content) -> list[{id, start, end, kind}]`.
  - Kinds: `section`, `paragraph`, `list`, `formula`, `code`, `table`, `quote`, `next`.
  - `start`/`end` are half-open Unicode code-point offsets into `content` exactly as stored, trimmed to the first and last non-whitespace code point.
- `lesson_units_metadata(content) -> {v, status, reason, units}`.
  - `status: "ok"`, or `"fallback"` with `reason` `empty`, `cross_unit_refs` (reference-style link or footnote definitions, or an HTML block line) or `splitter_error`.
  - Never raises.
- `unit_id(ordinal, text)` is `"{ordinal}-{h8}"`; `unit_hash(text)` is the SHA-256 of the text after NFC, removing `<think>…</think>` and removing all whitespace.

## Grouping rule (`lu1`)

- **Blocks:** fenced code, display maths (`$$`, `\[`), ATX headings, top-level list items (0–1 space indent; deeper-indented lines continue the item, also after blank lines), tables (`|`), block quotes (`>`), paragraphs. A bold-only line of at most 80 code points is a heading; a paragraph that starts with one is heading-led.
- **R0:** a final non-empty line matching `^(Next|下一步)[ \t]*[:：]` is its own `next` unit.
- **R1:** a heading joins the next block (any kind except another heading, a heading-led paragraph or `next`).
- **R2:** a formula joins a preceding paragraph that ends with `:`, `：`, "where", "gives", 其中, 得到 or 可得, or is a short connective line (≤ 60 code points: "Then", "So", "Thus", …, 于是, 所以, 因此 …). A paragraph starting with "where", "here,", "in words", "this means", 其中, 这里, 换句话说 or 这意味着 joins a preceding formula.
- **R3:** consecutive list items form one unit, cut every 6.
- **R4:** code, tables and quotes are never absorbed into a section (a heading may still lead them under R1).
- **R6:** a unit that starts with a heading or heading-led paragraph absorbs following paragraphs, lists and formulas while the unit stays within 1,200 code points.
- **Thematic breaks** (`---`, `***`, `___`) are never merged across; the break line opens the span of the unit after it, so every visible character is in a span.

## Invariants

- The Python module and `web/lib/lesson-units.ts` produce identical output; both are tested against `tests/fixtures/lesson_units_cases.json`. Regexes avoid `\s`, `\b`, `\d` and MULTILINE, whose Python and JS meanings differ, and whitespace is one explicit character set shared by both.
- Any rule change bumps `CONTRACT` and regenerates the fixtures.
- No imports from `services`, `api` or `app`.

## Verification

- `tests/capabilities/test_lesson_units.py`: fixture parity, span trimming/ordering/coverage, zh follow-on, id stability (strip, think tags, zh emphasis spacing), never raises.
- `web/tests/lesson-units.test.ts`: the same fixtures from TypeScript.
