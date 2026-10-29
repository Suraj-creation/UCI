# Web components-partners

## Overview

Partner authoring, model/tool/channel configuration, channel onboarding/linking and partner/group conversations. Group state and mentions live under the nested group boundary.

## Key files

This contract owns 34 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/components/partners/AssetPicker.tsx` | `AssetSelection`, `AssetPicker` |
| `web/components/partners/ChannelIcon.tsx` | `ChannelIcon` |
| `web/components/partners/ChannelOnboardingPanel.tsx` | `ChannelOnboardingPanel` |
| `web/components/partners/ChannelRuntimeStatus.tsx` | `ChannelRuntimeStatus` |
| `web/components/partners/FaceEditor.tsx` | `FACE_EMOJIS`, `FaceValue`, `FaceEditor` |
| `web/components/partners/PartnerArchives.tsx` | `PartnerArchives` |
| `web/components/partners/PartnerAvatar.tsx` | `PARTNER_COLORS`, `PartnerAvatar` |
| `web/components/partners/PartnerChannels.tsx` | `PartnerChannels` |
| `web/components/partners/PartnerChat.tsx` | `PartnerChat` |
| `web/components/partners/PartnerComposer.tsx` | `PartnerPendingAttachment`, `PartnerComposer` |
| `web/components/partners/PartnerConfigure.tsx` | `PartnerConfigure` |
| `web/components/partners/PartnerLinkModal.tsx` | `PartnerLinkModal` |
| `web/components/partners/PartnerModelPicker.tsx` | `PartnerModelPicker` |
| `web/components/partners/PartnerModelSelect.tsx` | `PartnerModelSelect` |
| `web/components/partners/PartnerWorkspacePicker.tsx` | `PartnerWorkspacePicker` |
| `web/components/partners/SoulEditor.tsx` | `SoulEditor` |
| `web/components/partners/SoulPicker.tsx` | `SoulPicker` |
| `web/components/partners/ToolPicker.tsx` | `ToolPicker` |
| `web/components/partners/WeixinQrLogin.tsx` | `WeixinQrLogin` |
| `web/components/partners/group/DiscussionModePicker.tsx` | `DiscussionModePicker`, `useDiscussionModeLabel` |
| `web/components/partners/group/GroupComposer.tsx` | `QuotedSpeech`, `GroupComposer` |
| `web/components/partners/group/GroupEmptyState.tsx` | `GroupEmptyState` |
| `web/components/partners/group/GroupRound.tsx` | `GroupRound` |
| `web/components/partners/group/GroupSessionPicker.tsx` | `GroupSessionPicker` |
| `web/components/partners/group/GroupSidePanel.tsx` | `PanelTab`, `TraceFocus`, `GroupSidePanel` |
| `web/components/partners/group/InvocationCard.tsx` | `InvocationCard` |
| `web/components/partners/group/PartnerGroupChat.tsx` | `PartnerGroupChat` |
| `web/components/partners/group/PartnerSeat.tsx` | `PartnerSeat` |
| `web/components/partners/group/RoundSummaryAction.tsx` | `RoundSummaryAction` |
| `web/components/partners/group/labels.ts` | `useSeatKindLabel` |
| `web/components/partners/group/mentions.ts` | `ResolvedMentions`, `resolveMentions`, `activeMentionQuery`, `mentionSuggestions`, `completeMention` |
| `web/components/partners/group/outline.ts` | `buildGroupOutline` |
| `web/components/partners/group/useGroupSession.ts` | `SeatStatus`, `Seat`, `Round`, `useGroupSession` |
| `web/components/partners/schema-form.tsx` | `JsonSchema`, `resolveSchemaVariant`, `isNullable`, `defaultFor`, `SchemaField` |

## Interface

- web/components/partners/AssetPicker.tsx: `[web/components/partners/AssetPicker.tsx:AssetSelection]`; `[web/components/partners/AssetPicker.tsx:AssetPicker]` (default export) — `AssetPicker({ value, onChange, excluded, preselectAllSkills = false, }: { value: AssetSelection; onChange: (next: AssetSelection) => void; /** Asset ids already provisioned (hidden from the picker). */ excluded?: Partial<AssetSelection>; /** Select every skill once loaded (creation-wizard default). */ preselectAllSkills?: boolean; })`.
- web/components/partners/ChannelIcon.tsx: `[web/components/partners/ChannelIcon.tsx:ChannelIcon]` (default export) — `ChannelIcon({ name, size = 16, className = "", }: { name: string; size?: number; className?: string; })`.
- web/components/partners/ChannelOnboardingPanel.tsx: `[web/components/partners/ChannelOnboardingPanel.tsx:ChannelOnboardingPanel]` (default export) — `ChannelOnboardingPanel({ partnerId, channel, onApplied, onToast, }: { partnerId: string; channel: PartnerChannelOnboardingChannel; onApplied: () => Promise<void> | void; onToast: (message: string) => void; })`.
- web/components/partners/ChannelRuntimeStatus.tsx: `[web/components/partners/ChannelRuntimeStatus.tsx:ChannelRuntimeStatus]` (default export) — `ChannelRuntimeStatus({ partnerId, channel, enabled, }: { partnerId: string; channel: string; enabled: boolean; })`.
- web/components/partners/FaceEditor.tsx: `[web/components/partners/FaceEditor.tsx:FACE_EMOJIS]`; `[web/components/partners/FaceEditor.tsx:FaceValue]`; `[web/components/partners/FaceEditor.tsx:FaceEditor]` (default export) — `FaceEditor({ name, value, onChange, }: { name: string; value: FaceValue; onChange: (next: FaceValue) => void; })`.
- web/components/partners/PartnerArchives.tsx: `[web/components/partners/PartnerArchives.tsx:PartnerArchives]` (default export).
- web/components/partners/PartnerAvatar.tsx: `[web/components/partners/PartnerAvatar.tsx:PARTNER_COLORS]`; `[web/components/partners/PartnerAvatar.tsx:PartnerAvatar]` (default export) — `PartnerAvatar({ name, emoji, color, image, size = 40, className = "", }: { name: string; emoji?: string; color?: string; /** Custom avatar as a data URL — wins over emoji/color when set. */ image?: string; size?: number; className?: string; })`.
- web/components/partners/PartnerChannels.tsx: `[web/components/partners/PartnerChannels.tsx:PartnerChannels]` (default export) — `PartnerChannels({ partnerId, onToast, }: { partnerId: string; onToast: (msg: string) => void; })`.
- web/components/partners/PartnerChat.tsx: `[web/components/partners/PartnerChat.tsx:PartnerChat]` (default export).
- web/components/partners/PartnerComposer.tsx: `[web/components/partners/PartnerComposer.tsx:PartnerPendingAttachment]`; `[web/components/partners/PartnerComposer.tsx:PartnerComposer]`.
- web/components/partners/PartnerConfigure.tsx: `[web/components/partners/PartnerConfigure.tsx:PartnerConfigure]` (default export) — `PartnerConfigure({ partner, onToast, onUpdated, }: { partner: PartnerInfo; onToast: (msg: string) => void; onUpdated: () => void; })`.
- web/components/partners/PartnerLinkModal.tsx: `[web/components/partners/PartnerLinkModal.tsx:PartnerLinkModal]` (default export) — `PartnerLinkModal({ partnerId, partnerName, onClose, }: { partnerId: string; partnerName: string; onClose: () => void; })`.
- web/components/partners/PartnerModelPicker.tsx: `[web/components/partners/PartnerModelPicker.tsx:PartnerModelPicker]` (default export) — `PartnerModelPicker({ options, activeDefault, value, loading, error, onChange, }: { options: LLMOption[]; activeDefault: LLMSelection | null; value: LLMSelection | null; loading: boolean; error: boolean; onChange: (selection: LLMSelection | null) => void; })`.
- web/components/partners/PartnerModelSelect.tsx: `[web/components/partners/PartnerModelSelect.tsx:PartnerModelSelect]` (default export) — `PartnerModelSelect({ options, activeDefault, value, loading, error, noneLabel, noneDetail, onChange, }: { options: LLMOption[]; activeDefault: LLMSelection | null; value: LLMSelection | null; loading: boolean; error: boolean; noneLabel: string; noneDetail?: string; onChange: (selection: LLMSelection | null) => void; })`.
- web/components/partners/PartnerWorkspacePicker.tsx: `[web/components/partners/PartnerWorkspacePicker.tsx:PartnerWorkspacePicker]` (default export) — `PartnerWorkspacePicker({ value, onChange, disabled = false, partnerId, }: { value: string; onChange: (id: string, label: string) => void; disabled?: boolean; partnerId?: string; })`.
- web/components/partners/SoulEditor.tsx: `[web/components/partners/SoulEditor.tsx:SoulEditor]` (default export) — `SoulEditor({ value, onChange, placeholder, heightClass = "h-[320px]", }: { value: string; onChange: (next: string) => void; placeholder?: string; heightClass?: string; })`.
- web/components/partners/SoulPicker.tsx: `[web/components/partners/SoulPicker.tsx:SoulPicker]` (default export) — `SoulPicker({ value, onChange, }: { value: SoulSpec; onChange: (next: SoulSpec) => void; })`.
- web/components/partners/ToolPicker.tsx: `[web/components/partners/ToolPicker.tsx:ToolPicker]` (default export) — `ToolPicker({ options, enabledTools, builtinTools, mcpTools, onChangeEnabledTools, onChangeBuiltinTools, onChangeMcpTools, }: { options: ToolOptions | null; enabledTools: string[]; builtinTools: string[]; mcpTools: string[]; onChangeEnabledTools: (next: string[]) => void; onChangeBuiltinTools: (next: string[]) => void; onChangeMcpTools: (next: string[]) => void; })`.
- web/components/partners/WeixinQrLogin.tsx: `[web/components/partners/WeixinQrLogin.tsx:WeixinQrLogin]` (default export) — `WeixinQrLogin({ partnerId, onConfirmed, }: { partnerId: string; /** The config now holds a token — the caller reloads to show it masked. */ onConfirmed?: () => void; })`.
- web/components/partners/group/DiscussionModePicker.tsx: `[web/components/partners/group/DiscussionModePicker.tsx:DiscussionModePicker]` (default export) — `DiscussionModePicker({ value, onChange, title, note, disabled = false, }: { value: string; onChange: (name: string) => void; /** Rendered with the options, so a single-mode install shows neither. */ title: string; note?: string; disabled?: boolean; })`; `[web/components/partners/group/DiscussionModePicker.tsx:useDiscussionModeLabel]` — `useDiscussionModeLabel()`.
- web/components/partners/group/GroupComposer.tsx: `[web/components/partners/group/GroupComposer.tsx:QuotedSpeech]`; `[web/components/partners/group/GroupComposer.tsx:GroupComposer]` (default export) — `GroupComposer({ members, running, connected, quote, onClearQuote, onSend, onCancel, onDraftChange, }: { members: PartnerGroupMember[]; running: boolean; connected: boolean; quote: QuotedSpeech | null; onClearQuote: () => void; onSend: (content: string, mentions: string[] | null) => boolean; onCancel: () => void; onDraftChange?: (hasDraft: boolean) => void; })`.
- web/components/partners/group/GroupEmptyState.tsx: `[web/components/partners/group/GroupEmptyState.tsx:GroupEmptyState]` (default export) — `GroupEmptyState({ members, mode, }: { members: PartnerGroupMember[]; /** What will actually happen when they ask — the modes differ visibly. */ mode: string; })`.
- web/components/partners/group/GroupRound.tsx: `[web/components/partners/group/GroupRound.tsx:GroupRound]` (default export) — `GroupRound(props: RoundProps)`.
- `web/components/partners/group/GroupRound.tsx` forwards `export type { Seat };`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state.
- web/components/partners/group/GroupSessionPicker.tsx: `[web/components/partners/group/GroupSessionPicker.tsx:GroupSessionPicker]` (default export) — `GroupSessionPicker({ groupId, sessionKey, onSelect, onCreate, onTitleChange, }: { groupId: string; sessionKey: string; onSelect: (key: string) => void; onCreate: () => void; onTitleChange?: (title: string) => void; })`.
- web/components/partners/group/GroupSidePanel.tsx: `[web/components/partners/group/GroupSidePanel.tsx:PanelTab]`; `[web/components/partners/group/GroupSidePanel.tsx:TraceFocus]`; `[web/components/partners/group/GroupSidePanel.tsx:GroupSidePanel]` (default export) — `GroupSidePanel({ open, tab, focus, rounds, members, entries, onTabChange, onClose, embedded = false, }: { embedded?: boolean; open: boolean; tab: PanelTab; focus: TraceFocus | null; rounds: Round[]; members: PartnerGroupMember[]; entries: WhiteboardEntry[]; onTabChange: (tab: PanelTab) => void; onClose: () => void; })`.
- web/components/partners/group/InvocationCard.tsx: `[web/components/partners/group/InvocationCard.tsx:InvocationCard]` (default export) — `InvocationCard({ invocation, busy, showQuestion, onApprove, onReject, }: { invocation: PartnerInvocation; busy: boolean; /** False once the question is published as its own bubble downstream. */ showQuestion: boolean; onApprove: () => void; onReject: () => void; })`.
- web/components/partners/group/PartnerGroupChat.tsx: `[web/components/partners/group/PartnerGroupChat.tsx:PartnerGroupChat]` (default export).
- web/components/partners/group/PartnerSeat.tsx: `[web/components/partners/group/PartnerSeat.tsx:PartnerSeat]` (default export) — `PartnerSeat({ seat, member, onQuote, onOpenTrace, peers, onAskPeer, }: { seat: Seat; member?: PartnerGroupMember; /** Ask this speaker's block to be quoted into the composer. */ onQuote?: (member: PartnerGroupMember | undefined, content: string) => void; /** Reveal this speaker's private reasoning in the side panel. */ onOpenTrace?: () => void; /** Peers this speaker can be asked to engage with, and the handler. */ peers?: PartnerGroupMember[]; onAskPeer?: (targetId: string) => void; })`.
- web/components/partners/group/RoundSummaryAction.tsx: `[web/components/partners/group/RoundSummaryAction.tsx:RoundSummaryAction]` (default export) — `RoundSummaryAction({ members, onSummarize, }: { members: PartnerGroupMember[]; onSummarize: (partnerId: string) => void; })`.
- web/components/partners/group/labels.ts: `[web/components/partners/group/labels.ts:useSeatKindLabel]` — `useSeatKindLabel()`.
- web/components/partners/group/mentions.ts: `[web/components/partners/group/mentions.ts:ResolvedMentions]`; `[web/components/partners/group/mentions.ts:resolveMentions]` — `resolveMentions(text: string, members: PartnerGroupMember[]): ResolvedMentions`; `[web/components/partners/group/mentions.ts:activeMentionQuery]` — `activeMentionQuery(text: string): string | null`; `[web/components/partners/group/mentions.ts:mentionSuggestions]` — `mentionSuggestions(query: string, members: PartnerGroupMember[]): PartnerGroupMember[]`; `[web/components/partners/group/mentions.ts:completeMention]` — `completeMention(text: string, member: PartnerGroupMember): string`.
- `web/components/partners/group/mentions.ts` forwards `export { EVERYONE_TOKENS };`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state.
- web/components/partners/group/outline.ts: `[web/components/partners/group/outline.ts:buildGroupOutline]` — `buildGroupOutline(rounds: Round[]): ChatOutlineEntry[]`.
- web/components/partners/group/useGroupSession.ts: `[web/components/partners/group/useGroupSession.ts:SeatStatus]`; `[web/components/partners/group/useGroupSession.ts:Seat]`; `[web/components/partners/group/useGroupSession.ts:Round]`; `[web/components/partners/group/useGroupSession.ts:useGroupSession]` — `useGroupSession(group: PartnerGroup, sessionKey: string)`.
- web/components/partners/schema-form.tsx: `[web/components/partners/schema-form.tsx:JsonSchema]`; `[web/components/partners/schema-form.tsx:resolveSchemaVariant]` — `resolveSchemaVariant(s: JsonSchema): JsonSchema`; `[web/components/partners/schema-form.tsx:isNullable]` — `isNullable(s: JsonSchema): boolean`; `[web/components/partners/schema-form.tsx:defaultFor]` — `defaultFor(s: JsonSchema): unknown`; `[web/components/partners/schema-form.tsx:SchemaField]` — `SchemaField({ fieldKey, schema, value, onChange, secretFields, path, showSecretFor, toggleSecret, }: { fieldKey: string; schema: JsonSchema; value: unknown; onChange: (next: unknown) => void; secretFields: Set<string>; path: string; showSecretFor: Set<string>; toggleSecret: (path: string) => void; })`.

## Depends on / used by

External imports: `lucide-react`, `next/dynamic`, `react`, `react-i18next`.
Cross-contract implementation dependencies: `web/components/chat/home/TurnNavigator.tsx`, `web/components/common/InlineFileCard.tsx`, `web/components/common/MarkdownRenderer.tsx`, `web/components/common/McpToolGroups.tsx`, `web/features/chat/ChatStateAdapter.tsx`, `web/features/chat/model/protocol.ts`, `web/features/chat/trace/index.ts`, `web/features/knowledge/api/catalog.ts`, `web/hooks/useAuthStatus.ts`, `web/hooks/useChatAutoScroll.ts`, `web/lib/api.ts`, `web/lib/attachment-limits.ts`, `web/lib/chat-export.ts`, `web/lib/chat-outline.ts`, `web/lib/composer-keyboard.ts`, `web/lib/doc-attachments.ts`, `web/lib/file-attachments.ts`, `web/lib/llm-options.ts`, `web/lib/notebook-api.ts`, `web/lib/partner-chat-draft.ts`, `web/lib/partner-groups-api.ts`, `web/lib/partner-session.ts`, `web/lib/partners-api.ts`, `web/lib/reconnecting-websocket.ts`, `web/lib/session-title.ts`, `web/lib/skills-api.ts`, `web/lib/stream.ts`, `web/lib/use-auto-sized-textarea.ts`, `web/lib/use-ime-composing.ts`, `web/lib/workspaces-api.ts`, `web/shared/ui/Tooltip.tsx`.
Observed direct importers: `web/app/(workspace)/partners/[partnerId]/page.tsx`, `web/app/(workspace)/partners/groups/[groupId]/page.tsx`, `web/app/(workspace)/partners/groups/new/page.tsx`, `web/app/(workspace)/partners/new/page.tsx`, `web/app/(workspace)/partners/page.tsx`, `web/components/chat/home/ConsultationTabBody.tsx`, `web/components/chat/home/PartnerSelector.tsx`.

## Invariants

- `[web/components/partners/group/useGroupSession.ts:useGroupSession]` represents transcripts as rounds with stable member seats; persisted and live seats sort by debate pass then group member order. Follow-up Q&A retains chronological order, and only explicit invocation_question/invocation_reply kinds mark follow-ups.
- Session changes retire a prior live turn. History loads before attach/replay; duplicate persisted messages are ignored by event_id. Malformed socket JSON is ignored without tearing down the session. Speaker text uses the same explicit-retraction rule as product chat.
- `[web/components/partners/group/mentions.ts:resolveMentions]` resolves ids/names case-insensitively, supports longest multiword alias, deduplicates targets in member order and exposes unknown tokens as hints; everyone aliases produce an empty target list.

- `[web/components/partners/FaceEditor.tsx:fileToAvatarDataUrl]` has an explicit failure branch: `throw new Error("svg-too-large");`.
- `[web/components/partners/FaceEditor.tsx:fileToAvatarDataUrl]` has an explicit failure branch: `throw new Error("unsupported-type");`.
- `[web/components/partners/FaceEditor.tsx:fileToAvatarDataUrl]` has an explicit failure branch: `throw new Error("file-too-large");`.
- `[web/components/partners/FaceEditor.tsx:fileToAvatarDataUrl]` has an explicit failure branch: `throw new Error("canvas-unavailable");`.

## Side Effects

- Group session opens a reconnecting `/ws/partner-groups/{encoded group id}` socket, reads history, sends attach/content/mention/invocation/summary/cancel/activity frames, stops its socket on cleanup, and maintains local pending-action/stopped-round state. User-requested peer questions auto-approve only the matching pending invocation.
- Channel onboarding/linking/model/assets/soul editors call the API adapters named in Interface and the dependency inventory; those server operations own external channel credentials/runtime changes.


- `web/components/partners/ChannelOnboardingPanel.tsx`: explicit calls to `setInterval`.
- `web/components/partners/ChannelRuntimeStatus.tsx`: explicit calls to `setTimeout`.
- `web/components/partners/FaceEditor.tsx`: explicit calls to `bitmap.close`.
- `web/components/partners/PartnerArchives.tsx`: explicit calls to `requestAnimationFrame`.
- `web/components/partners/PartnerChannels.tsx`: explicit calls to `apiFetch`.
- `web/components/partners/PartnerChat.tsx`: explicit calls to `connection.send`, `requestAnimationFrame`, `window.addEventListener`, `document.addEventListener`, `window.removeEventListener`, `document.removeEventListener`, `connectionRef.current?.send`.
- `web/components/partners/PartnerComposer.tsx`: explicit calls to `requestAnimationFrame`, `window.addEventListener`, `document.addEventListener`, `window.removeEventListener`, `document.removeEventListener`, `setTimeout`.
- `web/components/partners/PartnerLinkModal.tsx`: explicit calls to `setTimeout`.
- `web/components/partners/PartnerModelSelect.tsx`: explicit calls to `document.addEventListener`, `document.removeEventListener`.
- `web/components/partners/WeixinQrLogin.tsx`: explicit calls to `setTimeout`.
- `web/components/partners/group/GroupComposer.tsx`: explicit calls to `requestAnimationFrame`.
- `web/components/partners/group/GroupSessionPicker.tsx`: explicit calls to `document.addEventListener`, `document.removeEventListener`.
- `web/components/partners/group/PartnerGroupChat.tsx`: explicit calls to `setInterval`.
- `web/components/partners/group/useGroupSession.ts`: explicit calls to `socket?.send`, `socketRef.current?.send`, `socket.send`.

## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.

