# Web test layout

## Interactive candidate regressions (2026-11-02)

New suites: `interactive-voice-intent.spec.ts`, `interactive-voice-capture.spec.ts`,
`interactive-browser-capture.spec.ts`, `interactive-voice.spec.tsx`,
`interactive-question-routing.spec.ts`, and `interactive-voice-controls.spec.tsx`.
They exercise immutable onset/source/templates, finite PCM/pre-roll/endpoint/WAV,
the actual worklet transport, pending permission/background/device teardown,
repeated/typed supersession, late routing and ambiguous handoff, explicit controls,
accessible status and editable text recovery. Controlled media and HTTP are not
physical voice evidence.

The shared Quiet pipeline now also mounts the real `InteractiveLessonControls` through
real client/ledger/checkpoint/narration/player code with controlled STT, WebSocket,
HTTP and Audio. It verifies immediate local stop before STT, original source,
concise answer, richer speech, completed A/unfinished B return, and no next batch.
It also verifies refused routing followed by explicit Use as text through the
original source. Adapter cases require same-ID admission after a projection
failure and preserve the complete frozen template. Home/composer regressions
cover visible choices, actual mode propagation, no implicit mic, selector/capability
cancellation, unmount during policy, and restoration of ordinary dictation.
Little Aven additionally tests repeated interruption of an admitted streaming I2
question against a strict retirement-UUID fixture. Policy tests include microphone
revocation across epochs and cancelled foreground checks. Existing Quiet,
ordinary recorder/autoplay, source and checkpoint suites remain compatibility
checks. Actual commands/results and unverified gates belong in the dated EGM
implementation report; test presence alone is not a pass.

## Temporary policy recovery and default discovery (2026-11-02)

`explainer-policy.spec.ts` distinguishes definitive denial from deadline/network
failure, keeps Retry explicit, preserves the target, rejects obsolete responses,
and prevents overlapping background polls. `lesson-capabilities.spec.ts` checks
fresh transport errors versus explicit denial and fail-closed cached discovery.
Player tests verify accessible Retry and specific connection/persistence copy.
Supported feature defaults and explicit disable overrides are covered by the
backend runtime-settings and learning-mode tests.

## Quiet lesson player (2026-11-02)

`explainer-speech-failures.spec.ts`, the shared playback tests, bridge tests and
player tests cover safe synthesis-code propagation, browser autoplay denial,
actionable recovery copy and preservation of incomplete concept progress.
Backend route cases reject upstream-secret echo and distinguish credit
exhaustion from rate limiting. Real provider/playback evidence is recorded
separately in `spec/egm/quiet_audio_verification_20261102.md`.

`tests/quiet-lesson-player.spec.tsx` covers mutually exclusive playback actions,
preparation versus playing, failure retry/text recovery, coordinator resume
guards, stop/exit callbacks and completion without implicit batch advance.
These rendered tests do not establish provider synthesis or audible playback.

## Conversational explainer progress tests (I3, 2026-10-31)

`web/tests/explanation-coordinator.test.ts` adds deterministic current-batch
progress/return and checkpoint-model cases to the I1 ownership regressions.
The isolated model run passed **29 tests** after its test-first failures were
resolved. Commands executed from `web/` were:

```powershell
node node_modules/typescript/bin/tsc tests/explanation-coordinator.test.ts --outDir dist/i3-model --module CommonJS --target ES2022 --strict --esModuleInterop --skipLibCheck
node --test dist/i3-model/tests/explanation-coordinator.test.js
```

Coverage includes completed live A/unfinished B; question retention through
close; automatic clarification return; recap followed by full missing teaching;
pause/stop/failure exceptions; missing source recovery; explicit Continue;
bounded checkpoint parsing; pre-batch mode/default exit; paused restoration;
invalid/unknown restoration; stale checkpoint owners; write failure and recovery;
conflicts blocking Resume/new activation; and revision preservation on an
explicit replacement experience in the same root session; and explicit mode
exit revoking local teaching while retaining the default-mode checkpoint.

These are pure-model tests with injected renderer/narration/playback evidence.
They do not establish database CAS, rendered UI integration or real-media
behavior. Root verification reports the separate persistence/client/bridge
checks and final aggregate counts. Persisted completed states deliberately
downgrade to uncertain on reload until I4 supplies durable whole-speech evidence;
matching narration metadata alone is insufficient.

## Overview

Names/layout and runner configuration only. Test implementations were not read or executed, and filenames do not establish behavioral coverage.

### Explanation ownership tests (I1, 2026-10-31)

For the later retirement/retention suite, see
[S-ADMIT/I2](../egm/conversational_explainer_i2_admission_proof.md) and its linked
implementation report. New client files are `retained-input.test.ts`,
`submission-settlement-client.test.ts`, `explainer-followup-admission.spec.tsx`,
`explainer-input.spec.tsx` and `explainer-followup-input.spec.tsx`. They use actual
ledger/controller/composer code with injected transport/storage outcomes rather
than real provider/audio activity. The deterministic runtime-client suite also
adds expected-submission/session/turn and scope-replay fencing.

I2 final verification (2026-10-31): full Node suite **1,433 passed**, targeted
single-worker rendered suite **13 files / 150 passed**, backend proof/compatibility
**63 passed**, and API/schema-export **29 passed**. Type/contract/architecture/
lint/localization checks passed. The full rendered UI sweep, production build
and real media/provider gates were not run; modes remain disabled.

This dated addition describes implementation tests, separate from the historical
test-layout inventory below.

- `tests/explanation-coordinator.test.ts` runs with Node:test. It covers default-off
  behavior; reverse preparation/narration/synthesis/player callbacks; exact source
  and job identity; persisted renderer readiness; newest retained input and
  duplicate admission; view-only handoff; pause/stop/revocation/restore; uncertain
  progress and recap; full versus partial delivery; and explicit Continue only.
- `tests/explanation-bridge.spec.tsx` runs with Vitest/jsdom and the real model and
  provider. Injected fake ports cover synchronous stop/abort, reversed results,
  stale errors, unmount/port replacement, StrictMode, cancellation errors,
  reentrant selection and a typed interruption during simulated playback.
- These tests validate local ownership with fake receipts/media. They do not
  prove durable input retention, backend retirement, strict TTS, physical audio
  cutoff or Interactive Mode microphone/voice behavior. Those gates remain in
  [the implementation design](../egm/conversational_explainer_implementation_design_v1.md).
- Verification: all 15 coordinator tests and 12 bridge tests passed. The full
  Node runner passed 1,390 tests; the final one-worker bridge/Home/selection/
  read-aloud/math regression run passed 34 tests across five files. Broader
  rendered sweeps were interrupted after timeouts under memory pressure and
  are not claimed green. Commands and limits are in the
  [I1 implementation report](../egm/conversational_explainer_i1_implementation.md).

## Key files

- `web/playwright.config.ts`, `web/vitest.config.mts`, `web/tsconfig.node-tests.json`, `web/scripts/run-node-tests.mjs`, `web/scripts/register-node-test-aliases.cjs`, `web/package.json` (implementation ownership: [tooling](tooling.md)).

The BFS test-layout listing contains 397 files:

### `web/tests`

