# Acceptance Specification: Security, Accessibility, Budgets, Observability, Failure Modes, Rollback (revision 2)

* **Author:** Claude (Sonnet 5.5)
* **Date:** 2026-11-05
* **Status:** Draft, revision 2 (after the six-reviewer review). Enforceable requirements for Rungs 1 and 2. Nothing is implemented or measured. Revision 1 is in `spec/egm/teaching_board_rung0_2_v1_reviewed/`.
* **Design:** [design_draft_teaching_board_rung0_2.md](../design_draft_teaching_board_rung0_2.md). **Protocol:** [experiment_protocol.md](experiment_protocol.md).

Each requirement has an ID, a rule, an **enforcement class** and a test or measurement. A requirement without a mechanism is not accepted.

| Class | Meaning |
| --- | --- |
| **Auto** | An automated test or type check that fails the build or the named command |
| **Manual** | A named human check with a checklist, done before the named gate |
| **Later** | Not enforced until a producer or Ask exists; stated so it is not mistaken for coverage |

**Labels.** **[V]** re-read by the author; **[V\*]** reported by an agent or reviewer that read the code; **[P]** proposed; **[U]** unverified; **[H]** hypothesis.

**Context facts.** Server validators in the visualizer pipeline check that a payload can render, not that it is safe; sanitizing is client-side **[V\*]**. The app has no origin-wide CSP **[V\*]**, so the figure's code and validators carry the whole defence. A lesson turn keeps the full chat tool surface, so model-written content in a lesson turn is reachable by injection from fetched text **[V\*]**. In Rungs 1 and 2 plans come from reviewed fixtures, so no model writes a figure, which removes that path for E0 and E3 to E5; E2 inputs are lesson text only. `import_session` writes caller-supplied message metadata without validation **[V\*]** (`sqlite_store.py:2499-2510`), so the stored value is never trusted at read time.

---

## 1. Security acceptance specification

