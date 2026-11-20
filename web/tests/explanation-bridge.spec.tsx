import { SCRIPT_HASH, speechReceipt } from "./fixtures/explanation-proof";
import { StrictMode } from "react";
import { act, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ExplanationProvider, useExplanationSnapshot } from "@/context/ExplanationContext";
import { ExplanationBridge, type ExplanationPorts } from "@/features/chat/components/ExplanationBridge";
import { ExplanationFailure } from "@/lib/explanation-errors";
import {
  createExplanationCoordinator,
  type ExplanationCoordinator,
  type ExplanationCompletion,
  type ExplanationTarget,
  type RenderReceipt,
} from "@/features/chat/model/explanation";

const target = (revision: string): ExplanationTarget => ({
  kind: "home_unit", key: "concept", revision,
  source: { sessionId: "home", messageId: "message", unitId: "concept", revision },
});
function receipt(revision: string): RenderReceipt {
  return { outcome: "completed", displayed: true, persisted: true, target: target(revision),
    batch: { sessionId: "home", messageId: "message", turnId: "turn", contentRevision: "batch",
      unitContract: "lu1", displayedUnitIds: ["concept"] } };
}
function deferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (error: Error) => void;
  const promise = new Promise<T>((yes, no) => { resolve = yes; reject = no; });
  return { promise, resolve, reject };
}
function Snapshot() {
  const state = useExplanationSnapshot();
  return <output data-testid="snapshot">{state.target?.revision}:{state.phase}</output>;
}
function mount(coordinator: ExplanationCoordinator, ports?: ExplanationPorts, strict = false) {
  const tree = <ExplanationProvider coordinator={coordinator}>
    <ExplanationBridge ports={ports} /><Snapshot />
  </ExplanationProvider>;
  return render(strict ? <StrictMode>{tree}</StrictMode> : tree);
}
function start(coordinator: ExplanationCoordinator) {
  coordinator.dispatch({ type: "START_AUDIO", experience: {
    v: 1, id: "experience", scope: "workspace", rootSessionId: "home", mode: "quiet",
  } });
}
function select(coordinator: ExplanationCoordinator, revision: string) {
  coordinator.dispatch({ type: "SELECT_TARGET", target: target(revision), intentId: revision, view: "home" });
}

it("keeps a safe speech failure on the owning snapshot without completing the concept", async () => {
  const coordinator = createExplanationCoordinator({ enabled: true });
  const view = mount(coordinator, { execute(work, context) {
    if (work.type === "PREPARE_TARGET") context.emit({ type: "RENDER_READY", receipt: receipt("r1") });
    if (work.type === "REQUEST_NARRATION") throw new ExplanationFailure("tts_quota");
  } });
  await act(async () => { start(coordinator); select(coordinator, "r1"); });
  expect(coordinator.getSnapshot()).toMatchObject({ phase: "failed", error: "tts_quota", runAuthorized: false });
  expect(coordinator.getSnapshot().progress.concept?.state).not.toBe("completed");
  view.unmount();
});

