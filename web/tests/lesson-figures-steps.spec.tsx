import { readFileSync } from "node:fs";
import path from "node:path";

import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import LessonUnits from "@/components/chat/home/LessonUnits";
import type { ExplanationCoordinator, ExplanationSnapshot } from "@/features/chat/model/explanation";
import { initI18n } from "@/i18n/init";
import type { FigureRecord, FlowRecord } from "@/lib/lesson-figures";
import { lessonUnitsMetadata } from "@/lib/lesson-units";

initI18n("en");

const data = JSON.parse(
  readFileSync(path.resolve(process.cwd(), "../tests/fixtures/lesson_figure_cases.json"), "utf8"),
) as { contents: Record<string, string>; cases: { name: string; figures: unknown }[] };
const RAW = data.contents.c5;
const STEPPED = (data.cases.find((c) => c.name === "valid_steps")!.figures as FigureRecord[])[0];
const meta = lessonUnitsMetadata(RAW);
const UNIT_IDS = meta.units.map((u) => u.id);
const WAIT = { timeout: 5000 };

afterEach(() => vi.restoreAllMocks());

/** A coordinator stand-in: only what the figure reads (subscribe, getSnapshot). */
function fakeCoordinator(initial: Partial<ExplanationSnapshot>) {
  let snapshot = { batch: null, homeTargets: [], progress: {}, target: null, phase: "idle", ...initial } as unknown as ExplanationSnapshot;
  const listeners = new Set<() => void>();
  const coordinator = {
    subscribe: (listener: () => void) => (listeners.add(listener), () => listeners.delete(listener)),
    getSnapshot: () => snapshot,
    dispatch: () => [],
    subscribeEffects: () => () => undefined,
  } as unknown as ExplanationCoordinator;
  const set = (next: Partial<ExplanationSnapshot>) => {
    snapshot = { ...snapshot, ...next } as ExplanationSnapshot;
    listeners.forEach((l) => l());
  };
  return { coordinator, set };
}

const key = (unitId: string) => `s:2:${unitId}`;
const narrating = {
  batch: { messageId: "2" } as ExplanationSnapshot["batch"],
  homeTargets: UNIT_IDS.map((unitId) => ({ key: key(unitId), source: { messageId: "2", unitId } })) as unknown as ExplanationSnapshot["homeTargets"],
};
const progress = (...states: string[]) =>
  Object.fromEntries(states.map((state, i) => [key(UNIT_IDS[i]), { revision: "r", state }])) as ExplanationSnapshot["progress"];

// The chat passes its coordinator as the figure source; a source with no snapshot is the null case.
const NO_NARRATION = { subscribe: () => () => undefined, getSnapshot: () => null };

function mount(
  coordinator: ExplanationCoordinator | null,
  figures: unknown = [STEPPED],
  onExplore?: (unit: { id: string }, text: string, question?: string) => void,
) {
  return render(
    <div data-chat-message-id="2">
      <LessonUnits rawContent={RAW} content={RAW} streaming={false} lessonUnits={meta} lessonFigures={figures}
        figureSource={coordinator ?? NO_NARRATION} onExplore={onExplore} />
    </div>,
  );
}

const nodes = (c: HTMLElement) => [...c.querySelectorAll("[data-figure-node]")].map((n) => n.getAttribute("data-figure-node"));
const fresh = (c: HTMLElement) => [...c.querySelectorAll("[data-figure-new]")].map((n) => n.getAttribute("data-figure-node"));

