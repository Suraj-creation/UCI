# API: multi_user

## Overview

Admin APIs for the optional multi-user layer.

Transport boundary: 19 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

## Key files

- `deeptutor/api/routers/multi_user.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/api/multi-user/admin/resources` | `[deeptutor/api/routers/multi_user.py:admin_resources]` | mount: `require_learning_surface`; handler: `require_admin`; local policy/scope calls: `_admin_catalog_summary`, `_admin_kb_summary`, `_admin_partner_summary`, `_admin_reading_summary`, `_admin_skill_summary`, `admin_kb_base_dir`, `get_admin_path_service`, `get_admin_skill_service`, `is_owner_bound` |
| GET | `/api/multi-user/admin/books` | `[deeptutor/api/routers/multi_user.py:admin_books]` | mount: `require_learning_surface`; handler: `require_admin`; local policy/scope calls: `admin_book_catalog` |
| GET | `/api/multi-user/guardians` | `[deeptutor/api/routers/multi_user.py:list_guardian_relationships]` | mount: `require_learning_surface`; handler: `require_admin` |
| POST | `/api/multi-user/guardians` | `[deeptutor/api/routers/multi_user.py:authorize_guardian_relationship]` | mount: `require_learning_surface`; handler: `require_admin`; local policy/scope calls: `_require_assignable_user`, `authorize_guardian`, `log_admin_action` |
| DELETE | `/api/multi-user/guardians/{relationship_id}` | `[deeptutor/api/routers/multi_user.py:revoke_guardian_relationship]` | mount: `require_learning_surface`; handler: `require_admin`; local policy/scope calls: `log_admin_action` |
| GET | `/api/multi-user/me/guardianships` | `[deeptutor/api/routers/multi_user.py:my_guardianships]` | mount: `require_learning_surface`; handler: `require_auth`; local policy/scope calls: `_require_assignable_user` |
| DELETE | `/api/multi-user/me/guardianships/{relationship_id}` | `[deeptutor/api/routers/multi_user.py:revoke_my_guardianship]` | mount: `require_learning_surface`; handler: `require_auth`; local policy/scope calls: `_require_assignable_user` |
| GET | `/api/multi-user/learners/{learner_user_id}/guardian-report` | `[deeptutor/api/routers/multi_user.py:guardian_report]` | mount: `require_learning_surface`; handler: `require_auth`; local policy/scope calls: `_require_assignable_user`, `_require_guardian_access`, `admin_book_catalog`, `guardian_can_access`, `load_grant`, `log_admin_action`, `normalize_book_permission`, `public_permission_dict` |
| GET | `/api/multi-user/learners/{learner_user_id}/materials` | `[deeptutor/api/routers/multi_user.py:guardian_material_catalog]` | mount: `require_learning_surface`; handler: `require_auth`; local policy/scope calls: `_require_assignable_user`, `_require_guardian_access`, `admin_book_catalog`, `guardian_can_access`, `log_admin_action`, `normalize_book_permission` |
| PUT | `/api/multi-user/learners/{learner_user_id}/materials` | `[deeptutor/api/routers/multi_user.py:assign_guardian_materials]` | mount: `require_learning_surface`; handler: `require_auth`; local policy/scope calls: `BookPermission`, `_require_assignable_user`, `_require_guardian_access`, `admin_book_catalog`, `guardian_can_access`, `log_admin_action`, `normalize_book_permission`, `public_permission_dict`, `set_book_permission` |
| GET | `/api/multi-user/learners/{learner_user_id}/restrictions` | `[deeptutor/api/routers/multi_user.py:get_guardian_restrictions]` | mount: `require_learning_surface`; handler: `require_auth`; local policy/scope calls: `_require_assignable_user`, `_require_guardian_access`, `_restriction_grant`, `guardian_can_access`, `learner_grant`, `load_grant`, `log_admin_action` |
| PUT | `/api/multi-user/learners/{learner_user_id}/restrictions` | `[deeptutor/api/routers/multi_user.py:put_guardian_restrictions]` | mount: `require_learning_surface`; handler: `require_auth`; local policy/scope calls: `_require_assignable_user`, `_require_guardian_access`, `_restriction_grant`, `guardian_can_access`, `learner_grant`, `load_grant`, `log_admin_action`, `normalize_grant`, `restore_grant_if_unchanged`, `save_grant`, `save_grant_with_receipt`, `validate_grant` |
| POST | `/api/multi-user/learners/{learner_user_id}/credentials/reset` | `[deeptutor/api/routers/multi_user.py:reset_learner_credentials]` | mount: `require_learning_surface`; handler: `require_auth`; local policy/scope calls: `_require_assignable_user`, `_require_guardian_access`, `guardian_can_access`, `log_admin_action`, `revoke_device_credentials_for_user` |
| GET | `/api/multi-user/users/{user_id}/grants` | `[deeptutor/api/routers/multi_user.py:get_user_grants]` | mount: `require_learning_surface`; handler: `require_admin`; local policy/scope calls: `_require_assignable_user`, `load_grant` |
| PUT | `/api/multi-user/users/{user_id}/grants` | `[deeptutor/api/routers/multi_user.py:put_user_grants]` | mount: `require_learning_surface`; handler: `require_admin`; local policy/scope calls: `_require_assignable_user`, `get_admin_path_service`, `log_admin_action`, `normalize_grant`, `save_grant`, `validate_grant` |
| GET | `/api/multi-user/users/{user_id}/book-permission` | `[deeptutor/api/routers/multi_user.py:get_user_book_permission]` | mount: `require_learning_surface`; handler: `require_admin`; local policy/scope calls: `_require_assignable_user`, `normalize_book_permission`, `public_permission_dict` |
| PUT | `/api/multi-user/users/{user_id}/book-permission` | `[deeptutor/api/routers/multi_user.py:put_user_book_permission]` | mount: `require_learning_surface`; handler: `require_admin`; local policy/scope calls: `BookPermission`, `_require_assignable_user`, `log_admin_action`, `public_permission_dict`, `set_book_permission` |
| POST | `/api/multi-user/admin/skills/install` | `[deeptutor/api/routers/multi_user.py:admin_install_skill]` | mount: `require_learning_surface`; handler: `require_admin`; local policy/scope calls: `get_admin_skill_service`, `log_admin_action` |
| GET | `/api/multi-user/users` | `[deeptutor/api/routers/multi_user.py:multi_user_list_users]` | mount: `require_learning_surface`; handler: `require_admin` |

