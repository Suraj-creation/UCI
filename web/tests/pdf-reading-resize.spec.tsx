import { act, fireEvent, render, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  PdfDocumentView,
  type PdfDocumentViewProps,
} from "@/components/reading/PdfDocumentView";

const pdf = vi.hoisted(() => ({ ratios: new Map<number, number>() }));

// Keep both reader components real; only the PDF decoding/painting boundary is
// replaced. Page heights still come from PdfPage's measured aspect ratios.
vi.mock("@/lib/pdfjs-loader", () => ({
  outputScale: () => 1,
  pdfjsWasmUrl: () => "/pdfjs/wasm/",
  loadPdfjs: async () => ({
    getDocument: () => ({
      destroy: async () => undefined,
      promise: Promise.resolve({
        getPage: async (locator: number) => ({
          getViewport: ({ scale }: { scale: number }) => ({
            width: 600 * scale,
            height: 600 * (pdf.ratios.get(locator) ?? 1.414) * scale,
          }),
          render: () => ({
            promise: Promise.resolve(),
            cancel: () => undefined,
          }),
          getTextContent: async () => ({ items: [] }),
        }),
      }),
    }),
    TextLayer: class {
      async render() {}
      cancel() {}
    },
  }),
}));

vi.mock("react-i18next", () => {
  const t = (key: string) => key;
  return { useTranslation: () => ({ t }) };
});

const GAP = 16;
const ROOT_TOP = 80;
let containerWidth: number;
let viewportHeight: number;
let resizeCallbacks: Set<() => void>;

function pageTop(page: HTMLElement): number {
  let top = GAP;
  for (
    let sibling = page.previousElementSibling;
    sibling;
    sibling = sibling.previousElementSibling
  ) {
    top += Number.parseFloat((sibling as HTMLElement).style.height) + GAP;
  }
  return top;
}

function pageAt(root: HTMLElement, locator: number): HTMLElement {
  const page = root.querySelector<HTMLElement>(
    `[data-reader-unit="${locator}"]`,
  );
  if (!page) throw new Error(`Page ${locator} is missing`);
  return page;
}

function positionWithin(root: HTMLElement, locator: number): number {
  const page = pageAt(root, locator);
  return (
    (root.scrollTop - pageTop(page)) / Number.parseFloat(page.style.height)
  );
}

async function resize(width: number): Promise<void> {
  await act(async () => {
    containerWidth = width;
    for (const notify of resizeCallbacks) notify();
  });
}

async function openReader(overrides: Partial<PdfDocumentViewProps> = {}) {
  const onVisibleLocatorChange = vi.fn();
  const props: PdfDocumentViewProps = {
    materialId: "resize-pdf",
    unitCount: 160,
    annotations: [],
    jump: null,
    onSelection: vi.fn(),
    onVisibleLocatorChange,
    ...overrides,
  };
  const view = render(<PdfDocumentView {...props} />);
  const root = view.container.querySelector<HTMLElement>(".dt-reader-scroll")!;
  let scrollTop = 0;
  // jsdom supplies no layout. Model the browser's stacking and scroll clamp
  // from the real page elements/styles, without stubbing either component.
  Object.defineProperty(root, "scrollTop", {
    configurable: true,
    get: () => scrollTop,
    set: (value: number) => {
      const pages = root.querySelectorAll<HTMLElement>("[data-reader-unit]");
      const last = pages[pages.length - 1];
      const contentHeight = last
        ? pageTop(last) + Number.parseFloat(last.style.height) + GAP
        : viewportHeight;
      scrollTop = Math.max(0, Math.min(value, contentHeight - viewportHeight));
    },
  });
  await waitFor(() => expect(pageAt(root, 1).style.width).toBe("600px"));
  await act(async () => {});
  return { ...view, root, props, onVisibleLocatorChange };
}

async function scrollTo(root: HTMLElement, locator: number, fraction = 0.3) {
  const page = pageAt(root, locator);
  root.scrollTop =
    pageTop(page) + Number.parseFloat(page.style.height) * fraction;
  await act(async () => {
    fireEvent.scroll(root);
    await new Promise<void>((resolve) =>
      window.requestAnimationFrame(() => resolve()),
    );
  });
}

