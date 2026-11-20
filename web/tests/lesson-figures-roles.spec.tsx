import { readFileSync } from "node:fs";
import path from "node:path";

import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

import FigureView from "@/components/chat/home/FigureView";
import LessonUnits from "@/components/chat/home/LessonUnits";
import { initI18n } from "@/i18n/init";
import type { FlowRecord } from "@/lib/lesson-figures";
import { lessonUnitsMetadata } from "@/lib/lesson-units";

// Proposal A: optional node roles in process_flow_v1, drawn by outline and said in words.

initI18n("en");

const data = JSON.parse(
  readFileSync(path.resolve(process.cwd(), "../tests/fixtures/lesson_figure_cases.json"), "utf8"),
) as { contents: Record<string, string>; cases: { name: string; figures: unknown }[] };
const figureOf = (name: string) => (data.cases.find((c) => c.name === name)!.figures as FlowRecord[])[0];
const ROLES = figureOf("valid_roles_photosynthesis");
const LEGACY = figureOf("valid_figure");
const STEPPED = figureOf("valid_steps_with_roles");
const NO_NARRATION = { subscribe: () => () => undefined, getSnapshot: () => null };

afterEach(cleanup);

const node = (container: HTMLElement, id: string) => container.querySelector(`[data-figure-node="${id}"]`)!;

describe("process_flow_v1 roles", () => {
  it("draws each role as its own outline: notched input, double-bordered process, pointed output", () => {
    const { container } = render(<FigureView figure={ROLES} />);
    const input = node(container, "n1");
    const process = node(container, "n4");
    const output = node(container, "n5");
    expect(input.getAttribute("data-figure-role")).toBe("input");
    expect(input.querySelectorAll("polygon")).toHaveLength(1);
    expect(input.querySelector("polygon")!.getAttribute("points")!.split(" ")).toHaveLength(5);
    expect(process.querySelectorAll("rect")).toHaveLength(2);
    expect(output.querySelectorAll("polygon")).toHaveLength(1);
    // No colour carries the role: every outline uses the text colour.
    for (const shape of container.querySelectorAll("[data-figure-node] polygon, [data-figure-node] rect")) {
      expect(shape.getAttribute("stroke")).toBe("currentColor");
    }
  });

  it("says each role once, in words, in the description and the text version", () => {
    const { container } = render(<FigureView figure={ROLES} />);
    const lines = [...container.querySelectorAll("details li")].map((li) => li.textContent);
    expect(lines).toEqual([
      "CO₂ (input) leads to Photosynthesis (process)",
      "Water (input) leads to Photosynthesis",
      "Light energy (input) leads to Photosynthesis",
      "Photosynthesis leads to Glucose (output)",
      "Photosynthesis leads to Oxygen (output)",
    ]);
    expect(screen.getByRole("img").querySelector("desc")!.textContent).toBe(lines.join("; "));
  });

  it("shows a key for the roles in use, in words", () => {
    const { container } = render(<FigureView figure={ROLES} />);
    const legend = container.querySelector("[data-figure-legend]")!;
    expect([...legend.querySelectorAll("li")].map((li) => li.textContent)).toEqual(["Input", "Process", "Output"]);
  });

  it("a figure without roles is drawn exactly as before: boxes, no key, no role words", () => {
    const { container } = render(<FigureView figure={LEGACY} />);
    expect(container.querySelectorAll("[data-figure-node] polygon")).toHaveLength(0);
    expect(container.querySelectorAll("[data-figure-node] rect")).toHaveLength(LEGACY.plan.nodes.length);
    expect(container.querySelector("[data-figure-role]")).toBeNull();
    expect(container.querySelector("[data-figure-legend]")).toBeNull();
    expect(container.textContent).not.toMatch(/\((input|process|output)\)/);
  });

  it("a stepped figure with roles reveals without moving anything, and only names what is shown", () => {
    const { container, rerender } = render(<FigureView figure={STEPPED} step={null} />);
    const at = () =>
      Object.fromEntries([...container.querySelectorAll("[data-figure-node]")].map((g) => [g.getAttribute("data-figure-node") as string, g.innerHTML])) as Record<string, string>;
    const complete = at();
    rerender(<FigureView figure={STEPPED} step={1} />);
    const first = at();
    expect(Object.keys(first).sort()).toEqual(["c", "le", "w"]);
    // Same outline and label position as in the complete figure (the highlight only thickens the stroke).
    for (const [id, html] of Object.entries(first)) {
      expect(html.replace(/stroke-width="3"/g, 'stroke-width="1.5"').replace(/<text[^>]*font-weight="600"[^>]*>New<\/text>/, "")).toBe(complete[id]);
    }
    expect(container.querySelector("[data-figure-legend]")!.textContent).not.toContain("Output");
    expect(container.textContent).not.toContain("Glucose");
  });

  it("renders through LessonUnits for a stored role figure (lazy chunk)", async () => {
    const raw = data.contents.c7;
    render(<LessonUnits rawContent={raw} content={raw} streaming={false} lessonUnits={lessonUnitsMetadata(raw)} lessonFigures={[ROLES]} figureSource={NO_NARRATION} />);
    expect(await screen.findByRole("img", { name: ROLES.title }, { timeout: 5000 })).toBeInTheDocument();
  });
});
