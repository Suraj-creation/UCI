import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import ChatHistorySection from "@/components/space/ChatHistorySection";
import { listAllSessions, searchSessionHistory, updateSessionOrganization, type SessionDetail } from "@/lib/session-api";
import { navigateTask } from "@/lib/workspace-scope";

const searchMock = vi.mocked(searchSessionHistory);
const listMock = vi.mocked(listAllSessions);

const fixture = vi.hoisted(() => ({
  calls: [] as Array<{ query: string; signal?: AbortSignal }>,
}));

vi.mock("react-i18next", () => ({
  useTranslation: () => ({ t: (key: string) => key, i18n: { language: "en" } }),
}));
vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
}));
vi.mock("@/context/AppShellContext", () => ({
  useAppShell: () => ({
    activeSessionId: null,
    setActiveSessionId: vi.fn(),
  }),
}));
vi.mock("@/lib/workspace-scope", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/lib/workspace-scope")>()),
  navigateTask: vi.fn(),
}));
vi.mock("@/lib/learning-api", () => ({
  fetchMasteryTopicIndex: vi.fn(async () => []),
}));
vi.mock("@/lib/reading-workspace-api", () => ({
  fetchReadingCollectionIndex: vi.fn(async () => []),
}));
vi.mock("@/lib/session-events", () => ({
  notifySessionsChanged: vi.fn(),
}));
vi.mock("@/components/space/SpaceSectionHeader", () => ({
  default: ({ title }: { title: string }) => <h1>{title}</h1>,
}));
vi.mock("@/lib/task-board-store", () => ({ useTaskBoard: () => ({ board: null }) }));
vi.mock("@/lib/session-api", () => ({
  sessionWorkspaceId: (session?: { content_workspace_id?: string }) => session?.content_workspace_id ?? "",
  listAllSessions: vi.fn(async () => [
    {
      id: "recent",
      session_id: "recent",
      title: "Recent chat",
      created_at: 1,
      updated_at: 1,
      message_count: 2,
      last_message: "unrelated ending",
    },
  ]),
  searchSessionHistory: vi.fn(
    async (query: string, signal?: AbortSignal) => {
      fixture.calls.push({ query, signal });
      return { unavailableWorkspaces: [], sessions: [
        {
          id: "older",
          session_id: "older",
          title: "Older conversation",
          created_at: 1,
          updated_at: 2,
          message_count: 4,
          last_message: "unrelated ending",
          match_excerpt: "Earlier transcript explains Bayes",
          content_workspace_id: "statistics",
          content_workspace_name: "Statistics",
          match_role: "user",
          match_message_id: 7,
          match_created_at: 1,
        },
      ] };
    },
  ),
  updateSessionTitle: vi.fn(),
  updateSessionOrganization: vi.fn(),
  deleteSession: vi.fn(),
}));

afterEach(() => {
  vi.useRealTimers();
  fixture.calls.length = 0;
  vi.clearAllMocks();
});

it("searches the full account history, then restores the unfiltered index", async () => {
  render(<ChatHistorySection />);

  await act(async () => {
    await Promise.resolve();
  });
  expect(screen.getByText("Recent chat")).toBeInTheDocument();

  vi.useFakeTimers();
  const input = screen.getByPlaceholderText("Search chat history...");
  fireEvent.change(input, { target: { value: "Bayes" } });
  await act(async () => {
    vi.advanceTimersByTime(300);
  });

  expect(fixture.calls.map((call) => call.query)).toEqual(["Bayes"]);
  expect(screen.getByText("Bayes", { selector: "mark" })).toBeInTheDocument();
  expect(screen.getByText("Statistics")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: /Older conversation/ }));
  expect(navigateTask).toHaveBeenCalledWith("/chat/older?dt_workspace=statistics&message=7", expect.any(Function));
  expect(screen.getByText("Older conversation")).toBeInTheDocument();
  expect(screen.queryByText("Recent chat")).toBeNull();

  fireEvent.change(input, { target: { value: "" } });
  expect(screen.getByText("Recent chat")).toBeInTheDocument();
  expect(screen.queryByText("Older conversation")).toBeNull();
});

it("cancels a stale search when the query changes", async () => {
  render(<ChatHistorySection />);

  await act(async () => {
    await Promise.resolve();
  });

  vi.useFakeTimers();
  searchMock.mockImplementationOnce(
    (query: string, signal?: AbortSignal) => {
      fixture.calls.push({ query, signal });
      return new Promise((_resolve, reject) => {
        signal?.addEventListener(
          "abort",
          () => reject(new DOMException("Aborted", "AbortError")),
          { once: true },
        );
      });
    },
  );

  const input = screen.getByPlaceholderText("Search chat history...");
  await act(async () => {
    fireEvent.change(input, { target: { value: "Bay" } });
  });
  await act(async () => {
    vi.advanceTimersByTime(300);
  });

  await act(async () => {
    fireEvent.change(input, { target: { value: "Bayes" } });
  });
  await act(async () => {
    vi.advanceTimersByTime(300);
  });

  expect(fixture.calls.map((call) => call.query)).toEqual(["Bay", "Bayes"]);
  expect(fixture.calls[0].signal?.aborted).toBe(true);
  expect(fixture.calls[1].signal?.aborted).toBe(false);
  expect(screen.getByText("Older conversation")).toBeInTheDocument();
});

