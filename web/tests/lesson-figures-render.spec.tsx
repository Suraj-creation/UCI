import { readFileSync } from "node:fs";
import path from "node:path";

import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import LessonUnits from "@/components/chat/home/LessonUnits";
import { initI18n } from "@/i18n/init";
import { selectionTouchesFigure } from "@/lib/figure-selection";
import type { FlowRecord } from "@/lib/lesson-figures";
import { lessonUnitsMetadata } from "@/lib/lesson-units";

initI18n("en");

// The same text and plan the Python and node tests use.
const data = JSON.parse(
  readFileSync(path.resolve(process.cwd(), "../tests/fixtures/lesson_figure_cases.json"), "utf8"),
) as { contents: Record<string, string>; cases: { name: string; figures: unknown }[] };
const RAW = data.contents.c1;
const GOOD = (data.cases.find((c) => c.name === "valid_figure")!.figures as FlowRecord[])[0];
const meta = lessonUnitsMetadata(RAW);
const base = { rawContent: RAW, content: RAW, streaming: false, lessonUnits: meta };
// Figures on, no narration running (what the chat passes in reading mode).
const NO_NARRATION = { subscribe: () => () => undefined, getSnapshot: () => null };

afterEach(() => vi.restoreAllMocks());

describe("lesson figures in LessonUnits", () => {
  it("flag off: the unit DOM is identical with or without a stored figure", () => {
    const without = render(<LessonUnits {...base} />).container.innerHTML;
    const off = render(<LessonUnits {...base} lessonFigures={[GOOD]} figureSource={false} />).container.innerHTML;
    const unset = render(<LessonUnits {...base} lessonFigures={[GOOD]} />).container.innerHTML;
    expect(off).toBe(without);
    expect(unset).toBe(without);
    expect(off).not.toContain("data-lesson-figure");
  });

  it("flag on: draws the figure inside its unit, with an accessible name and description", async () => {
    const { container } = render(<LessonUnits {...base} lessonFigures={[GOOD]} figureSource={NO_NARRATION} />);
    const image = await screen.findByRole("img", { name: GOOD.title }, { timeout: 5000 });
    const unit = container.querySelector(`[data-unit-id="${GOOD.unit_id}"]`)!;
    expect(unit.contains(image)).toBe(true);
    // Lesson text is untouched.
    expect(container).toHaveTextContent("Light energy reaches the chloroplast");
    // The description is the generated text version, one sentence per edge.
    const description = image.querySelector("desc")!.textContent!;
    expect(description).toBe(
      [
        "Light energy leads to Chloroplast",
        "Water leads to Chloroplast",
        "Chloroplast leads to Glucose",
        "Chloroplast leads to Oxygen",
      ].join("; "),
    );
    expect(image.getAttribute("aria-describedby")).toBe(image.querySelector("desc")!.id);
    // Every node is drawn, once.
    expect(container.querySelectorAll("[data-figure-node]")).toHaveLength(GOOD.plan.nodes.length);
    expect(container.querySelectorAll("[data-figure-edge]")).toHaveLength(GOOD.plan.edges.length);
  });

  it("the visible text version lists the same sentences as the description", async () => {
    const { container } = render(<LessonUnits {...base} lessonFigures={[GOOD]} figureSource={NO_NARRATION} />);
    const image = await screen.findByRole("img", {}, { timeout: 5000 });
    const items = [...container.querySelectorAll("details li")].map((li) => li.textContent);
    expect(items).toHaveLength(GOOD.plan.edges.length);
    expect(items.join("; ")).toBe(image.querySelector("desc")!.textContent);
    expect(within(container.querySelector("details")!).getByText("Text version")).toBeInTheDocument();
  });

  it("is keyboard reachable and does not disturb the unit's own key handling", async () => {
    const { container } = render(<LessonUnits {...base} lessonFigures={[GOOD]} figureSource={NO_NARRATION} />);
    await screen.findByRole("img", {}, { timeout: 5000 });
    const region = container.querySelector<HTMLElement>("figure [role=region]")!;
    expect(region.tabIndex).toBe(0);
    expect(container.querySelector("figure summary")).not.toBeNull();
    region.focus();
    fireEvent.keyDown(region, { key: "ArrowDown" });
    expect(document.activeElement).toBe(region);
  });

  it("renders no Ask or other action control inside the figure (Ask is Phase 5)", async () => {
    const { container } = render(<LessonUnits {...base} lessonFigures={[GOOD]} figureSource={NO_NARRATION} />);
    await screen.findByRole("img", {}, { timeout: 5000 });
    const figure = container.querySelector("figure")!;
    expect(figure.querySelectorAll("button, a, input, textarea, [role=button]")).toHaveLength(0);
    expect(figure.innerHTML).not.toMatch(/transition|animate/i);
  });

  it("an invalid record draws nothing, keeps the lesson text and logs only a reason code, once", async () => {
    const info = vi.spyOn(console, "info").mockImplementation(() => undefined);
    const tampered = { ...GOOD, unit_hash: "0".repeat(64) };
    const { container } = render(<LessonUnits {...base} lessonFigures={[tampered]} figureSource={NO_NARRATION} />);
    await waitFor(() => expect(info).toHaveBeenCalledWith("[lesson-figure] not shown: unit_hash_mismatch"), { timeout: 5000 });
    expect(container.querySelector("[data-lesson-figure]")).toBeNull();
    expect(container).toHaveTextContent("Light energy reaches the chloroplast");
    // Two units asked, one validation, one log; nothing of the lesson text in it.
    expect(info).toHaveBeenCalledTimes(1);
    expect(JSON.stringify(info.mock.calls)).not.toContain("Chloroplast");
  });

  it("a malformed lesson_figures value draws nothing, keeps the text and never throws", async () => {
    const info = vi.spyOn(console, "info").mockImplementation(() => undefined);
    for (const value of ["x", 7, {}, [], null]) {
      // Not a non-empty list: nothing is mounted, so nothing is loaded or logged.
      const { container, unmount } = render(<LessonUnits {...base} lessonFigures={value} figureSource={NO_NARRATION} />);
      expect(container.querySelector("[data-lesson-figure]")).toBeNull();
      expect(container).toHaveTextContent("Light energy reaches the chloroplast");
      unmount();
    }
    expect(info).not.toHaveBeenCalled();
    for (const value of [[null], [{ v: "fig1" }]]) {
      const { container, unmount } = render(<LessonUnits {...base} lessonFigures={value} figureSource={NO_NARRATION} />);
      await waitFor(() => expect(info).toHaveBeenCalledWith("[lesson-figure] not shown: bad_shape"), { timeout: 5000 });
      expect(container.querySelector("[data-lesson-figure]")).toBeNull();
      expect(container).toHaveTextContent("Light energy reaches the chloroplast");
      unmount();
      info.mockClear();
    }
  });

  it("draws no figure while the message is streaming", () => {
    const { container } = render(<LessonUnits {...base} streaming lessonFigures={[GOOD]} figureSource={NO_NARRATION} />);
    expect(container.querySelector("[data-lesson-figure]")).toBeNull();
  });

  it("draws no figure when the units are unusable (whole-message fallback)", () => {
    vi.spyOn(console, "info").mockImplementation(() => undefined);
    const bad = { ...meta, units: [{ ...meta.units[0], end: 99999 }] };
    const { container } = render(<LessonUnits {...base} lessonUnits={bad} lessonFigures={[GOOD]} figureSource={NO_NARRATION} />);
    expect(container.querySelector("[data-lesson-figure]")).toBeNull();
    expect(container).toHaveTextContent("Light energy reaches the chloroplast");
  });
});

