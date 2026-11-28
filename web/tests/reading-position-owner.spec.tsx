import { act, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { JumpRequest } from "@/components/reading/PdfDocumentView";

import { initI18n } from "@/i18n/init";

initI18n("en");

/**
 * Who writes the reading position (living document, F2 rule 4). The views
 * are stubbed down to "report the page on screen" and "the user moved"; the
 * pane decides what is saved.
 */
const view = vi.hoisted(() => ({
  locate: null as null | ((locator: number) => void),
  navigate: null as null | (() => void),
}));

const pdf = (id: string) => ({
  material_id: id,
  title: `Book ${id}`,
  filename: `${id}.pdf`,
  unit: "page",
  mime: "application/pdf",
  render_mode: "raw",
  has_raw_view: true,
  unit_count: 40,
  unit_refs: [],
});

const reading = vi.hoisted(() => ({
  material: null as null | Record<string, unknown>,
}));

const api = vi.hoisted(() => ({
  saveReadingPosition: vi.fn(async () => undefined),
}));

vi.mock("@/lib/reading-api", async (importOriginal) => ({
  ...(await importOriginal<Record<string, unknown>>()),
  ...api,
  fetchExport: vi.fn(),
  getMaterial: vi.fn(async () => null),
  getReadingPosition: vi.fn(async () => ({ locator: 1, source_anchor: "" })),
  listReadingExtensions: vi.fn(async () => []),
}));

vi.mock("@/lib/auth", () => ({ fetchAuthStatus: vi.fn(async () => null) }));

vi.mock("@/components/reading/PdfDocumentView", () => ({
  PdfDocumentView: ({
    jump,
    onVisibleLocatorChange,
    onUserNavigate,
  }: {
    jump: JumpRequest | null;
    onVisibleLocatorChange: (locator: number) => void;
    onUserNavigate?: () => void;
  }) => {
    view.locate = onVisibleLocatorChange;
    view.navigate = onUserNavigate ?? null;
    return <div data-testid="doc" data-locator={jump?.locator ?? ""} />;
  },
}));

vi.mock("@/components/reading/TextUnitView", () => ({
  TextUnitView: ({
    onVisibleLocatorChange,
    onUserNavigate,
  }: {
    onVisibleLocatorChange: (locator: number) => void;
    onUserNavigate?: () => void;
  }) => {
    view.locate = onVisibleLocatorChange;
    view.navigate = onUserNavigate ?? null;
    return <div data-testid="text" />;
  },
  unitLabel: () => "page",
}));

vi.mock("@/components/reading/AnnotationList", () => ({ AnnotationList: () => null }));

vi.mock("@/context/ReadingContext", () => ({
  useReading: () => ({
    material: reading.material,
    annotations: [],
    loading: false,
    error: "",
    openMaterial: vi.fn(),
    closeMaterial: vi.fn(),
    saveMark: vi.fn(),
    removeMark: vi.fn(),
    mergeMark: vi.fn(),
    dismissError: vi.fn(),
    setError: vi.fn(),
    reportViewport: vi.fn(),
  }),
}));

const { ReaderPane } = await import("@/components/reading/ReaderPane");

/** Past the pane's 400 ms debounce. */
const settle = () =>
  act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 450));
  });

const saved = () =>
  api.saveReadingPosition.mock.calls.map((call) => {
    const [materialId, body] = call as unknown as [string, { locator: number }];
    return [materialId, body.locator];
  });

function guided(materialId: string, onUserNavigate = vi.fn()) {
  return { materialId, follow: true, onFollowChange: vi.fn(), onUserNavigate };
}

beforeEach(() => {
  api.saveReadingPosition.mockClear();
  view.locate = null;
  view.navigate = null;
  reading.material = pdf("m1");
});

describe("reading position in the Reading workspace (not guided)", () => {
  it("is saved on every visible page change, as before", async () => {
    render(<ReaderPane onClose={() => undefined} />);
    await waitFor(() => expect(view.locate).not.toBeNull());
    act(() => view.locate?.(4));
    await settle();
    expect(saved()).toEqual([["m1", 4]]);
  });
});

describe("reading position in chat (guided): the agent never writes it", () => {
  it("an agent jump is not saved; the user's own move is", async () => {
    const onUserNavigate = vi.fn();
    const { rerender } = render(
      <ReaderPane
        onClose={() => undefined}
        sessionId={null}
        guided={guided("m1", onUserNavigate)}
        externalJump={{ locator: 6, nonce: 1 }}
      />,
    );
    await waitFor(() => expect(screen.getByTestId("doc").dataset.locator).toBe("6"));
    act(() => view.locate?.(6));
    await settle();
    expect(saved()).toEqual([]);

    // The user scrolls on: theirs to keep, and the agent learns they took over.
    act(() => view.navigate?.());
    expect(onUserNavigate).toHaveBeenCalledTimes(1);
    act(() => view.locate?.(8));
    await settle();
    expect(saved()).toEqual([["m1", 8]]);

    // Following again: the agent's next jump is not saved either.
    rerender(
      <ReaderPane
        onClose={() => undefined}
        sessionId={null}
        guided={guided("m1", onUserNavigate)}
        externalJump={{ locator: 12, nonce: 2 }}
      />,
    );
    await waitFor(() => expect(screen.getByTestId("doc").dataset.locator).toBe("12"));
    act(() => view.locate?.(12));
    await settle();
    expect(saved()).toEqual([["m1", 8]]);
  });

  it("an agent jump right after a user move does not cancel the user's save", async () => {
    const props = { onClose: () => undefined, sessionId: null, guided: guided("m1") };
    const { rerender } = render(<ReaderPane {...props} externalJump={{ locator: 6, nonce: 1 }} />);
    await waitFor(() => expect(screen.getByTestId("doc").dataset.locator).toBe("6"));
    act(() => view.navigate?.());
    act(() => view.locate?.(8));
    rerender(<ReaderPane {...props} externalJump={{ locator: 20, nonce: 2 }} />);
    await waitFor(() => expect(screen.getByTestId("doc").dataset.locator).toBe("20"));
    act(() => view.locate?.(20));
    await settle();
    expect(saved()).toEqual([["m1", 8]]);
  });

  it("a user move on one document does not let another document's first page through", async () => {
    const { rerender } = render(
      <ReaderPane onClose={() => undefined} sessionId={null} guided={guided("m1")} />,
    );
    await waitFor(() => expect(view.navigate).not.toBeNull());
    act(() => view.navigate?.());
    act(() => view.locate?.(3));
    await settle();
    expect(saved()).toEqual([["m1", 3]]);

    // Follow releases a held goto to another document: it opens, and its view
    // reports page 1 before the agent's target lands.
    reading.material = pdf("m2");
    rerender(<ReaderPane onClose={() => undefined} sessionId={null} guided={guided("m2")} />);
    act(() => view.locate?.(1));
    await settle();
    expect(saved()).toEqual([["m1", 3]]);
  });

  it("Previous / Next in a text material is the user's move", async () => {
    reading.material = { ...pdf("t1"), has_raw_view: false, render_mode: "text", unit: "section" };
    render(
      <ReaderPane
        onClose={() => undefined}
        sessionId={null}
        guided={guided("t1")}
        externalJump={{ locator: 2, nonce: 1 }}
      />,
    );
    await waitFor(() => expect(view.navigate).not.toBeNull());
    act(() => view.locate?.(2));
    await settle();
    expect(saved()).toEqual([]);
    act(() => view.navigate?.());
    act(() => view.locate?.(3));
    await settle();
    expect(saved()).toEqual([["t1", 3]]);
  });
});
