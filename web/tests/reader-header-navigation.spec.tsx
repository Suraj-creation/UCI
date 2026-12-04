import { useEffect, useReducer } from "react";
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { initI18n } from "@/i18n/init";
import type { JumpRequest } from "@/components/reading/PdfDocumentView";
import {
  INITIAL_DOCUMENT_SESSION,
  documentSessionReducer,
  type DocumentSessionAction,
  type DocumentSessionState,
} from "@/features/chat/model/document-session";

initI18n("en");

/**
 * The guided reader's header: the contents button and the page box. Driven
 * through the chat's document stage with its real reducer, so "follow stops"
 * is the state the chat holds, not a mock call.
 */
const outline = [
  { locator: 1, title: "Preface", level: 1, synthesised: false },
  { locator: 3, title: "Part I", level: 1, synthesised: false },
  { locator: 4, title: "Chapter 1", level: 2, synthesised: false },
  { locator: 9, title: "Chapter 2", level: 2, synthesised: false },
  { locator: 15, title: "Part II", level: 1, synthesised: false },
];

const base: Record<string, unknown> = {
  material_id: "abc12345",
  title: "Paper",
  filename: "paper.pdf",
  unit: "page",
  mime: "application/pdf",
  render_mode: "pdf",
  has_raw_view: true,
  unit_count: 20,
  unit_refs: [],
  outline,
  revision: 1,
};
const material: Record<string, unknown> = { ...base };

const view = vi.hoisted(() => ({
  navigate: null as null | (() => void),
  locate: null as null | ((locator: number) => void),
}));

vi.mock("@/lib/reading-api", async (importOriginal) => ({
  ...(await importOriginal<Record<string, unknown>>()),
  getMaterial: vi.fn(async (id: string) =>
    id === "def67890" ? { ...material, material_id: "def67890", title: "Second" } : material,
  ),
  listAnnotations: vi.fn(async () => []),
  getReadingPosition: vi.fn(async () => ({ locator: 1, source_anchor: "" })),
  saveReadingPosition: vi.fn(async () => undefined),
  listReadingExtensions: vi.fn(async () => []),
  fetchExport: vi.fn(),
}));

vi.mock("@/lib/auth", () => ({ fetchAuthStatus: vi.fn(async () => null) }));

vi.mock("@/components/reading/PdfDocumentView", () => ({
  PdfDocumentView: ({
    jump,
    onUserNavigate,
    onVisibleLocatorChange,
  }: {
    jump: JumpRequest | null;
    onUserNavigate?: () => void;
    onVisibleLocatorChange?: (locator: number) => void;
  }) => {
    view.navigate = onUserNavigate ?? null;
    view.locate = onVisibleLocatorChange ?? null;
    return <div data-testid="doc" data-locator={jump?.locator ?? ""} />;
  },
}));

vi.mock("@/components/reading/AnnotationList", () => ({ AnnotationList: () => null }));

import ChatDocumentStage from "@/components/chat/home/ChatDocumentStage";
import { ReaderPane } from "@/components/reading/ReaderPane";
import { ReadingProvider, useReading } from "@/context/ReadingContext";

const harness: {
  dispatch: (action: DocumentSessionAction) => void;
  state: DocumentSessionState;
} = { dispatch: () => undefined, state: INITIAL_DOCUMENT_SESSION };

function Harness({ initial }: { initial: DocumentSessionAction[] }) {
  const [state, dispatch] = useReducer(
    documentSessionReducer,
    initial.reduce(documentSessionReducer, INITIAL_DOCUMENT_SESSION),
  );
  useEffect(() => {
    harness.dispatch = dispatch;
    harness.state = state;
  });
  return <ChatDocumentStage session={state} dispatch={dispatch} />;
}

const goto = (locator: number): DocumentSessionAction => ({
  type: "agent",
  payload: {
    reader_action: "goto",
    material_id: "abc12345",
    locator,
    quote: "the passage",
    verified: true,
    presentation: "focused",
  },
});

const shown = () => screen.getByTestId("doc").dataset.locator;

/** The document is open and following the agent at page 5, with the reader on it. */
async function openFollowing() {
  render(<Harness initial={[goto(5)]} />);
  await waitFor(() => expect(shown()).toBe("5"));
  act(() => view.locate?.(5));
  expect(harness.state.follow).toBe(true);
}

beforeEach(() => {
  Object.keys(material).forEach((key) => delete material[key]);
  Object.assign(material, base);
});

afterEach(() => {
  view.navigate = null;
  view.locate = null;
});

