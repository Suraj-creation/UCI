import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { initI18n } from "@/i18n/init";

initI18n("en");

const device = vi.hoisted(() => ({ isMobile: false }));

vi.mock("@/hooks/useDevice", () => ({
  useDevice: () => ({
    device: device.isMobile ? "mobile" : "tablet",
    isMobile: device.isMobile,
    isTablet: !device.isMobile,
    isDesktop: false,
    isCompact: true,
  }),
}));

const { AnnotationPopover, popoverPosition } = await import(
  "@/components/reading/AnnotationPopover"
);

// Portalled frames live in `document.body`, outside the render container.
afterEach(cleanup);

const noop = () => undefined;

function renderPopover(overrides: Partial<Parameters<typeof AnnotationPopover>[0]> = {}) {
  const onDismiss = vi.fn();
  const props = {
    anchor: { x: 120, y: 200 },
    quote: "the slope of the line",
    onHighlight: noop,
    onUnderline: noop,
    onNote: noop,
    onCitation: noop,
    onAsk: noop,
    onDismiss,
    ...overrides,
  };
  const view = render(<AnnotationPopover {...props} />);
  return { onDismiss, ...view };
}

/** Five AI actions: three chips inline, two behind the ⋯ overflow. */
const aiActions = [1, 2, 3, 4, 5].map((n) => ({
  key: `a${n}`,
  label: `Action ${n}`,
  title: `Action ${n} in full`,
  onClick: noop,
}));

/**
 * #916, dictionary half: on a phone the selection panel — the panel a
 * long-press on a word summons, carrying explain and translate — is a
 * bottom card rather than an anchored popover. Short content sits at its
 * collapsed height; the expanded states cap and scroll; the handle closes
 * on a pull-down. Desktop keeps the anchored popover unchanged.
 */
describe("selection panel as a bottom card below 768px", () => {
  beforeEach(() => {
    device.isMobile = true;
  });

  it("docks to the bottom edge with safe-area padding and a collapsed body", () => {
    renderPopover({ aiActions });

    const sheet = screen.getByRole("dialog", { name: "Annotate selection" });
    expect(sheet.className).toContain("dt-reader-sheet");
    expect(sheet.className).toContain("bottom-0");
    expect(sheet.className).toContain("inset-x-0");
    // The home-indicator strip stays clear of the card's buttons.
    expect(sheet.className).toContain("pb-[calc(env(safe-area-inset-bottom)+10px)]");
    expect(document.body.querySelector('[data-scroll="short"]')).not.toBeNull();
    const body = document.body.querySelector('[data-scroll="short"]') as HTMLElement;
    // Short content collapses: nothing to scroll, no forced height.
    expect(body.className).not.toContain("overflow-y-auto");
    expect(body.className).not.toContain("max-h-");
    expect(screen.getByTestId("sheet-handle")).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Ask about this" }),
    ).toBeVisible();
  });

  it("switches the body to capped and scrollable for long content", async () => {
    const user = userEvent.setup();
    renderPopover({ aiActions });

    // Long content #1: the overflow list of extra AI actions.
    await user.click(screen.getByRole("button", { name: "More actions" }));
    let body = document.body.querySelector('[data-scroll]') as HTMLElement;
    expect(body.getAttribute("data-scroll")).toBe("long");
    expect(body.className).toContain("max-h-[60dvh]");
    expect(body.className).toContain("overflow-y-auto");
    expect(body.className).toContain("overscroll-contain");
    expect(within(body).getByRole("button", { name: "Action 4 in full" })).toBeVisible();

    // Long content #2: the note editor.
    await user.click(screen.getByRole("button", { name: "Add note" }));
    body = document.body.querySelector('[data-scroll]') as HTMLElement;
    expect(body.getAttribute("data-scroll")).toBe("long");
    expect(screen.getByPlaceholderText("Your note…")).toBeVisible();
  });

  it("closes on a pull-down of the handle, not on a nudge", () => {
    const { onDismiss } = renderPopover({ aiActions });
    const handle = screen.getByTestId("sheet-handle");

    // A nudge moves the card but keeps it open.
    fireEvent.pointerDown(handle, { pointerId: 3, clientY: 300 });
    fireEvent.pointerMove(handle, { pointerId: 3, clientY: 316 });
    fireEvent.pointerUp(handle, { pointerId: 3, clientY: 318 });
    expect(onDismiss).not.toHaveBeenCalled();

    // A pull past the threshold dismisses.
    fireEvent.pointerDown(handle, { pointerId: 4, clientY: 300 });
    fireEvent.pointerMove(handle, { pointerId: 4, clientY: 331 });
    fireEvent.pointerUp(handle, { pointerId: 4, clientY: 355 });
    expect(onDismiss).toHaveBeenCalledTimes(1);
  });

  it("still closes on Escape and on a tap outside", () => {
    const { onDismiss } = renderPopover({ aiActions });

    fireEvent.keyDown(document, { key: "Escape" });
    expect(onDismiss).toHaveBeenCalledTimes(1);

    fireEvent.pointerDown(document.body);
    expect(onDismiss).toHaveBeenCalledTimes(2);
  });
});

