import { act, renderHook, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { useDocumentSources } from "@/features/chat/controllers/use-document-sources";
import { updateRecoveryPrincipal } from "@/lib/recovery-principal";
import { getDocumentSources, updateDocumentSource, type DocumentSource } from "@/lib/session-api";

vi.mock("@/lib/session-api", () => ({
  getDocumentSources: vi.fn(),
  updateDocumentSource: vi.fn(),
}));

function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>(settle => { resolve = settle; });
  return { promise, resolve };
}

function source(materialId: string, included = true): DocumentSource {
  return {
    handle: "d1", title: materialId, material_id: materialId, revision: 1,
    attachment_id: "attachment", included, active: included, pinned: false,
  };
}

afterEach(() => vi.resetAllMocks());

it("waits for A's save after a save starts in B and ignores A's older read", async () => {
  const saveA = deferred<DocumentSource[]>();
  const saveB = deferred<DocumentSource[]>();
  const oldReadA = deferred<DocumentSource[]>();
  vi.mocked(getDocumentSources)
    .mockResolvedValue([source("book-a")])
    .mockResolvedValueOnce([source("book-a")])
    .mockReturnValueOnce(oldReadA.promise)
    .mockResolvedValueOnce([source("book-b")]);
  vi.mocked(updateDocumentSource)
    .mockReturnValueOnce(saveA.promise)
    .mockReturnValueOnce(saveB.promise);

  const hook = renderHook(
    ({ session, lastMessage }) => useDocumentSources(session, false, lastMessage),
    { initialProps: { session: "chat-a", lastMessage: 1 } },
  );
  await waitFor(() => expect(hook.result.current.sources).toEqual([source("book-a")]));
  hook.rerender({ session: "chat-a", lastMessage: 2 });
  act(() => hook.result.current.update("d1", { included: false }));
  const abandonedContinuation = hook.result.current.pendingUpdate();
  hook.rerender({ session: "chat-b", lastMessage: 1 });
  await waitFor(() => expect(hook.result.current.sources).toEqual([source("book-b")]));
  act(() => hook.result.current.update("d1", { included: false }));
  hook.rerender({ session: "chat-a", lastMessage: 2 });
  const continuation = vi.fn();
  const saveBeforeSend = hook.result.current.pendingUpdate();

  try {
    expect(saveBeforeSend).toBeDefined();
    void saveBeforeSend?.then(saved => { if (saved) continuation(); });
    await act(async () => saveB.resolve([source("book-b", false)]));
    expect(hook.result.current.updating).toBe(true);
    expect(hook.result.current.sources).toEqual([source("book-a")]);
    expect(continuation).not.toHaveBeenCalled();

    await act(async () => saveA.resolve([source("book-a", false)]));
    await expect(abandonedContinuation).resolves.toBe(false);
    expect(continuation).toHaveBeenCalledOnce();
    await act(async () => oldReadA.resolve([source("book-a")]));
    expect(hook.result.current.isExcluded("book-a")).toBe(true);
    expect(hook.result.current.updating).toBe(false);
  } finally {
    await act(async () => {
      saveA.resolve([source("book-a", false)]);
      saveB.resolve([source("book-b", false)]);
      oldReadA.resolve([source("book-a")]);
    });
  }
});

it("keeps a pending source save when its conversation is reopened", async () => {
  const saving = deferred<DocumentSource[]>();
  vi.mocked(getDocumentSources).mockResolvedValue([source("book")]);
  vi.mocked(updateDocumentSource).mockReturnValueOnce(saving.promise);
  const firstView = renderHook(() => useDocumentSources("reopened-chat", false));
  await waitFor(() => expect(firstView.result.current.sources).toEqual([source("book")]));
  act(() => firstView.result.current.update("d1", { included: false }));
  firstView.unmount();
  const reopened = renderHook(() => useDocumentSources("reopened-chat", false));

  try {
    const waiting = reopened.result.current.pendingUpdate();
    expect(waiting).toBeDefined();
    expect(reopened.result.current.updating).toBe(true);
    await act(async () => saving.resolve([source("book", false)]));
    await expect(waiting).resolves.toBe(true);
    expect(reopened.result.current.isExcluded("book")).toBe(true);
  } finally {
    await act(async () => saving.resolve([source("book", false)]));
  }
});

it("keeps the same session ID isolated across workspaces and accounts", async () => {
  const saving = deferred<DocumentSource[]>();
  vi.mocked(getDocumentSources).mockResolvedValue([source("book")]);
  vi.mocked(updateDocumentSource).mockReturnValueOnce(saving.promise);
  const originalUrl = window.location.href;
  const choose = (user: string, workspace: string) => {
    updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: user });
    window.history.replaceState(null, "", `/chat/shared?dt_workspace=${workspace}`);
  };
  choose("first", "workspace-a");
  const hook = renderHook(() => useDocumentSources("same-id", false));

  try {
    await waitFor(() => expect(hook.result.current.sources).toEqual([source("book")]));
    act(() => hook.result.current.update("d1", { included: false }));
    choose("first", "workspace-b");
    hook.rerender();
    expect(hook.result.current.pendingUpdate()).toBeUndefined();

    choose("second", "workspace-a");
    hook.rerender();
    expect(hook.result.current.pendingUpdate()).toBeUndefined();

    choose("first", "workspace-a");
    hook.rerender();
    expect(hook.result.current.pendingUpdate()).toBeDefined();
    expect(hook.result.current.updating).toBe(true);
  } finally {
    await act(async () => saving.resolve([source("book", false)]));
    hook.unmount();
    updateRecoveryPrincipal(null);
    window.history.replaceState(null, "", originalUrl);
  }
});
