import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  DOCUMENT_WRITE_DELAY_MS,
  continueOffer,
  continuityWrite,
  createDocumentWriter,
  getContinuity,
  isUserClose,
  noteWrittenDocument,
  parseStoredDocument,
  resetContinuity,
  setDocumentOpen,
  subscribeContinuity,
  userOwnedDocument,
} from "@/features/chat/model/document-continuity";
import {
  INITIAL_DOCUMENT_SESSION,
  documentSessionReducer,
  type DocumentSessionAction,
  type DocumentSessionState,
} from "@/features/chat/model/document-session";
import { updateDocumentSession, type StoredDocumentSession } from "@/lib/session-api";

// The conversation's record of where the user left the document (milestone 2,
// slice C2): what the session counts as the user's own, what that asks the
// record to do, the debounced writer and what the chip offers.

const material = { title: "Paper", filename: "paper.pdf", kind: "pdf", unit_count: 20 };
const ID = "abc12345";

function goto(locator: number, extra: Record<string, unknown> = {}): DocumentSessionAction {
  return {
    type: "agent",
    payload: {
      reader_action: "goto",
      material_id: ID,
      locator,
      quote: "the passage",
      verified: true,
      emphasis: "highlight",
      material,
      presentation: "focused",
      ...extra,
    },
  };
}
const viewed = (locator: number, revision: number | null = 1): DocumentSessionAction => ({
  type: "viewed",
  materialId: ID,
  locator,
  revision,
});
const run = (...actions: DocumentSessionAction[]): DocumentSessionState =>
  actions.reduce(documentSessionReducer, INITIAL_DOCUMENT_SESSION);
const stored = (extra: Partial<StoredDocumentSession> = {}): StoredDocumentSession => ({
  material_id: ID,
  revision: 1,
  locator: 9,
  presentation: "focused",
  ...extra,
});

describe("what the session counts as the user's own page", () => {
  it("an agent goto and the page it shows are never the user's", () => {
    const state = run(goto(5), viewed(5));
    expect(state.userPage).toBeNull();
    expect(userOwnedDocument(state)).toBeNull();
  });

  it("the user's scroll makes the page on screen theirs, with the revision", () => {
    const state = run(goto(5), viewed(5), { type: "user_navigated" }, viewed(9));
    expect(state.userPage).toEqual({ materialId: ID, locator: 9, revision: 1 });
    expect(userOwnedDocument(state)).toEqual(stored({ locator: 9 }));
  });

  it("an agent jump the user is holding off does not move their page", () => {
    const state = run(goto(5), { type: "user_navigated" }, viewed(9), goto(14));
    // Held for Follow, so the reader keeps showing 9, and the user's page is 9.
    expect(state.pending?.locator).toBe(14);
    expect(userOwnedDocument(state)?.locator).toBe(9);
  });

  it("following again, the agent's pages stop being the user's, and theirs is kept", () => {
    const state = run(
      goto(5),
      { type: "user_navigated" },
      viewed(9),
      { type: "resume_follow" },
      viewed(14),
    );
    expect(state.follow).toBe(true);
    expect(userOwnedDocument(state)?.locator).toBe(9);
  });

  it("opening at a page is the user's own act (a card's Open document, the chip)", () => {
    const state = run({
      type: "open",
      materialId: ID,
      material,
      presentation: "workspace",
      target: { locator: 42, emphasis: "highlight", verified: false },
    });
    expect(state.userPage).toEqual({ materialId: ID, locator: 42, revision: null });
    // Not storable until the reader reports the revision, then it is.
    expect(userOwnedDocument(state)).toBeNull();
    const known = documentSessionReducer(state, viewed(42, 3));
    expect(userOwnedDocument(known)).toEqual(
      stored({ locator: 42, revision: 3, presentation: "workspace" }),
    );
  });

  it("opening with no page of its own (an attachment) has no user page yet", () => {
    const state = run({ type: "open", materialId: ID, presentation: "focused" });
    expect(state.userPage).toBeNull();
    expect(state.userPresentation).toBe("focused");
  });

  it("a report for another document, or without a page, is ignored", () => {
    const base = run(goto(5), { type: "user_navigated" });
    expect(
      documentSessionReducer(base, { type: "viewed", materialId: "other999", locator: 9, revision: 1 }),
    ).toBe(base);
    expect(documentSessionReducer(base, viewed(0))).toBe(base);
  });

  it("the page belongs to its document: another document has none of it", () => {
    const state = run(goto(5), { type: "user_navigated" }, viewed(9));
    const elsewhere = { ...state, materialId: "other999" };
    expect(userOwnedDocument(elsewhere)).toBeNull();
  });

  it("only the user's own size choice is stored: an agent's size is not", () => {
    const agentSized = run(goto(5, { presentation: "workspace" }), { type: "user_navigated" }, viewed(9));
    expect(agentSized.presentation).toBe("workspace");
    expect(userOwnedDocument(agentSized)?.presentation).toBe("focused");
    const userSized = documentSessionReducer(agentSized, { type: "present", presentation: "workspace" });
    expect(userOwnedDocument(userSized)?.presentation).toBe("workspace");
    const minimised = documentSessionReducer(userSized, { type: "present", presentation: "minimized" });
    expect(userOwnedDocument(minimised)?.presentation).toBe("minimized");
  });
});

