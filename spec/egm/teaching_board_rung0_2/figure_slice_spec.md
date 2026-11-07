# Static figure slice: implementation-oriented specification (`fig1`, `process_flow_v1`)

Everything below is implemented in this change; the code is the source of truth and this file says where to look. Nothing here is speculative. Stepper, Ask and numeric templates are in [rung2_backlog.md](rung2_backlog.md).

**Glossary.** *Unit*: an instructional unit of one stored assistant message (`metadata.lesson_units`, contract `lu1`), id `{ordinal}-{hash[:8]}`. *Figure record*: one element of `metadata.lesson_figures`. *Accepted*: passed `validate_lesson_figures` / `validateLessonFigures`. *Grounded*: every node label occurs in the unit's own text after folding.

## 1. Data

`metadata.lesson_figures` on the assistant message, written only by inserting the whole message (nothing updates metadata after insert, **code**). In this slice only the test-support helper writes it; there is no production writer and no model call.

```json
{ "v": "fig1", "unit_id": "1-1701a74c", "unit_hash": "<64 hex>", "template": "process_flow_v1",
  "title": "How a plant makes food",
  "plan": { "nodes": [ {"id": "n1", "label": "Light energy", "column": 0}, "..." ],
            "edges": [ {"from": "n1", "to": "n3"}, "..." ] } }
```

Exact key sets everywhere (an extra key such as `html`, `svg`, `x`, `y`, `href` is a `bad_shape` or `plan_shape` rejection). There are no coordinates, colours, URLs or numbers in the record.

## 2. Limits and rules

| Item | Rule |
|---|---|
| list | at most 4 records, one per unit; at most 16 KiB of compact JSON (UTF-8 bytes) |
| `title` | 1-60 code points, text rules below |
| node `id` | `^[a-z][a-z0-9_]{0,15}$`, unique |
| node `label` | 1-36 code points, text rules, wraps greedily into at most 2 lines of at most 18 display-width units (East Asian wide and fullwidth code points count 2, listed as explicit ranges in both languages; a longer word, or a third line, is `label_unfit`). The renderer also compresses any line that is still wider than its box, unique after folding |
| node `column` | integer 0-3, columns used are contiguous from 0, at most 3 nodes per column |
| nodes | 2-8 |
| edges | 1-12, `{from, to}`, both ids exist, `to.column = from.column + 1`, no duplicates, every node on at least one edge |
| grounding | every folded label is a substring of the folded text of the bound unit |
| unit binding | `unit_id` exists in the message's units and is not a `next` unit; `unit_hash` equals `unit_hash(unit text)` (full 64-hex); one record per unit |

**Text rules** (title and label): NFC; no `C*` category code point; no separator other than U+0020; no double, leading or trailing space; none of `<>&{}`. **Fold**: NFC, lower case, whitespace runs (the lesson-units whitespace set) to one space, trimmed. **Grounding** (2026-11-07): `*` and backtick are removed from both the unit text and the label before folding, so inline Markdown emphasis such as `**SYN** packet` grounds "SYN packet". It is not a wildcard: "SYN ACK" still does not match "SYN-ACK". Known ceilings: Unicode data may differ between Python 3.12 and the browser for newly assigned code points; `1.0` is a float in Python and an integer in JavaScript, so a `column` written as `1.0` differs.

## 3. Check order (first failure wins; the same in both languages)

List: `not_a_list`, `too_large`, `too_many`. Per record: `bad_shape`, `unknown_contract`, `unknown_template`, `units_unavailable`, `unit_not_found`, `unit_not_allowed`, `unit_hash_mismatch`, `duplicate_unit`, `title_invalid`, then plan: `plan_shape`, `node_count`, `node_id`, `column_range`, `label_invalid`, `label_unfit`, `duplicate_id`, `duplicate_label`, `column_layout`, `edge_count`, `edge_unknown_node`, `edge_not_adjacent`, `edge_duplicate`, `node_unconnected`, `label_not_in_unit`. Optional roles add `role_invalid` (after `label_unfit`) and `role_layout` (after `column_layout`); `sequence_lanes_v1` has its own plan codes (section 8b). Both validators never raise. A rejected record never affects another record.

