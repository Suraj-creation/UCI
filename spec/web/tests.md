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
- `[web/playwright.config.ts:SERIAL_MODE]` maps PW_SERIAL=1 to one worker/nonparallel mode. Config forbids only in CI, retries twice in CI, HTML/list reporting, first-retry traces and environment-derived base URL. Projects: ui-audit; critical-turns; multi-worker-turns-desktop/mobile; epub-reader-chromium/webkit.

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

## Slice 4 test ownership — 2026-11-16

New focused suites are `web/tests/responsibility-effects-model.spec.ts`, `responsibility-effects-section.spec.tsx` and `responsibility-combined-accounting.spec.tsx`, with independent `fixtures/responsibility-effects.ts`. They cover closed typed parsing, exact decimal arithmetic and source conservation, permission-version inspectability, contextual inert review/decisions, stale suppression and opaque-ID original recovery; the existing v1.0 accounting suite remains a regression gate. `e2e/responsibility-effects.audit.ts` and the `effects-desktop`/`effects-mobile` Playwright projects exercise the real native backend and Windows harness, with desktop/Pixel 7 separated by synthetic payer/account. Pass counts, screenshots, failures and actual scope belong to [N4 results](../egm/persistent-personal-agent/implementation/slice_04_results.md), not to this file inventory.

The current four-suite focused gate contains 32 cases: complete inert historical payload/permission/digest and original decisions; bounded history and selected consumed-review attribution; current-selection refresh and stale historical reply suppression; zero-call neutral evidence wording across six locales; 101/200/201 catalogue bounds; planning-held slot totals/four-unit attribution; remaining-within-allowance and generic shared-capacity privacy. The recorded scoped run passed in 21.24 seconds, followed by scoped TypeScript, ESLint and locale parity/audit checks. This does not qualify the two real-backend browser cases, full frontend check/build or unchanged route budgets; those remain separately pending.
