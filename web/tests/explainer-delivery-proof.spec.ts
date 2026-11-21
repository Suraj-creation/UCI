import { describe, expect, it } from "vitest";
import { createExplanationCoordinator, type ExplanationEffect, type ExplanationWork } from "@/features/chat/model/explanation";
import { buildExplanationCheckpoint } from "@/features/chat/model/explanation-checkpoint";
const revision = "a".repeat(64), digest = "b".repeat(64);
const target = { kind: "home_unit" as const, key: "unit", revision,
  source: { sessionId: "home", messageId: "1", unitId: "unit", revision } };
const narration = { id: "derived", revision: digest, targetRevision: revision, deliveryRole: "full" as const,
  scriptDigest: digest, complete: true };
const receipt = { v: 1 as const, narration_revision: digest, target_revision: revision,
  raw_script_sha256: digest, raw_script_chars: 30, prepared_script_sha256: digest, prepared_script_chars: 30,
  preparation_policy: "spoken_prose_v1" as const, preparation_version: 1 as const, effective_budget: 3000,
  coverage: "whole" as const, truncated: false as const, audio_sha256: "c".repeat(64), media_type: "audio/mpeg" };
function work(effects: readonly ExplanationEffect[], type: ExplanationWork["type"]) {
  const value = effects.find(effect => effect.type === type);
  if (!value || !("token" in value)) throw new Error(`Missing ${type}`);
  return value;
}
function ready() {
  const c = createExplanationCoordinator({ enabled: true });
  c.dispatch({ type: "START_AUDIO", experience: { v: 1, id: "experience", scope: "scope", rootSessionId: "home", mode: "quiet" } });
  const prepare = work(c.dispatch({ type: "SELECT_TARGET", target, intentId: "start", view: "home" }), "PREPARE_TARGET");
  const request = work(c.dispatch({ type: "RENDER_READY", token: prepare.token, receipt: { outcome: "completed", persisted: true, displayed: true,
    target, batch: { sessionId: "home", messageId: "1", turnId: "lesson", contentRevision: "batch", unitContract: "lu1", displayedUnitIds: ["unit"] }, targets: [target] } }), "REQUEST_NARRATION");
  const synthesis = work(c.dispatch({ type: "NARRATION_READY", token: request.token, narration }), "SYNTHESIZE");
  return { c, synthesis };
}
describe("speech delivery evidence", () => {
  it("allows explicit exit after policy revocation while retaining its CAS identity", () => {
    const { c } = ready();
    c.dispatch({ type: "POLICY_CHANGED", enabled: false });
    c.dispatch({ type: "EXIT_MODE" });
    expect(c.getSnapshot().modeExited).toBe(true);
    expect(c.getSnapshot().experience?.id).toBe("experience");
    expect(c.getSnapshot().runAuthorized).toBe(false);
  });
  it("rejects a naked whole-coverage claim without a strict synthesis receipt", () => {
    const { c, synthesis } = ready();
    const effects = c.dispatch({ type: "AUDIO_READY", token: synthesis.token, audioRef: "blob:unverified" });
    expect(effects).toEqual([]);
    expect(c.getSnapshot().progress.unit.state).toBe("not_started");
  });
  it("requires the exact attempt proof in addition to natural whole coverage", () => {
    const { c, synthesis } = ready();
    const play = work(c.dispatch({ type: "AUDIO_READY", token: synthesis.token, audioRef: "verified", receipt }), "PLAY");
    c.dispatch({ type: "PLAYBACK_STARTED", token: play.token });
    c.dispatch({ type: "PLAYBACK_ENDED", token: play.token, coverage: "whole" });
    expect(c.getSnapshot().progress.unit.state).toBe("uncertain");
  });
  it("completes only with the current zero-start unskipped natural-end proof", () => {
    const { c, synthesis } = ready();
    const play = work(c.dispatch({ type: "AUDIO_READY", token: synthesis.token, audioRef: "verified", receipt }), "PLAY");
    c.dispatch({ type: "PLAYBACK_STARTED", token: play.token });
    c.dispatch({ type: "PLAYBACK_ENDED", token: play.token, coverage: "whole", wholeDelivery: {
      attemptId: play.token.attemptId!, coverage: "whole", startedFromZero: true, naturalEnd: true, unskipped: true,
    } });
    expect(c.getSnapshot().progress.unit.state).toBe("completed");
    expect(c.getSnapshot().unitNarrations.unit.speechReceipt).toEqual(receipt);
    expect(c.getSnapshot().unitNarrations.unit.wholeDelivery?.attemptId).toBe(play.token.attemptId);
  });
  it.each([false, true])("reload requires independently current narration identity, verified=%s", verified => {
    const { c, synthesis } = ready();
    const play = work(c.dispatch({ type: "AUDIO_READY", token: synthesis.token, audioRef: "verified", receipt }), "PLAY");
    c.dispatch({ type: "PLAYBACK_STARTED", token: play.token });
    c.dispatch({ type: "PLAYBACK_ENDED", token: play.token, coverage: "whole", wholeDelivery: {
      attemptId: play.token.attemptId!, coverage: "whole", startedFromZero: true, naturalEnd: true, unskipped: true,
    } });
    const state = c.getSnapshot();
    const restored = createExplanationCoordinator({ enabled: true });
    restored.dispatch({ type: "RESTORE_CHECKPOINT", experience: state.experience!,
      checkpoint: { ...buildExplanationCheckpoint(state)!, revision: 1 },
      verification: { batch: state.batch!, targets: [target], ...(verified ? { narrations: { unit: narration } } : {}) } });
    expect(restored.getSnapshot().progress.unit.state).toBe(verified ? "completed" : "uncertain");
    expect(restored.getSnapshot().phase).toBe("paused");
    expect(restored.getSnapshot().runAuthorized).toBe(false);
    expect(restored.getSnapshot().current).toBeNull();
  });
});