Where each runs: **Python** (`deeptutor/capabilities/lesson/figures.py`) recomputes units from the message content; it is used by the seed helper and is the reference for the fixture. **TypeScript** (`web/lib/lesson-figures.ts`) checks the stored record against the already validated units of the same message, because the browser must not trust what a store returned. Both are needed: the store accepts arbitrary metadata.

## 4. Layout (`web/lib/figure-layout.ts`)

Integers in SVG user units, origin top-left. Box 152 x 48, `rx` 8; column gap 56; row gap 24; padding 16. Node `x = 16 + column * 208`. Row = order of appearance within the column. `y = 16 + (maxRows - rowsInColumn) * 72 / 2 + row * 72`. Width `= 32 + columns * 152 + (columns - 1) * 56`; height `= 32 + maxRows * 48 + (maxRows - 1) * 24`. An edge runs from the right-middle of the source to the left-middle of the target, so it stays in the 56-unit gap. Text: 13 px, centred, lines 16 apart.

## 5. Text version and accessibility

* The text version is **generated from the same plan**: one sentence per edge, in edge order, `"{{from}} leads to {{to}}"`. It is shown in a `<details>` ("Text version") and is also the SVG `<desc>` (joined with `"; "`), with the title as the SVG name. There is no separate author-written alt text, so text and drawing cannot disagree.
* Structure: `<figure data-selection-ignore>` with a `<figcaption>` (title), a focusable scroll region (`tabindex=0`, labelled by the title) around an `<svg role="img" aria-labelledby aria-describedby>`, then the `<details>`.
* Meaning is carried by labels and arrows, never colour. No animation or transition exists, so reduced motion needs no special case. Wide figures scroll sideways inside the region rather than shrinking text.
* Strings: `"Text version"`, `"{{from}} leads to {{to}}"` in six locales (zh, de, pl, fr, uk are drafts needing native review). The frame is UI language; labels are lesson language.

## 6. Mounting

`ChatWorkspace` reads `figures` from `/api/sessions/capabilities`; `figureSource = lessonReader && figures && explanationCoordinator` (named `figuresEnabled` before Phase 4; see 8a) goes down through `ChatMessageList` (list and row) to `LessonUnits`. `LessonUnits` mounts a lazy `FigureForUnit` inside each concept unit only when the flag is on, the message is settled, its units are authoritative and `lesson_figures` is a non-empty list. `FigureForUnit` (lazy chunk) validates the list once per message (`WeakMap`), logs one reason line for any rejection, and draws the figure bound to its unit through `FigureView`. So a lesson without a figure, or with the flag off, loads none of the figure code. `ChatStateAdapter` copies `metadata.lesson_figures` to the message on history load. The live-turn path does not carry it (nothing writes it live). Little Aven threads do not render figures.

Sites touched: `web/features/chat/ChatStateAdapter.tsx` (type, hydration), `web/features/chat/messages/ChatMessageList.tsx` (message types, `AssistantMessage`, list), `web/features/chat/components/ChatWorkspace.tsx` (flag state, prop, selection guard via `web/lib/figure-selection.ts`), `web/components/chat/home/LessonUnits.tsx` (gate, lazy import, boundary), `web/components/chat/home/FigureForUnit.tsx` and `FigureView.tsx` (lazy), `web/lib/lesson-figures.ts` (validator, lazy), `web/lib/figure-layout.ts` (lazy), `web/lib/session-api.ts`.

**Static cost.** The `/chat` route is at its raw-JS ceiling (baseline 1020 KB of a 1020 KB budget, measured by building a clean HEAD). The slice therefore keeps the validator, layout and drawing in the on-demand chunk; the static additions are the gate, the lazy import, a boundary `log` prop, the selection guard and the prop threading.

## 7. Failure behaviour

See D-D in [rev3_resolution.md](rev3_resolution.md). Server flag off, browser flag off, no record, invalid record, unusable units, streaming, chunk failure, render failure: the unit is exactly the unit it would be without a figure. The figure's own boundary sits inside the unit, so a figure failure does not trip the units boundary (which would fall back to the whole message).

## 8a. Progressive reveal (Phase 4, 2026-11-07)

Owner decisions: steps follow narration only (no learner controls); one step per narrated unit; stopped part-way keeps the current step; richer visuals are a separate later item.

