import { act, render } from "@testing-library/react";
import { expect, it } from "vitest";
import { ExplanationProvider } from "@/context/ExplanationContext";
import { ExplanationBridge } from "@/features/chat/components/ExplanationBridge";
import { createExplanationCoordinator } from "@/features/chat/model/explanation";
import type { CheckpointWriteRequest, CheckpointWriteResult } from "@/features/chat/transport/ExplanationCheckpointClient";
import { retentionScopeKey } from "@/features/chat/model/retained-input";

const scope = { principal: "learner", workspaceId: "workspace" };
it("does not save on mount and rejects the old component's late commit after replacement", async () => {
  const coordinator = createExplanationCoordinator({ enabled: true });
  const calls: CheckpointWriteRequest[] = [];
  let finish!: (result: CheckpointWriteResult) => void;
  const oldPorts = { currentScope: () => scope, write: async (request: CheckpointWriteRequest) => {
    calls.push(request);
    return new Promise<CheckpointWriteResult>(resolve => { finish = resolve; });
  } };
  const tree = (checkpointPorts: typeof oldPorts) => <ExplanationProvider coordinator={coordinator}>
    <ExplanationBridge checkpointPorts={checkpointPorts} />
  </ExplanationProvider>;
  const view = render(tree(oldPorts));
  expect(calls).toHaveLength(0);
  act(() => { coordinator.dispatch({ type: "START_AUDIO", experience: { v: 1, id: "experience", scope: retentionScopeKey(scope),
    rootSessionId: "home", mode: "quiet" } }); });
  expect(calls).toHaveLength(1);
  const newPorts = { currentScope: () => scope, write: async (request: CheckpointWriteRequest): Promise<CheckpointWriteResult> => {
    calls.push(request);
    return { outcome: "conflict", currentRevision: 1 };
  } };
  view.rerender(tree(newPorts));
  expect(calls).toHaveLength(1);
  await act(async () => { finish({ outcome: "saved", checkpoint: { ...calls[0].checkpoint, revision: 1 } }); });
  expect(coordinator.getSnapshot().checkpointRevision).toBe(0);
  expect(coordinator.getSnapshot().persistence).not.toBe("saved");
  expect(coordinator.getSnapshot().runAuthorized).toBe(true);
  view.unmount();
});

it("never writes or starts work on valid, repeated or invalid restoration", async () => {
  const coordinator = createExplanationCoordinator({ enabled: true });
  let writes = 0;
  const ports = { currentScope: () => scope, write: async (request: CheckpointWriteRequest): Promise<CheckpointWriteResult> => {
    writes++;
    return { outcome: "saved", checkpoint: { ...request.checkpoint, revision: request.expectedRevision + 1 } };
  } };
  render(<ExplanationProvider coordinator={coordinator}><ExplanationBridge checkpointPorts={ports} /></ExplanationProvider>);
  const checkpoint = { v: 1 as const, revision: 1, mode: "quiet" as const, experience_id: "experience", batch: null, return_unit: null, units: [] };
  const experience = { v: 1 as const, id: "experience", scope: retentionScopeKey(scope), rootSessionId: "home", mode: "quiet" as const };
  await act(async () => {
    coordinator.dispatch({ type: "RESTORE_CHECKPOINT", checkpoint, experience });
    coordinator.dispatch({ type: "RESTORE_CHECKPOINT", checkpoint, experience });
    coordinator.dispatch({ type: "RESTORE_CHECKPOINT", checkpoint: { ...checkpoint, v: 2 as 1 }, experience });
  });
  expect(writes).toBe(0);
  expect(coordinator.getSnapshot().runAuthorized).toBe(false);
  expect(coordinator.getSnapshot().pending).toBe(null);
});