describe("what a change asks the record to do", () => {
  const owned = run(goto(5), { type: "user_navigated" }, viewed(9));

  it("the user's page or size changing puts; an unchanged state or an agent jump does not", () => {
    const before = run(goto(5), { type: "user_navigated" });
    expect(continuityWrite(before, owned)).toEqual({ kind: "put", document: stored({ locator: 9 }) });
    expect(continuityWrite(owned, owned)).toBeNull();
    expect(continuityWrite(owned, documentSessionReducer(owned, goto(14)))).toBeNull();
    const wide = documentSessionReducer(owned, { type: "present", presentation: "workspace" });
    expect(continuityWrite(owned, wide)).toEqual({
      kind: "put",
      document: stored({ locator: 9, presentation: "workspace" }),
    });
  });

  it("an agent jump alone, with nothing of the user's, writes nothing", () => {
    expect(continuityWrite(INITIAL_DOCUMENT_SESSION, run(goto(5), viewed(5)))).toBeNull();
  });

  it("a user close clears; an agent's tidy-up, a session change and an account change do not", () => {
    const closed = documentSessionReducer(owned, { type: "present", presentation: "closed" });
    expect(isUserClose(owned, closed)).toBe(true);
    expect(continuityWrite(owned, closed)).toEqual({ kind: "clear" });

    const agentClosed = documentSessionReducer(owned, {
      type: "agent",
      payload: { reader_action: "present", material_id: ID, presentation: "closed" },
    });
    expect(continuityWrite(owned, agentClosed)?.kind).not.toBe("clear");
    expect(isUserClose(owned, INITIAL_DOCUMENT_SESSION)).toBe(false);
    // Nothing was open: closing is not clearing what a past visit left.
    expect(isUserClose(INITIAL_DOCUMENT_SESSION, closed)).toBe(false);
  });
});

describe("parsing what the server returned", () => {
  it("accepts the stored shape and defaults the size", () => {
    expect(parseStoredDocument(stored())).toEqual(stored());
    expect(parseStoredDocument({ ...stored(), presentation: "huge" })?.presentation).toBe("focused");
  });

  it("rejects anything that is not a usable place", () => {
    for (const bad of [
      null,
      "x",
      {},
      { ...stored(), material_id: "../etc" },
      { ...stored(), material_id: 5 },
      { ...stored(), revision: 0 },
      { ...stored(), locator: 0 },
      { ...stored(), locator: 1.5 },
    ]) {
      expect(parseStoredDocument(bad)).toBeNull();
    }
  });
});

