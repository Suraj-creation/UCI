import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { createRef } from "react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";

import SessionViewerPanel, {
  type SessionViewerPanelHandle,
} from "@/components/chat/home/SessionViewerPanel";
import { QuizFollowupProvider } from "@/context/QuizFollowupContext";
import { initI18n } from "@/i18n/init";
import { lessonUnitsMetadata } from "@/lib/lesson-units";
import { buildSessionActivity } from "@/lib/session-activity";
import { getLessonCapabilities, getSession, listExplorations } from "@/lib/session-api";

vi.mock("@/components/tasks/TaskPanelSection", () => ({ default: () => null }));
vi.mock("@/components/common/MarkdownRenderer", () => ({
  default: ({ content }: { content: string }) => <div>{content}</div>,
}));
// Shows which parent and source message the open tab would send its turns with.
vi.mock("@/components/quiz/FollowupChatComposer", () => ({
  default: ({
    context,
  }: {
    context: { tutorSelection?: { parentSessionId: string | null; sourceMessageId: number | null } };
  }) => (
    <div data-testid="composer">
      {`${context.tutorSelection?.parentSessionId}:${context.tutorSelection?.sourceMessageId}`}
    </div>
  ),
}));
vi.mock("@/features/chat/transport/UnifiedTurnClient", () => ({
  UnifiedTurnClient: class {
    connect() {}
    disconnect() {}
    send() {}
    sendAwaitingAck() {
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

const REPLY = [
  "## Slope",
  "",
  "The slope of a line measures how steeply it rises.",
  "",
  "> Slope is rise over run.",
  "",
  "A second paragraph about intercepts and where a line crosses the axis.",
].join("\n");
const QUOTE = "rc is the child pid";
const selection = {
  selectedText: QUOTE,
  parentSessionId: "s1",
  sourceMessageId: 7,
  sourceMessageText: `int rc = fork(); ${QUOTE}`,
  sourceMessageRole: "assistant" as const,
  unitContract: "lu1",
  unitId: "2-bbbbbbbb",
  unitHash: "f".repeat(64),
};
const row = (depth: number) => ({
  session_id: "child-1",
  title: "Little Tutor",
  message_count: 2,
  updated_at: 1,
  anchor: {
    source_message_id: 7,
    quote: QUOTE,
    unit_contract: "lu1",
    unit_id: "2-bbbbbbbb",
    unit_hash: "f".repeat(64),
    root_session_id: "s1",
    depth,
  },
  anchor_state: "source_present" as const,
});

function Panel({ panelRef }: { panelRef: React.Ref<SessionViewerPanelHandle> }) {
  return (
    <QuizFollowupProvider>
      <SessionViewerPanel
        ref={panelRef}
        open
        sessionId="s1"
        activity={buildSessionActivity([])}
        onClose={() => {}}
        onAutoOpen={() => {}}
        visibleMessageIds={[7]}
      />
    </QuizFollowupProvider>
  );
}

const exploreButtons = () =>
  screen.queryAllByRole("button", { name: "Explore this part", hidden: true });

async function openRoot(depth = 1) {
  vi.mocked(listExplorations).mockImplementation(async (id: string) =>
    id === "s1" ? [row(depth)] : [],
  );
  const ref = createRef<SessionViewerPanelHandle>();
  render(<Panel panelRef={ref} />);
  await waitFor(() => expect(listExplorations).toHaveBeenCalledTimes(1));
  await act(async () => ref.current?.openSelectionTutorTab(selection, "en"));
  return ref;
}

beforeEach(() => {
  window.localStorage.clear();
  vi.mocked(getLessonCapabilities).mockResolvedValue({
    explorations: true,
    reader: true,
    generation: false,
    grounded_exploration_anchors: true,
  });
  vi.mocked(getSession).mockResolvedValue({
    session_id: "child-1",
    messages: [
      { id: 10, role: "user", content: "what is slope?", events: [] },
      {
        id: 11,
        role: "assistant",
        content: REPLY,
        events: [],
        metadata: { lesson_units: lessonUnitsMetadata(REPLY) },
      },
    ],
  } as unknown as Awaited<ReturnType<typeof getSession>>);
});

afterEach(() => {
  cleanup();
  document.querySelectorAll("[data-chat-message-id]").forEach((el) => el.remove());
});

it("opens a nested tab under the tutor session and shows the breadcrumb chain", async () => {
  await openRoot();
  await waitFor(() => expect(exploreButtons().length).toBeGreaterThan(0));
  const crumbs = () => within(screen.getByRole("navigation", { name: "Breadcrumb", hidden: true })).getAllByRole("listitem", { hidden: true });
  expect(crumbs().map((li) => li.textContent)).toEqual([
    "Lesson",
    `›"${QUOTE}"`,
  ]);
  // Direct child of the lesson: no parent tutor tab to go back to.
  expect(screen.queryByRole("button", { name: "Back", hidden: true })).toBeNull();

  fireEvent.click(exploreButtons()[0]);
  await waitFor(() => expect(listExplorations).toHaveBeenCalledWith("child-1"));
  // The nested thread is grounded in the tutor's own reply (message 11).
  await waitFor(() => expect(screen.getByTestId("composer")).toHaveTextContent("child-1:11"));
  const items = crumbs().map((li) => li.textContent ?? "");
  expect(items).toHaveLength(3);
  expect(items[0]).toBe("Lesson");
  expect(items[1]).toBe(`›"${QUOTE}"`);
  expect(items[2]).toMatch(/^›"## Slope The slope of a line measures/);
  expect(items[2]).toMatch(/…"$/);

  fireEvent.click(screen.getByRole("button", { name: "Back", hidden: true }));
  await waitFor(() => expect(screen.getByTestId("composer")).toHaveTextContent("s1:7"));
});

it("hides explore on tutor replies at depth 3", async () => {
  await openRoot(3);
  await waitFor(() => expect(document.querySelector("[data-unit-id]")).not.toBeNull());
  expect(exploreButtons()).toHaveLength(0);
  expect(screen.getByRole("navigation", { name: "Breadcrumb", hidden: true })).toBeInTheDocument();
});

it("Return to lesson focuses the root passage's unit and keeps the tab open", async () => {
  const lesson = document.createElement("div");
  lesson.setAttribute("data-chat-message-id", "7");
  lesson.innerHTML =
    '<p data-unit-id="1-aaaaaaaa" tabindex="0">one</p><p data-unit-id="2-bbbbbbbb" tabindex="0">two</p>';
  document.body.appendChild(lesson);
  const wanted = lesson.querySelector<HTMLElement>('[data-unit-id="2-bbbbbbbb"]')!;
  const other = lesson.querySelector<HTMLElement>('[data-unit-id="1-aaaaaaaa"]')!;
  const focus = vi.spyOn(wanted, "focus");
  const otherFocus = vi.spyOn(other, "focus");

  await openRoot();
  fireEvent.click(await screen.findByRole("button", { name: "Return to lesson", hidden: true }));
  expect(focus).toHaveBeenCalledTimes(1);
  expect(otherFocus).not.toHaveBeenCalled();
  expect(screen.getByTestId("composer")).toHaveTextContent("s1:7");
});
