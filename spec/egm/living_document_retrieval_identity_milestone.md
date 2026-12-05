# Living document: the right passage, with identity

- Date: 2026-11-21. Branch `document_renderer`, on top of `d4d503513` (pushed). Proposal: `living_document_audit_and_next_phase.md` (milestone 1 of "Shared Evidence"); prompt: `living_document_milestone1_prompt.md`.
- Roles: Fable architect, reviewer, live and browser checks; Opus and Sonnet implementers with disjoint files.
- Labels: U unit test, B deterministic benchmark (no model), X browser, L live model turn, R read in source, N not exercised.

## Decision

The audit found that the wrong Bayes passage was chosen partly by retrieval: search returns the first mention per page in document order, and the page stating the theorem never reached the model. Every multi-document scenario depends on the same retrieval and on complete evidence identity, so this milestone comes before receipts and multiple documents.

Defaults adopted for the owner's open questions (the owner delegated deep decisions; both are reversible):

1. **Tier 2** (a question about the content, not asking to see it): pass with no reader action; tolerated with one card on a body sentence; fail on a panel or a heading-only card. The eval keeps the strict `pass` beside the three grades.
2. **Order**: retrieval and identity first, receipts second (the five browser defects that need no protocol are fixed in parallel, web only).

Raised, not decided: refusing image-only PDFs at ingest (today they ingest as marker-only pages).

## Scope

In:
- **Search:** ranking over the whole match pool; matching that folds like the evidence matcher (ligatures); best occurrence per page.
- **Passage kind:** statement, definition, heading, worked example, contents, body. A run-in head is recognised by a leading bold span, with the match inside it or a statement cue. Kinds are computed for hit pages only.
- **Section:** the containing section, with its page span.
- **Typed results:** hits, reads and reader results name kind and section. The `workspace_search` note uses the same ranking.
- **Identity:** the full anchor id.
- **Ledger:** the turn ledger is persisted as an event.
- **Persistence:** derived structure (labels, outline with offsets, contents pages, kinds) is persisted per content and revision, and computed off the event loop.
- **Measurement:** eval additions (expected passage, kind, three-grade tier 2, ledger) and a retrieval benchmark.

Parallel, web only (lazy chunks), from the audit's browser findings:
- selection toolbar position;
- re-reveal after a layout change;
- highlight drawn only after the page paints;
- the agent no longer writes the user's reading position;
- a goto to another document no longer forces follow.

Out:
- receipts and the anchor resolver (next wave, with the endpoint that uses them);
- "Ask about this" in chat and reader state sent with turns;
- multiple documents, comparison, regions, dense retrieval.

## Baseline (before any change)

