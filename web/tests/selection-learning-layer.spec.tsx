import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { useLayoutEffect, type MutableRefObject } from "react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";

import SelectionLearningLayer, {
  type SelectionPrompt,
} from "@/components/chat/home/SelectionLearningLayer";
import type { SessionViewerPanelHandle } from "@/components/chat/home/SessionViewerPanel";
import {
  QuizFollowupProvider,
  type QuizFollowupTabContext,
  useQuizFollowupController,
  type QuizFollowupController,
} from "@/context/QuizFollowupContext";
import { initI18n } from "@/i18n/init";
import { getSession } from "@/lib/session-api";

// Importing the window inside this factory would deadlock (its imports load
// next/dynamic again), so the loader runs lazily, as in the app.
vi.mock("next/dynamic", async () => {
  const { createElement, lazy, Suspense } = await import("react");
  return {
    default: (loader: () => Promise<{ default: React.ComponentType<object> }>) => {
      const Loaded = lazy(loader);
      return function Dynamic(props: object) {
        return createElement(Suspense, { fallback: null }, createElement(Loaded, props));
      };
    },
  };
});
vi.mock("@/components/common/MarkdownRenderer", () => ({
  default: ({ content }: { content: string }) => <div>{content}</div>,
}));
vi.mock("@/components/quiz/FollowupChatComposer", () => ({ default: () => null }));
vi.mock("@/lib/session-api", () => ({ getSession: vi.fn() }));

const wire = vi.hoisted(() => ({
  sent: [] as Array<Record<string, unknown>>,
  emit: null as null | ((event: Record<string, unknown>) => void),
  principal: "fixture",
}));
vi.mock("@/lib/recovery-principal", () => ({ recoveryPrincipal: () => wire.principal, RECOVERY_PRINCIPAL_CHANGED: "fixture:principal-changed" }));
vi.mock("@/features/chat/transport/UnifiedTurnClient", () => ({
  UnifiedTurnClient: class {
    connected = true;
    constructor(onEvent: (event: Record<string, unknown>) => void) {
      wire.emit = onEvent;
    }
    connect() {}
    disconnect() {}
    send(message: Record<string, unknown>) {
      wire.sent.push(message);
    }
    sendAwaitingAck(message: Record<string, unknown>) {
      wire.sent.push(message);
      return Promise.resolve(true);
    }
  },
}));

initI18n("en");

const PASSAGE = "a function that calls itself";
const prompt = (text = PASSAGE): SelectionPrompt => ({
  text,
  sourceMessageId: 7,
  sourceMessageText: `Recursion is ${text}.`,
  sourceMessageRole: "assistant",
  rect: { left: 40, top: 100, right: 240, bottom: 120 },
});

function tabContext(followupSessionId: string | null = null): QuizFollowupTabContext {
  return {
    questionKey: "selection-tutor:s1:abc",
    question: { question_id: "q", question: PASSAGE, question_type: "concept", correct_answer: "", explanation: "" },
    userAnswer: "",
    isCorrect: null,
    answerImages: [],
    aiJudgment: "",
    parentQuizSessionId: null,
    notebookEntryId: null,
    followupSessionId,
    language: "en",
    tabLabel: "Little Aven",
    tutorSelection: {
      selectedText: PASSAGE,
      parentSessionId: "s1",
      sourceMessageId: 7,
      sourceMessageText: `Recursion is ${PASSAGE}.`,
      sourceMessageRole: "assistant",
    },
  };
}

function panelWith(context: QuizFollowupTabContext) {
  const panel = {
    prepareSelectionTutorTab: vi.fn(async () => ({ tabId: "tab-1", context })),
    revealTab: vi.fn(),
  };
  const ref = { current: panel } as unknown as MutableRefObject<SessionViewerPanelHandle | null>;
  return { panel, ref };
}

