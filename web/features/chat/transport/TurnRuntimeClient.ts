import type {
  ClientCommand,
  ServerEvent,
  StreamEvent,
} from "@/contracts/generated/turn-protocol";
import {
  buildPing,
  buildResumeTurn,
  newCommandId,
} from "@/contracts/parse/turn-command";
import { parseTurnEvent } from "@/contracts/parse/turn-event";
import { scopedUrl } from "@/lib/workspace-scope";

import {
  browserSocketFactory,
  SOCKET_CONNECTING,
  SOCKET_OPEN,
  type TurnSocket,
  type TurnSocketFactory,
} from "./socket";
import { reconnectDelay, shouldReconnect } from "./reconnect-policy";
import { CommandDeliveryError } from "./command-delivery";

export type RuntimeConnectionState =
  | "idle"
  | "connecting"
  | "connected"
  | "recovering"
  | "stopped";

export interface RuntimeScheduler {
  setTimeout(callback: () => void, delay: number): unknown;
  clearTimeout(handle: unknown): void;
}

export interface TurnRuntimeClientOptions {
  /** Opt-in immutable run identity; ordinary multi-turn callers retain legacy behavior. */
  expectedSubmissionId?: string;
  expectedSessionId?: string;
  expectedTurnId?: string;
  /** Stored execution purpose is independent of the currently selected UI intent. */
  expectedExecutionKind?: "conversation" | "explanation_narration";
  isCurrentScope?: () => boolean;
  url?: string;
  socketFactory?: TurnSocketFactory;
  scheduler?: RuntimeScheduler;
  random?: () => number;
  maxBufferedGap?: number;
  replayProbeDelayMs?: number;
  commandAckTimeoutMs?: number;
  onEvent: (event: ServerEvent) => void;
  /** Gate cursor-bearing and error envelopes before they can affect replay or the UI. */
  acceptsStream?: (event: ServerEvent) => boolean;
  onStateChange?: (state: RuntimeConnectionState) => void;
  onDiagnostic?: (diagnostic: string) => void;
  onReconcile?: (cursor: { turnId: string; afterSeq: number }) => void;
}

interface PendingCommand {
  command: ClientCommand;
  commandId: string | null;
  requiresAck: boolean;
  acknowledgedAfter: number;
  sentGeneration: number;
  /** Settled with the server's verdict, for callers that await one. */
  settle?: (accepted: boolean) => void;
  fail?: (error: Error) => void;
  timeoutHandle?: unknown;
  oneShot?: boolean;
}

const ACKNOWLEDGED_COMMAND_TYPES = new Set([
  "cancel_turn",
  "submit_user_reply",
  "user_input",
]);

function prepareCommand(command: ClientCommand): {
  command: ClientCommand;
  commandId: string | null;
  requiresAck: boolean;
} {
  const requiresAck =
    typeof command.type === "string" &&
    ACKNOWLEDGED_COMMAND_TYPES.has(command.type);
  if (!requiresAck) return { command, commandId: null, requiresAck: false };
  const record = command as unknown as Record<string, unknown>;
  const existing =
    typeof record.command_id === "string" ? record.command_id.trim() : "";
  const commandId = existing || newCommandId();
  return {
    command: { ...command, command_id: commandId } as ClientCommand,
    commandId,
    requiresAck: true,
  };
}

const defaultScheduler: RuntimeScheduler = {
  setTimeout: (callback, delay) => globalThis.setTimeout(callback, delay),
  clearTimeout: (handle) =>
    globalThis.clearTimeout(handle as ReturnType<typeof setTimeout>),
};

export class TurnRuntimeClient {
  private readonly options: Required<
    Pick<
      TurnRuntimeClientOptions,
      | "url"
      | "socketFactory"
      | "scheduler"
      | "random"
      | "maxBufferedGap"
      | "replayProbeDelayMs"
      | "commandAckTimeoutMs"
    >
  > &
    Omit<
      TurnRuntimeClientOptions,
      | "url"
      | "socketFactory"
      | "scheduler"
      | "random"
      | "maxBufferedGap"
      | "replayProbeDelayMs"
      | "commandAckTimeoutMs"
    >;
  private socket: TurnSocket | null = null;
  private reconnectHandle: unknown = null;
  private replayProbeHandle: unknown = null;
  private reconnectAttempt = 0;
  private generation = 0;
  private stopped = false;
  private pageVisible = true;
  private turnId: string | null = null;
  private lastSeq = 0;
  private buffered = new Map<number, StreamEvent>();
  private pending: PendingCommand[] = [];
  private connectionState: RuntimeConnectionState = "idle";
  private terminalObserved = false;