- `web/tests/account-role.test.ts`.
- `web/tests/admin-user-batches.test.ts`.
- `web/tests/admin-user-presets.test.ts`.
- `web/tests/admin-users-filter.test.ts`.
- `web/tests/annotation-layer-tooltip.spec.tsx`.
- `web/tests/api-auth-redirect.test.ts`.
- `web/tests/api-client.test.ts`.
- `web/tests/app-shell-code-block-hydration.spec.tsx`.
- `web/tests/app-shell-language-adoption.spec.tsx`.
- `web/tests/app-shell-language-bootstrap.test.ts`.
- `web/tests/app-shell-storage-code-block.test.ts`.
- `web/tests/app-update.test.ts`.
- `web/tests/appearance-settings-page.test.ts`.
- `web/tests/architecture-contracts.test.ts`.
- `web/tests/archived-chats-settings.spec.tsx`.
- `web/tests/ask-user-card-form.spec.tsx`.
- `web/tests/ask-user-resume-cursor.spec.tsx`.
- `web/tests/ask-user-segments.test.ts`.
- `web/tests/ask-user-state.test.ts`.
- `web/tests/ask-user-streaming-card.spec.tsx`.
- `web/tests/ask-user-terminal-turn.spec.tsx`.
- `web/tests/attachment-processing-status.spec.tsx`.
- `web/tests/auth-enabled.test.ts`.
- `web/tests/auth-return-url.test.ts`.
- `web/tests/auth-status-singleflight.spec.ts`.
- `web/tests/avatar.test.ts`.
- `web/tests/backend-runtime-config.test.ts`.
- `web/tests/book-activity.test.ts`.
- `web/tests/book-api-transport.test.ts`.
- `web/tests/book-deep-link-loading.spec.tsx`.
- `web/tests/book-deep-link-shell.spec.tsx`.
- `web/tests/book-library-error.spec.tsx`.
- `web/tests/book-page-chat.test.ts`.
- `web/tests/book-reader-navigation.test.ts`.
- `web/tests/book-reader-sequential-contract.test.ts`.
- `web/tests/book-ws-operation.test.ts`.
- `web/tests/brand-icons.test.ts`.
- `web/tests/build-wrapper.test.ts`.
- `web/tests/capability-access.test.ts`.
- `web/tests/capability-catalog.test.ts`.
- `web/tests/card-submission-acknowledgement.spec.tsx`.
- `web/tests/chat-autoscroll-layout.spec.tsx`.
- `web/tests/chat-branch-navigator.spec.tsx`.
- `web/tests/chat-composer-empty-kb.spec.tsx`.
- `web/tests/chat-document-peek-answer-visible.spec.tsx`.
- `web/tests/chat-document-peek-card.spec.tsx`.
- `web/tests/chat-document-peek-region.spec.tsx`.
- `web/tests/chat-document-peek-draw-state.spec.tsx`.
- `web/tests/chat-document-peeks.spec.ts`.
- `web/tests/chat-document-session.spec.ts`.
- `web/tests/chat-failed-submission-recovery.spec.tsx`.
- `web/tests/chat-history-search.spec.tsx`.
- `web/tests/chat-idle-recovery.test.ts`.
- `web/tests/chat-import-chatgpt.spec.ts`.
- `web/tests/chat-import-codex.spec.ts`.
- `web/tests/chat-launch-intent.test.ts`.
- `web/tests/chat-markdown-note.test.ts`.
- `web/tests/chat-outline.test.ts`.
- `web/tests/chat-provider-topology.test.ts`.
- `web/tests/chat-read-aloud-playback.spec.tsx`.
- `web/tests/chat-reply-language.spec.tsx`.
- `web/tests/chat-resend-decision.test.ts`.
- `web/tests/chat-resend-failed-turn.test.ts`.
- `web/tests/chat-route-controller.test.ts`.
- `web/tests/chat-streaming-status.spec.tsx`.
- `web/tests/chat-submission-clock.spec.tsx`.
- `web/tests/chat-unsent-message-actions.spec.tsx`.
- `web/tests/chat-workspace-binding.spec.tsx`.
- `web/tests/cli-apps-api.test.ts`.
- `web/tests/clipboard.test.ts`.
- `web/tests/co-writer-editor-state.test.ts`.
- `web/tests/co-writer-lazy-notebook.spec.tsx`.
- `web/tests/co-writer-model-selection.spec.tsx`.
- `web/tests/code-block-themes.test.ts`.
- `web/tests/codebuddy-auth-settings-contract.test.ts`.
- `web/tests/codex-oauth-client.test.ts`.
- `web/tests/codex-oauth-settings-contract.test.ts`.
- `web/tests/compact-locale-loader.test.ts`.
- `web/tests/composer-draft-restore-failure.spec.tsx`.
- `web/tests/composer-empty-mcp-scope.spec.tsx`.
- `web/tests/composer-keyboard-admission.spec.tsx`.
- `web/tests/composer-keyboard.test.ts`.
- `web/tests/composer-language-command.spec.tsx`.
- `web/tests/composer-reply-fallthrough.spec.tsx`.
- `web/tests/composer-resources.spec.tsx`.
- `web/tests/concept-graph.test.ts`.
- `web/tests/consultation-message-reference.spec.tsx`.
- `web/tests/consultation-sidebar.spec.tsx`.
- `web/tests/conversation-notebook-save.test.ts`.
- `web/tests/course-detail-delete.spec.tsx`.
- `web/tests/course-handoff.test.ts`.
- `web/tests/course-organization-api.test.ts`.
- `web/tests/courses-shelf.spec.tsx`.
- `web/tests/deep-research-report.test.ts`.
- `web/tests/design-token-parity.test.ts`.
- `web/tests/dev-heap-ceiling.test.ts`.
- `web/tests/doc-attachments.test.ts`.
- `web/tests/epub-display-preferences.spec.tsx`.
- `web/tests/epub-page-turn.test.ts`.
- `web/tests/epub-reader.audit.ts`.
- `web/tests/exploring-auto-fold.spec.tsx`.
- `web/tests/failed-submission-account-isolation.spec.ts`.
- `web/tests/file-previewer.test.ts`.
- `web/tests/generated-contracts.test.ts`.
- `web/tests/german-locale-quality.test.ts`.
- `web/tests/graphrag-model-compatibility.test.ts`.
- `web/tests/guardian-management.test.ts`.
- `web/tests/handoff-effect-replay.spec.tsx`.
- `web/tests/history-session-search.spec.tsx`.
- `web/tests/i18n-audit.spec.ts`.
- `web/tests/i18n-placeholders.test.ts`.
- `web/tests/iframe-html.test.ts`.
- `web/tests/ima-connection.test.ts`.
- `web/tests/ima-knowledge-api.test.ts`.
- `web/tests/image-description-model.spec.tsx`.
- `web/tests/imports-api.spec.ts`.
- `web/tests/internal-route-contract.test.ts`.
- `web/tests/invidious-account-feedback.spec.tsx`.
- `web/tests/invidious-account-result.test.ts`.
- `web/tests/kb-embedding-binding.spec.tsx`.
- `web/tests/kb-indexing-run.spec.tsx`.
- `web/tests/kb-visual-coverage.spec.tsx`.
- `web/tests/knowledge-api-boundaries.test.ts`.
- `web/tests/knowledge-create-progress.spec.tsx`.
- `web/tests/knowledge-engine-group.test.ts`.
- `web/tests/knowledge-helpers.test.ts`.
- `web/tests/knowledge-linked-folders.spec.tsx`.
- `web/tests/knowledge-progress.test.ts`.
- `web/tests/knowledge-sync-progress.spec.tsx`.
- `web/tests/knowledge-task-logs.spec.tsx`.
- `web/tests/language-preferences.test.ts`.
- `web/tests/latex-normalize.test.ts`.
- `web/tests/latex.test.ts`.
- `web/tests/lazy-session-viewer-panel.spec.tsx`.
- `web/tests/learner-card-math.spec.tsx`.
- `web/tests/learner-navigation.spec.tsx`.
- `web/tests/learning-dashboard.spec.tsx`.
- `web/tests/learning-dashboard.test.ts`.
- `web/tests/learning-journal-panel.spec.tsx`.
- `web/tests/learning-library-workspaces.spec.tsx`.
- `web/tests/learning-records-api.test.ts`.
- `web/tests/learning-routes.test.ts`.
- `web/tests/learning-source-library.spec.tsx`.
- `web/tests/learning-source-picker.spec.tsx`.
- `web/tests/lightrag-embedding-compatibility.spec.tsx`.
- `web/tests/lightrag-form.spec.tsx`.
- `web/tests/lightrag-indexing-model.test.ts`.
- `web/tests/lightrag-lifecycle.spec.tsx`.
- `web/tests/lightrag-role-models.spec.tsx`.
- `web/tests/linked-folder-api.test.ts`.
- `web/tests/llm-options-state.test.ts`.
- `web/tests/llm-options-transport.test.ts`.
- `web/tests/marginnote4-api.test.ts`.
- `web/tests/markdown-display.test.ts`.
- `web/tests/markdown-math-renderer.spec.tsx`.
- `web/tests/markdown-renderer-code-fallback.test.ts`.
- `web/tests/mastery-composer-resources.spec.tsx`.
- `web/tests/mastery-format.test.ts`.
- `web/tests/mastery-handoff.test.ts`.
- `web/tests/mastery-mode.test.ts`.
- `web/tests/mastery-objective-gate-bar.spec.tsx`.
- `web/tests/mastery-opening.spec.tsx`.
- `web/tests/mastery-path-activity.test.ts`.
- `web/tests/mastery-path-rename.test.ts`.
- `web/tests/mastery-question-card.spec.tsx`.
- `web/tests/mastery-question-group.spec.tsx`.
- `web/tests/mastery-question.test.ts`.
- `web/tests/mastery-review-trail-scroll.spec.tsx`.
- `web/tests/mastery-route-draft.test.ts`.
- `web/tests/mastery-session.test.ts`.
- `web/tests/mastery-source-presentation.spec.tsx`.
- `web/tests/mastery-study-layout.test.ts`.
- `web/tests/mastery-study-route.test.ts`.
- `web/tests/mastery-teach-copy.spec.tsx`.
- `web/tests/mastery-teaching-visibility.spec.tsx`.
- `web/tests/mastery-workspace-action.test.ts`.
- `web/tests/mastery-ws.test.ts`.
- `web/tests/math-animator-types.test.ts`.
- `web/tests/mcp-private-origin.spec.tsx`.
- `web/tests/mcp-server-config.test.ts`.
- `web/tests/mcp-space-surface.test.ts`.
- `web/tests/mcp-store.test.ts`.
- `web/tests/mcp-tool-groups.test.ts`.
- `web/tests/media-reading-stage.spec.tsx`.
- `web/tests/memory-save-http-errors.spec.tsx`.
- `web/tests/mermaid-error-recovery.spec.tsx`.
- `web/tests/message-branches.test.ts`.
- `web/tests/message-content.test.ts`.
- `web/tests/model-id-suggestions.spec.tsx`.
- `web/tests/model-settings-store.spec.tsx`.
- `web/tests/model-settings-workflow.spec.tsx`.
- `web/tests/native-button-title.test.ts`.
- `web/tests/no-page-module-imports.test.ts`.
- `web/tests/no-unified-chat-context.test.ts`.
- `web/tests/no-v1-chat-surface.test.ts`.
- `web/tests/notebook-record-edit-discoverability.spec.tsx`.
- `web/tests/notebook-save-cancellation.spec.tsx`.
- `web/tests/notebook-sidebar-rename.spec.tsx`.
- `web/tests/office-pdf-preview.spec.tsx`.
- `web/tests/optimistic-id.test.ts`.
- `web/tests/orphaned-tree.test.ts`.
- `web/tests/partial-locale-fallback.spec.ts`.
- `web/tests/partner-channel-activity.test.ts`.
- `web/tests/partner-chat-autoscroll.test.ts`.
- `web/tests/partner-chat-continuity.spec.tsx`.
- `web/tests/partner-chat-draft.test.ts`.
- `web/tests/partner-chat-stop.test.ts`.
- `web/tests/partner-continuity.spec.tsx`.
- `web/tests/partner-direct-chat.test.ts`.
- `web/tests/partner-draft.test.ts`.
- `web/tests/partner-group-export-session.spec.tsx`.
- `web/tests/partner-group-export.test.ts`.
- `web/tests/partner-soul-load-errors.spec.tsx`.
- `web/tests/partner-workspace-picker.spec.tsx`.
- `web/tests/partners-channel-onboarding.test.ts`.
- `web/tests/pdf-page-paint.spec.tsx`.
- `web/tests/pdf-reading-resize.spec.tsx`.
- `web/tests/pending-attachments.test.ts`.
- `web/tests/practice-display-stats.spec.tsx`.
- `web/tests/practice-entrypoints.spec.tsx`.
- `web/tests/practice-workflow.spec.tsx`.
- `web/tests/profile-naming.test.ts`.
- `web/tests/provider-branding-locale.spec.tsx`.
- `web/tests/provider-branding.spec.ts`.
- `web/tests/provider-registry-workflow.spec.tsx`.
- `web/tests/provider-trace-row.test.ts`.
- `web/tests/proxy-policy.test.ts`.
- `web/tests/question-bank-answers.test.ts`.
- `web/tests/question-bank-filter.test.ts`.
- `web/tests/question-bank-picker.spec.tsx`.
- `web/tests/question-bank-tooltips.spec.tsx`.
- `web/tests/question-card-assessment.test.ts`.
- `web/tests/quiz-autoscroll.test.ts`.
- `web/tests/quiz-followup-writeback.spec.tsx`.
- `web/tests/quiz-image-answer.test.ts`.
- `web/tests/quiz-option-latex.test.ts`.
- `web/tests/quiz-question-type.test.ts`.
- `web/tests/quiz-turn-id.test.ts`.
- `web/tests/reading-add-invidious.spec.tsx`.
- `web/tests/reading-age-presentation.spec.tsx`.
- `web/tests/reading-anchor.test.ts`.
- `web/tests/reading-annotation-rollback.spec.tsx`.
- `web/tests/reading-citation-capture.test.ts`.
- `web/tests/reading-citations.test.ts`.
- `web/tests/reading-composer-resources.spec.tsx`.
- `web/tests/reading-display-preferences.test.ts`.
- `web/tests/reading-extensions.test.ts`.
- `web/tests/reading-inline-markdown.test.ts`.
- `web/tests/reading-learning-mode.spec.tsx`.
- `web/tests/reading-location-history.test.ts`.
- `web/tests/reading-media-citations.test.ts`.
- `web/tests/reading-media-controller.test.ts`.
- `web/tests/reading-mobile-header.spec.tsx`.
- `web/tests/reading-notebook-capture.test.ts`.
- `web/tests/reading-outline-tracking.spec.tsx`.
- `web/tests/reading-outline.test.ts`.
- `web/tests/reading-panel-layout.spec.tsx`.
- `web/tests/reading-passage-prompts.spec.ts`.
- `web/tests/reading-peek-frame.test.ts`.
- `web/tests/reading-draw-receipts.spec.ts`.
- `web/tests/reading-draw-receipts-panel.spec.tsx`.
- `web/tests/reading-position-owner.spec.tsx`.
- `web/tests/reading-position.test.ts`.
- `web/tests/reading-quiz-persistence.spec.tsx`.
- `web/tests/reading-quote-locator.test.ts`.
- `web/tests/reading-read-aloud-speech.spec.ts`.
- `web/tests/reading-reader-action.test.ts`.
- `web/tests/reading-references.test.ts`.
- `web/tests/reading-selection-sheet.spec.tsx`.
- `web/tests/reading-selection.test.ts`.
- `web/tests/reading-source-navigator.spec.tsx`.
- `web/tests/reading-text-navigation.spec.tsx`.
- `web/tests/reading-toolbar-selection.spec.tsx`.
- `web/tests/reading-turn-state.test.ts` (also the asked passage: sent once with a plain chat turn of its own session, checked at send time; not consumed by other turns; plain chat only; subscriber notifications; reset).
- `web/tests/chat-reading-ask.spec.tsx`: "Ask about this" through `ChatStateAdapter.sendMessage`: the next plain chat turn carries `reading_material_id`, revision and `reading_viewport` once and its bubble quotes it; a Quiz turn, a lesson start and a Research session leave it with no quote; another session's or a draft's turn never carries it.
- `web/tests/reading-ask-chip.spec.tsx`: the chat composer's quoted-passage chip (real `ChatComposer`): passage and page shown, the half-typed text kept and the box focused on each Ask, page omitted when unknown, remove clears the passage.
- `web/tests/reading-v2-surface.test.ts`.
- `web/tests/reading-video-sources.test.ts`.
- `web/tests/reading-w3c-annotations.test.ts`.
- `web/tests/reading-web-markdown.test.ts`.
- `web/tests/reasoning-effort.test.ts`.
- `web/tests/reconnecting-websocket.test.ts`.
- `web/tests/reply-language-save.test.ts`.
- `web/tests/research-connection.spec.tsx`.
- `web/tests/resource-reuse.spec.tsx`.
- `web/tests/resource-routes.test.ts`.
- `web/tests/rich-code-block.spec.tsx`.
- `web/tests/route-params.test.ts`.
- `web/tests/run-node-tests-windows.test.ts`.
- `web/tests/runtime-status.test.ts`.
- `web/tests/search-providers.test.ts`.
- `web/tests/selection-tutor.test.ts`.
- `web/tests/service-config-done.test.ts`.
- `web/tests/session-activity.test.ts`.
- `web/tests/session-archive.test.ts`.
- `web/tests/session-calendar-groups.test.ts`.
- `web/tests/session-failed-submission-cleanup.spec.ts`.
- `web/tests/session-load-failure.test.ts`.
- `web/tests/session-search-api.test.ts`.
- `web/tests/session-title.test.ts`.
- `web/tests/session-viewer-panel-control.spec.tsx`.
- `web/tests/session-viewer-panel.spec.tsx`.
- `web/tests/settings-agent-setup.spec.tsx`.
- `web/tests/settings-context-boolean-hydration.test.ts`.
- `web/tests/settings-context-ui-sync.test.ts`.
- `web/tests/settings-continuous-navigation.test.ts`.
- `web/tests/settings-memory-label.test.ts`.
- `web/tests/settings-presets.test.ts`.
- `web/tests/settings-provider-slices.test.ts`.
- `web/tests/settings-readiness-i18n.test.ts`.
- `web/tests/settings-readiness.test.ts`.
- `web/tests/settings-scroll.spec.ts`.
- `web/tests/settings-service-preview.spec.tsx`.
- `web/tests/settings-unified-draft.spec.tsx`.
- `web/tests/setup-signals.test.ts`.
- `web/tests/setup-sync-stream-updates.spec.tsx`.
- `web/tests/sidebar-defaults.spec.tsx`.
- `web/tests/sidebar-entries.test.ts`.
- `web/tests/sidebar-layout.test.ts`.
- `web/tests/sidebar-lazy-history.spec.tsx`.
- `web/tests/sidebar-prefetch.spec.tsx`.
- `web/tests/single-flight.test.ts`.
- `web/tests/skill-slug.test.ts`.
- `web/tests/smooth-stream.test.ts`.
- `web/tests/space-dashboard-capability-gate.test.ts`.
- `web/tests/start-turn-input.test.ts`.
- `web/tests/starter-suggestions.spec.tsx`.
- `web/tests/storage.test.ts`.
- `web/tests/stream.test.ts`.
- `web/tests/streaming-upload-proxy.test.ts`.
- `web/tests/subagent-grok-settings.spec.tsx`.
- `web/tests/subagent-harnesses.test.ts`.
- `web/tests/subagent-settings-apply.spec.tsx`.
- `web/tests/submit-connect-retry-budget.test.ts`.
- `web/tests/task-board.spec.tsx`.
- `web/tests/task-links.spec.tsx`.
- `web/tests/task-model-copy.test.ts`.
- `web/tests/task-models-workflow.spec.tsx`.
- `web/tests/think-segments.test.ts`.
- `web/tests/thinking-code-fences.test.ts`.
- `web/tests/tool-availability.test.ts`.
- `web/tests/tooling-config.test.ts`.
- `web/tests/tooltip.spec.tsx`.
- `web/tests/topic-source-selection.test.ts`.
- `web/tests/trace-memory.test.ts`.
- `web/tests/trace-selectors.test.ts`.
- `web/tests/trace-stored-expansion.spec.tsx`.
- `web/tests/trace-timing.test.ts`.
- `web/tests/trace-tools.test.ts`.
- `web/tests/transcript-follow.test.ts`.
- `web/tests/transcript-search.test.ts`.
- `web/tests/turn-lifecycle-characterization.test.ts`.
- `web/tests/turn-protocol-parser.test.ts`.
- `web/tests/turn-reconcile.test.ts`.
- `web/tests/turn-runtime-client.test.ts`.
- `web/tests/unified-turn-client-errors.spec.ts`.
- `web/tests/usage-footer.spec.tsx`.
- `web/tests/usage-statistics-http.spec.ts`.
- `web/tests/usage-statistics.spec.tsx`.
- `web/tests/use-auto-sized-textarea.spec.tsx`.
- `web/tests/version.test.ts`.
- `web/tests/video-learning-marks.test.ts`.
- `web/tests/video-player-controller.test.ts`.
- `web/tests/visualize-types.test.ts`.
- `web/tests/voice-mime.test.ts`.
- `web/tests/voice-settings.spec.tsx`.
- `web/tests/watching-browser.spec.tsx`.
- `web/tests/watching-session.test.ts`.
- `web/tests/web-source-bilingual-pairing.spec.tsx`.
- `web/tests/whisper-i18n.test.ts`.
- `web/tests/whisper-transcript.test.ts`.
- `web/tests/wire-api-settings-contract.test.ts`.
- `web/tests/workspace-chat-actions-hidden-capability.spec.tsx`.
- `web/tests/workspace-chat-groups.spec.tsx`.
- `web/tests/workspace-i18n.spec.ts`.
- `web/tests/workspace-instructions.spec.tsx`.
- `web/tests/workspace-navigation.spec.tsx`.
- `web/tests/workspace-present.test.ts`.
- `web/tests/workspace-resource-picker.spec.tsx`.
- `web/tests/workspace-scope.spec.ts`.
- `web/tests/workspace-session-menu.spec.tsx`.
- `web/tests/workspace-sidebar-grouping.spec.tsx`.

