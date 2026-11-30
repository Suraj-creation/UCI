import { act, cleanup, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi, type Mock } from "vitest";
import { initI18n } from "@/i18n/init";
import type { StreamEvent } from "@/features/chat/model/protocol";
import { PAINT_SETTLE_FALLBACK_MS } from "@/components/reading/PdfPage";
import { resetDrawReceipts } from "@/lib/reading-draw-receipts";

initI18n("en");

const pdf = vi.hoisted(() => ({
  renders: [] as Array<{ resolve: () => void; reject: (error: Error) => void }>,
  openFails: false,
}));

// The real card and region; only pdf.js is replaced, with a canvas render the
// test settles by hand (as in chat-document-peek-region.spec.tsx).
vi.mock("@/lib/pdfjs-loader", () => {
  const page = {
    getViewport: ({ scale }: { scale: number }) => ({ width: 600 * scale, height: 800 * scale }),
    render: () => {
      let resolve!: () => void;
      let reject!: (error: Error) => void;
      const promise = new Promise<void>((res, rej) => {
        resolve = res;
        reject = rej;
      });
      pdf.renders.push({ resolve, reject });
      return { promise, cancel: () => undefined };
    },
    getTextContent: async () => ({ items: [] }),
  };
  return {
    outputScale: () => 1,
    pdfjsWasmUrl: () => "/pdfjs/wasm/",
    loadPdfjs: async () => ({
      getDocument: () => ({
        destroy: async () => undefined,
        promise: pdf.openFails
          ? Promise.reject(new Error("aborted"))
          : Promise.resolve({ getPage: async () => page }),
      }),
      TextLayer: class {
        async render() {}
        cancel() {}
      },
    }),
  };
});

import DocumentPeek from "@/components/chat/home/DocumentPeek";

let material = 0;
let send: Mock<(body: string) => Promise<unknown>>;

beforeEach(() => {
  pdf.renders = [];
  pdf.openFails = false;
  material += 1;
  send = vi.fn(async (_body: string) => undefined as unknown);
  resetDrawReceipts(send);
  vi.stubGlobal(
    "ResizeObserver",
    class {
      observe() {}
      disconnect() {}
    },
  );
  vi.spyOn(HTMLElement.prototype, "clientWidth", "get").mockReturnValue(480);
});

