import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { createRef } from "react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";

import SessionViewerPanel, { TUTOR_LOOKUP_WAIT_MS, type SessionViewerPanelHandle } from "@/components/chat/home/SessionViewerPanel";
import { QuizFollowupProvider } from "@/context/QuizFollowupContext";
import { initI18n } from "@/i18n/init";
import { buildSessionActivity } from "@/lib/session-activity";
import { getLessonCapabilities, getSession, listExplorations } from "@/lib/session-api";

// A figure's "Ask about this" (O14 option 1) reuses the Little Aven open path with the
// learner's own question in place of the automatic explanation.

vi.mock("@/components/tasks/TaskPanelSection", () => ({ default: () => null }));
vi.mock("@/components/common/MarkdownRenderer", () => ({
  default: ({ content }: { content: string }) => <div>{content}</div>,
}));
vi.mock("@/components/quiz/FollowupChatComposer", () => ({ default: () => <div data-testid="composer" /> }));

const sends = vi.hoisted(() => ({ requests: [] as Record<string, unknown>[] }));
vi.mock("@/features/chat/transport/UnifiedTurnClient", () => ({
  UnifiedTurnClient: class {
    connected = true;
    connect() {}
    disconnect() {}
    send(request: Record<string, unknown>) { sends.requests.push(request); }
    sendAwaitingAck() { return Promise.resolve(true); }
  },
}));
vi.mock("@/lib/session-api", () => ({ getLessonCapabilities: vi.fn(), listExplorations: vi.fn(), getSession: vi.fn() }));

initI18n("en");

const UNIT_TEXT = "The server responds with a SYN-ACK segment.";
const selection = {
  selectedText: UNIT_TEXT,
  parentSessionId: "s1",
  sourceMessageId: 7,
  sourceMessageText: `Intro.\n\n${UNIT_TEXT}`,
  sourceMessageRole: "assistant" as const,
};
const QUESTION = "About “SYN-ACK” (step 2 of 3): why does the server acknowledge first?";
const answered = {
  session_id: "child-1", title: "Little Aven", message_count: 2, updated_at: 1, anchor_state: "source_present" as const,
  anchor: { source_message_id: 7, quote: UNIT_TEXT, unit_contract: null, unit_id: null, unit_hash: null, root_session_id: "s1", depth: 1 },
};

function Panel({ panelRef }: { panelRef: React.Ref<SessionViewerPanelHandle> }) {
  return (
    <QuizFollowupProvider>
      <SessionViewerPanel ref={panelRef} open sessionId="s1" activity={buildSessionActivity([])} onClose={() => {}} onAutoOpen={() => {}} />
    </QuizFollowupProvider>
  );
}

const caps = (selectionActions: string[]) => ({
  explorations: true, reader: true, generation: true, grounded_exploration_anchors: true, explainer: true,
  selection_actions: selectionActions,
});

beforeEach(() => {
  sends.requests.length = 0;
  vi.mocked(getLessonCapabilities).mockResolvedValue(caps(["explain"]));
  vi.mocked(listExplorations).mockResolvedValue([answered]);
  vi.mocked(getSession).mockResolvedValue({
    session_id: "child-1",
    messages: [
      { role: "user", content: "Explain this.", events: [] },
      { role: "assistant", content: "It is the second handshake message.", events: [] },
    ],
  } as unknown as Awaited<ReturnType<typeof getSession>>);
});

afterEach(cleanup);

it("sends the learner's question as a follow-up even when the thread already has an answer", async () => {
  const ref = createRef<SessionViewerPanelHandle>();
  render(<Panel panelRef={ref} />);
  await act(async () => { ref.current!.openSelectionTutorTab(selection, "en", QUESTION); });
  await waitFor(() => expect(sends.requests).toHaveLength(1));
  const request = sends.requests[0];
  expect(request).toMatchObject({ content: QUESTION, session_id: "child-1" });
  const context = request.selection_tutor_context as Record<string, unknown>;
  expect(context).toMatchObject({ parent_session_id: "s1", source_message_id: 7, selected_text: UNIT_TEXT });
  // A free question, not the "explain" action.
  expect(context).not.toHaveProperty("action");
});

it("does not need the explain action for a learner's own question", async () => {
  vi.mocked(getLessonCapabilities).mockResolvedValue(caps([]));
  vi.mocked(listExplorations).mockResolvedValue([]);
  const ref = createRef<SessionViewerPanelHandle>();
  render(<Panel panelRef={ref} />);
  await act(async () => { ref.current!.openSelectionTutorTab(selection, "en", QUESTION); });
  await waitFor(() => expect(sends.requests).toHaveLength(1));
  expect(sends.requests[0]).toMatchObject({ content: QUESTION });
});

it("the automatic explanation still waits on an answered thread (unchanged)", async () => {
  const ref = createRef<SessionViewerPanelHandle>();
  render(<Panel panelRef={ref} />);
  await act(async () => { ref.current!.openSelectionTutorTab(selection, "en"); });
  expect(await screen.findByText("It is the second handshake message.")).toBeInTheDocument();
  expect(sends.requests).toHaveLength(0);
});

it("a failed lookup keeps the question for Retry", async () => {
  vi.mocked(listExplorations).mockRejectedValue(new Error("offline"));
  const ref = createRef<SessionViewerPanelHandle>();
  render(<Panel panelRef={ref} />);
  await act(async () => { ref.current!.openSelectionTutorTab(selection, "en", QUESTION); });
  expect(await screen.findByRole("alert")).toBeInTheDocument();
  expect(sends.requests).toHaveLength(0);
  vi.mocked(listExplorations).mockResolvedValue([]);
  await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Retry" })); });
  await waitFor(() => expect(sends.requests).toHaveLength(1));
  expect(sends.requests[0]).toMatchObject({ content: QUESTION });
});

// Without the explainer the tab is the manual Little Aven path; a figure question must still be sent.
const manualCaps = { ...caps([]), explainer: false };

it("without the explainer, the question is sent from the manual thread", async () => {
  vi.mocked(getLessonCapabilities).mockResolvedValue(manualCaps);
  const ref = createRef<SessionViewerPanelHandle>();
  render(<Panel panelRef={ref} />);
  await act(async () => { ref.current!.openSelectionTutorTab(selection, "en", QUESTION); });
  await waitFor(() => expect(sends.requests).toHaveLength(1));
  expect(sends.requests[0]).toMatchObject({ content: QUESTION, session_id: "child-1" });
});

it("without the explainer, a slow lookup does not drop the question", async () => {
  vi.mocked(getLessonCapabilities).mockResolvedValue(manualCaps);
  let finish: (rows: (typeof answered)[]) => void = () => undefined;
  vi.mocked(listExplorations).mockReturnValue(new Promise((resolve) => { finish = resolve; }));
  const ref = createRef<SessionViewerPanelHandle>();
  render(<Panel panelRef={ref} />);
  await act(async () => { ref.current!.openSelectionTutorTab(selection, "en", QUESTION); });
  // Past the wait after which the manual path opens a speculative tab for a plain selection.
  await act(async () => { await new Promise((r) => setTimeout(r, TUTOR_LOOKUP_WAIT_MS + 200)); });
  await act(async () => { finish([answered]); });
  await waitFor(() => expect(sends.requests).toHaveLength(1));
  expect(sends.requests[0]).toMatchObject({ content: QUESTION, session_id: "child-1" });
}, 15_000);
