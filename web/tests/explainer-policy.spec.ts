import { afterEach, describe, expect, it, vi } from "vitest";
import { createExplanationPolicyMonitor } from "@/lib/explanation-policy";
import { createExplanationCoordinator } from "@/features/chat/model/explanation";
const enabled = { explainer: true, quiet: true, generation: true, strict_narration: true,
  explanation_narration: true, atomic_retirement: true, guarded_admission: true, checkpoint_cas: true };
function setup(fetchPolicy: (options: { fresh: true; signal: AbortSignal }) => Promise<typeof enabled>) {
  const coordinator = createExplanationCoordinator({ enabled: true });
  coordinator.dispatch({ type: "START_AUDIO", experience: { v: 1, id: "experience", scope: "scope", rootSessionId: "home", mode: "quiet" } });
  const monitor = createExplanationPolicyMonitor({ coordinator, fetchPolicy });
  return { coordinator, monitor };
}
afterEach(() => vi.useRealTimers());
describe("foreground explanation policy", () => {
  it("revokes an independently registered microphone while narration is stopped", async () => {
    vi.useFakeTimers();
    const f = setup(async () => ({ ...enabled, quiet: false }));
    f.coordinator.dispatch({ type: "STOP" });
    let microphoneLive = true;
    const release = f.monitor.registerCapture(() => { microphoneLive = false; });
    await vi.advanceTimersByTimeAsync(2000);
    expect(microphoneLive).toBe(false);
    expect(f.coordinator.getSnapshot().enabled).toBe(false);
    release(); f.monitor.dispose();
  });
  it("releases capture on a policy deadline and does not rearm after a healthy refresh", async () => {
    vi.useFakeTimers(); let healthy = false, live = true;
    const f = setup(async () => healthy ? enabled : new Promise(() => {}));
    f.coordinator.dispatch({ type: "STOP" });
    f.monitor.registerCapture(() => { live = false; });
    await vi.advanceTimersByTimeAsync(4000);
    expect(live).toBe(false);
    expect(f.coordinator.getSnapshot()).toMatchObject({ enabled: true, error: "policy_unavailable" });
    healthy = true;
    await vi.advanceTimersByTimeAsync(4000);
    expect(live).toBe(false);
    expect(f.coordinator.getSnapshot().runAuthorized).toBe(false);
    f.monitor.dispose();
  });
  it("revokes the same microphone across a teaching epoch change but preserves a replacement registration", async () => {
    let resolve!: (value: typeof enabled) => void;
    const f = setup(() => new Promise(yes => { resolve = yes; }));
    let originalLive = true, replacementLive = true;
    const release = f.monitor.registerCapture(() => { originalLive = false; });
    const request = f.monitor.authorize(new AbortController().signal);
    f.coordinator.dispatch({ type: "STOP" });
    f.monitor.registerCapture(() => { replacementLive = false; });
    resolve({ ...enabled, quiet: false });
    expect(await request).toBe(false);
    expect(originalLive).toBe(false);
    expect(replacementLive).toBe(true);
    expect(f.coordinator.getSnapshot().enabled).toBe(true);
    release(); f.monitor.dispose();
    expect(replacementLive).toBe(false);
  });
  it("a cancelled foreground check cannot postpone capture revocation beyond four seconds", async () => {
    vi.useFakeTimers();
    const f = setup(async () => new Promise(() => {}));
    f.coordinator.dispatch({ type: "STOP" });
    let live = true;
    f.monitor.registerCapture(() => { live = false; });
    await vi.advanceTimersByTimeAsync(1900);
    const controller = new AbortController();
    const request = f.monitor.authorize(controller.signal).catch(() => false);
    await vi.advanceTimersByTimeAsync(1900);
    controller.abort(); await request;
    await vi.advanceTimersByTimeAsync(200);
    expect(live).toBe(false);
    f.monitor.dispose();
  });
  it("stops within the deadline without permanently disabling Retry after a temporary failure", async () => {
    vi.useFakeTimers();
    let respond = false;
    const f = setup(async () => respond ? enabled : new Promise(() => {}));
    const target = { kind: "home_unit" as const, key: "unit", revision: "revision",
      source: { sessionId: "home", messageId: "2", unitId: "1", revision: "revision" } };
    f.coordinator.dispatch({ type: "SELECT_TARGET", target, intentId: "first", view: "home" });
    await vi.advanceTimersByTimeAsync(4000);
    expect(f.coordinator.getSnapshot().enabled).toBe(true);
    expect(f.coordinator.getSnapshot().error).toBe("policy_unavailable");
    expect(f.coordinator.getSnapshot().phase).toBe("failed");
    expect(f.coordinator.getSnapshot().runAuthorized).toBe(false);
    expect(f.coordinator.getSnapshot().target).toEqual(target);
    respond = true;
    await vi.advanceTimersByTimeAsync(4000);
    expect(f.coordinator.getSnapshot().runAuthorized).toBe(false);
    expect(await f.monitor.authorize(new AbortController().signal)).toBe(true);
    expect(f.coordinator.getSnapshot().runAuthorized).toBe(false);
    f.coordinator.dispatch({ type: "RESUME", intentId: "retry" });
    expect(f.coordinator.getSnapshot()).toMatchObject({ phase: "preparing", runAuthorized: true, error: null });
    f.monitor.dispose();
  });
  it("an obsolete background denial cannot disable a newer intent", async () => {
    let resolve!: (value: typeof enabled) => void;
    const f = setup(() => new Promise(yes => { resolve = yes; }));
    const request = f.monitor.authorize(new AbortController().signal);
    f.coordinator.dispatch({ type: "STOP" });
    resolve({ ...enabled, quiet: false });
    expect(await request).toBe(false);
    expect(f.coordinator.getSnapshot().enabled).toBe(true);
    f.monitor.dispose();
  });
  it("propagates temporary failures instead of returning a definitive policy denial", async () => {
    const f = setup(async () => { throw new TypeError("Network unavailable"); });
    await expect(f.monitor.authorize(new AbortController().signal)).rejects.toMatchObject({ code: "policy_unavailable" });
    expect(f.coordinator.getSnapshot()).toMatchObject({ enabled: true, runAuthorized: false, error: "policy_unavailable" });
    f.monitor.dispose();
  });
  it("does not overlap a background poll with an authorization already in progress", async () => {
    vi.useFakeTimers();
    const fetchPolicy = vi.fn(async () => new Promise<typeof enabled>(() => {}));
    const f = setup(fetchPolicy);
    const request = f.monitor.authorize(new AbortController().signal).catch(() => false);
    await vi.advanceTimersByTimeAsync(2000);
    expect(fetchPolicy).toHaveBeenCalledOnce();
    await request;
    f.monitor.dispose();
  });
  it("external cancellation does not publish a policy failure", async () => {
    const f = setup(async () => new Promise(() => {}));
    const controller = new AbortController();
    const request = f.monitor.authorize(controller.signal);
    controller.abort();
    expect(await request).toBe(false);
    expect(f.coordinator.getSnapshot()).toMatchObject({ enabled: true, error: null });
    f.monitor.dispose();
  });
  it("requires a fresh affirmative response for every authorization boundary", async () => {
    vi.useFakeTimers(); let checks = 0;
    const f = setup(async options => {
      expect(options.fresh).toBe(true); checks++;
      return checks < 2 ? enabled : { ...enabled, quiet: false };
    });
    expect(await f.monitor.authorize(new AbortController().signal)).toBe(true);
    expect(await f.monitor.authorize(new AbortController().signal)).toBe(false);
    expect(f.coordinator.getSnapshot().enabled).toBe(false);
    expect(f.coordinator.getSnapshot().runAuthorized).toBe(false);
    f.monitor.dispose();
  });
  it("does no work for an inactive default host and aborts owned refresh on disposal", async () => {
    vi.useFakeTimers(); const fetchPolicy = vi.fn();
    const coordinator = createExplanationCoordinator();
    const monitor = createExplanationPolicyMonitor({ coordinator, fetchPolicy });
    await vi.advanceTimersByTimeAsync(6000);
    expect(fetchPolicy).not.toHaveBeenCalled();
    monitor.dispose();
  });
});
