import { useEffect, useReducer } from "react";
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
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

const material = {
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
  position: null as null | Promise<{ locator: number; source_anchor: string }>,
  onDraw: null as unknown,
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
    onDraw,
  }: {
    jump: JumpRequest | null;
    onUserNavigate?: () => void;
    onDraw?: unknown;
  }) => {
    view.jumps.push(jump);
    view.navigate = onUserNavigate ?? null;
    view.onDraw = onDraw ?? null;
    return <div data-testid="doc" data-locator={jump?.locator ?? ""} />;
  },
}));

vi.mock("@/components/reading/AnnotationList", () => ({ AnnotationList: () => null }));

import ChatDocumentStage from "@/components/chat/home/ChatDocumentStage";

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
    emphasis: "underline",
    zoom: "passage",
    presentation: "focused",
  },
});

describe("chat document stage (guided reader)", () => {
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

    act(() => harness.dispatch(goto(9)));
    // The viewport stays where the user put it.
    expect(screen.getByTestId("doc").dataset.locator).toBe("5");

    fireEvent.click(screen.getByRole("button", { name: "Follow" }));
    await waitFor(() =>
      expect(screen.getByTestId("doc").dataset.locator).toBe("9"),
    );
    expect(harness.state.follow).toBe(true);
    expect(screen.queryByRole("button", { name: "Follow" })).toBeNull();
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
