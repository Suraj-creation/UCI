import { act, renderHook } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { useVoiceRecorder } from "@/hooks/useVoiceRecorder";
it("does not construct a recorder when Quiet revokes a pending ordinary microphone permission", async () => {
  let resolve!: (value: MediaStream) => void;
  const stream = { getTracks: () => [{ stop: vi.fn() }] } as unknown as MediaStream;
  Object.defineProperty(navigator, "mediaDevices", { configurable: true, value: { getUserMedia: () => new Promise<MediaStream>(yes => { resolve = yes; }) } });
  const Recorder = vi.fn(function () { return { start() {}, stop() {}, state: "inactive" }; }); vi.stubGlobal("MediaRecorder", Recorder);
  const view = renderHook(({ enabled }) => useVoiceRecorder(vi.fn(), { enabled }), { initialProps: { enabled: true } });
  act(() => { void view.result.current.start(); });
  view.rerender({ enabled: false });
  await act(async () => { resolve(stream); });
  expect(Recorder).not.toHaveBeenCalled();
  view.unmount(); vi.unstubAllGlobals();
});
