# Living document: finding and addressing the right place in a real book

- Date: 2026-11-20/21. Branch `document_renderer`, on top of `dd49e104f` (pushed).
- Follows `living_document_grounding_milestone.md`. Roles as there: Fable architect and browser verification, Opus and Sonnet implementers.
- Labels: U unit test, B deterministic benchmark (no model), X browser, L live model turn, R read in source, N not exercised.
- Test document: the owner's `Mathematics-Class-12-Part-2.pdf` (540 pages, text PDF, no embedded outline, merged from several files). It is git-ignored; tests use synthetic fixtures with the same properties and no text of the book is reproduced here beyond short phrases.

## Decision

The grounding milestone recorded "multiple documents" as next. The first live turns on a real textbook showed that a single real book is not yet addressable, so this milestone comes first. It does not advance the "verify that the action occurred in the browser" clause (reader acknowledgement); that stays open.

Scope: printed page identity, a usable map for a PDF without an outline, and removing the `workspace_search` detour, plus two small items the book exposed (a junk title, spacing next to brackets in quotes). Out of scope: reader acknowledgement, regions and mathematical statements as targets, multiple documents, search ranking.

## Baseline (before any change)

| Finding | Evidence |
| --- | --- |
| The model has no map of the book. Its contents block is the first line of pages 1 to 12 (an image marker, "MATHEMATICS", "Foreword", …) and `render_outline` says "no outline available" | B, printed from `_contents_map` and `render_outline` in a temporary home |
| Printed page numbers are not PDF page numbers. PDF pages 15 to 315 are printed 287 to 587, 316 to 419 are printed 359 to 462, 420 to 540 are printed 502 to 622. The book's own table of contents gives printed numbers. The embedded PDF page labels restart per merged file and are useless | B |
| Printed numbers are not unique in this file: 190 printed numbers are on more than one PDF page (37 of those pairs have identical text) | B |
| `workspace_search` detour: "Show me where the book states Bayes' theorem" called `workspace_search` three times (no matches, 727 entries scanned each) before `search_material`; the turn took 36 s. On the small document the detour occurred in 3 of 12 explicit runs | L |
| The card and reader call the passage "Page 276"; the book prints 548; the answer told the user "page 276" | L X |
| The title shown is the PDF metadata string of a converter web site, not the file's name | L X |
| Evidence relevance: the turn marked the sentence introducing the theorem, not its statement. Out of scope here | L |
| Printed numbers can be recovered from running heads on 528 of 540 pages; 149 numbered headings are detectable, 131 in bold | B |
| Naturally written statement quotes: 17 of 20 verify. Two misses are `A(x)` against the book's `A (x)` | B |
| Matcher on the whole book: 3,334 of 3,334 sentence quotes verify (3,324 with rectangles; two pages have a glyph the character stream and the page text disagree on), 3,960 of 3,960 number mutations rejected (previous verifier 2,290) | B |
| Ingest of the 540 pages: 0.9 s | B |

## Acceptance criteria (fixed before editing)

1. Labels, precision first. A printed label is assigned only inside a run of at least three consecutive pages with a constant offset. On the book: no page carries a label that differs from its own running head; coverage is reported. On the four system PDFs: no wrong label.
2. Resolution. A printed page number resolves to every PDF page that carries it. One: go there. Several: go to one and name the others in the tool result and metadata. None: fail with the valid ranges. The locator (PDF page) stays the canonical key in metadata, anchors, annotations, positions and `[p.N]` citations.
3. Surfaced. `read_material` headers, search hits, `reader_goto`/`reader_annotate` results and metadata, the peek card and the reader show the printed number when known. Events stored before this milestone render as before.
4. Map. A PDF without an embedded outline gets one from its numbered headings and chapter openers; table-of-contents pages are not mistaken for headings. `material_outline` returns it and the chat contents block lists chapters and sections with printed pages, inside the existing size limit. Computed lazily (the book is already ingested; ingest is content-hashed).
5. Detour. On a chat-attached turn the model is not left holding an empty `workspace_search` result for the attached document: 0 detours in the 12 explicit small-document runs (baseline 3), and no wasted `workspace_search` call on the book prompt (baseline 3 wasted calls). Amended after design: the chosen mechanism makes the first call useful rather than forbidding it, so "0 calls" was the wrong measure.
6. Title. A converter or producer string is not shown as the document's title.
7. Matcher. Whitespace next to a bracket or operator does not break a quote; the book and system-PDF benchmarks stay at 100% verified and 100% of mutations rejected.
8. No regression. Full backend and web suites, `/chat` budget, and the small-document matrix: explicit verified on the right page as before, controls 8 of 8 with no reader action and no redirect.
9. Live on the book, fresh chats, trace on: "Take me to page 548 of the book." lands on a page printed 548 and says there are two; the card and the answer say 548. "Show me where the book states Bayes' theorem." makes no `workspace_search` call and lands in section 13.5.
10. Tests do not depend on the book.

Turn cap for this milestone: 6 turns on the book, 24 on the small document.

## Results

### Built