**Data.** An optional `plan.steps`: `[{unit_id, reveal: [node ids], highlight: [node ids]}]`. Plans without it are exactly the static figure above.

**Rules** (both validators, shared fixture; checked after the plan rules, in this order):
* `steps_shape`: a list of exact `{unit_id, reveal, highlight}`, with lists of strings.
* `steps_count`: 2-4 steps.
* `steps_units`: step *k* is the *k*-th concept unit from the figure's own unit; consecutive; never a `next` unit.
* `steps_reveal`: every node revealed exactly once; no step reveals nothing.
* `steps_highlight`: at most 3 highlights, each revealed in that same step.
* `steps_label_not_in_unit`: each node's label occurs in the text of the unit whose step reveals it. This replaces the whole-figure grounding check for stepped plans.

**Bad steps drop only the steps.** If the labels occur in the figure's own unit, the record is accepted as a static figure without `steps` and the log line reads `steps dropped, shown complete: <code>`. Otherwise the record is rejected with that steps code.

**Which step** (`web/lib/figure-steps.ts`, `deriveFigureStep`, pure, read-only):
* Complete figure (no step, no highlight) when:
  * there is no narration source;
  * the coordinator's batch is not this message, as in reading mode, with audio off, on another message or in a new lesson;
  * or the last step unit's clip is `completed`.
* Otherwise, the step is the highest *k* whose unit's progress is `started`, `uncertain` or `completed`, or whose unit is the active target while the phase is `preparing`, `narrating`, `synthesizing`, `ready` or `playing`. It is at least step 1.
* Progress is durable checkpoint state: pausing or stopping keeps the step, revisiting an earlier unit never hides a later step, and a reload restores it.
* Message ids match the coordinator's string ids. The id is read from the enclosing `[data-chat-message-id]`.
* **Unreadable narration state → the complete figure** (2026-11-07 fix, in the lazy chunk). `SteppedFigure` (`FigureForUnit.tsx`) sends its three narration reads through `readNarration`, which turns a thrown error into the "no narration" value and logs `[lesson-figure] narration state unreadable, shown complete` once per source:
  * `getSnapshot` → `null`. React calls it during render, and again on every change; it recovers on the next good read.
  * `subscribe` (called by React in a passive effect) → a no-op unsubscribe, and the figure stays complete, because it cannot follow narration.
  * `deriveFigureStep` over a snapshot of an unexpected shape → `null`.

  `FigureView` is outside the guard, so a genuine drawing error still reaches the figure boundary (`render_failed`). Before the fix, any of these throws hid the figure.

**Where the narration comes from.** `ChatWorkspace` passes its coordinator down as the figure gate prop: `figureSource = lessonReader && figures && explanationCoordinator`, renamed from `figuresEnabled`. Absent or false still means figures are off. The lazy figure does not import the coordinator's React context: doing so stopped webpack from inlining that module in the static chat chunk and cost 184 bytes there (measured), more than the route's headroom.

**Drawing** (`FigureView`):
* Steps 1..*k*'s nodes and the edges between them; absent elements are not in the DOM.
* Step *k*'s highlights: a 3-unit outline plus a "New" label just above the box, never colour alone.
* "Step *k* of *n*" under the caption, in a live region that is `off` while a clip is playing.
* The SVG description and the text version list only what is drawn.
* Positions always come from the complete plan, so nothing moves between steps. No animation.

## 8b. Roles and sequence lanes (Proposals A and B, owner-approved 2026-11-07)

Design: [visual_vocabulary_proposal.md](visual_vocabulary_proposal.md). There are still no icons, colours, coordinates or markup from the model, and nothing is drawn that the renderer does not compute.

**A. Optional node roles (`process_flow_v1`).** A node may carry `"role": "input" | "process" | "output"`. When it is absent, the node is today's box with today's wording, so stored figures need no migration.
* **Rules:**
  * `role_invalid`: any other value, including `null`, another type or another case. It is checked after `label_unfit`.
  * `role_layout`: an input outside column 0, or an output outside the last used column. It is checked after `column_layout`. The rule only checks a role; it never infers one, and the server never changes a role to make a figure pass.
  * A one-column plan cannot be valid (edges join adjacent columns), so contradictory input and output roles in one column are always refused by `edge_not_adjacent`.
