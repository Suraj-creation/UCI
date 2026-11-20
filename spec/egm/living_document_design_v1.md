# Living Document Experience: design v1

- Author: Fable 5.2 (architect/reviewer); implementation delegated to Sonnet/Opus agents
- Date: 2026-11-18
- Status: Phase 1 in implementation on branch `document_renderer`; later phases proposed, not approved
- Baseline commit: `3768f9e4`
- Evidence labels: V verified in source by a mapping agent, S from spec docs, P proposed

## Overview

The owner's brief asks for original documents to become active participants in a conversation: the agent opens the real source, navigates to the exact passage, emphasises it, and explains from it, in every interaction mode, with continuity across sessions.

Most of the document engine already exists as Immersive Reading (V): `deeptutor/reading/` (original bytes, per-page text, outline, author-tagged annotations, position, bookmarks), eight reading tools including quote-verified `reader_goto` and `reader_annotate`, the `reader_action` tool-result bridge, and a pdf.js viewer (`web/components/reading/PdfDocumentView.tsx`) with text layer, selection and annotation overlays. It is reachable only inside the Reading workspace. Plain `/chat` shows PDFs in an undrivable `<iframe>`.

This design extends that stack rather than building a second viewer.

## Problem

1. Chat attachments and KB files are not reading materials, so reading tools never mount in normal chat.
2. `/chat` has no drivable document surface and no presentation states (peek, focused, workspace).
3. The action vocabulary is `goto | annotate | switch_tab`: no emphasis kind, zoom, presentation control, region/figure pointing or passage linking.
4. `goto` is transient: reloading a conversation shows nothing of what the agent pointed at.
5. No speech-timed cues exist; narration fires once per unit clip and narration turns are tool-less.
6. Continuity is "last position", not a record of the learning journey.

## Goals and phases

| Phase | Outcome | Status |
| --- | --- | --- |
| 1 | In normal chat, a PDF attachment becomes a reading material; the agent can open it, navigate to a verified passage, choose emphasis/zoom/presentation; the document appears as an inline peek, a focused panel or a wide workspace over one shared document session; the user keeps manual control; peeks replay from history | implementing |
| 2 | Region and figure pointing with server-side geometry, table/equation focus, linking two passages, side-by-side comparison of two materials, KB documents as materials | text geometry and evidence anchors implemented (see Grounding milestone); the rest proposed |
| 3 | Step-by-step, Quiet and Interactive: ordered cue lists tied to lesson units and narration clips; interruption cancels stale cues through the existing intent-epoch mechanism | proposed; blocked on the unmet voice gates recorded in `conversational_explainer_i8_results.md` |
| 4 | Journey memory: per-material record of passages explained, open questions, where the session ended; "continue where we stopped" | proposed |
| 5 | EPUB (viewer exists), DOCX, PPTX, scans, web documents through the same action contract | proposed |

## Non-goals (Phase 1)

- No coordinates from the model. The model supplies locator, verbatim quote and intent; code resolves geometry (existing rule in `concepts_brief_teaching_environment.md` §3).
- No new stream event type. UI intent stays in `tool_result` metadata (the closed `STREAM_EVENT_TYPES` set is unchanged).
- No change to lesson checkpoints, narration or voice code.
- No edits to the underlying file. All marks are overlays; agent marks carry `author="assistant"`.

## Technical plan (Phase 1)

### TP1. Attachment to material binding (backend)

- One service function ingests a chat attachment into `ReadingStore` (content-hash id, idempotent) and returns its manifest. It enforces the same session/user scope as the attachment route.
- `POST /api/reading/materials/from-attachment` with `{session_id, attachment_id}` exposes it to the browser (user-initiated open).
- Turn preparation: when a turn has no explicit `reading_material_id` and the session has PDF attachments, the most recent one is ingested and bound, so `ReadingCapability.is_active` is true and the reading tools mount in normal chat. Binding stays server-side (`augment_kwargs`); the model never names a material.
- Failure to ingest never fails the turn. The turn proceeds without reading tools.

### TP2. Action contract (shared; additive)

`tool_result` metadata, nested under `tool_metadata` as today:

```
reader_action: "goto" | "annotate" | "switch_tab" | "present"
material_id:   string
locator:       int            (goto, annotate)
quote:         string         (optional on goto)
verified:      bool           (goto: quote found on that locator)
emphasis:      "highlight" | "underline" | "outline"     default "highlight"
zoom:          "fit_width" | "fit_page" | "passage"      optional
presentation:  "peek" | "focused" | "workspace" | "minimized" | "closed"   optional
material:      { title, filename, kind, unit_count }     so chat can open a document it has not loaded
annotation:    existing saved-annotation object (annotate)
```

