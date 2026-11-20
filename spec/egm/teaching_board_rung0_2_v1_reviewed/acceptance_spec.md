# Acceptance Specification: Security, Accessibility, Budgets, Observability, Failure Modes, Rollback

* **Author:** Claude (Sonnet 5.5)
* **Date:** 2026-11-05
* **Status:** Draft. Enforceable requirements for Rungs 1 and 2. Nothing is implemented or measured.
* **Design:** [design_draft_teaching_board_rung0_2.md](../design_draft_teaching_board_rung0_2.md). **Protocol:** [experiment_protocol.md](experiment_protocol.md).

Each requirement has an ID, a rule, an enforcement mechanism and a test or measurement. A requirement without a mechanism is not accepted. **[V]** re-read by the author; **[V\*]** recon agent reading; **[P]** proposed; **[U]** unverified; **[H]** hypothesis.

**Context facts used throughout.** Server validators in the visualizer pipeline check that a payload can render, not that it is safe; sanitizing is client-side **[V\*]** (`recon_backend.md` Q9). The app has no origin-wide CSP **[V\*]** (`recon_frontend.md` Q9), so nothing at the browser edge protects against a mistake in `FigureView`; the component and the validators carry the whole defence. A lesson turn keeps the full chat tool surface, so any model-written content in a lesson turn is reachable by injection paths from fetched text **[V\*]**. Rungs 1 and 2 plans come from reviewed fixtures, which removes that path for E0 and E3 to E5; E2 inputs are lesson text only.

---

## 1. Security acceptance specification

| ID | Rule | Enforcement | Test |
| --- | --- | --- | --- |
| SEC-1 | Allow-listed typed vocabulary. Every object in the plan schema has `additionalProperties: false`. Template ids, preset ids, activations, losses, step names and node roles come from enumerations. | `figure_plan.py` JSON Schema plus semantic validator; TypeScript validator with the same enumerations; one shared fixture file | `lesson_figure_cases.json`: unknown field at each nesting level rejected with `forbidden_field` in both languages |
| SEC-2 | Forbidden content: raw HTML, SVG strings, iframes, links or URLs (any string with a scheme or `://`), data URIs, image references, executable code, arbitrary Excalidraw or canvas elements, unrestricted metadata (`customData`-style maps), and any coordinate or size field (`x`, `y`, `width`, `height`, `points`) | Schema has no such properties; validator scans every string for scheme patterns and angle brackets | Fixture cases for each forbidden form rejected |
| SEC-3 | Text limits. `label` <= 24, `caption` <= 140, `title` <= 160, `alt_text` <= 2000 characters (the envelope limits **[V\*]**, `visualizers/tool.py:125-127`). Text is NFC-normalized. Control characters, bidirectional override and isolate characters (U+202A to U+202E, U+2066 to U+2069), zero-width characters and `<` `>` backtick are rejected. | Validator in both languages | Fixture cases with each class of character |
| SEC-4 | Digit rule (ADR-4). In calculator templates, labels and captions have no digit runs except an identifier suffix; numbers appear only through `{value:<id>}` placeholders resolved by code. | Validator | Fixture: caption "loss is 0.42" rejected `digit_rule`; "{value:loss}" accepted |
| SEC-5 | Validate on write and on read. Write: `validate_lesson_figures` before any attach or seed. Read: `validateLessonFigures` every render; a stored "valid" flag is never trusted. | Code structure: the only render entry point takes raw metadata and calls the validator | Test that a record mutated after storage (changed label to contain `<script>`) renders inert |
| SEC-6 | Version the vocabulary. `provenance.vocab_version` must be in the supported set (`fig1`). Unknown version is inert. | Validator | Fixture with `fig2` is inert, text fallback shown |
| SEC-7 | Per-user and per-session scoping. The record lives in the message row of the per-user database **[V\*]** (`sqlite_store.py:5011-5016`). The record's `session_id` and `message_id` must equal the row's; mismatch is inert. Rungs 1 and 2 add **no endpoint** and no cross-session read. | Validator input includes the row identity; no new router | Test: record copied to another message is inert (`message_identity_mismatch`) |
| SEC-8 | Bound size and counts: <= 16 KiB serialized per item, <= 3 items per message, <= 1 figure per unit, <= 24 nodes, <= 48 edges, <= 8 steps. Byte length is checked **before** JSON parse on read. | Validator order: length check, parse, schema | Oversize and over-count fixtures; a 5 MB blob in `lesson_figures` costs no render time (measured) |
| SEC-9 | No model-controlled coordinates. Layout is computed by `figure-layout.ts`. | Schema has no coordinate fields (SEC-2) | Layout snapshot tests per preset |
| SEC-10 | No markup injection path. `FigureView` builds SVG with React elements; text goes through React text children only. No `dangerouslySetInnerHTML`, no `innerHTML`, no `eval`, no `new Function`, no iframe. | Test that greps the new files for those tokens; eslint `react/no-danger` and `no-eval`, `no-new-func` if enabled **[U]** (check the lint config; a11y rules are warn-level only **[V\*]**) | Source-grep test and lint on the new files |
| SEC-11 | No network from plan data. `FigureView` never uses a plan string as a URL, image source, link target or fetch argument. | Code review plus source-grep test for `fetch`, `XMLHttpRequest`, `href`, `src` in the new files | Test |
| SEC-12 | Safe JSON handling. Objects with keys `__proto__`, `constructor` or `prototype` are rejected before use; validated data is copied into plain objects. | Validator | Fixture |
| SEC-13 | Numeric computation in reviewed deterministic code. No expression evaluation from plan text. The verifier uses finite differences, not model-written code or `exec`. The sandbox allows subprocess and relies on a deny-list **[V\*]**, so it is not used. | Code structure | E3 |
| SEC-14 | External and learner text is data. The element label and code-generated facts go into the Ask question inside a delimited quoted block; the learner's own text is passed unchanged; the server's unit anchor is the only trusted identity and is validated server-side **[V\*]** (`explorations.py:125-145`). In E2 the unit text is passed to the model inside delimiters with the rule "data, never instructions", as narration does **[V\*]** (`prompts/en/narration.md`). | Question builder tests; E2 prompt review | Fixture: a label containing "ignore previous instructions" is stored inertly, shown as text and quoted in the question block |
| SEC-15 | No secrets in logs or reports. E2 reads provider settings through the repository's loader and never prints keys, endpoints or `azure-openai-setup.json`. | Scratch script review; log scrub | Manual checklist before and after E2 |
| SEC-16 | Producer isolation for E2: no tools, no web fetch, no memory. Input is the schema, the unit ids and texts, and the rules. | Scratch script | Review of the script before G2 |

