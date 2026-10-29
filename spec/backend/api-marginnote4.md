# API: marginnote4

## Overview

HTTP bridge for MarginNote 4 Add-on devices.

Transport boundary: 6 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

### Device/session split

The module docstring's older claim that main mounts `_auth` is stale: the actual application mount is ungated, while pair/devices/status and revoke declare the session `_auth` list individually. Sync/heartbeat call `[deeptutor/api/routers/marginnote4.py:_auth_device]`, requiring `Authorization: MarginNote <device_id>:<token>`. `X-MN4-KB` selects a database, not a credential.

Unauthenticated device requests use `MarginNoteStore.open_existing` and cannot create a database from an arbitrary library header. Pairing refuses with501 if session and device paths resolve differently, rather than issuing an unusable token. Sync limits objects and tombstones to2000 entries each and attributes ingested records to the authenticated device; heartbeat touches last-seen through the same auth helper.

## Key files

- `deeptutor/api/routers/marginnote4.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| POST | `/api/marginnote4/pair` | `[deeptutor/api/routers/marginnote4.py:pair_device]` | handler: `require_auth` |
| GET | `/api/marginnote4/devices` | `[deeptutor/api/routers/marginnote4.py:list_devices]` | handler: `require_auth` |
| DELETE | `/api/marginnote4/devices/{device_id}` | `[deeptutor/api/routers/marginnote4.py:revoke_device]` | handler: `require_auth` |
| GET | `/api/marginnote4/status` | `[deeptutor/api/routers/marginnote4.py:status]` | handler: `require_auth` |
| POST | `/api/marginnote4/sync` | `[deeptutor/api/routers/marginnote4.py:sync_objects]` | local policy/scope calls: `_auth_device` |
| POST | `/api/marginnote4/heartbeat` | `[deeptutor/api/routers/marginnote4.py:heartbeat]` | local policy/scope calls: `_auth_device` |

### Handler contracts

- `[deeptutor/api/routers/marginnote4.py:pair_device]`: `async pair_device(body: PairRequest, request: Request) -> PairResponse`. Pair a new MN4 device. Requires a DeepTutor session. Imported DeepTutor calls: `resolve_db_path`.
- `[deeptutor/api/routers/marginnote4.py:list_devices]`: `async list_devices(request: Request) -> list[DeviceInfo]`. List all paired devices.
- `[deeptutor/api/routers/marginnote4.py:revoke_device]`: `async revoke_device(device_id: str, request: Request) -> dict[str, str]`. Revoke a paired device.
- `[deeptutor/api/routers/marginnote4.py:status]`: `async status(request: Request) -> dict[str, Any]`. Health check and summary stats.
- `[deeptutor/api/routers/marginnote4.py:sync_objects]`: `async sync_objects(body: SyncRequest, request: Request, authorization: str \| None=Header(None)) -> SyncResponse`. Receive an incremental sync batch from a paired MN4 device. Imported DeepTutor calls: `MarginNoteObject`, `SyncBatch`.
- `[deeptutor/api/routers/marginnote4.py:heartbeat]`: `async heartbeat(request: Request, authorization: str \| None=Header(None)) -> dict[str, Any]`. Lightweight liveness check. Updates last_seen for the device.

### Local schema / class surface

- `[deeptutor/api/routers/marginnote4.py:PairRequest]` extends `BaseModel`. Declared fields/default expressions: `device_name: str = Field('', max_length=128)`; `device_kind: str = Field('macos', max_length=32)`.
- `[deeptutor/api/routers/marginnote4.py:PairResponse]` extends `BaseModel`. Declared fields/default expressions: `device_id: str`; `token: str`; `device_name: str`; `device_kind: str`.
- `[deeptutor/api/routers/marginnote4.py:SyncObjectIn]` extends `BaseModel`. Declared fields/default expressions: `object_id: str`; `object_type: str`; `title: str = ''`; `content: str = ''`; `excerpt: str \| None = None`; `document_id: str \| None = None`; `document_title: str \| None = None`; `page: int \| None = None`; `tags: list[str] = Field(default_factory=list)`; `links: list[str] = Field(default_factory=list)`; `color: str \| None = None`; `created_at: str = ''`; `updated_at: str = ''`; `raw: dict[str, Any] = Field(default_factory=dict)`.
- `[deeptutor/api/routers/marginnote4.py:SyncRequest]` extends `BaseModel`. Declared fields/default expressions: `cursor: str = Field('', max_length=256)`; `objects: list[SyncObjectIn] = Field(default_factory=list, max_length=MAX_SYNC_BATCH)`; `deleted_ids: list[str] = Field(default_factory=list, max_length=MAX_SYNC_BATCH)`.
- `[deeptutor/api/routers/marginnote4.py:SyncResponse]` extends `BaseModel`. Declared fields/default expressions: `stored: int`; `updated: int`; `deleted: int`; `new_cursor: str`.
- `[deeptutor/api/routers/marginnote4.py:DeviceInfo]` extends `BaseModel`. Declared fields/default expressions: `device_id: str`; `device_name: str`; `device_kind: str`; `paired_at: str`; `last_seen: str`; `active: bool`.

## Depends on / used by

- Direct DeepTutor imports: `deeptutor.api.routers.auth`, `deeptutor.capabilities.marginnote4.models`, `deeptutor.capabilities.marginnote4.store`, `deeptutor.services.path_service`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api/marginnote4`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/marginnote4.py:_auth_device]` contains explicit failure outcomes: `HTTPException(401, 'Missing or malformed Authorization header.')`; `HTTPException(401, 'Invalid Authorization format.')`; `HTTPException(403, 'Invalid device credentials.')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/marginnote4.py:pair_device]` contains explicit failure outcomes: `HTTPException(501, 'MN4 device sync is not available for this account yet: pairing and sync would resolve different workspaces.')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/marginnote4.py:revoke_device]` contains explicit failure outcomes: `HTTPException(404, f'Device {device_id} not found.')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
