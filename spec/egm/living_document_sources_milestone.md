# Living document: sources (milestone 3)

- Date: 2026-12-04. Branch `document_renderer`. Written before any milestone-3 code. Proposal: `living_document_audit_and_next_phase.md` E1–E3, H ("Multiple documents" option b; "Revision"), K2.7–K2.8, K3, K4, K6 milestone 3; brief: `living_document_next_phases_prompt.md` §5; prior record: `living_document_visible_control_milestone.md`.
- Start point: milestone-3 code starts from the verified commit that closes milestone 2 slice C (contents/page box, document-session chip, Evidence list). Slice C is being edited now in `ReaderPane`, `SessionViewerPanel`, `ChatWorkspace`, `SessionActivityPanel`, locales and `spec/web/*`; slices S0-web and B below touch some of those files, so they wait for that commit.
- Roles as in milestone 2: Fable advisor and reviewer; the planning session reviews diffs and runs the harness; implementers own disjoint files (below).
- Labels: U unit test, B deterministic bench or script (no model), X browser harness (scripted model), L live model turn, R read in source.

## Decision

Milestone 2 made "shown" a measured fact for one document. A conversation with two PDFs still binds only the newest, and the older one is fed to the explore_context pre-pass under the "never reopen" header, which caused the original "show me does nothing" failure (findings, root cause). This milestone makes every PDF in a conversation a **source** with a stable handle (`d1`, `d2`…). The agent addresses each source by its handle through an optional `document` argument (H option b; ephemeral workspaces and an evidence graph stay rejected). The user includes and excludes sources with chips. Each source keeps its own reading state in the client, and citations name their source.

**User outcome (K2.7, K2.8).**
- With two textbooks attached, "Show me where each book defines conditional probability" marks each definition in its own book.
- The answer cites `[d1 p.451]` and `[d2 p.87]`. They render as chips ("Book A p. 451"), and each opens the right source at the right page without losing the other's place.
- The reader's tab strip shows one tab per opened source.
- The user excludes a book. From the next turn the agent stops searching it, and says it is excluded when asked about it.

**Item 9 of milestone 2 lands here** (owner decision, 2026-12-01): when a document is open in the chat panel, each plain chat turn sends that source and its page. With every source bound, an explicit material only picks the default document. It no longer changes binding.

**Dropped from this milestone, with reason: refresh re-anchoring (H "Revision").** H adopts it "when sources persist across sessions". Here, sources belong to one conversation. Refresh already refuses a re-extraction that changes the unit count (`ReadingStore.refresh_document`). The resolver reports `stale` on a revision mismatch (milestone 2, `GET /api/reading/anchors/{id}`). Every reader action carries the revision in `target_id`. The one H item that still applies, "the payload carries the revision", is therefore already met and is re-checked by criterion 9. See open decision 3.

## Definitions (fixed before code)

**Source.** A text-bearing PDF reading material in scope for a conversation. Identity is the material id (content hash), so the same bytes uploaded twice are one source with several attachment ids. Sources enter in two ways:
- as a session PDF attachment (automatic);
- as the material the user opens or asks about in the chat document stage (an explicit `reading_material_id` that is not yet a source; origin `opened`).

Library materials are not added in this milestone (open decision 2). A scan (`text_extractable` false) gets no handle and stays an attached source, as today.

**Handle assignment and stability.**
1. Handles are `d1`, `d2`… (lowercase `d`, then 1–2 digits). They are per conversation and stored server-side in the session preferences under `reading_sources`, so they never depend on file times.
2. A material gets the next unused number the first time the executor sees it. Several new arrivals in one turn are numbered oldest first, by attachment file time and then stored name.
3. A handle is never reassigned. If its attachment is deleted, the handle is retired (kept with `retired: true`, never reused). Re-uploading the same bytes revives the same handle; different bytes under the same file name get a new handle.
4. At most 8 sources per conversation. A ninth PDF stays an attached source, and the system block says how many PDFs were not opened as sources.

**In scope, included, excluded.** In scope means the handle is not retired. Exclusion is user-owned and stored separately, as the list `reading_sources_excluded`. Two preference keys mean the executor's handle writes and the user's exclusion writes never overwrite each other (the store merges shallowly). An excluded source:
- is not offered as a card;
- cannot be named by a tool (the tool fails with "dN is excluded by the user");
- is never searched by `document="all"`;
- is still removed from the attached-sources inventory.

