# Responsibility v1 HTTP and SSE

Implementation contract, 2026-11-12. Owns `deeptutor/api/routers/responsibilities.py` and `deeptutor/api/contracts/responsibility_protocol.py`; [service](services/responsibility.md), [browser](../web/features-responsibilities.md), [evaluation](../../docs-for-user/responsibility-lifecycle-evaluation.md).

| Method | Path under `/api/responsibilities/v1` | Result |
| --- | --- | --- |
| GET | `/availability` | Current mode, scope/instance/epoch, read-only/expiry and reason; execution_supported is always false. |
| POST | `/commands` | Strict CommandEnvelope v1; applied 200 or canonical rejected 409, immutable original result. |
| GET | `/commands/{command_id}` | Authorized original disposition; actual absence is 404/not_applied. Every failed lookup, including auth/scope/source/storage failure, has unknown disposition. |
| GET | `/snapshot` | Complete bounded scoped cut and opaque cursor. |
| GET | `/responsibilities/{id}` | Current accepted scope/record and descending paginated history; history_limit default 50, range 1–100; positive history_before. |
| GET | `/events` | Required query cursor, optional Last-Event-ID; detached real SSE. |

Native bearer/cookie auth and workspace selector (`x-deeptutor-workspace` or `dt_workspace`) apply. Authority comes from current native sources/profile under G, never request-supplied account, grants or profile. Only this exact lifecycle prefix is exempt from the legacy activity acquisition; authentication and learning policy remain enforced. Availability does not grant access to reads/writes. Unknown workspace-source faults are sanitized 503, while known scope denials remain 403; legacy auth/404 contracts outside this router are unchanged.

Commands accept no extra fields, duplicate JSON keys, nonfinite JSON, oversized streaming body (>32768 bytes) or invalid IDs/versions. POST captures the validated command ID before owner dispatch so later unexpected failures remain unknown. `X-Responsibility-Duplicate: true|false` accompanies original command responses; the stored result is not modified. Transport errors have `{error:{code, message, outcome, command_id?}}`. 401/403/404/409/422 are typed cases; unavailable/owner/storage/capacity failures use 503. No diagnostic/token leakage. All responses use no-store; 401 adds WWW-Authenticate. Transport not_applied is only used where nonapplication is established; HTTP errors alone never justify automatic resend.

SSE emits `responsibility_changed` with `id` equal to the intact canonical cursor and ChangeEnvelope in data, `access_lost` with generic protocol data, and heartbeat comments. Both query/header cursors are independently validated in current scope; backward header or retained gaps require a snapshot. Replay is ordered, bounded and scoped. Limits: 2 streams/UID, 32 total, 250ms poll, 15s heartbeat, 300s lifetime, 50 events/262144 bytes per batch. Registry reserves before headers. No database transaction, G or activity lease survives into a network send. One receive consumer watches disconnect even on ASGI 2.4; send failure, disconnect, cancellation, timeout and shutdown release capacity. A previously authorized in-flight batch may finish disclosure; storage failure closes without inventing progress, and a backpressured peer may miss closure. HTTP operations remain usable independently of an open SSE socket.

Generated OpenAPI adds exactly six paths and 21 schemas to the previous 560 paths/356 schemas; generated frontend DTOs own wire shape. Turn-v2 artifacts stay byte-identical. There is no lifecycle websocket command route, SDK execution surface or provider dispatch. Final scope qualification is in [results](../egm/persistent-personal-agent/implementation/slice_01_results.md); final whole-slice review remains pending.


## November 12, 2026 correction to the initial Slice 1 evidence

For `GET /commands/{command_id}`, every scoped receipt miss returns 503 with `original_unresolved`, `outcome=unknown` and the requested command ID. Only a committed, correlated result resolves an uncertain original. An initial POST may separately receive a definitive pre-application rejection.

POST commands and GET original, snapshot and detail accept the optional `X-Responsibility-Context` header. Its only valid value is unpadded base64url of UTF-8 canonical compact JSON `[1,native_account_id,normalized_workspace_id,instance_id,store_epoch]`. The maximum is 2048 characters. Genuine omission retains the existing native-context semantics. An empty, repeated, noncanonical, oversized or mismatched supplied value denies the request. The owner compares against current native scope and the active store under G before mutation or private read. A denied original lookup remains unknown. The value is never returned in errors. Availability bootstraps qualification. SSE uses its current native checks and scope/epoch-bound cursor.
