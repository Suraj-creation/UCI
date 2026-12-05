import { useEffect, useReducer } from "react";
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { initI18n } from "@/i18n/init";
import type { JumpRequest } from "@/components/reading/PdfDocumentView";
import {
  INITIAL_DOCUMENT_SESSION,
  documentSessionReducer,
  type DocumentSessionAction,
  type DocumentSessionState,
} from "@/features/chat/model/document-session";

initI18n("en");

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
  revision: 1,
};

const view = vi.hoisted(() => ({
  jumps: [] as Array<JumpRequest | null>,
  navigate: null as null | (() => void),
  locate: null as null | ((locator: number) => void),
  position: null as null | Promise<{ locator: number; source_anchor: string }>,
  onDraw: null as unknown,
  select: null as null | ((payload: unknown) => void),
}));

vi.mock("@/lib/reading-api", async (importOriginal) => ({
  ...(await importOriginal<Record<string, unknown>>()),
  getMaterial: vi.fn(async () => material),
  listAnnotations: vi.fn(async () => []),
  // A stored position that must NOT win over the agent's target.
  getReadingPosition: vi.fn(
    () => view.position ?? Promise.resolve({ locator: 17, source_anchor: "" }),
  ),
  saveReadingPosition: vi.fn(async () => undefined),
  listReadingExtensions: vi.fn(async () => [
    {
      id: "translation",
      version: "1.0.0",
      name: "Translation",
      actions: [{ id: "translate_zh", label: "Translate to Chinese", requires: [] }],
      result_types: ["card"],
    },
  ]),
  runReadingExtension: vi.fn(async () => {
    throw new Error("must not run");
  }),
  fetchExport: vi.fn(),
}));

vi.mock("@/lib/auth", () => ({ fetchAuthStatus: vi.fn(async () => null) }));

vi.mock("@/components/reading/PdfDocumentView", () => ({
  PdfDocumentView: ({
    jump,
    onUserNavigate,
    onVisibleLocatorChange,
    onDraw,
    onSelection,
  }: {
    jump: JumpRequest | null;
    onUserNavigate?: () => void;
    onVisibleLocatorChange?: (locator: number) => void;
    onDraw?: unknown;
    onSelection?: (payload: unknown) => void;
  }) => {
    view.jumps.push(jump);
    view.select = onSelection ?? null;
    view.navigate = onUserNavigate ?? null;
    view.locate = onVisibleLocatorChange ?? null;
    view.onDraw = onDraw ?? null;
    return <div data-testid="doc" data-locator={jump?.locator ?? ""} />;
  },
}));

vi.mock("@/components/reading/AnnotationList", () => ({ AnnotationList: () => null }));

import ChatDocumentStage from "@/components/chat/home/ChatDocumentStage";
import { READER_ASK_EVENT } from "@/components/reading/ReaderPane";
import { getMaterial } from "@/lib/reading-api";
import {
  getReadingAsk,
  getReadingTurnState,
  resetReadingTurnState,
  setReadingAsk,
} from "@/lib/reading-turn-state";

const harness: {
  dispatch: (action: DocumentSessionAction) => void;
  state: DocumentSessionState;
} = { dispatch: () => undefined, state: INITIAL_DOCUMENT_SESSION };

function Harness({ initial, onUserPosition }: {
  initial: DocumentSessionAction[];
  onUserPosition?: React.ComponentProps<typeof ChatDocumentStage>["onUserPosition"];
}) {
  const [state, dispatch] = useReducer(
    documentSessionReducer,
    initial.reduce(documentSessionReducer, INITIAL_DOCUMENT_SESSION),
  );
  useEffect(() => {
    harness.dispatch = dispatch;
    harness.state = state;
  });
  return <ChatDocumentStage session={state} dispatch={dispatch} onUserPosition={onUserPosition} />;
}

const goto = (locator: number, materialId = "abc12345"): DocumentSessionAction => ({
  type: "agent",
  payload: {
    reader_action: "goto",
    material_id: materialId,
    locator,
    quote: "the passage",
    verified: true,
    emphasis: "underline",
    zoom: "passage",
    presentation: "focused",
  },
});