### `web/tests/chat`

- `web/tests/chat/ChatWorkspace.smoke.spec.tsx`.
- `web/tests/chat/StandaloneComposer.smoke.spec.tsx`.

### `web/tests/e2e`

- `web/tests/e2e/book-reader-sequential.audit.ts`.
- `web/tests/e2e/compliance-and-ux.audit.ts`.
- `web/tests/e2e/history-search.audit.ts`.
- `web/tests/e2e/learning-progress.audit.ts`.
- `web/tests/e2e/multi-worker-turns.audit.ts`.
- `web/tests/e2e/pdf-reading-resize.audit.ts`.
- `web/tests/e2e/reading-citation-material.audit.ts`.
- `web/tests/e2e/reading-location-history.audit.ts`.
- `web/tests/e2e/reading-w3c-annotations.audit.ts`.
- `web/tests/e2e/research-connection.audit.ts`.
- `web/tests/e2e/release-ui-matrix.audit.ts`.
- `web/tests/e2e/settings-navigation.audit.ts`.
- `web/tests/e2e/turn-lifecycle.audit.ts`.

### `web/tests/e2e/fixtures`

- `web/tests/e2e/fixtures/runtime.ts`.
- `web/tests/e2e/fixtures/task-board.ts`.

### `web/tests/fixtures`

- `web/tests/fixtures/provider-trace-events.json`.
- `web/tests/fixtures/turn-lifecycle.json`.

### `web/tests/integration`

- `web/tests/integration/ask-user-trace-continuity.spec.tsx`.
- `web/tests/integration/chat-messages.spec.tsx`.
- `web/tests/integration/chat-workspace.spec.tsx`.
- `web/tests/integration/co-writer-workspace.spec.tsx`.
- `web/tests/integration/mastery-teaching.spec.tsx`.
- `web/tests/integration/protocol-mismatch-notice.spec.tsx`.
- `web/tests/integration/runtime-health.spec.tsx`.
- `web/tests/integration/smoke.spec.tsx`.
- `web/tests/integration/ui-primitives.spec.tsx`.

### `web/tests/lib`

- `web/tests/lib/memory-graph.test.ts`.

### `web/tests/quiz`

- `web/tests/quiz/QuizViewer.smoke.spec.tsx`.

### `web/tests/settings`

- `web/tests/settings/settings-store.test.ts`.

### `web/tests/setup`

- `web/tests/setup/rendered.ts`.

### `web/tests/visualize`

- `web/tests/visualize/VisualizationViewer.spec.tsx`.

## Interface

- `[web/scripts/register-node-test-aliases.cjs:distRoot]` anchors emitted CommonJS aliases under dist/node-tests; the module installs its resolver wrapper when the test runner preloads it.

