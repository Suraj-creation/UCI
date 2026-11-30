import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { initI18n } from "@/i18n/init";
import type { StreamEvent } from "@/features/chat/model/protocol";

initI18n("en");

const region = vi.hoisted(() => ({
  props: [] as Array<Record<string, unknown>>,
  fail: false,
}));

vi.mock("@/components/chat/home/DocumentPeekRegion", () => ({
  default: (props: Record<string, unknown>) => {
    region.props.push(props);
    if (region.fail) {
      // The document could not be opened: the card falls back to text.
      queueMicrotask(() => (props.onUnavailable as () => void)());
    }
    return <div data-testid="region" />;
  },
}));

import DocumentPeek from "@/components/chat/home/DocumentPeek";

const goto = (extra: Record<string, unknown> = {}): StreamEvent => ({
  type: "tool_result",
  source: "chat",
  stage: "responding",
  content: "",
  metadata: {
    tool_metadata: {
      reader_action: "goto",
      material_id: "abc12345",
      locator: 6,
      quote: "the exact sentence",
      verified: true,
      emphasis: "outline",
      material: { title: "Lecture notes", filename: "notes.pdf", kind: "pdf", unit_count: 30 },
      ...extra,
    },
  },
  session_id: "s",
  turn_id: "t",
  seq: 1,
  timestamp: 0,
});