function renderLayer(
  props: Partial<Parameters<typeof SelectionLearningLayer>[0]> & {
    viewerPanelRef: MutableRefObject<SessionViewerPanelHandle | null>;
  },
  configure?: (controller: QuizFollowupController) => void,
) {
  const onAsk = vi.fn();
  const onDismissPrompt = vi.fn();
  function Probe() {
    const controller = useQuizFollowupController();
    useLayoutEffect(() => { configure?.(controller); }, [controller]);
    return null;
  }
  const view = render(
    <QuizFollowupProvider>
      <div data-chat-message-id="7">Recursion is {PASSAGE}.</div>
      <SelectionLearningLayer
        prompt={prompt()}
        sessionId="s1"
        language="en"
        availableActions={["explain", "simplify", "example", "analogy", "derive"]}
        unavailableReason={null}
        onAsk={onAsk}
        onDismissPrompt={onDismissPrompt}
        {...props}
      />
      <Probe />
    </QuizFollowupProvider>,
  );
  return { ...view, onAsk, onDismissPrompt };
}

function reply(text: string, id: number) {
  act(() => {
    wire.emit?.({ type: "session", session_id: "child-1", metadata: { session_id: "child-1" } });
    wire.emit?.({ type: "content", source: "chat", stage: "responding", content: text, metadata: {} });
    wire.emit?.({ type: "done", source: "chat", metadata: { assistant_message_id: id } });
  });
}

beforeEach(() => {
  wire.sent = [];
  wire.emit = null;
  wire.principal = "fixture";
  vi.mocked(getSession).mockReset();
});
afterEach(cleanup);

const actionIds = () =>
  Array.from(document.querySelectorAll("[data-selection-action]")).map((el) =>
    el.getAttribute("data-selection-action"),
  );

it("offers actions that fit the selection, Derive only for a whole formula, and keeps Ask", () => {
  const { ref } = panelWith(tabContext());
  const view = renderLayer({ viewerPanelRef: ref });
  expect(actionIds()).toEqual(["explain", "example", "analogy", "simplify"]);
  view.rerender(
    <QuizFollowupProvider>
      <SelectionLearningLayer
        prompt={prompt("$x^2 + y^2 = z^2$")}
        sessionId="s1"
        language="en"
        availableActions={["explain", "simplify", "example", "analogy", "derive"]}
        unavailableReason={null}
        viewerPanelRef={ref}
        onAsk={view.onAsk}
        onDismissPrompt={view.onDismissPrompt}
      />
    </QuizFollowupProvider>,
  );
  expect(actionIds()[0]).toBe("derive");
  fireEvent.click(screen.getByRole("button", { name: /Ask Little Aven/ }));
  expect(view.onAsk).toHaveBeenCalledTimes(1);
});

it("selecting text sends nothing, and a live reply disables actions with a reason", () => {
  const { ref, panel } = panelWith(tabContext());
  renderLayer({ viewerPanelRef: ref, unavailableReason: "Available when this reply finishes" });
  expect(wire.sent).toEqual([]);
  for (const button of document.querySelectorAll<HTMLButtonElement>("[data-selection-action]")) {
    expect(button.disabled).toBe(true);
    const reason = document.getElementById(button.getAttribute("aria-describedby") ?? "");
    expect(reason?.textContent).toBe("Available when this reply finishes");
  }
  expect(screen.getByText("Available when this reply finishes")).toBeTruthy();
  expect(screen.getByRole("button", { name: /Ask Little Aven/ })).not.toHaveProperty("disabled", true);
  expect(panel.prepareSelectionTutorTab).not.toHaveBeenCalled();
});