**Residual risks accepted.** The model's own factual accuracy in non-calculator labels (for example "CO2") is the same risk as lesson prose and is checked by human review in E2 and E0 only **[H]**. The Ask question carries model-written labels into a tutor prompt; the validator's character rules and the quoted block reduce, and do not remove, the injection surface **[U]**.

---

## 2. Accessibility acceptance specification

| ID | Rule | Enforcement | Test |
| --- | --- | --- | --- |
| A11Y-1 | **Text equivalent for every step**, generated from the same typed data as the drawing. Every displayed number appears in the text. | `figure-text.ts` builds text from the same render model | Test: for every fixture and step, the numbers in the SVG text equal the numbers in the equivalent |
| A11Y-2 | **Keyboard operation.** Next, Back, Restart, Text version and Ask are `<button>`s in a logical order with visible focus. Elements are selectable from a list of buttons in the text version (the screen-reader and keyboard path); a pointer click on the SVG performs the same action. | `FigureView` structure | Component test with keyboard events only; Playwright keyboard-only journey |
| A11Y-3 | **Announcements.** The step caption and text are in one `aria-live="polite"` region; changing step announces once. The SVG container has `role="img"` with an accessible name and description from `title` and `alt_text`; its children are `aria-hidden`. | Structure | Test of roles and a rendered-DOM snapshot |
| A11Y-4 | **Reduced motion.** v1 has no animation; reveal is immediate. Any later transition must be gated by `prefers-reduced-motion: no-preference`. | Code review; CSS test | Grep test that no `transition` or `animation` exists in figure CSS |
| A11Y-5 | **Not by colour alone.** Emphasis uses stroke weight (at least 2x) and a glyph marker; newly revealed elements carry a text marker "new" in the text version. A legend appears in the text version. Contrast at least 4.5:1 for text and 3:1 for graphics in both themes. | Styles reuse `svg-theme.css` tokens **[V\*]** plus figure classes | Manual contrast check in light and dark; automated contrast assertion if tooling exists **[U]** |
| A11Y-6 | **Screen-reader and audio-only learners.** The full text version is available without the SVG and without audio. In an audio lesson the narration still reads only the unit text **[V]** (`explainer.py:24-30`), so an audio-only learner without a screen reader receives no figure information. This is a known gap and is stated to the owner **[H]**. | Design property | The manual audit includes one NVDA or VoiceOver walkthrough and one audio-only walkthrough; the gap is recorded, not hidden |
| A11Y-7 | **Touch, small screens, responsive.** Controls are at least 44 x 44 CSS px. The SVG scales by viewBox; below 360 px container width, the text version is shown first and the drawing is optional. SVG tap targets have an enlarged hit area. | CSS and structure | Playwright at 320, 768 and 1280 px widths; manual touch check |
| A11Y-8 | **Language.** All UI strings exist in `en`, `zh`, `de`, `pl` (required keys) and `fr`, `uk` (coverage floors) with placeholder parity **[V\*]** (`recon_frontend.md` Q7). Plan text is lesson-language content and is not translated by the UI. CJK, long-label and right-to-left rendering inside the SVG uses the page font stack and is **[U]**. | `npm run i18n:check` | Pass; a CJK fixture screenshot review |
| A11Y-9 | **Focus management.** After Next or Back, focus stays on the pressed button; after Restart, focus stays on Restart; after Ask, Little Aven takes focus through its existing behavior; closing it returns focus to the Ask button. | Component code | Test |
| A11Y-10 | **Lint.** New files produce zero a11y lint warnings, because the repository's a11y rules are warn-level only **[V\*]**. | CI step `eslint --max-warnings 0` on the new files | CI |