Exclusion lasts for the session (open decision 1). An explicit material sent with a turn (the user acting on that document in the panel) counts as included for that turn only. The stored exclusion is unchanged.

**Default document** (used when a tool gets no `document`, and as `reading_material_id` for every single-material consumer):
1. the turn's explicit `reading_material_id`, when it is a source;
2. otherwise, the included source with the highest handle number (the most recently entered one). This keeps today's "newest PDF" behaviour.

With no included source, nothing is bound, and the system block says that every attached document is excluded.

**Multi-source turn.** A turn with at least two sources in scope, or one included and one excluded. A turn with exactly one source in scope is a **single-source turn**. Its prompts, tool texts and citations stay byte-identical to the baseline. The only exception is the optional `document` parameter in the tool schemas.

**`document` argument.** It is optional on `material_outline`, `search_material`, `read_material`, `reader_goto`, `reader_annotate`, `reader_present` and `view_figure`. Its value is a handle. `search_material` also accepts `"all"`. In a multi-source turn, `search_material` without `document` means `"all"` (open decision 5); every other tool uses the default document.

**Search across sources.** For `"all"`, each included source is searched with the per-source limit `min(limit, 4)`. Hits are merged round-robin by rank in handle order, because scores are not comparable across documents. The total is at most 12. Each hit line starts `dN · `.

**Right source.**
- A reader action is in the right source when its result's `material_id` is the material that the case's expected handle maps to in that session's stored handle list.
- A citation is in the right source when its handle maps to the expected material and that turn's reading-tool evidence for that material includes the cited locator.

**Citation grammar.**
- Single-source turns keep `[p.N]`, `[p.N,M]` and `[p.N-M]`, unchanged.
- Multi-source turns use `[dK p.N]`, `[dK p.N,M]` and `[dK p.N-M]`. The match is case-insensitive, allows spaces around `p.`, and accepts an optional comma after the handle. `N` is the PDF page (the locator), as with `[p.N]`.
- A citation is linked only when this turn's tool results carry handle `dK` with `material_id` X and verified locators that include every cited page. The link is the existing `#dt-material-<X>-revision-<r>-locator-<N>`.
- The label is `<short title> p. <printed label>`, falling back to the PDF page when the evidence carries no printed label. The short title is the source title clipped to 24 characters.
- These stay plain text and are never guessed: an unknown or excluded handle, an unverified page, and a bare `[p.N]` in a multi-source turn, unless exactly one source's verified evidence holds N.

**Page confusion.** In a multi-source answer, any of these: a citation whose page is verified only in another source; a bare `[p.N]` that the parser could not attribute; or a reader action on source A whose quote comes from source B. The target is 0.

**Per-source reading state (client).**
- Each opened source keeps its own last target and the user's page.
- An agent goto to `d2` neither moves nor forgets `d1`. When the user is not following, it is held as now (`pendingSource`, with the chip naming the source).
- Follow and `userHidden` stay global, because they describe the panel the user looks at; the F2 rules are unchanged (open decision 6).
- The persisted document session from milestone 2 slice C keeps storing the active source only.

## Baseline (measured 2026-12-04, before any change)

