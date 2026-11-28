# Living document: audit of the built system and the next phase

- Date: 2026-11-21. Branch `document_renderer` at `d4d503513` (pushed). Status: proposal, not approved. Nothing in this document is implemented.
- Roles: Fable architect and reviewer; read-only mapping by Opus and Sonnet agents; browser inspection in the main session.
- Labels: R read in source (file:line), U unit test, B deterministic benchmark (no model), X browser, L live model turn, S stated in an earlier spec record (not re-verified), I inferred, N not exercised.

## 0. Summary

**What exists.** In normal chat a PDF attachment becomes a reading material. The agent can search, read, verify a quote to a character range with page rectangles, and show it as an inline card or in a side panel. Printed page numbers and a derived outline make a real textbook addressable.

The matcher is the strongest part (3,334/3,334 quotes, 3,960/3,960 number mutations rejected). Everything after the tool result is the weakest: nothing confirms what the user saw.

**What the audit found that the records did not say:**
1. **Retrieval, not only the model, chose the wrong Bayes passage.** Search returns the first mention per page in document order. On the book the answer page is first for 3 of 16 concepts and in the top 3 for 10. The model's two searches never surfaced the page that states the theorem (D2).
2. **The tier-2 "peek instead of panel" is a policy conflict.** No panel was expected. Four different restraint rules are in force; all peeks were the model's own and three of four showed the right sentence. One peeked a heading taken from the contents block (D3).
3. **The browser can claim more than it shows** (X, measured in the running app):
   - highlight boxes drawn over a blank page;
   - the passage left 600 px off-screen after "Wide view";
   - the selection toolbar rendered off-screen in the chat panel, and its "Ask about this" wired to nothing in chat.
4. **The agent takes control it should not.**
   - It writes the user's saved reading position on every jump.
   - A goto to another document forces follow on.
   - A focused request undoes the user's minimise (read in code by the web mapper, not re-checked).
5. **Identity is incomplete.**
   - The anchor id is truncated and never read.
   - The revision is dropped on the web.
   - A refresh bumps the revision without re-anchoring.
   - Search and the matcher disagree on ligatures.
   - Scans ingest as empty pages.
6. **The harness's own decisions are not observable from history.** Intent, redirect and origin are kept only in a log line.

**Recommendation.** The next phase, Shared Evidence, has four milestones in dependency order:
1. Right passage, with identity: backend only, with baselines today.
2. Visible and user-controlled: receipts, control rules, selection to agent, chat reader navigation.
3. Sources: several documents.
4. Compare and the evidence view.

Multiple documents come third because every multi-document scenario depends on answer-bearing retrieval and complete anchors (E2). Built on today's retrieval they would multiply the Bayes failure by the number of books.

The owner decides two things:
- the tier-2 policy (D3);
- whether receipts go first instead (J).

**How evidence was gathered.**
- Four read-only code mappings (Opus, Sonnet) with line cites; load-bearing claims re-checked in source.
- Deterministic measurements on the book and the system PDFs.
- Browser inspection of the running app.
- Stored test conversations from the previous milestone, read through the app's session API.
- No chat turns were sent. To find the previous milestone's test chats, 70 conversation titles were listed and about 40 conversation bodies fetched. Opening stored chats in the browser may have triggered the app's own ask-hint request.

## A. Development history and phase ledger

### A1. Lineage

| Era | Dates | What it produced | Evidence |
| --- | --- | --- | --- |
| Immersive Reading (upstream and owner) | 2026-08-19 to 10-19 | `deeptutor/reading/` store and catalog, PDF/EPUB/media readers, W3C text selectors (`4f94c6f1f`), persistent outline (`1150fcecc`), turn-bound citations with verified locators (`999c65818`, `d5d381650`), the Reading workspace (`97a4d0eee`), cross-material navigation history (`55bb5f7c1`), re-anchoring across revisions (`f526d693b`), figures and `view_figure` (`8999c0d3e`, `e0e3e0266`) | git log (history mapper) |
| Living document design v1 | 2026-11-18 | Five-phase plan, Phase 1 technical plan (attachment binding, `reader_action` contract, chat document stage) | `living_document_design_v1.md` |
| Reliability | 2026-11-19 | Cause of "show me does nothing": the explore_context pre-pass answered first and forbade reopening the file; then restraint tiers, follow-through, intent split. 220 live turns | `living_document_tool_invocation_findings.md` |
| Grounding | 2026-11-20 | One server-resolved evidence anchor (character range plus rectangles), drawn by peek and reader; evidence-before-explanation guard. Committed as `2e028a438`, `5a421545e`, `dd49e104f` | `living_document_grounding_milestone.md` |
| Book addressing | 2026-11-21 | Printed page labels, derived outline, document-aware `workspace_search` note, display title, matcher spacing. Committed as `d4d503513` | `living_document_book_addressing_milestone.md` |

### A2. Three phase schemes, not one

There is no original phase brief in the repository. The owner's brief survives as one paraphrased sentence (`living_document_design_v1.md:11`). Three schemes were written later, and their numbers do not mean the same thing:

| Number | Design v1 (5 phases, `design_v1.md:28-34`) | Grounding record (7 rows, `grounding_milestone.md:125-133`) | Phase 2 proposal (slices) |
| --- | --- | --- | --- |
| 1 | Chat document stage: binding, verified navigation, peek/focused/workspace, manual control, replay | Native document experience | Slice 1: trustworthy text anchors |
| 2 | Regions and figures, table/equation focus, linking two passages, side-by-side, KB documents as materials | Grounded document intelligence | Slice 2: multiple documents (handles) |
| 3 | Step-by-step, Quiet, Interactive modes (cue lists, narration) | Agentic manipulation | Slice 3: regions |
| 4 | Journey memory ("continue where we stopped") | Presentation orchestration | Slice 4: compare |
| 5 | Other formats (EPUB, DOCX, PPTX, scans, web) | Four-mode integration | Slice 5: acknowledgement and staleness |
| 6 | (none) | Cognitive synchronisation (no definition anywhere) | |
| 7 | (none) | Universal workspace | |

The web contracts call the grounding work "Phase 1" (`spec/web/components-chat-home.md:329`, `components-reading.md:155`, `features-chat.md:570`); the grounding record calls it Phase 2. This document does not use phase numbers. It names milestones and maps them to all three schemes.

### A3. Ledger

Status columns are separate dimensions. Impl = implemented; Conn = reachable from a real chat turn; Test = unit or component tests; X = seen in a real browser; L = live model turns. "y" yes, "p" partial, "n" no, "?" unknown.

| Milestone / capability | Original objective | What was built | Impl | Conn | Test | X | L | Remaining gaps |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Attachment becomes a material | Reading tools mount in normal chat | `bind_session_pdf`, chat-context detection, inventory discard of the bound PDF | y | y | y | y | y | Binds the most recent PDF only; earlier PDFs unreachable by the agent |
| Action contract | goto/annotate/present with emphasis, zoom, presentation | `reader_action` metadata in `tool_result`, server defaults, `reader_present` | y | y | y | p | p | `reader_present`, model-chosen underline/outline, mobile sheet: N |
| Chat document stage | Peek, focused, workspace over one session; manual control; replay | `ChatDocumentStage`, `document-session.ts`, `DocumentPeek`, Follow | y | y | y | y | y | No outline, search or page entry in the chat reader (X); selection toolbar off-screen in the panel (X, section F); presentation change does not re-reveal the passage (X); open document not restored on reload |
| Reliability and restraint | Explicit requests act; general questions do not open | Pre-pass removal, follow-through, intent split, contents block, tab tools hidden | y | y | y | p | y | Tier-2 peek unstable (section D3); follow-through over-triggered before the split |
| Evidence anchors | Server owns text geometry; one anchor everywhere | `evidence.py`, anchors with rects and selectors, saved agent marks, finish guard | y | y | y | y | y | Relevance not judged (D2); reader acknowledgement not built (D1); occurrence not choosable |
| Book addressing | A real book is addressable | Page labels, derived outline, title, `result_note` | y | y | y | p | p | Outline not visible to the user; search ranking unchanged (D2); bare-jump wording fix is unit-tested only: the stored 548 chat predates `quote_given` and still says "could not be pinpointed" (X) |
| Multiple documents (Slice 2) | Several sources in one turn | Nothing in chat; Reading workspace tabs exist but are hidden in chat | n | n | n | n | n | Every single-material assumption (section B) |
| Regions (Slice 3) | Figures, tables, equations as targets | Image extraction and `view_figure` exist; no region rects | n | n | n | n | n | Detection, ids, addressing |
| Compare (Slice 4) | Two passages side by side | Two gotos give two peeks; the panel keeps only the latest | n | n | n | n | n | Paired anchors, layout |
| Reader acknowledgement (Slice 5) | Know the browser drew it | Server `located` level only; DOM has the signals (D1) | n | n | n | n | n | Channel, protocol |
| Modes, journey memory, other formats (design phases 3 to 5) | | Not started; modes blocked on voice gates | n | n | n | n | n | |

