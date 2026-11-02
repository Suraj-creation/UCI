import { expect, it } from "vitest";
import { createExplanationCoordinator, type ExplanationTarget } from "@/features/chat/model/explanation";
import { buildExplanationCheckpoint, explanationCheckpointOwner } from "@/features/chat/model/explanation-checkpoint";
import { createExplanationCheckpointWriter } from "@/features/chat/transport/ExplanationCheckpointClient";
import { retentionScopeKey } from "@/features/chat/model/retained-input";
import { SCRIPT_HASH, speechReceipt, wholeDelivery } from "./fixtures/explanation-proof";
it("reports unavailable when 128 fully verified delivery receipts cannot fit the bounded checkpoint", async () => {
  const scope = { principal: "user", workspaceId: "" };
  const c = createExplanationCoordinator({ enabled: true });
  c.dispatch({ type: "START_AUDIO", experience: { v: 1, id: "experience", scope: retentionScopeKey(scope), rootSessionId: "home", mode: "quiet" } });
  c.dispatch({ type: "CHECKPOINT_SAVED", owner: explanationCheckpointOwner(c.getSnapshot()), revision: 7 });
  const targets: ExplanationTarget[] = Array.from({ length: 128 }, (_, index) => ({ kind: "home_unit", key: `unit-${index}`,
    revision: "a".repeat(64), source: { sessionId: "home", messageId: "1", unitId: `unit-${index}`, revision: "a".repeat(64) } }));
  const batch = { sessionId: "home", messageId: "1", turnId: "lesson", contentRevision: "c".repeat(64), unitContract: "lu1" as const,
    displayedUnitIds: targets.map(target => target.source.unitId) };
  c.dispatch({ type: "SELECT_TARGET", target: targets[0], intentId: "start", view: "home" });
  for (const target of targets) {
    c.dispatch({ type: "RENDER_READY", token: c.getSnapshot().current!, receipt: { outcome: "completed", persisted: true, displayed: true, target, batch, targets } });
    const narration = { id: `narration-${target.key}`, revision: SCRIPT_HASH, targetRevision: target.revision,
      deliveryRole: "full" as const, scriptDigest: SCRIPT_HASH, complete: true };
    c.dispatch({ type: "NARRATION_READY", token: c.getSnapshot().current!, narration });
    c.dispatch({ type: "AUDIO_READY", token: c.getSnapshot().current!, audioRef: narration.id, receipt: speechReceipt(narration) });
    const token = c.getSnapshot().current!;
    c.dispatch({ type: "PLAYBACK_STARTED", token });
    c.dispatch({ type: "PLAYBACK_ENDED", token, coverage: "whole", wholeDelivery: wholeDelivery(token) });
  }
  expect(c.getSnapshot().phase).toBe("completed");
  expect(buildExplanationCheckpoint(c.getSnapshot())).toBeNull();
  let writes = 0;
  const writer = createExplanationCheckpointWriter({ coordinator: c, currentScope: () => scope,
    write: async () => { writes++; throw new Error("Should not issue an oversized request"); } });
  await writer.save();
  expect(c.getSnapshot().persistence).toBe("unavailable");
  expect(c.getSnapshot().checkpointRevision).toBe(7);
  expect(Object.values(c.getSnapshot().progress).every(entry => entry.state === "completed")).toBe(true);
  expect(writes).toBe(0); writer.dispose();
});
