# Frontend recon: "figure per lesson unit" (read-only, source is authority)

Checkout: branch `teaching-environment`, HEAD `d29ff1789143e4d689b8fcfa301c5bba44b67a3b` (same commit as `explainer`; no new commits).
`git status --short`: only untracked paths (`azure-openai-setup.json`, `docs-for-user/FREE_TIER_DEPLOYMENT.md`, `spec/egm/concepts_brief_teaching_environment*.md`, `spec/egm/goldfish_raw/teaching_environment*`, `spec/egm/research/teaching-environment/`, `the-inevitable-vision-capabilities/`). No tracked file modified. This file is the only file created by this recon (plus its folder).

Paths are relative to `web/` unless they start with `deeptutor/` or `spec/`. Every `path:line` was re-read in this checkout. Labels: VERIFIED (read the code), PARTIAL, NOT FOUND, CONFLICT. No tests, builds, installs or network were run, so every behavioural statement is a reading of code, not an observation.

---------------------------------------------------------------------------
## Q1. Coordinator (`features/chat/model/explanation*.ts`, `retained-input.ts`)

### 1.1 Target kinds, identity fields (VERIFIED)

| Item | Fact | Cite |
|---|---|---|
| Target kinds | Exactly two: `home_unit` and `exploration_answer`. Common fields `key`, `revision`, `source`. `exploration_answer` adds `answer {sessionId, messageId, turnId}` | `features/chat/model/explanation-types.ts:6-13` |
| Source | `{sessionId, messageId, unitId, revision}` (all strings; `messageId` is `String(numeric id)`) | `explanation-types.ts:5`; built at `hooks/useQuietFoundation.ts:151-155` |
| Home target key | `${sessionId}:${messageId}:${unit.id}`; revision = `unitHash(sliceByCodePoints(rawContent, start, end))` and `source.revision === revision` | `hooks/useQuietFoundation.ts:151-155` |
| Batch | `{sessionId, messageId, turnId, contentRevision (sha256 of rawContent), unitContract:"lu1", displayedUnitIds[]}`; concept units only (kind `next` excluded), max 128 | `explanation-types.ts:14-22`; `hooks/useQuietFoundation.ts:122-124,137,156-157`; `components/chat/home/LessonUnits.tsx:124-126` |
| Experience | `{v:1, id, scope, rootSessionId, mode:"quiet"|"interactive"}`; `id` = intent `experience_id` | `explanation-types.ts:2-4`; `hooks/useQuietFoundation.ts:104,144` |
| Narration identity | `{id, revision, targetRevision, deliveryRole:"full"|"recap"|"clarification", scriptDigest, complete, speechReceipt?, wholeDelivery?}` | `explanation-types.ts:23-32` |
| Retained input | `ExplanationInput {submissionId, localSequence, scope, kind:"new_question"|"ask_user_reply", target, payload}` | `explanation.ts:23-31` |

### 1.2 Fence tokens (VERIFIED)

- Token = `{experienceId, epoch, intentId, targetKey, targetRevision, jobId, attemptId|null}` (`explanation.ts:33-40`). `attemptId` is set only for `PLAY` jobs (`:216-221`).
- Every completion dispatch that carries a `token` is dropped unless `isCurrentExplanationJob` matches all seven fields (`:163-170`, enforced at `:319`).
- The bridge stamps the token itself; ports cannot substitute another (`features/chat/components/ExplanationBridge.tsx:93-97`) and re-check currency before `execute` and at emit (`:89,94,100`). Per-job `AbortController` map aborted by `ABORT_PENDING` (`:63-69,77`).
- Owner fence for non-token events (`STOP_PLAYBACK`/`PAUSE_PLAYBACK`/`ABORT_PENDING`): `isCurrentExplanationOwner` = experience id + epoch (`explanation.ts:171-173`; bridge `:75`).
- Checkpoint fence: `{experienceId, epoch, intentId}` (`explanation-checkpoint.ts:11,28-34`).

### 1.3 Supersession and stale-drop rules (VERIFIED)

| Rule | Cite |
|---|---|
| Any new target/interrupt bumps `epoch`, clears `current`/`pending`, and turns a `started` unit into `uncertain` | `explanation.ts:211-215` (`interrupted`) |
| `beginTarget` = `interrupted` + `STOP_PLAYBACK` + `ABORT_PENDING` + new `PREPARE_TARGET` job | `:202-205,227-236` |
| Whole coordinator is inert unless `enabled` (policy) except checkpoint ack events | `:314-315` |
| `RENDER_READY` accepted only if `pending==="PREPARE_TARGET"` and `validRender` (persisted, displayed, same target, batch `lu1`, batch session = experience root session, unit in batch, <=128 unique ids) | `:440-442`, `validRender :262-273` |
| `NARRATION_READY` needs `pending==="REQUEST_NARRATION"`, `runAuthorized`, `complete`, `narration.targetRevision === target.revision`, same `deliveryRole` | `:443-452` |
| `AUDIO_READY` needs speech receipt matching narration (revision, script digest, target revision) | `:453-460`; `explanation-delivery.ts:14-17` |
| Single latest submission slot in the retained-input ledger: `retain` supersedes the previous latest (`supersedeLatest`), `beginDispatch` only for `latestId === id`, `supersede()` on navigation | `features/chat/model/retained-input.ts:138,188-198,238-241,250-261,337` |
| Explanation `ADMISSION_RESULT` / `ANSWER_READY` must match retained `submissionId` and admitted `turnId` | `explanation.ts:427-439` |
| Display-side stale checks before a batch becomes targets: scope, experience id, intent id, epoch/job unchanged across the async `sha256`, pending-mode identity | `hooks/useQuietFoundation.ts:120-149` |

### 1.4 Progress and "completed" (VERIFIED)

- Progress state per `target.key`: `not_started | started | completed | uncertain`, tagged with `revision` (`explanation-types.ts:43-44`; written by `progress()` `explanation.ts:206-210`). Only `home_unit` targets write progress (`:208`).
- `started`: on `PLAYBACK_STARTED` when role is `full` (`:461-463`). Recap/clarification never change progress (`:463,470`).
- `completed` requires ALL of: role `full`, `coverage==="whole"`, `matchesSpeechReceipt(narration.speechReceipt, narration)`, `isWholeDelivery(event.wholeDelivery)` and `wholeDelivery.attemptId === token.attemptId` (`:464-472`). `isWholeDelivery` = exactly `{attemptId, coverage:"whole", startedFromZero:true, naturalEnd:true, unskipped:true}` (`explanation-delivery.ts:18-23`).
- "Whole" is decided in the audio layer: `started && fromZero(currentTime===0 at creation) && !sought && finite duration > 0 && duration >= minimumDuration && |currentTime-duration|<=1e-6 && played ranges contiguous from 0 to duration` (`lib/speech-playback.ts:63-79`). `minimumDuration = max(0.05, prepared_script_chars/100)` seconds (`hooks/useExplainerPlayback.ts:26`).
- Any stop, error or non-whole end -> `stopped`/`uncertain`, `runAuthorized=false` (`explanation.ts:468-473`).
- Clip identity: `AudioRef` = `narration.id` (`hooks/useQuietFoundation.ts:214`), receipts: `explanation-types.ts:33-39`; `isSpeechReceipt` requires exactly 14 fields (`explanation-delivery.ts:4-13`).