  constructor(options: TurnRuntimeClientOptions) {
    this.options = {
      url: scopedUrl("/ws"),
      socketFactory: browserSocketFactory,
      scheduler: defaultScheduler,
      random: Math.random,
      maxBufferedGap: 32,
      replayProbeDelayMs: 5_000,
      commandAckTimeoutMs: 30_000,
      ...options,
    };
    this.turnId = options.expectedTurnId ?? null;
  }

  get state(): RuntimeConnectionState {
    return this.connectionState;
  }

  get openGeneration(): number | null {
    return this.socket?.readyState === SOCKET_OPEN && this.connectionState === "connected"
      ? this.generation : null;
  }

  get hasPendingCommands(): boolean {
    return this.pending.length > 0;
  }

  get cursor(): { turnId: string | null; afterSeq: number } {
    return { turnId: this.turnId, afterSeq: this.lastSeq };
  }

  connect(): void {
    if (this.options.isCurrentScope && !this.options.isCurrentScope()) { this.stop(); return; }
    if (this.stopped) this.stopped = false;
    if (this.socket && this.socket.readyState <= SOCKET_OPEN) return;
    this.clearReconnect();
    this.setState(this.turnId ? "recovering" : "connecting");
    const socket = this.options.socketFactory(this.options.url);
    this.socket = socket;

    socket.addEventListener("open", () => this.handleOpen(socket));
    socket.addEventListener("message", (event) =>
      this.handleMessage(socket, event.data),
    );
    socket.addEventListener("close", () => this.handleClose(socket));
    socket.addEventListener("error", () => {
      if (socket === this.socket)
        this.options.onDiagnostic?.("turn socket error; awaiting close");
    });
  }

  setResumeCursor(turnId: string | null, afterSeq: number): void {
    if (!Number.isInteger(afterSeq) || afterSeq < 0)
      throw new TypeError("afterSeq is invalid");
    const nextTurnId = turnId?.trim() || null;
    if (nextTurnId !== this.turnId) {
      this.clearReplayProbe();
      this.turnId = nextTurnId;
      this.lastSeq = afterSeq;
      this.buffered.clear();
      this.terminalObserved = false;
      return;
    }
    // React state can trail the socket by one render. Never rewind a live
    // transport cursor from that stale snapshot or already-consumed events
    // (including DONE) can be replayed into a new UI state.
    if (afterSeq <= this.lastSeq) return;
    this.lastSeq = afterSeq;
    for (const seq of this.buffered.keys()) {
      if (seq <= afterSeq) this.buffered.delete(seq);
    }
  }

  setPageVisible(visible: boolean): void {
    this.pageVisible = visible;
    if (visible && !this.stopped && !this.socket) this.manualRetry();
  }

  send(command: ClientCommand, options: { durable?: boolean } = {}): void {
    const durable = options.durable ?? command.type !== "ping";
    if (!durable) {
      this.sendNow(command);
      return;
    }
    this.enqueue(command);
  }

  sendIfOpen(command: ClientCommand, current: () => boolean): boolean {
    return this.writeIfOpen(command, current);
  }

  private writeIfOpen(command: ClientCommand, current: () => boolean, writing?: () => void): boolean {
    const socket = this.socket;
    const generation = this.openGeneration;
    const encoded = JSON.stringify(command);
    if (!socket || generation === null || !current() ||
        socket !== this.socket || generation !== this.openGeneration) return false;
    writing?.();
    socket.send(encoded);
    return true;
  }