const openRevision = (expectedRevision: number, materialId = "abc12345"): DocumentSessionAction => ({
  type: "open",
  materialId,
  presentation: "focused",
  target: { locator: 8, emphasis: "highlight", expectedRevision },
});

describe("chat document stage (revision-bound opens)", () => {
  const other = {
    ...material, material_id: "def67890", title: "Other book", filename: "other.pdf",
  } as Awaited<ReturnType<typeof getMaterial>>;

  it("keeps a changed revision out of the reader and turn context", async () => {
    const onUserOpen = vi.fn();
    const session = documentSessionReducer(INITIAL_DOCUMENT_SESSION, openRevision(2));
    render(<ChatDocumentStage session={session} dispatch={vi.fn()} onUserOpen={onUserOpen} />);
    expect(await screen.findByRole("alert")).toHaveTextContent("This document has changed.");
    expect(screen.queryByTestId("doc")).toBeNull();
    expect(getReadingTurnState().materialId).toBeNull();
    expect(onUserOpen).not.toHaveBeenCalled();
  });

  it("checks the requested revision before jumping in a document already open", async () => {
    render(<Harness initial={[goto(5)]} />);
    await waitFor(() => expect(screen.getByTestId("doc")).toHaveAttribute("data-locator", "5"));
    view.jumps = [];
    act(() => harness.dispatch(openRevision(2)));
    expect(await screen.findByRole("alert")).toHaveTextContent("This document has changed.");
    expect(view.jumps.some(jump => jump?.locator === 8)).toBe(false);
    expect(screen.queryByTestId("doc")).toBeNull();
  });

  it("retries the same requested revision after a failed material fetch", async () => {
    vi.mocked(getMaterial).mockRejectedValueOnce(new Error("offline"));
    render(<Harness initial={[openRevision(1)]} />);
    fireEvent.click(await screen.findByRole("button", { name: "Retry" }));
    await waitFor(() => expect(screen.getByTestId("doc")).toHaveAttribute("data-locator", "8"));
  });

  it("a revision-bound reopen supersedes a document fetch already in progress", async () => {
    render(<Harness initial={[goto(5)]} />);
    await waitFor(() => expect(screen.getByTestId("doc")).toHaveAttribute("data-locator", "5"));

    let finishOther!: (detail: typeof other) => void;
    vi.mocked(getMaterial).mockImplementationOnce(() => new Promise(resolve => { finishOther = resolve; }));
    act(() => harness.dispatch(goto(7, other.material_id)));
    await waitFor(() => expect(finishOther).toBeTypeOf("function"));
    act(() => harness.dispatch(openRevision(1)));
    await act(async () => finishOther(other));

    await waitFor(() => expect(screen.getByTestId("doc")).toHaveAttribute("data-locator", "8"));
    expect(screen.queryByText("Other book", { exact: true })).toBeNull();
  });

  it("tracks the history source and user position after opening another source", async () => {
    const onUserPosition = vi.fn();
    render(<Harness initial={[goto(5)]} onUserPosition={onUserPosition} />);
    await waitFor(() => expect(screen.getByTestId("doc")).toHaveAttribute("data-locator", "5"));

    vi.mocked(getMaterial).mockResolvedValueOnce(other);
    act(() => harness.dispatch(openRevision(1, other.material_id)));
    await waitFor(() => expect(screen.getByTestId("doc")).toHaveAttribute("data-locator", "8"));
    fireEvent.click(screen.getByRole("button", { name: "More" }));
    fireEvent.click(within(screen.getByRole("menu")).getByText("History"));
    fireEvent.click(screen.getByRole("button", { name: /Paper.*page 5/i }));

    await waitFor(() => {
      expect(screen.getByTestId("doc")).toHaveAttribute("data-locator", "5");
      expect(harness.state.materialId).toBe(material.material_id);
    });
    expect(harness.state.follow).toBe(false);
    act(() => view.locate?.(5));
    expect(onUserPosition).toHaveBeenCalledWith(expect.objectContaining({ material_id: material.material_id, revision: 1 }), 5);

    act(() => harness.dispatch(goto(11, other.material_id)));
    expect(harness.state.pendingSource?.materialId).toBe(other.material_id);
    expect(screen.getByTestId("doc")).toHaveAttribute("data-locator", "5");
    vi.mocked(getMaterial).mockResolvedValueOnce(other);
    fireEvent.click(screen.getByRole("button", { name: /Show/ }));
    await waitFor(() => expect(screen.getByTestId("doc")).toHaveAttribute("data-locator", "11"));
    expect(harness.state.materialId).toBe(other.material_id);
  });
});

