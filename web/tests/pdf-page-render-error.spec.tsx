import { cleanup, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { PdfPage } from "@/components/reading/PdfPage";
import type { PdfDocument } from "@/lib/pdfjs-loader";

vi.mock("@/lib/pdfjs-loader", () => ({
  outputScale: () => 1,
  loadPdfjs: async () => ({
    TextLayer: class {
      async render() {
        throw new Error("text layer failed");
      }
      cancel() {}
    },
  }),
}));
vi.mock("react-i18next", () => ({ useTranslation: () => ({ t: (k: string) => k }) }));
afterEach(cleanup);

const page = (draws: boolean) => ({
  getViewport: ({ scale }: { scale: number }) => ({ width: 600 * scale, height: 800 * scale }),
  render: () => ({
    promise: draws ? Promise.resolve() : Promise.reject(new Error("draw failed")),
    cancel: () => undefined,
  }),
  getTextContent: async () => ({ items: [] }),
});
const docOf = (draws: boolean) => ({ getPage: async () => page(draws) }) as unknown as PdfDocument;

describe("PdfPage onRenderError", () => {
  it("fires once when both the canvas and the text layer fail", async () => {
    const onRenderError = vi.fn();
    render(
      <PdfPage doc={docOf(false)} locator={1} width={300} fallbackRatio={1.4} active annotations={[]} onRenderError={onRenderError} />,
    );
    await waitFor(() => expect(onRenderError).toHaveBeenCalledTimes(1));
    // The failed state has been painted: no state update is left in flight.
    await screen.findByText("This page could not be rendered.");
    expect(onRenderError).toHaveBeenCalledTimes(1);
  });

  it("stays quiet when the canvas still draws", async () => {
    const onRenderError = vi.fn();
    const { container } = render(
      <PdfPage doc={docOf(true)} locator={1} width={300} fallbackRatio={1.4} active annotations={[]} onRenderError={onRenderError} />,
    );
    // The measured aspect ratio (800/600) lands once the page has loaded.
    await waitFor(() =>
      expect(container.querySelector<HTMLElement>("[data-reader-unit]")?.style.height).toBe("400px"),
    );
    cleanup();
    expect(onRenderError).not.toHaveBeenCalled();
  });
});
