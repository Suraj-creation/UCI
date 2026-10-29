# Public environment-template name inventory

## Overview

Names-only inventory of the public template. No assigned values are reproduced. Runtime settings/process-environment behavior is defined by configuration code and the deployment entry point; this template alone does not make every variable an active override in every install mode.

## Key files

- `.env.example` — public template, names only.
- `deeptutor/services/config/runtime_settings.py` and runtime-setting submodules — actual configuration loading/export policy.
- `Dockerfile` — container override-reset/export behavior.

## Interface

4 distinct assignment names are present in the template:

- `[.env.example:HOST_PORT_BACKEND]`.
- `[.env.example:HOST_PORT_FRONTEND]`.
- `[.env.example:HOST_PORT_POCKETBASE]`.
- `[.env.example:TZ]`.

## Depends on / used by

Deployment/setup documentation and operator environment. [Configuration services](../backend/services/config.md) and [container startup](containers.md) define effective precedence; source `.env.example` is not a settings file used as proof of runtime state.

## Invariants

No local `.env` file was read. This document contains variable identifiers only. The container entry point explicitly ignores/unsets selected process overrides before re-exporting JSON runtime settings. Refer to runtime configuration source for local-source installation behavior.

## Side Effects

None for this names-only extraction. Applying an environment/configuration would change process/runtime behavior, but was not performed.

## Verification

Each listed name was extracted from an anchored assignment in the public template, deduplicated in source order; values were neither emitted nor copied. No local environment, credential store or runtime settings contents were inspected.
