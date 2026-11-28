# Living document, milestone "Right passage, with identity": implement and verify

Repo `/Users/shiv/Downloads/UCI/UCI`, branch `document_renderer` (HEAD `d4d503513` or later). Read first:
- `spec/egm/living_document_audit_and_next_phase.md` (sections C, D2, D3, G2, H, I, K6);
- `spec/egm/living_document_book_addressing_milestone.md`;
- contracts `spec/backend/domain-reading.md`, `spec/backend/capabilities-reading.md`.

Update the contracts in the same change.

**Roles.** Fable architect, reviewer, live and browser checks. Implementation by agents with disjoint file ownership:
- **Opus A, retrieval and structure:** `deeptutor/reading/search.py`, `service.py`, `extract.py`, a new `deeptutor/reading/structure.py`.
- **Opus B, harness:** `deeptutor/capabilities/reading/tools.py`, `capability.py`, `_tool_base.py`, `prompts/{en,zh}/reading.yaml`, `deeptutor/api/routers/reading.py`.
- **Sonnet, measurement and tests:** `scripts/living_document_eval.py`, a new `scripts/living_document_retrieval_bench.py`, `tests/reading/*`, the contracts.

No agent builds, starts servers or commits while the dev server runs.

**Rules.**
- Never read `.env` or `data/`.
- The book `Mathematics-Class-12-Part-2.pdf` is git-ignored and its text never enters the repo. Case files holding only queries and page numbers may be committed; tests and benchmarks that need the PDF skip when it is absent.
- Backend only: no web change in this milestone. `/chat` stays at its budget.
- Push the branch only, after the owner approves; never merge to `main`.

## Step 0: fix the measuring sticks before touching ranking

1. Write `scripts/living_document_retrieval_bench.py`. Inputs: a PDF and a JSON case file `[{query, gold_pages[], kind?}]`. It reports rank of the first gold page (1, ≤3, ≤8, >20), contents-page-first count, and per-case top 4. It uses the store-free path (`pymupdf` page text = unit text) and must also run through `service.search_material` once milestone code exists.
2. Case files:
   - **Book:** the 16 concepts and gold pages in the audit's D2, committed as `tests/fixtures/living_document/book_answer_cases.json`.
   - **Held-out:** 10 queries on `/usr/share/doc/bash/bashref.pdf` and `bash.pdf`, gold pages labelled by reading the pages before any ranking code changes. These are committed under `tests/fixtures/` as queries and page numbers only.
   - **Navigation:** every derived outline section of the book, by title.
3. Record baselines. Expected from the audit, to be reproduced:

   | Set | Baseline |
   | --- | --- |
   | Book answer-bearing | 3 / 10 / 15 of 16 |
   | Navigation | 46/90 first, 35/90 contents-first |
   | Ligature parity on `bashref` | "first" 6 vs 54 pages |
   | Held-out | measure |

## Step 1: build

- **Structure** (`reading/structure.py`, lazy, per `(content_id, revision)`, persisted beside the manifest, computed off the event loop):
  - contents pages, reusing the listed-entry detection in `extract._heading_candidates` (`extract.py:394`);
  - line kinds (heading, run-in head, body, contents entry, caption), computed only for pages that are search hits, not the whole book:
    - `_prominent_lines` (`extract.py:425`) for whole-line headings;
    - a leading-bold-span rule for run-in heads, which `_prominent_lines` rejects (measured on PDF pages 278, 261, 271);
    - cue patterns for definitional body sentences;
  - outline entries with character offsets;
  - `section_of(locator, offset)`.

  Move `page_labels` and `outline_for` (`service.py:264`, `:328`) onto this persistence; keep their signatures. Replace the FIFO dicts (`service.py:51-52`).
- **Search** (`search.py:90-207`, `service.search_material` at `service.py:179`):
  - literal matching folds the way `evidence.fold` (`evidence.py:184`) does, so ligatures match;
  - choose the best occurrence per page, not the first;
  - rank: contents pages last. Diversify by kind: the best run-in head or definitional line and the best heading both appear in the top three, so "states X" and "take me to the section on X" each have their target. Document order breaks ties;
  - the hit carries kind and section.

  Do not add embeddings.
- **Results** (`tools.py`):
  - `SearchMaterialTool` (`:222`) hit lines add kind and section in about 40 characters;
  - `read_material` adds "section continues on p. N" when the page ends inside a section;
  - `_goto_result` (`:783`) and the annotate result name kind and section, and say "located", not "shown";
  - `_grounding` (`:863-879`) emits the full anchor id `material_id@revision#locator:start-end`;
  - add `service.resolve_anchor(store, id) -> ok | stale | missing`.