- `reader_goto` gains optional `emphasis`, `zoom`, `presentation`. Unknown values are rejected by the tool, not passed through.
- New tool `reader_present(state)` changes presentation without navigating (minimise, close, expand).
- Existing consumers ignore unknown keys, so the Reading workspace keeps working.
- The tool's text result tells the model what actually happened (`verified` true/false), so it cannot truthfully claim a highlight that did not land.

### TP3. Prompt guidance (backend)

A chat-context system block: open the document only when the original source materially helps or the user asks; default to `peek`; use `focused` for multi-paragraph or figure work; minimise when the topic moves on; never say something was highlighted unless the tool result reports `verified`; separate what the author states from the agent's interpretation.

### TP4. Document stage in `/chat` (web)

- One document session (material, locator, zoom, presentation, follow-agent flag) shared by all three presentations, so switching size never reloads the file or loses position.
- Peek: an inline card at the tool result's place in the assistant message, showing the page region around the verified quote with the emphasis applied, plus page label and an expand control.
- Focused: a `document` tab in `SessionViewerPanel`, hosting the existing reader (annotations, selection, user highlights) for the material.
- Workspace: the same tab at wide width with chat alongside; full-screen sheet on mobile.
- Zoom added to `PdfDocumentView` (`fit_width`, `fit_page`, `passage`, plus user zoom controls).
- Manual control: once the user scrolls or zooms, agent `goto`s stop moving the viewport and a "Follow" control restores guided navigation.
- Replay: on history load, peeks are re-derived from the stored `tool_result` events and render statically; nothing moves or opens on its own.
- All viewer code is lazy-loaded; `/chat` raw-JS budget (1,020 KB) must still pass `npm run perf:check`.
- If the viewer fails to load, the peek degrades to page label plus quote text and the conversation is unaffected.

## Alternatives considered

- A new viewer component for chat: rejected; duplicates verified quote anchoring, annotations and selection.
- Generalising `PdfDocumentView` to take a raw attachment URL: rejected; loses verification, annotations and position, which are keyed by material.
- A new `document_action` stream event type: rejected; needs a wire-contract change for no gain over tool-result metadata.

## Non-functional requirements

- Kill switch: one runtime flag disables attachment binding and the chat document stage.
- i18n: every new UI string in all six locales (`npm run i18n:check`).
- Accessibility: keyboard-operable controls, text equivalent in the peek (page label and quote), no colour-only meaning, 44 px touch targets.
- Security: no `dangerouslySetInnerHTML`, no iframe for the driven viewer, payload validated on read.

## Verification plan (Phase 1)

- Backend: pytest for ingest idempotency and scope, turn binding, `reader_goto` parameter validation, `reader_present`; `python scripts/check_architecture.py`; `ruff check`.
- Web: node tests for the extended `readerActionFrom`; vitest for the document session reducer and peek replay; `npm run typecheck`, `architecture:check`, `i18n:check`, `contracts:check`, build, `perf:check`.
- Live: one browser run with a real PDF attachment: ask about a passage, observe the peek with the correct highlighted sentence, expand to focused, scroll manually, reload and see the peek replayed.
- Contracts updated in the same change: `spec/backend` reading capability and API contracts, `spec/web` chat and reading component contracts.

## Live verification (2026-11-18, local production build, Azure OpenAI)

Test: 3-page generated PDF attached in normal chat; prompt "Show me where the attached textbook defines episodic memory, and explain it."

| Check | Result |
| --- | --- |
| Attachment ingested as a reading material on the first turn | observed |
| Clicking the PDF chip opens the original in the side-panel reader (page count, zoom controls, expand) | observed |
| `gpt-4o`: agent calls `reader_goto` (locator 2, `verified: true`, `presentation: "focused"`); panel opens on page 2 with the definition sentence highlighted; inline peek shows the same highlighted region | observed |
| Reload: peek re-derived from the stored `tool_result`, static, document not auto-opened | observed |
| `gpt-4.1-mini`: agent answered in prose and did not call `reader_goto` in two of two "show/point" turns, before and after the firmer prompt | observed. The first reading of this, "model adherence", was wrong: see `living_document_tool_invocation_findings.md`. The bound PDF was also an attached source, so the explore_context pre-pass injected a finished answer plus "do not reopen the file" instructions after the user's request on every turn; the `read_source` call seen in the browser was that pre-pass, not the answer loop |
| Workspace width, `passage` zoom, underline/outline emphasis, Follow after manual scroll, `reader_present`, mobile sheet | not exercised live |