describe("chat document stage (guided reader)", () => {
  it("marks the containing section and lets the user choose a printed or PDF page", async () => {
    material.outline = [
      { title: "Introduction", level: 1, locator: 2 },
      { title: "Memory", level: 1, locator: 9 },
    ];
    material.page_label_runs = [[1, 10, 100], [11, 20, 90]];
    try {
      render(<Harness initial={[goto(5)]} />);
      await waitFor(() => expect(screen.getByTestId("doc").dataset.locator).toBe("5"));
      act(() => view.locate?.(5));
      fireEvent.click(screen.getByRole("button", { name: "Contents" }));
      const contents = within(screen.getByRole("navigation", { name: "Contents" }));
      const current = contents.getByRole("button", { name: /Introduction.*102/ });
      expect(current).toHaveAttribute("aria-current", "location");
      expect(current).toHaveFocus();
      const entry = contents.getByRole("button", { name: /Memory.*109/ });
      expect(entry).not.toHaveAttribute("aria-current");
      fireEvent.click(entry);
      expect(screen.getByTestId("doc").dataset.locator).toBe("9");
      expect(harness.state.follow).toBe(false);
      const box = screen.getByRole("textbox", { name: "Go to page" });
      const go = (value: string) => {
        fireEvent.change(box, { target: { value } });
        fireEvent.submit(box.closest("form")!);
      };
      go("104");
      expect(screen.getByTestId("doc").dataset.locator).toBe("9");
      expect(screen.getByRole("button", { name: /PDF page 4.*Introduction/ })).toBeInTheDocument();
      fireEvent.click(screen.getByRole("button", { name: /PDF page 14.*Memory/ }));
      expect(screen.getByTestId("doc").dataset.locator).toBe("14");
      go("#3");
      expect(screen.getByTestId("doc").dataset.locator).toBe("3");
      go("500");
      expect(screen.getByRole("alert")).toHaveTextContent(/out of range/i);
      expect(screen.getByTestId("doc").dataset.locator).toBe("3");
    } finally {
      material.outline = [];
      delete material.page_label_runs;
    }
  });

  it("labels inferred PDF headings and omits raw page names", async () => {
    material.outline = [
      { title: "Page 1", level: 1, locator: 1, synthesised: true },
      { title: "Conditional probability", level: 1, locator: 3, synthesised: true },
    ];
    const closeReader = vi.fn();
    document.addEventListener("keydown", closeReader);
    try {
      render(<Harness initial={[goto(4)]} />);
      const button = await screen.findByRole("button", { name: "Inferred headings" });
      fireEvent.click(button);
      const headings = screen.getByRole("navigation", { name: "Inferred headings" });
      const heading = within(headings).getByRole("button", { name: /conditional probability/i });
      expect(heading).toHaveFocus();
      expect(within(headings).queryByRole("button", { name: /^Page 1/i })).toBeNull();
      fireEvent.keyDown(heading, { key: "Escape" });
      expect(headings).not.toBeInTheDocument();
      expect(button).toHaveFocus();
      expect(closeReader).not.toHaveBeenCalled();
    } finally {
      document.removeEventListener("keydown", closeReader);
      material.outline = [];
    }
  });

  it("closes the contents when the agent switches books", async () => {
    const previousOutline = material.outline;
    const outline = [{ title: "Introduction", level: 1, locator: 1, synthesised: false }];
    material.outline = outline;
    try {
      render(<Harness initial={[goto(4)]} />);
      fireEvent.click(await screen.findByRole("button", { name: "Contents" }));
      expect(screen.getByRole("navigation", { name: "Contents" })).toBeInTheDocument();
      vi.mocked(getMaterial).mockResolvedValueOnce({
        ...material, outline, material_id: "def67890", title: "Workbook",
      } as unknown as Awaited<ReturnType<typeof getMaterial>>);
      act(() => harness.dispatch(goto(6, "def67890")));
      await waitFor(() => expect(screen.getByTestId("doc").dataset.locator).toBe("6"));
      expect(screen.queryByRole("navigation", { name: "Contents" })).toBeNull();
    } finally {
      material.outline = previousOutline;
    }
  });

  it("delivers the agent's first goto once the document has opened", async () => {
    view.jumps = [];
    render(<Harness initial={[goto(5)]} />);
    await waitFor(() =>
      expect(screen.getByTestId("doc").dataset.locator).toBe("5"),
    );
    const last = view.jumps.at(-1);
    expect(last).toMatchObject({
      locator: 5,
      quote: "the passage",
      emphasis: "underline",
      zoom: "passage",
    });
    // The stored reading position (17) does not override the agent target.
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 20));
    });
    expect(screen.getByTestId("doc").dataset.locator).toBe("5");
  });

  it("carries the target's evidence id to the reader as its target id, and the paint reports back", async () => {
    view.jumps = [];
    const onDraw = vi.fn();
    const located = goto(5);
    if (located.type === "agent") {
      located.payload.anchor = {
        id: "abc12345@1#5:3-14",
        rects: [[0.1, 0.4, 0.8, 0.43]],
      };
    }
    const state = documentSessionReducer(INITIAL_DOCUMENT_SESSION, located);
    render(<ChatDocumentStage session={state} dispatch={vi.fn()} onDraw={onDraw} />);
    await waitFor(() => expect(screen.getByTestId("doc").dataset.locator).toBe("5"));
    expect(view.jumps.at(-1)).toMatchObject({ locator: 5, targetId: "abc12345@1#5:3-14" });
    expect(view.onDraw).toBe(onDraw);
  });

  it("stops following when the user takes over, and Follow resumes at the latest target", async () => {
    view.jumps = [];
    render(<Harness initial={[goto(5)]} />);
    await waitFor(() =>
      expect(screen.getByTestId("doc").dataset.locator).toBe("5"),
    );
    act(() => view.navigate?.());
    expect(harness.state.follow).toBe(false);
    expect(screen.getByRole("button", { name: "Follow" })).toBeTruthy();

    act(() => harness.dispatch(goto(9)));
    // The viewport stays where the user put it; the pill names what was found.
    expect(screen.getByTestId("doc").dataset.locator).toBe("5");

    fireEvent.click(screen.getByRole("button", { name: "Found on p. 9 · Show (1)" }));
    await waitFor(() =>
      expect(screen.getByTestId("doc").dataset.locator).toBe("9"),
    );
    expect(harness.state.follow).toBe(true);
    expect(document.querySelector("[data-follow-pill]")).toBeNull();
  });

  it("a stored reading position that arrives after the agent's target does not override it", async () => {
    let resolve!: (value: { locator: number; source_anchor: string }) => void;
    view.position = new Promise((done) => {
      resolve = done;
    });
    view.jumps = [];
    // The user opened the attachment (no target); the agent points while the
    // stored position is still loading.
    render(
      <Harness
        initial={[
          { type: "open", materialId: "abc12345", presentation: "focused" },
        ]}
      />,
    );
    await waitFor(() => expect(screen.getByTestId("doc")).toBeTruthy());
    act(() => harness.dispatch(goto(5)));
    await waitFor(() =>
      expect(screen.getByTestId("doc").dataset.locator).toBe("5"),
    );
    await act(async () => {
      resolve({ locator: 17, source_anchor: "" });
      await new Promise((done) => setTimeout(done, 20));
    });
    expect(screen.getByTestId("doc").dataset.locator).toBe("5");
    view.position = null;
  });

  it("never shows (or runs) the reading extension toolbar in chat", async () => {
    render(<Harness initial={[goto(5)]} />);
    await waitFor(() => expect(screen.getByTestId("doc")).toBeTruthy());
    await act(async () => {
      await new Promise((done) => setTimeout(done, 20));
    });
    expect(screen.queryByText("Translate to Chinese")).toBeNull();
  });
});

