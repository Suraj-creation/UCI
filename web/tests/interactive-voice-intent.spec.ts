import { expect, it } from "vitest";
import { createExplanationCoordinator, type ExplanationEvent } from "@/features/chat/model/explanation";
import { createInteractiveVoiceIntents } from "@/features/chat/model/interactive-voice";
import { retentionScopeKey } from "@/features/chat/model/retained-input";

const target = { kind: "home_unit" as const, key: "home:2:B", revision: "B-v1",
  source: { sessionId: "home", messageId: "2", unitId: "B", revision: "B-v1" } };
function fixture(mode: "quiet" | "interactive" = "interactive") {
  const coordinator = createExplanationCoordinator({ enabled: true });
  coordinator.dispatch({ type: "START_AUDIO", experience: { v: 1, id: "experience", scope: "scope", rootSessionId: "home", mode } });
  coordinator.dispatch({ type: "SELECT_TARGET", target, intentId: "teaching", view: "home" });
  return coordinator;
}
it("speech onset synchronously fences generating teaching without inventing a retained request", () => {
  const coordinator = fixture(), old = coordinator.getSnapshot().current!;
  let stopped = false;
  coordinator.subscribeEffects(effects => { if (effects.some(effect => effect.type === "STOP_PLAYBACK")) stopped = true; });
  coordinator.dispatch({ type: "VOICE_ONSET", intentId: "speech-1", expectedEpoch: old.epoch,
    targetKey: target.key, targetRevision: target.revision } as ExplanationEvent);
  expect(stopped).toBe(true);
  expect(coordinator.getSnapshot()).toMatchObject({ phase: "capturing", intentId: "speech-1", current: null,
    retainedInput: null, runAuthorized: true, target });
  coordinator.dispatch({ type: "WORK_FAILED", token: old, code: "port_failed" });
  expect(coordinator.getSnapshot().phase).toBe("capturing");
});
it("late onset cannot interrupt a newer target or activate Quiet input", () => {
  const coordinator = fixture(), epoch = coordinator.getSnapshot().epoch;
  coordinator.dispatch({ type: "SELECT_TARGET", target: { ...target, key: "home:2:C" }, intentId: "new-target", view: "home" });
  const current = coordinator.getSnapshot();
  const onset = { type: "VOICE_ONSET", intentId: "old-speech", expectedEpoch: epoch,
    targetKey: target.key, targetRevision: target.revision } as ExplanationEvent;
  coordinator.dispatch(onset);
  expect(coordinator.getSnapshot()).toBe(current);
  const quiet = fixture("quiet"), before = quiet.getSnapshot();
  quiet.dispatch({ ...onset, expectedEpoch: before.epoch } as ExplanationEvent);
  expect(quiet.getSnapshot()).toBe(before);
});

it("freezes capture source at onset and preserves a late recognized question as superseded", () => {
  const scope = { principal: "user:one", workspaceId: "workspace" };
  const coordinator = createExplanationCoordinator({ enabled: true });
  coordinator.dispatch({ type: "START_AUDIO", experience: { v: 1, id: "experience", scope: retentionScopeKey(scope), rootSessionId: "home", mode: "interactive" } });
  coordinator.dispatch({ type: "SELECT_TARGET", target, intentId: "teaching", view: "home" });
  let currentScope: typeof scope | null = scope;
  const intents = createInteractiveVoiceIntents({ coordinator, currentScope: () => currentScope });
  const selection = { selectedText: "Original B", parentSessionId: "home", sourceMessageId: 2,
    sourceMessageText: "A and Original B", sourceMessageRole: "assistant" as const,
    unitContract: "lu1", unitId: "B", unitHash: "B-v1" };
  const first = intents.begin({ selection, language: "en" })!;
  selection.selectedText = "Changed C";
  expect(first.selection.selectedText).toBe("Original B");
  expect(Object.isFrozen(first.selection)).toBe(true);
  expect(intents.isCurrent(first)).toBe(true);
  coordinator.dispatch({ type: "STOP" });
  const result = intents.recognize(first, "  Why B?  ");
  expect(result).toMatchObject({ text: "Why B?", status: "superseded", capture: { id: first.id, target } });
  expect(coordinator.getSnapshot().retainedInput).toBeNull();
  currentScope = { ...scope, principal: "user:another" };
  expect(intents.recognize(first, "Private question")).toBeNull();
});

it("refuses a capture whose selection is not the exact active source", () => {
  const coordinator = fixture();
  const intents = createInteractiveVoiceIntents({ coordinator, currentScope: () => ({ principal: "user", workspaceId: "workspace" }) });
  expect(intents.begin({ selection: { selectedText: "Other", parentSessionId: "other", sourceMessageId: 2,
    sourceMessageText: "Other", sourceMessageRole: "assistant" }, language: "en" })).toBeNull();
  expect(coordinator.getSnapshot().phase).toBe("preparing");
});
