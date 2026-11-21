import { act, render, renderHook, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { PlayAudioButton } from "@/features/chat/messages/ChatMessageList";
import { apiFetch } from "@/lib/api";
import { speechPlayback } from "@/lib/speech-playback";
import { initI18n } from "@/i18n/init";
import { useVoiceAutoplayPreference } from "@/hooks/useVoiceAutoplay";
vi.mock("@/lib/api", async original => ({ ...await original<typeof import("@/lib/api")>(), apiFetch: vi.fn() }));
initI18n("en");
class FakeAudio {
  currentTime = 0; duration = 5; played = { length: 1, start: () => 0, end: () => 5 };
  onended: (() => void) | null = null; onerror: (() => void) | null = null; onseeking: (() => void) | null = null;
  play = vi.fn().mockResolvedValue(undefined); pause = vi.fn();
}
afterEach(() => { vi.unstubAllGlobals(); });
const cases = [false, true].flatMap(global => [null, false, true].flatMap(session =>
  ["default", "legacy", "quiet", "interactive-unsupported"].map(mode => ({ global, session, mode }))));
describe("ordinary preference compatibility", () => {
  it.each(cases)("global=$global session=$session mode=$mode", async ({ global, session, mode }) => {
    vi.stubGlobal("Audio", FakeAudio);
    Object.defineProperty(URL, "createObjectURL", { configurable: true, value: () => "blob:test" });
    Object.defineProperty(URL, "revokeObjectURL", { configurable: true, value: vi.fn() });
    const key = `matrix-${global}-${session}-${mode}`;
    if (session !== null) sessionStorage.setItem(`deeptutor.voiceAutoplay.session:${key}`, session ? "on" : "off");
    vi.mocked(apiFetch).mockImplementation(async input => String(input).includes("/api/settings")
      ? { ok: true, json: async () => ({ ui: { voice_autoplay: false } }) } as Response
      : { ok: true, blob: async () => new Blob(["audio"]) } as Response);
    const preference = renderHook(() => useVoiceAutoplayPreference());
    await waitFor(() => expect(preference.result.current.loading).toBe(false));
    await act(async () => { await preference.result.current.setValue(global); });
    const release = mode === "quiet" ? speechPlayback.holdTeaching({}) : () => {};
    const view = render(<PlayAudioButton key="first" content="Fresh concise answer" autoPlayFresh conversationKey={key} />);
    await act(async () => { await new Promise(resolve => setTimeout(resolve, 5)); });
    const syntheses = () => vi.mocked(apiFetch).mock.calls.filter(([input]) => String(input).includes("/api/voice/tts")).length;
    expect(syntheses()).toBe(mode === "quiet" ? 0 : (session ?? global) ? 1 : 0);
    if (mode === "quiet") {
      act(release);
      await act(async () => { await new Promise(resolve => setTimeout(resolve, 5)); });
      expect(syntheses()).toBe(0);
      view.rerender(<PlayAudioButton key="second" content="Genuinely new ordinary answer" autoPlayFresh conversationKey={key} />);
      if (session ?? global) await waitFor(() => expect(syntheses()).toBe(1));
      else expect(syntheses()).toBe(0);
    }
    release(); view.unmount(); preference.unmount();
    expect(sessionStorage.getItem(`deeptutor.voiceAutoplay.session:${key}`)).toBe(session === null ? null : session ? "on" : "off");
  });
});
