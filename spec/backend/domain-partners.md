# Partners IM channel domain

## Overview

Partners defines transport-neutral inbound/outbound messages, async bus queues, per-channel schema/path/network/media helpers, registry discovery and concrete IM adapters. Application partner lifecycle, conversation history and LLM execution live in services/partners, linked below.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/partners/__init__.py](../../deeptutor/partners/__init__.py) | Partners — IM-connected companions driven by the DeepTutor chat agent loop. |
| [deeptutor/partners/bus/__init__.py](../../deeptutor/partners/bus/__init__.py) | Message bus module for decoupled channel-agent communication. |
| [deeptutor/partners/bus/events.py](../../deeptutor/partners/bus/events.py) | Event types for the message bus. |
| [deeptutor/partners/bus/queue.py](../../deeptutor/partners/bus/queue.py) | Async message queue for decoupled channel-agent communication. |
| [deeptutor/partners/channels/__init__.py](../../deeptutor/partners/channels/__init__.py) | Chat channels module with plugin architecture. |
| [deeptutor/partners/channels/base.py](../../deeptutor/partners/channels/base.py) | Base channel interface for chat platforms. |
| [deeptutor/partners/channels/dingtalk.py](../../deeptutor/partners/channels/dingtalk.py) | DingTalk/DingDing channel implementation using Stream Mode. |
| [deeptutor/partners/channels/discord.py](../../deeptutor/partners/channels/discord.py) | Discord channel implementation using Discord Gateway websocket. |
| [deeptutor/partners/channels/email.py](../../deeptutor/partners/channels/email.py) | Email channel implementation using IMAP polling + SMTP replies. |
| [deeptutor/partners/channels/feishu.py](../../deeptutor/partners/channels/feishu.py) | Feishu/Lark channel implementation using lark-oapi SDK with WebSocket long connection. |
| [deeptutor/partners/channels/lark_http.py](../../deeptutor/partners/channels/lark_http.py) | Keep-alive HTTP transport for the lark-oapi *sync* client. |
| [deeptutor/partners/channels/manager.py](../../deeptutor/partners/channels/manager.py) | Channel manager for coordinating chat channels. |
| [deeptutor/partners/channels/matrix.py](../../deeptutor/partners/channels/matrix.py) | Matrix (Element) channel — inbound sync + outbound message/media delivery. |
| [deeptutor/partners/channels/mattermost.py](../../deeptutor/partners/channels/mattermost.py) | Mattermost channel implementation using the native v4 WebSocket + REST API. |
| [deeptutor/partners/channels/mochat.py](../../deeptutor/partners/channels/mochat.py) | Mochat channel implementation using Socket.IO with HTTP polling fallback. |
| [deeptutor/partners/channels/msteams.py](../../deeptutor/partners/channels/msteams.py) | Microsoft Teams channel using a tiny built-in HTTP webhook server. |
| [deeptutor/partners/channels/napcat.py](../../deeptutor/partners/channels/napcat.py) | NapCat (OneBot v11) channel for personal QQ accounts, over WebSocket. |
| [deeptutor/partners/channels/qq.py](../../deeptutor/partners/channels/qq.py) | QQ channel implementation using botpy SDK. |
| [deeptutor/partners/channels/registry.py](../../deeptutor/partners/channels/registry.py) | Auto-discovery for built-in channel modules and external plugins. |
| [deeptutor/partners/channels/slack.py](../../deeptutor/partners/channels/slack.py) | Slack channel implementation using Socket Mode. |
| [deeptutor/partners/channels/telegram.py](../../deeptutor/partners/channels/telegram.py) | Telegram channel implementation using python-telegram-bot. |
| [deeptutor/partners/channels/wecom.py](../../deeptutor/partners/channels/wecom.py) | WeCom (Enterprise WeChat) channel implementation using wecom_aibot_sdk. |
| [deeptutor/partners/channels/weixin.py](../../deeptutor/partners/channels/weixin.py) | Personal WeChat (微信) channel using HTTP long-poll API. |
| [deeptutor/partners/channels/weixin_qr.py](../../deeptutor/partners/channels/weixin_qr.py) | The personal-WeChat QR login exchange, with no channel attached. |
| [deeptutor/partners/channels/whatsapp.py](../../deeptutor/partners/channels/whatsapp.py) | WhatsApp channel implementation using Node.js bridge. |
| [deeptutor/partners/channels/zulip.py](../../deeptutor/partners/channels/zulip.py) | Zulip channel implementation using event queue API. |
| [deeptutor/partners/config/__init__.py](../../deeptutor/partners/config/__init__.py) | Configuration module for Partners channels. |
| [deeptutor/partners/config/paths.py](../../deeptutor/partners/config/paths.py) | Path helpers for the Partners data tree (``data/partners/``). |
| [deeptutor/partners/config/schema.py](../../deeptutor/partners/config/schema.py) | Configuration schema — Pydantic models for partner channels. |
| [deeptutor/partners/helpers.py](../../deeptutor/partners/helpers.py) | Utility functions shared by the partner channel layer. |
| [deeptutor/partners/network.py](../../deeptutor/partners/network.py) | Network security utilities for partner channels — SSRF protection. |
| [deeptutor/partners/transcription.py](../../deeptutor/partners/transcription.py) | Voice transcription provider using Groq. |

## Interface

