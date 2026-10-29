# services/persona

## Overview

Personas are behavior/voice presets stored in PERSONA.md and injected before the first model request. They shape voice rather than granting privileged skill workflows.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/persona/__init__.py` | Persona service — behaviour/voice presets for chat (see service.py). |
| `deeptutor/services/persona/service.py` | PersonaService ============== |

### Shipped supporting assets

- `deeptutor/services/persona/presets/peer/PERSONA.md`.
- `deeptutor/services/persona/presets/research-assistant/PERSONA.md`.
- `deeptutor/services/persona/presets/teacher/PERSONA.md`.

## Interface

`PersonaService` validates names, CRUDs presets and renders context. `load_visible_for_context` checks active user workspace then admin presets. Seeding/migration preserve bundled and legacy persona skills.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `PersonaInfo` — [deeptutor/services/persona/service.py:PersonaInfo].
- `PersonaDetail` — [deeptutor/services/persona/service.py:PersonaDetail].
- `PersonaNotFoundError` (Exception) — [deeptutor/services/persona/service.py:PersonaNotFoundError].
- `PersonaExistsError` (Exception) — [deeptutor/services/persona/service.py:PersonaExistsError].
- `InvalidPersonaNameError` (Exception) — [deeptutor/services/persona/service.py:InvalidPersonaNameError].
- `PersonaService` — [deeptutor/services/persona/service.py:PersonaService]. CRUD + context rendering for PERSONA.md files under one workspace.
- `PersonaService.__init__(self, root: Path | None=None) -> None` — [deeptutor/services/persona/service.py:PersonaService.__init__].
- `PersonaService.create(self, name: str, description: str, content: str) -> PersonaInfo` — [deeptutor/services/persona/service.py:PersonaService.create].
- `PersonaService.update(self, name: str, *, description: str | None=None, content: str | None=None, rename_to: str | None=None) -> PersonaInfo` — [deeptutor/services/persona/service.py:PersonaService.update].
- `PersonaService.delete(self, name: str) -> None` — [deeptutor/services/persona/service.py:PersonaService.delete].
- `get_persona_service() -> PersonaService` — [deeptutor/services/persona/service.py:get_persona_service]. Return the PersonaService for the active user's workspace.
- `load_visible_for_context(name: str, *, workspace: PersonaService | None=None, admin: PersonaService | None=None) -> str` — [deeptutor/services/persona/service.py:load_visible_for_context]. Render a persona from the active workspace, then admin presets.


### Data shapes

- [deeptutor/services/persona/service.py:PersonaInfo]: `name: str`; `description: str`; `source: str = 'user'`.
- [deeptutor/services/persona/service.py:PersonaDetail]: `name: str`; `description: str`; `content: str`; `source: str = 'user'`.

## Depends on / used by

- Direct internal import boundaries: `deeptutor.multi_user.paths`, `deeptutor.services.path_service`.
- Observed consumers (static absolute imports): `deeptutor/api/routers/partners.py`, `deeptutor/api/routers/personas.py`, `deeptutor/services/setup/init.py`, `deeptutor/services/session/turns/executor.py`.

## Invariants

- Names pass slug validation before path construction [deeptutor/services/persona/service.py:PersonaService._validate_name].
- Saved frontmatter is exactly name/description [deeptutor/services/persona/service.py:PersonaService._normalize_content].
- Missing/duplicate presets have separate typed errors [deeptutor/services/persona/service.py:PersonaService].



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if not _NAME_RE.match(candidate)` | `InvalidPersonaNameError` — Persona name must match ^[a-z0-9][a-z0-9-]{0,63}$ | [deeptutor/services/persona/service.py:PersonaService._validate_name] |
| `if not file.exists()` | `PersonaNotFoundError` | [deeptutor/services/persona/service.py:PersonaService.get_detail] |

## Side Effects

Reads/writes/renames/deletes persona Markdown, copies bundled presets and migrates legacy seeded directories. Context rendering does not itself call an LLM.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- Focused verification target exists: `pytest tests/services/persona`. This command was not run for this documentation task.