describe("the header around them", () => {
  it("keeps the source name and the position text", async () => {
    material.page_label_runs = [[1, 20, 545]];
    await openFollowing();
    expect(screen.getByText("Paper")).toBeTruthy();
    expect(screen.getByText("p. 550 · 5 / 20")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Contents" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "Go to page" })).toBeTruthy();
  });

  it("is the chat reader's alone: the Reading workspace's reader has neither button", async () => {
    function Workspace() {
      const { openMaterial } = useReading();
      useEffect(() => {
        void openMaterial("abc12345");
        // eslint-disable-next-line react-hooks/exhaustive-deps
      }, []);
      return <ReaderPane onClose={() => undefined} />;
    }
    render(
      <ReadingProvider>
        <Workspace />
      </ReadingProvider>,
    );
    await screen.findByText("Paper");
    await screen.findByTestId("doc");
    expect(screen.getByText("1 / 20", { exact: false })).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Contents" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Go to page" })).toBeNull();
  });
});

describe("contents button", () => {
  it("lists the document's contents with the section the reader is in marked", async () => {
    const user = userEvent.setup();
    await openFollowing();
    act(() => view.locate?.(11));
    await user.click(screen.getByRole("button", { name: "Contents" }));

    const panel = screen.getByRole("dialog", { name: "Contents" });
    const entries = within(panel).getAllByRole("button");
    expect(entries.map((entry) => entry.textContent)).toEqual([
      "Preface1",
      "Part I3",
      "Chapter 14",
      "Chapter 29",
      "Part II15",
    ]);
    const current = entries.filter((entry) => entry.getAttribute("aria-current"));
    expect(current).toHaveLength(1);
    expect(current[0]).toHaveTextContent("Chapter 2");
    // Opening it puts the reader on the current section.
    expect(current[0]).toHaveFocus();
  });

  it("shows the printed page beside each entry when the document has printed pages", async () => {
    material.page_label_runs = [[3, 20, 100]];
    const user = userEvent.setup();
    await openFollowing();
    await user.click(screen.getByRole("button", { name: "Contents" }));
    const entries = within(screen.getByRole("dialog", { name: "Contents" })).getAllByRole(
      "button",
    );
    // Pages 1-2 carry no label, so they keep their PDF page.
    expect(entries.map((entry) => entry.textContent)).toEqual([
      "Preface1",
      "Part I103",
      "Chapter 1104",
      "Chapter 2109",
      "Part II115",
    ]);
  });

  it("goes to the chosen entry's page and stops following the agent", async () => {
    const user = userEvent.setup();
    await openFollowing();
    await user.click(screen.getByRole("button", { name: "Contents" }));
    await user.click(within(screen.getByRole("dialog")).getByRole("button", { name: /Chapter 2/ }));

    await waitFor(() => expect(shown()).toBe("9"));
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(harness.state.follow).toBe(false);
    // The agent's next target is held, not shown: the page is the reader's now.
    act(() => harness.dispatch(goto(15)));
    expect(shown()).toBe("9");
    expect(screen.getByRole("button", { name: "Found on p. 15 · Show (1)" })).toBeTruthy();

    // Back returns from the entry to where the reader was.
    act(() => view.locate?.(9));
    fireEvent.click(screen.getByRole("button", { name: "Back" }));
    await waitFor(() => expect(shown()).toBe("5"));
  });

  it("is not offered for a document with no contents of its own", async () => {
    material.outline = [];
    await openFollowing();
    expect(screen.queryByRole("button", { name: "Contents" })).toBeNull();
  });

  it("is not offered when every row of a PDF's outline was guessed from its text", async () => {
    material.outline = outline.map((entry) => ({ ...entry, synthesised: true }));
    await openFollowing();
    expect(screen.queryByRole("button", { name: "Contents" })).toBeNull();
    // The page box does not depend on it.
    expect(screen.getByRole("button", { name: "Go to page" })).toBeTruthy();
  });

  it("closes on Escape, handing focus back to its button", async () => {
    const user = userEvent.setup();
    await openFollowing();
    const button = screen.getByRole("button", { name: "Contents" });
    await user.click(button);
    expect(screen.getByRole("dialog", { name: "Contents" })).toBeTruthy();
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(button).toHaveFocus();
    expect(harness.state.follow).toBe(true);
  });

  it("takes Escape for itself: the chat's side panel, which closes on a document Escape, does not hear it", async () => {
    const user = userEvent.setup();
    const panelEscape = vi.fn();
    document.addEventListener("keydown", panelEscape);
    try {
      await openFollowing();
      await user.click(screen.getByRole("button", { name: "Go to page" }));
      await user.keyboard("{Escape}");
      expect(screen.queryByRole("dialog")).toBeNull();
      expect(panelEscape).not.toHaveBeenCalled();
      // With nothing open, Escape is the panel's again.
      await user.keyboard("{Escape}");
      expect(panelEscape).toHaveBeenCalledTimes(1);
    } finally {
      document.removeEventListener("keydown", panelEscape);
    }
  });

  it("is put away when the agent opens another document", async () => {
    const user = userEvent.setup();
    await openFollowing();
    await user.click(screen.getByRole("button", { name: "Contents" }));
    expect(screen.getByRole("dialog", { name: "Contents" })).toBeTruthy();
    act(() =>
      harness.dispatch({
        type: "agent",
        payload: {
          reader_action: "goto",
          material_id: "def67890",
          locator: 3,
          quote: "elsewhere",
          verified: true,
          material: { title: "Second", filename: "second.pdf", kind: "pdf", unit_count: 20 },
        },
      }),
    );
    // Once the second document has opened (its own title heads the reader).
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
    await screen.findByText("Second");
  });

  it("closes on a press outside it, and moves nothing", async () => {
    const user = userEvent.setup();
    await openFollowing();
    await user.click(screen.getByRole("button", { name: "Contents" }));
    await user.click(screen.getByTestId("doc"));
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(shown()).toBe("5");
    expect(harness.state.follow).toBe(true);
  });
});