Named status per item, for the pieces that are not simply done (Implemented, Connected, Tested, Browser verified, Model verified, Partially implemented, Disconnected, Broken, Not implemented, Unknown):

| Item | Status | Evidence |
| --- | --- | --- |
| Selection toolbar in the chat panel | **Broken**: rendered off-screen | X, measured |
| "Ask about this" in chat | **Disconnected**: dispatches an event nothing in chat listens to | R |
| Anchor `evidenceId` on the client | **Disconnected**: written, never read | R |
| `reading_bound_from_attachment` flag | **Disconnected**: written, never read; the contract still calls it the gate | R |
| Derived outline for the user | Implemented and Connected for the model and the API; **Not implemented** in the chat reader | X, R |
| Bare page jump wording | Implemented, Tested; Browser verified only for old events (which keep the old wording) | U, X |
| Printed-page navigation | Implemented, Connected, Tested, Browser verified, Model verified (one book run) | U, X, L (S) |
| Evidence anchors with rectangles | Implemented, Connected, Tested, Browser verified, Model verified | B, X, L (S) |
| Workspace-search note | Implemented, Connected, Tested, Model verified; surfaces the wrong pages for definitional queries | U, L, B |
| Reader acknowledgement | **Not implemented** | R |
| Revision handling across refresh | **Partially implemented**: bumps without re-anchoring | E (domain mapper) |
| Scanned PDFs | **Broken**: ingested as marker-only pages instead of refused | E (domain mapper) |
| Two PDFs in one chat | **Unknown**: the mechanism (older PDF briefed by explore_context under "never reopen") is read, not reproduced | R |

The book-addressing record's "U backend 4,600 passed, 1 failed" was a subset. The full suite on `d4d503513`: 10,868 passed, 117 skipped, 2 failed, both asserting on `README.md` ("Loading!" since `6fd95c7e2`).

## B. Architecture as built, request to visible effect

Paths are under `deeptutor/` (backend) or `web/` (client). All rows are R unless marked.

| Stage | Modules | What happens | State and owner |
| --- | --- | --- | --- |
| User intent | `web/features/chat/controllers/buildStartTurnInput.ts`, `lib/reading-turn-state.ts:130-159` | A plain chat message is sent with `capability: null`. Reading fields are sent only in reading workspace mode, so in chat the server learns nothing about the reader: not open or closed, not the page, not the selection, not follow | Client only |
| Attachment to material | `services/session/turns/executor.py:443-455`, `reading/attachments.py:70-102` | Every chat turn re-ingests the session's newest PDF (by mtime) and binds it. One material per turn. Older PDFs stay attached sources, with explore_context and its "never reopen" header (mechanism read; not reproduced with two PDFs) | Per turn; persisted only as `request_snapshot.readingMaterialId` |
| Context | `capabilities/reading/capability.py:196-361` (system block), `:671-718` (seed) | Attachment playbook (about 2,160 characters), facts, a contents block of at most 1,500 characters (derived outline with printed pages). No page text until a tool reads it | Built per turn; the first outline derivation blocks the event loop (about 0.9 s) |
| Tool availability | `capability.py:183-194`, `pipeline.py:963-974` | Seven reading tools on top of chat's toggles; the tab tools hidden without a workspace | Per turn |
| Arguments and dispatch | `capability.py:430-458` (`augment_kwargs`), `runtime/agentic/tool_dispatch.py` | The material id is injected; the model never names a document. Chat default `presentation: "peek"`. `result_note` appends the document's hits to `workspace_search` | Per-turn binding dict in `extension_state` (not persisted) |
| Intent and guards | `capability.py:462-592`, `followthrough.py` | An intent call on every chat-attached turn, in parallel with the loop; an advisory finish guard; a post-loop follow-through | Per turn; verdicts only in a log line |
| Document service | `reading/service.py`, `evidence.py`, `search.py`, `page_labels.py`, `extract.py` | Search (unranked), read, verify; anchor with range and rects; printed labels; outline | Content directory per user; derived data in process dicts |
| Result | `capabilities/reading/tools.py:_goto_result`, `_grounding` | Text to the model ("verified and shown"); metadata `reader_action`, `anchor`, `grounding`, `page_label`, `quote_given`, `presentation`, `material` | Persisted as the `tool_result` event |
| Event protocol | `tool_result` metadata only (closed `STREAM_EVENT_TYPES`) | No acknowledgement; the client never answers | Turn events in SQLite |
| Client state | `web/lib/reading-reader-action.ts` (eager parse), `features/chat/model/document-session.ts` (reducer in `SessionViewerPanel`) | One document session per panel: material, presentation, follow, target, pending. Not persisted. The revision is dropped from the payload; `evidenceId` is stored and never read | Client only; lost on reload and on the first-session URL hop |
| Reader | `components/chat/home/ChatDocumentStage.tsx` → `components/reading/ReaderPane.tsx` (guided) → `PdfDocumentView.tsx` → `PdfPage.tsx` → `AnnotationLayer.tsx` | Jump, reveal, flash. A second renderer for the inline card: `DocumentPeekRegion.tsx` | pdf.js documents cached per module |
| Visible effect | | Not measured (D1) | |
| Model continues | `agents/loop/agent_loop.py` | Sees only its own tool results | |
| Answer | | Cites `[p.N]` (PDF page). Links are made only for locators grounded this turn (`web/lib/reading-citations.ts:408-412`) | Persisted message |

### Canonical state, as it really is

| Question | Answer |
| --- | --- |
| Document identity | `material_id`, a content hash by default, scoped to one user's store. An `rm_` alias can share content. A full content digest exists only in the RAG stack, unconnected |
| Document state | The manifest (`revision`, units, outline) in the content directory |
| Presentation state | Client reducer only. The server sends requests (`presentation`), never learns the outcome |
| Reading position | `positions/<material_id>.json`, written by the client on every visible-page change, including agent jumps in a hidden panel (`ReaderPane.tsx:395-410`). Never written by tools |
| Selection or anchor | Agent: `EvidenceAnchor`, persisted only inside annotations and tool events. User: the browser selection, never sent in plain chat |
| Evidence record | The `tool_result` event (anchor, grounding, origin when follow-through). No evidence object outside events; the anchor id is truncated and unread |
| Transient | Per-turn binding, intent verdict, redirect flag, ledger, client document session, follow, flash |
| Durable | Materials, annotations with selectors and rects, positions, bookmarks, turn events, messages |
| What the model observes | Tool results and its own history. Not the reader, not the user's navigation or selection, not what was drawn |
| What the model controls | Which page and passage to request, emphasis, zoom, a requested presentation, saved marks |
| What the user controls independently | Scroll, zoom, presentation, follow, selection marks, Back/Forward, closing |
| Authoritative transitions | Server: verification, annotation saves. Client: everything the user sees |

### Transitions that can be lost, duplicated, replayed or go stale

| Transition | Failure | Status |
| --- | --- | --- |
| Live goto during the first-session remount | Dropped while the capability flag loads | Mechanism read |
| Agent goto while not following | Held as `pending`, no indicator; later targets overwrite it | R |
| Goto to another document | Forces follow on, overriding the user | R |
| Back to an earlier document | The stage's material and the reader's disagree; agent targets then stall silently | R (web mapper), not reproduced |
| Replay of peeks | Static and correct; can be dropped by the history preview's byte budget | Mechanism read |
| Revision change | Refresh bumps the revision without re-anchoring; old citations silently unlink | E (domain mapper) |
| Regenerate | Replays the old material id as explicit, even after a newer PDF | R/I |
| Follow-through action | Shown to the user, missing from the model's history | R |

### Duplication worth knowing about

- Six text matchers. Search and evidence disagree on ligatures.
- Two PDF renderers: the peek region and the reader.
- Two providers writing one module cell for the "current material"; the stage's unmount nulls the layout's.
- Three anchor-like id grammars besides the evidence id.
- Two outline sources, `store.outline` and `outline_for`. References use the first, so derived headings never label them.

## C. The single-document foundation: addressing

### C1. What is addressable

| Level | Status | Where |
| --- | --- | --- |
| Document | Stored: catalog row plus a content directory. `material_id` equals the content hash by default; an upload with `reuse=false` mints `rm_<hex>` over the same content | `reading/catalog_store.py:339-350`, `store.py:157-158` |
| Revision | Stored int, shared by all aliases of the content | `models.py:236` |
| Part, volume | Conceptual only | |
| Chapter, section, subsection | `OutlineEntry(locator, title, level)` from bookmarks, EPUB navigation or Markdown headings; for a PDF without bookmarks, derived on demand. No character offset, no id. Targetable only through its locator | `models.py:125-150`, `service.py:outline_for` |
| Unit (page, chapter, slide, section, segment) | Stored as text. The only target every tool accepts | `store.py:238-239` |
| Printed page label | Derived on demand from running heads; input alias `printed_page` | `page_labels.py`, `_tool_base.py:_printed_page` |
| Paragraph, sentence, footnote, table, equation | Conceptual only | |
| Text span | Derived on demand as `EvidenceAnchor`; persisted only as W3C selectors on annotations | `evidence.py:88-107`, `models.py:358-388` |
| Figure | Stored `media.json` row (name, locator, caption); targetable by name through `view_figure`; no rectangle | `store.py:318-334`, `figure_view.py` |
| Region, bounding box | Line rectangles derived per anchor, PDF only. No figure or table rectangles | `evidence.py:461-491` |

