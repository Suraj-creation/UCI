# Living document: evidence anchors and evidence before explanation

- Date: 2026-11-20. Branch `document_renderer`, uncommitted tree on top of `3768f9e4`.
- Roles: Fable 5.2 architect, reviewer and browser verification; implementation packages by Opus and Sonnet agents.
- Follows `living_document_design_v1.md` (reliability milestone) and `living_document_phase2_grounding_proposal.md`.
- Labels: U unit or component test, B deterministic benchmark on real PDFs (no model), X measured in a real browser, L live model turn, R read in source, N not exercised.

## Decision

Milestone: one server-resolved evidence anchor, drawn everywhere, plus the harness rule that an explicit "show me" is answered only after the evidence is shown. This is Slice 1 of the Phase 2 proposal with three changes to its plan:

1. The anchor is a character range in the unit's text, not a word-stream match. Measured on 250 real pages: PyMuPDF's per-character stream (`rawdict`) is byte-identical to `page.get_text()`, which is the stored unit text, and image markers are only ever appended at the tail. So a range in the text the model read indexes the character boxes directly. Geometry is derived from the range; it needs no second search and cannot disagree with the verdict.
2. The existing W3C selectors on annotations (`TextQuoteSelector`, `TextPositionSelector`) are the durable form. No new schema.
3. Part of Slice 5 moved forward, in a different shape. The proposal's client acknowledgement only reaches the next turn. The contradiction class (answer says "not in the document", then the passage is shown) is an ordering problem inside the turn, and the loop already had a mechanism for it (`finish_instruction`).

Deferred, unchanged from the proposal: multiple documents and handles (Slice 2), figure/table/equation regions (Slice 3), comparison (Slice 4), wire-level reader acknowledgement (rest of Slice 5). Each of them carries an anchor, so they build on this.

## What was wrong (reproduced on the code before this milestone)

| Class | Finding | Evidence |
| --- | --- | --- |
| A numeric | `search.normalise` strips `.`: "9.1% on the test" verified against "91% on the test", "p<005" against "p<0.05" | U |
| A real quotes refused | Old verifier accepted 1,218 of 1,821 model-style quotes from real PDFs (67%): ligatures, line-end hyphens | B |
| A wrong numbers accepted | Old verifier rejected 604 of 1,004 number mutations (60%) | B |
| A repeats | Server returned one offset; the browser took its own first `indexOf` hit | R |
| A rotation | Raw word boxes are in unrotated space; the app's `.textLayer` had no rotation rules, so the browser's own search could not be right on rotated pages | X |
| C contradiction | Answer loop finishes in prose, post-loop follow-through shows the passage afterwards | L (earlier), reproduced in a different form below |
| D duplicates | `reader_goto` then `reader_annotate` on the same passage gave two identical cards | X L |
| E persistence | Agent marks saved without rects or selectors | R |
| New: answer hidden | After reload, a peek whose `tool_result` has no offset was laid out below the whole answer, and the answer, no longer trailing text, folded into the collapsed process. The same rule hid the answer in any live follow-through turn | X |
| New: no reveal | A jump scrolled to the top of the page; the passage was brought into view only with `zoom: "passage"` | R X |

## What was built

### Evidence anchors (`deeptutor/reading/evidence.py`, `service.verify_quote`)

- One matcher, two levels. `exact`: the document's wording apart from case, whitespace and line breaks, NFKC forms (ligatures, width), typographic quote and dash variants, zero-width characters and hyphens. `normalised`: also ignores punctuation. In both, a separator or hyphen between two digits and a leading minus are kept, and a match may not start or stop part-way through a number.
- Hyphens: a hyphen hanging off a word goes together with the space or line break after it; inside a word only the hyphen goes. The soft hyphen (U+00AD) is treated as a hyphen: fonts that map their hyphen glyph to it put it inside words and at line ends in extracted text. Found live, not in tests.
- Every occurrence is found; the first is marked and the count is reported. A quote not on the claimed locator is looked for across the boundary to the next locator, then everywhere; the nearest unit to the claim is chosen and the others are named.
- A run-on quote is accepted only when its head is the last prose of one unit and the rest the first prose of the next, with at most four short lines (page number, running head, footnote) between. An earlier version allowed 400 and 700 characters of slack and joined two unrelated halves into a sentence the document never wrote; found in review, not by the tests.
- A failed quote returns how the unit actually reads from where the quote stopped matching (`near`), so the model can quote it as written. Nothing is ever marked from a partial match.
- Geometry: one rectangle per line, normalised to the crop box with the page rotation applied, only when the unit text is the page's character stream. Otherwise the anchor is `text` grounded and has no rectangles.
- Tool metadata: `grounding` (`located` | `text` | `none`), `anchor` (`id`, range, `match`, `occurrence`, `occurrences`, `rects`, `continuation`). `quote` is the document's wording, not the model's. Agent marks are saved with rectangles and both selectors, and marking the same range again returns the existing mark.

