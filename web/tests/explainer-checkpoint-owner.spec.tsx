import { act, render, waitFor } from "@testing-library/react";
import { expect, it } from "vitest";
import { ExplanationProvider } from "@/context/ExplanationContext";
import { ExplanationBridge } from "@/features/chat/components/ExplanationBridge";
import { createExplanationCoordinator } from "@/features/chat/model/explanation";
import type { CheckpointWriteRequest, CheckpointWriteResult } from "@/features/chat/transport/ExplanationCheckpointClient";
import { retentionScopeKey } from "@/features/chat/model/retained-input";
it("serializes a newer owner even when synchronous start and select keep the same prebatch draft", async () => {
  const scope = { principal: "user", workspaceId: "" };
  const c = createExplanationCoordinator({ enabled: true });
  const writes: CheckpointWriteRequest[] = [];
  let resolve!: (result: CheckpointWriteResult) => void;
  render(<ExplanationProvider coordinator={c}><ExplanationBridge ports={{ execute() {} }} checkpointPorts={{ currentScope: () => scope,
    write: async request => { writes.push(request); if (writes.length === 1) return new Promise(yes => { resolve = yes; });
      return { outcome: "saved", checkpoint: { ...request.checkpoint, revision: request.expectedRevision + 1 } }; } }} /></ExplanationProvider>);
  act(() => {
    c.dispatch({ type: "START_AUDIO", experience: { v: 1, id: "experience", scope: retentionScopeKey(scope), rootSessionId: "home", mode: "quiet" } });
    c.dispatch({ type: "SELECT_TARGET", target: { kind: "home_unit", key: "unit", revision: "revision", source: { sessionId: "home", messageId: "1", unitId: "unit", revision: "revision" } }, intentId: "select", view: "home" });
  });
  await act(async () => { resolve({ outcome: "saved", checkpoint: { ...writes[0].checkpoint, revision: 1 } }); });
  await waitFor(() => expect(writes).toHaveLength(2));
  expect(writes.map(request => request.expectedRevision)).toEqual([0, 1]);
  expect(c.getSnapshot().persistence).toBe("saved");
  expect(c.getSnapshot().checkpointRevision).toBe(2);
});