### 1.5 Return-to-position policy (VERIFIED)

- Delivery role chosen in `beginTarget`: `exploration_answer` -> `clarification`; home unit with an entry of same revision and state != `not_started` -> `recap`; else `full` (`explanation.ts:231-232`). Replaying a started/uncertain/completed unit therefore yields recap first.
- After a `recap` ends whole: immediately request the `full` narration for the same unit (`:474-479`).
- After a `clarification` ends whole: `returnHome("...:return")` (`:481`). After a home `full` ends whole and all batch targets are registered: `returnHome("...:next")` (`:482`).
- `returnHome` (`:274-293`): first unit in `batch.displayedUnitIds` order whose progress is not `completed` for the current revision; if all completed -> phase `completed`; if a target is missing -> `paused` + `source_unverified`; if `runAuthorized` false only repositions the target without playing.
- Little Aven open: observer `begin` dispatches `SELECT_TARGET` with a pending `exploration_answer` target when a lesson experience is active (`features/chat/controllers/LittleAvenExplanation.ts:179-181,214-217`). Panel close/tab-close/tab-select -> `navigate(null)` -> `RETURN_HOME` (`SessionViewerPanel.tsx:373-376,1064-1088`; `LittleAvenExplanation.ts:246-250`).
- No separate "full vs clarification vs recap" UI choice exists; the policy above is the only one.

### 1.6 "Continue" gating (VERIFIED)

- Visible when `lessonGeneration && lessonMode && onContinueLesson && !isStreaming && isLastAssistant && msg.lesson.stretch && msg.lesson.next && persisted id` (`features/chat/messages/ChatMessageList.tsx:2486-2495`; rendered `:2626-2631`). `LessonContinue` has a `disabled` prop but the caller does not pass it (`components/chat/home/LessonContinue.tsx:12-20`).
- Click -> `continueLesson` (`features/chat/components/ChatWorkspace.tsx:2363-2386`): if audio experience is active and a batch exists, first `RETURN_HOME` if on an answer target, then `CONTINUE_REQUESTED`; otherwise plain `sendMessage(... lessonContinue)`.
- `CONTINUE_REQUESTED` guard: experience active, target is `home_unit`, `view==="home"`, batch `contentRevision` matches, not already `REQUEST_BATCH`, target belongs to the batch (`explanation.ts:507-516`). There is NO check that units are `completed`: Continue is allowed mid-lesson. Effect `REQUEST_BATCH` retires narration/question work, then `continueBatch` -> `sendMessage("Continue the lesson.", {lessonContinue, learningMode, explanationIntent})` (`hooks/useQuietFoundation.ts:218-227`; `ChatWorkspace.tsx:323-328`).

### 1.7 Where a per-unit step pointer would attach, and every `home_unit` branch (VERIFIED)

Branches/functions that test `kind === "home_unit"` (a new target kind would have to touch each; a pointer that is NOT a new kind touches none):

| Cite | What |
|---|---|
| `explanation-types.ts:10` | type union |
| `explanation.ts:159` | `validTargets` (batch to targets mapping) |
| `explanation.ts:208` | `progress()` writes progress only for home units |
| `explanation.ts:244` | `ready()` filters registered targets |
| `explanation.ts:285` | `returnHome` fallback target |
| `explanation.ts:471,474` | PLAYBACK_ENDED: store whole-delivery narration; recap->full chaining |
| `explanation.ts:508` | CONTINUE_REQUESTED guard |
| `explanation-checkpoint.ts:13,53,115` | checkpoint unit type, parser (`value.kind !== "home_unit"` rejects), builder |
| `features/chat/transport/ExplanationCheckpointClient.ts:149` | writer sanity check |
| `hooks/useQuietFoundation.ts:153,298` | target construction; voice source capture (home -> `homeSelections` map) |
| `features/chat/controllers/LittleAvenExplanation.ts:418` | retire questions before home narration |
| `features/chat/components/QuietLessonPlayer.tsx:32` | "Concept i of N" label |

The ones that test `exploration_answer`: `explanation.ts:147,231,264,435`, `LittleAvenExplanation.ts:16-20,166,197,239-240,261,286-289,409-410`, `ChatWorkspace.tsx:2368`, `QuietLessonPlayer.tsx:34`.

Narrowest attachment (inference from the above, not existing code): a UI-side pointer keyed by `(target.key, target.revision)` and reset whenever `snapshot.epoch`, `snapshot.current?.jobId` or `snapshot.narration?.id` changes, read via `useExplanationSnapshot()` (`context/ExplanationContext.tsx:29-32`). The home unit's `target.key` is already the unit identity (`useQuietFoundation.ts:153`), so no coordinator edit is needed to *read* the unit. Advancing from playback needs a callback the current ports do not expose (see Q4).

### 1.8 State lost on reload, and how reload resumes (VERIFIED)

Persisted: only the checkpoint `{v:1, mode, experience_id, batch|null, return_unit, units[{target, state, narration|null}]}` (`explanation-checkpoint.ts:18-25`), PATCHed with a revision CAS to `/api/sessions/{id}/learning-experience` (`ExplanationCheckpointClient.ts:64-67`), saved by the bridge only when the checkpoint fingerprint changes and not on restore (`ExplanationBridge.tsx:39-56`). The parser is strict: `exact()` field lists reject unknown keys at `explanation-checkpoint.ts:39-41,53,56-58,77`. A step pointer is therefore NOT persisted and NOT persistable without changing this parser (backend schema not checked in this recon).

Lost on reload: `epoch`, `intentId`, `phase`, `current` token, `narration` and audio blobs (`narrations`/`audio` maps in `useQuietFoundation.ts:70-71`), `homeSelections` (`:72,159-167`), retained question ledger (partly recoverable via failed-submission storage `retained-input.ts:163-175,283-335`), `view`, `runAuthorized`.

Resume path: `ChatWorkspace.tsx:324` passes `state.learningExperience`; `useQuietFoundation.ts:247-274` parses and dispatches `RESTORE_CHECKPOINT`; the lesson text must re-render and call `onDisplayed`, which re-verifies batch identity (`:128-131,139-140,174-178`). `RESTORE_CHECKPOINT` (`explanation.ts:344-387`) sets `phase:"paused"`, `runAuthorized:false`, `target = targets[0]` (`:375`). `return_unit` is written and validated (`explanation-checkpoint.ts:99,122`) but never read anywhere in `features/ hooks/ lib/ components/ context/` (grep), so resume starts from unit 0, not from the saved return unit.
Completed units only survive restore if `verification.narrations` independently supplies the current narration (`explanation.ts:360-364`); `onDisplayed` passes `verification: { batch, targets }` with no `narrations` (`useQuietFoundation.ts:176-177`), so restored `completed` units come back as `uncertain` (`explanation.ts:365-366`). Resume = `RESUME` -> `beginTarget(state.target)` -> `recap` role first (`:504-506,231-232`). Finding: reload never restores `completed` today (PARTIAL: derived by reading both files, not run).

