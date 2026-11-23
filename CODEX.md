# Codex

Follow `AGENT.md` (rules, commands, map, EGM workflow) and `spec/README.md` (architecture). Codex reads `AGENTS.md` for instructions; its EGM section points back here.

**Engineering workflow.** Use `$engineering-workflow` with the brief, or say “Use WORKFLOW.md.” [WORKFLOW.md](WORKFLOW.md) defines the same-chat and full three-chat routes and the exact revision checks.

- Install once: `codex plugin marketplace add google/elephant-goldfish-model` then `codex plugin add egm@egm`; start a fresh session.
- Pick the skill (`egm-brainstorm`, `egm-draft`, `egm-review`, `egm-resolve`, `egm-bootstrap`, `egm-drift-report`) from the skill picker and use its installed `SKILL.md` path; read `docs/codex.md` in the plugin first.
- Goldfish reviewers: spawn fresh subagents with `fork_context: false` (or `fork_turns: "none"`), passing absolute paths only, never the parent transcript.
- Artifacts go to `spec/egm` (`EGM artifact directory` line). Never commit secrets, `.env` or `data/`.
