# Multi-user identity, scope, grants and resource policy

## Overview

The optional multi-user layer separates human accounts, current workspace scope, shared administrator resources and synthetic Partner workspaces. API authentication installs user context; request/turn authorization resolves logical grants into scoped models/tools/resources before execution. Domain resource contracts retain ownership of content state.

## Key files

- `deeptutor/multi_user/__init__.py`.
- `deeptutor/multi_user/audit.py`.
- `deeptutor/multi_user/book_access.py`.
- `deeptutor/multi_user/book_permission.py`.
- `deeptutor/multi_user/context.py`.
- `deeptutor/multi_user/device_credentials.py`.
- `deeptutor/multi_user/grants.py`.
- `deeptutor/multi_user/guardians.py`.
- `deeptutor/multi_user/identity.py`.
- `deeptutor/multi_user/knowledge_access.py`.
- `deeptutor/multi_user/learner_profile.py`.
- `deeptutor/multi_user/learning_access.py`.
- `deeptutor/multi_user/model_access.py`.
- `deeptutor/multi_user/models.py`.
- `deeptutor/multi_user/partner_access.py`.
- `deeptutor/multi_user/paths.py`.
- `deeptutor/multi_user/personal_models.py`.
- `deeptutor/multi_user/session_handoff.py`.
- `deeptutor/multi_user/skill_access.py`.
- `deeptutor/multi_user/tool_access.py`.

## Interface

