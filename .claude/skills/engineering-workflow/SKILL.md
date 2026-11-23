---
name: engineering-workflow
description: Run, plan, or resume an engineering request when the user invokes the engineering workflow, names WORKFLOW.md as the process to follow, or asks to continue a recorded workflow run.
---

# Engineering workflow

1. Resolve the actual target repository, checkout, and requested branch or saved run. Follow local project instructions and the applicable specs. Read the user-specified `WORKFLOW.md` or the repository-root copy. If needed, use the registered personal copy. Read the intake and execution route first, then the sections that govern the requested work.
2. Match the requested outcome. Research, status, and plan-only requests end at the requested artifact or answer. For delivery, turn the brief into the narrowest verifiable slice that meets the intent. State the chosen route before editing. An explicitly requested full route takes priority over task size. Escalate when the work crosses the current route's boundaries.
3. When the same-chat route applies, pause to tell the user why it stays in this chat, what will change, and how it will be verified. Continue within the existing scope. A request for local edits can finish with a verified working diff. If authorized delegation is useful, give a fresh native helper a scoped written handoff. In Codex use `fork_turns: "none"` when available.
4. For full delivery, use the authorized host tools to open a fresh standalone Plan chat. Pass the user's intent and applicable launch authority with the handoff. Plan writes the spec and pins the applicable scope. Plan itself creates a standalone Implement chat and waits for the candidate commit, checks, and writer release. Plan then creates a different standalone Review chat for that exact commit. Record all three chat IDs and both Plan launch receipts. A subagent, fork, or reused chat cannot satisfy a standalone phase. If the host or authorization cannot support the requested launches, record the blocker and retain the spec or handoff.
5. For an existing run, reconcile its last phase, actual chat IDs, checkout, candidate, and any unsettled Git or tool operation before retrying. For new work, reuse the target's existing status records where appropriate.
6. Carry authorized delivery through the relevant tests, review and target integration. Bind approval to the exact reviewed revision and check the expected target at integration. Preserve unrelated work and authority boundaries. Publishing requires the user's authorization for the destination. Report what was requested, what landed or was verified, and what remains.

Choose the project's relevant tools and tests at each phase. Use the workflow's recorded gates for decisions, approvals, handoffs and integration. Use judgment for design, implementation details and verification depth.
