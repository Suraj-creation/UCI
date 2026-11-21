import { act, renderHook } from "@testing-library/react";
import { webcrypto, createHash } from "node:crypto";
import { describe, expect, it, vi } from "vitest";
import { useQuietFoundation } from "@/hooks/useQuietFoundation";
import * as narrationAudio from "@/lib/narration-audio";
import { ExplanationNarrationClient } from "@/features/chat/transport/ExplanationNarrationClient";
import { createExplanationCoordinator } from "@/features/chat/model/explanation";
vi.stubGlobal("crypto", webcrypto);
const capabilities = { generation: true, explainer: true, quiet: true, explanation_narration: true, strict_narration: true,
  atomic_retirement: true, guarded_admission: true, checkpoint_cas: true };
describe("Quiet root lesson activation", () => {
  it("cannot complete a first mode start after the Home owner unmounts during fresh policy", async () => {
    const coordinator = createExplanationCoordinator();
    let resolve!: (value: typeof capabilities) => void;
    const policy = vi.fn(() => new Promise<typeof capabilities>(yes => { resolve = yes; }));
    const view = renderHook(() => useQuietFoundation({ coordinator, sessionId: null, workspaceId: "",
      currentScope: () => ({ principal: "user", workspaceId: "" }), fetchPolicy: policy }));
    let starting!: Promise<unknown>;
    await act(async () => { starting = view.result.current.prepareStart(); });
    expect(policy).toHaveBeenCalledOnce();
    view.unmount(); resolve(capabilities);
    expect(await starting).toBeNull();
    expect(coordinator.getSnapshot().experience).toBeNull();
  });
  it("restores an Interactive checkpoint without arming input or authorizing playback", () => {
    const coordinator = createExplanationCoordinator();
    const policy = vi.fn(async () => ({ ...capabilities, interactive: true }));
    const view = renderHook(() => useQuietFoundation({ coordinator, sessionId: "home", workspaceId: "", mode: "interactive", available: true,
      checkpoint: { v: 1, revision: 1, mode: "interactive", experience_id: "restored", batch: null, return_unit: null, units: [] },
      currentScope: () => ({ principal: "user", workspaceId: "" }), fetchPolicy: policy }));
    expect(coordinator.getSnapshot()).toMatchObject({ experience: { mode: "interactive", id: "restored" }, runAuthorized: false, phase: "paused" });
    expect(policy).not.toHaveBeenCalled();
    view.unmount();
  });
  it("the shared foundation starts a qualified Interactive prototype with the original Home source", async () => {
    const coordinator = createExplanationCoordinator();
    const view = renderHook(() => useQuietFoundation({ coordinator, sessionId: "home", workspaceId: "", mode: "interactive",
      currentScope: () => ({ principal: "user", workspaceId: "" }), fetchPolicy: async () => ({ ...capabilities, interactive: true }) }));
    let intent!: Awaited<ReturnType<typeof view.result.current.prepareStart>>;
    await act(async () => { intent = await view.result.current.prepareStart(); });
    const content = "Original B";
    await act(async () => { await view.result.current.onDisplayed({ messageId: 2, questionMessageId: 1,
      questionIntent: intent!, rawContent: content, units: [{ id: "B", kind: "paragraph", start: 0, end: 10 }], turnId: "lesson", completed: true }); });
    expect(coordinator.getSnapshot().experience?.mode).toBe("interactive");
    expect(view.result.current.captureVoiceSource()?.selection).toMatchObject({ selectedText: "Original B", parentSessionId: "home", sourceMessageId: 2 });
    view.unmount();
  });
  it("a newer cap cancels the first Quiet start while its policy request is still pending", async () => {
    const coordinator = createExplanationCoordinator();
    let resolve!: (value: typeof capabilities) => void;
    const view = renderHook(() => useQuietFoundation({ coordinator, sessionId: "home", workspaceId: "",
      currentScope: () => ({ principal: "user", workspaceId: "" }), fetchPolicy: () => new Promise(yes => { resolve = yes; }) }));
    let starting!: Promise<unknown>;
    act(() => { starting = view.result.current.prepareStart(); });
    act(() => { view.result.current.cancelPendingTarget(); });
    await act(async () => { resolve(capabilities); expect(await starting).toBeNull(); });
    expect(coordinator.getSnapshot().experience).toBeNull();
    view.unmount();
  });
  it("fails closed without capabilities and retains the ordinary host without work", async () => {
    const coordinator = createExplanationCoordinator();
    const { result, unmount } = renderHook(() => useQuietFoundation({ coordinator, sessionId: null, workspaceId: "",
      currentScope: () => ({ principal: "user", workspaceId: "" }), fetchPolicy: async () => ({}) }));
    let intent: unknown;
    await act(async () => { intent = await result.current.prepareStart(); });
    expect(intent).toBeNull(); expect(coordinator.getSnapshot().experience).toBeNull();
    unmount();
  });
  it("binds explicit mode only after the matching persisted displayed result", async () => {
    const coordinator = createExplanationCoordinator();
    const { result, unmount } = renderHook(() => useQuietFoundation({ coordinator, sessionId: "home", workspaceId: "",
      currentScope: () => ({ principal: "user", workspaceId: "" }), fetchPolicy: async () => capabilities }));
    let intent!: Awaited<ReturnType<typeof result.current.prepareStart>>;
    let current!: () => boolean;
    await act(async () => { const starting = result.current.prepareStart(); current = result.current.captureInputFence(); intent = await starting; });
    expect(current()).toBe(true);
    expect(intent?.experience_id).toBeTruthy();
    expect(coordinator.getSnapshot().experience).toBeNull();
    await act(async () => { await result.current.onDisplayed({ messageId: 2, questionMessageId: 1, questionIntent: intent!,
      rawContent: "The concept.", units: [{ id: "0-abc", start: 0, end: 12, kind: "paragraph" }], turnId: "lesson-turn", completed: false }); });
    expect(coordinator.getSnapshot().experience).toBeNull();
    await act(async () => { await result.current.onDisplayed({ messageId: 2, questionMessageId: 1, questionIntent: intent!,
      rawContent: "The concept.", units: [{ id: "0-abc", start: 0, end: 12, kind: "paragraph" }], turnId: "lesson-turn", completed: true }); });
    expect(coordinator.getSnapshot().experience?.rootSessionId).toBe("home");
    expect(coordinator.getSnapshot().phase).toBe("preparing");
    act(() => result.current.exit());
    expect(coordinator.getSnapshot().modeExited).toBe(true);
    unmount();
  });
});

