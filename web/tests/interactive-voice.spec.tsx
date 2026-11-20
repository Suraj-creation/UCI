import { act, renderHook } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { useInteractiveVoiceInput } from "@/hooks/useInteractiveVoiceInput";
import { createExplanationCoordinator } from "@/features/chat/model/explanation";
import { retentionScopeKey } from "@/features/chat/model/retained-input";
import type { InteractiveCaptureOptions, InteractiveVoiceCapture } from "@/lib/interactive-voice-capture";
import type { RecognizedVoiceQuestion, VoiceQuestionRetention } from "@/features/chat/model/interactive-voice";

afterEach(() => vi.useRealTimers());
function deferred<T>() { let resolve!: (value: T) => void; let reject!: (reason: Error) => void;
  return { promise: new Promise<T>((yes, no) => { resolve = yes; reject = no; }), resolve, reject }; }
function fixture() {
  const scope = { principal: "user:voice", workspaceId: "workspace" };
  let currentScope = scope;
  const target = { kind: "home_unit" as const, key: "home:2:B", revision: "revision",
    source: { sessionId: "home", messageId: "2", unitId: "B", revision: "revision" } };
  const selection = { selectedText: "Original B", parentSessionId: "home", sourceMessageId: 2,
    sourceMessageText: "Original B", sourceMessageRole: "assistant" as const, unitContract: "lu1", unitId: "B", unitHash: "revision" };
  const coordinator = createExplanationCoordinator({ enabled: true });
  coordinator.dispatch({ type: "START_AUDIO", experience: { v: 1, id: "experience", scope: retentionScopeKey(scope), rootSessionId: "home", mode: "interactive" } });
  coordinator.dispatch({ type: "SELECT_TARGET", target, intentId: "teaching", view: "home" });
  let events!: InteractiveCaptureOptions;
  const stop = vi.fn(), releasePolicy = vi.fn();
  const resource: InteractiveVoiceCapture = { stop, settings: { sampleRate: 16000, echoCancellation: true, noiseSuppression: true, autoGainControl: true } };
  const capture = vi.fn(async (options: InteractiveCaptureOptions) => { events = options; return resource; });
  const transcribe = vi.fn(async (_clip: Blob, _signal: AbortSignal) => "Why B?");
  const retain = vi.fn(async (_question: RecognizedVoiceQuestion, _guard: { signal: AbortSignal; isCurrent(): boolean }): Promise<VoiceQuestionRetention> =>
    ({ accepted: true, submissionId: "final-question", isCurrent: () => true }));
  const policy = { authorize: vi.fn(async () => true), registerCapture: vi.fn((_revoke: () => void) => releasePolicy) };
  const view = renderHook(({ enabled }: { enabled: boolean }) => useInteractiveVoiceInput({ enabled, coordinator,
    currentScope: () => currentScope, source: () => ({ selection, language: "en" }), policy, capture, transcribe, retain }), { initialProps: { enabled: true } });
  return { view, coordinator, capture, transcribe, retain, policy, stop, releasePolicy, resource, scope, target,
    events: () => events, changeScope: () => { currentScope = { ...scope, principal: "user:other" }; } };
}
it("mount is silent; explicit start and onset stop teaching before transcription completes", async () => {
  const f = fixture(), stt = deferred<string>(); f.transcribe.mockReturnValueOnce(stt.promise);
  expect(f.capture).not.toHaveBeenCalled();
  await act(async () => { await f.view.result.current.start(); });
  expect(f.view.result.current.state).toBe("listening");
  act(() => { expect(f.events().onOnset()).toBe(true); });
  expect(f.coordinator.getSnapshot()).toMatchObject({ phase: "capturing", current: null, retainedInput: null });
  await act(async () => { f.events().onClip(new Blob(["question"])); });
  expect(f.view.result.current.state).toBe("transcribing");
  expect(f.retain).not.toHaveBeenCalled();
  await act(async () => { stt.resolve("Why original B?"); });
  expect(f.retain.mock.calls[0][0]).toMatchObject({ text: "Why original B?", capture: { selection: { selectedText: "Original B" } } });
  expect(f.view.result.current.questions[0].status).toBe("retained");
  f.view.unmount(); expect(f.stop).toHaveBeenCalledOnce();
});
it("a delayed transcript cannot outrank a newer typed input and stays editable", async () => {
  const f = fixture(), stt = deferred<string>(); f.transcribe.mockReturnValueOnce(stt.promise);
  await act(async () => { await f.view.result.current.start(); f.events().onOnset(); f.events().onClip(new Blob(["old"])); });
  act(() => f.coordinator.dispatch({ type: "INPUT_RETAINED", intentId: "typed-new", input: {
    submissionId: "typed", localSequence: 1, scope: retentionScopeKey(f.scope), kind: "new_question", target: f.target, payload: { content: "New typed question" },
  } }));
  await act(async () => { stt.resolve("Older spoken question"); });
  expect(f.retain).not.toHaveBeenCalled();
  expect(f.coordinator.getSnapshot().retainedInput?.submissionId).toBe("typed");
  expect(f.view.result.current.questions[0]).toMatchObject({ text: "Older spoken question", status: "superseded" });
  act(() => f.view.result.current.editQuestion(f.view.result.current.questions[0].capture.id, "Edited old question"));
  expect(f.view.result.current.questions[0].text).toBe("Edited old question");
  f.view.unmount();
});
it("permission granted after Stop cannot rearm capture", async () => {
  const f = fixture(), pending = deferred<InteractiveVoiceCapture>(); f.capture.mockReturnValueOnce(pending.promise);
  let starting!: Promise<void>;
  await act(async () => { starting = f.view.result.current.start(); });
  act(() => f.view.result.current.stop());
  await act(async () => { pending.resolve(f.resource); await starting; });
  expect(f.stop).toHaveBeenCalledOnce();
  expect(f.view.result.current.state).toBe("off");
  expect(f.capture.mock.calls[0][0].signal.aborted).toBe(true);
  f.view.unmount();
});
it("backgrounding pending permission disarms even when the tab returns before permission resolves", async () => {
  const f = fixture(), pending = deferred<InteractiveVoiceCapture>(); f.capture.mockReturnValueOnce(pending.promise);
  const original = Object.getOwnPropertyDescriptor(document, "visibilityState");
  let starting!: Promise<void>;
  try {
    await act(async () => { starting = f.view.result.current.start(); });
    act(() => { Object.defineProperty(document, "visibilityState", { configurable: true, value: "hidden" }); document.dispatchEvent(new Event("visibilitychange")); });
    Object.defineProperty(document, "visibilityState", { configurable: true, value: "visible" });
    await act(async () => { pending.resolve(f.resource); await starting; });
    expect(f.stop).toHaveBeenCalledOnce();
    expect(f.view.result.current.microphoneActive).toBe(false);
    expect(f.view.result.current.state).toBe("off");
  } finally { f.view.unmount(); if (original) Object.defineProperty(document, "visibilityState", original); else Reflect.deleteProperty(document, "visibilityState"); }
});
it.each(["PAUSE", "STOP", "EXIT_MODE", "POLICY_UNAVAILABLE"] as const)("%s disarms capture and rejects late STT", async type => {
  const f = fixture(), stt = deferred<string>(); f.transcribe.mockReturnValueOnce(stt.promise);
  await act(async () => { await f.view.result.current.start(); f.events().onOnset(); f.events().onClip(new Blob(["old"])); });
  act(() => { f.coordinator.dispatch({ type }); });
  expect(f.stop).toHaveBeenCalledOnce();
  expect(f.events().signal.aborted).toBe(true);
  await act(async () => { stt.resolve("late"); });
  expect(f.retain).not.toHaveBeenCalled();
  expect(f.view.result.current.questions).toHaveLength(0);
  f.view.unmount();
});
it("new speech supersedes slow STT and a scope change cannot expose its transcript", async () => {
  const f = fixture(), old = deferred<string>(); f.transcribe.mockReturnValueOnce(old.promise);
  await act(async () => { await f.view.result.current.start(); f.events().onOnset(); f.events().onClip(new Blob(["old"])); });
  await act(async () => { f.events().onOnset(); f.events().onClip(new Blob(["new"])); });
  expect(f.retain).toHaveBeenCalledOnce();
  f.changeScope();
  await act(async () => { old.resolve("private old text"); });
  expect(f.retain).toHaveBeenCalledOnce();
  expect(f.view.result.current.questions.some(question => question.text === "private old text")).toBe(false);
  f.view.unmount();
});
it("disconnect ends capture, aborts STT and requires explicit restart", async () => {
  const f = fixture();
  await act(async () => { await f.view.result.current.start(); });
  act(() => f.events().onFailure("microphone_disconnected"));
  expect(f.view.result.current.state).toBe("failed");
  expect(f.view.result.current.error).toBe("microphone_disconnected");
  expect(f.stop).toHaveBeenCalledOnce();
  expect(f.retain).not.toHaveBeenCalled();
  f.view.unmount();
});
it("a refused route keeps editable recognized text and disarms for explicit recovery", async () => {
  const f = fixture(); f.retain.mockResolvedValueOnce({ accepted: false });
  await act(async () => { await f.view.result.current.start(); f.events().onOnset(); f.events().onClip(new Blob(["question"])); });
  expect(f.view.result.current.questions[0]).toMatchObject({ text: "Why B?", status: "current" });
  expect(f.view.result.current.microphoneActive).toBe(false);
  act(() => f.view.result.current.editQuestion(f.view.result.current.questions[0].capture.id, "Edited question"));
  expect(f.view.result.current.questions[0].text).toBe("Edited question");
  f.view.unmount();
});
it("a thrown handoff remains unconfirmed even if I2 already advanced the teaching epoch", async () => {
  const f = fixture();
  f.retain.mockImplementationOnce(async () => {
    f.coordinator.dispatch({ type: "SELECT_TARGET", target: f.target, intentId: "accepted-question", view: "panel" });
    throw new Error("Unknown local handoff");
  });
  await act(async () => { await f.view.result.current.start(); f.events().onOnset(); f.events().onClip(new Blob(["question"])); });
  expect(f.view.result.current.questions[0].status).toBe("unconfirmed");
  expect(f.view.result.current.error).toBeNull();
  f.view.unmount();
});
it.each(["refused", "throw"] as const)("an old %s route cannot disarm a newer spoken question", async outcome => {
  const f = fixture(), pending = deferred<VoiceQuestionRetention>(); f.retain.mockReturnValueOnce(pending.promise);
  await act(async () => { await f.view.result.current.start(); f.events().onOnset(); f.events().onClip(new Blob(["A"])); });
  act(() => { expect(f.events().onOnset()).toBe(true); });
  const newest = f.coordinator.getSnapshot();
  await act(async () => { if (outcome === "refused") pending.resolve({ accepted: false }); else pending.reject(new Error("old route failed")); });
  expect(f.view.result.current.microphoneActive).toBe(true);
  expect(f.view.result.current.state).toBe("capturing");
  expect(f.coordinator.getSnapshot()).toBe(newest);
  expect(f.stop).not.toHaveBeenCalled();
  f.view.unmount();
});
it("a route superseded by typing settles its waiting indicator without stopping listening", async () => {
  const f = fixture(), pending = deferred<VoiceQuestionRetention>(); f.retain.mockReturnValueOnce(pending.promise);
  await act(async () => { await f.view.result.current.start(); f.events().onOnset(); f.events().onClip(new Blob(["A"])); });
  act(() => f.coordinator.dispatch({ type: "INPUT_RETAINED", intentId: "typed-new", input: {
    submissionId: "typed", localSequence: 1, scope: retentionScopeKey(f.scope), kind: "new_question", target: f.target, payload: { content: "Newer typed question" },
  } }));
  await act(async () => pending.resolve({ accepted: false }));
  expect(f.view.result.current.state).toBe("listening");
  expect(f.view.result.current.questions[0].status).toBe("superseded");
  expect(f.view.result.current.microphoneActive).toBe(true);
  f.view.unmount();
});
it("a handoff pending at Stop remains locked when its late I2 receipt accepts responsibility", async () => {
  const f = fixture(), pending = deferred<VoiceQuestionRetention>(); f.retain.mockReturnValueOnce(pending.promise);
  await act(async () => { await f.view.result.current.start(); f.events().onOnset(); f.events().onClip(new Blob(["A"])); });
  expect(f.view.result.current.questions[0].status).toBe("routing");
  act(() => f.view.result.current.stop());
  await act(async () => pending.resolve({ accepted: true, submissionId: "final-A", isCurrent: () => false }));
  expect(f.view.result.current.questions[0].status).toBe("retained");
  expect(f.view.result.current.microphoneActive).toBe(false);
  expect(f.view.result.current.state).toBe("off");
  f.view.unmount();
});
it("a mode change to Quiet tears down an already armed microphone even if the experience ID is reused", async () => {
  const f = fixture();
  await act(async () => { await f.view.result.current.start(); });
  act(() => f.coordinator.dispatch({ type: "START_AUDIO", experience: { v: 1, id: "experience",
    scope: retentionScopeKey(f.scope), rootSessionId: "home", mode: "quiet" } }));
  expect(f.stop).toHaveBeenCalledOnce();
  expect(f.view.result.current.microphoneActive).toBe(false);
  f.view.unmount();
});