beforeEach(() => {
  containerWidth = 648;
  viewportHeight = 500;
  resizeCallbacks = new Set();
  pdf.ratios.clear();
  vi.stubGlobal(
    "ResizeObserver",
    class {
      constructor(private readonly callback: () => void) {}
      observe() {
        resizeCallbacks.add(this.callback);
      }
      disconnect() {
        resizeCallbacks.delete(this.callback);
      }
    },
  );
  vi.spyOn(HTMLElement.prototype, "clientWidth", "get").mockImplementation(
    function (this: HTMLElement) {
      return this.classList.contains("dt-reader-scroll") ? containerWidth : 0;
    },
  );
  vi.spyOn(HTMLElement.prototype, "getBoundingClientRect").mockImplementation(
    function (this: HTMLElement) {
      if (this.classList.contains("dt-reader-scroll")) {
        return new DOMRect(120, ROOT_TOP, containerWidth, viewportHeight);
      }
      if (this.dataset.readerUnit) {
        const root = this.closest<HTMLElement>(".dt-reader-scroll")!;
        return new DOMRect(
          144,
          ROOT_TOP + pageTop(this) - root.scrollTop,
          Number.parseFloat(this.style.width),
          Number.parseFloat(this.style.height),
        );
      }
      return new DOMRect();
    },
  );
});

afterEach(() => vi.unstubAllGlobals());

describe("PDF reading position during layout changes", () => {
  it("keeps page 99 and its within-page position when the sidebar closes and reopens", async () => {
    const { root, onVisibleLocatorChange } = await openReader();
    await scrollTo(root, 99);
    expect(onVisibleLocatorChange).toHaveBeenLastCalledWith(99);
    onVisibleLocatorChange.mockClear();

    await resize(1098);
    expect(pageAt(root, 99).style.width).toBe("1050px");
    expect(positionWithin(root, 99)).toBeCloseTo(0.3, 5);
    await resize(648);
    expect(positionWithin(root, 99)).toBeCloseTo(0.3, 5);
    expect(
      onVisibleLocatorChange.mock.calls.every(([locator]) => locator === 99),
    ).toBe(true);
  });

  it("uses the latest user scroll as the anchor during successive window resizes", async () => {
    const { root } = await openReader();
    await scrollTo(root, 99, 0.4);
    for (const width of [848, 1048, 748, 548, 648]) {
      await resize(width);
      expect(positionWithin(root, 99)).toBeCloseTo(0.4, 5);
    }
    await scrollTo(root, 120, 0.25);
    await resize(998);
    expect(positionWithin(root, 120)).toBeCloseTo(0.25, 5);
  });

  it("preserves the anchor across coalesced resize notifications and a cancelled resize", async () => {
    const { root } = await openReader();
    await scrollTo(root, 99);
    await act(async () => {
      containerWidth = 1098;
      for (const notify of resizeCallbacks) notify();
      containerWidth = 848;
      for (const notify of resizeCallbacks) notify();
    });
    expect(positionWithin(root, 99)).toBeCloseTo(0.3, 5);
    await act(async () => {
      containerWidth = 1098;
      for (const notify of resizeCallbacks) notify();
      containerWidth = 848;
      for (const notify of resizeCallbacks) notify();
    });
    await scrollTo(root, 120, 0.2);
    await resize(648);
    expect(positionWithin(root, 120)).toBeCloseTo(0.2, 5);
  });

  it("preserves page-top padding and handles mixed measured page heights", async () => {
    pdf.ratios.set(2, 0.75);
    pdf.ratios.set(99, 1.8);
    const { root } = await openReader();
    expect(root.scrollTop).toBe(0);
    await resize(1098);
    expect(root.scrollTop).toBe(0);
    await scrollTo(root, 99);
    await waitFor(() => expect(pageAt(root, 99).style.height).toBe("1890px"));
    await scrollTo(root, 99, 0.2);
    await resize(648);
    expect(positionWithin(root, 99)).toBeCloseTo(0.2, 5);
  });

  it("allows an explicit page jump after a resize and anchors subsequent resizes there", async () => {
    const view = await openReader();
    await scrollTo(view.root, 99);
    await resize(1098);
    view.rerender(
      <PdfDocumentView {...view.props} jump={{ locator: 120, nonce: 1 }} />,
    );
    await waitFor(() =>
      expect(pageAt(view.root, 120).getBoundingClientRect().top).toBe(
        ROOT_TOP + GAP,
      ),
    );
    await resize(648);
    expect(pageAt(view.root, 120).getBoundingClientRect().top).toBe(
      ROOT_TOP + GAP,
    );
  });

  it("clamps restoration at the document end", async () => {
    const { root } = await openReader();
    await scrollTo(root, 160, 0.6);
    await resize(348);
    const lastRect = pageAt(root, 160).getBoundingClientRect();
    expect(lastRect.top).toBeLessThan(ROOT_TOP + viewportHeight);
    expect(lastRect.bottom + GAP).toBeCloseTo(ROOT_TOP + viewportHeight, 5);
  });
});