### Handler contracts

- `[deeptutor/api/routers/multi_user.py:admin_resources]`: `async admin_resources(_: object=Depends(require_admin)) -> dict[str, Any]`. Everything an admin can assign to a user: models, KBs, skills, and the tool surface (system tools + MCP tools, same pool partners use). Imported AVEN calls: `get_reading_extension_registry`.
- `[deeptutor/api/routers/multi_user.py:admin_books]`: `async admin_books(_: object=Depends(require_admin)) -> dict[str, Any]`.
- `[deeptutor/api/routers/multi_user.py:list_guardian_relationships]`: `async list_guardian_relationships(include_revoked: bool=False, _: object=Depends(require_admin)) -> dict[str, Any]`. Imported AVEN calls: `list_relationships`.
- `[deeptutor/api/routers/multi_user.py:authorize_guardian_relationship]`: `async authorize_guardian_relationship(payload: GuardianAuthorizationPayload, current: object=Depends(require_admin)) -> dict[str, Any]`. Imported AVEN calls: `authorize_guardian`, `log_admin_action`.
- `[deeptutor/api/routers/multi_user.py:revoke_guardian_relationship]`: `async revoke_guardian_relationship(relationship_id: str, current: object=Depends(require_admin)) -> dict[str, Any]`. Imported AVEN calls: `log_admin_action`, `revoke_guardian`.
- `[deeptutor/api/routers/multi_user.py:my_guardianships]`: `async my_guardianships(current: object=Depends(require_auth)) -> dict[str, Any]`. Imported AVEN calls: `list_relationships`.
- `[deeptutor/api/routers/multi_user.py:revoke_my_guardianship]`: `async revoke_my_guardianship(relationship_id: str, current: object=Depends(require_auth)) -> dict[str, Any]`. Imported AVEN calls: `log_guardian_action`, `relationship_by_id`, `revoke_guardian`.
- `[deeptutor/api/routers/multi_user.py:guardian_report]`: `async guardian_report(learner_user_id: str, current: object=Depends(require_auth)) -> dict[str, Any]`. Imported AVEN calls: `load_grant`.
- `[deeptutor/api/routers/multi_user.py:guardian_material_catalog]`: `async guardian_material_catalog(learner_user_id: str, current: object=Depends(require_auth)) -> dict[str, Any]`.
- `[deeptutor/api/routers/multi_user.py:assign_guardian_materials]`: `async assign_guardian_materials(learner_user_id: str, payload: GuardianMaterialsPayload, current: object=Depends(require_auth)) -> dict[str, Any]`. Imported AVEN calls: `BookPermission`, `set_book_permission`.
- `[deeptutor/api/routers/multi_user.py:get_guardian_restrictions]`: `async get_guardian_restrictions(learner_user_id: str, current: object=Depends(require_auth)) -> dict[str, Any]`. Imported AVEN calls: `get_reading_extension_registry`.
- `[deeptutor/api/routers/multi_user.py:put_guardian_restrictions]`: `async put_guardian_restrictions(learner_user_id: str, payload: GuardianRestrictionsPayload, current: object=Depends(require_auth)) -> dict[str, Any]`. Imported AVEN calls: `get_reading_extension_registry`, `learner_grant`, `normalize_grant`, `restore_grant_if_unchanged`, `save_grant`, `save_grant_with_receipt`, `set_preset`, `validate_grant`.
- `[deeptutor/api/routers/multi_user.py:reset_learner_credentials]`: `reset_learner_credentials(learner_user_id: str, payload: GuardianCredentialResetPayload, current: object=Depends(require_auth)) -> dict[str, Any]`. Imported AVEN calls: `hash_password`, `revoke_device_credentials_for_user`, `set_password`.
- `[deeptutor/api/routers/multi_user.py:get_user_grants]`: `async get_user_grants(user_id: str, _: object=Depends(require_admin)) -> dict[str, Any]`. Imported AVEN calls: `load_grant`.
- `[deeptutor/api/routers/multi_user.py:put_user_grants]`: `put_user_grants(user_id: str, payload: GrantPayload, _: object=Depends(require_admin)) -> dict[str, Any]`. Imported AVEN calls: `log_admin_action`, `normalize_grant`, `save_grant`, `validate_grant`.
- `[deeptutor/api/routers/multi_user.py:get_user_book_permission]`: `async get_user_book_permission(user_id: str, _: object=Depends(require_admin)) -> dict[str, Any]`.
- `[deeptutor/api/routers/multi_user.py:put_user_book_permission]`: `put_user_book_permission(user_id: str, payload: BookPermissionPayload, _: object=Depends(require_admin)) -> dict[str, Any]`. Imported AVEN calls: `BookPermission`, `log_admin_action`, `set_book_permission`.
- `[deeptutor/api/routers/multi_user.py:admin_install_skill]`: `async admin_install_skill(payload: SkillInstallPayload, _: object=Depends(require_admin)) -> dict[str, Any]`. Install a hub skill into the admin catalog (``<hub>:<slug>[@version]``). Imported AVEN calls: `log_admin_action`.
- `[deeptutor/api/routers/multi_user.py:multi_user_list_users]`: `async multi_user_list_users(_: object=Depends(require_admin)) -> dict[str, Any]`. Imported AVEN calls: `list_user_info`.