- **Note** (`capability.py:594`): `tool_result_note` uses the same ranked, typed hits.
- **Ledger:** `post_loop` (`capability.py:528`) emits the ledger it now only logs (`:858`) as an existing event type (`progress` or `observation`) with metadata `reading_turn`. Content: intent action and `request_words`, redirected, actions with tool, origin, locator, verified, kind, presentation, material.
  - Rows come from `_record_action` (`_tool_base.py:163`); add the missing fields there.
  - Verify the web ignores the event (no visible row).
  - The session-detail preview keeps only `tool_call`, `tool_result`, `result`, `done`, `error`, `cancelled` (`services/session/event_preview.py:15-20`). Either carry `reading_turn` on the `result` event (check that `post_loop` runs before it is emitted), or read it through `GET /api/sessions/{id}/messages/{message_id}/events`.
- **API:** `get_material` (`reading.py:1147`) runs `_detail` (`:1574`) in a thread.
- **Prompts:** one line each, en and zh: "a search hit or mark names its kind; a heading marks where a section starts, quote the sentence itself to show a definition or statement".
- **Eval** (`living_document_eval.py`):
  - `--cases-file` for external cases;
  - an `expect_passage` substring per case, scored as `right_passage`;
  - record kind from metadata;
  - tier-2 three-grade score (`pass`, `tolerated`, `fail`) beside the existing `pass`;
  - read the `reading_turn` ledger from events.
- **Scans** (optional, owner to confirm): refuse an image-only PDF honestly instead of ingesting marker-only pages (`extract.py`, the refusal before image markers are appended).

## Step 2: acceptance (fixed now)

| # | Criterion | Baseline |
| --- | --- | --- |
| 1 | Book answer-bearing: gold in top 3 for ≥14/16 and first for ≥6/16 | 10, 3 |
| 2 | Held-out set: gold in top 3 improves on its recorded baseline, and contents-first is 0 | measured in step 0 |
| 3 | Navigation: section page first for ≥73/90; contents-first 0/90 | 46, 35 |
| 4 | Search finds every page the matcher finds for 20 fi/fl words on `bashref` | "first" 6 vs 54 |
| 5 | Live, book, fresh chats, 3 runs each: "Show me where the book states Bayes' theorem" marks a passage on PDF 278 (or 468) in ≥2/3; "Show me the book's definition of conditional probability" marks the definition (PDF 261 or 451) in ≥2/3 | Bayes 0/1 |
| 6 | Small document, WebSocket path, browser tool toggles: explicit 12/12 verified on the right page and `right_passage` ≥11/12; tier 1 controls 4/4 pass; tier 2 reported in three grades over 5 runs each | 12/12; passage 10/12; tier 2 4/5 peeks |
| 7 | Full anchor id in metadata; `resolve_anchor` returns `ok`, `stale` after a revision bump, `missing` for an unknown material (unit tests) | none |
| 8 | For every live turn, intent verdict and `request_words`, redirect, and actions with kind and presentation are readable after the turn through the session API (detail or per-message events endpoint, whichever the build chose), and the eval reads them from there | intent verdict log only |
| 9 | First `GET /materials/<book>` after a restart does not block a concurrent request by more than 100 ms; derived structure loads from disk on the second process start | about 0.9 s on the loop |
| 10 | No regression: full backend suite (baseline 10,868 passed, only the 2 README failures); `npm run check:fast`; matcher and label benches unchanged (3,334/3,334, 3,960/3,960, 526/540 with 0 wrong) | as stated |

**Turn cap:** 9 book turns, 30 small-document turns. Report the counts used.

**Run commands:**
- App: `.venv/bin/python -m deeptutor_cli.main start --home "$PWD" --no-browser` (backend 8001, web 3782). It uses the owner's home; say so and offer cleanup, never delete.
- Live: `scripts/living_document_eval.py --server http://127.0.0.1:8001 --home "$PWD" --tools <browser toggles> --repeat N`.
- Benchmarks: `scripts/living_document_grounding_bench.py <pdfs>` and the new retrieval benchmark.

**Report:** a milestone record `spec/egm/living_document_retrieval_identity_milestone.md` in the format of the book-addressing record:
- decision, baseline, acceptance fixed before editing;
- results built and measured with labels U, B, X, L;
- acceptance table, limitations.
