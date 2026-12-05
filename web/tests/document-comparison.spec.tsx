import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";

import { ChatMessageList } from "@/features/chat/messages";
import DocumentComparison from "@/components/chat/home/DocumentComparison";
import { AssistantThreadMessage } from "@/components/quiz/QuizFollowupTabBody";
import type { StreamEvent } from "@/features/chat/model/protocol";
import { initI18n } from "@/i18n/init";
import { apiFetch } from "@/lib/api";
import { lessonUnitsMetadata } from "@/lib/lesson-units";
import type { PdfDocumentViewProps } from "@/components/reading/PdfDocumentView";

initI18n("en");
vi.mock("@/lib/api", async (original) => ({
  ...await original<typeof import("@/lib/api")>(), apiUrl: (path: string) => path, apiFetch: vi.fn(),
}));
vi.mock("@/components/chat/home/DocumentPeekRegion", () => ({ default: () => null }));
vi.mock("@/components/reading/PdfDocumentView", async () => {
  const { useEffect } = await import("react");
  return {
    PdfDocumentView({ materialId, jump, onDraw }: PdfDocumentViewProps) {
      useEffect(() => {
        if (jump?.targetId) onDraw?.({ targetId: jump.targetId, paint: "canvas" });
      }, [jump, onDraw]);
      return <div data-target-id={jump?.targetId}>{materialId} page {jump?.locator}</div>;
    },
  };
});

function side(title: string, material_id: string, source_handle: string, quote: string) {
  const target_id = `${material_id}@2#7:4-28`;
  return {
    title, material_id, source_handle, quote, target_id,
    verified: true, material_revision: 2, locator: 7, page_label: "21",
    material: { title, kind: "pdf", unit_count: 12, filename: `${title}.pdf` },
    anchor: { id: target_id, rects: [[0.1, 0.2, 0.8, 0.3]] },
  };
}

const first = side("First handbook", "abcd1234", "d1", "Define the sample space before assigning probabilities.");
const second = side("Second handbook", "ef125678", "d2", "A sample space is the set of all possible outcomes.");
const event: StreamEvent = {
  type: "tool_result", source: "immersive_reading", stage: "responding", content: "", seq: 2,
  turn_id: "compare-turn", session_id: "test-chat", timestamp: 1,
  metadata: { tool: "reader_compare", tool_metadata: {
    reader_action: "compare", verified: true, sides: [first, second],
    relationship: "extension", confidence: "high",
    rationale: "The second passage gives the definition needed by the first.",
    limitations: "Neither passage establishes a probability measure.",
  } },
};

const answer = "Here is how the definitions relate [d1 p.7] [d2 p.7].";

function resolveFixtures(override?: (material: typeof first) => Response | undefined) {
  vi.mocked(apiFetch).mockImplementation(async (url, options) => {
    if (options?.method === "POST") return Response.json({ ok: true });
    const material = String(url).includes(encodeURIComponent(first.target_id)) ? first : second;
    return override?.(material) ?? Response.json({
      evidence_id: material.target_id, status: "current", material_id: material.material_id, revision: 2,
      id_revision: 2, locator: 7, text: material.quote, anchored: true, rects: material.anchor.rects,
    });
  });
}

it("opens two independent passages and posts both exact receipts without moving the reader", async () => {
  vi.spyOn(HTMLElement.prototype, "getBoundingClientRect").mockReturnValue({
    x: 12, y: 12, left: 12, top: 12, width: 90, height: 90, right: 102, bottom: 102, toJSON: () => ({}),
  });
  resolveFixtures();
  const openDocument = vi.fn();
  const question = vi.fn();
  render(<ChatMessageList messages={[{
    id: 1, role: "assistant", content: answer, events: [event],
  }]} isStreaming={false} sessionId="test-chat" onRegenerateMessage={vi.fn()}
    onCopyAssistantMessage={vi.fn()} onOpenDocument={openDocument} onQuestionEvidence={question} />);
  const trigger = await screen.findByRole("button", { name: "Inspect evidence" });
  expect(screen.queryByRole("dialog")).toBeNull();
  trigger.focus();
  fireEvent.click(trigger);
  const view = within(await screen.findByRole("dialog", { name: "Evidence view" }));
  const left = within(await view.findByRole("region", { name: /First handbook/ }));
  const right = within(await view.findByRole("region", { name: /Second handbook/ }));
  expect(await left.findByText("abcd1234 page 7")).toBeInTheDocument();
  expect(await right.findByText("ef125678 page 7")).toBeInTheDocument();
  await waitFor(() => {
    const visible = vi.mocked(apiFetch).mock.calls.flatMap(([, init]) =>
      init?.method === "POST" ? [JSON.parse(String(init.body))] : [],
    ).filter(({ state, surface, turn_id }) => state === "visible" && surface === "panel" && turn_id === "compare-turn");
    expect(visible.map(({ target_id }) => target_id)).toEqual(expect.arrayContaining([first.target_id, second.target_id]));
  });
  fireEvent.click(left.getByRole("button", { name: "Next page" }));
  expect(await left.findByText("abcd1234 page 8")).toBeInTheDocument();
  expect(right.getByText("ef125678 page 7")).toBeInTheDocument();
  fireEvent.click(view.getByRole("button", { name: "Back to where you were" }));
  expect(screen.queryByRole("dialog")).toBeNull();
  expect(trigger).toHaveFocus();
  expect(openDocument).not.toHaveBeenCalled();

  fireEvent.click(trigger);
  const reopened = within(await screen.findByRole("dialog", { name: "Evidence view" }));
  const excluded = within(reopened.getByRole("region", { name: /Second handbook/ }));
  fireEvent.click(excluded.getByRole("checkbox", { name: "Include in follow-up" }));
  fireEvent.click(reopened.getByRole("button", { name: "Ask about this comparison" }));
  await waitFor(() => expect(question).toHaveBeenCalledOnce());
  expect(question.mock.calls[0][0]).toContain(first.quote);
  expect(question.mock.calls[0][0]).not.toContain("Second handbook");
  expect(question.mock.calls[0][0]).not.toContain(second.quote);
});