describe("the held-target chip (F2 rule 2)", () => {
  const otherGoto = (locator: number): DocumentSessionAction => ({
    type: "agent",
    payload: {
      reader_action: "goto",
      material_id: "def67890",
      locator,
      quote: "elsewhere",
      verified: true,
      material: { title: "Second", filename: "second.pdf", kind: "pdf", unit_count: 9 },
    },
  });
  const chip = () => document.querySelector<HTMLButtonElement>("[data-follow-pill]");
  async function takeOver() {
    render(<Harness initial={[goto(5)]} />);
    await waitFor(() => expect(screen.getByTestId("doc").dataset.locator).toBe("5"));
    act(() => view.navigate?.());
    expect(harness.state.follow).toBe(false);
  }

  it("with nothing held the pill stays Follow; held targets make it the chip, with the latest page and the count", async () => {
    view.jumps = [];
    await takeOver();
    expect(chip()).toHaveTextContent(/^Follow$/);
    expect(chip()?.dataset.heldCount).toBeUndefined();
    act(() => harness.dispatch(goto(9)));
    expect(screen.getByRole("button", { name: "Found on p. 9 · Show (1)" })).toBeTruthy();
    act(() => harness.dispatch(goto(12)));
    const button = screen.getByRole("button", { name: "Found on p. 12 · Show (2)" });
    expect(button.dataset).toMatchObject({ heldCount: "2", heldPage: "12" });
    // The hint (shared Tooltip, no native title) says what Show and Back do.
    expect(button).not.toHaveAttribute("title");
    expect(document.getElementById(button.getAttribute("aria-describedby")!)).toHaveTextContent(
      "2 passages found while you were reading. Show goes to the latest; Back returns here.",
    );
    // The viewport has not moved.
    expect(screen.getByTestId("doc").dataset.locator).toBe("5");
  });

  it("names the printed page when the document has labels", async () => {
    material.page_label_runs = [[1, 20, 100]];
    try {
      view.jumps = [];
      await takeOver();
      act(() => harness.dispatch(goto(9)));
      expect(chip()).toHaveTextContent("Found on p. 109 · Show (1)");
    } finally {
      delete material.page_label_runs;
    }
  });

  it("a target held in another source falls back to its PDF page (the open document's labels are not its own)", async () => {
    material.page_label_runs = [[1, 20, 100]];
    try {
      view.jumps = [];
      await takeOver();
      act(() => harness.dispatch(otherGoto(7)));
      expect(harness.state.pendingSource?.materialId).toBe("def67890");
      expect(chip()).toHaveTextContent("Found on p. 7 · Show (1)");
      act(() => harness.dispatch(goto(9)));
      // The open document's target supersedes it, and is labelled again.
      expect(chip()).toHaveTextContent("Found on p. 109 · Show (2)");
    } finally {
      delete material.page_label_runs;
    }
  });

  it("names the unit when the document is not paged", async () => {
    material.unit = "section";
    try {
      view.jumps = [];
      await takeOver();
      act(() => harness.dispatch(goto(9)));
      expect(chip()).toHaveTextContent("Found: Section 9 · Show (1)");
    } finally {
      material.unit = "page";
    }
  });

  it("Show goes to the latest held target, and Back returns to where the user was", async () => {
    view.jumps = [];
    await takeOver();
    act(() => view.locate?.(5));
    // The user reads on to page 8; the agent points at 9, then 12.
    act(() => view.locate?.(8));
    act(() => harness.dispatch(goto(9)));
    act(() => harness.dispatch(goto(12)));
    expect(screen.getByTestId("doc").dataset.locator).toBe("5");

    fireEvent.click(screen.getByRole("button", { name: "Found on p. 12 · Show (2)" }));
    await waitFor(() => expect(screen.getByTestId("doc").dataset.locator).toBe("12"));
    expect(harness.state).toMatchObject({ follow: true, heldCount: 0, pending: null });
    expect(chip()).toBeNull();
    act(() => view.locate?.(12));

    fireEvent.click(screen.getByRole("button", { name: "Back" }));
    await waitFor(() => expect(screen.getByTestId("doc").dataset.locator).toBe("8"));
    // Back is the user's own navigation: following stops, so the agent's next
    // target is held for them instead of moving them off the page they chose.
    expect(harness.state.follow).toBe(false);
    act(() => harness.dispatch(goto(15)));
    expect(screen.getByTestId("doc").dataset.locator).toBe("8");
    expect(harness.state.pending).toMatchObject({ locator: 15 });
  });
});

