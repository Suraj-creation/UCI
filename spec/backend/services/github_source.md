# services/github_source

## Overview

GitHub KB synchronization downloads repository Markdown into KB raw trees through REST. The client, single-source reconciliation and periodic lifecycle are separate layers.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/github_source/__init__.py` | GitHub-source sync subsystem: pull Markdown from GitHub repos into KBs. |
| `deeptutor/services/github_source/client.py` | Minimal async GitHub REST API client used by the KB source-sync engine. |
| `deeptutor/services/github_source/sync.py` | Core sync logic: pull Markdown from a GitHub repo into a KB's raw/ dir. |
| `deeptutor/services/github_source/sync_service.py` | Background service that periodically syncs GitHub sources into KBs. |

## Interface

`GitHubClient` implements tree/diff/content REST operations; `GitHubAPIError` preserves status failures. `GitHubSourceSyncService` inherits shared source-sync lifecycle. A custom base directory requires an explicit owner.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `TreeEntry` — [deeptutor/services/github_source/client.py:TreeEntry]. One entry from a GitHub tree listing.
- `FileChange` — [deeptutor/services/github_source/client.py:FileChange]. One file changed between two commits.
- `GitHubAPIError` (Exception) — [deeptutor/services/github_source/client.py:GitHubAPIError]. Raised when the GitHub API returns a non-2xx response.
- `GitHubClient` — [deeptutor/services/github_source/client.py:GitHubClient]. Thin async wrapper around the handful of REST endpoints we need.
- `GitHubClient.__init__(self, *, timeout_s: float=DEFAULT_TIMEOUT_S, client_factory: Any=None) -> None` — [deeptutor/services/github_source/client.py:GitHubClient.__init__].
- `SyncResult` — [deeptutor/services/github_source/sync.py:SyncResult].
- `redact_sync_error(exc: Exception) -> str` — [deeptutor/services/github_source/sync.py:redact_sync_error]. Return a bounded sync error without credential-shaped values.
- `async sync_source(kb_name, source, *, base_dir=DEFAULT_BASE_DIR, client=None)` — [deeptutor/services/github_source/sync.py:sync_source].
- `GitHubSourceSyncService` (BaseSourceSyncService) — [deeptutor/services/github_source/sync_service.py:GitHubSourceSyncService]. Periodically syncs all GitHub sources.
- `GitHubSourceSyncService.__init__(self, *, base_dir=None, client=None, check_interval_s=3600, owner=None)` — [deeptutor/services/github_source/sync_service.py:GitHubSourceSyncService.__init__].
- `get_sync_service()` — [deeptutor/services/github_source/sync_service.py:get_sync_service].


### Data shapes

- [deeptutor/services/github_source/client.py:TreeEntry]: `path: str`; `sha: str`; `type: str`.
- [deeptutor/services/github_source/client.py:FileChange]: `path: str`; `status: str`; `sha: str`.
- [deeptutor/services/github_source/client.py:GitHubAPIError]: `status_code: int`; `message: str`.
- [deeptutor/services/github_source/sync.py:SyncResult]: `ok: bool`; `skipped: bool = False`; `files_added: int = 0`; `files_updated: int = 0`; `files_removed: int = 0`; `error: str = ''`.

## Depends on / used by

- Direct internal import boundaries: `deeptutor.knowledge.add_documents`, `deeptutor.knowledge.manager`, `deeptutor.multi_user.context`, `deeptutor.multi_user.paths`, `deeptutor.services.base_sync`, `deeptutor.services.rag.pipelines.lightrag.indexing_policy`, `deeptutor.services.rag.provider_binding`.
- Observed consumers (static absolute imports): `deeptutor_cli/kb.py`, `deeptutor/api/main.py`, `deeptutor/tools/research_tools.py`, `deeptutor/api/routers/knowledge.py`.

## Invariants

- Custom sync roots require an owner [deeptutor/services/github_source/sync_service.py:GitHubSourceSyncService].
- Reported sync errors are bounded and redact credential-shaped values [deeptutor/services/github_source/sync.py:redact_sync_error].
- Fetching uses HTTP rather than git/gh shell commands [deeptutor/services/github_source/client.py:GitHubClient].



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if resp.status_code >= 400` | `GitHubAPIError` | [deeptutor/services/github_source/client.py:GitHubClient._request_json] |
| `if resp.status_code >= 400` | `GitHubAPIError` | [deeptutor/services/github_source/client.py:GitHubClient._request_bytes] |
| `if owner is None and base_dir is not None; if Path(base_dir).resolve() != Path(default_base_dir()).resolve()` | `ValueError` — A custom GitHub sync base_dir requires an explicit owner. | [deeptutor/services/github_source/sync_service.py:GitHubSourceSyncService.__init__] |

## Side Effects

GitHub network calls; raw-file writes/removals, sync-status updates and downstream KB reindexing; periodic asyncio task creation/cancellation.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- No package-specific test directory was established at `tests/services/github_source`; use the repository test index to select integration coverage. No application tests were run.
