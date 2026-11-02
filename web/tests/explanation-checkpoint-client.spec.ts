import { SCRIPT_HASH, speechReceipt } from "./fixtures/explanation-proof";
import { describe, expect, it } from "vitest";
import {
  ExplanationCheckpointClient,
  createExplanationCheckpointWriter,
  type CheckpointWriteRequest,
  type CheckpointWriteResult,
} from "@/features/chat/transport/ExplanationCheckpointClient";
import { createExplanationCoordinator } from "@/features/chat/model/explanation";
import { buildExplanationCheckpoint } from "@/features/chat/model/explanation-checkpoint";
import { retentionScopeKey } from "@/features/chat/model/retained-input";

const scope = { principal: "user:learner", workspaceId: "workspace A" };
const draft = { v: 1 as const, mode: "quiet" as const, experience_id: "experience",
  batch: null, return_unit: null, units: [] };
function deferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (reason: Error) => void;
  const promise = new Promise<T>((yes, no) => { resolve = yes; reject = no; });
  return { promise, resolve, reject };
}
function coordinator() {
  const model = createExplanationCoordinator({ enabled: true });
  model.dispatch({ type: "START_AUDIO", experience: { v: 1, id: "experience", scope: retentionScopeKey(scope),
    rootSessionId: "home", mode: "quiet" } });
  return model;
}

describe("checkpoint HTTP boundary", () => {
  it("pins scope, requires expected revision and validates exact committed receipt", async () => {
    const calls: Array<{ url: string; init?: RequestInit }> = [];
    const client = new ExplanationCheckpointClient({ currentScope: () => scope,
      fetch: async (url, init) => { calls.push({ url: String(url), init });
        return new Response(JSON.stringify({ ...draft, revision: 1 })); } });
    expect(await client.write({ scope, sessionId: "home", expectedRevision: 0, checkpoint: draft }))
      .toEqual({ outcome: "saved", checkpoint: { ...draft, revision: 1 } });
    expect(calls[0].url).toBe("/api/sessions/home/learning-experience?dt_workspace=workspace+A");
    expect(calls[0].init?.method).toBe("PATCH");
    expect(calls[0].init?.cache).toBe("no-store");
    expect(JSON.parse(String(calls[0].init?.body))).toEqual({ expected_revision: 0, checkpoint: draft });
  });
  it("distinguishes conflict from unavailable storage and never treats malformed success as saved", async () => {
    for (const detail of [{ code: "checkpoint_conflict", current_revision: 7 },
      { code: "invalid_checkpoint", current_revision: null }]) {
      const client = new ExplanationCheckpointClient({ currentScope: () => scope,
        fetch: async () => new Response(JSON.stringify({ detail }), { status: 409 }) });
      expect(await client.write({ scope, sessionId: "home", expectedRevision: 0, checkpoint: draft }))
        .toEqual({ outcome: "conflict", currentRevision: detail.current_revision });
    }
    for (const body of [{ ...draft, revision: 9 }, { ...draft, revision: 1, experience_id: "other" },
      { ...draft, revision: 1, units: [{ state: "completed" }] }]) {
      const client = new ExplanationCheckpointClient({ currentScope: () => scope,
        fetch: async () => new Response(JSON.stringify(body)) });
      await expect(client.write({ scope, sessionId: "home", expectedRevision: 0, checkpoint: draft })).rejects.toThrow();
    }
  });
  it("rejects changed principal after response and after parsing", async () => {
    let active = scope;
    const client = new ExplanationCheckpointClient({ currentScope: () => active,
      fetch: async () => { active = { ...scope, principal: "other" };
        return new Response(JSON.stringify({ ...draft, revision: 1 })); } });
    await expect(client.write({ scope, sessionId: "home", expectedRevision: 0, checkpoint: draft })).rejects.toThrow(/scope/);
  });
});