### Local schema / class surface

- `[deeptutor/api/routers/multi_user.py:GrantPayload]` extends `BaseModel`. Declared fields/default expressions: `grant: dict[str, Any]`.
- `[deeptutor/api/routers/multi_user.py:BookPermissionPayload]` extends `BaseModel`. Declared fields/default expressions: `create: StrictBool = True`; `default: BookDefaultLevel = 'none'`; `books: dict[str, BookPermissionLevel] = Field(default_factory=dict)`.
- `[deeptutor/api/routers/multi_user.py:GuardianAuthorizationPayload]` extends `BaseModel`. Declared fields/default expressions: `guardian_user_id: str = Field(min_length=1, max_length=64)`; `learner_user_id: str = Field(min_length=1, max_length=64)`; `permissions: list[str] = Field(default_factory=lambda: sorted(GUARDIAN_PERMISSIONS))`. Methods: `permissions_valid(cls, value: list[str]) -> list[str]`.
- `[deeptutor/api/routers/multi_user.py:GuardianMaterialsPayload]` extends `BaseModel`. Declared fields/default expressions: `book_ids: list[str]`. Methods: `book_ids_valid(cls, value: list[str]) -> list[str]`.
- `[deeptutor/api/routers/multi_user.py:GuardianRestrictionsPayload]` extends `BaseModel`. Declared fields/default expressions: `age_band: str`; `allow_upload: StrictBool`; `allowed_surfaces: list[str]`; `extensions: list[str]`. Methods: `age_band_valid(cls, value: str) -> str`, `surfaces_valid(cls, value: list[str]) -> list[str]`, `extensions_valid(cls, value: list[str]) -> list[str]`.
- `[deeptutor/api/routers/multi_user.py:GuardianCredentialResetPayload]` extends `BaseModel`. Declared fields/default expressions: `new_password: str = Field(min_length=8, max_length=128)`.
- `[deeptutor/api/routers/multi_user.py:SkillInstallPayload]` extends `BaseModel`. Declared fields/default expressions: `ref: str`; `name: str \| None = None`; `force: bool = False`; `allow_unverified: bool = False`.