- `class InboundMessage()` [deeptutor/partners/bus/events.py:InboundMessage] — Message received from a chat channel.
- `class OutboundMessage()` [deeptutor/partners/bus/events.py:OutboundMessage] — Message to send to a chat channel.
- `class MessageBus()` [deeptutor/partners/bus/queue.py:MessageBus] — Async message bus that decouples chat channels from the agent core. Channels push messages to the inbound queue, and the agent processes them and pushes responses to the outbound queue.
- `constructing_for(partner_id: str)` [deeptutor/partners/channels/base.py:constructing_for] — Mark whose channel is being built, so ``__init__`` can resolve paths.
- `class BaseChannel(ABC)` [deeptutor/partners/channels/base.py:BaseChannel] — Abstract base class for chat channel implementations. Each channel (Telegram, Discord, etc.) should implement this interface to integrate with the TutorBot message bus.
- `async deliver_outbound(channel: BaseChannel, msg: OutboundMessage) -> None` [deeptutor/partners/channels/base.py:deliver_outbound] — Apply the shared stream/final delivery contract at either partner router.
- `class NanobotDingTalkHandler(CallbackHandler)` [deeptutor/partners/channels/dingtalk.py:NanobotDingTalkHandler] — Standard DingTalk Stream SDK Callback Handler. Parses incoming messages and forwards them to the Nanobot channel.
- `class DingTalkConfig(DeliveryOverrides)` [deeptutor/partners/channels/dingtalk.py:DingTalkConfig] — DingTalk channel configuration using Stream mode.
- `class DingTalkChannel(BaseChannel)` [deeptutor/partners/channels/dingtalk.py:DingTalkChannel] — DingTalk channel using Stream Mode. Uses WebSocket to receive events via `dingtalk-stream` SDK. Uses direct HTTP API to send messages (SDK is mainly for receiving). Supports both private (1:1) and group chats. Group chat_id is stored with a "group:" prefix to route replies back.
- `class DiscordConfig(DeliveryOverrides, StreamingSupport)` [deeptutor/partners/channels/discord.py:DiscordConfig] — Discord channel configuration.
- `class DiscordChannel(BaseChannel)` [deeptutor/partners/channels/discord.py:DiscordChannel] — Discord channel using Gateway websocket.
- `class EmailConfig(DeliveryOverrides)` [deeptutor/partners/channels/email.py:EmailConfig] — Email channel configuration (IMAP inbound + SMTP outbound).
- `class EmailChannel(BaseChannel)` [deeptutor/partners/channels/email.py:EmailChannel] — Email channel. Inbound: - Poll IMAP mailbox for unread messages. - Convert each message into an inbound event. Outbound: - Send responses via SMTP back to the sender address.
- `class FeishuConfig(DeliveryOverrides, StreamingSupport)` [deeptutor/partners/channels/feishu.py:FeishuConfig] — Feishu/Lark channel configuration using WebSocket long connection.
- `class FeishuChannel(BaseChannel)` [deeptutor/partners/channels/feishu.py:FeishuChannel] — Feishu/Lark channel using WebSocket long connection. Uses WebSocket to receive events - no public IP or webhook required. Requires: - App ID and App Secret from Feishu Open Platform - Bot capability enabled - Event subscription enabled (im.message.receive_v1)
- `install_keep_alive() -> bool` [deeptutor/partners/channels/lark_http.py:install_keep_alive] — Route lark-oapi's sync HTTP calls through reusable connections. Idempotent; returns False when the SDK (or the expected internals) are unavailable, in which case the SDK keeps its per-call behaviour.
- `coalesce_stream_deltas(bus: Any, first_msg: OutboundMessage) -> tuple[OutboundMessage, list[OutboundMessage]]` [deeptutor/partners/channels/manager.py:coalesce_stream_deltas] — Merge consecutive ``_stream_delta`` messages for the same stream segment. Shared by the channel dispatcher and the partner outbound router so both keep the same delivery contract: an LLM that generates faster than the channel can post must not turn every token into its own API call. Returns: tupl...
- `coalesce_progress_messages(bus: Any, first_msg: OutboundMessage) -> tuple[OutboundMessage, list[OutboundMessage]]` [deeptutor/partners/channels/manager.py:coalesce_progress_messages] — Merge consecutive progress messages that are already queued together. Narration rounds and tool hints become separate messages, which is what a reader wants while the channel keeps up. When the model outruns the channel they instead pile up in the queue, and every one of them costs a blocking API...
- `async send_with_retry(channel: BaseChannel, msg: OutboundMessage, *, max_attempts: int=3, retry_delays: tuple[float, ...]=_SEND_RETRY_DELAYS) -> None` [deeptutor/partners/channels/manager.py:send_with_retry] — Send a message with retry on failure using exponential backoff. Note: CancelledError is re-raised to allow graceful shutdown.
- `class ChannelManager()` [deeptutor/partners/channels/manager.py:ChannelManager] — Manages chat channels and coordinates message routing. Responsibilities: - Initialize enabled channels (Telegram, WhatsApp, etc.) - Start/stop channels - Route outbound messages with retry, duplicate suppression and stream-delta coalescing
- `class MatrixConfig(DeliveryOverrides)` [deeptutor/partners/channels/matrix.py:MatrixConfig] — Matrix (Element) channel configuration.
- `class MatrixChannel(BaseChannel)` [deeptutor/partners/channels/matrix.py:MatrixChannel] — Matrix (Element) channel using long-polling sync.
- `class MattermostConfig(DeliveryOverrides)` [deeptutor/partners/channels/mattermost.py:MattermostConfig] — Mattermost channel configuration.
- `class MattermostChannel(BaseChannel)` [deeptutor/partners/channels/mattermost.py:MattermostChannel] — Mattermost channel using the native v4 WebSocket event stream.
- `class MochatBufferedEntry()` [deeptutor/partners/channels/mochat.py:MochatBufferedEntry] — Buffered inbound entry for delayed dispatch.
- `class DelayState()` [deeptutor/partners/channels/mochat.py:DelayState] — Per-target delayed message state.
- `class MochatTarget()` [deeptutor/partners/channels/mochat.py:MochatTarget] — Outbound target resolution result.
- `normalize_mochat_content(content: Any) -> str` [deeptutor/partners/channels/mochat.py:normalize_mochat_content] — Normalize content payload to text.
- `resolve_mochat_target(raw: str) -> MochatTarget` [deeptutor/partners/channels/mochat.py:resolve_mochat_target] — Resolve id and target kind from user-provided target string.
- `extract_mention_ids(value: Any) -> list[str]` [deeptutor/partners/channels/mochat.py:extract_mention_ids] — Extract mention ids from heterogeneous mention payload.
- `resolve_was_mentioned(payload: dict[str, Any], agent_user_id: str) -> bool` [deeptutor/partners/channels/mochat.py:resolve_was_mentioned] — Resolve mention state from payload metadata and text fallback.
- `resolve_require_mention(config: MochatConfig, session_id: str, group_id: str) -> bool` [deeptutor/partners/channels/mochat.py:resolve_require_mention] — Resolve mention requirement for group/panel conversations.
- `build_buffered_body(entries: list[MochatBufferedEntry], is_group: bool) -> str` [deeptutor/partners/channels/mochat.py:build_buffered_body] — Build text body from one or more buffered entries.
- `parse_timestamp(value: Any) -> int | None` [deeptutor/partners/channels/mochat.py:parse_timestamp] — Parse event timestamp to epoch milliseconds.
- `class MochatMentionConfig(Base)` [deeptutor/partners/channels/mochat.py:MochatMentionConfig] — Mochat mention behavior configuration.
- `class MochatGroupRule(Base)` [deeptutor/partners/channels/mochat.py:MochatGroupRule] — Mochat per-group mention requirement.
- `class MochatConfig(DeliveryOverrides)` [deeptutor/partners/channels/mochat.py:MochatConfig] — Mochat channel configuration.
- `class MochatChannel(BaseChannel)` [deeptutor/partners/channels/mochat.py:MochatChannel] — Mochat channel using socket.io with fallback polling workers.
- `class MSTeamsConfig(DeliveryOverrides)` [deeptutor/partners/channels/msteams.py:MSTeamsConfig] — Microsoft Teams channel configuration.
- `class ConversationRef()` [deeptutor/partners/channels/msteams.py:ConversationRef] — Minimal stored conversation reference for replies.
- `class MSTeamsChannel(BaseChannel)` [deeptutor/partners/channels/msteams.py:MSTeamsChannel] — Microsoft Teams channel (DM-first MVP).
- `class NapcatConfig(DeliveryOverrides)` [deeptutor/partners/channels/napcat.py:NapcatConfig] — NapCat (OneBot v11) channel configuration.
- `class NapcatChannel(BaseChannel)` [deeptutor/partners/channels/napcat.py:NapcatChannel] — NapCat / OneBot v11 channel.
- `class QQConfig(DeliveryOverrides)` [deeptutor/partners/channels/qq.py:QQConfig] — QQ channel configuration using botpy SDK.
- `class QQChannel(BaseChannel)` [deeptutor/partners/channels/qq.py:QQChannel] — QQ channel using botpy SDK with WebSocket connection.
- `class NotAChannelModule(Exception)` [deeptutor/partners/channels/registry.py:NotAChannelModule] — The module imported fine but defines no channel. Distinct from :class:`ImportError` on purpose. A channel whose *import* fails is a real channel with a missing optional dependency, and the UI should say so; a module with no channel in it is a helper (e.g. a shared protocol implementation) that wa...
- `discover_channel_names() -> list[str]` [deeptutor/partners/channels/registry.py:discover_channel_names] — Return all built-in channel module names by scanning the package (zero imports).
- `load_channel_class(module_name: str) -> type[BaseChannel]` [deeptutor/partners/channels/registry.py:load_channel_class] — Import *module_name* and return the first BaseChannel subclass found.
- `discover_plugins() -> dict[str, type[BaseChannel]]` [deeptutor/partners/channels/registry.py:discover_plugins] — Discover external channel plugins registered via entry_points.
- `discover_all() -> dict[str, type[BaseChannel]]` [deeptutor/partners/channels/registry.py:discover_all] — Return all channels: built-in (pkgutil) merged with external (entry_points). Built-in channels take priority — an external plugin cannot shadow a built-in name.
- `discover_all_with_errors() -> tuple[dict[str, type[BaseChannel]], dict[str, str]]` [deeptutor/partners/channels/registry.py:discover_all_with_errors] — Like :func:`discover_all`, but also report channels that failed to load. Returns ``(channels, errors)`` where ``errors`` maps each unloadable built-in channel name to its import error message (typically a missing optional dependency). Surfacing these keeps "why is X missing from the UI?" diagnosa...
- `class SlackDMConfig(Base)` [deeptutor/partners/channels/slack.py:SlackDMConfig] — Slack DM policy configuration.
- `class SlackConfig(DeliveryOverrides)` [deeptutor/partners/channels/slack.py:SlackConfig] — Slack channel configuration.
- `class SlackChannel(BaseChannel)` [deeptutor/partners/channels/slack.py:SlackChannel] — Slack channel using Socket Mode.
- `class TelegramChatPolicy(Base)` [deeptutor/partners/channels/telegram.py:TelegramChatPolicy] — Per-chat inbound response policy.
- `class TelegramConfig(DeliveryOverrides, StreamingSupport)` [deeptutor/partners/channels/telegram.py:TelegramConfig] — Telegram channel configuration.
- `class TelegramChannel(BaseChannel)` [deeptutor/partners/channels/telegram.py:TelegramChannel] — Telegram channel using long polling. Simple and reliable - no webhook/public IP needed.
- `class WecomConfig(DeliveryOverrides)` [deeptutor/partners/channels/wecom.py:WecomConfig] — WeCom (Enterprise WeChat) AI Bot channel configuration.
- `class WecomChannel(BaseChannel)` [deeptutor/partners/channels/wecom.py:WecomChannel] — WeCom (Enterprise WeChat) channel using WebSocket long connection. Uses WebSocket to receive events - no public IP or webhook required. Requires: - Bot ID and Secret from WeCom AI Bot platform
- `class WeixinConfig(DeliveryOverrides)` [deeptutor/partners/channels/weixin.py:WeixinConfig] — Personal WeChat channel configuration.
- `class WeixinChannel(BaseChannel)` [deeptutor/partners/channels/weixin.py:WeixinChannel] — Personal WeChat channel using HTTP long-poll. Connects to ilinkai.weixin.qq.com API to receive and send personal WeChat messages. Authentication is via QR code login which produces a bot token.
- `class QrCode()` [deeptutor/partners/channels/weixin_qr.py:QrCode] — A freshly issued login code: the id to poll, and what to render.
- `class QrOutcome()` [deeptutor/partners/channels/weixin_qr.py:QrOutcome] — What one poll of a login code means. ``base_url`` (on confirmation) and ``poll_base_url`` (on redirect) are separate on purpose: WeChat can move a *pending* login to another host mid-flight, and can also hand back a different host to use for the session once it succeeds. Collapsing them loses one...
- `qr_headers(*, client_version: int, route_tag: str='') -> dict[str, str]` [deeptutor/partners/channels/weixin_qr.py:qr_headers] — Headers for the unauthenticated half of the exchange. No ``Authorization``: obtaining the token is the point of these calls.
- `normalize_host(value: str) -> str` [deeptutor/partners/channels/weixin_qr.py:normalize_host] — A redirect host as an absolute base URL (WeChat may omit the scheme).
- `interpret_status(payload: Any) -> QrOutcome` [deeptutor/partners/channels/weixin_qr.py:interpret_status] — Read one ``get_qrcode_status`` body. Two non-obvious outcomes, kept apart because callers must act differently: * a confirmation carrying no token is ``error`` — the login is over and failed. Trusting ``status`` alone would store an empty token and fail later, far from the cause. * a status this ...
- `async fetch_qr_code(client: httpx.AsyncClient, base_url: str, *, client_version: int, route_tag: str='') -> QrCode` [deeptutor/partners/channels/weixin_qr.py:fetch_qr_code] — Ask WeChat for a login code to display.
- `async poll_qr_code(client: httpx.AsyncClient, base_url: str, qrcode_id: str, *, client_version: int, route_tag: str='') -> QrOutcome` [deeptutor/partners/channels/weixin_qr.py:poll_qr_code] — Poll a login code once and say what it means.
- `is_retryable_poll_error(err: Exception) -> bool` [deeptutor/partners/channels/weixin_qr.py:is_retryable_poll_error] — Transport hiccups and 5xx are worth another poll; 4xx are not.
- `class WhatsAppConfig(DeliveryOverrides)` [deeptutor/partners/channels/whatsapp.py:WhatsAppConfig] — WhatsApp channel configuration.
- `class WhatsAppChannel(BaseChannel)` [deeptutor/partners/channels/whatsapp.py:WhatsAppChannel] — WhatsApp channel that connects to a Node.js bridge. The bridge uses @whiskeysockets/baileys to handle the WhatsApp Web protocol. Communication between Python and Node.js is via WebSocket.
- `class ZulipConfig(DeliveryOverrides)` [deeptutor/partners/channels/zulip.py:ZulipConfig].
- `class ZulipChannel(BaseChannel)` [deeptutor/partners/channels/zulip.py:ZulipChannel].
- `get_data_dir() -> Path` [deeptutor/partners/config/paths.py:get_data_dir].
- `get_runtime_subdir(name: str) -> Path` [deeptutor/partners/config/paths.py:get_runtime_subdir].
- `get_media_dir(channel: str | None=None) -> Path` [deeptutor/partners/config/paths.py:get_media_dir] — Shared media download dir used by channel implementations.
- `get_partner_dir(partner_id: str) -> Path` [deeptutor/partners/config/paths.py:get_partner_dir] — data/partners/{partner_id}/ — config, sessions, and workspace.
- `get_partner_workspace(partner_id: str) -> Path` [deeptutor/partners/config/paths.py:get_partner_workspace] — The partner's scope root (chat user-workspace layout lives below it).
- `get_partner_sessions_dir(partner_id: str) -> Path` [deeptutor/partners/config/paths.py:get_partner_sessions_dir].
- `get_partner_media_dir(partner_id: str, channel: str | None=None) -> Path` [deeptutor/partners/config/paths.py:get_partner_media_dir].
- `get_partner_channel_dir(partner_id: str, channel: str) -> Path` [deeptutor/partners/config/paths.py:get_partner_channel_dir] — Private runtime state for one channel of one partner. Nested under ``channels/`` so a channel name can never collide with the partner dir's own entries (``workspace``, ``sessions``, ``users``, ...).
- `get_partner_user_dir(partner_id: str, user_id: str) -> Path` [deeptutor/partners/config/paths.py:get_partner_user_dir] — Private relationship state for one user interacting with a partner.
- `get_partner_user_workspace(partner_id: str, user_id: str) -> Path` [deeptutor/partners/config/paths.py:get_partner_user_workspace] — Per-user partner workspace used for relationship memory.
- `get_partner_user_sessions_dir(partner_id: str, user_id: str) -> Path` [deeptutor/partners/config/paths.py:get_partner_user_sessions_dir] — Per-user conversation history for an assigned partner.
- `class Base(BaseModel)` [deeptutor/partners/config/schema.py:Base] — Base model that accepts both camelCase and snake_case keys.
- `class DeliveryOverrides(Base)` [deeptutor/partners/config/schema.py:DeliveryOverrides] — Per-channel delivery switches.
- `class StreamingSupport(Base)` [deeptutor/partners/config/schema.py:StreamingSupport] — Opt-in live streaming for channels that can edit messages in place.
- `class ChannelsConfig(Base)` [deeptutor/partners/config/schema.py:ChannelsConfig] — Configuration for chat channels. Built-in and plugin channel configs are stored as extra fields (dicts). Each channel parses its own config in __init__.
- `detect_image_mime(data: bytes) -> str | None` [deeptutor/partners/helpers.py:detect_image_mime] — Detect image MIME type from magic bytes, ignoring file extension.
- `ensure_dir(path: Path) -> Path` [deeptutor/partners/helpers.py:ensure_dir] — Ensure directory exists, return it.
- `timestamp() -> str` [deeptutor/partners/helpers.py:timestamp] — Current ISO timestamp.
- `safe_filename(name: str) -> str` [deeptutor/partners/helpers.py:safe_filename] — Replace unsafe path / control characters; ``.`` / ``..`` become empty.
- `split_message(content: str, max_len: int=2000) -> list[str]` [deeptutor/partners/helpers.py:split_message] — Split content into chunks within max_len, preferring line breaks. Args: content: The text content to split. max_len: Maximum length per chunk (default 2000 for Discord compatibility). Returns: List of message chunks, each within max_len.
- `split_markdown_table_row(line: str) -> list[str]` [deeptutor/partners/helpers.py:split_markdown_table_row] — Split one Markdown pipe-table row into stripped cells. Strips exactly one leading and one trailing pipe so leading/trailing empty cells (``|| a |`` / ``| a ||``) survive — ``str.strip("|")`` would collapse them and shift every column.
- `is_markdown_table_separator_row(cells: list[str]) -> bool` [deeptutor/partners/helpers.py:is_markdown_table_separator_row] — True if *cells* look like a markdown table separator row. An all-empty row is not a separator (`all([])` would otherwise be True).
- `convert_markdown_table_to_labeled_rows(table_text: str) -> str` [deeptutor/partners/helpers.py:convert_markdown_table_to_labeled_rows] — Convert a Markdown pipe table to labeled rows (for Slack-style text). Empty cells are kept so blank columns are not dropped.
- `validate_url_target(url: str, *, allow_loopback: bool=False) -> tuple[bool, str]` [deeptutor/partners/network.py:validate_url_target] — Validate a URL is safe to fetch: scheme, hostname, and resolved IPs. ``allow_loopback`` is intentionally narrow: it only permits literal loopback hosts (localhost, 127.0.0.0/8, ::1) when every resolved address is loopback. It does not allow RFC1918, link-local, metadata, or public DNS names that ...
- `class GroqTranscriptionProvider()` [deeptutor/partners/transcription.py:GroqTranscriptionProvider] — Voice transcription provider using Groq's Whisper API. Groq offers extremely fast transcription with a generous free tier.
- `async start(self) -> None` [deeptutor/partners/channels/base.py:BaseChannel.start] — Start the channel and begin listening for messages. This should be a long-running async task that: 1. Connects to the chat platform 2. Listens for incoming messages 3. Forwards messages to the bus via _handle_message()
- `async stop(self) -> None` [deeptutor/partners/channels/base.py:BaseChannel.stop] — Stop the channel and clean up resources.
- `async send(self, msg: OutboundMessage) -> None` [deeptutor/partners/channels/base.py:BaseChannel.send] — Send a message through this channel. Args: msg: The message to send. Implementations should raise on delivery failure so the channel manager can apply the retry policy in one place.
- `async process(self, message: CallbackMessage)` [deeptutor/partners/channels/dingtalk.py:NanobotDingTalkHandler.process] — Process incoming stream message.
- `async start(self) -> None` [deeptutor/partners/channels/dingtalk.py:DingTalkChannel.start] — Start the DingTalk bot with Stream Mode.
- `async stop(self) -> None` [deeptutor/partners/channels/dingtalk.py:DingTalkChannel.stop] — Stop the DingTalk bot.
- `async send(self, msg: OutboundMessage) -> None` [deeptutor/partners/channels/dingtalk.py:DingTalkChannel.send] — Send a message through DingTalk.
- `async start(self) -> None` [deeptutor/partners/channels/discord.py:DiscordChannel.start] — Start the Discord gateway connection.
- `async stop(self) -> None` [deeptutor/partners/channels/discord.py:DiscordChannel.stop] — Stop the Discord channel.
- `async send(self, msg: OutboundMessage) -> None` [deeptutor/partners/channels/discord.py:DiscordChannel.send] — Send a message through Discord REST API, including file attachments.
- `async start(self) -> None` [deeptutor/partners/channels/email.py:EmailChannel.start] — Start polling IMAP for inbound emails.
- `async stop(self) -> None` [deeptutor/partners/channels/email.py:EmailChannel.stop] — Stop polling loop.
- `async send(self, msg: OutboundMessage) -> None` [deeptutor/partners/channels/email.py:EmailChannel.send] — Send email via SMTP.
- `async start(self) -> None` [deeptutor/partners/channels/feishu.py:FeishuChannel.start] — Start the Feishu bot with WebSocket long connection.
- `async stop(self) -> None` [deeptutor/partners/channels/feishu.py:FeishuChannel.stop] — Stop the Feishu bot and release its WebSocket long connection. Notice: lark.ws.Client does not expose stop; the listener loop is ended by cancelling the SDK's pending tasks and closing its connection, so a reload does not leave a second listener subscribed to the same app. Reference: https://gith...
- `async send(self, msg: OutboundMessage) -> None` [deeptutor/partners/channels/feishu.py:FeishuChannel.send] — Send a message through Feishu, including media (images/files) if present.
- `async start(self) -> None` [deeptutor/partners/channels/matrix.py:MatrixChannel.start] — Start Matrix client and begin sync loop.
- `async stop(self) -> None` [deeptutor/partners/channels/matrix.py:MatrixChannel.stop] — Stop the Matrix channel with graceful sync shutdown.
- `async send(self, msg: OutboundMessage) -> None` [deeptutor/partners/channels/matrix.py:MatrixChannel.send] — Send outbound content; clear typing for non-progress messages.
- `async start(self) -> None` [deeptutor/partners/channels/mattermost.py:MattermostChannel.start] — Connect to the Mattermost WebSocket, reconnecting on drop.
- `async stop(self) -> None` [deeptutor/partners/channels/mattermost.py:MattermostChannel.stop] — Stop the channel and release the WebSocket + HTTP client.
- `async send(self, msg: OutboundMessage) -> None` [deeptutor/partners/channels/mattermost.py:MattermostChannel.send] — Send a message through Mattermost, threading and uploading as needed. Raises on text-post failure so the channel manager's retry policy applies; per-file upload failures stay best-effort.
- `async start(self) -> None` [deeptutor/partners/channels/mochat.py:MochatChannel.start] — Start Mochat channel workers and websocket connection.
- `async stop(self) -> None` [deeptutor/partners/channels/mochat.py:MochatChannel.stop] — Stop all workers and clean up resources.
- `async send(self, msg: OutboundMessage) -> None` [deeptutor/partners/channels/mochat.py:MochatChannel.send] — Send outbound message to session or panel.
- `async start(self) -> None` [deeptutor/partners/channels/msteams.py:MSTeamsChannel.start] — Start the Teams webhook listener.
- `async stop(self) -> None` [deeptutor/partners/channels/msteams.py:MSTeamsChannel.stop] — Stop the channel.
- `async send(self, msg: OutboundMessage) -> None` [deeptutor/partners/channels/msteams.py:MSTeamsChannel.send] — Send a plain text reply into an existing Teams conversation. Raises on delivery failure so the channel manager's retry policy applies.
- `async start(self) -> None` [deeptutor/partners/channels/napcat.py:NapcatChannel.start].
- `async stop(self) -> None` [deeptutor/partners/channels/napcat.py:NapcatChannel.stop].