describe("selection panel above 768px (desktop regression)", () => {
  beforeEach(() => {
    device.isMobile = false;
  });

  it("stays the anchored popover, not a bottom card", () => {
    renderPopover({ aiActions });

    const popover = screen.getByRole("dialog", { name: "Annotate selection" });
    expect(popover.className).toContain("dt-reader-popover");
    expect(popover.className).not.toContain("dt-reader-sheet");
    expect(popover.className).not.toContain("bottom-0");
    // No sheet furniture on the desktop frame: no handle, no scroll region.
    expect(document.body.querySelector('[data-scroll]')).toBeNull();
    expect(document.body.querySelector('[data-testid="sheet-handle"]')).toBeNull();
    expect(screen.getByRole("button", { name: "Ask about this" })).toBeVisible();
  });

  it("dismisses when the page under it scrolls, not when its own content does", () => {
    // Portalled with window coordinates, the toolbar cannot follow a scrolled
    // reader; seen in the chat panel, where it stayed over unrelated text.
    const { onDismiss } = renderPopover({ aiActions });
    const popover = screen.getByRole("dialog", { name: "Annotate selection" });
    popover.dispatchEvent(new Event("scroll"));
    expect(onDismiss).not.toHaveBeenCalled();

    const scroller = document.createElement("div");
    document.body.appendChild(scroller);
    scroller.dispatchEvent(new Event("scroll"));
    expect(onDismiss).toHaveBeenCalledTimes(1);
    scroller.remove();
  });
});

/**
 * Living document: inside the chat side panel, whose `.dt-viewer-panel` has
 * a transform (and `will-change: transform`), a `position: fixed` toolbar was
 * positioned against the panel rather than the window and drawn off screen
 * (x = 2734 in a 1837 px window). The toolbar now lives in `document.body`,
 * where window coordinates are what `fixed` means.
 */
describe("selection toolbar inside a transformed panel", () => {
  beforeEach(() => {
    device.isMobile = false;
  });

  it.each([false, true])("is portalled out of the panel (mobile: %s)", (mobile) => {
    device.isMobile = mobile;
    render(
      <div
        data-testid="panel"
        className="dt-viewer-panel"
        style={{ transform: "translateX(0)", willChange: "transform" }}
      >
        <AnnotationPopover
          anchor={{ x: 1500, y: 300 }}
          quote="the slope of the line"
          onHighlight={noop}
          onUnderline={noop}
          onNote={noop}
          onCitation={noop}
          onAsk={noop}
          onDismiss={noop}
        />
      </div>,
    );
    const toolbar = screen.getByRole("dialog", { name: "Annotate selection" });
    expect(toolbar.parentElement).toBe(document.body);
    expect(screen.getByTestId("panel").contains(toolbar)).toBe(false);
  });

  it("places the toolbar inside the window next to the selection", () => {
    const win = { width: 1837, height: 923 };
    const box = { width: 300, height: 40 };
    // The measured case: a selection in the panel, near the window's right.
    const near = popoverPosition({ x: 1500, y: 300 }, box, win);
    expect(near).toEqual({ left: 1350, top: 250 });
    // At the right edge it is clamped, never past the window.
    const edge = popoverPosition({ x: 1830, y: 300 }, box, win);
    expect(edge.left + box.width).toBeLessThanOrEqual(win.width - 10);
    // At the top it flips below the selection.
    expect(popoverPosition({ x: 600, y: 30 }, box, win).top).toBe(54);
    // At the bottom it stays inside.
    const low = popoverPosition({ x: 600, y: 2000 }, box, win);
    expect(low.top + box.height).toBeLessThanOrEqual(win.height - 10);
  });

  it("Escape closes the toolbar only, not the panel behind it", () => {
    const onDismiss = vi.fn();
    // The side panel closes on Escape from a bubble listener on `document`.
    const panelEscape = vi.fn();
    document.addEventListener("keydown", panelEscape);
    try {
      renderPopover({ onDismiss });
      fireEvent.keyDown(document.body, { key: "Escape" });
      expect(onDismiss).toHaveBeenCalledTimes(1);
      expect(panelEscape).not.toHaveBeenCalled();
      // Other keys pass through.
      fireEvent.keyDown(document.body, { key: "a" });
      expect(panelEscape).toHaveBeenCalledTimes(1);
    } finally {
      document.removeEventListener("keydown", panelEscape);
    }
  });
});

