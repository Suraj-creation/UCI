import { SCRIPT_HASH, speechReceipt, wholeDelivery } from "./fixtures/explanation-proof";
import test from "node:test";
import assert from "node:assert/strict";
import {
  createExplanationCoordinator,
  type ExplanationCoordinator,
  type ExplanationEffect,
  type ExplanationExperience,
  type ExplanationTarget,
  type ExplanationWork,
} from "../features/chat/model/explanation";
import {
  buildExplanationCheckpoint,
  explanationCheckpointOwner,
  parseExplanationCheckpoint,
} from "../features/chat/model/explanation-checkpoint";

const experience: ExplanationExperience = {
  v: 1, id: "experience-a", scope: "workspace-a", rootSessionId: "home", mode: "quiet",
};
const home = (revision = "sha256:one", unitId = "unit-one"): ExplanationTarget => ({
  kind: "home_unit", key: unitId, revision,
  source: { sessionId: "home", messageId: "message-one", unitId, revision },
});
const batch = {
  sessionId: "home", messageId: "message-one", turnId: "turn-one",
  contentRevision: "sha256:batch", unitContract: "lu1" as const,
  displayedUnitIds: ["unit-one", "unit-two"],
};
function setup() {
  const coordinator = createExplanationCoordinator({ enabled: true });
  coordinator.dispatch({ type: "START_AUDIO", experience });
  return coordinator;
}
function work(effects: readonly ExplanationEffect[], type: ExplanationWork["type"]) {
  const effect = effects.find((value): value is ExplanationWork => value.type === type);
  assert.ok(effect, `expected ${type}`);
  return effect;
}
function select(coordinator: ExplanationCoordinator, target = home(), intentId = "select-one") {
  return work(coordinator.dispatch({ type: "SELECT_TARGET", target, intentId, view: "home" }), "PREPARE_TARGET");
}
function rendered(coordinator: ExplanationCoordinator, effect: ExplanationWork, target = home()) {
  return coordinator.dispatch({
    type: "RENDER_READY", token: effect.token,
    receipt: { outcome: "completed", persisted: true, displayed: true, target, batch },
  });
}
function playback(coordinator: ExplanationCoordinator, role: "full" | "recap" = "full") {
  const prepare = select(coordinator);
  const request = work(rendered(coordinator, prepare), "REQUEST_NARRATION");
  const synthesis = work(coordinator.dispatch({
    type: "NARRATION_READY", token: request.token,
    narration: { id: "narration-one", revision: SCRIPT_HASH, targetRevision: home().revision,
      deliveryRole: role, scriptDigest: SCRIPT_HASH, complete: true },
  }), "SYNTHESIZE");
  return work(coordinator.dispatch({ type: "AUDIO_READY", token: synthesis.token, audioRef: "audio-one", receipt: speechReceipt(coordinator.getSnapshot().narration!) }), "PLAY");
}

test("default-off coordinator makes no work and restores no audio authority", () => {
  const coordinator = createExplanationCoordinator();
  const initial = coordinator.getSnapshot();
  assert.deepEqual(coordinator.dispatch({ type: "START_AUDIO", experience }), []);
  assert.deepEqual(coordinator.dispatch({ type: "SELECT_TARGET", target: home(), intentId: "one", view: "home" }), []);
  assert.equal(coordinator.getSnapshot(), initial);
  assert.equal(initial.enabled, false);
});

test("new intent is installed before stop/abort, and reverse preparation cannot steal it", () => {
  const coordinator = setup();
  const first = select(coordinator);
  let observedRevision = "";
  coordinator.subscribeEffects(effects => {
    if (effects.some(effect => effect.type === "STOP_PLAYBACK")) {
      observedRevision = coordinator.getSnapshot().target?.revision ?? "";
    }
  });
  const target = home("sha256:edited");
  const effects = coordinator.dispatch({ type: "SELECT_TARGET", target, intentId: "two", view: "panel" });
  const second = work(effects, "PREPARE_TARGET");
  assert.deepEqual(effects.map(effect => effect.type), ["STOP_PLAYBACK", "ABORT_PENDING", "PREPARE_TARGET"]);
  assert.equal(observedRevision, "sha256:edited");
  const current = coordinator.getSnapshot();
  assert.deepEqual(rendered(coordinator, first), []);
  assert.equal(coordinator.getSnapshot(), current);
  assert.equal(work(rendered(coordinator, second, target), "REQUEST_NARRATION").token.targetRevision, "sha256:edited");
});

test("matching job, experience, intent and exact source are all required", () => {
  const coordinator = setup();
  const prepare = select(coordinator);
  const current = coordinator.getSnapshot();
  for (const patch of [
    { experienceId: "other" }, { epoch: 999 }, { intentId: "other" },
    { targetRevision: "sha256:other" }, { jobId: "other" }, { attemptId: "other" },
  ]) {
    assert.deepEqual(rendered(coordinator, { ...prepare, token: { ...prepare.token, ...patch } }), []);
    assert.equal(coordinator.getSnapshot(), current);
  }
  assert.deepEqual(rendered(coordinator, prepare, { ...home(), source: { ...home().source, messageId: "other" } }), []);
  assert.equal(coordinator.getSnapshot(), current);
});