| Measure | Value | Evidence |
| --- | --- | --- |
| Two PDFs in one session, which one binds | only the newest by file time (`probability.pdf` of `memory.pdf`, `probability.pdf`) | B: scratch script on a throwaway home calling `bind_session_pdf` |
| Older PDF in the attached-sources inventory after `_drop_bound_material_sources` | still listed (`at-a1`), so the pre-pass briefs it under the "never reopen" header | B, same script |
| Binding stability | touching the older file's mtime flips the binding to `memory.pdf` | B, same script |
| Reading tools' `document` argument | none; one bound `material_id` per turn (`_tool_base._material_id`) | R |
| Citations | `[p.N]` only; `verifiedReadingLocators` keeps one material (`reading-citations.ts`); `AssistantResponse` links only for the snapshot's one `readingMaterialId` | R |
| Client document session | one `materialId`; one derived `document` tab in `SessionViewerPanel` | R |
| First-turn ingest, synthetic PDFs, worker thread | cold 1.08 / 0.98 / 1.05 s for three 300-page PDFs (3.1 s total; today only the newest is ingested); warm 0.02 s for all three; six 100-page PDFs cold 2.44 s total | B, `ingest_chat_attachment` timing, scratch home |
| `tests/reading` | 822 passed, 2 skipped (28.8 s; the working tree held slice-C edits in progress) | U |
| Backend suite at the start commit (`pytest`, testpaths `tests` and `deeptutor/learning/tests`) | 11,753 passed, 118 skipped, 5 failed (664 s). The 5 known failures: `tests/cli/test_provider_cli.py::ProviderCliDocsContractTest::test_readmes_match_the_cli_contract`, `tests/scripts/test_docker_compose.py::test_container_docs_use_temporary_codex_oauth_bridge`, `tests/services/parsing/test_mineru_process_lifecycle.py::test_deadline_and_cancellation_settle_the_owned_tree` (2 params) and `tests/services/setup/test_data_volume.py::test_check_container_data_volume_probes_knowledge_bases` (a data-directory permission check on this host). With the S0 files applied: 11,785 passed (+32), the same 5 failures | U, clean export of 875bd5d |
| Retrieval, navigation and grounding benches | not measurable on this host: they read git-ignored book and system PDFs, and no PDFs exist here. The figures to hold stay book 11/15/15, held-out 11/12/13, navigation 84/91 with contents-first 0, grounding 936/936 | B |
| `/chat` eager JS (`/chat/[sessionId]` the same) | 1,006.88 KB of the 1,020 KB budget | B, route-budget script on a production build |
| Single-source goldens (criterion 6) | captured at the start commit in `tests/fixtures/living_document/single_source_golden.json`: the system block (en, zh) and the result texts of `material_outline`, `search_material`, `read_material`, `reader_goto` (peek, focused, unverified), `reader_annotate` and `reader_present`; two rebuilds identical, volatile ids and times normalised | B, throwaway capture script |
| Harness, scripted gotos naming `document: "d1"` and `"d2"` (13b) | landed in the named material 2 of 4: `d1` 0 of 2 (both land in `probability_notes`, the newest PDF), `d2` 2 of 2. Drawn and visible on the right material 4 of 8 (d1 0, d2 4). Receipts agreement 4 of 4 pairs (the ledger agrees with the screen even when the material is wrong). After the d2 goto, the d1 tab shows its prior page: 2 of 4 (the d2 tab 2 of 2; there is no d1 tab) | X, `living-document-sources.audit.ts` |
| `[[e2e:sources-echo]]` (what the system context names) | `sources: none; excluded: none; default: none; open: none; document: probability_notes.pdf` on every turn: no source cards, no excluded line, no default, no open document, and only the newest PDF named | X |
| Tabs (13c) | 1 tab after both gotos (`probability_notes`; none for `memory_textbook`). Close, keep-the-other and reopen: 0 of 3 | X |
| Citation link click, panel closed (13a) | 0 of 6: no `#dt-material-` link exists in any answer. The bare `[p.3]` probe: plain text in the answer, each stored user snapshot carries one `readingMaterialId` and `readingSources` null, nothing to click, nothing opens (cause not isolated) | X |
| Composer chips and exclusion (13d) | no chips exist: none with 0 or 1 documents (2 of 3 stages pass only because nothing is drawn), none with 2. Exclude, include and send-straight-after: 0 of 3 each | X |
| Open document, item 9 (13e) | panel open on page 2: echo `open: none`, 0 of 3 (the panel itself shows the newest PDF, not the first). Panel closed: nothing sent, 3 of 3 (nothing is ever sent today) | X |
| Loop stall, first turn with three 300-page synthetic PDFs attached (5 ms heartbeat, in-process, scratch home, scripted model) | wall 2.9 to 3.1 s, max stall 0.58 to 0.68 s (3 gaps over 50 ms). A turn with no attachments: wall 0.9 s, max stall 0.60 s. The reading binding alone (`bind_session_pdf`, `pre_loop`, `system_block`) stalls 5.9 ms cold (1.02 s, one PDF) and 1.1 ms warm (0.01 s) | B, stack sampler on the stalled loop |

