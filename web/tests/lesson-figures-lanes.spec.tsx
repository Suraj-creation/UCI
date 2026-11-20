import { readFileSync } from "node:fs";
import path from "node:path";

import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import FigureView from "@/components/chat/home/FigureView";
import LessonUnits from "@/components/chat/home/LessonUnits";
import { initI18n } from "@/i18n/init";
import type { LanesRecord } from "@/lib/lesson-figures";
import { lessonUnitsMetadata, sliceByCodePoints } from "@/lib/lesson-units";

// Proposal B: sequence_lanes_v1, an exchange between actors, drawn and said in message order.

initI18n("en");

const data = JSON.parse(
  readFileSync(path.resolve(process.cwd(), "../tests/fixtures/lesson_figure_cases.json"), "utf8"),
) as { contents: Record<string, string>; cases: { name: string; figures: unknown }[] };
const figureOf = (name: string) => (data.cases.find((c) => c.name === name)!.figures as LanesRecord[])[0];
const TCP = figureOf("valid_lanes_steps_tcp");
const DNS = figureOf("valid_lanes_three_actors_repeated_labels");
const NO_NARRATION = { subscribe: () => () => undefined, getSnapshot: () => null };

afterEach(cleanup);

const messages = (container: HTMLElement) =>
  [...container.querySelectorAll("[data-figure-message]")].map((g) => g.getAttribute("data-figure-message"));
const textVersion = (container: HTMLElement) => [...container.querySelectorAll("details li")].map((li) => li.textContent);

