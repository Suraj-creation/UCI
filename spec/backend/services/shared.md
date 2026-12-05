# services/shared

## Overview

Loose modules own common provider/path/auth/persistence plumbing and cross-surface application services: updates/diagnostics, courses/task board, hints/suggestions, media HTTP, key rotation and PocketBase access.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/__init__.py` | Services Layer ============== |
| `deeptutor/services/app_update.py` | Version checks and durable, launcher-managed PyPI updates. |
| `deeptutor/services/auth.py` | Authentication service for AVEN. |
| `deeptutor/services/base_sync.py` | Abstract base class for background source-sync services. |
| `deeptutor/services/chat_hints.py` | General ask-hints — the line the home composer offers before the user types. |
| `deeptutor/services/codebuddy_auth.py` | Process-local coordinator for CodeBuddy SDK authentication. |
| `deeptutor/services/codebuddy_credentials.py` | Read the CodeBuddy desktop/CLI login state without the Agent SDK. |
| `deeptutor/services/courses.py` | Per-user study course registry — the container every learning surface hangs off. |
| `deeptutor/services/courses_state.py` | Best-effort aggregation for the course learning container. |
| `deeptutor/services/doctor.py` | Local and opt-in online diagnostics for the AVEN CLI. |
| `deeptutor/services/file_io.py` | Small, dependency-free helpers for durable service files. |
| `deeptutor/services/generation_http.py` | Shared HTTP plumbing for media-generation providers (imagegen / videogen). |
| `deeptutor/services/github_copilot_auth.py` | GitHub device login and Copilot token exchange. |
| `deeptutor/services/github_copilot_storage.py` | Owner-private GitHub credentials; never import another application's login. |
| `deeptutor/services/i18n.py` | Small runtime i18n helper for backend-facing user messages. |
| `deeptutor/services/keypool.py` | Thread-safe round-robin API key rotation with rate-limit cooldowns. |
| `deeptutor/services/mastery_hints.py` | Ask-hints — the line the study composer shows before the learner types. |
| `deeptutor/services/office_preview.py` | Bounded, cached Office-to-PDF rendering for the file preview drawer. |
| `deeptutor/services/path_service.py` | PathService - centralized runtime storage layout for ``data/user``. |
| `deeptutor/services/pocketbase_client.py` | PocketBase client singleton. |
| `deeptutor/services/provider_registry.py` | Provider registry for AVEN LLM routing. |
| `deeptutor/services/reading_hints.py` | Dynamic composer questions for Immersive Reading. |
| `deeptutor/services/singleflight_cache.py` | Small in-process TTL cache with one async producer per key. |
| `deeptutor/services/suggestions.py` | Starter suggestions — the three lines offered under the home composer. |
| `deeptutor/services/task_board.py` | Account-owned tasks, workspace projections and durable conversation links. |

## Interface

PathService resolves scoped persistence roots. Atomic file helpers replace complete documents; KeyPool rotates keys/cooldowns. The provider registry centralizes identity. Durable update jobs hand off to the launcher, while auth helpers resolve local/PocketBase/device identities and issue tokens.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `VersionCheckError` (RuntimeError) — [deeptutor/services/app_update.py:VersionCheckError]. Raised when official release metadata cannot be validated.
- `UpdateRequestError` (RuntimeError) — [deeptutor/services/app_update.py:UpdateRequestError]. Raised when a managed update cannot be scheduled safely.
- `UpdateInProgressError` (UpdateRequestError) — [deeptutor/services/app_update.py:UpdateInProgressError]. Raised when another update already owns the durable active slot.
- `Installation` — [deeptutor/services/app_update.py:Installation].
- `ReleaseInfo` — [deeptutor/services/app_update.py:ReleaseInfo].
- `VersionCheckResult` — [deeptutor/services/app_update.py:VersionCheckResult].
- `UpdateJob` — [deeptutor/services/app_update.py:UpdateJob].
- `running_under_systemd_service() -> bool` — [deeptutor/services/app_update.py:running_under_systemd_service]. A detached process group does not escape a systemd service cgroup.
- `detect_installation() -> Installation` — [deeptutor/services/app_update.py:detect_installation]. Classify only layouts whose update ownership is unambiguous.
- `VersionCheckService` — [deeptutor/services/app_update.py:VersionCheckService]. Read the latest stable release with a process-local 24-hour cache.
- `Installation.release_repository` identifies the project shown in Settings → About. Checkouts and editable installs use the source distribution's repository. Published containers use the repository recorded in `/etc/deeptutor-release-repository` by the image build. PyPI installs and legacy unmarked containers use `HKUDS/DeepTutor`.
- `VersionCheckService` uses the selected repository for GitHub API and redirect lookups. Both responses must identify a stable tag in that repository. A JSON release's version must agree with its tag link.
- `update_store_root(home: str | Path | None=None) -> Path` — [deeptutor/services/app_update.py:update_store_root].
- `UpdateJobStore` — [deeptutor/services/app_update.py:UpdateJobStore]. Persist one update job across the launcher restart boundary.
- `UpdateJobStore.__init__(self, root: Path) -> None` — [deeptutor/services/app_update.py:UpdateJobStore.__init__].
- `UpdateJobStore.create(self, *, current_version: str, target_version: str) -> UpdateJob` — [deeptutor/services/app_update.py:UpdateJobStore.create].
- `UpdateJobStore.load(self) -> UpdateJob` — [deeptutor/services/app_update.py:UpdateJobStore.load].
- `launcher_available() -> bool` — [deeptutor/services/app_update.py:launcher_available].
- `launch_update_worker(store_root: Path, *, parent_pid: int) -> None` — [deeptutor/services/app_update.py:launch_update_worker]. Launch the trusted worker outside the process tree being replaced.
- `get_version_check_service() -> VersionCheckService` — [deeptutor/services/app_update.py:get_version_check_service].
- `reset_version_check_service_for_tests(service: VersionCheckService | None=None) -> None` — [deeptutor/services/app_update.py:reset_version_check_service_for_tests].
- `TokenPayload` — [deeptutor/services/auth.py:TokenPayload]. Decoded JWT payload.
- `hash_password(plain: str) -> str` — [deeptutor/services/auth.py:hash_password]. Hash a plaintext password. Use this to generate password hashes.
- `verify_password(plain: str, hashed: str) -> bool` — [deeptutor/services/auth.py:verify_password]. Verify a plaintext password against a stored bcrypt hash.
- `is_first_user() -> bool` — [deeptutor/services/auth.py:is_first_user]. Return True when no users exist yet (first registration will become admin).
- `add_user(username: str, plain_password: str, role: Role='user', preset: AccountPreset='standard') -> None` — [deeptutor/services/auth.py:add_user]. Add or update a user in data/user/auth_users.json.
- `list_users() -> list[dict]` — [deeptutor/services/auth.py:list_users]. Return a list of user info dicts (username, role, created_at) — no hashes.
- `delete_user(username: str) -> bool` — [deeptutor/services/auth.py:delete_user]. Remove a user from the store. Returns True if the user existed.
- `set_role(username: str, role: str) -> bool` — [deeptutor/services/auth.py:set_role]. Change the role for an existing user. Returns True on success.
- `set_avatar(username: str, avatar: str) -> bool` — [deeptutor/services/auth.py:set_avatar]. Update the avatar marker for an existing user. Returns True on success.
- `get_user_info(username: str) -> dict | None` — [deeptutor/services/auth.py:get_user_info]. Return the public info dict for a single user, or None if unknown.
- `get_learner_profile(username: str) -> dict[str, Any] | None` — [deeptutor/services/auth.py:get_learner_profile]. Return the structured learner profile for an existing account.
- `set_learner_profile(username: str, profile: dict[str, Any] | None) -> dict[str, Any] | None` — [deeptutor/services/auth.py:set_learner_profile]. Replace the structured learner profile for an existing account.
- `create_token(username: str, role: str='user', user_id: str | None=None, device_credential_id: str='', device_session_nonce: str='') -> str` — [deeptutor/services/auth.py:create_token]. Create a signed JWT for the given username and role.
- `decode_token(token: str) -> TokenPayload | None` — [deeptutor/services/auth.py:decode_token]. Validate a token and return a TokenPayload, or None if invalid.
- `authenticate_pb(username: str, password: str) -> tuple[TokenPayload, str] | None` — [deeptutor/services/auth.py:authenticate_pb]. Authenticate against PocketBase and return (TokenPayload, raw_pb_token).
- `register_pb(username: str, email: str, password: str) -> dict | None` — [deeptutor/services/auth.py:register_pb]. Create a new user in PocketBase.
- `authenticate(username: str, password: str) -> TokenPayload | None` — [deeptutor/services/auth.py:authenticate]. Validate credentials. Returns a TokenPayload on success, None on failure.
- `authenticate_device(pairing_code: str, pin: str) -> TokenPayload | None` — [deeptutor/services/auth.py:authenticate_device]. Exchange a learner device credential for the account's normal JWT identity.
- `is_stale(source: dict, *, stale_hours: float=_DEFAULT_STALE_HOURS) -> bool` — [deeptutor/services/base_sync.py:is_stale]. Return True if *source* hasn't been synced within *stale_hours*.
- `default_base_dir() -> str` — [deeptutor/services/base_sync.py:default_base_dir]. Return the default knowledge-base directory for the current project.
- `BaseSourceSyncService` (ABC) — [deeptutor/services/base_sync.py:BaseSourceSyncService]. Abstract base for periodic source-sync background services.
- `BaseSourceSyncService.__init__(self, *, base_dir: str | None=None, check_interval_s: int=_CHECK_INTERVAL_SECONDS)` — [deeptutor/services/base_sync.py:BaseSourceSyncService.__init__].
- `async BaseSourceSyncService.start(self) -> None` — [deeptutor/services/base_sync.py:BaseSourceSyncService.start].
- `async BaseSourceSyncService.stop(self) -> None` — [deeptutor/services/base_sync.py:BaseSourceSyncService.stop].
- `AskHint` — [deeptutor/services/chat_hints.py:AskHint]. One predicted user line, and what it was written for.
- `async get_ask_hint(session_id: str) -> dict[str, Any]` — [deeptutor/services/chat_hints.py:get_ask_hint]. The line to offer under the home composer, or "" when there is none.
- `CodeBuddyAuthService` — [deeptutor/services/codebuddy_auth.py:CodeBuddyAuthService]. Probe existing SDK auth and keep one browser login flow alive.
- `CodeBuddyAuthService.__init__(self) -> None` — [deeptutor/services/codebuddy_auth.py:CodeBuddyAuthService.__init__].
- `get_codebuddy_auth_service() -> CodeBuddyAuthService` — [deeptutor/services/codebuddy_auth.py:get_codebuddy_auth_service].
- `CodeBuddyAuthUnavailable` (RuntimeError) — [deeptutor/services/codebuddy_credentials.py:CodeBuddyAuthUnavailable]. No usable CodeBuddy login state could be found or refreshed.
- `CodeBuddyCredentials` — [deeptutor/services/codebuddy_credentials.py:CodeBuddyCredentials]. A CodeBuddy OAuth session read from the shared auth file.
- `find_auth_file() -> Path | None` — [deeptutor/services/codebuddy_credentials.py:find_auth_file].
- `load_credentials() -> CodeBuddyCredentials | None` — [deeptutor/services/codebuddy_credentials.py:load_credentials]. Return the current login state, or ``None`` when not signed in.
- `resolve_api_base(domain: str='') -> str` — [deeptutor/services/codebuddy_credentials.py:resolve_api_base]. Return the ``/v2`` API base for the account's deployment.
- `cached_product_endpoint() -> str | None` — [deeptutor/services/codebuddy_credentials.py:cached_product_endpoint].
- `cached_model_catalog() -> list[str]` — [deeptutor/services/codebuddy_credentials.py:cached_model_catalog]. Return the model ids the CLI last cached for this deployment.
- `async refresh_credentials(credentials: CodeBuddyCredentials) -> CodeBuddyCredentials` — [deeptutor/services/codebuddy_credentials.py:refresh_credentials]. Exchange the refresh token for a new access token.
- `async probe_account(credentials: CodeBuddyCredentials) -> str | None` — [deeptutor/services/codebuddy_credentials.py:probe_account]. Validate the session and return a display label, or ``None`` if invalid.
- `CourseNotFoundError` (Exception) — [deeptutor/services/courses.py:CourseNotFoundError].
- `CourseResourceNotFoundError` (Exception) — [deeptutor/services/courses.py:CourseResourceNotFoundError].
- `SyllabusUnitNotFoundError` (Exception) — [deeptutor/services/courses.py:SyllabusUnitNotFoundError].
- `UnknownResourceKindError` (Exception) — [deeptutor/services/courses.py:UnknownResourceKindError].
- `SyllabusUnit` — [deeptutor/services/courses.py:SyllabusUnit]. One ordered unit of what this course is supposed to cover.
- `CourseResource` — [deeptutor/services/courses.py:CourseResource]. One reference from a course to something another system owns.
- `CourseNameConflictError` (Exception) — [deeptutor/services/courses.py:CourseNameConflictError].
- `StudyCourse` — [deeptutor/services/courses.py:StudyCourse]. A course and everything a conversation inside it inherits.
- `CourseService` — [deeptutor/services/courses.py:CourseService]. Small durable registry stored inside the active user's workspace.
- `CourseService.__init__(self, root: Path | None=None) -> None` — [deeptutor/services/courses.py:CourseService.__init__].
- `CourseService.get(self, course_id: str) -> StudyCourse` — [deeptutor/services/courses.py:CourseService.get].
- `CourseService.create(self, *, name: str, description: str='', color: str='', instructions: str='', default_capability: str='', default_persona: str='') -> StudyCourse` — [deeptutor/services/courses.py:CourseService.create].
- `CourseService.update(self, course_id: str, *, name: str | None=None, description: str | None=None, color: str | None=None, instructions: str | None=None, default_capability: str | None=None, default_persona: str | None=None) -> StudyCourse` — [deeptutor/services/courses.py:CourseService.update].
- `CourseService.delete(self, course_id: str) -> None` — [deeptutor/services/courses.py:CourseService.delete].
- `get_course_service() -> CourseService` — [deeptutor/services/courses.py:get_course_service].
- `async resolve_resource_reference(kind: str, ref_id: str) -> dict[str, Any] | None` — [deeptutor/services/courses_state.py:resolve_resource_reference]. Look one reference up in the system that owns that kind.
- `async build_course_resource_candidates() -> dict[str, list[dict[str, str]]]` — [deeptutor/services/courses_state.py:build_course_resource_candidates]. Enumerate attachable resource references, degrading one kind at a time.
- `async build_course_state(course_id: str) -> dict[str, Any]` — [deeptutor/services/courses_state.py:build_course_state]. 课程全景快照。前端课程页与 course_study capability 的工具共用这一个真相源。
- `DoctorCheck` — [deeptutor/services/doctor.py:DoctorCheck]. One diagnostic result shown by ``deeptutor doctor``.
- `DoctorReport` — [deeptutor/services/doctor.py:DoctorReport]. Complete diagnostic report.
- `async run_diagnostics(*, online: bool=False, resolve_llm: Callable[[], Any] | None=None, data_root: Path | None=None, load_rag_config: Callable[[], dict[str, Any]] | None=None, rag_preflight: Callable[[str], dict[str, Any]] | None=None, online_probe: Callable[[Any], Awaitable[None]] | None=None) -> DoctorReport` — [deeptutor/services/doctor.py:run_diagnostics]. Run setup diagnostics without network access unless ``online`` is set.
- `async run_runtime_diagnostics() -> DoctorReport` — [deeptutor/services/doctor.py:run_runtime_diagnostics]. Preflight v2 storage, migrations, and coordination without an LLM call.
- `read_text(path: Path, *, max_retries: int=5) -> str` — [deeptutor/services/file_io.py:read_text]. Read a UTF-8 file written by the atomic helpers below.
- `atomic_write_json(path: Path, payload: dict[str, Any]) -> None` — [deeptutor/services/file_io.py:atomic_write_json]. Write *payload* as UTF-8 JSON without exposing a partial target file.
- `atomic_write_text(path: Path, text: str) -> None` — [deeptutor/services/file_io.py:atomic_write_text]. Write UTF-8 text with a same-directory atomic replacement.
- `exclusive_file_lock(path: Path)` holds a Windows byte-range lock or a Unix advisory lock on the supplied sidecar file for the context's lifetime. This keeps the lock on a stable file while callers replace their data file. [deeptutor/services/file_io.py:exclusive_file_lock]
- `GenerationProviderError` (RuntimeError) — [deeptutor/services/generation_http.py:GenerationProviderError]. Raised when an image/video provider request fails or is misconfigured.
- `decode_base64_media(payload: str, action: str) -> bytes` — [deeptutor/services/generation_http.py:decode_base64_media]. Decode an inline provider result and reject malformed/empty media.
- `build_auth_headers(auth_style: str, api_key: str) -> dict[str, str]` — [deeptutor/services/generation_http.py:build_auth_headers]. Map an ``auth_style`` + key onto request headers.
- `join_api_path(base_url: str, suffix: str) -> str` — [deeptutor/services/generation_http.py:join_api_path]. Append an OpenAI-style path to a configured API base.
- `raise_for_provider(resp: httpx.Response, action: str) -> None` — [deeptutor/services/generation_http.py:raise_for_provider]. Surface a provider error with a trimmed body for diagnostics.
- `CopilotAccess` — [deeptutor/services/github_copilot_auth.py:CopilotAccess].
- `load_github_token() -> GitHubToken | None` — [deeptutor/services/github_copilot_auth.py:load_github_token].
- `async login_github_copilot(print_fn: Callable[[str], None] | None=None) -> GitHubToken` — [deeptutor/services/github_copilot_auth.py:login_github_copilot]. Run GitHub's device flow and persist the resulting OAuth token.
- `async exchange_copilot_token(github_token: str | None=None) -> CopilotAccess` — [deeptutor/services/github_copilot_auth.py:exchange_copilot_token]. Exchange a GitHub OAuth token for a short-lived Copilot API token.
- `CopilotModel` — [deeptutor/services/github_copilot_auth.py:CopilotModel].
- `async fetch_github_copilot_models(access: CopilotAccess) -> list[CopilotModel]` — [deeptutor/services/github_copilot_auth.py:fetch_github_copilot_models]. Keep protocol metadata alongside IDs; omit explicitly unsupported models.
- `async list_github_copilot_models() -> list[str]` — [deeptutor/services/github_copilot_auth.py:list_github_copilot_models].
- `GitHubToken` — [deeptutor/services/github_copilot_storage.py:GitHubToken].
- `GitHubCopilotStorage` — [deeptutor/services/github_copilot_storage.py:GitHubCopilotStorage].
- `GitHubCopilotStorage.__init__(self, owner_root: Path) -> None` — [deeptutor/services/github_copilot_storage.py:GitHubCopilotStorage.__init__].
- `GitHubCopilotStorage.load(self) -> GitHubToken | None` — [deeptutor/services/github_copilot_storage.py:GitHubCopilotStorage.load].
- `GitHubCopilotStorage.save(self, token: GitHubToken) -> None` — [deeptutor/services/github_copilot_storage.py:GitHubCopilotStorage.save].
- `get_github_copilot_storage() -> GitHubCopilotStorage` — [deeptutor/services/github_copilot_storage.py:get_github_copilot_storage].
- `current_language(default: str='en') -> str` — [deeptutor/services/i18n.py:current_language].
- `t(key: str, default: str='', *, language: str | None=None, **kwargs: Any) -> str` — [deeptutor/services/i18n.py:t].
- `KeyPool` — [deeptutor/services/keypool.py:KeyPool]. Rotate keys and cool a key after two HTTP 429 responses.
- `KeyPool.__init__(self, keys: list[str], cooldown_s: int=60) -> None` — [deeptutor/services/keypool.py:KeyPool.__init__].
- `primary_api_key(value: str | list[str] | None) -> str | None` — [deeptutor/services/keypool.py:primary_api_key]. The one key to use where a pool cannot be rotated.
- `AskHint` — [deeptutor/services/mastery_hints.py:AskHint]. One question the learner could ask, and what it was written for.
- `async get_ask_hint(path_id: str, session_id: str='') -> dict[str, Any]` — [deeptutor/services/mastery_hints.py:get_ask_hint]. The question to offer under the composer. ``hint`` is "" when there is none.
- `OfficePreviewError` (Exception) — [deeptutor/services/office_preview.py:OfficePreviewError]. Base class for expected preview conversion failures.
- `OfficePreviewUnavailable` (OfficePreviewError) — [deeptutor/services/office_preview.py:OfficePreviewUnavailable]. LibreOffice is absent on the API host.
- `OfficePreviewTimeout` (OfficePreviewError) — [deeptutor/services/office_preview.py:OfficePreviewTimeout]. LibreOffice did not finish within the preview deadline.
- `OfficePreviewInvalid` (OfficePreviewError) — [deeptutor/services/office_preview.py:OfficePreviewInvalid]. The source or converted PDF exceeds a bound or has an invalid type.
- `OfficePreviewConversionFailed` (OfficePreviewError) — [deeptutor/services/office_preview.py:OfficePreviewConversionFailed]. LibreOffice failed to produce a usable PDF.
- `async render_office_pdf(data: bytes, filename: str, cache_dir: Path) -> bytes` — [deeptutor/services/office_preview.py:render_office_pdf]. Render an Office document without blocking the API event loop.
- `PathService` — [deeptutor/services/path_service.py:PathService]. Runtime path manager rooted at a workspace root.
- `PathService.__init__(self, workspace_root: Path | None=None)` — [deeptutor/services/path_service.py:PathService.__init__].
- `get_path_service() -> PathService` — [deeptutor/services/path_service.py:get_path_service].
- `is_pocketbase_enabled() -> bool` — [deeptutor/services/pocketbase_client.py:is_pocketbase_enabled]. Return True when integrations.pocketbase_url is configured.
- `get_pb_client()` — [deeptutor/services/pocketbase_client.py:get_pb_client]. Return an admin-authenticated PocketBase SDK client (cached singleton).
- `validate_pb_token(token: str) -> dict[str, Any] | None` — [deeptutor/services/pocketbase_client.py:validate_pb_token]. Validate a PocketBase user token and return the user payload dict.
- `async ping_pocketbase() -> bool` — [deeptutor/services/pocketbase_client.py:ping_pocketbase]. Async health check called during FastAPI lifespan startup.
- `ProviderSpec` — [deeptutor/services/provider_registry.py:ProviderSpec]. Single provider metadata entry.
- `canonical_provider_name(name: str | None) -> str | None` — [deeptutor/services/provider_registry.py:canonical_provider_name]. Normalize incoming provider names and legacy aliases.
- `find_by_name(name: str | None) -> ProviderSpec | None` — [deeptutor/services/provider_registry.py:find_by_name].
- `normalize_wire_api(value: Any) -> WireAPI` — [deeptutor/services/provider_registry.py:normalize_wire_api]. Normalize untrusted catalog values to a supported wire protocol.
- `wire_api_for_provider(value: Any, provider: ProviderSpec | str | None) -> WireAPI` — [deeptutor/services/provider_registry.py:wire_api_for_provider]. Return a protocol override only for OpenAI-compatible backends.
- `normalize_api_format(value: Any) -> ApiFormat` — [deeptutor/services/provider_registry.py:normalize_api_format]. Normalize untrusted catalog values to a known API format.
- `api_format_for_provider(value: Any, provider: ProviderSpec | str | None) -> ApiFormat` — [deeptutor/services/provider_registry.py:api_format_for_provider]. Clamp a requested format to what *provider* can actually speak.
- `api_format_from_legacy(provider: ProviderSpec | str | None, wire_api: Any) -> ApiFormat` — [deeptutor/services/provider_registry.py:api_format_from_legacy]. Derive the format a pre-``api_format`` profile has been running with.
- `wire_api_from_api_format(api_format: Any) -> WireAPI` — [deeptutor/services/provider_registry.py:wire_api_from_api_format]. The OpenAI endpoint choice an explicit format implies (``auto`` otherwise).
- `effective_backend(spec: ProviderSpec | None, api_format: Any='auto') -> str` — [deeptutor/services/provider_registry.py:effective_backend]. Which provider implementation serves *spec* under *api_format*.
- `find_by_model(model: str | None) -> ProviderSpec | None` — [deeptutor/services/provider_registry.py:find_by_model].
- `model_overrides_for(model: str | None, spec: ProviderSpec | None) -> dict[str, Any]` — [deeptutor/services/provider_registry.py:model_overrides_for]. Request-parameter overrides *model* needs, whatever route serves it.
- `find_gateway(provider_name: str | None=None, api_key: str | None=None, api_base: str | None=None) -> ProviderSpec | None` — [deeptutor/services/provider_registry.py:find_gateway].
- `strip_provider_prefix(model: str, spec: ProviderSpec | None) -> str` — [deeptutor/services/provider_registry.py:strip_provider_prefix]. Strip the provider/ prefix from a model name if applicable.
- `AskHint` — [deeptutor/services/reading_hints.py:AskHint]. One learner-voiced question and the material it was written for.
- `async get_ask_hint(workspace_id: str, session_id: str='', locator: int | None=None, selection: str='') -> dict[str, Any]` — [deeptutor/services/reading_hints.py:get_ask_hint]. Return a learner question, or an empty hint when generation is unavailable.
- `AsyncSingleFlightTTLCache` (Generic[K, V]) — [deeptutor/services/singleflight_cache.py:AsyncSingleFlightTTLCache]. Bounded insertion-ordered cache plus concurrent request coalescing.
- `AsyncSingleFlightTTLCache.__init__(self, *, limit: int, ttl_seconds: float, value_timestamp: Callable[[V], float], now: Callable[[], float]=time.time) -> None` — [deeptutor/services/singleflight_cache.py:AsyncSingleFlightTTLCache.__init__].
- `Suggestion` — [deeptutor/services/suggestions.py:Suggestion]. One starting point: what it says, and what it sends.
- `SuggestionSet` — [deeptutor/services/suggestions.py:SuggestionSet]. The lines currently on offer, plus what they were generated from.
- `async refresh_suggestions() -> SuggestionSet` — [deeptutor/services/suggestions.py:refresh_suggestions]. One bounded generation per store, shared with automatic refreshes.
- `async get_suggestions() -> dict[str, Any]` — [deeptutor/services/suggestions.py:get_suggestions]. The lines to show now, plus whether a fresher set is being made.
- `StatusColors` (BaseModel) — [deeptutor/services/task_board.py:StatusColors].
- `CreateCard` (BaseModel) — [deeptutor/services/task_board.py:CreateCard].
- `UpdateCard` (BaseModel) — [deeptutor/services/task_board.py:UpdateCard].
- `TaskCard` (CreateCard) — [deeptutor/services/task_board.py:TaskCard].
- `SessionTaskLinks` (BaseModel) — [deeptutor/services/task_board.py:SessionTaskLinks].
- `TaskBoard` (BaseModel) — [deeptutor/services/task_board.py:TaskBoard].
- `LinkTasks` (BaseModel) — [deeptutor/services/task_board.py:LinkTasks].
- `LinkStatus` (BaseModel) — [deeptutor/services/task_board.py:LinkStatus].
- `TaskBoardStore` — [deeptutor/services/task_board.py:TaskBoardStore]. SQLite is the shared authority across tabs, workspaces and API workers.
- `TaskBoardStore.__init__(self, path: Path)` — [deeptutor/services/task_board.py:TaskBoardStore.__init__].
- `TaskBoardStore.read(self) -> TaskBoard` — [deeptutor/services/task_board.py:TaskBoardStore.read].
- `TaskBoardStore.create(self, payload: CreateCard) -> TaskBoard` — [deeptutor/services/task_board.py:TaskBoardStore.create].
- `TaskBoardStore.update(self, card_id: str, payload: UpdateCard) -> TaskBoard` — [deeptutor/services/task_board.py:TaskBoardStore.update].
- `TaskBoardStore.context_text(self, workspace_id: str, session_id: str) -> str` — [deeptutor/services/task_board.py:TaskBoardStore.context_text].
- `get_task_board_store(*, migrate_legacy: bool=True) -> TaskBoardStore` — [deeptutor/services/task_board.py:get_task_board_store]. Resolve the authenticated account, independently of its current workspace.


### Data shapes

- [deeptutor/services/app_update.py:Installation]: `mode: InstallMode`; `current_version: str`; `automatic_update: bool`; `command: str`; `reason: str`.
- [deeptutor/services/app_update.py:ReleaseInfo]: `version: str`; `name: str`; `published_at: str`; `url: str`; `excerpt: str`; `migration_warning: bool`.
- [deeptutor/services/app_update.py:VersionCheckResult]: `current_version: str`; `release: ReleaseInfo`; `checked_at: str`; `cached: bool`.
- [deeptutor/services/app_update.py:UpdateJob]: `id: str`; `status: JobStatus`; `current_version: str`; `target_version: str`; `created_at: str`; `started_at: str | None = None`; `finished_at: str | None = None`; `error: str | None = None`; `restart_home: str | None = None`; `restart_argv: tuple[str, ...] = ()`; `restart_count: int = 0`; `schema_version: int = 1`.
- [deeptutor/services/auth.py:TokenPayload]: `username: str`; `role: str`; `user_id: str = ''`; `device_credential_id: str = ''`; `device_session_nonce: str = ''`.
- [deeptutor/services/chat_hints.py:AskHint]: `hint: str`; `session_id: str`; `generated_at: float`.
- [deeptutor/services/chat_hints.py:_Material]: `transcript: list[tuple[str, str]]`; `transcript_length: int`.
- [deeptutor/services/codebuddy_credentials.py:CodeBuddyCredentials]: `access_token: str`; `refresh_token: str = ''`; `expires_at: float = 0.0`; `refresh_expires_at: float = 0.0`; `user_id: str = ''`; `user_label: str = ''`; `domain: str = ''`; `source: Path | None = None`.
- [deeptutor/services/courses.py:SyllabusUnit]: `id: str`; `position: int`; `title: str`; `topics: list[str] = field(default_factory=list)`; `covered: bool = False`.
- [deeptutor/services/courses.py:CourseResource]: `id: str`; `kind: str`; `ref_id: str`; `label: str`; `position: int`; `added_at: float`.
- [deeptutor/services/courses.py:StudyCourse]: `id: str`; `name: str`; `description: str`; `color: str`; `created_at: float`; `updated_at: float`; `instructions: str = ''`; `agent_notes: str = ''`; `default_capability: str = ''`; `default_persona: str = ''`; `resources: list[CourseResource] = field(default_factory=list)`; `syllabus: list[SyllabusUnit] = field(default_factory=list)`; `status: str = 'active'`; `archived_at: float = 0.0`.
- [deeptutor/services/doctor.py:DoctorCheck]: `key: str`; `label: str`; `status: CheckStatus`; `detail: str`; `required: bool = True`.
- [deeptutor/services/doctor.py:DoctorReport]: `online: bool`; `checks: list[DoctorCheck]`.
- [deeptutor/services/github_copilot_auth.py:CopilotAccess]: `token: str`; `expires_at: float`; `api_base: str`.
- [deeptutor/services/github_copilot_auth.py:CopilotModel]: `id: str`; `supported_endpoints: tuple[str, ...] | None = None`.
- [deeptutor/services/github_copilot_storage.py:GitHubToken]: `access: str = field(repr=False)`; `expires: int`; `account_id: str | None = None`.
- [deeptutor/services/mastery_hints.py:AskHint]: `hint: str`; `knowledge_point_id: str`; `generated_at: float`.
- [deeptutor/services/mastery_hints.py:_Material]: `path_name: str`; `goal: str`; `module_name: str`; `waypoint: str`; `waypoint_type: str`; `status: str`; `transcript: list[tuple[str, str]]`; `anchor: str`.
- [deeptutor/services/provider_registry.py:ProviderSpec]: `name: str`; `keywords: tuple[str, ...]`; `env_key: str`; `display_name: str = ''`; `backend: str = 'openai_compat'`; `env_extras: tuple[tuple[str, str], ...] = ()`; `is_gateway: bool = False`; `is_local: bool = False`; `detect_by_key_prefix: str = ''`; `detect_by_base_keyword: str = ''`; `default_api_base: str = ''`; `strip_model_prefix: bool = False`; `supports_max_completion_tokens: bool = False`; `supports_prompt_caching: bool = False`; `supports_stream_options: bool = True`; `model_overrides: tuple[tuple[str, dict[str, Any]], ...] = ()`; `model_id_families: tuple[str, ...] = ()`; `is_oauth: bool = False`; `is_direct: bool = False`; `thinking_style: str = ''`; `reasoning_model_patterns: tuple[str, ...] = ()`; `native_web_search_models: tuple[str, ...] = ()`; `api_base_by_format: tuple[tuple[str, str], ...] = ()`; `legacy_of: tuple[str, ...] = ()`.
- [deeptutor/services/reading_hints.py:AskHint]: `hint: str`; `material_id: str`; `generated_at: float`.
- [deeptutor/services/reading_hints.py:_Material]: `material_id: str`; `title: str`; `render_mode: str`; `locator: int | None`; `unit_text: str`; `selection: str`; `transcript: list[tuple[str, str]]`; `transcript_length: int`.
- [deeptutor/services/suggestions.py:Suggestion]: `label: str`; `prompt: str`.
- [deeptutor/services/suggestions.py:SuggestionSet]: `suggestions: tuple[Suggestion, ...]`; `language: str`; `generated_at: float`; `fingerprint: str`; `status: str = 'ready'`.
- [deeptutor/services/suggestions.py:_Topic]: `surface: str`; `label: str`; `days_ago: int | None`.
- [deeptutor/services/suggestions.py:_Material]: `profile: str`; `topics: list[_Topic]`.

### Additional caller-facing methods

- `async CodeBuddyAuthService.status(self) -> dict[str, Any]` — [deeptutor/services/codebuddy_auth.py:CodeBuddyAuthService.status].
- `async CodeBuddyAuthService.logout(self) -> dict[str, Any]` — [deeptutor/services/codebuddy_auth.py:CodeBuddyAuthService.logout].

## Depends on / used by

- Direct internal import boundaries: `deeptutor.__version__`, `deeptutor.book.engine`, `deeptutor.knowledge.add_documents`, `deeptutor.learning`, `deeptutor.learning.service`, `deeptutor.learning.storage`, `deeptutor.multi_user.device_credentials`, `deeptutor.multi_user.identity`, `deeptutor.multi_user.knowledge_access`, `deeptutor.multi_user.models`, `deeptutor.multi_user.paths`, `deeptutor.reading`, `deeptutor.reading.catalog_store`, `deeptutor.runtime.agentic.client`, `deeptutor.runtime.coordination`, `deeptutor.runtime.home`, `deeptutor.runtime.process`, `deeptutor.services.codebuddy_credentials`, `deeptutor.services.codex_auth.contracts`, `deeptutor.services.codex_auth.storage`, `deeptutor.services.config`, `deeptutor.services.config.loader`, `deeptutor.services.courses`, `deeptutor.services.file_io`, `deeptutor.services.github_copilot_storage`, `deeptutor.services.llm`, `deeptutor.services.llm.factory`, `deeptutor.services.llm.utils`, `deeptutor.services.memory`, `deeptutor.services.model_selection.runtime`, `deeptutor.services.model_selection.tasks`, `deeptutor.services.notebook.service`, `deeptutor.services.partners`, `deeptutor.services.path_service`, `deeptutor.services.pocketbase_client`, `deeptutor.services.prompt.language`, `deeptutor.services.provider_registry`, `deeptutor.services.rag.factory`, `deeptutor.services.rag.pipelines.lightrag_server.config`, `deeptutor.services.rag.pipelines.weknora.config`, `deeptutor.services.rag.preflight`, `deeptutor.services.session`, `deeptutor.services.session.legacy_migration`, `deeptutor.services.session.organization`, `deeptutor.services.settings.interface_settings`, `deeptutor.services.settings.starter_settings`, `deeptutor.services.singleflight_cache`, `deeptutor.services.workspace`, `deeptutor.services.workspace.context`, `deeptutor.services.workspace.models`, `deeptutor.utils.json_parser`, `deeptutor.utils.secret_files`.
- Observed consumers (static absolute imports): `deeptutor_cli/doctor.py`, `deeptutor_cli/init_cmd.py`, `deeptutor_cli/init_wizard.py`, `deeptutor_cli/kb.py`, `deeptutor_cli/provider_cmd.py`, `deeptutor_cli/setup_config.py`, `deeptutor/api/main.py`, `deeptutor/app/container.py`, `deeptutor/book/engine.py`, `deeptutor/book/learning_overlay.py`, `deeptutor/book/storage.py`, `deeptutor/co_writer/edit_agent.py`, `deeptutor/co_writer/storage.py`, `deeptutor/knowledge/add_documents.py`, `deeptutor/knowledge/indexing_run.py`, `deeptutor/knowledge/initializer.py`, `deeptutor/knowledge/manager.py`, `deeptutor/knowledge/progress_tracker.py`, `deeptutor/learning/migration.py`, `deeptutor/learning/storage.py`, `deeptutor/logging/config.py`, `deeptutor/multi_user/book_access.py`, `deeptutor/multi_user/device_credentials.py`, `deeptutor/multi_user/grants.py`, `deeptutor/multi_user/guardians.py`, `deeptutor/multi_user/identity.py`, `deeptutor/multi_user/paths.py`, `deeptutor/plugins/lifecycle.py`, `deeptutor/plugins/registry.py`, `deeptutor/reading/catalog_store.py`, `deeptutor/reading/epub_bilingual.py`, `deeptutor/reading/store.py`, `deeptutor/runtime/cache_reset.py`, `deeptutor/runtime/launcher.py`, `deeptutor/runtime/update_worker.py`, `deeptutor/tools/exec_tool.py`, `deeptutor/tools/research_tools.py`, `deeptutor/video_learning/service.py`, `deeptutor/visualizers/store.py`, `deeptutor/agents/_shared/tool_runtime.py`, `deeptutor/agents/loop/pipeline.py`, `deeptutor/agents/math_animator/renderer.py`, `deeptutor/agents/math_animator/visual_review.py`, `deeptutor/agents/question/capability.py`, `deeptutor/agents/question/coordinator.py`, `deeptutor/api/routers/auth.py`, `deeptutor/api/routers/book.py`, `deeptutor/api/routers/courses.py`, `deeptutor/api/routers/dashboard.py`, `deeptutor/api/routers/file_library.py`, `deeptutor/api/routers/file_preview.py`, `deeptutor/api/routers/knowledge.py`, `deeptutor/api/routers/marginnote4.py`, `deeptutor/api/routers/mastery_path.py`, `deeptutor/api/routers/mcp_settings.py`, `deeptutor/api/routers/multi_user.py`, `deeptutor/api/routers/outputs.py`, `deeptutor/api/routers/partners.py`, `deeptutor/api/routers/personas.py`, `deeptutor/api/routers/question.py`, `deeptutor/api/routers/question_notebook.py`, `deeptutor/api/routers/reading.py`, `deeptutor/api/routers/sessions.py`, `deeptutor/api/routers/settings.py`, `deeptutor/api/routers/space_cli_apps.py`, `deeptutor/api/routers/space_mcp.py`, `deeptutor/api/routers/system.py`, `deeptutor/api/routers/task_board.py`, `deeptutor/api/routers/workspace.py`, `deeptutor/api/utils/tool_options.py`, `deeptutor/book/blocks/animation.py`, `deeptutor/book/blocks/figure.py`, `deeptutor/book/blocks/interactive.py`, `deeptutor/capabilities/course_study/capability.py`, `deeptutor/capabilities/course_study/tools.py`, `deeptutor/capabilities/marginnote4/store.py`, `deeptutor/runtime/agentic/client.py`, `deeptutor/services/cli_apps/provider.py`, `deeptutor/services/cli_apps/runner.py`, `deeptutor/services/config/context_window_detection.py`, `deeptutor/services/config/knowledge_base_config.py`, `deeptutor/services/config/loader.py`, `deeptutor/services/config/model_catalog.py`, `deeptutor/services/config/provider_links.py`, `deeptutor/services/config/provider_runtime.py`, `deeptutor/services/config/runtime_settings.py`, `deeptutor/services/config/settings_draft.py`, `deeptutor/services/github_source/sync_service.py`, `deeptutor/services/imagegen/__init__.py`, `deeptutor/services/imagegen/config.py`, `deeptutor/services/learning_journal/store.py`, `deeptutor/services/llm/cloud_provider.py`, `deeptutor/services/llm/config.py`, `deeptutor/services/llm/factory.py`, `deeptutor/services/llm/image_caption_cache.py`, `deeptutor/services/llm/openai_http_client.py`, `deeptutor/services/llm/provider_factory.py`, `deeptutor/services/llm/provider_registry.py`, `deeptutor/services/mcp/session_state.py`, `deeptutor/services/memory/paths.py`, `deeptutor/services/memory/store.py`, `deeptutor/services/model_selection/llm.py`, `deeptutor/services/model_selection/reasoning.py`, `deeptutor/services/notebook/service.py`, `deeptutor/services/parsing/cache.py`, `deeptutor/services/parsing/service.py`, `deeptutor/services/partners/interaction.py`, `deeptutor/services/partners/links.py`, `deeptutor/services/partners/runtime.py`, `deeptutor/services/partners/workspace.py`, `deeptutor/services/persona/service.py`, `deeptutor/services/rag/index_versioning.py`, `deeptutor/services/rag/service.py`, `deeptutor/services/rag/source_pages.py`, `deeptutor/services/rag/visual_coverage.py`, `deeptutor/services/sandbox/artifacts.py`, `deeptutor/services/sandbox/service.py`, `deeptutor/services/session/__init__.py`, `deeptutor/services/session/artifact_attachments.py`, `deeptutor/services/session/legacy_migration.py`, `deeptutor/services/session/pocketbase_store.py`, `deeptutor/services/session/sqlite_store.py`, `deeptutor/services/settings/interface_settings.py`, `deeptutor/services/settings/starter_settings.py`, `deeptutor/services/setup/init.py`, `deeptutor/services/skill/credentials.py`, `deeptutor/services/skill/hub.py`, `deeptutor/services/skill/service.py`, `deeptutor/services/storage/attachment_store.py`, `deeptutor/services/storage/file_library.py`, `deeptutor/services/subagent/claude_models.py`, `deeptutor/services/subagent/config.py`, `deeptutor/services/subagent/sessions.py`, `deeptutor/services/videogen/__init__.py`, `deeptutor/services/videogen/config.py`, `deeptutor/services/workspace/context.py`, `deeptutor/services/workspace/data_migration.py`, `deeptutor/services/workspace/kb_move.py`, `deeptutor/services/workspace/knowledge.py`, `deeptutor/services/workspace/service.py`, `deeptutor/services/workspace/session_move.py`, `deeptutor/services/workspace/snapshot.py`, `deeptutor/agents/research/utils/citation_manager.py`, `deeptutor/services/embedding/adapters/base.py`, `deeptutor/services/imagegen/adapters/__init__.py`, `deeptutor/services/imagegen/adapters/chat_completions.py`, `deeptutor/services/imagegen/adapters/dashscope.py`, `deeptutor/services/imagegen/adapters/openai_compat.py`, `deeptutor/services/llm/provider_core/anthropic_provider.py`, `deeptutor/services/llm/provider_core/codebuddy_http_provider.py`, `deeptutor/services/llm/provider_core/codebuddy_models.py`, `deeptutor/services/llm/provider_core/github_copilot_provider.py`, `deeptutor/services/llm/provider_core/openai_compat_provider.py`, `deeptutor/services/memory/consolidator/runs.py`, `deeptutor/services/memory/snapshot/adapters.py`, `deeptutor/services/session/turns/executor.py`, `deeptutor/services/session/turns/lifecycle.py`, `deeptutor/services/session/turns/request_preparer.py`, `deeptutor/services/videogen/adapters/__init__.py`, `deeptutor/services/videogen/adapters/async_task.py`, `deeptutor/services/videogen/adapters/dashscope.py`, `deeptutor/services/memory/consolidator/modes/_runtime.py`, `deeptutor/services/parsing/engines/mineru/checkpoints.py`, `deeptutor/services/parsing/engines/mineru/cloud.py`, `deeptutor/services/parsing/engines/mineru/local.py`, `deeptutor/services/rag/pipelines/graphrag/provider.py`, `deeptutor/services/rag/pipelines/graphrag/storage.py`, `deeptutor/services/rag/pipelines/lightrag/block_policy.py`, `deeptutor/services/rag/pipelines/lightrag/cache_reuse.py`, `deeptutor/services/rag/pipelines/lightrag/ingress.py`, `deeptutor/services/rag/pipelines/lightrag/storage.py`, `deeptutor/services/rag/pipelines/llamaindex/pipeline.py`, `deeptutor/services/rag/pipelines/pageindex/client.py`, `deeptutor/services/rag/pipelines/pageindex/storage.py`.

## Invariants

- File writes use complete atomic replacement [deeptutor/services/file_io.py:atomic_write_json], [deeptutor/services/file_io.py:atomic_write_text].
- Key rotation/cooldown is thread-safe [deeptutor/services/keypool.py:KeyPool].
- Launcher updates retain durable job markers [deeptutor/services/app_update.py:UpdateJobStore].
- Paths resolve through the current scoped service [deeptutor/services/path_service.py:PathService].



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if payload.get('schema_version') != 1` | `ValueError` — Unsupported update job | [deeptutor/services/app_update.py:UpdateJob.from_dict] |
| `if status not in {'pending', 'handoff', 'running', 'restarting', 'succeeded', 'failed'}` | `ValueError` — Invalid update status | [deeptutor/services/app_update.py:UpdateJob.from_dict] |
| `if role not in VALID_ROLES` | `ValueError` | [deeptutor/services/auth.py:set_role] |
| `except ImportError` | `ImportError` — codebuddy-agent-sdk is not installed | [deeptutor/services/codebuddy_auth.py:_start_sdk_authenticate] |
| `if not credentials.can_refresh()` | `CodeBuddyAuthUnavailable` — CodeBuddy session expired and cannot be refreshed. Sign in again in the CodeBuddy IDE plugin or run `codebuddy` and enter `/login`. | [deeptutor/services/codebuddy_credentials.py:refresh_credentials] |
| `if response.status_code >= 400` | `CodeBuddyAuthUnavailable` | [deeptutor/services/codebuddy_credentials.py:refresh_credentials] |
| `if not name` | `ValueError` — Course name is required. | [deeptutor/services/courses.py:CourseService._clean_name] |
| `if any((course.id != except_id and course.name.casefold() == folded for course in courses))` | `CourseNameConflictError` | [deeptutor/services/courses.py:CourseService._assert_unique] |
| `if not (response or '').strip()` | `RuntimeError` — The model returned an empty response. | [deeptutor/services/doctor.py:_probe_provider] |
| `except (ValueError, binascii.Error)` | `GenerationProviderError` | [deeptutor/services/generation_http.py:decode_base64_media] |
| `if not data` | `GenerationProviderError` | [deeptutor/services/generation_http.py:decode_base64_media] |
| `if error == 'expired_token'` | `RuntimeError` — GitHub device code expired. Please run login again. | [deeptutor/services/github_copilot_auth.py:login_github_copilot] |
| `if error == 'access_denied'` | `RuntimeError` — GitHub device login was denied. | [deeptutor/services/github_copilot_auth.py:login_github_copilot] |
| `except CodexAuthError` | `RuntimeError` — GitHub Copilot credential storage uses an unsafe path. | [deeptutor/services/github_copilot_storage.py:GitHubCopilotStorage._locked] |
| `if not isinstance(payload, dict) or payload.get('schema_version') != 1` | `ValueError` — Invalid schema | [deeptutor/services/github_copilot_storage.py:GitHubCopilotStorage.load] |
| `if not self._keys` | `ValueError` — KeyPool requires at least one non-empty key | [deeptutor/services/keypool.py:KeyPool.__init__] |
| `if suffix not in OFFICE_SUFFIXES` | `OfficePreviewInvalid` — Unsupported Office file type | [deeptutor/services/office_preview.py:render_office_pdf] |
| `if not data or len(data) > MAX_OFFICE_BYTES` | `OfficePreviewInvalid` — Office file is empty or too large to preview | [deeptutor/services/office_preview.py:render_office_pdf] |

## Side Effects

Reads/writes scoped files/databases/settings/auth state; issues tokens, starts update/conversion processes and performs provider/version/PocketBase calls. Hints may invoke LLMs. Caches, registries and key pools mutate process memory.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- No package-specific test directory was established at `tests/services/shared`; use the repository test index to select integration coverage. No application tests were run.