test("cancelled, unpersisted, hidden and non-displayed-unit results never authorize narration", () => {
  for (const patch of [
    { outcome: "cancelled" as const }, { persisted: false }, { displayed: false },
    { batch: { ...batch, displayedUnitIds: ["unit-two"] } },
    { batch: { ...batch, sessionId: "other" } },
  ]) {
    const coordinator = setup();
    const prepare = select(coordinator);
    assert.deepEqual(coordinator.dispatch({ type: "RENDER_READY", token: prepare.token,
      receipt: { outcome: "completed", persisted: true, displayed: true, target: home(), batch, ...patch } }), []);
    assert.equal(coordinator.getSnapshot().phase, "preparing");
  }
});

test("new retained question cancels old ownership and only its admitted rendered answer can speak", () => {
  const coordinator = setup();
  const old = select(coordinator);
  const input = (submissionId: string) => ({
    submissionId, localSequence: submissionId === "b" ? 2 : 3, scope: "workspace-a",
    kind: "new_question" as const, target: home(), payload: { text: `Question ${submissionId}`, attachments: ["resource"] },
  });
  const second = work(coordinator.dispatch({ type: "INPUT_RETAINED", intentId: "input-b", input: input("b") }), "ADMIT_INPUT");
  const thirdInput = input("c");
  const third = work(coordinator.dispatch({ type: "INPUT_RETAINED", intentId: "input-c", input: thirdInput }), "ADMIT_INPUT");
  thirdInput.payload.attachments.push("later mutation");
  assert.deepEqual(coordinator.getSnapshot().retainedInput?.payload, { text: "Question c", attachments: ["resource"] });
  assert.deepEqual(rendered(coordinator, old), []);
  assert.deepEqual(coordinator.dispatch({ type: "ADMISSION_RESULT", token: second.token,
    submissionId: "b", outcome: "accepted", sessionId: "exploration", turnId: "turn-b" }), []);
  coordinator.dispatch({ type: "ADMISSION_RESULT", token: third.token,
    submissionId: "c", outcome: "accepted", sessionId: "exploration", turnId: "turn-c" });
  const answer: ExplanationTarget = { kind: "exploration_answer", key: "answer-c", revision: "sha256:answer-c",
    source: home().source, answer: { sessionId: "exploration", messageId: "answer-message-c", turnId: "turn-c" } };
  const receipt = { outcome: "completed" as const, persisted: true, displayed: true, target: answer };
  assert.deepEqual(coordinator.dispatch({ type: "ANSWER_READY", token: third.token,
    submissionId: "c", turnId: "turn-b", receipt }), []);
  const effects = coordinator.dispatch({ type: "ANSWER_READY", token: third.token,
    submissionId: "c", turnId: "turn-c", receipt });
  assert.equal(work(effects, "REQUEST_NARRATION").token.targetRevision, "sha256:answer-c");
  assert.equal(coordinator.getSnapshot().retainedInput?.submissionId, "c");
});

test("floating-to-panel handoff changes only view and preserves in-flight job", () => {
  const coordinator = setup();
  const prepare = select(coordinator);
  const before = coordinator.getSnapshot();
  assert.deepEqual(coordinator.dispatch({ type: "VIEW_HANDOFF", targetKey: "unit-one", targetRevision: home().revision, view: "panel" }), []);
  assert.equal(coordinator.getSnapshot().current, before.current);
  assert.equal(coordinator.getSnapshot().epoch, before.epoch);
  assert.equal(coordinator.getSnapshot().view, "panel");
  assert.equal(work(rendered(coordinator, prepare), "REQUEST_NARRATION").token.epoch, before.epoch);
});

test("duplicate admission and delayed older retained inputs cannot replace the admitted current turn", () => {
  const coordinator = setup();
  const input = { submissionId: "newest", localSequence: 3, scope: "workspace-a", kind: "new_question" as const,
    target: home(), payload: { text: "Newest question" } };
  const admission = work(coordinator.dispatch({ type: "INPUT_RETAINED", intentId: "input", input }), "ADMIT_INPUT");
  coordinator.dispatch({ type: "ADMISSION_RESULT", token: admission.token,
    submissionId: "newest", outcome: "accepted", sessionId: "exploration", turnId: "correct-turn" });
  const current = coordinator.getSnapshot();
  assert.deepEqual(coordinator.dispatch({ type: "ADMISSION_RESULT", token: admission.token,
    submissionId: "newest", outcome: "accepted", sessionId: "exploration", turnId: "wrong-turn" }), []);
  assert.equal(coordinator.getSnapshot(), current);
  for (const stale of [input, { ...input, submissionId: "older", localSequence: 2 }]) {
    assert.deepEqual(coordinator.dispatch({ type: "INPUT_RETAINED", intentId: "late", input: stale }), []);
  }
  assert.equal(coordinator.getSnapshot(), current);
  assert.equal(current.admittedTurn?.turnId, "correct-turn");
});