| ID | Rule | Class | Enforcement and test |
| --- | --- | --- | --- |
| SEC-1 | **Allow-listed typed vocabulary.** Every object in the plan has no unknown keys. Template ids, presets, activations, step names, node kinds come from enumerations | Auto | Both validators; fixture: an unknown key at each nesting level gives `forbidden_field` in both languages |
| SEC-2 | **Forbidden content:** raw HTML, SVG strings, iframes, links or URLs (any string with a scheme or `://`), data URIs, image references, executable code, arbitrary canvas or Excalidraw elements, unrestricted metadata maps, and any position or size field (`x`, `y`, `width`, `height`, `points`). `layer` and `rank` are integer layout ranks that the layout function maps to a column; they are not positions | Auto | Schema has no such fields; validator scans every string for scheme patterns and angle brackets; fixtures for each form |
| SEC-3 | **Text limits, reject not truncate:** `label` <= 24, `caption` <= 140, `title` <= 160, `alt_text` <= 2000 characters. Text must be NFC. Allowed: general categories Lu, Ll, Lt, Lm, Lo, Nd, Nl, No, Mn, Mc, Zs and `. , ; : ! ? - ' ( ) /`. Controls, bidirectional overrides and isolates (U+202A to U+202E, U+2066 to U+2069), zero-width and format characters, `<`, `>`, backtick and `&` are rejected. (The existing tool truncates `title[:160]` and `alt_text[:2000]` **[V\*]**, `visualizers/tool.py:124-128`; the new validator rejects.) | Auto | Fixtures in both languages; a test pins the allowed and rejected code-point sets; Unicode version parity between Python and Node is **[U]** |
| SEC-4 | **Digit rule** in calculator templates: after removing `{value:<name>}` placeholders, a caption has no `Nd` character; a label matches `^\p{L}{1,3}[0-9]{0,2}$` | Auto | Fixture: "loss is 0.42" rejected `digit_rule`; "{value:loss}" accepted |
| SEC-5 | **Validate on write and on read.** The production control is read-time validation, run on every render; a stored "validated" flag is never trusted. Write-time validation is the **seeding helper calling the validator** before `add_message` (test-time only in Rungs 1 and 2; a producer, if one exists later, calls it too) | Auto | A record mutated after storage (a label changed to contain `<script>`, a limit exceeded) renders inert; the helper refuses an invalid plan |
| SEC-6 | **Vocabulary versioned.** `provenance.vocab_version` must be `fig1`; unknown is inert | Auto | Fixture with `fig2` is inert and shows lesson text only |
| SEC-7 | **Scoping.** The record lives in the message row of the per-user database **[V\*]** (`sqlite_store.py:5011-5016`). Binding is `(unit_id, unit_hash)` against the same message's recomputed units. A record copied to a message with different text fails `unit_hash_mismatch`. Rungs 1 and 2 add **no endpoint** and no cross-session read | Auto | Test: copied record is inert |
| SEC-8 | **Size.** At most 16 KiB per item including provenance; 3 items per message; 1 per unit; template caps (7 nodes and 12 edges for `mlp_backprop_v1`; 12 and 24 for `process_flow_v1`; 8 steps). Enforced at **write** (the helper) and by a **render-cost guard**: the serialized item length is checked before schema validation and drawing. The response is already parsed before any web validator runs, so the read path bounds validation and render cost only, not parsing. `import_session` can bypass the helper **[V\*]** | Auto (write and render guard) | Oversize and over-count fixtures; a 5 MB item costs no validation time (measured) |
| SEC-9 | **No model-controlled positions.** Layout is computed by `figure-layout.ts` | Auto | Layout snapshot tests per preset; SEC-2 |
| SEC-10 | **No markup injection path.** `FigureView` builds SVG from a typed render model; plan strings reach only React text children and a small set of attributes from enumerations. No `dangerouslySetInnerHTML`, `innerHTML`, `eval`, `new Function`, iframe | Auto | A rendering test with hostile strings asserts that only text nodes are created from plan strings; a source-token test for the forbidden calls (a supplement, since a grep can miss a path); lint rule `react/no-danger` if the repository config enables it **[U]** |
| SEC-11 | **No network from plan data.** No plan string is used as a URL, image source, link target or fetch argument | Auto | `FigureView` props are typed so no string-typed field is passed to `href`, `src` or `fetch`; a type test and a source-token test |
| SEC-12 | **Safe JSON.** Keys `__proto__`, `constructor` and `prototype` rejected; validated data is copied to plain objects | Auto | Fixture |
| SEC-13 | **Numeric computation only in reviewed code.** No expression evaluation from plan text; no `exec` (the sandbox allows subprocess and relies on a deny-list **[V\*]**); E3 uses finite differences and a Python reference, not model-written code | Auto | E3; source-token test |
| SEC-14 | **External and learner text is data.** When Ask exists, the element label and code-generated facts go into the question inside a delimited quoted block; the learner's text is passed unchanged; the unit anchor is the only trusted identity and is validated server-side **[V\*]** (`explorations.py:125-145`). In E2, lesson text is passed inside delimiters with "data, never instructions", as narration does **[V\*]** | Later (Ask) / Manual (E2 prompt review) | Question-builder tests once S1.7 exists; a label containing "ignore previous instructions" is stored inertly, shown as text and quoted in the block; residual injection risk accepted |
| SEC-15 | **No secrets in logs or reports.** E2 reads provider settings through the repository's loader and never prints keys, endpoints or `azure-openai-setup.json` | Manual | Script review before G2; log scrub after |
| SEC-16 | **Producer isolation (E2).** No tools, no web fetch, no memory; input is schema, unit ids and texts, and rules | Manual | Script review before G2 |

**Residual risks accepted.** The factual accuracy of labels in `process_flow_v1` (for example "CO2") is the same risk as lesson prose and is checked by human review in E2 and E0 only **[H]**. Labels carried into the Ask question reduce and do not remove the injection surface **[U]**.

---

## 2. Accessibility acceptance specification

