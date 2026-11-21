import { createHash, webcrypto } from "node:crypto";
import { afterEach, expect, it, vi } from "vitest";
import type { StartTurnCommand } from "@/contracts/generated/turn-protocol";
import type { ExplanationTarget } from "@/features/chat/model/explanation";
import { ExplanationNarrationClient, type NarrationRequest } from "@/features/chat/transport/ExplanationNarrationClient";
import type { TurnRuntimeClient, TurnRuntimeClientOptions } from "@/features/chat/transport/TurnRuntimeClient";

const scope = { principal: "user", workspaceId: "" };
const hash = (value: string) => createHash("sha256").update(value).digest("hex");
const revision = hash("Displayed concept.");
const script = "The complete explanation is delivered.";
const target: ExplanationTarget = { kind: "home_unit", key: "home:2", revision,
  source: { sessionId: "home", messageId: "2", unitId: "1-12345678", revision } };
const request: NarrationRequest = { v: 1, source_message_id: 2, source_revision: revision,
  unit_id: "1-12345678", unit_hash: revision, branch_leaf_message_id: 2,
  question_message_id: 1, language: "en", prompt_version: "narration-v1", delivery_role: "full" };
const input = { sessionId: "home", target, request, intentId: "first" };

afterEach(() => { vi.useRealTimers(); vi.unstubAllGlobals(); });

function fixture(onStart: (index: number, command: StartTurnCommand, options: TurnRuntimeClientOptions) => void) {
  vi.useFakeTimers();
  vi.stubGlobal("crypto", webcrypto);
  const commands: StartTurnCommand[] = [];
  const configurations: TurnRuntimeClientOptions[] = [];
  const cursors: { turnId: string | null }[] = [];
  const stops: ReturnType<typeof vi.fn>[] = [];
  const fetch = vi.fn(async (_url: RequestInfo | URL, init?: RequestInit) => {
    const body = JSON.parse(init?.body as string);
    return new Response(JSON.stringify({ disposition: "fenced_unadmitted", session_id: body.session_id, turn_id: null }));
  });
  const client = new ExplanationNarrationClient({ scope, currentScope: () => scope, fetch,
    createRuntime: options => {
      const stop = vi.fn(); stops.push(stop); configurations.push(options);
      const cursor = { turnId: null as string | null }; cursors.push(cursor);
      return { cursor, connect() {}, stop,
        send(command: StartTurnCommand) {
          if (command.type !== "start_turn") return;
          commands.push(command);
          queueMicrotask(() => onStart(commands.length - 1, command, options));
        },
      } as unknown as TurnRuntimeClient;
    },
  });
  return { client, commands, configurations, cursors, stops, fetch };
}

function busy(command: StartTurnCommand) {
  return { type: "protocol_error" as const, protocol_version: "2.0" as const,
    error_code: "active_turn_conflict", message: "Source owner is still tearing down", retryable: true,
    session_id: command.session_id!, client_submission_id: command.client_submission_id!,
    execution_kind: "explanation_narration" as const, turn_id: "" };
}

function complete(command: StartTurnCommand, options: TurnRuntimeClientOptions, turnId = "derived") {
  const frame = { protocol_version: "2.0" as const, turn_id: turnId, session_id: command.session_id!,
    timestamp: 1, source: "explanation_narration", stage: "", content: "" };
  options.onEvent({ ...frame, type: "session", seq: 1, metadata: { client_submission_id: command.client_submission_id } });
  options.onEvent({ ...frame, type: "result", seq: 2, metadata: { result: { v: 1, narration_turn_id: turnId,
    target_revision: revision, narration_revision: hash(script), script, script_hash: hash(script), finish_reason: "stop",
    delivery_role: "full", prompt_version: "narration-v1", language: "en" } } });
  options.onEvent({ ...frame, type: "done", seq: 3, metadata: { status: "completed" } });
}