describe("PDF zoom and manual control (living document)", () => {
  it("zoom buttons change the page width, keep the position, and count as the user taking over", async () => {
    const onUserNavigate = vi.fn();
    const { root, getByRole } = await openReader({ onUserNavigate });
    await scrollTo(root, 99, 0.3);
    await act(async () => {
      fireEvent.click(getByRole("button", { name: "Zoom in" }));
    });
    expect(onUserNavigate).toHaveBeenCalledTimes(1);
    expect(pageAt(root, 99).style.width).toBe("750px");
    expect(positionWithin(root, 99)).toBeCloseTo(0.3, 5);
    await act(async () => {
      fireEvent.click(getByRole("button", { name: "Fit width" }));
    });
    expect(pageAt(root, 99).style.width).toBe("600px");
    expect(positionWithin(root, 99)).toBeCloseTo(0.3, 5);
  });

  it("wheel and scrollbar input report the user; programmatic jumps and resizes do not", async () => {
    const onUserNavigate = vi.fn();
    const view = await openReader({ onUserNavigate });
    view.rerender(
      <PdfDocumentView
        {...view.props}
        onUserNavigate={onUserNavigate}
        jump={{ locator: 40, nonce: 1 }}
      />,
    );
    await waitFor(() =>
      expect(pageAt(view.root, 40).getBoundingClientRect().top).toBe(ROOT_TOP + GAP),
    );
    await resize(848);
    expect(onUserNavigate).not.toHaveBeenCalled();
    // Wheel right after a jump is momentum, not the user (quiet window).
    fireEvent.wheel(view.root);
    expect(onUserNavigate).not.toHaveBeenCalled();
    const now = performance.now();
    vi.spyOn(performance, "now").mockReturnValue(now + 5_000);
    fireEvent.wheel(view.root);
    expect(onUserNavigate).toHaveBeenCalledTimes(1);
    vi.spyOn(HTMLElement.prototype, "clientHeight", "get").mockImplementation(
      function (this: HTMLElement) {
        return this.classList.contains("dt-reader-scroll") ? viewportHeight : 0;
      },
    );
    // A click on the desk around the pages is not navigation...
    fireEvent.pointerDown(view.root, { clientX: 300, clientY: 200 });
    expect(onUserNavigate).toHaveBeenCalledTimes(1);
    // ...a press in the scrollbar gutter is.
    fireEvent.pointerDown(view.root, { clientX: 120 + 848 + 4, clientY: 200 });
    expect(onUserNavigate).toHaveBeenCalledTimes(2);
  });

  it("a fit_page jump sizes the page to the viewport height and lands on it", async () => {
    const view = await openReader();
    view.rerender(
      <PdfDocumentView
        {...view.props}
        jump={{ locator: 30, nonce: 2, zoom: "fit_page" }}
      />,
    );
    // jsdom has no clientHeight, so fit-page bottoms out at the minimum width.
    await waitFor(() => expect(pageAt(view.root, 30).style.width).toBe("160px"));
    await waitFor(() =>
      expect(pageAt(view.root, 30).getBoundingClientRect().top).toBe(ROOT_TOP + GAP),
    );
  });

  it("a user zoom survives a narrower panel (only an agent passage zoom is dropped)", async () => {
    const { root, getByRole } = await openReader();
    await act(async () => {
      fireEvent.click(getByRole("button", { name: "Zoom in" }));
    });
    expect(pageAt(root, 1).style.width).toBe("750px");
    // Workspace to focused: the scroller narrows.
    await resize(448);
    expect(pageAt(root, 1).style.width).toBe("500px");
  });
});

