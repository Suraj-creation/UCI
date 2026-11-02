import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { createRef, StrictMode } from "react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";

import SessionViewerPanel, {
  TUTOR_LOOKUP_WAIT_MS,
  type SessionViewerPanelHandle,
} from "@/components/chat/home/SessionViewerPanel";
import { QuizFollowupProvider } from "@/context/QuizFollowupContext";
import { initI18n } from "@/i18n/init";
import { buildSessionActivity } from "@/lib/session-activity";
import {
  getLessonCapabilities,
  getSession,
  listExplorations,
} from "@/lib/session-api";

vi.mock("@/components/tasks/TaskPanelSection", () => ({ default: () => null }));
vi.mock("@/components/common/MarkdownRenderer", () => ({
  default: ({ content }: { content: string }) => <div>{content}</div>,
}));
vi.mock("@/components/quiz/FollowupChatComposer", () => ({
  default: () => <div data-testid="composer" />,
}));

const sends = vi.hoisted(() => ({ count: 0, requests: [] as unknown[] }));
vi.mock("@/features/chat/transport/UnifiedTurnClient", () => ({
  UnifiedTurnClient: class {
    connected = true;
    connect() {}
    disconnect() {}
    send(request: unknown) {
      sends.count += 1;
      sends.requests.push(request);
    }
    sendAwaitingAck() {
      sends.count += 1;
      return Promise.resolve(true);
    }
  },
}));
vi.mock("@/lib/session-api", () => ({
  getLessonCapabilities: vi.fn(),
  listExplorations: vi.fn(),
  getSession: vi.fn(),
}));

initI18n("en");

const QUOTE = "rc is the child pid";
const selection = {
  selectedText: ` ${QUOTE} `,
  parentSessionId: "s1",
  sourceMessageId: 7,
  sourceMessageText: `int rc = fork(); ${QUOTE}`,
  sourceMessageRole: "assistant" as const,
};
const anchor = {
  source_message_id: 7,
  quote: QUOTE,
  unit_contract: null,
  unit_id: null,
  unit_hash: null,
  root_session_id: "s1",
  depth: 1,
};

function Panel({
  panelRef,
  visibleMessageIds,
}: {
  panelRef: React.Ref<SessionViewerPanelHandle>;
  visibleMessageIds?: number[];
}) {
  return (
    <QuizFollowupProvider>
      <SessionViewerPanel
        ref={panelRef}
        open
        sessionId="s1"
        activity={buildSessionActivity([])}
        onClose={() => {}}
        onAutoOpen={() => {}}
        visibleMessageIds={visibleMessageIds}
      />
    </QuizFollowupProvider>
  );
}

const closeButtons = () => screen.queryAllByRole("button", { name: "Close tab", hidden: true });

beforeEach(() => {
  sends.count = 0;
  sends.requests.length = 0;
  vi.mocked(getLessonCapabilities).mockResolvedValue({
    explorations: true,
    reader: false,
    generation: false,
    grounded_exploration_anchors: true,
  });
  vi.mocked(listExplorations).mockResolvedValue([
    {
      session_id: "child-1",
      title: "Little Aven",
      message_count: 2,
      updated_at: 1,
      anchor,
      anchor_state: "source_present",
    },
  ]);
  vi.mocked(getSession).mockResolvedValue({
    session_id: "child-1",
    messages: [
      { role: "user", content: "what is rc?", events: [] },
      { role: "assistant", content: "It is the fork result.", events: [] },
    ],
  } as unknown as Awaited<ReturnType<typeof getSession>>);
});

afterEach(cleanup);

it("keeps a queued first-open selection through StrictMode effect replay", async () => {
  let opened = false;
  render(<StrictMode><Panel panelRef={panel => {
    if (panel && !opened) {
      opened = true;
      panel.openSelectionTutorTab(selection, "en");
    }
  }} visibleMessageIds={[7]} /></StrictMode>);
  expect(await screen.findByText("It is the fork result.")).toBeVisible();
  expect(screen.queryByText("Preparing explanation…")).toBeNull();
  expect(closeButtons()).toHaveLength(1);
  expect(sends.count).toBe(0);
});