describe("stepped figure", () => {
  it("reading mode (no narration on this message) draws the complete figure, no step status", async () => {
    const { coordinator } = fakeCoordinator({});
    const { container } = mount(coordinator);
    await screen.findByRole("img", {}, WAIT);
    expect(nodes(container)).toHaveLength(6);
    expect(fresh(container)).toEqual([]);
    expect(container.querySelector("[data-figure-step]")).toBeNull();
    expect(screen.queryByText(/Step \d of \d/)).toBeNull();
  });

  it("with a source that has no snapshot it also draws the complete figure", async () => {
    const { container } = mount(null);
    await screen.findByRole("img", {}, WAIT);
    expect(nodes(container)).toHaveLength(6);
  });

  it("follows narration one step per unit clip, with text version and description in step", async () => {
    const { coordinator, set } = fakeCoordinator({ ...narrating, phase: "preparing" });
    const { container } = mount(coordinator);
    const image = await screen.findByRole("img", {}, WAIT);
    // Step 1 from the start of narration.
    expect(nodes(container)).toEqual(["le", "w", "c"]);
    expect(fresh(container)).toEqual(["c"]);
    expect(container.querySelectorAll("[data-figure-edge]")).toHaveLength(2);
    expect(screen.getByText("Step 1 of 3")).toBeInTheDocument();
    expect(image.querySelector("desc")!.textContent).toBe("Light energy leads to Chloroplast; Water leads to Chloroplast");
    // The figure sits in the first unit only.
    expect(container.querySelector(`[data-unit-id="${UNIT_IDS[0]}"] figure`)).not.toBeNull();
    expect(container.querySelectorAll("figure")).toHaveLength(1);

    act(() => set({ progress: progress("completed", "started"), target: { source: { messageId: "2", unitId: UNIT_IDS[1] } } as never, phase: "playing" }));
    expect(nodes(container)).toEqual(["le", "w", "co2", "c"]);
    expect(fresh(container)).toEqual(["co2"]);
    expect(screen.getByText("Step 2 of 3").getAttribute("aria-live")).toBe("off"); // a clip is playing
    expect([...container.querySelectorAll("details li")].map((li) => li.textContent)).toHaveLength(3);

    act(() => set({ phase: "paused", progress: progress("completed", "uncertain") }));
    expect(screen.getByText("Step 2 of 3").getAttribute("aria-live")).toBe("polite");
    expect(nodes(container)).toHaveLength(4); // paused part-way keeps the step

    act(() => set({ phase: "playing", progress: progress("completed", "completed", "started"), target: { source: { messageId: "2", unitId: UNIT_IDS[2] } } as never }));
    expect(nodes(container)).toHaveLength(6);
    expect(fresh(container)).toEqual(["g", "o"]);
    expect(screen.getByText("Step 3 of 3")).toBeInTheDocument();

    act(() => set({ phase: "completed", progress: progress("completed", "completed", "completed") }));
    expect(nodes(container)).toHaveLength(6);
    expect(fresh(container)).toEqual([]);
    expect(screen.queryByText(/Step \d of 3/)).toBeNull();
  });

  it("revealing a step moves nothing: positions equal the complete figure's", async () => {
    const { coordinator, set } = fakeCoordinator({ ...narrating });
    const { container } = mount(coordinator);
    await screen.findByRole("img", {}, WAIT);
    const at = () => Object.fromEntries([...container.querySelectorAll("[data-figure-node] rect")].map((r) =>
      [r.parentElement!.getAttribute("data-figure-node"), `${r.getAttribute("x")},${r.getAttribute("y")}`]));
    const early = at();
    act(() => set({ progress: progress("completed", "completed", "completed") }));
    const done = at();
    for (const [id, xy] of Object.entries(early)) expect(done[id]).toBe(xy);
  });

  it("a valid static figure (no steps) never reads narration and draws as before", async () => {
    const getSnapshot = vi.fn(() => { throw new Error("must not be read"); });
    const fallback = data.cases.find((c) => c.name === "steps_count_dropped_static_figure_kept")!.figures as FigureRecord[];
    const { steps: _unused, ...plan } = fallback[0].plan;
    const { container } = render(
      <div data-chat-message-id="2">
        <LessonUnits rawContent={RAW} content={RAW} streaming={false} lessonUnits={meta}
          lessonFigures={[{ ...fallback[0], plan }]} figureSource={{ subscribe: () => () => undefined, getSnapshot }} />
      </div>,
    );
    await screen.findByRole("img", {}, WAIT);
    expect(nodes(container)).toEqual(["le", "w", "c"]);
    expect(getSnapshot).not.toHaveBeenCalled();
  });

  it("invalid steps draw the static figure and log a steps reason", async () => {
    const info = vi.spyOn(console, "info").mockImplementation(() => undefined);
    const fallback = data.cases.find((c) => c.name === "steps_count_dropped_static_figure_kept")!.figures;
    const { coordinator } = fakeCoordinator({ ...narrating });
    const { container } = mount(coordinator, fallback);
    await screen.findByRole("img", {}, WAIT);
    expect(nodes(container)).toEqual(["le", "w", "c"]);
    expect(container.querySelector("[data-figure-step]")).toBeNull();
    await waitFor(() => expect(info).toHaveBeenCalledWith("[lesson-figure] steps dropped, shown complete: steps_count"), WAIT);
  });
});

