# Richer figure visuals: vocabulary proposal (design only, not built)

Status: **A and B approved by the owner and built, 2026-11-07** (uncommitted); icons stay out. Contract: [figure_slice_spec.md](figure_slice_spec.md) section 8b. Evaluation: [live_figures_evidence.md](live_figures_evidence.md) section 8.

## 1. Why

The only template is `process_flow_v1`: labelled boxes in columns joined by arrows. The live runs ([live_figures_evidence.md](live_figures_evidence.md)) showed two limits:

* **No actors.** The TCP handshake's key fact is who sends each message (client → server → client). A box chain "SYN → SYN-ACK → ACK" loses it, and it repeats the lesson's numbered headings.
* **No roles.** Photosynthesis is drawn correctly only as inputs → process → outputs, but all boxes look alike. A learner cannot see at a glance which box is the process and which are materials.

The owner's value-check comment asked for "more visuals, not just rectangular boxes or arrows".

## 2. What stays fixed

These rules hold for any new vocabulary:

* A **closed vocabulary**. The model fills typed slots; it never draws SVG, picks colours or writes markup.
* Every label is **grounded** in its unit's text by the existing rule; emphasis is ignored.
* Python and TS **validators stay in parity**, with a shared fixture and a reason code per rule.
* **Deterministic layout** computed from the complete figure. Steps reveal; they never move anything.
* Everything is **lazy**, in the existing figure chunk. The static `/chat` route must not grow.
* **Never colour alone**: a role is shown by shape *and* by its text-version wording.

## 3. Proposal A: roles in `process_flow_v1`

Add an optional `role` per node: `input | process | output`. Absent means today's box.

| Role | Shape | Text version wording |
|---|---|---|
| input | box with a notched left edge | "Light energy (input) leads to Photosynthesis" |
| process | rounded box with a double border | "...leads to Photosynthesis (process)" |
| output | box with a pointed right edge | "...leads to Oxygen (output)" |

Rules:
* `role_invalid` if the value is not one of the three.
* `role_layout` if an `input` is not in column 0, or an `output` is not in the last column.

Cost and risk: small. One field, three shapes, two reason codes. Existing figures are unchanged. The writer prompt gains one sentence.

## 4. Proposal B: new template `sequence_lanes_v1`

This is for exchanges between parties: protocols, a request and its response, a dialogue.

* **lanes:** 2–3 actors, each with an `id` and a grounded `label` ("client", "server"). Each actor is drawn as a column heading with a vertical lifeline.
* **messages:** 1–8 ordered items `{from, to, label}` between two different lanes. Each is drawn as a horizontal arrow at its own row, labelled above the arrow. Labels are grounded.
* **steps** (optional): as today. One step per consecutive narrated unit, revealing whole messages.
* **Layout:** lanes are equally spaced; the row height is fixed. An arrow's direction shows the sender, and the text version says it in words ("client sends SYN to server").
* **Reason codes:** `lane_count`, `lane_invalid`, `message_count`, `message_unknown_lane`, `message_self`, `label_not_in_unit`, and the `steps_*` codes, reused.

Cost and risk: medium. It needs a new validator branch in both languages, a new layout and a new drawing component (lazy), fixtures, and a writer prompt that chooses between two templates. The risk is the writer picking the wrong template. Mitigation: "use sequence_lanes_v1 only when the text names who sends what to whom".

## 5. Not proposed

* **An icon set.** It needs a curated, licensed asset list and a mapping from words to icons that the model would choose. Grounding cannot check an icon, so the model would be drawing meaning the text does not state. Revisit after A and B.
* **Free shapes, colours or coordinates from the model.** These break determinism and the closed-vocabulary rule.
* **Excalidraw or a board.** Remains deferred.

## 6. Recommendation and decisions

* **Build A first.** It is the smallest, fixes the photosynthesis case, and needs no new template.
* **Then B,** validated with the same five-prompt live check, plus a protocol lesson such as TCP as its positive case.
* **Decisions for the owner:**
  1. Approve A.
  2. Approve B.
  3. Agree that icons stay out for now.
