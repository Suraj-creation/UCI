# CLI and infrastructure

## Overview

Package-level entry points, command tree, distribution/build boundaries, container deployment, workflow automation, root tooling, public variable identifiers and content layout.

## Subdirectories & Boundaries

- [CLI commands and callbacks](cli.md).
- [Distribution and packaged-web assets](packaging.md).
- [Docker/Compose and runner](containers.md).
- [Workflow triggers and job graphs](workflows.md).
- [Root scripts, requirements, hooks and layering](tooling.md).
- [Public environment variable names](environment.md).
- [Data/docs/examples/content layout](content-layout.md).
- [Backend test layout](../tests/backend-tests.md).

## Verification

All seven contracts have source inventories and source-derived declarations. Application build/install/deployment/test commands were not executed. The repository blueprint and verification report aggregate documentation checks separately from runtime test results.