---------------------------------------------------------------------------
## Q2. Lesson message rendering and Little Aven

### 2.1 Lesson message render path (VERIFIED)

1. `ChatMessageList` per assistant message: `exploreMessageId` only for persisted positive int ids (`ChatMessageList.tsx:947-948`); `renderLessonUnits` builds `<LessonUnits rawContent content lessonUnits onDisplayed onExplore exploreDisabledReason language events ...>` (`:949-971`).
2. `extractMessageSegments(msg.events, msg.content, {streaming})` produces `MessageSegment` kinds `text | ask_user | mastery_question | trace` only (`components/chat/home/AskUserOptions.tsx:268-290,313`); computed at `ChatMessageList.tsx:983-992`. There is no figure/plan segment kind.
3. Lesson units render only when `lessonReader` is true and the text segment equals the WHOLE message (`block.segment.text === msg.content`, `ChatMessageList.tsx:1243-1247`) or the plain body branch (`:1259-1260`). PARTIAL risk: if tool-call trace interleaves text, text segments no longer equal `msg.content` and units fall back to `AssistantResponse` (inferred from `:1243`, not tested).
4. `LessonUnits` (`components/chat/home/LessonUnits.tsx`): server units from `metadata.lesson_units` are authoritative when settled (`:101-109`); provisional client port while streaming (`:96,110-113`). Each unit is a `<div data-unit-id data-unit-kind data-unit-index tabIndex>` containing `AssistantResponse` and the explore button (`:184-222`). ArrowUp/Down move between units, Enter explores (`:155-167`). A render error falls back to the whole message (`:72-86,230-237`). `onDisplayed(concepts)` runs after settled commit (`:123-128`).
5. Graduation-cap button: `GraduationCap` "Explore this part", `aria-label`, `aria-disabled`, hover/focus reveal (`:207-222`); gated by `streaming`, `exploreDisabledReason`, provisional (`:147-148`). It calls `onExplore(unit, text)` -> `ChatWorkspace.exploreLessonUnit` -> `viewerPanelRef.current.openSelectionTutorTab({selectedText(<=500), parentSessionId, sourceMessageId, sourceMessageText, sourceMessageRole, unitContract:"lu1", unitId, unitHash}, language)` (`ChatWorkspace.tsx:1914-1932`).
6. "Continue" lives below the last stretch (Q1.6). Server unit metadata plumbing: `done.metadata.lesson_units` / stored `message.metadata.lesson_units` -> `msg.lessonUnits` (`features/chat/ChatStateAdapter.tsx:1370-1379,2108-2110,2308-2323`). `lesson_units` is not in the JSON schemas (grep of `contracts/schema/*.json` finds none), so its type is hand-written in `lib/lesson-units.ts:28-40`.

Where a per-unit figure could mount inline: inside the per-unit `<div data-unit-id>` in `LessonUnits.tsx:184-222`, after `AssistantResponse`, keyed by `unit.id`. A figure plan has no existing carrier in `MessageSegment`; the closest existing carrier is message `metadata` (as `lesson_units`) (design lead, unverified for any new field).

### 2.2 Little Aven population (VERIFIED)

- `SessionViewerPanel` is lazy: `components/chat/home/LazySessionViewerPanel.tsx:23` (`dynamic`). Mounted at `ChatWorkspace.tsx:3174-3184` with `ref={viewerPanelRef}`.
- Tab building: `buildSelectionTutorTab` -> `{kind:"selection-tutor", id, label:"Little Aven", context:{questionKey, question{question: selectedText,...}, followupSessionId, language, tutorNesting, tutorSelection{selectedText, parentSessionId, sourceMessageId, sourceMessageText, sourceMessageRole, unitContract/unitId/unitHash only if `grounded`}}}` (`SessionViewerPanel.tsx:630-697`).
- Thread identity `questionKey = selectionTutorKey(selectedText, parentSessionId, sourceMessageId, unitId)`: one thread per (quote, message, unit) (`lib/selection-tutor.ts:53-66`); reopen finds the existing child via `findExplorationForSelection` matching `(source_message_id, quote<=500, unit_id)` (`:94-120`; used `SessionViewerPanel.tsx:719-724,845-849`).
- Open paths: `openTutorTab` (non-awaiting; `:700-760`), `prepareSelectionTutorTab` (awaits the thread lookup and returns `{status, tabId, context}`; `:834-870`), `revealTab`. Open tabs are restored per session from storage when the server still lists the child thread (`:883-927`).
- The learner types in `FollowupChatComposer`; `context.tutorSelection` is turned into `buildSelectionTutorConfig(...)` (`components/quiz/FollowupChatComposer.tsx:118-121`).

### 2.3 Click -> turn request (VERIFIED) and the "no schema change" question

Exact path for a programmatic question about a passage (the floating "learning action" path uses it today):
1. Selection/observer: `controller.getTutorExplanationObserver()?.begin(selection, "floating"|"panel")` (`components/chat/home/SelectionLearningLayer.tsx:254`).
2. `panel.prepareSelectionTutorTab(selection, language)` -> `{tabId, context}` (`:159-161`).
3. Load existing thread (`:166-168`), then `controller.sendMessage({questionKey, sessionId, clientSubmissionId, content, attachments:[], config: buildSelectionTutorConfig(context.tutorSelection ?? selection, action), language})` (`:197-199`; request shape `context/QuizFollowupContext.tsx:610-670`).
4. `sendMessage` moves `config.selection_tutor_context` to the top-level `selection_tutor_context` field of a `start_turn` message (`QuizFollowupContext.tsx:612-633,653-662`).
5. Wire contract: `selection_tutor_context` is `object | null` with `additionalProperties: true` (`contracts/schema/turn-protocol.json:1618-1631`) and `content` is a free string.
6. BUT the server whitelist drops everything else: `_extract_selection_tutor_context` keeps only `selected_text, parent_session_id, source_message_id, source_message_text, source_message_role`, a valid `unit_contract/unit_id/unit_hash` triple and a known `action`; "Invalid values are dropped like any unknown key" (`deeptutor/services/session/_turn_runtime_shared.py:1182-1222`).

Conclusion (VERIFIED for the plumbing, design inference for the format): a question string carrying `{unit id, step, element id/label}` flows through the existing path with no schema change if the step/element identity is carried in `content` (the question text) and/or in `selected_text` (the quote, which keys the thread and is capped at 500 chars), while `unit_id`/`unit_hash` ride in the existing validated triple. A new key such as `figure_step` would be silently dropped server-side. Cost of using `selected_text`=element label: a separate Little Aven thread per distinct label (`selectionTutorKey` hashes the quote). Cost of leaving the unit text as the quote and putting the element in `content`: one thread per unit, which matches how the cap button behaves.

