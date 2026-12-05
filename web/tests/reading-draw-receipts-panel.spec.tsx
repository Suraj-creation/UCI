import { fireEvent, renderHook, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi, type Mock } from "vitest";
import {
  resetDrawReceipts,
  usePanelDrawReceipts,
  type DrawPaint,
  type PanelDrawTarget,
} from "@/lib/reading-draw-receipts";

const TARGET = "m@1#4:0-20";
let send: Mock<(body: string) => Promise<unknown>>;
let markTop: number;
let root: HTMLDivElement;

beforeEach(() => {
  send = vi.fn(async (_body: string) => undefined as unknown);
  resetDrawReceipts(send);
  markTop = 100;
  // The panel's flash span for the target, laid out by hand (jsdom has none).
  root = document.createElement("div");
  root.innerHTML = `<div class="dt-reader-scroll"><span data-target-id="${TARGET}"></span></div>`;
  document.body.appendChild(root);
  vi.spyOn(HTMLElement.prototype, "getBoundingClientRect").mockImplementation(function (
    this: HTMLElement,
  ) {
    return this.dataset.targetId ? new DOMRect(100, markTop, 200, 20) : new DOMRect();
  });
});

afterEach(() => {
  root.remove();
  resetDrawReceipts();
  vi.restoreAllMocks();
});

interface Props {
  sessionId: string | null;
  target: PanelDrawTarget | null;
  held: PanelDrawTarget | null;
  shown: boolean;
  report: { targetId: string; paint: DrawPaint } | null;
}

const states = () => send.mock.calls.map(([body]) => JSON.parse(body).state);

function mount(initial: Partial<Props> = {}) {
  const props: Props = {
    sessionId: "sess-1",
    target: { id: TARGET, nonce: 1 },
    held: null,
    shown: true,
    report: null,
    ...initial,
  };
  const ref = { current: root };
  const hook = renderHook((p: Props) => usePanelDrawReceipts({ root: ref, ...p }), {
    initialProps: props,
  });
  return { ...hook, props };
}

describe("panel draw receipts", () => {
  it("posts nothing before the paint, then visible, then drawn once scrolled away", async () => {
    const { rerender, props } = mount();
    expect(send).not.toHaveBeenCalled();
    rerender({ ...props, report: { targetId: TARGET, paint: "canvas" } });
    expect(states()).toEqual(["visible"]);
    const body = JSON.parse(send.mock.calls[0][0]);
    // The panel leaves the turn to the server.
    expect(body).toEqual({ session_id: "sess-1", target_id: TARGET, surface: "panel", state: "visible" });
    markTop = 2000;
    // The scroller's scroll ended (it does not bubble: heard in the capture phase).
    fireEvent(root.querySelector(".dt-reader-scroll")!, new Event("scrollend"));
    await waitFor(() => expect(states()).toEqual(["visible", "drawn"]));
  });

  it("a report for another target says nothing about this one", () => {
    mount({ report: { targetId: "other", paint: "canvas" } });
    expect(send).not.toHaveBeenCalled();
  });

  it("is hidden while the panel is minimised, closed or behind another tab", () => {
    const { rerender, props } = mount({ shown: false, report: { targetId: TARGET, paint: "canvas" } });
    expect(states()).toEqual(["hidden"]);
    rerender({ ...props, shown: true });
    expect(states()).toEqual(["hidden", "visible"]);
  });

  it("a target kept back while the user is not following is held", () => {
    mount({ held: { id: "m@1#9:0-5", nonce: 2 } });
    expect(send.mock.calls.map(([body]) => JSON.parse(body))).toEqual([
      { session_id: "sess-1", target_id: "m@1#9:0-5", surface: "panel", state: "held" },
    ]);
  });

  it("a page or document that failed is failed", () => {
    mount({ report: { targetId: TARGET, paint: "failed" } });
    expect(states()).toEqual(["failed"]);
  });

  it("a new request for the same passage reports again", () => {
    const { rerender, props } = mount({ report: { targetId: TARGET, paint: "canvas" } });
    rerender({ ...props, report: { targetId: TARGET, paint: "canvas" }, target: { id: TARGET, nonce: 7 } });
    expect(states()).toEqual(["visible", "visible"]);
  });

  it("posts nothing on a chat the server has not named yet", () => {
    mount({ sessionId: null, report: { targetId: TARGET, paint: "canvas" } });
    expect(send).not.toHaveBeenCalled();
  });
});
