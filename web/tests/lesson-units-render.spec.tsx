import { act, fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import LessonUnits from "@/components/chat/home/LessonUnits";
import AssistantResponse from "@/components/common/AssistantResponse";
import { ChatMessageList } from "@/features/chat/messages";
import { initI18n } from "@/i18n/init";
import { lessonUnitsMetadata } from "@/lib/lesson-units";

initI18n("en");

const RAW = [
  "## Slope",
  "",
  "The slope of a line measures how steeply it rises.",
  "",
  "> Slope is rise over run.",
  "",
  "A second paragraph about intercepts and where a line crosses the axis.",
  "",
  "- the intercept is where x is zero",
  "- the slope is rise over run",
  "",
  "Next: try computing the slope between (1, 2) and (3, 6).",
].join("\n");

const meta = lessonUnitsMetadata(RAW);
const text = (node: Element) => (node.textContent ?? "").replace(/\s+/g, "");

const base = { rawContent: RAW, content: RAW, streaming: false };

describe("LessonUnits", () => {
  it("renders one data-unit-id element per valid settled unit", () => {
    expect(meta.status).toBe("ok");
    const { container } = render(<LessonUnits {...base} lessonUnits={meta} />);
    const rendered = [...container.querySelectorAll("[data-unit-id]")];
    expect(rendered.map((el) => el.getAttribute("data-unit-id"))).toEqual(meta.units.map((u) => u.id));
    expect(rendered.map((el) => el.getAttribute("data-unit-kind"))).toEqual(meta.units.map((u) => u.kind));
    // Roving tabindex: exactly one unit is tabbable.
    expect(rendered.filter((el) => el.getAttribute("tabindex") === "0")).toHaveLength(1);
  });

  it("falls back to the whole message, logging once, on malformed metadata", () => {
    const info = vi.spyOn(console, "info").mockImplementation(() => undefined);
    const bad = { ...meta, units: [{ ...meta.units[0], end: 99999 }] };
    const { container, rerender } = render(<LessonUnits {...base} lessonUnits={bad} />);
    expect(container.querySelector("[data-unit-id]")).toBeNull();
    expect(container).toHaveTextContent("The slope of a line measures");
    rerender(<LessonUnits {...base} lessonUnits={bad} />);
    expect(info).toHaveBeenCalledTimes(1);
  });

  it("falls back to the whole message for status fallback", () => {
    vi.spyOn(console, "info").mockImplementation(() => undefined);
    const { container } = render(
      <LessonUnits {...base} lessonUnits={{ v: "lu1", status: "fallback", reason: "cross_unit_refs", units: [] }} />,
    );
    expect(container.querySelector("[data-unit-id]")).toBeNull();
    expect(container).toHaveTextContent("A second paragraph");
  });

  it("gives the next unit no explore button and explores the others", () => {
    const onExplore = vi.fn();
    const { container } = render(<LessonUnits {...base} lessonUnits={meta} onExplore={onExplore} />);
    const next = container.querySelector('[data-unit-kind="next"]') as HTMLElement;
    expect(next).not.toBeNull();
    expect(next.querySelector("button")).toBeNull();
    const buttons = screen.getAllByRole("button", { name: "Explore this part" });
    expect(buttons).toHaveLength(meta.units.length - 1);
    fireEvent.click(buttons[0]);
    expect(onExplore).toHaveBeenCalledWith(meta.units[0], expect.stringContaining("Slope"));
    const second = container.querySelector(`[data-unit-id="${meta.units[1].id}"]`) as HTMLElement;
    fireEvent.keyDown(second, { key: "Enter" });
    expect(onExplore).toHaveBeenCalledTimes(2);
    fireEvent.keyDown(next, { key: "Enter" });
    expect(onExplore).toHaveBeenCalledTimes(2);
  });

  it("moves focus between units with the arrow keys", () => {
    const { container } = render(<LessonUnits {...base} lessonUnits={meta} />);
    const units = [...container.querySelectorAll<HTMLElement>("[data-unit-id]")];
    act(() => units[0].focus());
    fireEvent.keyDown(units[0], { key: "ArrowDown" });
    expect(document.activeElement).toBe(units[1]);
    expect(units[1]).toHaveAttribute("tabindex", "0");
    fireEvent.keyDown(units[1], { key: "ArrowUp" });
    expect(document.activeElement).toBe(units[0]);
  });

  it("disables explore while streaming and says why", () => {
    const onExplore = vi.fn();
    render(<LessonUnits {...base} streaming onExplore={onExplore} />);
    const buttons = screen.getAllByRole("button", { name: "Available when this part finishes" });
    expect(buttons.length).toBeGreaterThan(0);
    for (const button of buttons) {
      expect(button).toHaveAttribute("aria-disabled", "true");
      fireEvent.click(button);
    }
    expect(onExplore).not.toHaveBeenCalled();
  });

  it("AT16: unit texts concatenated equal the whole-message text", () => {
    const whole = render(<AssistantResponse content={RAW} />);
    const wholeText = text(whole.container);
    whole.unmount();
    const { container } = render(<LessonUnits {...base} lessonUnits={meta} />);
    const perUnit = [...container.querySelectorAll("[data-unit-id]")].map(text).join("");
    expect(perUnit).toBe(wholeText);
  });
});

describe("ChatMessageList lesson mode", () => {
  const messages = [
    { id: 1, role: "user" as const, content: "teach me slope" },
    { id: 2, role: "assistant" as const, content: RAW, rawContent: RAW, lessonUnits: meta, events: [] },
  ];
  const renderList = (lessonReader: boolean) =>
    render(
      <ChatMessageList
        messages={messages}
        isStreaming={false}
        lessonReader={lessonReader}
        onCopyAssistantMessage={async () => undefined}
        onRegenerateMessage={() => undefined}
      />,
    );

  it("does not use units when lesson mode is off", () => {
    const { container } = renderList(false);
    expect(container.querySelector("[data-unit-id]")).toBeNull();
    expect(container).toHaveTextContent("A second paragraph");
  });

  it("uses units for a settled answer when lesson mode is on", () => {
    const { container } = renderList(true);
    expect(container.querySelectorAll("[data-unit-id]")).toHaveLength(meta.units.length);
  });
});