**S0 baseline run (2026-12-04, unchanged feature code).** The harness numbers above are identical across three runs (`LD_HARNESS_ASSERT` unset, so the spec reports and does not abort). Criteria are untouched. Two facts for the owner, no criterion edited:
- Criterion 8's stall cannot pass through slice A alone. The stall is not in the reading binding (6 ms) but in attachment text extraction, which `services/session/turns/executor.py` (line 391, `extract_documents_from_records`) runs on the event loop: 0.64 to 0.66 s for three 300-page PDFs with the facade scan stubbed out. The in-process facade path also scans plugin manifests on every turn (about 0.6 s); the WebSocket path does not.
- **Coordinator decision on criterion 8 (2026-12-04, default until the owner says otherwise).** Slice A also moves `extract_documents_from_records` in `executor.py` off the event loop (worker thread), since A owns that file. Criterion 8 is measured on the WebSocket turn path; the facade-only per-turn plugin-manifest scan is out of scope for this milestone and recorded as a separate finding.
- A bare `[p.3]` after a d2 goto is plain text in the chat today, although the stored snapshot carries a `readingMaterialId`; why no link is drawn was not isolated.

## Acceptance criteria (fixed before feature code)

1. **Handle stability (U):** at least 10 cases pass:
   - order of entry;
   - two PDFs in one turn;
   - the same bytes re-uploaded;
   - deletion retires the handle and never reuses it;
   - an mtime touch changes nothing;
   - a scan gets no handle;
   - an explicit `opened` material;
   - the cap of 8 with the overflow line;
   - concurrent exclusion and handle writes both survive;
   - regenerate keeps handles.

   Mutation check: removing the persistence fails the mtime case.
2. **Every source bound, none briefed (U):** with 2 and with 5 session PDFs, every text PDF has a handle. After `_drop_bound_material_sources`, the inventory holds 0 PDF entries of handled sources, excluded ones included (baseline: 1 of 2 left).
3. **`document` argument (U):** each of the 7 tools × {valid handle, unknown handle (the failure names the sources), excluded handle (the failure says excluded), absent (default rule)} gives 28 of 28.
4. **Search across sources (U):** for `"all"`, hits are qualified, round-robin and capped (per source and total); an excluded source is never searched (mutation check); and `search_material` without `document` in a multi-source turn equals `"all"`.
5. **Default document (U):** both rules, the all-excluded case, and explicit-beats-exclusion for one turn only.
6. **Single-source invariance (U, B):**
   - For one source in scope, the system block, every tool result text and the citation output equal the goldens captured at the start commit.
   - Benches unchanged: book 11/15/15, held-out 11/12/13, navigation 84/91 with contents-first 0, grounding 936/936 with every mutant rejected.
   - Backend suite at its start-commit count plus the new tests, with the same known failures.
   - Web `check:fast` exit 0.
7. **Context size (U):** the sources section of the system block is ≤ 2,000 characters for n ∈ {2, 6, 8}, each card ≤ 320 characters, and at most 6 cards (beyond that, a titles line). The excluded line names title and handle only.
8. **Ingest stays off the loop (U, B):** the criterion-9 guard extended to 3 sources, with a maximum loop stall ≤ 50 ms during a first turn binding three 300-page PDFs. A second turn's binding costs ≤ 0.1 s. First-turn wall time is reported against the 3.1 s baseline. At most 8 ingests per turn.
9. **Identity on the wire (U):**
   - In a multi-source turn, every reading-tool result carries `document`, `material_id`, `material_revision` and `source_title`.
   - Ledger actions carry `document`.
   - The request snapshot carries `readingSources`.
   - `target_id` still carries the revision.
   - The receipt next-turn line names the source in multi-source turns.
10. **Exclusion routes (U):** both routes return 404 for a session that is not the caller's and 422 for an unknown or retired handle; writes persist; the executor honours them on the next turn. With a source excluded, the system block has no card for it and has one excluded line.
11. **Citation parser (U, web):** the multi-source forms, case and space variants, code spans, an unknown handle, an unverified page and the bare-`[p.N]` rule are covered by at least 14 cases. Existing `[p.N]` tests pass unchanged.
12. **Per-source session (U, web):** at least 8 reducer cases:
    - a d2 goto keeps d1's page and target;
    - a tab switch restores the page;
    - closing one source tab keeps the other;
    - a held goto into a non-active source sets `pendingSource`;
    - F2 rules unchanged.

    Mutation check on each rule.