describe("selection guard", () => {
  async function mount() {
    const view = render(<LessonUnits {...base} lessonFigures={[GOOD]} figureSource={NO_NARRATION} />);
    await screen.findByRole("img", {}, { timeout: 5000 });
    const unit = view.container.querySelector(`[data-unit-id="${GOOD.unit_id}"]`)!;
    const figure = unit.querySelector("figure")!;
    const paragraph = unit.querySelector("p")!;
    return { container: view.container, figure, paragraph };
  }

  it("withholds the tutor popover for a selection inside or spanning the figure, not for lesson text", async () => {
    const { container, figure, paragraph } = await mount();
    const inText = document.createRange();
    inText.selectNodeContents(paragraph);
    expect(selectionTouchesFigure(inText, container)).toBe(false);

    const inFigure = document.createRange();
    inFigure.selectNodeContents(figure.querySelector("figcaption")!);
    expect(selectionTouchesFigure(inFigure, container)).toBe(true);

    const spanning = document.createRange();
    spanning.setStart(paragraph.firstChild!, 3);
    spanning.setEnd(figure.querySelector("figcaption")!.firstChild!, 2);
    expect(selectionTouchesFigure(spanning, container)).toBe(true);
  });

  it("does not block selecting figure text (no user-select rule on the figure)", async () => {
    const { figure } = await mount();
    expect(figure.getAttribute("style") ?? "").not.toMatch(/user-select/i);
    expect(figure.className).not.toMatch(/select-none/);
  });
});
