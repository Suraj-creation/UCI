# web/components/agents

## Overview
The "My Agents" hub (page `app/(utility)/agents/page.tsx` renders `AgentsHub` inside `FeaturePage`). Two halves: live **connected agents** (local CLI agents such as Claude Code / Codex, or a remote Hermes gateway that can be consulted from chat) and the **imported-history agents** from `components/space/MyAgentsSection`. Also holds the brand glyph registry used wherever an agent kind is shown.

State/data flow: `ConnectedAgents` loads `detectSubagents()` (available backends) and `listSubagentConnections()` in parallel (each `.catch` -> `[]`); only `available` backends can be connected. Connect modal posts a connection (`name`, `agent_kind`, optional `cwd`); disconnect confirms via `window.confirm`, deletes, then reloads.

## Key files

- `web/components/agents/AgentsHub.tsx`.
- `web/components/agents/ConnectedAgents.tsx`.
- `web/components/agents/agent-icons.tsx`.

## Interface
- `[web/components/agents/AgentsHub.tsx:AgentsHub]()` — composes `ConnectedAgents` + `MyAgentsSection` (`space-y-12`).
- `[web/components/agents/ConnectedAgents.tsx:ConnectedAgents]()` — section header with "Connect agent" button (only when a backend is available), empty/loading states, 2-col grid of connection cards (glyph, name, backend label + cwd, disconnect button). Internal `ConnectModal` (kind picker grid, name, optional working directory hidden for `hermes_remote`) and `backendLabel(kind)` mapping.
- `[web/components/agents/agent-icons.tsx:agentGlyph](kind)` — returns an `AgentGlyph` component or `null`: `claude_code`->`ClaudeGlyph`, `codex`->`CodexGlyph`, `grok`->`GrokGlyph`, `antigravity`->`GeminiGlyph`, `kimi`->`KimiGlyph`, `opencode`->`OpencodeGlyph`, `mimo`->`MimoGlyph`, `hermes`/`hermes_remote`->`HermesGlyph`, `openclaw`->`OpenClawGlyph`, `deepseek_harness`->`DeepSeekGlyph`, `partner`->`PartnerGlyph` (filled heart, fill `#7C6FF0`).
- `[web/components/agents/agent-icons.tsx:ClaudeGlyph], [web/components/agents/agent-icons.tsx:CodexGlyph], [web/components/agents/agent-icons.tsx:GrokGlyph], [web/components/agents/agent-icons.tsx:GeminiGlyph], [web/components/agents/agent-icons.tsx:KimiGlyph], [web/components/agents/agent-icons.tsx:OpencodeGlyph], [web/components/agents/agent-icons.tsx:MimoGlyph], [web/components/agents/agent-icons.tsx:HermesGlyph], [web/components/agents/agent-icons.tsx:OpenClawGlyph], [web/components/agents/agent-icons.tsx:DeepSeekGlyph], [web/components/agents/agent-icons.tsx:PartnerGlyph]({size=16, ...svgProps})`, type `AgentGlyph`.

## Depends on / used by

Depends on: `@/lib/subagents-api` (`detectSubagents`, `listSubagentConnections`, `connectSubagent`, `disconnectSubagent`, `SubagentBackendInfo`, `SubagentConnection`), `@/components/space/SpaceSectionHeader`, `@/components/space/MyAgentsSection`, `@/components/layout/FeaturePage` (`pageActionClass`, `pageGridClass`), `@/shared/ui/Tooltip`, `react-i18next` (language only; strings are inline zh/en `{zh,en}` pairs via local `tr`).
Used by: `app/(utility)/agents/page.tsx` (AgentsHub); `agentGlyph` also by `components/chat/home/{AgentSelector,ComposerInput}.tsx`, `components/space/MyAgentsSection.tsx`, `components/settings/SubagentSettingsEditor.tsx`, `features/chat/messages/ChatMessageList.tsx`, `features/settings/navigation/settings-nav.ts`.

## Invariants

- Shared-server detection identifies unavailable local runners. The connection picker uses available backends, and existing connection cards remain visible for disconnect even when every backend is unavailable.
- Backend kind strings (`claude_code`, `codex`, `grok`, `antigravity`, `kimi`, `opencode`, `mimo`, `hermes`, `hermes_remote`, `openclaw`, `deepseek_harness`, `partner`) must stay in sync across `backendLabel`, `agentGlyph`, and backend `deeptutor/services/subagent/registry.py`.
- `agentGlyph` returns `null` for unknown kinds; callers must fall back (ConnectedAgents falls back to `Cpu` icon).
- Remote Hermes (`hermes_remote`) connections are submitted without `cwd`.
- Connection names must be non-empty and unique (client check against `existingNames`; server is authoritative).
- Disconnect removes only the connection, never the local agent configuration (copy states this; the UI requires `window.confirm`).
- Language-switch uses `i18n.language` startsWith `zh`; these strings are not in the locale JSONs, so `i18n:audit` does not cover them.

## Side Effects
- Network: GET `/api/subagents/detect`, GET `/api/subagents/connections`, POST `/api/subagents/connections`, DELETE `/api/subagents/connections/{name}` (all via `apiFetch`).
- `window.confirm` dialog on disconnect.
- No storage, no timers.

## Verification
- Run: `npm run typecheck` · `npm run lint` · `npm run architecture:check`


- Static review: current source declarations, imports and complete Key files inventory checked; proposed commands above were **not executed**. Working directory is `web/`. Listed test names establish layout only, not behavioral coverage.