it("Analogy then Example run in the passage's one thread; the window shows the latest answer and hands off", async () => {
  const { ref, panel } = panelWith(tabContext());
  const view = renderLayer({ viewerPanelRef: ref });
  fireEvent.click(document.querySelector('[data-selection-action="analogy"]')!);
  await waitFor(() => expect(wire.sent).toHaveLength(1));
  const first = wire.sent[0];
  fireEvent.click(document.querySelector('[data-selection-action="analogy"]')!);
  expect(wire.sent).toHaveLength(1);
  expect(panel.prepareSelectionTutorTab).toHaveBeenCalledTimes(1);
  expect(first).toMatchObject({ type: "start_turn", content: "Give an analogy", tools: [], capability: "chat" });
  expect((first.selection_tutor_context as Record<string, unknown>).action).toBe("analogy");
  expect(view.onDismissPrompt).toHaveBeenCalled();
  // The window loads lazily; the first load in this file can take a while.
  const dialog = await screen.findByRole("dialog", { name: "Analogy" }, { timeout: 15_000 });
  expect(dialog.textContent).toContain(PASSAGE);
  reply("Analogy: like two mirrors facing each other.", 11);
  await waitFor(() => expect(dialog.textContent).toContain("two mirrors"));

  // Another way, same passage: no new lookup, same thread, the earlier answer counted.
  fireEvent.click(within(dialog).getByRole("button", { name: "Example" }));
  await waitFor(() => expect(wire.sent).toHaveLength(2));
  expect(panel.prepareSelectionTutorTab).toHaveBeenCalledTimes(1);
  expect(wire.sent[1]).toMatchObject({ content: "Give an example", session_id: "child-1" });
  expect((wire.sent[1].selection_tutor_context as Record<string, unknown>).action).toBe("example");
  reply("Example: factorial(3) calls factorial(2).", 12);
  const latest = screen.getByRole("dialog", { name: "Example" });
  await waitFor(() => expect(latest.textContent).toContain("factorial(3)"));
  expect(latest.textContent).not.toContain("two mirrors");
  expect(latest.textContent).toContain("Earlier answers in Little Aven: 1");

  fireEvent.click(screen.getByRole("button", { name: /Continue in Little Aven/ }));
  expect(panel.revealTab).toHaveBeenCalledWith("tab-1");
  expect(screen.queryByRole("dialog")).toBeNull();
});

it("drops deferred preparation after account replacement without hydrating, sending or revealing the old passage", async () => {
  const { ref, panel } = panelWith(tabContext("old-child"));
  let resolve!: (value: { tabId: string; context: QuizFollowupTabContext }) => void;
  panel.prepareSelectionTutorTab.mockImplementationOnce(() => new Promise(yes => { resolve = yes; }));
  renderLayer({ viewerPanelRef: ref });
  fireEvent.click(document.querySelector('[data-selection-action="explain"]')!);
  act(() => { wire.principal = "replacement"; window.dispatchEvent(new Event("fixture:principal-changed")); });
  await act(async () => { resolve({ tabId: "old-tab", context: tabContext("old-child") }); });
  expect(wire.sent).toHaveLength(0);
  expect(getSession).not.toHaveBeenCalled();
  expect(panel.revealTab).not.toHaveBeenCalled();
  expect(screen.queryByRole("dialog")).toBeNull();
});

it("keeps a committed answer readable when narration reports an unverifiable source", async () => {
  const context = tabContext();
  const { ref } = panelWith(context);
  renderLayer({ viewerPanelRef: ref }, controller => {
    controller.setTutorExplanationObserver({
      begin: () => ({ current: () => true, ownsView: () => true, ready() {}, failed() {}, handoff: () => true, dismiss() {} }),
      navigate() {},
      displayed: () => controller.updateThread(context.questionKey, previous => ({ ...previous,
        error: "This answer remains available as text. Its source could not be verified for narration." })),
    });
  });
  fireEvent.click(document.querySelector('[data-selection-action="explain"]')!);
  await waitFor(() => expect(wire.sent).toHaveLength(1));
  reply("A committed explanation remains readable.", 20);
  expect(await screen.findByText("A committed explanation remains readable.")).toBeVisible();
  expect(await screen.findByText("This answer remains available as text. Its source could not be verified for narration.")).toBeVisible();
});