test("restored context needs explicit resume and uses recap when prior delivery is unknown", () => {
  const coordinator = setup();
  coordinator.dispatch({ type: "RESTORE", checkpoint: { v: 1, experience, target: home(), revision: 4 } });
  assert.equal(coordinator.getSnapshot().runAuthorized, false);
  const prepare = work(coordinator.dispatch({ type: "RESUME", intentId: "resume" }), "PREPARE_TARGET");
  const request = work(rendered(coordinator, prepare), "REQUEST_NARRATION");
  assert.equal(request.type === "REQUEST_NARRATION" && request.deliveryRole, "recap");
});

test("recap playback cannot complete a Home unit", () => {
  const coordinator = setup();
  const first = playback(coordinator);
  coordinator.dispatch({ type: "PLAYBACK_STARTED", token: first.token });
  coordinator.dispatch({ type: "PAUSE" });
  const prepare = work(coordinator.dispatch({ type: "RESUME", intentId: "resume" }), "PREPARE_TARGET");
  const request = work(rendered(coordinator, prepare), "REQUEST_NARRATION");
  const synthesis = work(coordinator.dispatch({ type: "NARRATION_READY", token: request.token,
    narration: { id: "recap", revision: SCRIPT_HASH, targetRevision: home().revision,
      deliveryRole: "recap", scriptDigest: SCRIPT_HASH, complete: true } }), "SYNTHESIZE");
  const play = work(coordinator.dispatch({ type: "AUDIO_READY", token: synthesis.token, audioRef: "recap-audio", receipt: speechReceipt(coordinator.getSnapshot().narration!) }), "PLAY");
  coordinator.dispatch({ type: "PLAYBACK_STARTED", token: play.token });
  coordinator.dispatch({ type: "PLAYBACK_ENDED", token: play.token, coverage: "whole", wholeDelivery: wholeDelivery(play.token) });
  assert.equal(coordinator.getSnapshot().progress["unit-one"].state, "uncertain");
});

test("pause, stop, revocation and restore invalidate late work and automatic return", () => {
  for (const type of ["PAUSE", "STOP", "POLICY_CHANGED", "RESTORE"] as const) {
    const coordinator = setup();
    const prepare = select(coordinator);
    const event = type === "POLICY_CHANGED" ? { type, enabled: false }
      : type === "RESTORE" ? { type, checkpoint: { v: 1 as const, experience, target: home(), revision: 3 } } : { type };
    coordinator.dispatch(event);
    const stopped = coordinator.getSnapshot();
    assert.equal(stopped.runAuthorized, false);
    assert.deepEqual(rendered(coordinator, prepare), []);
    assert.equal(coordinator.getSnapshot(), stopped);
    const returned = coordinator.dispatch({ type: "RETURN_HOME", target: home(), intentId: "return" });
    assert.equal(returned.some(effect => effect.type === "REQUEST_NARRATION" || effect.type === "PLAY"), false);
    assert.equal(coordinator.getSnapshot().runAuthorized, false);
  }
});

test("only matching full whole-delivery playback completes Home; completion never requests a batch", () => {
  const coordinator = setup();
  const play = playback(coordinator);
  assert.ok(play.token.attemptId);
  coordinator.dispatch({ type: "PLAYBACK_STARTED", token: play.token });
  assert.equal(coordinator.getSnapshot().progress["unit-one"].state, "started");
  const before = coordinator.getSnapshot();
  assert.deepEqual(coordinator.dispatch({ type: "PLAYBACK_ENDED", token: { ...play.token, attemptId: "old-attempt" }, coverage: "whole" }), []);
  assert.equal(coordinator.getSnapshot(), before);
  const ended = coordinator.dispatch({ type: "PLAYBACK_ENDED", token: play.token, coverage: "whole", wholeDelivery: wholeDelivery(play.token) });
  assert.equal(coordinator.getSnapshot().progress["unit-one"].state, "completed");
  assert.equal(ended.some(effect => effect.type === "REQUEST_BATCH"), false);
  const next = coordinator.dispatch({ type: "CONTINUE_REQUESTED", batchRevision: "sha256:batch", intentId: "continue" });
  assert.equal(work(next, "REQUEST_BATCH").token.epoch, before.epoch + 1);
  assert.deepEqual(coordinator.dispatch({ type: "CONTINUE_REQUESTED", batchRevision: "sha256:batch", intentId: "duplicate" }), []);
});