describe("re-revealing the passage after a layout change (living document)", () => {
  const RECTS: Array<[number, number, number, number]> = [[0.1, 0.4, 0.8, 0.43]];

  function withViewportHeight() {
    vi.spyOn(HTMLElement.prototype, "clientHeight", "get").mockImplementation(
      function (this: HTMLElement) {
        return this.classList.contains("dt-reader-scroll") ? viewportHeight : 0;
      },
    );
  }

  /** Whether the passage's rects on *locator* lie inside the scroller's viewport. */
  function passageInView(root: HTMLElement, locator: number): boolean {
    const rect = pageAt(root, locator).getBoundingClientRect();
    const top = rect.top + RECTS[0][1] * rect.height;
    const bottom = rect.top + RECTS[0][3] * rect.height;
    return top >= ROOT_TOP && bottom <= ROOT_TOP + viewportHeight;
  }

  async function jumpToPassage() {
    withViewportHeight();
    const view = await openReader();
    view.rerender(
      <PdfDocumentView
        {...view.props}
        jump={{ locator: 40, nonce: 1, verified: true, rects: RECTS }}
      />,
    );
    await waitFor(() =>
      expect(pageAt(view.root, 40).getBoundingClientRect().top).toBe(ROOT_TOP + GAP),
    );
    // Low on the page but comfortably visible: the jump itself does not move it.
    expect(passageInView(view.root, 40)).toBe(true);
    return view;
  }

  it("wide view and back never leave the jump's passage off screen", async () => {
    const view = await jumpToPassage();
    // Side panel to wide view: the page is set much larger, and the anchor
    // alone (which keeps the top line) would put the passage below the fold.
    await resize(1148);
    expect(pageAt(view.root, 40).style.width).toBe("1100px");
    expect(passageInView(view.root, 40)).toBe(true);
    await resize(448);
    expect(pageAt(view.root, 40).style.width).toBe("400px");
    expect(passageInView(view.root, 40)).toBe(true);
  });

  it("tags the jump's mark with its target id and reports the target page's paint", async () => {
    withViewportHeight();
    const onDraw = vi.fn();
    const view = await openReader({ onDraw });
    view.rerender(
      <PdfDocumentView
        {...view.props}
        onDraw={onDraw}
        jump={{ locator: 40, nonce: 1, verified: true, rects: RECTS, targetId: "m@1#40:5-30" }}
      />,
    );
    await waitFor(() =>
      expect(pageAt(view.root, 40).querySelectorAll(".dt-reader-flash")).toHaveLength(1),
    );
    const span = pageAt(view.root, 40).querySelector<HTMLElement>(".dt-reader-flash")!;
    expect(span.dataset.targetId).toBe("m@1#40:5-30");
    await waitFor(() =>
      expect(onDraw).toHaveBeenLastCalledWith({ targetId: "m@1#40:5-30", paint: "canvas" }),
    );
  });

  it("does not move a view the user has scrolled since the jump", async () => {
    const view = await jumpToPassage();
    const now = performance.now();
    const clock = vi.spyOn(performance, "now").mockReturnValue(now + 5_000);
    try {
      fireEvent.wheel(view.root);
      await resize(1148);
      // Anchored where the user was (the page top stays put), not pulled
      // back to the passage.
      expect(pageAt(view.root, 40).getBoundingClientRect().top).toBe(ROOT_TOP + GAP);
      expect(passageInView(view.root, 40)).toBe(false);
    } finally {
      clock.mockRestore();
    }
  });
});