describe("what the chip offers", () => {
  const detail = (extra: Record<string, unknown> = {}) => ({
    material_id: ID,
    title: "The Book",
    filename: "book.pdf",
    unit: "page",
    unit_count: 540,
    revision: 1,
    render_mode: "pdf",
    text_extractable: true,
    ...extra,
  });

  it("names the document and the page, printed when the book has labels", () => {
    const plain = continueOffer(stored({ locator: 278 }), detail());
    expect(plain).toMatchObject({ title: "The Book", page: "278", locator: 278, presentation: "focused" });
    const labelled = continueOffer(stored({ locator: 278 }), detail({ page_label_runs: [[1, 540, 272]] }));
    expect(labelled).toMatchObject({ page: "550", locator: 278 });
  });

  it("falls back to the file name, and offers nothing for a document with no name", () => {
    expect(continueOffer(stored(), detail({ title: " " }))?.title).toBe("book.pdf");
    expect(continueOffer(stored(), detail({ title: "", filename: "" }))).toBeNull();
  });

  it("is not offered for a material that cannot be opened or is image-only", () => {
    expect(continueOffer(stored(), null)).toBeNull();
    expect(continueOffer(stored(), undefined)).toBeNull();
    expect(continueOffer(stored(), detail({ text_extractable: false }))).toBeNull();
  });

  it("reopens a minimised document focused, and a wide one wide", () => {
    expect(continueOffer(stored({ presentation: "minimized" }), detail())?.presentation).toBe("focused");
    expect(continueOffer(stored({ presentation: "workspace" }), detail())?.presentation).toBe("workspace");
  });

  it("claims no page when the document changed since, or no longer reaches it", () => {
    const changed = continueOffer(stored({ revision: 1 }), detail({ revision: 2 }));
    expect(changed).toMatchObject({ page: "", locator: 1 });
    const shorter = continueOffer(stored({ locator: 600 }), detail());
    expect(shorter).toMatchObject({ page: "", locator: 1 });
  });

  it("shows no number for a document that is not paged, but still reopens where it was", () => {
    const offer = continueOffer(stored({ locator: 4 }), detail({ unit: "chapter", unit_count: 12 }));
    expect(offer).toMatchObject({ page: "", locator: 4 });
  });

  it("hands the open its own title, file and kind", () => {
    expect(continueOffer(stored(), detail())?.material).toEqual({
      title: "The Book",
      filename: "book.pdf",
      kind: "pdf",
      unit_count: 540,
    });
  });
});