Existing precedent for click-to-ask on a figure (VERIFIED): inline SVG nodes with `data-prompt` dispatch `window` event `dt:visualize-prompt` (`components/visualize/VisualizationViewer.tsx:398-406`), which `ChatWorkspace.tsx:755-760` routes to `handlePrefillComposer` (main composer prefill, not auto-sent, not Little Aven). The HTML/plugin iframes post the same event (`:139-142,210-218`). So "figure click becomes a question" exists, but it targets the main composer and carries no unit/step identity.

In an active audio experience, opening Little Aven interrupts narration (Q1.5): `SELECT_TARGET` -> `interrupted` -> epoch bump.

---------------------------------------------------------------------------
## Q3. Visualization viewer

| Item | Fact | Cite |
|---|---|---|
| Mount/gate | `VisualizationViewer` is `dynamic(..., {ssr:false})` and rendered only when `msg.capability === "visualize"` and a result event exists, via `extractVisualizeResult(resultEvent.metadata)`; precedence after math-animator, before quiz | `features/chat/messages/ChatMessageList.tsx:171-174,832-835,1187-1188`; `lib/visualize-types.ts:143` |
| Not in lessons | Lesson turns are `capability` chat; the gate does not apply to them. `useInlineSegments` excludes visualize messages (`ChatMessageList.tsx:978-982`) | PARTIAL (inferred) |
| Also reused by Books | `FigureBlock` wraps content into a `VisualizeResult` and renders `VisualizationViewer` | `app/(workspace)/learning/books/components/blocks/FigureBlock.tsx:1-8,70-80` |
| Dispatch by renderer | `plugin target:"iframe"` -> `PluginIframeRenderer`; native `svg` -> `SvgRenderer`; `mermaid|mindmap` -> `Mermaid`; `html` -> `HtmlRenderer`; `chartjs` -> `ChartJsRenderer`; `geogebra` -> `Geogebra`; else error text | `VisualizationViewer.tsx:442-492` |
| Web-side "plugin registry" | There is none as a component registry: `lib/visualizers-api.ts` is only an HTTP catalog client (`listVisualizers`, install/enable); rendering is the hard-coded `if` chain above | NOT FOUND (registry) / VERIFIED (catalog) `lib/visualizers-api.ts:1-40` |
| Iframe sandboxing | `HtmlRenderer`: `<iframe sandbox="allow-scripts">` with `srcdoc` (`:118-190`, sandbox at `:187`); new-tab wrapper embeds another `sandbox="allow-scripts"` iframe (`:160`); `PluginIframeRenderer`: `sandbox="allow-scripts"`, `src=entry_url`, `postMessage(..., "*")` on load (`:195-261`); both listen for `message` events filtered by `event.source === iframe.contentWindow` (`:134-136,203-204`) | VERIFIED |
| Typed SVG already inline (no iframe) | `SvgFigure` renders sanitized SVG via `dangerouslySetInnerHTML` (`:368-413`). `sanitizeSvg` (`:274-366`) parses as XML, strips `script, foreignObject, iframe, object, embed, audio, video, handler`, removes `on*`, `javascript:`/non-image `data:` hrefs, `<set|animate attributeName=on*>`, and rescopes ids (`dtsvg<N>-`). Theme classes in `components/visualize/svg-theme.css:1-14` | VERIFIED |
| Lazy loading | `chart.js/auto` via `await import()` inside an effect (`:62`); `MathAnimatorViewer` and `Geogebra` via `next/dynamic` ssr:false (`:17-24`); `mermaid` lib via a memoised `import("mermaid")` (`components/Mermaid.tsx:12,41-46`); markdown path loads `Mermaid` via `dynamic(() => import("@/components/Mermaid"))` (`components/common/RichMarkdownRenderer.tsx:47-50`). Note `VisualizationViewer.tsx:7` imports `Mermaid` component statically (only its heavy `mermaid` dep is lazy) | VERIFIED |
| Mermaid security | `securityLevel:"strict"`, `htmlLabels:false`, `startOnLoad:false`; output injected by `dangerouslySetInnerHTML` (`Mermaid.tsx:52-63,171`); `transpilePackages:["mermaid"]` (`next.config.js:141`) | VERIFIED |
| Chart.js security | No sandbox. Config text is JSON-parsed (with a regex "jsonish" fallback) and passed to `new Chart` (`VisualizationViewer.tsx:29-41,66-90`) | VERIFIED |
| GeoGebra | Loads `https://www.geogebra.org/apps/deployggb.js` into `document.head` | `components/Geogebra.tsx:37,67-75` (VERIFIED) |

Answer: yes, a typed SVG figure renderer can be a plain React component with no iframe and lazy loaded the Mermaid/Chart.js way (`next/dynamic ssr:false` for the component, `await import()` for any heavy dependency). Constraint evidence: the app origin has no CSP (Q9), so an inline renderer must not use `dangerouslySetInnerHTML` of model text; a component that builds SVG elements in JSX from validated numbers/strings avoids needing `sanitizeSvg`. `ChatMessageList`'s existing lazy components show the pattern: `dynamic(() => import(...), { ssr:false })` (`:119-174`).

---------------------------------------------------------------------------
## Q4. Speech playback (VERIFIED)

### 4.1 Events that exist

- `lib/speech-playback.ts` `SpeechCallbacks`: `onStarted()`, `onEnded(coverage:"whole"|"partial")`, `onError(reason?: "autoplay_blocked"|"media_error")`, `onStopped()`, option `minimumDuration` (`:7-11`). None carries `currentTime` or `duration`. `SpeechAudio` exposes `currentTime`, `duration`, `played` internally (`:2-6`) but the `SpeechLease` returned to callers is only `{signal, play(blob), stop(), pause()}` (`:12`).
- No `timeupdate`/progress/word-boundary event exists anywhere in the playback layer. `pause()` exists on the lease (`:56`) but is not wired: `useExplainerPlayback` maps both `stopPlayback` and `pausePlayback` to `lease.stop()` (`hooks/useExplainerPlayback.ts:20-21`), and `onStopped` is not mapped to a coordinator event. So "pause" always discards the clip; resume re-narrates from zero (Q1.5).
- Coordinator completions derived from these: `PLAYBACK_STARTED`, `PLAYBACK_ENDED{coverage, wholeDelivery?}`, `PLAYBACK_FAILED{code}` (`explanation.ts:72-74`; hook `useExplainerPlayback.ts:25-33`).
- One audio owner at a time; teaching holds block "ordinary" TTS and stop it (`speech-playback.ts:26-37`). The hook acquires the hold only while an audio experience is enabled and not exited (`useExplainerPlayback.ts:10-17`).

### 4.2 Clip identity (VERIFIED)

