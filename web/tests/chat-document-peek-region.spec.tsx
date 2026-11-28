import { act, cleanup, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const pdf = vi.hoisted(() => ({
  renders: [] as Array<{ resolve: () => void; reject: (error: Error) => void }>,
}));

// One document per material, a canvas render the test settles by hand, and a
// text layer that always builds (so only the canvas decides).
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
        promise: Promise.resolve({ getPage: async () => page }),
      }),
      TextLayer: class {
        async render() {}
        cancel() {}
      },
    }),
  };
});
vi.mock("react-i18next", () => ({ useTranslation: () => ({ t: (k: string) => k }) }));

import DocumentPeekRegion from "@/components/chat/home/DocumentPeekRegion";

let material = 0;

beforeEach(() => {
  pdf.renders = [];
  // A fresh material per test: the region shares loaded documents by id.
  material += 1;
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
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

const located: Array<[number, number, number, number]> = [[0.12, 0.4, 0.82, 0.43]];

function renderRegion(onUnavailable = vi.fn()) {
  const view = render(
    <DocumentPeekRegion
      materialId={`peek-${material}`}
      locator={3}
      quote="the passage"
      located={located}
      emphasis="highlight"
      onUnavailable={onUnavailable}
      onOpen={vi.fn()}
    />,
  );
  return { ...view, onUnavailable };
}

describe("document peek region", () => {
  it("keeps its placeholder, and no mark, until the page has painted", async () => {
    const { container } = renderRegion();
    await waitFor(() => expect(pdf.renders).toHaveLength(1));
    // The page is rendering underneath: no highlight boxes on a blank sheet.
    expect(container.querySelector(".dt-reader-flash")).toBeNull();
    expect(screen.getByTestId("peek-placeholder")).toBeTruthy();
    await act(async () => pdf.renders[0].resolve());
    await waitFor(() => expect(container.querySelector(".dt-reader-flash")).not.toBeNull());
    expect(screen.queryByTestId("peek-placeholder")).toBeNull();
  });

  it("falls back to the quote when only the canvas fails", async () => {
    const { container, onUnavailable } = renderRegion();
    await waitFor(() => expect(pdf.renders).toHaveLength(1));
    await act(async () => pdf.renders[0].reject(new Error("draw failed")));
    await waitFor(() => expect(onUnavailable).toHaveBeenCalledTimes(1));
    expect(container.querySelector(".dt-reader-flash")).toBeNull();
  });
});
