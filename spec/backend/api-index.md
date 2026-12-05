# API and multi-user boundaries

## Overview

The source declares **686 explicit mounted registrations: 677 HTTP method/path pairs and 9 WebSocket endpoints**, with no duplicate method/path identity in the static inventory. Counts include the five dynamic plugin-dispatch methods and the knowledge-base `/list` alias hidden from OpenAPI. Counts exclude framework-generated docs/OpenAPI routes and do not enumerate dynamically installed plugin-internal routes. [Main lifecycle](api-main.md) owns initialization, middleware and direct health endpoints.

## Subdirectories & Boundaries

- [Main application, lifecycle and server](api-main.md).
- [Wire schemas and contract exporter](api-contracts.md).
- [Progress/task utility adapters](api-utils.md).
- [Multi-user identity and scope](multi-user.md).
- [agent_config](api-agent_config.md) — 2 mounted registrations.
- [attachments](api-attachments.md) — 1 mounted registrations.
- [auth](api-auth.md) — 29 mounted registrations.
- [book](api-book.md) — 34 mounted registrations.
- [capabilities](api-capabilities.md) — 1 mounted registrations.
- [capabilities_settings](api-capabilities_settings.md) — 2 mounted registrations.
- [co_writer](api-co_writer.md) — 14 mounted registrations.
- [courses](api-courses.md) — 10 mounted registrations.
- [dashboard](api-dashboard.md) — 7 mounted registrations.
- [file_library](api-file_library.md) — 8 mounted registrations.
- [file_preview](api-file_preview.md) — 2 mounted registrations.
- [imports](api-imports.md) — 2 mounted registrations.
- [knowledge](api-knowledge.md) — 87 mounted registrations.
- [learning_journal](api-learning_journal.md) — 1 mounted registrations.
- [marginnote4](api-marginnote4.md) — 6 mounted registrations.
- [mastery_path](api-mastery_path.md) — 29 mounted registrations.
- [learning offers](api-learning-offers.md) — 3 native adult pilot HTTP registrations.
- [mcp_settings](api-mcp_settings.md) — 5 mounted registrations.
- [memory](api-memory.md) — 27 mounted registrations.
- [multi_user](api-multi_user.md) — 19 mounted registrations.
- [notebook](api-notebook.md) — 14 mounted registrations.
- [outputs](api-outputs.md) — 2 mounted registrations.
- [partner_groups](api-partner_groups.md) — 22 mounted registrations.
- [partners](api-partners.md) — 49 mounted registrations.
- [personas](api-personas.md) — 5 mounted registrations.
- [plugins](api-plugins.md) — 18 mounted registrations.
- [practice](api-practice.md) — 9 mounted registrations.
- [question](api-question.md) — 2 mounted registrations.
- [question_notebook](api-question_notebook.md) — 15 mounted registrations.
- [quiz_judge](api-quiz_judge.md) — 1 mounted registrations.
- [reading](api-reading.md) — 55 mounted registrations.
- [reading_extensions](api-reading_extensions.md) — 5 mounted registrations.
- [sessions](api-sessions.md) — 18 mounted registrations.
- [settings](api-settings.md) — 74 mounted registrations.
- [skills](api-skills.md) — 12 mounted registrations.
- [space_cli_apps](api-space_cli_apps.md) — 5 mounted registrations.
- [space_mcp](api-space_mcp.md) — 8 mounted registrations.
- [subagents](api-subagents.md) — 9 mounted registrations.
- [system](api-system.md) — 11 mounted registrations.
- [task_board](api-task_board.md) — 7 mounted registrations.
- [tools](api-tools.md) — 1 mounted registrations.
- [unified_ws](api-unified_ws.md) — 1 mounted registrations.
- [video_learning](api-video_learning.md) — 26 mounted registrations.
- [visualizers](api-visualizers.md) — 7 mounted registrations.
- [voice](api-voice.md) — 2 mounted registrations.
- [workspace](api-workspace.md) — 23 mounted registrations.

## Shared auth interpretation

- `[deeptutor/api/main.py:_auth]` means `Depends(require_learning_surface)`, not merely a login requirement. `[deeptutor/api/routers/auth.py:require_learning_surface]` first uses `[deeptutor/api/routers/auth.py:require_auth]` and then enforces the learning-account route/surface policy using the effective mounted template and method. `[deeptutor/api/main.py:_admin]` means `Depends(require_admin)`.
- `[deeptutor/api/routers/auth.py:require_auth]` selects bearer header before `dt_token` cookie, validates the token when auth is enabled, and installs user/workspace scope. Disabled auth still installs local-admin context. `[deeptutor/api/routers/auth.py:require_admin]` rejects non-admins with 403 when auth is enabled.
- Router/handler dependencies add to inherited mount requirements. A public mount is not a claim that every endpoint is public. Local policy/scope calls in the table show helpers reached through local functions, not independently inferred permission rules. Branches and imported guard internals remain defined by their cited implementations.
- `[deeptutor/api/routers/auth.py:ws_require_auth]` runs before WebSocket accept, takes query `token` or the auth cookie, and closes with 4001 for authentication failure or 4004 for invalid workspace selection. Handlers reset the installed user context during cleanup. WebSocket routes are not secured by HTTP `Request` dependencies.
- MarginNote device sync/heartbeat validate device bearer credentials via `[deeptutor/api/routers/marginnote4.py:_auth_device]`; pairing/management declare session dependencies. Plugin catch-all dependencies call `[deeptutor/api/routers/plugins.py:_authenticate_plugin_route]` and honor the matched plugin route policy. Per-owner MCP/CLI/Partners helpers and resource checks must be interpreted with the handler, not a blanket router label.
- Framework-generated `/openapi.json`, `/docs`, `/docs/oauth2-redirect`, and `/redoc` use the unoverridden FastAPI defaults. They are generated by the framework, not explicit source handler declarations, and are outside the table count. No backend `app.mount` or router `.mount` call exists in the API source snapshot; file delivery is handled by explicit routes.

