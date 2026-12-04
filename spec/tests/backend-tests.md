# Backend test structure and configuration

## Overview

Test layout, runner configuration and shared test infrastructure. Individual test bodies/fixture data are excluded from architectural behavior inference; the root conftest infrastructure was reviewed statically, and no test suite was executed in this docs-only analysis.

## Key files

- `pyproject.toml` — pytest configuration, markers and dev dependencies.
- `tests/conftest.py` — shared test infrastructure (owned here, not imported/executed).
- `tests/` — domain/service/runtime/API/CLI test groups.
- `deeptutor/learning/tests/` — second configured test root.
- `.github/workflows/tests.yml` — CI setup, matrix, Redis/optional dependencies and exact test command.

## Interface

- `[pyproject.toml:testpaths]`: `["tests", "deeptutor/learning/tests"]`; pythonpath `["."]`.
- `[pyproject.toml:addopts]`: `["--strict-markers", "--strict-config", "--disable-warnings", "--tb=short", "--import-mode=importlib"]`.
- `[pyproject.toml:markers]`: `asyncio: mark async tests that require pytest-asyncio`; `integration: requires explicitly configured external services`; `redis_integration: requires DEEPTUTOR_TEST_REDIS_URL`; `real_llm_resolver: exercises LLM config resolution itself, so it keeps the real resolver`.

### Test groups and counts (metadata only)

| Group | Python file count |
| --- | ---: |
| `(root)` | 5 |
| `agents` | 55 |
| `api` | 87 |
| `app` | 9 |
| `architecture` | 1 |
| `book` | 30 |
| `capabilities` | 43 |
| `cli` | 19 |
| `config` | 1 |
| `core` | 32 |
| `fixtures` | 3 |
| `i18n` | 4 |
| `integration` | 1 |
| `knowledge` | 23 |
| `logging` | 7 |
| `multi_user` | 38 |
| `partners` | 4 |
| `plugins` | 12 |
| `reading` | 31 |
| `runtime` | 33 |
| `scripts` | 11 |
| `services` | 369 |
| `textbook_struct` | 1 |
| `tools` | 26 |
| `utils` | 10 |
| `video_learning` | 7 |
| `visualizers` | 2 |

### Living document grounding tests