afterEach(() => {
  cleanup();
  resetDrawReceipts();
  vi.useRealTimers();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

const TARGET = "m@1#3:10-28";

const goto = (extra: Record<string, unknown> = {}): StreamEvent => ({
  type: "tool_result",
  source: "chat",
  stage: "responding",
  content: "",
  metadata: {
    tool_metadata: {
      reader_action: "goto",
      material_id: `draw-${material}`,
      locator: 3,
      quote: "the exact sentence",
      verified: true,
      material: { title: "Notes", filename: "notes.pdf", kind: "pdf", unit_count: 5 },
      anchor: {
        id: TARGET,
        rects: [[0.12, 0.4, 0.82, 0.43]],
        occurrence: 1,
        occurrences: 1,
        match: "exact",
      },
      target_id: TARGET,
      ...extra,
    },
  },
  session_id: "sess-1",
  turn_id: "turn-1",
  seq: 4,
  timestamp: 0,
});

const card = (container: HTMLElement) => container.querySelector<HTMLElement>("figure")!;
const posts = () => send.mock.calls.map(([body]) => JSON.parse(body));

describe("document peek draw state", () => {
  it("says it is drawing until the canvas paints, then shows the found passage and posts drawn", async () => {
    const { container } = render(<DocumentPeek event={goto()} locator={3} onOpen={vi.fn()} />);
    expect(card(container).dataset.peekTargetId).toBe(TARGET);
    expect(card(container).dataset.peekState).toBe("drawing");
    expect(screen.getByText("Loading…")).toBeTruthy();
    expect(screen.queryByText("Found on this page")).toBeNull();
    await waitFor(() => expect(pdf.renders).toHaveLength(1));
    expect(send).not.toHaveBeenCalled();

    await act(async () => pdf.renders[0].resolve());
    await waitFor(() => expect(card(container).dataset.peekState).toBe("drawn"));
    expect(screen.getByText("Found on this page")).toBeTruthy();
    expect(screen.queryByText("Loading…")).toBeNull();
    const spans = container.querySelectorAll<HTMLElement>(".dt-reader-flash");
    expect(spans).toHaveLength(1);
    expect(spans[0].dataset.targetId).toBe(TARGET);
    // jsdom has no layout: the mark has no area, so it is drawn, not visible.
    await waitFor(() =>
      expect(posts()).toEqual([
        {
          session_id: "sess-1",
          turn_id: "turn-1",
          target_id: TARGET,
          surface: "peek",
          state: "drawn",
        },
      ]),
    );
  });

  it("a canvas that fails says the page could not be rendered and posts failed", async () => {
    const { container } = render(<DocumentPeek event={goto()} locator={3} onOpen={vi.fn()} />);
    await waitFor(() => expect(pdf.renders).toHaveLength(1));
    await act(async () => pdf.renders[0].reject(new Error("draw failed")));
    await waitFor(() => expect(card(container).dataset.peekState).toBe("not-drawn"));
    expect(screen.getByText("This page could not be rendered.")).toBeTruthy();
    expect(screen.queryByText("Found on this page")).toBeNull();
    await waitFor(() => expect(posts().map((post) => post.state)).toEqual(["failed"]));
  });

  it("a document that cannot be opened (an aborted request) is not drawn, and says so", async () => {
    pdf.openFails = true;
    const { container } = render(<DocumentPeek event={goto()} locator={3} onOpen={vi.fn()} />);
    await waitFor(() => expect(card(container).dataset.peekState).toBe("not-drawn"));
    expect(screen.getByText("This document could not be opened.")).toBeTruthy();
    await waitFor(() => expect(posts().map((post) => post.state)).toEqual(["failed"]));
  });

  it("a paint only presumed after the bound is not drawn, until the canvas really paints", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const { container } = render(<DocumentPeek event={goto()} locator={3} onOpen={vi.fn()} />);
    await waitFor(() => expect(pdf.renders).toHaveLength(1));
    await act(async () => {
      await vi.advanceTimersByTimeAsync(PAINT_SETTLE_FALLBACK_MS + 10);
    });
    expect(card(container).dataset.peekState).toBe("not-drawn");
    await act(async () => pdf.renders[0].resolve());
    await waitFor(() => expect(card(container).dataset.peekState).toBe("drawn"));
    await waitFor(() => expect(posts().map((post) => post.state)).toEqual(["failed", "drawn"]));
  });

  it("uses the anchor id when the event predates target_id", async () => {
    const { container } = render(
      <DocumentPeek event={goto({ target_id: undefined })} locator={3} onOpen={vi.fn()} />,
    );
    expect(card(container).dataset.peekTargetId).toBe(TARGET);
  });

  it("text grounding (no located passage) has no target and posts nothing", async () => {
    const { container } = render(
      <DocumentPeek event={goto({ anchor: undefined, grounding: "text" })} locator={3} onOpen={vi.fn()} />,
    );
    expect(card(container).dataset.peekTargetId).toBeUndefined();
    await waitFor(() => expect(pdf.renders).toHaveLength(1));
    await act(async () => pdf.renders[0].resolve());
    await waitFor(() => expect(card(container).dataset.peekState).toBe("drawn"));
    expect(screen.queryByText("Found on this page")).toBeNull();
    await act(async () => {});
    expect(send).not.toHaveBeenCalled();
  });

  it("posts nothing on a chat the server has not named yet", async () => {
    const event = { ...goto(), session_id: undefined };
    const { container } = render(<DocumentPeek event={event} locator={3} onOpen={vi.fn()} />);
    await waitFor(() => expect(pdf.renders).toHaveLength(1));
    await act(async () => pdf.renders[0].resolve());
    await waitFor(() => expect(card(container).dataset.peekState).toBe("drawn"));
    expect(send).not.toHaveBeenCalled();
  });
});
