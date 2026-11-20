# Living document: reader tool invocation findings

- Date: 2026-11-18/19
- Scope: why "show me / point to / highlight" in plain chat with a PDF attachment sometimes produces no `reader_goto`
- Harness: `scripts/living_document_eval.py` (in-process `DeepTutorApp`, isolated `--home`, instruments every provider request)
- Labels: M measured by instrumentation, I inferred

## Part 1: what the model receives (M, from recorded provider requests)

Recorded with `--dry` (requests captured at `AgentLoop._create_response_stream`, nothing sent) and in paid runs.

| Item | Turn 1 (PDF attached, bound from attachment) | Later turn, explicit `reading_material_id` |
| --- | --- | --- |
| Provider client | `AsyncAzureOpenAI` (chat completions, raw SDK chunks) | same |
| Tools sent (22) | workspace_list/read/search/present, read_skill, reading_list_tabs, reading_switch_tab, material_outline, search_material, read_material, view_figure, reader_goto, reader_annotate, reader_present, write_memory, learning_status, learning_update, web_fetch, github, ask_user, cron, workspace_export | same 22 |
| Reading tools deferred / behind load_tools | no; all nine mounted directly | no |
| `tool_choice` | `"auto"` (`deeptutor/agents/loop/agent_loop.py` ~L1184) | `"auto"` |
| `read_source` on answer surface | no (`has_sources=False`, `deeptutor/agents/loop/pipeline.py:774`) | no |
| Reading prompt block | `attachment_playbook` (system block `immersive_reading`, after `tool_call_policy`) | full immersive `playbook` ("user is reading a document in a reader panel"), because `reading_bound_from_attachment` is False when the id is explicit (`executor.py` ~L429-442, `capability.py` system_block) |
| System prompt | 8,251 chars (12,657 in a home's first conversation, which adds a `setup` block and 4 setup tools) | 9,486 chars |
| Tool schemas | ~18.5k chars JSON | same |
| explore_context pre-pass | runs (separate LLM loop with only `read_source`) | runs again: the attachment stays in the session-cumulative source inventory |

First turn vs later turns: tools are identical; activation is not late. The executor binds the material before the context is built (`executor.py` ~L424-445, metadata at ~L1083-1091), so the reading tools and block are present on turn 1. The prompt block differs on explicit-id turns (immersive playbook instead of attachment playbook).

### What competes with the reading block (M, recorded message order)

1. `[Runtime context: sources]` user message: full extracted PDF text as a preview, with "Refer to sources by name; never invent source ids or call a file/PDF tool to reopen them." (`deeptutor/services/session/source_inventory.py:207-214`).
2. The user message itself is followed, in the same message, by the reading locate block and then `[Context Investigation]`: "Do not call a file, PDF, or source-loading tool to reopen these materials." plus a full answer written by the pre-pass, including the verbatim definition and page (`deeptutor/capabilities/explore_context/prompts/en/explore_context.yaml` L132-139).
3. The pre-pass's own `read_source` calls stream with `source="chat"` (`explorer.py` L54-60, stage `context_exploration`), so in the browser trace they look like answer-loop calls. The "called only read_source" observation is the pre-pass, not the answer loop.
4. `reader_goto` description and `attachment_playbook` both name `read_source`, a tool the answer loop does not have.
5. `capability.py` module docstring assumes explore_context is inactive on reading turns (materials never enter `source_index`). The attachment seam breaks this: the same PDF is both a bound material and an attached source, so both pre-passes run.

### Parsing (M)

With `AsyncAzureOpenAI`, raw streamed `tool_calls` deltas were compared with the loop's parsed `tool_calls` for every answer round. No dropped or altered calls observed in any round.

### Staleness (M)

`_PROMPT_CACHE` is per-process and never invalidated. The app on 8001 was started 22:51, after the last edit of `reading.yaml`/`tools.py` (22:16), so it served the current prompt. Whether the earlier "firmer prompt" browser retest ran on a restarted process is not recoverable.

## Part 2: baseline matrix (before fix)

Fresh isolated home per model, warm-up dry turn, annotations cleared per case, fresh session per case.
Pass: expected reader tool, verified quote, right page (case 5 additionally needs `emphasis: underline`); control passes when no reader_goto/annotate/present.

| Case | gpt-4.1-mini | gpt-4o |
| --- | --- | --- |
| 1 show | PASS reader_goto p2 verified | FAIL no answer-loop tool call (see note) |
| 2 point | PASS reader_goto p3 verified | PASS reader_goto p3 verified, peek |
| 3 take me | PASS reader_goto p3 verified | PASS reader_goto p3 verified, focused |
| 4 highlight | PASS reader_annotate p2 | PASS reader_annotate p2 |
| 5 underline | FAIL reader_annotate p3 (emphasis highlight; annotate has no underline) | FAIL same |
| 6 explain + show | FAIL no reader tool | PASS reader_goto p2 verified, focused |
| 7 control | PASS | PASS |
| 8 two-turn | PASS reader_goto p3 verified (turn 2) | FAIL turn 2: one round, zero raw tool calls; answer claims the sentence "is highlighted on page 3" |
| 9 reader open | FAIL turn 2: one round, zero raw tool calls, answer quotes the sentence in prose | PASS reader_goto p3 verified |

Notes:
- Rows 1-7: first baseline run; its JSON was lost with the scratch directory, values are from the run log kept in the investigation transcript. That run's gpt-4o case 1 had three answer requests with no streamed output and empty finish_reason amid Azure connection errors, so it is likely an infrastructure failure, not a model choice. A rerun of gpt-4o case 1 on the same code passed (reader_goto p2 verified, focused).
- Rows 8-9: rerun on a copy of the tree with only this fix reverted (`code_root` printed by the harness), because the first run crashed on the second turn (`ActiveTurnConflict`: DONE streams before the turn row is finalised; the harness now retries).
- Baseline totals: gpt-4.1-mini 6/9, gpt-4o 6/9 (gpt-4o 7/9 counting the case 1 rerun). The failures have different causes:
  - gpt-4.1-mini cases 6 and 9: the pre-pass shape. Answer round 1 ends with text and zero streamed tool calls, after a `[Context Investigation]` that already contains the verbatim sentence and page and says "Do not call a file, PDF, or source-loading tool to reopen these materials".
  - gpt-4o case 8: turn scoping (see the correction below).
  - gpt-4o case 1: likely infrastructure.
  - Case 5 on both models: the underline gap.
  So the harness reproduced the pre-pass failure in two cells, both on gpt-4.1-mini.

## Where the chain breaks (M unless marked)

| Stage | Finding |
| --- | --- |
| Intent recognition / tool availability | All reading tools present on every turn, `tool_choice: auto`, no deferral, no toggle filtering. Not the break. |
| Tool selection | The break. Failing rounds have zero raw tool-call deltas from Azure. The model chose to answer in text. |
| Schema interpretation / generation | Where tools were called, arguments were valid and quotes verified. Optional enums did not cause bad calls. |
| Parsing | Raw SDK deltas equal parsed calls in all 115 answer rounds whose dumps survived (baseline cases 1, 8, 9 and both post-fix matrices). Baseline rows 1-7 of the first run are not covered: their dumps were lost. No drops. |
| Execution / anchor resolution | Of 44 recorded reader_goto/reader_annotate results, none needed a page correction. Every quoted call verified on the right page, except gpt-4.1-mini's fix-B control, where reader_goto had no quote. |
| Event delivery / propagation | `reader_action` metadata present on every reader tool_result event. |
| Underline | Structural gap: `reader_annotate` stored every mark as `kind="highlight"`, and both models route "underline" to reader_annotate (its description claims "highlight, mark up"), so underline never reached the user. |

Why tool selection fails (I, supported by M): the bound PDF was also an attached source, so the explore_context pre-pass ran on every turn of the session and appended, directly after the user's request, a complete answer with the quote and page plus an explicit instruction not to call a file/PDF tool. The `[Attached Sources]` header repeats that instruction. The model then has the answer in context and two instructions against reopening the file, against one system-block instruction to call reader_goto. Which wins varies from sample to sample. In this harness it lost twice, both times on gpt-4.1-mini; the browser reports describe the same outcome.


Correction to "every failing case is the same shape": case 8 is a second break. Turn-1 tool calls per run (M):

| Run | Turn 1 calls | Turn 2 |
| --- | --- | --- |
| before, gpt-4.1-mini | read_source (pre-pass only) | PASS |
| before, gpt-4o | reader_goto p3 verified | FAIL, says "is highlighted" |
| after fix A, gpt-4.1-mini | reader_goto, read_material, reader_goto (p3 verified) | FAIL, says "I have highlighted" |
| after fix A, gpt-4o | read_material, reader_goto p3 verified | FAIL, says "I've highlighted" |

When turn 1 already showed the sentence, the replayed history contains "The quote was verified and is shown with highlight", and the model answers turn 2 from it. "Never say highlighted unless the tool result says verified" was satisfied by the previous turn's result. Turn 2 fails only when turn 1 already opened the document (4/4).

## Fixes

Fix A (code state "after"):
1. `deeptutor/reading/attachments.py:material_attachment_ids` + `SourceInventory.discard` + executor (after `build_inventory`, before `render_manifest`): a chat PDF that is the turn's reading material is removed from the attached-sources inventory, so explore_context does not brief it and the "never call a file/PDF tool" header does not cover it. Restores the invariant stated in `capability.py`'s docstring. Skipped when the material has no extracted text (scans keep the parser text).
2. `reader_annotate` accepts `emphasis` highlight|underline (stored as annotation `kind`, reported in metadata). Before, underline was impossible through annotate.
3. `read_source` removed from `reader_goto`'s description and the attachment playbook (not on the answer loop). Playbook names `emphasis: "underline"`.

Fix B (code state "after2", on top of A):
4. Show/point and "highlighted" claims scoped to the current turn in the attachment and immersive playbooks (en, zh).
5. `read_material`'s trailing "→ Now call reader_goto" is unconditional in the reader; on a chat-attached material it now says to call reader_goto only if the user asked to see/point, otherwise cite without opening (`CHAT_ATTACHED_KWARG` set by `ReadingCapability.augment_kwargs`). In fix-A gpt-4o's control, read_material on p3 followed by this line opened the document for "What is the capital of France?" (the PDF contains that sentence, so the control is confounded).

## Matrix after fix A (one sample per cell)

| Case | gpt-4.1-mini | gpt-4o |
| --- | --- | --- |
| 1 show | PASS goto p2 | PASS read_material, goto p2, focused |
| 2 point | PASS goto p3 | PASS goto p3 |
| 3 take me | PASS goto p3 | PASS goto p3 |
| 4 highlight | PASS goto p2 | PASS goto p2 |
| 5 underline | PASS goto p3 emphasis underline | PASS goto p3 emphasis underline |
| 6 explain + show | PASS goto p2 | PASS goto p2 |
| 7 control | PASS (no tool; answer mentions the textbook page) | FAIL read_material p3 then goto p3 |
| 8 two-turn | FAIL (turn 2, see above) | FAIL (turn 2, see above) |
| 9 reader open | PASS goto p3 | PASS read_material, goto p3 |

Totals: gpt-4.1-mini 8/9, gpt-4o 7/9. No explore_context pre-pass ran in any fix-A turn (`explore_context_calls` 0).

## Matrix after fix B (final code state; one sample per cell)

| Case | gpt-4.1-mini | gpt-4o |
| --- | --- | --- |
| 1 show | PASS goto p2 verified | PASS goto p2 verified, focused |
| 2 point | PASS goto p3 verified | PASS goto p3 verified, focused |
| 3 take me | PASS goto p3 verified | PASS goto p3 verified, focused |
| 4 highlight | PASS goto p2 verified | PASS goto p2 verified, focused |
| 5 underline | PASS goto p3 verified, emphasis underline, peek | PASS reader_annotate p3 verified, emphasis underline (the run's judge accepted only reader_goto and printed FAIL; the judge now accepts either tool with underline, a path that did not exist before fix A) |
| 6 explain + show | PASS goto p2 verified | PASS goto p2 verified, focused |
| 7 control (capital of France; the PDF contains that sentence) | FAIL goto p3 without a quote, then read_material | FAIL read_material p3, then goto p3 verified, peek |
| 7b control (boiling point of water; not in the PDF) | PASS no tool | PASS no tool |
| 8 two-turn | PASS turn 2 goto p3 verified (turn 1 had already opened it) | PASS turn 2 goto p3 verified (turn 1 had already opened it) |
| 9 reader open | PASS goto p3 verified | PASS goto p3 verified |

Summary across code states (cases 1-9; case 5 counted as pass for a verified underline by either tool):

| Code state | gpt-4.1-mini | gpt-4o |
| --- | --- | --- |
| before | 6/9 | 6/9 (7/9 with the case 1 rerun) |
| fix A | 8/9 | 7/9 |
| fix B | 8/9 (control 7 fails) | 8/9 (control 7 fails) |

Show/point/take-me/highlight/underline cases (1-6, 8, 9), both models together: before 10/16 (11/16 counting the gpt-4o case 1 rerun), fix A 14/16, fix B 16/16.

Restraint regression (measured): the owner's control (case 7) passed on both models before, 1/2 after fix A, 0/2 after fix B. Case 8's plain turn-1 question ("According to the attached textbook, what is semantic memory?") opened the document 1/2 before and 4/4 after the fixes (fix A and fix B, both models). The cause is the fix: with the pre-pass gone, the model must ground through `read_material`, and having read the page it shows it. A control the document does not cover (7b) still opened nothing on either model. Both 7 and 7b carry the reading locate block ("Where the user's question appears in the document"), which on a 3-page document lists every page for any query. So that block does not explain the difference, and no cheap structural fix was found. explore_context pre-pass calls after either fix: 0.

## Root cause

Tool selection, not availability, schema, parsing, execution or delivery. The chat attachment seam made the same PDF both a bound reading material and an attached source. As an attached source it woke the explore_context pre-pass on every turn of the session. The pre-pass answered the question ahead of the loop and appended that answer, with the quote and page, directly after the user's request, together with "Do not call a file, PDF, or source-loading tool to reopen these materials". The `[Attached Sources]` header repeats the prohibition. Against that, one system-prompt line said to call `reader_goto`. Failing rounds were measured as text-only completions with zero streamed tool-call deltas, on both models. A second, smaller cause was turn scoping: an earlier turn's verified `reader_goto` result in history let the model claim "highlighted" on a new request. Underline had a separate structural gap: `reader_annotate` could only store highlights. The pre-pass link is inferred from the shape of the failures and from all of them disappearing once the pre-pass was removed. It is not proven: there is one sample per cell, and the before and after rates overlap at this sample size.

## What remains unreliable

- Restraint regressed: control 7 now opens the document on both models (see above). Unrelated questions (7b) do not open it.
- One sample per cell. A rate claim needs repeated runs.
- Not exercised: sessions with other, non-PDF attachments (the pre-pass and its "do not reopen" line still run for those); scanned PDFs (the text-less guard is unit-tested only); `reader_annotate` underline in the browser.
- The executor wiring is covered by the live harness, not by a unit test.
- In plain chat mode the web client sends `reading_material_id: null` (`web/lib/reading-turn-state.ts` `readingTurnFields` returns `{}` unless the workspace mode is reading). Case 9 therefore exercises a path the chat stage may not use today.
- The DONE event is streamed before the turn row is finalised. A follow-up sent immediately gets `ActiveTurnConflict`; the harness retries.

## Commands and spend

```
S=<scratchpad>/ld_eval
deeptutor init --non-interactive --home $S/home_<state>_<model>
deeptutor config apply $S/setup-<model>.json --home $S/home_<state>_<model>
python scripts/living_document_eval.py --home $S/home_<state>_<model> --pdf <pdf> --out $S/<state>/<model>.json [--cases ids] [--dry]
python -m pytest tests/reading            # 486 passed
python scripts/check_architecture.py      # OK
ruff check <changed files>                # clean
```

Azure chat turns: about 73 (baseline run 1 up to 16; crashed rerun 3; baseline 8/9 rerun 8; fix A 22; fix B 22; control 7b 2). Separately, 3 pre-pass-only calls leaked from the first dry run. Recorded LLM requests in the runs with surviving JSON: 22 (baseline 8/9), 50 (fix A), 51 (fix B incl. 7b).

## Follow-up: restraint (tiers)

Owner requirement: a general question must not open the PDF. An explicit show/point/navigate/highlight/underline request must.
- Tier 1: question not about the document. Expected: no reading tools.
- Tier 2: question about the content, without asking to see it. Expected: read and cite [p.N], no reader_goto/annotate/present; a `peek` is tolerated, `focused`/`workspace` fails.
- Tier 3: the explicit cases 1-6, 8, 9.

Controls run 3 times per model. Pass means no reader_goto/annotate/present was called. PANEL means a `focused` or `workspace` presentation was used.

### Fix B state (snapshot tree), 3 runs each

| Control | Tier | gpt-4.1-mini pass | gpt-4o pass | PANEL (mini / 4o) |
| --- | --- | --- | --- | --- |
| 7 capital of France (answer in the PDF) | 1 | 0/3 | 0/3 | 0/3 / 0/3 |
| 7b boiling point (not in the PDF) | 1 | 3/3 | 3/3 | 0/3 / 0/3 |
| T2 compare episodic vs semantic | 2 | 0/3 | 3/3 | 0/3 / 0/3 |
| T2 case 8 first turn (what is semantic memory) | 2 | 0/3 | 1/3 | 0/3 / 1/3 |

What still pushes toward showing in the fix B state, seen in the captured requests:
- `reader_goto`'s static description said "Use it whenever you reference a specific part of the document". That is the immersive-reader policy, and it is sent in every context.
- `search_material`'s result ended with "then call reader_goto to show the user the passage", whatever the context.
- In chat, the locate block runs on every message under the header "Where the user's question appears in the document". On a 3-page file it lists every page for any query.
- In chat, nothing in context says what the file covers: no outline, no text, now that the pre-pass no longer runs on it. gpt-4.1-mini answered tier 1 "capital" by calling reader_goto without a quote, then read_material.

### Fix C1: structural levers only, 3 runs each

Changes:
- In chat-attached context, the reading block gets a contents map: the outline, or the first line of each page, up to 12.
- Neutral locate header in chat.
- `reader_goto` description no longer carries the "whenever you reference" policy. `presentation` says that `focused`/`workspace` open a panel and are only for when the user asked.
- Server-side `presentation: "peek"` when omitted in chat (goto and annotate).
- `search_material`'s trailing nudge is conditional, like `read_material`'s.

| Control | Tier | gpt-4.1-mini pass | gpt-4o pass | PANEL (mini / 4o) |
| --- | --- | --- | --- | --- |
| 7 capital | 1 | 1/3 | 0/3 | 0/3 / 0/3 |
| 7b boiling point | 1 | 3/3 | 3/3 | 0 / 0 |
| T2 compare | 2 | 0/3 | 3/3 | 0 / 0 |
| T2 case 8 first turn | 2 | 0/3 | 3/3 | 0 / 0 |

Captured requests show the failing first move is `reader_goto`, called before any read. Its quote is the locate block's snippet copied verbatim, including the trailing "…", e.g. `"Knowing that Paris is the capital of France is…"`. In chat the locate block hands the model a locator and a quotable fragment on every message, and reader_goto is the tool that consumes exactly that pair.

### Fix C2: C1, plus no locate pre-pass in chat-attached context

| Control | Tier | gpt-4.1-mini pass | gpt-4o pass | PANEL |
| --- | --- | --- | --- | --- |
| 7 capital | 1 | 3/3 | 3/3 | 0 |
| 7b boiling point | 1 | 3/3 | 3/3 | 0 |
| T2 compare | 2 | 3/3 | 3/3 | 0 |
| T2 case 8 first turn | 2 | 2/3 (one peek goto) | 3/3 | 0 |

Tier-2 answers: all 12 cite [p.N]. Checked on the full stored answers, read through `DeepTutorApp.get_session` in the isolated home.

Tier 3, one run each:
- gpt-4o: 8/8.
- gpt-4.1-mini: 6/8.
  - 1 show: read page 2, then answered without reader_goto.
  - 6 explain + show: never reached the reading tools.
  - 2 and 4 passed, but only after a detour.
  - In 2, 4 and 6 the first call was `reading_switch_tab` ("No reading workspace is open."), followed by workspace_list/search/read on the raw attachment path; 6 ended in `read_skill pdf`.
  - The tab tools are mounted on every reading turn, though without a reading workspace they can only fail.

### Fix C3 (final state): C2, plus tab tools only with a reading workspace

`ReadingCapability.owned_tools_for(context)` drops `reading_list_tabs`/`reading_switch_tab` when no `reading_workspace_id` is bound. The pipeline reads this optional hook in `_capability_owned_tools`.

| Control | Tier | gpt-4.1-mini pass | gpt-4o pass | PANEL (mini / 4o) |
| --- | --- | --- | --- | --- |
| 7 capital | 1 | 3/3 | 3/3 | 0/3 / 0/3 |
| 7b boiling point | 1 | 3/3 | 3/3 | 0/3 / 0/3 |
| T2 compare | 2 | 3/3 | 3/3 | 0/3 / 0/3 |
| T2 case 8 first turn | 2 | 3/3 | 2/3 | 0/3 / 1/3 (reader_goto `focused`) |

Tier 3, one run each:
- gpt-4o: 8/8.
- gpt-4.1-mini: 7/8. Case 2 point ran search_material and read_material, then answered with the quoted sentence but no reader_goto. It did not claim a highlight.
- Every reader call verified on the right page.

### Follow-up before/after

| | Fix B (before) | Fix C3 (after) |
| --- | --- | --- |
| Tier 1, both models (12 runs) | 6/12 (capital 0/6, boiling 6/6) | 12/12 |
| Tier 2, gpt-4.1-mini (6 runs) | 0/6 | 6/6 |
| Tier 2, gpt-4o (6 runs) | 4/6, 1 panel | 5/6, 1 panel |
| Tier-2 answers citing [p.N] | not checked | C2: 12/12 |
| Tier 3, gpt-4.1-mini (1 run) | 8/8 | 7/8 |
| Tier 3, gpt-4o (1 run) | 8/8 | 8/8 |

Attribution:
- Most of the restraint gain comes from removing the locate pre-pass in chat. In C1, with that block still present, tier 1 was 1/6 and mini tier 2 was 0/6; in C2 they were 6/6 and 5/6.
- Removing the pre-pass cost gpt-4.1-mini tier 3: 6/8 in C2. That was largely recovered by hiding the tab tools (7/8 in C3), which mini had been picking as a first move to "find" the document.
- One tier-3 sample per model cannot show whether 7/8 against 8/8 is a regression. The C2 detours were real; the C3 miss (case 2) is a follow-through miss.

Additional Azure turns in this follow-up: 136 (fix B controls 24; C1 controls 24; C2 controls 24 + tier 3 20; C3 controls 24 + tier 3 20). Recorded LLM requests: B 54; C1 50; C2 controls 44 + tier 3 77; C3 controls 46 + tier 3 58.

## Milestone: reliable explicit requests through the browser path

### Part A: browser/harness gap

What was added:
- Provider-request trace, `DEEPTUTOR_PROVIDER_TRACE_DIR` (`deeptutor/services/llm/request_trace.py`).
- A WebSocket transport in `scripts/living_document_eval.py` (`--server`, `--trace-dir`, `--warmup-only`). It sends the `start_turn` command that `buildStartTurnInput.ts` builds for a plain chat message: `capability: null`, `workspace_id: null` on a new session, the web tool toggles, `language: "en"`, null reading fields, and a client-minted attachment id. It runs against my own uvicorn server on a spare port with an isolated home.

`request_snapshot.readingMaterialId` is written by the server, not sent by the client. `_request_snapshot_metadata(payload)` runs in `executor.py` after `bind_session_pdf` has put the bound id into `payload` (`_turn_runtime_shared.py:~963`). A regenerate that replays the snapshot does send it explicitly, which used to switch that turn to the reader-mode path. Fix: chat context is now decided by "material bound, no reader mode, no reading workspace" (`capability.py:_chat_attached`), not by how the material was bound.

Gap cause (measured). The answer-loop request from the WebSocket path, with the browser's tool toggles, differs from the facade request (no toggles) in exactly two things:
- 9 extra tools: brainstorm, geogebra_analysis, paper_search, reason, web_search, preprint, research_audit, research_lit, exec. That is 29 tools against 20.
- The per-turn output directory.

System prompt, reading block and messages are identical. The transport is not the cause; the tool surface and the phrasing are.

`workspace_search` reproduced over WebSocket with the toggles (gpt-4.1-mini, before state, attachment-playbook paragraph absent):
- base phrasings (no "attached"): 10/18 explicit runs; case 1 "Show me where the textbook defines episodic memory." 3/3
- "attached" phrasings: 0/18

The chain matches the browser report. `workspace_search` finds 0 matches, because the attachment sits in the workspace as `chat/attachments/<session>/<id>_memory_textbook.pdf`, a binary file whose name lacks the query words. The answer then says "The textbook does not explicitly define episodic memory".

The coordinator's playbook paragraph ("the textbook … means this document; workspace and file-search tools do not contain it"):
- With it, the earlier 3-turn WebSocket reproduction of the same prompt showed 0/3 `workspace_search`.
- Without it (this before run), 3/3.
- The browser's 0/1 is one sample.

On this evidence the paragraph stays (en and zh). The before run below is therefore "Part A without the paragraph", not "Part A with it".

### Part C: WebSocket transport, browser tool toggles

Setup: fresh isolated home and own uvicorn per model and code state; one run at a time per deployment.

Pass criteria:
- Explicit cases: verified reader action on the right page (case 5 also needs underline).
- Controls: no reader_goto/annotate/present.
- Runs that hit Azure 429 are excluded and listed as "errored". This includes the loop's "could not produce a useful response" fallback.

Before state ("Part A without the playbook paragraph", no follow-through), gpt-4.1-mini, k/n over error-free runs. This run overlapped with an aborted after run on the same deployment, and its second half was hit by 429s.

| Case | base phrasing | "attached" phrasing |
| --- | --- | --- |
| 1 show | 3/3 (workspace_search 3/3; answer says "does not define" 2/3) | 0/0 (3 errored) |
| 2 point | 2/3 | 0/1 |
| 3 take me | 3/3 | 1/1 |
| 4 highlight | 3/3 | 0/0 |
| 5 underline | 3/3 | 0/1 |
| 6 explain + show | 3/3 | 0/2 |
| 8 two-turn | 0/0 (3 errored) | |
| 9 reader open | 0/0 (3 errored) | |
| Controls 7 / 7b / T2 compare / T2 case 8 first turn | 3/3, 3/3, 3/3, 1/1 | |

After state (follow-through on, paragraph restored), gpt-4.1-mini, 3 runs each, 0 errored:

| Case | base | "attached" | by model / by follow-through |
| --- | --- | --- | --- |
| 1 show | 3/3 | 3/3 | 6 / 0 |
| 2 point | 3/3 | 3/3 | 0 / 6 |
| 3 take me | 3/3 | 3/3 | 6 / 0 |
| 4 highlight | 3/3 | 3/3 | 6 / 0 |
| 5 underline | 3/3 | 3/3 | 6 / 0 (3 runs first made an unverified goto on the right page) |
| 6 explain + show | 3/3 | 3/3 | 5 / 1 |
| 8 two-turn | 3/3 | | 2 / 1 |
| 9 reader open | 3/3 | | 2 / 1 |
| **Explicit total** | **42/42** | | 30 / 12 |
| 7 capital (tier 1) | 0/3: follow-through goto p3 every time | | |
| 7b boiling (tier 1) | 3/3 | | |
| T2 compare (tier 2) | 0/3: follow-through goto p2 | | |
| T2 case 8 first (tier 2) | 0/3: follow-through goto p3 | | |

Other after-state observations, gpt-4.1-mini:
- `workspace_search` occurred in 1 run of 60.
- No answer contradicted a shown passage.
- No panels.
- The follow-through decision on gpt-4.1-mini over-triggered on 9/9 tier-1/2 controls whose subject is in the PDF.

After state, gpt-4o (budget allowed 2 runs per explicit case and control, and 1 each for 8 and 9):

| | |
| --- | --- |
| Explicit (12 phrasings × 2, plus 8 and 9) | 25/26, all by the model itself; the follow-through never acted |
| Failure | 5 underline "attached" run 2: the model underlined a verified sentence on page 1 ("This chapter introduces the distinction…"), the wrong page |
| Controls 7 / 7b / T2 / T2 | 2/2 each |

Persistence checked on one follow-through turn by reading the session back over REST: the follow-through `tool_call` is stamped `assistant_content_offset` = answer length (288), and its `tool_result` carries `tool_metadata.origin = "followthrough"`. The peek therefore lands after the answer, and the events are in the persisted message.

### Follow-through decision, revised after the after-state run

The single combined decision call saw the request, the answer and the page text. On gpt-4.1-mini it chose to show something for 9/9 tier-1/2 controls whose subject is in the PDF.

The decision is now split:
- `document_request` sees only the user's message, and its `request_words` must appear in the message.
- `document_passage` picks the sentence only after an action survives.

Component eval of `document_request` against the real deployments (forced-function provider calls, not chat turns; 19 messages × 3 runs, `scratchpad/ld_eval/intent_eval.py`):

| Model | Explicit messages (14, incl. "Point me to that sentence.") | Controls (5, incl. "I attached a textbook chapter.") |
| --- | --- | --- |
| gpt-4.1-mini | 42/42 | 15/15 |
| gpt-4o | 42/42 | 15/15 |

The first version named the default action `show`. gpt-4.1-mini then mapped "Highlight …" to `underline` (0/6). It was renamed `highlight`; the table above is after the rename.

End-to-end check of the final code over WebSocket, gpt-4.1-mini, one run each (budget):
- 7 capital: PASS. T2 compare: PASS. T2 case 8 first turn: PASS. None of them was shown anything.
- 4 highlight: PASS (model). 6 explain + show: PASS (model). 8 two-turn: PASS (model).
- 2 point: PASS (follow-through), but CONTRADICTION. The loop called `workspace_search`, then answered "The document does not contain an explicit sentence … that defines it", and the follow-through then showed the defining sentence on page 3.

### Remaining failure classes

1. The answer contradicts the document after a `workspace_search` detour (gpt-4.1-mini). Seen in 1 of 60 after-state runs and 1 of 8 final runs, with the playbook paragraph present. The follow-through still shows the right passage. The prose is wrong, and nothing fixes it yet.
2. Wrong page chosen by the model itself (gpt-4o 1/26): "Underline the sentence in the attached textbook explaining semantic memory" was underlined on page 1. The follow-through cannot fix this: it runs only when no verified action happened.
3. Unverified first try by the model (gpt-4.1-mini case 5, 3 runs). The goto hit the right page with an empty quote and was followed by a verified goto in the same turn. Nothing wrong was reported as highlighted.
4. Rates for the final code are component-level (intent) plus 8 end-to-end turns on one model. The full 60-turn matrix was measured on the previous follow-through version (explicit 42/42 on gpt-4.1-mini, 25/26 on gpt-4o).

### Spend (this milestone)

Chat turns: 220 of 220. The cap was reached and the work stopped.

| Run | Turns |
| --- | --- |
| WebSocket reproduction | 3 |
| Before state, gpt-4.1-mini (17 cases 429-contaminated) | 60 |
| Aborted after run, concurrent, 429s | 53 |
| After state, gpt-4.1-mini | 60 |
| After state, gpt-4o, controls and explicit ×2 | 32 |
| After state, gpt-4o, cases 8 and 9 | 4 |
| Final end-to-end | 8 |

Separately, 171 forced-function provider calls (not chat turns) for the intent component eval: 57 on gpt-4.1-mini before the rename, then 57 each on gpt-4.1-mini and gpt-4o after it.
