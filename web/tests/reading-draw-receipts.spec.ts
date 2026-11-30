import { afterEach, describe, expect, it, vi } from "vitest";
import {
  clipBoxesFor,
  drawStateFrom,
  postDrawReceipt,
  resetDrawReceipts,
  spanGeometry,
  visibleFraction,
  type DrawBox,
  type DrawReceipt,
} from "@/lib/reading-draw-receipts";

const box = (left: number, top: number, right: number, bottom: number): DrawBox => ({
  left,
  top,
  right,
  bottom,
});
const VIEWPORT = box(0, 0, 1000, 800);
/** A 100 x 20 mark at y = *top*, clipped by a scroller (0..400) and the viewport. */
const mark = (top: number, clip = box(0, 0, 1000, 400)) => ({
  box: box(100, top, 200, top + 20),
  clips: [clip, VIEWPORT],
});

afterEach(() => {
  resetDrawReceipts();
  vi.restoreAllMocks();
});

describe("visibleFraction", () => {
  it("is the share of the marks' area inside every clip", () => {
    expect(visibleFraction([mark(100)])).toBe(1);
    expect(visibleFraction([mark(390)])).toBeCloseTo(0.5);
    expect(visibleFraction([mark(500)])).toBe(0);
    // Two lines, one in and one out of the scroller.
    expect(visibleFraction([mark(100), mark(500)])).toBeCloseTo(0.5);
  });

  it("intersects with each clip in turn (the card window, then the viewport)", () => {
    const window = box(0, 0, 150, 1000);
    // Inside the viewport but half cut by the window's right edge.
    expect(visibleFraction([mark(100, window)])).toBeCloseTo(0.5);
    // Inside the window but below the viewport.
    expect(visibleFraction([{ box: box(100, 900, 200, 920), clips: [window, VIEWPORT] }])).toBe(0);
  });

  it("is zero for marks with no area", () => {
    expect(visibleFraction([])).toBe(0);
    expect(visibleFraction([{ box: box(0, 0, 0, 0), clips: [VIEWPORT] }])).toBe(0);
  });
});

describe("drawStateFrom", () => {
  it("says nothing before the paint, or without the target's spans", () => {
    expect(drawStateFrom({ paint: "pending", spans: [mark(100)] })).toBeNull();
    expect(drawStateFrom({ paint: "canvas", spans: [] })).toBeNull();
  });

  it("is visible at half the area or more, drawn below that", () => {
    expect(drawStateFrom({ paint: "canvas", spans: [mark(100)] })).toBe("visible");
    expect(drawStateFrom({ paint: "canvas", spans: [mark(389)] })).toBe("visible");
    expect(drawStateFrom({ paint: "canvas", spans: [mark(392)] })).toBe("drawn");
    expect(drawStateFrom({ paint: "canvas", spans: [mark(600)] })).toBe("drawn");
  });

  it("a failed page, or a paint only presumed after the bound, is failed", () => {
    expect(drawStateFrom({ paint: "failed", spans: [] })).toBe("failed");
    expect(drawStateFrom({ paint: "fallback", spans: [mark(100)] })).toBe("failed");
  });

  it("hidden comes first, then held, then the paint", () => {
    expect(drawStateFrom({ paint: "canvas", spans: [mark(100)], shown: false })).toBe("hidden");
    expect(drawStateFrom({ paint: "failed", spans: [], shown: false, held: true })).toBe("hidden");
    expect(drawStateFrom({ paint: "pending", spans: [], held: true })).toBe("held");
    expect(drawStateFrom({ paint: "failed", spans: [], held: true })).toBe("held");
  });
});

describe("clipBoxesFor / spanGeometry", () => {
  it("collects overflow-clipping ancestors up to a fixed one, then the viewport", () => {
    document.body.innerHTML = `
      <div id="outer" style="overflow: hidden">
        <div id="panel" style="position: fixed; overflow: hidden">
          <div id="scroller" style="overflow: auto">
            <div id="page">
              <span id="a" data-target-id="m@1#3:0-9"></span>
              <span id="b" data-target-id="other"></span>
            </div>
          </div>
        </div>
      </div>`;
    const rects: Record<string, DOMRect> = {
      a: new DOMRect(10, 20, 30, 40),
      scroller: new DOMRect(0, 0, 500, 300),
      panel: new DOMRect(0, 0, 600, 700),
      outer: new DOMRect(0, 0, 1, 1),
    };
    vi.spyOn(HTMLElement.prototype, "getBoundingClientRect").mockImplementation(function (
      this: HTMLElement,
    ) {
      return rects[this.id] ?? new DOMRect();
    });
    const span = document.getElementById("a")!;
    const clips = clipBoxesFor(span);
    // The scroller and the fixed panel; the panel's own ancestor does not clip it.
    expect(clips).toEqual([
      box(0, 0, 500, 300),
      box(0, 0, 600, 700),
      box(0, 0, window.innerWidth, window.innerHeight),
    ]);
    const spans = spanGeometry(document.body, "m@1#3:0-9");
    expect(spans).toHaveLength(1);
    expect(spans[0].box).toEqual(box(10, 20, 40, 60));
  });
});