it("ignores a pending selection lookup after the viewer really unmounts", async () => {
  let resolveList!: (rows: Awaited<ReturnType<typeof listExplorations>>) => void;
  vi.mocked(listExplorations).mockImplementation(() => new Promise(resolve => { resolveList = resolve; }));
  const ref = createRef<SessionViewerPanelHandle>();
  const view = render(<Panel panelRef={ref} visibleMessageIds={[7]} />);
  await act(async () => { ref.current!.openSelectionTutorTab(selection, "en"); });
  view.unmount();
  await act(async () => { resolveList([{ session_id: "child-1", title: "Little Aven", message_count: 2,
    updated_at: 1, anchor, anchor_state: "source_present" }]); });
  expect(getSession).not.toHaveBeenCalled();
  expect(sends.count).toBe(0);
});

it("strict preparation reports real lookup failure instead of resolving an absent child", async () => {
  vi.mocked(listExplorations).mockRejectedValue(new Error("offline"));
  const ref = createRef<SessionViewerPanelHandle>();
  render(<Panel panelRef={ref} />);
  let result: unknown;
  await act(async () => { result = await ref.current!.prepareSelectionTutorTab(selection, "en"); });
  expect(result).toMatchObject({ status: "failed" });
  expect(closeButtons()).toHaveLength(0);
  expect(sends.count).toBe(0);
});

it("gated cap expansion coalesces activation, reuses history, and retries lookup without speculative sending", async () => {
  vi.mocked(getLessonCapabilities).mockResolvedValue({ explorations: true, reader: true, generation: true,
    grounded_exploration_anchors: true, explainer: true, selection_actions: ["explain"] });
  vi.mocked(listExplorations).mockRejectedValue(new Error("offline"));
  const ref = createRef<SessionViewerPanelHandle>();
  render(<Panel panelRef={ref} />);
  await act(async () => { ref.current!.openSelectionTutorTab(selection, "en"); });
  expect(await screen.findByRole("alert")).toHaveTextContent("could not open");
  expect(sends.count).toBe(0);
  vi.mocked(listExplorations).mockResolvedValue([]);
  await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Retry" })); });
  await waitFor(() => expect(sends.count).toBe(1));
  expect(sends.requests[0]).toMatchObject({ selection_tutor_context: { action: "explain", parent_session_id: "s1" } });
  await act(async () => {
    ref.current!.openSelectionTutorTab(selection, "en");
    ref.current!.openSelectionTutorTab(selection, "en");
  });
  expect(sends.count).toBe(1);
});

it("gated cap hydrates a stored answer before deciding whether an expansion is needed", async () => {
  vi.mocked(getLessonCapabilities).mockResolvedValue({ explorations: true, reader: true, generation: true,
    grounded_exploration_anchors: true, explainer: true, selection_actions: ["explain"] });
  const ref = createRef<SessionViewerPanelHandle>();
  render(<Panel panelRef={ref} />);
  await act(async () => { ref.current!.openSelectionTutorTab(selection, "en"); });
  await screen.findByText("It is the fork result.");
  expect(sends.count).toBe(0);
});

it("reuses a persisted pending expansion by observing its turn instead of generating again", async () => {
  vi.mocked(getLessonCapabilities).mockResolvedValue({ explorations: true, reader: true, generation: true,
    grounded_exploration_anchors: true, explainer: true, selection_actions: ["explain"] });
  vi.mocked(getSession).mockResolvedValue({ session_id: "child-1", status: "running", active_turn_id: "pending",
    messages: [{ id: 10, role: "user", content: "Explain this", events: [] }] } as unknown as Awaited<ReturnType<typeof getSession>>);
  const ref = createRef<SessionViewerPanelHandle>();
  render(<Panel panelRef={ref} />);
  await act(async () => { ref.current!.openSelectionTutorTab(selection, "en"); });
  expect(sends.requests).toEqual([expect.objectContaining({ type: "subscribe_turn", turn_id: "pending" })]);
});