13. **Harness (X), two fixture sources** (`memory_textbook.pdf`, plus a new 3-page `probability_notes.pdf` with distinct text):
    - a. Citation chip click with the panel closed opens the right source at the right page, visible: N of N, with N ≥ 6 (both sources × 3).
    - b. Scripted gotos with `document: "d1"`, then `"d2"`: drawn and visible on the right material, 8 of 8. The receipts agreement stays 100% on the new pairs. After the d2 goto, the d1 tab shows d1's prior page: 4 of 4.
    - c. The tab strip shows one tab per opened source. Closing one keeps the other: 3 of 3.
    - d. The chips appear only with ≥ 2 sources in scope. Each of these is 3 of 3, checked through the `[[e2e:sources-echo]]` fixture:
      - after "exclude d2", the next turn's system context has no d2 card and has the excluded line;
      - after "include", it is restored;
      - a send immediately after a toggle honours the toggle.
    - e. Item 9: with the panel open on d1 p. 2, the turn carries `reading_material_id` d1 and `reading_viewport.locator` 2 (echo): 3 of 3. With the panel closed, nothing is sent: 3 of 3.
    - f. The milestone-2 harness is unchanged: 22/22, agreement 190/190, the same counts.
14. **`/chat` eager budget (B):** ≤ 1,020 KB on `.next-deeptutor`. This milestone's eager growth is ≤ 2.0 KB, measured, and covers only the citation grammar, the `AssistantResponse` branch, the open-document slot in `reading-turn-state.ts`, and the chip mount line. Everything else is lazy.
15. **Two-source live matrix (L):** 5 cases × 3 runs × 2 models = 30 turns. Both PDFs are attached in the question turn; exclusion is set through the route before the turn.
    - Cases: show the d2 definition; show the d1 definition; cite both; page 2 of a named book; ask about the excluded book.
    - Thresholds:
      - right source ≥ 28 of 30 overall and ≥ 5 of 6 per case;
      - right passage ≥ 5 of 6 on each show case;
      - qualified citations ≥ 95% of all citations;
      - page confusion 0;
      - exclusion: 0 tool calls naming the excluded handle, and the answer says it is excluded in ≥ 5 of 6.
16. **Single-source live guard (L):** explicit cases `1_show` to `6_explain_show` × 1 run × 2 models = 12 turns. Right page 12 of 12; right passage ≥ 10 of 12 (milestone 1: 12/12 and 10/12).

## Live-turn cap (written before running)

