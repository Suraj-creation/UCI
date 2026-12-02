import type {
  ClientCommand,
  ServerEvent,
} from "@/contracts/generated/turn-protocol";
import { parseTurnEvent } from "@/contracts/parse/turn-event";

import type {
  ChatMessage,
  StreamEvent,
  StreamEventType,
} from "../model/protocol";
import {
  TurnRuntimeClient,
  type RuntimeConnectionState,
  type TurnRuntimeClientOptions,
} from "./TurnRuntimeClient";

type UnifiedTurnOptions = Pick<TurnRuntimeClientOptions,
  "expectedSubmissionId" | "expectedSessionId" | "expectedTurnId" |
  "expectedExecutionKind" | "isCurrentScope" | "url"> & {
  scope?: { principal: string; rawWorkspace: string; workspace: string };
  acceptsStream?: (event: StreamEvent | { type: "active_turn_info"; turn_id?: string }) => boolean;
  onGenerationLost?: () => void;
};

const STREAM_TYPES = new Set<StreamEventType>([
  "stage_start",
  "stage_end",
  "thinking",
  "observation",
  "content",
  "tool_call",
  "tool_result",
  "progress",
  "sources",
  "result",
  "error",
  "session",
  "session_meta",
  "wait_for_input",
  "done",
]);

function asRecord(value: unknown): Record<string, unknown> {
  return value && typeof value === "object"
    ? (value as Record<string, unknown>)
    : {};
}

function toStreamEvent(event: ServerEvent): StreamEvent | null {
  const raw = event as unknown as Record<string, unknown>;
  const type = raw.type;
  if (event.type === "protocol_error") {
    // Admission failures have no turn stream and therefore no DONE event.
    // Translate them for the chat reducer instead of leaving STREAM_START
    // pending forever. A failed subscription can still recover its live turn.
    const terminal = new Set([
      "start_turn_rejected", "regenerate_rejected", "invalid_command",
      "invalid_json", "unsupported_protocol_version", "unknown_message_type",
      "active_turn_conflict",
    ]).has(event.error_code);
    return {
      type: "error",
      source: "transport",
      stage: "",
      content: event.message,
      session_id: event.session_id || undefined,
      turn_id: event.turn_id || undefined,
      timestamp: Date.now() / 1000,
      metadata: {
        reason: event.error_code,
        client_submission_id: event.client_submission_id,
        retryable: event.retryable,
        turn_terminal: terminal,
        ...(terminal ? { status: "failed" } : {}),
      },
    };
  }
  if (typeof type !== "string" || !STREAM_TYPES.has(type as StreamEventType))
    return null;
  return {
    type: type as StreamEventType,
    source: typeof raw.source === "string" ? raw.source : "",
    stage: typeof raw.stage === "string" ? raw.stage : "",
    content: typeof raw.content === "string" ? raw.content : "",
    metadata: asRecord(raw.metadata),
    session_id: typeof raw.session_id === "string" ? raw.session_id : undefined,
    turn_id: typeof raw.turn_id === "string" ? raw.turn_id : undefined,
    seq: typeof raw.seq === "number" ? raw.seq : undefined,
    timestamp:
      typeof raw.timestamp === "number" ? raw.timestamp : Date.now() / 1000,
  };
}

/** Only advance the new socket through events we can apply to this exact conversation. */
export function decodeTurnCheckpoint(
  frames: unknown[], sessionId: string, turnId: string,
): StreamEvent[] {
  const events: StreamEvent[] = [];
  for (const frame of frames) {
    const parsed = parseTurnEvent(frame);
    if (!parsed.ok) break;
    const event = toStreamEvent(parsed.value);
    if (!event || event.session_id !== sessionId || event.turn_id !== turnId ||
        event.seq !== events.length + 1 || event.type === "done" ||
        event.type === "error" || event.type === "wait_for_input" ||
        (event.metadata?.session_id && event.metadata.session_id !== sessionId) ||
        (event.metadata?.turn_id && event.metadata.turn_id !== turnId)) break;
    events.push(event);
  }
  return events;
}

type OutboundTurnCommand = ChatMessage | ClientCommand;

function command(message: OutboundTurnCommand): ClientCommand {
  if ("protocol_version" in message && message.protocol_version === "2.0") {
    return message as ClientCommand;
  }
  return { ...message, protocol_version: "2.0" } as ClientCommand;
}

/** Transitional surface API backed entirely by the validated v2 runtime. */
export class UnifiedTurnClient {
  private readonly runtime: TurnRuntimeClient;
  private connectionState: RuntimeConnectionState = "idle";
  private closeNotified = false;

  constructor(onEvent: (event: StreamEvent) => void, onClose?: () => void, options: UnifiedTurnOptions = {}) {
    const { scope, acceptsStream, onGenerationLost, ...expected } = options;
    this.runtime = new TurnRuntimeClient({
      ...expected,
      ...(scope ? { url: "/ws?" + new URLSearchParams({
        dt_workspace: scope.rawWorkspace,
        expected_principal: scope.principal,
        expected_workspace: scope.workspace,
      }).toString() } : {}),
      ...(acceptsStream ? { acceptsStream(event: ServerEvent) {
        if (event.type === "active_turn_info") return acceptsStream({ type: event.type, turn_id: event.turn_id });
        const stream = toStreamEvent(event);
        return !!stream && acceptsStream(stream);
      } } : {}),
      onEvent(event) {
        const streamEvent = toStreamEvent(event);
        if (streamEvent) onEvent(streamEvent);
      },
      onStateChange: (state) => {
        const previous = this.connectionState;
        this.connectionState = state;
        if (previous === "connected" && (state === "connecting" || state === "recovering")) {
          onGenerationLost?.();
        }
        if (state === "idle" && !this.closeNotified) {
          this.closeNotified = true;
          onClose?.();
        }
        if (state === "connected") this.closeNotified = false;
      },
    });
  }

  get connected(): boolean {
    return this.connectionState === "connected";
  }

  get openGeneration(): number | null {
    return this.runtime.openGeneration;
  }

  get hasPendingCommands(): boolean {
    return this.runtime.hasPendingCommands;
  }

  setResumeState(turnId: string | null, seq: number): void {
    this.runtime.setResumeCursor(turnId, seq);
  }

  connect(): void {
    this.runtime.connect();
  }

  send(message: OutboundTurnCommand): void {
    this.runtime.send(command(message));
  }

  sendIfOpen(message: OutboundTurnCommand, current: () => boolean): boolean {
    return this.runtime.sendIfOpen(command(message), current);
  }

  /** Send, and resolve with whether the server accepted the command. */
  sendAwaitingAck(message: OutboundTurnCommand, current?: () => boolean): Promise<boolean> {
    return this.runtime.sendAwaitingAck(command(message), current);
  }

  disconnect(): void {
    this.runtime.stop();
    this.runtime.setResumeCursor(null, 0);
    this.connectionState = "stopped";
  }
}
