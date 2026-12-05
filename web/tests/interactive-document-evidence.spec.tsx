import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { AssistantThreadMessage } from "@/components/quiz/QuizFollowupTabBody";
import type { FollowupMessage } from "@/context/QuizFollowupContext";
import { initI18n } from "@/i18n/init";

initI18n("en");

const quote = "A neuron transmits information by changing its membrane potential.";
const reply: FollowupMessage = {
  role: "assistant",
  content: "The electrical signal travels along the axon.",
  events: [{
    type: "tool_result", source: "immersive_reading", stage: "responding", content: "",
    timestamp: 1, session_id: "child-session", turn_id: "voice-turn", seq: 1,
    metadata: { tool_metadata: {
      reader_action: "goto", material_id: "abcd1234", material_revision: 2, locator: 8, verified: true, quote,
      material: { title: "Neuroscience", filename: "book.md", kind: "markdown", unit_count: 20 },
    } },
  }],
};

it("renders the live voice follow-up's reader action and opens its highlighted passage only on request", async () => {
  const openDocument = vi.fn();
  render(<AssistantThreadMessage message={reply} index={1} isStreaming lessonReader
    onSubmitUserReply={vi.fn()} onOpenDocument={openDocument} />);

  expect(await screen.findByText(quote)).toBeInTheDocument();
  expect(openDocument).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole("button", { name: "Open document" }));
  expect(openDocument).toHaveBeenCalledWith(expect.objectContaining({
    material_id: "abcd1234", expectedRevision: 2, locator: 8, verified: true, quote,
  }), "focused");
});

it("keeps follow-up rendering unchanged when Living Document is disabled", () => {
  render(<AssistantThreadMessage message={reply} index={1} isStreaming={false} lessonReader
    onSubmitUserReply={vi.fn()} />);
  expect(screen.getByText(reply.content)).toBeInTheDocument();
  expect(screen.queryByText(quote)).toBeNull();
});