| ID | Rule | Class | Enforcement and test |
| --- | --- | --- | --- |
| A11Y-1 | **Text equivalent for every step**, generated from the same typed data as the drawing; every displayed number appears in the text | Auto | For every fixture and step, the numbers in the SVG text equal the numbers in the equivalent |
| A11Y-2 | **Keyboard operation.** Next, Back, Restart, Text version, Ask are `<button>`s in logical order with visible focus. Elements are selectable from a list of buttons in the text version (the keyboard and screen-reader path); a pointer click on the SVG performs the same action | Auto | Component test with keyboard events only; Playwright keyboard-only journey |
| A11Y-3 | **Announcements.** The step caption and text are in one `aria-live="polite"` region; one announcement per step change. The SVG container has `role="img"` with an accessible name and description from `title` and `alt_text`; its children are `aria-hidden` | Auto | Role and DOM snapshot test |
| A11Y-4 | **Reduced motion.** v1 has no animation; reveal is immediate. Any later transition must be gated by `prefers-reduced-motion: no-preference` | Auto | Test that `figure-view.css` (item 20 of the plan) contains no `transition` or `animation` |
| A11Y-5 | **Not by colour alone.** Emphasis uses stroke weight (at least 2x) and a glyph marker; newly revealed elements carry a text marker "new" in the text version; a legend is in the text version. Contrast at least 4.5:1 for text and 3:1 for graphics in both themes | Manual | Contrast check in light and dark with the classes from `svg-theme.css` **[V\*]**; an automated contrast assertion only if tooling exists **[U]** |
| A11Y-6 | **Screen-reader and audio-only learners.** The full text version is available without the drawing and without audio. In an audio lesson narration reads only the unit text **[V]** (`explainer.py:24-30`), so an **audio-only learner without a screen reader receives no figure information. This is a known gap**, stated in the design's risks | Manual | The audit includes one NVDA or VoiceOver walkthrough and one audio-only walkthrough; the gap is recorded, not hidden |
| A11Y-7 | **Touch, small screens, responsive.** Controls at least 44 x 44 CSS px; the SVG scales by viewBox; below 360 px container width the text version is shown first; SVG tap targets have an enlarged hit area | Auto + Manual | Playwright at 320, 768 and 1280 px; manual touch check |
| A11Y-8 | **Language.** All UI strings, including step phrase frames, exist in `en`, `zh`, `de`, `pl` (required) and `fr`, `uk` (floors) with placeholder parity **[V\*]**. Plan text is lesson-language content, not translated. CJK, long-label and right-to-left rendering use the page font stack and are **[U]** | Auto (`i18n:check`) + Manual (CJK screenshot review) | `npm run i18n:check` |
| A11Y-9 | **Focus.** After Next or Back focus stays on the button; after Restart it stays on Restart; after Ask Little Aven takes focus through its existing behavior and closing it returns focus to the Ask button | Auto | Component test |
| A11Y-10 | **Lint.** New files produce zero a11y lint warnings, because the repository's a11y rules are warn-level only and `--max-warnings 0` is not part of `check:fast` **[V\*]** | Manual (a named command, run before each gate) | `npx eslint --max-warnings 0` on the new files, listed in the verification plan; no change to `package.json` |

**Manual audit severities (before E0; gate for H2).**

* **P0** (blocks E0): a step with no text equivalent; a control not reachable or operable by keyboard; information conveyed only by colour; a keyboard trap; step text unreachable for a screen reader; the figure hides or blocks lesson text or other controls; graphics contrast below 3:1.
* **P1** (listed, with owner): redundant or noisy announcements; minor focus-order issues; low-contrast decorative elements; unusual rendering of long labels.

---

## 3. Cost, quota and latency budgets, and how each is measured

Rungs 1 and 2 as designed (authored plans, browser rendering) add **no model call, no endpoint and no server latency**. The seeding helper writes through `store.add_message` for tests only. The model-related limits below apply to E2 and to any later live planner, so they are fixed now.