/** The complete STEPPED figure: every node, every edge, and text that describes all of it. */
const COMPLETE_DESC =
  "Light energy leads to Chloroplast; Water leads to Chloroplast; Carbon dioxide leads to Chloroplast; " +
  "Chloroplast leads to Glucose; Chloroplast leads to Oxygen";

async function expectComplete(container: HTMLElement) {
  const image = await screen.findByRole("img", {}, WAIT);
  expect(nodes(container)).toEqual(["le", "w", "co2", "c", "g", "o"]);
  expect(container.querySelectorAll("[data-figure-edge]")).toHaveLength(5);
  expect(fresh(container)).toEqual([]);
  expect(container.querySelector("[data-figure-step]")).toBeNull();
  expect(screen.queryByText(/Step \d of \d/)).toBeNull();
  expect(image.querySelector("desc")!.textContent).toBe(COMPLETE_DESC);
  expect([...container.querySelectorAll("details li")].map((li) => li.textContent)).toEqual(COMPLETE_DESC.split("; "));
}

describe("learner step controls", () => {
  const control = (c: HTMLElement, key: "previous" | "next") => c.querySelector<HTMLButtonElement>(`[data-figure-control="${key}"]`)!;
  const click = (b: HTMLButtonElement) => act(() => { b.focus(); b.click(); });

  it("reading mode: step through from the start, then back to the complete figure", async () => {
    const { coordinator } = fakeCoordinator({});
    const { container } = mount(coordinator);
    await screen.findByRole("img", {}, WAIT);
    const next = control(container, "next");
    expect(nodes(container)).toHaveLength(6);
    expect(next.textContent).toBe("Step through");
    expect(control(container, "previous").getAttribute("aria-disabled")).toBe("true");

    click(next);
    expect(nodes(container)).toEqual(["le", "w", "c"]);
    expect(screen.getByText("Step 1 of 3").getAttribute("aria-live")).toBe("polite");
    expect(next.textContent).toBe("Next");
    // Same element and still focused: the control was relabelled, not replaced.
    expect(control(container, "next")).toBe(next);
    expect(document.activeElement).toBe(next);

    click(control(container, "previous")); // unavailable at step 1: nothing happens
    expect(nodes(container)).toEqual(["le", "w", "c"]);

    click(next);
    expect(nodes(container)).toEqual(["le", "w", "co2", "c"]);
    click(control(container, "previous"));
    expect(nodes(container)).toEqual(["le", "w", "c"]);
    click(next); click(next);
    expect(screen.getByText("Step 3 of 3")).toBeInTheDocument();
    click(next); // past the last step: the complete figure, no highlight
    expect(nodes(container)).toHaveLength(6);
    expect(fresh(container)).toEqual([]);
    expect(screen.queryByText(/Step \d of 3/)).toBeNull();
    expect(next.textContent).toBe("Step through");
  });

  it("during narration a learner's step holds until narration moves on", async () => {
    const { coordinator, set } = fakeCoordinator({
      ...narrating, phase: "playing", progress: progress("completed", "started"),
      target: { source: { messageId: "2", unitId: UNIT_IDS[1] } } as never,
    });
    const { container } = mount(coordinator);
    await screen.findByRole("img", {}, WAIT);
    expect(screen.getByText("Step 2 of 3").getAttribute("aria-live")).toBe("off"); // narration speaking
    click(control(container, "previous"));
    expect(nodes(container)).toEqual(["le", "w", "c"]);
    // The learner asked for it, so it is announced even while a clip plays.
    expect(screen.getByText("Step 1 of 3").getAttribute("aria-live")).toBe("polite");
    act(() => set({ progress: progress("completed", "completed", "started"), target: { source: { messageId: "2", unitId: UNIT_IDS[2] } } as never }));
    expect(nodes(container)).toHaveLength(6);
    expect(screen.getByText("Step 3 of 3")).toBeInTheDocument();
  });

  it("a static figure has no step controls", async () => {
    const fallback = data.cases.find((c) => c.name === "steps_count_dropped_static_figure_kept")!.figures;
    vi.spyOn(console, "info").mockImplementation(() => undefined);
    const { coordinator } = fakeCoordinator({});
    const { container } = mount(coordinator, fallback);
    await screen.findByRole("img", {}, WAIT);
    expect(container.querySelector("[data-figure-control]")).toBeNull();
  });
});