it("reports a failed transcript search and retries the same query", async () => {
  render(<ChatHistorySection />);
  await act(async () => { await Promise.resolve(); });
  vi.useFakeTimers();
  searchMock.mockRejectedValueOnce(new Error("Network unavailable"));
  fireEvent.change(screen.getByPlaceholderText("Search chat history..."), { target: { value: "Bayes" } });
  await act(async () => { vi.advanceTimersByTime(300); });
  expect(screen.getByRole("alert")).toHaveTextContent("Could not search chat history. Try again.");
  fireEvent.click(screen.getByRole("button", { name: "Retry" }));
  await act(async () => { vi.advanceTimersByTime(300); });
  expect(searchMock).toHaveBeenLastCalledWith("Bayes", expect.any(AbortSignal), { allWorkspaces: true });
  expect(screen.queryByRole("alert")).toBeNull();
  expect(screen.getByText("Older conversation")).toBeInTheDocument();
});

it("restores an archived search match in its own workspace", async () => {
  render(<ChatHistorySection />);
  await act(async () => { await Promise.resolve(); });
  vi.useFakeTimers();
  searchMock.mockResolvedValueOnce({ unavailableWorkspaces: [], sessions: [{
    id: "older", session_id: "older", title: "Archived chat", created_at: 1, updated_at: 2,
    message_count: 4, last_message: "", content_workspace_id: "other-workspace",
    preferences: { archived: true }, match_excerpt: "Bayes", match_role: "user",
    match_message_id: 7, match_created_at: 1,
  }] });
  fireEvent.change(screen.getByLabelText("Filter by archive status"), { target: { value: "archived" } });
  fireEvent.change(screen.getByPlaceholderText("Search chat history..."), { target: { value: "Bayes" } });
  await act(async () => { vi.advanceTimersByTime(300); });
  await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Unarchive" })); });
  expect(updateSessionOrganization).toHaveBeenCalledWith("older", { archived: false }, "other-workspace");
});

it("shows a partial search, opens the right same-ID workspace and retries the same query", async () => {
  const match = {
    id: "same", session_id: "same", title: "Intro to inference", created_at: 1, updated_at: 3,
    message_count: 2, last_message: "", content_workspace_id: "math", content_workspace_name: "Math",
    match_excerpt: "Bayes depends on this prior", match_role: "assistant" as const, match_message_id: 2,
  };
  searchMock.mockResolvedValueOnce({
    unavailableWorkspaces: ["offline"],
    sessions: [
      match,
      { ...match, title: "Revision notes", content_workspace_id: "study", content_workspace_name: "Study", match_message_id: 8 },
    ],
  });
  render(<ChatHistorySection />);
  await act(async () => { await Promise.resolve(); });
  vi.useFakeTimers();
  fireEvent.change(screen.getByPlaceholderText("Search chat history..."), { target: { value: "Bayes" } });
  await act(async () => { vi.advanceTimersByTime(300); });

  expect(screen.getByText("Some workspaces could not be loaded. Available content is shown.")).toBeInTheDocument();
  expect(screen.getAllByText("Bayes", { selector: "mark" })).toHaveLength(2);
  fireEvent.click(screen.getByRole("button", { name: /Revision notes/ }));
  expect(navigateTask).toHaveBeenCalledWith("/chat/same?dt_workspace=study&message=8", expect.any(Function));

  fireEvent.click(screen.getByRole("button", { name: "Retry" }));
  await act(async () => { vi.advanceTimersByTime(300); });
  expect(searchMock).toHaveBeenLastCalledWith("Bayes", expect.any(AbortSignal), { allWorkspaces: true });
  expect(screen.getByText("Older conversation")).toBeInTheDocument();
  expect(screen.queryByText("Some workspaces could not be loaded. Available content is shown.")).toBeNull();
});

it("restores and opens exactly the archived same-ID row that was clicked", async () => {
  const twin = {
    id: "twin", session_id: "twin", created_at: 1, message_count: 2, last_message: "",
    preferences: { archived: true },
  };
  listMock.mockResolvedValue([
    { ...twin, title: "Math twin", updated_at: 3, content_workspace_id: "math" },
    { ...twin, title: "Study twin", updated_at: 2, content_workspace_id: "study" },
  ]);
  let finish = () => {};
  vi.mocked(updateSessionOrganization).mockImplementationOnce(
    () => new Promise((resolve) => { finish = () => resolve({} as SessionDetail); }),
  );
  render(<ChatHistorySection />);
  await act(async () => { await Promise.resolve(); });
  fireEvent.change(screen.getByLabelText("Filter by archive status"), { target: { value: "archived" } });

  fireEvent.click(screen.getByRole("button", { name: /Study twin/ }));
  expect(navigateTask).toHaveBeenLastCalledWith("/chat/twin?dt_workspace=study", expect.any(Function));

  const [mathRestore, studyRestore] = screen.getAllByRole("button", { name: "Unarchive" });
  await act(async () => { fireEvent.click(studyRestore); });
  expect(updateSessionOrganization).toHaveBeenCalledTimes(1);
  expect(updateSessionOrganization).toHaveBeenCalledWith("twin", { archived: false }, "study");
  expect(studyRestore).toBeDisabled();
  expect(mathRestore).toBeEnabled();
  await act(async () => { finish(); });
  listMock.mockReset();
});
