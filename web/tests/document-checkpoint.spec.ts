import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { saveDocumentCheckpoint } from "@/lib/document-checkpoint";
import { apiFetch } from "@/lib/api";

vi.mock("@/lib/api", () => ({ apiUrl: (path: string) => path, apiFetch: vi.fn() }));
const page = { material_id: "abc123ff", revision: 1, locator: 2, presentation: "workspace" } as const;
beforeEach(() => {
  vi.useFakeTimers();
  vi.mocked(apiFetch).mockReset();
});
afterEach(() => { vi.useRealTimers(); });

it.each(["complete", "disconnect"])("drains the latest choice when an older request finishes with %s", async (outcome) => {
  let settle!: () => void;
  vi.mocked(apiFetch).mockImplementationOnce(() => new Promise<Response>((resolve, reject) => {
    settle = () => outcome === "disconnect" ? reject(new TypeError("disconnected")) : resolve(new Response());
  })).mockResolvedValue(new Response());
  const pending = saveDocumentCheckpoint("session-a", page);
  await vi.advanceTimersByTimeAsync(400);
  void saveDocumentCheckpoint("session-a", { ...page, locator: 4 });
  const closing = saveDocumentCheckpoint("session-a", null);
  expect(apiFetch).toHaveBeenCalledTimes(1);
  settle();
  await Promise.all([pending, closing]);
  expect(vi.mocked(apiFetch).mock.calls.map(([, request]) => JSON.parse(String(request?.body)).document)).toEqual([page, null]);
});

it("debounces a burst of page reports until the last page settles", async () => {
  vi.mocked(apiFetch).mockResolvedValue(new Response());
  const first = saveDocumentCheckpoint("session-b", page);
  await vi.advanceTimersByTimeAsync(300);
  const lastPage = { ...page, locator: 8 };
  const last = saveDocumentCheckpoint("session-b", lastPage);
  await vi.advanceTimersByTimeAsync(399);
  expect(apiFetch).not.toHaveBeenCalled();
  await vi.advanceTimersByTimeAsync(1);
  await Promise.all([first, last]);
  expect(apiFetch).toHaveBeenCalledTimes(1);
  expect(JSON.parse(String(vi.mocked(apiFetch).mock.calls[0][1]?.body)).document).toEqual(lastPage);
});

it("flushes unsent session positions with keepalive on pagehide, then accepts new positions", async () => {
  vi.mocked(apiFetch).mockResolvedValue(new Response());
  const first = saveDocumentCheckpoint("session-c", page);
  const second = saveDocumentCheckpoint("session-d", { ...page, locator: 4 });
  expect(apiFetch).not.toHaveBeenCalled();
  window.dispatchEvent(new Event("pagehide"));
  await Promise.all([first, second]);
  expect(apiFetch).toHaveBeenCalledTimes(2);
  expect(vi.mocked(apiFetch).mock.calls.every(([, args]) => args?.keepalive)).toBe(true);
  const returning = saveDocumentCheckpoint("session-c", { ...page, locator: 7 });
  await vi.advanceTimersByTimeAsync(400);
  await returning;
  expect(apiFetch).toHaveBeenCalledTimes(3);
});

it("clears the resume chip while preserving an unsent book position", async () => {
  vi.mocked(apiFetch).mockResolvedValue(new Response());
  const pending = saveDocumentCheckpoint("session-e", page);
  const clearing = saveDocumentCheckpoint("session-e", null);
  await Promise.all([pending, clearing]);
  expect(apiFetch).toHaveBeenCalledTimes(1);
  expect(JSON.parse(String(vi.mocked(apiFetch).mock.calls[0][1]?.body))).toEqual({
    document: null,
    bookmarks: [page],
  });
});

it("keeps both books if the user switches before the debounce finishes", async () => {
  vi.mocked(apiFetch).mockResolvedValue(new Response());
  const secondBook = { ...page, material_id: "def67890", locator: 7, presentation: "focused" } as const;
  const writing = saveDocumentCheckpoint("session-f", page);
  void saveDocumentCheckpoint("session-f", secondBook);
  await vi.advanceTimersByTimeAsync(400);
  await writing;
  expect(JSON.parse(String(vi.mocked(apiFetch).mock.calls[0][1]?.body))).toEqual({
    document: secondBook,
    bookmarks: [page],
  });
});

it("flushes the pending user position as soon as the document becomes hidden", async () => {
  vi.mocked(apiFetch).mockResolvedValue(new Response());
  const visibility = vi.spyOn(document, "visibilityState", "get").mockReturnValue("hidden");
  try {
    const pending = saveDocumentCheckpoint("hidden-session", page);
    expect(apiFetch).not.toHaveBeenCalled();
    document.dispatchEvent(new Event("visibilitychange"));
    await vi.advanceTimersByTimeAsync(0);
    expect(apiFetch).toHaveBeenCalledTimes(1);
    await pending;
  } finally {
    visibility.mockRestore();
  }
});