## Complete HTTP and WebSocket route table

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/` | `[deeptutor/api/main.py:root]` | No auth dependency or local guard call declared; see endpoint behavior. |
| GET | `/api/agent-config/agents` | `[deeptutor/api/routers/agent_config.py:get_agent_config]` | mount: `require_learning_surface` |
| GET | `/api/agent-config/agents/{agent_type}` | `[deeptutor/api/routers/agent_config.py:get_single_agent_config]` | mount: `require_learning_surface` |
| GET | `/api/auth/avatar/{user_id}` | `[deeptutor/api/routers/auth.py:get_avatar_image]` | handler: `require_auth` |
| POST | `/api/auth/device-login` | `[deeptutor/api/routers/auth.py:device_login]` | local policy/scope calls: `_require_builtin_device_auth` |
| POST | `/api/auth/device/heartbeat` | `[deeptutor/api/routers/auth.py:device_heartbeat]` | handler: `require_auth`; local policy/scope calls: `heartbeat_device_credential` |
| GET | `/api/auth/devices` | `[deeptutor/api/routers/auth.py:list_devices]` | handler: `require_admin`; local policy/scope calls: `_require_builtin_device_auth`, `list_device_credentials` |
| POST | `/api/auth/devices` | `[deeptutor/api/routers/auth.py:issue_device]` | handler: `require_admin`; local policy/scope calls: `_require_builtin_device_auth`, `issue_device_credential`, `log_admin_action` |
| DELETE | `/api/auth/devices/{device_credential_id}` | `[deeptutor/api/routers/auth.py:revoke_device]` | handler: `require_admin`; local policy/scope calls: `_require_builtin_device_auth`, `log_admin_action`, `revoke_device_credential` |
| GET | `/api/auth/is_first_user` | `[deeptutor/api/routers/auth.py:check_is_first_user]` | No auth dependency or local guard call declared; see endpoint behavior. |
| POST | `/api/auth/login` | `[deeptutor/api/routers/auth.py:login]` | local policy/scope calls: `_require_private_frontend` |
| POST | `/api/auth/logout` | `[deeptutor/api/routers/auth.py:logout]` | No auth dependency or local guard call declared; see endpoint behavior. |
| GET | `/api/auth/openai-codex/callback` | `[deeptutor/api/routers/auth.py:receive_codex_oauth_callback]` | local policy/scope calls: `deliver_codex_oauth_callback` |
| GET | `/api/auth/profile` | `[deeptutor/api/routers/auth.py:get_profile]` | handler: `require_auth`; local policy/scope calls: `_require_profile_identity` |
| PUT | `/api/auth/profile` | `[deeptutor/api/routers/auth.py:update_profile]` | handler: `require_auth`; local policy/scope calls: `_require_profile_identity` |
| DELETE | `/api/auth/profile/avatar` | `[deeptutor/api/routers/auth.py:remove_avatar]` | handler: `require_auth`; local policy/scope calls: `_require_profile_identity` |
| PUT | `/api/auth/profile/avatar` | `[deeptutor/api/routers/auth.py:upload_avatar]` | handler: `require_auth`; local policy/scope calls: `_require_profile_identity` |
| GET | `/api/auth/profile/learner-profile` | `[deeptutor/api/routers/auth.py:get_current_learner_profile]` | handler: `require_auth`; local policy/scope calls: `_require_local_learner` |
| PUT | `/api/auth/profile/learner-profile` | `[deeptutor/api/routers/auth.py:put_current_learner_profile]` | handler: `require_auth`; local policy/scope calls: `_require_local_learner` |
| POST | `/api/auth/register` | `[deeptutor/api/routers/auth.py:register]` | local policy/scope calls: `_require_private_frontend` |
| POST | `/api/auth/session-handoff` | `[deeptutor/api/routers/auth.py:create_session_handoff]` | handler: `require_auth`; local policy/scope calls: `_require_private_frontend` |
| POST | `/api/auth/session-handoff/complete` | `[deeptutor/api/routers/auth.py:complete_session_handoff]` | No auth dependency or local guard call declared; see endpoint behavior. |
| POST | `/api/auth/session-handoff/exchange` | `[deeptutor/api/routers/auth.py:exchange_session_handoff]` | No auth dependency or local guard call declared; see endpoint behavior. |
| GET | `/api/auth/status` | `[deeptutor/api/routers/auth.py:auth_status]` | local policy/scope calls: `AuthStatusResponse` |
| GET | `/api/auth/users` | `[deeptutor/api/routers/auth.py:get_users]` | handler: `require_admin` |
| POST | `/api/auth/users` | `[deeptutor/api/routers/auth.py:admin_create_user]` | handler: `require_admin`; local policy/scope calls: `_create_admin_user`, `learner_grant`, `save_grant` |
| POST | `/api/auth/users/batch-delete` | `[deeptutor/api/routers/auth.py:batch_remove_users]` | handler: `require_admin`; local policy/scope calls: `_delete_admin_user` |
| POST | `/api/auth/users/import` | `[deeptutor/api/routers/auth.py:admin_import_users]` | handler: `require_admin`; local policy/scope calls: `AdminCreateUserRequest`, `_create_admin_user`, `learner_grant`, `save_grant` |
| DELETE | `/api/auth/users/{username}` | `[deeptutor/api/routers/auth.py:remove_user]` | handler: `require_admin`; local policy/scope calls: `_delete_admin_user` |
| GET | `/api/auth/users/{username}/learner-profile` | `[deeptutor/api/routers/auth.py:get_learner_profile]` | handler: `require_admin` |
| PUT | `/api/auth/users/{username}/learner-profile` | `[deeptutor/api/routers/auth.py:put_learner_profile]` | handler: `require_admin`; local policy/scope calls: `log_admin_action` |
| PUT | `/api/auth/users/{username}/role` | `[deeptutor/api/routers/auth.py:update_user_role]` | handler: `require_admin` |
| GET | `/api/books` | `[deeptutor/api/routers/book.py:list_books]` | mount: `require_learning_surface`; local policy/scope calls: `accessible_books` |
| POST | `/api/books` | `[deeptutor/api/routers/book.py:create_book]` | mount: `require_learning_surface` |
| GET | `/api/books/block-types` | `[deeptutor/api/routers/book.py:block_types]` | mount: `require_learning_surface` |
| POST | `/api/books/change-block-type` | `[deeptutor/api/routers/book.py:change_block_type]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `resolve_book` |
| POST | `/api/books/compile-page` | `[deeptutor/api/routers/book.py:compile_page]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `resolve_book` |
| POST | `/api/books/confirm-proposal` | `[deeptutor/api/routers/book.py:confirm_proposal]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `resolve_book` |
| POST | `/api/books/confirm-spine` | `[deeptutor/api/routers/book.py:confirm_spine]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `resolve_book` |
| POST | `/api/books/deep-dive` | `[deeptutor/api/routers/book.py:deep_dive]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `resolve_book` |
| POST | `/api/books/delete-block` | `[deeptutor/api/routers/book.py:delete_block]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `resolve_book` |
| GET | `/api/books/estimate-basis` | `[deeptutor/api/routers/book.py:estimate_basis]` | mount: `require_learning_surface` |
| GET | `/api/books/health` | `[deeptutor/api/routers/book.py:health_check]` | mount: `require_learning_surface` |
| POST | `/api/books/insert-block` | `[deeptutor/api/routers/book.py:insert_block]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `resolve_book` |
| POST | `/api/books/move-block` | `[deeptutor/api/routers/book.py:move_block]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `resolve_book` |
| POST | `/api/books/page-chat-session` | `[deeptutor/api/routers/book.py:set_page_chat_session]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `resolve_book` |
| POST | `/api/books/pause` | `[deeptutor/api/routers/book.py:pause_book]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `resolve_book` |
| POST | `/api/books/progress/bookmark` | `[deeptutor/api/routers/book.py:toggle_bookmark]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `resolve_book` |
| POST | `/api/books/progress/visit` | `[deeptutor/api/routers/book.py:mark_visited]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `resolve_book` |
| POST | `/api/books/quiz-attempt` | `[deeptutor/api/routers/book.py:quiz_attempt]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `resolve_book` |
| POST | `/api/books/rebuild` | `[deeptutor/api/routers/book.py:rebuild_book]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `resolve_book` |
| POST | `/api/books/regenerate-block` | `[deeptutor/api/routers/book.py:regenerate_block]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `resolve_book` |
| POST | `/api/books/resume` | `[deeptutor/api/routers/book.py:resume_book]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `resolve_book` |
| POST | `/api/books/supplement` | `[deeptutor/api/routers/book.py:supplement]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `resolve_book` |
| POST | `/api/books/update-block` | `[deeptutor/api/routers/book.py:update_block]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `resolve_book` |
| DELETE | `/api/books/{book_id}` | `[deeptutor/api/routers/book.py:delete_book]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `remove_book_permission_overrides`, `resolve_book` |
| GET | `/api/books/{book_id}` | `[deeptutor/api/routers/book.py:get_book]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `resolve_book` |
| GET | `/api/books/{book_id}/export` | `[deeptutor/api/routers/book.py:export_book]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `resolve_book` |
| GET | `/api/books/{book_id}/health` | `[deeptutor/api/routers/book.py:book_health]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `resolve_book` |
| GET | `/api/books/{book_id}/learning-captures` | `[deeptutor/api/routers/book.py:list_learning_captures]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `resolve_book` |
| POST | `/api/books/{book_id}/learning-captures` | `[deeptutor/api/routers/book.py:create_learning_capture]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `resolve_book` |
| PATCH | `/api/books/{book_id}/learning-captures/{capture_id}` | `[deeptutor/api/routers/book.py:update_learning_capture]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `resolve_book` |
| GET | `/api/books/{book_id}/pages/{page_id}` | `[deeptutor/api/routers/book.py:get_page]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `resolve_book` |
| POST | `/api/books/{book_id}/refresh-fingerprints` | `[deeptutor/api/routers/book.py:refresh_fingerprints]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `resolve_book` |
| GET | `/api/books/{book_id}/spine` | `[deeptutor/api/routers/book.py:get_spine]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `resolve_book` |
| GET | `/api/capabilities/registered` | `[deeptutor/api/routers/capabilities.py:list_registered_capabilities]` | mount: `require_learning_surface` |
| GET | `/api/capabilities/settings` | `[deeptutor/api/routers/capabilities_settings.py:get_capabilities_settings_endpoint]` | mount: `require_learning_surface` |
| PUT | `/api/capabilities/settings` | `[deeptutor/api/routers/capabilities_settings.py:put_capabilities_settings]` | mount: `require_learning_surface` |
| GET | `/api/courses` | `[deeptutor/api/routers/courses.py:list_courses]` | mount: `require_learning_surface` |
| POST | `/api/courses` | `[deeptutor/api/routers/courses.py:create_course]` | mount: `require_learning_surface` |
| GET | `/api/courses/resource-candidates` | `[deeptutor/api/routers/courses.py:list_resource_candidates]` | mount: `require_learning_surface` |
| DELETE | `/api/courses/{course_id}` | `[deeptutor/api/routers/courses.py:delete_course]` | mount: `require_learning_surface` |
| PATCH | `/api/courses/{course_id}` | `[deeptutor/api/routers/courses.py:update_course]` | mount: `require_learning_surface` |
| POST | `/api/courses/{course_id}/resources` | `[deeptutor/api/routers/courses.py:attach_course_resource]` | mount: `require_learning_surface` |
| DELETE | `/api/courses/{course_id}/resources/{resource_id}` | `[deeptutor/api/routers/courses.py:detach_course_resource]` | mount: `require_learning_surface` |
| GET | `/api/courses/{course_id}/state` | `[deeptutor/api/routers/courses.py:get_course_state]` | mount: `require_learning_surface` |
| PUT | `/api/courses/{course_id}/syllabus` | `[deeptutor/api/routers/courses.py:set_course_syllabus]` | mount: `require_learning_surface` |
| PATCH | `/api/courses/{course_id}/syllabus/{unit_id}` | `[deeptutor/api/routers/courses.py:update_syllabus_unit]` | mount: `require_learning_surface` |
| GET | `/api/dashboard/learning-index` | `[deeptutor/api/routers/dashboard.py:get_learning_index]` | mount: `require_learning_surface`; local policy/scope calls: `learning_surface_allowed` |
| GET | `/api/dashboard/learning-library/{kind}` | `[deeptutor/api/routers/dashboard.py:get_learning_library]` | mount: `require_learning_surface` |
| GET | `/api/dashboard/recent` | `[deeptutor/api/routers/dashboard.py:get_recent_activities]` | mount: `require_learning_surface` |
| GET | `/api/dashboard/source-library/{kind}` | `[deeptutor/api/routers/dashboard.py:get_source_library]` | mount: `require_learning_surface` |
| GET | `/api/dashboard/suggestions` | `[deeptutor/api/routers/dashboard.py:get_starter_suggestions]` | mount: `require_learning_surface` |
| POST | `/api/dashboard/suggestions/refresh` | `[deeptutor/api/routers/dashboard.py:refresh_starter_suggestions]` | mount: `require_learning_surface` |
| GET | `/api/dashboard/{entry_id}` | `[deeptutor/api/routers/dashboard.py:get_activity_entry]` | mount: `require_learning_surface` |
| GET | `/api/documents` | `[deeptutor/api/routers/co_writer.py:list_documents]` | mount: `require_learning_surface` |
| POST | `/api/documents` | `[deeptutor/api/routers/co_writer.py:create_document]` | mount: `require_learning_surface` |
| POST | `/api/documents/actions/automark` | `[deeptutor/api/routers/co_writer.py:auto_mark_text]` | mount: `require_learning_surface`; local policy/scope calls: `PermissionError`, `has_capability_access`, `redacted_model_access` |
| POST | `/api/documents/actions/edit` | `[deeptutor/api/routers/co_writer.py:edit_text]` | mount: `require_learning_surface`; local policy/scope calls: `PermissionError`, `has_capability_access`, `redacted_model_access` |
| POST | `/api/documents/actions/edit-react` | `[deeptutor/api/routers/co_writer.py:edit_text_react]` | mount: `require_learning_surface`; local policy/scope calls: `PermissionError`, `has_capability_access`, `redacted_model_access` |
| POST | `/api/documents/actions/edit-react/stream` | `[deeptutor/api/routers/co_writer.py:edit_text_react_stream]` | mount: `require_learning_surface`; local policy/scope calls: `PermissionError`, `has_capability_access`, `redacted_model_access` |
| POST | `/api/documents/export/docx` | `[deeptutor/api/routers/co_writer.py:export_docx]` | mount: `require_learning_surface` |
| GET | `/api/documents/history` | `[deeptutor/api/routers/co_writer.py:get_history]` | mount: `require_learning_surface` |
| GET | `/api/documents/history/{operation_id}` | `[deeptutor/api/routers/co_writer.py:get_operation]` | mount: `require_learning_surface` |
| POST | `/api/documents/import/docx` | `[deeptutor/api/routers/co_writer.py:import_docx]` | mount: `require_learning_surface` |
| GET | `/api/documents/tool-calls/{operation_id}` | `[deeptutor/api/routers/co_writer.py:get_tool_call]` | mount: `require_learning_surface` |
| DELETE | `/api/documents/{doc_id}` | `[deeptutor/api/routers/co_writer.py:delete_document]` | mount: `require_learning_surface` |
| GET | `/api/documents/{doc_id}` | `[deeptutor/api/routers/co_writer.py:get_document]` | mount: `require_learning_surface` |
| PUT | `/api/documents/{doc_id}` | `[deeptutor/api/routers/co_writer.py:update_document]` | mount: `require_learning_surface` |
| GET | `/api/file-preview/pdf` | `[deeptutor/api/routers/file_preview.py:preview_office_source]` | mount: `require_auth`; local policy/scope calls: `_assert_surface`, `_resolve_authorized_file`, `_resolve_kb_raw_file_or_404`, `assert_learning_surface` |
| POST | `/api/file-preview/pdf` | `[deeptutor/api/routers/file_preview.py:preview_office_upload]` | mount: `require_auth`; local policy/scope calls: `_assert_surface`, `assert_learning_surface` |
| GET | `/api/imports/chat-history` | `[deeptutor/api/routers/imports.py:list_imported_chat_history]` | mount: `require_learning_surface` |
| POST | `/api/imports/chat-history` | `[deeptutor/api/routers/imports.py:import_chat_history]` | mount: `require_learning_surface` |
| GET | `/api/knowledge-bases` | `[deeptutor/api/routers/knowledge.py:list_knowledge_bases]` | mount: `require_learning_surface` |
| POST | `/api/knowledge-bases` | `[deeptutor/api/routers/knowledge.py:create_knowledge_base]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_provider_ready`, `write_ownership` |
| GET | `/api/knowledge-bases/configs` | `[deeptutor/api/routers/knowledge.py:get_all_kb_configs]` | mount: `require_learning_surface` |
| POST | `/api/knowledge-bases/configs/sync` | `[deeptutor/api/routers/knowledge.py:sync_configs_from_metadata]` | mount: `require_learning_surface` |
| POST | `/api/knowledge-bases/connect-folder` | `[deeptutor/api/routers/knowledge.py:connect_linked_folder_route]` | mount: `require_learning_surface`; local policy/scope calls: `assert_path_allowed` |
| POST | `/api/knowledge-bases/connect-ima` | `[deeptutor/api/routers/knowledge.py:connect_ima_route]` | mount: `require_learning_surface`; local policy/scope calls: `ImaCredentials`, `_resolve_ima_credentials`, `get_account_credentials` |
| POST | `/api/knowledge-bases/connect-kiwix` | `[deeptutor/api/routers/knowledge.py:connect_kiwix_route]` | mount: `require_learning_surface`; handler: `require_admin` |
| POST | `/api/knowledge-bases/connect-lightrag-server` | `[deeptutor/api/routers/knowledge.py:connect_lightrag_server_route]` | mount: `require_learning_surface` |
| POST | `/api/knowledge-bases/connect-marginnote4` | `[deeptutor/api/routers/knowledge.py:connect_marginnote4]` | mount: `require_learning_surface` |
| POST | `/api/knowledge-bases/connect-obsidian` | `[deeptutor/api/routers/knowledge.py:connect_obsidian_vault]` | mount: `require_learning_surface`; local policy/scope calls: `assert_path_allowed` |
| POST | `/api/knowledge-bases/connect-weknora` | `[deeptutor/api/routers/knowledge.py:connect_weknora_route]` | mount: `require_learning_surface`; handler: `require_admin` |
| GET | `/api/knowledge-bases/default` | `[deeptutor/api/routers/knowledge.py:get_default_kb]` | mount: `require_learning_surface` |
| PUT | `/api/knowledge-bases/default/{kb_name}` | `[deeptutor/api/routers/knowledge.py:set_default_kb]` | mount: `require_learning_surface`; local policy/scope calls: `assert_writable` |
| POST | `/api/knowledge-bases/delete` | `[deeptutor/api/routers/knowledge.py:delete_knowledge_base_by_name]` | mount: `require_learning_surface`; local policy/scope calls: `assert_writable` |
| GET | `/api/knowledge-bases/embedding-usage` | `[deeptutor/api/routers/knowledge.py:get_embedding_usage]` | mount: `require_learning_surface` |
| GET | `/api/knowledge-bases/health` | `[deeptutor/api/routers/knowledge.py:health_check]` | mount: `require_learning_surface` |
| GET | `/api/knowledge-bases/kiwix-articles` | `[deeptutor/api/routers/knowledge.py:search_kiwix_articles]` | mount: `require_learning_surface`; local policy/scope calls: `resolve_kb_metadata` |
| GET | `/api/knowledge-bases/kiwix-catalog` | `[deeptutor/api/routers/knowledge.py:list_kiwix_catalog]` | mount: `require_learning_surface`; handler: `require_admin` |
| GET | `/api/knowledge-bases/list` | `[deeptutor/api/routers/knowledge.py:list_knowledge_bases_proxy_alias]` | mount: `require_learning_surface` |
| POST | `/api/knowledge-bases/list-ima` | `[deeptutor/api/routers/knowledge.py:list_ima_route]` | mount: `require_learning_surface`; local policy/scope calls: `ImaCredentials`, `_resolve_ima_credentials`, `get_account_credentials` |
| POST | `/api/knowledge-bases/probe-folder` | `[deeptutor/api/routers/knowledge.py:probe_linked_folder_route]` | mount: `require_learning_surface`; local policy/scope calls: `assert_path_allowed` |
| POST | `/api/knowledge-bases/probe-ima` | `[deeptutor/api/routers/knowledge.py:probe_ima_route]` | mount: `require_learning_surface`; local policy/scope calls: `ImaCredentials`, `_resolve_ima_credentials`, `get_account_credentials` |
| POST | `/api/knowledge-bases/probe-kiwix` | `[deeptutor/api/routers/knowledge.py:probe_kiwix_route]` | mount: `require_learning_surface`; handler: `require_admin` |
| POST | `/api/knowledge-bases/probe-lightrag-server` | `[deeptutor/api/routers/knowledge.py:probe_lightrag_server_route]` | mount: `require_learning_surface` |
| POST | `/api/knowledge-bases/probe-weknora` | `[deeptutor/api/routers/knowledge.py:probe_weknora_route]` | mount: `require_learning_surface`; handler: `require_admin` |
| PUT | `/api/knowledge-bases/rag-pipelines/active-model` | `[deeptutor/api/routers/knowledge.py:set_rag_active_model]` | mount: `require_learning_surface` |
| GET | `/api/knowledge-bases/rag-pipelines/graphrag/config` | `[deeptutor/api/routers/knowledge.py:get_graphrag_pipeline_config]` | mount: `require_learning_surface` |
| PUT | `/api/knowledge-bases/rag-pipelines/graphrag/config` | `[deeptutor/api/routers/knowledge.py:update_graphrag_pipeline_config]` | mount: `require_learning_surface` |
| POST | `/api/knowledge-bases/rag-pipelines/graphrag/model-compatibility` | `[deeptutor/api/routers/knowledge.py:test_graphrag_model_compatibility]` | mount: `require_learning_surface` |
| GET | `/api/knowledge-bases/rag-pipelines/ima/config` | `[deeptutor/api/routers/knowledge.py:get_ima_pipeline_config]` | mount: `require_learning_surface` |
| PUT | `/api/knowledge-bases/rag-pipelines/ima/config` | `[deeptutor/api/routers/knowledge.py:update_ima_pipeline_config]` | mount: `require_learning_surface` |
| GET | `/api/knowledge-bases/rag-pipelines/lightrag-server/config` | `[deeptutor/api/routers/knowledge.py:get_lightrag_server_pipeline_config]` | mount: `require_learning_surface` |
| PUT | `/api/knowledge-bases/rag-pipelines/lightrag-server/config` | `[deeptutor/api/routers/knowledge.py:update_lightrag_server_pipeline_config]` | mount: `require_learning_surface` |
| GET | `/api/knowledge-bases/rag-pipelines/lightrag/config` | `[deeptutor/api/routers/knowledge.py:get_lightrag_pipeline_config]` | mount: `require_learning_surface` |
| PUT | `/api/knowledge-bases/rag-pipelines/lightrag/config` | `[deeptutor/api/routers/knowledge.py:update_lightrag_pipeline_config]` | mount: `require_learning_surface`; handler: `require_admin` |
| GET | `/api/knowledge-bases/rag-pipelines/lightrag/model-options` | `[deeptutor/api/routers/knowledge.py:get_lightrag_model_options]` | mount: `require_learning_surface` |
| GET | `/api/knowledge-bases/rag-pipelines/llamaindex/config` | `[deeptutor/api/routers/knowledge.py:get_llamaindex_pipeline_config]` | mount: `require_learning_surface` |
| PUT | `/api/knowledge-bases/rag-pipelines/llamaindex/config` | `[deeptutor/api/routers/knowledge.py:update_llamaindex_pipeline_config]` | mount: `require_learning_surface` |
| GET | `/api/knowledge-bases/rag-pipelines/model-options` | `[deeptutor/api/routers/knowledge.py:get_rag_model_options]` | mount: `require_learning_surface` |
| GET | `/api/knowledge-bases/rag-pipelines/pageindex/config` | `[deeptutor/api/routers/knowledge.py:get_pageindex_pipeline_config]` | mount: `require_learning_surface` |
| PUT | `/api/knowledge-bases/rag-pipelines/pageindex/config` | `[deeptutor/api/routers/knowledge.py:update_pageindex_pipeline_config]` | mount: `require_learning_surface` |
| GET | `/api/knowledge-bases/rag-pipelines/{provider}/preflight` | `[deeptutor/api/routers/knowledge.py:get_rag_pipeline_preflight]` | mount: `require_learning_surface` |
| GET | `/api/knowledge-bases/rag-providers` | `[deeptutor/api/routers/knowledge.py:get_rag_providers]` | mount: `require_learning_surface` |
| PUT | `/api/knowledge-bases/rag-providers/{provider}/mode` | `[deeptutor/api/routers/knowledge.py:set_rag_provider_mode]` | mount: `require_learning_surface` |
| GET | `/api/knowledge-bases/supported-file-types` | `[deeptutor/api/routers/knowledge.py:get_supported_file_types]` | mount: `require_learning_surface` |
| GET | `/api/knowledge-bases/tasks/{task_id}/stream` | `[deeptutor/api/routers/knowledge.py:stream_task_logs]` | mount: `require_learning_surface` |
| DELETE | `/api/knowledge-bases/{kb_name}` | `[deeptutor/api/routers/knowledge.py:delete_knowledge_base]` | mount: `require_learning_surface`; local policy/scope calls: `assert_writable` |
| GET | `/api/knowledge-bases/{kb_name}` | `[deeptutor/api/routers/knowledge.py:get_knowledge_base_details]` | mount: `require_learning_surface`; local policy/scope calls: `resolve_kb` |
| GET | `/api/knowledge-bases/{kb_name}/config` | `[deeptutor/api/routers/knowledge.py:get_kb_config]` | mount: `require_learning_surface` |
| PUT | `/api/knowledge-bases/{kb_name}/config` | `[deeptutor/api/routers/knowledge.py:update_kb_config]` | mount: `require_learning_surface` |
| GET | `/api/knowledge-bases/{kb_name}/file-preview-text/{filename:path}` | `[deeptutor/api/routers/knowledge.py:serve_kb_raw_file_text_preview]` | mount: `require_learning_surface`; local policy/scope calls: `_resolve_kb_raw_dir`, `_resolve_kb_raw_file_or_404`, `resolve_kb` |
| GET | `/api/knowledge-bases/{kb_name}/files` | `[deeptutor/api/routers/knowledge.py:list_kb_raw_files]` | mount: `require_learning_surface`; local policy/scope calls: `_resolve_kb_raw_dir`, `resolve_kb` |
| POST | `/api/knowledge-bases/{kb_name}/files/move` | `[deeptutor/api/routers/knowledge.py:move_kb_file]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_kb_writable_or_409`, `_assert_not_connected_kb`, `assert_writable` |
| DELETE | `/api/knowledge-bases/{kb_name}/files/{filename:path}` | `[deeptutor/api/routers/knowledge.py:delete_kb_file]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_kb_writable_or_409`, `_assert_not_connected_kb`, `assert_writable` |
| GET | `/api/knowledge-bases/{kb_name}/files/{filename:path}` | `[deeptutor/api/routers/knowledge.py:serve_kb_raw_file]` | mount: `require_learning_surface`; local policy/scope calls: `_resolve_kb_raw_dir`, `_resolve_kb_raw_file_or_404`, `resolve_kb` |
| POST | `/api/knowledge-bases/{kb_name}/folders` | `[deeptutor/api/routers/knowledge.py:create_kb_folder]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_kb_writable_or_409`, `_assert_not_connected_kb`, `assert_writable` |
| POST | `/api/knowledge-bases/{kb_name}/github-source` | `[deeptutor/api/routers/knowledge.py:add_github_source]` | mount: `require_learning_surface`; local policy/scope calls: `assert_writable` |
| DELETE | `/api/knowledge-bases/{kb_name}/github-source/{source_id}` | `[deeptutor/api/routers/knowledge.py:remove_github_source]` | mount: `require_learning_surface`; local policy/scope calls: `assert_writable` |
| GET | `/api/knowledge-bases/{kb_name}/github-sources` | `[deeptutor/api/routers/knowledge.py:get_github_sources]` | mount: `require_learning_surface`; local policy/scope calls: `assert_writable` |
| PUT | `/api/knowledge-bases/{kb_name}/indexing-policy` | `[deeptutor/api/routers/knowledge.py:update_pending_indexing_policy]` | mount: `require_learning_surface`; local policy/scope calls: `assert_writable` |
| GET | `/api/knowledge-bases/{kb_name}/indexing-readiness` | `[deeptutor/api/routers/knowledge.py:get_indexing_readiness]` | mount: `require_learning_surface`; local policy/scope calls: `resolve_kb` |
| GET | `/api/knowledge-bases/{kb_name}/indexing-run` | `[deeptutor/api/routers/knowledge.py:get_indexing_run]` | mount: `require_learning_surface`; local policy/scope calls: `resolve_kb` |
| POST | `/api/knowledge-bases/{kb_name}/indexing-run/{task_id}/cancel` | `[deeptutor/api/routers/knowledge.py:cancel_indexing_run]` | mount: `require_learning_surface`; local policy/scope calls: `assert_writable` |
| POST | `/api/knowledge-bases/{kb_name}/link-folder` | `[deeptutor/api/routers/knowledge.py:link_folder]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_not_connected_kb`, `assert_writable` |
| GET | `/api/knowledge-bases/{kb_name}/linked-folders` | `[deeptutor/api/routers/knowledge.py:get_linked_folders]` | mount: `require_learning_surface`; local policy/scope calls: `resolve_kb` |
| DELETE | `/api/knowledge-bases/{kb_name}/linked-folders/{folder_id}` | `[deeptutor/api/routers/knowledge.py:unlink_folder]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_not_connected_kb`, `assert_writable` |
| GET | `/api/knowledge-bases/{kb_name}/progress` | `[deeptutor/api/routers/knowledge.py:get_progress]` | mount: `require_learning_surface`; local policy/scope calls: `resolve_kb` |
| POST | `/api/knowledge-bases/{kb_name}/progress/clear` | `[deeptutor/api/routers/knowledge.py:clear_progress]` | mount: `require_learning_surface`; local policy/scope calls: `assert_writable` |
| POST | `/api/knowledge-bases/{kb_name}/reindex` | `[deeptutor/api/routers/knowledge.py:reindex_knowledge_base]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_not_connected_kb`, `_assert_provider_ready`, `assert_writable`, `write_ownership` |
| GET | `/api/knowledge-bases/{kb_name}/reindex-config` | `[deeptutor/api/routers/knowledge.py:get_reindex_config]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_not_connected_kb`, `assert_writable` |
| POST | `/api/knowledge-bases/{kb_name}/retry` | `[deeptutor/api/routers/knowledge.py:retry_knowledge_base]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_not_connected_kb`, `_assert_provider_ready`, `assert_writable`, `write_ownership` |
| GET | `/api/knowledge-bases/{kb_name}/source-page` | `[deeptutor/api/routers/knowledge.py:kb_source_page]` | mount: `require_learning_surface`; local policy/scope calls: `_resolve_kb_raw_dir`, `resolve_kb` |
| POST | `/api/knowledge-bases/{kb_name}/sync-folder/{folder_id}` | `[deeptutor/api/routers/knowledge.py:sync_folder]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_kb_writable_or_409`, `_assert_not_connected_kb`, `assert_writable`, `write_ownership` |
| POST | `/api/knowledge-bases/{kb_name}/sync-github` | `[deeptutor/api/routers/knowledge.py:sync_github_sources]` | mount: `require_learning_surface`; local policy/scope calls: `assert_writable` |
| POST | `/api/knowledge-bases/{kb_name}/sync-web` | `[deeptutor/api/routers/knowledge.py:sync_web_sources]` | mount: `require_learning_surface`; local policy/scope calls: `assert_writable` |
| POST | `/api/knowledge-bases/{kb_name}/upload` | `[deeptutor/api/routers/knowledge.py:upload_files]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_kb_writable_or_409`, `_assert_not_connected_kb`, `_assert_provider_ready`, `assert_writable`, `write_ownership` |
| GET | `/api/knowledge-bases/{kb_name}/visual-assets/{asset_id}` | `[deeptutor/api/routers/knowledge.py:serve_kb_visual_asset]` | mount: `require_learning_surface`; local policy/scope calls: `_resolve_kb_raw_dir`, `resolve_kb` |
| GET | `/api/knowledge-bases/{kb_name}/visual-coverage` | `[deeptutor/api/routers/knowledge.py:kb_visual_coverage]` | mount: `require_learning_surface`; local policy/scope calls: `_resolve_kb_raw_dir`, `resolve_kb` |
| POST | `/api/knowledge-bases/{kb_name}/web-source` | `[deeptutor/api/routers/knowledge.py:add_web_source]` | mount: `require_learning_surface`; local policy/scope calls: `assert_writable` |
| GET | `/api/knowledge-bases/{kb_name}/web-source-sync` | `[deeptutor/api/routers/knowledge.py:get_web_source_sync_jobs]` | mount: `require_learning_surface`; local policy/scope calls: `assert_writable` |
| DELETE | `/api/knowledge-bases/{kb_name}/web-source/{source_id}` | `[deeptutor/api/routers/knowledge.py:remove_web_source]` | mount: `require_learning_surface`; local policy/scope calls: `assert_writable` |
| POST | `/api/knowledge-bases/{kb_name}/web-source/{source_id}/cancel` | `[deeptutor/api/routers/knowledge.py:cancel_web_source_sync]` | mount: `require_learning_surface`; local policy/scope calls: `assert_writable` |
| GET | `/api/knowledge-bases/{kb_name}/web-source/{source_id}/pairings` | `[deeptutor/api/routers/knowledge.py:get_web_source_pairings]` | mount: `require_learning_surface`; local policy/scope calls: `assert_writable` |
| POST | `/api/knowledge-bases/{kb_name}/web-source/{source_id}/retry` | `[deeptutor/api/routers/knowledge.py:retry_web_source_sync]` | mount: `require_learning_surface`; local policy/scope calls: `assert_writable` |
| PUT | `/api/knowledge-bases/{kb_name}/web-source/{source_id}/schedule` | `[deeptutor/api/routers/knowledge.py:update_web_source_schedule]` | mount: `require_learning_surface`; local policy/scope calls: `assert_writable` |
| GET | `/api/knowledge-bases/{kb_name}/web-sources` | `[deeptutor/api/routers/knowledge.py:get_web_sources]` | mount: `require_learning_surface`; local policy/scope calls: `assert_writable` |
| GET | `/api/learning-journal` | `[deeptutor/api/routers/learning_journal.py:overview]` | mount: `require_learning_surface` |
| GET | `/api/marginnote4/devices` | `[deeptutor/api/routers/marginnote4.py:list_devices]` | handler: `require_auth` |
| DELETE | `/api/marginnote4/devices/{device_id}` | `[deeptutor/api/routers/marginnote4.py:revoke_device]` | handler: `require_auth` |
| POST | `/api/marginnote4/heartbeat` | `[deeptutor/api/routers/marginnote4.py:heartbeat]` | local policy/scope calls: `_auth_device` |
| POST | `/api/marginnote4/pair` | `[deeptutor/api/routers/marginnote4.py:pair_device]` | handler: `require_auth` |
| GET | `/api/marginnote4/status` | `[deeptutor/api/routers/marginnote4.py:status]` | handler: `require_auth` |
| POST | `/api/marginnote4/sync` | `[deeptutor/api/routers/marginnote4.py:sync_objects]` | local policy/scope calls: `_auth_device` |
| GET | `/api/mastery-paths/progress` | `[deeptutor/api/routers/mastery_path.py:list_all_progress]` | mount: `require_learning_surface` |
| DELETE | `/api/mastery-paths/progress/{book_id}` | `[deeptutor/api/routers/mastery_path.py:delete_progress]` | mount: `require_learning_surface` |
| GET | `/api/mastery-paths/progress/{book_id}` | `[deeptutor/api/routers/mastery_path.py:get_progress]` | mount: `require_learning_surface` |
| PATCH | `/api/mastery-paths/progress/{book_id}` | `[deeptutor/api/routers/mastery_path.py:rename_progress]` | mount: `require_learning_surface` |
| GET | `/api/mastery-paths/progress/{book_id}/board` | `[deeptutor/api/routers/mastery_path.py:get_progress_board]` | mount: `require_learning_surface` |
| GET | `/api/mastery-paths/progress/{book_id}/events` | `[deeptutor/api/routers/mastery_path.py:get_progress_events]` | mount: `require_learning_surface` |
| POST | `/api/mastery-paths/progress/{book_id}/generate-from-notebook` | `[deeptutor/api/routers/mastery_path.py:generate_from_notebook]` | mount: `require_learning_surface` |
| POST | `/api/mastery-paths/progress/{book_id}/generate-from-reading` | `[deeptutor/api/routers/mastery_path.py:generate_from_reading]` | mount: `require_learning_surface` |
| POST | `/api/mastery-paths/progress/{book_id}/import-from-book` | `[deeptutor/api/routers/mastery_path.py:import_from_book]` | mount: `require_learning_surface` |
| POST | `/api/mastery-paths/progress/{book_id}/init-modules` | `[deeptutor/api/routers/mastery_path.py:init_modules]` | mount: `require_learning_surface` |
| GET | `/api/mastery-paths/progress/{book_id}/map` | `[deeptutor/api/routers/mastery_path.py:get_progress_map]` | mount: `require_learning_surface` |
| GET | `/api/mastery-paths/progress/{book_id}/objectives/{kp_id}` | `[deeptutor/api/routers/mastery_path.py:get_objective_report]` | mount: `require_learning_surface` |
| POST | `/api/mastery-paths/progress/{book_id}/redo` | `[deeptutor/api/routers/mastery_path.py:redo_progress]` | mount: `require_learning_surface` |
| GET | `/api/mastery-paths/progress/{book_id}/sessions` | `[deeptutor/api/routers/mastery_path.py:get_progress_sessions]` | mount: `require_learning_surface` |
| POST | `/api/mastery-paths/progress/{book_id}/skip-question` | `[deeptutor/api/routers/mastery_path.py:skip_pending_question]` | mount: `require_learning_surface` |
| GET | `/api/mastery-paths/reading/records` | `[deeptutor/api/routers/mastery_path.py:list_reading_learning_records]` | mount: `require_learning_surface` |
| GET | `/api/mastery-paths/topics` | `[deeptutor/api/routers/mastery_path.py:list_topics]` | mount: `require_learning_surface` |
| POST | `/api/mastery-paths/topics` | `[deeptutor/api/routers/mastery_path.py:create_topic]` | mount: `require_learning_surface` |
| POST | `/api/mastery-paths/topics/draft` | `[deeptutor/api/routers/mastery_path.py:generate_topic_route]` | mount: `require_learning_surface` |
| GET | `/api/mastery-paths/topics/index` | `[deeptutor/api/routers/mastery_path.py:list_topic_index]` | mount: `require_learning_surface` |
| GET | `/api/mastery-paths/topics/{path_id}` | `[deeptutor/api/routers/mastery_path.py:get_topic]` | mount: `require_learning_surface` |
| GET | `/api/mastery-paths/topics/{path_id}/ask-hint` | `[deeptutor/api/routers/mastery_path.py:get_topic_ask_hint]` | mount: `require_learning_surface` |
| PUT | `/api/mastery-paths/topics/{path_id}/map` | `[deeptutor/api/routers/mastery_path.py:edit_topic_map]` | mount: `require_learning_surface` |
| POST | `/api/mastery-paths/topics/{path_id}/objectives/{kp_id}/override` | `[deeptutor/api/routers/mastery_path.py:set_learner_override]` | mount: `require_learning_surface` |
| GET | `/api/mastery-paths/topics/{path_id}/review-settings` | `[deeptutor/api/routers/mastery_path.py:get_review_settings]` | mount: `require_learning_surface` |
| PUT | `/api/mastery-paths/topics/{path_id}/review-settings` | `[deeptutor/api/routers/mastery_path.py:update_review_settings]` | mount: `require_learning_surface` |
| GET | `/api/mastery-paths/topics/{path_id}/sessions` | `[deeptutor/api/routers/mastery_path.py:list_topic_sessions]` | mount: `require_learning_surface` |
| PUT | `/api/mastery-paths/topics/{path_id}/sessions/{session_id}/mode` | `[deeptutor/api/routers/mastery_path.py:set_session_mode]` | mount: `require_learning_surface` |
| GET | `/api/memory/backup` | `[deeptutor/api/routers/memory.py:list_backups]` | mount: `require_learning_surface` |
| GET | `/api/memory/doc/{layer}/{key}` | `[deeptutor/api/routers/memory.py:get_doc]` | mount: `require_learning_surface` |
| PUT | `/api/memory/doc/{layer}/{key}` | `[deeptutor/api/routers/memory.py:put_doc]` | mount: `require_learning_surface` |
| POST | `/api/memory/doc/{layer}/{key}/apply` | `[deeptutor/api/routers/memory.py:apply_doc_ops]` | mount: `require_learning_surface` |
| POST | `/api/memory/doc/{layer}/{key}/audit` | `[deeptutor/api/routers/memory.py:audit_doc]` | mount: `require_learning_surface` |
| POST | `/api/memory/doc/{layer}/{key}/dedup` | `[deeptutor/api/routers/memory.py:dedup_doc]` | mount: `require_learning_surface` |
| DELETE | `/api/memory/doc/{layer}/{key}/entry/{entry_id}` | `[deeptutor/api/routers/memory.py:delete_entry]` | mount: `require_learning_surface` |
| GET | `/api/memory/doc/{layer}/{key}/lines` | `[deeptutor/api/routers/memory.py:get_doc_lines]` | mount: `require_learning_surface` |
| POST | `/api/memory/doc/{layer}/{key}/reset` | `[deeptutor/api/routers/memory.py:reset_doc]` | mount: `require_learning_surface` |
| POST | `/api/memory/doc/{layer}/{key}/update` | `[deeptutor/api/routers/memory.py:update_doc]` | mount: `require_learning_surface` |
| GET | `/api/memory/overview` | `[deeptutor/api/routers/memory.py:get_overview]` | mount: `require_learning_surface` |
| GET | `/api/memory/resolve_entry/{entry_id}` | `[deeptutor/api/routers/memory.py:resolve_entry]` | mount: `require_learning_surface` |
| GET | `/api/memory/runs` | `[deeptutor/api/routers/memory.py:list_runs]` | mount: `require_learning_surface` |
| POST | `/api/memory/runs/start` | `[deeptutor/api/routers/memory.py:start_run]` | mount: `require_learning_surface` |
| GET | `/api/memory/runs/{run_id}` | `[deeptutor/api/routers/memory.py:get_run]` | mount: `require_learning_surface` |
| POST | `/api/memory/runs/{run_id}/cancel` | `[deeptutor/api/routers/memory.py:cancel_run]` | mount: `require_learning_surface` |
| GET | `/api/memory/runs/{run_id}/events` | `[deeptutor/api/routers/memory.py:stream_run_events]` | mount: `require_learning_surface` |
| POST | `/api/memory/runs/{run_id}/undo` | `[deeptutor/api/routers/memory.py:undo_run_edit]` | mount: `require_learning_surface` |
| GET | `/api/memory/settings` | `[deeptutor/api/routers/memory.py:get_memory_settings_endpoint]` | mount: `require_learning_surface` |
| PUT | `/api/memory/settings` | `[deeptutor/api/routers/memory.py:put_memory_settings]` | mount: `require_learning_surface` |
| GET | `/api/memory/snapshot/{surface}` | `[deeptutor/api/routers/memory.py:get_snapshot]` | mount: `require_learning_surface` |
| DELETE | `/api/memory/snapshot/{surface}/changes` | `[deeptutor/api/routers/memory.py:clear_snapshot_changes]` | mount: `require_learning_surface` |
| GET | `/api/memory/snapshot/{surface}/changes` | `[deeptutor/api/routers/memory.py:get_changes]` | mount: `require_learning_surface` |
| POST | `/api/memory/snapshot/{surface}/refresh` | `[deeptutor/api/routers/memory.py:refresh_snapshot]` | mount: `require_learning_surface` |
| DELETE | `/api/memory/trace/{surface}` | `[deeptutor/api/routers/memory.py:clear_trace]` | mount: `require_learning_surface` |
| GET | `/api/memory/trace/{surface}` | `[deeptutor/api/routers/memory.py:get_trace]` | mount: `require_learning_surface` |
| DELETE | `/api/memory/trace/{surface}/day/{day}` | `[deeptutor/api/routers/memory.py:clear_trace_day]` | mount: `require_learning_surface` |
| GET | `/api/multi-user/admin/books` | `[deeptutor/api/routers/multi_user.py:admin_books]` | mount: `require_learning_surface`; handler: `require_admin`; local policy/scope calls: `admin_book_catalog` |
| GET | `/api/multi-user/admin/resources` | `[deeptutor/api/routers/multi_user.py:admin_resources]` | mount: `require_learning_surface`; handler: `require_admin`; local policy/scope calls: `_admin_catalog_summary`, `_admin_kb_summary`, `_admin_partner_summary`, `_admin_reading_summary`, `_admin_skill_summary`, `admin_kb_base_dir`, `get_admin_path_service`, `get_admin_skill_service`, `is_owner_bound` |
| POST | `/api/multi-user/admin/skills/install` | `[deeptutor/api/routers/multi_user.py:admin_install_skill]` | mount: `require_learning_surface`; handler: `require_admin`; local policy/scope calls: `get_admin_skill_service`, `log_admin_action` |
| GET | `/api/multi-user/guardians` | `[deeptutor/api/routers/multi_user.py:list_guardian_relationships]` | mount: `require_learning_surface`; handler: `require_admin` |
| POST | `/api/multi-user/guardians` | `[deeptutor/api/routers/multi_user.py:authorize_guardian_relationship]` | mount: `require_learning_surface`; handler: `require_admin`; local policy/scope calls: `_require_assignable_user`, `authorize_guardian`, `log_admin_action` |
| DELETE | `/api/multi-user/guardians/{relationship_id}` | `[deeptutor/api/routers/multi_user.py:revoke_guardian_relationship]` | mount: `require_learning_surface`; handler: `require_admin`; local policy/scope calls: `log_admin_action` |
| POST | `/api/multi-user/learners/{learner_user_id}/credentials/reset` | `[deeptutor/api/routers/multi_user.py:reset_learner_credentials]` | mount: `require_learning_surface`; handler: `require_auth`; local policy/scope calls: `_require_assignable_user`, `_require_guardian_access`, `guardian_can_access`, `log_admin_action`, `revoke_device_credentials_for_user` |
| GET | `/api/multi-user/learners/{learner_user_id}/guardian-report` | `[deeptutor/api/routers/multi_user.py:guardian_report]` | mount: `require_learning_surface`; handler: `require_auth`; local policy/scope calls: `_require_assignable_user`, `_require_guardian_access`, `admin_book_catalog`, `guardian_can_access`, `load_grant`, `log_admin_action`, `normalize_book_permission`, `public_permission_dict` |
| GET | `/api/multi-user/learners/{learner_user_id}/materials` | `[deeptutor/api/routers/multi_user.py:guardian_material_catalog]` | mount: `require_learning_surface`; handler: `require_auth`; local policy/scope calls: `_require_assignable_user`, `_require_guardian_access`, `admin_book_catalog`, `guardian_can_access`, `log_admin_action`, `normalize_book_permission` |
| PUT | `/api/multi-user/learners/{learner_user_id}/materials` | `[deeptutor/api/routers/multi_user.py:assign_guardian_materials]` | mount: `require_learning_surface`; handler: `require_auth`; local policy/scope calls: `BookPermission`, `_require_assignable_user`, `_require_guardian_access`, `admin_book_catalog`, `guardian_can_access`, `log_admin_action`, `normalize_book_permission`, `public_permission_dict`, `set_book_permission` |
| GET | `/api/multi-user/learners/{learner_user_id}/restrictions` | `[deeptutor/api/routers/multi_user.py:get_guardian_restrictions]` | mount: `require_learning_surface`; handler: `require_auth`; local policy/scope calls: `_require_assignable_user`, `_require_guardian_access`, `_restriction_grant`, `guardian_can_access`, `learner_grant`, `load_grant`, `log_admin_action` |
| PUT | `/api/multi-user/learners/{learner_user_id}/restrictions` | `[deeptutor/api/routers/multi_user.py:put_guardian_restrictions]` | mount: `require_learning_surface`; handler: `require_auth`; local policy/scope calls: `_require_assignable_user`, `_require_guardian_access`, `_restriction_grant`, `guardian_can_access`, `learner_grant`, `load_grant`, `log_admin_action`, `normalize_grant`, `restore_grant_if_unchanged`, `save_grant`, `save_grant_with_receipt`, `validate_grant` |
| GET | `/api/multi-user/me/guardianships` | `[deeptutor/api/routers/multi_user.py:my_guardianships]` | mount: `require_learning_surface`; handler: `require_auth`; local policy/scope calls: `_require_assignable_user` |
| DELETE | `/api/multi-user/me/guardianships/{relationship_id}` | `[deeptutor/api/routers/multi_user.py:revoke_my_guardianship]` | mount: `require_learning_surface`; handler: `require_auth`; local policy/scope calls: `_require_assignable_user` |
| GET | `/api/multi-user/users` | `[deeptutor/api/routers/multi_user.py:multi_user_list_users]` | mount: `require_learning_surface`; handler: `require_admin` |
| GET | `/api/multi-user/users/{user_id}/book-permission` | `[deeptutor/api/routers/multi_user.py:get_user_book_permission]` | mount: `require_learning_surface`; handler: `require_admin`; local policy/scope calls: `_require_assignable_user`, `normalize_book_permission`, `public_permission_dict` |
| PUT | `/api/multi-user/users/{user_id}/book-permission` | `[deeptutor/api/routers/multi_user.py:put_user_book_permission]` | mount: `require_learning_surface`; handler: `require_admin`; local policy/scope calls: `BookPermission`, `_require_assignable_user`, `log_admin_action`, `public_permission_dict`, `set_book_permission` |
| GET | `/api/multi-user/users/{user_id}/grants` | `[deeptutor/api/routers/multi_user.py:get_user_grants]` | mount: `require_learning_surface`; handler: `require_admin`; local policy/scope calls: `_require_assignable_user`, `load_grant` |
| PUT | `/api/multi-user/users/{user_id}/grants` | `[deeptutor/api/routers/multi_user.py:put_user_grants]` | mount: `require_learning_surface`; handler: `require_admin`; local policy/scope calls: `_require_assignable_user`, `get_admin_path_service`, `log_admin_action`, `normalize_grant`, `save_grant`, `validate_grant` |
| GET | `/api/notebooks` | `[deeptutor/api/routers/notebook.py:list_notebooks]` | mount: `require_learning_surface` |
| POST | `/api/notebooks` | `[deeptutor/api/routers/notebook.py:create_notebook]` | mount: `require_learning_surface` |
| POST | `/api/notebooks/actions/add-record` | `[deeptutor/api/routers/notebook.py:add_record]` | mount: `require_learning_surface` |
| POST | `/api/notebooks/actions/add-record-with-summary` | `[deeptutor/api/routers/notebook.py:add_record_with_summary]` | mount: `require_learning_surface` |
| GET | `/api/notebooks/health` | `[deeptutor/api/routers/notebook.py:health_check]` | mount: `require_learning_surface` |
| GET | `/api/notebooks/statistics` | `[deeptutor/api/routers/notebook.py:get_statistics]` | mount: `require_learning_surface` |
| DELETE | `/api/notebooks/{notebook_id}` | `[deeptutor/api/routers/notebook.py:delete_notebook]` | mount: `require_learning_surface` |
| GET | `/api/notebooks/{notebook_id}` | `[deeptutor/api/routers/notebook.py:get_notebook]` | mount: `require_learning_surface` |
| PUT | `/api/notebooks/{notebook_id}` | `[deeptutor/api/routers/notebook.py:update_notebook]` | mount: `require_learning_surface` |
| GET | `/api/notebooks/{notebook_id}/export` | `[deeptutor/api/routers/notebook.py:export_notebook]` | mount: `require_learning_surface` |
| DELETE | `/api/notebooks/{notebook_id}/records/{record_id}` | `[deeptutor/api/routers/notebook.py:remove_record]` | mount: `require_learning_surface` |
| PUT | `/api/notebooks/{notebook_id}/records/{record_id}` | `[deeptutor/api/routers/notebook.py:update_record]` | mount: `require_learning_surface` |
| POST | `/api/notebooks/{notebook_id}/records/{record_id}/actions/copy` | `[deeptutor/api/routers/notebook.py:copy_record]` | mount: `require_learning_surface` |
| POST | `/api/notebooks/{notebook_id}/records/{record_id}/actions/move` | `[deeptutor/api/routers/notebook.py:move_record]` | mount: `require_learning_surface` |
| GET | `/api/partner-groups` | `[deeptutor/api/routers/partner_groups.py:list_partner_groups]` | mount: `require_learning_surface` |
| POST | `/api/partner-groups` | `[deeptutor/api/routers/partner_groups.py:create_partner_group]` | mount: `require_learning_surface` |
| GET | `/api/partner-groups/discussion-modes` | `[deeptutor/api/routers/partner_groups.py:list_discussion_modes]` | mount: `require_learning_surface` |
| GET | `/api/partner-groups/shared-memory-types` | `[deeptutor/api/routers/partner_groups.py:list_shared_memory_types]` | mount: `require_learning_surface` |
| DELETE | `/api/partner-groups/{group_id}` | `[deeptutor/api/routers/partner_groups.py:delete_partner_group]` | mount: `require_learning_surface` |
| GET | `/api/partner-groups/{group_id}` | `[deeptutor/api/routers/partner_groups.py:get_partner_group]` | mount: `require_learning_surface` |
| PATCH | `/api/partner-groups/{group_id}` | `[deeptutor/api/routers/partner_groups.py:update_partner_group]` | mount: `require_learning_surface` |
| GET | `/api/partner-groups/{group_id}/history` | `[deeptutor/api/routers/partner_groups.py:partner_group_history]` | mount: `require_learning_surface` |
| GET | `/api/partner-groups/{group_id}/invocations` | `[deeptutor/api/routers/partner_groups.py:partner_group_invocations]` | mount: `require_learning_surface` |
| POST | `/api/partner-groups/{group_id}/invocations` | `[deeptutor/api/routers/partner_groups.py:create_partner_invocation]` | mount: `require_learning_surface` |
| POST | `/api/partner-groups/{group_id}/invocations/{invocation_id}/approve` | `[deeptutor/api/routers/partner_groups.py:approve_partner_invocation]` | mount: `require_learning_surface` |
| POST | `/api/partner-groups/{group_id}/invocations/{invocation_id}/reject` | `[deeptutor/api/routers/partner_groups.py:reject_partner_invocation]` | mount: `require_learning_surface` |
| POST | `/api/partner-groups/{group_id}/messages` | `[deeptutor/api/routers/partner_groups.py:send_partner_group_message]` | mount: `require_learning_surface` |
| POST | `/api/partner-groups/{group_id}/rounds/{turn_id}/summary` | `[deeptutor/api/routers/partner_groups.py:summarize_partner_group_round]` | mount: `require_learning_surface` |
| GET | `/api/partner-groups/{group_id}/sessions` | `[deeptutor/api/routers/partner_groups.py:list_partner_group_sessions]` | mount: `require_learning_surface` |
| POST | `/api/partner-groups/{group_id}/sessions` | `[deeptutor/api/routers/partner_groups.py:create_partner_group_session]` | mount: `require_learning_surface` |
| DELETE | `/api/partner-groups/{group_id}/sessions/{session_key}` | `[deeptutor/api/routers/partner_groups.py:delete_partner_group_session]` | mount: `require_learning_surface` |
| POST | `/api/partner-groups/{group_id}/turns/{turn_id}/partners/{partner_id}/retry` | `[deeptutor/api/routers/partner_groups.py:retry_partner_group_seat]` | mount: `require_learning_surface` |
| GET | `/api/partner-groups/{group_id}/whiteboard` | `[deeptutor/api/routers/partner_groups.py:partner_group_whiteboard]` | mount: `require_learning_surface` |
| POST | `/api/partner-groups/{group_id}/whiteboard/pins` | `[deeptutor/api/routers/partner_groups.py:pin_partner_group_whiteboard]` | mount: `require_learning_surface` |
| DELETE | `/api/partner-groups/{group_id}/whiteboard/pins/{event_id}` | `[deeptutor/api/routers/partner_groups.py:unpin_partner_group_whiteboard]` | mount: `require_learning_surface` |
| GET | `/api/partners` | `[deeptutor/api/routers/partners.py:list_partners]` | mount: `require_learning_surface`; local policy/scope calls: `visible_partners` |
| POST | `/api/partners` | `[deeptutor/api/routers/partners.py:create_partner]` | mount: `require_learning_surface`; local policy/scope calls: `get_admin_path_service` |
| GET | `/api/partners/channels/schema` | `[deeptutor/api/routers/partners.py:list_channel_schemas]` | mount: `require_learning_surface` |
| GET | `/api/partners/commands/palette` | `[deeptutor/api/routers/partners.py:partner_command_palette]` | mount: `require_learning_surface` |
| GET | `/api/partners/consultation-session` | `[deeptutor/api/routers/partners.py:get_partner_consultation_session]` | mount: `require_learning_surface`; local policy/scope calls: `visible_partners` |
| GET | `/api/partners/drafts/{draft_id}` | `[deeptutor/api/routers/partners.py:get_partner_draft]` | mount: `require_learning_surface` |
| POST | `/api/partners/drafts/{draft_id}/confirm` | `[deeptutor/api/routers/partners.py:confirm_partner_draft]` | mount: `require_learning_surface`; local policy/scope calls: `get_admin_path_service` |
| GET | `/api/partners/recent` | `[deeptutor/api/routers/partners.py:recent_partners]` | mount: `require_learning_surface` |
| GET | `/api/partners/soul-sources` | `[deeptutor/api/routers/partners.py:soul_sources]` | mount: `require_learning_surface`; local policy/scope calls: `get_admin_path_service` |
| GET | `/api/partners/souls` | `[deeptutor/api/routers/partners.py:list_souls]` | mount: `require_learning_surface` |
| POST | `/api/partners/souls` | `[deeptutor/api/routers/partners.py:create_soul]` | mount: `require_learning_surface`; handler: `require_admin` |
| DELETE | `/api/partners/souls/{soul_id}` | `[deeptutor/api/routers/partners.py:delete_soul]` | mount: `require_learning_surface`; handler: `require_admin` |
| GET | `/api/partners/souls/{soul_id}` | `[deeptutor/api/routers/partners.py:get_soul]` | mount: `require_learning_surface` |
| PUT | `/api/partners/souls/{soul_id}` | `[deeptutor/api/routers/partners.py:update_soul]` | mount: `require_learning_surface`; handler: `require_admin` |
| GET | `/api/partners/tool-options` | `[deeptutor/api/routers/partners.py:tool_options]` | mount: `require_learning_surface`; local policy/scope calls: `admin_enabled_optional_tools` |
| DELETE | `/api/partners/{partner_id}` | `[deeptutor/api/routers/partners.py:destroy_partner]` | mount: `require_learning_surface`; handler: `manageable_partner` |
| GET | `/api/partners/{partner_id}` | `[deeptutor/api/routers/partners.py:get_partner]` | mount: `require_learning_surface`; handler: `usable_partner` |
| PATCH | `/api/partners/{partner_id}` | `[deeptutor/api/routers/partners.py:update_partner]` | mount: `require_learning_surface`; handler: `manageable_partner` |
| GET | `/api/partners/{partner_id}/assets` | `[deeptutor/api/routers/partners.py:get_partner_assets]` | mount: `require_learning_surface`; handler: `manageable_partner` |
| POST | `/api/partners/{partner_id}/assets` | `[deeptutor/api/routers/partners.py:add_partner_assets]` | mount: `require_learning_surface`; handler: `manageable_partner` |
| DELETE | `/api/partners/{partner_id}/assets/{asset_type}/{name}` | `[deeptutor/api/routers/partners.py:delete_partner_asset]` | mount: `require_learning_surface`; handler: `manageable_partner` |
| POST | `/api/partners/{partner_id}/channel-onboarding/start` | `[deeptutor/api/routers/partners.py:start_partner_channel_onboarding]` | mount: `require_learning_surface`; handler: `manageable_partner` |
| DELETE | `/api/partners/{partner_id}/channel-onboarding/{session_id}` | `[deeptutor/api/routers/partners.py:cancel_partner_channel_onboarding]` | mount: `require_learning_surface`; handler: `manageable_partner` |
| GET | `/api/partners/{partner_id}/channel-onboarding/{session_id}` | `[deeptutor/api/routers/partners.py:get_partner_channel_onboarding]` | mount: `require_learning_surface`; handler: `manageable_partner` |
| POST | `/api/partners/{partner_id}/channel-onboarding/{session_id}/apply` | `[deeptutor/api/routers/partners.py:apply_partner_channel_onboarding]` | mount: `require_learning_surface`; handler: `manageable_partner` |
| POST | `/api/partners/{partner_id}/channels/reload` | `[deeptutor/api/routers/partners.py:reload_partner_channels]` | mount: `require_learning_surface`; handler: `manageable_partner` |
| GET | `/api/partners/{partner_id}/channels/status` | `[deeptutor/api/routers/partners.py:get_partner_channel_status]` | mount: `require_learning_surface`; handler: `manageable_partner` |
| POST | `/api/partners/{partner_id}/channels/weixin/qr` | `[deeptutor/api/routers/partners.py:start_weixin_qr]` | mount: `require_learning_surface`; handler: `manageable_partner` |
| GET | `/api/partners/{partner_id}/channels/weixin/qr/{session_id}` | `[deeptutor/api/routers/partners.py:poll_weixin_qr]` | mount: `require_learning_surface`; handler: `manageable_partner` |
| POST | `/api/partners/{partner_id}/chat` | `[deeptutor/api/routers/partners.py:partner_chat_http]` | mount: `require_learning_surface`; handler: `usable_partner`; local policy/scope calls: `_assert_selected_web_session` |
| POST | `/api/partners/{partner_id}/chat/execute-stream` | `[deeptutor/api/routers/partners.py:partner_chat_http_stream]` | mount: `require_learning_surface`; handler: `usable_partner`; local policy/scope calls: `_assert_selected_web_session` |
| GET | `/api/partners/{partner_id}/history` | `[deeptutor/api/routers/partners.py:get_partner_history]` | mount: `require_learning_surface`; handler: `usable_partner` |
| GET | `/api/partners/{partner_id}/history/page` | `[deeptutor/api/routers/partners.py:get_partner_history_page]` | mount: `require_learning_surface`; handler: `usable_partner` |
| GET | `/api/partners/{partner_id}/links` | `[deeptutor/api/routers/partners.py:list_partner_links]` | mount: `require_learning_surface`; handler: `usable_partner` |
| POST | `/api/partners/{partner_id}/links/code` | `[deeptutor/api/routers/partners.py:create_partner_link_code]` | mount: `require_learning_surface`; handler: `usable_partner` |
| DELETE | `/api/partners/{partner_id}/links/{key:path}` | `[deeptutor/api/routers/partners.py:delete_partner_link]` | mount: `require_learning_surface`; handler: `usable_partner` |
| GET | `/api/partners/{partner_id}/sessions` | `[deeptutor/api/routers/partners.py:get_partner_sessions]` | mount: `require_learning_surface`; handler: `usable_partner` |
| POST | `/api/partners/{partner_id}/sessions/archive` | `[deeptutor/api/routers/partners.py:archive_partner_session]` | mount: `require_learning_surface`; handler: `usable_partner` |
| POST | `/api/partners/{partner_id}/sessions/branch` | `[deeptutor/api/routers/partners.py:branch_partner_session]` | mount: `require_learning_surface`; handler: `usable_partner` |
| POST | `/api/partners/{partner_id}/sessions/delete` | `[deeptutor/api/routers/partners.py:delete_partner_session]` | mount: `require_learning_surface`; handler: `usable_partner` |
| POST | `/api/partners/{partner_id}/sessions/resume` | `[deeptutor/api/routers/partners.py:resume_partner_session]` | mount: `require_learning_surface`; handler: `usable_partner` |
| GET | `/api/partners/{partner_id}/soul` | `[deeptutor/api/routers/partners.py:get_partner_soul]` | mount: `require_learning_surface`; handler: `manageable_partner` |
| PUT | `/api/partners/{partner_id}/soul` | `[deeptutor/api/routers/partners.py:put_partner_soul]` | mount: `require_learning_surface`; handler: `manageable_partner` |
| POST | `/api/partners/{partner_id}/start` | `[deeptutor/api/routers/partners.py:start_partner]` | mount: `require_learning_surface`; handler: `manageable_partner` |
| POST | `/api/partners/{partner_id}/stop` | `[deeptutor/api/routers/partners.py:stop_partner]` | mount: `require_learning_surface`; handler: `manageable_partner` |
| GET | `/api/partners/{partner_id}/web-continuity` | `[deeptutor/api/routers/partners.py:get_partner_web_continuity]` | mount: `require_learning_surface`; handler: `usable_partner` |
| PUT | `/api/partners/{partner_id}/web-continuity` | `[deeptutor/api/routers/partners.py:put_partner_web_continuity]` | mount: `require_learning_surface`; handler: `usable_partner` |
| GET | `/api/partners/{partner_id}/workspaces` | `[deeptutor/api/routers/partners.py:get_partner_workspaces]` | mount: `require_learning_surface`; handler: `manageable_partner`; local policy/scope calls: `workspace_owner` |
| GET | `/api/personas` | `[deeptutor/api/routers/personas.py:list_personas]` | mount: `require_learning_surface`; local policy/scope calls: `_admin_persona_service`, `get_admin_path_service` |
| POST | `/api/personas` | `[deeptutor/api/routers/personas.py:create_persona]` | mount: `require_learning_surface` |
| DELETE | `/api/personas/{name}` | `[deeptutor/api/routers/personas.py:delete_persona]` | mount: `require_learning_surface` |
| GET | `/api/personas/{name}` | `[deeptutor/api/routers/personas.py:get_persona]` | mount: `require_learning_surface`; local policy/scope calls: `_admin_persona_service`, `get_admin_path_service` |
| PUT | `/api/personas/{name}` | `[deeptutor/api/routers/personas.py:update_persona]` | mount: `require_learning_surface` |
| GET | `/api/plugins/catalog` | `[deeptutor/api/routers/plugins.py:plugin_catalog]` | handler: `_require_authenticated` |
| GET | `/api/plugins/extensions` | `[deeptutor/api/routers/plugins.py:list_extensions]` | handler: `_require_authenticated` |
| GET | `/api/plugins/state` | `[deeptutor/api/routers/plugins.py:plugin_state]` | handler: `_require_authenticated` |
| POST | `/api/plugins/{plugin_id}/approve` | `[deeptutor/api/routers/plugins.py:approve_plugin]` | handler: `_require_admin` |
| POST | `/api/plugins/{plugin_id}/disable` | `[deeptutor/api/routers/plugins.py:disable_plugin]` | handler: `_require_admin` |
| POST | `/api/plugins/{plugin_id}/enable` | `[deeptutor/api/routers/plugins.py:enable_plugin]` | handler: `_require_admin` |
| GET | `/api/plugins/{plugin_id}/info` | `[deeptutor/api/routers/plugins.py:plugin_info]` | handler: `_require_authenticated` |
| POST | `/api/plugins/{plugin_id}/install` | `[deeptutor/api/routers/plugins.py:install_plugin]` | handler: `_require_admin` |
| DELETE | `/api/plugins/{plugin_id}/installation` | `[deeptutor/api/routers/plugins.py:uninstall_plugin]` | handler: `_require_admin` |
| GET | `/api/plugins/{plugin_id}/pages/{extension_id}` | `[deeptutor/api/routers/plugins.py:redirect_plugin_frontend_page]` | handler: `_authenticate_plugin_page` |
| GET | `/api/plugins/{plugin_id}/pages/{extension_id}/` | `[deeptutor/api/routers/plugins.py:get_plugin_frontend_page]` | handler: `_authenticate_plugin_page` |
| GET | `/api/plugins/{plugin_id}/pages/{extension_id}/assets/{asset_path:path}` | `[deeptutor/api/routers/plugins.py:get_plugin_frontend_asset]` | handler: `_authenticate_plugin_page` |
| POST | `/api/plugins/{plugin_id}/rollback` | `[deeptutor/api/routers/plugins.py:rollback_plugin]` | handler: `_require_admin` |
| DELETE | `/api/plugins/{plugin_id}/{plugin_path:path}` | `[deeptutor/api/routers/plugins.py:dispatch_plugin_route]` | handler: `_authenticate_plugin_route` |
| GET | `/api/plugins/{plugin_id}/{plugin_path:path}` | `[deeptutor/api/routers/plugins.py:dispatch_plugin_route]` | handler: `_authenticate_plugin_route` |
| PATCH | `/api/plugins/{plugin_id}/{plugin_path:path}` | `[deeptutor/api/routers/plugins.py:dispatch_plugin_route]` | handler: `_authenticate_plugin_route` |
| POST | `/api/plugins/{plugin_id}/{plugin_path:path}` | `[deeptutor/api/routers/plugins.py:dispatch_plugin_route]` | handler: `_authenticate_plugin_route` |
| PUT | `/api/plugins/{plugin_id}/{plugin_path:path}` | `[deeptutor/api/routers/plugins.py:dispatch_plugin_route]` | handler: `_authenticate_plugin_route` |
| GET | `/api/question-notebook/categories` | `[deeptutor/api/routers/question_notebook.py:list_categories]` | mount: `require_learning_surface` |
| POST | `/api/question-notebook/categories` | `[deeptutor/api/routers/question_notebook.py:create_category]` | mount: `require_learning_surface` |
| DELETE | `/api/question-notebook/categories/{category_id}` | `[deeptutor/api/routers/question_notebook.py:delete_category]` | mount: `require_learning_surface` |
| PATCH | `/api/question-notebook/categories/{category_id}` | `[deeptutor/api/routers/question_notebook.py:rename_category]` | mount: `require_learning_surface` |
| GET | `/api/question-notebook/entries` | `[deeptutor/api/routers/question_notebook.py:list_entries]` | mount: `require_learning_surface` |
| POST | `/api/question-notebook/entries/categories/bulk` | `[deeptutor/api/routers/question_notebook.py:bulk_link_entries]` | mount: `require_learning_surface` |
| GET | `/api/question-notebook/entries/lookup/by-question` | `[deeptutor/api/routers/question_notebook.py:lookup_entry]` | mount: `require_learning_surface` |
| POST | `/api/question-notebook/entries/upsert` | `[deeptutor/api/routers/question_notebook.py:upsert_single_entry]` | mount: `require_learning_surface`; local policy/scope calls: `_answer_image_owner` |
| DELETE | `/api/question-notebook/entries/{entry_id}` | `[deeptutor/api/routers/question_notebook.py:delete_entry]` | mount: `require_learning_surface`; local policy/scope calls: `_answer_image_owner` |
| GET | `/api/question-notebook/entries/{entry_id}` | `[deeptutor/api/routers/question_notebook.py:get_entry]` | mount: `require_learning_surface` |
| PATCH | `/api/question-notebook/entries/{entry_id}` | `[deeptutor/api/routers/question_notebook.py:update_entry]` | mount: `require_learning_surface` |
| POST | `/api/question-notebook/entries/{entry_id}/categories` | `[deeptutor/api/routers/question_notebook.py:add_entry_to_category]` | mount: `require_learning_surface` |
| DELETE | `/api/question-notebook/entries/{entry_id}/categories/{category_id}` | `[deeptutor/api/routers/question_notebook.py:remove_entry_from_category]` | mount: `require_learning_surface` |
| GET | `/api/question-notebook/materials` | `[deeptutor/api/routers/question_notebook.py:list_question_bank_materials]` | mount: `require_learning_surface` |
| GET | `/api/question-notebook/practice/analytics` | `[deeptutor/api/routers/practice.py:practice_analytics]` | mount: `require_learning_surface` |
| POST | `/api/question-notebook/practice/import/commit` | `[deeptutor/api/routers/practice.py:import_commit]` | mount: `require_learning_surface` |
| POST | `/api/question-notebook/practice/import/preview` | `[deeptutor/api/routers/practice.py:import_preview]` | mount: `require_learning_surface` |
| GET | `/api/question-notebook/practice/import/template` | `[deeptutor/api/routers/practice.py:import_template]` | mount: `require_learning_surface` |
| GET | `/api/question-notebook/practice/questions/{entry_id}` | `[deeptutor/api/routers/practice.py:practice_question]` | mount: `require_learning_surface` |
| POST | `/api/question-notebook/practice/questions/{entry_id}/check` | `[deeptutor/api/routers/practice.py:check]` | mount: `require_learning_surface` |
| POST | `/api/question-notebook/practice/questions/{entry_id}/review` | `[deeptutor/api/routers/practice.py:review]` | mount: `require_learning_surface` |
| GET | `/api/question-notebook/practice/queue` | `[deeptutor/api/routers/practice.py:queue]` | mount: `require_learning_surface` |
| GET | `/api/question-notebook/practice/summary` | `[deeptutor/api/routers/practice.py:summary]` | mount: `require_learning_surface` |
| GET | `/api/question-notebook/stats` | `[deeptutor/api/routers/question_notebook.py:question_bank_stats]` | mount: `require_learning_surface` |
| GET | `/api/reading/epub-pairings` | `[deeptutor/api/routers/reading.py:epub_pairings]` | mount: `require_learning_surface` |
| POST | `/api/reading/epub-pairings` | `[deeptutor/api/routers/reading.py:create_epub_pairing]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| DELETE | `/api/reading/epub-pairings/{pairing_id}` | `[deeptutor/api/routers/reading.py:remove_epub_pairing]` | mount: `require_learning_surface` |
| GET | `/api/reading/extensions` | `[deeptutor/api/routers/reading_extensions.py:list_extensions]` | mount: `require_learning_surface` |
| POST | `/api/reading/library/duplicate-check` | `[deeptutor/api/routers/reading.py:duplicate_check]` | mount: `require_learning_surface` |
| POST | `/api/reading/library/import-urls` | `[deeptutor/api/routers/reading.py:import_urls]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| POST | `/api/reading/library/import-zim-article` | `[deeptutor/api/routers/reading.py:import_zim_article]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material`, `resolve_kb` |
| GET | `/api/reading/library/materials` | `[deeptutor/api/routers/reading.py:list_library_materials]` | mount: `require_learning_surface` |
| GET | `/api/reading/materials` | `[deeptutor/api/routers/reading.py:list_materials]` | mount: `require_learning_surface` |
| POST | `/api/reading/materials` | `[deeptutor/api/routers/reading.py:upload_material]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| DELETE | `/api/reading/materials/{material_id}` | `[deeptutor/api/routers/reading.py:delete_material]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material_mutation` |
| GET | `/api/reading/materials/{material_id}` | `[deeptutor/api/routers/reading.py:get_material]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| GET | `/api/reading/materials/{material_id}/annotations` | `[deeptutor/api/routers/reading.py:list_annotations]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| PUT | `/api/reading/materials/{material_id}/annotations` | `[deeptutor/api/routers/reading.py:save_annotation]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| DELETE | `/api/reading/materials/{material_id}/annotations/{annotation_id}` | `[deeptutor/api/routers/reading.py:delete_annotation]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| GET | `/api/reading/materials/{material_id}/assets/{asset_name}` | `[deeptutor/api/routers/reading.py:get_snapshot_asset]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| GET | `/api/reading/materials/{material_id}/bookmarks` | `[deeptutor/api/routers/reading.py:list_bookmarks]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| POST | `/api/reading/materials/{material_id}/bookmarks` | `[deeptutor/api/routers/reading.py:add_bookmark]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| DELETE | `/api/reading/materials/{material_id}/bookmarks/{bookmark_id}` | `[deeptutor/api/routers/reading.py:delete_bookmark]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| GET | `/api/reading/materials/{material_id}/epub-pairing-candidates` | `[deeptutor/api/routers/reading.py:epub_pairing_candidates]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| GET | `/api/reading/materials/{material_id}/export` | `[deeptutor/api/routers/reading.py:export]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| POST | `/api/reading/materials/{material_id}/extensions/quiz/answers` | `[deeptutor/api/routers/reading_extensions.py:submit_quiz_answers]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_quiz_extension_allowed`, `assert_learning_material` |
| POST | `/api/reading/materials/{material_id}/extensions/{extension_id}/actions/{action}` | `[deeptutor/api/routers/reading_extensions.py:run_extension_action]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| GET | `/api/reading/materials/{material_id}/media` | `[deeptutor/api/routers/reading.py:list_material_media]` | mount: `require_learning_surface` |
| GET | `/api/reading/materials/{material_id}/media/{name}` | `[deeptutor/api/routers/reading.py:get_material_media]` | mount: `require_learning_surface` |
| GET | `/api/reading/materials/{material_id}/position` | `[deeptutor/api/routers/reading.py:get_position]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| PUT | `/api/reading/materials/{material_id}/position` | `[deeptutor/api/routers/reading.py:save_position]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| GET | `/api/reading/materials/{material_id}/quiz/rewards` | `[deeptutor/api/routers/reading_extensions.py:list_quiz_rewards]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_quiz_extension_allowed`, `assert_learning_material` |
| GET | `/api/reading/materials/{material_id}/raw` | `[deeptutor/api/routers/reading.py:get_raw]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| POST | `/api/reading/materials/{material_id}/read-aloud` | `[deeptutor/api/routers/reading_extensions.py:read_material_aloud]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| GET | `/api/reading/materials/{material_id}/render` | `[deeptutor/api/routers/reading.py:get_render]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| POST | `/api/reading/materials/{material_id}/retry` | `[deeptutor/api/routers/reading.py:retry_import]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| GET | `/api/reading/materials/{material_id}/revisions` | `[deeptutor/api/routers/reading.py:list_material_revisions]` | mount: `require_learning_surface` |
| GET | `/api/reading/materials/{material_id}/revisions/{revision}/units/{locator}` | `[deeptutor/api/routers/reading.py:get_revision_unit]` | mount: `require_learning_surface` |
| GET | `/api/reading/materials/{material_id}/transcript` | `[deeptutor/api/routers/reading.py:get_transcript]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| GET | `/api/reading/materials/{material_id}/units/{locator}` | `[deeptutor/api/routers/reading.py:get_unit]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| GET | `/api/reading/supported-formats` | `[deeptutor/api/routers/reading.py:supported_formats]` | mount: `require_learning_surface` |
| POST | `/api/reading/receipts` | `[deeptutor/api/routers/reading.py:record_receipt]` | mount: `require_learning_surface` |
| GET | `/api/reading/receipts` | `[deeptutor/api/routers/reading.py:list_receipts]` | mount: `require_learning_surface` |
| GET | `/api/reading/anchors/{evidence_id}` | `[deeptutor/api/routers/reading.py:resolve_evidence_anchor]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| POST | `/api/reading/materials/from-attachment` | `[deeptutor/api/routers/reading.py:material_from_attachment]` | mount: `require_learning_surface`; `assert_learning_material(upload=True)` inside `ingest_chat_attachment` |
| GET | `/api/reading/workspaces` | `[deeptutor/api/routers/reading.py:list_workspaces]` | mount: `require_learning_surface` |
| POST | `/api/reading/workspaces` | `[deeptutor/api/routers/reading.py:create_workspace]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| GET | `/api/reading/workspaces/index` | `[deeptutor/api/routers/reading.py:list_workspace_index]` | mount: `require_learning_surface` |
| DELETE | `/api/reading/workspaces/{workspace_id}` | `[deeptutor/api/routers/reading.py:delete_workspace]` | mount: `require_learning_surface` |
| GET | `/api/reading/workspaces/{workspace_id}` | `[deeptutor/api/routers/reading.py:get_workspace]` | mount: `require_learning_surface` |
| PATCH | `/api/reading/workspaces/{workspace_id}` | `[deeptutor/api/routers/reading.py:update_workspace]` | mount: `require_learning_surface` |
| GET | `/api/reading/workspaces/{workspace_id}/ask-hint` | `[deeptutor/api/routers/reading.py:get_workspace_ask_hint]` | mount: `require_learning_surface` |
| POST | `/api/reading/workspaces/{workspace_id}/materials` | `[deeptutor/api/routers/reading.py:add_workspace_material]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| PUT | `/api/reading/workspaces/{workspace_id}/materials/order` | `[deeptutor/api/routers/reading.py:reorder_workspace_materials]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| DELETE | `/api/reading/workspaces/{workspace_id}/materials/{material_id}` | `[deeptutor/api/routers/reading.py:remove_workspace_material]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| PUT | `/api/reading/workspaces/{workspace_id}/materials/{material_id}/active` | `[deeptutor/api/routers/reading.py:activate_workspace_material]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| POST | `/api/reading/workspaces/{workspace_id}/notebook` | `[deeptutor/api/routers/reading.py:capture_reading_to_notebook]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| POST | `/api/reading/workspaces/{workspace_id}/notes/organize` | `[deeptutor/api/routers/reading.py:organize_reading_notes]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| GET | `/api/reading/workspaces/{workspace_id}/sessions` | `[deeptutor/api/routers/reading.py:list_reading_sessions]` | mount: `require_learning_surface` |
| POST | `/api/reading/workspaces/{workspace_id}/sessions` | `[deeptutor/api/routers/reading.py:create_reading_session]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| DELETE | `/api/reading/workspaces/{workspace_id}/sessions/{session_id}` | `[deeptutor/api/routers/reading.py:delete_reading_session]` | mount: `require_learning_surface` |
| PATCH | `/api/reading/workspaces/{workspace_id}/sessions/{session_id}` | `[deeptutor/api/routers/reading.py:rename_reading_session]` | mount: `require_learning_surface` |
| POST | `/api/reading/workspaces/{workspace_id}/sessions/{session_id}/links` | `[deeptutor/api/routers/reading.py:link_reading_session]` | mount: `require_learning_surface` |
| DELETE | `/api/reading/workspaces/{workspace_id}/sessions/{session_id}/links/{target_session_id}` | `[deeptutor/api/routers/reading.py:unlink_reading_session]` | mount: `require_learning_surface` |
| GET | `/api/sessions` | `[deeptutor/api/routers/sessions.py:list_sessions]` | mount: `require_learning_surface` |
| GET | `/api/sessions/capabilities` | `[deeptutor/api/routers/sessions.py:session_store_capabilities]` | mount: `require_learning_surface` |
| GET | `/api/sessions/recycle-bin` | `[deeptutor/api/routers/sessions.py:list_recycle_bin]` | mount: `require_learning_surface` |
| GET | `/api/sessions/search` | `[deeptutor/api/routers/sessions.py:search_sessions]` | mount: `require_learning_surface` |
| POST | `/api/sessions/submission-replacement` | `[deeptutor/api/routers/sessions.py:replace_submission]` | mount: `require_learning_surface` |
| DELETE | `/api/sessions/{session_id}` | `[deeptutor/api/routers/sessions.py:delete_session]` | mount: `require_learning_surface` |
| GET | `/api/sessions/{session_id}` | `[deeptutor/api/routers/sessions.py:get_session]` | mount: `require_learning_surface` |
| PATCH | `/api/sessions/{session_id}` | `[deeptutor/api/routers/sessions.py:rename_session]` | mount: `require_learning_surface` |
| GET | `/api/sessions/{session_id}/ask-hint` | `[deeptutor/api/routers/sessions.py:get_session_ask_hint]` | mount: `require_learning_surface` |
| PUT | `/api/sessions/{session_id}/branch-selection` | `[deeptutor/api/routers/sessions.py:update_branch_selection]` | mount: `require_learning_surface` |
| PUT | `/api/sessions/{session_id}/document-session` | `[deeptutor/api/routers/sessions.py:update_document_session]` | mount: `require_learning_surface` |
| DELETE | `/api/sessions/{session_id}/messages/{message_id}` | `[deeptutor/api/routers/sessions.py:delete_turn_by_message]` | mount: `require_learning_surface` |
| GET | `/api/sessions/{session_id}/messages/{message_id}/events` | `[deeptutor/api/routers/sessions.py:get_message_events]` | mount: `require_learning_surface` |
| POST | `/api/sessions/{session_id}/migrate-watching` | `[deeptutor/api/routers/sessions.py:migrate_watching_session]` | mount: `require_learning_surface` |
| PATCH | `/api/sessions/{session_id}/organization` | `[deeptutor/api/routers/sessions.py:update_session_organization]` | mount: `require_learning_surface`; local policy/scope calls: `service.validate_chat_binding` |
| DELETE | `/api/sessions/{session_id}/purge` | `[deeptutor/api/routers/sessions.py:purge_session]` | mount: `require_learning_surface` |
| POST | `/api/sessions/{session_id}/quiz-results` | `[deeptutor/api/routers/sessions.py:record_quiz_results]` | mount: `require_learning_surface` |
| PATCH | `/api/sessions/{session_id}/reply-language` | `[deeptutor/api/routers/sessions.py:update_session_reply_language]` | mount: `require_learning_surface` |
| POST | `/api/sessions/{session_id}/restore` | `[deeptutor/api/routers/sessions.py:restore_session]` | mount: `require_learning_surface` |
| GET | `/api/settings` | `[deeptutor/api/routers/settings.py:get_settings]` | mount: `require_learning_surface` |
| POST | `/api/settings/apply` | `[deeptutor/api/routers/settings.py:apply_catalog]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| POST | `/api/settings/apply/provider` | `[deeptutor/api/routers/settings.py:apply_provider_edit]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| POST | `/api/settings/apply/registry` | `[deeptutor/api/routers/settings.py:apply_registry_edit]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| POST | `/api/settings/apply/service` | `[deeptutor/api/routers/settings.py:apply_catalog_service]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| GET | `/api/settings/catalog` | `[deeptutor/api/routers/settings.py:get_catalog]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| PUT | `/api/settings/catalog` | `[deeptutor/api/routers/settings.py:update_catalog]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| GET | `/api/settings/chat-attachments` | `[deeptutor/api/routers/settings.py:get_chat_attachment_settings]` | mount: `require_learning_surface` |
| PUT | `/api/settings/chat-attachments` | `[deeptutor/api/routers/settings.py:update_chat_attachment_settings]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| PUT | `/api/settings/chat-response-timeout` | `[deeptutor/api/routers/settings.py:update_chat_response_timeout]` | mount: `require_learning_surface` |
| GET | `/api/settings/chat-starters` | `[deeptutor/api/routers/settings.py:get_chat_starter_settings]` | mount: `require_learning_surface` |
| PUT | `/api/settings/chat-starters` | `[deeptutor/api/routers/settings.py:update_chat_starter_settings]` | mount: `require_learning_surface` |
| GET | `/api/settings/document-parsing` | `[deeptutor/api/routers/settings.py:get_document_parsing_settings]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| PUT | `/api/settings/document-parsing` | `[deeptutor/api/routers/settings.py:update_document_parsing_settings]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| POST | `/api/settings/document-parsing/docling/test` | `[deeptutor/api/routers/settings.py:test_docling_remote_connection]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| POST | `/api/settings/document-parsing/install` | `[deeptutor/api/routers/settings.py:start_document_parsing_install]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| POST | `/api/settings/document-parsing/job/cancel` | `[deeptutor/api/routers/settings.py:cancel_document_parsing_job]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| GET | `/api/settings/document-parsing/job/status` | `[deeptutor/api/routers/settings.py:document_parsing_job_status]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| POST | `/api/settings/document-parsing/models/download` | `[deeptutor/api/routers/settings.py:start_document_parsing_model_download]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| POST | `/api/settings/document-parsing/test` | `[deeptutor/api/routers/settings.py:test_document_parsing]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| POST | `/api/settings/document-parsing/tika/test` | `[deeptutor/api/routers/settings.py:test_tika_remote_connection]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| DELETE | `/api/settings/draft` | `[deeptutor/api/routers/settings.py:discard_settings_draft]` | mount: `require_learning_surface` |
| GET | `/api/settings/draft` | `[deeptutor/api/routers/settings.py:get_settings_draft]` | mount: `require_learning_surface` |
| PUT | `/api/settings/draft` | `[deeptutor/api/routers/settings.py:update_settings_draft]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| PUT | `/api/settings/enabled-tools` | `[deeptutor/api/routers/settings.py:update_enabled_tools]` | mount: `require_learning_surface` |
| POST | `/api/settings/fetch-models` | `[deeptutor/api/routers/settings.py:fetch_models_from_provider]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| PUT | `/api/settings/language` | `[deeptutor/api/routers/settings.py:update_language]` | mount: `require_learning_surface` |
| GET | `/api/settings/llm-options` | `[deeptutor/api/routers/settings.py:get_llm_options]` | mount: `require_learning_surface` |
| GET | `/api/settings/mcp` | `[deeptutor/api/routers/mcp_settings.py:get_mcp_settings]` | mount: `require_learning_surface`; router: `require_admin` |
| PUT | `/api/settings/mcp` | `[deeptutor/api/routers/mcp_settings.py:update_mcp_settings]` | mount: `require_learning_surface`; router: `require_admin` |
| DELETE | `/api/settings/mcp/servers/{name}` | `[deeptutor/api/routers/mcp_settings.py:delete_mcp_server]` | mount: `require_learning_surface`; router: `require_admin` |
| PUT | `/api/settings/mcp/servers/{name}` | `[deeptutor/api/routers/mcp_settings.py:upsert_mcp_server]` | mount: `require_learning_surface`; router: `require_admin` |
| POST | `/api/settings/mcp/test` | `[deeptutor/api/routers/mcp_settings.py:test_mcp_server]` | mount: `require_learning_surface`; router: `require_admin` |
| GET | `/api/settings/mineru` | `[deeptutor/api/routers/settings.py:get_mineru_settings]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| PUT | `/api/settings/mineru` | `[deeptutor/api/routers/settings.py:update_mineru_settings]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| POST | `/api/settings/mineru/models/download` | `[deeptutor/api/routers/settings.py:start_mineru_models_download]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| POST | `/api/settings/mineru/models/download/cancel` | `[deeptutor/api/routers/settings.py:cancel_mineru_models_download]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| GET | `/api/settings/mineru/models/download/status` | `[deeptutor/api/routers/settings.py:mineru_models_download_status]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| POST | `/api/settings/mineru/test` | `[deeptutor/api/routers/settings.py:test_mineru_connection]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| POST | `/api/settings/model-capabilities` | `[deeptutor/api/routers/settings.py:resolve_model_capabilities]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| GET | `/api/settings/network` | `[deeptutor/api/routers/settings.py:get_network_settings]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin`, `service.load_auth` |
| PUT | `/api/settings/network` | `[deeptutor/api/routers/settings.py:update_network_settings]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin`, `service.load_auth` |
| GET | `/api/settings/presets` | `[deeptutor/api/routers/settings.py:get_settings_presets]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| POST | `/api/settings/presets/{preset_id}/draft` | `[deeptutor/api/routers/settings.py:stage_settings_preset]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| GET | `/api/settings/profile` | `[deeptutor/api/routers/settings.py:get_settings_profile]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| POST | `/api/settings/profile/diff` | `[deeptutor/api/routers/settings.py:diff_settings_profile]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| POST | `/api/settings/providers/codebuddy/auth/cancel` | `[deeptutor/api/routers/settings.py:cancel_codebuddy_auth]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin`, `get_codebuddy_auth_service` |
| POST | `/api/settings/providers/codebuddy/auth/logout` | `[deeptutor/api/routers/settings.py:logout_codebuddy_auth]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin`, `get_codebuddy_auth_service` |
| POST | `/api/settings/providers/codebuddy/auth/start` | `[deeptutor/api/routers/settings.py:start_codebuddy_auth]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin`, `get_codebuddy_auth_service` |
| GET | `/api/settings/providers/codebuddy/auth/status` | `[deeptutor/api/routers/settings.py:get_codebuddy_auth_status]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin`, `get_codebuddy_auth_service` |
| POST | `/api/settings/providers/openai-codex/models/reasoning-effort` | `[deeptutor/api/routers/settings.py:update_openai_codex_reasoning_effort]` | mount: `require_learning_surface`; local policy/scope calls: `_require_codex_oauth_actor`, `get_codex_oauth_service` |
| POST | `/api/settings/providers/openai-codex/models/refresh` | `[deeptutor/api/routers/settings.py:refresh_openai_codex_models]` | mount: `require_learning_surface`; local policy/scope calls: `_require_codex_oauth_actor`, `get_codex_oauth_service` |
| POST | `/api/settings/providers/openai-codex/oauth/cancel` | `[deeptutor/api/routers/settings.py:cancel_openai_codex_oauth]` | mount: `require_learning_surface`; local policy/scope calls: `_require_codex_oauth_actor`, `get_codex_oauth_service` |
| POST | `/api/settings/providers/openai-codex/oauth/complete` | `[deeptutor/api/routers/settings.py:complete_openai_codex_oauth]` | mount: `require_learning_surface`; local policy/scope calls: `_require_codex_oauth_actor`, `get_codex_oauth_service` |
| POST | `/api/settings/providers/openai-codex/oauth/logout` | `[deeptutor/api/routers/settings.py:logout_openai_codex_oauth]` | mount: `require_learning_surface`; local policy/scope calls: `_require_codex_oauth_actor`, `get_codex_oauth_service` |
| POST | `/api/settings/providers/openai-codex/oauth/start` | `[deeptutor/api/routers/settings.py:start_openai_codex_oauth]` | mount: `require_learning_surface`; local policy/scope calls: `_require_codex_oauth_actor`, `get_codex_oauth_service` |
| GET | `/api/settings/providers/openai-codex/oauth/status` | `[deeptutor/api/routers/settings.py:get_openai_codex_oauth_status]` | mount: `require_learning_surface`; local policy/scope calls: `_require_codex_oauth_actor`, `get_codex_oauth_service` |
| GET | `/api/settings/readiness` | `[deeptutor/api/routers/settings.py:get_settings_readiness]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| POST | `/api/settings/reset` | `[deeptutor/api/routers/settings.py:reset_settings]` | mount: `require_learning_surface` |
| POST | `/api/settings/services/{service}/preview` | `[deeptutor/api/routers/settings.py:preview_service]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| GET | `/api/settings/sidebar` | `[deeptutor/api/routers/settings.py:get_sidebar_settings]` | mount: `require_learning_surface` |
| PUT | `/api/settings/sidebar/description` | `[deeptutor/api/routers/settings.py:update_sidebar_description]` | mount: `require_learning_surface` |
| PUT | `/api/settings/sidebar/nav-order` | `[deeptutor/api/routers/settings.py:update_sidebar_nav_order]` | mount: `require_learning_surface` |
| POST | `/api/settings/test-provider` | `[deeptutor/api/routers/settings.py:test_provider_connection]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| POST | `/api/settings/tests/{service}/start` | `[deeptutor/api/routers/settings.py:start_service_test]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| POST | `/api/settings/tests/{service}/{run_id}/cancel` | `[deeptutor/api/routers/settings.py:cancel_service_test]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| GET | `/api/settings/tests/{service}/{run_id}/events` | `[deeptutor/api/routers/settings.py:stream_service_test_events]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| PUT | `/api/settings/theme` | `[deeptutor/api/routers/settings.py:update_theme]` | mount: `require_learning_surface` |
| GET | `/api/settings/themes` | `[deeptutor/api/routers/settings.py:get_themes]` | mount: `require_learning_surface` |
| POST | `/api/settings/tour/complete` | `[deeptutor/api/routers/settings.py:complete_tour]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| POST | `/api/settings/tour/reopen` | `[deeptutor/api/routers/settings.py:reopen_tour]` | mount: `require_learning_surface` |
| GET | `/api/settings/tour/status` | `[deeptutor/api/routers/settings.py:tour_status]` | mount: `require_learning_surface` |
| GET | `/api/settings/ui` | `[deeptutor/api/routers/settings.py:get_ui_settings]` | No auth dependency or local guard call declared; see endpoint behavior. |
| PUT | `/api/settings/ui` | `[deeptutor/api/routers/settings.py:update_ui_settings]` | mount: `require_learning_surface` |
| GET | `/api/settings/usage` | `[deeptutor/api/routers/settings.py:get_usage_statistics]` | mount: `require_learning_surface` |
| GET | `/api/settings/video-learning` | `[deeptutor/api/routers/video_learning.py:get_video_learning_settings]` | mount: `require_admin` |
| PUT | `/api/settings/video-learning` | `[deeptutor/api/routers/video_learning.py:update_video_learning_settings]` | mount: `require_admin` |
| POST | `/api/settings/video-learning/test-invidious` | `[deeptutor/api/routers/video_learning.py:test_invidious]` | mount: `require_admin` |
| PUT | `/api/settings/voice-autoplay` | `[deeptutor/api/routers/settings.py:update_voice_autoplay]` | mount: `require_learning_surface` |
| PUT | `/api/settings/voice-math-speak` | `[deeptutor/api/routers/settings.py:update_voice_math_speak]` | mount: `require_learning_surface` |
| POST | `/api/settings/voice/preview` | `[deeptutor/api/routers/settings.py:preview_voice]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| POST | `/api/settings/voice/voices` | `[deeptutor/api/routers/settings.py:list_voice_choices]` | mount: `require_learning_surface`; local policy/scope calls: `_require_settings_admin` |
| GET | `/api/settings/workspace` | `[deeptutor/api/routers/workspace.py:get_workspace_settings]` | mount: `require_learning_surface` |
| PUT | `/api/settings/workspace` | `[deeptutor/api/routers/workspace.py:update_workspace]` | mount: `require_learning_surface` |
| GET | `/api/settings/workspace/data/discover` | `[deeptutor/api/routers/workspace.py:discover_workspace_data]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_migration_access` |
| POST | `/api/settings/workspace/data/export` | `[deeptutor/api/routers/workspace.py:export_workspace_data]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_migration_access` |
| GET | `/api/settings/workspace/data/exports/{operation_id}` | `[deeptutor/api/routers/workspace.py:download_workspace_export]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_migration_access` |
| POST | `/api/settings/workspace/data/migrate` | `[deeptutor/api/routers/workspace.py:migrate_workspace_data]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_migration_access` |
| GET | `/api/settings/workspace/data/operations` | `[deeptutor/api/routers/workspace.py:workspace_data_operations]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_migration_access` |
| POST | `/api/settings/workspace/data/operations/{operation_id}/recover` | `[deeptutor/api/routers/workspace.py:recover_workspace_migration]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_migration_access` |
| POST | `/api/settings/workspace/data/preview` | `[deeptutor/api/routers/workspace.py:preview_workspace_data]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_migration_access` |
| POST | `/api/settings/workspace/knowledge-bases/move` | `[deeptutor/api/routers/workspace.py:move_knowledge_base]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_migration_access` |
| POST | `/api/settings/workspace/knowledge-bases/preview-move` | `[deeptutor/api/routers/workspace.py:preview_knowledge_move]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_migration_access` |
| GET | `/api/settings/workspace/registrations` | `[deeptutor/api/routers/workspace.py:list_workspaces]` | mount: `require_learning_surface` |
| POST | `/api/settings/workspace/registrations` | `[deeptutor/api/routers/workspace.py:create_workspace]` | mount: `require_learning_surface` |
| POST | `/api/settings/workspace/registrations/migrate-root` | `[deeptutor/api/routers/workspace.py:migrate_workspace_root]` | mount: `require_learning_surface`; local policy/scope calls: `assert_no_pending_recovery` |
| GET | `/api/settings/workspace/registrations/system-snapshot` | `[deeptutor/api/routers/workspace.py:system_workspace_snapshot]` | mount: `require_learning_surface` |
| POST | `/api/settings/workspace/registrations/system-snapshot` | `[deeptutor/api/routers/workspace.py:system_workspace_snapshot]` | mount: `require_learning_surface` |
| PATCH | `/api/settings/workspace/registrations/{workspace_id}` | `[deeptutor/api/routers/workspace.py:update_registered_workspace]` | mount: `require_learning_surface`; local policy/scope calls: `assert_no_pending_recovery` |
| POST | `/api/settings/workspace/registrations/{workspace_id}/migrate` | `[deeptutor/api/routers/workspace.py:migrate_registered_workspace]` | mount: `require_learning_surface`; local policy/scope calls: `assert_no_pending_recovery` |
| GET | `/api/settings/workspace/resource-usage` | `[deeptutor/api/routers/workspace.py:workspace_resource_usage]` | mount: `require_learning_surface` |
| GET | `/api/settings/workspace/resources` | `[deeptutor/api/routers/workspace.py:workspace_resource_catalog]` | mount: `require_learning_surface` |
| POST | `/api/settings/workspace/validate` | `[deeptutor/api/routers/workspace.py:validate_workspace]` | mount: `require_learning_surface` |
| POST | `/api/skills/create` | `[deeptutor/api/routers/skills.py:create_skill]` | mount: `require_learning_surface` |
| GET | `/api/skills/hub/catalog` | `[deeptutor/api/routers/skills.py:hub_catalog]` | mount: `require_learning_surface` |
| GET | `/api/skills/hub/detail` | `[deeptutor/api/routers/skills.py:hub_detail]` | mount: `require_learning_surface` |
| POST | `/api/skills/install` | `[deeptutor/api/routers/skills.py:install_skill]` | mount: `require_learning_surface` |
| GET | `/api/skills/list` | `[deeptutor/api/routers/skills.py:list_skills]` | mount: `require_learning_surface` |
| POST | `/api/skills/tags/create` | `[deeptutor/api/routers/skills.py:create_tag]` | mount: `require_learning_surface` |
| GET | `/api/skills/tags/list` | `[deeptutor/api/routers/skills.py:list_tags]` | mount: `require_learning_surface` |
| DELETE | `/api/skills/tags/{tag}` | `[deeptutor/api/routers/skills.py:delete_tag]` | mount: `require_learning_surface` |
| PUT | `/api/skills/tags/{tag}` | `[deeptutor/api/routers/skills.py:rename_tag]` | mount: `require_learning_surface` |
| DELETE | `/api/skills/{name}` | `[deeptutor/api/routers/skills.py:delete_skill]` | mount: `require_learning_surface` |
| GET | `/api/skills/{name}` | `[deeptutor/api/routers/skills.py:get_skill]` | mount: `require_learning_surface` |
| PUT | `/api/skills/{name}` | `[deeptutor/api/routers/skills.py:update_skill]` | mount: `require_learning_surface` |
| GET | `/api/space/cli-apps/apps` | `[deeptutor/api/routers/space_cli_apps.py:list_apps]` | mount: `require_learning_surface`; local policy/scope calls: `current_owner_id` |
| DELETE | `/api/space/cli-apps/apps/{app_id}` | `[deeptutor/api/routers/space_cli_apps.py:uninstall]` | mount: `require_learning_surface`; handler: `require_admin`; local policy/scope calls: `current_owner_id` |
| PUT | `/api/space/cli-apps/apps/{app_id}/enabled` | `[deeptutor/api/routers/space_cli_apps.py:set_enabled]` | mount: `require_learning_surface`; local policy/scope calls: `current_owner_id` |
| GET | `/api/space/cli-apps/catalog` | `[deeptutor/api/routers/space_cli_apps.py:get_catalog]` | mount: `require_learning_surface` |
| POST | `/api/space/cli-apps/catalog/{app_id}/install` | `[deeptutor/api/routers/space_cli_apps.py:install]` | mount: `require_learning_surface`; handler: `require_admin`; local policy/scope calls: `current_owner_id` |
| GET | `/api/space/mcp/catalog` | `[deeptutor/api/routers/space_mcp.py:get_catalog]` | mount: `require_learning_surface`; local policy/scope calls: `current_owner_id` |
| POST | `/api/space/mcp/catalog/{entry_id}/install` | `[deeptutor/api/routers/space_mcp.py:install_catalog_entry]` | mount: `require_learning_surface`; local policy/scope calls: `assert_name_available`, `current_owner_id`, `oauth.oauth_state` |
| GET | `/api/space/mcp/oauth/callback` | `[deeptutor/api/routers/space_mcp.py:oauth_callback]` | mount: `require_learning_surface`; local policy/scope calls: `oauth.complete_authorization` |
| GET | `/api/space/mcp/servers` | `[deeptutor/api/routers/space_mcp.py:list_servers]` | mount: `require_learning_surface`; local policy/scope calls: `current_owner_id`, `oauth.oauth_state` |
| DELETE | `/api/space/mcp/servers/{name}` | `[deeptutor/api/routers/space_mcp.py:remove_server]` | mount: `require_learning_surface`; local policy/scope calls: `current_owner_id`, `oauth.oauth_state` |
| PUT | `/api/space/mcp/servers/{name}` | `[deeptutor/api/routers/space_mcp.py:upsert_server]` | mount: `require_learning_surface`; local policy/scope calls: `_extract_credentials`, `assert_name_available`, `current_owner_id`, `oauth.oauth_state` |
| POST | `/api/space/mcp/servers/{name}/authorize` | `[deeptutor/api/routers/space_mcp.py:authorize_server]` | mount: `require_learning_surface`; local policy/scope calls: `current_owner_id`, `oauth.begin_authorization`, `oauth.oauth_redirect_uri` |
| POST | `/api/space/mcp/servers/{name}/test` | `[deeptutor/api/routers/space_mcp.py:test_server]` | mount: `require_learning_surface`; local policy/scope calls: `current_owner_id` |
| GET | `/api/subagents/backends/options` | `[deeptutor/api/routers/subagents.py:backend_options]` | mount: `require_learning_surface` |
| POST | `/api/subagents/backends/{kind}/sync` | `[deeptutor/api/routers/subagents.py:sync_backend]` | mount: `require_learning_surface` |
| GET | `/api/subagents/connections` | `[deeptutor/api/routers/subagents.py:list_connections]` | mount: `require_learning_surface` |
| POST | `/api/subagents/connections` | `[deeptutor/api/routers/subagents.py:create_connection]` | mount: `require_learning_surface`; local policy/scope calls: `assert_path_allowed` |
| DELETE | `/api/subagents/connections/{name}` | `[deeptutor/api/routers/subagents.py:delete_connection]` | mount: `require_learning_surface` |
| POST | `/api/subagents/connections/{name}/message` | `[deeptutor/api/routers/subagents.py:message_connection]` | mount: `require_learning_surface` |
| GET | `/api/subagents/detect` | `[deeptutor/api/routers/subagents.py:detect_subagents]` | mount: `require_learning_surface` |
| GET | `/api/subagents/settings` | `[deeptutor/api/routers/subagents.py:get_settings]` | mount: `require_learning_surface` |
| PUT | `/api/subagents/settings` | `[deeptutor/api/routers/subagents.py:update_settings]` | mount: `require_learning_surface`; handler: `require_admin` |
| GET | `/api/system/memory` | `[deeptutor/api/routers/system.py:get_memory_usage]` | mount: `require_learning_surface` |
| GET | `/api/system/runtime` | `[deeptutor/api/routers/system.py:get_runtime_status]` | mount: `require_learning_surface`; handler: `require_admin` |
| GET | `/api/system/status` | `[deeptutor/api/routers/system.py:get_system_status]` | mount: `require_learning_surface` |
| POST | `/api/system/test/embeddings` | `[deeptutor/api/routers/system.py:test_embeddings_connection]` | mount: `require_learning_surface` |
| POST | `/api/system/test/llm` | `[deeptutor/api/routers/system.py:test_llm_connection]` | mount: `require_learning_surface` |
| POST | `/api/system/test/search` | `[deeptutor/api/routers/system.py:test_search_connection]` | mount: `require_learning_surface` |
| GET | `/api/system/update` | `[deeptutor/api/routers/system.py:get_update_status]` | mount: `require_learning_surface` |
| POST | `/api/system/update` | `[deeptutor/api/routers/system.py:request_managed_update]` | mount: `require_learning_surface`; handler: `require_admin` |
| POST | `/api/system/update/check` | `[deeptutor/api/routers/system.py:check_for_update]` | mount: `require_learning_surface`; handler: `require_admin` |
| GET | `/api/system/update/job` | `[deeptutor/api/routers/system.py:get_update_job]` | mount: `require_learning_surface` |
| PUT | `/api/system/update/settings` | `[deeptutor/api/routers/system.py:update_check_settings]` | mount: `require_learning_surface`; handler: `require_admin` |
| GET | `/api/task-board` | `[deeptutor/api/routers/task_board.py:get_board]` | mount: `require_learning_surface` |
| POST | `/api/task-board/cards` | `[deeptutor/api/routers/task_board.py:create_card]` | mount: `require_learning_surface` |
| PATCH | `/api/task-board/cards/{card_id}` | `[deeptutor/api/routers/task_board.py:update_card]` | mount: `require_learning_surface` |
| PUT | `/api/task-board/colors` | `[deeptutor/api/routers/task_board.py:update_colors]` | mount: `require_learning_surface` |
| GET | `/api/task-board/events` | `[deeptutor/api/routers/task_board.py:board_events]` | mount: `require_learning_surface` |
| PUT | `/api/task-board/sessions/{session_id}` | `[deeptutor/api/routers/task_board.py:link_tasks]` | mount: `require_learning_surface` |
| PATCH | `/api/task-board/sessions/{session_id}/status` | `[deeptutor/api/routers/task_board.py:link_status]` | mount: `require_learning_surface` |
| GET | `/api/tools` | `[deeptutor/api/routers/tools.py:list_builtin_tools]` | mount: `require_learning_surface`; local policy/scope calls: `capability_tool_owners` |
| POST | `/api/video-learning/invidious/account/authorize` | `[deeptutor/api/routers/video_learning.py:authorize_invidious_account]` | mount: `require_learning_surface`; local policy/scope calls: `current_owner_id`, `invidious_account.begin_invidious_account_authorization` |
| GET | `/api/video-learning/invidious/account/callback` | `[deeptutor/api/routers/video_learning.py:invidious_account_callback]` | mount: `require_learning_surface`; local policy/scope calls: `current_owner_id`, `invidious_account.authorization_failure_code`, `invidious_account.complete_invidious_account_authorization` |
| POST | `/api/video-learning/invidious/account/disconnect` | `[deeptutor/api/routers/video_learning.py:disconnect_invidious_account]` | mount: `require_learning_surface`; local policy/scope calls: `current_owner_id` |
| GET | `/api/video-learning/invidious/account/status` | `[deeptutor/api/routers/video_learning.py:get_invidious_account_status]` | mount: `require_learning_surface`; local policy/scope calls: `current_owner_id` |
| GET | `/api/video-learning/invidious/browse/{kind}` | `[deeptutor/api/routers/video_learning.py:browse_invidious]` | mount: `require_learning_surface`; local policy/scope calls: `current_owner_id` |
| POST | `/api/video-learning/materials/resolve` | `[deeptutor/api/routers/video_learning.py:resolve_video]` | mount: `require_learning_surface` |
| GET | `/api/video-learning/materials/{material_id}` | `[deeptutor/api/routers/video_learning.py:get_video_material]` | mount: `require_learning_surface` |
| POST | `/api/video-learning/materials/{material_id}/mark-suggestions` | `[deeptutor/api/routers/video_learning.py:suggest_video_marks]` | mount: `require_learning_surface` |
| GET | `/api/video-learning/materials/{material_id}/marks` | `[deeptutor/api/routers/video_learning.py:list_video_marks]` | mount: `require_learning_surface` |
| POST | `/api/video-learning/materials/{material_id}/marks` | `[deeptutor/api/routers/video_learning.py:create_video_mark]` | mount: `require_learning_surface` |
| DELETE | `/api/video-learning/materials/{material_id}/marks/{mark_id}` | `[deeptutor/api/routers/video_learning.py:delete_video_mark]` | mount: `require_learning_surface` |
| GET | `/api/video-learning/materials/{material_id}/marks/{mark_id}` | `[deeptutor/api/routers/video_learning.py:get_video_mark]` | mount: `require_learning_surface` |
| PATCH | `/api/video-learning/materials/{material_id}/marks/{mark_id}` | `[deeptutor/api/routers/video_learning.py:update_video_mark]` | mount: `require_learning_surface` |
| GET | `/api/video-learning/materials/{material_id}/notes` | `[deeptutor/api/routers/video_learning.py:list_video_notes]` | mount: `require_learning_surface` |
| POST | `/api/video-learning/materials/{material_id}/notes` | `[deeptutor/api/routers/video_learning.py:create_video_note]` | mount: `require_learning_surface` |
| GET | `/api/video-learning/materials/{material_id}/notes.md` | `[deeptutor/api/routers/video_learning.py:export_video_notes]` | mount: `require_learning_surface` |
| DELETE | `/api/video-learning/materials/{material_id}/notes/{note_id}` | `[deeptutor/api/routers/video_learning.py:delete_video_note]` | mount: `require_learning_surface` |
| PUT | `/api/video-learning/materials/{material_id}/notes/{note_id}` | `[deeptutor/api/routers/video_learning.py:update_video_note]` | mount: `require_learning_surface` |
| PUT | `/api/video-learning/materials/{material_id}/progress` | `[deeptutor/api/routers/video_learning.py:save_video_progress]` | mount: `require_learning_surface` |
| GET | `/api/video-learning/materials/{material_id}/stream/{format_id}` | `[deeptutor/api/routers/video_learning.py:stream_video]` | mount: `require_learning_surface` |
| HEAD | `/api/video-learning/materials/{material_id}/stream/{format_id}` | `[deeptutor/api/routers/video_learning.py:stream_video]` | mount: `require_learning_surface` |
| GET | `/api/video-learning/materials/{material_id}/subtitles.vtt` | `[deeptutor/api/routers/video_learning.py:get_video_subtitles]` | mount: `require_learning_surface` |
| POST | `/api/video-learning/materials/{material_id}/transcript/refresh` | `[deeptutor/api/routers/video_learning.py:refresh_video_transcript]` | mount: `require_learning_surface` |
| POST | `/api/visualizers/bundled/{visualizer_id}/install` | `[deeptutor/api/routers/visualizers.py:install_bundled]` | mount: `require_learning_surface` |
| POST | `/api/visualizers/import` | `[deeptutor/api/routers/visualizers.py:import_visualizer]` | mount: `require_learning_surface` |
| GET | `/api/visualizers/list` | `[deeptutor/api/routers/visualizers.py:list_visualizers]` | mount: `require_learning_surface` |
| DELETE | `/api/visualizers/{visualizer_id}` | `[deeptutor/api/routers/visualizers.py:uninstall_visualizer]` | mount: `require_learning_surface` |
| GET | `/api/visualizers/{visualizer_id}/assets/{asset_path:path}` | `[deeptutor/api/routers/visualizers.py:get_visualizer_asset]` | mount: `require_learning_surface` |
| POST | `/api/visualizers/{visualizer_id}/disable` | `[deeptutor/api/routers/visualizers.py:disable_visualizer]` | mount: `require_learning_surface` |
| POST | `/api/visualizers/{visualizer_id}/enable` | `[deeptutor/api/routers/visualizers.py:enable_visualizer]` | mount: `require_learning_surface` |
| POST | `/api/voice/stt` | `[deeptutor/api/routers/voice.py:speech_to_text]` | mount: `require_learning_surface` |
| POST | `/api/voice/tts` | `[deeptutor/api/routers/voice.py:text_to_speech]` | mount: `require_learning_surface` |
| GET | `/files/attachments/{session_id}/{attachment_id}/{filename:path}` | `[deeptutor/api/routers/attachments.py:get_attachment]` | mount: `require_learning_surface` |
| GET | `/files/library/` | `[deeptutor/api/routers/file_library.py:list_library_files]` | mount: `require_learning_surface`; handler: `require_auth` |
| POST | `/files/library/` | `[deeptutor/api/routers/file_library.py:add_library_file]` | mount: `require_learning_surface`; handler: `require_auth` |
| GET | `/files/library/search` | `[deeptutor/api/routers/file_library.py:search_library_files]` | mount: `require_learning_surface`; handler: `require_auth` |
| DELETE | `/files/library/{file_id}` | `[deeptutor/api/routers/file_library.py:delete_library_file]` | mount: `require_learning_surface`; handler: `require_auth` |
| GET | `/files/library/{file_id}` | `[deeptutor/api/routers/file_library.py:get_library_file]` | mount: `require_learning_surface`; handler: `require_auth` |
| GET | `/files/library/{file_id}/download` | `[deeptutor/api/routers/file_library.py:download_library_file]` | mount: `require_learning_surface`; handler: `require_auth` |
| HEAD | `/files/library/{file_id}/download` | `[deeptutor/api/routers/file_library.py:download_library_file_head]` | mount: `require_learning_surface`; handler: `require_auth` |
| POST | `/files/library/{file_id}/restore` | `[deeptutor/api/routers/file_library.py:restore_library_file]` | mount: `require_learning_surface`; handler: `require_auth` |
| GET | `/files/outputs/{output_path:path}` | `[deeptutor/api/routers/outputs.py:read_output]` | handler: `require_auth`; local policy/scope calls: `visible_partners` |
| HEAD | `/files/outputs/{output_path:path}` | `[deeptutor/api/routers/outputs.py:read_output]` | handler: `require_auth`; local policy/scope calls: `visible_partners` |
| GET | `/files/workspace-items/{workspace_id}/{workspace_item_id}` | `[deeptutor/api/routers/workspace.py:read_workspace_item]` | handler: `require_auth`; local policy/scope calls: `visible_partners` |
| HEAD | `/files/workspace-items/{workspace_id}/{workspace_item_id}` | `[deeptutor/api/routers/workspace.py:read_workspace_item]` | handler: `require_auth`; local policy/scope calls: `visible_partners` |
| GET | `/health/live` | `[deeptutor/api/main.py:health_live]` | No auth dependency or local guard call declared; see endpoint behavior. |
| GET | `/health/ready` | `[deeptutor/api/main.py:health_ready]` | No auth dependency or local guard call declared; see endpoint behavior. |
| WEBSOCKET | `/ws` | `[deeptutor/api/routers/unified_ws.py:unified_websocket]` | local policy/scope calls: `ws_require_auth` |
| WEBSOCKET | `/ws/books` | `[deeptutor/api/routers/book.py:book_websocket]` | local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `resolve_book`, `ws_require_auth` |
| WEBSOCKET | `/ws/knowledge-bases/{kb_name}/progress` | `[deeptutor/api/routers/knowledge.py:websocket_progress]` | local policy/scope calls: `resolve_kb`, `ws_require_auth` |
| WEBSOCKET | `/ws/mastery-paths` | `[deeptutor/api/routers/mastery_path.py:mastery_topic_websocket]` | local policy/scope calls: `ws_require_auth` |
| WEBSOCKET | `/ws/partner-groups/{group_id}` | `[deeptutor/api/routers/partner_groups.py:partner_group_ws]` | local policy/scope calls: `ws_require_auth` |
| WEBSOCKET | `/ws/partners/{partner_id}` | `[deeptutor/api/routers/partners.py:partner_chat_ws]` | local policy/scope calls: `ws_require_auth` |
| WEBSOCKET | `/ws/questions/generate` | `[deeptutor/api/routers/question.py:websocket_question_generate]` | local policy/scope calls: `ws_require_auth` |
| WEBSOCKET | `/ws/questions/judge` | `[deeptutor/api/routers/quiz_judge.py:websocket_quiz_judge]` | local policy/scope calls: `ws_require_auth` |
| WEBSOCKET | `/ws/questions/mimic` | `[deeptutor/api/routers/question.py:websocket_mimic_generate]` | local policy/scope calls: `ws_require_auth` |

## Verification

The inventory was extracted without app imports: 54 application router mounts, router prefixes/constructor dependencies, every method decorator, handler dependency expression and plugin `add_api_route` loop were reconciled. OpenAPI comparison normalizes Starlette `{name:path}` converters to `{name}`; its only additional source route is the intentionally schema-hidden GET `/api/knowledge-bases/list`. WebSocket coverage comes from source, not OpenAPI. Application tests were not run.


## Slice 1 implementation delta — 2026-11-12

The preceding source snapshot and historical claims remain unchanged. This dated addition describes the reviewed tracking slice; final whole-slice review is pending.

Register [api-responsibilities.md](api-responsibilities.md), owning `deeptutor/api/routers/responsibilities.py` and `deeptutor/api/contracts/responsibility_protocol.py`. Add GET availability, POST commands, GET commands/{command_id}, GET snapshot, GET responsibilities/{id}, GET events under `/api/responsibilities/v1`. These six OpenAPI paths/21 schemas are additive to the historical 560/356; turn routes and protocol remain compatible. Authentication, original dispositions and stream limits are defined by the new owner.


## Slice 2 implementation delta — 2026-11-15

The preceding text and the Slice 1 delta remain unchanged. This dated addition registers the planner-handoff additions; the independent implementation review and results record are still being completed.

[api-responsibilities.md](api-responsibilities.md) now also owns `deeptutor/api/responsibility_worker_listener.py` (the private 127.0.0.1 worker listener, not a public route) and the additive `GET /api/responsibilities/v1/responsibilities/{id}/planning-handoff`. The public OpenAPI gains one path and 11 schemas (567 paths/388 schemas); the listener's `/aven-handoff/v1/*` paths are not registered on the public application. Lifespan placement is in [api-main.md](api-main.md); the worker side is [core-workers.md](core-workers.md).


## Slice 3 implementation delta — 2026-11-16

The preceding text and the Slice 1 and Slice 2 deltas remain unchanged. This dated addition registers the accounting read; the independent implementation review and the results record (`slice_03_results.md`) are still being completed.

[api-responsibilities.md](api-responsibilities.md) now also owns the additive `GET /api/responsibilities/v1/responsibilities/{id}/accounting` (operation `responsibility_v1_accounting_get`, `404 accounting_unsupported` below schema level 3) and the worker protocol 1.1 and `worker_protocol_mismatch` rule of the private listener. The public OpenAPI gains one path and four schemas (568 paths/392 schemas); no `/aven-handoff` path is registered on the public application. [Service](services/responsibility.md), [worker side](core-workers.md).


## Slice 3 closeout navigation — 2026-11-16

The [accounting read](api-responsibilities.md) distinguishes setup from shared capacity using the regenerated `setup` constraint. Its 568 paths/392 schemas are unchanged by the fix round. This index's earlier T8 edit is now explicitly inventoried as H062. [Slice 3 results](../egm/persistent-personal-agent/implementation/slice_03_results.md) records evidence and qualification limits.

## Slice 4 API ownership addition — 2026-11-16

[api-responsibilities.md](api-responsibilities.md) additionally owns `deeptutor/api/routers/responsibility_effects.py` and its four scoped test-effect paths. [api-contracts.md](api-contracts.md) owns `deeptutor/api/contracts/effects_protocol.py` and its additive export merge. The existing private worker-listener owner also covers the isolated effects preparation namespace. It adds no public worker/dispatch/provider endpoint and no turn-v2 change. [N4 results](../egm/persistent-personal-agent/implementation/slice_04_results.md) records final counts and qualification separately.

Historical action/review selectors are optional query parameters on the existing scoped effect-detail GET, not additional paths. They return current parent/intent context alongside read-only selected historical content and decisions; mismatched/foreign IDs remain 404 and no historical context authorizes a command. Public accounting/audit projections remain parent-scoped. The current [results record](../egm/persistent-personal-agent/implementation/slice_04_results.md) is explicitly in progress while final review and broad gates are pending.