- `[deeptutor/multi_user/audit.py:log_usage]`: `log_usage(resource_type: str, resource_id: str, action: str, extra: dict[str, Any] \| None=None) -> None`. Record an ordinary user's access to an admin-curated resource.
- `[deeptutor/multi_user/audit.py:log_admin_action]`: `log_admin_action(action: str, target_user_id: str \| None=None, summary: dict[str, Any] \| None=None) -> None`. Record an admin-side write (grant change, user CRUD, etc.).
- `[deeptutor/multi_user/audit.py:log_guardian_action]`: `log_guardian_action(action: str, guardian_user_id: str, learner_user_id: str, summary: dict[str, Any] \| None=None) -> None`. Record an action performed through an explicit guardian relationship.
- `[deeptutor/multi_user/book_access.py:ResolvedBook]`: `class ResolvedBook()`. A Book bound to its canonical store and the caller's learning store.
- `[deeptutor/multi_user/book_access.py:can_create_book]`: `can_create_book() -> bool`. 
- `[deeptutor/multi_user/book_access.py:resolve_book]`: `resolve_book(book_id: str) -> ResolvedBook \| None`. Resolve own-first, then shared, returning None for denied/unknown ids.
- `[deeptutor/multi_user/book_access.py:accessible_books]`: `accessible_books() -> list[tuple[Book, ResolvedBook]]`. List own plus allowed shared books, resolving permission only once.
- `[deeptutor/multi_user/book_access.py:shared_book_exists]`: `shared_book_exists(book_id: str) -> bool`. 
- `[deeptutor/multi_user/book_access.py:admin_book_catalog]`: `admin_book_catalog() -> list[dict[str, Any]]`. 
- `[deeptutor/multi_user/book_permission.py:BookPermission]`: `class BookPermission()`. Creation capability plus shared-catalogue defaults and overrides.
- `[deeptutor/multi_user/book_permission.py:normalize_book_permission]`: `normalize_book_permission(raw: Any) -> BookPermission`. Return a fail-closed canonical permission from any persisted shape.
- `[deeptutor/multi_user/book_permission.py:public_permission_dict]`: `public_permission_dict(permission: BookPermission) -> dict[str, Any]`. 
- `[deeptutor/multi_user/book_permission.py:canonical_book_permission]`: `canonical_book_permission(raw: Any) -> dict[str, Any]`. 
- `[deeptutor/multi_user/book_permission.py:permission_for_user]`: `permission_for_user(user: CurrentUser) -> BookPermission`. 
- `[deeptutor/multi_user/context.py:set_current_user]`: `set_current_user(user: CurrentUser) -> Token[CurrentUser \| None]`. 
- `[deeptutor/multi_user/context.py:reset_current_user]`: `reset_current_user(token: Token[CurrentUser \| None]) -> None`. 
- `[deeptutor/multi_user/context.py:get_current_user]`: `get_current_user() -> CurrentUser`. 
- `[deeptutor/multi_user/context.py:get_current_user_or_none]`: `get_current_user_or_none() -> CurrentUser \| None`. 
- `[deeptutor/multi_user/context.py:user_from_token_payload]`: `user_from_token_payload(payload: Any \| None) -> CurrentUser`. 
- `[deeptutor/multi_user/device_credentials.py:utc_now]`: `utc_now() -> datetime`. 
- `[deeptutor/multi_user/device_credentials.py:issue_device_credential]`: `issue_device_credential(*, user_id: str, device_name: str, expires_at: datetime, daily_limit_minutes: int, now: datetime \| None=None) -> tuple[dict[str, Any], str, str]`. Create a credential and return its public view, code, and one-time PIN.
- `[deeptutor/multi_user/device_credentials.py:list_device_credentials]`: `list_device_credentials(*, user_id: str \| None=None, include_revoked: bool=False) -> list[dict[str, Any]]`. 
- `[deeptutor/multi_user/device_credentials.py:begin_device_session]`: `begin_device_session(pairing_code: str, pin: str, now: datetime \| None=None) -> tuple[dict[str, Any], str, str, str, str] \| None`. Verify a code and PIN, then start a bounded heartbeat session.
- `[deeptutor/multi_user/device_credentials.py:validate_device_token]`: `validate_device_token(user_id: str, credential_id: str, session_nonce: str) -> bool`. 
- `[deeptutor/multi_user/device_credentials.py:heartbeat_device_credential]`: `heartbeat_device_credential(credential_id: str, *, user_id: str, session_nonce: str, now: datetime \| None=None) -> dict[str, Any]`. Advance daily usage and refresh the server heartbeat lease.
- `[deeptutor/multi_user/device_credentials.py:revoke_device_credential]`: `revoke_device_credential(credential_id: str, *, revoked_by: str, now: datetime \| None=None) -> dict[str, Any] \| None`. 
- `[deeptutor/multi_user/device_credentials.py:revoke_device_credentials_for_user]`: `revoke_device_credentials_for_user(user_id: str, *, revoked_by: str, now: datetime \| None=None) -> int`. Revoke every active device credential and session for one learner.
- `[deeptutor/multi_user/grants.py:GrantStorageError]`: `class GrantStorageError(RuntimeError)`. An existing grant cannot be read safely.
- `[deeptutor/multi_user/grants.py:GrantWriteReceipt]`: `class GrantWriteReceipt()`. 
- `[deeptutor/multi_user/grants.py:empty_grant]`: `empty_grant(user_id: str) -> dict[str, Any]`. 
- `[deeptutor/multi_user/grants.py:grant_path]`: `grant_path(user_id: str) -> Path`. 
- `[deeptutor/multi_user/grants.py:normalize_grant]`: `normalize_grant(user_id: str, payload: dict[str, Any] \| None) -> dict[str, Any]`. Coerce any stored/submitted grant payload into the v2 shape.
- `[deeptutor/multi_user/grants.py:learner_grant]`: `learner_grant(user_id: str) -> dict[str, Any]`. Return the conservative server-enforced expansion of the learner preset.
- `[deeptutor/multi_user/grants.py:load_grant]`: `load_grant(user_id: str) -> dict[str, Any]`. 
- `[deeptutor/multi_user/grants.py:save_grant]`: `save_grant(user_id: str, payload: dict[str, Any]) -> dict[str, Any]`. 
- `[deeptutor/multi_user/grants.py:save_grant_with_receipt]`: `save_grant_with_receipt(user_id: str, payload: dict[str, Any]) -> tuple[dict[str, Any], GrantWriteReceipt]`. Save a grant and capture the previous state for conditional rollback.
- `[deeptutor/multi_user/grants.py:restore_grant_if_unchanged]`: `restore_grant_if_unchanged(user_id: str, receipt: GrantWriteReceipt) -> bool`. Restore a failed transaction only while its own write is current.
- `[deeptutor/multi_user/grants.py:validate_grant]`: `validate_grant(grant: dict[str, Any]) -> None`. Reject accidental secret/path material in grants.
- `[deeptutor/multi_user/grants.py:public_grant]`: `public_grant(user_id: str) -> dict[str, Any]`. 
- `[deeptutor/multi_user/guardians.py:authorize_guardian]`: `authorize_guardian(guardian_user_id: str, learner_user_id: str, permissions: set[str] \| frozenset[str] \| list[str]) -> dict[str, Any]`. 
- `[deeptutor/multi_user/guardians.py:list_relationships]`: `list_relationships(*, guardian_user_id: str \| None=None, learner_user_id: str \| None=None, include_revoked: bool=False) -> list[dict[str, Any]]`. 
- `[deeptutor/multi_user/guardians.py:relationship_by_id]`: `relationship_by_id(relationship_id: str) -> dict[str, Any] \| None`. 
- `[deeptutor/multi_user/guardians.py:revoke_guardian]`: `revoke_guardian(relationship_id: str, *, revoked_by: str, reason: str='') -> dict[str, Any] \| None`. 
- `[deeptutor/multi_user/guardians.py:revoke_relationships_for_user]`: `revoke_relationships_for_user(user_id: str, *, reason: str) -> int`. 
- `[deeptutor/multi_user/guardians.py:guardian_can_access]`: `guardian_can_access(guardian_user_id: str, learner_user_id: str, permission: str) -> bool`. 
- `[deeptutor/multi_user/identity.py:new_user_id]`: `new_user_id() -> str`. 
- `[deeptutor/multi_user/identity.py:utc_now]`: `utc_now() -> str`. 
- `[deeptutor/multi_user/identity.py:load_users]`: `load_users(env_username: str='', env_password_hash: str='') -> dict[str, dict[str, Any]]`. Load canonical users, migrating legacy records and env fallback in memory.
- `[deeptutor/multi_user/identity.py:save_user]`: `save_user(username: str, hashed_password: str, role: Role='user', preset: AccountPreset='standard') -> dict[str, Any]`. 
- `[deeptutor/multi_user/identity.py:list_user_info]`: `list_user_info(env_username: str='', env_password_hash: str='') -> list[dict[str, Any]]`. 
- `[deeptutor/multi_user/identity.py:get_user]`: `get_user(username: str) -> dict[str, Any] \| None`. 
- `[deeptutor/multi_user/identity.py:get_user_by_id]`: `get_user_by_id(user_id: str) -> tuple[str, dict[str, Any]] \| None`. 
- `[deeptutor/multi_user/identity.py:get_learner_profile]`: `get_learner_profile(username: str) -> dict[str, Any] \| None`. Return a learner account's structured profile, if present.
- `[deeptutor/multi_user/identity.py:set_learner_profile]`: `set_learner_profile(username: str, profile: dict[str, Any] \| None) -> dict[str, Any] \| None`. Atomically replace one ordinary user's structured learner profile.
- `[deeptutor/multi_user/identity.py:set_book_permission]`: `set_book_permission(username: str, permission: BookPermission) -> bool`. Atomically replace one ordinary user's shared-book permission.
- `[deeptutor/multi_user/identity.py:remove_book_permission_overrides]`: `remove_book_permission_overrides(book_id: str) -> list[str]`. Remove a deleted shared book from every explicit ACL.
- `[deeptutor/multi_user/identity.py:delete_user]`: `delete_user(username: str) -> bool`. 
- `[deeptutor/multi_user/identity.py:set_password]`: `set_password(username: str, hashed_password: str) -> dict[str, Any] \| None`. Replace one account's password hash without changing its identity fields.
- `[deeptutor/multi_user/identity.py:set_avatar]`: `set_avatar(username: str, avatar: str) -> bool`. Update the avatar marker for an existing user. Returns True on success.
- `[deeptutor/multi_user/identity.py:get_avatar_file]`: `get_avatar_file(user_id: str) -> Path \| None`. Return the stored avatar image for ``user_id``, or None.
- `[deeptutor/multi_user/identity.py:save_avatar_file]`: `save_avatar_file(user_id: str, data: bytes, ext: str) -> Path`. Atomically persist an avatar image, replacing any previous one.
- `[deeptutor/multi_user/identity.py:delete_avatar_file]`: `delete_avatar_file(user_id: str) -> None`. 
- `[deeptutor/multi_user/identity.py:set_role]`: `set_role(username: str, role: Role) -> bool`. 
- `[deeptutor/multi_user/identity.py:set_preset]`: `set_preset(username: str, preset: AccountPreset, *, expected_user_id: str \| None=None) -> bool`. Update an account's configuration preset without changing its role.
- `[deeptutor/multi_user/identity.py:load_or_create_auth_secret]`: `load_or_create_auth_secret() -> str`. 
- `[deeptutor/multi_user/knowledge_access.py:current_kb_base_dir]`: `current_kb_base_dir() -> Path`. 
- `[deeptutor/multi_user/knowledge_access.py:admin_kb_base_dir]`: `admin_kb_base_dir() -> Path`. 
- `[deeptutor/multi_user/knowledge_access.py:current_kb_manager]`: `current_kb_manager() -> KnowledgeBaseManager`. 
- `[deeptutor/multi_user/knowledge_access.py:account_kb_manager]`: `account_kb_manager() -> KnowledgeBaseManager`. The account library, even when the request is workspace-scoped.
- `[deeptutor/multi_user/knowledge_access.py:admin_kb_manager]`: `admin_kb_manager() -> KnowledgeBaseManager`. 
- `[deeptutor/multi_user/knowledge_access.py:resolve_kb]`: `resolve_kb(kb_ref: str, *, require_write: bool=False) -> KnowledgeResource`. 
- `[deeptutor/multi_user/knowledge_access.py:manager_for_resource]`: `manager_for_resource(resource: KnowledgeResource) -> KnowledgeBaseManager`. 
- `[deeptutor/multi_user/knowledge_access.py:list_visible_knowledge_bases]`: `list_visible_knowledge_bases() -> list[dict[str, Any]]`. 
- `[deeptutor/multi_user/knowledge_access.py:assert_writable]`: `assert_writable(kb_ref: str) -> KnowledgeResource`. 
- `[deeptutor/multi_user/knowledge_access.py:resolve_for_rag]`: `resolve_for_rag(kb_ref: str \| None) -> KnowledgeResource \| None`. 
- `[deeptutor/multi_user/knowledge_access.py:resolve_kb_metadata]`: `resolve_kb_metadata(kb_ref: str \| None) -> dict[str, Any] \| None`. Access-checked KB metadata (``type`` / ``vault_path`` / …) for ``kb_ref``.
- `[deeptutor/multi_user/knowledge_access.py:resolve_kb_manifest]`: `resolve_kb_manifest(kb_ref: str \| None, *, limit: int=MANIFEST_NOTE_LIMIT, pattern: str='') -> KbManifest \| None`. Access-checked document inventory for ``kb_ref`` (``None`` if inaccessible).
- `[deeptutor/multi_user/knowledge_access.py:resolve_kb_document_path]`: `resolve_kb_document_path(kb_ref: str \| None, rel_path: str) -> Path \| None`. Access-checked path to one document inside ``kb_ref``.
- `[deeptutor/multi_user/learner_profile.py:normalize_profile]`: `normalize_profile(value: Any) -> dict[str, Any] \| None`. 
- `[deeptutor/multi_user/learner_profile.py:prompt_block]`: `prompt_block(profile: dict[str, Any] \| None) -> str`. 
- `[deeptutor/multi_user/learning_access.py:learning_policy_for_user]`: `learning_policy_for_user(user_id: str, *, is_admin: bool=False) -> dict[str, Any] \| None`. Return the sanitized public policy for an account.
- `[deeptutor/multi_user/learning_access.py:current_learning_policy]`: `current_learning_policy() -> dict[str, Any] \| None`. 
- `[deeptutor/multi_user/learning_access.py:apply_learning_policy]`: `apply_learning_policy(payload: dict[str, Any]) -> dict[str, Any]`. Apply account policy before a turn is validated or persisted.
- `[deeptutor/multi_user/learning_access.py:assert_learning_surface]`: `assert_learning_surface(surface: str) -> None`. Deny a server surface not explicitly exposed to a learning account.
- `[deeptutor/multi_user/learning_access.py:learning_surface_allowed]`: `learning_surface_allowed(surface: str) -> bool`. Filter aggregate navigation with the same policy as individual routes.
- `[deeptutor/multi_user/learning_access.py:assert_learning_material]`: `assert_learning_material(material_id: str, *, upload: bool=False) -> None`. Enforce upload and assigned-material policy in the authenticated scope.
- `[deeptutor/multi_user/learning_access.py:learning_material_allowed]`: `learning_material_allowed(material_id: str) -> bool`. Check a material without exposing a revoked source in a prompt or list.
- `[deeptutor/multi_user/learning_access.py:assert_learning_material_mutation]`: `assert_learning_material_mutation(material_id: str) -> None`. Protect administrator-assigned material from learner-side deletion.
- `[deeptutor/multi_user/learning_access.py:allowed_reading_extensions]`: `allowed_reading_extensions() -> set[str] \| None`. None means unrestricted; a set is the learner extension allowlist.
- `[deeptutor/multi_user/model_access.py:admin_catalog_service]`: `admin_catalog_service() -> ModelCatalogService`. 
- `[deeptutor/multi_user/model_access.py:admin_catalog]`: `admin_catalog() -> dict[str, Any]`. 
- `[deeptutor/multi_user/model_access.py:is_owner_bound]`: `is_owner_bound(profile: dict[str, Any]) -> bool`. Whether a profile is tied to the identity of the operator who set it up.
- `[deeptutor/multi_user/model_access.py:redacted_model_access]`: `redacted_model_access(user_id: str \| None=None) -> dict[str, list[dict[str, Any]]]`. 
- `[deeptutor/multi_user/model_access.py:allowed_llm_options]`: `allowed_llm_options() -> dict[str, Any]`. 
- `[deeptutor/multi_user/model_access.py:has_capability_access]`: `has_capability_access(capability: str, user_id: str \| None=None) -> bool`. Whether the user has at least one usable model for ``capability``.
- `[deeptutor/multi_user/model_access.py:apply_allowed_llm_selection]`: `apply_allowed_llm_selection(selection: dict[str, Any] \| None) -> dict[str, Any] \| None`. Allow only admin-granted LLM profile/model selections for ordinary users.
- `[deeptutor/multi_user/models.py:normalize_role]`: `normalize_role(value: str, default: str='user') -> str`. Return ``value`` when it is a legal role, else ``default``.
- `[deeptutor/multi_user/models.py:UserRecord]`: `class UserRecord()`. 
- `[deeptutor/multi_user/models.py:UserScope]`: `class UserScope()`. 
- `[deeptutor/multi_user/models.py:CurrentUser]`: `class CurrentUser()`. 
- `[deeptutor/multi_user/models.py:KnowledgeResource]`: `class KnowledgeResource()`. 
- `[deeptutor/multi_user/partner_access.py:partner_owner_id]`: `partner_owner_id(partner_id: str) -> str`. The account that owns *partner_id*, or ``""`` when it is admin-managed.
- `[deeptutor/multi_user/partner_access.py:assigned_partner_ids]`: `assigned_partner_ids(user_id: str \| None=None) -> set[str]`. The partner ids an admin has assigned to the user (empty for admins).
- `[deeptutor/multi_user/partner_access.py:can_manage_partner]`: `can_manage_partner(partner_id: str, user: CurrentUser \| None=None) -> bool`. Whether the user may configure *partner_id* — its owner, or any admin.
- `[deeptutor/multi_user/partner_access.py:can_use_partner]`: `can_use_partner(partner_id: str, user: CurrentUser \| None=None) -> bool`. Whether the user may talk to *partner_id* — manage it, or be assigned it.
- `[deeptutor/multi_user/partner_access.py:assert_partner_allowed]`: `assert_partner_allowed(partner_id: str, user_id: str \| None=None) -> None`. Raise 403 unless the current user may talk to *partner_id*.
- `[deeptutor/multi_user/partner_access.py:assert_partner_manageable]`: `assert_partner_manageable(partner_id: str) -> None`. Raise 403 unless the current user may configure *partner_id*.
- `[deeptutor/multi_user/partner_access.py:identity_card]`: `identity_card(partner: dict[str, Any]) -> dict[str, Any]`. Reduce a partner dict to the fields a non-owner may see.
- `[deeptutor/multi_user/partner_access.py:visible_partners]`: `visible_partners() -> list[dict[str, Any]]`. Every partner the current user may talk to, projected by what they may do.
- `[deeptutor/multi_user/partner_access.py:visible_partner_cards]`: `visible_partner_cards() -> list[dict[str, Any]]`. Identity-only cards for every partner the current user may talk to.
- `[deeptutor/multi_user/paths.py:migrate_legacy_multi_user_tree]`: `migrate_legacy_multi_user_tree() -> None`. One-time move of the pre-v1.5 sibling ``multi-user/`` tree into ``data/``.
- `[deeptutor/multi_user/paths.py:admin_scope]`: `admin_scope() -> UserScope`. 
- `[deeptutor/multi_user/paths.py:local_admin_user]`: `local_admin_user() -> CurrentUser`. 
- `[deeptutor/multi_user/paths.py:scope_for_user]`: `scope_for_user(user_id: str, *, is_admin: bool) -> UserScope`. 
- `[deeptutor/multi_user/paths.py:ensure_user_workspace]`: `ensure_user_workspace(user_id: str) -> Path`. 
- `[deeptutor/multi_user/paths.py:ensure_scope_workspace]`: `ensure_scope_workspace(scope: UserScope) -> Path`. Create the workspace tree for *scope* at its own root.
- `[deeptutor/multi_user/paths.py:ensure_system_dirs]`: `ensure_system_dirs() -> None`. 
- `[deeptutor/multi_user/paths.py:get_path_service_for_scope]`: `get_path_service_for_scope(scope: UserScope) -> PathService`. 
- `[deeptutor/multi_user/paths.py:get_admin_path_service]`: `get_admin_path_service() -> PathService`. 
- `[deeptutor/multi_user/paths.py:get_account_path_service]`: `get_account_path_service() -> PathService`. 
- `[deeptutor/multi_user/paths.py:get_current_path_service]`: `get_current_path_service() -> PathService`. 
- `[deeptutor/multi_user/paths.py:get_owner_path_service]`: `get_owner_path_service() -> PathService`. Resolve to the root of the human account that owns the current scope.
- `[deeptutor/multi_user/paths.py:owner_secrets_dir]`: `owner_secrets_dir(owner_id: str, *, system_root: Path \| None=None) -> Path`. Secrets directory of a *named* owner, independent of the request scope.
- `[deeptutor/multi_user/paths.py:get_owner_secrets_dir]`: `get_owner_secrets_dir(*, runtime_home: Path \| None=None) -> Path`. Owner-private directory for secrets the sandbox must never see.
- `[deeptutor/multi_user/paths.py:current_owner_id]`: `current_owner_id() -> str`. Id of the account owning the current scope (a partner's is its owner's).
- `[deeptutor/multi_user/paths.py:user_context]`: `user_context(user: CurrentUser) -> Iterator[None]`. 
- `[deeptutor/multi_user/personal_models.py:owner_catalog_service]`: `owner_catalog_service() -> ModelCatalogService`. Model catalog of the account that owns the current scope.
- `[deeptutor/multi_user/personal_models.py:personal_llm_rows]`: `personal_llm_rows() -> list[dict[str, Any]]`. Personal models in the row shape ``redacted_model_access`` returns.
- `[deeptutor/multi_user/personal_models.py:merge_personal_llm_profiles]`: `merge_personal_llm_profiles(catalog: dict[str, Any]) -> dict[str, Any]`. ``catalog`` plus the current owner's personal LLM profiles.
- `[deeptutor/multi_user/session_handoff.py:HandoffError]`: `class HandoffError(Exception)`. A controlled handoff failure that is safe to expose generically.
- `[deeptutor/multi_user/session_handoff.py:HandoffRejected]`: `class HandoffRejected(HandoffError)`. The code/ticket is absent, malformed, expired, or already used.
- `[deeptutor/multi_user/session_handoff.py:HandoffRateLimited]`: `class HandoffRateLimited(HandoffError)`. The caller exceeded a handoff rate limit.
- `[deeptutor/multi_user/session_handoff.py:HandoffRecord]`: `class HandoffRecord()`. 
- `[deeptutor/multi_user/session_handoff.py:canonical_host]`: `canonical_host(value: str, *, default_port: int \| None=None) -> str`. Canonicalize an HTTP Host value without accepting path-like input.
- `[deeptutor/multi_user/session_handoff.py:is_loopback_host]`: `is_loopback_host(host: str) -> bool`. 
- `[deeptutor/multi_user/session_handoff.py:public_origin]`: `public_origin(value: str) -> str`. Validate and canonicalize the HTTPS origin to which a ticket is bound.
- `[deeptutor/multi_user/session_handoff.py:hash_secret]`: `hash_secret(value: str) -> str`. 
- `[deeptutor/multi_user/session_handoff.py:encrypt_ticket_payload]`: `encrypt_ticket_payload(payload: dict[str, Any], *, secret: str \| None=None) -> str`. 
- `[deeptutor/multi_user/session_handoff.py:decrypt_ticket_payload]`: `decrypt_ticket_payload(token: str, *, secret: str \| None=None) -> dict[str, Any]`. 
- `[deeptutor/multi_user/session_handoff.py:SessionHandoffStore]`: `class SessionHandoffStore()`. SQLite-backed atomic code/ticket state with owner-only permissions.
- `[deeptutor/multi_user/session_handoff.py:get_session_handoff_store]`: `get_session_handoff_store() -> SessionHandoffStore`. 
- `[deeptutor/multi_user/session_handoff.py:reset_session_handoff_store_for_tests]`: `reset_session_handoff_store_for_tests() -> None`. 
- `[deeptutor/multi_user/skill_access.py:assigned_skill_ids]`: `assigned_skill_ids(user_id: str \| None=None) -> set[str]`. 
- `[deeptutor/multi_user/skill_access.py:assigned_skill_infos]`: `assigned_skill_infos(user_id: str \| None=None) -> list[dict[str, Any]]`. Return SkillInfo-shape dicts for the admin skills assigned to the user.
- `[deeptutor/multi_user/skill_access.py:assigned_skill_detail]`: `assigned_skill_detail(name: str) -> dict[str, Any] \| None`. Return the SkillDetail-shape dict for an admin-assigned skill, or None.
- `[deeptutor/multi_user/skill_access.py:assert_skill_allowed]`: `assert_skill_allowed(name: str) -> None`. Raise 403 when a non-admin tries to read a skill they don't own and don't have an admin grant for.
- `[deeptutor/multi_user/tool_access.py:allowed_optional_tools]`: `allowed_optional_tools() -> set[str] \| None`. Whitelist of user-toggleable tool names, ``None`` = unrestricted.
- `[deeptutor/multi_user/tool_access.py:allowed_mcp_tools]`: `allowed_mcp_tools() -> set[str] \| None`. Whitelist of MCP (deferred) tool names.
- `[deeptutor/multi_user/tool_access.py:allowed_cli_apps]`: `allowed_cli_apps() -> set[str] \| None`. Whitelist of installed CLI app ids this caller may invoke.
- `[deeptutor/multi_user/tool_access.py:exec_override]`: `exec_override() -> bool \| None`. Per-user exec override: ``None`` follows the deployment policy.
- `[deeptutor/multi_user/tool_access.py:combine_whitelists]`: `combine_whitelists(caller: set[str] \| None, user: set[str] \| None) -> set[str] \| None`. Intersect two optional whitelists; ``None`` = unrestricted.