- `tests/reading/test_evidence.py`: the matcher (number mutations never verify, cuts part-way through a number are refused, exact versus normalised level, occurrences and whole-word preference, short quotes, CJK, `fold` index mapping, `clean_quote`), `near_miss`, quotes across units, PDF page geometry (rotation, crop box, hyphenated lines, two columns, image markers, no geometry), `verify_quote` (anchor, nearest page and `also_on`), `reader_goto` and `reader_annotate` metadata and saved marks, and real system PDFs (skipped when absent).
- `tests/reading/test_followthrough.py`: follow-through, the advisory finish guard, the early intent task and the turn ledger (`repeat`).
- `tests/reading/test_living_document.py`: the living-document reader tools, attachment seam and capability wiring.
- `tests/reading/test_page_labels.py`: printed page labels and their mapping to PDF pages; a cold structure is never derived on the event loop's thread, by a chat turn (`pre_loop` then `system_block`, long and short message) or by `GET /materials/{id}`.
- `tests/reading/test_workspace_search_note.py`: the `workspace_search` result note.
- `tests/reading/test_truthful_wording.py`: criterion 8: no model-facing string literal of `deeptutor/capabilities/reading/*.py` (docstrings excluded), no value of either playbook, no tool description and no produced goto/annotate/read result (reader and chat) claims the user sees or was shown something (en and zh patterns; a negated rule is allowed; the patterns are checked against the replaced wording); `target_id` is the anchor id when verified and `material_id@revision#locator` otherwise.
- `tests/reading/test_heading_redirect.py`: on the living-document test document, a heading-only mark is redirected once with the section's pointer and recorded in the ledger (`redirect_reason: heading`, no document text); never a second time (after itself or after the unshown redirect); not when the request names the section (title in the request words, the dotted number in any language), not for a heading whose section has no pointer, not for a turn that asked nothing.
- `tests/reading/test_scan_refusal.py`: an image-only PDF is refused at extraction and ingest, before image markers are appended; a PDF with text keeps its markers; `bind_session_pdf` on a session holding a scan returns `""` without raising. Legacy scans (ingested through the pre-refusal extraction, monkeypatched into the store, then left to the real content-hashed ingest; the fixture asserts marker-only pages with `char_count > 0`): `text_extractable` false, chat binding refused with the new-scan error and nothing deleted or re-extracted, the attachment kept in the inventory (`material_attachment_ids` empty), `search_material`/`read_material` say there is no extractable text and OCR is not supported (no miss, no marker text, no locators read), `GET /materials/{id}` has `text_extractable: false` (true for a PDF with text); a PDF with text on one page and only a picture on another is not image-only, searches and binds; the flag is persisted in the derived structure file, read back after a restart without recomputing, and added to a file written before it existed without touching its labels.
- `tests/reading/test_anchors.py`: criterion 11, the anchor resolver: the id grammar (both forms, malformed ids, `format_target`; `receipts` shares the moved `parse_target`); ids `reader_goto` emits resolve: verified (exact `unit_text[start:end]`, the goto's own rects, printed label, section, title), bare and unverified (the page, no range; a page its heading opens is that section's); stale after `refresh_document` (both revisions, `revision_retained: false`, no text, rects, label or section of the new revision) and after a web snapshot refetch (retained: the old revision's words, `same_text_in_current` true or false, `current_id` resolving as current); `not_found` for unknown or invalid materials, revision 0 or newer than current, locators and ranges out of bounds; the rects fallback on a page whose two extractions differ; the route with an encoded id (200 current and stale, 404), an unencoded `#` that never reaches the server (404), and 403 before lookup for an unassigned material, known or not.
- `tests/reading/test_receipt_lines.py`: the next-turn line through `pre_loop` and `system_block` with the real SQLite store: a hidden, never-seen mark gives exactly one line; a seen target, no receipts (the session store is never read) and a receipt from two turns back give none; the same passage marked in two turns is judged by the latest.
- `tests/reading/test_receipts.py`: draw receipts through the real SQLite session store and the routes: enums and bounds (422), ownership (404), 204 after the turn has ended, validation on read (a receipt posted before its events are stored appears once they are), a blank turn assigned by its own stamp before folding (the same passage in two turns stays apart), last write wins with sticky `ever_visible`, compaction that never decides a turn (and keeps the latest `visible` of a blank burst), concurrent writes, the dispatcher's `tool_result` shape.
- `tests/core/agentic/test_tool_result_note.py`: the tool-result note appended to reader results.
- `tests/scripts/test_living_document_eval.py`: the pure scoring of `scripts/living_document_eval.py` on synthetic turns (judge, right passage, three-grade tier 2, turn-ledger parsing, cases-file loading) and the `scripts/make_living_document_fixture.py` round trip. The sources milestone's measuring options (slice S0) are covered here too: attach modes (`"a"`, `"b"`, `"ab"`) and per-turn `exclude`; `expect.document` and `expect.cites` (handles only); the judge's `right_source`, `qualified_citations`, `page_confusion` (a citation verified only in another source, an unattributable bare `[p.N]`, a quote from the other document) and `exclusion_respected`, each with mutation checks; the `sources` block of the aggregate; the shipped `tests/fixtures/living_document/sources_cases.json` against the generator's page text (a passage is on its page of its own document and of no other); `probability_notes.pdf`'s round trip; `apply_exclusion` in process (a stubbed sources domain, and a clear error without one) and over `--server` (the PUT); `--pdf2` required by cases that attach it; and one subprocess run of the eval in process with the scripted model and a throwaway home (both PDFs in the question turn, the answer read back from `[[e2e:sources-echo]]`). The live runs are `scripts/living_document_eval.py` with `tests/fixtures/living_document/book_live_cases.json` (one book) or `sources_cases.json` (two PDFs, `--pdf` and `--pdf2`).
- `tests/testing/test_turn_fixture.py`: the scripted model's selection, safety guards and reader scripts, including the sources markers (`reader-d1-panel`, `reader-d1-peek`, `reader-d2-panel`, `reader-d2-peek`, `reader-d2-bare`: each names its `document` and cites it, with a quote that is a sentence of its own document only) and `sources-echo` (cards, excluded line, open document and page, read from the system context and the latest user message; a user's own words and earlier turns never count).
- `tests/fixtures/living_document/single_source_golden.json`: the single-source system blocks (en, zh) and the tool results of the fixture session, captured at the start commit of the sources milestone (875bd5d), before any source code. Material ids are `<MID>`; annotation ids and times are `<volatile>`. Slice A's `tests/reading/test_single_source_invariance.py` rebuilds the session as the file's `how` says and compares (criterion 6).
- `tests/agents/chat/test_agent_loop.py`: advisory finish instructions (asked only after hard guards decline, never by the forced finish, one redirect per turn).

