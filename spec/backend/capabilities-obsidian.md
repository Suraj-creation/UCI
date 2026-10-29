# Obsidian vault extension

## Overview

A KnowledgeCapability navigates and authors live Markdown through nine vault tools rather than flattening the vault into a vector index.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/capabilities/obsidian/__init__.py](../../deeptutor/capabilities/obsidian/__init__.py) | Obsidian loop capability — agentic retrieval & authoring over a connected vault. |
| [deeptutor/capabilities/obsidian/binding.py](../../deeptutor/capabilities/obsidian/binding.py) | Resolve which connected Obsidian vault (if any) the current turn targets. |
| [deeptutor/capabilities/obsidian/capability.py](../../deeptutor/capabilities/obsidian/capability.py) | Obsidian loop capability — agentic retrieval & authoring over a live vault. |
| [deeptutor/capabilities/obsidian/prompts/en/system.md](../../deeptutor/capabilities/obsidian/prompts/en/system.md) | Localized prompt or instruction resource. |
| [deeptutor/capabilities/obsidian/prompts/zh/system.md](../../deeptutor/capabilities/obsidian/prompts/zh/system.md) | Localized prompt or instruction resource. |
| [deeptutor/capabilities/obsidian/tools.py](../../deeptutor/capabilities/obsidian/tools.py) | Obsidian tools — the seam between the chat loop and a connected vault. |
| [deeptutor/capabilities/obsidian/vault.py](../../deeptutor/capabilities/obsidian/vault.py) | Pure filesystem operations over a connected Obsidian vault. |

## Interface