- Clips are per unit, one narration per `(target, deliveryRole)`: request built from `unit_id`, `unit_hash`, `source_message_id`, `source_revision` (contentRevision), `delivery_role` (`useQuietFoundation.ts:168-173`); narration prompt `prompt_version:"narration-v1"`. `narration.id` is the audio ref; receipt `audio_sha256` must match at `PLAY` (`:215-217`).
- `useVoiceAutoplay` (`hooks/useVoiceAutoplay.ts`) is only the ordinary-reply autoplay preference (settings + sessionStorage), unrelated to lesson narration (VERIFIED by reading; no coordinator import).
- Narration text is a separately generated script (`AcceptedNarration {narration, script}`, `ExplanationNarrationClient.ts:14`), not the unit text; no word/sentence timings are returned or verified in `lib/narration-audio.ts` / the client (grep `timestamp|alignment|word` found none). So a step schedule cannot be derived from audio timing in the browser today.

### 4.3 Clip-ended callback and the audio-off case

- A clip-ended point exists only inside the coordinator: `PLAYBACK_ENDED` (`explanation.ts:464-484`) after which `returnHome :next` auto-advances to the next unit. A pointer could advance on observing a change of `snapshot.progress[target.key].state` to `completed` or on `phase` leaving `playing`, both readable via `useExplanationSnapshot`. For an intra-clip step pointer there is no event; whole-clip scheduling would need `onStarted`/`onEnded` only (start = step 1, end = final step) or an extension of `SpeechCallbacks` (new code).
- Learner has audio off: no audio experience (`quiet.active` false) -> `QuietLessonPlayer` is not rendered (`ChatWorkspace.tsx:2747-2756`), the coordinator `enabled` is false so every event except checkpoint acks is ignored (`explanation.ts:314-315`), and the Little Aven observer skips all coordinator dispatches because `active()` is null (`LittleAvenExplanation.ts:49-53,171-182`). Reveal therefore cannot be driven by playback; it must be learner-driven (or static). Audio can also be unavailable in an audio experience (`playback_blocked`, TTS errors): phase `failed`, `runAuthorized=false`, text stays (`QuietLessonPlayer.tsx:39-55`).
- Silent-PCM fixture playback runs at 4x (`tests/e2e/fixtures/explainer-README.md`), so a clip-ended event can be exercised in e2e without real audio (documented, not run).

---------------------------------------------------------------------------
## Q5. Pause / interrupt UX and replay (VERIFIED)

| Situation | What exists | Cite |
|---|---|---|
| Player | Only while an audio experience is active: group `aria-label` "Quiet/Interactive lesson", status text (`Preparing explanation…`, `Preparing audio`, `Playing explanation`, `Capturing question`, `Paused`, `Stopped`, `Completed`, `Audio unavailable`), context text "Concept i of N" or "Little Aven explanation", buttons Pause/Resume/Retry, Stop, Exit (+ "Continue reading" on failure) | `features/chat/components/QuietLessonPlayer.tsx:18-93` |
| Pause button | Dispatches `quiet.stop()` then `PAUSE`; `PAUSE` = `interrupted` + not authorized + `paused` | `ChatWorkspace.tsx:2751`; `explanation.ts:498-503` |
| Resume | `RESUME` -> `beginTarget(state.target)`; refused when `current` job exists, conflict or `source_unverified` | `ChatWorkspace.tsx:2752`; `explanation.ts:504-506` |
| Replay a unit | Only via Resume on the current target (recap first if progress != `not_started`). When the lesson is `completed` the Resume/Pause button is hidden and Stop is disabled; the text says "Choose Continue in the lesson when you are ready" | `QuietLessonPlayer.tsx:54,74-83` |
| Per-unit replay / jump to unit | NOT FOUND: `SELECT_TARGET` for home units is dispatched only for `targets[0]` on display and by Little Aven; no control picks an arbitrary unit | `rg` of `SELECT_TARGET` dispatchers: `useQuietFoundation.ts:180`, `LittleAvenExplanation.ts:181,216,299` |
| Highlight of the current unit in the text | NOT FOUND: `LessonUnits` does not read the coordinator; only the "Concept i of N" label identifies position | `LessonUnits.tsx` (no coordinator import) |
| Little Aven open (audio on) | Interrupts narration; status "Little Aven explanation"/"Preparing…"; the answer is itself narrated as `clarification` | `LittleAvenExplanation.ts:179-181`; `explanation.ts:231` |
| Little Aven close | `closePanel`/`closeTab`/`selectTab` -> `RETURN_HOME`; first non-completed unit; if audio authorized it recaps/plays, otherwise only moves the target | `SessionViewerPanel.tsx:1064-1088`; `explanation.ts:274-293` |
| Question by voice (Interactive) | `VOICE_ONSET` interrupts, phase `capturing` | `explanation.ts:406-413` |
| Mid-clip stop/failure | progress -> `uncertain`; retry replays from zero | `:211-215,468-473` |
| Navigation, mode exit, principal change | `EXIT_MODE` revokes teaching while text stays readable; scope change calls `exit()` | `explanation.ts:309-313`; `useQuietFoundation.ts:275-281` |

---------------------------------------------------------------------------
## Q6. Route budgets (`scripts/route_budgets.mjs`) (VERIFIED, mechanism read, not run)

- What is measured: for each route in `ROUTE_TARGETS`, start a production server (`next start`, random loopback port; `:71-98`), `fetch` the route HTML (`:110-116`), and collect every `<script ... src="....js">` URL whose path starts `/_next/static/` (regex `:102`, filter `:104-105`). Those files are looked up in `.next/` and `fs.statSync().size` (raw uncompressed bytes) is summed (`:144-154`). Reported in KB (`:156-158`).
- Subtraction: framework chunks (`buildManifest.rootMainFiles + polyfillFiles`, `:171-174`) and the "root app shell" (chunks common to every measured route plus `/login`, minus framework, `:183-189`) are removed from each route's set (`:194`). The shell itself is checked separately (`:197-198`).
- Budgets (KB, `:13-30,32`): `/chat` 1020; `/chat/[sessionId]` 1020; `/settings` 840; `/knowledge-bases` 550; `/co-writer` 320; `/co-writer/[docId]` 515; reading session 1160; mastery session 980; `ROOT_SHELL_BUDGET_KB` 390.
- Do lazy chunks count? Only chunks that appear as `<script src>` in the server-returned HTML count. Chunks fetched later by webpack/Next dynamic loading are not read by this script at all (no JS execution, no network recording). Whether Next also emits `<script>`/preload tags for `dynamic(..., {ssr:false})` chunks in the HTML was not tested here: PARTIAL. Evidence in repo that deferral works as a strategy: `InteractiveLessonControls` is `dynamic` (`ChatWorkspace.tsx:267-270`), `SessionViewerPanel` is lazy (`LazySessionViewerPanel.tsx:23`), and `spec/web/features-chat.md:22` states capture code is kept out of Home's route budget.
- Most recent recorded measurement (HISTORICAL, not re-measured): `spec/egm/interactive_20261102_implementation.md:81`: "both chat routes 1020 KB / 1020 KB, root shell 292 KB / 390 KB; budgets unchanged". Earlier: `spec/egm/conversational_explainer_i8_results.md:21` chat 1,003/1,020 KB, reading 1,027/1,160 KB. Headroom for static imports into `/chat` is therefore approximately zero per the last record.
- Command: `npm run perf:check` after `npm run build` (`package.json:20-22`); `npm run check` runs it last.