describe("ask about a figure element (O14 option 1)", () => {
  const unitText = (index: number) => Array.from(RAW).slice(meta.units[index].start, meta.units[index].end).join("");
  const ask = async (container: HTMLElement, label: string, question: string) => {
    fireEvent.click(screen.getByText("Ask about this"));
    const select = screen.getByLabelText("Figure element") as HTMLSelectElement;
    const option = [...select.options].find((o) => o.textContent === label)!;
    fireEvent.change(select, { target: { value: option.value } });
    fireEvent.change(screen.getByLabelText("Your question about this element"), { target: { value: question } });
    fireEvent.click(screen.getByRole("button", { name: "Ask Little Aven" }));
    return container;
  };

  it("anchors the question to the unit that reveals the element, with its name", async () => {
    const onExplore = vi.fn();
    const { coordinator } = fakeCoordinator({});
    const { container } = mount(coordinator, [STEPPED], onExplore);
    await screen.findByRole("img", {}, WAIT);
    await ask(container, "Carbon dioxide", "  Where does it come from?  ");
    expect(onExplore).toHaveBeenCalledTimes(1);
    const [unit, text, question] = onExplore.mock.calls[0];
    // co2 is revealed by step 2, so the anchor is unit 2 (where its label is grounded).
    expect(unit.id).toBe(UNIT_IDS[1]);
    expect(text).toBe(unitText(1));
    expect(question).toBe("About “Carbon dioxide”: Where does it come from?");
    // The field is cleared after sending.
    expect((screen.getByLabelText("Your question about this element") as HTMLTextAreaElement).value).toBe("");
  });

  it("while stepping, offers only the shown elements and names the step", async () => {
    const onExplore = vi.fn();
    const { coordinator } = fakeCoordinator({ ...narrating, phase: "preparing" });
    const { container } = mount(coordinator, [STEPPED], onExplore);
    await screen.findByRole("img", {}, WAIT);
    fireEvent.click(screen.getByText("Ask about this"));
    const options = [...(screen.getByLabelText("Figure element") as HTMLSelectElement).options].map((o) => o.textContent);
    expect(options).toEqual(["Light energy", "Water", "Chloroplast"]); // step 1 only
    await ask(container, "Chloroplast", "What happens inside?");
    const [unit, , question] = onExplore.mock.calls[0];
    expect(unit.id).toBe(UNIT_IDS[0]);
    expect(question).toBe("About “Chloroplast” (step 1 of 3): What happens inside?");
  });

  it("renders no Ask control without a handler, and sends nothing for an empty question", async () => {
    const { coordinator } = fakeCoordinator({});
    mount(coordinator);
    await screen.findByRole("img", {}, WAIT);
    expect(screen.queryByText("Ask about this")).toBeNull();
    cleanup();
    const onExplore = vi.fn();
    mount(fakeCoordinator({}).coordinator, [STEPPED], onExplore);
    await screen.findByRole("img", {}, WAIT);
    fireEvent.click(screen.getByText("Ask about this"));
    expect(screen.getByRole("button", { name: "Ask Little Aven" })).toBeDisabled();
    expect(onExplore).not.toHaveBeenCalled();
  });
});