| Budget | Limit | Class | Measured by |
| --- | --- | --- | --- |
| Plan size | <= 16 KiB per item including provenance; <= 3 per message | Auto | Validator (SEC-8) |
| Completions per plan | <= 2 (one try, one repair); the repair message is the validator's failure text | Manual (E2 script) | E2 record |
| Output tokens per completion | <= 1,500 | Manual (E2 script) | Receipt `usage` |
| Plan cost relative to the lesson turn | <= 30% of the lesson turn's tokens, **provisional [U]** | Manual | E2 measures plan tokens directly and compares with the lesson reply's recorded usage; the lesson turn's usage `source` is `chat`, so the ledger alone cannot separate them **[V\*]** (`executor.py:233-235`) |
| Plans per lesson message; per session per hour | <= 3; <= 10 | **Later** | Counter in the producer; vacuous in Rungs 1 and 2 |
| Concurrency | One plan in flight per user; no parallel specialist calls | Manual (E2 is sequential) / Later | E2 script; producer lock |
| Wall-clock deadline per plan | <= 45 s; provider retries default to 8 retries, base 5 s, cap 120 s, ignoring `Retry-After`, which can run minutes **[V\*]** (`config/settings.py:19-24`, `provider_core/base.py:428-439`) | Manual (E2) | `asyncio.wait_for` in the E2 script; whether `complete_with_config_receipt` accepts a retry override is **[U]** |
| 429 handling | A 429 is a failed attempt: record, no loop; one repair at most | Manual | E2 record; Azure TPM and RPM are not stated anywhere readable **[V\*]**; owner supplies them (O7) |
| Added latency to lesson text or narration | 0 s | Auto | Test that the lesson turn timeline and narration inputs are identical with the flag on and off |
| Client: time to step 1 | <= 200 ms p95 after the unit is visible, **excluding** chunk fetch, measured on a production build; chunk fetch reported separately on desktop and throttled "Fast 3G" | Manual | `dt:figure` timing marks; Playwright trace. **[U]** provisional |
| Client: step render | <= 50 ms p95 for a maximum-size plan on a mid-range laptop | Manual | Performance mark in a component test. **[U]** provisional |
| `/chat` route budget | `npm run perf:check` passes before and after. The script reports whole KB (so a "2 KB delta" is not measurable) and probably does not count a `next/dynamic` chunk (**[U]**, confirm with one build). Report the lazy chunk's gzip size and first-open latency separately; any `perf:check` failure blocks, and raising a budget is an owner decision | Auto (`perf:check`) + Manual (lazy chunk) | `perf:check`, `build:perf`, trace |
| Static versus lazy code | Static: the mount stub, the preference hook, the dynamic-import wrapper. Lazy: validator, calculators, layout, text, `FigureView`. The text generator is lazy, so a chunk failure shows no figure text | Auto | Bundle analysis in the build output |
| Server-side rendering, Manim, media generation | None | n/a | Design property; free-tier doc defers Manim and media **[V\*]** |

**What measurement can and cannot say.** E2 is five prompts; every limit is a decision rule on observed values, not an estimate of a rate (zero failures in five bounds the true failure rate under 45%). The ledger records `source`, `session_id` and `turn_id`; an E2 scratch call sets `source="lesson_figure"` through `TurnUsage` so the cost is separable **[P]** (`services/llm/metrics.py:19-26` **[V\*]**).

---

## 4. Observability specification

**Server logs.** In Rungs 1 and 2 the server runs no figure code path except flag exposure and the **test-support seeding helper**, which logs one line per attached record. Logger `deeptutor.lesson.figures`, `key=value` lines in the existing `lesson.*` style **[V\*]** (`explorations.py:62-68`):

`lesson.figure event=<attached|rejected|inert> reason=<code> session=<id> message=<id> unit=<id> figure=<id> producer=<authored|model> vocab=fig1`

