# AVEN: agent guide

Agent-native learning platform: Python backend (`deeptutor/`), Next.js web app (`web/`), Typer CLI (`deeptutor_cli/`). No native mobile app; the web app is responsive.

## Engineering workflow

Invoke `$engineering-workflow` in Codex, `/engineering-workflow` in Claude Code, or say “Use WORKFLOW.md” with your brief. Follow [WORKFLOW.md](WORKFLOW.md) for the route, ownership, review and completion gates. For a small, explicit change, give the user a brief reason and the planned check before continuing in the same chat. For substantial work or an explicit full-route request, a fresh named Plan chat writes the spec and launches standalone Implement and Review chats in order. Scope, project approvals and the requested Git destination still apply.

## Map
- Architecture and contracts: `spec/README.md` (start here), per-package contracts under `spec/backend`, `spec/web`, `spec/cli-infra`, `spec/tests`. Reports: `spec/VERIFICATION_REPORT.md`, `spec/DRIFT_REPORT.md`.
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

## Coworker and personal-agent status

Start with the [AVEN implementation status](research/research/aven/implementation-status.md) and follow it to the matching spec, plan and checks. Check the current branch’s code and evidence before choosing work or changing a status. After implementation, update the corresponding feature or plan row and link the evidence.

- **✓ Done**, **Yes**, or `[x]` means the item is implemented and checked within the scope shown. Name any limit, such as an adult pilot or a closed test.
- **Pending** or `[ ]` means work, verification or approval is still open. Work in progress and work awaiting approval stay pending. If one part is done, mark that part separately and name what still needs work.

## Spec workflow (Elephant-Goldfish Model, plugin `egm@egm`)
`spec/` is the source of truth. Read the matching contract before changing a package; update it in the same change.
EGM artifact directory: spec/egm

Use the skill that fits; skip them for small, clear fixes. All are user-invoked (model invocation is disabled).
| Need | Skill | Output |
|---|---|---|
| Explore a new idea | `egm-brainstorm` | `spec/egm/concepts_brief.md` |
| Turn it into a design | `egm-draft` | `spec/egm/design_draft.md` |
| Fresh-context review | `egm-review <draft>` | `spec/egm/goldfish_review_report.md` |
| Apply review findings | `egm-resolve` | edits the draft |
| Refresh contracts for a subtree | `egm-bootstrap` | contracts under `spec/` (not source dirs) |
| Check spec vs code | `egm-drift-report` | drift report in `spec/egm/` |
Flow: brainstorm -> draft -> review -> resolve -> implement -> drift report. Approved designs are final only after the human approves.

## Integrating Personal Agent and Coworker work

Use `work` as the integration branch for Personal Agent and Coworker tasks. After review and verification, merge the approved changes from the task branch or worktree into `work`. Check the integrated result and record its commit before closing the task.

Start the next eligible slice in a fresh session from that verified `work` commit. Follow the applicable approval, pilot, and rollout gates.