describe("narration state that cannot be read", () => {
  it("a throwing getSnapshot draws the complete figure, not the error boundary", async () => {
    const info = vi.spyOn(console, "info").mockImplementation(() => undefined);
    const source = { subscribe: () => () => undefined, getSnapshot: () => { throw new Error("snapshot unavailable"); } };
    const { container } = mount(source as never);
    await expectComplete(container);
    expect(info).toHaveBeenCalledWith("[lesson-figure] narration state unreadable, shown complete", expect.any(Error));
    expect(info).not.toHaveBeenCalledWith("[lesson-figure] render_failed", expect.anything());
  });

  it("a throwing subscribe draws the complete figure even while that message is narrating", async () => {
    vi.spyOn(console, "info").mockImplementation(() => undefined);
    const { coordinator } = fakeCoordinator({ ...narrating, phase: "playing" });
    const source = { getSnapshot: coordinator.getSnapshot, subscribe: () => { throw new Error("cannot subscribe"); } };
    const { container } = mount(source as never);
    await expectComplete(container);
  });

  it("a snapshot of an unexpected shape draws the complete figure", async () => {
    vi.spyOn(console, "info").mockImplementation(() => undefined);
    // batch matches this message, so the step rule reads homeTargets, which is missing.
    const { coordinator } = fakeCoordinator({ ...narrating, homeTargets: undefined as never });
    const { container } = mount(coordinator);
    await expectComplete(container);
  });

  it("recovers: once a later read succeeds, the figure follows narration again", async () => {
    vi.spyOn(console, "info").mockImplementation(() => undefined);
    const { coordinator, set } = fakeCoordinator({ ...narrating, phase: "preparing" });
    let failing = true;
    const source = {
      subscribe: coordinator.subscribe,
      getSnapshot: () => { if (failing) throw new Error("not yet"); return coordinator.getSnapshot(); },
    };
    const { container } = mount(source as never);
    await expectComplete(container);
    failing = false;
    act(() => set({ phase: "preparing" }));
    expect(nodes(container)).toEqual(["le", "w", "c"]);
    expect(screen.getByText("Step 1 of 3")).toBeInTheDocument();
    act(() => set({ progress: progress("completed", "started"), target: { source: { messageId: "2", unitId: UNIT_IDS[1] } } as never, phase: "playing" }));
    expect(nodes(container)).toEqual(["le", "w", "co2", "c"]);
  });
});

describe("labels revealed by a later step", () => {
  it("are fitted to their box too, not only the labels of the first step", async () => {
    const { default: FigureView } = await import("@/components/chat/home/FigureView");
    // jsdom has no text metrics: report every line as too wide, so each one must be compressed.
    Object.defineProperty(SVGElement.prototype, "getComputedTextLength", { value: () => 999, configurable: true });
    try {
      const { container, rerender } = render(<FigureView figure={STEPPED} step={1} />);
      rerender(<FigureView figure={STEPPED} step={STEPPED.plan.steps!.length} />);
      const lines = [...container.querySelectorAll("[data-figure-node] tspan")];
      expect(lines.length).toBe((STEPPED as FlowRecord).plan.nodes.length);
      for (const line of lines) expect(line.getAttribute("textLength")).not.toBeNull();
    } finally {
      delete (SVGElement.prototype as unknown as Record<string, unknown>).getComputedTextLength;
    }
  });
});