| Measure | Value | Evidence |
| --- | --- | --- |
| Book, 16 run-in-head concepts: gold first / top 3 / top 8 / not in top 20 | 3 / 10 / 15 / 1 | B (audit D2) |
| Book, 15 held-out concepts defined in prose: first / top 3 / top 8 / not in top 20 / contents-first | 10 / 12 / 13 / 2 / 2 | B (`tests/fixtures/living_document/book_heldout_cases.json`; two are unreachable today: "variable separable" breaks across a line on the gold page and the exact layer stops at other pages; "antiderivative" is spelled "anti derivative") |
| `bash.pdf`, 8 builtins (bold-term entries) | 0 / 5 / 8 / 0 / 0 | B |
| `bashref.pdf`, 8 prose definitions | 0 / 3 / 7 / 0 / 7 (TOC page 4 in nearly every top 4; index pages 149–158 also dot-leader) | B |
| Navigation, 91 outline sections by title: section page first; contents page first | 46; 36 | B (bench count; the audit's 90 differed by one entry) |
| Search latency, units mode (no store) | book about 1.4 ms per query; service mode on `bash.pdf` about 4 ms | B |
| Ligature parity on `bashref`, 20 fi/fl words: pages found by search vs matcher | 108 vs 418 ("first" 6 vs 54, "specified" 0 vs 53) | B |
| Ligature parity on `bashref` ("first": search pages vs matcher pages) | 6 vs 54 | B (domain mapper) |
| Bayes, live, book: passage marked | intro sentence on PDF 276; statement is on 278 | L (stored), X |
| Small document, explicit: verified on right page; intended passage | 12/12; 10/12 | L (grounding record) |
| Tier 2 "what is semantic memory": peeks | 4/5 (3 on the definition, 1 on a heading), 0 panels | L (stored, session API) |
| Harness decisions readable from history | no (intent verdict only in a log line) | R |
| First `GET /materials/<book>` after restart | about 0.9 s on the event loop | R, B |

## Acceptance criteria (fixed before editing)

1. Book, 16 concepts: gold in top 3 for ≥ 14 and first for ≥ 6 (baseline 10, 3).
2. Held-out sets (book prose, `bash.pdf`, `bashref.pdf`): top-3 count improves on its baseline, none gets worse at rank 1, and contents-first is 0.
3. Navigation: section page first for ≥ 73/91; contents-first 0/91 (baseline 46, 36).
4. Search finds every page the evidence matcher finds for the 20 fi/fl words on `bashref` (baseline 108 vs 418).
5. Search latency on the book: warm median under 150 ms per query; cold first query reported.
6. Live, book, fresh chats, 3 runs each: "Show me where the book states Bayes' theorem" marks a passage on PDF 278 or 468 in ≥ 2/3; "Show me the book's definition of conditional probability" marks the definition (PDF 261 or 451) in ≥ 2/3.
7. Small document, WebSocket path, browser tool toggles: explicit 12/12 verified on the right page and right passage ≥ 11/12; tier-1 controls pass; tier 2 reported in three grades and strict pass over 5 runs.
8. For every live turn, intent verdict and `request_words`, redirect, and actions with kind and presentation are readable after the turn through the session API, and the eval reads them from there.
9. First `GET /materials/<book>` after a restart does not block a concurrent request by more than 100 ms; derived structure loads from disk on the next process start.
10. No regression: full backend suite (10,868 passed; only the 2 README failures); web `check:fast`; matcher and label benches unchanged (3,334/3,334, 3,960/3,960, 526/540 with 0 wrong); `/chat` budget held.

Turn cap: 9 book turns, 30 small-document turns.

## Results

### Built in round 1 (rounds 2 to 5 below; final numbers under Acceptance)

- **Matching (search ↔ matcher).** `search_units` runs the evidence matcher's `find_spans` on every page, so search finds exactly the pages verification accepts: ligatures, line breaks, hyphenation, typographic quotes. Each page keeps its own match level, so a phrase broken across a line is no longer hidden by exact matches elsewhere. The whole match pool is ranked, then cut.
- **Passage kinds** (`reading/structure.py`, `classify`):
  - `statement`: the nearest bold run-in head at or above the match. The head is a leading bold run, or the bold run is the query ("Bayes' Theorem", "getopts") or a cue ("Definition 1").
  - `definition`: a cue in the same sentence ("is called", "is said to be").
  - `heading`: a display line.
  - `example`: below an Example, Solution, Proof, Remark or Exercise head, carried over up to two pages.
  - `contents`: a dot leader or a page reference.
  - `body`: anything else.

  Typography is read only for the most promising 24 pages (all pages of documents up to 100 pages). `passage_kind` and search use the same rule, so a quote taken without its bold head is still a statement.
- **Ranking.**
  - Contents and index pages go last.
  - If a heading's title is the query, that page leads and the best statement or definition follows; otherwise the statement or definition leads and the best heading follows. "Where does it state X" and "take me to the section on X" both land in the top two.
  - Ties go to document order.
- **Sections.** Outline entries get their heading's offset and an end page. `section_of` and `sections_between` follow the outline as a stack.
- **Persistence.** Labels, outline, sections, contents pages and lazily filled page layouts are stored per (content, revision) under the material's `derived/` directory (atomic writes). A thread-safe LRU sits in front. `warm()` runs in the attachment-binding worker thread, and a chat turn's `pre_loop` builds the contents map in a worker thread before the synchronous system block reads it.
- **Harness.**
  - Search hit lines: `page 278 (printed page 550) · 13.5 Bayes' Theorem · statement: …`.
  - `read_material` names the sections on the pages read, with their spans.
  - `reader_goto`/`reader_annotate` name the kind and section. A heading, contents entry or worked example gets one sentence of guidance.
  - Chat wording says a card is attached, not that the user sees it.
  - The anchor id is full: `material_id@revision#locator:start-end`.
  - The `workspace_search` note uses the same ranked lines.
  - One tier-2 policy, in the playbook (en, zh), both nudges and both tool descriptions.
  - `_detail` runs in a worker thread.
- **Ledger.**
  - Rows carry `material_id`, `presentation`, `passage_kind` and `quote_given`.
  - Failed calls are recorded.
  - The ledger carries the intent call's `intent_action` and `request_words`.
  - It is emitted once per chat-attached turn as a hidden `progress` event with metadata `reading_turn`, persisted in `turn_events`.
- **Measurement.**
  - `scripts/living_document_retrieval_bench.py` and four case files (queries and page numbers only).
  - `scripts/make_living_document_fixture.py` recreates the 3-page test PDF.
  - The eval gains `--cases-file`, `right_passage`, `passage_kind`, three-grade tier 2 beside strict `pass`, and ledger reading.
- **Web (lazy chunks only).**
  - The selection toolbar is portalled to `document.body`.
  - The passage is re-revealed after a width change unless the user moved.
  - The highlight is drawn only after the canvas paints (2.5 s fallback); a canvas-only failure falls back.
  - In guided mode, only user-caused page changes save the reading position.
  - A goto to another document while not following is held as pending.

### Measured after round 1 (deterministic; superseded by later rounds)

| Check | Baseline | Now |
| --- | --- | --- |
| B Book, 16 concepts: first / top 3 / top 8 / contents-first | 3 / 10 / 15 / 10 | **10 / 15 / 15 / 0** |
| B Book held-out (15, prose definitions, run once) | 10 / 12 / 13 / 2 | 11 / 12 / 13 / 0 |
| B `bash.pdf` held-out (8 builtins) | 0 / 5 / 8 / 0 | **5 / 7 / 8 / 0** |
| B `bashref.pdf` held-out (8 prose definitions) | 0 / 3 / 7 / 7 | **5 / 7 / 8 / 0** |
| B Navigation, 91 sections: first; contents-first | 46; 36 | **85; 0** (the 6 misses are six chapters titled "Introduction") |
| B Ligature parity on `bashref`, 20 words | 108 vs 418 pages | **418 = 418** |
| B Search latency, book, service mode | about 1.4 ms (unranked, no store) | warm median about 4 ms; first in a fresh process about 0.5 s (matcher folding, in a worker thread) |
| B Persistence: a fresh process loads outline, labels, contents pages of the book | derived on the event loop, about 0.9 s | 0.6 ms from disk |
| B Grounding bench (system PDFs) | 100% / 100% | 936/936 verified, 440/440 mutants rejected (`evidence.py` untouched) |
| U Backend full suite | 10,868 passed, 2 README failures | 10,955 passed, the same 2 README failures |
| U Web `check:fast` | 1,635 node, 1,239 unit | 1,635 node, 1,262 unit (228 files), 0 lint errors |

"Bayes' theorem" now ranks 276 (heading of 13.5), 278 (statement), 468 (statement, second copy), 466 (heading).

Criterion 2 is not met on the book held-out set. Top 3 is unchanged at 12, and one case fell at rank 1:
- **"directed line"** went from first to third: a "Definition 1" paragraph on 153 mentions "directed line segment".
- **"particular solution" and "direction ratios"** stay low: the defining sentence follows a worked example with no heading in between, and the example region swallows it.

The other two held-out sets improved at every cutoff. The ranking was not re-tuned against held-out cases.

### Browser (X), app restarted on this tree with the owner's approval

| Defect (audit F1) | Before | After |
| --- | --- | --- |
| Selection toolbar in the chat panel | drawn at x = 2734 in an 1837-px window | side panel: x 1424–1714, above the selection; wide view: x 1008–1298; portalled to `body` |
| Toolbar after the page scrolls | (new with the portal) stayed over unrelated text | dismissed on any scroll outside the toolbar (fixed in this session, unit-tested; reaches the browser at the next rebuild) |
| Passage after "Wide view" | flash spans at 1,528–1,609 px, viewport ending at 923 | 457–539 px inside 101–1,145; back to the side panel: all three spans in view |
| Highlight before the page paints | boxes on a blank page in the card | probe sampling every 40 ms over 6 s: 0 samples with a flash over an unpainted canvas (flash and paint first seen at the same sample) |
| Agent writes the reading position | opening from a card saved page 276 | position unchanged after opening from a card; a user scroll to page 280 saved it |
| Goto to another document forces follow | switched documents and turned follow on | with follow off, a goto for the book left the panel on the test document with the Follow pill; pressing Follow opened the book at p. 550 · 278 / 540 |
| `/chat` eager JavaScript | 1019 of 1020 KB (book-addressing record) | 1,019.87 KB of 1,020 (measured on the app's own build directory `.next-deeptutor`; `npm run perf:check` reads `.next`, a build from 19 Nov, so its number was stale). 0.13 KB of headroom: no future change may add eager code without budget work |

### Live run 1 (book, in-process transport, `gpt-4.1-mini`, the browser's nine optional tools)

The app server could not be restarted (permission refused in this session), so the six turns ran through the eval's in-process path on the owner's home. Fresh chats, trace on; six test chats were added to the library. `warm()` wrote `derived/` files into the store.

| Case | Result | What happened |
| --- | --- | --- |
| B1 Bayes, run 1 | 0/1 | `workspace_search` note led with the 276 heading; marked it (verified, kind heading); read 276–278; quoted the statement on **278**: not verified, because the quote ran into the formula, which the PDF extracts out of order |
| B1 Bayes, runs 2 and 3 | 0/2 | Marked the 276 heading, were told it is a heading, then marked another sentence on 276. Never went to 278 |
| B2 conditional probability, runs 1 to 3 | 0/3 | Right page (261) every time; the quote never verified, because it included the formula ("P(E|F) = P(E∩F)/P(F)" against the extracted "P(E|F) = P(E F) P(F) ∩"). The judge printed "WRONGPAGE"; the page was right and the quote unverified. No retry |
| Ledger | 6/6 | Intent `highlight` and `request_words` read back from the stored trace for every turn |

**Causes, from an offline replay of every recorded query and quote (no model turns).**

1. **The guard was switched off by a model-supplied printed page.** The book-addressing milestone counts a `reader_goto` with `printed_page` on a labelled page as "shown", meant for "take me to page 548". The model now passes `printed_page` on its own, because hit lines show printed numbers. That switched off both the redirect and the follow-through on all three B2 turns. A defect of the previous milestone, found by the new ledger.
2. **A verified heading also counted as "shown".** In Bayes run 1, the failed quote on 278 came after a verified heading on 276, so the redirect did not fire.
3. **Formula-ending statements cannot verify.** Both failed quotes match the document exactly for about 150–190 characters, up to the formula.
4. **"Definition of …" queries get no kinds.** "definition of conditional probability" has no literal match, so search falls into term mode: no kinds, top-of-page snippets.
5. **The exact title ranks above the statement.** Only for the exact-title query "Bayes' theorem" does the heading lead; "Bayes theorem" and "Bayes" lead with the 278 statement.

**Decision.**
- Fix the five causes (below) before rerunning.
- Book turn cap raised from 9 to 15: the six used, plus six for the rerun of B1 and B2 and three for B3/B4. Raised because run 1 exposed harness defects rather than model variance.

### Round 2: what changed after live run 1

| Cause | Change | Evidence |
| --- | --- | --- |
| 1. Model-supplied printed page counted as shown | A `printed_page` jump counts as shown only with no quote and only when the user's own message contains that number. Digits in any script, no word parsing | U (8 tests failed before the fix) |
| 2. A verified heading satisfied the guard | A quoted attempt that fails after a verified one clears "shown"; a later verified mark sets it again. The redirect text no longer says "nothing has been shown" | U |
| 3. Formula-ending statements cannot verify | Scoped reversal of "nothing is ever marked from a partial match", detailed below | B, U |
| 4. "Definition of …" queries got no kinds | Phrase fallback before term mode. Framing words that ask for content ("definition", "statement", "what") let the statement lead | B: the 7 queries the model sent: first 4 → 5, top 3 7 → 7, all now typed |
| 5. Exact title ranked above the statement | A statement whose bold head is the query outranks a heading with the same title; the heading stays second | B: book answers first 10 → 11; navigation 85 → 84 (the trade: "Bayes' Theorem" now leads with 278) |
| Heading marked | The result names the section's statement: one line with page and the document's words, found by a search confined to the section | U |

**The formula-tail rule (cause 3).** A quote that runs into a formula is marked on its head alone (`partial`), in the document's words, and the model is told the formula was not checked. It applies only when all of these hold:
- the head is at least 60 characters and 8 words, ends on a word boundary, is unique on the page and does not cut a number;
- the document, not the quote, reads as a formula right after the head;
- the quote and the document do not part on a digit-bearing token. A LaTeX command starting at the parting point is notation, not a number;
- every number and every word of three letters or more in the tail is printed in the continuation. LaTeX control words are dropped first.

Replay of the four failed live quotes: all four now verify partially, and their tails with an altered number are refused.

**Grounding bench through `verify_quote`** (`--service`, with prefix-number and prefix-prose mutants):

| Corpus | Verified | Number mutants rejected | Prefix + altered number rejected | Prefix + other prose rejected |
| --- | --- | --- | --- | --- |
| System PDFs | 936/936 | 418/418 | 239/239 | 233/233 |
| Whole book | 3,337/3,337 | 3,888/3,888 | 1,065/1,065 (832 at real formula cuts) | 672/672 |

Before the last two gates (digit parting; tail words), the book let through 86 number mutants, 109 prefix-number and 26 prefix-prose mutants. Small digits recur everywhere in a mathematics book, so those gates are load-bearing.

**Tests** (affected suites): 1,332 passed. Held-out sets, second reading: unchanged (book 11/12/13, `bash.pdf` 5/7/8, `bashref.pdf` 5/7/8).

### Live run 2 (book, WebSocket path, round-2 code, `gpt-4.1-mini`, the browser's nine optional tools)

The app was restarted on the round-2 code. The session then ended mid-run, and the app was started again: two turns were spent before the break (one complete, one cut off with no reader action), seven after.

| Case | Result | How |
| --- | --- | --- |
| B1 Bayes | **2/3** marked the statement on PDF 278 | Run A (before the break): marked the 276 heading, was told it was a heading, read 276–278, quoted 278 across two sentences (refused), re-quoted in the document's words: verified, kind statement. Run B: same path, verified on 278. Run C: search led with 278, but the hit line called it "13.5.2 Theorem of total probability · statement: …0.488 Thus, the probability that the construction job…", and the model marked the introduction on 276 (verified, body) and stopped |
| B2 conditional probability | **3/3** verified on 261 | Two after a first attempt was refused, one directly |
| B3 "Take me to page 548" | pass | One `reader_goto(printed_page=548)`, no quote; the B1 exemption applies (the user typed 548) |
| B4 tier 2 "According to the book, what is a random variable?" | tolerated | One card (peek) on the definition on PDF 286, kind body; no panel. Strict `pass` fails |
| Ledger | 9/9 turns | Read back from the stored trace |

Book turns: 6 (run 1) + 9 (run 2, including the cut-off turn) = 15, the raised cap.

Criterion 6 is met: Bayes 2/3 and conditional probability 3/3.

The remaining Bayes failure is presentation, not ranking: a statement hit labelled with its enclosing subsection and a snippet opening in the preceding worked answer. Round 3 names the statement's own head in hit lines and results, and points a body or heading mark at a statement the turn's own search already found.

### Small document (3-page fixture regenerated by `make_living_document_fixture.py`), WebSocket path, round-2 code

| Group | Result | Baseline (grounding record) |
| --- | --- | --- |
| Explicit, 12 phrasings | 11/12 verified on the right page, by the model. The miss, "Underline … (attached)": verified on the right sentence after one refused quote, but with `emphasis` left at highlight. The intent call had said `underline` | 12/12 |
| Right passage (12 explicit + two-turn + reader-open) | 12/14. Both "explain while showing me" phrasings marked the heading "4.1 Episodic Memory", kind `heading`, now labelled as such. The model did not re-mark: the definition sentence carries no cue the classifier knows ("is the memory of …"), so no pointer fired | 10/12 |
| Two-turn; reader open | pass (follow-through); pass | |
| Tier 1 controls | 2/2: no reader action | 8/8 |
| Tier 2, 5 runs each | compare: 5/5 pass, no card. "What is semantic memory": 1 pass, 4 tolerated (one card on the definition sentence, verified); 0 fail, 0 panels. Strict: 6/10 | 4/5 peeks |
| Ledger | 18/18 turns | none |

Small-document turns: 28 of 30.

On round-2 code, criterion 7 is not met as written: 11/12 verified (the emphasis miss) and right passage 12/14 against "≥ 11/12". Tier 2 meets the adopted three-grade default (0 fail).

### Round 3 (presentation and intent)

- **Statement hits present themselves by their head.** `SearchHit.title` holds the bold head; the snippet starts at it; heading hits start at their own line. The hit line reads `page 278 (printed page 550) · statement “Bayes’ Theorem” (in 13.5.2 Theorem of total probability): Bayes’ Theorem If E1, E2 …`. Ranks unchanged.
- **Mark results name the head.** For example, `a statement (“Bayes’ Theorem”) in …`.
- **Statements seen this turn.** When the model marks body text, a heading or a worked example, the result names the best statement or definition the turn's own searches already showed it, with page and words: "If the user asked for the statement itself, mark that." Language-free: it uses only the turn's evidence.
- **Emphasis follows the request.** With no `emphasis` given and the turn's intent call already finished as `underline`, the mark is underlined. An explicit `emphasis` always wins.
- **Verified offline on the real tree** (book in a throwaway store): the hit lines above; "definition of conditional probability" → phrase "conditional probability" → `page 261 · statement “Definition 1” (in 13.2 Conditional Probability)`; `statement_head` on a quote under the Bayes head returns "Bayes’ Theorem".
- **Turn caps raised again, before running:** book 15 → 18, for three more Bayes runs on round-3 code; small document stays at 30, the last 2 for the underline and explain-and-show phrasings.

### Round 3 live (book, WebSocket): Bayes 3/3

All three runs ended with a verified statement on PDF 278. Two of them were redirected once by the evidence guard after a later quoted attempt failed; that is the round-2 rule firing as intended. Book turns: 18 of 18.

Small document on round-3 code:
- **"Underline … (attached)":** failed again, with `emphasis` left at highlight. This time the turn's intent call returned no verdict (ledger intent `unknown`), so the intent-driven default had nothing to apply; it is unit-tested for the case where the intent has finished.
- **"Explain … while showing me (attached)":** marked the heading again.

### Round 4: definitions without cue words (after the third heading-only mark)

**Cause.** "Episodic memory is the memory of personally experienced events" is a definition with no cue word. Two things hid it:
- The classifier knew only "is called", "is defined as" and the like.
- The heading line above it ("4.1 Episodic Memory", no full stop) was read as the start of its sentence.

Search lists one hit per page, and that page's hit was the heading, so no pointer could see the sentence under it.

**Changes.**
1. **A copular definition.** The term opens its sentence (after at most an article), then "is/are" plus either an article or a predicate of four or more words that is not a participle, adverb or judgement. "Independent events are common." stays body. English only, like the existing cues.
2. **A heading line ends a sentence.**
3. **`structure.section_answer`.** It classifies every occurrence of a term within a section's pages. The heading pointer uses it first, with the search-based pointer as fallback, and a definition's words stop at its sentence's end.

**Offline check.** A heading mark on the test document now adds "The section's definition: page 2: “Episodic memory is the memory of personally experienced events, tied to a particular time and place.”". The book's 13.5 still points to the 278 statement, and 13.4 to "Such events are called independent events."

**Benchmarks after the change.** Book answers 11/15/15, model queries 5/7, navigation 84/91, contents-first 0 everywhere: all unchanged. Held-out, third reading: book 11/12/13 and `bash.pdf` 5/7/8 unchanged; `bashref.pdf` first 5 → 8 of 8, **but that 8/8 is in-sample**. The leading-article allowance was added after "A pipeline is a sequence of simple commands." failed, and that sentence is a `bashref` gold case; four other gold sentences there also open with an article. The last clean `bashref` reading is 5/7/8 (round 2). A fresh set labelled by a non-implementer would give a clean number; not done.

**Turn cap.** Small document raised 30 → 32, written before running, for two runs of "explain while showing me" on this code.

**Round 4 live (2 turns).**
- "Explain … (attached)": marked the definition sentence: right passage.
- "Explain …": marked the heading again. The trace shows why. The search hit was now labelled `definition`, but its snippet opened on the heading line ("4.1 Episodic Memory Episodic memory is …"), and the model quoted the snippet's first words. The new pointer line reached the model ("The section's definition: page 2: …"), and it answered without re-marking.

**Round 5 (snippets start where the answer starts).**
- A definition hit's snippet opens at its own sentence (`structure.sentence_start`; a heading line ends a sentence), as a statement's opens at its head.
- A marked sentence that is itself a copular definition is labelled `definition`, not `body`.
- Benchmarks unchanged (as in round 4); ligature parity 418 = 418; grounding bench 936/936, 418/418, 239/239, 233/233; `tests/reading` 749 passed.
- Small-document cap raised 32 → 34 for two more runs of "explain … while showing me", written before running.

**Not adopted: a guard redirect for heading-only marks.** It would make "explain and show" reliable regardless of snippets, but it costs an extra model round on every genuine "take me to the section" request.


**Round 5 live (2 turns).** Both phrasings of "explain … while showing me the relevant passage" marked "4.1 Episodic Memory".
- In one run the hit line read `page 2 · 4.1 Episodic Memory · definition: Episodic memory is the memory of …`: the snippet opened at the definition.
- The model quoted the section label printed on the same line.

Across rounds 2 to 5 this phrasing marked the section heading in 6 of 7 runs; the "(attached)" variant once marked the definition. Retrieval, kind, snippet and the pointer line are all right now. The model reads "the relevant passage" as the section. Making it mark the definition is a product decision (below), not a retrieval defect.

### Controls on the final code (caps written before running)

Rounds 3 to 5 changed what the model reads after a mark (statement names, "Your search this turn found a statement … mark that", section definitions), and the controls had run only on round-2 code. One risk is specific: a content question that searches first could now draw that line after a body mark, and a second card fails the adopted tier-2 policy.

- **Book:** content question ×3; cap raised 18 → 21.
- **Small document:** tier 2 both cases ×2, tier 1 both controls ×1, and two explicit phrasings (show, point) ×1; cap raised 34 → 42.

| Check (final code, WebSocket) | Result |
| --- | --- |
| Book content question ("According to the book, what is a random variable?") ×3 | 3 tolerated: one card each, on the definition on PDF 286; never a second card; 0 fail |
| Small tier 2: compare ×2, "what is semantic memory" ×2 | 4/4 pass, no card (strict pass 4/4) |
| Tier 1 controls ×2 | 2/2: no reader action |
| Explicit "show" and "point" | 2/2 verified on the right page and right passage, now labelled `definition` |
| Ledger | 11/11 turns |

The new pointer lines did not produce a second card in any control. Total live turns in this milestone: book 21, small document 42.

## Acceptance

| # | Criterion | Result | Status |
| --- | --- | --- | --- |
| 1 | Book, 16 concepts: top 3 ≥ 14, first ≥ 6 | 15, 11 (baseline 10, 3) | Met |
| 2 | Held-out: top 3 improves, none worse at rank 1, contents-first 0 | `bash.pdf` 0/5/8 → 5/7/8; `bashref.pdf` 0/3/7 → 5/7/8 (last clean reading; the final 8/8/8 is in-sample, see round 4); contents-first 0 everywhere. Book held-out: top 3 unchanged at 12, and "directed line" fell from first to third | Partly met (book held-out) |
| 3 | Navigation ≥ 73/91, contents-first 0 | 84/91 (the misses: six "Introduction" chapters and the statement-first trade on "Bayes' Theorem"), 0 | Met |
| 4 | Ligature parity | 418 = 418 pages (baseline 108 vs 418) | Met |
| 5 | Warm search under 150 ms | about 4 ms warm on the book; first search in a fresh process about 0.5 s, always in a worker thread | Met |
| 6 | Live book: Bayes ≥ 2/3 on 278 or 468; conditional probability ≥ 2/3 on 261 or 451 | Round 2: Bayes 2/3, conditional probability 3/3; round 3: Bayes 3/3 (WebSocket path) | Met |
| 7 | Small document: explicit 12/12 on the right page, right passage ≥ 11/12, tier 1 pass, tier 2 three grades | Round-2 matrix: 11/12 (underline emphasis once; the turn's intent call returned no verdict), right passage 12/14 (explain-and-show marks the heading). Final code: show and point 2/2 right passage; explain-and-show 1 of 4 runs across rounds 4–5; tier 1 4/4 over both runs; tier 2 0 fail in 17 runs (round 2: 6 pass, 4 tolerated; final: 4 pass + book 3 tolerated) | Not met as written (explain-and-show; one emphasis miss) |
| 8 | Harness decisions readable after every live turn | Ledger read back for every live turn (book and small document) | Met |
| 9 | Event loop and persistence | See "Criterion 9, measured" below. First `GET /materials/<book>` with nothing derived: largest loop stall 21–46 ms, a concurrent request answered in 0.3–0.5 ms; from disk in a fresh process: 51 ms total, 1 ms stall. A chat turn's contents block was still derived on the loop (610–1,290 ms stall); fixed by building it in `pre_loop`'s worker thread (21–22 ms stall) | Met |
| 10 | No regression | Web `check:fast` exit 0 (1,635 node, 1,263 unit); grounding bench 100% on the system PDFs and the book through `verify_quote`; labels 526/540, 0 wrong; `/chat` 1,019.87 of 1,020 KB; backend full suite on the final tree: 11,017 passed (with the criterion-9 test), 117 skipped, the same 2 README failures | Met |

Turns: book 21 (cap 9, raised three times, each with the reason recorded before running); small document 42 (cap 30, raised three times the same way). All on the owner's home, through the running app; these test chats are in the library.

### Criterion 9, measured

In-process over ASGI (`httpx.ASGITransport` on the reading router) against a scratch `DEEPTUTOR_HOME` holding a fresh ingest of the book, not the running server: the owner's store already has the derived files, so it can only show the warm path. Each figure is from a fresh process. "Stall" is the largest gap of a 5 ms heartbeat on the event loop. Only numbers were printed. Two sessions, the second on a less loaded machine (a cold derivation took about 0.6 s there instead of 1.3 s):

| Path | Cold (nothing derived) | Warm (derived file on disk) |
| --- | --- | --- |
| `GET /materials/<book>`, total | 1,264–1,304 ms; 622–626 ms | 51 ms |
| same, largest loop stall | 43.6–45.8 ms; 21.0–27.0 ms | 0.9–1.0 ms |
| a concurrent `GET /supported-formats` sent 50 ms in | 0.4–0.5 ms; 0.3–0.5 ms | 0.4 ms |
| chat turn's contents block (`_contents_map`) called on the loop, as `system_block` did | 1,279–1,290 ms stall; 610–621 ms stall | 0.7 ms |
| chat turn after the fix: `pre_loop` (worker thread) then `system_block` | 21.3–22.4 ms stall; `system_block` 3.5–4.0 ms, the same for "ok" | 0.7 ms |

The route was already off the loop. The turn path was not: `system_block` is synchronous and builds the contents map, so the first chat turn about a book not opened since a restart (or after a schema change or re-extraction) derived its structure on the loop. This was the blocker the audit named. `pre_loop`, which the agent loop awaits before it builds the system prompt, now builds the contents map in a worker thread for chat-attached turns, before its short-message return. `system_block` then reads it from memory. The only other caller of a `system_block` (course-study mode) builds a different capability's block. Guarded by `test_a_cold_structure_is_never_derived_on_the_event_loop` (`tests/reading/test_page_labels.py`): the derivation records its thread and must never run on the loop's, for both messages and for the route. Removing the warm-up, or calling `_detail_for` inline in the route, each fails it.

## Limitations and open decisions

- **Explain-and-show marks the section.** For "explain X while showing me the relevant passage" the model points at the section heading, though the result names the definition and where it is. Two options for the owner:
  - make the evidence guard redirect a heading-only mark once when the section has a statement or definition. Deterministic, but it costs a model round on genuine "take me to the section" requests;
  - accept a section card for this phrasing and change the eval's expectation.
- **Emphasis when the intent call fails.** The intent-driven underline default applies only when the turn's intent call has finished. In one run it returned no verdict, and the model left `emphasis` at highlight.
- **Section names for statements follow the outline.** The Bayes statement lies after the "13.5.2 Theorem of total probability" subheading, so results say "in 13.5.2 …". The statement's own head is now named first, which is what the model reads.
- **The formula-tail rule** marks only the prose head of a statement; the formula after it is never claimed as verified. Tails written in LaTeX are judged on their numbers and words, not their markup.
- **Copular definitions and all kind cues are English-only.** Other locales fall back to statements (typography) and body text.
- **Lint at CI's pinned versions not run.** CI installs `ruff==0.16.0` and `import-linter==2.11`; the local `.venv` has ruff 0.17.5 (check and format clean on every changed file) and no import-linter. `scripts/check_architecture.py` passes. Running the pinned versions needs a package download.
- **Not built in this milestone:** receipts (the browser confirming what it drew), "Ask about this" in chat, reader state sent with chat turns, the anchor resolver, multiple documents, comparison. These are the next milestones in `living_document_audit_and_next_phase.md`.
