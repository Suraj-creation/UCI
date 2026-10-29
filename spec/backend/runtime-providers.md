# Scoped external tool providers

## Overview

ProviderToolView resolves one turn’s MCP/CLI surface over the base registry. ToolScope carries identity and policy; Allowlist distinguishes unrestricted access from an empty deny set. Text sanitization bounds third-party descriptions before prompt/schema disclosure.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/runtime/providers/__init__.py](../../deeptutor/runtime/providers/__init__.py) | External tool providers: the tools a deployment or a user plugs in. |
| [deeptutor/runtime/providers/allowlist.py](../../deeptutor/runtime/providers/allowlist.py) | An allowlist of tool names with an explicit *unrestricted* state. |
| [deeptutor/runtime/providers/authorize.py](../../deeptutor/runtime/providers/authorize.py) | Per-kind authorisation for external-provider tools. |
| [deeptutor/runtime/providers/scope.py](../../deeptutor/runtime/providers/scope.py) | What a turn needs to know to decide which provider tools it may use. |
| [deeptutor/runtime/providers/text.py](../../deeptutor/runtime/providers/text.py) | Sanitisation for text that arrives from an external tool provider. |
| [deeptutor/runtime/providers/view.py](../../deeptutor/runtime/providers/view.py) | Assemble one turn's external-provider tool surface. |

## Interface

- `class Allowlist()` [deeptutor/runtime/providers/allowlist.py:Allowlist] — Allowed tool names, or unrestricted when :attr:`names` is ``None``.
- `authorize_mcp_tools(*, scope: ToolScope, user_grant: Allowlist, owned_names: Iterable[str]=()) -> Allowlist` [deeptutor/runtime/providers/authorize.py:authorize_mcp_tools] — Which MCP tool names *scope* may see and call. ``user_grant`` is the caller's ``grant.mcp_tools`` as an :class:`Allowlist` (unrestricted for administrators, and — by design — *empty* for a non-admin whose grant omits the field, so deployment servers fail closed). ``owned_names`` are tools from se...
- `class ToolScope()` [deeptutor/runtime/providers/scope.py:ToolScope] — Identity + per-turn policy inputs for external-provider tools.
- `sanitize_provider_text(text: str, *, max_chars: int | None=None) -> str` [deeptutor/runtime/providers/text.py:sanitize_provider_text] — Flatten *text* to a single bounded line safe to embed in a prompt. Collapses every whitespace run (newlines included) to one space and drops Unicode control/format characters — the latter covers zero-width joiners and BiDi overrides, which can hide or visually reorder content that a reviewer read...
- `sanitize_provider_document(text: str, *, max_chars: int=DOCUMENT_MAX_CHARS) -> str` [deeptutor/runtime/providers/text.py:sanitize_provider_document] — Bound a multi-line third-party document without flattening it. The counterpart to :func:`sanitize_provider_text` for content whose *shape* carries meaning — a CLI app's usage guide is a command reference, and collapsing it to one line would destroy the thing that makes it useful. So newlines and ...
- `class ProviderToolView()` [deeptutor/runtime/providers/view.py:ProviderToolView] — One turn's resolved provider surface.
- `async build_tool_view(*, base_registry: ToolLookup, scope: ToolScope, language: str='en', refusal_message: str='', overlay_tools: Iterable[BaseTool]=(), preloaded_names: Iterable[str]=()) -> ProviderToolView` [deeptutor/runtime/providers/view.py:build_tool_view] — Resolve the provider tools *scope* may use this turn.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.core.tool_protocol`: `deeptutor.core.tool_protocol`. Import evidence: [deeptutor/runtime/providers/view.py](../../deeptutor/runtime/providers/view.py).
- `deeptutor.multi_user.tool_access`: `deeptutor.multi_user.tool_access`. Import evidence: [deeptutor/runtime/providers/view.py](../../deeptutor/runtime/providers/view.py).
- `deeptutor.runtime.registry`: `deeptutor.runtime.registry.deferred_tools`, `deeptutor.runtime.registry.scoped_registry`. Import evidence: [deeptutor/runtime/providers/view.py](../../deeptutor/runtime/providers/view.py).
- `deeptutor.services.cli_apps`: `deeptutor.services.cli_apps.provider`. Import evidence: [deeptutor/runtime/providers/view.py](../../deeptutor/runtime/providers/view.py).
- `deeptutor.services.mcp`: `deeptutor.services.mcp`, `deeptutor.services.mcp.manager`. Import evidence: [deeptutor/runtime/providers/view.py](../../deeptutor/runtime/providers/view.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/agents/loop/pipeline.py](../../deeptutor/agents/loop/pipeline.py), [deeptutor/agents/research/pipeline.py](../../deeptutor/agents/research/pipeline.py), [deeptutor/capabilities/mastery/pipeline.py](../../deeptutor/capabilities/mastery/pipeline.py), [deeptutor/runtime/registry/deferred_tools.py](../../deeptutor/runtime/registry/deferred_tools.py), [deeptutor/runtime/registry/scoped_registry.py](../../deeptutor/runtime/registry/scoped_registry.py).

## Invariants

- The implemented authorize_mcp_tools function combines per-tool grants, owner-provided names and caller whitelist; an exclusive capability returns an empty allowlist. CLI app-id authorization is delegated to services/cli_apps/provider rather than implemented as a second authorize function here. `Allowlist.names=None` is unrestricted and must not be replaced by an empty set.
- `build_tool_view` degrades unavailable/misconfigured providers to no external tools rather than failing the turn. User-owned overlay tools never mutate the process registry.

## Side Effects

- Starts or queries external providers through their services, constructs scoped overlays/loaders, and sanitizes provider text. Deferred schema loading changes only the caller’s live turn schema list/session disclosure state.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/runtime/providers`. These commands are documented, not executed here.
