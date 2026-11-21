# API: auth

## Overview

Auth router — login, logout, status, registration, profile, and user-management endpoints.

Transport boundary: 29 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

### Authentication, workspace and account boundaries

`[deeptutor/api/routers/auth.py:require_auth]` is async so ContextVar changes stay in the handler's asyncio context; a synchronous dependency dispatched to a worker thread would not install the caller's context for the endpoint. Bearer header takes precedence over cookie. With auth disabled it still installs local admin and selected workspace. `_install_request_workspace` rejects conflicting header/query workspace values, distinguishes management/catalog operations and prevents writes to archived content scope. Learning accounts pass the second-stage effective-route/default-deny guard; an authenticated ordinary account is not automatically an administrator.

`[deeptutor/api/routers/auth.py:ws_require_auth]` runs before accept, closes invalid auth/workspace handshakes and returns the context reset token. Login/register/handoff and avatar/device/admin-account endpoints have distinct handler policies; the table records them rather than calling this whole public mount unauthenticated. Private-frontend checks trust only the configured immediate proxy peers, not arbitrary forwarded/Host assertions. Session handoff exchanges one-time host-bound code/ticket state and issues HttpOnly cookies through the normal auth path.

`POST /api/auth/session-handoff` can include a `next` Chat or Responsibilities path. The server validates the internal route and carries it as an encoded query parameter on the host-bound handoff link. The browser clears the pairing code and retains the safe destination. The destination uses its normal account and workspace authorization after sign-in.

## Key files

