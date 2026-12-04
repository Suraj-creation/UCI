# Living document: visible and user-controlled (milestone 2)

- Date: 2026-11-28. Branch `document_renderer`, on top of `2e738d56d` (pushed; `b53af5d96` milestone 1 plus the resume prompt). Proposal: `living_document_audit_and_next_phase.md` K6 milestone 2, D1, F2; brief: `living_document_next_phases_prompt.md` §4.
- Roles: Fable advisor and reviewer; this session architects, reviews diffs and runs the browser and live checks; Opus and Sonnet implement with disjoint files.
- Labels: U unit test, B deterministic benchmark (no model), X browser, L live model turn, R read in source, N not exercised.

## Decision

Milestone 1 made the passage right and addressable. What the agent claims was shown is still never measured (D1 step 9), and four code paths let the agent take the user's view (F2 rules 2–5). This milestone makes "shown" a measured fact and keeps the view the user's. It comes before multiple sources because every multi-source scenario (compare, exclude, cite) shows evidence and must be able to say whether it was drawn.

Owner decisions taken at the start of this session (2026-11-28):

1. **Explain-and-show** (marks the heading in 6 of 7 runs): decide after receipts. Adopt the guard redirect only if receipts show heading cards are actually drawn and seen. Otherwise accept the section card and change the eval's expectation.
2. **Scanned PDFs:** refuse honestly. A PDF with no extractable text on any page is refused at ingest, before image markers are appended (today the markers make a scan look like text).
3. **CI-version lint:** `ruff==0.16.0` and `import-linter==2.11` installed into a scratch venv in the session scratchpad (not the project `.venv`).
4. **Live-run home:** isolated. The browser harness uses a throwaway `DEEPTUTOR_HOME` under the system temp directory; nothing reaches the owner's library.

## The measuring stick: a deterministic browser harness

The existing e2e fixture stack (`web/scripts/e2e-fixture-stack.mjs`, `deeptutor/testing/turn_fixture.py`) runs the real backend, WebSocket, executor and store against a throwaway home with a scripted model. It refuses any home outside the temp directory and any non-loopback bind. It streamed text only. This milestone extends the script with **reader scripts**: a `[[e2e:reader-…]]` marker makes the first main-loop completion stream a `reader_goto` tool call with fixed arguments (`locator`, `quote`, `presentation`), and the round after the tool result stream final text. Side calls (intent, follow-through: `tool_choice` is a dict) keep their current text reply, so they return no verdict.

Consequences:
- Drawn and visible rates are measured with **zero live model turns** and no provider keys (the CI model catalog).
- Everything between the tool result and the pixels is real: verification, anchor, rects, event, client reducer, renderers.
- Model behaviour (which passage, whether it calls the tool) is out of the harness by design. Live turns stay for that, and are capped below.

Browser: `@playwright/test` 1.57 expects Chromium revision 1200, which is not cached (1243 and 1248 are). Nothing is downloaded. The harness runs with the installed Google Chrome (`channel: "chrome"`).

Test document: the 3-page fixture from `scripts/make_living_document_fixture.py`, regenerated per run. The book is used only when present (it is git-ignored) and only by page number and query.

## Definitions (fixed before code)

**Target.** One reader action emitted in a `tool_result` (`reader_action` goto or annotate) with `verified: true` and `grounding: "located"`. The denominator of every rate is targets emitted, read from the turn's events, never cases: a turn where the model does not call the tool has no target and does not enter a drawn rate.

**`target_id`.** The full anchor id `material_id@revision#locator:start-end` for an anchored passage; `material_id@revision#locator` for a bare jump. It rides in the `reader_action` metadata. It is parsed only in lazy chunks.

**Surfaces.** `peek` (the inline card in the answer) and `panel` (the chat document stage at any size: focused or wide).

**States, per (target, surface):**

| State | Meaning |
| --- | --- |
| `drawn` | The page render settled with a painted canvas, and flash spans for the target exist on that page |
| `visible` | Drawn, and at least half of the flash area intersects the visible viewport. Panel: the `.dt-reader-scroll` box, the stage not `invisible`, `.dt-viewer-panel[data-open]`. Peek: the card's clipping window (an `overflow-hidden` box that frames only the first block of rects), then the browser viewport; measured when the card first enters view, since a card below the fold is legitimately not yet seen |
| `held` | Panel only: the user is not following, so the target was kept as a suggestion and not moved to |
| `hidden` | Panel only: the stage is minimised, closed, or behind another tab |
| `failed` | The page render reported an error, or the canvas never painted before the fallback |
| `off_page` | The locator was clamped (outside the document). The tool rejects out-of-range locators, so this is covered by unit test only; dropped if unreachable |

A receipt is the latest state per (turn, target, surface), an idempotent upsert. **No receipt means "unconfirmed"**, never "failed" and never "shown". Clients without a DOM (eval, SDK, CLI, replays) produce none.

**Seen (stickiness).** A target counts as seen if any surface ever reported `visible`. A later minimise by the user does not unsee it. The next-turn line is produced only for a target that was never seen and whose latest receipts include `failed`, `held` or `hidden`. The line is built from the stored enum and the server-known page, never from client text.

**Control violation.** In the four scenarios of audit §I "User control":
1. The user scrolled the panel (follow off), then the agent points: the view moves → violation. Expected: a header chip "found on p. N · Show (n)" and the card; the page does not move.
2. The user minimised (or closed) the panel, then the agent asks `focused`/`workspace`: the panel reopens → violation. Expected: a suggestion.
3. The agent points into another source while the user is not following: follow turns on or the view switches → violation (fixed in milestone 1; re-verified).
4. The agent's jump changes the saved reading position → violation (fixed in milestone 1; re-verified).

**Agreement.** The harness measures the same states from the DOM independently, and compares them with the receipts the server stored. "Receipts recorded" alone would pass with wrong receipts.

## Baseline (measured now, before any change)

