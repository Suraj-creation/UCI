# Living document: resume prompt for the remaining phases (milestones 2 to 4)

Paste this file's path into a new session ("Read `spec/egm/living_document_next_phases_prompt.md` and start milestone 2"), or paste its body. It is self-contained: everything the next session needs is either here or in a file named here.

---

## 0. Where the work stands (as of 2026-11-28)

Repo `/Users/shiv/Downloads/UCI/UCI` (the session's working directory is usually its parent `/Users/shiv/Downloads/UCI`). Branch `document_renderer`, pushed to `origin/document_renderer`. HEAD `b53af5d96` or later. Never merge to `main`.

**The product.** "Living Document": a PDF attached in chat becomes a reading material the agent can search, read, point at and mark. Every mark is verified against the page text on the server. The broader vision (seven phases: native experience, grounded intelligence, agentic manipulation, presentation orchestration, four-mode integration, cognitive synchronisation, universal workspace) is in `spec/egm/living_document_design_v1.md`. The phase being built is **Shared Evidence**: the passage that answers a question is the unit both the user and the agent work with, addressed by a full id, named for what it is, shown without taking the user's view, and confirmed as actually drawn. It is then extended to several sources and to comparison.

**Milestones committed and pushed:**

| Milestone | Commit | Record |
| --- | --- | --- |
| Evidence anchors (verified quotes, rects, peeks) | `dd49e104f` | `spec/egm/living_document_grounding_milestone.md` |
| Book addressing (printed page labels, derived outline, workspace-search note) | `d4d503513` | `spec/egm/living_document_book_addressing_milestone.md` |
| 1. Right passage, with identity (typed ranked search, structure, formula-tail anchors, guard fixes, ledger, 5 web fixes, loop-safe structure) | `b53af5d96` | `spec/egm/living_document_retrieval_identity_milestone.md` |

**Remaining (this prompt):** milestone 2 "Visible and user-controlled", milestone 3 "Sources", milestone 4 "Compare and the evidence view". Their design is `spec/egm/living_document_audit_and_next_phase.md` section K6. This prompt adds what milestone 1 already did, what changed since the audit, and the order of work.

## 1. Read first, in this order

1. `spec/egm/living_document_retrieval_identity_milestone.md`: the latest record. Read the sections "Acceptance" and "Limitations and open decisions" closely.
2. `spec/egm/living_document_audit_and_next_phase.md`:
   - **D1:** receipts. It covers the lifecycle table (where success is assumed without being true), the DOM signals that exist, and the proposed protocol.
   - **E:** multi-document. Use **E1** for the single-material assumptions, with file and line references.
   - **F2:** the three modes (Conversation, Reading, Evidence) and the seven rules for agent navigation against user control.
   - **F3–F5:** the vocabulary, action against suggestion, and continuity.
   - **G2–G3:** evidence as an object without a new store; verification and recovery.
   - **H:** architecture decisions. Two are already rejected: a new stream event type, and server-authoritative presentation.
   - **I, K2–K8:** evaluation, user outcomes, architecture diagram, UX, agent capabilities, roadmap, exclusions.
3. `spec/egm/living_document_tool_invocation_findings.md`: why the "never reopen" header and the explore_context pre-pass broke "show me". This is relevant to milestone 3.
4. Contracts, which you update in the same change:
   - backend: `spec/backend/domain-reading.md`, `capabilities-reading.md`, `api-reading.md`, `agents-loop.md`;
   - web: `spec/web/components-reading.md`, `components-chat-home.md`, `features-chat.md`, `tests.md`;
   - tests: `spec/tests/backend-tests.md`.
5. `spec/README.md`, `AGENT.md`, `CLAUDE.md` (EGM workflow, layering in `.importlinter` and `web/.dependency-cruiser.cjs`).
6. Project memory: `~/.claude/projects/-Users-shiv-Downloads-UCI/memory/living-document-project.md`. It covers how to run the app, measure budgets and use the benches.

The audit's line numbers predate milestone 1. Re-locate code with grep before relying on a line reference.

## 2. Rules (non-negotiable)

- Never read `.env` or `data/`. The app uses the owner's real home: test chats and ingested PDFs land in their library. Say so in the report, and offer cleanup; never delete anything unasked.
- The textbook `Mathematics-Class-12-Part-2.pdf` (repo root, 540 pages, git-ignored) never enters the repo as text. Case files may hold queries and page numbers only. Real PDFs on the Mac: `/usr/share/doc/bash/*.pdf`. Don't download third-party files or packages without asking, PyPI included.
- **Commits and pushes:** commit or push only after the owner approves; push the branch only, never to `main`, never force.
- **Live model turns are capped:** write the cap and the reason in the record before running. Milestone 1 used 63 turns (book 21, small doc 42).
- **Agents:** Fable architect and reviewer; Opus and Sonnet agents implement with disjoint file ownership. No agent builds, starts servers or commits while the dev server runs.
- **`/chat` eager JS:** it is at 1,019.87 of 1,020 KB, so there is no room for eager additions. New client code goes in lazy chunks only, and `target_id` is parsed lazily. Measure with `DEEPTUTOR_NEXT_DIST_DIR=.next-deeptutor` and a copy of `route_budgets.mjs` (`npm run perf:check` reads the stale `.next`).
- **Stream events:** no new event type; `STREAM_EVENT_TYPES` is closed. Use `tool_result` metadata, `progress`, `observation` and REST.
- Keep presentation authority on the client (H). The server learns what happened through receipts.
- Don't build features for their own sake. Each item below exists because a measured failure or a user outcome in K2 needs it. If an item stops being justified while you work, drop it and say why.

## 3. Open owner decisions: ask at the start, in one question set

1. **"Explain X while showing me the relevant passage" marks the section heading in 6 of 7 runs.**
   - Option (a): the evidence guard redirects a heading-only mark once when the section holds a statement or definition. This costs an extra model round on genuine "take me to the section" requests.
   - Option (b): accept a section card for this phrasing and change the eval's expectation.
2. **Scanned PDFs:** refuse them honestly at upload/attach (a one-line check), or keep accepting them as empty pages?
3. **CI-version lint:** may we install `ruff==0.16.0` and `import-linter==2.11` from PyPI into a scratch venv? CI pins these (`.github/workflows/tests.yml`); the local `.venv` has ruff 0.17.5 and no import-linter. The architecture check (`scripts/check_architecture.py`) passes.
4. **Live-run home:** an isolated `DEEPTUTOR_HOME` for the browser harness (preferred), or the owner's home?

If the owner doesn't answer, recommend (a) on decision 1 only if receipts show the heading cards are actually drawn and seen. Otherwise use (b).

## 4. Milestone 2: Visible and user-controlled (web, lazy chunks, plus a small backend part)

**Objective.** What the agent claims was shown has been measured as shown, and the user's view is never taken. Outcomes K2.3–K2.6.

**Already done in milestone 1. Don't redo, but verify each still holds:**
- paint-gated highlights (`PdfPage.tsx`: `onRendered`, 2.5 s fallback);
- re-reveal after a width change (`PdfDocumentView.tsx`);
- agent jumps no longer saved as the reading position (`ReaderPane.tsx`);
- switching material no longer forces follow (`document-session.ts`);
- selection toolbar portalled on screen and dismissed on scroll (`AnnotationPopover.tsx`).

**Still to build, in this order:**

1. **Baseline harness first (measuring stick before change).** Build a Playwright spec against a locally started server with an isolated home. It uploads the small fixture PDF (`scripts/make_living_document_fixture.py`) and the book. It runs the explicit "show me" cases through the real chat, then reads the DOM signals listed in D1:
   - `[data-reader-unit]`;
   - canvas pixels;
   - `.dt-reader-flash*` spans and `data-emphasis`;
   - `.dt-reader-scroll`;
   - `.dt-viewer-panel[data-open]`;
   - the stage's `invisible` class.

   It records drawn and visible rates per presentation (peek, panel, wide), both before and after a presentation change. Measure after render-settled callbacks, never timeouts. Fix the acceptance numbers in the record before writing any feature code.
2. **`target_id` on every reader action (backend).**
   - An anchored passage uses the full anchor id `material_id@revision#locator:start-end`, which already exists.
   - A bare jump uses `material@revision#locator`.
   - It goes in `reader_action` metadata from `reader_goto` and `reader_annotate` (`deeptutor/capabilities/reading/tools.py`, `_tool_base.py`).
3. **Anchor resolver (backend), `resolve_anchor(id)`.** It dereferences a full id to the material, revision, unit, range and rects. On a revision mismatch it reports that honestly. Expose it through `api/routers/reading.py`; "Ask about this" and the Evidence list use it. It was planned in milestone 1 and not built.
4. **Truthful wording (backend).** The tool result says "located on page N; the reader shows it when the user has the document open", never "is shown". `tools.py` around the `" and is shown with {emphasis}"` line still says it in reader mode. Update the playbook (`prompts/{en,zh}/reading.yaml`) the same way: "say you marked it, not that the user sees it".
5. **Receipts (web lazy chunk, plus one REST route).**
   - The client measures `drawn`, `visible`, `held`, `hidden`, `failed` and `off_page` per target and surface (peek or panel), as defined in D1.3.
   - It posts `{session_id, turn_id, target_id, surface, state}` to a small REST route, which stores it with the turn. The write must work after DONE.
   - No receipt means "unconfirmed", never "failed" and never "shown".
   - The card's self-description uses the same measurement: "drawing…", then the picture, or "not drawn".
6. **Next-turn line (backend).** The reading system block gets one line per previous-turn target whose receipt is `failed`, `held` or `hidden`. Unconfirmed targets get no line.
7. **Control rules F2.2–F2.5.**
   - When the user isn't following, a target becomes a visible suggestion: the inline card plus a header chip "found on p. 550 · Show (n)".
   - A temporary presentation records the prior state and restores it in one action.
   - An agent size request never undoes a minimise or close the user made in this conversation.
8. **"Ask about this" in chat.** Today the toolbar dispatches `dt:reader-ask`, which only `ReadingWorkspace` listens to. In chat, it should put the selection into the composer as a quoted passage with its anchor, and send it as `reading_viewport.selection`. The backend reads it in `pre_loop_seed`, so the answer starts from that passage.
9. **Reader state with chat turns.** Send the current page and selection with each chat turn when a document is open.
10. **Chat reader header.**
    - Source name and "p. 550 · 278 / 540".
    - A contents button, using the outline already returned by `GET /materials/{id}` with printed pages and the current section.
    - A page box that accepts printed or PDF numbers.
11. **Document session restored as a chip.** On reopening a conversation, offer the page the user left. Persist per conversation: source, page, size.
12. **Evidence list in the Activity panel.** "Evidence in this conversation" is derived from events plus receipts (no new store). Each entry opens through the resolver.

**Files (re-check with grep):**
- web:
  - `web/components/chat/...` (ChatStateAdapter `forwardReaderAction`, the chat document stage, `DocumentPeekRegion.tsx`);
  - `web/components/reading/{ReaderPane,PdfDocumentView,PdfPage,AnnotationLayer,AnnotationPopover,TextUnitView}.tsx`;
  - `web/features/chat/model/document-session.ts`;
  - `lib/reading-reader-action.ts` (eager: keep it minimal);
  - `reading-turn-state.ts`, `reading-citations.ts`;
- backend:
  - `deeptutor/capabilities/reading/{tools,_tool_base,capability}.py`;
  - `deeptutor/api/routers/reading.py`;
  - `deeptutor/reading/{service,evidence}.py`.

**Acceptance (fix the numbers in the record before code):**
- receipts recorded for 100% of explicit harness cases;
- visible rate at least 95% after presentation changes;
- 0 control violations in the four X scenarios of D1/F2;
- toolbar on screen in panel and wide view;
- "Ask about this" carries the anchor and the answer starts from it;
- `/chat` eager budget held;
- milestone-1 benches unchanged:
  - `scripts/living_document_retrieval_bench.py`: book 15 in the top three, 11 first;
  - navigation 84/91, contents-first 0;
  - grounding bench 100%;
  - backend suite: 11,017 passed and the same 2 README failures;
  - web `npm run check:fast` exit 0.

**Risks.**
- The 1 KB budget: everything new is lazy.
- Browser timing flakiness: use render-settled callbacks.
- Receipts as noise to the model: only negative, confirmed states produce a line.

## 5. Milestone 3: Sources (several documents in one conversation)

**Objective.** Several documents in one conversation, each with its own identity, reading state and citations (K2.7–K2.8). Use option (b) of H: handles plus an optional `document` argument. Ephemeral workspaces and an evidence graph are rejected.

**Scope:**
- bind every session PDF with a stable handle (`d1`, `d2`…), not only the newest. Remove the single-material assumptions listed in E1:
  - `turn_request.py`;
  - `reading/attachments.py` (`bind_session_pdf`, `latest_pdf_material`);
  - `executor.py` binding;
  - in `capability.py`: `resolve_material_id`, the system block, the contents map, `augment_kwargs`, the follow-through and `_chat_attached`;
  - `_tool_base.py` binding;
  - `followthrough.py`;
  - `reading.yaml`;
  - on the web: `reading-turn-state.ts`, `document-session.ts`, `reading-citations.ts`;
- user include and exclude per source: chips above the composer when two or more sources are in scope;
- an optional `document` argument on every reading tool; `search_material(document="all")` returns hits qualified by source;
- source cards in context, one compact card per source (title, printed range, outline clipped). Keep the per-turn context small;
- citations `[dN p.M]` rendered as source chips; the client verifier must stop assuming one material;
- a per-source document session in the client; the reader's tab strip shows one tab per opened source;
- every bound source removed from the explore_context attached-sources inventory, so the pre-pass and the "never reopen" header never brief them (the original "show me does nothing" root cause);
- the revision fixes from H: a refresh re-anchors or refuses on changed text, and the payload carries the revision.

**Measure first:**
- ingest cost on the first turn with several large PDFs, then cap it;
- the warm-up must stay off the event loop: the criterion-9 guard test pattern in `tests/reading/test_page_labels.py` extends to N sources.

**Acceptance:**
- a two-source matrix at 3 runs per case on two models, covering:
  - right source and right passage;
  - qualified citations, with no page confusion between books;
  - exclusion respected, and the agent says so when asked about an excluded book;
- the single-source matrix unchanged.

## 6. Milestone 4: Compare and the evidence view

**Objective.** Two passages side by side, from one source or two, with a return to the prior state.

**Scope:**
- `reader_compare(a, b)`, taking two anchors or two (document, query) pairs and verifying both sides;
- a lazy paired card;
- the temporary Evidence view (F2 mode 3) with "Back to where you were";
- answer-level links from claims to evidence: each cited claim opens its anchor through the resolver.

**Acceptance:**
- comparison cases verified on both sides;
- receipts for both passages;
- prior state restored, checked in the browser.

## 7. Method for every milestone

1. **Before code:** write the milestone record at `spec/egm/living_document_<name>_milestone.md`. It holds:
   - the decision;
   - baselines measured now;
   - acceptance numbers;
   - the live-turn cap.
2. **Measuring sticks before features.** Use a deterministic bench or harness first; live model turns only for what needs the model.
3. **Implementation:** by agents with disjoint file ownership. Fable reviews every diff against the contracts and the K2 outcomes.
4. **Verification, in order:**
   - unit tests, each with a mutation check (remove the fix and confirm the test fails);
   - the benches;
   - the browser harness;
   - a few capped live turns through the WebSocket path:
     ```
     scripts/living_document_eval.py --server http://127.0.0.1:8001 --home "$PWD" --tools brainstorm,geogebra_analysis,paper_search,reason,web_search,preprint,research_audit,research_lit,exec
     ```
   - the turn ledger, read back for every live turn: `GET /api/sessions/{id}/messages/{message_id}/events`, hidden `progress` events with `reading_turn` metadata.
5. **Honest report:**
   - what is met, partly met or not met, with numbers;
   - in-sample against held-out results: never tune on a held-out case and still call it held-out;
   - side effects on the owner's home;
   - turns spent;
   - what was not run.
   Update the contracts, the record and the project memory. Then ask before committing.

**Running the app:** `.venv/bin/python -m deeptutor_cli.main start --home "$PWD" --no-browser` from the repo. The backend runs on 8001, the web on 3782, and the web rebuilds in about 2 minutes after source changes. To stop it, send SIGINT to the python process, not its zsh wrapper. Restarts need the owner's OK once per session.

**Lessons that cost time before:**
- The model quotes the first words of a search snippet, so snippets must start where the answer starts.
- Chrome extension JS output containing `?=&%;` is withheld; strip those characters first.
- Triple-click selects the watermark; use a programmatic Range.
- The session scratchpad is wiped between sessions: regenerate fixtures, don't assume they exist.
- A mocked `time.sleep` proves wiring only. Measure loop stalls in-process over ASGI against a scratch `DEEPTUTOR_HOME` with a fresh ingest, using a 5 ms heartbeat and printing numbers only.

## 8. Not in this phase (K8)

These need an owner decision to start:
- OCR and scans (beyond refusing them honestly);
- new formats (DOCX, PPTX, web);
- voice, step-by-step and quiet modes (blocked on the voice gates);
- dense or hybrid retrieval;
- figure, table and equation regions;
- edition linking;
- background or autonomous investigation;
- a general cognitive runtime;
- a layout redesign;
- consolidating the six text matchers.