### Evidence before explanation (`capabilities/reading/capability.py`, `followthrough.py`, `agents/loop/pipeline.py`)

- The intent call (`document_request`, user message only) starts beside the loop (`loop_starting`), so it adds no latency.
- `finish_instruction`: when the loop finishes without a verified passage and the intent is explicit, the round is withdrawn once and the model is told to find and show the passage before answering. The guard is advisory: hard guards are asked first and an advisory guard can never cause the rejection that fails a turn.
- The post-loop follow-through stays as the safety net and reuses the intent result.
- A per-turn ledger of reader actions (tool, origin, locator, verified, grounding, evidence id, repeat) is written to the reading extension and logged in one line. It holds no document text.

### Reader and chat (web)

- The reader and the inline peek draw the server's rectangles as given. The text-layer search remains only for stored events without an anchor, and no longer falls back to a prefix for a quote verified upstream.
- The passage is revealed in the reader, not just its page. Opening a document from a peek marks the passage. A run-on passage is marked on both pages. An outline is drawn per contiguous block, so it does not cross a column gutter.
- Peek card: frames the passage at a legible size (horizontal window on the text block, height from the passage), states the grounding ("Found on this page", "1 of 5 matches on this page", "continues on page N"), and does not repeat the quote as text when the picture carries it. If the page fails to draw (`PdfPage.onRenderError`), the card falls back to the quote as text. Buttons are 44 px tall on small screens.
- One card per passage per message (same anchor id); a verified card replaces an unverified one for the same page.
- The answer stays visible around a peek, live and after reload.
- Rotated pages: the text layer is rotated with the page.

## Verification

### Deterministic (no model)

| Check | Result |
| --- | --- |
| U backend | `tests/reading` 586 passed (68 new in `test_evidence.py`, 14 in `test_followthrough.py`); with agents, capabilities, session, api, architecture, scripts, multi_user, video_learning: 4,251 passed, 1 failed (`tests/scripts/test_docker_compose.py` asserts on `README.md`, which is "Loading!" in `6fd95c7e`; unrelated) |
| U web | `npm run check:fast` exit 0 on the final tree: 1,632 node tests, 225 files / 1,234 vitest tests, typecheck, lint, i18n, contracts, architecture |
| Budget | `/chat` 1019 KB of 1020 KB (rounded; the check fails above 1020.5 KB) |
| B real PDFs | `scripts/living_document_grounding_bench.py` on four system PDFs (TeX and groff output, 247 pages; three distinct documents, `rose94.pdf` and `article.pdf` being two versions of one paper) plus a typeset two-column page and two rotated pages. 1,821 model-style quotes: 1,821 verified, all `exact`, all with in-page rectangles (old verifier 1,218). 1,004 number mutations including quotes cut mid-number: 1,004 rejected (old verifier 604). Character stream equals unit text on 250 of 250 pages |
| X geometry | Spike with the app's pdf.js build, 110 quotes. Server rectangles against pdf.js text items: real groff 37/39, real TeX 29/32, cropped 14/14, two-column 2/2, rotated 90° 13/14, rotated 270° 8/9 (the misses are the text-fragment heuristic of the check, not position). Overlap with text-layer rectangles on upright pages: median 0.92 to 0.94, minimum 0.84, edges within 0.7% of page width |

| B through the store | After a real ingest, the stored unit text shares offsets with the page's character stream on 236 of 236 pages (`bashref`, `rose94`, `bash`). None of these pages carries image markers, so the trailing-marker case has unit coverage only |
| B cost | 632 distinct pages: 16 ms when the quote is on the claimed page; 0.9 s the first time a quote must be searched for in the whole document; 51 ms on repeats (fold cache 2,048 entries, about 1,000 pages at both levels) |

Live testing and review found three holes that the unit tests had not: soft hyphens (live), quotes that stop inside a number such as "Accuracy reached 9" against "91%" (review), and run-on quotes stitched from unrelated halves (review). All are fixed; the first two are mutation classes in the benchmark.

### Live, `gpt-4.1-mini`, browser tool toggles

30 chat turns in total (the previous milestone used 220). Since the final restart: 26 turns, 78 answer rounds, 26 loop-start intent calls, 0 post-loop calls, 0 provider errors.

WebSocket path, `memory_textbook.pdf` (3 generated pages):

| | Result |
| --- | --- |
| Explicit, 6 cases × 2 | 12/12 verified, `located`, `exact`, right page, by the model. 10/12 marked the intended passage: both `6_explain_show` runs marked the section heading instead of the passage (both `3_take_me` runs marked a heading too, which is what "take me to the section" asks for). 1 went through the redirect. 3 took a `workspace_search` detour first. 1 made an unverified attempt before the verified one |
| Two-turn and reader-open | 2/2 |
| Controls, 4 × 2 | 8/8: no reader action, no redirect |
| Duplicates, panels | 0, 0 |
| Follow-through | did not fire |

Browser, real documents:

