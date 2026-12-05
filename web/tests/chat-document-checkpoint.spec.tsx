import { act, render } from "@testing-library/react";
import { useEffect } from "react";
import { afterEach, expect, it, vi } from "vitest";
import { ChatStateAdapterProvider, useChatStateAdapter } from "@/features/chat/ChatStateAdapter";
import { getSession, type SavedDocument } from "@/lib/session-api";

vi.mock("@/lib/session-api", async importOriginal => ({
  ...(await importOriginal<typeof import("@/lib/session-api")>()),
  getSession: vi.fn(),
}));

const sessionId = "document-checkpoint";
const readingPlace = (locator: number): SavedDocument => ({
  material_id: "abc123ff", revision: 1, locator, presentation: "workspace",
});
const snapshot = (locator: number) => ({
  id: sessionId, session_id: sessionId, title: "Reading chat", messages: [], created_at: 0, updated_at: 0,
  preferences: { document_session: readingPlace(locator) },
} as Awaited<ReturnType<typeof getSession>>);

let chat: ReturnType<typeof useChatStateAdapter>;
function Harness() {
  const current = useChatStateAdapter();
  useEffect(() => { chat = current; }, [current]);
  return null;
}

afterEach(() => {
  vi.useRealTimers();
  vi.restoreAllMocks();
  vi.mocked(getSession).mockReset();
});

it.each(["during the debounce", "after a newer write settled"])("preserves a newer checkpoint when a stale refresh completes %s", async (timing) => {
  vi.useFakeTimers();
  vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(null, { status: 204 }));
  vi.mocked(getSession).mockResolvedValueOnce(snapshot(2));
  render(<ChatStateAdapterProvider><Harness /></ChatStateAdapterProvider>);
  await act(async () => { await chat.loadSession(sessionId); });
  expect(chat.state.savedDocument?.locator).toBe(2);

  let receive!: (value: ReturnType<typeof snapshot>) => void;
  let load!: ReturnType<typeof chat.loadSession>;
  let save!: ReturnType<typeof chat.saveReadingPlace>;
  vi.mocked(getSession).mockImplementationOnce(() => new Promise(resolve => { receive = resolve; }));
  const beginSave = () => { save = chat.saveReadingPlace(sessionId, readingPlace(7)); };
  const settleSave = async () => {
    await vi.advanceTimersByTimeAsync(400);
    await save;
  };

  if (timing === "during the debounce") act(beginSave);
  await act(async () => { load = chat.loadSession(sessionId, { revalidate: true }); });
  if (timing === "after a newer write settled") {
    act(beginSave);
    await act(settleSave);
  }
  await act(async () => { receive(snapshot(2)); await load; });
  if (timing === "during the debounce") await act(settleSave);
  expect(chat.state.savedDocument?.locator).toBe(7);

  vi.mocked(getSession).mockResolvedValueOnce(snapshot(8));
  await act(async () => { await chat.loadSession(sessionId, { revalidate: true }); });
  expect(chat.state.savedDocument?.locator).toBe(8);
});