### Explicit identity and permission values

| Source selector | Values / representation |
| --- | --- |
| `[deeptutor/multi_user/models.py:VALID_ROLES]` | admin, teacher, student, user; only admin elevates |
| `[deeptutor/multi_user/models.py:AccountPreset]` | standard, learner, custom; separate from identity role |
| `[deeptutor/multi_user/models.py:ScopeKind]` | admin, user |
| `[deeptutor/multi_user/models.py:UserScope.cache_key]` | kind:user_id:resolved-root |
| `[deeptutor/multi_user/book_permission.py:BOOK_PERMISSION_LEVELS]` | none, read, edit |
| `[deeptutor/multi_user/book_permission.py:BOOK_DEFAULT_LEVELS]` | none, read; shared defaults never imply edit |
| `[deeptutor/multi_user/session_handoff.py:CODE_LIFETIME_SECONDS]` | 300 seconds |
| `[deeptutor/multi_user/session_handoff.py:TICKET_LIFETIME_SECONDS]` | 120 seconds |
| `[deeptutor/multi_user/session_handoff.py:MAX_CODE_ATTEMPTS]` | 5 |
| `[deeptutor/multi_user/session_handoff.py:CREATE_RATE_LIMIT]` | 5 creations / 60 seconds |

## Depends on / used by