test("partial delivery, pause and failure remain uncertain; resume cannot claim exact progress", () => {
  for (const ending of ["partial", "pause", "failure"] as const) {
    const coordinator = setup();
    const play = playback(coordinator);
    coordinator.dispatch({ type: "PLAYBACK_STARTED", token: play.token });
    if (ending === "partial") coordinator.dispatch({ type: "PLAYBACK_ENDED", token: play.token, coverage: "partial" });
    else if (ending === "pause") coordinator.dispatch({ type: "PAUSE" });
    else coordinator.dispatch({ type: "PLAYBACK_FAILED", token: play.token });
    assert.equal(coordinator.getSnapshot().progress["unit-one"].state, "uncertain");
    const resumed = work(coordinator.dispatch({ type: "RESUME", intentId: "resume" }), "PREPARE_TARGET");
    const narration = work(rendered(coordinator, resumed), "REQUEST_NARRATION");
    assert.equal(narration.type === "REQUEST_NARRATION" && narration.deliveryRole, "recap");
    assert.equal(coordinator.getSnapshot().progress["unit-one"].state, "uncertain");
  }
});

test("incomplete or wrong-role narration cannot reach synthesis; stale failures are silent", () => {
  const coordinator = setup();
  const prepare = select(coordinator);
  const narration = work(rendered(coordinator, prepare), "REQUEST_NARRATION");
  const reference = { id: "script", revision: "one", targetRevision: home().revision,
    deliveryRole: "full" as const, scriptDigest: SCRIPT_HASH, complete: true };
  for (const patch of [{ complete: false }, { targetRevision: "other" }, { deliveryRole: "clarification" as const }]) {
    assert.deepEqual(coordinator.dispatch({ type: "NARRATION_READY", token: narration.token, narration: { ...reference, ...patch } }), []);
  }
  select(coordinator, home("sha256:two"), "newer");
  const current = coordinator.getSnapshot();
  assert.deepEqual(coordinator.dispatch({ type: "WORK_FAILED", token: narration.token, code: "port_failed" }), []);
  assert.equal(coordinator.getSnapshot(), current);
});

test("late narration, synthesis and player callbacks cannot change a newly selected revision", () => {
  for (const stage of ["narration", "synthesis", "playback"] as const) {
    const coordinator = setup();
    const prepare = select(coordinator);
    const request = work(rendered(coordinator, prepare), "REQUEST_NARRATION");
    const narration = { id: "old-script", revision: SCRIPT_HASH, targetRevision: home().revision,
      deliveryRole: "full" as const, scriptDigest: SCRIPT_HASH, complete: true };
    const narrationEvent = { type: "NARRATION_READY" as const, token: request.token, narration };
    let late: Parameters<ExplanationCoordinator["dispatch"]>[0] = narrationEvent;
    if (stage !== "narration") {
      const synthesis = work(coordinator.dispatch(narrationEvent), "SYNTHESIZE");
      late = { type: "AUDIO_READY", token: synthesis.token, audioRef: "old-audio", receipt: speechReceipt(coordinator.getSnapshot().narration!) };
      if (stage === "playback") {
        const play = work(coordinator.dispatch(late), "PLAY");
        late = { type: "PLAYBACK_STARTED", token: play.token };
      }
    }
    select(coordinator, home("sha256:new"), "new");
    const current = coordinator.getSnapshot();
    assert.deepEqual(coordinator.dispatch(late), []);
    assert.equal(coordinator.getSnapshot(), current);
    assert.equal(current.phase, "preparing");
  }
});

test("explicit Continue supersedes narration/playback; duplicate Continue and old completion stay inert", () => {
  for (const stage of ["narration", "playback", "paused"] as const) {
    const coordinator = setup();
    let previous;
    if (stage === "narration") previous = work(rendered(coordinator, select(coordinator)), "REQUEST_NARRATION");
    else {
      previous = playback(coordinator);
      coordinator.dispatch({ type: "PLAYBACK_STARTED", token: previous.token });
      if (stage === "paused") coordinator.dispatch({ type: "PAUSE" });
    }
    const effects = coordinator.dispatch({ type: "CONTINUE_REQUESTED", batchRevision: "sha256:batch", intentId: "continue" });
    work(effects, "REQUEST_BATCH");
    assert.deepEqual(effects.map(effect => effect.type), ["STOP_PLAYBACK", "ABORT_PENDING", "REQUEST_BATCH"]);
    const current = coordinator.getSnapshot();
    assert.deepEqual(coordinator.dispatch({ type: "WORK_FAILED", token: previous.token, code: "port_failed" }), []);
    assert.deepEqual(coordinator.dispatch({ type: "CONTINUE_REQUESTED", batchRevision: "sha256:batch", intentId: "again" }), []);
    assert.equal(coordinator.getSnapshot(), current);
  }
});