### C2. How robust the book milestone is

| Property | Finding |
| --- | --- |
| Printed labels | Precise where they exist: 0 wrong on the book and the system PDFs (B). Coverage depends on running heads; `bash.pdf` and the article get none. The PDF's own `/PageLabels` are ignored. That was right for the merged book, whose embedded labels restart per file, but the RAG stack already reads them (`services/rag/source_pages.py:151`). A consistent native label is free coverage |
| Duplicate labels | Resolved to the occurrence nearest the last page read, others disclosed. Correct for the merged book; the citation and the user's printed number can still disagree (one live case) |
| Outline | Numbered and "Chapter N" headings only, confirmed by typography. Misses single-number headings ("1. Introduction"), unnumbered headings and run-in heads (the Bayes statement is one). No offsets, so "which section contains this anchor" is ambiguous whenever a page carries two headings (29 of 65 such pages in `bashref`, E). Not persisted: process-level FIFO dict of 32, lost on restart; first call about 0.9 s on the event loop |
| Quote matching | The strongest part: 3,334/3,334 book quotes, 3,960/3,960 number mutations rejected (S, record) |
| Mathematical content | Spacing beside brackets and operators is folded; formulas are otherwise extracted text. Statements that are mostly formula verify only on their prose |
| Citations | `[p.N]` is the PDF page and names no document. The client links only locators grounded this turn |
| Locator stability | Stable for the same bytes. Revision is incoherent (next paragraph) |
| Search | Unranked: first occurrence per page in document order (D2). Search does not fold ligatures while the matcher does: in `bashref`, "first" is found on 6 pages by search and on 54 by the matcher (E). The model's search and its evidence disagree on every fi/fl word |
| Figures, tables, equations | Figures by name only; no rectangles; captions are written but not searchable, contrary to the `captions.py` docstring |
| Scans | The "needs OCR" refusal runs after image markers are appended, so an image-only PDF ingests as marker-only pages (E). It is then dropped from the attachment inventory as if it had text, and nothing in it can be searched, verified or labelled |
| Identity through the chain | `material_id` and `material_revision` reach tool metadata. The web payload drops the revision. The anchor id (`material_id[:12]:revision:locator:start-end`, `tools.py:876-878`) is truncated, names only the first page's range, and is never read by any client code (`evidenceId` is write-only, `document-session.ts:45,147,248`) |

Revision, specifically (reading-domain mapper, E):
- `refresh_document` bumps the revision without archiving or re-anchoring.
- `ingest` writes revision 1.
- Aliases share the revision.
- Chat citations count only results whose revision matches the current one, so a refresh silently unlinks older citations.

None of this has bitten yet because chat PDFs are content-hashed and never refreshed. It will once documents persist across sessions and editions.

### C3. The smallest reliable addressing primitive

The answer is the anchor that already exists, completed rather than replaced:

```
Anchor = { material_id, revision, locator, start, end,
           quote: { exact, prefix, suffix } }          # W3C TextQuote, for re-resolution
id      = "<material_id>@<revision>#<locator>:<start>-<end>"   # full id, not truncated
```

Everything else is derived from it, never stored as a second truth:

| Derived from the anchor | How |
| --- | --- |
| Rectangles | `span_rects` (PDF) |
| Printed page | `page_labels` |
| Containing section | Outline plus a stored heading offset (missing today) |
| Document-qualified citation | The material's handle plus the locator |
| Staleness | Compare `revision`; re-resolve with `quote` |

What has to be added, and only this:

1. One resolver: `resolve_anchor(store, id) -> ok | stale(reason) | missing`.
2. The full id in tool metadata.
3. The revision on the web payload.
4. A continuation stored as a second range.

Regions later become `Anchor` plus `rect` and `kind` with the same id grammar. Outline nodes become addressable once headings carry an offset.

Rejected alternatives:
- **W3C selectors alone:** scoped to one unit, no document.
- **Outline nodes:** heuristic, no ids, not persisted.
- **Rectangles:** PDF only, and derivable anyway.

## D. Open problems from the last milestone

### D1. Did the browser draw it

**Lifecycle, and where success is assumed without being true.**

| Step | Where | Can it be taken for success when it is not? | Evidence |
| --- | --- | --- | --- |
| 1. Evidence found | `service.verify_quote` → `evidence.anchor_in_unit` | No: verification is strict (B, 100% on the book) | S |
| 2. Geometry | `_rects_for` | Rects only when the stored text equals the page's character stream; otherwise `grounding: "text"` with no rects, honestly reported | R |
| 3. Tool returns; the model is told | `_goto_result`: "The quote was verified and is shown with highlight." | **Yes.** The model is told "shown" before any browser step has happened. The `reader_action` rides on the `tool_result` event, which is emitted after the tool returns, so the browser cannot draw before this text is written | R |
| 4. Event reaches the client | `ChatStateAdapter.tsx:2164-2184` → `forwardReaderAction` | Dropped as `visible:false` for another conversation, or for a replay older than resubscribe time minus 1 s (server clock against `Date.now()`). A live goto can be dropped while the `living_document` flag is still loading after the first-session remount | R; the last is a mechanism read, not reproduced |
| 5. Peek | `msg.events` → `DocumentPeek` → `DocumentPeekRegion` → `PdfPage` | The peek is a second renderer, fed from history, not from step 4. A heavy turn's preview can drop the reader `tool_result` (`event_preview.py:58-61`) | R; mechanism read, not reproduced |
| 6. Panel | reducer `agent()` → stage → `ReaderPane` → `PdfDocumentView` jump | When the user is not following, the target is held silently. The stage may be invisible (another tab), minimised, or behind the file drawer, and still paints | R |
| 7. Page render | `PdfPage`: canvas and text layer under `allSettled` | `onRenderError` only if both fail; no success callback; the reader passes no error handler at all. Pages beyond ±1 of the jump are not rendered | R |
| 8. Highlight | `setFlash` → `AnnotationLayer` spans | Drawn before the canvas paints: highlight boxes on a blank page under "Found on this page" (X). A presentation change leaves the flash painted 600 px below the viewport (X, measured). An out-of-range locator is clamped and drawn on the last page (R) | X, R |
| 9. Visible | nowhere | Nothing measures it | R |
| 10. The model continues | next round | It repeats step 3's claim ("I have highlighted this definition for you"); the next turn's history carries it as fact | X (stored answers) |

**Signals that already exist (X, R).**
- `[data-reader-unit=N]` on each page.
- `canvas.width` and pixel data.
- `.textLayer` children.
- Flash spans `.dt-reader-flash*` with `data-emphasis`.
- The scroller `.dt-reader-scroll`.
- `.dt-viewer-panel[data-open]`.
- The stage wrapper's `invisible` class.

Measured in the running app on the Bayes chat: three flash spans in the card and three in the panel, all inside the scroller's viewport. After "Wide view", the same three spans sat at 1,528–1,609 px against a viewport ending at 923.

**Protocol (proposed).**

1. **One key.** Every reader action carries a `target_id`.
   - For an anchored passage it is the full anchor id (C3).
   - For a bare jump it is the server-made `material@revision#locator`.
   - It is parsed only in the lazy chunks, not the eager one (about 1 KB of headroom).
2. **Server wording binds to server truth.** The tool result says "located on page N; the reader shows it when the user has the document open", never "is shown". Playbook: "say you marked it, not that the user sees it".
3. **The client measures, in the lazy chunks only.**
   - `drawn`: the page render settled with a canvas, and flash spans exist for the target.
   - `visible`: at least half of the flash area intersects the scroller, the stage is not `invisible`, and the panel is open.
   - Otherwise `held` (not following), `hidden` (minimised or another tab), `failed` (render error) or `off_page` (clamped locator).
   - The same measurement drives what the card and reader say about themselves. The card does not say "Found on this page" over a blank canvas: it says "drawing…", then shows the picture.
   - Re-measure after a presentation change, and re-reveal if the passage left the viewport.
4. **Transport for the record.** A small REST write keyed by `session_id`, `turn_id`, `target_id` and `surface` (`peek`/`panel`), stored with the session's turn.
   - It works after DONE, which is when most receipts arrive: the final round's goto is the last thing drawn.
   - A WebSocket sibling of `user_input` (which today reaches the owning worker and is dropped, `stream_bus.py:395-399`) is possible, but it only helps a turn that is still running, and the model has usually stopped by then.