  /**
   * Send a command and resolve with the server's verdict on it.
   *
   * A command the server declines — a reply for a turn that is no longer
   * waiting, most often because the backend restarted since the question was
   * asked — is otherwise only a console diagnostic, which leaves whatever UI
   * is waiting on it pending forever. Resolves ``false`` for a rejection and
   * throws a delivery error when no acknowledgement arrives; a command
   * type the protocol never acknowledges resolves ``true`` on dispatch.
   */
  sendAwaitingAck(command: ClientCommand, current?: () => boolean): Promise<boolean> {
    return new Promise<boolean>((resolve, reject) => {
      const prepared = prepareCommand(command);
      const pending: PendingCommand = {
        ...prepared,
        acknowledgedAfter: this.lastSeq,
        sentGeneration: -1,
        settle: resolve,
        fail: reject,
        oneShot: Boolean(current),
      };
      if (pending.requiresAck) {
        // A live connection can still lose its ACK. Reopen the card without
        // declaring the server's question expired, and don't send a timed-out
        // answer later behind the learner's back (#1648).
        pending.timeoutHandle = this.options.scheduler.setTimeout(() => {
          this.pending = this.pending.filter((item) => item !== pending);
          reject(new CommandDeliveryError());
        }, this.options.commandAckTimeoutMs);
      }
      this.pending.push(pending);
      if (current) {
        try {
          if (this.writeIfOpen(pending.command, current, () => {
            pending.sentGeneration = this.generation;
          })) {
            if (!pending.requiresAck) {
              this.removePending(pending);
              resolve(true);
            }
          } else {
            this.removePending(pending);
            resolve(false);
          }
        } catch {
          this.removePending(pending);
          reject(new CommandDeliveryError());
        }
        return;
      }
      this.flushPending();
      if (!pending.requiresAck) resolve(true);
    });
  }

  private enqueue(command: ClientCommand): PendingCommand {
    const prepared = prepareCommand(command);
    const pending: PendingCommand = {
      ...prepared,
      acknowledgedAfter: this.lastSeq,
      sentGeneration: -1,
    };
    this.pending.push(pending);
    this.flushPending();
    return pending;
  }

  private removePending(pending: PendingCommand): void {
    this.clearCommandTimeout(pending);
    this.pending = this.pending.filter((item) => item !== pending);
  }

  private clearCommandTimeout(pending: PendingCommand): void {
    if (pending.timeoutHandle === undefined) return;
    this.options.scheduler.clearTimeout(pending.timeoutHandle);
    pending.timeoutHandle = undefined;
  }

  cancel(command: ClientCommand): void {
    this.send(command);
  }

  ping(): void {
    this.send(buildPing(), { durable: false });
  }

  manualRetry(): void {
    if (this.stopped) return;
    this.reconnectAttempt = 0;
    if (this.socket?.readyState === SOCKET_CONNECTING) return;
    this.socket?.close();
    this.socket = null;
    this.connect();
  }

  stop(): void {
    this.stopped = true;
    this.clearReconnect();
    this.clearReplayProbe();
    const socket = this.socket;
    this.socket = null;
    socket?.close(1000, "client stopped");
    // Nobody is left to acknowledge these, so release their waiters rather
    // than leaving the UI that sent them pending forever.
    for (const pending of this.pending) {
      this.clearCommandTimeout(pending);
      if (pending.oneShot && pending.sentGeneration < 0) pending.settle?.(false);
      else pending.fail?.(new CommandDeliveryError());
    }
    this.pending = [];
    this.buffered.clear();
    this.setState("stopped");
  }

  private handleOpen(socket: TurnSocket): void {
    if (socket !== this.socket || this.stopped) return;
    this.generation += 1;
    this.reconnectAttempt = 0;
    this.setState("connected");
    if (this.turnId) {
      this.sendNow(
        { ...buildResumeTurn({ turnId: this.turnId, afterSeq: this.lastSeq }),
          ...(this.options.expectedExecutionKind === "explanation_narration" ? { execution_kind: "explanation_narration" as const } : {}) },
      );
    }
    this.flushPending();
  }