describe("postDrawReceipt", () => {
  const receipt = (extra: Partial<DrawReceipt> = {}): DrawReceipt => ({
    session_id: "s1",
    turn_id: "t1",
    target_id: "m@1#3:0-9",
    surface: "peek",
    state: "drawn",
    ...extra,
  });

  it("posts the receipt body once per state change", () => {
    const send = vi.fn(async (_body: string) => undefined as unknown);
    resetDrawReceipts(send);
    expect(postDrawReceipt(receipt())).toBe(true);
    expect(postDrawReceipt(receipt())).toBe(false);
    expect(postDrawReceipt(receipt({ state: "visible" }))).toBe(true);
    expect(send).toHaveBeenCalledTimes(2);
    expect(JSON.parse(send.mock.calls[1][0])).toEqual({
      session_id: "s1",
      turn_id: "t1",
      target_id: "m@1#3:0-9",
      surface: "peek",
      state: "visible",
    });
  });

  it("keys by session, turn or scope, target and surface", () => {
    const send = vi.fn(async (_body: string) => undefined as unknown);
    resetDrawReceipts(send);
    postDrawReceipt(receipt());
    postDrawReceipt(receipt({ turn_id: "t2" }));
    postDrawReceipt(receipt({ session_id: "s2" }));
    postDrawReceipt(receipt({ surface: "panel" }));
    postDrawReceipt(receipt({ turn_id: undefined, surface: "panel" }), "panel:1:4");
    postDrawReceipt(receipt({ turn_id: undefined, surface: "panel" }), "panel:1:5");
    expect(send).toHaveBeenCalledTimes(6);
    // The panel leaves the turn to the server.
    expect(JSON.parse(send.mock.calls[4][0])).not.toHaveProperty("turn_id");
  });

  it("keepVisible: a card once seen does not report drawn again", () => {
    const send = vi.fn(async (_body: string) => undefined as unknown);
    resetDrawReceipts(send);
    postDrawReceipt(receipt({ state: "visible" }), "", { keepVisible: true });
    expect(postDrawReceipt(receipt({ state: "drawn" }), "", { keepVisible: true })).toBe(false);
    expect(postDrawReceipt(receipt({ state: "failed" }), "", { keepVisible: true })).toBe(true);
    // Without it (the panel), the latest state is reported.
    expect(postDrawReceipt(receipt({ state: "visible", surface: "panel" }))).toBe(true);
    expect(postDrawReceipt(receipt({ state: "drawn", surface: "panel" }))).toBe(true);
  });

  it("posts nothing without a session or a target", () => {
    const send = vi.fn(async (_body: string) => undefined as unknown);
    resetDrawReceipts(send);
    expect(postDrawReceipt(receipt({ session_id: null }))).toBe(false);
    expect(postDrawReceipt(receipt({ session_id: undefined }))).toBe(false);
    expect(postDrawReceipt(receipt({ target_id: "" }))).toBe(false);
    expect(send).not.toHaveBeenCalled();
  });

  it("swallows a failed request and a throwing transport", async () => {
    resetDrawReceipts(() => Promise.reject(new Error("offline")));
    expect(postDrawReceipt(receipt())).toBe(true);
    await Promise.resolve();
    resetDrawReceipts(() => {
      throw new Error("broken");
    });
    expect(() => postDrawReceipt(receipt())).not.toThrow();
  });

  it("goes to the reading receipts route through the app's fetch", async () => {
    const fetch = vi.fn(async () => new Response(null, { status: 204 }));
    vi.stubGlobal("fetch", fetch);
    try {
      postDrawReceipt(receipt({ state: "failed" }));
      await vi.waitFor(() => expect(fetch).toHaveBeenCalledTimes(1));
      const [url, init] = fetch.mock.calls[0] as unknown as [string, RequestInit];
      expect(String(url)).toContain("/api/reading/receipts");
      expect(init).toMatchObject({ method: "POST", credentials: "include" });
    } finally {
      vi.unstubAllGlobals();
    }
  });
});