describe("page box", () => {
  async function open() {
    const user = userEvent.setup();
    await openFollowing();
    await user.click(screen.getByRole("button", { name: "Go to page" }));
    const panel = screen.getByRole("dialog", { name: "Go to page" });
    const input = within(panel).getByRole("textbox", { name: "Page" });
    expect(input).toHaveFocus();
    return { user, panel, input };
  }

  it("reads a number as a printed page when the document has printed pages, and goes there", async () => {
    material.page_label_runs = [[1, 20, 100]];
    const { user, input } = await open();
    await user.type(input, "109{Enter}");

    await waitFor(() => expect(shown()).toBe("9"));
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(harness.state.follow).toBe(false);
  });

  it("reads a number that is not a printed page as a PDF page", async () => {
    material.page_label_runs = [[1, 20, 100]];
    const { user, input } = await open();
    await user.type(input, "7{Enter}");

    await waitFor(() => expect(shown()).toBe("7"));
    expect(harness.state.follow).toBe(false);
  });

  it("reads a number as a PDF page when the document has no printed pages", async () => {
    const { user, panel, input } = await open();
    expect(panel).toHaveTextContent("A page number from 1 to 20.");
    await user.type(input, "12");
    await user.click(within(panel).getByRole("button", { name: "Go" }));

    await waitFor(() => expect(shown()).toBe("12"));
    expect(harness.state.follow).toBe(false);
  });

  it("reads #N as PDF page N even when N is also a printed page", async () => {
    material.page_label_runs = [[3, 20, -2]];
    const { user, panel, input } = await open();
    expect(panel).toHaveTextContent("Use # for a PDF page, as in #5.");
    // Printed 9 is PDF page 11; "#9" is PDF page 9.
    await user.type(input, "#9{Enter}");

    await waitFor(() => expect(shown()).toBe("9"));
    expect(harness.state.follow).toBe(false);
  });

  it("lists both choices when a printed number is used twice, and goes to the chosen one", async () => {
    material.page_label_runs = [
      [1, 10, 0],
      [11, 20, -10],
    ];
    const { user, panel, input } = await open();
    await user.type(input, "5{Enter}");

    expect(shown()).toBe("5");
    expect(harness.state.follow).toBe(true);
    expect(panel).toHaveTextContent("Page 5 is printed more than once. Which one?");
    const choices = within(panel).getAllByRole("button", { name: /^PDF page/ });
    // Each says where it is: the section its page falls in.
    expect(choices.map((choice) => choice.textContent)).toEqual([
      "PDF page 5Chapter 1",
      "PDF page 15Part II",
    ]);

    await user.click(choices[1]);
    await waitFor(() => expect(shown()).toBe("15"));
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(harness.state.follow).toBe(false);
  });

  it("says a page out of range does not exist, and moves nothing", async () => {
    const { user, panel, input } = await open();
    await user.type(input, "99{Enter}");

    expect(within(panel).getByRole("alert")).toHaveTextContent(
      "There is no page 99 in this document. PDF pages run from 1 to 20.",
    );
    expect(shown()).toBe("5");
    expect(harness.state.follow).toBe(true);
    expect(screen.getByRole("dialog", { name: "Go to page" })).toBeTruthy();

    // Typing again clears the message.
    await user.type(input, "1");
    expect(within(panel).queryByRole("alert")).toBeNull();
  });

  it("asks for a number when what was typed is not one, and moves nothing", async () => {
    const { user, panel, input } = await open();
    await user.type(input, "chapter two{Enter}");

    expect(within(panel).getByRole("alert")).toHaveTextContent(
      "Type a page number, or # and a PDF page number.",
    );
    expect(shown()).toBe("5");
    expect(harness.state.follow).toBe(true);
  });

  it("is not offered for a document that is not paged, though its contents still are", async () => {
    material.unit = "section";
    await openFollowing();
    expect(screen.queryByRole("button", { name: "Go to page" })).toBeNull();
    expect(screen.getByRole("button", { name: "Contents" })).toBeTruthy();
  });

  it("opens one panel at a time", async () => {
    const user = userEvent.setup();
    await openFollowing();
    await user.click(screen.getByRole("button", { name: "Contents" }));
    await user.click(screen.getByRole("button", { name: "Go to page" }));
    expect(screen.queryByRole("dialog", { name: "Contents" })).toBeNull();
    expect(screen.getByRole("dialog", { name: "Go to page" })).toBeTruthy();
  });
});