describe("document peek card", () => {
  it("shows title, page label and quote, and draws the requested emphasis", async () => {
    region.props = [];
    const onOpen = vi.fn();
    render(<DocumentPeek event={goto()} locator={6} onOpen={onOpen} />);
    expect(screen.getByText("Lecture notes")).toBeTruthy();
    expect(screen.getByText("Page 6")).toBeTruthy();
    expect(screen.getByText("the exact sentence")).toBeTruthy();
    await waitFor(() => expect(screen.getByTestId("region")).toBeTruthy());
    expect(region.props.at(-1)).toMatchObject({ quote: "the exact sentence", emphasis: "outline" });
    // Rendering never opens anything; only the button does.
    expect(onOpen).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: /Open document/ }));
    expect(onOpen).toHaveBeenCalledWith(
      expect.objectContaining({ locator: 6, material_id: "abc12345" }),
      "focused",
    );
  });

  it("a printed page label leads, with the PDF page beside it", () => {
    render(
      <DocumentPeek event={goto({ locator: 276, page_label: "548" })} locator={276} onOpen={vi.fn()} />,
    );
    expect(screen.getByText("Page 548, PDF page 276")).toBeTruthy();
    expect(screen.queryByText("Page 276")).toBeNull();
    expect(screen.queryByText(/appears more than once/)).toBeNull();
  });

  it("without a label the header is unchanged", () => {
    render(<DocumentPeek event={goto({ locator: 276 })} locator={276} onOpen={vi.fn()} />);
    expect(screen.getByText("Page 276")).toBeTruthy();
    expect(screen.queryByText(/PDF page/)).toBeNull();
  });

  it("a repeated printed number is said plainly", () => {
    render(
      <DocumentPeek
        event={goto({ locator: 276, page_label: "548", page_label_also: [812] })}
        locator={276}
        onOpen={vi.fn()}
      />,
    );
    expect(
      screen.getByText("printed page 548 appears more than once in this file"),
    ).toBeTruthy();
  });

  it("an unverified passage says so and asks for no emphasis", async () => {
    region.props = [];
    render(
      <DocumentPeek event={goto({ verified: false, quote: "" })} locator={6} onOpen={vi.fn()} />,
    );
    expect(
      screen.getByText("The passage could not be pinpointed on this page."),
    ).toBeTruthy();
    await waitFor(() => expect(screen.getByTestId("region")).toBeTruthy());
    expect(region.props.at(-1)).toMatchObject({ quote: undefined, emphasis: undefined });
  });

  it("a bare jump to a page is not reported as a passage that failed", async () => {
    region.props = [];
    render(
      <DocumentPeek
        event={goto({ verified: false, quote: "", quote_given: false })}
        locator={6}
        onOpen={vi.fn()}
      />,
    );
    await waitFor(() => expect(screen.getByTestId("region")).toBeTruthy());
    expect(screen.queryByText("The passage could not be pinpointed on this page.")).toBeNull();
  });

  it("a quote that was given and did not verify still says so", async () => {
    region.props = [];
    render(
      <DocumentPeek
        event={goto({ verified: false, quote: "", quote_given: true })}
        locator={6}
        onOpen={vi.fn()}
      />,
    );
    await waitFor(() => expect(screen.getByTestId("region")).toBeTruthy());
    expect(screen.getByText("The passage could not be pinpointed on this page.")).toBeTruthy();
  });

  const anchor = (extra: Record<string, unknown> = {}) => ({
    anchor: {
      id: "abc12345:1:6:10-28",
      rects: [
        [0.1, 0.4, 0.8, 0.42],
        [0.1, 0.42, 0.5, 0.44],
      ],
      occurrence: 1,
      occurrences: 1,
      match: "exact",
      ...extra,
    },
  });

  /** The region reports its page painted from the canvas. */
  const painted = () =>
    act(() => (region.props.at(-1)?.onPaint as (paint: string) => void)("canvas"));

  it("a located passage is said once: grounding line, no visible quote", async () => {
    region.props = [];
    render(<DocumentPeek event={goto(anchor())} locator={6} onOpen={vi.fn()} />);
    await waitFor(() => expect(screen.getByTestId("region")).toBeTruthy());
    // Not said over a page that has not painted yet.
    expect(screen.queryByText("Found on this page")).toBeNull();
    painted();
    expect(screen.getByText("Found on this page")).toBeTruthy();
    expect(region.props.at(-1)).toMatchObject({
      located: [
        [0.1, 0.4, 0.8, 0.42],
        [0.1, 0.42, 0.5, 0.44],
      ],
    });
    // Present for assistive technology, not shown a second time.
    const quote = screen.getByText("the exact sentence");
    expect(quote.tagName).toBe("BLOCKQUOTE");
    expect(quote.className).toContain("sr-only");
  });

  it("an ambiguous passage says which match is marked, and where it continues", async () => {
    region.props = [];
    render(
      <DocumentPeek
        event={goto(
          anchor({
            occurrence: 2,
            occurrences: 3,
            continuation: { locator: 7, rects: [[0.1, 0.05, 0.5, 0.07]] },
          }),
        )}
        locator={6}
        onOpen={vi.fn()}
      />,
    );
    await waitFor(() => expect(screen.getByTestId("region")).toBeTruthy());
    painted();
    expect(
      screen.getByText("2 of 3 matches on this page · continues on page 7"),
    ).toBeTruthy();
    expect(screen.queryByText("Found on this page")).toBeNull();
  });

  it("without a located passage the quote stays visible and nothing claims a match", async () => {
    region.props = [];
    render(<DocumentPeek event={goto()} locator={6} onOpen={vi.fn()} />);
    const quote = screen.getByText("the exact sentence");
    expect(quote.className).not.toContain("sr-only");
    expect(screen.queryByText("Found on this page")).toBeNull();
    await waitFor(() => expect(screen.getByTestId("region")).toBeTruthy());
    expect(region.props.at(-1)?.located).toBeUndefined();
  });

  it("a located passage whose page fails to load shows the quote again", async () => {
    region.props = [];
    region.fail = true;
    try {
      render(<DocumentPeek event={goto(anchor())} locator={6} onOpen={vi.fn()} />);
      await waitFor(() =>
        expect(screen.getByText("the exact sentence").className).not.toContain("sr-only"),
      );
      expect(screen.queryByTestId("region")).toBeNull();
    } finally {
      region.fail = false;
    }
  });

  it("a non-PDF passage keeps the visible quote even when located", () => {
    render(
      <DocumentPeek
        event={goto({
          ...anchor(),
          material: { title: "Notes", filename: "notes.md", kind: "markdown", unit_count: 3 },
        })}
        locator={2}
        onOpen={vi.fn()}
      />,
    );
    expect(screen.getByText("the exact sentence").className).not.toContain("sr-only");
    expect(screen.queryByTestId("region")).toBeNull();
  });

  it("an invalid stored payload renders nothing", () => {
    const { container } = render(
      <DocumentPeek event={goto({ reader_action: "teleport" })} locator={6} onOpen={vi.fn()} />,
    );
    expect(container.textContent).toBe("");
  });
});
