import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { StrictMode } from "react";
import { afterEach, expect, it, vi } from "vitest";

import SelectionAnswerWindow from "@/components/chat/home/SelectionAnswerWindow";

const fixture = vi.hoisted(() => ({ mobile: false }));
vi.mock("@/hooks/useDevice", () => ({ useDevice: () => ({ isMobile: fixture.mobile }) }));
vi.mock("react-i18next", () => ({ useTranslation: () => ({ t: (value: string) => value }) }));
vi.mock("@/context/QuizFollowupContext", () => ({
  useFollowupThread: () => ({ messages: [], isStreaming: false, error: null }),
  useQuizFollowupController: () => ({}),
}));
vi.mock("@/components/quiz/QuizFollowupTabBody", () => ({ AssistantThreadMessage: () => null }));

afterEach(() => { cleanup(); vi.restoreAllMocks(); vi.unstubAllGlobals(); fixture.mobile = false; });

function windowFor(range: Range | null = null) {
  return <SelectionAnswerWindow questionKey="child" action="analogy" quote="The base case stops recursion."
    range={range} anchor={{ left: 40, top: 100, bottom: 120 }} actions={["analogy", "example"]}
    preparing={false} error={null} onAction={() => {}} onOpenPanel={() => {}} onClose={() => {}} />;
}

it("focuses the visible desktop commit under StrictMode and lets focus leave across repositioning", async () => {
  const focus = HTMLElement.prototype.focus;
  const attempts: string[] = [];
  // JSDOM normally focuses visibility:hidden elements. A real browser refuses
  // that call, which exposed the one-time passive focus before desktop layout.
  vi.spyOn(HTMLElement.prototype, "focus").mockImplementation(function (this: HTMLElement, options) {
    const visibility = getComputedStyle(this).visibility;
    if (this.hasAttribute("data-selection-answer-window")) attempts.push(visibility);
    if (visibility !== "hidden") focus.call(this, options);
  });
  let left = 40;
  const range = { getBoundingClientRect: () => ({ left, top: 100, bottom: 120, width: 120, height: 20 }) } as Range;
  const view = render(<StrictMode><button>Outside the dialog</button>{windowFor(range)}</StrictMode>);
  const dialog = await screen.findByRole("dialog", { name: "Analogy" });
  expect(getComputedStyle(dialog).visibility).toBe("visible");
  expect(document.activeElement).toBe(dialog);
  expect(attempts.every(visibility => visibility === "visible")).toBe(true);

  const outside = screen.getByRole("button", { name: "Outside the dialog" });
  outside.focus();
  const focusCount = attempts.length;
  left = 240;
  fireEvent.resize(window);
  await waitFor(() => expect(dialog.style.left).toBe("240px"));
  expect(document.activeElement).toBe(outside);
  expect(attempts).toHaveLength(focusCount);

  view.unmount();
  expect(document.activeElement).not.toBe(dialog);
});

it("focuses a mobile sheet without waiting for desktop placement", () => {
  fixture.mobile = true;
  render(<StrictMode>{windowFor()}</StrictMode>);
  expect(document.activeElement).toBe(screen.getByRole("dialog", { name: "Analogy" }));
});

it.each(["outside", "inside"] as const)("preserves %s focus when a mobile sheet becomes a desktop window", (focusLocation) => {
  fixture.mobile = true;
  vi.stubGlobal("innerWidth", 390);
  const content = () => <StrictMode><button>Outside the dialog</button>{windowFor()}</StrictMode>;
  const view = render(content());
  const dialog = screen.getByRole("dialog", { name: "Analogy" });
  const target = screen.getByRole("button", { name: focusLocation === "outside" ? "Outside the dialog" : "Close explanation" });
  target.focus();
  const hiddenCommits: string[] = [];
  const stylePrototype = Object.getPrototypeOf(dialog.style);
  const setVisibility = Object.getOwnPropertyDescriptor(stylePrototype, "visibility")!.set!;
  vi.spyOn(stylePrototype, "visibility", "set").mockImplementation(function (this: CSSStyleDeclaration, value: string) {
    setVisibility.call(this, value);
    if (this === dialog.style && value === "hidden") {
      hiddenCommits.push(value);
      // Browsers also drop focus already inside a newly hidden subtree.
      if (dialog.contains(document.activeElement)) (document.activeElement as HTMLElement).blur();
    }
  });
  fixture.mobile = false;
  vi.stubGlobal("innerWidth", 820);
  view.rerender(content());
  expect(document.activeElement).toBe(target);
  expect(getComputedStyle(dialog).visibility).toBe("visible");
  expect(hiddenCommits).toEqual([]);
});