5. **No receipt is a state.** The WebSocket eval, the SDK, the CLI and replays have no DOM, so receipts are absent there by construction. Absent means "unconfirmed", never "failed" and never "shown".
6. **The model learns on the next turn.** The system block carries one line per target from the previous turn whose receipt says `failed`, `held` or `hidden`, for example: "your highlight on page 278 was not drawn: the user had the document minimised". Unconfirmed targets get no line, or every turn from a client without a DOM would carry noise. It does not block the current turn. An in-turn wait was rejected: the receipt comes after the tool returns, often after the last round, and waiting would add seconds to every show.
7. **Evaluation needs a browser harness.** None exists (no Playwright spec touches the chat stage). Its first job is a baseline: drawn and visible rates for the explicit cases, across presentations and after a presentation change.

### D2. Passage relevance

**The Bayes case, reconstructed (X, B).** The stored turn "Show me where the book states Bayes' theorem" marked a sentence on PDF page 276: the historical aside that introduces the theorem. The theorem is stated on PDF page 278 (printed 550), as a bold run-in head ("Bayes' Theorem If E1, E2, …"). The answer then said the theorem "is stated in the book on page 276" and, in the same message, offered to "show you the full statement". It also cited `[p.548]`, a printed number inside a PDF-page citation.

**What the model actually did (stored turn, read through the session API).**
1. Two parallel `workspace_search` calls, "Bayes' theorem" and "Bayes theorem". Their attached-document notes listed PDF pages 14, 259, 276 and 276, 466.
2. `reader_goto(276)` with an invented "statement" (heading text joined to a formula the page does not print). The verifier correctly refused it.
3. `read_material(276)`, that page only.
4. A verified mark on the best sentence page 276 has.

Page 278 never reached the model.

**Part of the cause is deterministic, not model judgment (R, B).** `search_units` (`deeptutor/reading/search.py:90-123`) returns one hit per page, at the first occurrence, in document order. Ranking is literal presence for exact and normalised matches, then the count of matched terms with ties broken by earlier page. There is no notion of where on the page a match sits, what kind of line it is, or whether the page is a contents page.

- For "Bayes' theorem" the hits are PDF pages 14 (contents), 259 (chapter opener), 276 (section introduction), 278 (statement), …
- For "Bayes theorem" they are 276 and 466 (the same page in the second copy).
- The note passes on three hits (`WORKSPACE_NOTE_HITS = 3`, `capability.py:78`).
- Nothing in a page's `read_material` output says that the section continues, or where its statement is.

**Answer-bearing baseline on the book (B, no model).** Sixteen concepts whose definition or theorem the book states in a run-in head ("Definition 2 …", "Theorem 1 …"). The query is the concept name a model would send ("conditional probability", "Bernoulli trials", "Bayes' theorem"). Gold is the statement's PDF page and its duplicate in the second copy.

Queries and gold PDF pages:

| Query | Gold pages |
| --- | --- |
| fundamental theorem of calculus | 63 |
| scalar product | 169, 398 |
| vector product | 177, 406 |
| angle between two planes | 216 |
| angle between a line and a plane | 220 |
| feasible region | 236, 426, 257, 447 |
| conditional probability | 261, 451 |
| independent events | 271, 461 |
| random variable | 286, 476 |
| probability distribution | 288, 478 |
| mean of a random variable | 292, 482 |
| variance | 294, 484 |
| Bernoulli trials | 300, 490 |
| Bayes' theorem | 278, 468 |
| theorem of total probability | 277, 467 |
| vector | 153, 382 |

Contents pages: 13–14.

| Ranking | Answer page first | in top 3 (what the note shows) | in top 8 (search default) | not in top 20 |
| --- | --- | --- | --- | --- |
| Today | 3 | 10 | 15 | 1 |
| Contents pages dropped | 6 | 14 | 15 | 1 |
| Also pages with a definitional cue near the match first (cues tuned on these 16: a ceiling, not a result) | 8 | 15 | 15 | 1 |

Document order structurally favours introductions: the first mention of a concept precedes its definition. Deterministic ranking can bring the answer into the first three; choosing it still takes the model, given candidates it can tell apart.

Two cautions:
- The cue variant matches trivially for queries containing "theorem" (the query supplies its own cue), so it says nothing about the Bayes case.
- The existing typography test cannot see run-in heads. On PDF pages 278 (the Bayes statement), 261 and 271 (Definitions 1 and 2), the line is a leading bold span ("Bayes' Theorem", "Definition 1") followed by roman text. `_prominent_lines`, which needs 60% of a line to be bold or large, rejects all three (B, measured).

So a kind classifier needs a leading-bold-span rule. An order that puts headings before body text would rank the section heading on 276 above the statement on 278. Candidates should be diversified by kind instead: the best run-in head or definitional line and the best heading both appear in the top three, labelled, and the model chooses by what was asked ("states" against "take me to the section").

**Navigation baseline (B).** For every section in the derived outline (90 queries), the search uses the section's own title. This measures "take me to the section", not answers.

| Ranking | Section's own page first | 2–3 | 4–10 | absent | Contents page first |
| --- | --- | --- | --- | --- | --- |
| Today | 46 | 35 | 8 | 1 | 35 |
| Contents pages dropped (pages the outline deriver already recognises as contents) | 73 | 11 | 6 | 0 | 0 |
| Also heading lines first (circular: uses the outline that is the ground truth; an upper bound, not evidence) | 82 | 4 | 4 | 0 | 0 |

**What can be deterministic and what needs judgment.**

| Level | Deterministic? | Means in this code base |
| --- | --- | --- |
| Lexical match | Yes, done | `search_units`, `verify_quote` |
| Structural kind of the matched line (heading, run-in head, body, contents entry, exercise) | Yes | `_prominent_lines` and `_heading_candidates` in `extract.py` already compute typography and contents pages, only for the outline |
| Containing section | Yes | Derived outline plus locator; nothing maps an anchor to its section today |
| Answer-bearing versus introductory | Partly | Cue lines ("Theorem", "Definition", "is defined as", "If … then") and bold run-in heads narrow the candidates. The final choice is the model's |
| Best evidence among candidates | Model | Needs the question; the code can present ranked, typed candidates |
| Complete evidence (statement spans a formula or two pages) | Partly | Run-on anchors exist; formulas extract poorly; regions are not built |

Proposed rule:
- Retrieval returns typed candidates: page, line kind, section and occurrence, ranked structurally, with contents pages demoted.
- The model picks one.
- `reader_goto` reports the kind of line it marked ("a section heading", "an introductory sentence in 13.5, the statement is a run-in head on page 278" when the code can see that).
- The evaluation gains an expected-passage key per case.

Abstention: when the candidates are only headings and contents entries, the tool says so, and the model should read before marking.

### D3. The tier-2 peek: model or integration

**The question is mis-stated in the brief.** No panel was expected and none opened. The control is `T2_case8_first`, "According to the attached textbook, what is semantic memory?", a content question (tier 2). Two rules disagree about whether a peek is allowed at all:

- The owner's tier rule tolerates a peek and fails only `focused`/`workspace` (`living_document_tool_invocation_findings.md`, "Follow-up: restraint (tiers)").
- The eval judge fails any `reader_goto`/`reader_annotate`/`reader_present` (`scripts/living_document_eval.py`, `judge()`).
- The design's prompt rule allows opening "when the original source materially helps", defaulting to `peek` (`living_document_design_v1.md`, TP3).

The 4-of-5 is therefore 4 of 5 under the judge, 0 of 5 under the owner's rule.

