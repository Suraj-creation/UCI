import { useEffect, useReducer, useState } from "react";
import { act, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { initI18n } from "@/i18n/init";
import {
  INITIAL_DOCUMENT_SESSION,
  documentSessionReducer,
  type DocumentSessionAction,
  type DocumentSessionState,
} from "@/features/chat/model/document-session";
import {
  DOCUMENT_WRITE_DELAY_MS,
  getContinuity,
  resetContinuity,
} from "@/features/chat/model/document-continuity";

initI18n("en");

// The user's own page and size are written to the conversation; an agent jump
// is not (milestone 2, slice C2). The real reducer, the real stage (its reader
// report) and the real hook, with the PDF view and the network stubbed.

const material: Record<string, unknown> = {
  material_id: "abc12345",
  title: "Paper",
  filename: "paper.pdf",
  unit: "page",
  mime: "application/pdf",
  render_mode: "pdf",
  has_raw_view: true,
  unit_count: 20,
  unit_refs: [],
  outline: [],
  revision: 3,
};

const view = vi.hoisted(() => ({
  navigate: null as null | (() => void),
  locate: null as null | ((locator: number) => void),
}));
const api = vi.hoisted(() => ({ calls: [] as unknown[][] }));

vi.mock("@/lib/reading-api", async (importOriginal) => ({
  ...(await importOriginal<Record<string, unknown>>()),
  getMaterial: vi.fn(async () => material),
  listAnnotations: vi.fn(async () => []),
  getReadingPosition: vi.fn(() => new Promise(() => undefined)),
  saveReadingPosition: vi.fn(async () => undefined),
  listReadingExtensions: vi.fn(async () => []),
  fetchExport: vi.fn(),
}));
vi.mock("@/lib/session-api", async (importOriginal) => ({
  ...(await importOriginal<Record<string, unknown>>()),
  updateDocumentSession: vi.fn(async (...args: unknown[]) => {
    api.calls.push(args);
  }),
}));
vi.mock("@/lib/auth", () => ({ fetchAuthStatus: vi.fn(async () => null) }));
vi.mock("@/components/reading/PdfDocumentView", () => ({
  PdfDocumentView: ({
    onUserNavigate,
    onVisibleLocatorChange,
  }: {
    onUserNavigate?: () => void;
    onVisibleLocatorChange?: (locator: number) => void;
  }) => {
    view.navigate = onUserNavigate ?? null;
    view.locate = onVisibleLocatorChange ?? null;
    return <div data-testid="doc" />;
  },
}));
vi.mock("@/components/reading/AnnotationList", () => ({ AnnotationList: () => null }));

import ChatDocumentStage from "@/components/chat/home/ChatDocumentStage";
import { useDocumentContinuity } from "@/components/chat/home/useDocumentContinuity";

const harness: {
  dispatch: (action: DocumentSessionAction) => void;
  state: DocumentSessionState;
} = { dispatch: () => undefined, state: INITIAL_DOCUMENT_SESSION };

function Harness({
  sessionId,
  initial = [],
}: {
  sessionId: string | null;
  initial?: DocumentSessionAction[];
}) {
  const [state, dispatch] = useReducer(
    documentSessionReducer,
    initial.reduce(documentSessionReducer, INITIAL_DOCUMENT_SESSION),
  );
  useEffect(() => {
    harness.dispatch = dispatch;
    harness.state = state;
  });
  // As the panel does: another conversation starts with no document (a draft
  // getting its first id keeps what it has).
  const [tracked, setTracked] = useState(sessionId);
  if (tracked !== sessionId) {
    setTracked(sessionId);
    if (tracked !== null) dispatch({ type: "reset" });
  }
  useDocumentContinuity(sessionId, state);
  return state.materialId ? (
    <ChatDocumentStage session={state} dispatch={dispatch} sessionId={sessionId} />
  ) : null;
}

const goto = (locator: number): DocumentSessionAction => ({
  type: "agent",
  payload: {
    reader_action: "goto",
    material_id: "abc12345",
    locator,
    quote: "the passage",
    verified: true,
    emphasis: "highlight",
    presentation: "focused",
  },
});
const sent = () => api.calls.map(([, document]) => document);
const wait = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms));

async function opened(initial: DocumentSessionAction[], sessionId: string | null = "s1") {
  const result = render(<Harness sessionId={sessionId} initial={initial} />);
  await waitFor(() => expect(view.locate).not.toBeNull());
  vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
  return result;
}

beforeEach(() => {
  api.calls = [];
  view.locate = null;
  view.navigate = null;
  resetContinuity();
});
afterEach(() => vi.useRealTimers());

