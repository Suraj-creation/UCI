# Research connection candidate · fixture-backed slice

**Historical evidence for the original candidate.** The results below apply to the December 3 implementation. Independent review on December 4 found that admission replay could return an expired result and that the final publication path needed to recheck the approved model endpoint. Windows asyncio setup and the grouped React tests also required repairs. Follow [PR #5 and its checks](https://github.com/Suraj-creation/UCI/pull/5) for the integration candidate and [PR #4](https://github.com/Suraj-creation/UCI/pull/4) for the complete release into `main`. The broader B5 capability stays Pending in the [status register](../../../../research/research/aven/implementation-status.md).

- Design: [research connection design and plan](../../../../research/research/aven/research-connection-design-and-plan-2026-12-03.md). Assignment: [Claude Code handoff](../../../../research/research/aven/agent-intelligence-claude-handoff-2026-12-03.md).
- Base: `work` at `8aa17acfca779d74eff8f35ec0c1c502833398dc`. Candidate branch: `claude/research-connection-slice`. The candidate head is the commit that adds this record.
- Commits: `a0e54d9` admission and origin, `2f60541` web entry, review, result and return, `0b95f2b` worker execution and verification, `9fc4f86` packaged browser audit, `60d6d6e` review repairs.
- Scope: manual, adult-pilot-capable, fixture-backed. `_Pilot.research_enabled` defaults to `false`. Production `deeptutor/app/container.py` injects no research client, so no deployment can search arXiv or call a model for this work kind yet. All accounts are synthetic, and all providers are fixtures.

## What a person can try (fixture app)

From a settled home answer in Chat, Step by step (first stretch), Quiet or Interactive, select **Find a research connection**. Edit the public arXiv search words, add an optional goal (sent to the model) and choose Overview or Methods. **Review request** shows exactly what arXiv and the model will receive, the limits and the expiry. **Start research** is the approval. Close the browser, then open **Inbox → Ready → Research connections** in a new one. The result shows the supported claim, the exact abstract excerpt, the versioned paper and its date, and the limitation. **Back to your question** focuses the original question on the approved branch.

The ready fixture is the real arXiv record [2207.00381v2](https://arxiv.org/abs/2207.00381v2) (Werner and Zeitz, *Combining Predicted and Live Traffic with Time-Dependent A\* Potentials*). It was fetched once from the arXiv API on 3 December 2026 (CC0 metadata) and is parsed offline by the native `parse_feed`. Other fixture papers use synthetic `9912.*` identifiers and never carry real identifiers.

## Behaviour delivered

| Area | Delivered behaviour |
| --- | --- |
| Origin | The server resolves the completed native home Chat pair from the answer ID: question, branch leaf (= answer), effective mode from the stored request snapshot, and the existing two-message source digest. Imported, exploration, child, Selection Tutor, running, failed and lesson-continuation sources are refused. The browser cannot send a mode, question ID or workspace. |
| Approval | `POST …/research-connections/preview` writes nothing and calls no provider. `proposal_digest` binds policy, scope, IDs, mode, source digest, normalized request, model selection, provider/model/endpoint identity, destinations and limits. Admission rejects a changed proposal with 409 `proposal_changed` before any write. The same command UUID replays the original receipt, and an altered payload gets a 409. |
| Storage | Research is a separate work kind in the canonical study-review store. Review routes, lists and command lookups exclude it, and research routes exclude reviews. Kind filters run before limits, and capacity is 3 open items per kind (409 `capacity_reached`). The canonical store moves from format 1 to 2 inside the first research admission. Older readers refuse format 2. The standalone v3 store is unchanged. |
| Worker | One arXiv query per attempt (at most 3 papers, versioned IDs only, 6,000-character abstracts, 24 KiB of model evidence). At most one draft and one verification dispatch per revision across all leases. A lost dispatch ends as `dispatch_outcome_unknown` with the reservation held. Source, access, identity and deadline are rechecked before the search, each dispatch and the final commit. The deadline is 300 s, retention is at most 7 days, and there are at most 3 attempts. |
| Result | `ResearchConnectionV1`: up to 2 supported claims, each with an exact abstract excerpt, Unicode code-point offsets, abstract scope and a limitation. Also up to 3 sources with server-built arXiv URLs, digests and fetch times. `ready` requires every candidate supported. Otherwise the result is `partial` with `no_evidence`, `source_unavailable`, `evidence_conflict` or `insufficient_support`. Abstracts stay in the protected draft checkpoint; learner responses carry no abstract text or usage. |
| Return | Strict research return to the exact question and approved leaf, with visible focus and a screen-reader status. Otherwise it shows "Original question or branch unavailable". The legacy study-review Continue fallback is unchanged. Opening a result or returning starts no playback, microphone, speech, ask-hint or model call. |

## Acceptance matrix

**Pass** means a passing assertion on this candidate. **Partial** names what is not covered.

| ID | Result | Evidence |
| --- | --- | --- |
| M1 | Pass | Browser: an edited question creates a sibling. The card shows the older-source notice, and return restores the approved branch with the sibling hidden. Backend: `test_sibling_reply_is_older_source_with_stable_digest`. Regenerate in this product deletes the trailing answer, so a result approved on a regenerated answer reads as withdrawn (A2), with corrected wording. |
| M2 | Pass | Browser: Step by step return focuses the stretch's question, and Continue still works afterwards. Backend: server-derived `lesson` mode. |
| M3 | Pass | Browser: Quiet on Pixel 7 emulation. The fixture narration played in the original browser. Reopen and return recorded zero `getUserMedia`, `play()`, speech and `/api/voice` calls. |
| M4 | Pass | Browser: Interactive on desktop, with keyboard-only approval and return. The microphone was never enabled. |
| A1 | Partial | Backend: other account, other workspace, denied, archived scope and age refusal leak nothing on every route. Browser: outsider, same IDs in another workspace (404) and signed out (401). A restricted device actor is not exercised. |
| A2 | Pass | Backend: changed query, goal, depth, answer text, model, endpoint or retention gives 409. A withdrawn origin gives 409 `source_changed`. |
| A3 | Pass | Backend: preview writes nothing and calls no provider. Web: a stale preview gets a 409, clears its content and needs a fresh review. Editing clears the disclosure. |
| A4 | Pass | Backend and browser: concurrent replay gives one receipt. A lost response is recovered from a fresh browser by the same command ID. A never-sent request is retried with the same ID. The same ID with a changed depth gives 409. |
| A5 | Pass | Browser: no search or model call happened while the original browsers were open. Work finished after they closed, and re-entry made no request. Backend: exact reads make zero outbound calls. |
| A6 | Pass | Backend: stop while queued (immediate), during search, during draft and during verification. No late content was published, and reservations stayed held. Web: Stop reuses its command ID on retry. |
| A7 | Pass | Backend: owner loss before a reservation reruns the bounded read. After the draft checkpoint, only verification runs. After an unconfirmed dispatch, the result is `dispatch_outcome_unknown` with no further model calls. |
| A8 | Pass | Backend: withdrawal before the search, before each dispatch, after the checkpoint and after ready. Reads redact origin, request, title and result. Web: withdrawn rendering. Browser: a gone branch shows the unavailable state. |
| A9 | Pass | Backend: no versioned paper, fetch failure and conflicting sources each give the right partial reason and no unsupported claim. Web: a partial result with no claims still shows its dated captured sources. |
| A10 | Pass | Backend: wrong-paper quote and invented locator are rejected deterministically. A relevant paper with an irrelevant exact quote fails verification. When one of two claims is supported, it publishes as a partial subset. |
| A11 | Pass | Backend: budget, deadline (including expiry during the final source read), profile and topology faults cross no further boundary, and unconfirmed spend stays held. |
| A12 | Pass | Backend: the format bump happens only on first research admission and rolls back on a refused admission. An old reader refuses format 2. Standalone v3 is untouched. Restore refuses unretired research. Retirement scrubs content. With the feature off, existing routes keep their shapes. |
| A13 | Pass | Backend: injected abstract text stays data, and no tools are reachable from either stage. Web: claims and excerpts render as plain text with only validated arXiv links. |
| A14 | Partial | Browser: desktop, Pixel 7 emulation, keyboard approval and return, and a 200% root font with no horizontal scroll. Emulation is not a device, and the screen-reader status is asserted, not heard. |

## Commands and results on this host

Linux 6.18 x86_64 cloud container, CPython 3.13.18, SQLite 3.53.1, FastAPI 0.165.0, Node 22.23.5, Playwright 1.57.0. Each backend run used a new empty `DEEPTUTOR_HOME`.

~~~text
python -m pytest -q --confcutdir=tests/responsibility --require-qualified-storage tests/responsibility/test_research_connection_admission.py   # 94 passed
python -m pytest -q --confcutdir=tests/responsibility --require-qualified-storage tests/responsibility/test_research_connection_execution.py   # 82 passed
python -m pytest -q tests/services/research/test_primitives.py                                                                                 # 18 passed
python -m pytest -q --confcutdir=tests/responsibility --require-qualified-storage <research + 17 study-review, canonical, restore, brief, specialist, routine and handoff-compat suites>   # 742 passed
python scripts/check_architecture.py; lint-imports; ruff check; ruff format --check; python scripts/export_frontend_contracts.py --check   # all clean
cd web && npm run typecheck && npm run test:unit && npm run test:node && npm run lint && npm run i18n:check && npm run architecture:check && npm run contracts:check   # 2184 unit, 1626 node, 0 lint errors
cd web && npm run build:perf          # /chat 869 KB of 1020 KB; /co-writer 316 KB of 320 KB
python scripts/verify_responsibility_slice.py --phase research-connection-browser --qualified-python <venv python>   # see below
~~~

Results on the code at `60d6d6e`:

- **Existing slow suites:** `test_study_review_execution.py` plus `tests/cli/test_study_review_cmd.py` and `tests/api/test_frontend_contract_export.py` gave 153 passed.
- **Packaged browser phase (`research-connection-browser`):** a production Next build ran against Chrome for Testing 158 (Playwright build 1243, `PW_CHROMIUM_PATH`).
  - Playwright: 1 expected, 0 unexpected, 0 flaky, 111.7 s. The harness accepted the evidence.
  - Each of the four modes reopened its result in a fresh browser, as `ready`, or `partial` for Step by step's insufficient-support fixture. Return focused the exact question on desktop (pointer, and keyboard for Interactive) and on Pixel 7 emulation (touch).
  - Every reopen and return counter was zero: microphone, `play()`, speech, voice and ask-hint requests, research POSTs, conversation and model turns, searches, stages and outbound attempts.
  - Lost reply and never-saved request each recovered with the same command ID. Concurrent replay gave one receipt, and a changed payload gave 409. Capacity gave 409 at 3 open. The gone-branch case showed the unavailable state, and Continue still worked after the Step by step return.
  - Denial: outsider 404×5, the same IDs in the learner's other workspace 404×5, signed out 401×5.
  - Fixture summary: 4 searches, 12 stages (search, draft and verify per mode), 6 engine turns, 4 narration calls, 0 outbound attempts, and patches restored.
- **Earlier runs:** the implementer had passed the phase twice before the repair commit (131.7 s with a full build, 118.9 s on a reused build).

FastAPI must be 0.165.0 on this host. The unpinned 0.165.1 renders `UploadFile` differently and fails the existing OpenAPI snapshot test at base.

## Remaining gaps and owner decisions

- **Live source.** No production research client is wired. A live arXiv run needs cross-process pacing (one connection, at least 3 s between starts across the host) and the owner's account and data approval. The next qualification should check `2207.00381v2` and one intentionally under-supported claim against a human source mapping.
- **One-way store format.** After the first research admission, older code refuses the whole canonical study-review store. Software rollback needs a pre-research snapshot, or the current reader with the feature off.
- **Operator counts** still include research attempts in the study-review operator summary.
- **Lesson continuations** are not eligible; only the first Step by step stretch is. Unit-level launches, nested Interactive voice threads and audio-timestamp resume are later additions.
- **Not run:** Windows, the pinned Chromium 143 build, Firefox and WebKit, physical phones, real screen readers, a restricted device actor, and the four-worker Chat and Windows handback qualifications. These are separate from this slice.
