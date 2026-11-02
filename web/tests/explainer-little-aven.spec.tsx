import { act, cleanup, render, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { ExplanationProvider } from "@/context/ExplanationContext";
import type { QuizFollowupController, QuizFollowupTabContext, FollowupThreadState } from "@/context/QuizFollowupContext";
import { createEmptyThreadState } from "@/context/QuizFollowupContext";
import { ExplanationBridge, type ExplanationPorts } from "@/features/chat/components/ExplanationBridge";
import { createExplanationCoordinator, type ExplanationTarget } from "@/features/chat/model/explanation";
import { createLittleAvenExplanation } from "@/features/chat/controllers/LittleAvenExplanation";
import { retentionScopeKey } from "@/features/chat/model/retained-input";
import type { StartTurnMessage } from "@/features/chat/model/protocol";
import type { SessionDetail, SessionMessage } from "@/lib/session-api";
import { unitHash } from "@/lib/lesson-units";
import { SCRIPT_HASH, speechReceipt } from "./fixtures/explanation-proof";
import { createInteractiveVoiceIntents } from "@/features/chat/model/interactive-voice";

afterEach(cleanup);
const scope = { principal: "user:fixture", workspaceId: "" };
const source = "A conserved quantity stays constant.";
const selection = { selectedText: source, parentSessionId: "home", sourceMessageId: 2,
  sourceMessageText: source, sourceMessageRole: "assistant" as const,
  unitContract: "lu1", unitId: "unit-a", unitHash: unitHash(source) };
const homeTarget: ExplanationTarget = { kind: "home_unit", key: "home-unit", revision: selection.unitHash,
  source: { sessionId: "home", messageId: "2", unitId: "unit-a", revision: selection.unitHash } };
const context = { questionKey: "passage", language: "en", tutorSelection: selection, followupSessionId: null } as QuizFollowupTabContext;
function deferred<T>() { let resolve!: (value: T) => void; return { promise: new Promise<T>(r => { resolve = r; }), resolve }; }

function fixture(play = false, answerIdentity: Pick<SessionMessage, "metadata" | "trace"> = {
  trace: { turn_id: "turn-c", total: 0, last_seq: 0, truncated: false },
}, mode: "quiet" | "interactive" = "quiet") {
  let currentScope: typeof scope | null = scope;
  const coordinator = createExplanationCoordinator({ enabled: true });
  const threads = new Map<string, FollowupThreadState>();
  const starts: StartTurnMessage[] = [];
  const old = deferred<{ sessionId: string; turnId: string }>();
  const settlement = deferred<{ disposition: "settled"; session_id: string; turn_id: string }>();
  const controller = {
    getThread: (key: string) => threads.get(key) ?? createEmptyThreadState(),
    updateThread: (key: string, update: (value: FollowupThreadState) => FollowupThreadState) => threads.set(key, update(threads.get(key) ?? createEmptyThreadState())),
    startRetainedMessage: vi.fn(async (_key: string, request: StartTurnMessage) => {
      starts.push(request);
      if (starts.length === 1) return old.promise;
      return { sessionId: "child", turnId: "turn-c" };
    }),
  } as unknown as QuizFollowupController;
  const registered = vi.fn();
  const narrationTargets: ExplanationTarget[] = [];
  const stopPlayback = vi.fn();
  const playbacks: unknown[] = [];
  const home: ExplanationPorts = { authorize: async () => true, stopPlayback,
    execute(work, { emit }) {
      if (work.type === "PREPARE_TARGET") emit({ type: "RENDER_READY", receipt: {
        outcome: "completed", persisted: true, displayed: true, target: work.target,
        ...(work.target.kind === "home_unit" ? { batch: { sessionId: "home", messageId: "2", turnId: "home-turn",
          contentRevision: "content", unitContract: "lu1", displayedUnitIds: ["unit-a"] }, targets: [homeTarget] } : {}),
      } });
      if (work.type === "REQUEST_NARRATION") {
        narrationTargets.push(work.target);
        if (play) emit({ type: "NARRATION_READY", narration: { id: `narration-${work.target.key}`, revision: SCRIPT_HASH,
          scriptDigest: SCRIPT_HASH, targetRevision: work.target.revision, deliveryRole: work.deliveryRole, complete: true } });
      }
      if (play && work.type === "SYNTHESIZE") emit({ type: "AUDIO_READY", audioRef: work.narration.id, receipt: speechReceipt(work.narration) });
      if (play && work.type === "PLAY") { playbacks.push(work); emit({ type: "PLAYBACK_STARTED" }); }
    } };
  const read = vi.fn(async (id: string) => (id === "home" ? {
    messages: [{ id: 2, role: "assistant", content: source, metadata: { turn_status: "completed" } }],
  } : { preferences: { parent_session_id: "home", exploration_anchor: { source_message_id: 2, unit_contract: "lu1",
    unit_id: "unit-a", unit_hash: selection.unitHash } }, messages: [
    { id: 3, role: "user", content: "C" },
    { id: 4, role: "assistant", content: "Answer C.", ...answerIdentity,
      metadata: { ...answerIdentity.metadata, turn_status: "completed" } },
  ] }) as SessionDetail);
  const settle = vi.fn((_request: { submissionId: string; retirementId: string }) => settlement.promise);
  const adapter = createLittleAvenExplanation({ coordinator, controller, home, registerAnswer: registered,
    currentScope: () => currentScope, retireNarration: async () => true, readSession: read, settle });
  adapter.mount();
  render(<ExplanationProvider coordinator={coordinator}><ExplanationBridge ports={adapter.ports} /></ExplanationProvider>);
  act(() => {
    coordinator.dispatch({ type: "START_AUDIO", experience: { v: 1, id: "experience", scope: retentionScopeKey(scope), rootSessionId: "home", mode } });
    coordinator.dispatch({ type: "SELECT_TARGET", target: homeTarget, intentId: "home", view: "home" });
  });
  return { coordinator, controller, adapter, starts, old, settle, settlement, read, registered, narrationTargets, stopPlayback, playbacks,
    changeScope: () => { currentScope = { ...scope, principal: "user:other" }; } };
}

it("a Home spoken question enters I2 with its original source and its own final Interactive submission", () => {
  const f = fixture(false, undefined, "interactive");
  const intents = createInteractiveVoiceIntents({ coordinator: f.coordinator, currentScope: () => scope });
  const capture = intents.begin({ selection, language: "en" })!;
  const recognized = intents.recognize(capture, "Why is it constant?")!;
  const request: StartTurnMessage = { type: "start_turn", content: recognized.text, tools: [], attachments: [], language: "en" };
  let accepted: ReturnType<typeof f.adapter.retainCaptured> = { accepted: false };
  act(() => { accepted = f.adapter.retainCaptured(recognized, context, request, {
    signal: new AbortController().signal, isCurrent: () => intents.isCurrent(capture),
  }); });
  expect(accepted.accepted).toBe(true);
  const retained = f.coordinator.getSnapshot().retainedInput!;
  expect(retained.submissionId).not.toBe(capture.id);
  expect(retained.payload).toMatchObject({ content: recognized.text, learning_mode: "interactive",
    selection_tutor_context: { parent_session_id: "home", source_message_id: 2, unit_id: "unit-a", unit_hash: selection.unitHash } });
  expect(Object.isFrozen(retained.payload)).toBe(true);
  expect(f.controller.getThread("passage").messages.filter(message => message.role === "user")).toHaveLength(1);
  expect(f.adapter.retainCaptured(recognized, context, request, { signal: new AbortController().signal, isCurrent: () => true }).accepted).toBe(false);
  f.adapter.dispose();
});

it("a delayed spoken route cannot overwrite newer input or redirect the captured source", () => {
  const f = fixture(false, undefined, "interactive");
  const intents = createInteractiveVoiceIntents({ coordinator: f.coordinator, currentScope: () => scope });
  const capture = intents.begin({ selection, language: "en" })!;
  const question = intents.recognize(capture, "old speech")!;
  act(() => f.coordinator.dispatch({ type: "SELECT_TARGET", target: { ...homeTarget, key: "newer" }, intentId: "newer", view: "home" }));
  const before = f.coordinator.getSnapshot();
  expect(f.adapter.retainCaptured(question, context, { type: "start_turn", content: question.text },
    { signal: new AbortController().signal, isCurrent: () => intents.isCurrent(capture) }).accepted).toBe(false);
  expect(f.coordinator.getSnapshot()).toBe(before);
  expect(f.starts).toHaveLength(0);
  f.adapter.dispose();
});

it.each([false, true])("explicit text recovery keeps the entire frozen request and responsibility after projection failure=%s", async projectionFails => {
  const f = fixture(false, undefined, "interactive");
  const intents = createInteractiveVoiceIntents({ coordinator: f.coordinator, currentScope: () => scope });
  const capture = intents.begin({ selection, language: "en", requestTemplate: { type: "start_turn", tools: ["reason"],
    attachments: [], notebook_references: [{ notebook_id: "notes", record_ids: ["one"] }], config: { custom: "kept" } } })!;
  const question = { capture, text: "Edited recognized question", status: "superseded" as const };
  let receipt!: ReturnType<typeof f.adapter.retainRecovered>;
  act(() => {
    const activation = f.adapter.observer.begin(selection, "panel"); activation.ready(context);
    if (projectionFails) vi.spyOn(f.controller, "updateThread").mockImplementationOnce(() => { throw new Error("projection failed"); });
    receipt = f.adapter.retainRecovered(question, context, { ...capture.requestTemplate, type: "start_turn", content: question.text },
      { signal: new AbortController().signal, isCurrent: activation.current });
  });
  expect(receipt.accepted).toBe(true);
  if (!receipt.accepted) throw new Error("Missing receipt");
  expect(receipt.submissionId).not.toBe(capture.id);
  expect(f.adapter.retainRecovered(question, context, { type: "start_turn", content: question.text },
    { signal: new AbortController().signal, isCurrent: () => true }).accepted).toBe(false);
  expect(f.coordinator.getSnapshot().retainedInput?.payload).toMatchObject({ tools: ["reason"],
    notebook_references: [{ notebook_id: "notes", record_ids: ["one"] }], config: { custom: "kept" },
    selection_tutor_context: { parent_session_id: "home", source_message_id: 2, unit_hash: selection.unitHash } });
  await waitFor(() => expect(f.starts).toHaveLength(1));
  expect(f.starts[0].client_submission_id).toBe(receipt.submissionId);
  f.adapter.dispose();
});

it("explicit recovery refuses a prepared thread whose source differs from the captured question", () => {
  const f = fixture(false, undefined, "interactive");
  const intents = createInteractiveVoiceIntents({ coordinator: f.coordinator, currentScope: () => scope });
  const capture = intents.begin({ selection, language: "en" })!;
  const activation = f.adapter.observer.begin(selection, "panel"); activation.ready(context);
  expect(f.adapter.retainRecovered({ capture, text: "question", status: "superseded" },
    { ...context, tutorSelection: { ...selection, sourceMessageId: 999 } }, { type: "start_turn", content: "question" },
    { signal: new AbortController().signal, isCurrent: activation.current }).accepted).toBe(false);
  expect(f.coordinator.getSnapshot().retainedInput).toBeNull();
  f.adapter.dispose();
});
it("repeated speech retires an admitted I2 question with one immutable retirement identity", async () => {
  const f = fixture(false, undefined, "interactive"), retirements = new Map<string, string>();
  f.settle.mockImplementation(async request => {
    const previous = retirements.get(request.submissionId);
    if (previous && previous !== request.retirementId) throw new Error("retirement conflict");
    retirements.set(request.submissionId, request.retirementId);
    return { disposition: "settled", session_id: "child", turn_id: "turn-a" };
  });
  const intents = createInteractiveVoiceIntents({ coordinator: f.coordinator, currentScope: () => scope });
  const send = (text: string) => {
    const capture = intents.begin({ selection, language: "en" })!;
    const question = intents.recognize(capture, text)!;
    return f.adapter.retainCaptured(question, context, { type: "start_turn", content: text },
      { signal: new AbortController().signal, isCurrent: () => intents.isCurrent(capture) });
  };
  act(() => { expect(send("A").accepted).toBe(true); });
  await waitFor(() => expect(f.starts).toHaveLength(1));
  await act(async () => f.old.resolve({ sessionId: "child", turnId: "turn-a" }));
  const first = f.coordinator.getSnapshot().retainedInput!.submissionId;
  act(() => f.controller.updateThread("passage", previous => ({ ...previous, sessionId: "child", activeTurnId: "turn-a", isStreaming: true,
    messages: [{ role: "user", content: "A", turnId: "turn-a", submissionId: first }] })));
  act(() => { expect(send("B").accepted).toBe(true); });
  await waitFor(() => expect(f.starts).toHaveLength(2));
  expect(new Set(f.settle.mock.calls.filter(([request]) => request.submissionId === first).map(([request]) => request.retirementId)).size).toBe(1);
  expect(f.coordinator.getSnapshot().retainedInput?.payload.content).toBe("B");
  f.adapter.dispose();
});

it("verifies a stored child answer through its canonical trace link without a metadata turn stamp", async () => {
  const f = fixture();
  const childContext = { ...context, followupSessionId: "child" };
  act(() => {
    f.adapter.observer.begin(selection).ready(childContext);
    f.adapter.observer.displayed(childContext, {
      id: 4, role: "assistant", content: "Answer C.", turnId: "turn-c", turnStatus: "completed",
    });
  });
  await waitFor(() => expect(f.registered).toHaveBeenCalledTimes(1));
  expect(f.registered.mock.calls[0][1]).toMatchObject({ answer_message_id: 4, answer_turn_id: "turn-c" });
  expect(f.starts).toHaveLength(0);
  f.adapter.dispose();
});

it.each([
  ["missing", {}],
  ["wrong canonical", { trace: { turn_id: "turn-other", total: 0, last_seq: 0, truncated: false } }],
  ["conflicting", { metadata: { turn_id: "turn-c" }, trace: { turn_id: "turn-other", total: 0, last_seq: 0, truncated: false } }],
] as const)("refuses narration with a %s stored child turn link", async (_name, identity) => {
  const f = fixture(false, identity);
  const childContext = { ...context, followupSessionId: "child" };
  act(() => {
    f.adapter.observer.begin(selection).ready(childContext);
    f.adapter.observer.displayed(childContext, {
      id: 4, role: "assistant", content: "Answer C.", turnId: "turn-c", turnStatus: "completed",
    });
  });
  await waitFor(() => expect(f.controller.getThread("passage").error).toContain("source could not be verified"));
  expect(f.registered).not.toHaveBeenCalled();
  expect(f.narrationTargets.every(target => target.kind === "home_unit")).toBe(true);
  f.adapter.dispose();
});

it("floating promotion preserves the exact answer, narration and playing attempt without another generation or Home return", async () => {
  const f = fixture(true);
  const childContext = { ...context, followupSessionId: "child" };
  let activation!: ReturnType<typeof f.adapter.observer.begin>;
  const answer = { id: 4, role: "assistant" as const, content: "Answer C.", turnId: "turn-c", turnStatus: "completed" };
  act(() => {
    f.controller.updateThread("passage", previous => ({ ...previous, sessionId: "child", messages: [{ role: "user", content: "C" }, answer] }));
    activation = f.adapter.observer.begin(selection, "floating");
    activation.ready(childContext);
    f.adapter.observer.displayed(childContext, answer);
  });
  await waitFor(() => expect(f.coordinator.getSnapshot().phase).toBe("playing"));
  expect(f.coordinator.getSnapshot().view).toBe("floating");
  const before = f.coordinator.getSnapshot(), stops = f.stopPlayback.mock.calls.length, plays = f.playbacks.length;
  act(() => { expect(activation.handoff("panel")).toBe(true); });
  const after = f.coordinator.getSnapshot();
  expect(after.view).toBe("panel");
  for (const key of ["current", "target", "narration", "batch", "progress", "checkpointRevision"] as const) expect(after[key]).toBe(before[key]);
  expect(f.stopPlayback).toHaveBeenCalledTimes(stops);
  expect(f.playbacks).toHaveLength(plays);
  expect(f.starts).toHaveLength(0);
  act(() => { activation.dismiss(); f.adapter.observer.displayed(childContext, answer); });
  expect(f.coordinator.getSnapshot().current).toBe(after.current);
  expect(f.narrationTargets.filter(target => target.kind === "exploration_answer")).toHaveLength(1);
  let returned!: ReturnType<typeof f.adapter.observer.begin>;
  act(() => {
    returned = f.adapter.observer.begin(selection, "floating", "C");
    returned.ready(childContext);
    expect(f.coordinator.getSnapshot().current).toBe(after.current);
    expect(f.coordinator.getSnapshot().narration).toBe(after.narration);
    activation.dismiss();
    expect(f.coordinator.getSnapshot().view).toBe("floating");
  });
  act(() => {
    f.coordinator.dispatch({ type: "STOP" });
    const epoch = f.coordinator.getSnapshot().epoch;
    returned.dismiss();
    expect(f.coordinator.getSnapshot().epoch).toBe(epoch);
    expect(returned.handoff("panel")).toBe(false);
    const reopened = f.adapter.observer.begin(selection, "floating", "C");
    reopened.ready(childContext);
    expect(reopened.handoff("panel")).toBe(true);
  });
  f.changeScope();
  expect(activation.handoff("floating")).toBe(false);
  f.adapter.dispose();
});

it("an ordinary floating activation cannot dismiss or promote over a later Quiet experience", () => {
  const f = fixture();
  act(() => { f.coordinator.dispatch({ type: "EXIT_MODE" }); });
  const ordinary = f.adapter.observer.begin(selection, "floating");
  ordinary.ready(context);
  act(() => {
    f.coordinator.dispatch({ type: "START_AUDIO", experience: { v: 1, id: "new-experience", scope: retentionScopeKey(scope), rootSessionId: "home", mode: "quiet" } });
    f.coordinator.dispatch({ type: "SELECT_TARGET", target: homeTarget, intentId: "new-home", view: "home" });
  });
  const owner = f.coordinator.getSnapshot().current;
  act(() => { ordinary.dismiss(); expect(ordinary.handoff("panel")).toBe(false); });
  expect(ordinary.current()).toBe(false);
  expect(f.coordinator.getSnapshot().current).toBe(owner);
  f.adapter.dispose();
});

it("stops Home synchronously, drains unknown A, retains B/C, narrates displayed C, and returns within the batch", async () => {
  const f = fixture();
  const stops = f.stopPlayback.mock.calls.length;
  act(() => { f.adapter.observer.begin(selection).ready(context); });
  expect(f.stopPlayback.mock.calls.length).toBeGreaterThan(stops);
  const request = (content: string): StartTurnMessage => ({ type: "start_turn", content, attachments: [{ type: "image", base64: content }],
    selection_tutor_context: { parent_session_id: "home", selected_text: source, source_message_id: 2 }, history_references: [content] });
  act(() => { expect(f.adapter.retain("passage", request("A"))).toBe(true); });
  await waitFor(() => expect(f.starts).toHaveLength(1));
  act(() => {
    expect(f.adapter.retain("passage", request("B"))).toBe(true);
    expect(f.adapter.retain("passage", request("C"))).toBe(true);
  });
  await waitFor(() => expect(f.settle).toHaveBeenCalled());
  expect(f.starts).toHaveLength(1);
  await act(async () => { f.settlement.resolve({ disposition: "settled", session_id: "child", turn_id: "turn-a" }); });
  await waitFor(() => expect(f.starts).toHaveLength(2));
  expect(f.starts[1]).toMatchObject({ content: "C", attachments: [{ base64: "C" }], history_references: ["C"],
    session_id: "child", learning_mode: "quiet", explanation_intent: { experience_id: "experience" } });
  expect(f.controller.getThread("passage").messages.map(message => message.content)).toEqual(["A", "B", "C"]);
  await act(async () => { f.old.resolve({ sessionId: "child", turnId: "turn-a" }); });
  expect(f.coordinator.getSnapshot().admittedTurn?.turnId).toBe("turn-c");
  act(() => { f.controller.updateThread("passage", previous => ({ ...previous, sessionId: "child" }));
    f.adapter.observer.displayed(context, { id: 4, role: "assistant", content: "Answer C.", turnId: "turn-c", turnStatus: "completed",
      submissionId: f.starts[1].client_submission_id! }); });
  await waitFor(() => expect(f.registered).toHaveBeenCalledTimes(1));
  expect(f.registered.mock.calls[0][1]).toMatchObject({ target_kind: "exploration_answer", source_session_id: "home",
    source_message_id: 2, answer_message_id: 4, answer_turn_id: "turn-c", delivery_role: "clarification" });
  await waitFor(() => expect(f.narrationTargets.at(-1)?.kind).toBe("exploration_answer"));
  act(() => { f.adapter.observer.navigate(null); });
  expect(f.coordinator.getSnapshot()).toMatchObject({ view: "home", target: { kind: "home_unit" }, batch: { messageId: "2" } });
  expect(f.coordinator.getSnapshot().pending).not.toBe("REQUEST_BATCH");
  f.adapter.dispose();
});

it("late answer hydration cannot register or narrate after another target or authenticated scope takes control", async () => {
  const f = fixture();
  const late = deferred<SessionDetail>();
  f.read.mockImplementationOnce(() => late.promise);
  const restoredContext = { ...context, followupSessionId: "child" };
  act(() => { f.adapter.observer.begin(selection).ready(restoredContext);
    f.adapter.observer.displayed(restoredContext, { id: 4, role: "assistant", content: "Answer C.", turnId: "turn-c", turnStatus: "completed" }); });
  expect(f.read).toHaveBeenCalledTimes(1);
  act(() => { f.adapter.observer.begin({ ...selection, sourceMessageId: 8 }).ready({ ...context, questionKey: "other" }); });
  f.changeScope();
  await act(async () => { late.resolve({ messages: [] } as unknown as SessionDetail); });
  expect(f.registered).not.toHaveBeenCalled();
  expect(f.narrationTargets.every(target => target.kind === "home_unit")).toBe(true);
  expect(f.adapter.retain("other", { type: "start_turn", content: "no" })).toBe(false);
  f.adapter.dispose();
});

it("mode exit initiates child settlement and an unconfirmed drain blocks the next admission boundary", async () => {
  const f = fixture();
  act(() => { f.adapter.observer.begin(selection).ready(context);
    f.adapter.retain("passage", { type: "start_turn", content: "A" }); });
  await waitFor(() => expect(f.starts).toHaveLength(1));
  await act(async () => { f.old.resolve({ sessionId: "child", turnId: "turn-a" }); });
  f.settle.mockRejectedValueOnce(new Error("offline"));
  act(() => { f.coordinator.dispatch({ type: "EXIT_MODE" }); });
  expect(await f.adapter.retireQuestions()).toBe(false);
  expect(f.settle).toHaveBeenCalled();
  expect(f.starts).toHaveLength(1);
  f.settle.mockResolvedValue({ disposition: "settled", session_id: "child", turn_id: "turn-a" });
  expect(await f.adapter.retireQuestions()).toBe(true);
  f.adapter.dispose();
});

it("an observed persisted expansion is fenced before a new Quiet question starts", async () => {
  const f = fixture();
  f.controller.updateThread("passage", previous => ({ ...previous, sessionId: "child", activeTurnId: "turn-a", isStreaming: true,
    messages: [{ role: "user", content: "Existing A", turnId: "turn-a", submissionId: "existing-a" }] }));
  vi.mocked(f.controller.startRetainedMessage).mockImplementation(async (_key, request) => {
    f.starts.push(request); return { sessionId: "child", turnId: "turn-c" };
  });
  act(() => { f.adapter.observer.begin(selection).ready({ ...context, followupSessionId: "child" });
    f.adapter.retain("passage", { type: "start_turn", session_id: "child", content: "C" }); });
  await waitFor(() => expect(f.settle).toHaveBeenCalledWith(expect.objectContaining({ submissionId: "existing-a", sessionId: "child" }), expect.anything()));
  expect(f.starts).toHaveLength(0);
  await act(async () => { f.settlement.resolve({ disposition: "settled", session_id: "child", turn_id: "turn-a" }); });
  await waitFor(() => expect(f.starts).toHaveLength(1));
  expect(f.starts[0].content).toBe("C");
  expect(f.coordinator.getSnapshot().admittedTurn?.turnId).toBe("turn-c");
  f.adapter.dispose();
});

it("an older drain cannot retire a newer cap's pending answer adopted during its await", async () => {
  const f = fixture();
  const pending = (turnId: string, submissionId: string): FollowupThreadState => ({ ...createEmptyThreadState(), sessionId: "child",
    activeTurnId: turnId, isStreaming: true, messages: [{ role: "user", content: submissionId, turnId, submissionId }] });
  f.controller.updateThread("passage", () => pending("turn-a", "existing-a"));
  act(() => { f.adapter.observer.begin(selection).ready(context); });
  f.controller.updateThread("other", () => pending("turn-b", "existing-b"));
  act(() => { f.adapter.observer.begin({ ...selection, sourceMessageId: 8 }).ready({ ...context, questionKey: "other" }); });
  await waitFor(() => expect(f.settle).toHaveBeenCalled());
  await act(async () => { f.settlement.resolve({ disposition: "settled", session_id: "child", turn_id: "turn-a" }); });
  expect(f.settle.mock.calls.map(call => call[0].submissionId)).toEqual(["existing-a"]);
  expect(f.coordinator.getSnapshot().phase).toBe("preparing");
  f.adapter.dispose();
});
