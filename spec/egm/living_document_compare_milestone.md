# Living Document Milestone 4 · Compare and Evidence View

## Decision

`reader_compare` carries two independently verified passages through the existing source roster and anchor resolver. A side can name a full anchor, an exact quote, or a search phrase with a unique match. The inline card carries both canonical target IDs. Activity and draw receipts use the existing turn events and receipt store.

The comparison labels the agent’s relationship and rationale separately from the verified source wording. Ambiguous, missing, stale or out-of-scope evidence prevents publication. A valid pair can leave the relationship unresolved. A contradiction requires evidence about the same claim under the same conditions. The Evidence View resolves and opens both passages in independent panes. Back and Escape return to the prior reader, including its source, page, scroll position, presentation and Follow setting. A follow-up draft resolves the selected anchors again and uses their current source wording. If any selected source has changed or is unavailable, the view shows that status and leaves the composer unset.

## Baseline and acceptance

The starting reader supported one exact mark per action. Activity and draw receipts validated one target per action. The source roster distinguishes two PDFs that use the same locator. The earlier source baseline and first-turn ingest constraints still apply. [Milestone 3 record](living_document_sources_milestone.md)

- Verify two distinct current anchors in every successful case, including same-source passages and equal page numbers in different PDFs. Verify zero published pairs for excluded, stale, ambiguous, or unverified sides.
- Preserve source and revision on both cited claims. Verify two independent draw receipt targets. Compare the source, page, follow state, and presentation before and after closing the temporary view.
- Keep existing reader turns passing and keep `/chat` within the 1,020 KB route budget.
- Use synthetic fixtures for backend and browser acceptance. The scripted checks used zero live provider turns. The separate configured-model check appears below.

## Backend and evaluation evidence

The offline backend checks cover equal page numbers in different PDFs, exact quotes and anchor IDs, same-book pairs, query pairs, excluded and stale sources, refusal of unsupported contradictions, and both receipts through the session store and Activity. The SQLite history preview retains verified evidence when later trace rows saturate its normal limit. PocketBase retains the bounded preview tail and exposes earlier evidence through the full message trace.

The reader and session regression run passed 221 tests. A focused rerun after tightening receipt consistency and revision checks passed 75 tests. The evaluation harness passed 55 tests, including a two-PDF turn through the scripted in-process model.

The source judge reads the same document source index as the composer and changes inclusions through the supported session endpoint. The `M4_same_book` case asks an implicit comparison question about episodic and semantic memory and requires two exact, revision-qualified anchors. [Comparison case](../../tests/fixtures/living_document/compare_cases.json)

## Browser evidence

The release covered 37 of 37 scripted Chrome cases across two runs on the same build. The full run passed all 27 reader and receipt cases. The source-group rerun passed all ten source and comparison cases. Chrome displayed both exact comparison marks, recorded both panel receipts on the same turn, and changed one pane’s page while the other stayed in place. Back restored the original source, page, viewport and paused Follow. Desktop panes stayed aligned with uneven excerpts, and both passages were reachable in the stacked mobile layout at 390 px. The aggregate reader suite matched all 190 browser observations to server receipts. Both chat routes measured 1,007 KB of eager JavaScript against the 1,020 KB budget. [Browser results and screenshots](../../web/test-results/living-document-evidence/production-H2ABJ9/summary.md)

## Live implicit comparison

The first live `M4_same_book` sample found both definitions through two separate marks. The intent call chose teaching, and the completed mark suppressed the original single-passage repair. The playbook now prioritizes paired evidence for a relationship question. A semantic follow-through can choose a pair from the exact passages the turn already verified. It rechecks each scope and revision before offering the normal comparison action. If teaching intent selects a heading that points to a substantive statement, the tool provides that pointer without showing the heading.

In the release check, the configured `gpt-4.1-mini` model emitted `reader_compare` during the ordinary tool loop. It returned `different_scope` for episodic and semantic memory and grounded both sides in revision 1 of the synthetic memory textbook, on PDF pages 2 and 3. The case passed with two full anchor IDs. This was one implicit comparison case on the configured model. The original textbook was verified locally, and a second remote provider model remains unconfigured. [Live comparison report](../../.tmp/dec05-live-compare-v3.json)

Multi-source intent receives the scoped book cards, including exclusion and availability. Workspace searches of book terms receive qualified reader hits when available. Single-passage recovery requires a deliberately selected active source in a scoped turn. A page citation requires a verified anchor from the source it names.

The final live repeat on `gpt-4.1-mini` passed all three `M4_same_book` runs. The case required two revision-qualified anchors for the implicit comparison. Findings from the configured model cover typed turns. Verification on a second model and the live audio recheck are pending. [Final comparison report](../../.tmp/dec05-live-compare-final.json)

## Quiet playback evidence

The capability endpoint reads lesson flags once per request off the event loop. Quiet and Interactive retain the two-second policy deadline. The live Quiet retest passed the access check and received a speech response in 22.482 seconds. The browser reported `audio_invalid` before playback. The old Base64 validator also exhausted Chrome's stack on a valid 20 MiB sample. The replacement accepted the full-sized sample, rejected malformed data, and played a separate verified one-second WAV to completion in installed Chrome. The cause of the earlier live response failure remains unconfirmed. A further speech diagnostic requires explicit authorization to send the synthetic narration to the configured voice provider. [Playback results](living_document_visible_control_milestone.md#natural-textbook-teaching)
