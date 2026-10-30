# Web test layout

## Overview

Names/layout and runner configuration only. Test implementations were not read or executed, and filenames do not establish behavioral coverage.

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
- `web/tests/reading-turn-state.test.ts`.
- `web/tests/reading-v2-surface.test.ts`.
- `web/tests/reading-video-sources.test.ts`.
- `web/tests/reading-w3c-annotations.test.ts`.
- `web/tests/reading-web-markdown.test.ts`.
- `web/tests/reasoning-effort.test.ts`.
- `web/tests/reconnecting-websocket.test.ts`.
- `web/tests/reply-language-save.test.ts`.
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
- `web/tests/e2e/learning-progress.audit.ts`.
- `web/tests/e2e/multi-worker-turns.audit.ts`.
- `web/tests/e2e/pdf-reading-resize.audit.ts`.
- `web/tests/e2e/reading-citation-material.audit.ts`.
- `web/tests/e2e/reading-location-history.audit.ts`.
- `web/tests/e2e/reading-w3c-annotations.audit.ts`.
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
- `[web/playwright.config.ts:SERIAL_MODE]` maps PW_SERIAL=1 to one worker/nonparallel mode. Config forbids only in CI, retries twice in CI, HTML/list reporting, first-retry traces and environment-derived base URL. Projects: ui-audit; critical-turns; multi-worker-turns-desktop/mobile; epub-reader-chromium/webkit. Project `lesson-journeys` (`tests/e2e/lesson-journeys.audit.ts`) runs on the deterministic model fixture: `node scripts/e2e-fixture-stack.mjs` creates a temporary `DEEPTUTOR_HOME`, starts the backend on loopback with `DEEPTUTOR_TURN_E2E_FIXTURE=1` and the Next dev server, runs the project, then tears everything down. The spec is skipped unless the variable is `1`, and `ui-audit` ignores it.

### Lesson experience tests (PR1)

- **Node:test:** `tests/selection-tutor.test.ts`, covering the unit fields, key stability and `findExplorationForSelection`.
- **Vitest:** `tests/selection-tutor-reattach.spec.tsx`. Reopening the same selection, including after a remount, reuses the existing `followupSessionId` with no duplicate; the `off_branch` and `source_deleted` banners render correctly.
- **Playwright `lesson-journeys`, through `scripts/e2e-fixture-stack.mjs`, with the explorations flag on inside the throwaway stack only:**
  - smoke;
  - E2E-1: `turn_status=completed`;
  - E2E-4: after a reload, the same thread is reopened, exactly one thread exists, `source_present`, and the lesson keeps one reply;
  - E2E-6: a cancelled reply is stored partially with `turn_status=cancelled`.

### Lesson reader tests (PR2)

- **Vitest:** `tests/lesson-units-render.spec.tsx` (units render with `data-unit-id`; malformed and `fallback` metadata render whole; no explore button on `next`; explore disabled while streaming; roving focus; AT16 text equality; `ChatMessageList` uses units only when `lessonReader` is set). `tests/lesson-units-reconcile.spec.tsx` (match keeps DOM nodes, differing ids rebuild, focus follows the offset, no explore from provisional units).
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

### Learning-action tests (Slice 2, spec/egm/concepts_brief.md)

- **Vitest:** `tests/selection-learning-layer.spec.tsx` — actions fit the selection (Derive only for a whole formula) and Ask stays; selecting sends nothing and a live reply disables actions with a linked reason; Analogy then Example run in one thread with the latest answer in the window, "Earlier answers in Little Aven: 1" and the side-panel hand-off; a stored thread is continued (its session id is sent) instead of a second one; a failed lookup and a refused turn both show an alert, and Try again repeats the action; Escape order and focus return; a second action while answering is disabled with its reason. `tests/lazy-session-viewer-panel.spec.tsx` covers queueing `prepareSelectionTutorTab` and `revealTab`.
- **Node:test:** `tests/selection-actions.test.ts` (formula rule, action order, the action in the tutor context but not in the thread key); `tests/learning-content-tokens.test.ts` (every learning-content token pair meets 4.5:1 text / 3:1 non-text in cream, dark, snow and glass, with translucent glass tokens composited over `--popover`/`--card` and over each glass backdrop colour; no prose styling).
- **Playwright (fixture):** E2E-10 — select a passage (nothing is generated), Analogy in the floating window (the fixture answers with its analogy script only when the server's analogy instruction reached the model), Escape keeps the conversation and reading position, Example on the same passage shows the latest answer with the earlier one counted, one exploration thread with stored labels and `metadata.selection_action`, then "Continue in Little Aven" shows both answers in the side panel and continues the same thread. E2E-10b — at 390×844 the menu and the answer are bottom sheets. The fixture stack sets `DEEPTUTOR_LESSON_SELECTION_ACTIONS=1`, so E2E-3, E2E-4 and E2E-7 reach "Ask Little Aven" through the menu.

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