Defects found by the first live run and fixed: `reader_annotate` results produced no peek; just-sent attachments had no client-side id, so the document-view action never rendered; prompt did not require `reader_goto` for "show me" requests.

## Reliability milestone (2026-11-19)

Evidence and tables: `living_document_tool_invocation_findings.md`. Next-phase design: `living_document_phase2_grounding_proposal.md`.

- Cause of the browser failures: with the web client's tool toggles (29 tools) and a phrasing without "attached", `gpt-4.1-mini` called `workspace_search` (10 of 18 runs); the attached PDF is a binary workspace file, so it returned nothing and the answer said the passage did not exist. The browser and SDK paths send the same request apart from the toggles.
- Changes: chat context is now "material bound, not reader mode, no reading workspace" (regenerated turns no longer take the reader-mode path); the playbook names the document and excludes workspace search; a `post_loop` hook runs a harness follow-through (`deeptutor/capabilities/reading/followthrough.py`): two forced single-function calls (intent from the user message only, then page and quote), quote verified before anything is shown, the real reader tool executed with `origin: "followthrough"`; an opt-in provider-request trace (`DEEPTUTOR_PROVIDER_TRACE_DIR`); the eval harness gained a WebSocket transport and repeats.
- Measured over WebSocket with browser toggles, first follow-through version: explicit requests `gpt-4.1-mini` 42/42, `gpt-4o` 25/26; controls `gpt-4.1-mini` 3/12 (follow-through over-triggered), `gpt-4o` 8/8. After splitting the decision into two calls: decision call alone 42/42 explicit and 15/15 controls on both models; end to end only 8 turns on `gpt-4.1-mini` (7 correct, 1 answer contradicting the document). The full matrix has not been rerun on the final code.
- Live browser, `gpt-4.1-mini`, one chat, final code: show definition (peek, page 2, verified), point to sentence (page 3, verified), underline (saved, verified), general question (no document tools), content question (answered with page citations, nothing opened). All five by the model itself; the follow-through did not fire in this run.
- Open: the answer can contradict the document after a `workspace_search` detour (about 1 in 60); a model's own wrong-page action is not corrected; agent-saved annotations store no rects or selectors, so repaint after reload is unverified; the show request above produced two peeks (an introductory sentence on page 1, then the definition).

## Grounding milestone (2026-11-20)

Record, evidence and limits: `living_document_grounding_milestone.md`.

- Text evidence is now one server-resolved anchor: a character range in the unit's text, the document's own words, a match level (`exact` or `normalised`, numbers never altered), the occurrence count, and for PDFs the rectangles to draw. `verify_quote` returns it; `reader_goto` and `reader_annotate` carry it as `grounding` and `anchor`. The reader and the peek draw those rectangles and no longer search for the quote themselves. Agent marks are saved with rectangles and W3C selectors and repaint after reload.
- Non-goal "no coordinates from the model" holds: the model still supplies locator and quote; code resolves the range and the geometry.
- Evidence before explanation: on an explicit document request the loop's first finish without a verified passage is withdrawn once (`finish_instruction`, advisory), so the answer is written after the evidence. The post-loop follow-through remains as the safety net.
- Chat: one peek per passage per message, framed at a legible size with a grounding line; the answer stays visible around a peek live and after reload; the passage, not only its page, is brought into view in the reader.
- Measured: 1,821 of 1,821 model-style quotes from 250 real PDF pages verify with geometry (previous verifier 1,218) and 1,004 of 1,004 number mutations are rejected (previous 604). Live on `gpt-4.1-mini` over the browser path: explicit 14/14 verified on the right page by the model (12/14 on the intended passage), controls 8/8, three redirects, no follow-through needed, 30 chat turns in total.
- Still open from the list above: a wrong passage chosen by the model itself is not corrected (seen here as a section heading shown in place of the defining sentence); the `workspace_search` detour still occurs (3 of 12 explicit runs) and leaves a self-corrected interim denial in one saved answer. Closed: agent marks repaint after reload; the same passage no longer yields two peeks. Two different passages in one turn still yield two.

## Open questions (owner)

0. Chat model: agent-driven navigation needed `gpt-4o`; `gpt-4.1-mini` (the repo's recorded test model) did not drive the document.

1. Flag default: this draft ships the flag on, so the feature is visible locally; the repo convention is default-off.
2. Multiple PDF attachments in one session: Phase 1 binds the most recent; earlier ones stay reachable by user-initiated open.
3. Whether Phase 3 may start before the recorded voice gates pass.
