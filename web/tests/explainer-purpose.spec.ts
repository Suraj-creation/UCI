import { describe, expect, it } from "vitest";
import { TurnRuntimeClient } from "@/features/chat/transport/TurnRuntimeClient";
import type { TurnSocket } from "@/features/chat/transport/socket";
function fixture(executionKind?: "conversation" | "explanation_narration") {
  const events: unknown[] = [], sent: unknown[] = [];
  const listeners: Record<string, (event: { data: unknown }) => void> = {};
  const socket = { readyState: 0, addEventListener(type: string, listener: (event: { data: unknown }) => void) { listeners[type] = listener; },
    send(data: string) { sent.push(JSON.parse(data)); }, close() {} } as TurnSocket;
  const client = new TurnRuntimeClient({ expectedExecutionKind: executionKind, expectedTurnId: executionKind === "explanation_narration" ? "derived" : undefined,
    socketFactory: () => socket, onEvent: event => events.push(event),
    scheduler: { setTimeout: () => 0, clearTimeout: () => {} } });
  client.connect(); Object.defineProperty(socket, "readyState", { value: 1 }); listeners.open({ data: null });
  const frame = (type: string, turnId: string, kind: string | undefined, seq = 1) => listeners.message({ data: JSON.stringify({ type,
    protocol_version: "2.0", turn_id: turnId, session_id: "home", seq, timestamp: 1, content: "",
    metadata: kind ? { execution_kind: kind } : {} }) });
  return { client, events, sent, frame };
}
describe("durable turn purpose isolation", () => {
  it("filters derived ERROR and DONE without ever seeing a SESSION", () => {
    const f = fixture();
    f.frame("error", "derived", "explanation_narration");
    f.frame("done", "derived", "explanation_narration", 2);
    expect(f.events).toEqual([]);
    f.frame("content", "ordinary", undefined);
    expect(f.events).toHaveLength(1);
    f.client.stop();
  });
  it("negotiates derived recovery and rejects ordinary or unclassified events", () => {
    const f = fixture("explanation_narration");
    expect(f.sent[0]).toMatchObject({ type: "resume_from", turn_id: "derived", execution_kind: "explanation_narration" });
    f.frame("error", "derived", undefined);
    f.frame("error", "derived", "conversation");
    expect(f.events).toHaveLength(0);
    f.frame("error", "derived", "explanation_narration");
    f.frame("done", "derived", "explanation_narration", 2);
    expect(f.events).toHaveLength(2);
    f.client.stop();
  });
});