- `deeptutor/reading/page_labels.py`: printed numbers from running heads, trusted only inside runs of three or more consistently numbered pages. `service.page_labels`, `resolve_printed_page`, `locator_phrase`, all lazy and cached per revision.
- Tools: `read_material` headers, search hits and goto/annotate results say "page 276 (printed page 548)"; `read_material` and `reader_goto` take `printed_page`; goto/annotate metadata gains `page_label`, `page_label_also`, `quote_given`. Documents without labels read byte for byte as before (tested).
- `service.outline_for` + `extract.derive_pdf_outline`: an outline for a PDF without bookmarks from bold or enlarged numbered headings and chapter openers, skipping contents pages and repeated sections. Used by `material_outline`, `render_outline`, the chat contents block and the material detail API.
- `service.display_title`: a converter or tool string gives way to the cleaned file name, at display time.
- Material detail API: `page_label_runs`, the derived outline, the display title. Web contracts regenerated.
- Dispatcher hook `result_note` and `ReadingCapability.tool_result_note`: on a chat-attached turn a `workspace_search` result also carries up to three hits from the attached document (or one line saying it was searched too with no match). Metadata unchanged.
- Navigation: a `reader_goto` that lands on a page the user named by its printed number satisfies the evidence-before-explanation guard (found live: the guard withdrew a correct navigation answer because no quote had been verified).
- Matcher: spacing beside a bracket or operator is typesetting ("A (x)" matches "A(x)"); a page whose two extractions differ gets its rectangles by matching the quote on the page's own characters when the occurrence count agrees.
- Web: the peek card shows "Page 548 · PDF page 276" and says when a printed number repeats; the reader header shows "p. 548 · 276 / 540"; a bare jump to a page is no longer labelled "could not be pinpointed".
- Tests: `tests/reading/test_page_labels.py` (24, synthetic book), `tests/core/agentic/test_tool_result_note.py` (7), `tests/reading/test_workspace_search_note.py` (13), evidence and web additions.

### Measured

| Check | Result |
| --- | --- |
| B labels, the book | 526 of 540 pages labelled, 0 differ from their own running head; runs PDF 15–315 → +272, 316–419 → +43, 420–540 → +82; printed 548 → PDF 276 and 466; 101 ms |
| B labels, system PDFs | `bashref` 152/158, `bash` 64/65, `rose94` and `article` 0 (no usable heads); 0 wrong |
| B outline, the book | 98 entries (7 chapters, 45 sections, 46 subsections), 0.95 s first call, 0.5 ms after; contents block 1,284 characters |
| B matcher | Book 3,334/3,334 quotes verified, 3,332 with rectangles (was 3,324), 3,960/3,960 number mutations rejected; system PDFs unchanged at 100%; naturally written statement quotes 19 of 20 (was 17) |
| U backend | 4,600 passed, 1 failed (the pre-existing README docs test); `tests/reading` 628 |
| U web | `check:fast` exit 0: 1,635 node, 225 files / 1,239 unit tests; `/chat` 1019 of 1020 KB |
| L small document, `gpt-4.1-mini`, browser tool toggles | Explicit 12/12 verified on the right page; `workspace_search` detours 0/12 (baseline 3/12); controls 7, 7b, T2 compare 6/6; T2 "according to the textbook, what is semantic memory?" opened a peek in 4 of 5 runs (2 with the new playbook sentence, 3 in an A/B without it: the sentence is not the cause). No panel was opened; the owner's tier-2 rule tolerates a peek, the eval judge does not. One run ended in the loop's generic fallback message |
| L book, fresh chats, trace on | "Take me to page 548": `reader_goto(printed_page=548)` as the first call, result discloses PDF 276 and 466, card and answer say 548. Before the navigation fix the guard withdrew that answer (44 s, 4 calls); after, 1 call, 18 s |
| L book | "Show me where the book states Bayes' theorem": the first round's `workspace_search` already carried the book's hits; next call `reader_goto`, verified on PDF 276 (printed 548) in section 13.5; 3 calls, 30 s (before: 6 calls, 36 s). The answer said "page 276 (printed page 548)" but cited `[p.548]` |
| X | Card header, grounding line, reader header "p. 548 · 276 / 540" and the highlight on page 276 seen in the browser; a stored pre-milestone chat still renders |

Book turns used: 4 of 6 (plus 2 earlier baseline turns). Small-document turns: 23 of 24.

### Acceptance

| # | Criterion | Status |
| --- | --- | --- |
| 1 | Labels, zero wrong | Met (book and system PDFs) |
| 2 | Resolution one/several/none | Met (unit and live) |
| 3 | Surfaced, old events unchanged | Met; reader indicator verified in the browser, old chats render |
| 4 | Outline for an outline-less PDF | Met |
| 5 | No wasted detour | Met as amended: 0/12 small-document detours; the book's first `workspace_search` returned the book's hits |
| 6 | Title | Met |
| 7 | Matcher | Met |
| 8 | No regression | Not fully: the T2 control opened a peek in 4 of 5 runs (unstable across milestones: 0/3, 2/3, 3/3, 2/2 before). No panel; explicit and other controls unchanged |
| 9 | Live book | Met for both prompts; the Bayes answer cited the printed number in `[p.N]` |
| 10 | Tests independent of the book | Met |

### Limitations

- The model sometimes writes the printed number inside `[p.N]` (seen once). Citation links are only created for locators grounded in the same turn, so it renders as plain text and never links to a wrong page; it is still inconsistent with the rule.
- The Bayes turn showed the sentence introducing the theorem, not the theorem's statement (evidence relevance; not addressed).
- `workspace_search` is still called; its first result is now useful. Parallel calls in one round each run a document search.
- A printed number on several PDF pages resolves to the one nearest the last page read, else the first; the user is told the others.
- Labels need running heads; a PDF without them gets none (the four system PDFs show both outcomes).
- Reader acknowledgement (did the browser draw it) is still not implemented.