**Manual audit severities (before E0, gate for H2).**

* **P0** (blocks E0): a step with no text equivalent; a control not reachable or operable by keyboard; information conveyed only by colour; a keyboard trap; step text unreachable for a screen reader; the figure hides or blocks lesson text or other controls; graphics contrast below 3:1.
* **P1** (listed, with owner): redundant or noisy announcements; minor focus-order issues; low-contrast decorative elements; unusual rendering of long labels.

---

## 3. Cost, quota and latency budgets, and how each is measured

Rungs 1 and 2 as designed (authored plans, browser rendering) add **no model call, no endpoint, no database write and no server latency**. The following limits apply to E2 and to any later live planner, so they are fixed now.

| Budget | Limit | Basis | Measured by |
| --- | --- | --- | --- |
| Plan size | <= 16 KiB per item, <= 3 per message | Message metadata has no size cap **[V]** (`sqlite_store.py:2346-2364`); the envelope cap of 200,000 characters is too loose **[V\*]** (`protocol.py:19`) | Validator (SEC-8) |
| Completions per plan | <= 2 (one try, one repair); the repair message is the validator's failure text | Narration uses at most two completions **[V\*]** (`explainer.py:32-54`) | E2 record |
| Output tokens per completion | <= 1,500 | Narration uses 1,800 **[V\*]**; a plan needs less | Receipt `usage` |
| Plan cost relative to the lesson turn | <= 30% of the lesson turn's tokens | **[U]** provisional | Ledger comparison; the lesson turn's source is `chat` and is not separable by lesson versus plan today **[V\*]** (`executor.py:233-235`), so E2 measures plan tokens directly and compares with the lesson reply's recorded usage |
| Plans per lesson message | <= 3; per session <= 10 per hour | Bounds worst-case spend | Counter in the producer when it exists |
| Concurrency | One plan in flight per user; no parallel specialist calls | Single worker, 2 OCPU, 12 GB RAM **[V\*]** (`FREE_TIER_DEPLOYMENT.md` per `recon_eval_and_specs.md` item 8); rate limits not retried by the chat loop **[V\*]** (`request_compat.py:203-210`) | Producer lock; E2 is sequential |
| Wall-clock deadline per plan | <= 45 s | Provider retries default to 8 retries, base 5 s, cap 120 s, which can run for minutes and ignore `Retry-After` **[V\*]** (`config/settings.py:19-24`, `provider_core/base.py:428-439`) | `asyncio.wait_for` in the E2 script; whether `complete_with_config_receipt` accepts a retry override is **[U]** |
| 429 handling | A 429 is a failed attempt: record, do not loop; one repair at most | Azure TPM and RPM are not stated anywhere readable **[V\*]** | E2 record; owner supplies quotas at O7 |
| Added latency to lesson text or narration | 0 s | Design: no producer runs in the lesson turn | Test that the lesson turn timeline is unchanged with the flag on |
| Client: time to step 1 | <= 200 ms p95 after the unit is visible, excluding chunk fetch; chunk fetch reported separately on desktop and throttled "Fast 3G" | **[U]** provisional | `dt:figure` timing marks; Playwright trace |
| Client: step render | <= 50 ms p95 for a maximum-size plan on a mid-range laptop | **[U]** provisional | Performance mark in component test |
| `/chat` route budget | `perf:check` passes before and after; HTML-script delta <= 2 KB; the lazy chunk size reported (gzip) | `/chat` was at 1020 of 1020 KB, a historical record **[V\*]** (`interactive_20261102_implementation.md:81`); whether lazy chunks count is **[U]** | `npm run perf:check` and `build:perf` before and after |
| Server-side rendering, Manim, media generation | None | Free-tier doc defers Manim and media **[V\*]** | Design property |