Depends on runtime-home/path services, atomic file helpers, settings, auth primitives, model catalogs, domain/resource stores and Partner manager. Used by API auth/multi-user/file/resource adapters, application request preparation, tool composition/provider authorization, model selection and content-resource access. See [API auth](api-auth.md), [multi-user HTTP routes](api-multi_user.md), [session services](services/session.md), [domain Partners](domain-partners.md) and [workspace service](services/workspace.md).

## Invariants

- `[deeptutor/multi_user/models.py:normalize_role]` accepts only VALID_ROLES and degrades unknown values to its supplied default. `[deeptutor/multi_user/context.py:get_current_user_or_none]` distinguishes unset context from the compatibility local-admin fallback in get_current_user; request file-serving code deliberately uses the former to fail closed.
- `[deeptutor/multi_user/paths.py:scope_for_user]` maps admins to data root and ordinary users to data/users/id. `[deeptutor/multi_user/paths.py:get_current_path_service]` adds selected content-workspace scope. `[deeptutor/multi_user/paths.py:_resolve_owner]` resolves account identity and owner path together; synthetic Partner owner-keyed assets follow its explicit deployment-owner behavior rather than reverse-engineering an account from a filesystem path.
- `[deeptutor/multi_user/paths.py:user_context]` restores context in finally. Path-service caches use the full scope cache key. Legacy migration does not overwrite existing target directories and logs leftovers for operator reconciliation.
- `[deeptutor/multi_user/grants.py:validate_grant]` allows logical IDs and rejects secret/path fields (api_key, secret, password, token, path, base_url, and keys ending _key); it validates allowed learning capabilities/surfaces/personas/material/extension structure. Admins cannot receive ordinary assignments. `[deeptutor/multi_user/grants.py:load_grant]` raises GrantStorageError on malformed existing grants rather than silently broadening access.
- `[deeptutor/multi_user/grants.py:restore_grant_if_unchanged]` rolls back only if file identity and written text still match the write receipt; a later writer's state must survive. Cooperative locks serialize grant writers across processes.
- `[deeptutor/multi_user/tool_access.py:allowed_optional_tools]` uses optional-whitelist semantics. MCP/CLI grants deny by default for real non-admins; administrators are unrestricted. `[deeptutor/multi_user/tool_access.py:combine_whitelists]` intersects explicit sets with None meaning unrestricted.
- `[deeptutor/multi_user/learning_access.py:apply_learning_policy]` rejects an unallowed capability and locks persona while clearing broad tools/KB/RAG/web-search/Partner payload selections before turn validation/persistence. Reading upload/material/mutation and extension checks remain separately enforced by their named helpers.
- `[deeptutor/multi_user/book_permission.py:normalize_book_permission]` preserves personal creation defaults while denying implicit shared-book access; legacy delete permission is normalized to edit, and explicit overrides control shared access. `[deeptutor/multi_user/book_access.py:resolve_book]` resolves own first, then allowed shared resources.
- `[deeptutor/multi_user/partner_access.py:can_manage_partner]` distinguishes owner/admin management from assigned-user use in can_use_partner; identity-only projections protect configuration from non-owners.
- `[deeptutor/multi_user/session_handoff.py:SessionHandoffStore]` stores code/ticket fingerprints in SQLite, uses atomic state transitions and expiry/rate/attempt limits. `[deeptutor/multi_user/session_handoff.py:encrypt_ticket_payload]` uses direct A256GCM JWE; public_origin rejects non-HTTPS, credentials/path/query/fragment and loopback/non-public literal IPs.
- Device login uses pairing-code hashes/PIN verification, active account checks, bounded heartbeat leases and daily usage accounting in `[deeptutor/multi_user/device_credentials.py:begin_device_session]`, `[deeptutor/multi_user/device_credentials.py:validate_device_token]` and `[deeptutor/multi_user/device_credentials.py:heartbeat_device_credential]`. Revocation invalidates later use rather than only hiding UI records.