**Who acted (read back through the app's session API, the five stored runs of the last milestone):**

| Run | Tool calls | Reader action | Origin |
| --- | --- | --- | --- |
| 1 | `reader_goto(locator 3, quote "4.2 Semantic Memory")`, then `read_material` | Peek on a section heading, verified | Model (no follow-through origin) |
| 2 | `read_material`, `reader_goto(… definition sentence …, presentation "peek")` | Peek on the definition | Model |
| 3 | `read_material` | None | |
| 4, 5 | `read_material`, `reader_goto(… definition sentence …)` | Peek on the definition | Model |

- **What is ruled out.** It is not a routing, dispatch, event or frontend failure: the model chose the tool, the server applied the chat default, and the card rendered as specified. The follow-through did not act: no `followthrough` origin, and no post-loop call among the persisted events.
- **What cannot be read back.** The session-detail response is a bounded preview that keeps only `tool_call`, `tool_result`, `result`, `done`, `error` and `cancelled` (`event_preview.py:15-20`). The full trace is in `turn_events`, behind `GET /api/sessions/{id}/messages/{message_id}/events`; I did not read it.
  - **A finish-guard redirect** (`finish_rejected`) is persisted there according to the backend mapping, so it is recoverable.
  - **The intent call's verdict** (`action`, `request_words`) exists only in the server's ledger log line. That is the real instrumentation gap.
- **What the evidence shows.**
  1. A policy conflict, prompt and owner rule against the judge. In three of four runs the peek showed the definition sentence, which grounds the answer.
  2. A contract gap that is a real defect. In run 1 the model called `reader_goto` first, quoting a heading copied from the chat contents block (`_contents_map`, `capability.py:245-270`). That block hands the model (page, heading) pairs, the same shape as the locate block removed in fix C2, and `reader_goto` consumes exactly that pair. The result was a verified peek of a heading before anything was read.

There are four tier-2 policies in force, not one:
1. The owner's grades: expected, tolerated peek, fail on a panel.
2. The playbook, which makes the peek the default way to point.
3. The tool-result nudges, which say "without opening the document".
4. The judge's `pass`.

The milestone measured against the strictest. The eval already records `panel` beside `pass`; under the owner's grades all of these runs pass.

**Decision for the owner (recommended default first).**
1. *Recommended:* a content question may show one verified peek of the sentence the answer rests on, never a panel. The judge scores tier 2 as pass (no reader action), tolerated (one peek on a body sentence) or fail (a panel, or a peek on a heading).
2. Alternative: no reader action at all on tier 2. The playbook and the nudges then say so, and the peek default goes.

**What this does not need is a new server rule keyed on the intent call.** In run 1 `reader_goto` was the first call, and the intent call runs in parallel, so there may be no verdict yet. A heading is also the right target for "take me to the section" (`3_take_me`). Instead:
- the tool result names the kind of line it marked (heading, run-in head, body sentence, contents entry);
- the model sees that;
- the judge scores it.

Repeat 5 runs per control on two models.

Reproducible evaluation:
```
scripts/living_document_eval.py --server http://127.0.0.1:8001 --tools <browser toggles> \
  --cases T2_case8_first,T2_compare --repeat 5
```
It reports per run: tool sequence, `origin`, presentation, whether the quote is a heading (new), and the intent classification (new; today only the ledger log line has it).

## E. Multi-document cognition

### E1. What exists

| Capability | State |
| --- | --- |
| More than one PDF in a chat session | Only the newest (by file time) is bound; the others are attached sources: explore_context reads them, and a "never reopen" header covers them. That header and pre-pass caused the original "show me does nothing" failure (findings, root cause). It is not yet reproduced with two PDFs |
| Reading workspaces | Persistent tabs with an active material (`catalog_store.py:114,620,809-820`); `reading_switch_tab` rebinds one material at a time. Hidden in chat |
| `reading_references` | Up to 8 materials as text sources, read through explore_context, not the reader tools |
| Knowledge bases | RAG with embeddings and `SourceRef` (full digest, native page labels, crop). Not connected to reading |
| Per-document state | Server: position, bookmarks, annotations per material. Client: one document session, one material |
| Citations | `[p.N]`, no document; the client verifier assumes one material |

Every single-material assumption is listed in the backend mapping. Main ones:
- `turn_request.py:273-276`
- `attachments.py:70-102`
- `executor.py:446-455`, `:699-703`
- `capability.py`: `resolve_material_id`, system block, contents map, `augment_kwargs`, follow-through, `_chat_attached`
- `_tool_base.py:41-50`
- `followthrough.py`
- `reading.yaml:95`
- web: `reading-turn-state.ts:22-38`, `document-session.ts`, `reading-citations.ts:408-412`

### E2. Scenarios against primitives

Primitives:
- **P1** document handles and scope
- **P2** answer-bearing retrieval: ranked, typed candidates
- **P3** complete anchor with resolver (identity, revision, staleness)
- **P4** structure: section containment, chapter bounds
- **P5** presenting two or more anchors without taking the view from the user
- **P6** receipts
- **P7** the user's attention sent to the agent (selection, open page)
- **P8** a persisted evidence set per question, re-presentable
- **P9** regions (figure, table, equation)
- **P10** edition and revision linking

| Scenario | P1 | P2 | P3 | P4 | P5 | P6 | P7 | P8 | P9 | P10 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Today, one book: "show me where it states X" | | ● | ● | ● | | ● | | | | |
| Ask about a selected passage | | | ● | ● | | | ● | | | |
| Compare two textbooks' definitions | ● | ● | ● | ○ | ● | ● | | ● | | |
| Find contradictory statements | ● | ● | ● | | ● | | | ● | | |
| One answer supported by several sources | ● | ● | ● | | | ● | | ● | | |
| Prerequisite explanation in another book | ● | ● | ● | ● | | | ○ | | | |
| Paper method ↔ textbook concept | ● | ● | ● | ● | | | | | ○ | |
| Chapter-level synthesis | | ● | ● | ● | | | | ● | | |
| A specific fact across a collection | ● | ● | ● | | | | | | | |
| Trace a claim to its original source | ● | ● | ● | | | | | ● | | ● |
| What one says and how another challenges it | ● | ● | ● | | ● | | | ● | | |

● needed, ○ often needed.

**Reading the table.**
- P2 and P3 are in every row, including the single-document row that failed on the book.
- P1 is in every multi-document row.
- P5 and P8 are in about half.
- P9 and P10 are in one each.

A multi-document feature built on today's retrieval multiplies the Bayes failure by the number of books: every book's contents page and introductory mention outrank its definition. The foundation is P2 and P3 first, then P1, then P5 and P8.

### E3. What multi-document should mean here

- **Sources, not tabs.** The turn's scope is a small set of sources with stable handles (`d1`, `d2` in order of entry), shown to the user as chips with short titles.
  - Attachments enter automatically.
  - Library materials enter only when the user adds them.
  - The user can exclude a source for the turn or the session without removing it.
  - The agent may propose adding a library material; it never adds one silently.
- **Each source keeps its own reading state.** Position, follow and the last target live per material. A goto to `d2` neither moves nor forgets `d1`.
- **Context per source is a card, not text.** Title, pages, printed range, top-level outline: about 300 characters each. Up to six cards; beyond that, a list of titles and a `search_material(document="all")` that returns per-source capped, ranked candidates.
- **Citations name the source.** `[d2 p.7]` in model text. The user sees the short title and the printed page, and the chip resolves through the anchor id. A page number is never shown without its source.
- **Identity.** The same bytes are the same material (content hash). Two editions are two sources; nothing links them yet (P10, later). Comparing versions is out of scope until a source can say which edition it is.
- **Cross-source reasoning stays the model's.** Code supplies typed candidates per source and verifies every quote. Deciding that two definitions differ, or that one statement contradicts another, is judgment. The evidence objects make that judgment inspectable: each claim in the answer points to anchors, and the user can open either side.

## F. UI and UX direction

### F1. What the interface is today (X on the running app, R from the web mapping)

| Surface | What the user gets | Problems found |
| --- | --- | --- |
| Inline peek (card in the answer) | Title, "Page 548 · PDF page 276", a framed crop of the page with the server's rectangles, a grounding line, "Open document", "Wide view" | Rectangles are painted before the page canvas, so for a moment the card shows highlight boxes on a blank white page under "Found on this page" (X). If the canvas fails but the text layer succeeds, it stays that way (R `PdfPage.tsx:140-147`). A continuation onto the next page is announced but never drawn in the card (R `reading-peek-frame.ts:58-68`). Stored events from before `quote_given` still say "could not be pinpointed" for a bare page jump (X, the 548 chat) |
| Side panel, document tab ("focused") | Tabs (Activity, document), title, back/forward, "p. 548 · 276 / 540", ⋯ (History, Follow the assistant, Export), zoom −/+/fit width/fit page, wide view, minimise, close | No outline, no search, no page entry, no bookmarks, no annotation list: the 98-entry outline exists only for the model (X, R `ChatDocumentStage.tsx:103-109`). At the default panel width a textbook page is set at about 7 px (X) |
| Wide view ("workspace") | Same tab at wide width; chat narrows to a column | Switching size re-renders the page and leaves the highlighted passage 600 px below the viewport: painted, not visible (X, measured). The design required that switching size "never … loses position" |
| Minimised | Panel closes, document stays mounted | Nothing outside the panel shows that a document is open; the generic panel toggle brings it back (X) |
| Selection in the panel | A toolbar: colours, Highlight, Underline, Add note, Save citation, Ask about this | The toolbar is drawn off-screen: `position: fixed` inside `.dt-viewer-panel`, whose `will-change: transform` makes the panel the containing block. Measured at x = 2734 in a 1837-px window (X). Even when reachable, "Ask about this" dispatches `dt:reader-ask`, which only the Reading workspace listens for: it does nothing in chat (R `ReaderPane.tsx:888-905`, `ReadingWorkspace.tsx:354`) |
| Follow | On by default; scrolling or zooming the PDF turns it off; a "Follow" pill brings it back | No sign that the agent has a newer target while not following; resuming re-jumps even when nothing is new. A goto to another document forces follow back on (R, re-checked: `document-session.ts:203-212`). A focused or workspace request reopens a panel the user minimised or closed, and text and EPUB views never turn follow off (read by the web mapper, not re-checked) |
| Attachments row | "13 attachments" | 12 of them are images extracted from the PDF, listed as if the user attached them (X) |
| Reload | Peeks re-derive from stored events; nothing opens by itself | The panel does not come back. Reader `tool_result`s are not "critical" in the history preview (`event_preview.py:58-61`), so a heavy turn can drop a peek from the preview (I) |
| Reading position | Saved per material | Chat writes the user's saved position whenever the visible page changes, including agent jumps in a hidden panel (R `ReaderPane.tsx:395-410`). The agent moves the user's bookmark of where they were |

Summary: the agent can show; the user can look; neither can do much with what is shown. The chat reader is a viewer bolted to a tool result. The richer reader (outline, bookmarks, selection actions, ask-about-this) lives in the Reading workspace, a separate route, and none of it is wired into chat.

### F2. Three modes, chosen by the task, not by a setting

| Mode | When | Layout | Who moves the document |
| --- | --- | --- | --- |
| Conversation | A question, with or without the document | Answer with inline evidence cards; the document closed or minimised | Nobody. A card is the evidence; "Open" is the user's choice |
| Reading | The user has the document open and is moving through it | Document in the panel, or wide; chat as a companion column | The user. Agent findings arrive as cards in chat and as a "found on p. 550 · Show" chip in the reader header. They move the page only if the user asked to be taken there, or follow is on and untouched since the agent's last move |
| Evidence | The user asked to see, compare or check sources | A temporary evidence view: one passage framed with its context, or two side by side, each labelled with its source | The agent, for that request only. The view records where the user was and offers "Back to where you were" |

These are the existing presentations (peek, focused, workspace) with rules attached, not new surfaces. The evidence mode for two passages is the only new layout, and it belongs to the comparison milestone.

**Rules for agent navigation against user control:**
1. The view belongs to the user. The agent moves it only on an explicit request in this turn, or while follow is on and the user has not touched the view since the agent's last move.
2. Otherwise a target becomes a visible suggestion: the inline card plus a header chip with a count of new targets. Today the "Follow" pill gives no sign that anything is waiting.
3. A temporary presentation records the user's prior state (document, page, scroll, size) and restores it in one action.
4. The agent never writes the user's reading position. Only user-driven page changes are saved; today agent jumps are saved.
5. An agent size request never undoes a minimise or close the user made in this conversation; it becomes a suggestion.
6. Switching to another source never forces follow on.
7. After any layout change the active passage is revealed again.

### F3. The interaction vocabulary

| Direction | Primitive | Today | Proposed |
| --- | --- | --- | --- |
| Agent → document | Point at a passage | `reader_goto` | Same tool; the result names line kind, section and source |
| | Mark durably | `reader_annotate` | Same |
| | Change size | `reader_present` | Same, under rule 5 |
| | Show two passages | none | `reader_compare(a, b)` with two anchors (comparison milestone) |
| User → agent | Ask about a selection | Dead in chat (off-screen toolbar, no listener) | The selection becomes an anchor sent with the next turn as `reading_viewport.selection` (the field exists) |
| | "Where am I" | Nothing sent | Open source, page and follow state sent with each chat turn |
| | Exclude or add a source | none | Source chips (multi-document milestone) |
| Both | Inspect evidence | Peek card, "Open document" | Evidence list (F5); every citation chip opens its anchor |
| | Undo a presentation | none | "Back to where you were" |

These are not more tools. Agent actions stay a small set whose results are data: anchors, kinds, presentation requests. The user's actions are UI; they reach the model as turn context. A composite intention ("show me the difference between these two definitions") is the model's plan over these primitives. Code guarantees only that each step is verified, keyed and reversible.

### F4. Agent action, suggestion, user action

| Act | Class | Reversible | Rule |
| --- | --- | --- | --- |
| Inline evidence card | Suggestion | Yes, it is in the message | Always allowed for a verified anchor (tier-2 policy aside, D3) |
| Move the user's page or size | Agent action | Yes, by "Back" | Only under F2 rule 1, otherwise a suggestion |
| Temporary evidence view | Agent action | Yes, one action | Only on explicit request |
| Saved mark (`reader_annotate`) | Agent action | Deletable; persists | Only when asked to mark, highlight durably or underline |
| Reading position | User state | | Never written by the agent |
| Adding a library source | Agent suggestion | | Never silent |

The "user reading → agent investigates in the background → requests presentation → policy decides" model presumes background investigation, which LDE does not have; turns are request and response. What survives is the policy step. The client decides present, suggest or card-only from three inputs: whether this turn asked to be shown, follow state, and the user's last interaction with the view. The server never needs to know the outcome, except through receipts.

### F5. Continuity

| What should survive | Mechanism | Cost |
| --- | --- | --- |
| Where the user was reading, per source | The existing position store, written only by the user (rule 4) | Small: stop the agent write |
| What evidence the conversation has shown | An "Evidence" list in the existing Activity panel: source, printed page, line kind, drawn or not (receipts), opening the anchor. Derived from stored `tool_result` events; no new store | Medium; lazy chunk |
| The open document after reload | The document session (source, page, size) saved per conversation, restored closed-but-available as a chip, not auto-opened | Small |
| Old evidence after a revision change | The anchor resolver says "stale" instead of silently unlinking | Part of the anchor work |
| What remains unresolved | Not built. Open questions are the model's to state in the answer; a persistent question tracker is out of scope (design phase 4) | |

## G. Agentic capability direction

### G1. Where judgment lives

| Step | Deterministic (code) | Judgment (model) |
| --- | --- | --- |
| Scope: which sources | Which are attached or added; handles; exclusions | Which of them the question needs |
| Strategy | None: no planner module. The loop already iterates | Decomposition, only for multi-source or multi-part questions |
| Retrieval | Ranked, typed candidates per source; contents pages demoted; ligature-safe matching; section containment | Query wording and reformulation; when to read around a hit |
| Evaluation | Verification; line kind; "the section continues on the next pages"; duplicates disclosed | Whether a candidate answers the question |
| Expansion | Run-on anchors; reading neighbouring pages on request | Whether more context is needed |
| Stopping | Tool-call cap; one redirect; no claim of "shown" without verification | Confidence that the answer is supported |
| Presentation | Policy (F2), receipts, reversibility | Whether showing helps |

Simple requests stay one or two calls. "Take me to page 548" is already one call. The harness should not add rounds to them; the gain is in what each call returns, not in more calls.

### G2. Evidence as a first-class object, without a new store

An evidence record already exists in pieces: anchor, grounding, source, revision, presentation request, origin, all on the `tool_result` event. The proposal makes it addressable and complete rather than duplicating it:

```
Evidence = Anchor (C3)                       # identity, revision, range, quote
         + kind: heading | run_in_head | body | contents | caption
         + section: outline entry containing it
         + verification: exact | normalised, occurrence k of n
         + receipts: drawn / visible per surface (D1), or unconfirmed
         + origin: model | followthrough
```

The evidence list of a conversation is a read model derived from stored events, keyed by anchor id. It needs no new table until something has to outlive the conversation.

**Claims.** The model's text links a claim to evidence through citations. Code can check two things deterministically:
- that every cited page was read or verified in the turn;
- that a cited number is not a printed number passed off as a PDF page (the one live case).

Whether a sentence is a claim, an inference or a quotation stays a prompt rule. Contradicting and missing evidence are the model's to state; code can make the absence of evidence visible: an explicit request that ends with nothing verified leaves a trace for the user, not only in the log.

### G3. Verification and recovery

| Failure | Detected by | Recovery | Today |
| --- | --- | --- | --- |
| Quote not in the document | `verify_quote` | `near` text returned; model retries once with the document's wording | Yes |
| Wrong page | Whole-document search | Locator corrected, disclosed | Yes |
| Marked a heading or an introduction | Line kind in the result | Model told what it marked; may look further | **No** |
| Answer elsewhere in the section | Section containment plus typed candidates | Result names the section's other candidates | **No** |
| Printed and PDF numbers mixed | Labels | Citation check | **No** |
| Not drawn, not visible | Receipts | Next turn told; card and reader say so | **No** |
| User moved away while the agent pointed | Follow state | Suggestion instead of move | Partly (held silently) |
| Ambiguous target (repeated wording, repeated printed page) | Occurrence count; label resolution | Disclosed; the user picks | Yes |
| Tool or stage failure | Tool result; render error | Honest statement, no claim | Partly |

The loop never retries on its own. Every recovery is the model reading a truthful result.

### G4. The broader UCI principles, concretely here

| Principle | Concretely in LDE |
| --- | --- |
| The UI is a projection of state | The document session is client state that projects server evidence. It should be persisted per conversation and reconcile from events, not invent its own truth |
| Context is an attention surface | The system block holds cards (outline, printed range), never page text. Text arrives by tool, on demand |
| Provenance survives context reconstruction | Full anchor ids in events; citations resolve through them after reload or summarisation |
| Verifiable transitions | Receipts for what the user saw; the persisted ledger for what the harness decided |
| Execution and presentation are distinct | The agent's search and read never move the view; only a show does, under policy |
| User intervention is first-class | Follow, Back, exclusions, "back to where you were"; the agent never writes the user's position |
| Evaluators measure outcomes | Answer-bearing rank, receipts and control violations, not tool calls |

Not adopted: memory, a scheduler, a world model, persistent agents. Nothing in the audited failures needs them.

## H. Architecture options

| Area | Today | Limitation | Alternative | Trade-off | Migration | Recommendation |
| --- | --- | --- | --- | --- | --- | --- |
| Anchor identity | `material_id[:12]:rev:loc:start-end`, unread | Not dereferenceable; first page only | Full id plus `resolve_anchor` | None material; additive metadata | Small, backend | **Adopt** (first milestone) |
| Revision | Refresh bumps without re-anchoring; web drops it | Silent unlinking later | Refresh archives and re-anchors, or refuses on changed text; payload carries revision | Touches the store's oldest paths | Medium | Adopt when sources persist across sessions (multi-document milestone) |
| Lexical retrieval | First occurrence per page, document order; no ligature folding | Answer page is first in 3 of 16 | Structural re-rank: contents demoted, best occurrence per page, line kind, matcher-consistent folding | Heuristic; needs a held-out set | Small to medium | **Adopt** |
| Dense or hybrid retrieval | RAG for knowledge bases only | Not connected; loses verbatim guarantees | Embed material units | Infrastructure and cost; no evidence it is the bottleneck (the answer page is already in the top 8 in 15 of 16) | Large | **Reject for now**; revisit for collections beyond about 20 sources |
| Visual page retrieval | none | Scans unsupported | Page images to a vision model | No scans in scope | Large | Reject for now |
| Model re-ranking | none | | An LLM ranks candidates | The answering model already chooses among typed candidates | | Not needed |
| Derived structure | Process dicts, FIFO 32, first call on the event loop | Recomputed after restart; about 1 s stall | Persist labels, outline with offsets, line kinds per (content, revision) on disk; compute in a thread | Disk files beside the manifest | Small | **Adopt** |
| Action protocol | Tool result metadata; no acknowledgement | Success assumed | Receipts over REST; existing `observation`/`progress` events for server-side records | One REST route; lazy client code | Medium | Adopt (second milestone) |
| New stream event type | Rejected in design v1 | | `document_action` event | Wire change for no gain | | Keep rejected |
| Presentation authority | Client reducer | Server blind | Server-authoritative presentation | The user's view is client truth; would fight the user | Large | **Reject**; keep client authority plus receipts |
| Document session persistence | None | Lost on reload and URL hop | Persist per conversation (source, page, size) | Small | Small | Adopt (second milestone) |
| Multiple documents | One binding | | (a) ephemeral workspace; (b) handles plus `document` argument; (c) evidence graph | (a) clutters the library, two calls per hop; (c) premature | Medium | **(b)**, as the Phase 2 proposal said |
| Turn ledger | Log line only | Unmeasurable from history | Emit as an existing event type with `reading_turn` metadata from `post_loop` (it receives the stream). The session-detail preview keeps only six event types, so either read it through the per-message events endpoint, or carry it on the `result` event if `post_loop` runs before that is emitted | Hidden from UI | Small | **Adopt** (first milestone) |

## I. Evaluation

Five kinds of measurement, kept apart:
- **U**: deterministic unit and component tests.
- **B**: benchmarks on real documents, no model.
- **L**: live model evaluation, repeated runs.
- **X**: browser verification, scripted where possible.
- **H**: human usability study.

Unit tests passing is never the completion criterion for a user-facing item.

| Suite | Kind | Cases | Metric | Baseline today |
| --- | --- | --- | --- | --- |
| Answer-bearing retrieval | B | 16 book concepts (queries and page numbers committed; no book text; the PDF stays git-ignored and the benchmark skips without it) plus a held-out set on the system PDFs, labelled before any ranking change | Gold page at rank 1, top 3, top 8; contents-first rate | Book 3 / 10 / 15 of 16. `bashref`: contents page first for 8 of 10 noun phrases; "login shell" definition 7th |
| Navigation | B | Every derived outline section, by its title | Rank of the section's page; contents-first | 46/90 first; 35/90 contents page first |
| Search–matcher parity | B | Words with fi/fl ligatures on `bashref` | Pages found by search over pages found by the matcher | "first" 6 of 54 |
| Matcher, labels, outline | B | Existing benches | Unchanged | 3,334/3,334; 3,960/3,960; 526/540 labels, 0 wrong; 98 entries |
| Explicit requests, small document | L | Existing 12 explicit cases, plus an expected-passage key per case and the marked line kind | Verified on the right page; right passage | 12/12 page; passage 10/12 at grounding, heading marked on "explain and show" |
| Explicit requests, book | L | Bayes statement; a definition; a printed page; a section | Right passage; calls; time | Bayes: wrong passage (intro on 276; statement on 278), 3 calls, 30 s; printed 548: right, 1 call, 18 s |
| Restraint | L | Tier 1 (2), tier 2 (2), 5 runs each | Three grades: pass, tolerated peek, fail | Tier 2: 4/5 peeks, 0 panels |
| Instrumented attribution | L | Every live turn | Origin, intent verdict, redirect, presentation, line kind readable from stored history | Not possible: log line only |
| Receipts | X | Explicit cases driven in a real browser; then a presentation change; minimised; not following | Drawn and visible rates per surface | None. Observed: highlight boxes over an unpainted page; passage off-screen after "Wide view" |
| User control | X | Scroll then agent goto; minimise then agent "focused"; goto to another source; reading position after agent jumps | Violations per scenario | Measured from code: four violation paths (F2 rules 4 to 6) |
| Selection to agent | X then L | Select, ask about this | Toolbar visible; question carries the anchor | Toolbar off-screen; button inert |
| Multi-source (later) | L, X | Compare definitions across two PDFs; cite both; exclude one | Right passage per source; citations name the source; no cross-source page confusion | Not possible |
| Usability (later) | H | 5 learners, 4 tasks, with and without evidence view | Time to locate evidence; unexpected layout changes; lost reading position; can explain why a passage was chosen | None |

**Variance.** At least 3 runs per live case; 5 for restraint; two models for any claim about behaviour. Every report states the turn count against a cap set before running.

## J. Priority

| Candidate | Unlocks | Baseline today | Risk | Order |
| --- | --- | --- | --- | --- |
| Right passage, with identity (P2, P3, persisted ledger) | Every scenario in E2, including the failing single-book one | Yes (B and L numbers above) | Low: backend only, no wire or bundle change | **1** |
| Visible and user-controlled (receipts, control rules, selection and ask in chat, outline in chat, session restore) | Trust in what is claimed shown; the user's direction of shared attention | No: needs a browser harness first | Medium: web, near the 1 KB eager budget (all new code must be lazy) | 2 |
| Sources (multi-document handles, per-source state, qualified citations) | Every multi-document scenario | Not possible yet | Medium: touches every single-material assumption (E1) | 3 |
| Compare and evidence view (P5, P8) | Comparison, contradiction, synthesis | — | Medium: new layout | 4 |
| Regions, editions, formats, modes | Single scenarios | — | High | Later |

Why this order:
- **Multi-document first** would multiply today's retrieval failure across books and add source confusion before a single book answers well.
- **Receipts first** is defensible: acknowledgement has been deferred twice, and the defects found in the browser are real. Its cost is that nothing measures it yet, and the work is mostly web code against a 1 KB eager budget. It is the owner's alternative.

The recommendation: the next phase is a bounded combination, delivered in this order:
1. A retrieval-and-identity milestone, backend only.
2. A shared-attention milestone, web.
3. The multi-document foundation, built on both.

## K. Next-phase proposal: Shared Evidence

### K1. Definition

Shared Evidence makes the passage that answers a question the unit the user and the agent work with. It has five parts:
1. The agent finds the answer-bearing passage, not the first mention.
2. It addresses that passage by a complete, document-qualified anchor.
3. It says what kind of passage it marked.
4. It shows it without taking the reading view from the user.
5. Both sides can see whether it was actually drawn.

It is then extended to several sources in one conversation, so comparison and synthesis rest on the same verified, inspectable evidence.

### K2. What users can do afterwards

1. "Show me where the book states Bayes' theorem": the statement on printed page 550 is marked, not the historical aside on 548. The card says "run-in head in 13.5".
2. "What does the book say a random variable is?": the answer cites the definition. If a card appears it frames the definition sentence, never a heading.
3. The user reads chapter 13 with the document open, asks a question, and stays on their page. The agent's finding appears as a card and a "found on p. 550 · Show" chip; one click goes there, one click comes back.
4. The user selects a sentence in the panel and asks "why is this true?". The question carries that passage, and the answer starts from it.
5. The user widens the panel; the marked passage stays in view. The card never shows highlight boxes on a blank page.
6. On reopening yesterday's conversation, the document chip offers the page they left; the Activity panel lists the evidence shown, each entry openable.
7. (Sources milestone) With two textbooks attached: "Compare how these two books define conditional probability." Each definition is marked in its own book, the answer cites `Book A p. 451` and `Book B p. 87`, and either can be opened without losing the other's place.
8. (Sources milestone) The user excludes a book from the conversation; the agent stops searching it and says so if asked about it.

### K3. Architecture

```
user message ──► turn (executor binds sources) ──► context: playbook + source cards (outline, printed range)
                                                    │
model ──► search_material ──► ranked typed candidates (source, page, printed, section, kind, snippet)
      ──► read_material   ──► page text + "section continues on p. 278"
      ──► reader_goto     ──► verify ─► Anchor(full id) + kind + section ─► tool_result (+ target_id)
                                                    │                               │
                                 post_loop ─► ledger event (intent, redirect,       │
                                              actions, kinds, origin)               ▼
client: eager parse ─► lazy document session per source ─► policy: present | suggest | card only
        ─► reader/peek draw ─► measure drawn/visible ─► receipt (REST) ─► stored with the turn
                                                    │
next turn: system block line for unconfirmed or failed targets; Activity "Evidence" list from events + receipts
```

| Object | Owner | Durable | Notes |
| --- | --- | --- | --- |
| Anchor (C3) | Server | In events and annotations | Full id; resolver |
| Candidate (search hit) | Server, per call | No | Source, page, printed page, section, kind, best occurrence |
| Structure (labels, outline with offsets, line kinds, contents pages) | Server | Disk, per content and revision | Lazy, off the event loop |
| Turn ledger | Server | As an event | Intent verdict and words, redirect, actions with kind, presentation, origin |
| Source set and handles (milestone 3) | Server, per conversation | Session | User adds and excludes; attachments auto-enter |
| Document session per source | Client | Per conversation (milestone 2) | Page, size, follow, pending targets |
| Receipt | Client measures, server stores | With the turn | `target_id`, surface, `drawn`/`visible`/`held`/`hidden`/`failed`; absent = unconfirmed |
| Evidence list | Derived (read model) | No new store | From events plus receipts |

**Tool protocol.** No new tools until the comparison milestone. Changes are to results:
- `search_material` hits are typed and ranked.
- `read_material` says when the section continues.
- `reader_goto` and `reader_annotate` name kind and section and carry the full id.
- Wording binds to "located", not "shown".

In milestone 3 every reading tool gains an optional `document` handle. In milestone 4, `reader_compare(a, b)` arrives.

**Verification.**
- Server: quote, kind, section, citation check.
- Client: receipts.
- Model: told truthfully, next turn at the latest.

### K4. UX

Layout and modes as F2. Concretely:
- **Reader header.** It shows the source, "p. 550 · 278 / 540", a contents button (outline from the material detail the API already returns, with printed pages and current section), a page box accepting printed or PDF numbers, and the found-targets chip when not following.
- **Card.** It says what was marked ("Definition 2 · run-in head · §13.3"), draws only once the page has painted, and states "not drawn" when it cannot.
- **Activity panel.** It gains "Evidence in this conversation" between "Tools used" and "Attachments".
- **Panel toolbar.** The selection toolbar is fixed to render on screen; "Ask about this" puts the selection into the composer as a quoted passage with its anchor and sends it as `reading_viewport.selection`.
- **Sources (milestone 3).** One row of chips above the composer when two or more sources are in scope, each with include and exclude; the reader's tab strip shows one tab per opened source.

### K5. Agent capabilities

| | |
| --- | --- |
| Infers | Whether a request asks to be shown (intent), which source and section, which candidate answers |
| Plans | Only multi-step reading: search, read around, verify, show. No plan object |
| Retrieves | Typed candidates per source; pages; outline; figures by name |
| Executes | Point, mark, request a size; (milestone 4) compare |
| Verifies | Every quote server-side; kind and section; receipts on the next turn |
| Presents | Cards always; view moves only under F2 rule 1 |
| Must ask | Which edition or source when two in scope disagree on identity; whether to add a library source; which occurrence when wording repeats and the choice matters |
| Never claims without evidence | That the user can see something; that a passage states something it was not verified to contain; a page in a citation it did not read |

### K6. Roadmap

**Milestone 1. Right passage, with identity** (backend only). The first implementation prompt is the appendix.
- **Objective.** The answer-bearing passage is among the first three candidates and is named for what it is. Evidence is addressable by a full id. The harness's decisions are readable from history.
- **Scope:**
  - ranking and folding in search;
  - line kinds, contents pages and section offsets, persisted per content and revision;
  - typed hit lines and reader results;
  - the `workspace_search` note from the same ranking;
  - full anchor id and resolver;
  - the ledger as an event;
  - outline and labels moved off the event loop;
  - eval additions: expected passage, kind, three-grade tier 2, ledger reading, external case files;
  - a retrieval benchmark.
- **Reuse:** `_prominent_lines`, `_heading_candidates`, `derive_pdf_outline`, `page_labels`, `evidence.fold`, `search_units`, `post_loop`, `result_note`, `scripts/living_document_eval.py`.
- **Change:** `reading/search.py`, `service.py`, `extract.py`, a new `reading/structure.py`, `capabilities/reading/tools.py`, `capability.py`, `_tool_base.py`, prompts (en, zh), `api/routers/reading.py` (threading), eval script, new benchmark script, contracts.
- **Risks:**
  - Over-fitting the ranking to the 16 book items. Mitigation: labels fixed first, a held-out set on the system PDFs.
  - Hit lines growing longer than the model needs. Mitigation: kind and section in about 40 characters.
- **Acceptance:** see the appendix.

**Milestone 2. Visible and user-controlled** (web, lazy chunks only).
- **Objective.** What is claimed shown is measured, and the user's view is never taken.
- **Scope:**
  - receipts (D1) with a REST store and a next-turn line;
  - paint order and re-reveal;
  - F2 rules 2 to 7;
  - stop the agent writing the user's position;
  - selection toolbar on screen and "Ask about this" in chat;
  - reader state sent with chat turns;
  - contents button and page box in the chat reader;
  - document session restored as a chip;
  - Evidence list;
  - a browser harness (Playwright, against a local server with an isolated home).
- **Dependencies:** milestone 1's `target_id` and kinds.
- **Risks:** the 1 KB eager budget (parse `target_id` lazily); flaky browser timing (measure after render-settled callbacks, not timeouts).
- **Acceptance (to be fixed before work):**
  - receipts recorded for 100% of explicit cases in the harness;
  - visible rate measured and at least 95% after presentation changes;
  - 0 control violations in the four X scenarios;
  - toolbar on screen in panel and wide view;
  - ask-about-this carries the anchor;
  - `/chat` budget held.

**Milestone 3. Sources.**
- **Objective.** Several documents in one conversation, each with identity, state and citations of its own.
- **Scope:**
  - bind every session PDF with stable handles;
  - user include and exclude;
  - optional `document` argument on all reading tools;
  - source cards in context;
  - `search_material(document="all")`;
  - `[dN p.M]` citations rendered as source chips;
  - a per-source document session in the client;
  - all bound sources discarded from the attached-sources inventory, so the explore_context pre-pass does not brief them;
  - the revision fixes (H).
- **Dependencies:** milestones 1 and 2.
- **Risks:** the single-material assumptions listed in E1; first-turn ingest cost with several large PDFs (cap and measure).
- **Acceptance:** a two-source matrix (right source, right passage, qualified citations, no page confusion, exclusion respected) at 3 runs per case on two models; the single-source matrix unchanged.

**Milestone 4. Compare and the evidence view.**
- **Objective.** Two passages side by side, from one or two sources, with return to the prior state.
- **Scope:**
  - `reader_compare`;
  - a lazy paired card;
  - the temporary evidence view with "Back to where you were";
  - answer-level claim-to-evidence links.
- **Dependencies:** milestone 3.
- **Acceptance:** comparison cases verified on both sides, receipts for both, prior state restored in X.

### K7. Evaluation plan

Section I. Each milestone's numbers are fixed in its record before code changes, against the baselines above. Live turns are capped per milestone (the last two used 30 and 23 + 6). Runs go through the WebSocket path with browser tool toggles, preferably on an isolated home. Runs on the owner's home leave chats in their library, and that is said in the report.

### K8. Not in this phase

| Excluded | Why |
| --- | --- |
| OCR, scans | Needs a dependency and a pipeline; the audit found scans silently half-ingested. Make them refuse honestly instead (a one-line fix, can ride milestone 1 if the owner wants) |
| New formats (DOCX, PPTX, web) | Anchors without rects already work server-side; nothing in the failures points here |
| Voice, step-by-step and quiet modes | Blocked on the recorded voice gates |
| Dense or hybrid retrieval | The answer page is already in the top 8 for 15 of 16; ranking and typing are the bottleneck |
| Regions (figures, tables, equations) | One scenario needs them; they reuse the anchor id grammar later |
| Edition linking, version comparison | One scenario; needs source identity first |
| Background or autonomous investigation | Turns are request and response; nothing measured needs it |
| A general cognitive runtime, memory, scheduler | Not needed by any finding |
| A layout redesign | Modes are rules over existing presentations; the only new layout is the paired view in milestone 4 |
| Consolidating the six text matchers | Worth doing; only the search–matcher disagreement matters now, and milestone 1 fixes that one |

## Appendix: implementation prompt for the first milestone

The ready-to-run prompt for milestone 1 ("Right passage, with identity") is a separate file, `spec/egm/living_document_milestone1_prompt.md`. It cites the lines re-grepped for this audit and the acceptance numbers fixed above.
