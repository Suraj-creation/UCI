# API: skills

## Overview

Skills API Router

Transport boundary: 12 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

## Key files

- `deeptutor/api/routers/skills.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/api/skills/tags/list` | `[deeptutor/api/routers/skills.py:list_tags]` | mount: `require_learning_surface` |
| POST | `/api/skills/tags/create` | `[deeptutor/api/routers/skills.py:create_tag]` | mount: `require_learning_surface` |
| PUT | `/api/skills/tags/{tag}` | `[deeptutor/api/routers/skills.py:rename_tag]` | mount: `require_learning_surface` |
| DELETE | `/api/skills/tags/{tag}` | `[deeptutor/api/routers/skills.py:delete_tag]` | mount: `require_learning_surface` |
| GET | `/api/skills/list` | `[deeptutor/api/routers/skills.py:list_skills]` | mount: `require_learning_surface` |
| GET | `/api/skills/hub/catalog` | `[deeptutor/api/routers/skills.py:hub_catalog]` | mount: `require_learning_surface` |
| GET | `/api/skills/hub/detail` | `[deeptutor/api/routers/skills.py:hub_detail]` | mount: `require_learning_surface` |
| GET | `/api/skills/{name}` | `[deeptutor/api/routers/skills.py:get_skill]` | mount: `require_learning_surface` |
| POST | `/api/skills/create` | `[deeptutor/api/routers/skills.py:create_skill]` | mount: `require_learning_surface` |
| POST | `/api/skills/install` | `[deeptutor/api/routers/skills.py:install_skill]` | mount: `require_learning_surface` |
| PUT | `/api/skills/{name}` | `[deeptutor/api/routers/skills.py:update_skill]` | mount: `require_learning_surface` |
| DELETE | `/api/skills/{name}` | `[deeptutor/api/routers/skills.py:delete_skill]` | mount: `require_learning_surface` |

### Handler contracts

- `[deeptutor/api/routers/skills.py:list_tags]`: `async list_tags() -> dict[str, list[str]]`.
- `[deeptutor/api/routers/skills.py:create_tag]`: `async create_tag(payload: CreateTagRequest) -> dict[str, str]`.
- `[deeptutor/api/routers/skills.py:rename_tag]`: `async rename_tag(tag: str, payload: RenameTagRequest) -> dict[str, str]`.
- `[deeptutor/api/routers/skills.py:delete_tag]`: `async delete_tag(tag: str) -> dict[str, str]`.
- `[deeptutor/api/routers/skills.py:list_skills]`: `async list_skills() -> dict[str, list[dict[str, object]]]`. Imported DeepTutor calls: `assigned_skill_infos`, `get_current_user`.
- `[deeptutor/api/routers/skills.py:hub_catalog]`: `async hub_catalog(hub: str='eduhub', q: str='', limit: int=50) -> dict[str, object]`. Proxy a skill hub's public catalog for the in-app browser.
- `[deeptutor/api/routers/skills.py:hub_detail]`: `async hub_detail(slug: str, hub: str='eduhub') -> dict[str, object]`. Full metadata + SKILL.md body for one hub skill (browser detail view).
- `[deeptutor/api/routers/skills.py:get_skill]`: `async get_skill(name: str) -> dict[str, object]`. Imported DeepTutor calls: `assigned_skill_detail`, `assigned_skill_ids`, `get_current_user`.
- `[deeptutor/api/routers/skills.py:create_skill]`: `async create_skill(payload: CreateSkillRequest) -> dict[str, object]`.
- `[deeptutor/api/routers/skills.py:install_skill]`: `async install_skill(payload: InstallSkillRequest) -> dict[str, object]`. Import a hub skill (e.g. from EduHub) into the caller's own skill layer.
- `[deeptutor/api/routers/skills.py:update_skill]`: `async update_skill(name: str, payload: UpdateSkillRequest) -> dict[str, object]`.
- `[deeptutor/api/routers/skills.py:delete_skill]`: `async delete_skill(name: str) -> dict[str, str]`.

### Local schema / class surface

