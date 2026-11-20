import { act, fireEvent, render, screen } from "@testing-library/react";
import { createRef, type ComponentProps } from "react";
import { MessageSquare } from "lucide-react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import ChatComposer from "@/components/chat/home/ChatComposer";
import { ChatStateAdapterProvider, useChatStateAdapter } from "@/features/chat/ChatStateAdapter";
import { ChatMessageList } from "@/features/chat/messages";
import { initI18n } from "@/i18n/init";
import { updateRecoveryPrincipal } from "@/lib/recovery-principal";
import { SUBMIT_CONNECT_RETRY_INTERVAL_MS, SUBMIT_CONNECT_RETRY_LIMIT } from "@/lib/send-retry";

initI18n("en");

const fixture = vi.hoisted(() => ({
  connected: true,
  sent: [] as Array<Record<string, unknown>>,
  emit: undefined as undefined | ((event: Record<string, unknown>) => void),
}));

vi.mock("@/features/chat/transport/UnifiedTurnClient", () => ({
  UnifiedTurnClient: class {
    constructor(emit: (event: Record<string, unknown>) => void) {
      fixture.emit = emit;
    }
    get connected() {
      return fixture.connected;
    }
    connect() {}
    disconnect() {}
    send(message: Record<string, unknown>) {
      fixture.sent.push(message);
    }
    sendAwaitingAck(message: Record<string, unknown>) {
      fixture.sent.push(message);
      return Promise.resolve(true);
    }
    setResumeState() {}
  },
}));
vi.mock("@/lib/workspace-drafts", () => ({
  readWorkspaceDraft: async () => null,
  saveWorkspaceDraft: async () => undefined,
}));

const GIVE_UP_MS = SUBMIT_CONNECT_RETRY_LIMIT * SUBMIT_CONNECT_RETRY_INTERVAL_MS + 400;
const starts = () => fixture.sent.filter((message) => message.type === "start_turn");

beforeEach(() => {
  updateRecoveryPrincipal({ enabled: false, authenticated: true });
  localStorage.clear();
  sessionStorage.clear();
  fixture.connected = true;
  fixture.sent = [];
});
afterEach(() => vi.restoreAllMocks());

describe("composer button", () => {
  function composer(overrides: Partial<ComponentProps<typeof ChatComposer>> = {}) {
    const onSend = vi.fn();
    const onSendLessonStart = vi.fn();
    const noop = () => undefined;
    const props: ComponentProps<typeof ChatComposer> = {
      composerRef: createRef(), capMenuRef: createRef(), capBtnRef: createRef(),
      spaceMenuRef: createRef(), spaceBtnRef: createRef(), dragCounter: { current: 0 },
      dragging: false, capMenuOpen: false, spaceMenuOpen: false, hasMessages: true,
      attachments: [], attachmentError: null,
      activeCap: { value: "", label: "Chat", description: "Chat", icon: MessageSquare, allowedTools: [] },
      knowledgeBases: [], llmOptions: [], activeLLMDefault: null, llmSelection: null,
      llmOptionsLoading: false, llmOptionsError: false,
      selectedNotebookRecords: [], selectedBookReferences: [], selectedHistorySessions: [],
      selectedAgentSessions: [], selectedQuestionEntries: [], notebookReferenceGroups: [],
      selectedPersona: null, selectedMemoryFiles: [], selectedKnowledgeBases: [],
      isStreaming: false, isVisualizeMode: false, capabilityNeedsConfig: false,
      capabilityConfigConfirmed: false, onRequestConfigConfirm: noop, capabilities: [],
      onSetCapMenuOpen: noop, onSetSpaceMenuOpen: noop, onToggleKB: noop,
      onSelectLLM: noop, onSelectNotebookPicker: noop, onSelectBookPicker: noop,
      onSelectHistoryPicker: noop, onSelectAgentsPicker: noop, onSelectQuestionBankPicker: noop,
      onSelectPersonaPicker: noop, onSelectMemoryPicker: noop, onClearPersona: noop,
      onToggleMemoryFile: noop, onSend, onSendLessonStart, onRemoveAttachment: noop,
      onRemoveHistory: noop, onRemoveAgent: noop, onRemoveBookReference: noop,
      onRemoveNotebook: noop, onRemoveQuestion: noop, onDragEnter: noop, onDragLeave: noop,
      onDragOver: noop, onDrop: noop, onPaste: noop, onAddFiles: noop,
      onSelectCapability: noop, onCancelStreaming: noop,
      ...overrides,
    };
    render(<ChatComposer {...props} />);
    return { onSend, onSendLessonStart, input: screen.getByRole("textbox") };
  }
  const button = () => screen.queryByRole("button", { name: "Teach me this step by step" });

  it("is hidden unless the surface passes the handler", () => {
    composer({ onSendLessonStart: undefined });
    expect(button()).toBeNull();
  });

  it("is disabled when empty and while a turn streams", () => {
    const { input } = composer();
    expect(button()).toBeDisabled();
    fireEvent.change(input, { target: { value: "Explain limits" } });
    expect(button()).toBeEnabled();
  });

  it("is disabled while streaming even with text", () => {
    const { input } = composer({ isStreaming: true });
    fireEvent.change(input, { target: { value: "Explain limits" } });
    expect(button()).toBeDisabled();
  });

  it("sends the text once as a lesson start, even on a double click, and clears the composer", () => {
    const { input, onSend, onSendLessonStart } = composer();
    fireEvent.change(input, { target: { value: "Explain limits" } });
    fireEvent.click(button()!);
    fireEvent.click(button()!);
    expect(onSendLessonStart).toHaveBeenCalledExactlyOnceWith("Explain limits");
    expect(onSend).not.toHaveBeenCalled();
    expect(input).toHaveValue("");
  });

  it("leaves Enter as an ordinary send", () => {
    const { input, onSend, onSendLessonStart } = composer();
    fireEvent.change(input, { target: { value: "Explain limits" } });
    fireEvent.keyDown(input, { key: "Enter" });
    expect(onSend).toHaveBeenCalledExactlyOnceWith("Explain limits");
    expect(onSendLessonStart).not.toHaveBeenCalled();
  });
});

