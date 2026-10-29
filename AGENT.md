# DeepTutor: agent guide

Agent-native learning platform: Python backend (`deeptutor/`), Next.js web app (`web/`), Typer CLI (`deeptutor_cli/`). No native mobile app; the web app is responsive.

## Map
- Architecture and contracts: `spec/README.md` (start here), per-package contracts under `spec/backend`, `spec/web`, `spec/cli-infra`, `spec/tests`.
- Upstream design notes: `AGENTS.md`. CLI usage: `SKILL.md`.
- Flow: CLI / WebSocket `/ws` / SDK -> `TurnApplicationService` -> `TurnEngine` -> `ChatOrchestrator` -> Tool or Capability registry.

## Commands
- Backend tests: `pytest tests/<area>`; layering: `python scripts/check_architecture.py`
- Web (in `web/`): `npm run check:fast`, `npm run dev`, `npm run contracts:check`

## Rules
- Runtime settings live in `data/user/settings/*.json`; `.env` is ignored by design. Never read or commit `.env`, `data/`, or keys.
- Respect layering in `.importlinter` and `web/.dependency-cruiser.cjs`.
- Update the matching `spec/` contract when you change a package's interface.
- Keep diffs small; no unrequested abstractions.