describe("the conversation's record of where the user left the document", () => {
  it("an agent jump the reader shows is never written", async () => {
    await opened([goto(5)]);
    act(() => view.locate?.(5));
    await wait(DOCUMENT_WRITE_DELAY_MS * 3);
    expect(harness.state.userPage).toBeNull();
    expect(api.calls).toEqual([]);
  });

  it("the user's own scrolling is written once they pause, with the revision, the last page winning", async () => {
    await opened([goto(5)]);
    act(() => view.navigate?.());
    act(() => view.locate?.(8));
    await wait(DOCUMENT_WRITE_DELAY_MS - 10);
    act(() => view.locate?.(9));
    await wait(DOCUMENT_WRITE_DELAY_MS - 10);
    expect(api.calls).toEqual([]);
    await wait(20);
    expect(api.calls).toEqual([
      ["s1", { material_id: "abc12345", revision: 3, locator: 9, presentation: "focused" }, undefined],
    ]);
    // And the chip is told what the record now holds.
    expect(getContinuity("s1").written).toMatchObject({ locator: 9 });
  });

  it("an agent jump after the user took control does not change what is written", async () => {
    await opened([goto(5)]);
    act(() => view.navigate?.());
    act(() => view.locate?.(9));
    await wait(DOCUMENT_WRITE_DELAY_MS);
    act(() => harness.dispatch(goto(14)));
    await wait(DOCUMENT_WRITE_DELAY_MS * 3);
    expect(sent()).toEqual([expect.objectContaining({ locator: 9 })]);
  });

  it("the user's own size is written with their page; an agent's request is not", async () => {
    await opened([goto(5)]);
    act(() => view.navigate?.());
    act(() => view.locate?.(9));
    await wait(DOCUMENT_WRITE_DELAY_MS);
    act(() => harness.dispatch({ type: "present", presentation: "workspace" }));
    await wait(DOCUMENT_WRITE_DELAY_MS);
    expect(sent().at(-1)).toMatchObject({ locator: 9, presentation: "workspace" });
    const count = sent().length;
    act(() =>
      harness.dispatch({
        type: "agent",
        payload: { reader_action: "present", material_id: "abc12345", presentation: "focused" },
      }),
    );
    await wait(DOCUMENT_WRITE_DELAY_MS * 2);
    expect(sent()).toHaveLength(count);
  });

  it("a user close clears it at once, and what was waiting is not written after", async () => {
    await opened([goto(5)]);
    act(() => view.navigate?.());
    act(() => view.locate?.(9));
    await wait(DOCUMENT_WRITE_DELAY_MS);
    act(() => view.locate?.(11));
    act(() => harness.dispatch({ type: "present", presentation: "closed" }));
    await wait(0);
    expect(sent()).toEqual([expect.objectContaining({ locator: 9 }), null]);
    await wait(DOCUMENT_WRITE_DELAY_MS * 3);
    expect(sent()).toHaveLength(2);
    expect(getContinuity("s1").written).toBeNull();
  });

  it("tells the chip a document tab is open, and that it is not once closed", async () => {
    await opened([goto(5)]);
    expect(getContinuity("s1").open).toBe(true);
    act(() => harness.dispatch({ type: "present", presentation: "closed" }));
    expect(getContinuity("s1").open).toBe(false);
  });

  it("nothing is written for a draft; the first id receives what the user already did", async () => {
    const { rerender } = await opened([goto(5)], null);
    act(() => view.navigate?.());
    act(() => view.locate?.(9));
    await wait(DOCUMENT_WRITE_DELAY_MS * 2);
    expect(api.calls).toEqual([]);
    rerender(<Harness sessionId="s1" />);
    await wait(DOCUMENT_WRITE_DELAY_MS);
    expect(sent()).toEqual([expect.objectContaining({ locator: 9 })]);
  });

  it("what is waiting is written when the panel goes away", async () => {
    const { unmount } = await opened([goto(5)]);
    act(() => view.navigate?.());
    act(() => view.locate?.(9));
    expect(api.calls).toEqual([]);
    unmount();
    await wait(0);
    expect(api.calls).toEqual([
      ["s1", expect.objectContaining({ locator: 9 }), { keepalive: true }],
    ]);
  });

  it("what is waiting for one conversation is written to it after switching to another", async () => {
    const { rerender } = await opened([goto(5)]);
    act(() => view.navigate?.());
    act(() => view.locate?.(9));
    rerender(<Harness sessionId="s2" />);
    await wait(DOCUMENT_WRITE_DELAY_MS);
    expect(api.calls.map(([id]) => id)).toEqual(["s1"]);
    // The other conversation starts with nothing, and nothing of s1's leaks into it.
    expect(screen.queryByTestId("doc")).toBeNull();
    await wait(DOCUMENT_WRITE_DELAY_MS * 2);
    expect(api.calls).toHaveLength(1);
  });
});