| Scenario | Result |
| --- | --- |
| Bash article (groff, 6 pages): show the quoting mechanisms | Peek on page 3, four lines marked from mid-line; the four drawn rectangles equal the server's to four decimals |
| Same chat: save a highlight | Saved with 2 rectangles and both selectors; the quoted text contains `‘‘Bourne−Again SHell’’` (minus sign as hyphen) and verified `exact`; after reload the mark repaints in the reader |
| Reload | Peeks replay from stored anchors; one card per passage; answers visible; "Open document" marks the passage |
| Two-column page with 91% and 9.1%: show the baseline sentence | Before the harness change: prose answer, nothing shown, follow-through quote rejected (soft hyphen). After: first-round prose withdrawn on screen, peek with the sentence marked across four lines, answer rewritten after it, "1 of 5 matches on this page", one card |
| Rotated page (90°): point to a sentence | Verified and located; highlight on the vertical line; the text-layer span for the sentence overlaps the server rectangle by 0.83 |
| Light theme, wide view, narrow chat column | Card and reader correct, no overflow, no application console errors |
| Reader driven with server-computed anchors through `dt:reader-action` (no model) | Reveal: a passage at 86 to 89% of page 3 is scrolled to 36 to 40% of the viewport. Run-on: marked on the last two lines of page 1 and the first line of page 2, across a footnote and the page header. Passage zoom from rectangles: page widened 1.4x, passage centred. Outline across a column break: two boxes, one per column; the reader reveals the first |
| A conversation stored before this milestone (no anchors) | Four peeks draw through the text-layer fallback, quotes shown as text, answers visible |

## What this does not show

- N No real textbook, scan, figure, table or equation page was tested. The real PDFs are technical manuals and one article.
- N The Reading workspace's own (non-guided) reader was not exercised live after its jump handling changed; it shares the jump code verified through the chat stage. A non-PDF material was not exercised live.
- N Run-on quotes were drawn in the browser from a server anchor, but no live model turn produced one.
- N Not exercised: `underline` and `outline` chosen by the model, the unverified card live, the Follow hold with rectangles, the mobile sheet, 180° rotation in the browser (270° only in the spike), a page that fails to draw (unit test only).
- The redirect was seen three times (two over WebSocket, one in the browser) against eight controls. That is a small sample for a mechanism that withdraws text from the screen.
- N `gpt-4o` and any other model: not run.
- L Self-corrected interim denial: in 1 of 12 explicit runs the model searched the workspace, wrote "the document does not contain a direct sentence…", then found, showed and correctly quoted the sentence. The final statement matches the evidence but the interim sentence is part of the saved message. The redirect does not apply (the turn did show the passage). The cause is the `workspace_search` detour, taken in 3 of 12 explicit runs.
- L Weak evidence: both `6_explain_show` runs marked the section heading ("4.1 Episodic Memory"), not the defining sentence. Verified and on the right page; not the best passage. The judge has no relevance measure.
- Repeated wording: the first occurrence is marked and the count is disclosed. The agent cannot choose another occurrence except by quoting more of the sentence.
- Two different passages shown in one turn are two cards. Only the same passage is coalesced.
- An explicit request that ends with nothing verified (redirect and follow-through both fail) leaves no trace for the user; the ledger records it.
- The intent call now runs on every chat-attached turn (26 of 26 here), not only on turns that fail.
- A whole-document search for a misplaced quote folds every page: about 0.5 s cold on 158 pages, 25 ms warm. The fold cache holds 512 pages.
- On rotated pages the peek frame is cut for a tall passage.
- Two hard finish guards on one turn can still exhaust the single redirect (pre-existing).

## Phase status

| Phase | Status |
| --- | --- |
| 1 Native document experience | Working in chat for PDF attachments; replay and saved marks restore; the open document itself is not restored after reload |
| 2 Grounded document intelligence | Text evidence: anchors with geometry, levels and provenance, verified on real PDFs. Not started: regions (figures, tables, equations), multiple documents, scans |
| 3 Agentic manipulation | Navigate, highlight, underline, saved marks reliable on a small live sample; no region pointing, no comparison |
| 4 Presentation orchestration | States work; restraint 8/8 on controls here; one card per passage; no rule for several passages in a turn |
| 5 Four-mode integration | Normal chat only |
| 6 Cognitive synchronisation | Not started |
| 7 Universal workspace | Not started; one bound document, PDF only for geometry |

## Next milestone

Multiple documents on the anchor (proposal Slice 2), with two harness items that this milestone's live runs point at:

1. Bind all session PDFs under stable handles; the anchor id already names material and revision, so provenance needs no new concept. The follow-through and the ledger take the handle.
2. Remove the `workspace_search` detour structurally for chat-attached turns (it caused the remaining interim denial and one of the redirects), rather than with more prompt wording.
3. Give the eval an evidence-relevance measure (expected key phrase per case) and run the matrix on a second model and on a real textbook supplied by the owner.

Regions (Slice 3) follow: the anchor's `rects` and `grounding` fields already carry a region; what is missing is detection and addressing.
