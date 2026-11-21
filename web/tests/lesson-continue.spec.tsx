import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { ChatMessageList } from "@/features/chat/messages";
import { initI18n } from "@/i18n/init";

initI18n("en");

const STRETCH = { stretch: true, next: "slope from two points" };
const user = { id: 1, role: "user" as const, content: "teach me slope" };
const reply = (id: number, lesson: { stretch: boolean; next: string | null } | null = STRETCH) => ({
  id,
  role: "assistant" as const,
  content: "A line rises.\n\nNext: slope from two points",
  events: [],
  ...(lesson ? { lesson } : {}),
});

function renderList(
  messages: Parameters<typeof ChatMessageList>[0]["messages"],
  props: Partial<Parameters<typeof ChatMessageList>[0]> = {},
) {
  const onContinueLesson = vi.fn();
  const view = render(
    <ChatMessageList
      messages={messages}
      isStreaming={false}
      lessonGeneration
      lessonMode
      onContinueLesson={onContinueLesson}
      onCopyAssistantMessage={async () => undefined}
      onRegenerateMessage={() => undefined}
      {...props}
    />,
  );
  return { ...view, onContinueLesson };
}

const button = () => screen.queryByRole("button", { name: "Continue" });

describe("Lesson Continue control", () => {
  it("shows under the last marked stretch and sends its persisted id", () => {
    const { onContinueLesson } = renderList([user, reply(2)]);
    fireEvent.click(button()!);
    expect(onContinueLesson).toHaveBeenCalledExactlyOnceWith(2);
  });

  it("only appears under the last assistant message", () => {
    renderList([user, reply(2), { id: 3, role: "user", content: "ok" }, reply(4)]);
    expect(screen.getAllByRole("button", { name: "Continue" })).toHaveLength(1);
  });

  it.each([
    ["the generation flag is off", [user, reply(2)], { lessonGeneration: false }],
    ["lesson mode is off", [user, reply(2)], { lessonMode: false }],
    ["a turn is active", [user, reply(2)], { isStreaming: true }],
    ["next is null", [user, reply(2, { stretch: true, next: null })], {}],
    ["next is empty", [user, reply(2, { stretch: true, next: "  " })], {}],
    ["the reply is not a stretch", [user, reply(2, { stretch: false, next: "x" })], {}],
    ["the reply has no lesson marker", [user, reply(2, null)], {}],
    ["the reply is not persisted", [user, reply(-5)], {}],
  ])("is hidden when %s", (_name, messages, props) => {
    renderList(messages as never, props as never);
    expect(button()).toBeNull();
  });

  it("is hidden when an earlier stretch is no longer the last assistant message", () => {
    renderList([user, reply(2), { id: 3, role: "user", content: "why?" }, reply(4, null)]);
    expect(button()).toBeNull();
  });
});

describe("Continue user rows", () => {
  it("render as a divider that keeps the message id attributes", () => {
    const { container } = renderList(
      [
        { ...user, parentMessageId: null },
        { ...reply(2), parentMessageId: 1 },
        { id: 3, role: "user", content: "Continue the lesson.", lessonContinue: true, parentMessageId: 2 },
        { ...reply(4), parentMessageId: 3 },
      ],
      { lessonMode: false },
    );
    const divider = container.querySelector("[data-lesson-continue-divider]") as HTMLElement;
    expect(divider).toHaveAttribute("data-chat-message-id", "3");
    expect(divider).toHaveAttribute("data-chat-message-role", "user");
    expect(divider).toHaveTextContent("Continued");
    expect(screen.queryByText("Continue the lesson.")).toBeNull();
  });
});