describe("ExplanationBridge ownership", () => {
  it("is inert with the default-off coordinator, including StrictMode cleanup", () => {
    const coordinator = createExplanationCoordinator();
    const ports = { execute: vi.fn(), stopPlayback: vi.fn(), pausePlayback: vi.fn() };
    const view = mount(coordinator, ports, true);
    act(() => { start(coordinator); select(coordinator, "one"); });
    view.unmount();
    expect(ports.execute).not.toHaveBeenCalled();
    expect(ports.stopPlayback).not.toHaveBeenCalled();
    expect(ports.pausePlayback).not.toHaveBeenCalled();
  });

  it("stops synchronously, aborts the old job and ignores reversed completion", async () => {
    const first = deferred<RenderReceipt>();
    const second = deferred<RenderReceipt>();
    const signals: AbortSignal[] = [];
    const calls: string[] = [];
    const coordinator = createExplanationCoordinator({ enabled: true });
    const ports: ExplanationPorts = {
      stopPlayback: () => { calls.push(`stop:${coordinator.getSnapshot().target?.revision}`); },
      execute: async (effect, { signal, emit }) => {
        calls.push(`${effect.type}:${effect.token.targetRevision}`);
        if (effect.type !== "PREPARE_TARGET") return;
        signals.push(signal);
        const result = await (effect.target.revision === "one" ? first.promise : second.promise);
        emit({ type: "RENDER_READY", receipt: result });
      },
    };
    mount(coordinator, ports, true);
    act(() => { start(coordinator); select(coordinator, "one"); });
    calls.length = 0;
    act(() => { select(coordinator, "two"); });
    expect(signals[0].aborted).toBe(true);
    expect(calls).toEqual(["stop:two", "PREPARE_TARGET:two"]);
    await act(async () => { second.resolve(receipt("two")); });
    expect(screen.getByTestId("snapshot")).toHaveTextContent("two:narrating");
    const current = coordinator.getSnapshot();
    await act(async () => { first.resolve(receipt("one")); });
    expect(coordinator.getSnapshot()).toBe(current);
    expect(calls.filter(call => call.startsWith("REQUEST_NARRATION"))).toEqual(["REQUEST_NARRATION:two"]);
  });

  it("a stale rejection cannot clear the newer busy state or report an error", async () => {
    const first = deferred<void>();
    const coordinator = createExplanationCoordinator({ enabled: true });
    const ports: ExplanationPorts = {
      execute: async effect => { if (effect.token.targetRevision === "one") await first.promise; },
    };
    mount(coordinator, ports);
    act(() => { start(coordinator); select(coordinator, "one"); select(coordinator, "two"); });
    const current = coordinator.getSnapshot();
    await act(async () => { first.reject(new Error("late transport failure")); });
    expect(coordinator.getSnapshot()).toBe(current);
    expect(current.error).toBeNull();
    expect(current.phase).toBe("preparing");
  });

  it("unmount aborts work and prevents a late callback from reentering the coordinator", async () => {
    const pending = deferred<RenderReceipt>();
    let signal: AbortSignal | undefined;
    const coordinator = createExplanationCoordinator({ enabled: true });
    const ports: ExplanationPorts = {
      execute: async (effect, context) => {
        if (effect.type !== "PREPARE_TARGET") return;
        signal = context.signal;
        context.emit({ type: "RENDER_READY", receipt: await pending.promise });
      },
    };
    const view = mount(coordinator, ports);
    act(() => { start(coordinator); select(coordinator, "one"); });
    view.unmount();
    expect(signal?.aborted).toBe(true);
    const stopped = coordinator.getSnapshot();
    expect(stopped.current).toBeNull();
    expect(stopped.runAuthorized).toBe(false);
    await act(async () => { pending.resolve(receipt("one")); });
    expect(coordinator.getSnapshot()).toBe(stopped);
  });

  it("an active port failure invalidates work; policy revocation still stops and aborts", async () => {
    const pending = deferred<void>();
    let signal: AbortSignal | undefined;
    const coordinator = createExplanationCoordinator({ enabled: true });
    const stopPlayback = vi.fn();
    const ports: ExplanationPorts = {
      stopPlayback,
      execute: async (_effect, context) => { signal = context.signal; await pending.promise; },
    };
    mount(coordinator, ports);
    act(() => { start(coordinator); select(coordinator, "one"); });
    await act(async () => { pending.reject(new Error("private provider details")); });
    expect(coordinator.getSnapshot().error).toBe("port_failed");
    expect(coordinator.getSnapshot().runAuthorized).toBe(false);
    act(() => { select(coordinator, "two"); coordinator.dispatch({ type: "POLICY_CHANGED", enabled: false }); });
    expect(signal?.aborted).toBe(true);
    expect(stopPlayback).toHaveBeenCalled();
    expect(coordinator.getSnapshot().enabled).toBe(false);
  });

  it("does not replay effects across rerenders or port replacement", async () => {
    const pending = deferred<RenderReceipt>();
    const coordinator = createExplanationCoordinator({ enabled: true });
    let signal: AbortSignal | undefined;
    const execute = vi.fn<ExplanationPorts["execute"]>(async (effect, context) => {
      if (effect.type !== "PREPARE_TARGET") return;
      signal = context.signal;
      context.emit({ type: "RENDER_READY", receipt: await pending.promise });
    });
    const ports = { execute };
    const view = mount(coordinator, ports, true);
    act(() => { start(coordinator); select(coordinator, "one"); });
    view.rerender(<StrictMode><ExplanationProvider coordinator={coordinator}><ExplanationBridge ports={ports} /><Snapshot /></ExplanationProvider></StrictMode>);
    expect(signal?.aborted).toBe(false);
    expect(execute).toHaveBeenCalledTimes(1);
    const replacement = { execute: vi.fn() };
    view.rerender(<StrictMode><ExplanationProvider coordinator={coordinator}><ExplanationBridge ports={replacement} /><Snapshot /></ExplanationProvider></StrictMode>);
    expect(signal?.aborted).toBe(true);
    await act(async () => { pending.resolve(receipt("one")); });
    expect(execute).toHaveBeenCalledTimes(1);
    expect(replacement.execute).not.toHaveBeenCalled();
    expect(coordinator.getSnapshot().current).toBeNull();
    expect(coordinator.getSnapshot().runAuthorized).toBe(false);
    act(() => { coordinator.dispatch({ type: "RESUME", intentId: "resume" }); });
    expect(replacement.execute).toHaveBeenCalledTimes(1);
  });

  it("still aborts and fails closed if the playback cancellation port throws", () => {
    const coordinator = createExplanationCoordinator({ enabled: true });
    let signal: AbortSignal | undefined;
    const execute = vi.fn<ExplanationPorts["execute"]>((_effect, context) => { signal = context.signal; });
    const stopPlayback = vi.fn();
    mount(coordinator, { execute, stopPlayback });
    act(() => { start(coordinator); select(coordinator, "one"); });
    stopPlayback.mockImplementation(() => { throw new Error("player failed"); });
    act(() => { select(coordinator, "two"); });
    expect(signal?.aborted).toBe(true);
    expect(coordinator.getSnapshot().phase).toBe("failed");
    expect(coordinator.getSnapshot().runAuthorized).toBe(false);
    expect(execute).toHaveBeenCalledTimes(1);
  });

  it("reentrant target selection cannot let the outer stop/abort cancel newer work", () => {
    const coordinator = createExplanationCoordinator({ enabled: true });
    let reenter = false;
    const execute = vi.fn<ExplanationPorts["execute"]>();
    const ports: ExplanationPorts = {
      execute,
      stopPlayback: () => { if (reenter) { reenter = false; select(coordinator, "newest"); } },
    };
    mount(coordinator, ports);
    act(() => { start(coordinator); });
    reenter = true;
    act(() => { select(coordinator, "outer"); });
    expect(execute).toHaveBeenCalledTimes(1);
    expect(execute.mock.calls[0][0].token.targetRevision).toBe("newest");
    expect(execute.mock.calls[0][1].signal.aborted).toBe(false);
  });

  it("a typed question takes control during playback and rejects the old completion", () => {
    const coordinator = createExplanationCoordinator({ enabled: true });
    const calls: string[] = [];
    let playbackContext: { signal: AbortSignal; emit(value: ExplanationCompletion): void } | undefined;
    const ports: ExplanationPorts = {
      stopPlayback: () => { calls.push(`stop:${coordinator.getSnapshot().retainedInput?.submissionId ?? "lesson"}`); },
      execute: (effect, context) => {
        calls.push(effect.type);
        switch (effect.type) {
          case "PREPARE_TARGET": context.emit({ type: "RENDER_READY", receipt: receipt("one") }); break;
          case "REQUEST_NARRATION": context.emit({ type: "NARRATION_READY", narration: {
            id: "script", revision: SCRIPT_HASH, targetRevision: "one", deliveryRole: "full", scriptDigest: SCRIPT_HASH, complete: true,
          } }); break;
          case "SYNTHESIZE": context.emit({ type: "AUDIO_READY", audioRef: "audio", receipt: speechReceipt(effect.narration) }); break;
          case "PLAY": playbackContext = context; context.emit({ type: "PLAYBACK_STARTED" }); break;
        }
      },
    };
    mount(coordinator, ports);
    act(() => { start(coordinator); select(coordinator, "one"); });
    expect(coordinator.getSnapshot().phase).toBe("playing");
    calls.length = 0;
    act(() => { coordinator.dispatch({ type: "INPUT_RETAINED", intentId: "question", input: {
      submissionId: "question", localSequence: 1, scope: "workspace", kind: "new_question", target: target("one"),
      payload: { text: "Why?" },
    } }); });
    expect(calls).toEqual(["stop:question", "ADMIT_INPUT"]);
    expect(playbackContext?.signal.aborted).toBe(true);
    const current = coordinator.getSnapshot();
    act(() => { playbackContext?.emit({ type: "PLAYBACK_ENDED", coverage: "whole" }); });
    expect(coordinator.getSnapshot()).toBe(current);
    expect(current.phase).toBe("admitting");
    expect(current.progress.concept.state).toBe("uncertain");
  });

  it("an abort listener can install newer work without the outer abort cancelling it", () => {
    const coordinator = createExplanationCoordinator({ enabled: true });
    const signals = new Map<string, AbortSignal>();
    const ports: ExplanationPorts = {
      execute: (effect, { signal }) => {
        signals.set(effect.token.targetRevision, signal);
        if (effect.token.targetRevision === "one") {
          signal.addEventListener("abort", () => { select(coordinator, "newest"); }, { once: true });
        }
      },
    };
    mount(coordinator, ports);
    act(() => { start(coordinator); select(coordinator, "one"); select(coordinator, "outer"); });
    expect(signals.get("one")?.aborted).toBe(true);
    expect(coordinator.getSnapshot().target?.revision).toBe("newest");
    expect(signals.get("newest")?.aborted).toBe(false);
    expect(signals.has("outer")).toBe(false);
  });

  it("cleanup stops playback installed reentrantly by the stop port and contains stop errors", () => {
    const coordinator = createExplanationCoordinator({ enabled: true });
    let reenter = false;
    let throwOnStop = false;
    const stopPlayback = vi.fn(() => {
      if (throwOnStop) throw new Error("player cleanup failed");
      if (reenter) { reenter = false; select(coordinator, "newest"); }
    });
    const ports: ExplanationPorts = {
      stopPlayback,
      execute: (effect, { emit }) => {
        if (effect.token.targetRevision !== "newest") return;
        switch (effect.type) {
          case "PREPARE_TARGET": emit({ type: "RENDER_READY", receipt: receipt("newest") }); break;
          case "REQUEST_NARRATION": emit({ type: "NARRATION_READY", narration: {
            id: "script", revision: SCRIPT_HASH, targetRevision: "newest", deliveryRole: "full", scriptDigest: SCRIPT_HASH, complete: true,
          } }); break;
          case "SYNTHESIZE": emit({ type: "AUDIO_READY", audioRef: "audio", receipt: speechReceipt(effect.narration) }); break;
          case "PLAY": emit({ type: "PLAYBACK_STARTED" }); break;
        }
      },
    };
    const view = mount(coordinator, ports);
    act(() => { start(coordinator); });
    reenter = true;
    act(() => { select(coordinator, "outer"); });
    expect(coordinator.getSnapshot().phase).toBe("playing");
    const stops = stopPlayback.mock.calls.length;
    throwOnStop = true;
    expect(() => { view.unmount(); }).not.toThrow();
    expect(stopPlayback).toHaveBeenCalledTimes(stops + 1);
    expect(coordinator.getSnapshot().runAuthorized).toBe(false);
    expect(coordinator.getSnapshot().current).toBeNull();
  });

  it("a cleanup stop failure belongs to the disposed job, never an intent created by its abort callback", () => {
    const coordinator = createExplanationCoordinator({ enabled: true });
    let failCleanup = false;
    const ports: ExplanationPorts = {
      stopPlayback: () => { if (failCleanup) throw new Error("old player failure"); },
      execute: (effect, { signal, emit }) => {
        if (effect.token.targetRevision !== "one") return;
        switch (effect.type) {
          case "PREPARE_TARGET": emit({ type: "RENDER_READY", receipt: receipt("one") }); break;
          case "REQUEST_NARRATION": emit({ type: "NARRATION_READY", narration: {
            id: "script", revision: SCRIPT_HASH, targetRevision: "one", deliveryRole: "full", scriptDigest: SCRIPT_HASH, complete: true,
          } }); break;
          case "SYNTHESIZE": emit({ type: "AUDIO_READY", audioRef: "audio", receipt: speechReceipt(effect.narration) }); break;
          case "PLAY":
            emit({ type: "PLAYBACK_STARTED" });
            signal.addEventListener("abort", () => { select(coordinator, "newest"); }, { once: true });
            break;
        }
      },
    };
    const view = mount(coordinator, ports);
    act(() => { start(coordinator); select(coordinator, "one"); });
    failCleanup = true;
    view.unmount();
    expect(coordinator.getSnapshot().target?.revision).toBe("newest");
    expect(coordinator.getSnapshot().phase).toBe("preparing");
    expect(coordinator.getSnapshot().error).toBeNull();
  });
});