### Complete concrete channel inventory

All **16** concrete BaseChannel adapters are listed. Discovery scans modules without importing them, then finds a BaseChannel subclass; helper modules `lark_http` and `weixin_qr` raise NotAChannelModule and never become UI channels. External `deeptutor.partners.channels` entry points are merged with builtin names winning. ImportError is retained as an unavailable dependency reason, not silently equated with a nonchannel helper. [deeptutor/partners/channels/registry.py:discover_all_with_errors]

| Channel | Authentication/setup | Receive/deliver/lifecycle | State/storage boundary |
| --- | --- | --- | --- |
| `dingtalk` [deeptutor/partners/channels/dingtalk.py:DingTalkChannel] | client_id + client_secret authenticate Stream SDK; outbound OAuth access token cached with expiry margin. | SDK callback parses text/recognition into sender and private/group conversation; group replies use group: routing. start reconnects after SDK exit; stop closes HTTP and cancels retained message tasks. | In-memory access token/chat/background task state; reads/uploads explicit media references. No channel account file is declared. |
| `discord` [deeptutor/partners/channels/discord.py:DiscordChannel] | Bot token authenticates gateway identification and REST calls. | Gateway WebSocket loop with heartbeat/reconnect; group mention/open policy plus sender allowlist; stop cancels heartbeat/typing and closes WebSocket/HTTP. | Downloaded attachments under partner media directory; gateway/session/dedup/typing caches in memory. |
| `email` [deeptutor/partners/channels/email.py:EmailChannel] | IMAP username/password and SMTP username/password; SSL/TLS flags configure transport. consent_granted must be true for BOTH polling and sending. | Polls unread IMAP via asyncio.to_thread with at least five-second interval; converts messages to bus. SMTP replies retain subject and message threading; auto_reply_enabled controls replies and force_send can override it. stop clears running flag. | Can mark source mail seen (mark_seen). Tracks last subjects/message ids in memory; no local account-state file declared. |
| `feishu` [deeptutor/partners/channels/feishu.py:FeishuChannel] | app_id + app_secret; optional encrypt_key/verification_token passed to SDK dispatcher; selectable Feishu/Lark domain. | SDK WebSocket runs in dedicated thread/event loop; HTTP SDK uses keep-alive helper. Group mention/open policy, card actions and reaction handlers feed loop. stop requests SDK-task/socket shutdown and joins thread, then cleans reaction/model-picker state. | Downloaded media under partner media directory; stream/reaction/card/model-picker state in memory. lark_http owns shared HTTP transport pooling. |
| `matrix` [deeptutor/partners/channels/matrix.py:MatrixChannel] | homeserver + user_id + access_token + device_id; optional E2EE requires matrix-nio encryption dependencies/libolm. | AsyncClient sync task, callbacks and group open/mention/allowlist policy. stop asks sync to stop, waits bounded grace then cancels, closes client. | matrix-nio store below partner channel state_dir retains sync tokens and encryption store. Empty device_id or failed load can replay messages after restart; attachments saved under partner media directory. |
| `mattermost` [deeptutor/partners/channels/mattermost.py:MattermostChannel] | server_url + bot_token; HTTP Bearer and WebSocket authentication; verify_ssl controls TLS checking. | Resolves own identity before listening to skip echo/recognize mentions; reconnecting WebSocket event loop; group mention/open gate and sender allowlist. stop closes socket and HTTP. | Downloads attachments under partner media directory; identity/dedup/typing state in memory. |
| `mochat` [deeptutor/partners/channels/mochat.py:MochatChannel] | claw_token authenticates API/socket connection. | Refreshes configured/discovered targets, prefers socket client then fallback workers; periodic refresh task. stop cancels refresh/fallback/delay workers, disconnects socket and saves cursors before closing HTTP. | partner channel state_dir/session_cursors.json persists session cursors; target/subscription/delay state in memory. |
| `msteams` [deeptutor/partners/channels/msteams.py:MSTeamsChannel] | app_id + app_password acquire Bot Framework OAuth token; inbound auth validates RS256 JWT, app audience, api.botframework.com issuer, required exp/nbf/iss/aud; serviceUrl is compared only when both JWT claim and activity URL are nonempty. validate_inbound_auth can explicitly disable that validation. | ThreadingHTTPServer accepts configured webhook path, rejects invalid payload/auth then schedules activity on main loop. Activity handling accepts personal/empty conversationType only (DM-only), ignoring group/channel traffic. stop shuts down server/thread and closes HTTP; outbound uses stored conversation reference. | Partner channel directory stores msteams_conversations.json, metadata JSON and lock file; guarded merge/pruning and atomic writes protect references. Access token/JWKS caches in memory. |
| `napcat` [deeptutor/partners/channels/napcat.py:NapcatChannel] | ws_url and optional access_token sent as Authorization Bearer to OneBot WebSocket. | Validates get_login_info echo before normal dispatch; message/notice background tasks, per-group mention/open overrides, bounded reconnect backoff. stop closes socket/HTTP, fails pending action futures and cancels tasks. | Images downloaded under partner media directory; action echo futures, login identity and recent message ids in memory. |
| `qq` [deeptutor/partners/channels/qq.py:QQChannel] | app_id + secret authenticate botpy SDK. | botpy C2C/direct/group-at events forward to common allowlist/bus; reconnect loop; plain/Markdown outbound increments msg_seq with origin msg_id; stop closes SDK client. | Bounded processed-id queue, chat-type cache and msg_seq in memory; no channel account-state file declared. |
| `slack` [deeptutor/partners/channels/slack.py:SlackChannel] | bot_token + app_token; only mode=socket supported; auth_test resolves bot identity, bounded WebSocket connect timeout. | Socket Mode requests acknowledged and parsed; DM config, group mention/open/allowlist policy plus sender checks; stop closes socket client. | Thread/session routing and identity/seen state in memory; SDK owns network connection. No local account-state file declared. |
| `telegram` [deeptutor/partners/channels/telegram.py:TelegramChannel] | Bot token and optional proxy; python-telegram-bot uses separate outbound and getUpdates pools. | Long polling accepts message updates and drops pending updates at startup. Group policy/per-chat override and legacy numeric-id\|username allowlist matching apply. stop cancels typing/media-group tasks and stops updater/application. | Downloads photo/audio/documents under partner media directory; stream/media-group/thread/typing buffers in memory. |
| `wecom` [deeptutor/partners/channels/wecom.py:WecomChannel] | bot_id + secret authenticate wecom_aibot_sdk WebSocket. | Infinite-reconnect SDK with connected/authenticated/disconnected/error state; text/image/voice/file/mixed callbacks; stop disconnects. Sends use saved chat frame and reply_stream(finish=True). | Decrypts downloaded media through SDK into partner media directory; bounded processed-message and chat-frame LRU caches in memory. |
| `weixin` [deeptutor/partners/channels/weixin.py:WeixinChannel] | Manual token or previously WebUI-QR-onboarded token; Bearer AuthorizationType=ilink_bot_token. Startup without token yields action_required and does not start terminal QR login. | iLink long-poll with retry/backoff and session pauses; replies require per-user context_token and can refresh stale context. stop cancels typing/poll, closes HTTP and saves state. | Channel state_dir (or explicit configured override)/account.json stores account token/base URL plus poll cursor/context tokens. Media downloads under partner media directory. weixin_qr helper is stateless; its caller owns saving confirmed login. |
| `whatsapp` [deeptutor/partners/channels/whatsapp.py:WhatsAppChannel] | bridge_url with optional bridge_token auth frame; actual WhatsApp login/session is owned by external bridge. | Reconnects WebSocket bridge, routes bridge message/status/QR events into bus/setup state; stop closes connection and publishes disconnected state. | Connection/setup state in memory; bridge-owned account/session persistence is outside this repository adapter. |
| `zulip` [deeptutor/partners/channels/zulip.py:ZulipChannel] | site + bot email + api_key authenticate SDK; validates bot profile before listening. | Event-queue API in listener thread, optional stream subscription, group mention/open gate, id\|email allowlist. stop cancels typing, deregisters event queue and joins listener thread. | Downloads uploads under partner media directory; event queue/cursors/dedup/recipient map in memory, not a declared durable channel file. |

