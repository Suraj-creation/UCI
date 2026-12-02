import { describe, expect, it } from "vitest";
import { decodeTurnCheckpoint } from "@/features/chat/transport/UnifiedTurnClient";

const frame = (seq: number) => ({
  type: "content", content: String(seq), seq, timestamp: 100,
  session_id: "s1", turn_id: "t1", protocol_version: "2.0",
});

describe("cold turn recovery", () => {
  it("hydrates only the consecutive prefix represented by this session snapshot", () => {
    const restored = decodeTurnCheckpoint([frame(1), frame(2), frame(4)], "s1", "t1");
    expect(restored.map(event => event.content)).toEqual(["1", "2"]);
  });

  it.each([
    { session_id: "other" }, { turn_id: "other" }, { metadata: { session_id: "other" } },
    { type: "done" }, { type: "wait_for_input" }, { timestamp: null }, { seq: 0 },
  ])("leaves invalid or lifecycle-transition frames to the normal stream (%j)", change => {
    expect(decodeTurnCheckpoint([{ ...frame(1), ...change }, frame(2)], "s1", "t1")).toEqual([]);
  });
});