### Schema validation and normalization

These rules come from class-validator bodies as well as Field declarations. Conditions below identify surrounding source control contexts; they do not claim that a condition alone is a complete acceptance predicate.

- `[deeptutor/api/routers/multi_user.py:GuardianAuthorizationPayload.permissions_valid]`:
  - Normalization/state: `permissions = sorted(set(value))`.
  - Rejects via `ValueError('Unknown guardian permission')` in `if not permissions or not set(permissions).issubset(GUARDIAN_PERMISSIONS)`.
  - Returns `permissions`.
- `[deeptutor/api/routers/multi_user.py:GuardianMaterialsPayload.book_ids_valid]`:
  - Normalization/state: `book_ids: list[str] = []`.
  - Normalization/state: `book_id = raw_id.strip()`.
  - Normalization/state: `book_ids.append(book_id)` in `if book_id not in book_ids`.
  - Rejects via `ValueError('Book ids cannot be empty')` in `if not book_id`.
  - Returns `book_ids`.
- `[deeptutor/api/routers/multi_user.py:GuardianRestrictionsPayload.age_band_valid]`:
  - Rejects via `ValueError('Unknown learning age band')` in `if value not in LEARNING_AGE_BANDS`.
  - Returns `value`.
- `[deeptutor/api/routers/multi_user.py:GuardianRestrictionsPayload.surfaces_valid]`:
  - Normalization/state: `surfaces = list(dict.fromkeys(value))`.
  - Rejects via `ValueError('Unknown or empty learning surface')` in `if not surfaces or not set(surfaces).issubset(LEARNING_SURFACES)`.
  - Returns `surfaces`.
- `[deeptutor/api/routers/multi_user.py:GuardianRestrictionsPayload.extensions_valid]`:
  - Normalization/state: `extensions: list[str] = []`.
  - Normalization/state: `extension_id = raw_id.strip()`.
  - Normalization/state: `extensions.append(extension_id)` in `if extension_id not in extensions`.
  - Rejects via `ValueError('Reading extension ids cannot be empty')` in `if not extension_id`.
  - Returns `extensions`.

## Depends on / used by