### Common lifecycle, delivery and identity

`[deeptutor/partners/channels/manager.py:ChannelManager]` instantiates enabled configured sections inside `constructing_for(partner_id)`, records unavailable/action_required/error status without exposing credentials, resolves per-channel send_progress/send_tool_hints (snake/camel aliases), and skips an explicitly empty allow_from. start_all launches dispatcher and channel tasks; stop_all cancels dispatcher then stops each channel independently. A running listener is not proof that external authentication succeeded; channel-owned setup revisions preserve more precise states.

`[deeptutor/partners/channels/base.py:BaseChannel._handle_message]` applies sender permission before publishing InboundMessage. Default session identity is `channel:chat_id`, with an explicit session_key_override for threads. In-app actor is a private CurrentUser field and transport messages normally leave it unset. Streaming is requested only when config enables streaming, subclass overrides send_delta and send_progress remains enabled.

`[deeptutor/partners/channels/base.py:deliver_outbound]` distinguishes `_stream_delta`/`_stream_end` from buffered finals and `_streamed` confirmation/fallback. Buffers must distinguish `_stream_id`. Manager coalesces consecutive compatible deltas without crossing stream boundaries and suppresses whitespace-normalized duplicate final content (`" ".join(content.split())`) only for a known origin message id. send_with_retry defaults to three attempts with delays 1, 2 (the next configured delay is 4); cancellation propagates and exhausted failures are logged, not re-raised. Progress and tool-hint switches are evaluated independently.