- `vault_for_turn(context: UnifiedContext) -> dict[str, str] | None` [deeptutor/capabilities/obsidian/binding.py:vault_for_turn] — Return ``{"name", "path"}`` of the selected Obsidian vault, or ``None``.
- `obsidian_vault_refs(context: UnifiedContext) -> set[str]` [deeptutor/capabilities/obsidian/binding.py:obsidian_vault_refs] — Return every selected KB ref that resolves to a connected Obsidian vault. The capability only *operates* on the first vault (see :func:`vault_for_turn`), but all vault refs are reported here so the chat pipeline can exclude them from the ``rag`` surface — ``rag`` has no index for a live vault (is...
- `class ObsidianCapability(KnowledgeCapability)` [deeptutor/capabilities/obsidian/capability.py:ObsidianCapability] — Turn-scoped integration for a connected Obsidian vault.
- `is_active(self, context: UnifiedContext) -> bool` [deeptutor/capabilities/obsidian/capability.py:ObsidianCapability.is_active].
- `owned_kbs(self, context: UnifiedContext) -> set[str]` [deeptutor/capabilities/obsidian/capability.py:ObsidianCapability.owned_kbs].
- `augment_kwargs(self, tool_name: str, kwargs: dict[str, Any], context: UnifiedContext) -> dict[str, Any]` [deeptutor/capabilities/obsidian/capability.py:ObsidianCapability.augment_kwargs].
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/obsidian/tools.py:_ObsidianTool.execute].
- `class ObsidianSearchTool(_ObsidianTool)` [deeptutor/capabilities/obsidian/tools.py:ObsidianSearchTool] — Full-text search across the vault's notes.
- `class ObsidianReadTool(_ObsidianTool)` [deeptutor/capabilities/obsidian/tools.py:ObsidianReadTool] — Read a note's frontmatter and body.
- `class ObsidianListTool(_ObsidianTool)` [deeptutor/capabilities/obsidian/tools.py:ObsidianListTool] — List notes in the vault or a folder.
- `class ObsidianBacklinksTool(_ObsidianTool)` [deeptutor/capabilities/obsidian/tools.py:ObsidianBacklinksTool] — Find notes that link to a given note.
- `class ObsidianLinksTool(_ObsidianTool)` [deeptutor/capabilities/obsidian/tools.py:ObsidianLinksTool] — List the outgoing wikilinks of a note.
- `class ObsidianTagsTool(_ObsidianTool)` [deeptutor/capabilities/obsidian/tools.py:ObsidianTagsTool] — List the vault's tags by frequency.
- `class ObsidianCreateNoteTool(_ObsidianTool)` [deeptutor/capabilities/obsidian/tools.py:ObsidianCreateNoteTool] — Create a new note (never overwrites).
- `class ObsidianAppendTool(_ObsidianTool)` [deeptutor/capabilities/obsidian/tools.py:ObsidianAppendTool] — Append to an existing note.
- `class ObsidianSetPropertyTool(_ObsidianTool)` [deeptutor/capabilities/obsidian/tools.py:ObsidianSetPropertyTool] — Set a frontmatter property on an existing note.
- `class VaultError(Exception)` [deeptutor/capabilities/obsidian/vault.py:VaultError] — A vault operation could not be completed (missing note, bad path, …).
- `resolve_note(root: Path, ref: str) -> Path | None` [deeptutor/capabilities/obsidian/vault.py:resolve_note] — Resolve a note reference to a file path the way Obsidian links do. ``ref`` may be a vault-relative path (``folder/Note.md``) or a bare note name (``Note``) matched by basename anywhere in the vault. Returns ``None`` when nothing matches.
- `split_frontmatter(text: str) -> tuple[dict[str, Any], str]` [deeptutor/capabilities/obsidian/vault.py:split_frontmatter] — Split a note into (frontmatter dict, body). Tolerates malformed YAML.
- `read_note(root: Path, ref: str) -> dict[str, Any]` [deeptutor/capabilities/obsidian/vault.py:read_note] — Return ``{path, frontmatter, body}`` for a note, or raise ``VaultError``.
- `search_notes(root: Path, query: str, limit: int=20) -> list[dict[str, str]]` [deeptutor/capabilities/obsidian/vault.py:search_notes] — Case-insensitive substring search over note titles and bodies.
- `list_notes(root: Path, folder: str='', limit: int=200) -> list[str]` [deeptutor/capabilities/obsidian/vault.py:list_notes] — List note paths (vault-relative), optionally under ``folder``.
- `outgoing_links(root: Path, ref: str) -> list[str]` [deeptutor/capabilities/obsidian/vault.py:outgoing_links] — The wikilink targets a note points to, in order, de-duplicated.
- `backlinks(root: Path, ref: str, limit: int=50) -> list[dict[str, str]]` [deeptutor/capabilities/obsidian/vault.py:backlinks] — Notes whose wikilinks resolve to the same destination as ``ref``.
- `collect_tags(root: Path, limit: int=200) -> list[dict[str, Any]]` [deeptutor/capabilities/obsidian/vault.py:collect_tags] — All tags across the vault (inline ``#tag`` + frontmatter ``tags``), by count.
- `create_note(root: Path, rel_path: str, content: str, frontmatter: dict[str, Any] | None=None) -> str` [deeptutor/capabilities/obsidian/vault.py:create_note] — Create a new ``.md`` note. Refuses to overwrite an existing file.
- `append_note(root: Path, ref: str, content: str) -> str` [deeptutor/capabilities/obsidian/vault.py:append_note] — Append text to the end of an existing note.
- `set_property(root: Path, ref: str, key: str, value: Any) -> str` [deeptutor/capabilities/obsidian/vault.py:set_property] — Set a single frontmatter property on an existing note.

### Loop-extension binding

Registry name `obsidian`; [deeptutor/capabilities/obsidian/capability.py:ObsidianCapability]. Activation is implemented by [deeptutor/capabilities/obsidian/capability.py:ObsidianCapability.is_active]. Return expressions in that implementation: `vault_for_turn(context) is not None`.

Owned tool surface: `obsidian_search`, `obsidian_read`, `obsidian_list`, `obsidian_backlinks`, `obsidian_links`, `obsidian_tags`, `obsidian_create_note`, `obsidian_append`, `obsidian_set_property`. The loop extension has no independent stage/result lifecycle; it participates in its host’s stream and final result unless its hooks explicitly publish a structured output.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.capabilities.protocol`: `deeptutor.capabilities.protocol`. Import evidence: [deeptutor/capabilities/obsidian/capability.py](../../deeptutor/capabilities/obsidian/capability.py).
- `deeptutor.core.context`: `deeptutor.core.context`. Import evidence: [deeptutor/capabilities/obsidian/binding.py](../../deeptutor/capabilities/obsidian/binding.py).
- `deeptutor.core.tool_protocol`: `deeptutor.core.tool_protocol`. Import evidence: [deeptutor/capabilities/obsidian/tools.py](../../deeptutor/capabilities/obsidian/tools.py).
- `deeptutor.knowledge.kb_types`: `deeptutor.knowledge.kb_types`. Import evidence: [deeptutor/capabilities/obsidian/binding.py](../../deeptutor/capabilities/obsidian/binding.py).
- `deeptutor.multi_user.knowledge_access`: `deeptutor.multi_user.knowledge_access`. Import evidence: [deeptutor/capabilities/obsidian/binding.py](../../deeptutor/capabilities/obsidian/binding.py).
- `deeptutor.services.prompt`: `deeptutor.services.prompt.lookup`. Import evidence: [deeptutor/capabilities/obsidian/capability.py](../../deeptutor/capabilities/obsidian/capability.py).

Consumers enter through the exported definitions/resource loaders described above; API/CLI/service consumers are cross-boundary owners in the area indexes.

## Invariants

- A selected authorized vault binding is required. _vault_path is overwritten server-side, and owned vault KB refs are excluded from rag while permitted co-selected ordinary KBs can coexist.

## Side Effects

- Lists/searches/reads connected vault files and creates/appends notes or changes frontmatter through its authoring tools.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/capabilities/obsidian`. These commands are documented, not executed here.
