# Living Document Milestone 3 · Sources

The learner can keep several PDFs in one conversation, choose which books the agent can use, and open evidence in the right book. The first browser matrix uses two PDFs. The design and acceptance matrix live in [the continuation plan](living_document_next_phases_prompt.md#5-milestone-3-sources-several-documents-in-one-conversation).

## Measure the existing binding path

The local binding probe used the supplied Class XI Mathematics archive in a scratch runtime. The 19 PDFs contain 376 pages. The earlier single-document check grounded 52 sampled phrases and resolved 352 detected printed page labels.

- The local `.tmp/living-document-fixtures/measure_book_binding.py` probe held the newest source fixed while testing 1, 2 and 19 available PDFs. It also ran the attachment import for both selected documents and for all 19 in fresh homes. The JSONL report records ingest calls, new materials and heartbeat gaps.
- The single-source guard in `tests/reading/test_page_labels.py` and all four source-binding tests passed together. The two-source admission test in `tests/app/test_explainer_admission.py` observed both selected cold PDFs deriving structure outside the request event-loop thread.

| Available PDFs | Binding strategy | Cold elapsed | Warm elapsed | Cold maximum heartbeat gap | Cold materials created |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 | Existing newest PDF | 4.658 s | 27.5 ms | 255.7 ms | 1 |
| 2 | Existing newest PDF | 4.699 s | 27.6 ms | 123.1 ms | 1 |
| 2 | Import both sequentially | 6.286 s | 38.0 ms | 212.0 ms | 2 |
| 19 | Existing newest PDF | 3.689 s | 31.2 ms | 176.8 ms | 1 |
| 19 | Import all sequentially | 51.941 s | 1.851 s | 201.3 ms | 19 |

These are single observations on the local Windows host. The in-process ASGI probe measures binding and structure with a 5 ms heartbeat. It excludes attachment staging, the turn's native file preparation and provider calls. Every warm case created zero new materials.

The current binding path allows two cold imports per operation and reuses warm materials. Importing all 19 cold PDFs took 51.941 s in the probe.

## Source controls and reader behavior

- `deeptutor/reading/attachments.py` and the turn executor bind included sources through the conversation's attachment and access checks. Session preferences keep each issued `dN` handle in upload order. Duplicate bytes share a handle. Each turn records its checked sources and revisions. A root Chat turn can bind up to eight sources with at most two cold imports. Further registered books remain available in the controls as inactive.
- The reader tools resolve the optional `document` handle against the current turn before each access. `search_material(document="all")` qualifies each hit by book and revision. Read and goto operate on the named book. Stale, excluded and unavailable handles are refused. The attachment briefing observes the source filter.
- The root Chat composer shows source controls once it has two registered PDFs. Learners can include or exclude a source, pin a default, or open a source to read. An ordinary send waits for a pending preference change. The visible reader or a fresh upload takes precedence over the pin. Regenerate rechecks the original turn's sources against current access, inclusion and revision.
- The tab strip shows one tab per opened book. Each keeps its last displayed target and its own saved locator and presentation. Qualified citations open verified evidence from the same turn, source and revision. The last reading pointer drives Continue reading. Saved positions remain keyed by material.

## Release verification

The release covered 37 of 37 scripted Chrome cases across two runs on the same build. The full run passed 35 cases, including all 27 reader and receipt cases. Its citation case stopped during chat setup, leaving the source aggregate without citation results. The source-group rerun passed all ten cases after the harness waited for the user message and assigned session during setup. Chrome opened all six qualified citations at the correct source and PDF page. All eight source highlights agreed with their receipts, all four source-tab page restores passed, and the include, exclude and immediate-send rounds each passed three times. The mobile layout kept the last control reachable in a nine-source fixture. Both chat routes measured 1,007 KB of eager JavaScript against the 1,020 KB budget. [Browser results and screenshots](../../web/test-results/living-document-evidence/production-H2ABJ9/summary.md)

The earlier synthetic backend run passed 173 reader tests and 5 focused source-binding tests. The December 5 feature checkout passed 15 focused session and source tests covering bookmarks, pinning, exclusion, cold and warm binding, and replay with a changed source. The detached merge candidate passed 46 focused backend and 173 focused web tests, TypeScript and contract freshness. The continuity follow-up passed 53 focused web tests, including keyboard navigation, non-PDF reentry, Quiet and Interactive, and evidence isolation on a conversation switch. Those totals describe separate runs and include overlap.

### Live source checks

The configured `gpt-4.1-mini` model passed all five synthetic two-book cases. It emitted six qualified citations, found the right source in all three named-source cases, and acknowledged the exclusion in S5 with zero calls for `d2`. This run covered one pass through the five cases. A second remote provider model is unconfigured, and the planned three repetitions per case on each of two models remain pending. [Live source report](../../.tmp/dec05-live-sources-v2.json)

#### Final repeat

The three-repeat matrix on `gpt-4.1-mini` passed 13 of 15 runs. Two `S3_cite_both` answers omitted the links even though the passages verified. The other four cases each passed all three repeats, with 9 of 9 turns finding the requested source and 3 of 3 exclusion turns honoring the learner’s choice. [Three-repeat source report](../../.tmp/dec05-live-sources-final.json)

After the comparison citation repair, `S3_cite_both` passed all three targeted reruns on the same model, with six correctly qualified links and zero wrong-page citations. Verification on a second model remains pending. One separately authorized speech request verified Quiet playback and a whole-playback checkpoint for the generated single-source Memory lesson. [S3 citation rerun](../../.tmp/dec05-live-sources-verified-links.json), [Quiet playback verification](living_document_visible_control_milestone.md#authorized-memory-playback)

### Local archive checks

Across the 19 PDFs and 376 pages of the supplied archive, the local service verified and located 2,589 of 2,590 sampled quotes. It refused all 3,275 altered-quote mutations, all 750 numeric-prefix probes and all 468 prose-prefix probes. These results cover the sampled archive and those alterations. The original textbook was verified locally. The live model checks used synthetic books. [Archive grounding report](../../.tmp/dec05-service-numeric-fix.json)

The [Compare milestone](living_document_compare_milestone.md) records the finished paired Evidence View and the live implicit comparison.

## Integration against main on December 5

The local `document_renderer_ready` candidate starts at `b802e84f8`. It combines the reader changes with main's session admission, composer, UI and API changes. The feature checkout remains on `document_renderer`. Both production builds passed the nine route budgets. The chat routes measured 1,007 KB on the feature branch and 849 KB on the integration candidate, against the 1,020 KB limit.

The candidate build used a physical dependency directory. Its packaged server passed the Continue reading browser case and a comparison retest with both exact marks, two panel receipts and restoration of the previous reading position. The first comparison smoke had timed out waiting for a mark that was visible in its failure screenshot. The retest used the existing reader paint deadline and kept the 50% visibility check. The candidate passed all 1,671 Node tests, the API and architecture checks, translation parity and the strict locale audit. The feature reader and related backend suite passed 1,038 tests with three skipped. These runs cover different scopes.

The full candidate component suite recorded 2,420 passes and three failures in the reader remount fixture. Its mock omitted the account-revision subscription used by main. After restoring the real subscription in the mock, the three remount tests passed together. No component test was skipped to obtain that rerun.

The final integrated backend run passed 1,053 tests with three skips. A prior run lost one of 40 simultaneous receipts on Windows. Normalizing equivalent Windows paths and locking the receipt file across processes fixed the race. Each checkout retained all 4,000 writes across 100 threaded runs. Each also retained all 80 expected keys in a four-process compaction check.

## December 4 baseline from upstream slice S0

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
- In the baseline, a bare `[p.3]` after a d2 goto remained plain text although the stored snapshot carried a `readingMaterialId`. The cause remained unidentified in that run.
