# services/skill

## Overview

Skills are on-demand capability packages with local CRUD, manifests/tags/imports and external hub lifecycle. Runtime selection/disclosure keeps the allowed subset separate from all installed skill content.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/skill/__init__.py` | Skill service: capability-skill packages loaded on demand via read_skill. |
| `deeptutor/services/skill/credentials.py` | Local store for skill-hub publish credentials ============================================== |
| `deeptutor/services/skill/hub.py` | Skill hub providers =================== |
| `deeptutor/services/skill/runtime.py` | One resolution order for skill manifests and on-demand reads. |
| `deeptutor/services/skill/service.py` | SkillService ============ |
| `deeptutor/services/skill/taxonomy.py` | Skill classification taxonomy ============================= |

## Interface

`SkillService` returns SkillInfo/SkillDetail/SkillInstallResult and typed CRUD/path/import/tag errors. Hub providers parse references, fetch/preflight/install/publish, returning explicit outcome records. Runtime consumers disclose selected content via read_skill.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `get_stored_token(hub: str) -> str | None` — [deeptutor/services/skill/credentials.py:get_stored_token]. The saved bearer token for ``hub``, or None.
- `get_stored_identity(hub: str) -> dict[str, Any] | None` — [deeptutor/services/skill/credentials.py:get_stored_identity]. The saved login/name snapshot for ``hub`` (for ``whoami``-style display).
- `store_token(hub: str, token: str, *, login: str | None=None, name: str | None=None) -> None` — [deeptutor/services/skill/credentials.py:store_token]. Persist (and overwrite) the token for ``hub`` with ``0600`` perms.
- `clear_token(hub: str) -> bool` — [deeptutor/services/skill/credentials.py:clear_token]. Remove the saved token for ``hub``; returns whether one was present.
- `HubError` (Exception) — [deeptutor/services/skill/hub.py:HubError]. A hub interaction failed (network, protocol, or configuration).
- `HubSkillRef` — [deeptutor/services/skill/hub.py:HubSkillRef]. One hub listing: enough to show a search row and stamp provenance.
- `HubVerdict` — [deeptutor/services/skill/hub.py:HubVerdict]. Hub security verdict, collapsed to a tri-state.
- `FetchedSkill` — [deeptutor/services/skill/hub.py:FetchedSkill]. A downloaded package on local disk, pending install.
- `HubInstallOutcome` — [deeptutor/services/skill/hub.py:HubInstallOutcome]. Everything the caller needs to report an install.
- `SkillHubProvider` (Protocol) — [deeptutor/services/skill/hub.py:SkillHubProvider].
- `SkillHubProvider.search(self, query: str, *, limit: int=10) -> list[HubSkillRef]` — [deeptutor/services/skill/hub.py:SkillHubProvider.search].
- `parse_hub_ref(ref: str) -> tuple[str, str, str | None]` — [deeptutor/services/skill/hub.py:parse_hub_ref]. Split ``<hub>:[<owner>/]<slug>[@version]`` into its parts; hub defaults.
- `split_owner_slug(slug: str) -> tuple[str, str]` — [deeptutor/services/skill/hub.py:split_owner_slug]. Split a publisher-scoped slug into ``(ownerHandle, slug)``.
- `ClawHubProvider` — [deeptutor/services/skill/hub.py:ClawHubProvider]. ClawHub registry over its public read-only HTTP API.
- `ClawHubProvider.__init__(self, name: str='clawhub', *, base_url: str=_CLAWHUB_BASE_URL, client: httpx.Client | None=None) -> None` — [deeptutor/services/skill/hub.py:ClawHubProvider.__init__].
- `ClawHubProvider.search(self, query: str, *, limit: int=10) -> list[HubSkillRef]` — [deeptutor/services/skill/hub.py:ClawHubProvider.search].
- `CommandProvider` — [deeptutor/services/skill/hub.py:CommandProvider]. Generic fetch-by-command provider for registries without a public API. `fetch` raises `HubError` for a non-zero exit, a command that cannot be started, or a timeout, and removes its temporary directory in every failure case.
- `CommandProvider.__init__(self, name: str, *, fetch_cmd: str) -> None` — [deeptutor/services/skill/hub.py:CommandProvider.__init__].
- `CommandProvider.search(self, query: str, *, limit: int=10) -> list[HubSkillRef]` — [deeptutor/services/skill/hub.py:CommandProvider.search].
- `default_hub() -> str` — [deeptutor/services/skill/hub.py:default_hub]. The hub used when a ref carries no ``<hub>:`` prefix.
- `get_hub_provider(name: str) -> SkillHubProvider` — [deeptutor/services/skill/hub.py:get_hub_provider]. Resolve a hub name to a provider.
- `install_from_hub(ref: str, *, service: SkillService, rename_to: str | None=None, force: bool=False, allow_unverified: bool=False, provider: SkillHubProvider | None=None) -> HubInstallOutcome` — [deeptutor/services/skill/hub.py:install_from_hub]. One-shot pipeline: verify → fetch → install → record provenance.
- `PublishOutcome` — [deeptutor/services/skill/hub.py:PublishOutcome].
- `SkillPreflight` — [deeptutor/services/skill/hub.py:SkillPreflight]. Result of the local pre-publish format check.
- `preflight_skill_dir(directory: str | Path) -> SkillPreflight` — [deeptutor/services/skill/hub.py:preflight_skill_dir]. Check a skill directory against the hub's structural constraints.
- `read_skill_metadata(directory: str | Path) -> dict[str, Any]` — [deeptutor/services/skill/hub.py:read_skill_metadata]. Public reader for a skill dir's SKILL.md frontmatter (``{}`` if absent).
- `resolve_publish_identity(directory: str | Path, *, slug: str | None=None, version: str | None=None) -> tuple[str, str]` — [deeptutor/services/skill/hub.py:resolve_publish_identity]. Resolve the (slug, version) a publish would use; version may be ``""``.
- `publish_to_hub(directory: str | Path, *, token: str, version: str | None=None, slug: str | None=None, track: str | None=None, hub: str | None=None, overrides: dict[str, str] | None=None, provider: SkillHubProvider | None=None) -> PublishOutcome` — [deeptutor/services/skill/hub.py:publish_to_hub]. Zip a local skill dir and publish a version to a publish-capable hub.
- `workspace_skill_service(workspace_id: str) -> SkillService` — [deeptutor/services/skill/runtime.py:workspace_skill_service].
- `skill_sources(*, workspace_id: str='')` — [deeptutor/services/skill/runtime.py:skill_sources].
- `runtime_skills() -> dict[str, SkillService]` — [deeptutor/services/skill/runtime.py:runtime_skills].
- `skill_manifest() -> str` — [deeptutor/services/skill/runtime.py:skill_manifest].
- `resolve_runtime_skill(name: str) -> SkillService` — [deeptutor/services/skill/runtime.py:resolve_runtime_skill].
- `SkillInfo` — [deeptutor/services/skill/service.py:SkillInfo].
- `SkillDetail` — [deeptutor/services/skill/service.py:SkillDetail].
- `SkillSummaryEntry` — [deeptutor/services/skill/service.py:SkillSummaryEntry]. One manifest row: what the model sees about a skill before reading it.
- `SkillInstallResult` — [deeptutor/services/skill/service.py:SkillInstallResult]. Outcome of :meth:`SkillService.install_tree`.
- `SkillNotFoundError` (Exception) — [deeptutor/services/skill/service.py:SkillNotFoundError].
- `SkillFileNotFoundError` (Exception) — [deeptutor/services/skill/service.py:SkillFileNotFoundError]. The skill exists but the requested file inside it does not.
- `SkillExistsError` (Exception) — [deeptutor/services/skill/service.py:SkillExistsError].
- `SkillReadOnlyError` (Exception) — [deeptutor/services/skill/service.py:SkillReadOnlyError]. Raised when a write targets a builtin (read-only) skill.
- `InvalidSkillNameError` (Exception) — [deeptutor/services/skill/service.py:InvalidSkillNameError].
- `InvalidSkillPathError` (Exception) — [deeptutor/services/skill/service.py:InvalidSkillPathError]. Raised when ``read_skill_file`` is asked for a path outside the skill dir.
- `SkillImportError` (Exception) — [deeptutor/services/skill/service.py:SkillImportError]. Raised when an imported skill package fails a structural/safety gate.
- `InvalidTagError` (Exception) — [deeptutor/services/skill/service.py:InvalidTagError].
- `TagNotFoundError` (Exception) — [deeptutor/services/skill/service.py:TagNotFoundError].
- `TagExistsError` (Exception) — [deeptutor/services/skill/service.py:TagExistsError].
- `SkillService` — [deeptutor/services/skill/service.py:SkillService]. CRUD + runtime loading for SKILL.md packages (builtin + user layers).
- `SkillService.__init__(self, root: Path | None=None, builtin_root: Path | None=BUILTIN_SKILLS_ROOT) -> None` — [deeptutor/services/skill/service.py:SkillService.__init__].
- `SkillService.create(self, name: str, description: str, content: str, tags: list[str] | None=None) -> SkillInfo` — [deeptutor/services/skill/service.py:SkillService.create].
- `SkillService.update(self, name: str, *, description: str | None=None, content: str | None=None, rename_to: str | None=None, tags: list[str] | None=None) -> SkillInfo` — [deeptutor/services/skill/service.py:SkillService.update].
- `SkillService.delete(self, name: str) -> None` — [deeptutor/services/skill/service.py:SkillService.delete].
- `render_skills_manifest(entries: list[SkillSummaryEntry]) -> str` — [deeptutor/services/skill/service.py:render_skills_manifest]. Render manifest rows into the system-prompt Skills block.
- `get_admin_skill_service() -> SkillService` — [deeptutor/services/skill/service.py:get_admin_skill_service]. Resolve the shared admin skill catalog, including storage migrations.
- `get_skill_service() -> SkillService` — [deeptutor/services/skill/service.py:get_skill_service].
- `Option` — [deeptutor/services/skill/taxonomy.py:Option]. One taxonomy choice: the API token plus bilingual display labels.
- `DomainNode` — [deeptutor/services/skill/taxonomy.py:DomainNode]. A top-level domain and its dotted children.
- `is_valid_track(value: str) -> bool` — [deeptutor/services/skill/taxonomy.py:is_valid_track].
- `track_label(value: str, locale: str='zh') -> str` — [deeptutor/services/skill/taxonomy.py:track_label].
- `domain_label(value: str, locale: str='zh') -> str` — [deeptutor/services/skill/taxonomy.py:domain_label]. Leaf label: ``arts.instruments`` -> 器乐, ``arts`` -> 艺术与创意.


### Data shapes

- [deeptutor/services/skill/hub.py:HubSkillRef]: `hub: str`; `slug: str`; `owner_handle: str = ''`; `display_name: str = ''`; `summary: str = ''`; `version: str = ''`.
- [deeptutor/services/skill/hub.py:HubVerdict]: `status: str`; `detail: str = ''`.
- [deeptutor/services/skill/hub.py:FetchedSkill]: `ref: HubSkillRef`; `root: Path`; `cleanup_dir: Path`.
- [deeptutor/services/skill/hub.py:HubInstallOutcome]: `result: SkillInstallResult`; `ref: HubSkillRef`; `verdict: HubVerdict`.
- [deeptutor/services/skill/hub.py:PublishOutcome]: `hub: str`; `slug: str`; `version: str`; `response: dict[str, Any]`.
- [deeptutor/services/skill/hub.py:SkillPreflight]: `errors: list[str]`; `warnings: list[str]`; `file_count: int`; `total_bytes: int`.
- [deeptutor/services/skill/service.py:SkillInfo]: `name: str`; `description: str`; `tags: list[str] = field(default_factory=list)`; `source: str = 'user'`.
- [deeptutor/services/skill/service.py:SkillDetail]: `name: str`; `description: str`; `content: str`; `tags: list[str] = field(default_factory=list)`; `source: str = 'user'`.
- [deeptutor/services/skill/service.py:SkillSummaryEntry]: `name: str`; `description: str`; `available: bool = True`; `missing: list[str] = field(default_factory=list)`; `always: bool = False`.
- [deeptutor/services/skill/service.py:SkillInstallResult]: `info: SkillInfo`; `skipped: list[tuple[str, str]] = field(default_factory=list)`.
- [deeptutor/services/skill/taxonomy.py:Option]: `value: str`; `zh: str`; `en: str`.
- [deeptutor/services/skill/taxonomy.py:DomainNode]: `value: str`; `zh: str`; `en: str`; `children: tuple[Option, ...] = ()`.

## Depends on / used by

- Direct internal import boundaries: `deeptutor.multi_user.context`, `deeptutor.multi_user.paths`, `deeptutor.multi_user.skill_access`, `deeptutor.services.partners.scope`, `deeptutor.services.path_service`, `deeptutor.services.sandbox`, `deeptutor.services.workspace`, `deeptutor.services.workspace.context`, `deeptutor.services.workspace.resources`, `deeptutor.utils.secret_files`.
- Observed consumers (static absolute imports): `deeptutor_cli/skill.py`, `deeptutor_cli/skill_prompts.py`, `deeptutor/multi_user/skill_access.py`, `deeptutor/api/routers/auth.py`, `deeptutor/api/routers/multi_user.py`, `deeptutor/api/routers/skills.py`, `deeptutor/services/partners/runtime.py`, `deeptutor/services/partners/workspace.py`, `deeptutor/services/workspace/resources.py`, `deeptutor/tools/builtin/__init__.py`, `deeptutor/services/session/turns/executor.py`.

## Invariants

- Read-only builtin packages reject mutations [deeptutor/services/skill/service.py:SkillReadOnlyError].
- Names/paths/imports have explicit validation failures [deeptutor/services/skill/service.py:InvalidSkillPathError], [deeptutor/services/skill/service.py:SkillImportError].
- Hub publication resolves metadata/identity before provider transport [deeptutor/services/skill/hub.py:preflight_skill_dir], [deeptutor/services/skill/hub.py:resolve_publish_identity].



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if path is None` | `RuntimeError` — No settings directory available to store the token. | [deeptutor/services/skill/credentials.py:store_token] |
| `if match is None` | `HubError` | [deeptutor/services/skill/hub.py:parse_hub_ref] |
| `except zipfile.BadZipFile` | `SkillImportError` | [deeptutor/services/skill/hub.py:_extract_skill_zip] |
| `if service is None` | `SkillNotFoundError` | [deeptutor/services/skill/runtime.py:resolve_runtime_skill] |
| `if not _NAME_RE.match(candidate)` | `InvalidSkillNameError` — Skill name must match ^[a-z0-9][a-z0-9-]{0,63}$ | [deeptutor/services/skill/service.py:SkillService._validate_name] |
| `if not candidate` | `InvalidTagError` — Tag name must not be empty. | [deeptutor/services/skill/service.py:SkillService._normalize_tag] |

## Side Effects

Reads/writes skill files and tags, copies/extracts imports and performs hub downloads/publishing. Command-based hub providers spawn subprocesses. Runtime reads authorized files and checks required sandbox availability.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- Focused verification target exists: `pytest tests/services/skill`. This command was not run for this documentation task.