| Measure | Value | Evidence |
| --- | --- | --- |
| Retrieval bench, book 16 concepts: first / top 3 / top 8 / contents-first | 11 / 15 / 15 / 0 | B (`2e738d56d`) |
| Book held-out 15 | 11 / 12 / 13 / 0 | B |
| Navigation 91 sections: first; contents-first | 84; 0 | B |
| Grounding bench, system PDFs, through `verify_quote` | 936/936 verified; 418/418, 239/239, 233/233 mutants rejected | B |
| Web `check:fast` | exit 0; 228 files, 1,263 unit tests; 0 lint errors (52 warnings) | U |
| CI-version lint (`ruff==0.16.0` check and format, `import-linter==2.11`, scratch venv) | clean; 3 of 3 import contracts kept (closes the milestone-1 limitation) | B |
| Backend suite | 11,017 passed, 117 skipped, the same 2 README failures (13 min) | U |
| `/chat` eager JS | 1,019.87 of 1,020 KB (milestone-1 record; re-measured at the first web change) | B |
| Receipts | none exist; drawn and visible never measured | R |
| Harness drawn / visible per surface (unchanged web code, 2 identical runs) | peek 32/32, 32/32; panel 24/24, 24/24 (focused 16, wide 8) | X |
| Harness, presentation changes on a panel target | side → wide 8/8 visible; wide → side 8/8; minimise 8/8 hidden (expected); reopen 8/8 visible | X |
| Harness, heading card (peek) | drawn 3/3, visible 3/3 | X |
| Harness, first turn of a first visit, `focused` sent at once | panel never appeared in 1/6, 0/6 and 2/6 runs (a probe: 3/4); a call delayed 4 s never missed (18/18) | X |
| Control violations (harness) | S1 0 (view held, but silently: no indicator, nothing drawn); S2 2 (a `reader_goto` focused and a `reader_present` focused each reopen a user-minimised panel); S3 0; S4 0 (after a harness fix: the first two runs counted the user's own debounced save) | X |
| Tool wording in reader mode | "The quote was verified and is shown with highlight" (`tools.py` `_goto_result`, non-chat branch) | R |
| "Ask about this" in chat | dispatches `dt:reader-ask`; nothing in chat listens | R |
| Reader state with chat turns | not sent | R |

## Acceptance criteria (fixed before feature code)

0. **First-visit drop:** the mechanism is made deterministic first (a `page.route` delay on the capability flag or the lazy panel chunk that makes the drop happen every time), and that case then passes N of N with N ≥ 10. 12 clean random first visits alone would pass an unfixed build about 11% of the time.
1. **Receipts recorded** for 100% of targets in the harness's explicit cases, on every surface the target reached.
2. **Agreement:** receipts equal the harness's own DOM measurement for 100% of (target, surface) pairs, including `hidden` (minimise), `held` (S1) and `failed` (PDF request aborted by the harness), not only `visible`.
3. **Drawn: N of N** targets on the peek and on the panel, with N ≥ 8 per surface (the scripted cases repeated). The harness is deterministic, so any miss is a defect to explain, not a rate to average.
4. **Visible: N of N** on the panel after each presentation change (side → wide → side, reopen after minimise), with N ≥ 8. Already met at baseline on the fixture, so it is a regression guard; a long synthetic PDF with the target deep in it is tried once to look for the audit's wide-view defect.
5. **0 control violations** across the four scenarios, each run in the harness.
6. **Unconfirmed is not failure:** a turn run over the WebSocket eval path (no DOM) produces no next-turn line (U plus one L check).
7. **Next-turn line:** a target with a stored `hidden`/`held`/`failed` receipt and never seen produces exactly one line in the next turn's system block; a seen target produces none (U).
8. **Truthful wording:** no tool result or playbook line says the user sees something (U; grep over `tools.py` and `prompts/*/reading.yaml`).
9. **Toolbar** on screen in side and wide views (X, harness).
10. **Ask about this in chat:** the composer receives the quoted passage with its anchor; the turn request carries `reading_viewport.selection`; the backend's `pre_loop_seed` starts from it (U for wiring, X for the composer, one L run for "the answer starts from it").
11. **Resolver:** `GET` on a full anchor id returns material, revision, unit, range and rects; on a revision mismatch it says so (U).
12. **`/chat` eager budget held** (≤ 1,020 KB on `.next-deeptutor`).
13. **No regression:** retrieval bench (book 11/15, held-out 11/12/13), navigation 84/91 with contents-first 0, grounding bench 100%, backend suite at its baseline, web `check:fast` exit 0.
15. **Decision 1 (heading redirect), live:** "explain … while showing me the relevant passage" marks the definition in ≥ 3 of 4 runs on the small document; "take me to the section on episodic memory" still ends on the heading in 2 of 2, with its extra model rounds counted and reported.
14. **Scans refused:** an image-only PDF raises a clear ingest error; chat turns on a session holding one stay unbound and do not error (U).

## What the baseline changed

Measured on the 3-page fixture with the deterministic harness (`web/tests/e2e/living-document-receipts.audit.ts`; `cd web && node scripts/e2e-fixture-stack.mjs --living-document`):

- **Drawing is already right on the fixture.** Milestone 1's paint gate and re-reveal hold: every target reached is drawn and visible, including after size changes. The audit's "spans 600 px below the viewport after Wide view" does not reproduce on a 3-page document. It may need a long document; the book is git-ignored, so the harness cannot carry it.
- **Receipts are still needed, for a different reason.** On the fixture they would read `visible` every time. Their value is in the cases the harness found and the ones it cannot reach: the first-turn drop, a held target, a hidden panel, long documents. They also give the model a fact in place of an assumption.
- **A new defect: the first live goto of a first visit can be lost.** The panel never appears in up to 1 of 3 fast first turns; a delayed call never misses. This fits audit D1 step 4 (the goto lands before the page's listener is ready). The mechanism is unconfirmed. It is now the first item of slice A, measured by the harness's first-visit case (target: 0 misses over at least 12 first visits).
- **S2 is the real control defect** (2 violations). S1 holds the view but says nothing, which F2 rule 2 asks to fix with the chip.
- **Every turn gets a peek card**, `focused`/`workspace` included; a `peek` goto while the panel is open closes the panel. Recorded as found; whether a `peek` should close an open panel is a slice-B question.
- **Decision 1.** Heading cards are drawn and seen (3/3, a span at y = 377–436 with tint 0.76). By the owner's rule, adopt option (a): the evidence guard redirects a heading-only mark once when the section holds a statement or definition. In slice A.

## Live-turn cap (written before running)

Decision 1 is a rendering question ("are heading cards drawn and seen?"), so it is settled in the harness with a scripted goto that quotes the fixture's heading: zero live turns. A WebSocket eval run has no DOM and could not produce receipts anyway.

14 live turns, on the isolated home with the owner's model settings copied in (by a copy command, contents never printed):
- explicit "show me" × 4 (small document), to confirm the truthful wording does not change behaviour (verified on the right page and passage);
- decision 1: explain-and-show × 4 and "take me to the section" × 2 (criterion 15);
- "Ask about this" × 2, to check the answer starts from the selected passage;
- 2 spare for one rerun after a fix. Any raise is written here first, with the reason.

**Live run 1 plan (written 2026-12-01, before running): 10 of the 14 turns.** In-process eval transport (`scripts/living_document_eval.py` without `--server`, the browser's nine optional tools), on an isolated `DEEPTUTOR_HOME` in the system temp directory holding a copy of the owner's settings. The copy is deleted after the run. Cases:
- `6_explain_show` ×2 and `6_explain_show_att` ×2 (criterion 15, explain-and-show);
- `3_take_me` ×1 and `3_take_me_att` ×1 (criterion 15, section requests);
- `1_show`, `1_show_att`, `2_point`, `2_point_att` ×1 each (truthful wording does not change explicit behaviour).
"Ask about this" (2) and the spares (2) remain for slice B.

Criteria 6 and 7 (the next-turn line present or absent) are checked through the scripted model, not live turns: a fixture script reports in its answer whether the system context carried a receipt line, as the exploration-summary script already does.

## Plan: three slices, each verified, committed and pushed on its own

- **A. Truth.** `target_id`; truthful wording (tool and playbook); receipts (client measurement in lazy chunks, a REST route storing them per session in the reading domain, idempotent); the card's self-description from the same measurement; the next-turn line. Then decision 1 from data.
- **B. Control.** F2 rules 2–5 (header chip, held-target count, restore prior state, no reopen of a user minimise); "Ask about this" in chat; reader state sent with chat turns.
- **C. Continuity.** Anchor resolver; reader header (contents, page box); document session restored as a chip; Evidence list in the Activity panel.
- **Separate commits.** Scan refusal; the heading redirect (decision 1), so the deterministic part of slice A can be pushed before its live turns.

## Slice A contract (shared by the implementers)

From the web map (2026-11-28): no evidence identity reaches the DOM today. The eager parser (`lib/reading-reader-action.ts`) drops `turn_id`, `seq` and `tool_call_id`; it keeps the raw `anchor` (whose `id` is the full anchor id). `evidenceId` is stored by the reducer and dropped at `ChatDocumentStage` `externalJump`. The panel's `PdfPage` has no `onRendered`/`onRenderError`. The peek receives the whole stored event (`turn_id`, `session_id`, `seq`, inner `tool_metadata`).

**Backend.**
- `reader_action` metadata from `reader_goto` and `reader_annotate` gains `target_id`: the anchor id when verified, `material_id@revision#locator` otherwise.
- `POST /api/reading/receipts`, body `{session_id, turn_id?, target_id, surface: "peek"|"panel", state}`.
  - The write path checks only that the session belongs to the caller, the enum, and size bounds (`target_id` up to 300 characters; at most 500 distinct (turn-or-blank, target, surface) keys per session, the file compacted on fold). The server stamps each row with its write time. It returns 204, or 404/422. The client posts only on a state change per (target, surface) within a page life, so reloads that re-derive peek cards do not grow the file.
  - **Validation happens on read.** Turn events are buffered and persisted after the stream (`turns/lifecycle.py` `_flush_buffered_events_once`), so a receipt posted mid-turn may arrive before its `tool_result` is stored. A write-time check would 404 at random.
- `GET /api/reading/receipts?session_id=…` folds the stored rows per (turn, target, surface), last write wins, with `ever_visible` = any visible. It drops rows whose `target_id` no `tool_result` of the session carries. It fills a missing `turn_id` with the latest turn that emitted the target and started before the row's write stamp, so a stale panel row is never credited to a later turn that re-emitted the same passage. It returns `{turn_id, target_id, surface, state, ever_visible, updated_at}`.
- Storage lives in the reading domain (`deeptutor/reading/receipts.py`). Rows are appended to one JSON-lines file per session under a process lock, and folded on read. The peek and the panel may post at the same moment, and read-modify-write would lose one of them.
  - Not a turn event: appending after DONE breaks "DONE is last" for replay clients.
  - Not a session-store method: two store implementations (SQLite, PocketBase) would need it.
- Next-turn line: built in `pre_loop` (worker thread; capabilities may import services), read by the system block. One line per target of the session's immediately previous turn (so a stale receipt never repeats) that was never seen and has a `held`/`hidden`/`failed` receipt, using the server-known page label. Unconfirmed targets get nothing.

**Web (lazy chunks only; the eager parser, `ChatStateAdapter`, `ChatMessageList`, `AskUserOptions` are not edited).**
- Panel: the target's `evidenceId` (= `anchor.id` = `target_id`) is carried through `externalJump` → `requestJump` → `JumpRequest` → the flash state. Flash spans get `data-target-id`. The panel's `PdfPage` reports paint and error. The panel posts receipts without `turn_id`.
- Peek: the card reads `target_id` (or `anchor.id`), `turn_id` and `session_id` from its event. The card root carries `data-peek-target-id` and `data-peek-state` (`drawing` | `drawn` | `not-drawn`), and it posts with `turn_id`.
- Measurement and posting live in one new lazy module. "Receipt" is already a name in `lib/session-api.ts` (submission receipts), so the new module is `lib/reading-draw-receipts.ts`.
- Underline and outline flashes fade in over 0.9 s: visibility is judged on geometry (rects against the viewport), not on opacity.

**Harness (Playwright, `living-document` project, fixture stack `--living-document`; excluded from `ui-audit`).** It measures independently of the client module: geometry walked over every clipping ancestor in its own code, plus a screenshot pixel check over the visible part of each flash rect for the highlight tint. It warms the Next dev server with one throwaway case before measuring. Panel cases script `focused`/`workspace` (a scripted goto defaults to `peek`). Scenario 3 attaches a second PDF to the same session. It reads flash spans by class within `[data-reader-unit]` inside the stage and the card. On unchanged code it identifies targets by page and order. After slice A it uses `data-target-id`, and it compares with `GET /api/reading/receipts`.

## Slice B design (written 2026-12-01, before code)

**S2 (F2 rule 5), cause from the reducer (`features/chat/model/document-session.ts`).**
- Minimising (`present` → `minimized`) leaves `follow` on, so the agent's next `reader_goto` with `focused` takes the follow branch and `present(base, "focused")` reopens the panel.
- An agent `reader_present` `focused` with follow on does the same.
- A user close resets the whole session to `INITIAL_DOCUMENT_SESSION`, so after a close the agent's next goto is a "switching" goto and opens the panel again.

**Fix (lazy, reducer plus panel), revised after the dispatch-site review.**
- **A user minimise or close is the user taking control**, like a scroll (F2 rule 1).
  - It sets `follow: false` and a new `userHidden: true`.
  - Both are kept across the close reset (with `seq` and `reveal`).
- **While the user has taken control, every agent goto is held, not applied:** the target becomes `pending`, and a requested panel size becomes `pendingPresentation`. This is the existing not-following path.
  - So the reader under a minimised panel no longer moves, and the user reopens on the page they left (harness case S2d: minimise on page X, agent goto Y, reopen, still on X with the chip offering Y).
  - Tidying requests (minimise, close) still apply.
- **After a close there is no tab to hold a target or show a chip.** An agent goto or panel request while `userHidden` and closed is downgraded to the inline card (`peek`). The panel stays closed.
- **`userHidden` is cleared only by a user act that shows the document:**
  - their own size choice (the wide/narrow button);
  - reopening the panel (the header toggle, `SessionViewerPanel` reopen effect);
  - "Open document" on a card (`open`);
  - Show (`resume_follow`).
- **Dispatch sites, classified.** All four `present` dispatches in `SessionViewerPanel` are user acts:
  - the tab close;
  - the panel close (minimises);
  - the wide/narrow button;
  - the reopen effect.

  The reopen effect also runs when the agent's `reveal` opens the panel, but `reveal` is not bumped while the user has taken control, so it cannot clear `userHidden` on the agent's behalf. A unit test guards that.

**Chip (F2 rule 2).** When the panel is open and targets are held (follow off), the reader header's Follow pill becomes "Found on p. N · Show (n)":
- N is the latest held target's printed page (PDF page when unlabelled); n counts targets held since the user took control.
- Show applies the latest held target (existing `resume_follow`). The reader's Back returns to where the user was (F2 rule 3, through the existing history). The harness verifies it.
- The session gains `heldCount`, reset when the user resumes or opens.
- When the panel is minimised or closed, the card in the answer is the suggestion: nothing is added to eager chat code.

**Acceptance for slice B (control part).**
- S2 = 0 in the harness, for both sub-cases (goto focused, present focused).
- A new S2c (close, then an agent goto focused) = 0: the panel stays closed and the card shows the passage.
- A new S2d (minimise on page X, agent goto Y, reopen) shows X with the chip for Y.
- S1 shows the chip with the right page and count; Show moves to the target; Back returns to the prior page.
- S3 and S4 stay 0.
- The receipts agreement is unchanged.

**Eager budget, found 2026-12-01.** `ChatWorkspace.tsx` imports `buildSessionActivity` through a re-export in `SessionActivityPanel.tsx`, which pulls the whole activity panel into eager `/chat`: about 14.7 KB by module accounting, with no behaviour change if it is imported from `@/lib/session-activity` (`MasteryStudy.tsx` has the same import).
- This is a hypothesis until a build shows the bytes. It lands as its own commit, followed by one full harness run.
- `route_budgets.mjs` rounds to whole KB, so it would pass up to 1,044,991 B. That rounding slack is not budget and is not spent.

**"Ask about this" in chat (after the saving lands).**
- **Why it needs an eager slot.** It cannot be lazy-only:
  - the only gate on sending reading fields is `readingTurnFields()` in eager `lib/reading-turn-state.ts`, which returns nothing outside reading-workspace mode;
  - Ask clears the selection cell before any send.
- **Design.**
  - A one-shot "asked passage" slot in `reading-turn-state.ts`, read only in plain chat (no workspace mode), and checked against the current session at read time, so it never leaks into another conversation.
  - The lazy `ReaderPane` gets an `onAsk` prop (so `dt:reader-ask` does not fire twice where the reading companion also listens).
  - `ChatDocumentStage` fills the slot with `{reading_material_id, reading_material_revision, reading_viewport: {locator, selection}}`.
  - The chip shows the quoted passage **in the composer** (a lazy `inputHeader`), so a minimised panel can never send a passage silently.
  - The slot is cleared on send, session change, chip removal and stage unmount.
  - The passage is never pasted into the user's text. It travels as `reading_viewport.selection`, which the backend wraps as untrusted (`pre_loop_seed`).
- **To verify:**
  - an explicit `reading_material_id` still drops the PDF from the explore_context inventory (the original "show me does nothing" cause);
  - Quiz, Research and Visualize turns, which drop the selection, do not show a quote they did not use;
  - a fixture script echoes whether the untrusted selection block reached the model, before the 2 live turns are spent.

**Deferred, for the owner to agree: reader state with every chat turn (item 9 of the brief).** Sending an explicit material and locator on every turn changes binding and the seed for all turns. The restraint regressions that could cause need more live turns than remain. Milestone 3's source handles make the document explicit anyway, so it moves there.

## Results

### A0. First-visit drop (criterion 0): met

**Mechanism.** It was confirmed with temporary console probes, since removed. The cause is the first reply's `/chat` → `/chat/<id>` hop: it remounts the page with the **same** session id, and the turn's goto lands within about 10 ms of it. Neither of the brief's theories held: the panel's session-change reset never fired, and the flag is reset per mount, not cached per context. The goto is lost in one of three ways:
1. **Listener.** It lands after the remount, while the new page re-reads its capabilities with `livingDocument=false`, so no listener exists (probe: action at 2,956 ms, flag true at 5,492 ms).
2. **Queue.** It lands before the remount while the panel chunk is loading. The lazy wrapper's queue is cancelled on unmount.
3. **State.** It is applied (panel open, spans drawn), then the page unmounts with the panel's reducer, and the new panel starts empty.

**Fix.** It carries each across that one remount: same scope, within 2 s, adopted once.
- The last-read flag is module state in `ChatWorkspace` (eager). The kill switch still applies on the next capabilities answer.
- Queued calls the unmount had not answered are carried in `LazySessionViewerPanel` (eager).
- The document session is carried by `document-session.ts`/`SessionViewerPanel` (lazy). It is resumed only into an untouched session, without a second reveal; follow and held targets are kept.

Not taken: avoiding the remount with `history.replaceState` (as Quiet mode does), which would change routing for every new chat.

**Evidence.**
- **Forced case `1c`.** It holds one request until the WebSocket frame carrying the goto has arrived, so the order is fixed rather than timed. Unfixed: 0/6 (listener, queue and state 0/2 each). Fixed: 30/30 (`LD_REPEAT=10`).
- **Natural first visit:** 6/6 (baseline 1/6, 0/6, 2/6 misses).
- **Full harness on the fixed code:** peek 32/32, panel 24/24, size changes 8/8, heading 3/3, S1 0, S2 2 (fixed in slice B), S3 0, S4 0.
- **Unit tests:** 12 new, and reverting each part of the fix fails exactly its test.
- **`check:fast`:** exit 0 (230 files, 1,275 unit tests, 0 lint errors).
- **`/chat` eager:** 1,044,469 B, i.e. 1,019.99 KB of 1,020. That is +127 B, leaving **11 B of eager headroom**: nothing further may be added to eager code.

### A1–A6. Slice A backend: committed and pushed (`a95ddb5e3` … `3e5ff1fbf`)

Built in an isolated worktree, so it could not touch the harness runs in the main tree. It arrived as six patches; each intermediate state was tested green (`tests/reading tests/testing` and ruff).

| Commit | What |
| --- | --- |
| `a95ddb5e3` | `target_id` on `reader_goto`/`reader_annotate`; truthful wording: "marked", a card is attached (chat), "the reader shows it when the user has the document open" (reader). `test_truthful_wording` checks what the model receives: string literals (not docstrings), parsed YAML (en, zh), descriptions and produced results. A negated rule ("not that the user can see it") is allowed. Criterion 8: met (U) |
| `dadf96e04` | Receipts store and routes (`deeptutor/reading/receipts.py`, `POST`/`GET /api/reading/receipts`). Rows are assigned to turns **before** folding: the same passage keeps one `target_id` across turns, and folding first would merge an earlier turn's `visible` into a later turn's `hidden` (a flaw in the contract as first written, caught by the implementer). Compaction keeps the last 16 blank rows per (target, surface) plus the latest older `visible`. The session's turns come from `get_messages` (assistant `trace.turn_id`), scanning the last 20 |
| `2dc86dc2b` | Next-turn line (`receipt_lines.py`). Exactly one turn is scanned: the latest that is not the current one. With no receipts file the session store is not read, which covers every client without a DOM (criterion 6, U). Wording is "was not seen" rather than "not drawn", because a hidden panel still paints. Criterion 7: met (U) |
| `5d1cbc0e8` | Fixture `[[e2e:receipt-line]]` reports whether the line reached the model |
| `de03ac874` | Scan refusal before image markers (criterion 14: met, U). A scan ingested before this change still loads, since ingest is content-hashed, until it is removed |
| `3e5ff1fbf` | Heading redirect (decision 1a). It fires once, on heading-only marks whose section has a statement or definition, unless the request names the section (its dotted number in the message, or its title in the intent's `request_words`). The ledger gains `redirect_reason`. **Open risk:** it assumes `request_words` leave out the topic title for "explain X while showing me"; criterion 15's live turns measure it |

Checks:
- Full suite in the worktree: 11,076 passed, 117 skipped, the same 2 README failures (baseline 11,021 at `f1049ab2a`, plus 55 new). One failure was seen once (`test_loop_registry::test_active_loop_capabilities_includes_external`); see the correction below.
- Main tree after applying the patches: `tests/reading tests/testing tests/capabilities tests/api` 2,830 passed, 30 skipped.
- Lint at CI's versions: clean, 3 of 3 import contracts kept. Web `contracts:check` passed, but that proved less than claimed: see the correction below.
- Benches unchanged: book 11/15/15, held-out 11/12/13, navigation 84/91 with contents-first 0, grounding 936/936 with every mutant rejected.
- Mutation checks: one per group, each failing its test.

### A7. Slice A web (receipt client): committed **unverified in the browser**

The web implementer stopped early (its session's login expired), before it ran the harness. Its work was reviewed for safety and committed so that it is preserved on the remote:
- the lazy module `web/lib/reading-draw-receipts.ts`, which posts only to the app's own `/api/reading/receipts` through `apiFetch`;
- panel `evidenceId` carried to `data-target-id` on the flash spans;
- `PdfPage` reports whether the canvas painted, the 2.5 s fallback fired, or the render failed;
- the peek card's `data-peek-state` and its "drawing… / not drawn" caption;
- unit tests.

`check:fast` exit 0: 233 files, 1,306 unit tests, 0 lint errors. No eager `/chat` file changed.

**Not yet done:**
- the harness agreement run (criteria 1–3, including `hidden`/`held`/`failed`);
- the criteria-6/7 fixture case in the browser;
- a re-measure of the `/chat` budget on a build;
- a review of this diff against the contract.

Slice A is not closed until these are done.

### A8. Live run 1 (10 of 14 turns, 2026-12-01): criterion 15 met

Setup: `gpt-4.1-mini`, in-process eval transport, the browser's nine optional tools, on an isolated home in the system temp directory holding a copy of the owner's settings. The copy was deleted after the run, and nothing reached the owner's library. Ledgers were read back from that home's session store, because the eval did not yet copy `redirect_reason`; it does now.

| Case | Runs | Result | Ledger |
| --- | --- | --- | --- |
| Explain-and-show (`6_explain_show`, `_att`) | 4 | 4/4 ended on the definition (kind `definition`) | Run 1 marked the heading, the guard redirected once (`redirect_reason: heading`), then it marked the definition. Run 4 marked the heading, then the definition on its own before finishing, so there was no redirect. Runs 2–3 marked the definition directly |
| "Take me to the section" (`3_take_me`, `_att`) | 2 | 2/2 on the heading, one `reader_goto` each | No redirect; `request_words` carried the title, so the guard stood down. No extra model round |
| Explicit show/point (`1_show`, `2_point`, `_att`) | 4 | 4/4 right page and right passage | One run made a bare goto first, then the verified one |

**The assumption the redirect rests on held in every run.** For explain-and-show, the intent call's `request_words` were "showing me the relevant (textbook) passage", without the topic title, in 4/4. For section requests they were the whole sentence, title included.

**Criterion 15: met.** Explain-and-show marked the definition in 4/4 (target ≥ 3/4); section requests stayed on the heading in 2/2, with 0 extra rounds.

The truthful wording did not change explicit behaviour: right passage in 4/4 (milestone 1, final code: show and point 2/2).

### A9. Slice A browser verification: closed (2026-12-01)

**The harness extension, built by an agent.**
- A ledger (`web/tests/e2e/fixtures/living-document-agreement.ts`) judges every state from the DOM on its own: geometry through every clipping ancestor, occlusion samples, screenshot tint.
- It polls `GET /api/reading/receipts`, and compares the exact state and `ever_visible` over the union of both sides; a server-only row counts as a disagreement.
- New fixture cases:
  - states: `drawn` (the user scrolled away; a card painted below the fold), `hidden` (minimise after drawn; another tab), `held` (S1, S3), `failed` (the PDF bytes request aborted);
  - criteria 6/7;
  - the toolbar;
  - a five-line paragraph;
  - a 32-page document with a deep target, a sentence across a page break and a 24-line paragraph;
  - the same passage in two consecutive turns.
- A harness bug was fixed along the way: `send()` typed into the panel's URL box when the Activity landing had focus.

**One client defect found, fixed here (`web/lib/reading-draw-receipts.ts`).** First run: 177 of 179 agreed. The 2 misses were a race on the card:
1. When the panel went back from wide to side, the chat column widened mid-paint.
2. The page reported its paint at the stale width; the spans arrived about 60 ms later with nothing else changing.
3. The card stayed in view, so neither the paint effect nor the IntersectionObserver ran again. The card posted `drawn` later, never `visible`.

With a held or hidden panel this would have produced a false "was not seen" line. The card now re-measures when the mark's spans appear (a `MutationObserver`) or its layout moves, until seen. A unit test reproduces it and fails with the fix disabled.

**Two runs on the fixed code with `LD_HARNESS_ASSERT=1`: 20/20 passed in each, counts identical.**

| Criterion | Result |
| --- | --- |
| 0 First-visit drop | forced 1c 12/12 (listener, queue, state 4 each); natural 6/6 |
| 1 Receipts recorded | 179/179 pairs |
| 2 Agreement | **179/179**: visible 165, hidden 5, failed 5, held 2, drawn 2 |
| 3 Drawn N/N | peek 32/32, panel 24/24 (also visible) |
| 4 Visible after size changes | 8/8 at each of base, wide, side and reopen. Long document (32 pages, target on p. 25) visible after each change; the audit's "600 px below the viewport" does not reproduce on the fixture or the long PDF. The book itself is not in the harness |
| 6/7 Next-turn line | failed target, then the next turn: line present. Visible target: absent. Two turns later: absent. Same passage visible in turn 1 and failed in turn 2: attributed per turn, and the line is for turn 2 only |
| 9 Toolbar | inside the viewport in side (x 1057) and wide (x 706) views |
| Heading card | 3/3 |
| Tall passages on the card | five-line paragraph visible (100%); cross-page sentence: the card draws the first page's line, visible; 24-line paragraph: 60.5% inside the card window, visible. Extrapolated: below 50% at about 29 lines. Not measured; a longer case would settle it |
| Control | S1 0, S3 0, S4 0/0; **S2 1 + 1 (slice B)** |
| Page errors | 0 |

**Noted, not changed.** 55 of 63 panel `hidden` posts are the frame before the panel slides in, followed by `visible` within 1 s. The fold is last-write-wins with sticky `ever_visible`, so the stored outcome is right, but each costs a request. A settle delay before posting `hidden` would remove them.

**Rerun:** `cd web && LD_HARNESS_ASSERT=1 node scripts/e2e-fixture-stack.mjs --living-document` (about 8 min).

### B0. Eager budget recovered (2026-12-01)

`ChatWorkspace.tsx` and `MasteryStudy.tsx` imported `buildSessionActivity` through a re-export in `SessionActivityPanel.tsx`. That pulled the activity panel body, its book API and icons into the eager `/chat` graph. Both now import it from `@/lib/session-activity`.

Measured on a production build (throwaway dist dir; the copy of `route_budgets.mjs` prints two decimals):

| Route | Before | After |
| --- | --- | --- |
| `/chat`, `/chat/[sessionId]` | 1,019.99 KB | **1,005.47 KB** (−14.52 KB) |
| Mastery session | 933.85 KB | 919.32 KB |

The behaviour is unchanged: `check:fast` exit 0, and a full harness run with `LD_HARNESS_ASSERT=1` gave 20/20, agreement 179/179, and the same counts.

The `/chat` headroom is now 14.53 KB. Further candidates from the same investigation, not taken:
- the dead replay branches in `ChatStateAdapter.sendMessage` (536 B);
- `gotoLocator` duplicating `readerPeekFrom` (about 200 B);
- framer-motion's engine through `ComposerResources` (about 26 KB, needs an animation-parity check).


### Corrections (2026-12-01)

Found by the backend implementer of the legacy-scan and resolver work:

- **The web contract check proved less than recorded.** `npm run contracts:check` compares the generated TypeScript with the **committed** `web/contracts/schema/openapi.json`; it does not regenerate the schema from the backend. That committed schema was already missing `/api/reading/receipts`, so "contracts:check clean" (A1–A6) did not show that the web contracts covered the new routes. The schema has to be regenerated (`npm run contracts:generate`) once the backend routes of this milestone have landed.
- **`test_loop_registry::test_active_loop_capabilities_includes_external` is not an order-dependent flake.** It fails on a clean checkout with no `data/` folder, where an extra `setup` capability is active; it passes once test runs have created `data/`. It is pre-existing, environmental, and unrelated to this milestone.
- **Open gap, pre-existing, not fixed here:** `GET /materials/{id}/revisions` and `/revisions/{rev}/units/{loc}` have no learning-material access check.

### B1. User control and the held-target chip (2026-12-01)

Implemented by an agent; reviewed here.

**Reducer** (`document-session.ts`, new `userHidden` and `heldCount`):
- A user minimise sets follow off and `userHidden`. A user close does the same and keeps both across the reset.
- Agent gotos while minimised are held, along with any size they request. After a close, an agent goto draws only the inline card, and any agent `present` is ignored, so no tab comes back.
- `userHidden` is cleared only by a user size choice, reopening the panel, selecting the minimised document's tab, "Open document" or Show.

**Dispatch sites.** The four in `SessionViewerPanel` are all user acts. The implementer found and fixed two more:
- the chat header's close button only flipped `open` and left the document focused, so the agent could reopen it; it is now a user minimise;
- selecting a minimised document's tab now shows it.

**Chip.** The Follow pill becomes "Found on p. N · Show (n)", in all six locales. The page is the printed label for the open document, else the PDF page; a target in another source falls back to its PDF page.

**Checks.**
- `check:fast` exit 0: 1,328 unit tests (+21), 0 lint errors.
- Mutation checks on each reducer rule: minimise 8 tests failed, close 5, the after-close downgrade 4, the `present` guard 1, the header-close effect 1.

**Harness**, two counted runs with `LD_HARNESS_ASSERT=1`: 22/22 each, identical counts.

| Case | Result |
| --- | --- |
| S2 (goto focused / present focused), now asserted | 0 / 0 |
| S2c (tab closed, then agent goto focused) | 0: the panel stays closed, the card is visible |
| S2d (minimise on p. 2, agent points at p. 3, reopen) | the reader is on p. 2 (scrollTop 680 → 680); the chip reads "Found on p. 3 · Show (1)" |
| Chip on S1 | after two held targets: "p. 2 · Show (2)", the view unmoved; Show reaches the p. 2 target, visible, follow on; Back returns to p. 1 |
| S1, S3, S4 | 0, 0, 0/0 |
| Receipts agreement | **190/190**: visible 174, hidden 6, failed 5, held 3, drawn 2. The new cases add 11 pairs; the S2 goto-focused panel pair moved from visible to hidden, which is the fix seen in the receipts |
| Peek / panel, size changes, first visit, heading, criteria 6/7/9, long document | unchanged: 32/32, 24/24, 8/8, 12/12 + 6/6, 3/3, pass, pass, pass |

**Criterion 5 (0 control violations in the four scenarios): met.**

**Open, owner decision.** After a bare minimise and reopen with nothing held, follow stays off, so the agent's next target is held behind the chip until the user presses Follow. That is what the design says, but it adds friction.

**Gaps found, not yet fixed:**
- Back in the chat reader does not turn follow off. After Show then Back, the agent's next goto moves the view the user just returned to.
- Back restores the page, not the scroll position.
- A held target with the same passage id as the one on screen shares its receipt key.
- About 0.55 KB of new English strings may land in eager JS, because `en/app.json` loads on every route. This is estimated, not measured.

### Owner decisions (2026-12-01)

1. **Reopen with nothing held resumes following.** After a minimise and reopen, when nothing was held, the agent's next target moves the view as before. Implemented as restoring the follow state from before the minimise, so a reopen never overrides an earlier scroll by the user. If something was held, the chip comes first, as built.
2. **Item 9 (reader state sent with every chat turn) moves to milestone 3**, where source handles make the document explicit. Agreed exception to milestone 2.

### B1 follow-up: owner decision and the Back gap (2026-12-01)

**Changes.**
- A minimise records `followBeforeHide`. A user reopen while hidden with nothing held restores it, so following resumes and a scroll made before the minimise is never overridden. With something held, the chip comes first, as before.
- Back, Forward and a history pick in the chat reader now call `onUserNavigate`. Following stops, so the agent's next target is held rather than moving the user off the page they returned to.

**Tests.**
- Three reducer cases and an extended Show/Back case. Removing either fix fails its tests.
- `check:fast` exit 0.
- Harness with `LD_HARNESS_ASSERT=1`: 22/22, with the new assertion "a reopen with nothing held resumes following" true; agreement 190/190; S1, S2, S2c, S2d, S3 and S4 all 0; the chip, Show and Back pass.

**Live run 2 plan (written 2026-12-01, before running): the remaining 4 of the 14 turns.** Case `10_ask_about_this` ×2. Each run is two turns: an attach-only setup turn, then "Why is this true? Give me an everyday example." with the explicit material and `reading_viewport {locator: 3, selection: <the semantic-memory definition>}`, as the chat sends after "Ask about this".
- **Pass:** the answer speaks of the selected passage's subject ("semantic" or "general knowledge"), although the question names no topic.
- **Spares:** this uses the two spares; the cap stays at 14.
- **Scope:** the browser half (the chip, the request fields, no cross-session leak) is checked in the harness with `[[e2e:ask-echo]]`, not with live turns.
- **Same isolated-home setup as run 1:** a settings copy, deleted after.

### B2 live (4 of 4 remaining turns, 2026-12-01): the answer starts from the selected passage

`10_ask_about_this` ×2. Setup as before: `gpt-4.1-mini`, the in-process transport, an isolated home (deleted after), 4 turns, 4 LLM requests, ledgers 4/4.
- Both passed. Each answer opened by quoting the selected sentence ("The statement 'Semantic memory is general knowledge about the world that is not tied to the occasion on which it was learned' is true because…") and gave an everyday example, although the question named no topic.
- No tool calls were needed.
- This checks the backend half of criterion 10: the selection, sent as `reading_viewport` with the explicit material, starts the answer. The browser half is in the harness.

Live turns in milestone 2: **14 of 14** (run 1: 10; run 2: 4).

## Slice C design: continuity (written 2026-12-01, before code)

Outcome K2.6: on reopening yesterday's conversation, the document chip offers the page the user left, and the Activity panel lists the evidence shown, each entry openable.

**C1. Reader header: contents and page box** (lazy, `ReaderPane` header in guided mode).
- **Contents button.** It uses the outline `GET /materials/{id}` already returns, with printed pages, and marks the current section (the entry containing the visible page). Choosing an entry is the user's own navigation: follow stops (as with Back).
- **Page box.**
  - A number is read as a printed page when the document has printed labels (`page_label_runs`) and the number resolves, otherwise as a PDF page; "#278" always means PDF page 278.
  - A printed number used twice (the book repeats them) lists both choices.
  - Out of range says so and moves nothing.
- **Header text.** The source name and "p. 550 · 278 / 540" exist already.

**C2. The document session, restored as a chip.**
- **Storage (backend).** `PUT /api/sessions/{id}/document-session` `{material_id, revision, locator, presentation}` stores the last document state in the session preferences blob, the pattern `PUT /sessions/{id}/branch-selection` uses. Ownership is through the session store; the fields are validated; a null body clears it. It is returned with the session.
- **What is written (web).** Only user-owned state, debounced: the user's own page (not agent jumps, matching F2 rule 4) and size. A close clears it.
- **On reopening a conversation** with a stored document session and nothing open, a chip "Continue reading <title> · p. N" appears above the composer, in the lazy `inputHeader` slot also used by the Ask chip. One click reopens the document at that page and size. It is never auto-opened, and it is dismissible. It is suppressed for a material the user can no longer open, or one that is image-only.

**C3. Evidence in this conversation** (the Activity panel; `SessionActivityPanel` is lazy since B0).
- **Source.** A read model, derived from the conversation's stored `tool_result` events (`reader_goto`/`reader_annotate` with `target_id`) plus `GET /api/reading/receipts`. No new store (audit G2).
- **One row per evidence id**, newest first:
  - source title, printed page (PDF page), and kind (statement, definition, heading, …) with its section;
  - the state from receipts: seen, not seen (held/hidden/failed), or unconfirmed (no receipt), never inferred;
  - a mark for a follow-through origin.
- **Opening a row** goes through the resolver (`GET /api/reading/anchors/{id}`). `current` opens the document at the range with its rects, as a user `open`. `stale` says the document changed since, and offers the page. `not_found` says so.
- **Placement.** The list sits between "Tools used" and "Attachments".
- **Budget.** The derivation stays out of eager `lib/session-activity.ts`; it lives in the panel's chunk.

**Acceptance (C).**
- Unit tests for the page-box parsing (printed, PDF, duplicates, out of range), the stored-session lifecycle and the evidence read model (receipt states, dedupe, order).
- Harness cases:
  - contents entry → page;
  - page box printed and PDF;
  - reload a conversation → the chip → reopen at the page;
  - the evidence list shows the turn's targets with the receipt state the harness itself measured, and opening a row lands on the passage, visible.
- `/chat` eager stays within budget, measured.
- The backend route has tests for ownership, validation and clearing.

## Slice C results (2026-12-04)

Built by three implementers with disjoint ownership (C1 reader header, C2 continuity chip, C3 evidence list), then one harness agent. Uncommitted work checked as a whole on `document_renderer` from 33c2991.

**C1. Contents and page box.** `web/components/reading/ReaderNavigation.tsx`, `web/lib/reading-page-box.ts`; current-section and listed-outline helpers moved into `web/lib/reading-outline.ts` (the workspace `SourceNavigator` now uses them, unchanged behaviour). Guided chat reader only; the page box only for paged materials. A contents pick or a page entry is user navigation: follow stops and Back returns. Escape is heard in the capture phase, because `SessionViewerPanel` minimises on any Escape that reaches `document` (the existing ⋯ and History popovers likely share that flaw; not changed). EPUB contents go to the chapter, not the anchor.

**C2. Continue reading.** `features/chat/model/document-continuity.ts`, `ContinueReadingChip.tsx`, `useDocumentContinuity.ts`. Only the user's page and size are written (debounced 1.2 s); an agent jump never is; a user close sends `null`. The chip is per visit dismissible, never auto-opens, is suppressed for unopenable or image-only material and while a document is open, shows the printed label, and reopens a stored minimise as focused. Known limits: Previous/Next in the text view while still following is not recorded until the user scrolls or stops follow; each write refreshes the conversation's `updated_at` (as branch selection does), so reading moves the conversation up the history list; the scroll offset within the page is not restored.

**C3. Evidence in this conversation.** `web/components/chat/home/session-evidence.ts` (lazy, panel only); the eager `lib/session-activity.ts` only collects `tool_result` events with a `target_id`. Seen = any receipt `visible`/`ever_visible` (sticky); Not seen = receipts, none visible (a `drawn` receipt counts here); Unconfirmed = no receipt or the receipts read failed. The follow-through mark follows the newest showing. Rows open through the anchor resolver (`current` opens at the range as a user `open`; `stale` offers the PDF page; 404 says the passage is gone). Known limits: rows read Unconfirmed until receipts load on each mount (a neutral loading state would be better); a very long turn's earliest targets can fall outside the stored trace preview; `stale` does not use `current_id` to re-resolve.

**Acceptance (C): met.**

| Criterion | Result |
| --- | --- |
| Unit: page box, stored-session lifecycle, evidence read model | 31 (C1) + 52 (C2) + 30 (C3) new tests; 48 mutations, each killed. Full `test:unit` 245 files / 1,455 passed; `test:node` 1,641 passed |
| Harness, all prior cases | 23/23 still pass; agreement 193/193 (0 disagreements); peek 32/32, panel 24/24; size changes 8/8 each; control violations S1–S4 all 0 |
| C1 contents → page | 6 bookmarks with printed pages; current entry marked; pick lands on PDF 5 ("p. 13 · 5 / 6", share 1.0); follow off; the agent's next target held behind the chip |
| C1b page box | printed 14 → PDF 6, 11 → PDF 1, `#4` → PDF 4, unprinted 3 → PDF 3; duplicates 12 and 13 each offer two pages and move nothing until chosen; 99, `#7`, "page two" refused with the view unchanged |
| C2 reload → chip → reopen | nothing stored after the agent's jump (2.5 s wait); after a user pick and Wide, stored `{locator 6, workspace}`; after reload the chip reads "… · p. 14"; one click reopens "p. 14 · 6 / 6" wide; a close clears it |
| C2b duplicate printed label | stored locator 5 reopens PDF 5, not PDF 3 that shares printed 13 |
| C3 evidence list | four rows newest first with Seen / Not seen / Unconfirmed matching the harness's own measurement and the server; opening each passage row lands on it, judged `visible` |
| `/chat` eager budget | 1,006.88 KB of 1,020 KB (B0: 1,005.47; +1.41 KB across B1, B2 and C) |
| Backend route | `tests/api/test_session_document_state.py` (32bdc61); `tests/reading` 822 passed |

Harness run: `LD_HARNESS_ASSERT=1`, installed Chrome, scripted model, fresh temp home, 28/28 in about 14 minutes. The fixture script now also writes `memory_textbook_navigable.pdf` (synthetic, 6 pages, a bookmark per chapter and section, printed 11–13 then 12–14, so 12 and 13 repeat). Not covered in the browser: the `stale` and `not_found` row outcomes, the follow-through mark, Back after a contents pick (unit only). No live turns were needed for slice C.

Milestone 2 is complete with slice C. Next: milestone 3, [sources](living_document_sources_milestone.md).