it("keeps the existing ledger and refuses a new Quiet start when retirement is unconfirmed", async () => {
  const coordinator = createExplanationCoordinator();
  const view = renderHook(() => useQuietFoundation({ coordinator, sessionId: "home", workspaceId: "",
    currentScope: () => ({ principal: "user", workspaceId: "" }), fetchPolicy: async () => capabilities }));
  let first: unknown;
  await act(async () => { first = await view.result.current.prepareStart(); });
  expect(first).toBeTruthy();
  const retirement = vi.spyOn(ExplanationNarrationClient.prototype, "retire").mockResolvedValue(false);
  let second: unknown;
  await act(async () => { second = await view.result.current.prepareStart(); });
  expect(second).toBeNull(); expect(retirement).toHaveBeenCalled();
  expect(coordinator.getSnapshot().experience).toBeNull();
  view.unmount();
});
it("restores an explicit default-mode checkpoint revision without activating media", async () => {
  const coordinator = createExplanationCoordinator();
  const view = renderHook(() => useQuietFoundation({ coordinator, sessionId: "home", workspaceId: "", available: true,
    checkpoint: { v: 1, revision: 5, mode: "default", experience_id: "saved", batch: null, return_unit: null, units: [] },
    currentScope: () => ({ principal: "user", workspaceId: "" }), fetchPolicy: async () => capabilities }));
  expect(coordinator.getSnapshot().checkpointRevision).toBe(5);
  expect(coordinator.getSnapshot().modeExited).toBe(true);
  expect(coordinator.getSnapshot().runAuthorized).toBe(false);
  view.unmount();
});
it("historical batch callbacks cannot supersede the exact explicit Continue batch", async () => {
  const coordinator = createExplanationCoordinator();
  const continueBatch = vi.fn();
  const view = renderHook(() => useQuietFoundation({ coordinator, sessionId: "home", workspaceId: "", continueBatch,
    currentScope: () => ({ principal: "user", workspaceId: "" }), fetchPolicy: async () => capabilities }));
  let intent!: NonNullable<Awaited<ReturnType<typeof view.result.current.prepareStart>>>;
  await act(async () => { intent = (await view.result.current.prepareStart())!; });
  const batch = { messageId: 2, questionMessageId: 1, questionIntent: intent, rawContent: "First.",
    units: [{ id: "first", start: 0, end: 6, kind: "paragraph" as const }], turnId: "turn-a", completed: true };
  await act(async () => { await view.result.current.onDisplayed(batch); });
  const preparing = coordinator.getSnapshot();
  await act(async () => { await view.result.current.ports.execute({ type: "PREPARE_TARGET", target: preparing.target!, token: preparing.current! }, {
    signal: new AbortController().signal, emit: completion => coordinator.dispatch({ ...completion, token: preparing.current! }),
  }); });
  act(() => { coordinator.dispatch({ type: "CONTINUE_REQUESTED", batchRevision: coordinator.getSnapshot().batch!.contentRevision, intentId: "continue-b" }); });
  const continued = coordinator.getSnapshot();
  await act(async () => { await view.result.current.onDisplayed({ ...batch, messageId: 4, questionMessageId: 3,
    questionIntent: { experience_id: intent.experience_id, intent_id: "continue-b", epoch: continued.epoch },
    rawContent: "Next batch.", units: [{ id: "second", start: 0, end: 11, kind: "paragraph" }], turnId: "turn-b" }); });
  const current = coordinator.getSnapshot();
  expect(current.target?.source.messageId).toBe("4");
  await act(async () => { await view.result.current.onDisplayed(batch); });
  expect(coordinator.getSnapshot()).toBe(current);
  view.unmount();
});