it.each([
  ["stale", "This document has changed since this passage was shown."],
  ["forbidden", "This document is unavailable."],
] as const)("rechecks selected sources before drafting when one becomes %s", async (status, notice) => {
  const currentQuote = "The current source defines a sample space before assigning probabilities.";
  let changed = false;
  resolveFixtures(material => {
    if (!changed) return undefined;
    if (material === second) {
      return status === "forbidden" ? new Response(null, { status: 403 }) : Response.json({
        evidence_id: second.target_id, material_id: second.material_id, revision: 3, id_revision: 2,
        status: "stale", locator: 7,
      });
    }
    return Response.json({
      evidence_id: first.target_id, material_id: first.material_id, revision: 2, id_revision: 2,
      locator: 7, status: "current", text: currentQuote, anchored: true, rects: first.anchor.rects,
    });
  });
  const question = vi.fn();
  render(<DocumentComparison event={event} onQuestion={question} />);
  fireEvent.click(screen.getByRole("button", { name: "Inspect evidence" }));
  const view = within(await screen.findByRole("dialog", { name: "Evidence view" }));
  const right = within(view.getByRole("region", { name: /Second handbook/ }));
  expect(await right.findByText("ef125678 page 7")).toBeVisible();

  changed = true;
  fireEvent.click(view.getByRole("button", { name: "Ask about this comparison" }));
  expect(await right.findByText(notice)).toBeVisible();
  expect(question).not.toHaveBeenCalled();
  fireEvent.click(right.getByRole("checkbox", { name: "Include in follow-up" }));
  fireEvent.click(view.getByRole("button", { name: "Ask about this comparison" }));
  await waitFor(() => expect(question).toHaveBeenCalledOnce());
  const [draft] = question.mock.calls[0];
  expect(draft).toContain(currentQuote);
  expect(draft).not.toContain(first.quote);
  expect(draft).not.toContain(second.title);
  expect(draft).not.toContain(second.quote);
});

it("retains the narrated lesson body and citation links when a comparison arrives", async () => {
  resolveFixtures();
  const lesson = `## Two definitions\n\n${answer}\n`;
  const displayed = vi.fn();
  render(<ChatMessageList messages={[{
    id: 1, role: "assistant", content: lesson, lessonUnits: lessonUnitsMetadata(lesson), events: [event],
  }]} isStreaming={false} lessonReader sessionId="test-chat" onRegenerateMessage={vi.fn()}
    onCopyAssistantMessage={vi.fn()} onOpenDocument={vi.fn()} onLessonDisplayed={displayed} />);
  expect(await screen.findByRole("button", { name: "Inspect evidence" })).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "d1 p.7" })).toBeVisible();
  expect(displayed).toHaveBeenCalledWith(1, [expect.objectContaining({ kind: "section" })]);
});

it("offers the pair and exact citations in the interactive follow-up thread", async () => {
  resolveFixtures();
  render(<AssistantThreadMessage message={{
    role: "assistant", content: answer, turnId: event.turn_id, events: [event],
  }} index={1} isStreaming={false} lessonReader onOpenDocument={vi.fn()} onSubmitUserReply={vi.fn()} />);
  expect(await screen.findByRole("button", { name: "Inspect evidence" })).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "d2 p.7" })).toBeVisible();
});