- `[web/scripts/run-node-tests.mjs:collectTests]` recursively collects sorted compiled `.test.js` names; `[web/scripts/run-node-tests.mjs:run]` exits on failed child process. The script first clears `dist/node-tests`, compiles tsconfig.node-tests and invokes Node test runner with the alias register.
- `[web/vitest.config.mts:webRoot]` anchors the `@` alias. The default config uses jsdom at http://localhost/, setup file `tests/setup/rendered.ts`, `tests/**/*.spec.ts`/tsx include and clear/restore mocks.
- `[web/playwright.config.ts:SERIAL_MODE]` maps PW_SERIAL=1 to one worker/nonparallel mode. Config forbids only in CI, retries twice in CI, HTML/list reporting, first-retry traces and environment-derived base URL. Projects: ui-audit; critical-turns; history-search-desktop (Desktop Chrome, 1280 px) and history-search-mobile (Pixel 7 at 360 px), which select only `tests/e2e/history-search.audit.ts`, ignored by ui-audit and run by the runner's `history-search-browser` phase (same-ID results and opens, Archived filter, a real Unarchive of exactly one of a per-project archived same-ID pair checked in the UI and API, deletion, partial-workspace Retry and outsider isolation; see [Chat History search](components-space.md#chat-history-search)); multi-worker-turns-desktop/mobile; epub-reader-chromium/webkit. Project `lesson-journeys` (`tests/e2e/lesson-journeys.audit.ts`) runs on the deterministic model fixture: `node scripts/e2e-fixture-stack.mjs` creates a temporary `DEEPTUTOR_HOME`, starts the backend on loopback with `DEEPTUTOR_TURN_E2E_FIXTURE=1` and the Next dev server, runs the project, then tears everything down. The spec is skipped unless the variable is `1`, and `ui-audit` ignores it.

### Lesson experience tests (PR1)

- **Node:test:** `tests/selection-tutor.test.ts`, covering the unit fields, key stability and `findExplorationForSelection`.
- **Vitest:** `tests/selection-tutor-reattach.spec.tsx`. Reopening the same selection, including after a remount, reuses the existing `followupSessionId` with no duplicate; the `off_branch` and `source_deleted` banners render correctly.
- **Playwright `lesson-journeys`, through `scripts/e2e-fixture-stack.mjs`, with the explorations flag on inside the throwaway stack only:**
  - smoke;
  - E2E-1: `turn_status=completed`;
  - E2E-4: after a reload, the same thread is reopened, exactly one thread exists, `source_present`, and the lesson keeps one reply;
  - E2E-6: a cancelled reply is stored partially with `turn_status=cancelled`.

### Lesson reader tests (PR2)

- **Vitest:** `tests/lesson-units-render.spec.tsx` (units render with `data-unit-id`; malformed and `fallback` metadata render whole; no explore button on `next`; explore disabled while streaming; roving focus; AT16 text equality; `ChatMessageList` uses units only when `lessonReader` is set). `tests/lesson-units-reconcile.spec.tsx` (match keeps DOM nodes, differing ids rebuild, focus follows the offset, no explore from provisional units). `tests/lesson-figures.test.ts` (node: the shared fixture (132 cases) against the TypeScript validator, wrap and width rules, pinned layout, overlap and bounds invariants, text version). `tests/lesson-figures-render.spec.tsx` (flag-off DOM identical, figure inside its unit with name and description, text version equals description, keyboard, no action controls, invalid and malformed records, streaming, whole-message fallback, selection guard). `tests/lesson-figures-failure.spec.tsx` (a failed lazy load drops the figure and keeps every unit). `tests/lesson-figures-roles.spec.tsx` (role outlines, role words once in the text version, key, legacy figures unchanged, stepped roles never move). `tests/lesson-figures-lanes.spec.tsx` (lanes and lifelines, arrow direction, participants and "sends ... to" sentences in order, three actors, step reveal keeps unrevealed messages out of the DOM and moves nothing, Ask offers actors and shown messages and anchors to the revealing unit, invalid record keeps the lesson). The node suite pins role outlines, the lanes layout and its no-overlap invariants. `tests/figure-steps.test.ts` (node: `deriveFigureStep` table: reading mode, start at step 1, one step per clip, pause and stop keep the step, no going back, completed shows all, other message ignored). `tests/lesson-figures-steps.spec.tsx` (a fake coordinator drives steps 1 to 3: nodes, edges, highlights, step text and live-region politeness, text version; positions never move; invalid steps fall back to static).
- `scripts/e2e-fixture-stack.mjs` also sets `DEEPTUTOR_LESSON_READER` (default `1`) in the throwaway stack.

### Nested tutor tests (PR2)

- **Vitest:** `tests/selection-tutor-nested.spec.tsx`, using the real `SessionViewerPanel` with the composer stubbed to print its parent and source ids. It checks:
  - the breadcrumb chain;
  - a nested open uses the tutor child session as `parentSessionId` and the reply id as the source;
  - Back returns to the parent tab;
  - Explore is hidden at depth 3;
  - Return to lesson calls `focus()` on the root passage's `[data-unit-id]` element and leaves the tab open.
- `tests/selection-tutor-reattach.spec.tsx` now queries "Close tab" with `hidden: true`, because the panel is `aria-hidden` for its first two animation frames, which made the test flaky.

### Lesson Continue tests (PR3)

- **Vitest:** `tests/lesson-continue.spec.tsx`.
  - Continue shows only under the last marked stretch with a next, and calls `onContinueLesson` with the reply id.
  - It is hidden when the generation flag or lesson mode is off, a turn is active, `next` is null or empty, the reply is not a stretch or not persisted, or the stretch is no longer the last assistant message.
  - A `lessonContinue` user row renders as a divider that keeps the id attributes.
- `tests/chat/ChatWorkspace.smoke.spec.tsx` checks that `onContinueLesson(2)` calls `sendMessage("Continue the lesson.", ..., {lessonContinue: {stretchMessageId: 2}})`.
- **Node:test:** `tests/start-turn-input.test.ts` checks the `lesson_continue` mapping.
- `scripts/e2e-fixture-stack.mjs` also sets `DEEPTUTOR_LESSON_GENERATION` (default `1`).

### Research connection tests (Step 3a)