it("continues a stored thread instead of starting a second one", async () => {
  vi.mocked(getSession).mockResolvedValue({
    id: "child-9",
    messages: [
      { id: 3, role: "user", content: "Give an analogy", events: [] },
      { id: 4, role: "assistant", content: "Analogy: an earlier answer.", events: [] },
    ],
  } as never);
  const { ref } = panelWith(tabContext("child-9"));
  renderLayer({ viewerPanelRef: ref });
  fireEvent.click(document.querySelector('[data-selection-action="explain"]')!);
  await waitFor(() => expect(wire.sent).toHaveLength(1));
  expect(getSession).toHaveBeenCalledWith("child-9");
  expect(wire.sent[0]).toMatchObject({ session_id: "child-9", content: "Explain this" });
});

it("reports a failed lookup and a refused turn, and Try again repeats the action", async () => {
  const { ref, panel } = panelWith(tabContext());
  panel.prepareSelectionTutorTab.mockRejectedValueOnce(new Error("offline"));
  renderLayer({ viewerPanelRef: ref });
  fireEvent.click(document.querySelector('[data-selection-action="simplify"]')!);
  const alert = await screen.findByRole("alert");
  expect(alert.textContent).toContain("could not open this passage's thread");
  expect(wire.sent).toEqual([]);

  fireEvent.click(screen.getByRole("button", { name: /Try again/ }));
  await waitFor(() => expect(wire.sent).toHaveLength(1));
  act(() => {
    wire.emit?.({
      type: "error",
      content: "Learning actions work on a finished, saved reply.",
      metadata: { turn_terminal: true },
    });
  });
  expect((await screen.findByRole("alert")).textContent).toContain("finished, saved reply");
  fireEvent.click(screen.getByRole("button", { name: /Try again/ }));
  await waitFor(() => expect(wire.sent).toHaveLength(2));
  expect(wire.sent[1]).toMatchObject({ content: "Simplify this" });
});

it("Escape closes the menu first, then the window, and returns focus to the passage's message", async () => {
  const { ref } = panelWith(tabContext());
  const view = renderLayer({ viewerPanelRef: ref });
  fireEvent.keyDown(window, { key: "l", altKey: true });
  expect(document.activeElement?.getAttribute("data-selection-action")).toBe("explain");
  fireEvent.keyDown(document.activeElement!, { key: "ArrowRight" });
  expect(document.activeElement?.getAttribute("data-selection-action")).toBe("example");
  fireEvent.keyDown(window, { key: "Escape" });
  expect(view.onDismissPrompt).toHaveBeenCalledTimes(1);

  fireEvent.click(document.querySelector('[data-selection-action="analogy"]')!);
  const dialog = await screen.findByRole("dialog", { name: "Analogy" });
  view.rerender(
    <QuizFollowupProvider>
      <div data-chat-message-id="7">Recursion is {PASSAGE}.</div>
      <SelectionLearningLayer
        prompt={null}
        sessionId="s1"
        language="en"
        availableActions={["explain", "simplify", "example", "analogy", "derive"]}
        unavailableReason={null}
        viewerPanelRef={ref}
        onAsk={view.onAsk}
        onDismissPrompt={view.onDismissPrompt}
      />
    </QuizFollowupProvider>,
  );
  expect(document.activeElement).toBe(dialog);
  fireEvent.keyDown(window, { key: "Escape" });
  expect(screen.queryByRole("dialog")).toBeNull();
  expect(document.activeElement?.getAttribute("data-chat-message-id")).toBe("7");
});

it("a second action while an answer streams is disabled with a reason, not dropped silently", async () => {
  const { ref } = panelWith(tabContext());
  renderLayer({ viewerPanelRef: ref });
  fireEvent.click(document.querySelector('[data-selection-action="analogy"]')!);
  await waitFor(() => expect(wire.sent).toHaveLength(1));
  const dialog = await screen.findByRole("dialog", { name: "Analogy" });
  const other = within(dialog).getByRole("button", { name: "Example" }) as HTMLButtonElement;
  expect(other.disabled).toBe(true);
  const reason = document.getElementById(other.getAttribute("aria-describedby") ?? "");
  expect(reason?.textContent).toBe("One answer at a time");
});