const allTargets = [home(), home("sha256:two", "unit-two")];
function renderedBatch(coordinator: ExplanationCoordinator, prepare: ExplanationWork, target: ExplanationTarget) {
  return coordinator.dispatch({ type: "RENDER_READY", token: prepare.token,
    receipt: { outcome: "completed", persisted: true, displayed: true, target, batch, targets: allTargets } });
}
function playRequest(coordinator: ExplanationCoordinator, request: ExplanationWork) {
  assert.equal(request.type, "REQUEST_NARRATION");
  if (request.type !== "REQUEST_NARRATION") throw new Error("wrong request");
  const synthesis = work(coordinator.dispatch({ type: "NARRATION_READY", token: request.token,
    narration: { id: `narration-${request.target.key}`, revision: SCRIPT_HASH, targetRevision: request.target.revision,
      deliveryRole: request.deliveryRole, scriptDigest: SCRIPT_HASH, complete: true } }), "SYNTHESIZE");
  const play = work(coordinator.dispatch({ type: "AUDIO_READY", token: synthesis.token, audioRef: "audio", receipt: speechReceipt(coordinator.getSnapshot().narration!) }), "PLAY");
  coordinator.dispatch({ type: "PLAYBACK_STARTED", token: play.token });
  return play;
}
function completedAStartedB() {
  const coordinator = setup();
  const first = playRequest(coordinator, work(renderedBatch(coordinator, select(coordinator), allTargets[0]), "REQUEST_NARRATION"));
  const next = work(coordinator.dispatch({ type: "PLAYBACK_ENDED", token: first.token, coverage: "whole", wholeDelivery: wholeDelivery(first.token) }), "PREPARE_TARGET");
  const second = playRequest(coordinator, work(renderedBatch(coordinator, next, allTargets[1]), "REQUEST_NARRATION"));
  return { coordinator, second };
}

test("I3 active close returns first unfinished B, preserving completed A and retained question", () => {
  const { coordinator, second } = completedAStartedB();
  coordinator.dispatch({ type: "INPUT_RETAINED", intentId: "question", input: {
    submissionId: "question-b", localSequence: 1, scope: experience.scope, kind: "new_question",
    target: allTargets[1], payload: { text: "Why B?" },
  } });
  const returned = work(coordinator.dispatch({ type: "RETURN_HOME", intentId: "close" }), "PREPARE_TARGET");
  assert.equal(returned.type === "PREPARE_TARGET" && returned.target.key, "unit-two");
  assert.equal(coordinator.getSnapshot().progress["unit-one"].state, "completed");
  assert.equal(coordinator.getSnapshot().progress["unit-two"].state, "uncertain");
  assert.equal(coordinator.getSnapshot().retainedInput?.submissionId, "question-b");
  assert.deepEqual(coordinator.dispatch({ type: "PLAYBACK_ENDED", token: second.token, coverage: "whole", wholeDelivery: wholeDelivery(second.token) }), []);
  const recap = work(renderedBatch(coordinator, returned, allTargets[1]), "REQUEST_NARRATION");
  assert.equal(recap.type === "REQUEST_NARRATION" && recap.deliveryRole, "recap");
  const play = playRequest(coordinator, recap);
  const full = work(coordinator.dispatch({ type: "PLAYBACK_ENDED", token: play.token, coverage: "whole", wholeDelivery: wholeDelivery(play.token) }), "REQUEST_NARRATION");
  assert.equal(full.type === "REQUEST_NARRATION" && full.deliveryRole, "full");
  assert.equal(coordinator.getSnapshot().progress["unit-two"].state, "uncertain");
});

test("I3 a fully spoken clarification automatically returns to unfinished B, then recaps and teaches B", () => {
  const { coordinator } = completedAStartedB();
  const admission = work(coordinator.dispatch({ type: "INPUT_RETAINED", intentId: "question", input: {
    submissionId: "question-b", localSequence: 1, scope: experience.scope, kind: "new_question",
    target: allTargets[1], payload: { text: "Why B?" },
  } }), "ADMIT_INPUT");
  coordinator.dispatch({ type: "ADMISSION_RESULT", token: admission.token, submissionId: "question-b",
    outcome: "accepted", sessionId: "exploration", turnId: "question-turn" });
  const answer: ExplanationTarget = { kind: "exploration_answer", key: "answer-b", revision: "answer-v1",
    source: allTargets[1].source, answer: { sessionId: "exploration", messageId: "answer-message", turnId: "question-turn" } };
  const request = work(coordinator.dispatch({ type: "ANSWER_READY", token: admission.token, submissionId: "question-b",
    turnId: "question-turn", receipt: { outcome: "completed", persisted: true, displayed: true, target: answer } }), "REQUEST_NARRATION");
  const play = playRequest(coordinator, request);
  const effects = coordinator.dispatch({ type: "PLAYBACK_ENDED", token: play.token, coverage: "whole", wholeDelivery: wholeDelivery(play.token) });
  const prepare = work(effects, "PREPARE_TARGET");
  assert.equal(prepare.type === "PREPARE_TARGET" && prepare.target.key, "unit-two");
  assert.equal(coordinator.getSnapshot().view, "home");
  assert.equal(coordinator.getSnapshot().progress["unit-one"].state, "completed");
  assert.equal(coordinator.getSnapshot().progress["unit-two"].state, "uncertain");
  assert.equal(effects.some(effect => effect.type === "REQUEST_BATCH"), false);
});