## Side Effects

Identity/grant/guardian/device/audit stores create/read/atomically write deployment state under data/system; handoff creates a private SQLite database. Owner-secret directory helpers create owner directories and reassert owner-only permissions. Ordinary user/Partner workspace resolution may create directories; legacy path migration moves old directories and logs leftovers. ContextVar installation/reset and process-level caches affect in-process scope. No private state was opened to derive this contract; these effects are documented from source only.

## Verification

All 20 source files have explicit ownership here; every public definition/signature was parsed without imports, and the core identity/scope/grant/learning/resource/handoff/device branches were checked against source. Enum values and declared limits above are source-derived. Suggested test suite (not run): `python -m pytest tests/multi_user tests/api` from repository root. No auth secret, grant database, credential, user workspace or environment file was read.


## Slice 1 implementation delta — 2026-11-12

The preceding source snapshot and historical claims remain unchanged. This dated addition describes the reviewed tracking slice; final whole-slice review is pending.

Participating `deeptutor/multi_user/identity.py` and `grants.py` writers and normalization-required policy repairs serialize with canonical lifecycle operations through G before native locks. Canonical account reads bypass G even if a partially migrated tree has leftovers. Identity repairs re-read and publish under G and the users lock. Contention during a required repair raises IdentityMigrationBusy before issuing an identity. If an existing system directory strands the only account file at the old `multi-user/_system/auth/users.json`, bootstrap and account writes require administrator reconciliation. A verified empty legacy account object permits bootstrap. NativeResponsibilityAccess captures the original token/scope privately and revalidates current native auth, UID, workspace, learning policy and profile membership for each owner operation. Synthetic ordinary-user cross-user/workspace denial and real native login are qualified on one Windows host; no external identity/grant system or distributed writer coherence is claimed. [Service](services/responsibility.md), [evaluation](../../docs-for-user/responsibility-lifecycle-evaluation.md).