### Shared infrastructure and reusable fixtures

- `[tests/conftest.py:_guard_real_owner_secrets]` snapshots real owner-state file names before each test. On teardown it removes newly created files and fails the test if production owner state was touched; it does not establish a generic read-only sandbox or restore changes to pre-existing files.
- `[tests/conftest.py:_guard_legacy_multi_user_migration]` redirects the legacy root to a nonexistent path and resets the migration flag; migration-specific tests can explicitly opt back in through monkeypatching.
- `[tests/conftest.py:_isolate_codebuddy_login]` points OAuth/local-storage discovery at nonexistent fixture paths and removes relevant CodeBuddy process variables so real operator sign-in does not influence tests.
- `[tests/conftest.py:_isolate_llm_config]` installs a deterministic fake resolver and clears the LLM config cache. The real_llm_resolver marker bypasses the fake while preserving before/after cache clearing.
- `[tests/conftest.py:_isolate_application_container]` clears the process-wide container before and after a test. `[tests/conftest.py:_restore_process_env]` snapshots/restores the entire process environment even for assignments made outside monkeypatch.
- `[tests/conftest.py:_isolate_usage_ledger]` redirects usage persistence to a temporary SQLite path.
- `[tests/conftest.py:stream_bus]`, `[tests/conftest.py:minimal_context]` and `[tests/conftest.py:rich_context]` provide reusable stream/context values. `[tests/conftest.py:tmp_db_path]` and `[tests/conftest.py:sqlite_store]` provide temporary session storage. `[tests/conftest.py:_StubCapability]`, `[tests/conftest.py:stub_capability]` and `[tests/conftest.py:fake_llm_config]` provide reusable capability/model stubs; their presence does not establish production-provider correctness.

## Depends on / used by

pytest/pytest-asyncio plus source module dependencies; CI adds server/Partner requirements, optional guard, selected LightRAG/GraphRAG SDKs and Redis. Frontend Node/Vitest/Playwright layout is [documented separately](../web/tests.md). The workflow gates are in [workflow contracts](../cli-infra/workflows.md).

## Invariants

Strict markers/config and importlib import mode are configured. Integration/Redis/real-LLM-resolver markers describe explicit external/runtime requirements; directory names or presence of a test do not establish successful coverage. Python CI includes3.11–3.14, and import-check adds macOS/Windows3.14 cases. The local environment's dependencies/readiness are not inferred from those matrices.

## Side Effects

None from this metadata/config/source inspection. Running tests can create temporary/runtime settings, start Redis/browser/processes, import effectful application modules or invoke explicitly configured integrations. Root conftest installs/restores monkeypatches, context/cache/global-container isolation and process-environment snapshots; its real-owner-state guard deletes newly created files and fails if a test wrote into the protected operator-state trees. No fixture or test execution occurred here.

## Verification

Configured roots/markers/options and on-disk test-group names/counts were checked without importing tests. The complete root conftest source was read to verify its shared fixtures, autouse guards and teardown effects; individual test bodies and real owner state were not read. Suggested future suite: `python -m pytest tests deeptutor/learning/tests` from repository root with the source-defined dependency/marker setup. This is a documented command, not a passing result.