describe("Ask about this (milestone 2, criterion 10)", () => {
  const opened = documentSessionReducer(INITIAL_DOCUMENT_SESSION, goto(5));
  async function askAbout(sessionId: string | null, text = "Episodic memory is the memory of events.") {
    const rendered = render(
      <ChatDocumentStage session={opened} dispatch={vi.fn()} sessionId={sessionId} />,
    );
    await waitFor(() => expect(view.select).not.toBeNull());
    act(() =>
      view.select?.({ locator: 9, quote: text, rects: [], anchor: { x: 100, y: 200 } }),
    );
    const popover = await screen.findByRole("dialog", { name: "Annotate selection" });
    fireEvent.click(within(popover).getByRole("button", { name: "Ask about this" }));
    return rendered;
  }

  it("puts the passage, its page and the open document in the slot for this conversation, and fires no window event", async () => {
    resetReadingTurnState();
    view.select = null;
    material.page_label_runs = [[1, 20, 100]];
    const events: unknown[] = [];
    const onWindowAsk = (event: Event) => events.push(event);
    window.addEventListener(READER_ASK_EVENT, onWindowAsk);
    try {
      await askAbout("s1");
    } finally {
      window.removeEventListener(READER_ASK_EVENT, onWindowAsk);
      delete material.page_label_runs;
    }
    expect(getReadingAsk()).toEqual({
      sessionId: "s1",
      page: "109",
      fields: {
        reading_material_id: "abc12345",
        reading_material_revision: 1,
        // The document's own words: never rewritten into a prompt.
        reading_viewport: { locator: 9, selection: "Episodic memory is the memory of events." },
      },
    });
    expect(events).toEqual([]);
  });

  it("is dropped when the conversation changes and when the document tab goes", async () => {
    resetReadingTurnState();
    view.select = null;
    const { rerender, unmount } = await askAbout("s1");
    expect(getReadingAsk()?.sessionId).toBe("s1");
    rerender(<ChatDocumentStage session={opened} dispatch={vi.fn()} sessionId="s2" />);
    expect(getReadingAsk()).toBeNull();

    setReadingAsk({ sessionId: "s2", page: "", fields: { reading_material_id: "abc12345", reading_viewport: { selection: "x" } } });
    unmount();
    expect(getReadingAsk()).toBeNull();
  });

  it("does nothing before the conversation has a session", async () => {
    resetReadingTurnState();
    view.select = null;
    await askAbout(null);
    expect(getReadingAsk()).toBeNull();
  });
});

it("reports the visible page and the selection's own page without changing reading workspace state", async () => {
  resetReadingTurnState();
  view.locate = null;
  const onViewport = vi.fn();
  const opened = documentSessionReducer(INITIAL_DOCUMENT_SESSION, goto(5));
  render(<ChatDocumentStage session={opened} dispatch={vi.fn()} sessionId="s1" onViewport={onViewport} />);
  await screen.findByTestId("doc");

  act(() => view.locate?.(5));
  act(() => view.select?.({ locator: 6, quote: "A passage on the next page.", rects: [], anchor: { x: 100, y: 200 } }));

  expect(onViewport).toHaveBeenCalledWith(expect.objectContaining({ material_id: "abc12345", revision: 1 }), { locator: 5 });
  expect(onViewport).toHaveBeenCalledWith(expect.objectContaining({ material_id: "abc12345", revision: 1 }), {
    selection: "A passage on the next page.", selectionLocator: 6,
  });
  expect(getReadingTurnState().materialId).toBeNull();
});