## Companion model options

`allowed_llm_options(*, catalog=None)` and `redacted_model_access(user_id=None, *, catalog=None)` accept a detached shared catalog for scoped reads. An explicitly empty snapshot represents an unavailable catalog. The ordinary-user projection uses current grants, excludes shared owner-bound models and includes eligible personal models only for the current caller. In this mode, `personal_llm_rows(read_only=True)` inspects the existing owner catalog and applies the managed Codex binding check without normalizing catalogs or initializing OAuth storage.

`inspect_owner_paths() -> OwnerInspectionPaths` obtains the owner ID and account path service from one native resolution without ensuring workspace directories. It also carries the lexical user root and protected secrets root so the read-only inspector can check for redirects before opening a store. The owner identity comes from the native account context, including the existing synthetic Partner mapping. Existing callers that omit the snapshot retain their usual option and runtime resolution behavior.

### Current grant and policy inspection — 2026-11-12

`inspect_learning_access(user)` samples an ordinary principal's native account and grant under one nonblocking acquisition of the native control arbiter. A current, enabled record must match the installed username, UID and role. `inspect_grant(user_id)` checks the lexical grant location and uses the native parser and validation rules without creating directories, repairing files or taking a writable grant lock. An absent grant supplies an empty shared assignment. A learner preset supplies its native fallback policy when the sampled grant lacks an explicit policy.

