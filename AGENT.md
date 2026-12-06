# AVEN: agent guide

Agent-native learning platform: Python backend (`deeptutor/`), Next.js web app (`web/`), Typer CLI (`deeptutor_cli/`). No native mobile app; the web app is responsive.

## Engineering workflow

Invoke `$engineering-workflow` in Codex, `/engineering-workflow` in Claude Code, or say “Use WORKFLOW.md” with your brief. Follow [WORKFLOW.md](WORKFLOW.md) for the route, ownership, review and completion gates. For a small, explicit change, give the user a brief reason and the planned check before continuing in the same chat. For substantial work or an explicit full-route request, a fresh named Plan chat writes the spec and launches standalone Implement and Review chats in order. Scope, project approvals and the requested Git destination still apply.

## Map
- Architecture is summarized in [AGENTS.md](AGENTS.md). Check the current code, tests, and [generated Web contracts](web/contracts/README.md) for behavior.
- Upstream design notes: `AGENTS.md`. CLI usage: `SKILL.md`.
- Flow: CLI / WebSocket `/ws` / SDK -> `TurnApplicationService` -> `TurnEngine` -> `ChatOrchestrator` -> Tool or Capability registry.

## Commands
- Backend tests: `pytest tests/<area>`; layering: `python scripts/check_architecture.py`
- Web (in `web/`): `npm run check:fast`, `npm run dev`, `npm run contracts:check`

## Rules
- Runtime settings live in `data/user/settings/*.json`; `.env` is ignored by design. Never read or commit `.env`, `data/`, or keys.
- Respect layering in `.importlinter` and `web/.dependency-cruiser.cjs`.
- Keep diffs small; no unrequested abstractions.

## After any implementation

Keep the final reply brief and use plain English. Say what the user asked for, what you finished and what it lets them do, and what remains. Name any approval, check, or other blocker that is still open. Use the original request list for exact counts. A reply might say “You asked for 30 items. I finished 10, and 20 are still pending.” Count unfinished items as pending and briefly say what is missing. If everything is done, say so. Use technical terms only when they help the user decide what to do next.
