# services/videogen

## Overview

Text-to-video generation resolves an active catalog profile and submits/polls/materializes provider output. Probe success is separate from a completed playable result.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/videogen/__init__.py` | Video-generation service — text-to-video via the active model catalog. |
| `deeptutor/services/videogen/base.py` | Base abstraction for video-generation adapters. |
| `deeptutor/services/videogen/config.py` | Resolved runtime configuration for video-generation providers. |
| `deeptutor/services/videogen/adapters/__init__.py` | Video-generation adapter registry. |
| `deeptutor/services/videogen/adapters/async_task.py` | Async task-based video-generation adapter. |
| `deeptutor/services/videogen/adapters/dashscope.py` | Aliyun DashScope native text-to-video adapter. |

## Interface

`generate_video` and `probe_video` are the facade. Adapter registry chooses a supported stateless implementation; failed tasks/malformed output raise GenerationProviderError. Callers publish returned media.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `async generate_video(prompt: str, *, catalog: dict[str, Any] | None=None, aspect_ratio: str | None=None, duration: str | None=None, resolution: str | None=None, progress: ProgressFn | None=None) -> tuple[bytes, str]` — [deeptutor/services/videogen/__init__.py:generate_video]. Generate one video for ``prompt`` using the active videogen selection.
- `async probe_video(prompt: str, *, catalog: dict[str, Any] | None=None) -> str` — [deeptutor/services/videogen/__init__.py:probe_video]. Submit a video task and return its id without waiting for the render.
- `BaseVideogenAdapter` (ABC) — [deeptutor/services/videogen/base.py:BaseVideogenAdapter]. Abstract text-to-video adapter (task lifecycle: submit → poll → download).
- `VideogenConfig` — [deeptutor/services/videogen/config.py:VideogenConfig]. Resolved text-to-video configuration for one generation call.
- `get_videogen_adapter(name: str) -> BaseVideogenAdapter` — [deeptutor/services/videogen/adapters/__init__.py:get_videogen_adapter].
- `AsyncTaskVideogenAdapter` (BaseVideogenAdapter) — [deeptutor/services/videogen/adapters/async_task.py:AsyncTaskVideogenAdapter]. Submit a generation task, poll to completion, download the video bytes.
- `DashScopeVideogenAdapter` (BaseVideogenAdapter) — [deeptutor/services/videogen/adapters/dashscope.py:DashScopeVideogenAdapter]. Run a DashScope video-generation task and download the rendered file.


### Data shapes

- [deeptutor/services/videogen/config.py:VideogenConfig]: `model: str`; `provider_name: str = 'volcengine'`; `adapter: str = 'async_task'`; `auth_style: str = AUTH_BEARER`; `api_key: str = ''`; `base_url: str = ''`; `api_version: str | None = None`; `extra_headers: dict[str, str] = field(default_factory=dict)`; `aspect_ratio: str = ''`; `duration: str = ''`; `resolution: str = ''`; `request_timeout: int = 60`; `poll_interval: float = 5.0`; `poll_timeout: int = 600`.

### Additional caller-facing methods

- `async BaseVideogenAdapter.generate(self, prompt: str, config: VideogenConfig, *, progress: ProgressFn | None=None) -> tuple[bytes, str]` — [deeptutor/services/videogen/base.py:BaseVideogenAdapter.generate].
- `async AsyncTaskVideogenAdapter.generate(self, prompt: str, config: VideogenConfig, *, progress: ProgressFn | None=None) -> tuple[bytes, str]` — [deeptutor/services/videogen/adapters/async_task.py:AsyncTaskVideogenAdapter.generate].
- `async DashScopeVideogenAdapter.generate(self, prompt: str, config: VideogenConfig, *, progress: ProgressFn | None=None) -> tuple[bytes, str]` — [deeptutor/services/videogen/adapters/dashscope.py:DashScopeVideogenAdapter.generate].

## Depends on / used by

- Direct internal import boundaries: `deeptutor.services.config.provider_runtime`, `deeptutor.services.generation_http`.
- Observed consumers (static absolute imports): `deeptutor/tools/media_gen_tool.py`, `deeptutor/services/config/provider_runtime.py`, `deeptutor/services/config/test_runner.py`, `deeptutor/services/settings/service_preview.py`.

## Invariants

- Adapter choice follows resolved runtime configuration; unknown names fail [deeptutor/services/videogen/adapters/__init__.py:get_videogen_adapter].
- Successful submission must be followed through polling/materialization before returning generated output.



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if not prompt` | `GenerationProviderError` — Cannot generate a video from an empty prompt. | [deeptutor/services/videogen/__init__.py:generate_video] |
| `if adapter is None` | `GenerationProviderError` | [deeptutor/services/videogen/adapters/__init__.py:get_videogen_adapter] |
| `if not config.base_url` | `GenerationProviderError` — No endpoint URL configured for video generation. | [deeptutor/services/videogen/adapters/async_task.py:AsyncTaskVideogenAdapter.submit_task] |
| `except httpx.HTTPError` | `GenerationProviderError` | [deeptutor/services/videogen/adapters/async_task.py:AsyncTaskVideogenAdapter.submit_task] |
| `if not config.base_url` | `GenerationProviderError` — No endpoint URL configured for video generation. | [deeptutor/services/videogen/adapters/dashscope.py:DashScopeVideogenAdapter.submit_task] |
| `except httpx.HTTPError` | `GenerationProviderError` | [deeptutor/services/videogen/adapters/dashscope.py:DashScopeVideogenAdapter.submit_task] |

## Side Effects

HTTP task submission/polling and video downloads; adapter cache state. Caller/tool layers persist and publish returned output.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- No package-specific test directory was established at `tests/services/videogen`; use the repository test index to select integration coverage. No application tests were run.