---------------------------------------------------------------------------
## Q7. Frontend quality gates

### 7.1 Commands (`package.json:5-34`)

| Gate | Command |
|---|---|
| Fast bundle | `npm run check:fast` = `contracts:check && architecture:check && typecheck && test:node && test:unit && lint && i18n:check` (`:19`) |
| Full | `npm run check` = `check:fast && build && perf:check` (`:20`) |
| Contracts | `contracts:generate`, `contracts:check` -> `node ./scripts/generate-contracts.mjs [--check]` (`:17-18`) |
| Architecture | `depcruise --config .dependency-cruiser.cjs app components context contracts features hooks lib shared` (`:27`) |
| Types | `node ./scripts/typecheck.mjs` (`:13`) |
| Node tests | `node ./scripts/run-node-tests.mjs` (compiles `tests/**/*.ts` with `tsc -p tsconfig.node-tests.json`, runs `*.test.js` with `node --test` and alias register; `scripts/run-node-tests.mjs:43-60`) |
| Unit (jsdom) | `vitest run` (`tests/**/*.spec.ts(x)`, `setupFiles tests/setup/rendered.ts`; `vitest.config.mts:11-22`) |
| Lint | `eslint .` |
| i18n | `i18n:parity`, `i18n:audit`, `i18n:audit:strict`, `i18n:check` = parity + audit (`:23-26`) |
| E2E | `test:e2e:critical`, `test:e2e:multi-worker`, `audit`; fixture stack: `node scripts/e2e-fixture-stack.mjs [--explainer]` (header `scripts/e2e-fixture-stack.mjs:8`) |

### 7.2 dependency-cruiser (`.dependency-cruiser.cjs:2-42`) (VERIFIED)

Rules (severity error): `no-circular`; `contracts-are-leaves` (`contracts/` may import only `contracts/` and node_modules); `shared-does-not-depend-up` (`shared/` cannot import app/components/context/features); `feature-domain-does-not-render` (`features/<f>/(model|store|transport)/` cannot import `app|components|context`; only `features/settings/store/SettingsStore.tsx` exempt); `lib-does-not-depend-on-ui` (`lib/` cannot import app/components/context); `no-route-page-imports` (nothing may import `page.ts(x)`).
For a new figure feature: pure validator/layout/reveal logic may live in `features/chat/model/` or `lib/` (must not import React components or context). The React component may live in `features/chat/components/` or `components/` and import both. Note `hooks/` and `features/chat/components/` already import each other (`hooks/useQuietFoundation.ts:6`) and no rule forbids it.

### 7.3 ESLint (`eslint.config.mjs`) (VERIFIED)

- `eslint-config-next` is the base; it includes `jsx-a11y` with these rules at `warn`: `alt-text`, `aria-props`, `aria-proptypes`, `aria-unsupported-elements`, `role-has-required-aria-props`, `role-supports-aria-props` (`node_modules/eslint-config-next/dist/index.js:173-188`). No interaction rules (`click-events-have-key-events`, `no-static-element-interactions`) are enabled, so a clickable `<svg>` element would not be flagged.
- Local rules on `app|components|features`: `i18n/no-literal-ui-text` warn (JSX text and `title|placeholder|alt|aria-label` literals; `eslint/i18n-plugin.mjs`), `no-restricted-imports` error: import `Tooltip` from `@/shared/ui/Tooltip`; use `m as motion` from `framer-motion` (a full `motion` throws inside strict `LazyMotion`) (`eslint.config.mjs:14-38`); `role="tooltip"` and `*IconButton` `title=` warnings (`:39-49`).
- Recorded lint state: "No errors; 52 existing warnings" (`spec/egm/interactive_20261102_implementation.md`, historical).

### 7.4 i18n (VERIFIED)

- `i18n:parity` (`scripts/i18n_parity.mjs`): `locales/en` vs `locales/zh` only: same file set and same flattened keys; exit 1 on mismatch (`:47-82`). Locales on disk: de, en, fr, pl, uk, zh.
- `i18n:audit` (`scripts/i18n_audit.mjs`): collects literal `t("...")` keys from `app components features hooks lib shared` (non-literal arguments are invisible, e.g. `t(SELECTION_ACTION_REQUESTS[...])`); for each locale directory it requires every used key to exist (strict for en, zh, de, pl); `fr` floor 0.65 and `uk` floor 0.75 used-key coverage (`REQUIRED_LOCALES`, `MIN_USED_COVERAGE` `:106-112`; loop adds every directory so `pl` is strict, `:133-145,163-185`); `{{placeholder}}` names must match English in every locale (`:121-131,203-210`); also lists JSX literals (informational). Practical consequence: a new `t()` key needs entries in en, zh, de, pl in `locales/<lang>/app.json` (en is read through `scripts/compact-locale-loader.cjs` in webpack, `next.config.js:187-191`).

### 7.5 Contracts (`scripts/generate-contracts.mjs:15-47`) (VERIFIED)

Generates only two files: `contracts/generated/api.ts` from `contracts/schema/openapi.json` (openapi-typescript) and `contracts/generated/turn-protocol.ts` from `contracts/schema/turn-protocol.json`; `--check` fails on drift (`:75-84`). Free-form payloads (`selection_tutor_context`, message `metadata.lesson_units`) are not typed by it. A frontend-only figure-plan type would not be covered unless the backend schema carries it; the established precedent (`lesson_units`) is a hand-written TS type plus validator (`lib/lesson-units.ts`).

### 7.6 Test layout and a no-model-cost fixture (VERIFIED)

- Pure logic: `tests/*.test.ts` (node:test). React: `tests/*.spec.tsx` (vitest+jsdom). Relevant existing: `tests/explanation-coordinator.test.ts`, `explanation-bridge.spec.tsx`, `explanation-checkpoint-*.spec.ts(x)`, `explainer-quiet-foundation.spec.tsx`, `explainer-quiet-pipeline.spec.tsx`, `quiet-lesson-player.spec.tsx`, `lesson-units-render.spec.tsx`, `lesson-units.test.ts`, `lesson-continue.spec.tsx`, `visualize/VisualizationViewer.spec.tsx` (it already tests the `dt:visualize-prompt` bridge, `:521-529`).
- Playwright projects (`playwright.config.ts:20-71`): `ui-audit`, `lesson-journeys`, `explainer-journeys`, `critical-turns`, `multi-worker-turns-desktop/mobile` (these two use `reducedMotion:"reduce"`), `epub-reader-*`.
- Fixture: `scripts/e2e-fixture-stack.mjs` starts a throwaway `DEEPTUTOR_HOME`, backend with `DEEPTUTOR_TURN_E2E_FIXTURE=1`, Next dev server, then the Playwright project; `--explainer` swaps in `tests/e2e/fixtures/explainer-server.py` with scripted narration completions and silent-PCM TTS (`:71-81,84-99,185-217`).
- Can it drive a lesson turn with a canned *tool result*? NOT FOUND. `deeptutor/testing/turn_fixture.py` streams scripted TEXT only (`tool_calls=None`, `:137,184`), chosen by a `[[e2e:<name>]]` marker (`SCRIPTS` `:58-79`, example `lesson-recursion` renders three units, `tests/e2e/lesson-journeys.audit.ts:118`). A figure plan would have to be (a) embedded in scripted text/metadata the existing server path persists, or (b) a new script registered into `SCRIPTS` (the explainer server already does this: `explainer-server.py` adds `SCRIPTS["explainer-two-concepts"]`). For narration, `explainer-server.py` scripts the typed completion; this is the only fixture seam for a second model call. No-model-cost component tests need none of this: vitest can render the component from a literal plan (precedent: `lesson-units-render.spec.tsx`).