The bus is an in-memory pair of asyncio queues, not the durable history store. publish_outbound stamps monotonic `_enqueued_at`; try_consume_outbound provides nonblocking lookahead for coalescing. [deeptutor/partners/bus/queue.py:MessageBus]

### Path ownership

`[deeptutor/partners/config/paths.py:_base_dir]` anchors paths to **get_admin_path_service().workspace_root / partners**, never the active synthetic partner scope. Under normal default PathService this is runtime-home/data/partners. partner_id gives its config/session/workspace root; `channels/<channel>` isolates account identity/poll cursors; `media/<channel>` isolates downloaded files. `users/<safe-account-id>/workspace` and sessions hold private relationships for assigned users. `_account_segment` fails closed unless the id matches `[A-Za-z0-9_-]{1,64}`. Helpers call ensure_dir and therefore create directories even during path resolution. Explicit Weixin state_dir override is an adapter escape hatch described above.

Global deployment credentials are not reproduced here. This source analysis read config field declarations only, not runtime configuration, tokens, messages or downloaded media. Application lifecycle and durable conversation history are specified by [Partners service](services/partners.md).

### IM execution versus durable application admission

[deeptutor/services/partners/runtime.py:PartnerRunner.process_message] locks by session key and actor, dispatches partner commands, then calls its own run pipeline. [deeptutor/services/partners/runtime.py:PartnerRunner._execute_turn] assembles partner scope/context and calls `get_turn_engine().execute(context)` directly. IM turns therefore share TurnEngine/ChatOrchestrator/chat tools but **do not enter TurnApplicationService admission, lease or durable turn-journal lifecycle**. Background partner commands choose their service runner separately.