it("retries only named correlated busy with the same immutable start and fences late old errors", async () => {
  const state = fixture((index, command, options) => {
    if (index === 0) options.onEvent(busy(command));
    else {
      expect(state.stops[0]).toHaveBeenCalledTimes(1);
      state.configurations[0].onEvent({ ...busy(command), error_code: "start_turn_rejected" });
      complete(command, state.configurations[0], "obsolete");
      complete(command, options);
    }
  });
  const result = state.client.request(input, new AbortController().signal);
  void result.catch(() => {});
  try {
    await vi.advanceTimersByTimeAsync(100);
    expect((await result).script).toBe(script);
    expect(state.commands).toHaveLength(2);
    expect(state.commands[1]).toEqual(state.commands[0]);
  } finally { state.client.dispose(); }
});

it.each(["error_code", "retryable", "client_submission_id", "session_id", "execution_kind", "turn_id", "cursor", "admitted"] as const)(
  "does not retry unproven or post-admission conflict: %s", async mismatch => {
    const state = fixture((_index, command, options) => {
      if (mismatch === "admitted") options.onEvent({ type: "session", protocol_version: "2.0", turn_id: "derived",
        session_id: "home", seq: 1, timestamp: 1, source: "explanation_narration", stage: "", content: "",
        metadata: { client_submission_id: command.client_submission_id } });
      const event = busy(command);
      if (mismatch === "error_code") event.error_code = "start_turn_rejected";
      if (mismatch === "retryable") event.retryable = false;
      if (mismatch === "client_submission_id") event.client_submission_id = "other";
      if (mismatch === "session_id") event.session_id = "other";
      if (mismatch === "execution_kind") Object.assign(event, { execution_kind: "conversation" });
      if (mismatch === "turn_id") event.turn_id = "already-admitted";
      if (mismatch === "cursor") state.cursors[0].turnId = "already-admitted";
      options.onEvent(event);
    });
    const result = state.client.request(input, new AbortController().signal);
    const rejected = expect(result).rejects.toThrow();
    try {
      await vi.advanceTimersByTimeAsync(20_000);
      await rejected;
      expect(state.commands).toHaveLength(1);
    } finally { state.client.dispose(); }
  },
);

it("aborts a busy wait without a later resend", async () => {
  const state = fixture((_index, command, options) => options.onEvent(busy(command)));
  const controller = new AbortController();
  const result = state.client.request(input, controller.signal);
  const rejected = expect(result).rejects.toThrow();
  try {
    await vi.advanceTimersByTimeAsync(0);
    controller.abort();
    await vi.advanceTimersByTimeAsync(20_000);
    await rejected;
    expect(state.commands).toHaveLength(1);
    expect(state.stops[0]).toHaveBeenCalledTimes(1);
  } finally { state.client.dispose(); }
});

it("retires the busy reservation before newer input and never resends the old start", async () => {
  const state = fixture((index, command, options) => index === 0 ? options.onEvent(busy(command)) : complete(command, options));
  const first = state.client.request(input, new AbortController().signal);
  const oldRejected = expect(first).rejects.toThrow();
  try {
    await vi.advanceTimersByTimeAsync(0);
    expect(await state.client.retire(new AbortController().signal)).toBe(true);
    await oldRejected;
    const current = state.client.request({ ...input, intentId: "newer" }, new AbortController().signal);
    await vi.advanceTimersByTimeAsync(20_000);
    expect((await current).script).toBe(script);
    expect(state.commands).toHaveLength(2);
    expect(state.commands[1].client_submission_id).not.toBe(state.commands[0].client_submission_id);
    expect(state.fetch).toHaveBeenCalledTimes(1);
  } finally { state.client.dispose(); }
});

it("stops known-busy retries at the existing fifteen-second admission deadline", async () => {
  const state = fixture((_index, command, options) => options.onEvent(busy(command)));
  const result = state.client.request(input, new AbortController().signal);
  const rejected = expect(result).rejects.toThrow();
  try {
    await vi.advanceTimersByTimeAsync(15_000);
    await rejected;
    const attempts = state.commands.length;
    expect(attempts).toBeGreaterThan(1);
    expect(state.commands.every(command => JSON.stringify(command) === JSON.stringify(state.commands[0]))).toBe(true);
    expect(state.stops.every(stop => stop.mock.calls.length === 1)).toBe(true);
    await vi.advanceTimersByTimeAsync(15_000);
    expect(state.commands).toHaveLength(attempts);
  } finally { state.client.dispose(); }
});