test("I3 pause/stop/failure close selects B without scheduling teaching", () => {
  for (const type of ["PAUSE", "STOP", "PLAYBACK_FAILED"] as const) {
    const { coordinator, second } = completedAStartedB();
    coordinator.dispatch(type === "PLAYBACK_FAILED" ? { type, token: second.token } : { type });
    const effects = coordinator.dispatch({ type: "RETURN_HOME", intentId: "close" });
    assert.equal(effects.some(effect => "token" in effect), false);
    assert.equal(coordinator.getSnapshot().target?.key, "unit-two");
    assert.equal(coordinator.getSnapshot().runAuthorized, false);
    assert.equal(coordinator.getSnapshot().progress["unit-one"].state, "completed");
  }
});

test("I3 closing a full completed batch never obtains another batch", () => {
  const { coordinator, second } = completedAStartedB();
  coordinator.dispatch({ type: "PLAYBACK_ENDED", token: second.token, coverage: "whole", wholeDelivery: wholeDelivery(second.token) });
  const effects = coordinator.dispatch({ type: "RETURN_HOME", intentId: "close" });
  assert.equal(effects.some(effect => "token" in effect), false);
  assert.equal(coordinator.getSnapshot().phase, "completed");
  assert.equal(coordinator.getSnapshot().view, "home");
  assert.equal(work(coordinator.dispatch({ type: "CONTINUE_REQUESTED", batchRevision: batch.contentRevision,
    intentId: "explicit-continue" }), "REQUEST_BATCH").type, "REQUEST_BATCH");
});

test("I3 missing or changed return source pauses instead of inventing a concept", () => {
  const coordinator = setup();
  rendered(coordinator, select(coordinator));
  const play = playRequest(coordinator, { type: "REQUEST_NARRATION", token: coordinator.getSnapshot().current!, target: home(), deliveryRole: "full" });
  coordinator.dispatch({ type: "PLAYBACK_ENDED", token: play.token, coverage: "whole", wholeDelivery: wholeDelivery(play.token) });
  const effects = coordinator.dispatch({ type: "RETURN_HOME", intentId: "close" });
  assert.equal(effects.some(effect => "token" in effect), false);
  assert.equal(coordinator.getSnapshot().error, "source_unverified");
  assert.equal(coordinator.getSnapshot().runAuthorized, false);
});

test("I3 checkpoint captures bounded batch identities but no transient playback state", () => {
  const { coordinator } = completedAStartedB();
  const draft = buildExplanationCheckpoint(coordinator.getSnapshot());
  assert.ok(draft);
  assert.equal(draft.units.length, 2);
  assert.equal(draft.return_unit, "unit-two");
  assert.equal(draft.units[0].state, "completed");
  assert.equal("audioRef" in draft, false);
  assert.equal("runAuthorized" in draft, false);
  assert.equal(parseExplanationCheckpoint({ ...draft, revision: 2 })?.revision, 2);
  assert.equal(parseExplanationCheckpoint({ ...draft, revision: 2, playing: true }), null);
  assert.equal(parseExplanationCheckpoint({ ...draft, revision: 2, units: [...draft.units].reverse() }), null);
  assert.equal(parseExplanationCheckpoint({ ...draft, revision: 2, return_unit: "outside-batch" }), null);
  assert.equal(parseExplanationCheckpoint({ ...draft, revision: 2, v: 2 }), null);
  assert.equal(parseExplanationCheckpoint({ ...draft, revision: Number.MAX_SAFE_INTEGER + 1 }), null);
  assert.equal(parseExplanationCheckpoint({ ...draft, revision: 1, units: Array.from({ length: 129 }, () => draft.units[0]) }), null);
  assert.equal(parseExplanationCheckpoint({ ...draft, revision: 1, batch: { ...draft.batch!,
    displayedUnitIds: ["unit-one", "unit-one"] } }), null);
  assert.equal(parseExplanationCheckpoint({ ...draft, revision: 1, batch: { ...draft.batch!,
    displayedUnitIds: [] }, units: [], return_unit: null }), null);
  const units = draft.units.map(unit => ({ ...unit, target: { ...unit.target,
    revision: "changed", source: { ...unit.target.source, revision: "changed" } } }));
  assert.equal(parseExplanationCheckpoint({ ...draft, revision: 1, units }), null);
});