- `[deeptutor/api/routers/skills.py:CreateSkillRequest]` extends `BaseModel`. Declared fields/default expressions: `name: str = Field(..., min_length=1, max_length=64)`; `description: str = ''`; `content: str = ''`; `tags: list[str] = Field(default_factory=list)`.
- `[deeptutor/api/routers/skills.py:UpdateSkillRequest]` extends `BaseModel`. Declared fields/default expressions: `description: str \| None = None`; `content: str \| None = None`; `rename_to: str \| None = None`; `tags: list[str] \| None = None`.
- `[deeptutor/api/routers/skills.py:InstallSkillRequest]` extends `BaseModel`. Install a hub skill into the caller's own skill layer. Declared fields/default expressions: `ref: str = Field(..., min_length=1, max_length=256)`; `name: str \| None = None`; `force: bool = False`; `allow_unverified: bool = False`.
- `[deeptutor/api/routers/skills.py:CreateTagRequest]` extends `BaseModel`. Declared fields/default expressions: `name: str = Field(..., min_length=1, max_length=32)`.
- `[deeptutor/api/routers/skills.py:RenameTagRequest]` extends `BaseModel`. Declared fields/default expressions: `rename_to: str = Field(..., min_length=1, max_length=32)`.

## Depends on / used by

- Direct DeepTutor imports: `deeptutor.multi_user.context`, `deeptutor.multi_user.skill_access`, `deeptutor.services.skill`, `deeptutor.services.skill.hub`, `deeptutor.services.skill.runtime`, `deeptutor.services.skill.service`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api/skills`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/skills.py:create_tag]` contains explicit failure outcomes: `HTTPException(status_code=409, detail=f'Tag already exists: {exc}')`; `HTTPException(status_code=400, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/skills.py:rename_tag]` contains explicit failure outcomes: `HTTPException(status_code=404, detail=f'Tag not found: {tag}')`; `HTTPException(status_code=409, detail=f'Tag already exists: {exc}')`; `HTTPException(status_code=400, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/skills.py:delete_tag]` contains explicit failure outcomes: `HTTPException(status_code=404, detail=f'Tag not found: {tag}')`; `HTTPException(status_code=400, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/skills.py:hub_catalog]` contains explicit failure outcomes: `HTTPException(status_code=400, detail=f'Hub `{hub}` does not support browsing.')`; `HTTPException(status_code=400, detail=str(exc))`; `HTTPException(status_code=502, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/skills.py:hub_detail]` contains explicit failure outcomes: `HTTPException(status_code=400, detail=f'Hub `{hub}` does not support browsing.')`; `HTTPException(status_code=400, detail=str(exc))`; `HTTPException(status_code=502, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/skills.py:get_skill]` contains explicit failure outcomes: `HTTPException(status_code=404, detail=f'Skill not found: {name}')`; `HTTPException(status_code=403, detail='Skill is not assigned to you')`; `HTTPException(status_code=400, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/skills.py:create_skill]` contains explicit failure outcomes: `HTTPException(status_code=409, detail=f'Skill already exists: {payload.name}')`; `HTTPException(status_code=400, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/skills.py:install_skill]` contains explicit failure outcomes: `HTTPException(status_code=409, detail=f'Skill already exists: {exc}')`; `HTTPException(status_code=400, detail=str(exc))`; `HTTPException(status_code=502, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/skills.py:update_skill]` contains explicit failure outcomes: `HTTPException(status_code=404, detail=f'Skill not found: {name}')`; `HTTPException(status_code=403, detail=str(exc))`; `HTTPException(status_code=409, detail=str(exc))`; `HTTPException(status_code=400, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/skills.py:delete_skill]` contains explicit failure outcomes: `HTTPException(status_code=404, detail=f'Skill not found: {name}')`; `HTTPException(status_code=403, detail=str(exc))`; `HTTPException(status_code=400, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- `[deeptutor/api/routers/skills.py:hub_catalog]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(provider.catalog, query=q, limit=limit)`.
- `[deeptutor/api/routers/skills.py:hub_detail]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(provider.detail, slug)`.
- `[deeptutor/api/routers/skills.py:install_skill]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(install_from_hub, payload.ref, service=service, rename_to=payload.name, force=payload.force, allow_unverified=payload.allow_unverified)`.
- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