describe("adapter", () => {
  function Harness() {
    const { state, sendMessage, resendLastMessage } = useChatStateAdapter();
    return (
      <>
        <button onClick={() => sendMessage("Teach me slope", undefined, undefined, undefined, undefined, { lessonStart: true })}>
          Start lesson
        </button>
        <button onClick={() => sendMessage("Hello")}>Send</button>
        <button onClick={() => void resendLastMessage()}>Resend</button>
        <output data-testid="mode">{String(state.lessonMode)}</output>
        <output data-testid="session">{state.sessionId ?? "draft"}</output>
        <output data-testid="label">
          {String(state.messages.some((message) => message.requestSnapshot?.lessonStart))}
        </output>
      </>
    );
  }

  it("sends lesson_start and turns local lesson mode on for the draft", async () => {
    render(<ChatStateAdapterProvider><Harness /></ChatStateAdapterProvider>);
    await act(async () => fireEvent.click(screen.getByText("Start lesson")));
    expect(starts()).toHaveLength(1);
    expect(starts()[0]).toMatchObject({ content: "Teach me slope", lesson_start: true });
    expect(screen.getByTestId("mode")).toHaveTextContent("true");
    expect(screen.getByTestId("label")).toHaveTextContent("true");
  });

  it("keeps lessonMode on when the draft is bound to its server session", async () => {
    render(<ChatStateAdapterProvider><Harness /></ChatStateAdapterProvider>);
    await act(async () => fireEvent.click(screen.getByText("Start lesson")));
    expect(screen.getByTestId("session")).toHaveTextContent("draft");
    await act(async () => fixture.emit?.({ type: "session", session_id: "s1", metadata: { session_id: "s1", turn_id: "t1" } }));
    expect(screen.getByTestId("session")).toHaveTextContent("s1");
    expect(screen.getByTestId("mode")).toHaveTextContent("true");
  });

  it("an ordinary send carries no lesson_start and leaves lesson mode alone", async () => {
    render(<ChatStateAdapterProvider><Harness /></ChatStateAdapterProvider>);
    await act(async () => fireEvent.click(screen.getByText("Send")));
    expect(starts()).toHaveLength(1);
    expect(starts()[0]).not.toHaveProperty("lesson_start");
    expect(screen.getByTestId("mode")).not.toHaveTextContent("true");
  });

  it("keeps lesson_start when a failed lesson-start submission is retried", async () => {
    vi.useFakeTimers();
    try {
      fixture.connected = false;
      render(<ChatStateAdapterProvider><Harness /></ChatStateAdapterProvider>);
      fireEvent.click(screen.getByText("Start lesson"));
      await act(async () => {
        await vi.advanceTimersByTimeAsync(GIVE_UP_MS);
      });
      expect(starts()).toHaveLength(0);
      fixture.connected = true;
      await act(async () => {
        fireEvent.click(screen.getByText("Resend"));
      });
      expect(starts().at(-1)).toMatchObject({ content: "Teach me slope", lesson_start: true });
    } finally {
      vi.useRealTimers();
    }
  });
});

describe("user row label", () => {
  const snapshot = (lessonStart?: boolean) => ({
    content: "Teach me slope",
    enabledTools: [],
    knowledgeBases: [],
    language: "en",
    ...(lessonStart ? { lessonStart } : {}),
  });
  const list = (lessonStart?: boolean) =>
    render(
      <ChatMessageList
        messages={[{ id: 1, role: "user", content: "Teach me slope", requestSnapshot: snapshot(lessonStart) }]}
        isStreaming={false}
        onCopyAssistantMessage={async () => undefined}
        onRegenerateMessage={() => undefined}
      />,
    );

  it("shows Step-by-step lesson on a lesson-start user row", () => {
    const { container } = list(true);
    expect(container.querySelector("[data-lesson-start-label]")).toHaveTextContent("Step-by-step lesson");
  });

  it("shows nothing on an ordinary row", () => {
    const { container } = list();
    expect(container.querySelector("[data-lesson-start-label]")).toBeNull();
  });
});
