import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AssistantMessage } from "@/features/chat/messages/ChatMessageList";
import type { StreamEvent } from "@/features/chat/model/protocol";
import { initI18n } from "@/i18n/init";

vi.mock("@/hooks/useVoiceAutoplay", () => ({
  useVoiceAutoplay: () => ({ autoplayEnabled: false }),
}));
// jsdom does not compute the fold's clipping: keep its state, swap the wrapper.
vi.mock("@/components/activity", async (original) => ({
  ...(await original<typeof import("@/components/activity")>()),
  ActivityFold: ({ open, children }: { open: boolean; children: React.ReactNode }) => <div hidden={!open}>{children}</div>,
}));
initI18n("en");
afterEach(cleanup);

const answer = "The paper reports that the result holds in general.";
const ev = (type: StreamEvent["type"], metadata: Record<string, unknown> = {}, content = "") =>
  ({ type, content, metadata, source: "chat", stage: "responding", timestamp: 1 }) as StreamEvent;
const peekEvents = (offset: number) => [
  ev("tool_call", { call_id: "c1", tool_name: "reader_goto", assistant_content_offset: offset }),
  ev("tool_result", {
    call_id: "c1",
    tool_call_id: "c1",
    tool_metadata: {
      material_id: "abc12345",
      reader_action: "goto",
      locator: 4,
      quote: "the result",
      verified: true,
      material: { title: "Paper", filename: "paper.pdf", kind: "pdf", unit_count: 9 },
    },
  }),
  ev("done", { status: "completed" }),
];

describe("answer text around a document peek", () => {
  it.each([0, answer.length])("stays visible after reload (call offset %i)", (offset) => {
    render(
      <AssistantMessage
        msg={{ content: answer, events: peekEvents(offset) }}
        onOpenDocument={vi.fn()}
      />,
    );
    expect(screen.getByText(answer)).toBeVisible();
  });
});
