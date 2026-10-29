# Containers, compose variants and runner boundary

## Overview

The main Dockerfile builds Next.js output and Python dependencies into a supervised API/frontend image. The runner Dockerfile ships a separate constrained execution service. Compose variants select source/released/development/rootless deployment and shared runtime/workspace/storage boundaries.

## Key files

- `Dockerfile`, `Dockerfile.runner`.
- `compose.yaml`.
- `compose.codex-oauth.yaml`.
- `docker-compose.yml`.
- `docker-compose.dev.yml`.
- `docker-compose.ghcr.yml`.

## Interface

### Docker stages and execution declarations

| File | Source declaration |
| --- | --- |
| `Dockerfile` | `FROM --platform=$BUILDPLATFORM node:22-slim AS frontend-builder` |
| `Dockerfile` | `FROM node:22-slim AS node-runtime` |
| `Dockerfile` | `FROM python:3.11-slim AS python-base` |
| `Dockerfile` | `FROM python:3.11-slim AS production` |
| `Dockerfile` | `EXPOSE 8001 3782` |
| `Dockerfile` | `HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \` |
| `Dockerfile` | `ENTRYPOINT ["/app/entrypoint.sh"]` |
| `Dockerfile` | `FROM production AS development` |
| `Dockerfile` | `EXPOSE 8001 3782` |
| `Dockerfile.runner` | `FROM python:3.11-slim` |
| `Dockerfile.runner` | `EXPOSE 8900` |
| `Dockerfile.runner` | `USER runner` |
| `Dockerfile.runner` | `CMD ["python", "/app/server.py"]` |

### Every compose service

| File / service | Image or build | Ports | Volumes / isolation / dependencies |
| --- | --- | --- | --- |
| `[compose.yaml:services]` / `redis` | `"docker.io/library/redis:7.4-alpine"` | `[]` | `{"volumes": ["./data/redis:/data:U"], "userns_mode": "keep-id", "networks": ["deeptutor"], "healthcheck": {"test": ["CMD", "redis-cli", "ping"], "interval": "5s", "timeout": "3s", "retries": "10"}}` |
| `[compose.yaml:services]` / `pocketbase` | `"ghcr.io/muchobien/pocketbase:latest"` | `["127.0.0.1:${HOST_PORT_POCKETBASE:-8090}:8090"]` | `{"volumes": ["./data/pocketbase:/pb_data:U", "./data/pocketbase/public:/pb_public:U", "./data/pocketbase/hooks:/pb_hooks:U"], "read_only": "true", "userns_mode": "keep-id", "networks": ["deeptutor"], "tmpfs": ["/tmp:size=64m,mode=1777", "/run:size=16m,mode=0755", "/var/run:size=8m,mode=0755"], "healthcheck": {"test": ["CMD", "wget", "--quiet", "--tries=1", "--spider", "http://localhost:8090/api/health"], "interval": "10s", "timeout": "5s", "retries": "3", "start_period": "10s"}}` |
| `[compose.yaml:services]` / `deeptutor` | `"ghcr.io/hkuds/deeptutor:latest"` | `["127.0.0.1:${HOST_PORT_BACKEND:-8001}:8001", "127.0.0.1:${HOST_PORT_FRONTEND:-3782}:3782"]` | `{"volumes": ["./data:/app/data:U", "${DEEPTUTOR_WORKSPACE_HOST:-./data/user/workspace}:/workspace:U"], "read_only": "true", "userns_mode": "keep-id", "networks": ["deeptutor"], "depends_on": {"redis": {"condition": "service_healthy"}, "pocketbase": {"condition": "service_healthy"}}, "tmpfs": ["/tmp:size=512m,mode=1777", "/run:size=32m,mode=0755", "/var/run:size=8m,mode=0755", "/var/log:size=64m,mode=0755", "/root:size=16m,mode=0700", "/home:size=16m,mode=0755"], "healthcheck": {"test": ["CMD", "curl", "-fsS", "http://localhost:8001/health/ready"], "interval": "30s", "timeout": "10s", "retries": "3", "start_period": "60s"}}` |
| `[compose.codex-oauth.yaml:services]` / `deeptutor` | `"overlay only"` | `["127.0.0.1:1455:${DEEPTUTOR_DOCKER_FRONTEND_PORT:-3782}", "127.0.0.1:1457:${DEEPTUTOR_DOCKER_FRONTEND_PORT:-3782}"]` | `{}` |
| `[docker-compose.yml:services]` / `redis` | `"redis:7.4-alpine"` | `[]` | `{"volumes": ["./data/redis:/data"], "networks": ["deeptutor-network"], "healthcheck": {"test": ["CMD", "redis-cli", "ping"], "interval": "5s", "timeout": "3s", "retries": "10"}}` |
| `[docker-compose.yml:services]` / `pocketbase` | `"ghcr.io/muchobien/pocketbase:latest"` | `["${DEEPTUTOR_DOCKER_POCKETBASE_PORT:-8090}:8090"]` | `{"volumes": ["./data/pocketbase:/pb_data", "./data/pocketbase/public:/pb_public", "./data/pocketbase/hooks:/pb_hooks"], "networks": ["deeptutor-network"], "healthcheck": {"test": ["CMD", "wget", "--quiet", "--tries=1", "--spider", "http://localhost:8090/api/health"], "interval": "10s", "timeout": "5s", "retries": "3", "start_period": "10s"}}` |
| `[docker-compose.yml:services]` / `deeptutor` | `{"context": ".", "dockerfile": "Dockerfile", "target": "production"}` | `["${DEEPTUTOR_DOCKER_BACKEND_PORT:-8001}:${DEEPTUTOR_DOCKER_BACKEND_PORT:-8001}", "${DEEPTUTOR_DOCKER_FRONTEND_PORT:-3782}:${DEEPTUTOR_DOCKER_FRONTEND_PORT:-3782}"]` | `{"volumes": ["./data:/app/data", "${DEEPTUTOR_WORKSPACE_HOST:-./data/user/workspace}:/workspace"], "networks": ["deeptutor-network"], "depends_on": {"redis": {"condition": "service_healthy"}, "pocketbase": {"condition": "service_healthy"}, "sandbox-runner": {"condition": "service_healthy"}}, "healthcheck": {"test": ["CMD", "curl", "-f", "http://localhost:${DEEPTUTOR_DOCKER_BACKEND_PORT:-8001}/health/ready"], "interval": "30s", "timeout": "10s", "retries": "3", "start_period": "60s"}}` |
| `[docker-compose.yml:services]` / `sandbox-runner` | `{"context": ".", "dockerfile": "Dockerfile.runner"}` | `[]` | `{"volumes": ["${DEEPTUTOR_WORKSPACE_HOST:-./data/user/workspace}:/workspace:ro", "${DEEPTUTOR_WORKSPACE_HOST:-./data/user/workspace}/outputs:/workspace/outputs", "./data/cli-apps:/app/data/cli-apps:ro"], "read_only": "true", "cap_drop": ["ALL"], "security_opt": ["no-new-privileges:true"], "networks": ["deeptutor-network"], "tmpfs": ["/tmp", "/home/runner"], "mem_limit": "1g", "pids_limit": "256", "healthcheck": {"test": ["CMD", "python", "-c", "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8900/health',timeout=3).status==200 else 1)"], "interval": "10s", "timeout": "5s", "retries": "3", "start_period": "5s"}}` |
| `[docker-compose.dev.yml:services]` / `pocketbase` | `"overlay only"` | `[]` | `{"volumes": ["./data/pocketbase:/pb/pb_data"]}` |
| `[docker-compose.dev.yml:services]` / `deeptutor` | `{"target": "development"}` | `[]` | `{"volumes": ["./deeptutor:/app/deeptutor:ro", "./deeptutor_cli:/app/deeptutor_cli:ro", "./scripts:/app/scripts:ro", "./web/app:/app/web/app:ro", "./web/components:/app/web/components:ro", "./web/features:/app/web/features:ro", "./web/lib:/app/web/lib:ro", "./web/hooks:/app/web/hooks:ro", "./web/context:/app/web/context:ro", "./web/i18n:/app/web/i18n:ro", "./web/locales:/app/web/locales:ro", "./web/public:/app/web/public:ro", "./data/user:/app/data/user", "./data/memory:/app/data/memory", "./data/knowledge_bases:/app/data/knowledge_bases"], "networks": ["deeptutor-network"]}` |
| `[docker-compose.ghcr.yml:services]` / `redis` | `"redis:7.4-alpine"` | `[]` | `{"volumes": ["./data/redis:/data"], "networks": ["deeptutor-network"], "healthcheck": {"test": ["CMD", "redis-cli", "ping"], "interval": "5s", "timeout": "3s", "retries": "10"}}` |
| `[docker-compose.ghcr.yml:services]` / `deeptutor` | `"ghcr.io/hkuds/deeptutor:latest"` | `["${DEEPTUTOR_DOCKER_BACKEND_PORT:-8001}:${DEEPTUTOR_DOCKER_BACKEND_PORT:-8001}", "${DEEPTUTOR_DOCKER_FRONTEND_PORT:-3782}:${DEEPTUTOR_DOCKER_FRONTEND_PORT:-3782}"]` | `{"volumes": ["./data:/app/data", "${DEEPTUTOR_WORKSPACE_HOST:-./data/user/workspace}:/workspace"], "networks": ["deeptutor-network"], "depends_on": {"redis": {"condition": "service_healthy"}}, "healthcheck": {"test": ["CMD", "curl", "-f", "http://localhost:${DEEPTUTOR_DOCKER_BACKEND_PORT:-8001}/health/ready"], "interval": "30s", "timeout": "10s", "retries": "3", "start_period": "60s"}}` |

### Runtime start behavior

- `[Dockerfile:frontend-builder]` uses build-platform Node 22 to run npm ci/build; target-platform node-runtime supplies the final Node binary. Python dependencies build under Python 3.11. Standalone output, static and public assets are copied together.
- `[Dockerfile:entrypoint.sh]` sets JSON-driven environment policy, unsets stale deployment setting overrides, remaps non-root application UID/GID when possible, initializes/checks data-volume writability and ensures optional system/Python extras. Backend/frontend supervisor children run as deeptutor; the supervisor's own UID depends on deployment.
- `[Dockerfile:start-backend.sh]` runs Uvicorn with configured workers and WebSocket/keepalive limits; `[Dockerfile:start-frontend.sh]` starts standalone server.js with runtime host/port. API backend URLs are resolved at request time by the frontend proxy, not rewritten into built JavaScript.
- `[Dockerfile.runner:CMD]` runs only the copied sandbox server module, without the full deeptutor package; the runner uses uid1000 and exposes8900.
- `[compose.codex-oauth.yaml:ports]` is a temporary overlay mapping loopback1455/1457 to the configured frontend port for OAuth callback delivery. It does not create a second application.

## Depends on / used by

Docker/Podman/Compose, Python/Node system libraries, supervision, Redis coordination and optional PocketBase. The sandbox service and runtime settings own backend selection. Compose substitutions shown above are variable expressions, not observed secret values. See [settings/config](../backend/services/config.md), [sandbox](../backend/services/sandbox.md), [runtime coordination](../backend/runtime-coordination.md) and [API startup](../backend/api-main.md).

## Invariants

- Main and runner images have different code/dependency and filesystem responsibilities. The runner's data mounts must be interpreted from the actual selected compose service row above; do not assume it sees all deployment state.
- `[Dockerfile:DEEPTUTOR_IGNORE_PROCESS_ENV_OVERRIDES]` makes container runtime settings JSON-driven; edits to compose environment names do not necessarily override persisted runtime settings.
- `[Dockerfile:PUID]` rejects zero/non-numeric PUID/PGID in the root remap path and checks writability as the runtime account. Optional extra-install failure leaves the feature unavailable rather than unconditionally failing application boot.
- The source `[compose.yaml:services]` includes Redis, PocketBase and deeptutor. Its header's older “two services” wording is stale; the actual service table above wins. Redis does not share the read_only declaration applied to PocketBase/application.
- `[docker-compose.yml:services]` includes a separate runner with its declared network/filesystem/resource isolation. The rootless variant omits that sidecar; sandbox selection can fall back to other configured backends.

## Side Effects

Image builds install OS/Python/Node dependencies and generate frontend output. Runtime starts processes/listeners and creates/migrates persistent data, logs and cache. Compose binds persistent data and content workspaces; Redis/PocketBase can persist their own state. Optional extras can install dependencies at startup. No Docker/Compose command, image build or container startup was executed here.

## Verification

All five compose YAML files were parsed using a string-preserving loader; every service/image/build/port/mount/isolation/dependency/health declaration is listed above. Docker source stage/runtime declarations and embedded startup scripts were inspected statically. Recommended operator validation (not executed): `docker compose config` for the intended file set, followed by explicit deployment smoke checks. These commands are not part of the docs-only verification result.