---------------------------------------------------------------------------
## Q8. Accessibility practice present and absent (VERIFIED by grep + reads)

Present:
- Reduced motion: global CSS block shortens all CSS animation/transition to 0.001ms and removes loop animations (`app/globals.css:1332-1347`; further blocks `:374,921,1011,1039,1223`); framer-motion `useReducedMotion` in several chat components (`components/chat/home/ComposerResources.tsx:68`, `SelectedResources.tsx:34`, `ToolbarLabel.tsx:16`); Tailwind `motion-safe`/`motion-reduce` (`QuietLessonPlayer.tsx:64`, `TurnNavigator.tsx:269+`). A JS-driven or SMIL reveal is NOT covered by the CSS block; it needs its own `matchMedia`/`useReducedMotion` check (precedent `app/(workspace)/learning/mastery/[pathId]/page.tsx:612`, `components/space/learning/LevelUpCelebration.tsx:151`).
- Live regions: `QuietLessonPlayer.tsx:70` (`role="status" aria-live="polite" aria-atomic`), `InteractiveVoiceControls.tsx:32,42`, selection answer window `SelectionAnswerWindow.tsx:307`, `SelectionLearningLayer.tsx:451`, alerts for failures in `ChatMessageList.tsx` (`:1925,1973,2421,2551`).
- Roles/labels in lesson UI: player `role="group"` + `aria-label` + `aria-describedby` (`QuietLessonPlayer.tsx:60`); explore button `aria-label`/`aria-disabled` (`LessonUnits.tsx:211-213`); unit `tabIndex` roving + arrow-key navigation (`:155-167,189`); 44px min touch size on player buttons (`QuietLessonPlayer.tsx:56`).
- Quiet mode for screen-reader/audio-only users: the lesson text remains the persistent source; audio is additive and failure keeps text ("This answer remains available as text", "Continue reading"; `QuietLessonPlayer.tsx:49-54,88-92`). There is no screen-reader-specific mode or announcement of the lesson content itself; no explicit statement of SR support in code (spec mentions are design briefs, not code).

Absent:
- Text alternative for Mermaid / Chart.js / GeoGebra / inline SVG outputs: `presentation.alt_text` is parsed (`lib/visualize-types.ts:84,210`) but no component renders it (grep of `components/`, `features/`); `SvgFigure`, `Mermaid`, `ChartJsRenderer` have no `role="img"`, `aria-label`, `<title>`/`<desc>` handling, or table fallback. `Geogebra.tsx:225` has only a `role="alert"` for errors. Only `HtmlRenderer`/plugin iframes get a `title` (`VisualizationViewer.tsx:186,244`).
- No keyboard path for SVG nodes: `onSvgClick` handles pointer clicks on `[data-prompt]` only (`:398-406`).
- No announcement of "step n of m" for any visual reveal exists today.

---------------------------------------------------------------------------
## Q9. Security headers (VERIFIED)

- `web/next.config.js` has no `headers()` function and no CSP string (read in full, 203 lines; grep for `headers` empty). `web/proxy.ts` (109 lines) rewrites `/api/*` and `/ws/*` to the backend, handles auth redirects and returns `NextResponse.next()`; it sets no response security headers. Result: the Next app origin serves no CSP, `X-Frame-Options` or related headers from this repo's web code.
- CSP exists only in backend responses: `deeptutor/api/routers/visualizers.py:18-26` (`_IFRAME_CSP`: `default-src 'self'`, scripts `'self' 'unsafe-inline' 'wasm-unsafe-eval'`, `connect-src 'none'`, `frame-ancestors 'self'`), `deeptutor/api/routers/plugins.py:41-47` (`_FRONTEND_CSP`, `default-src 'none'; script-src 'self'; ...`), `deeptutor/api/routers/workspace.py:362-365` (presented workspace files: `sandbox; default-src 'none'; ...` with `X-Content-Type-Options: nosniff` and a comment that HTML/SVG snapshots must not run on the app origin).
- Earlier claim "no app-origin CSP; CSP only on visualizer iframe / plugin / workspace-file responses": CONFIRMED (these three routers only; grep over `deeptutor/ web/app web/lib web/shared web/components` found no other CSP).
- Consequence: any inline SVG renderer on the app origin has no CSP backstop; defence is the renderer itself (typed, no raw model HTML), cf. `sanitizeSvg` (`VisualizationViewer.tsx:274`).

---------------------------------------------------------------------------
## Q10. Dead dependency check (VERIFIED)