**48 turns:** 30 for the two-source matrix (criterion 15, the brief's 3 runs × 2 models), 12 for the single-source guard (criterion 16), and 6 spare for one rerun after a fix. Any raise is written here first, with the reason.
- Everything that does not need model judgement uses the harness instead: rendering, citation linking, chips, tab memory, exclusion wiring and item 9.
- Live turns measure only which source and passage the model picks, whether it qualifies citations, and whether it respects exclusion.

**This host.** Provider keys exist here as environment variable names (`OPENAI_API_KEY`, `AZURE_OPENAI_*`, `GEMINI_API_KEY`; values not read). The app takes its model settings from `data/user/settings/*.json`, which is never read. Whether an isolated home on this host can reach a provider has not been tried. Until the owner settles open decision 4, **criteria 15 and 16 stay pending**. Slices S0, A and B and all U, B and X criteria proceed without them. Chrome is installed (`/usr/bin/google-chrome`), so the harness can run here.

## Plan: four slices, each verified and committed on its own

- **S0. Measuring sticks** (harness, fixtures, eval; no feature code). Runs first. Its backend files can start now; its web harness files wait for the slice-C commit. It records the baseline rows above.
- **A. Backend identity and argument:** handles, binding, `document`, cards, exclusion routes, snapshot, ledger, prompts. Starts after S0's backend half.
- **B. Web:** chips, per-source sessions and tabs, citations, item 9. Runs in parallel with A against the shared contract, after the slice-C commit. It switches to the generated types once A regenerates them.
- **L. Live turns**, after A and B are verified, within the cap, once decision 4 is settled.

Each slice is reviewed against this record and the contracts, then committed after the owner approves. Nothing is pushed to `main`.

## Shared contract (A, B and S0 code against this)

**Session preferences.**
- `reading_sources` (server-owned, written only by the executor): `[{handle, material_id, revision, title, filename, unit_count, attachment_ids: [str], origin: "attachment"|"opened", retired: bool}]`.
- `reading_sources_excluded` (user-owned, written only by the route): `[handle]`.

**REST** (`deeptutor/api/routers/reading.py`, the receipts pattern; ownership checked through the session store).
- `GET /api/reading/sources?session_id=…` returns `{sources: [{handle, material_id, revision, title, filename, unit_count, excluded}], default_handle}`. Retired handles are omitted; the response is 404 when the session is not the caller's.
- `PUT /api/reading/sources/excluded` with body `{session_id, excluded: [handle]}` returns the same shape. It returns 422 for an unknown or retired handle, or for more than 8 handles.

**Turn.**
- `TurnRequest` gains no field. Exclusion travels by REST, and the open document by the existing `reading_material_id` and `reading_viewport`.
- Context metadata gains `reading_sources: [{handle, material_id, revision, title, excluded}]`. `reading_material_id` is the default document, and `reading_bound_from_attachment` is true when any source came from an attachment.
- The request snapshot gains `readingSources: [{handle, materialId, revision, title, excluded}]`.

**Tools.**
- Parameter `document` (string, optional): "Only when several documents are attached: the handle of the document (d1, d2…) from the Sources list; "all" searches every included document (search_material only). Omit otherwise."
- In multi-source turns, the result text starts with `In dK «title»: `. Results add metadata `document` and `source_title`.
- `"all"` adds `documents: [handle]`, and each hit carries `document`, `material_id` and `material_revision`.
- Ledger actions add `document`.

**Prompts** (`prompts/{en,zh}/reading.yaml`). `attachment_playbook` is unchanged, which keeps single-source turns identical. New keys:
- `sources_playbook`, appended only in multi-source turns. It covers: name the handle in every tool call; cite as `[dK p.N]`; never cite a page without its handle; an excluded document cannot be read, so say so if asked.
- `source_card`: `dK · «title» · N pages (printed a–b) · Contents: …`, clipped to 300 characters, top-level outline only.
- `excluded_line`.

**Fixture markers** (`deeptutor/testing/turn_fixture.py`).
- `[[e2e:reader-d1-panel]]`, `[[e2e:reader-d2-panel]]` and `[[e2e:reader-d2-peek]]`: scripted gotos with `document`, ending in text that cites `[dK p.N]`.
- `[[e2e:sources-echo]]` replies `sources: d1=<title>,d2=<title>; excluded: <handles>; default: <handle>; open: <material_id or none>@<locator>`, read from the system context and the turn metadata.

## Slice S0 contract: measuring sticks (owner: implementer H)

**Files.**
- `scripts/make_living_document_fixture.py`: add `build_probability_notes()`, 3 pages with distinct text and a page 2 that differs from the memory fixture's page 2.
- `web/tests/e2e/fixtures/living-document-pdfs.py`: write `probability_notes.pdf`.
- `deeptutor/testing/turn_fixture.py`: the markers above. The `document` argument is passed through even before slice A lands, which is what measures the baseline.
- `web/tests/e2e/living-document-sources.audit.ts` (new) and `web/tests/e2e/fixtures/living-document-sources.ts` (new): criteria 13a–e. They reuse the agreement ledger from `living-document-agreement.ts` without editing it.
- `web/playwright.config.ts`: add the spec to the `living-document` project and exclude it from `ui-audit`.
- `scripts/living_document_eval.py`: `--pdf2`; a turn may attach `"a"`, `"b"` or `"ab"`; `expected.document`; in-process exclusion; judge fields `right_source`, `qualified_citations`, `page_confusion` and `exclusion_respected`.
- `tests/fixtures/living_document/sources_cases.json` (new): queries and pages only.

**Tests:** `tests/testing/test_turn_fixture.py`, `tests/scripts/test_living_document_eval.py`.

**Contracts:** `spec/web/tests.md` (harness), `spec/tests/backend-tests.md`.

**Done when:** the baseline rows marked "to measure" are filled in here from runs on unchanged feature code.

## Slice A contract: backend (owner: implementer A)

**Files and functions.**
- `deeptutor/reading/sources.py` (new, domain):
  - `SourceRecord`;
  - `assign_handles(existing, arrivals) -> list[SourceRecord]` (pure: rules 1–4);
  - `async sync_session_sources(session_id, *, store, explicit_material_id) -> SourceSet` (ingests new arrivals in a worker thread, persists `reading_sources`, reads `reading_sources_excluded`, applies the default rule);
  - `render_source_cards(sources, *, language)`;
  - `async set_excluded(session_id, handles, *, store)`.
- `deeptutor/reading/attachments.py`: `async session_pdf_materials(session_id) -> list[(attachment_ids, manifest)]` (text PDFs only; scans are skipped, not raised). `bind_session_pdf` and `latest_pdf_material` are kept as thin wrappers until no caller remains. `material_attachment_ids` is unchanged.
- `deeptutor/services/session/turns/executor.py`: replace the `bind_session_pdf` block with `sync_session_sources`. Set `reading_material_id` to the default and put `reading_sources` into the metadata (around `reading_bound_from_attachment`). `_drop_bound_material_sources` discards the attachment ids of every handled source.
- `deeptutor/services/session/_turn_runtime_shared.py`: snapshot `readingSources`.
- `deeptutor/capabilities/reading/capability.py`:
  - `resolve_sources(context)`;
  - `system_block`: multi-source turns get the playbook plus `sources_playbook`, the cards and the excluded line, in place of the single contents map;
  - `augment_kwargs`: the binding gains `sources: {handle: material_id}` (included, plus a turn-explicit one), `default_material_id`, and `read_by_material`;
  - `pre_loop`: warms each included source's contents in a worker thread;
  - follow-through: on the material with the most reads this turn, else the default;
  - `_chat_attached` keeps its meaning.
- `deeptutor/capabilities/reading/_tool_base.py`:
  - `DOCUMENT_PARAMETER`;
  - `_material_id(kwargs)` becomes `_document(kwargs) -> (material_id, handle)`, with the failure texts from criterion 3;
  - `_remember_candidates` and `_candidate_line` compare only within the same material;
  - `_record_action` records `document`.
- `deeptutor/capabilities/reading/tools.py` and `figure_view.py`: the parameter, `"all"` search, the result prefix and the metadata.
- `deeptutor/capabilities/reading/followthrough.py`: takes the chosen material (no other change).
- `deeptutor/capabilities/reading/receipt_lines.py`: the source name in multi-source lines.
- `prompts/en/reading.yaml` and `prompts/zh/reading.yaml`: the new keys.
- `deeptutor/api/routers/reading.py`: the two routes.
- After the routes land: `npm run contracts:generate` updates `web/contracts/schema/openapi.json` and `web/contracts/generated/api.ts`. Slice A owns these two generated files.

**Tests (new):**
- `tests/reading/test_sources.py` (criteria 1, 2, 5, 7);
- `tests/reading/test_sources_tools.py` (3, 4, 9);
- `tests/reading/test_single_source_invariance.py` with goldens in `tests/fixtures/living_document/single_source_golden.json`, captured at the start commit (6);
- `tests/reading/test_sources_off_loop.py` (8);
- `tests/api/test_reading_sources_routes.py` (10).

Existing `tests/reading/test_living_document.py::test_binding_picks_the_most_recent_pdf` changes meaning: the newest becomes the default, and both are bound. Update it, don't delete it.

**Contracts:** `spec/backend/domain-reading.md` (sources, preference keys), `capabilities-reading.md` (binding, `document`, cards, citations, ledger), `api-reading.md` (routes), `agents-loop.md` (only if the hook order changes), `spec/tests/backend-tests.md`.

**Checks:**
- `tests/reading tests/api tests/capabilities tests/testing`, then the full suite;
- ruff and import-linter at CI versions (scratch venv);
- `python scripts/check_architecture.py`;
- the benches;
- one mutation check per criterion group.

## Slice B contract: web (owner: implementer B)

**Files and functions.**
- `web/lib/reading-sources.ts` (new, lazy): `ReadingSource` and `ReadingSources` types matching the REST shape, `fetchReadingSources(sessionId)`, `setExcludedSources(sessionId, handles)` through `apiFetch`, and `sourceShortTitle(title)`.
- `web/components/chat/home/SourceChips.tsx` (new, lazy):
  - shown when ≥ 2 sources are in scope;
  - one chip per source, `dK · short title`, toggling include or exclude;
  - the toggle is optimistic, rolls back on error, and stays disabled until the PUT resolves;
  - it refetches on session load and at each turn's end.
- `web/features/chat/components/ChatWorkspace.tsx`: only mounting `SourceChips` in the composer's `inputHeader`, beside the Ask chip and slice C's continue chip (or inside slice C's lazy header component, if it made one). No other edit.
- `web/features/chat/model/document-session.ts`:
  - `sources: Record<materialId, {material, target, userLocator}>` and `openedSources: string[]`;
  - switching the active source saves and restores its entry;
  - a goto into a non-active source updates nothing on screen unless F2 allows it;
  - closing a source tab removes it.
- `web/components/chat/home/SessionViewerPanel.tsx`: one derived tab `document:<materialId>` per opened source; close per tab.
- `web/components/chat/home/ChatDocumentStage.tsx`:
  - a delegated click listener on `a[href^="#dt-material-"]` in answers dispatches a user `open` at that locator;
  - it writes the open source and page to the slot below (item 9), and does not write an excluded source.
- `web/lib/reading-turn-state.ts` (eager, minimal): a chat open-document slot `{sessionId, materialId, revision, locator}` that `readingTurnFields` returns for a plain chat turn of the same session. An Ask passage still wins.
- `web/lib/reading-citations.ts` (eager, minimal): the grammar, `findSourceCitations`, `verifiedSourceLocators(events) -> Map<handle, {materialId, revision, title, locators, printed}>`, and `linkifyLocatorCitations` option `sources`.
- `web/components/common/AssistantResponse.tsx` (eager, minimal): when the turn's events carry `document` handles, take the multi-source path. Otherwise nothing changes.
- Locales: at most 4 short strings per locale, in a lazy namespace if one exists.

**Tests (new):** `web/tests/reading-citations-sources.spec.ts` (11), `web/tests/chat-document-session-sources.spec.ts` (12), `web/tests/source-chips.spec.tsx`, and additions to `web/tests/reading-ask-chip.spec.tsx` or a new `web/tests/reading-turn-state-open.spec.ts` (the item-9 slot).

**Contracts:** `spec/web/components-reading.md`, `components-chat-home.md`, `features-chat.md`, `tests.md`.

**Checks:** `npm run check:fast`; `/chat` eager measured with `DEEPTUTOR_NEXT_DIST_DIR=.next-deeptutor` and a copy of `route_budgets.mjs` (criterion 14); the harness, two counted runs with `LD_HARNESS_ASSERT=1`.

**Ownership is disjoint.** A owns every `deeptutor/` file, the backend tests and the two generated contract files. B owns the `web/` files above. S0 owns `turn_fixture.py`, the fixture scripts, the eval, the Playwright spec and config, and their tests. Nobody builds, starts servers or commits while the dev server runs.

## Open owner decisions (each with the default the work proceeds on)

1. **Exclusion scope.** Per session only, or also "for this turn"? *Default: per session.* One chip state, and a later per-turn toggle stays possible.
2. **Library materials as sources.** *Default: not in this milestone.* Sources are session attachments plus a document the user opens or asks about in the chat stage. `reading_references` keeps its explore_context path. E3's "agent proposes adding a library material" waits.
3. **Refresh re-anchoring (H "Revision").** *Default: dropped from milestone 3*, for the reason in Decision. Revisit when sources persist across conversations.
4. **Live runs (criteria 15 and 16).** Options:
   - (a) the owner runs them on the Mac, as in milestone 2, with an isolated home and a settings copy deleted afterwards;
   - (b) authorise an isolated-home settings file on this host that uses its environment keys (never reading `data/` or `.env`).

   Also: which second model? *Default: (a), with `gpt-4.1-mini` plus a second model the owner names.* Until then, 15 and 16 are pending.
5. **`search_material` without `document` in a multi-source turn.** *Default: search every included source* (qualified, capped), since a wrong-source search is the main risk. The alternative is the default document only.
6. **Follow per source.** E3 puts follow per material. *Default: follow and `userHidden` stay global* (they describe the one panel the user looks at), while page and last target are per source. A goto into a background source is held with the chip, as today.