it("reopens the existing thread for the same selection, also after a remount", async () => {
  const ref = createRef<SessionViewerPanelHandle>();
  const view = render(<Panel panelRef={ref} visibleMessageIds={[7]} />);
  await waitFor(() => expect(listExplorations).toHaveBeenCalledTimes(1));

  await act(async () => ref.current?.openSelectionTutorTab(selection, "en"));
  await screen.findByText("It is the fork result.");
  expect(getSession).toHaveBeenCalledWith("child-1");
  expect(closeButtons()).toHaveLength(1);
  expect(screen.queryByText(/another version|no longer in the lesson/)).toBeNull();

  // Same selection again: the same tab, no second thread.
  await act(async () => ref.current?.openSelectionTutorTab(selection, "en"));
  expect(closeButtons()).toHaveLength(1);

  // Remount: the open tab is restored from storage, then reused, not duplicated.
  view.unmount();
  vi.mocked(getSession).mockClear();
  render(<Panel panelRef={ref} visibleMessageIds={[7]} />);
  await waitFor(() => expect(closeButtons()).toHaveLength(1));
  await act(async () => ref.current?.openSelectionTutorTab(selection, "en"));
  await screen.findByText("It is the fork result.");
  expect(closeButtons()).toHaveLength(1);
  expect(getSession).toHaveBeenCalledTimes(1);
  expect(getSession).toHaveBeenCalledWith("child-1");
  expect(sends.count).toBe(0);
});

it("marks a thread whose source is not on the visible branch", async () => {
  const ref = createRef<SessionViewerPanelHandle>();
  render(<Panel panelRef={ref} visibleMessageIds={[1, 2]} />);
  await waitFor(() => expect(listExplorations).toHaveBeenCalledTimes(1));
  await act(async () => ref.current?.openSelectionTutorTab(selection, "en"));
  expect(
    await screen.findByText(
      "This passage is on another version of the conversation.",
    ),
  ).toBeVisible();
  expect(screen.getByTestId("composer")).toBeVisible();
});

it("makes a thread read-only when its source is gone", async () => {
  vi.mocked(listExplorations).mockResolvedValue([
    {
      session_id: "child-1",
      title: "Little Aven",
      message_count: 2,
      updated_at: 1,
      anchor,
      anchor_state: "source_deleted",
    },
  ]);
  const ref = createRef<SessionViewerPanelHandle>();
  render(<Panel panelRef={ref} visibleMessageIds={[7]} />);
  await waitFor(() => expect(listExplorations).toHaveBeenCalledTimes(1));
  await act(async () => ref.current?.openSelectionTutorTab(selection, "en"));
  expect(
    await screen.findByText(
      "The passage this was about is no longer in the lesson.",
    ),
  ).toBeVisible();
  expect(screen.queryByTestId("composer")).toBeNull();
});

it("opens after a bounded wait when the thread lookup stalls, then adopts the existing thread", async () => {
  let resolveList: (rows: Awaited<ReturnType<typeof listExplorations>>) => void = () => {};
  vi.mocked(listExplorations).mockImplementation(
    () => new Promise((resolve) => {
      resolveList = resolve;
    }),
  );
  vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
  try {
    const ref = createRef<SessionViewerPanelHandle>();
    render(<Panel panelRef={ref} visibleMessageIds={[7]} />);
    await act(async () => ref.current?.openSelectionTutorTab(selection, "en"));
    expect(closeButtons()).toHaveLength(0);

    await act(async () => {
      vi.advanceTimersByTime(TUTOR_LOOKUP_WAIT_MS);
    });
    // The click is not lost: a new-thread tab is open while the lookup stalls.
    expect(closeButtons()).toHaveLength(1);
    expect(getSession).not.toHaveBeenCalled();
  } finally {
    vi.useRealTimers();
  }

  await act(async () =>
    resolveList([
      {
        session_id: "child-1",
        title: "Little Aven",
        message_count: 2,
        updated_at: 1,
        anchor,
        anchor_state: "source_present",
      },
    ]),
  );
  // Nothing was sent from the tab yet, so it adopts the existing thread.
  await screen.findByText("It is the fork result.");
  expect(getSession).toHaveBeenCalledWith("child-1");
  expect(closeButtons()).toHaveLength(1);
  expect(sends.count).toBe(0);
});