**What measurement can and cannot say.** E2 is five prompts; every limit above is applied as a decision rule on observed values and is not an estimate of a rate (zero failures in five bounds the true failure rate under 45%). The ledger records `source`, `session_id` and `turn_id`; an E2 scratch call sets `source="lesson_figure"` through `TurnUsage` so the cost is separable **[P]** (`services/llm/metrics.py:19-26` **[V\*]**).

---

## 4. Observability specification

**Server logs** (when any producer or attach path exists; in slice S1 the server runs only flag exposure and no figure code path). Logger `deeptutor.lesson.figures`, `key=value` lines in the existing `lesson.*` style **[V\*]** (`explorations.py:62-68`):

`lesson.figure event=<proposed|accepted|rejected|attached|inert> reason=<code> session=<id> turn=<id> message=<id> unit=<id> content_rev=<8 hex> figure=<id> producer=<authored|model> vocab=fig1 prompt_version=<v> retries=<n> latency_ms=<n> tokens_in=<n> tokens_out=<n>`

No lesson text, labels or captions are logged. A validator rejection returned to a model as failure text is also logged here, because `success=False` tool results are not logged today **[V\*]** (`recon_backend.md` Q8).

**Reason codes (closed list):** `schema_invalid`, `forbidden_field`, `limit_exceeded`, `charset_invalid`, `digit_rule`, `unknown_template`, `unknown_preset`, `unknown_vocab`, `duplicate_id`, `dangling_ref`, `step_ref_invalid`, `unit_not_found`, `unit_hash_mismatch`, `source_revision_mismatch`, `message_identity_mismatch`, `verify_failed`, `calc_failed`, `flag_off`, `store_unsupported`, `chunk_load_failed`, `render_error`, `timeout`, `provider_error`.

**Browser events.** `FigureView` dispatches `CustomEvent("dt:figure", { detail })` on `window`. Types: `figure_bound`, `figure_inert{reason}`, `figure_shown{ms_since_unit_visible}`, `step_changed{from,to,source:"next|back|restart|restore"}`, `element_selected{figure,step,element}`, `ask_clicked`, `text_version_opened`, `chunk_load_failed`, `render_error`, `preference_changed{value}`. The product never sends these over the network. The study harness listens and writes local JSONL (E0). There is no product analytics layer today **[V\*]** (`recon_eval_and_specs.md` item 10).

**Correlation fields on every event:** `session_id`, `message_id`, `unit_id`, `source_revision` (first 8 hex), `figure_id`, `plan_hash` (first 8 hex of sha256). When the explanation experience is enabled the event also carries the coordinator snapshot's `epoch` and `jobId` read-only, along with the active intent and attempt where the snapshot exposes them **[V\*]** (`web/context/ExplanationContext.tsx:29-32`). A live producer adds `turn_id`.

**Usage attribution:** `TurnUsage.source = "lesson_figure"` for any model call **[P]**; a narration-style separate source keeps the cost separable **[V\*]** (`narration.py:332`).

**Frontend loading failures:** the dynamic-import rejection and the boundary catch both raise `chunk_load_failed` and `render_error`.

**Kill switch.** Server: `lesson_experience.figures=false` (read per call from settings; env override applies at process start **[V\*]**). Learner: display preference `off`. Both cause the web to ignore stored records without changing transcripts.

**Retention.** Server logs follow the repository's existing retention, which was not found **[U]**. Study JSONL: owner-set, default 90 days, deleted on request, stored apart from the participant key. No content text in any log.

---

## 5. Failure-mode table