test("I3 explicit prebatch mode and default exit checkpoint preserve only bounded mode state", () => {
  const coordinator = setup();
  const initial = buildExplanationCheckpoint(coordinator.getSnapshot());
  assert.deepEqual(initial, { v: 1, mode: "quiet", experience_id: experience.id, batch: null, return_unit: null, units: [] });
  assert.ok(parseExplanationCheckpoint({ ...initial, revision: 1 }));
  const exited = buildExplanationCheckpoint(coordinator.getSnapshot(), "default");
  assert.equal(exited?.mode, "default");
  assert.equal(exited?.batch, null);
});

test("I3 reload stays paused and downgrades completed delivery until I4 whole evidence exists", () => {
  const { coordinator: prior } = completedAStartedB();
  const checkpoint = { ...buildExplanationCheckpoint(prior.getSnapshot())!, revision: 3 };
  const coordinator = setup();
  const effects = coordinator.dispatch({ type: "RESTORE_CHECKPOINT", checkpoint, experience,
    verification: { batch, targets: allTargets } });
  assert.equal(effects.some(effect => "token" in effect), false);
  assert.equal(coordinator.getSnapshot().phase, "paused");
  assert.equal(coordinator.getSnapshot().runAuthorized, false);
  assert.equal(coordinator.getSnapshot().checkpointRevision, 3);
  assert.equal(coordinator.getSnapshot().persistence, "unsaved");
  assert.equal(coordinator.getSnapshot().restorationSequence, 1);
  assert.equal(coordinator.getSnapshot().progress["unit-one"].state, "uncertain");
  assert.equal(coordinator.getSnapshot().progress["unit-two"].state, "uncertain");
  assert.equal(coordinator.getSnapshot().target?.key, "unit-one");
  assert.equal(coordinator.dispatch({ type: "RETURN_HOME", intentId: "reopen" }).some(effect => "token" in effect), false);
});

test("I3 invalid or unverified restored source retains safe paused recovery", () => {
  const { coordinator: prior } = completedAStartedB();
  const checkpoint = { ...buildExplanationCheckpoint(prior.getSnapshot())!, revision: 3 };
  for (const verification of [undefined, { batch: { ...batch, contentRevision: "changed" }, targets: allTargets }]) {
    const coordinator = setup();
    coordinator.dispatch({ type: "RESTORE_CHECKPOINT", checkpoint, experience, verification });
    assert.equal(coordinator.getSnapshot().runAuthorized, false);
    assert.equal(coordinator.getSnapshot().target, null);
    assert.equal(coordinator.getSnapshot().error, "source_unverified");
    assert.deepEqual(coordinator.dispatch({ type: "RESUME", intentId: "resume" }), []);
  }
});

test("I3 invalid/unknown checkpoints revoke audio and identify restoration without rewriting old live progress", () => {
  const { coordinator } = completedAStartedB();
  const original = buildExplanationCheckpoint(coordinator.getSnapshot())!;
  const invalid = { ...original, revision: 2, v: 2 } as unknown as NonNullable<ReturnType<typeof parseExplanationCheckpoint>>;
  const effects = coordinator.dispatch({ type: "RESTORE_CHECKPOINT", checkpoint: invalid, experience });
  assert.equal(effects.some(effect => effect.type === "STOP_PLAYBACK"), true);
  assert.equal(coordinator.getSnapshot().restorationSequence, 1);
  assert.equal(coordinator.getSnapshot().runAuthorized, false);
  assert.equal(coordinator.getSnapshot().progress["unit-one"].state, "completed");
  assert.equal(coordinator.getSnapshot().error, "source_unverified");
  const old = { v: 2, experience, target: home(), revision: 2 } as unknown as {
    v: 1; experience: ExplanationExperience; target: ExplanationTarget; revision: number;
  };
  coordinator.dispatch({ type: "RESTORE", checkpoint: old });
  assert.equal(coordinator.getSnapshot().restorationSequence, 2);
  assert.equal(coordinator.getSnapshot().runAuthorized, false);
});

test("I3 stale checkpoint owners cannot acknowledge, fail, conflict or replace current progress", () => {
  const { coordinator } = completedAStartedB();
  const old = explanationCheckpointOwner(coordinator.getSnapshot());
  coordinator.dispatch({ type: "PAUSE" });
  const current = coordinator.getSnapshot();
  for (const event of [
    { type: "CHECKPOINT_SAVED" as const, owner: old, revision: 1 },
    { type: "CHECKPOINT_FAILED" as const, owner: old },
    { type: "CHECKPOINT_CONFLICT" as const, owner: old, currentRevision: 2 },
  ]) {
    assert.deepEqual(coordinator.dispatch(event), []);
    assert.equal(coordinator.getSnapshot(), current);
  }
});