it("fences reverse Home input retirement completions by the latest activation", async () => {
  const coordinator = createExplanationCoordinator();
  const view = renderHook(() => useQuietFoundation({ coordinator, sessionId: "home", workspaceId: "",
    currentScope: () => ({ principal: "user", workspaceId: "" }), fetchPolicy: async () => capabilities }));
  await act(async () => { await view.result.current.prepareStart(); });
  const resolutions: Array<(value: boolean) => void> = [];
  vi.spyOn(ExplanationNarrationClient.prototype, "retire").mockImplementation(() => new Promise(resolve => resolutions.push(resolve)));
  let first!: Promise<boolean>, second!: Promise<boolean>;
  let firstCurrent!: () => boolean, secondCurrent!: () => boolean;
  act(() => { first = view.result.current.beforeInput(); firstCurrent = view.result.current.captureInputFence();
    second = view.result.current.beforeInput(); secondCurrent = view.result.current.captureInputFence(); });
  let firstAccepted: boolean | undefined, secondAccepted: boolean | undefined;
  await act(async () => { resolutions[1](true); secondAccepted = await second; });
  await act(async () => { resolutions[0](true); firstAccepted = await first; });
  expect(secondAccepted).toBe(true); expect(firstAccepted).toBe(false);
  expect(firstCurrent()).toBe(false); expect(secondCurrent()).toBe(true);
  view.unmount();
});
it.each(["unconfirmed", "superseded", "admission_refused"])("does not advance after %s Continue", async scenario => {
  const coordinator = createExplanationCoordinator(); const continueBatch = vi.fn(() => scenario === "admission_refused" ? false : undefined);
  const view = renderHook(() => useQuietFoundation({ coordinator, sessionId: "home", workspaceId: "", continueBatch,
    currentScope: () => ({ principal: "user", workspaceId: "" }), fetchPolicy: async () => capabilities }));
  let intent!: NonNullable<Awaited<ReturnType<typeof view.result.current.prepareStart>>>;
  await act(async () => { intent = (await view.result.current.prepareStart())!;
    await view.result.current.onDisplayed({ messageId: 2, questionMessageId: 1, questionIntent: intent,
      rawContent: "First.", units: [{ id: "first", start: 0, end: 6, kind: "paragraph" }], turnId: "lesson", completed: true }); });
  const prepared = coordinator.getSnapshot();
  await act(async () => { await view.result.current.ports.execute({ type: "PREPARE_TARGET", target: prepared.target!, token: prepared.current! }, {
    signal: new AbortController().signal, emit: completion => coordinator.dispatch({ ...completion, token: prepared.current! }),
  }); });
  act(() => { coordinator.dispatch({ type: "CONTINUE_REQUESTED", batchRevision: coordinator.getSnapshot().batch!.contentRevision, intentId: "continue" }); });
  const current = coordinator.getSnapshot();
  let resolve!: (value: boolean) => void;
  vi.spyOn(ExplanationNarrationClient.prototype, "retire").mockImplementation(() => new Promise(yes => { resolve = yes; }));
  let running!: Promise<void> | void;
  act(() => { running = view.result.current.ports.execute({ type: "REQUEST_BATCH", batch: current.batch!, token: current.current! }, {
    signal: new AbortController().signal, emit: completion => coordinator.dispatch({ ...completion, token: current.current! }),
  }); });
  if (scenario === "superseded") act(() => { coordinator.dispatch({ type: "PAUSE" }); });
  await act(async () => { resolve(scenario !== "unconfirmed"); await running; });
  expect(continueBatch).toHaveBeenCalledTimes(scenario === "admission_refused" ? 1 : 0);
  expect(coordinator.getSnapshot().runAuthorized).toBe(false);
  view.unmount();
});