- `deeptutor/api/routers/auth.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/api/auth/openai-codex/callback` | `[deeptutor/api/routers/auth.py:receive_codex_oauth_callback]` | local policy/scope calls: `deliver_codex_oauth_callback` |
| GET | `/api/auth/status` | `[deeptutor/api/routers/auth.py:auth_status]` | local policy/scope calls: `AuthStatusResponse` |
| POST | `/api/auth/login` | `[deeptutor/api/routers/auth.py:login]` | local policy/scope calls: `_require_private_frontend` |
| POST | `/api/auth/device-login` | `[deeptutor/api/routers/auth.py:device_login]` | local policy/scope calls: `_require_builtin_device_auth` |
| POST | `/api/auth/session-handoff` | `[deeptutor/api/routers/auth.py:create_session_handoff]` | handler: `require_auth`; local policy/scope calls: `_require_private_frontend` |
| POST | `/api/auth/session-handoff/exchange` | `[deeptutor/api/routers/auth.py:exchange_session_handoff]` | No auth dependency or local guard call declared; see endpoint behavior. |
| POST | `/api/auth/session-handoff/complete` | `[deeptutor/api/routers/auth.py:complete_session_handoff]` | No auth dependency or local guard call declared; see endpoint behavior. |
| POST | `/api/auth/device/heartbeat` | `[deeptutor/api/routers/auth.py:device_heartbeat]` | handler: `require_auth`; local policy/scope calls: `heartbeat_device_credential` |
| POST | `/api/auth/logout` | `[deeptutor/api/routers/auth.py:logout]` | No auth dependency or local guard call declared; see endpoint behavior. |
| POST | `/api/auth/register` | `[deeptutor/api/routers/auth.py:register]` | local policy/scope calls: `_require_private_frontend` |
| GET | `/api/auth/is_first_user` | `[deeptutor/api/routers/auth.py:check_is_first_user]` | No auth dependency or local guard call declared; see endpoint behavior. |
| GET | `/api/auth/profile` | `[deeptutor/api/routers/auth.py:get_profile]` | handler: `require_auth`; local policy/scope calls: `_require_profile_identity` |
| PUT | `/api/auth/profile` | `[deeptutor/api/routers/auth.py:update_profile]` | handler: `require_auth`; local policy/scope calls: `_require_profile_identity` |
| PUT | `/api/auth/profile/avatar` | `[deeptutor/api/routers/auth.py:upload_avatar]` | handler: `require_auth`; local policy/scope calls: `_require_profile_identity` |
| DELETE | `/api/auth/profile/avatar` | `[deeptutor/api/routers/auth.py:remove_avatar]` | handler: `require_auth`; local policy/scope calls: `_require_profile_identity` |
| GET | `/api/auth/avatar/{user_id}` | `[deeptutor/api/routers/auth.py:get_avatar_image]` | handler: `require_auth` |
| GET | `/api/auth/devices` | `[deeptutor/api/routers/auth.py:list_devices]` | handler: `require_admin`; local policy/scope calls: `_require_builtin_device_auth`, `list_device_credentials` |
| POST | `/api/auth/devices` | `[deeptutor/api/routers/auth.py:issue_device]` | handler: `require_admin`; local policy/scope calls: `_require_builtin_device_auth`, `issue_device_credential`, `log_admin_action` |
| DELETE | `/api/auth/devices/{device_credential_id}` | `[deeptutor/api/routers/auth.py:revoke_device]` | handler: `require_admin`; local policy/scope calls: `_require_builtin_device_auth`, `log_admin_action`, `revoke_device_credential` |
| GET | `/api/auth/users` | `[deeptutor/api/routers/auth.py:get_users]` | handler: `require_admin` |
| GET | `/api/auth/profile/learner-profile` | `[deeptutor/api/routers/auth.py:get_current_learner_profile]` | handler: `require_auth`; local policy/scope calls: `_require_local_learner` |
| PUT | `/api/auth/profile/learner-profile` | `[deeptutor/api/routers/auth.py:put_current_learner_profile]` | handler: `require_auth`; local policy/scope calls: `_require_local_learner` |
| GET | `/api/auth/users/{username}/learner-profile` | `[deeptutor/api/routers/auth.py:get_learner_profile]` | handler: `require_admin` |
| PUT | `/api/auth/users/{username}/learner-profile` | `[deeptutor/api/routers/auth.py:put_learner_profile]` | handler: `require_admin`; local policy/scope calls: `log_admin_action` |
| POST | `/api/auth/users` | `[deeptutor/api/routers/auth.py:admin_create_user]` | handler: `require_admin`; local policy/scope calls: `_create_admin_user`, `learner_grant`, `save_grant` |
| POST | `/api/auth/users/import` | `[deeptutor/api/routers/auth.py:admin_import_users]` | handler: `require_admin`; local policy/scope calls: `AdminCreateUserRequest`, `_create_admin_user`, `learner_grant`, `save_grant` |
| DELETE | `/api/auth/users/{username}` | `[deeptutor/api/routers/auth.py:remove_user]` | handler: `require_admin`; local policy/scope calls: `_delete_admin_user` |
| POST | `/api/auth/users/batch-delete` | `[deeptutor/api/routers/auth.py:batch_remove_users]` | handler: `require_admin`; local policy/scope calls: `_delete_admin_user` |
| PUT | `/api/auth/users/{username}/role` | `[deeptutor/api/routers/auth.py:update_user_role]` | handler: `require_admin` |

### Handler contracts