test("I3 failed writes stay visibly unsaved, recover explicitly; CAS conflicts pause without merging completion", () => {
  const { coordinator } = completedAStartedB();
  const owner = explanationCheckpointOwner(coordinator.getSnapshot());
  coordinator.dispatch({ type: "CHECKPOINT_FAILED", owner });
  assert.equal(coordinator.getSnapshot().persistence, "unavailable");
  assert.equal(coordinator.getSnapshot().checkpointRevision, 0);
  coordinator.dispatch({ type: "CHECKPOINT_SAVED", owner, revision: 1 });
  assert.equal(coordinator.getSnapshot().persistence, "saved");
  assert.equal(coordinator.getSnapshot().checkpointRevision, 1);
  const effects = coordinator.dispatch({ type: "CHECKPOINT_CONFLICT", owner, currentRevision: 2 });
  assert.equal(coordinator.getSnapshot().persistence, "conflict");
  assert.equal(coordinator.getSnapshot().runAuthorized, false);
  assert.equal(coordinator.getSnapshot().progress["unit-two"].state, "uncertain");
  assert.equal(effects.some(effect => effect.type === "STOP_PLAYBACK"), true);
  assert.equal(coordinator.dispatch({ type: "RETURN_HOME", intentId: "close" }).some(effect => "token" in effect), false);
  assert.deepEqual(coordinator.dispatch({ type: "RESUME", intentId: "unsafe-resume" }), []);
  assert.equal(coordinator.getSnapshot().runAuthorized, false);
  assert.deepEqual(coordinator.dispatch({ type: "START_AUDIO", experience: { ...experience, id: "replacement" } }), []);
  assert.equal(coordinator.getSnapshot().checkpointRevision, 1);
  assert.equal(coordinator.getSnapshot().runAuthorized, false);
});

test("I3 a new explicit experience preserves known CAS revision for the same root session", () => {
  const coordinator = setup();
  coordinator.dispatch({ type: "CHECKPOINT_SAVED", owner: explanationCheckpointOwner(coordinator.getSnapshot()), revision: 3 });
  coordinator.dispatch({ type: "STOP" });
  coordinator.dispatch({ type: "START_AUDIO", experience: { ...experience, id: "replacement" } });
  assert.equal(coordinator.getSnapshot().checkpointRevision, 3);
  assert.equal(coordinator.getSnapshot().persistence, "unsaved");
  coordinator.dispatch({ type: "START_AUDIO", experience: { ...experience, id: "other-session", rootSessionId: "other" } });
  assert.equal(coordinator.getSnapshot().checkpointRevision, 0);
});

test("I3 explicit mode exit persists default and revokes local teaching until a new activation", () => {
  const { coordinator, second } = completedAStartedB();
  const stopped = coordinator.dispatch({ type: "EXIT_MODE" });
  assert.equal(stopped.some(effect => effect.type === "STOP_PLAYBACK"), true);
  assert.equal(coordinator.getSnapshot().modeExited, true);
  assert.equal(coordinator.getSnapshot().runAuthorized, false);
  assert.equal(buildExplanationCheckpoint(coordinator.getSnapshot())?.mode, "default");
  assert.deepEqual(coordinator.dispatch({ type: "RESUME", intentId: "resume-after-exit" }), []);
  assert.deepEqual(coordinator.dispatch({ type: "INPUT_RETAINED", intentId: "question-after-exit", input: {
    submissionId: "after-exit", localSequence: 1, scope: experience.scope, kind: "new_question",
    target: allTargets[1], payload: { text: "question" },
  } }), []);
  assert.deepEqual(coordinator.dispatch({ type: "PLAYBACK_ENDED", token: second.token, coverage: "whole", wholeDelivery: wholeDelivery(second.token) }), []);
  coordinator.dispatch({ type: "CHECKPOINT_SAVED", owner: explanationCheckpointOwner(coordinator.getSnapshot()), revision: 4 });
  assert.equal(coordinator.getSnapshot().checkpointRevision, 4);
  assert.equal(buildExplanationCheckpoint(coordinator.getSnapshot())?.mode, "default");
  const checkpoint = { ...buildExplanationCheckpoint(coordinator.getSnapshot())!, revision: 4 };
  const restored = setup();
  restored.dispatch({ type: "RESTORE_CHECKPOINT", checkpoint, experience });
  assert.equal(restored.getSnapshot().modeExited, true);
  assert.equal(buildExplanationCheckpoint(restored.getSnapshot())?.mode, "default");
  assert.deepEqual(restored.dispatch({ type: "RESUME", intentId: "restore-default" }), []);
  coordinator.dispatch({ type: "START_AUDIO", experience: { ...experience, id: "reactivated" } });
  assert.equal(coordinator.getSnapshot().modeExited, false);
  assert.equal(coordinator.getSnapshot().runAuthorized, true);
  assert.equal(coordinator.getSnapshot().checkpointRevision, 4);
  assert.equal(buildExplanationCheckpoint(coordinator.getSnapshot())?.mode, "quiet");
});