When a live producer exists the line adds `turn`, `prompt_version`, `retries`, `latency_ms`, `tokens_in`, `tokens_out`. No lesson text, labels or captions are logged. A validator rejection returned to a model as failure text is also logged then, because `success=False` tool results are not logged today **[V\*]**.

**Reason codes (closed list):** `schema_invalid`, `forbidden_field`, `limit_exceeded`, `charset_invalid`, `digit_rule`, `unknown_template`, `unknown_preset`, `unknown_vocab`, `duplicate_id`, `dangling_ref`, `step_ref_invalid`, `unit_not_found`, `unit_hash_mismatch`, `verify_failed` (structural or text-number disagreement), `flag_off`, `chunk_load_failed`, `render_error`. **Live-planner only:** `timeout`, `provider_error`. Removed in revision 2: `calc_failed`, `source_revision_mismatch`, `message_identity_mismatch`, `store_unsupported` (PocketBase already fails closed because `grounded_exploration_anchors` is false there **[V\*]**, `sessions.py:66,107`).

**Browser events.** `FigureView` dispatches `CustomEvent("dt:figure", { detail })` on `window`. Types: `figure_bound`, `figure_inert{reason}`, `figure_shown{ms_since_unit_visible}`, `step_changed{from,to,source:"next|back|restart|restore"}`, `element_selected{figure,step,element}`, `ask_clicked`, `text_version_opened`, `chunk_load_failed`, `render_error`, `preference_changed{value}`. The product never sends these over the network. The study launcher listens and writes local JSONL (E0). There is no product analytics layer today **[V\*]**. **Scope guard:** no server-side consumer of these events may be added.

**Correlation fields on every event:** `session_id`, `message_id`, `unit_id`, `unit_hash` (first 8 hex), `figure_id`, `plan_hash` (first 8 hex of sha256 of the plan). When the explanation experience is enabled the event also carries the coordinator snapshot's `epoch` and `jobId`, read-only, with the active intent and attempt where the snapshot exposes them **[V\*]** (`web/context/ExplanationContext.tsx:29-32`). A live producer adds `turn_id`.

**Usage attribution:** `TurnUsage.source = "lesson_figure"` for any model call **[P]**.

**Frontend loading failures:** the dynamic-import rejection and the boundary catch raise `chunk_load_failed` and `render_error`.

**Kill switch.** Server: `lesson_experience.figures=false` (the flag is read per call from settings; the env override applies at process start **[V\*]**). Learner: display preference `off`. Either makes the web ignore stored records without changing transcripts. A mid-session flag change takes effect when the web next reads capabilities **[U]**.

**Retention.** Server logs follow the repository's existing retention, which was not found **[U]**. Study JSONL: owner-set, default 90 days, deleted on request, stored apart from the participant key. No content text in any log.

---

## 5. Failure-mode table