With persistence enabled, process_message appends the user and nonempty final assistant reply after execution into [deeptutor/services/partners/sessions.py:PartnerSessionStore], an append-only per-session JSONL store with an archive index sidecar. Captured traces exclude DONE/SESSION and retain model-turn/generated-attachment metadata. This is a separate persistence boundary from product chat’s SessionStore/turn journal. Actor-scoped store selection keeps assigned users’ relationship histories private; transport messages without actor use the partner’s ordinary session store.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.multi_user.models`: `deeptutor.multi_user.models`. Import evidence: [deeptutor/partners/bus/events.py](../../deeptutor/partners/bus/events.py).
- `deeptutor.multi_user.paths`: `deeptutor.multi_user.paths`. Import evidence: [deeptutor/partners/config/paths.py](../../deeptutor/partners/config/paths.py).
- `deeptutor.services.partners`: `deeptutor.services.partners.commands`. Import evidence: [deeptutor/partners/channels/telegram.py](../../deeptutor/partners/channels/telegram.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/tools/partner_memory.py](../../deeptutor/tools/partner_memory.py).

Application lifecycle/history: [Partners service](services/partners.md). Transport schema/routes: [Partners API](api-partners.md).

## Invariants

- Empty allow_from denies all; * explicitly allows all. Channel construction carries partner_id before subclass initialization so media and account-state directories never cross partner identities. Stream buffers key by _stream_id, not chat_id alone.

## Side Effects

- Starts SDK sockets/pollers/webhook servers, sends platform messages, downloads media and optionally transcribes audio. Adapter-specific persistent state lives under partner-scoped paths; no stored credentials/messages were inspected for this contract.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/partners/__init__.py deeptutor/partners/bus deeptutor/partners/channels deeptutor/partners/config deeptutor/partners/helpers.py deeptutor/partners/network.py deeptutor/partners/transcription.py`. These commands are documented, not executed here.