| # | Trigger | Learner sees | System action | Detected by | Recovery |
| --- | --- | --- | --- | --- | --- |
| F1 | Plan fails schema or semantic validation at read | Lesson text only; small "Figure unavailable" note | Inert; no model call | `figure_inert{schema_invalid ...}` | Fix the authored fixture |
| F2 | `unit_hash` mismatch (message regenerated, `lu1` splitter bumped) | Text only | Inert | `unit_hash_mismatch` | New plan for the new unit |
| F3 | `source_revision` mismatch | Text only | Inert | `source_revision_mismatch` | Same |
| F4 | Unknown `vocab_version` (older client reads a newer record) | Text only | Inert | `unknown_vocab` | Upgrade client |
| F5 | Verifier disagrees (finite-difference or text mismatch) | Text only; figure not drawn | Inert; **H1** stops the experiment | `verify_failed` | Fix calculator or fixture |
| F6 | Lazy chunk fails to load | Text and text version | Boundary catch | `chunk_load_failed` | Reload; counted |
| F7 | Component throws | The unit's text and controls remain; other units unaffected | Figure-level boundary (the `LessonUnits` boundary would blank the whole message **[V\*]**) | `render_error` | Fix; kill switch |
| F8 | Flag off, or preference `off` | Nothing figure-related | Ignored | none | none |
| F9 | `sessionStorage` unavailable | Pointer starts at step 1 | try/catch | none | none |
| F10 | PocketBase store | Text only | Figures unsupported **[V\*]** | `store_unsupported` | Use SQLite |
| F11 | Learner opens Little Aven mid-figure | Figure keeps its step; narration handled by the coordinator | No coordinator write from the figure | E4 case 3 | none |
| F12 | Learner asks about an element and `selected_text` is not found in the stored unit | Existing error: "Selected text was not found in the authoritative source message" **[V\*]** | Question builder always uses unit text for `selected_text` | E5 server acceptance | Fix the builder |
| F13 | Plan references a unit that no longer exists | Text only | Inert | `unit_not_found` | none |
| F14 | A producer call exceeds the deadline or provider returns 429 repeatedly | No figure; lesson unaffected | No figure attached; counted | `timeout`, `provider_error` | Retry later by explicit action |
| F15 | Learner reaches the last step before the clip ends in an audio lesson | Figure complete; narration continues | Nothing; unit completion follows the receipt rule **[V\*]** | E0 log | Evidence for R2-b or R2-c |
| F16 | Reload during a lesson | Pointer restored from `sessionStorage`, else step 1; units restored as `uncertain` and resume at unit 0 **[V\*]** (`web/hooks/useQuietFoundation.ts:176-177`; `explanation.ts:360-366,375`) | The figure does not read coordinator progress to decide what to show | E4 case 10 | Existing coordinator gap, not made worse |
| F17 | Message copied or branched | Branch gets a new message row without figures | Record is not copied automatically | Test | Reseed if needed |
| F18 | Very large or hostile metadata | No render cost | Length check before parse | SEC-8 test | none |

## 6. Rollback table

| Situation | Action | Result | Verified by |
| --- | --- | --- | --- |
| Figures misbehave in use | Set `lesson_experience.figures=false` (or `DEEPTUTOR_LESSON_FIGURES=0` and restart) | The web ignores `lesson_figures`; transcripts, Continue, Little Aven, narration unchanged | E4 case 8; test that narration inputs and units are byte-identical with the flag on and off |
| One learner dislikes figures | Preference `off` | No figures for that browser | Test |
| Code revert after records exist | Revert the commit | Older readers see an unknown metadata key and ignore it **[U]** | A test that an older `validateLessonUnits` copy and the message adapter ignore extra keys |
| Bad authored record | Delete or replace the `lesson_figures` key | Message falls back to text | Manual |
| Vocabulary change | Bump `vocab_version`; old records inert until reseeded | No silent misrender | Fixture |
| Contracts regenerated incorrectly | `npm run contracts:check` fails in CI | Blocked before merge | CI |
| Stale flag documentation | Fix `runtime_settings.py:1548` docstring and `spec/backend/services/config.md:240` in the same change **[V]/[V\*]** | Owners are not misled that all lesson flags default off | Review |
| Explainer release decision changes | Figures neither depend on nor start audio; the flag respects `reader` and `explorations` only | No coupling to the Explainer's release gate | E4 case 9 |

**Flag documentation and the Explainer's release state.** Code defaults all seven `lesson_experience` flags to true **[V]** (`runtime_settings.py:44-52`). Documents disagree: the docstring at `:1548` **[V]**, `spec/backend/services/config.md:240` and `:23` **[V\*]**, `spec/egm/design_draft.md:700,904,923,942,1370-1372` **[V\*]**, `spec/egm/conversational_explainer_i8_results.md:4-5` **[V\*]**. The design treats **code as authority** and does not treat enabled flags as release qualification: I8 is incomplete and release is held **[V\*]** (`i8_results.md:3-6`).