| # | Trigger | Learner sees | System action | Detected by | Recovery |
| --- | --- | --- | --- | --- | --- |
| F1 | Plan fails schema or semantic validation at read | Lesson text only, no figure and no figure text | Inert; no model call | `figure_inert{schema_invalid ...}` | Fix the authored fixture |
| F2 | `unit_hash` mismatch (message regenerated, `lu1` bumped) or `unit_id` not found | Lesson text only | Inert | `unit_hash_mismatch`, `unit_not_found` | New plan for the new unit |
| F3 | Unknown `vocab_version` (older client reads newer record) | Lesson text only | Inert | `unknown_vocab` | Upgrade client |
| F4 | Structural or text-number disagreement at read | Lesson text only | Inert; **H1** stops the experiment if numbers disagree with code | `verify_failed` | Fix calculator or fixture |
| F5 | Lazy chunk fails to load | Lesson text and a short note; **no figure text** (the generator is in the chunk) | Boundary catch | `chunk_load_failed` | Reload; counted |
| F6 | Component throws | The unit's text and controls remain; other units unaffected | Figure-level boundary (the `LessonUnits` boundary would blank the whole message **[V\*]**) | `render_error` | Fix; kill switch |
| F7 | Flag off, or preference `off` | Nothing figure-related | Ignored | none | none |
| F8 | `sessionStorage` unavailable | Pointer starts at step 1 | try/catch | none | none |
| F9 | PocketBase store | Nothing (explorations and units already fail closed there) | Existing gates **[V\*]** | none | Use SQLite |
| F10 | Learner opens Little Aven mid-figure | Figure keeps its step | No coordinator write from the figure | E4-3 | none |
| F11 | Ask: `selected_text` not in the stored unit | Existing error "Selected text was not found in the authoritative source message" **[V\*]** | The builder always takes `selected_text` from the unit's stored text | E5-2 | Fix the builder |
| F12 | Ask while the anchor's thread is streaming | Ask disabled with an inline note; no send is dropped | Matches the existing drop-with-error behaviour **[V]** | E5-2 | Wait |
| F13 | A producer exceeds the deadline or the provider returns 429 repeatedly | No figure; lesson unaffected | No figure attached | `timeout`, `provider_error` (live planner only) | Retry later by explicit action |
| F14 | Learner reaches the last step before the clip ends in an audio lesson | Figure complete; narration continues | Unit completion follows the receipt rule **[V\*]** | E0 log | Evidence for R2-b or R2-c |
| F15 | Reload during a lesson | Pointer restored from `sessionStorage`, else step 1; units restore as `uncertain` and resume at unit 0 **[V\*]** (`web/hooks/useQuietFoundation.ts:176-177`; `explanation.ts:360-366,375`) | The figure does not read coordinator progress to decide its step | E4-10 | Existing gap, not made worse |
| F16 | Two tabs | Each tab has its own pointer | None | none | **Accepted limit** |
| F17 | Message branched or copied | New row without figures | Records are not copied | Test | Reseed if needed |
| F18 | Very large or hostile metadata (including via `import_session`) | No validation or render cost beyond the length guard | Length guard before schema validation | SEC-8 test | none |
| F19 | A live-streamed lesson (nothing wrote the record before DONE) | No figure until history reload | None | CUJ 1 | **Accepted limit** |

## 6. Rollback table

| Situation | Action | Result | Verified by |
| --- | --- | --- | --- |
| Figures misbehave in use | Set `lesson_experience.figures=false` (or `DEEPTUTOR_LESSON_FIGURES=0` and restart) | The web ignores `lesson_figures`; transcripts, Continue, Little Aven, narration unchanged | E4-8; a test that narration inputs and units are identical with the flag on and off |
| One learner dislikes figures | Preference `off` | No figures for that browser | Test |
| Code revert after records exist | Revert the commit | Older web adapters read named keys and ignore the extra key **[V]** (`ChatStateAdapter.tsx:2108-2110`); a test confirms this | Test |
| Bad authored record | Delete or replace the `lesson_figures` key by reseeding | Falls back to text | Manual |
| Vocabulary change | Bump `vocab_version`; old records inert until reseeded | No silent misrender | Fixture |
| Contracts regenerated incorrectly | `npm run contracts:check` fails | Blocked before merge | CI |
| Stale flag documentation | Fix `runtime_settings.py:1548` and `spec/backend/services/config.md:240` in the same change | Owners are not misled | Review |
| Explainer release decision changes | Figures neither depend on nor start audio; the flag requires `figures`, `reader` and (for Ask) `explorations` only | No coupling to the release gate | E4-9 |

**Flag documentation and the Explainer's release state.** Code defaults all seven existing `lesson_experience` flags to true **[V]** (`runtime_settings.py:44-52`); the new `figures` flag defaults to false. Documents disagree: the docstring at `:1548` **[V]**, `spec/backend/services/config.md:240` and `:23` **[V\*]**, `spec/egm/design_draft.md:700,904,923,942,1370-1372` **[V\*]**, `spec/egm/conversational_explainer_i8_results.md:4-5` **[V\*]**. The design treats **code as authority** and does not treat enabled flags as release qualification: I8 is incomplete and release is held **[V\*]** (`i8_results.md:3-6`).