  private handleMessage(socket: TurnSocket, raw: unknown): void {
    if (this.options.isCurrentScope && !this.options.isCurrentScope()) { this.stop(); return; }
    if (socket !== this.socket || this.stopped) return;
    const parsed = parseTurnEvent(raw);
    if (!parsed.ok) {
      if (parsed.reason !== "heartbeat")
        this.options.onDiagnostic?.(parsed.diagnostic);
      return;
    }
    const event = parsed.value;
    if (event.type === "command_ack") {
      const remaining: PendingCommand[] = [];
      for (const item of this.pending) {
        if (item.commandId === event.command_id && (!item.oneShot ||
            (item.command.type === event.command_type && "turn_id" in item.command &&
              item.command.turn_id === event.turn_id))) {
          this.clearCommandTimeout(item);
          item.settle?.(event.accepted);
        } else remaining.push(item);
      }
      this.pending = remaining;
      if (!event.accepted) {
        this.options.onDiagnostic?.(
          `turn command rejected; type=${event.command_type}; code=${event.error_code || "rejected"}`,
        );
      }
      this.options.onEvent(event);
      return;
    }
    if (event.type === "pong" || this.options.acceptsStream?.(event) === false) return;
    if (event.type === "protocol_error") {
      const purpose = (event as unknown as { execution_kind?: string }).execution_kind;
      if (this.options.expectedExecutionKind === "explanation_narration" ? purpose !== "explanation_narration"
        : purpose !== undefined && purpose !== "conversation") return;
      if (this.options.expectedSubmissionId && event.client_submission_id !== this.options.expectedSubmissionId) return;
      if (event.client_submission_id &&
          (event.error_code === "start_turn_rejected" || event.error_code === "active_turn_conflict")) {
        // This request was refused before it had a stream sequence to retire
        // its queue entry. Its device-local copy can still be retried explicitly.
        this.pending = this.pending.filter(({ command }) =>
          (command.type !== "start_turn" && command.type !== "message") ||
          command.client_submission_id !== event.client_submission_id);
      }
      this.options.onDiagnostic?.(
        `turn protocol error; code=${event.error_code}; retryable=${String(event.retryable)}`,
      );
      this.options.onEvent(event);
      return;
    }
    if (event.type === "active_turn_info") {
      const purpose = (event as unknown as { execution_kind?: string }).execution_kind;
      if (this.options.expectedExecutionKind === "explanation_narration" ? purpose !== "explanation_narration"
        : purpose !== undefined && purpose !== "conversation") return;
      if (this.options.expectedSubmissionId || this.options.expectedTurnId) {
        const expected = this.options.expectedTurnId ?? this.turnId;
        if (!expected || event.turn_id !== expected) return;
      }
      if (event.turn_id) this.turnId = event.turn_id;
      this.options.onEvent(event);
      return;
    }
    this.acceptStreamEvent(event as StreamEvent);
  }

  private acceptStreamEvent(event: StreamEvent): void {
    const purpose = event.metadata?.execution_kind;
    if (this.options.expectedExecutionKind === "explanation_narration" ? purpose !== "explanation_narration"
      : purpose !== undefined && purpose !== "conversation") return;
    const eventTurnId = event.turn_id?.trim() || null;
    if (this.options.expectedSubmissionId || this.options.expectedTurnId) {
      if (this.options.expectedSessionId && event.session_id !== this.options.expectedSessionId) return;
      const expected = this.options.expectedTurnId ?? this.turnId;
      if (expected) {
        if (eventTurnId !== expected) return;
      } else if (event.type !== "session" || !eventTurnId
        || event.metadata?.client_submission_id !== this.options.expectedSubmissionId) return;
      if (event.type === "session" && this.options.expectedSubmissionId
        && event.metadata?.client_submission_id !== this.options.expectedSubmissionId) return;
    }
    if (eventTurnId && eventTurnId !== this.turnId) {
      this.clearReplayProbe();
      this.turnId = eventTurnId;
      this.lastSeq = 0;
      this.buffered.clear();
      this.terminalObserved = false;
    }
    const seq = event.seq ?? 0;
    if (seq <= this.lastSeq) return;
    const gap = seq - this.lastSeq;
    if (gap > 1) {
      if (gap <= this.options.maxBufferedGap) {
        this.buffered.set(seq, event);
        // WebSockets preserve frame order, so a bounded gap is normally a
        // dropped/rejected frame rather than harmless reordering. Give an
        // in-flight predecessor one tick to arrive, then replay the durable
        // suffix instead of buffering DONE forever.
        this.scheduleReplayProbe(
          Math.min(250, this.options.replayProbeDelayMs),
        );
      } else if (this.turnId) {
        this.options.onDiagnostic?.(
          `turn event gap exceeded buffer; after_seq=${this.lastSeq}`,
        );
        this.requestReplay();
      }
      return;
    }

    this.emitInOrder(event);
    let next = this.buffered.get(this.lastSeq + 1);
    while (next) {
      this.buffered.delete(this.lastSeq + 1);
      this.emitInOrder(next);
      next = this.buffered.get(this.lastSeq + 1);
    }
  }