describe("serialized checkpoint writer", () => {
  it("cannot save or remount an old experience under a different account/workspace", async () => {
    const model = coordinator();
    let active = scope;
    const calls: CheckpointWriteRequest[] = [];
    const options = { coordinator: model, currentScope: () => active,
      write: async (request: CheckpointWriteRequest): Promise<CheckpointWriteResult> => {
        calls.push(request); return { outcome: "saved", checkpoint: { ...request.checkpoint, revision: request.expectedRevision + 1 } };
      } };
    const writer = createExplanationCheckpointWriter(options);
    await writer.save();
    active = { principal: "another-account", workspaceId: "workspace B" };
    await writer.save();
    writer.dispose();
    await createExplanationCheckpointWriter(options).save();
    expect(calls).toHaveLength(1);
    expect(calls[0].scope).toEqual(scope);
  });
  it("drains an enqueue in the prior write's final microtask instead of stranding it", async () => {
    const model = coordinator();
    const calls: CheckpointWriteRequest[] = [];
    const writer = createExplanationCheckpointWriter({ coordinator: model, currentScope: () => scope,
      write: async request => { calls.push(request); return { outcome: "saved", checkpoint: {
        ...request.checkpoint, revision: request.expectedRevision + 1,
      } }; } });
    const first = writer.save();
    let second: Promise<void> | undefined;
    queueMicrotask(() => {
      model.dispatch({ type: "START_AUDIO", experience: { v: 1, id: "new-experience", scope: retentionScopeKey(scope),
        rootSessionId: "home", mode: "quiet" } });
      second = writer.save();
    });
    await first;
    await second;
    expect(calls.map(call => call.checkpoint.experience_id)).toEqual(["experience", "new-experience"]);
    expect(model.getSnapshot().checkpointRevision).toBe(2);
  });
  it("does not label newer progress saved by an older same-intent write", async () => {
    const model = coordinator();
    const target = { kind: "home_unit" as const, key: "A", revision: "source-revision",
      source: { sessionId: "home", messageId: "message", unitId: "A", revision: "source-revision" } };
    model.dispatch({ type: "SELECT_TARGET", target, intentId: "teach", view: "home" });
    model.dispatch({ type: "RENDER_READY", token: model.getSnapshot().current!, receipt: {
      outcome: "completed", persisted: true, displayed: true, target, targets: [target], batch: {
        sessionId: "home", messageId: "message", turnId: "turn", contentRevision: "batch", unitContract: "lu1", displayedUnitIds: ["A"],
      },
    } });
    const response = deferred<CheckpointWriteResult>();
    const captured = buildExplanationCheckpoint(model.getSnapshot())!;
    const writer = createExplanationCheckpointWriter({ coordinator: model, currentScope: () => scope,
      write: async () => response.promise });
    const saving = writer.save();
    model.dispatch({ type: "NARRATION_READY", token: model.getSnapshot().current!, narration: {
      id: "narration", revision: SCRIPT_HASH, targetRevision: target.revision, deliveryRole: "full", scriptDigest: SCRIPT_HASH, complete: true,
    } });
    model.dispatch({ type: "AUDIO_READY", token: model.getSnapshot().current!, audioRef: "fake", receipt: speechReceipt(model.getSnapshot().narration!) });
    model.dispatch({ type: "PLAYBACK_STARTED", token: model.getSnapshot().current! });
    response.resolve({ outcome: "saved", checkpoint: { ...captured, revision: 1 } });
    await saving;
    expect(model.getSnapshot().progress.A.state).toBe("started");
    expect(model.getSnapshot().persistence).not.toBe("saved");
  });
  it("waits for a stale owner's receipt before writing only the latest intent at the committed revision", async () => {
    const model = coordinator();
    const first = deferred<CheckpointWriteResult>();
    const calls: CheckpointWriteRequest[] = [];
    const writer = createExplanationCheckpointWriter({ coordinator: model, currentScope: () => scope,
      write: async request => { calls.push(request); return calls.length === 1 ? first.promise
        : { outcome: "saved", checkpoint: { ...request.checkpoint, revision: request.expectedRevision + 1 } }; } });
    const saving = writer.save();
    model.dispatch({ type: "PAUSE" });
    const latest = writer.save();
    expect(calls).toHaveLength(1);
    first.resolve({ outcome: "saved", checkpoint: { ...draft, revision: 1 } });
    await Promise.all([saving, latest]);
    expect(calls.map(call => call.expectedRevision)).toEqual([0, 1]);
    expect(model.getSnapshot().checkpointRevision).toBe(2);
    expect(model.getSnapshot().phase).toBe("paused");
    expect(model.getSnapshot().runAuthorized).toBe(false);
  });
  it("keeps live state on failure, then saves on explicit retry without inventing a saved revision", async () => {
    const model = coordinator();
    let attempts = 0;
    const writer = createExplanationCheckpointWriter({ coordinator: model, currentScope: () => scope,
      write: async request => { if (++attempts === 1) throw new Error("offline");
        return { outcome: "saved", checkpoint: { ...request.checkpoint, revision: 1 } }; } });
    await writer.save();
    expect(model.getSnapshot().persistence).toBe("unavailable");
    expect(model.getSnapshot().checkpointRevision).toBe(0);
    await writer.save();
    expect(model.getSnapshot().persistence).toBe("saved");
    expect(model.getSnapshot().checkpointRevision).toBe(1);
  });
  it("pauses on conflict and does not retry a stale completed mark with a new revision", async () => {
    const model = coordinator();
    let attempts = 0;
    const writer = createExplanationCheckpointWriter({ coordinator: model, currentScope: () => scope,
      write: async () => { attempts++; return { outcome: "conflict", currentRevision: 4 }; } });
    await writer.save();
    await writer.save();
    expect(attempts).toBe(1);
    expect(model.getSnapshot().persistence).toBe("conflict");
    expect(model.getSnapshot().runAuthorized).toBe(false);
  });
  it("disposal and scope change discard late success without updating a replacement coordinator", async () => {
    const model = coordinator();
    const response = deferred<CheckpointWriteResult>();
    const writer = createExplanationCheckpointWriter({ coordinator: model, currentScope: () => scope,
      write: async () => response.promise });
    const saving = writer.save();
    writer.dispose();
    response.resolve({ outcome: "saved", checkpoint: { ...draft, revision: 1 } });
    await saving;
    expect(model.getSnapshot().checkpointRevision).toBe(0);
    expect(model.getSnapshot().persistence).not.toBe("saved");
  });
  it("explicit mode exit stops local teaching and saves default through CAS", async () => {
    const model = coordinator();
    const calls: CheckpointWriteRequest[] = [];
    const writer = createExplanationCheckpointWriter({ coordinator: model, currentScope: () => scope,
      write: async request => { calls.push(request); return { outcome: "saved", checkpoint: { ...request.checkpoint, revision: 1 } }; } });
    await writer.exit();
    expect(model.getSnapshot().runAuthorized).toBe(false);
    expect(model.getSnapshot().phase).toBe("stopped");
    expect(model.getSnapshot().modeExited).toBe(true);
    expect(buildExplanationCheckpoint(model.getSnapshot())?.mode).toBe("default");
    expect(calls[0].checkpoint).toEqual({ ...draft, mode: "default" });
  });
  it("adopts a verified restored revision after a conflict instead of reusing an old cached revision", async () => {
    const model = coordinator();
    const calls: CheckpointWriteRequest[] = [];
    const writer = createExplanationCheckpointWriter({ coordinator: model, currentScope: () => scope,
      write: async request => { calls.push(request); return calls.length === 2
        ? { outcome: "conflict", currentRevision: 5 }
        : { outcome: "saved", checkpoint: { ...request.checkpoint, revision: request.expectedRevision + 1 } }; } });
    await writer.save();
    await writer.save();
    expect(model.getSnapshot().persistence).toBe("conflict");
    model.dispatch({ type: "RESTORE_CHECKPOINT", checkpoint: { ...draft, revision: 5 }, experience: model.getSnapshot().experience! });
    await writer.save();
    expect(calls.map(call => call.expectedRevision)).toEqual([0, 1, 5]);
    expect(model.getSnapshot().checkpointRevision).toBe(6);
    expect(model.getSnapshot().runAuthorized).toBe(false);
  });
  it("does not adopt an old in-flight revision after restoration or changed scope", async () => {
    for (const changeScope of [false, true]) {
      const model = coordinator();
      let active = scope;
      const response = deferred<CheckpointWriteResult>();
      const calls: CheckpointWriteRequest[] = [];
      const writer = createExplanationCheckpointWriter({ coordinator: model, currentScope: () => active,
        write: async request => { calls.push(request); return calls.length === 1 ? response.promise
          : { outcome: "saved", checkpoint: { ...request.checkpoint, revision: request.expectedRevision + 1 } }; } });
      const saving = writer.save();
      if (changeScope) active = { ...scope, principal: "other" };
      else model.dispatch({ type: "RESTORE_CHECKPOINT", checkpoint: { ...draft, revision: 5 }, experience: model.getSnapshot().experience! });
      response.resolve({ outcome: "saved", checkpoint: { ...draft, revision: 1 } });
      await saving;
      if (changeScope) expect(model.getSnapshot().checkpointRevision).toBe(0);
      else {
        await writer.save();
        expect(calls.map(call => call.expectedRevision)).toEqual([0, 5]);
      }
    }
  });
});
