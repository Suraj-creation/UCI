# Living document Phase 2: grounding, multi-document evidence, side by side

- Date: 2026-11-19. Status: proposal, not approved. Branch `document_renderer`, uncommitted tree.
- 2026-11-20: Slice 1 is implemented, with changes (character-range anchors instead of a word-stream matcher; no `occurrence` parameter, the count is disclosed instead; part of Slice 5 done in-turn through the loop's finish guard). See `living_document_grounding_milestone.md`. Slices 2 to 4 and the wire-level acknowledgement are not started. Failure-case table rows 1 to 6 and 8 to 10 are addressed; row 7 (scans) is not.
- Labels: R read in source, E experiment (PyMuPDF 2.1, `.venv`, generated 4-page PDF in a temp dir, nothing written to the repo), I inferred, not run.
- Line cites are from the working tree at this time. `tools.py`, `capability.py` and `executor.py` are being edited by another agent, so re-grep before use.

## Summary of the recommendation

1. Make the server own text geometry (word-stream matcher, rotation-corrected normalised rects, occurrence count) and have the browser draw those rects. This removes the three independent browser re-resolutions and the server/browser disagreement.
2. Bind all session PDFs as handles `d1..dN` and add an optional `document` argument to the reading tools. Reject an ephemeral reading workspace.
3. Compute figure/table/equation regions lazily per document into a cached `regions.json`. Address them by ids derived from captions (`fig-3`, `table-1`).
4. Add one `reader_compare` tool that emits two full anchors. Draw them as an inline paired peek. Defer a split panel.

## 1. Current anchor model

Flow (R): `reader_goto(locator, quote?)` (`capabilities/reading/tools.py:488`) calls `verify_quote` (`reading/service.py:155`). That calls `locate_quote(unit_text, quote)` (`search.py:126`), then falls back to a whole-document `search_units(..., limit=1)` (`service.py:170`) and may correct the locator. The result metadata is `{material_id, material_revision, locator, quote|"" , verified, emphasis, material}` (`tools.py:724-776`). The web reducer `document-session.ts:134-200` turns it into a target. `PdfDocumentView.tsx:635-690` calls `domRangeForQuote` on the pdf.js text layer and draws `flashRects` through `AnnotationLayer.tsx:121`. `DocumentPeekRegion.tsx:151` runs the same search again independently for the inline peek.

`reader_annotate` verifies the same way, then saves `Annotation(locator, kind, color, quote, note, author="assistant")` with no `rects` and no `selectors` (`tools.py:690-701`). `store.save_annotation` stamps `material_revision` (`store.py:1412`). `AnnotationLayer` paints only `annotation.rects` (`AnnotationLayer.tsx:62-63`), and `mergeMark` only merges the list item.

Identity: `material_id` is the SHA of the bytes (`store.py:263`). A PDF's revision stays 1 unless `refresh_document` runs (`store.py:568`). The goto payload carries `material_revision`, but `reading-reader-action.ts` has no such field, so the web drops it (R, grep).

| # | Failure case | Today | Evidence |
|---|---|---|---|
| 1 | Quote repeated on a page | The server checks existence only. The browser takes the first `indexOf` hit (`reading-quote-locator.ts:176`). The wrong occurrence can be highlighted silently. `search_for` returned 3 line-rects for 2 occurrences, a flat list with no boundaries. | R, E |
| 2 | Quote spans two pages | Units are per page, so both return -1. The tool reports "NOT verified", moves the page, and highlights nothing (`tools.py:519-540`). | R, E |
| 3 | Quote spans columns | `get_text()` order is left column then right. The quote verifies (offset 58), but the geometry is two disjoint boxes. The `outline` emphasis merges all rects into one bounding box (`AnnotationLayer.tsx:125-130`), which would cover the gutter. | E (verify), I (rendering) |
| 4 | End-of-line hyphenation: "Self-supervised learning" vs text `Self-sup-\nervised` | `locate_quote` returns -1. `page.search_for` finds it. An unverified quote is never searched in the browser (`PdfDocumentView.tsx:635`), so a findable passage is refused. | E |
| 5 | Ligatures and soft hyphen | `normalise` does not fold U+FB03 or U+00AD (-1 and -1). PyMuPDF's default flags preserve ligatures (flags 195), so real PDFs emit `ﬃ`. My ligature rendering test was void (font lacked the glyph). pdf.js behaviour untested. | E (partial), I |
| 6 | Wrong number "verifies" | `normalise` strips `.`, so "9.1% on the test" verifies against "91% on the test", and "p<005" against "p<0.05". | E |
| 7 | Scanned page | 0 text characters and one full-page image. Verification is always false, and only the page can be shown. | E |
| 8 | Rotated page | Words and `search_for` are in unrotated space while `page.rect` is rotated. Naive `raw/rect` gives (0.059, 0.146); `rotation_matrix` gives (0.877, 0.084). | E |
| 9 | Prefix fallback | The browser highlights the longest prefix of at least 12 characters (`reading-quote-locator.ts:186-193`) while the agent was told "verified". | R |
| 10 | Persisted agent mark | No rects, so it probably does not repaint after reload (not run live). | R, I |

## 2. Multi-document binding

Facts (R). `latest_pdf_material` returns the first PDF of a newest-first list (`attachments.py:70-78`, `attachment_store.py:244-263`). The binding is one mutable cell (`capability.py:404-408`, `_tool_base.py:33-42`). Workspaces are persistent sqlite rows (`catalog_store.py:573`, `832`). `reading_switch_tab` persists the active tab (`tools.py:152`). The measured result was that tab tools were detours for models (findings doc, C2 and C3), and `owned_tools_for` hides them without a workspace (`capability.py:145`).

| Option | Verdict |
|---|---|
| (a) Ephemeral workspace, one tab per PDF | Reject. It creates catalog rows the user sees in the library. It needs two calls per hop, and one binding means no two-document turn. |
| (b) Optional `document` arg, handle list in the prompt | Choose. Omitting it keeps today's behaviour. One call reaches any source. |
| (c) A `reading_material_ids` list from the client | Reject. Plain chat sends `{}` (`reading-turn-state.ts:142`). |
| (c2) A dedicated `compare` tool only | Insufficient alone. It is kept, built on (b), in Slice 4. |

Minimal diff for (b):
- `attachments.py`: `bind_session_pdfs(session_id) -> [(handle, material_id)]`. It ingests every session PDF (hash-idempotent), orders by upload time ascending so `d1` is stable, dedupes by hash, and caps at 6.
- `executor.py:442-458`: set a `reading_documents` metadata map and keep `reading_material_id` as the default (the most recent). Discard every bound hash from the inventory (`executor.py:71-77` handles one id today), or the explore_context regression returns.
- `capability.py:augment_kwargs`: inject `_reading_documents`.
- `_tool_base._material_id`: resolve `kwargs["document"]` against that map. Unknown handles fail with the list. All six tools gain the optional parameter.
- Metadata `material` gains `handle`, `revision` and `source_hash[:12]`. The web reducer already switches material on a goto (`document-session.ts:169-190`), so no web change is needed for navigation.

Manifest in the system block (budget 2,400 characters total, 600 per document):
`d1 "Title" file.pdf, 24 pp, rev 1, text | no text layer. Contents: p1 Intro; p5 Method; ...` (first six level-1 outline rows, or first lines as at `capability.py:206`).

Prompt rule: cite `[d2 p.7]`; what a source states is separate from "my comparison".

Cross-document search: `search_material(query, document="all")` loops `search_units` over the bound materials (linear, local, `search.py:90`) and returns at most 4 hits per document labelled `d2 p.7`. The existing RAG stack (`services/rag`, embeddings and KB indexes) is for knowledge bases, not session attachments (I: no reading-package import of it). It also loses verbatim locator guarantees. Use RAG only when KB documents become materials (Phase 5).

## 3. Region grounding (PyMuPDF 2.1)

| API | Result on the test PDF (E) |
|---|---|
| `get_image_rects(xref)` | Exact: (50,300,230,420). Today's extraction keeps no rect (`document_images.py:636`). |
| `cluster_drawings()` | Exact grid (50,100,290,160) and diagram (300,300,412,375). 0.2 ms per page. |
| `find_tables()` | One table, but bbox (55,107,234,154), 3 rows x 5 columns, mangled cells. Same for all three strategies. 64 ms per page. Clean synthetic grid only, so treat it as untrusted. |
| `get_text("dict")` lines | Two captions on one baseline came out as two lines, so a caption regex `^(Fig(ure)?\.?|Table|Algorithm)\s*\d+` works per line. 0.6 ms per page. |
| Equations | No API. Heuristic only: math fonts, an isolated centred block, a right-aligned `(n)`. |
| Scans | `get_textpage_ocr` exists and `tesseract` is on this machine, but it is not a declared dependency. |

Proposed anchor (additive, `source` makes provenance explicit):

```
Region { material_id, revision, locator, kind: figure|table|equation|diagram,
         rect: [x0,y0,x1,y1] normalised 0..1 top-left, rotation-corrected,
         id: "fig-3", label: "Figure 3: ...", source: "extracted",
         confidence: "high"(image rect / caption-adjacent) | "low"(heuristic) }
```

- Where to compute: lazily on first need, cached as `regions.json` under the material directory (content hash plus `schema_version`). Do not compute at ingest, because ingest runs inside turn preparation (`attachments.py`, `extract.py:185`). `page_render.py:53-57` is the precedent for per-page lazy PyMuPDF work. Pass 1 (images, drawing clusters, captions) is about 1 ms per page. `find_tables` runs only on pages with a "Table N" caption, and the union with the nearest drawing cluster is used as the bbox.
- Ids: from the caption number (`fig-3`, `table-1`, `eq-2`). Otherwise `p7-img1`. Repeated numbers become `fig-1@p12`.
- Agent addressing, with no coordinates: `reader_goto(region="fig-3")`. Resolution order is exact id, normalised label ("Figure 3"), then caption substring. An ambiguous match fails with a candidate list. The agent learns ids from the manifest line `figures: fig-1..fig-9; tables: table-1..4` and from the figure note `read_material` already appends (`media_notes.py`). Do not append to unit text; `extract.py:211-246` avoids shifting offsets.
- Web: the goto metadata gains `region`. `PdfDocumentView` and `DocumentPeekRegion` pass `rects` straight to `setFlash` and skip the text-layer search. `AnnotationLayer`'s `flashRects` with `outline` emphasis already draws one box.
- Uncertain: a real two-column paper, rotated or cropped pages (CropBox vs pdf.js viewport), and table bbox quality on real PDFs. Slice 3 includes a live overlap check.

## 4. Server-side text geometry and "verified"

Compute rects on the server with a word-stream matcher over `get_text("words")`. It normalises with NFKC, soft-hyphen removal, end-of-line dehyphenation and numeric-safe punctuation (keep `.` between digits). That yields all occurrences, one rect per line, and the rotation-corrected normalised rects. `search_for` stays as a cross-check, since it found the hyphenated case.

Define three levels, and state the level in the tool text:

| Level | Meaning | Source |
|---|---|---|
| `text_verified` | The quote exists in extracted text. | Server |
| `located` | The server has rects and an occurrence count. | Server |
| `visually_resolved` | The reader drew it. | Client acknowledgement (optional) |

Is there a report-back channel today? No (R). `ReadingViewport` is `extra="forbid"` with three fields (`turn_request.py:67-73`). Plain chat sends `{}` (`reading-turn-state.ts:142`). The tool result returns before the browser resolves anything, and a peek may never mount. Server-side `located` is therefore the only in-turn truth. A client acknowledgement can only reach the next turn, as optional `reading_viewport.resolved: [{tool_call_id, status}]`, server first (Slice 5).

Ambiguity: `reader_goto` gains `occurrence` (int). The result states `occurrences: n` and which one was marked.

## 5. Side by side

Already true (R): peeks are per tool-result event and keyed by `materialId` (`DocumentPeekRegion.tsx`), and the reducer already handles a material switch. Two gotos therefore already give two inline peeks, but the panel keeps only the latest.

Smallest contract: a new tool `reader_compare(a, b, label?)`, where each side is `{document?, locator, quote|region}`. Its metadata is `reader_action: "compare", anchors: [A, B]`, and each anchor is a complete anchor (`material_id`, `revision`, `handle`, `locator`, rects, `verified`, `material`). Web: one lazy `ComparePeek` that renders two `DocumentPeekRegion`s. "Open" uses the existing `open` action on one side. This covers two materials, or two places in one. Defer a split panel: `ChatDocumentStage` wraps its own provider and clears the singleton turn-state cell on unmount (`ChatDocumentStage.tsx:~30`), so two stages would collide (I).

## 6. Slice plan

Web budget: `/chat` is 1019.25 of 1,020 KB (`scripts/route_budgets.mjs:13`). Everything new must be in lazy chunks (`DocumentPeek*`, `ChatDocumentStage`, `document-session.ts` in the panel chunk). The one eager risk is `lib/reading-reader-action.ts` parsing `rects`, `region`, `anchors` and `material_revision`. Keep it under ~300 B, or move the parsing into the lazy `DocumentPeek`. Run `npm run perf:check` after each slice.

| Slice | Goal | Files | Contract (additive `reader_action` metadata) | Tests and live check |
|---|---|---|---|---|
| 1. Trustworthy text anchors | Server geometry; fix cases 1-6, 8-10 | new `reading/geometry.py`; `service.py` (`QuoteCheck` gains rects, occurrences, match); `search.py` numeric-safe `normalise`; `tools.py` goto and annotate (save rects on agent marks); web: parse `rects`/`material_revision`, use rects before the text-layer search | `rects`, `occurrences`, `occurrence_used`, `match`, `level`, `material.revision` | New `tests/reading/test_geometry.py` over generated PDFs (repeat, hyphen, rotated, cross-column, scan). Node test for `readerActionFrom`. Live: DOM vs server rect overlap above 0.8 in the browser. |
| 2. Multi-document | Handles and `document` arg | `attachments.py`, `executor.py`, `capability.py`, `_tool_base.py`, `tools.py`, `reading.yaml` (en, zh) | `material.handle`; `document` arg | Extend `tests/reading/test_living_document.py` (two PDFs, discard of both, unknown handle). Live: attach two PDFs, ask to compare, expect `d2` gotos and the right peeks. |
| 3. Regions | Figure, table, equation addressing | new `reading/regions.py`; `store.py` (cache); `reader_goto(region=)`; `media_notes.py`; web: draw `rects` | `region{id,kind,rect,label,source,confidence}` | PDF fixtures with caption, image, grid, rotation. Live overlay check on a real paper. |
| 4. Compare | Paired anchors | `reader_compare` in `tools.py`; web lazy `ComparePeek` | `reader_action:"compare", anchors[2]` | Reducer test, replay test, live two-document run. |
| 5. Acknowledgement and staleness | Close the loop | `turn_request.py`, `reading-turn-state.ts`, `DocumentPeek` (revision-stale label) | `reading_viewport.resolved` (request side) | Contract test. Live: block the text layer and check the next turn reports `failed`. |

Open uncertainties: pdf.js vs PyMuPDF geometry agreement under CropBox and UserUnit (untested); ligature behaviour in real PDFs; `find_tables` quality; first-turn latency when many large PDFs are ingested in turn preparation (cap and measure in Slice 2); whether the budget headroom holds even with a minimal eager parse.
