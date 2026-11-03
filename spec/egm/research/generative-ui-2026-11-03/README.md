# DeepTutor Generative UI investigation

Date: 2026-11-03 (Asia/Calcutta). Status: source-backed feasibility research and proposed direction, **not an EGM-reviewed or approved implementation design**.

## Result and reading order

Generative UI is feasible in the inspected architecture. Begin with native controlled components carried by the current turn events. OpenUI Lang can be embedded without its chat application, but is not required for the proposed first comparison component. Copying CopilotKit's complete chat/runtime setup would introduce ownership and protocol adaptation work that the first slice does not need.

| Document | Purpose |
| --- | --- |
| [Working hypothesis](../../generative_ui_working_hypothesis.md) | Product purpose, alternatives, and the pending EGM readiness checkpoint |
| [Codebase readiness](codebase-readiness.md) | Verified implementation, reused primitives, learning constraints, and material gaps |
| [Upstream comparison](upstream-comparison.md) | OpenUI internals, CopilotKit patterns, versions, research, licenses, and telemetry |
| [Architecture proposal](architecture-proposal.md) | Proposed decision, message/action lifecycle, initial catalog, security, and surfaces |
| [Verification and roadmap](verification-and-roadmap.md) | Smallest implementation slice, measurable gates, unresolved decisions, and verification limits |

## Baseline and method

- Repository: `C:/Users/Govin/Desktop/deeptutor/DeepTutor`.
- Branch: `explainer`; HEAD: `d29ff1789143e4d689b8fcfa301c5bba44b67a3b`.
- Initial tracked working tree and index: clean. Existing untracked `azure-openai-setup.json` and `the-inevitable-vision-capabilities/` were preserved and their contents were not read.
- Read repository instructions in `AGENTS.md`, `AGENT.md`, and `CODEX.md`; used `spec/README.md` and the relevant web/runtime contracts to locate implementation owners. Older contracts are discovery aids, not proof of the current checkout.
- Read the installed `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/docs/codex.md` and complete `skills/egm-brainstorm/SKILL.md`. Applied its artifact-first, plain-English, alternatives, and stress-testing requirements. Its pre-review readiness gate remains pending; no fresh-context review or multi-turn clarification is fabricated.
- Reused the existing `spec/egm/concepts_brief.md`, Conversational Explainer owner amendments, and Interactive gap analysis as historical product and ownership context. Current source takes precedence over older implementation-status statements. This feature does not reopen or grant approval to previous release gates.
- Inspected focused implementation regions across backend ingress, events, tools, persistence, MCP, visualization, Home, Little Aven, lessons, explanation coordination, tasks, activity, library, styles, and generated contracts. This is not a claim of reading every repository file.
- Inspected public upstream source in scratch checkouts/snapshots outside the repository; no dependency installation or upstream code execution. Queried public npm metadata without installing packages. Browsed the supplied research pages and the linked paper.

### Upstream snapshots

| Source | Inspected revision |
| --- | --- |
| [OpenUI](https://github.com/thesysdev/openui/tree/9f01894faedefe9dc1ea6a04d60a174255fcff34) | `9f01894faedefe9dc1ea6a04d60a174255fcff34` |
| [CopilotKit Generative UI guide](https://github.com/CopilotKit/generative-ui/tree/12aa81e3deeb9c6c15c7863b67a3f8f63144e383) | `12aa81e3deeb9c6c15c7863b67a3f8f63144e383`; runnable code has moved to the main monorepo |
| [CopilotKit monorepo](https://github.com/CopilotKit/CopilotKit/tree/085dfe3fc005db219743548733e7811ae5f0794f) | `085dfe3fc005db219743548733e7811ae5f0794f` |
| [OpenGenerativeUI showcase](https://github.com/CopilotKit/OpenGenerativeUI/tree/8391a94c1c3939c679e40ddd7bfc08a9ef690e70) | `8391a94c1c3939c679e40ddd7bfc08a9ef690e70` |
| [Google A2UI](https://github.com/google/A2UI/tree/49548878908ecb4265dc59d2d9bf9d43daff6dd0) | `49548878908ecb4265dc59d2d9bf9d43daff6dd0` |

Scratch sources are under `C:/Users/Govin/Desktop/deeptutor/.tmp/genui-*-20261103`. The pinned public links are the durable evidence; scratch paths are not application dependencies.

## Evidence vocabulary

**Verified source** means observed declarations or implementation in this snapshot, not a passing runtime test. **Upstream finding** means observed public source or documentation. **Proposal** means a design recommendation requiring review. **Unverified** means runtime, model, security, accessibility, or learning outcomes have not been demonstrated.

The package does not claim that schema-valid content is educationally accurate, that an iframe blocks network leakage by itself, that event durability guarantees a complete reopened UI, or that human preference for a generated webpage proves better learning.

## Scope and verification

Only these research documents and the new working hypothesis are intended repository additions. No manifests, lockfiles, application code, settings, flags, runtime data, commits, or deployments were changed. Final documentation checks and exact limitations are recorded in [verification and roadmap](verification-and-roadmap.md).