- Direct AVEN imports: `deeptutor.api.routers.auth`, `deeptutor.api.utils.tool_options`, `deeptutor.knowledge.manager`, `deeptutor.multi_user.audit`, `deeptutor.multi_user.book_access`, `deeptutor.multi_user.book_permission`, `deeptutor.multi_user.context`, `deeptutor.multi_user.device_credentials`, `deeptutor.multi_user.grants`, `deeptutor.multi_user.guardians`, `deeptutor.multi_user.identity`, `deeptutor.multi_user.knowledge_access`, `deeptutor.multi_user.model_access`, `deeptutor.multi_user.paths`, `deeptutor.reading`, `deeptutor.reading.extensions`, `deeptutor.services.auth`, `deeptutor.services.config.model_catalog`, `deeptutor.services.config.provider_links`, `deeptutor.services.partners`, `deeptutor.services.skill.hub`, `deeptutor.services.skill.service`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api/multi-user`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/multi_user.py:_stage_assigned_materials]` contains explicit failure outcomes: `ValueError(f'Unknown admin reading material: {material_id}')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/multi_user.py:_validate_reading_policy]` contains explicit failure outcomes: `ValueError(f"Unknown reading extensions: {', '.join(unknown)}")`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/multi_user.py:_require_assignable_user]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='User not found')`; `HTTPException(status_code=403, detail='Admin users use the main workspace and cannot receive assignments.')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/multi_user.py:_require_guardian_access]` contains explicit failure outcomes: `HTTPException(status_code=403, detail='Guardian authorization required')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/multi_user.py:authorize_guardian_relationship]` contains explicit failure outcomes: `HTTPException(status_code=status_code, detail=message)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/multi_user.py:revoke_guardian_relationship]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Guardian relationship not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/multi_user.py:revoke_my_guardianship]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Active guardian relationship not found')`. Assertions: `revoked is not None`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/multi_user.py:assign_guardian_materials]` contains explicit failure outcomes: `HTTPException(status_code=400, detail=f'Unknown approved book id: {unknown}')`; `HTTPException(status_code=404, detail='User not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/multi_user.py:_guardian_restrictions]` contains explicit failure outcomes: `HTTPException(status_code=409, detail='Learner account has no learning policy')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/multi_user.py:put_guardian_restrictions]` contains explicit failure outcomes: `HTTPException(status_code=400, detail=f"Unknown reading extensions: {', '.join(unknown_extensions)}")`; `HTTPException(status_code=409, detail='Learner account has no learning policy')`; `HTTPException(status_code=400, detail=str(exc))`; `HTTPException(status_code=500, detail='Learner grant could not be saved')`; `HTTPException(status_code=500 if preset_error is not None else 409, detail='Learner preset update failed; the prior grant was restored')`; `HTTPException(status_code=409, detail='Learner preset update failed; a later grant change was preserved')`; `HTTPException(status_code=500, detail='Learner preset update failed and the prior grant could not be restored')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/multi_user.py:reset_learner_credentials]` contains explicit failure outcomes: `HTTPException(status_code=400, detail='Guardian credential reset requires built-in local authentication.')`; `HTTPException(status_code=404, detail='User not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/multi_user.py:put_user_grants]` contains explicit failure outcomes: `ValueError('Learner accounts must retain a learning policy.')`; `HTTPException(status_code=400, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/multi_user.py:put_user_book_permission]` contains explicit failure outcomes: `HTTPException(status_code=400, detail=f'Unknown book id: {unknown[0]}')`; `HTTPException(status_code=404, detail='User not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/multi_user.py:admin_install_skill]` contains explicit failure outcomes: `HTTPException(status_code=409, detail=f'Skill already exists: {exc}')`; `HTTPException(status_code=400, detail=str(exc))`; `HTTPException(status_code=502, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- `[deeptutor/api/routers/multi_user.py:_stage_assigned_materials]` contains these I/O/task/response-producing calls on its execution branches: `target_root.mkdir(parents=True, exist_ok=True)`; `os.replace(stage, target)`; `shutil.rmtree(stage, ignore_errors=True)`.
- `[deeptutor/api/routers/multi_user.py:admin_install_skill]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(install_from_hub, payload.ref, service=service, rename_to=payload.name, force=payload.force, allow_unverified=payload.allow_unverified)`.
- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.

Grant updates and guardian restriction transactions run on worker threads with the authenticated request context. Grant assignment serializes target validation, material staging, grant publication and audit under the native arbiter. Guardian restrictions retain conditional rollback across grant and preset writes.