it("does not install a batch whose digest completes after explicit pause", async () => {
  const coordinator = createExplanationCoordinator();
  const view = renderHook(() => useQuietFoundation({ coordinator, sessionId: "home", workspaceId: "",
    currentScope: () => ({ principal: "user", workspaceId: "" }), fetchPolicy: async () => capabilities }));
  let intent!: NonNullable<Awaited<ReturnType<typeof view.result.current.prepareStart>>>;
  await act(async () => { intent = (await view.result.current.prepareStart())!;
    await view.result.current.onDisplayed({ messageId: 2, questionMessageId: 1, questionIntent: intent,
      rawContent: "First.", units: [{ id: "first", start: 0, end: 6, kind: "paragraph" }], turnId: "lesson", completed: true }); });
  const prepared = coordinator.getSnapshot();
  await act(async () => { await view.result.current.ports.execute({ type: "PREPARE_TARGET", target: prepared.target!, token: prepared.current! }, {
    signal: new AbortController().signal, emit: completion => coordinator.dispatch({ ...completion, token: prepared.current! }),
  }); });
  act(() => { coordinator.dispatch({ type: "CONTINUE_REQUESTED", batchRevision: coordinator.getSnapshot().batch!.contentRevision, intentId: "continue" }); });
  let resolve!: (value: string) => void;
  vi.spyOn(narrationAudio, "sha256").mockImplementationOnce(() => new Promise(yes => { resolve = yes; }));
  let displaying!: Promise<void>;
  act(() => { displaying = view.result.current.onDisplayed({ messageId: 4, questionMessageId: 3,
    questionIntent: { experience_id: intent.experience_id, intent_id: "continue", epoch: coordinator.getSnapshot().epoch },
    rawContent: "Second.", units: [{ id: "second", start: 0, end: 7, kind: "paragraph" }], turnId: "next", completed: true });
    coordinator.dispatch({ type: "PAUSE" }); });
  await act(async () => { resolve(createHash("sha256").update("Second.").digest("hex")); await displaying; });
  expect(coordinator.getSnapshot().phase).toBe("paused");
  expect(coordinator.getSnapshot().target?.source.messageId).toBe("2");
  view.unmount();
});