describe("sequence_lanes_v1", () => {
  it("draws one lane per actor with its lifeline, and one arrow per message from sender to recipient", () => {
    const { container } = render(<FigureView figure={TCP} />);
    const lanes = [...container.querySelectorAll("[data-figure-lane]")];
    expect(lanes.map((lane) => lane.textContent)).toEqual(["client", "server"]);
    for (const lane of lanes) expect(lane.querySelector("line")!.getAttribute("stroke-dasharray")).toBe("4 4");
    expect(messages(container)).toEqual(["m1", "m2", "m3"]);
    const x = (laneId: string) => Number(container.querySelector(`[data-figure-lane="${laneId}"] line`)!.getAttribute("x1"));
    for (const message of TCP.plan.messages) {
      const arrow = container.querySelector(`[data-figure-message="${message.id}"] line`)!;
      // The arrowhead is at x2, so x1 -> x2 is the direction of the message.
      expect([Number(arrow.getAttribute("x1")), Number(arrow.getAttribute("x2"))]).toEqual([x(message.from), x(message.to)]);
      expect(arrow.getAttribute("marker-end")).toMatch(/^url\(#.+-arrow\)$/);
      expect(container.querySelector(`[data-figure-message="${message.id}"] text`)!.textContent).toBe(message.label);
    }
  });

  it("says who sends what to whom, in order, after naming the participants", () => {
    const { container } = render(<FigureView figure={TCP} />);
    expect(textVersion(container)).toEqual([
      "client sends SYN to server",
      "server sends SYN-ACK to client",
      "client sends ACK to server",
    ]);
    expect(container.querySelector("details p")!.textContent).toBe("Participants: client and server");
    expect(screen.getByRole("img").querySelector("desc")!.textContent).toBe(
      "Participants: client and server; client sends SYN to server; server sends SYN-ACK to client; client sends ACK to server",
    );
    expect(container.querySelector("ol")).not.toBeNull();
  });

  it("three actors and a repeated message label keep their order and direction", () => {
    const { container } = render(<FigureView figure={DNS} onAsk={() => undefined} />);
    // Repeated labels ("query" twice) stay distinguishable in the Ask picker.
    const options = [...container.querySelectorAll("option")].map((o) => o.textContent);
    expect(new Set(options).size).toBe(options.length);
    expect(container.querySelector("details p")!.textContent).toBe("Participants: browser, resolver, and name server");
    expect(textVersion(container)).toEqual([
      "browser sends query to resolver",
      "resolver sends query to name server",
      "name server sends answer to resolver",
      "resolver sends answer to browser",
    ]);
  });

  it("reveals whole messages step by step: unrevealed messages are not in the DOM, and nothing moves", () => {
    const { container, rerender } = render(<FigureView figure={TCP} step={null} />);
    const geometry = () =>
      Object.fromEntries(
        [...container.querySelectorAll("[data-figure-message] line, [data-figure-lane] line, [data-figure-lane] rect")].map((el) => [
          `${el.closest("g")!.getAttribute("data-figure-message") ?? el.closest("g")!.getAttribute("data-figure-lane")}-${el.tagName}`,
          ["x1", "x2", "y1", "y2", "x", "y"].map((a) => el.getAttribute(a)).join(","),
        ]),
      );
    const complete = geometry();
    const svgSize = () => [screen.getByRole("img").getAttribute("width"), screen.getByRole("img").getAttribute("height")];
    const size = svgSize();
    for (const [step, shown] of [[1, ["m1"]], [2, ["m1", "m2"]], [3, ["m1", "m2", "m3"]]] as const) {
      rerender(<FigureView figure={TCP} step={step} />);
      expect(messages(container)).toEqual(shown);
      // Lanes are always drawn; every revealed element sits exactly where it sits in the complete figure.
      expect(container.querySelectorAll("[data-figure-lane]")).toHaveLength(2);
      for (const [key, value] of Object.entries(geometry())) expect(value).toBe(complete[key]);
      expect(svgSize()).toEqual(size);
      // Only this step's message is marked new, by a heavier arrow and a word.
      const marked = container.querySelector("[data-figure-new]")!;
      expect(marked.getAttribute("data-figure-message")).toBe(shown[shown.length - 1]);
      expect(marked.querySelector("line")!.getAttribute("stroke-width")).toBe("3");
      expect(marked.textContent).toContain("New");
      // The text version follows the step.
      expect(textVersion(container)).toHaveLength(shown.length);
      expect(screen.getByText(`Step ${step} of 3`)).toBeInTheDocument();
    }
  });

  it("Ask offers the actors and the shown messages, and anchors a message to the unit that explains it", async () => {
    const raw = data.contents.c8;
    const meta = lessonUnitsMetadata(raw);
    const onExplore = vi.fn();
    const { container } = render(
      <LessonUnits rawContent={raw} content={raw} streaming={false} lessonUnits={meta} lessonFigures={[TCP]} figureSource={NO_NARRATION} onExplore={onExplore} />,
    );
    await screen.findByRole("img", { name: TCP.title }, { timeout: 5000 });
    const select = screen.getByLabelText("Figure element") as HTMLSelectElement;
    expect([...select.options].map((o) => o.textContent)).toEqual([
      "client", "server", "client sends SYN to server", "server sends SYN-ACK to client", "client sends ACK to server",
    ]);
    fireEvent.change(select, { target: { value: "m2" } });
    fireEvent.change(screen.getByLabelText("Your question about this element"), { target: { value: "Why does the server answer?" } });
    fireEvent.click(screen.getByRole("button", { name: "Ask Little Aven" }));
    expect(onExplore).toHaveBeenCalledTimes(1);
    const [unit, text, question] = onExplore.mock.calls[0];
    // SYN-ACK is revealed by step 2, so the question is anchored to the second unit.
    expect(unit.id).toBe(TCP.plan.steps![1].unit_id);
    expect(text).toBe(sliceByCodePoints(raw, unit.start, unit.end));
    expect(question).toBe("About “server sends SYN-ACK to client”: Why does the server answer?");
    expect(container.textContent).toContain("The server replies to the client with a SYN-ACK segment.");
  });

  it("an invalid lanes record draws nothing and keeps the lesson", async () => {
    const raw = data.contents.c8;
    const bad = { ...TCP, plan: { ...TCP.plan, messages: TCP.plan.messages.map((m, i) => (i ? m : { ...m, to: m.from })) } };
    const info = vi.spyOn(console, "info").mockImplementation(() => undefined);
    const { container } = render(
      <LessonUnits rawContent={raw} content={raw} streaming={false} lessonUnits={lessonUnitsMetadata(raw)} lessonFigures={[bad]} figureSource={NO_NARRATION} />,
    );
    await vi.waitFor(() => expect(info).toHaveBeenCalledWith("[lesson-figure] not shown: message_self"));
    expect(container.querySelector("[data-lesson-figure]")).toBeNull();
    expect(container.textContent).toContain("First, the client sends a SYN segment");
    info.mockRestore();
  });
});
