import { cleanup, render, waitFor } from "@testing-library/react";
import { useRef } from "react";
import { afterEach, beforeEach, describe, expect, it, vi, type Mock } from "vitest";
import { resetDrawReceipts, usePeekDrawReceipt } from "@/lib/reading-draw-receipts";

// The harness race (milestone 2, slice A): the card's page reported its paint
// at a width that was already stale (the chat column widening as the panel
// went back to the side), and the mark's spans arrived one render later with
// nothing else changing. The card was in view the whole time, so neither the
// paint effect nor the IntersectionObserver ran again and `visible` was never
// posted. The receipt must follow the spans themselves.

const TARGET = "m@1#2:0-40";
let send: Mock<(body: string) => Promise<unknown>>;

function Card({ paint }: { paint: "pending" | "canvas" }) {
  const root = useRef<HTMLElement | null>(null);
  usePeekDrawReceipt({
    root,
    receipt: { sessionId: "sess-1", turnId: "turn-1", targetId: TARGET },
    paint,
  });
  return <figure ref={root} data-testid="card" />;
}

beforeEach(() => {
  send = vi.fn(async (_body: string) => undefined as unknown);
  resetDrawReceipts(send);
  vi.stubGlobal(
    "ResizeObserver",
    class {
      observe() {}
      disconnect() {}
    },
  );
  vi.stubGlobal(
    "IntersectionObserver",
    class {
      observe() {}
      disconnect() {}
    },
  );
  // jsdom has no layout: give every element a box inside a 1000 x 800 viewport.
  vi.spyOn(HTMLElement.prototype, "getBoundingClientRect").mockReturnValue({
    left: 100,
    top: 100,
    right: 300,
    bottom: 120,
    width: 200,
    height: 20,
    x: 100,
    y: 100,
    toJSON: () => ({}),
  } as DOMRect);
  vi.stubGlobal("innerWidth", 1000);
  vi.stubGlobal("innerHeight", 800);
});

afterEach(() => {
  cleanup();
  resetDrawReceipts();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

const posts = () => send.mock.calls.map(([body]) => JSON.parse(body).state);

describe("peek draw receipt when the mark is laid out after the paint", () => {
  it("posts visible once the target's spans appear, with no other change", async () => {
    const { getByTestId } = render(<Card paint="canvas" />);
    // Painted, but no spans yet: nothing to say.
    await new Promise((resolve) => setTimeout(resolve, 40));
    expect(posts()).toEqual([]);

    const span = document.createElement("span");
    span.dataset.targetId = TARGET;
    getByTestId("card").appendChild(span);

    await waitFor(() => expect(posts()).toEqual(["visible"]));
  });

  it("ignores spans of another target", async () => {
    const { getByTestId } = render(<Card paint="canvas" />);
    const span = document.createElement("span");
    span.dataset.targetId = "other@1#2:0-5";
    getByTestId("card").appendChild(span);
    await new Promise((resolve) => setTimeout(resolve, 60));
    expect(posts()).toEqual([]);
  });
});