- **Vitest:** `tests/research-connection.spec.tsx` (jsdom, the real English catalog, a URL-routed `fetch` stub that records method, path, query and body; the READY fixture is the real arXiv record `2207.00381v2`).
  - Pure helpers: `planResearchReturn` focus, one local restore, and unavailable (missing leaf or question, question off the leaf chain, a lesson Continue question, the second pass after a restore, no fallback to the question's own path); `researchReturnHref` and `researchReturnAnchor` (only the approved origin and workspace, never `message`, `study_message` or `branch`); `arxivLink` accepts only a versioned id whose URL is exactly its canonical abstract page; `researchConnectionTarget`; `normalizeDraft`; strict parsing and withdrawn stripping; the availability key (`research_enabled`, absent is false); the pending store's principal, workspace and conversation scoping.
  - Inline review: empty start and no prefill, an empty query blocked with `aria-invalid` and no request, Review posts the preview only, every edit withdraws the disclosure and announces the change, Cancel sends nothing, a preview for another question, reply, workspace or shape is refused, Start posts exactly once with one UUID `command_id` even on a double click, a 409 `proposal_changed` or `source_changed` clears the stale disclosure and the next approval mints a new id, a 409 `capacity_reached` keeps the form and preview, shows the capacity message and mints a new id on the next explicit Start, any other 409 shows the generic conflict message without claiming a change, a refusal keeps nothing pending, a switched workspace remounts without the preview and sends nothing.
  - Lost reply: the command is stored before the POST; **Check whether it was saved** reads `GET /commands/<same id>`; a saved receipt clears it and refetches the list; only 404 `receipt_missing` offers **Try again**, which posts a body identical to the first (same `command_id`); a failed lookup is never called "not saved"; a reload offers recovery without a form; another principal's pending command is not shown.
  - Cards and Inbox: the same work id and revision link in the conversation and Inbox Ready, never the study-review route; mode, older-source, progress, partial, withdrawn (no link, words or title) and unknown-reason rendering; the time-limit line appears only for a queued, working or stopping item once a fake clock passes `deadline_at`, never for a settled or withdrawn item, and sends no request; no research request without the pilot flag or outside the Ready filter.
  - Result page: claim and quote rendered as literal text (`<b>`, `<script>` and Markdown links stay text), only the validated arXiv link with `rel="noopener noreferrer"`, a zero-claim partial shows its reason and its captured papers as dated abstract-only evidence (and nothing about papers when it captured none), withdrawn shows no content (running withdrawn work still offers Stop to a writer), the older-source notice, **Back to your question** only from the origin workspace, a private 404 and a mismatched revision are unavailable, Stop posts `{revision, command_id}`, hides without write access, and a retry reuses the id.
  - Keyboard and announcements: Tab, Space, arrow keys and Enter run the whole review and reach **Back to your question**; heading focus on open and on the disclosure; status regions.
  - Quiet, Interactive, Chat and Lesson results and the open review make only GETs (the result and the workspace name), with zero `HTMLMediaElement.play()`, `getUserMedia`, `speechSynthesis.speak`, voice, speech, ask-hint or model requests.
  - The reply action: present on a settled saved reply and sends its id, hidden on a lesson Continue stretch, a streaming, unsaved or terminal-error reply and without `onFindResearch`.
- `tests/chat/ChatWorkspace.smoke.spec.tsx` (real `ChatWorkspace`, stubbed leaves; `useSearchParams` reads `fixture.search`, the list stub renders the visible branch path with `data-chat-message-id`, and the adapter has `restoreBranchView` and `selectedSessionKey`):
  - A research return on a sibling branch calls `restoreBranchView('saved', {1: 2, null: 1})` exactly once, shows the restored branch, focuses question 1 with `data-research-return="question"`, announces the return, and makes no ask-hint, send, playback, microphone or speech call.
  - A return whose branch is already visible focuses without restoring. A missing question, a missing leaf and a question off the leaf's chain show "Original question or branch unavailable" and **Open the conversation**, never call `restoreBranchView`, and leave the selected branches untouched.
  - A malformed return link is ignored (the ask hint still runs); the legacy `message` and `branch` anchor still restores and sets no research mark.
  - Entry placement: in Chat `onFindResearch` is passed and opens the inline review with the saved question text and no prefill; no entry without the pilot flag, without write access or while streaming; in Quiet and in Interactive the reply row has no action and exactly one `data-research-action="audio"` button opens the review, with the audio probes and `sendMessage` unchanged.

### Research connection browser audit (Step 3b)

`web/tests/e2e/research-connection.audit.ts` is the only test of Playwright project `research-connection-browser` (desktop Chrome, reduced motion). It runs through `python scripts/verify_responsibility_slice.py --phase research-connection-browser [--packaged-runtime <standalone dir>]` against the packaged Next app and the fixture backend described in [backend tests](../tests/backend-tests.md). It is a packaged native-fixture audit, not a unit test: it never mocks a product route.

- **Original browsers (journey A).** One desktop browser and one Pixel 7 emulation sign in as the enrolled adult. Each of the four home learning modes sends its own question: Chat, Step by step, Quiet (on the phone emulation) and Interactive. Each settled reply shows exactly one `Find a research connection` action (`reply` in Chat and Step by step, `audio` beside the Quiet and Interactive player), Step by step keeps its Continue control, and the Quiet and Interactive narration really plays (a counted silent speech leaf, `play()` calls and speech requests above zero) so that the zero counts later are not vacuous. The microphone is never enabled.
  - Chat approves with a reply lost after the server committed it (the route aborts the answer): the browser offers **Check whether it was saved** and reads `GET /commands/<same id>`. Concurrent replay of the same body gives one receipt, and the same command id with a changed depth returns 409.
  - Chat then edits its question, so the approved branch is an older source and the card says so.
  - Step by step approves with a request that never arrived (404 `receipt_missing`, then **Try again** posts the same `command_id`).
  - Quiet approves by touch with Methods. A fourth open request (Interactive) is refused with 409 and saves nothing, because a learner may hold three open research connections per workspace; the web shows its stale-request copy for it.
  - Every request is `queued` and no search or model call has run while the original browsers are open: the fixture's claim gate holds all work until the audit writes `research-connection-release`.
- **Away.** Both original contexts are closed, the gate is released, and Chat, Step by step and Quiet finish (two `ready`, one `partial`). The gate is closed again, a third desktop browser opens the settled Interactive question (no microphone, playback, speech, voice request, narration or turn), approves it with the keyboard only (Tab and Shift+Tab traversal, Enter, arrow keys, checking after each stop that the focused control is on screen and not covered), closes, and the gate is released a second time. In all, four searches run, each with one draft and one verification stage (three `ready`, one `partial`).
- **Fresh browsers (journeys B and C).** A fresh desktop browser (pointer, with Interactive by keyboard) and a fresh Pixel 7 emulation with a 200% root font size sign in and open the Inbox. For each mode they open the result from the Inbox card (status chip, query, depth, claim, exact quote, paper label, abstract-only scope, partial reason, older-source notice), check that **Back to your question** carries the approved question and branch, follow it, and require the original question focused with `data-research-return="question"`, the status announcement, and (in Chat) the approved branch visible with the edited sibling hidden. A 3 s wait follows. The printed `RESEARCH_CONNECTION` line carries the deltas of microphone requests, `play()` decisions, speech, `/api/voice` requests, ask-hint reads, research POSTs, conversation turns (WebSocket `start_turn`), searches, research stages, model turns, speech requests, narration calls and outbound attempts, and every one must be zero. A branch that is gone shows "Original question or branch unavailable" with no focus move. After the Step by step return its Continue control starts the next stretch.
- **Denial (journey D).** An enrolled learner's own ids in her other workspace, another signed-in account and a signed-out browser each get the uniform unavailable answer (404, or 401 signed out) for detail, list, command recovery, admission and stop, with no query, goal, quote, paper title or prompt anywhere in a response or page.
- **Limits.** The phone is Playwright's Pixel 7 emulation (viewport, touch and user agent), never a device. Large text is a root font size of 200% injected as a constructable stylesheet, not an operating system setting. The keyboard coverage drives the browser's real focus order but no screen reader. Audio is never needed: the return flows run with every audio path counted at zero. `DEEPTUTOR_EVAL_RESEARCH_CONNECTION_BROWSER_TIMEOUT_SECONDS` (default 900) sets the per-test deadline.

### Lesson journeys and the fixture stack (2026-10-30)

- **`scripts/e2e-fixture-stack.mjs`**
  - Readiness: the backend's `/health/live` and the web's `/chat` must both answer 200 (a dev server with a broken cache answers `/chat` with 404).
  - Each run uses a throwaway Next build dir, `web/.next-e2e` (`DEEPTUTOR_NEXT_DIST_DIR`), removed at start and at teardown, so a cache the dev server was killed while writing cannot serve `/chat` as 404 on the next run. The developer's `.next` is never touched. Because Next rewrites the checked-in `next-env.d.ts` and `tsconfig.json` for its dist dir, the stack snapshots both, gives the dev server a throwaway `tsconfig.deeptutor-e2e-<pid>.json` (`DEEPTUTOR_NEXT_TSCONFIG`, as `scripts/build.mjs` does) and restores both at teardown.
  - E2E-9: "Teach me this step by step" from a new chat: a double click sends one turn, the "Step-by-step lesson" label shows, `preferences.lesson_mode` is persisted, the reply is a marked stretch with units and Continue without a reload, and a following typed question stays ordinary.
  - Server output is always drained into `test-results/fixture-logs/{backend,web}.log`; the last 40 lines of each are printed when a run fails. `E2E_VERBOSE=1` also echoes them live. An undrained pipe used to block the backend mid-run.
  - Playwright runs through async `spawn` (not `spawnSync`, which stopped draining the pipes) with `--workers=1`.
  - Free memory is logged at start, with servers up, and at the end.
  - Teardown asks the process trees to exit and force-kills only those still running after 5 s.
- **`tests/e2e/lesson-journeys.audit.ts`**
  - A `beforeEach`/`afterEach` pair records browser console errors, page errors, failed requests and HTTP 5xx responses, and attaches and prints them only for a failed journey.
  - E2E-7: Ask Little Aven right after the first reply's navigation and right after a reload, with no settle wait; the thread has the right source anchor and is reopened, not duplicated.
  - E2E-8: in lesson mode a direct answer has no `metadata.lesson` and no Continue; a stretch has both.
  - E2E-6b also checks on screen that the cancelled partial never disappears and settles into stored units with its real id.
- **Vitest:** `selection-tutor-reattach.spec.tsx` covers a stalled thread lookup (the tab opens after `TUTOR_LOOKUP_WAIT_MS`, then adopts the existing thread); `lesson-units-reconcile.spec.tsx` covers node reuse on a rebuild and an unchanged unit keeping its text node.

### Lesson-start tests (PR3)

- **Vitest:** `tests/lesson-start.spec.tsx`.
  - The composer button: hidden without the handler, disabled when empty or streaming, and exactly one lesson-start call on a double click with the composer cleared.
  - The adapter:
    - `lesson_start` is sent and local `lessonMode` becomes true, including after the draft is bound to its session id;
    - an ordinary send carries no `lesson_start`;
    - a failed lesson-start submission keeps `lesson_start` on retry.
  - The "Step-by-step lesson" label on a user row.
- `tests/chat/ChatWorkspace.smoke.spec.tsx` covers the button gating (generation flag, mastery and reading modes) and that `sendMessage` gets `{lessonStart: true}` while a normal Send omits it.
- **Node:test:** `tests/start-turn-input.test.ts` checks the `lesson_start` mapping.

### Learning-action tests (Slice 2, spec/egm/concepts_brief_slice2.md)

- **Vitest:** `tests/selection-learning-layer.spec.tsx` — actions fit the selection (Derive only for a whole formula) and Ask stays; selecting sends nothing and a live reply disables actions with a linked reason; Analogy then Example run in one thread with the latest answer in the window, "Earlier answers in Little Aven: 1" and the side-panel hand-off; a stored thread is continued (its session id is sent) instead of a second one; a failed lookup and a refused turn both show an alert, and Try again repeats the action; Escape order and focus return; a second action while answering is disabled with its reason. `tests/lazy-session-viewer-panel.spec.tsx` covers queueing `prepareSelectionTutorTab` and `revealTab`.
- **Node:test:** `tests/selection-actions.test.ts` (formula rule, action order, the action in the tutor context but not in the thread key); `tests/learning-content-tokens.test.ts` (every learning-content token pair meets 4.5:1 text / 3:1 non-text in cream, dark, snow and glass, with translucent glass tokens composited over `--popover`/`--card` and over each glass backdrop colour; no prose styling).
- **Playwright (fixture):** E2E-10 — select a passage (nothing is generated), Analogy in the floating window (the fixture answers with its analogy script only when the server's analogy instruction reached the model), Escape keeps the conversation and reading position, Example on the same passage shows the latest answer with the earlier one counted, one exploration thread with stored labels and `metadata.selection_action`, then "Continue in Little Aven" shows both answers in the side panel and continues the same thread. E2E-10b — at 390×844 the menu and the answer are bottom sheets. The fixture stack sets `DEEPTUTOR_LESSON_SELECTION_ACTIONS=1`, so E2E-3, E2E-4 and E2E-7 reach "Ask Little Aven" through the menu.

### Living document grounding tests

- `reading-anchor.test.ts`: `anchorFrom` reads a tool's anchor, drops malformed or degenerate rects, requires rects (and a locator) for a continuation, the eager reader-action parser passes the anchor through unparsed, and `contiguousBlocks` splits at a column break or a figure.
- `reading-peek-frame.test.ts`: `peekFrame` for full-width and narrow-column passages, minimum span, edge clamping (left, right, top, bottom), height range, a passage taller than the box, first block only, and the no-rects default.
- `reading-quote-locator.test.ts`: a quote verified upstream (`prefix: false`) is found whole or not at all.
- `chat-document-session.spec.ts`: a verified goto or an `open` with an anchor carries `rects`, `continuation` and the evidence id to the reader, an unverified one never does, an event without an anchor still targets page and quote, and a held target keeps its rects for Follow.
- `chat-document-peeks.spec.ts`: peek de-duplication by anchor id, verified over unverified on one page (and not the reverse), events without anchors keep their count, and peeks without their own offset take their call's offset or keep their place.
- `chat-document-peek-card.spec.tsx`: the grounding line and its strings, the quote visually hidden only when the passage is located and the page loads, an ambiguous match and a continuation, non-PDF and invalid payloads.
- `chat-document-peek-answer-visible.spec.tsx`: the text leading into a document peek stays visible as answer text.

### Living document reader fixes

- `pdf-page-paint.spec.tsx`: `PdfPage` draws the flash only after the canvas paints (again after a size change or deactivation), `onRendered` fires per paint with its source (`fallback`, then `canvas` again when a late canvas settles; the mark carries `data-target-id`), a canvas-only failure fires `onRenderError` and draws no mark, a cancelled render is not a failure, and an unsettled render shows the mark after `PAINT_SETTLE_FALLBACK_MS`.
- `chat-document-peek-region.spec.tsx`: the peek keeps its placeholder and no mark until the canvas paints, and falls back to the quote when only the canvas fails.
- `chat-document-peek-draw-state.spec.tsx` (real card and region, pdf.js mocked): `data-peek-state` and the caption go drawing ("Loading…", no "Found on this page") → drawn (grounding line, flash span with `data-target-id`, one `drawn` receipt with session, turn, target and surface), → not-drawn on a canvas failure ("This page could not be rendered.", `failed`) and on an unopenable document ("This document could not be opened."), a fallback paint is not-drawn until the canvas settles (`failed` then `drawn`), the anchor id stands in for a missing `target_id`, and text grounding or a session-less event posts nothing.
- `reading-draw-receipts.spec.ts`: `visibleFraction` across clips and with no area, `drawStateFrom` (pending, the 50% line, failed and fallback, hidden before held before paint), `clipBoxesFor` stopping at a fixed ancestor and `spanGeometry` by target id, and `postDrawReceipt` (one post per state change, keys by session, turn or scope, target and surface, nothing without a session or target, failures and throwing transports swallowed, the route through the app's fetch).
- `reading-draw-receipts-panel.spec.tsx`: `usePanelDrawReceipts` posts nothing before the paint, `visible` then `drawn` after a `scrollend` moves the mark away, ignores another target's report, `hidden` then `visible` when shown, `held`, `failed`, a new request for the same passage reports again, and nothing without a session.
- `pdf-reading-resize.spec.tsx` (re-reveal): wide view and back keep the jump's passage in the viewport; a user scroll since the jump keeps the anchored position instead.
- `pdf-reading-resize.spec.tsx` (draw receipts): a jump with `targetId` tags its flash spans with `data-target-id` and `onDraw` reports the target page's `canvas` paint. `chat-document-stage.spec.tsx`: the session target's `evidenceId` reaches the reader as `JumpRequest.targetId`, and `onDraw` is forwarded to the PDF view.
- `reading-position-owner.spec.tsx`: non-guided saves every visible change; guided saves only user moves (PDF input, text Previous/Next), never an agent jump, keeps a pending user save across an agent jump, and ignores a newly opened document's first report.
- `chat-document-session.spec.ts` (manual control): a goto to another document is held with its source while not following and applied by Follow; following, first goto and no-tab cases switch as before.
- `chat-document-session.spec.ts` (the user put the document away, slice B1): a user minimise or close sets `follow` false and `userHidden`, and a close keeps both across its reset. Under a minimised panel, agent gotos and `present` focused/workspace are held, while minimise and close still apply. After a close, a goto at any presentation is a card only, including after an intervening peek goto, and no tab comes back. No agent action bumps `reveal` or clears `userHidden` while hidden (the reopen effect's guard). The reopen and the wide/narrow button clear `userHidden` and keep the held target and its count (S2d). `open` and `resume_follow` hand the view back and zero the count. `heldCount` counts holds since `pending` was last empty. A carried session keeps the user's control.
- `session-viewer-panel-control.spec.tsx`: the panel's dispatch sites. After the Minimize button, agent gotos and `present` never call `onAutoOpen`, and reopening shows the user's page with the held target. Closing from the header (only `open` flips) minimises. An agent minimise is not the user's, so the agent may reopen it. After the document tab is closed, an agent goto stays a card.
- `chat-document-stage.spec.tsx` (the held-target chip): with nothing held the pill reads Follow. Held targets make it "Found on p. N · Show (n)" with the latest page and the count, and its hint is a shared `Tooltip`, not a native title. It shows printed labels when present, falls back to the PDF page for a target in another source (whose labels are not loaded), and names the unit when the document is unpaged. Show goes to the latest target, and the header's Back returns to the page the user was on.
- Browser harness `e2e/living-document-receipts.audit.ts` (slice B1, `LD_HARNESS_ASSERT=1`). The user-control cases are asserted: S2 (goto and `present` focused under a user minimise), S2c (tab closed, then a focused goto: the panel stays closed with no tab back, and the card shows the passage), S2d (minimised on page 2, the agent points at page 3, reopened: page 2 is still shown and the chip offers p. 3 with count 1), and the chip case on S1 (two held targets: p. 3 ×1, then p. 2 ×2; Show moves to the latest and the header's Back returns to page 1). "Follow off" is read from `data-follow-pill` (the pill or the chip), not the text "Follow". Cases 2 and 12b press the plain Follow pill after each reopen, because the minimise takes the view and the next turn's target would otherwise be held.
- Browser harness case 11, "Ask about this in chat" (slice B2, criterion 10; asserted under `LD_HARNESS_ASSERT=1` as `aggregate.ask_about_this.a`–`e`; not tracked, so it adds no receipt pairs). The sentence is selected programmatically on the panel's text layer (`selectSentence`; focus is first moved off the composer, as a press on the page would, and a toolbar closed by a scroll is selected again, at most 3 tries, counted). (a) With a half-typed draft, Ask shows the chip (`[data-reading-ask-chip]`, "p. 2" and the sentence), keeps the draft, focuses the composer, the sent bubble quotes the passage, and the `[[e2e:ask-echo]]` answer starts with the sentence's first words. (b) That turn's `start_turn` WebSocket frame (listened for before the first navigation) carries `reading_material_id` equal to the panel's material, `reading_viewport.locator` 2 and the selection. (c) The chip clears after the send, and the next turn's frame carries no material or viewport and its bubble no quote. The echo is not judged there: the server replays earlier prepared inputs, seeded selection included, as history (`model_history.replay_group`), and `selection_echo` scans every message, so it is recorded only. (d) After a second Ask, minimising the panel leaves the chip visible, on screen and above the composer's text. (e) With that passage waiting, the sidebar's `/chat` link starts chat B in-app (no reload, checked with a window marker): no chip, the echo says it saw no selection, and B's frame carries no reading fields.
- `reading-selection-sheet.spec.tsx` (transformed panel): the toolbar and sheet are portalled out of a transformed ancestor, `popoverPosition` keeps the toolbar inside the window, and Escape does not reach a bubble listener on `document`.

## Depends on / used by

The scripts depend on installed TypeScript, Node, Vitest/jsdom and Playwright. Package test/check/audit commands select runners; production application behavior is separate from this test layout.

## Invariants

- Node runner errors when no compiled tests are found. tsconfig.node-tests emits CommonJS into dist/node-tests and includes ambient types so imported File System Access code typechecks.
- Playwright ui-audit excludes EPUB and two critical/multi-worker audit files because those have their own projects. Vitest and Playwright select different suffix/layout patterns; no single command is claimed to run every runner.

## Side Effects

If invoked, Node runner deletes/regenerates dist/node-tests and spawns compilation/tests. Playwright creates browser sessions, reports and traces. This documentation task performed only file-name/configuration reads.

## Verification

- Enumerated all listed test names by one-level BFS without reading their contents. Read runner/configuration source.
- Proposed, **not executed** from `web/`: `npm run test:node`, `npm run test:unit`, `npm run test:e2e:critical`, `npm run test:e2e:multi-worker`, `npm run audit`. These script names exist in package.json.


## Slice 1 implementation delta — 2026-11-12

The preceding source snapshot and historical claims remain unchanged. This dated addition describes the reviewed tracking slice; final whole-slice review is pending.

New ownership: `web/tests/responsibility-model.test.ts` (pure parsing/monotonicity), `responsibility-api.spec.ts` (strict transport/dispositions), `responsibility-sync.spec.tsx` (scoped hooks/feed/readCurrent/pending recovery), `responsibilities-page.spec.tsx` and `fixtures/responsibilities.ts` (rendered review/versions/reopen/locales). Existing sidebar-defaults, learner-navigation and sidebar-prefetch tests extend availability/scoped nav regressions. Mocked rendered/network fixtures are not runtime qualification. T7 focused six files passed 60 cases; final full run on unchanged app/unit code passed 1323 Node and 835 Vitest/172 files, no skips. Fix-round harness changes were verified by fresh types/focused audit lint/contracts/AST and33 HTTP tests, not another full 835 run.

`web/tests/e2e/responsibility-lifecycle.audit.ts` owns the actual desktop/Pixel 7 controlled browser workflow: six UI operations, real native HTTP/SQLite, original-stream pause under lost response/unreadable receipt, later original lookup/replay, cross-scope denial, manual board and actual backend restarts. Only disabled legacy shell resources are labelled fixture responses. Foreign HTTP/WS guard canaries hit an independent listener zero times. No canonical mocks/provider execution. [Evaluation guide](../../docs-for-user/responsibility-lifecycle-evaluation.md) supplies full commands and runtime limits. Existing `web/tests/generated-contracts.test.ts` covers A2 real CLI CRLF/read-only/generate preservation and substantive drift rejection; no content-normalization waiver.


## November 12, 2026 correction regressions

Rendered API/sync/page coverage exercises original-ID retention after unknown and legacy negative lookups, missing or delayed account notifications, fail-closed requests without qualification, title-only multiline/20-item revision, per-item edit/remove/add and all six translated catalogs. Native ASGI/SQLite covers the actual owner and authority checks. The desktop and emulated-mobile audit checks the real Next route with correct and mismatched reviewed conditions, real per-item editor names, a multiline accepted/revised scope and keyboard focus. See the [dated results, exact commands and limits](../egm/persistent-personal-agent/implementation/slice_01_results.md).


## Companion interaction C6 delta — 2026-11-14

The preceding text, the Slice 1 delta and the correction regressions remain unchanged.

`web/tests/e2e/companion.audit.ts` is the only companion browser audit: one scenario per project (`companion-desktop`, `companion-mobile`), itemised as `test.step` blocks. It drives real native login, the real Settings and utility handoff, the workspace panel, one real WebSocket start, the persisted session rows read through the authenticated sessions API and the same text in ordinary chat. The model leaf is deterministic test code; its output is test evidence only and maps to no responsibility outcome. It also checks: missing speech-to-text and text-to-speech reasons, zero requests under `/api/voice`, zero microphone prompts (a call-through counter on `getUserMedia`), zero canonical events stream and zero canonical command while the panel is open, focus order and return, workspace switch and account switch and return, login and denied routes for private content, hit-target sizes (Close and Send at least 44 CSS pixels, launcher), overlap and hit-testing at the project size and at the 200% equivalent narrow viewport, Chromium's safe-area inset override when this build offers it, a non-hardware visual-viewport height reduction, the saved and unsaved Settings toolbar beside the launcher, long German, Polish and Ukrainian labels without overflow, a Send followed at once by minimise and navigation before the gated physical write (no start frame, no engine turn, the text kept as the native unsent row), and real-Chromium IndexedDB facts for the ordinary composer's draft store: no write on a known-absent record, one revisioned compare-and-set save plus transfer on a real workspace switch, unpatched read of a legacy unversioned record, exact-receipt clear at admission, and no deletion after a same-text rewrite or a delete-and-recreate by a second document. Requests to origins other than the owned loopback origin are blocked and counted (required count zero); the Next development badge, which shares the launcher's corner only in development mode, is hidden for interaction and pictures. A projection answer of 503 (the native control bus is busy; the projection fails closed by design) is counted and recovered by a user-equivalent reload; the count is reported, not hidden.

Not covered by this audit: a physical keyboard or microphone, speech providers, remote cancellation, the Windows-qualified browser (evidence on this host is Chrome for Testing driven by the pinned Playwright 1.57.0, see the dated results), the denied-intermediate-route variant that needs a staged own-BIND handoff inside the few milliseconds before the page's own navigation, a Record hit target (the control is absent without speech-to-text), Cancel (the deterministic leaf finishes immediately) and failed or unknown IndexedDB restore.

Unit and contract suites for the same files remain Vitest/Node and are unchanged; mocked suites are not runtime qualification. Results and exact commands: [companion results](../egm/persistent-personal-agent/implementation/companion_interaction_results.md).

Observed: both companion projects passed with four engine turns each, zero outbound attempts, zero voice requests, zero microphone calls and zero canonical commands. The companion projection answered 503 transiently under the page's own concurrent load (two or three times per project) and the audit recovered by reload and reported the counts. Evidence is Linux, Chrome for Testing 153 and emulation, not the Windows-qualified browser or a physical device.

### C6 fix round 1 — 2026-11-14

Corrects the observed paragraph above; earlier bytes are unchanged. The audit no longer reloads to recover a busy projection (the page retries a 503 itself); the 503 answers are counted per project and the audit contains no reload recovery at all (the reported reload count is 0 by construction). Every non-2xx API answer is itemised by phase, method, path, status and detail and the run fails on anything unexplained: GET reads of paths no mounted router serves (each distinct path is probed after the scenario and must answer exactly `404 {"detail":"Not Found"}`), the projection 503, a capped legacy `workspace/resources` 400, and Bob's exact denials. A 401, 403 or 404 on a mounted route during Alice's flow fails. Every screenshot first requires a visible landmark of the real content (login form, loaded settings, dialog, transcript), so a blank or loading page cannot be recorded; logged-out and locked-account "no launcher" checks wait for the page's own content first. The audit also asserts that a model choice is required (empty choice with text keeps Send disabled; choosing the granted pair enables it). Console-error counts and their dominant kinds (browser logs of the legacy 404 reads) are reported per project. The recorded RED for the phase is structural (missing audit gives `expected 0`), not a behavioural RED of a product assertion.


## Slice 2 implementation delta — 2026-11-15

The preceding text, the Slice 1 delta and the companion paragraphs remain unchanged. This dated addition describes the planning-handoff web tests; the independent implementation review and results record are still being completed, and no pass count is recorded here.

New ownership: `web/tests/planning-handoff-model.test.ts` (pure node-runner validators: exact keys, literals, attempt status/close-basis pairs, plan shape and U2 values, and the `acceptView` parent-cut and handoff-version rules), `web/tests/planning-handoff-api.spec.ts` (scoped URL, credentials, reviewed-context header and `unsupported`/`denied`/failure classification), `web/tests/planning-handoff-section.spec.tsx` (rendered section: the 2 s polling floor, re-read after the feed advances the parent, stale marking on a failed refresh, replies discarded after a principal or selection change, the synthetic and not-adopted labels, the four ownership values, attempts with basis and usage, and no control) and the typed fixtures `web/tests/fixtures/planning-handoff.ts`. These are model and mocked-render tests, distinct from real browser and native-HTTP qualification. The four existing responsibility suites are not modified. A real-backend desktop and Pixel 7 browser audit (`web/tests/e2e/planning-handoff.audit.ts`) belongs to the plan's T8 and is not described or claimed here; nothing here is browser evidence for the section.


## Slice 3 implementation delta — 2026-11-16

The preceding text, the Slice 1 and Slice 2 deltas and the companion paragraphs remain unchanged. This dated addition describes the accounting web tests; the independent implementation review and the results record (`slice_03_results.md`) are still being completed, and no pass count is recorded here.

New ownership: `web/tests/responsibility-accounting-model.test.ts` (pure node-runner validators; two cases: `rejects extra keys and unknown units or reasons` covers exact keys, the three units in order, the closed `waiting`, `outcome` and `constraint` sets and the open/in-progress and constraint/waiting pairings, and `discards an older parent cut or lower revision` covers the `acceptView` parent-cut and `accounting_revision` rules) and `web/tests/responsibility-accounting-section.spec.tsx` (rendered section; three cases: `shows used, in use now, uncertain, set aside and remaining in plain language`, `explains each waiting reason without worker or lease words` and `loads its strings lazily and never reads more often than every 2 s`). Both suites build their own view fixtures from the design table, so they do not depend on the generated contract, and neither modifies a Slice 1 or Slice 2 suite; the four existing responsibility suites and the three planning-handoff suites run unmodified. These are model and mocked-render tests, distinct from real browser and native-HTTP qualification. The browser scenario (plan T7) exists as code: the `accounting-desktop` and `accounting-mobile` (Pixel 7, reduced motion) Playwright projects select only `web/tests/e2e/responsibility-accounting.audit.ts`, which `ui-audit` ignores, and hold one scenario each, `responsibility accounting shows used, in use, uncertain and remaining through a kill`. Against a real level 3 store, the real private listener and real worker processes started and SIGKILLed by the harness, it checks at every observation that the section shows Used, In use now, Uncertain, Set aside for recovery and Remaining for new work with consistent arithmetic, the try outcomes in plain language, no waiting reason drawn while a replacement attempt still fits, and no worker, lease, fence or payer vocabulary. The two projects share one store, so they sign in under different payers (desktop as `alice`, who shares `p_shared` with `bob`; Pixel 7 as `carol`, who has `p_solo`). It is run by the runner's `accounting-browser` phase ([runner phases](../tests/backend-tests.md)); no pass of it is recorded or claimed here, and nothing in this record is browser evidence for the accounting section. [Feature](features-responsibilities.md).


## Slice 3 review regressions — 2026-11-16

The existing accounting model/section tests now cover `setup` separately from shared capacity, including the visible setup explanation. The existing browser scenario validates all three constraint explanations and current-only shared-capacity wording when those states are present; its real kill/replacement scenario remains unchanged. Source coverage is distinct from an executed Linux browser gate; see [results](../egm/persistent-personal-agent/implementation/slice_03_results.md).

## Accounting audit request guard — 2026-11-23

`responsibility-accounting.audit.ts`, `planning-handoff.audit.ts` and `responsibility-lifecycle.audit.ts` now list `GET /api/study-reviews/availability`, the sidebar study-review availability read added to `SidebarNav` on 2026-11-21, among their exact-path disabled-shell GET fixtures. All three answer it with `{ enabled: false, can_prepare: false }` and the `x-evaluation-fixture: disabled-shell` header; any other method on that path still throws, and the final `forbidden` assertion and every other allowlist entry are unchanged. With this, `accounting-browser` passed both projects in each of two Linux runs ([H4 evidence](../egm/persistent-personal-agent/coworker-programme/WORK_COST.md#linux-2026-11-23)). In one Linux run each, the Slice 1 `browser` phase (`responsibilities-desktop` and `responsibilities-mobile`) passed both projects, and `handoff-browser` passed `handoff-desktop` but failed `handoff-mobile` before its request guard, because the `View Plan a study week · mobile` link was not found; that failure also occurred before this change and is not recorded as a pass. Chrome for Testing 153.0.8010.12 stood in for the pinned Chromium 143 in these runs.

## Planning handoff phone list return — 2026-11-23

The `handoff-mobile` failure above was a stale audit locator, not a product regression. Since `1699e29` (2026-11-21), a selected responsibility below the `lg` breakpoint (1024 px) hides the list and shows the detail pane with an **All responsibilities** return, as [features-responsibilities.md](features-responsibilities.md) records: "Small screens use a separate detail pane with a scoped list return." The audit's last change before that commit (`e14c386`, 2026-11-15) expected the `View <title>` row beside the open detail at every width. At 412 px the row is `display: none`, so the link was never exposed. `planning-handoff.audit.ts` now branches on viewport width below 1024 px. In its `parentUnchanged` check at the five checkpoints, it asserts that the row is hidden, takes the **All responsibilities** return and asserts that the exact `View <title>` row (exact accessible name, matching `data-responsibility-id`) contains **Waiting for execution support**. It then opens that row and checks the URL's `responsibility` and `dt_workspace`, the heading, the waiting banner and record version, and waits for the remounted handoff section's first read. Desktop asserts the same row in place, now with an exact name and the matching ID. No other assertion, request guard or fixture changed. With this, `handoff-browser` passed both projects in each of two Linux runs (2 expected, zero skipped, unexpected or flaky results per run), with the mobile run taking the list return at all five checkpoints. Chrome for Testing 153.0.8010.12 at `/opt/pw-browsers/chromium` stood in for the pinned Chromium 143, so qualification on the pinned build remains pending.

## Companion audit Linux replay — 2026-11-23

`companion-browser` failed both projects at base `fc14458` on Linux. Three causes surfaced in turn, each masking the next.

- **Composer status locator (stale audit).** Since `43c5ead` (2026-11-22), the shown Coworker reply carries **Keep my place**, whose save confirmation is a second `role="status"` region in the dialog, as [features-chat.md](features-chat.md) records: "**Keep my place** saves the current reading position in Chat or the shown reply in Coworker." The audit's `panel().getByRole('status')` then matched two elements. `companion.audit.ts` now reads the composer status as the dialog's `role="status"` element with an explicit `aria-live="polite"` (still strict: exactly one must match) at the Draft ready, Ready and Sending message checks. After promotion it also asserts that **Keep my place** is visible, that the dialog holds exactly two status regions and that the Keep my place status is empty.
- **Unrouted pilot reads (stale audit).** The plain companion fixture does not mount the study-review, Continue or learning-offer routers. The shell's `GET /api/learning-offers` (Inbox study suggestions, `d372af2`), `GET /api/continue` (Chat home Continue, `43c5ead`) and `GET /api/study-reviews/availability` (sidebar, `4ce974e`) therefore answer 404, and the audit failed them as new unmounted calls. They join the pinned unrouted list (now 16 paths); each is still probed after the scenario and must answer exactly `404 {"detail":"Not Found"}`. Every other non-2xx rule is unchanged.
- **German draft button overflow (product defect).** At 206 px, the 200% equivalent of the 412 px Pixel 7 project, the Coworker tracking action **Verantwortlichkeit entwerfen** spanned 37 to 193 px and left the dialog, because its single long word could not wrap. Both draft actions in `CompanionConversation.tsx` now add `h-auto max-w-full [overflow-wrap:anywhere]`, the pattern other responsibility buttons use. `companion-conversation.spec.tsx` asserts those classes on the rendered draft action and fails without the fix. The audit's overflow check now names each offending element in its failure message; the check itself is unchanged.

With these, `companion-browser` passed `companion-desktop` and `companion-mobile` in each of two packaged runs (2 expected, zero skipped, unexpected or flaky results per run). Chrome for Testing 153.0.8010.12 stood in for the pinned Chromium 143, so qualification on the pinned build remains pending.

**Confirmed logout window (Windows follow-up).** The packaged audit observed two protected shell paths returning native 401 responses between an explicit successful logout and the next successful login. Only main-page, same-origin GETs to `/api/settings/workspace/resources` or `/api/sessions/capabilities` started in that window qualify as expected logout denials, and the audit checks that the request has neither the native session cookie nor an Authorization header. It requires the native Bearer challenge and checks the unauthenticated reason when a response detail is available. Each project deliberately probes both routes from the signed-out page and verifies the exact 401 response. The negative checks for signed-in and foreign-scope requests retain their own rules. Both Chromium 143 packaged projects passed on Windows.

## Slice 4 test ownership — 2026-11-16

New focused suites are `web/tests/responsibility-effects-model.spec.ts`, `responsibility-effects-section.spec.tsx` and `responsibility-combined-accounting.spec.tsx`, with independent `fixtures/responsibility-effects.ts`. They cover closed typed parsing, exact decimal arithmetic and source conservation, permission-version inspectability, contextual inert review/decisions, stale suppression and opaque-ID original recovery; the existing v1.0 accounting suite remains a regression gate. `e2e/responsibility-effects.audit.ts` and the `effects-desktop`/`effects-mobile` Playwright projects exercise the real native backend and Windows harness, with desktop/Pixel 7 separated by synthetic payer/account. Pass counts, screenshots, failures and actual scope belong to [N4 results](../egm/persistent-personal-agent/implementation/slice_04_results.md), not to this file inventory.

The current four-suite focused gate contains 32 cases: complete inert historical payload/permission/digest and original decisions; bounded history and selected consumed-review attribution; current-selection refresh and stale historical reply suppression; zero-call neutral evidence wording across six locales; 101/200/201 catalogue bounds; planning-held slot totals/four-unit attribution; remaining-within-allowance and generic shared-capacity privacy. The recorded scoped run passed in 21.24 seconds, followed by scoped TypeScript, ESLint and locale parity/audit checks. This does not qualify the two real-backend browser cases, full frontend check/build or unchanged route budgets; those remain separately pending.

## I4 deterministic narration and Quiet tests

New focused suites exercise the real pure coordinator/receipt code and rendered
bridge boundaries with deterministic external media/network adapters:

- `explainer-speech-playback.spec.ts`: replacement, delayed requests/play promises,
  zero start, strict continuous ranges, natural end, seeking, short audio and errors.
- `explainer-narration-audio.spec.ts`: raw/prepared identity, decoded SHA-256,
  base64/media/budget bounds and receipt rejection before playback.
- `explainer-delivery-proof.spec.ts`: strict synthesis/attempt evidence,
  conservative paused restoration and explicit exit after policy revocation.
- `explainer-purpose.spec.ts`: ordinary/derived isolation and negotiated recovery
  directly into ERROR/DONE without SESSION.
- `explainer-policy.spec.ts`: fresh boundary authorization, request deadline,
  foreground polling bound, fail-closed revocation and no automatic resume.
- `explainer-render-ready.spec.tsx`: only committed authoritative settled concepts
  report display, with `next`, provisional and fallback paths excluded.
- `explainer-checkpoint-owner.spec.tsx`: deferred serialized CAS across identical
  prebatch drafts owned by different intents.
- `explainer-checkpoint-budget.spec.ts`: a fully verified 128-unit live batch whose
  receipt checkpoint exceeds 64 KiB retains progress and reports unavailable.
- `explainer-quiet-foundation.spec.tsx`: explicit binding, known default revision,
  historical-batch fencing, latest input, failed/stale retirement and delayed digest.
- `explainer-quiet-pipeline.spec.tsx`: actual `LessonUnits` commit through real
  derived runtime/ledger, strict speech validation and sequential concept delivery,
  using fake WebSocket/fetch/audio adapters rather than live providers.
- `explainer-autoplay-compatibility.spec.tsx`: global on/off × session unset/off/on
  × ordinary/legacy/Quiet/unsupported Interactive, preference preservation and
  consumed concise replies after mode exit.
- `explainer-recorder-exclusion.spec.tsx`: an old ordinary microphone permission
  cannot construct a recorder once Quiet revokes it.

Existing I1–I3 coordinator/bridge/checkpoint fixtures now carry simulated strict
receipts and exact attempt proofs where playback is intended to complete. These
fixtures establish deterministic delivery accounting, not provider pronunciation,
physical audio output or teaching quality.

## I5 focused evidence

New `explainer-little-aven.spec.tsx` exercises the actual coordinator/bridge with
the I2 ledger/pump and controlled history/admission/settlement ports. It covers
unknown A then B/C, exact displayed-answer narration, same-batch return, stale
scope/target reads and failed drain after mode exit. It uses no real media.

Existing reattach tests add strict failure, gated automatic expansion/retry,
history reuse and persisted pending-turn observation. Existing settlement tests
add cross-passage child binding and drain-without-replacement uncertainty.
Existing Quiet/follow-up/nested/selection/lazy-viewer tests are reused. Actual
executed commands and results belong to the I5 EGM implementation report; this
inventory alone does not assert passing tests or release/media evidence.

## I6 focused handoff evidence

Existing Little Aven integration tests add exact-job floating/panel handoff,
matching-action reverse presentation, stopped-view recovery and inactive-window
isolation from a later Quiet run. Existing selection-layer tests add stale account
preparation and readable text after narration failure, and check duplicate clicks.
The existing Quiet two-concept pipeline now traverses a guarded floating answer,
strict derived narration/audio receipt, same-player promotion, recap/full return
and completion without a next batch. It uses real clients/coordinator/CAS/receipt
code with controlled WebSocket/HTTP/media adapters; it is not acoustic or live
provider evidence. Its lazy floating view is explicitly held until the child
answer completes, proving narration does not start before display. The fixture
awaits that real module's load and React commit before the narration wait, so
cold module transformation is not charged to the pipeline's assertion deadline.
All narration, receipt, handoff and progress assertions retain their original
timeouts. Actual commands/results belong to the I6 EGM report.

## I7 bounded recorder evidence

`voice-recorder.spec.tsx` uses controlled permission, media and HTTP adapters to
check cancelled late permission, aborted STT with obsolete success/failure after
a newer recording, permission-denial recovery and ordinary transcript delivery,
and unmount without uploading a discarded clip. The existing Quiet recorder
exclusion, playback, autoplay, policy and shared pipeline tests remain reusable.
These are simulated lifecycle checks, not real microphone, provider, hands-free,
echo or acoustic evidence. S-VOICE status belongs to the I7 EGM spike report.

## I8 viewer activation regression

`selection-answer-focus.spec.tsx` models a real browser's refusal to focus hidden
nodes, reproducing the desktop floating window's initial hidden placement
commit. Under StrictMode it requires focus after visible placement, preserves
outside focus across repositioning, and checks immediate mobile-sheet focus.
Mobile-to-desktop cases model transient-hidden subtree focus loss and require
inside/outside focus to survive the breakpoint without hiding or refocusing.
The existing selection learning layer suite retains dismissal/return coverage.

`selection-tutor-reattach.spec.tsx` renders the real panel under StrictMode and
delivers its first selection request through the imperative ref, matching a lazy
panel's queued action. The existing stored answer must open after effect replay,
and a lookup resolved after actual unmount must not load history or send a turn.

`ChatWorkspace.smoke.spec.tsx` starts the real Quiet foundation through the
composer and models App Router's first-session remount. Binding the first server
ID must preserve the live Quiet controls and owner; an actual later remount with
the stored request intent must remain silent. `chat-route-session.spec.tsx`
checks pathname changes while route parameters are stale, return to `/chat`,
encoded session IDs and rejection of malformed or non-chat paths.

`explainer-workspace-delivery.spec.tsx` sends normal SESSION/content/result/DONE
frames through the real runtime, adapter, ChatWorkspace, ChatMessageList and
LessonUnits. Only a completed, persisted displayed root may write a checkpoint
and start exact-source derived narration; failed/cancelled roots remain text.
Missing, empty and unknown DONE status also remain text even when RESULT says
completed, preserving the distinction from ordinary runtime fallback status.
A stale terminal cannot replace the current assistant's terminal identity. The
fixture supplies no message-history DONE or synthetic render-ready receipt.

`explainer-narration-retirement.spec.ts` exercises Home narration, repeated
explicit retirement and subsequent child narration against a strict per-submit
retirement-ID fence. The existing full Quiet pipeline uses the same conflict
rule, so a second retirement ID cannot silently pass its mocked HTTP boundary.

## Lesson figure browser journey

`tests/e2e/figure-journeys.audit.ts` is a separate Playwright project
(`figure-journeys`), excluded from the general UI audit. Run from `web/` with
`node scripts/e2e-fixture-stack.mjs --figures`. The flag turns
`DEEPTUTOR_LESSON_FIGURES` on inside the throwaway stack and runs
`tests/e2e/fixtures/figure-seed.py`. That script seeds two stored lessons
through `deeptutor.testing.figure_seed`: the stepped roles flow
`valid_steps_with_roles` and the stepped exchange `valid_lanes_steps_tcp`, both
from the shared validator fixture. It passes their session ids to Playwright in
`E2E_FIGURE_SESSIONS`. No model call draws a figure, and the spec is skipped
without the variable.

The nine cases check:
- **Keyboard stepping:** Tab to "Step through", then Enter through steps 1 to 3 and back to the complete figure. Focus stays on Next, and the node counts per step are 3, 4, 6.
- **Exchange and Ask:** arrow direction from sender to recipient, the text version, and an Ask question that reaches the Little Aven thread outside the figure.
- **Small screens:** at 320, 768 and 1280 px, no page-level horizontal scroll, and every figure button, summary, select and textarea is at least 44 x 44 px (A11Y-7).
- **Contrast:** at least 4.5:1 for the drawing (all `currentColor`), the text version and the step status, in the light, dark, snow and glass themes (A11Y-5). Backgrounds are composited from computed styles, ignoring backdrop blur.

## F19 opt-in Quiet browser journey

`tests/e2e/explainer-journeys.audit.ts` is a separate, default-off Playwright
project, excluded from the general UI audit. Run from `web/` with
`node scripts/e2e-fixture-stack.mjs --explainer`. Its two scripted cases submit a
typed question during derived generation or native playback after floating
promotion. Both complete Home A, interrupt B, preserve the child thread/player
through promotion, Close back to recap then full B, and require explicit Continue
before another concise batch. They check exact source/answer identities and
hashes, strict synthesis receipts, per-submit retirement identity, persisted
whole progress, silent reload and zero microphone calls. Evidence is attached
to the Playwright result on both success and failure.

The test-only `fixtures/explainer-server.py` refuses missing opt-in switches,
non-temporary homes and missing local nonce before importing the application.
It scripts only the existing model/completion/TTS ports; it does not supply
display, completion or delivery receipts. The browser uses native Audio with
silent PCM at 4x, making this control/transport evidence, not acoustic delivery,
pronunciation or teaching-quality evidence. Run results remain pending until
the opt-in command actually executes; file presence alone establishes no pass.
The fixture explicitly excludes background starter-chip and ask-hint tasks
through a context-local wrapper of the existing task scope and `llm.complete`;
it delegates every other scope, including title work, unchanged. These two
non-teaching exclusions are reported by fixture status and checked by the
journey, while ordinary/typed narration content remains as declared above.
Before explicit Quiet start, the browser waits up to 30 seconds for finite
initial GET fetch/XHR API requests, excluding task-board SSE, followed by a
500 ms quiet window and two animation frames. It does not relax the live
two-second policy deadline or four-second revocation bound. Evidence records
normal policy/checkpoint request start, response, completion/failure and bounded
status fields, plus public Quiet status/Resume state changes. These observers
make policy disarm distinguishable from checkpoint failure without private
coordinator callbacks or manufactured authorization/delivery proof.

The scripted backend also holds the marked root's existing post-DONE title
hook for 1,800 ms before delegating the normal fixture fallback, with one wrapper
per runtime. It leaves lease/fencing behavior untouched. The permanent journey
requires an actual correlated retryable pre-admission `active_turn_conflict`,
then the application's same-ID/same-canonical-payload retry. Before interruption,
Home A/B requires exactly two logical starts and two completion calls, with one
admitted turn each. Later canceled requests may remain unadmitted or stop before
the completion port; each admitted ID still has at most one turn/call, while a
completed derived turn requires its matching call. Call identity is read from
the existing usage context; Continue/Stop is outside the exact initial budget.
Wire attempts, logical starts, admitted turns and fixture completion records are
separate, so busy cannot hide another failure. Other protocol/generation
errors remain fatal. No held-title pass is claimed until the strengthened
browser cases execute against the final client artifact.
