import { act, cleanup, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { PAINT_SETTLE_FALLBACK_MS, PdfPage } from "@/components/reading/PdfPage";
import type { PdfDocument } from "@/lib/pdfjs-loader";

// The text layer always builds: these cases are about the canvas alone.
vi.mock("@/lib/pdfjs-loader", () => ({
  outputScale: () => 1,
  loadPdfjs: async () => ({
    TextLayer: class {
      async render() {}
      cancel() {}
    },
  }),
}));
vi.mock("react-i18next", () => ({ useTranslation: () => ({ t: (k: string) => k }) }));
afterEach(() => {
  cleanup();
  vi.useRealTimers();
});

/** A page whose canvas render settles only when the test says so. */
function deferredDoc() {
  const renders: Array<{ resolve: () => void; reject: (error: Error) => void }> = [];
  const page = {
    getViewport: ({ scale }: { scale: number }) => ({ width: 600 * scale, height: 800 * scale }),
    render: () => {
      let resolve!: () => void;
      let reject!: (error: Error) => void;
      const promise = new Promise<void>((res, rej) => {
        resolve = res;
        reject = rej;
      });
      renders.push({ resolve, reject });
      return { promise, cancel: () => undefined };
    },
    getTextContent: async () => ({ items: [] }),
  };
  const doc = { getPage: async () => page } as unknown as PdfDocument;
  return { doc, renders };
}

const RECTS: Array<[number, number, number, number]> = [[0.1, 0.4, 0.8, 0.43]];
const flashes = (container: HTMLElement) => container.querySelectorAll(".dt-reader-flash");

describe("PdfPage paints before it marks", () => {
  it("draws the flash only once the canvas has painted, and says so", async () => {
    const { doc, renders } = deferredDoc();
    const onRendered = vi.fn();
    const { container, rerender } = render(
      <PdfPage doc={doc} locator={1} width={300} fallbackRatio={1.4} active annotations={[]} flashRects={RECTS} onRendered={onRendered} />,
    );
    await waitFor(() => expect(renders).toHaveLength(1));
    // Rendering, nothing painted yet: no highlight on a blank page.
    expect(flashes(container)).toHaveLength(0);
    await act(async () => renders[0].resolve());
    await waitFor(() => expect(flashes(container)).toHaveLength(1));
    expect(onRendered).toHaveBeenCalledTimes(1);
    expect(onRendered).toHaveBeenLastCalledWith("canvas");

    // A new width clears and redraws the canvas: the mark waits again.
    rerender(
      <PdfPage doc={doc} locator={1} width={500} fallbackRatio={1.4} active annotations={[]} flashRects={RECTS} onRendered={onRendered} />,
    );
    expect(flashes(container)).toHaveLength(0);
    await waitFor(() => expect(renders).toHaveLength(2));
    await act(async () => renders[1].resolve());
    await waitFor(() => expect(flashes(container)).toHaveLength(1));
    expect(onRendered).toHaveBeenCalledTimes(2);
  });

  it("a canvas that fails reports the failure even when the text layer was built, and draws no mark", async () => {
    const { doc, renders } = deferredDoc();
    const onRenderError = vi.fn();
    const onRendered = vi.fn();
    const { container } = render(
      <PdfPage doc={doc} locator={1} width={300} fallbackRatio={1.4} active annotations={[]} flashRects={RECTS} onRenderError={onRenderError} onRendered={onRendered} />,
    );
    await waitFor(() => expect(renders).toHaveLength(1));
    await act(async () => renders[0].reject(new Error("draw failed")));
    await waitFor(() => expect(onRenderError).toHaveBeenCalledTimes(1));
    await screen.findByText("This page could not be rendered.");
    expect(flashes(container)).toHaveLength(0);
    expect(onRendered).not.toHaveBeenCalled();
  });

  it("a cancelled render is not a failure", async () => {
    const { doc, renders } = deferredDoc();
    const onRenderError = vi.fn();
    render(
      <PdfPage doc={doc} locator={1} width={300} fallbackRatio={1.4} active annotations={[]} onRenderError={onRenderError} />,
    );
    await waitFor(() => expect(renders).toHaveLength(1));
    const cancelled = Object.assign(new Error("cancelled"), { name: "RenderingCancelledException" });
    await act(async () => renders[0].reject(cancelled));
    await act(async () => {});
    expect(onRenderError).not.toHaveBeenCalled();
    expect(screen.queryByText("This page could not be rendered.")).toBeNull();
  });

  it("a render that never settles still shows the mark after a bound", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const { doc, renders } = deferredDoc();
    const onRendered = vi.fn();
    const { container } = render(
      <PdfPage doc={doc} locator={1} width={300} fallbackRatio={1.4} active annotations={[]} flashRects={RECTS} onRendered={onRendered} />,
    );
    await waitFor(() => expect(renders).toHaveLength(1));
    expect(flashes(container)).toHaveLength(0);
    await act(async () => {
      await vi.advanceTimersByTimeAsync(PAINT_SETTLE_FALLBACK_MS + 10);
    });
    expect(flashes(container)).toHaveLength(1);
    expect(onRendered).toHaveBeenCalledTimes(1);
  });

  it("says whether the paint came from the canvas or the bound, and tags the mark with its target", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const { doc, renders } = deferredDoc();
    const onRendered = vi.fn();
    const { container } = render(
      <PdfPage doc={doc} locator={1} width={300} fallbackRatio={1.4} active annotations={[]} flashRects={RECTS} flashTargetId="m@1#1:0-9" onRendered={onRendered} />,
    );
    await waitFor(() => expect(renders).toHaveLength(1));
    await act(async () => {
      await vi.advanceTimersByTimeAsync(PAINT_SETTLE_FALLBACK_MS + 10);
    });
    expect(onRendered.mock.calls).toEqual([["fallback"]]);
    expect((flashes(container)[0] as HTMLElement).dataset.targetId).toBe("m@1#1:0-9");
    // The canvas settles late: reported once more, as a real paint.
    await act(async () => renders[0].resolve());
    expect(onRendered.mock.calls).toEqual([["fallback"], ["canvas"]]);
    expect(flashes(container)).toHaveLength(1);
  });

  it("a page scrolled out of range is no longer painted when it comes back", async () => {
    const { doc, renders } = deferredDoc();
    const props = { doc, locator: 1, width: 300, fallbackRatio: 1.4, annotations: [], flashRects: RECTS };
    const { container, rerender } = render(<PdfPage {...props} active />);
    await waitFor(() => expect(renders).toHaveLength(1));
    await act(async () => renders[0].resolve());
    await waitFor(() => expect(flashes(container)).toHaveLength(1));
    rerender(<PdfPage {...props} active={false} />);
    rerender(<PdfPage {...props} active />);
    // Same size and document, but the bitmap was freed: wait for the redraw.
    expect(flashes(container)).toHaveLength(0);
    await waitFor(() => expect(renders).toHaveLength(2));
    await act(async () => renders[1].resolve());
    await waitFor(() => expect(flashes(container)).toHaveLength(1));
  });
});