* **Drawing** (`nodeOutline` in `figure-layout.ts`; the box, positions and edges are unchanged):
  * input: a notched left edge, 10 deep;
  * process: a rounded box with an inner border inset 4;
  * output: a pointed right edge, 14 deep.
  * The label is centred in the remaining width, and its `data-fit` width drives the line compression.
  * A key under the figure ("Input", "Process", "Output") shows the roles in use.
* **Text version:** a node with a role is named with its role at its first mention, for example "CO₂ (input) leads to Photosynthesis (process)". Shape and words both carry the role, never colour.

**B. `sequence_lanes_v1`.** This is a separate template with its own plan and checks; it is not a variant of the flow plan.

```json
{ "v": "fig1", "unit_id": "...", "unit_hash": "...", "template": "sequence_lanes_v1", "title": "The TCP handshake",
  "plan": { "lanes": [ {"id": "l1", "label": "client"}, {"id": "l2", "label": "server"} ],
            "messages": [ {"id": "m1", "from": "l1", "to": "l2", "label": "SYN"}, "..." ],
            "steps": [ {"unit_id": "...", "reveal": ["m1"], "highlight": ["m1"]}, "..." ] } }
```

| Item | Rule (reason code) |
|---|---|
| plan keys | exactly `lanes`, `messages`, optional `steps` (`plan_shape`; a flow plan under this template, or this plan under `process_flow_v1`, is `plan_shape`) |
| lanes | 2-3 (`lane_count`), keys `{id, label}` (`plan_shape`) |
| lane | id by the node-id rule and unique, label by the label rules, wrapping, unique after folding (`lane_invalid`) |
| messages | 1-8 (`message_count`), keys `{id, from, to, label}` (`plan_shape`); list order is the order of the exchange |
| message id | by the node-id rule, unique, not a lane id (`message_invalid`, the one code added beyond the proposal: steps and Ask need stable message ids, and the existing `node_id`/`duplicate_id` codes name nodes) |
| `from`, `to` | strings naming lanes (`message_unknown_lane`), different (`message_self`) |
| message label | label rules (`label_invalid`), wrap (`label_unfit`); repeated labels are allowed ("query" twice in a lookup) |
| every lane used | a lane that sends and receives nothing is `lane_invalid` |
| grounding | lane labels in the figure's own unit, always (lanes are drawn from the first step on); message labels in the figure's unit, or with steps in the unit of the step that reveals them (`label_not_in_unit`, `steps_label_not_in_unit`) |
| steps | the existing step rules and codes, revealing message ids, and the reveals must follow message order (`steps_reveal`) |

* **Layout** (`layoutLanes`; the complete plan, so reveals move nothing):
  * Lanes sit 208 apart (box plus flow gap), each a 152 × 48 heading box over a dashed lifeline.
  * Each message gets a 60-high row, in message order, with the arrow 44 into the row, from the sender's lifeline to the recipient's (arrowhead at the recipient).
  * The label sits above the arrow, centred, with a background halo where it crosses a middle lifeline. Its fit width is the arrow span less 24.
  * A highlighted message gets a 3-wide arrow, a bold label and a "New" word under the arrow.
* **Text version and accessibility:**
  * The description is "Participants: client and server" (a locale list), then one sentence per revealed message in order: "client sends SYN to server". The participants line opens the `<details>` and the SVG `<desc>`, and the `<ol>` keeps the order.
  * Direction never rests on the arrowhead alone.
* **Ask about this** offers the lanes and the shown messages. A message's question is anchored to the unit of the step that reveals it, and a lane's to the figure's unit.
* **Writer:**
  * The model may add `"template": "sequence_lanes_v1"`; when it is absent, the template is `process_flow_v1`.
  * The server renumbers lanes to `l1..lk` and messages to `m1..mk`; `from`, `to` and the steps follow.
  * The retry hint also lists lane labels that are missing from the figure's unit.
  * The prompt chooses an exchange only when every message has a sender, a recipient and a name in the text. Otherwise it chooses a flow or `{"figure": null}`; it chooses no figure when unsure.

## 8. Rollback

Turn the flag off (`lesson_experience.figures`, or `DEEPTUTOR_LESSON_FIGURES=0`; read per request). Stored records stay in `metadata_json` and are ignored. No message is rewritten and no history is deleted.