The scope check releases the arbiter before reading model rows or voice credentials. Both `allowed_llm_options` and `redacted_model_access` receive the sampled `grant=` with the detached catalog. Contention or unverifiable state withholds access. Personal rows additionally require a plain catalog file under the owner's lexical root that agrees with the cached account service and the catalog instance actually opened. The sampling guarantee covers participating native writers in the same process.

## S1 student-entitlement seam, off (2026-11-26)

S1 builds the narrow store and adapter that a later student slice would use, and leaves it **off**: no product caller can open it. A learner (an account with `preset == "learner"` or a learning policy) stays refused for every study-review route, Continue, notice and the background loop ([plan](../egm/personal-learning-agent/FIRST_SLICE.md) 5.6, 12.2; [build record](../egm/personal-learning-agent/implementation/S1_IMPLEMENTATION_NOTES.md) B6).

- **Store** (`deeptutor/multi_user/entitlements.py`): `EntitlementStore` over `data/system/learner-entitlements.sqlite3` (0600; the path is `paths.SYSTEM_ROOT / ...`, read per call; `default_path()` `:90`). `issue` (`:129`) and `revoke` (`:229`) are used by tests only in S1. `issue` refuses with `EntitlementError.code` (`:66`) `self_issue` (the grantor is the account), `consent_required`, `grantor_authority_required` (a guardian needs `manage_restrictions` through `guardians.guardian_can_access`, an institution admin needs an enabled admin account), `finite_future_expiry_required`, `invalid_work_kind`, `invalid_grantor_role`, `model_profile_required` and `live_entitlement_exists` (enforced in the issue transaction). No age band is stored. `current(account, workspace, kind, now)` (`:266`) opens `mode=ro`, never creates the file, and returns `None` for an absent file, an expired, revoked or not-yet-issued row, another account, workspace or kind, and a row whose grantor no longer holds the authority held at issue.
- **Adapter** (`deeptutor/app/container.py`): `NativeResponsibilityAccess(entitlements_enabled=False, entitlements=None)` (`:45-63`); `current(proof, *, write, work_kind=None)` and `current_account(account_id, workspace_id, *, write, work_kind=None)` (`:211`). The learner branch is a denial unless the flag is exactly `True`, a `work_kind` is passed and the reader returns a live entitlement for that account, workspace and kind; an unreadable store is a denial. Every other predicate (disabled, archived on write, role and username stability, workspace scope) still applies after an allowance, so an entitlement never relaxes them. The `NativeAccess` protocol is unchanged and no product caller passes `work_kind` (`tests/multi_user/test_entitlements.py` scans `deeptutor/` for `work_kind=` in calls to `current(` and `current_account(`).
- **Flag.** The container reads the system setting `learner_entitlements_enabled` with a strict `is True` test (default `False`, `deeptutor/services/config/runtime_settings.py:28`, coercion `:1417`; the settings normaliser drops unknown keys, so the default and coercion must exist) and logs `entitlements.flag` at WARNING with `enabled: true` when it is on (`container.py:372-379`).
- **Not decided here.** The age source for 16 to 17 and unknown ages, entitlement scope and expiry policy, consent conflicts and the institution roster (S3) stay open; `grantor_role = institution_admin` is checked as "an enabled admin account" only.