- `cytoscape`: declared in `package.json:39` and locked (`package-lock.json:4849`), but no `import`/`require`/dynamic import of it in `app components context contracts features hooks lib shared tests scripts vendor`. Its only references are bundler alias fixes for mermaid: `next.config.js:179-180,194-197`. Mermaid depends on it transitively (alias comment "Fix for mermaid's cytoscape dependency"). So the direct dependency is unused by app code (PARTIAL for "safe to remove": mermaid's own cytoscape requirement is not analysed here).
- `lib/concept-graph.ts` and `ConceptGraphBlock.tsx` do not import cytoscape.
- `katex`: NOT in `package.json` dependencies. Imported only as CSS: `import "katex/dist/katex.min.css"` in `components/common/RichInlineMarkdown.tsx:3` and `components/common/RichMarkdownRenderer.tsx:8`; JS reaches it through `rehype-katex` (declared `package.json:58`); `package-lock.json:8610` has `node_modules/katex` 0.16.27 as a transitive. A comment in `lib/latex-commands.ts:12` reads `node_modules/katex/dist/katex.mjs` by `node -e` in a doc comment only. So katex is used directly (CSS) but undeclared.
- `@excalidraw` / `tldraw`: NOT FOUND in `package.json`, source or tests (`grep -i "excalidraw|tldraw"` over `app components context features hooks lib shared tests scripts vendor package.json` returned nothing).

---------------------------------------------------------------------------
## Evidence-based answers (Q1-Q5)

### A1. Coordinator: narrowest design the evidence permits

Design: do NOT add a target kind and do NOT touch `explanation.ts`. Keep the step pointer as view state outside the coordinator, keyed by the home unit already identified by `(target.key, target.revision)` (`useQuietFoundation.ts:153`), and reset on `snapshot.epoch` / `current.jobId` / `narration.id` change. Read position and phase from `useExplanationSnapshot()` (`context/ExplanationContext.tsx:29-32`). Use `progress[target.key].state === "completed"` (`explanation.ts:464-472`) only as an *observation* that the final step should be shown, never as a writer of progress. Figure identity for questions = existing `unitId`+`unitHash` (`lib/selection-tutor.ts:22-33`).
What could make it fail:
- Interrupts happen silently (epoch bump on any new target, Little Aven open, voice onset; `explanation.ts:211-215`), so a pointer that is not reset on epoch will show a step that no longer matches audio. `PAUSE` is implemented as stop; resume re-narrates from zero (Q4), so the pointer must restart at step 0 on every new `PLAY`.
- Reload loses it (strict checkpoint `exact()` parser, `explanation-checkpoint.ts:39-41,77`) and, as found, completed units are restored as `uncertain` because `onDisplayed` passes no `narrations` (`useQuietFoundation.ts:176-177`; `explanation.ts:360-366`). A figure that depends on "completed" to render final state will show not-completed after reload.
- `return_unit` is dead (never read); restore starts at unit 0 (`explanation.ts:375`).
- Continue is not gated by completion (`explanation.ts:507-516`); do not assume a figure was finished before the next batch arrives.
- If the lesson message has interleaved tool/trace text segments, `LessonUnits` may not mount at all (`ChatMessageList.tsx:1243`).

### A2. Rendering and Little Aven: narrowest design

Mount: a lazy `next/dynamic` figure component inside the per-unit wrapper in `LessonUnits.tsx` (after `AssistantResponse`, `:198-206`), receiving `unit.id`, the validated plan and an `onAsk` callback. Carrier of the plan: unit-addressed data on message metadata, mirroring `lesson_units` plumbing (`ChatStateAdapter.tsx:2108,2308-2323`) with a hand-written validator like `validateLessonUnits` (not covered by `contracts:check`).
Ask path: element click -> `viewerPanelRef.current.prepareSelectionTutorTab({selectedText: <unit text>, ...unit triple}, lang)` then `controller.sendMessage({..., content: "<question text that names unit, step, element label>", config: buildSelectionTutorConfig(context.tutorSelection)})`, i.e. the `SelectionLearningLayer.run` pattern (`SelectionLearningLayer.tsx:159-199`), or `openSelectionTutorTab` plus a prefilled composer. No schema change if step and element identity live in `content` (and optionally the quote). 
What could make it fail:
- Server whitelist drops unknown keys in `selection_tutor_context` (`_turn_runtime_shared.py:1182-1222`); a `figure_step` key silently vanishes. Do not rely on it.
- If the element label becomes `selectedText`, each label spawns its own thread (`selectionTutorKey` hash, `selection-tutor.ts:53-66`) and anchors cap at 500 chars; if the unit text stays the quote, the model sees only text identity and relies on `content` for the element. Pick one explicitly.
- `grounded` gating: unit triple is only sent when the server reports `grounded_exploration_anchors` (`SessionViewerPanel.tsx:683-691`); otherwise no unit identity reaches the server.
- Active audio experience: opening Little Aven interrupts narration and later recaps (Q1.5); a click is therefore a state-changing action for audio, not a passive inspect.
- `LessonUnits` is a React error boundary around units (`:72-86,230-237`); an exception in a figure would blank the units to the whole-message fallback unless the figure has its own boundary.
- The existing `dt:visualize-prompt` path is a competing precedent that goes to the main composer, not Little Aven (`ChatWorkspace.tsx:755-760`); the design must say which one the figure uses.

### A3. Viewer: narrowest design

A typed SVG figure as a pure React component (elements built in JSX from validated plan values, no `dangerouslySetInnerHTML`, no iframe), loaded with `next/dynamic({ssr:false})` like `VisualizationViewer`/`MathAnimatorViewer` (`ChatMessageList.tsx:171-174`; `VisualizationViewer.tsx:17-24`), mounted by the lesson unit, not by `msg.capability==="visualize"` (that gate is for the visualize capability only, `:832-835`). Reuse `components/visualize/svg-theme.css` classes for light/dark theming (`:1-14`) and the existing `.dt-svg-root` scoping.
What could make it fail:
- The `/chat` route budget is at its recorded ceiling (1020/1020 KB, historical; `route_budgets.mjs:13-14`); a static import (including importing the figure component directly into `LessonUnits.tsx`) risks `perf:check`. Whether dynamic chunks escape the count depends on Next's HTML script emission, which was not measured (PARTIAL).
- No app-origin CSP (Q9): safety rests entirely on the component never rendering model strings as markup.
- `Mermaid` is statically imported by `VisualizationViewer.tsx:7`; copying the viewer file as a pattern would drag in more than the lazy pattern suggests.
- eslint a11y rules in force are warn-level only; no lint will protect keyboard/alt-text.

### A4. Speech: narrowest design

Whole-clip scheduling only: step 0 shown on `PLAYBACK_STARTED` (phase `playing`), final step on `PLAYBACK_ENDED` whole (progress `completed`), with intermediate steps either learner-stepped or timed from `narration`/clip `duration` captured by an additive change to the lease (adding `onProgress`/`duration` to `SpeechCallbacks`, `speech-playback.ts:7-11`). Evidence supports no more than that: callbacks carry no time, there is no `timeupdate` wiring, and narration returns no timings (`ExplanationNarrationClient.ts:14`). With audio off (the Home chat default) the coordinator is disabled (`explanation.ts:314-315`), so steps must be learner-driven with a visible control and a text equivalent per step.
What could make it fail:
- Pause is stop (`useExplainerPlayback.ts:20-21`): the pointer must reset and the figure must render a deterministic state on resume (recap role replays first; `explanation.ts:231-232,474-479`).
- A time-derived schedule drifts: `playbackRate`, seeking (a seek makes the delivery non-whole, `speech-playback.ts:64`), 4x silent fixture, and the narration script differs from the unit text (the figure's steps are not guaranteed to line up with narration content).
- A recap and full clip for the same unit have different scripts and durations.
- Any code that pauses/seeks changes receipts; do not use `lease.pause()` without understanding it is unwired.

### A5. Pause/interrupt: narrowest design

Show the learner's position by reusing existing signals: `QuietLessonPlayer` already tells "Concept i of N", phase text and Pause/Resume/Stop/Exit (`QuietLessonPlayer.tsx:32-38,74-86`). The figure should render from its own state on every mount and have its own visible previous/next/replay-steps controls that work without any audio experience, because no per-unit replay or jump exists (Q5) and completed lessons expose no replay button (`:74`).
What could make it fail:
- After Little Aven close the coordinator returns to the first non-completed unit, not necessarily the unit the learner was looking at (`explanation.ts:274-293`); the figure of another unit may become the "current" one.
- On reload, resume begins at unit 0 (`:375`), with `uncertain` progress, so figure state for a previously completed unit will not be known to be completed.
- With audio off none of this exists, so "interruption" for that learner is just scrolling and clicking; the design must not require coordinator events to function.