- `[deeptutor/api/routers/auth.py:receive_codex_oauth_callback]`: `async receive_codex_oauth_callback(request: Request, code: str \| None=None, state: str \| None=None, error: str \| None=None) -> HTMLResponse`. Imported AVEN calls: `deliver_codex_oauth_callback`.
- `[deeptutor/api/routers/auth.py:auth_status]`: `async auth_status(authorization: str \| None=Header(default=None, alias='Authorization'), dt_token: str \| None=Cookie(default=None, alias=_COOKIE_NAME)) -> AuthStatusResponse`. Return whether auth is enabled and whether the current request is authenticated. Imported AVEN calls: `decode_token`, `get_user_info`, `learning_policy_for_user`.
- `[deeptutor/api/routers/auth.py:login]`: `login(body: LoginRequest, request: Request, response: Response) -> dict`. Validate credentials and set a JWT cookie. Imported AVEN calls: `authenticate`, `authenticate_pb`, `create_token`.
- `[deeptutor/api/routers/auth.py:device_login]`: `async device_login(body: DeviceLoginRequest, response: Response) -> dict`. Exchange a device pairing code and PIN for the account's normal cookie. Imported AVEN calls: `authenticate_device`, `create_token`.
- `[deeptutor/api/routers/auth.py:create_session_handoff]`: `async create_session_handoff(body: SessionHandoffCreateRequest, request: Request, response: Response, authorization: str \| None=Header(default=None, alias='Authorization'), dt_token: str \| None=Cookie(default=None, alias=_COOKIE_NAME), payload: TokenPayload \| None=Depends(require_auth)) -> dict`. Create a host-bound, one-time pairing code from the private origin. Imported AVEN calls: `canonical_host`, `encrypt_ticket_payload`, `get_session_handoff_store`, `hash_secret`, `public_origin`.
- `[deeptutor/api/routers/auth.py:exchange_session_handoff]`: `async exchange_session_handoff(body: SessionHandoffExchangeRequest, request: Request, response: Response) -> dict`. Consume a pairing code and return a short-lived ticket in the response body. Imported AVEN calls: `get_session_handoff_store`.
- `[deeptutor/api/routers/auth.py:complete_session_handoff]`: `async complete_session_handoff(body: SessionHandoffCompleteRequest, request: Request, response: Response) -> dict`. Consume a ticket once and issue the normal HttpOnly session cookie. Imported AVEN calls: `HandoffRejected`, `create_token`, `decode_token`, `decrypt_ticket_payload`, `get_session_handoff_store`.
- `[deeptutor/api/routers/auth.py:device_heartbeat]`: `async device_heartbeat(response: Response, payload: TokenPayload \| None=Depends(require_auth)) -> dict`. Refresh a device lease and account bounded daily usage. Imported AVEN calls: `heartbeat_device_credential`.
- `[deeptutor/api/routers/auth.py:logout]`: `async logout(response: Response) -> dict`. Clear the JWT cookie.
- `[deeptutor/api/routers/auth.py:register]`: `register(body: RegisterRequest, request: Request, response: Response) -> dict`. Bootstrap-only registration. Imported AVEN calls: `add_user`, `is_first_user`, `list_users`, `register_pb`.
- `[deeptutor/api/routers/auth.py:check_is_first_user]`: `async check_is_first_user() -> dict`. Return whether the user store is empty (used by the register UI). Imported AVEN calls: `is_first_user`.
- `[deeptutor/api/routers/auth.py:get_profile]`: `async get_profile(payload: TokenPayload \| None=Depends(require_auth)) -> UserInfo`. Return the current user's own account info. Imported AVEN calls: `get_user_info`.
- `[deeptutor/api/routers/auth.py:update_profile]`: `update_profile(body: UpdateProfileRequest, payload: TokenPayload \| None=Depends(require_auth)) -> dict`. Update the current user's own avatar marker (icon choice or reset). Imported AVEN calls: `set_avatar`.
- `[deeptutor/api/routers/auth.py:upload_avatar]`: `upload_avatar(file: UploadFile=File(...), payload: TokenPayload \| None=Depends(require_auth)) -> dict`. Upload an avatar image for the current user. Imported AVEN calls: `get_user_info`, `set_avatar`.
- `[deeptutor/api/routers/auth.py:remove_avatar]`: `remove_avatar(payload: TokenPayload \| None=Depends(require_auth)) -> dict`. Remove the current user's uploaded avatar image and reset the marker. Imported AVEN calls: `set_avatar`.
- `[deeptutor/api/routers/auth.py:get_avatar_image]`: `async get_avatar_image(user_id: str, _: TokenPayload \| None=Depends(require_auth)) -> FileResponse`. Serve a stored avatar image. Any authenticated user may view avatars (they appear in the admin table and next to the viewer's own profile).
- `[deeptutor/api/routers/auth.py:list_devices]`: `async list_devices(user_id: str \| None=None, include_revoked: bool=False, _: TokenPayload=Depends(require_admin)) -> dict`. List local device credential metadata without credential secrets. Imported AVEN calls: `list_device_credentials`, `list_users`.
- `[deeptutor/api/routers/auth.py:issue_device]`: `async issue_device(body: DeviceCredentialCreateRequest, current: TokenPayload=Depends(require_admin)) -> dict`. Issue a revocable device credential for an ordinary local account. Imported AVEN calls: `get_user_by_id`, `issue_device_credential`, `log_admin_action`.
- `[deeptutor/api/routers/auth.py:revoke_device]`: `async revoke_device(device_credential_id: str, current: TokenPayload=Depends(require_admin)) -> dict`. Imported AVEN calls: `log_admin_action`, `revoke_device_credential`.
- `[deeptutor/api/routers/auth.py:get_users]`: `async get_users(_: TokenPayload=Depends(require_admin)) -> list[UserInfo]`. List all registered users. Requires admin role. Imported AVEN calls: `list_users`.
- `[deeptutor/api/routers/auth.py:get_current_learner_profile]`: `async get_current_learner_profile(current: TokenPayload=Depends(require_auth)) -> dict`. Return the authenticated learner's own profile. Imported AVEN calls: `load_learner_profile`.
- `[deeptutor/api/routers/auth.py:put_current_learner_profile]`: `put_current_learner_profile(body: LearnerProfileRequest, current: TokenPayload=Depends(require_auth)) -> dict`. Update only the authenticated learner's own profile. Imported AVEN calls: `log_usage`, `set_learner_profile`.
- `[deeptutor/api/routers/auth.py:get_learner_profile]`: `async get_learner_profile(username: str, _: TokenPayload=Depends(require_admin)) -> dict`. Return the structured profile managed for an ordinary learner.
- `[deeptutor/api/routers/auth.py:put_learner_profile]`: `put_learner_profile(username: str, body: LearnerProfileRequest, current: TokenPayload=Depends(require_admin)) -> dict`. Imported AVEN calls: `log_admin_action`, `set_learner_profile`.
- `[deeptutor/api/routers/auth.py:admin_create_user]`: `admin_create_user(body: AdminCreateUserRequest, current: TokenPayload=Depends(require_admin)) -> dict`. Admin-only: create one ordinary user account.
- `[deeptutor/api/routers/auth.py:admin_import_users]`: `async admin_import_users(file: UploadFile=File(...), current: TokenPayload=Depends(require_admin)) -> dict`. Admin-only: provision ordinary users from a CSV file.
- `[deeptutor/api/routers/auth.py:remove_user]`: `remove_user(username: str, current: TokenPayload=Depends(require_admin)) -> dict`. Delete a user. Admins cannot delete their own account.
- `[deeptutor/api/routers/auth.py:batch_remove_users]`: `batch_remove_users(body: AdminBatchDeleteRequest, current: TokenPayload=Depends(require_admin)) -> dict`. Delete selected users and report each outcome separately.
- `[deeptutor/api/routers/auth.py:update_user_role]`: `update_user_role(username: str, body: SetRoleRequest, current: TokenPayload=Depends(require_admin)) -> dict`. Change a user's role. Admins cannot change their own role. Imported AVEN calls: `set_role`.

### Local schema / class surface

- `[deeptutor/api/routers/auth.py:LoginRequest]` extends `BaseModel`. Payload for the POST /login endpoint. Declared fields/default expressions: `username: str`; `password: str`.
- `[deeptutor/api/routers/auth.py:DeviceLoginRequest]` extends `BaseModel`. Payload for the built-in device-credential login endpoint. Declared fields/default expressions: `pairing_code: str = Field(min_length=8, max_length=128)`; `pin: str = Field(min_length=6, max_length=6)`.
- `[deeptutor/api/routers/auth.py:DeviceCredentialCreateRequest]` extends `BaseModel`. Admin payload for issuing a local ordinary-user device credential. Declared fields/default expressions: `user_id: str = Field(min_length=1, max_length=64)`; `device_name: str = Field(min_length=1, max_length=80)`; `expires_in_days: int = Field(ge=1, le=365)`; `daily_limit_minutes: int = Field(ge=5, le=1440)`.
- `[deeptutor/api/routers/auth.py:RegisterRequest]` extends `BaseModel`. Payload for the POST /register endpoint. Declared fields/default expressions: `username: str`; `password: str`. Methods: `username_valid(cls, v: str) -> str`, `password_valid(cls, v: str) -> str`.
- `[deeptutor/api/routers/auth.py:SessionHandoffCreateRequest]` extends `BaseModel`. Private request that starts a one-time public handoff. Declared fields/default expressions: `public_origin: str = Field(min_length=8, max_length=2048)`.
- `[deeptutor/api/routers/auth.py:SessionHandoffExchangeRequest]` extends `BaseModel`. Public request that trades a pairing code for a JWE ticket. Declared fields/default expressions: `code: str = Field(min_length=16, max_length=256)`.
- `[deeptutor/api/routers/auth.py:SessionHandoffCompleteRequest]` extends `BaseModel`. Public request that trades a JWE ticket for the normal cookie. Declared fields/default expressions: `ticket: str = Field(min_length=32, max_length=8192)`.
- `[deeptutor/api/routers/auth.py:SetRoleRequest]` extends `BaseModel`. Payload for the PUT /users/{username}/role endpoint. Declared fields/default expressions: `role: str`. Methods: `role_valid(cls, v: str) -> str`.
- `[deeptutor/api/routers/auth.py:AdminCreateUserRequest]` extends `RegisterRequest`. Admin user-creation payload. Declared fields/default expressions: `preset: AccountPreset = 'standard'`.
- `[deeptutor/api/routers/auth.py:AdminBatchDeleteRequest]` extends `BaseModel`. Usernames for an admin-initiated batch deletion. Declared fields/default expressions: `usernames: list[str] = Field(min_length=1, max_length=_USER_BATCH_MAX_ROWS)`. Methods: `usernames_valid(cls, value: list[str]) -> list[str]`.
- `[deeptutor/api/routers/auth.py:AuthStatusResponse]` extends `BaseModel`. Response body for the GET /status endpoint. Declared fields/default expressions: `enabled: bool`; `authenticated: bool`; `user_id: str \| None = None`; `username: str \| None = None`; `role: str \| None = None`; `is_admin: bool = False`; `avatar: str = ''`; `preset: AccountPreset \| None = None`; `learning_policy: dict \| None = None`.
- `[deeptutor/api/routers/auth.py:UserInfo]` extends `BaseModel`. Single user record returned by the GET /users and /profile endpoints. Declared fields/default expressions: `id: str = ''`; `username: str`; `role: str`; `created_at: str`; `disabled: bool = False`; `avatar: str = ''`; `preset: AccountPreset = 'standard'`.
- `[deeptutor/api/routers/auth.py:LearnerProfileRequest]` extends `BaseModel`. Declared fields/default expressions: `age: int \| None = Field(default=None, ge=3, le=120)`; `grade_level: str \| None = Field(default=None, max_length=80)`; `curriculum: str \| None = Field(default=None, max_length=80)`; `language: str \| None = Field(default=None, max_length=80)`; `reading_level: str \| None = Field(default=None, max_length=80)`; `explanation_style: str \| None = Field(default=None, max_length=80)`.
- `[deeptutor/api/routers/auth.py:UpdateProfileRequest]` extends `BaseModel`. Payload for the PUT /profile endpoint. Declared fields/default expressions: `avatar: str`. Methods: `avatar_valid(cls, v: str) -> str`.
- `[deeptutor/api/routers/auth.py:_WsAuthFailed]`. Sentinel: ws_require_auth failed and closed the WebSocket. 

### Schema validation and normalization

These rules come from class-validator bodies as well as Field declarations. Conditions below identify surrounding source control contexts; they do not claim that a condition alone is a complete acceptance predicate.

- `[deeptutor/api/routers/auth.py:RegisterRequest.username_valid]`:
  - Normalization/state: `v = v.strip()`.
  - Normalization/state: `email_re = re.compile('^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$')`.
  - Normalization/state: `plain_re = re.compile('^[A-Za-z0-9_\\-.]{3,64}$')`.
  - Rejects via `ValueError('Email cannot be empty')` in `if not v`.
  - Rejects via `ValueError('Enter a valid email address')` in `if not email_re.match(v) and (not plain_re.match(v))`.
  - Returns `v`.
- `[deeptutor/api/routers/auth.py:RegisterRequest.password_valid]`:
  - Rejects via `ValueError('Password must be at least 8 characters')` in `if len(v) < 8`.
  - Returns `v`.
- `[deeptutor/api/routers/auth.py:SetRoleRequest.role_valid]`:
  - Rejects via `ValueError(f'Role must be one of {sorted(VALID_ROLES)}')` in `if v not in VALID_ROLES`.
  - Returns `v`.
- `[deeptutor/api/routers/auth.py:AdminBatchDeleteRequest.usernames_valid]`:
  - Normalization/state: `usernames: list[str] = []`.
  - Normalization/state: `username = raw_username.strip()`.
  - Normalization/state: `usernames.append(username)` in `if username not in usernames`.
  - Rejects via `ValueError('Usernames cannot be empty')` in `if not username`.
  - Rejects via `ValueError('At least one username is required')` in `if not usernames`.
  - Returns `usernames`.
- `[deeptutor/api/routers/auth.py:UpdateProfileRequest.avatar_valid]`:
  - Normalization/state: `v = v.strip()`.
  - Rejects via `ValueError("Avatar must be empty or 'icon:<name>:<color>'")` in `if v and (not _ICON_MARKER_RE.match(v))`.
  - Returns `v`.

## Depends on / used by

- Direct AVEN imports: `deeptutor.multi_user.audit`, `deeptutor.multi_user.context`, `deeptutor.multi_user.device_credentials`, `deeptutor.multi_user.grants`, `deeptutor.multi_user.identity`, `deeptutor.multi_user.learner_profile`, `deeptutor.multi_user.learning_access`, `deeptutor.multi_user.models`, `deeptutor.multi_user.paths`, `deeptutor.multi_user.session_handoff`, `deeptutor.services.auth`, `deeptutor.services.codex_auth.contracts`, `deeptutor.services.codex_auth.service`, `deeptutor.services.config`, `deeptutor.services.skill.runtime`, `deeptutor.services.workspace`, `deeptutor.services.workspace.activity`, `deeptutor.services.workspace.context`, `deeptutor.services.workspace.knowledge`, `deeptutor.services.workspace.models`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api/auth`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/auth.py:_require_private_frontend]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Sign-in is only available from a private AVEN origin')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/auth.py:require_auth]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Not authenticated', headers={'WWW-Authenticate': 'Bearer'})`; `HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid or expired token', headers={'WWW-Authenticate': 'Bearer'})`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/auth.py:_install_request_workspace]` contains explicit failure outcomes: `HTTPException(status_code=400, detail='Conflicting workspace scopes.')`; `WorkspaceError('Restore this workspace before changing its data.')`; `HTTPException(status_code=404, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/auth.py:require_admin]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Admin access required')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/auth.py:require_learning_surface]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/auth.py:login]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Incorrect username or password')`; `HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Incorrect email or password')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/auth.py:_require_builtin_device_auth]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Device credentials require built-in authentication.')`; `HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Device credentials are not supported in PocketBase mode.')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/auth.py:device_login]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Incorrect device credentials')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/auth.py:create_session_handoff]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Session handoff requires authentication and configured private login hosts.')`; `HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail='Too many handoff requests. Try again later.')`; `HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Enter a valid HTTPS public origin')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/auth.py:exchange_session_handoff]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Pairing request has no valid frontend host')`; `HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail='Too many handoff requests. Try again later.')`; `HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Pairing code is invalid, expired, or already used')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/auth.py:complete_session_handoff]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Handoff request has no valid frontend host')`; `HandoffRejected('Invalid handoff ticket')`; `HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail='Too many handoff requests. Try again later.')`; `HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Handoff ticket is invalid, expired, or already used')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/auth.py:device_heartbeat]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Device credentials require built-in authentication.')`; `HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='This session does not use a device credential.')`; `HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Device session is no longer active')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/auth.py:register]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Auth is disabled — registration is not available.')`; `HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Self-registration is closed. Ask an administrator to create your account.')`; `HTTPException(status_code=status.HTTP_409_CONFLICT, detail='Username already taken')`; `HTTPException(status_code=status.HTTP_409_CONFLICT, detail='Registration failed — username or email may already be taken.')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/auth.py:_require_profile_identity]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Auth is disabled — profiles are not available.')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/auth.py:update_profile]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='User not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/auth.py:upload_avatar]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Avatar upload is not available in PocketBase mode.')`; `HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Cannot store an avatar for this account.')`; `HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='User not found')`; `HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail='Avatar image is too large (max 1 MB).')`; `HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail='Avatar must be a PNG, JPEG or WebP image.')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/auth.py:get_avatar_image]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Avatar not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/auth.py:issue_device]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='User not found')`; `HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/auth.py:revoke_device]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Device credential not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/auth.py:_require_local_learner]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Learner profile required')`; `HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='User not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/auth.py:put_current_learner_profile]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/auth.py:get_learner_profile]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='User not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/auth.py:put_learner_profile]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='User not found')`; `HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/auth.py:_create_admin_user]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_409_CONFLICT, detail='Username already taken')`; `HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail='Only non-admin users can be provisioned by this endpoint.')`; `HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Only the standard preset is available in PocketBase mode.')`; `HTTPException(status_code=status.HTTP_409_CONFLICT, detail='Failed to create user — username may already be taken.')`; `HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail='The learner preset could not be initialized.')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/auth.py:admin_create_user]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Auth is disabled — user creation is not available.')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/auth.py:admin_import_users]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Auth is disabled — user import is not available.')`; `HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail='User import file exceeds 2 MB.')`; `HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail='CSV header must be exactly: username,password,preset')`; `HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail='User import file contains no user rows.')`; `HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail=f'User import cannot exceed {_USER_IMPORT_MAX_ROWS} rows.')`; `HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='User import must be a UTF-8 CSV file.')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/auth.py:remove_user]` contains explicit failure outcomes: `HTTPException(status_code=status_code, detail=detail)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/auth.py:update_user_role]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='You cannot change your own role')`; `HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='User not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- `[deeptutor/api/routers/auth.py:login]` contains these I/O/task/response-producing calls on its execution branches: `response.set_cookie(value=token, max_age=_COOKIE_MAX_AGE, **_cookie_attrs())`; `response.set_cookie(value=pb_token, max_age=_COOKIE_MAX_AGE, **_cookie_attrs())`.
- `[deeptutor/api/routers/auth.py:device_login]` contains these I/O/task/response-producing calls on its execution branches: `response.set_cookie(value=token, max_age=_COOKIE_MAX_AGE, **_cookie_attrs())`.
- `[deeptutor/api/routers/auth.py:complete_session_handoff]` contains these I/O/task/response-producing calls on its execution branches: `response.set_cookie(value=token, max_age=_COOKIE_MAX_AGE, **_cookie_attrs())`.
- `[deeptutor/api/routers/auth.py:device_heartbeat]` contains these I/O/task/response-producing calls on its execution branches: `response.delete_cookie(**_cookie_attrs())`.
- `[deeptutor/api/routers/auth.py:logout]` contains these I/O/task/response-producing calls on its execution branches: `response.delete_cookie(**_cookie_attrs())`.
- `[deeptutor/api/routers/auth.py:get_avatar_image]` contains these I/O/task/response-producing calls on its execution branches: `FileResponse(path=str(target), media_type=media_type, headers=headers)`.
- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.


## Slice 1 implementation delta — 2026-11-12

The preceding source snapshot and historical claims remain unchanged. This dated addition describes the reviewed tracking slice; final whole-slice review is pending.

`require_auth` exempts only exact `/api/responsibilities/v1` and its slash-prefixed descendants from legacy workspace activity acquisition, avoiding activity→G inversion; authentication/current workspace/learning checks remain. Other routes retain legacy activity behavior. Native account/grant and repair writes acquire G before existing source locks; activity-bearing callers try G without waiting and return pre-effect 503 when busy. A1 [book deletion](api-book.md) checks original authorization/404 before the nonblocking guard and covers deletion+ACL cleanup synchronously; no cross-store atomicity claim. Original-receipt failures in the lifecycle adapter, including401/403/source failure, are unknown, not proof of nonapplication. [New API contract](api-responsibilities.md).

Native bootstrap registration and avatar mutations run in the request worker pool. The native arbiter serializes the bootstrap check with creation and the avatar marker with its file change. HTTP requests that need a busy identity migration or reconciliation of the only legacy account store return 503. A WebSocket upgrade requiring either form of account recovery receives an HTTP 503 denial on servers supporting the ASGI WebSocket denial response extension. Other servers reject the upgrade with their default pre-accept close response.