  private emitInOrder(event: StreamEvent): void {
    this.lastSeq = event.seq ?? this.lastSeq;
    this.pending = this.pending.filter(
      (item) => item.requiresAck || this.lastSeq <= item.acknowledgedAfter,
    );
    if (event.type === "done") {
      this.terminalObserved = true;
      this.clearReplayProbe();
    }
    this.options.onEvent(event);
    if (event.type === "done") return;
    if (!this.terminalObserved) this.scheduleReplayProbe();
  }

  private handleClose(socket: TurnSocket): void {
    if (socket !== this.socket) return;
    this.socket = null;
    for (const item of this.pending) {
      if (item.oneShot) {
        this.removePending(item);
        if (item.sentGeneration < 0) item.settle?.(false);
        else item.fail?.(new CommandDeliveryError());
      }
    }
    this.clearReplayProbe();
    if (this.stopped) return;
    this.setState(this.turnId ? "recovering" : "connecting");
    this.scheduleReconnect();
  }

  private scheduleReconnect(): void {
    if (
      !shouldReconnect({
        attempt: this.reconnectAttempt,
        activeTurnId: this.turnId,
        pageVisible: this.pageVisible,
      })
    ) {
      this.setState("idle");
      return;
    }
    const delay = reconnectDelay(this.reconnectAttempt, this.options.random);
    this.reconnectAttempt += 1;
    this.reconnectHandle = this.options.scheduler.setTimeout(() => {
      this.reconnectHandle = null;
      this.connect();
    }, delay);
  }

  private flushPending(): void {
    if (!this.socket || this.socket.readyState !== SOCKET_OPEN) return;
    for (const pending of this.pending) {
      if (pending.oneShot || pending.sentGeneration === this.generation) continue;
      this.sendNow(pending.command);
      pending.sentGeneration = this.generation;
    }
  }

  private sendNow(command: ClientCommand): void {
    if (this.options.isCurrentScope && !this.options.isCurrentScope()) { this.stop(); return; }
    if (!this.socket || this.socket.readyState !== SOCKET_OPEN) return;
    this.socket.send(JSON.stringify(command));
  }

  private clearReconnect(): void {
    if (this.reconnectHandle === null) return;
    this.options.scheduler.clearTimeout(this.reconnectHandle);
    this.reconnectHandle = null;
  }

  private scheduleReplayProbe(delay = this.options.replayProbeDelayMs): void {
    if (!this.turnId || this.terminalObserved || this.stopped) return;
    this.clearReplayProbe();
    this.replayProbeHandle = this.options.scheduler.setTimeout(() => {
      this.replayProbeHandle = null;
      this.requestReplay();
    }, delay);
  }

  private requestReplay(): void {
    if (this.options.isCurrentScope && !this.options.isCurrentScope()) { this.stop(); return; }
    if (!this.turnId || this.terminalObserved || this.stopped) return;
    const cursor = { turnId: this.turnId, afterSeq: this.lastSeq };
    this.options.onReconcile?.(cursor);
    this.sendNow({ ...buildResumeTurn(cursor),
      ...(this.options.expectedExecutionKind === "explanation_narration" ? { execution_kind: "explanation_narration" as const } : {}) });
  }

  private clearReplayProbe(): void {
    if (this.replayProbeHandle === null) return;
    this.options.scheduler.clearTimeout(this.replayProbeHandle);
    this.replayProbeHandle = null;
  }

  private setState(state: RuntimeConnectionState): void {
    if (this.connectionState === state) return;
    this.connectionState = state;
    this.options.onStateChange?.(state);
  }
}