describe("the debounced writer", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  const make = () => {
    const send = vi.fn(async () => undefined);
    const written = vi.fn();
    return { send, written, writer: createDocumentWriter(send, written) };
  };

  it("writes once the user pauses, the last place wins", async () => {
    const { writer, send } = make();
    writer.put("s1", stored({ locator: 3 }));
    await vi.advanceTimersByTimeAsync(DOCUMENT_WRITE_DELAY_MS - 1);
    writer.put("s1", stored({ locator: 4 }));
    await vi.advanceTimersByTimeAsync(DOCUMENT_WRITE_DELAY_MS - 1);
    expect(send).not.toHaveBeenCalled();
    await vi.advanceTimersByTimeAsync(1);
    expect(send).toHaveBeenCalledTimes(1);
    expect(send).toHaveBeenCalledWith("s1", stored({ locator: 4 }), undefined);
  });

  it("does not send the same place twice", async () => {
    const { writer, send } = make();
    writer.put("s1", stored());
    await vi.advanceTimersByTimeAsync(DOCUMENT_WRITE_DELAY_MS);
    writer.put("s1", stored());
    await vi.advanceTimersByTimeAsync(DOCUMENT_WRITE_DELAY_MS);
    expect(send).toHaveBeenCalledTimes(1);
  });

  it("a close clears at once and cancels what was waiting", async () => {
    const { writer, send, written } = make();
    writer.put("s1", stored());
    writer.clear("s1");
    await vi.advanceTimersByTimeAsync(0);
    expect(send).toHaveBeenCalledTimes(1);
    expect(send).toHaveBeenCalledWith("s1", null, undefined);
    await vi.advanceTimersByTimeAsync(DOCUMENT_WRITE_DELAY_MS * 2);
    expect(send).toHaveBeenCalledTimes(1);
    expect(written).toHaveBeenLastCalledWith("s1", null);
  });

  it("a waiting write is never dropped: another conversation's write, or a flush, sends it", async () => {
    const { writer, send } = make();
    writer.put("s1", stored({ locator: 3 }));
    writer.put("s2", stored({ locator: 8 }));
    await vi.advanceTimersByTimeAsync(0);
    expect(send).toHaveBeenCalledWith("s1", stored({ locator: 3 }), undefined);
    writer.flush();
    await vi.advanceTimersByTimeAsync(0);
    // A page that is going away sends with keepalive so the request survives it.
    expect(send).toHaveBeenLastCalledWith("s2", stored({ locator: 8 }), { keepalive: true });
    await vi.advanceTimersByTimeAsync(DOCUMENT_WRITE_DELAY_MS * 2);
    expect(send).toHaveBeenCalledTimes(2);
  });

  it("goes in order, and a failed write is retried by the next identical change", async () => {
    const { writer, send } = make();
    send.mockRejectedValueOnce(new Error("offline"));
    writer.put("s1", stored());
    await vi.advanceTimersByTimeAsync(DOCUMENT_WRITE_DELAY_MS);
    expect(send).toHaveBeenCalledTimes(1);
    writer.put("s1", stored());
    await vi.advanceTimersByTimeAsync(DOCUMENT_WRITE_DELAY_MS);
    expect(send).toHaveBeenCalledTimes(2);
  });

  it("tells the chip what the record now holds", async () => {
    const { writer, written } = make();
    writer.put("s1", stored());
    await vi.advanceTimersByTimeAsync(DOCUMENT_WRITE_DELAY_MS);
    expect(written).toHaveBeenCalledWith("s1", stored());
  });
});

describe("what the chip knows of the panel", () => {
  afterEach(() => resetContinuity());

  it("keeps whether a tab is open and what this page wrote, per conversation, and tells listeners", () => {
    const listener = vi.fn();
    const stop = subscribeContinuity(listener);
    expect(getContinuity("s1")).toEqual({ open: false, written: undefined });
    setDocumentOpen("s1", true);
    noteWrittenDocument("s1", null);
    expect(getContinuity("s1")).toEqual({ open: true, written: null });
    expect(getContinuity("s2")).toEqual({ open: false, written: undefined });
    expect(listener).toHaveBeenCalledTimes(2);
    setDocumentOpen("s1", true);
    expect(listener).toHaveBeenCalledTimes(2);
    stop();
  });
});

describe("the route", () => {
  afterEach(() => vi.unstubAllGlobals());
  const reply = () => new Response(JSON.stringify({ document_session: null }), { status: 200 });

  it("PUTs the place, or null to clear, to the conversation's document-session", async () => {
    const fetchMock = vi.fn(async () => reply());
    vi.stubGlobal("fetch", fetchMock);
    await updateDocumentSession("s 1", stored());
    await updateDocumentSession("s 1", null, { keepalive: true });
    const [[first, firstInit], [, secondInit]] = fetchMock.mock.calls as unknown as Array<[string, RequestInit]>;
    expect(String(first)).toContain("/api/sessions/s%201/document-session");
    expect(firstInit.method).toBe("PUT");
    expect(JSON.parse(String(firstInit.body))).toEqual({ document: stored() });
    expect(firstInit.keepalive).toBeUndefined();
    expect(JSON.parse(String(secondInit.body))).toEqual({ document: null });
    expect(secondInit.keepalive).toBe(true);
  });

  it("rejects when the server refuses, so the writer can forget and retry", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => new Response("{}", { status: 404 })));
    await expect(updateDocumentSession("s1", stored())).rejects.toBeTruthy();
  });
});
