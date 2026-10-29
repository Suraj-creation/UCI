# API: courses

## Overview

Study-course CRUD and session organization endpoints.

Transport boundary: 10 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

## Key files

- `deeptutor/api/routers/courses.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/api/courses` | `[deeptutor/api/routers/courses.py:list_courses]` | mount: `require_learning_surface` |
| POST | `/api/courses` | `[deeptutor/api/routers/courses.py:create_course]` | mount: `require_learning_surface` |
| GET | `/api/courses/resource-candidates` | `[deeptutor/api/routers/courses.py:list_resource_candidates]` | mount: `require_learning_surface` |
| PATCH | `/api/courses/{course_id}` | `[deeptutor/api/routers/courses.py:update_course]` | mount: `require_learning_surface` |
| PUT | `/api/courses/{course_id}/syllabus` | `[deeptutor/api/routers/courses.py:set_course_syllabus]` | mount: `require_learning_surface` |
| PATCH | `/api/courses/{course_id}/syllabus/{unit_id}` | `[deeptutor/api/routers/courses.py:update_syllabus_unit]` | mount: `require_learning_surface` |
| POST | `/api/courses/{course_id}/resources` | `[deeptutor/api/routers/courses.py:attach_course_resource]` | mount: `require_learning_surface` |
| DELETE | `/api/courses/{course_id}/resources/{resource_id}` | `[deeptutor/api/routers/courses.py:detach_course_resource]` | mount: `require_learning_surface` |
| GET | `/api/courses/{course_id}/state` | `[deeptutor/api/routers/courses.py:get_course_state]` | mount: `require_learning_surface` |
| DELETE | `/api/courses/{course_id}` | `[deeptutor/api/routers/courses.py:delete_course]` | mount: `require_learning_surface` |

### Handler contracts

- `[deeptutor/api/routers/courses.py:list_courses]`: `async list_courses() -> dict[str, object]`. Imported DeepTutor calls: `get_course_service`.
- `[deeptutor/api/routers/courses.py:create_course]`: `async create_course(payload: CreateCourseRequest) -> dict[str, object]`. Imported DeepTutor calls: `get_course_service`.
- `[deeptutor/api/routers/courses.py:list_resource_candidates]`: `async list_resource_candidates() -> dict[str, object]`. Imported DeepTutor calls: `build_course_resource_candidates`.
- `[deeptutor/api/routers/courses.py:update_course]`: `async update_course(course_id: str, payload: UpdateCourseRequest) -> dict[str, object]`. Imported DeepTutor calls: `get_course_service`.
- `[deeptutor/api/routers/courses.py:set_course_syllabus]`: `async set_course_syllabus(course_id: str, payload: SetSyllabusRequest) -> dict[str, object]`. Imported DeepTutor calls: `get_course_service`.
- `[deeptutor/api/routers/courses.py:update_syllabus_unit]`: `async update_syllabus_unit(course_id: str, unit_id: str, payload: UpdateSyllabusUnitRequest) -> dict[str, object]`. Imported DeepTutor calls: `get_course_service`.
- `[deeptutor/api/routers/courses.py:attach_course_resource]`: `async attach_course_resource(course_id: str, payload: AttachCourseResourceRequest) -> dict[str, object]`. Imported DeepTutor calls: `get_course_service`.
- `[deeptutor/api/routers/courses.py:detach_course_resource]`: `async detach_course_resource(course_id: str, resource_id: str) -> dict[str, object]`. Imported DeepTutor calls: `get_course_service`.
- `[deeptutor/api/routers/courses.py:get_course_state]`: `async get_course_state(course_id: str) -> dict[str, object]`. Imported DeepTutor calls: `build_course_state`.
- `[deeptutor/api/routers/courses.py:delete_course]`: `async delete_course(course_id: str) -> dict[str, object]`. Imported DeepTutor calls: `get_course_service`, `get_session_store`, `list_all_sessions_snapshot`.

### Local schema / class surface

- `[deeptutor/api/routers/courses.py:CreateCourseRequest]` extends `BaseModel`. Declared fields/default expressions: `name: str = Field(..., min_length=1, max_length=60)`; `description: str = Field(default='', max_length=300)`; `color: str = ''`; `instructions: str = Field(default='', max_length=4000)`; `default_capability: str = Field(default='', max_length=64)`; `default_persona: str = Field(default='', max_length=80)`.
- `[deeptutor/api/routers/courses.py:UpdateCourseRequest]` extends `BaseModel`. Declared fields/default expressions: `name: str \| None = Field(default=None, min_length=1, max_length=60)`; `description: str \| None = Field(default=None, max_length=300)`; `color: str \| None = None`; `instructions: str \| None = Field(default=None, max_length=4000)`; `default_capability: str \| None = None`; `default_persona: str \| None = None`; `status: str \| None = None`.
- `[deeptutor/api/routers/courses.py:SyllabusUnitRequest]` extends `BaseModel`. Declared fields/default expressions: `id: str \| None = None`; `title: str`; `topics: list[str] = Field(default_factory=list)`; `covered: bool = False`.
- `[deeptutor/api/routers/courses.py:SetSyllabusRequest]` extends `BaseModel`. Declared fields/default expressions: `units: list[SyllabusUnitRequest]`.
- `[deeptutor/api/routers/courses.py:UpdateSyllabusUnitRequest]` extends `BaseModel`. Declared fields/default expressions: `covered: bool`.
- `[deeptutor/api/routers/courses.py:AttachCourseResourceRequest]` extends `BaseModel`. Declared fields/default expressions: `kind: str`; `ref_id: str`; `label: str = ''`.

## Depends on / used by

- Direct DeepTutor imports: `deeptutor.services.courses`, `deeptutor.services.courses_state`, `deeptutor.services.session`, `deeptutor.services.session.organization`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api/courses`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/courses.py:create_course]` contains explicit failure outcomes: `HTTPException(status_code=400, detail=str(exc))`; `HTTPException(status_code=409, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/courses.py:update_course]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Course not found')`; `HTTPException(status_code=400, detail=str(exc))`; `HTTPException(status_code=409, detail=str(exc))`; `ValueError(f'Unknown course status {status!r}; expected active or archived.')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/courses.py:set_course_syllabus]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Course not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/courses.py:update_syllabus_unit]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Course not found')`; `HTTPException(status_code=404, detail='Syllabus unit not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/courses.py:attach_course_resource]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Course not found')`; `HTTPException(status_code=400, detail='Unknown resource kind')`; `HTTPException(status_code=400, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/courses.py:detach_course_resource]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Course not found')`; `HTTPException(status_code=404, detail='Course resource not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/courses.py:get_course_state]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Course not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/courses.py:delete_course]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Course not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
