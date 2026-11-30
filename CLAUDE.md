@AGENT.md

## Engineering workflow

Use `/engineering-workflow` with the brief, or ask Claude Code to follow [WORKFLOW.md](WORKFLOW.md). Follow the run route and verify that this host can launch and identify separate standalone chats for a full run.

EGM artifact directory: spec/egm

## Claude Code
- Read `spec/README.md` and the relevant package contract before exploring code.
- EGM skills are typed by the user: `/egm:egm-brainstorm`, `/egm:egm-draft`, `/egm:egm-review`, `/egm:egm-resolve`, `/egm:egm-bootstrap`, `/egm:egm-drift-report`. The `Skill` tool refuses them; to chain one (e.g. resolve during review) read its `SKILL.md` and follow it in the same thread.
- Goldfish reviewers must be fresh subagents (`egm:egm-*`), never forked from this conversation.
- Use `rtk`/subagents for broad reads; do not paste whole files.
