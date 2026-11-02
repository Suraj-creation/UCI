import { useEffect } from "react";
import { act, render, screen } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import {
  QuizFollowupProvider, useFollowupThread, useQuizFollowupController, loadFollowupThread, type QuizFollowupController, type QuizFollowupTabContext,
} from "@/context/QuizFollowupContext";
import type { StartTurnMessage, StreamEvent } from "@/features/chat/model/protocol";
import { updateNotebookEntry } from "@/lib/notebook-api";
import { getSession, type SessionDetail } from "@/lib/session-api";

const fixture = vi.hoisted(() => ({ clients: [] as Array<{
  emit(event: StreamEvent): void; close(): void; connected: boolean; send: ReturnType<typeof vi.fn>; disconnect: ReturnType<typeof vi.fn>; sendAwaitingAck: ReturnType<typeof vi.fn>;
}>, translations: { t: (key: string) => key }, principal: "user:a", connected: true }));
vi.mock("@/lib/recovery-principal", () => ({ recoveryPrincipal: () => fixture.principal, RECOVERY_PRINCIPAL_CHANGED: "fixture:principal-changed" }));
vi.mock("react-i18next", () => ({ useTranslation: () => fixture.translations }));
vi.mock("@/lib/notebook-api", () => ({ updateNotebookEntry: vi.fn() }));
vi.mock("@/lib/session-api", () => ({ getSession: vi.fn() }));
vi.mock("@/features/chat/transport/UnifiedTurnClient", () => ({
  UnifiedTurnClient: class {
    connected = fixture.connected;
    send = vi.fn();
    disconnect = vi.fn();
    sendAwaitingAck = vi.fn().mockResolvedValue(true);
    constructor(public emit: (event: StreamEvent) => void, public close: () => void) { fixture.clients.push(this); }
    connect() {}
  },
}));

function mount() {
  let controller!: QuizFollowupController;
  function Probe() {
    const current = useQuizFollowupController();
    const state = useFollowupThread("question");
    useEffect(() => { controller = current; }, [current]);
    return <output data-testid="busy">{String(state.isStreaming)}</output>;
  }
  const view = render(<QuizFollowupProvider><Probe /></QuizFollowupProvider>);
  return { controller, ...view };
}
function event(type: StreamEvent["type"], turnId: string, content = "", metadata = {}): StreamEvent {
  return { type, source: "fixture", stage: "", content, metadata, timestamp: 1, session_id: "child", turn_id: turnId };
}
function request(id: string): StartTurnMessage {
  return { type: "start_turn", content: `Question ${id}`, client_submission_id: id, session_id: "child",
    explanation_intent: { experience_id: "experience", intent_id: id, epoch: id === "a" ? 1 : 2 } };
}
beforeEach(() => { fixture.clients.length = 0; fixture.principal = "user:a"; fixture.connected = true; vi.mocked(updateNotebookEntry).mockReset(); vi.mocked(getSession).mockReset(); });

it("hydrates canonical trace-linked answers and leaves the active assistant projection to replay", async () => {
  const { controller } = mount();
  vi.mocked(getSession).mockResolvedValue({ session_id: "child", status: "running", active_turn_id: "turn-live", messages: [
    { id: 4, role: "assistant", content: "Saved answer", metadata: { turn_status: "completed" }, trace: { turn_id: "turn-saved" } },
    { id: 5, role: "assistant", content: "Partial answer", metadata: { turn_status: "running" }, trace: { turn_id: "turn-live" } },
  ] } as unknown as SessionDetail);
  await act(async () => { await loadFollowupThread(controller, "question", "child"); });
  expect(controller.getThread("question").messages).toEqual([
    expect.objectContaining({ id: 4, content: "Saved answer", turnId: "turn-saved", turnStatus: "completed" }),
  ]);
  expect(controller.getThread("question").activeTurnId).toBe("turn-live");
});

it("busy legacy refusal preserves input; an opt-in handler retains the full request before clearing", () => {
  const { controller } = mount();
  act(() => { controller.updateThread("question", previous => ({ ...previous, input: "Newest", isStreaming: true })); });
  let accepted;
  act(() => { accepted = controller.sendMessage({ questionKey: "question", content: "Newest", attachments: [] }); });
  expect(accepted).toBe(false);
  expect(controller.getThread("question").input).toBe("Newest");
  const retain = vi.fn(() => true);
  act(() => {
    controller.setInputRetentionHandler(retain);
    accepted = controller.sendMessage({ questionKey: "question", content: "Newest", attachments: [{ type: "image", base64: "image-bytes" }],
      config: { selection_tutor_context: { selected_text: "source" }, auto_route: false },
      persona: "", llmSelection: null, notebookReferences: [], historyReferences: ["history"], language: "en" });
  });
  expect(accepted).toBe(true);
  expect(retain).toHaveBeenCalledTimes(1);
  const captured = retain.mock.calls[0] as unknown as [string, StartTurnMessage];
  expect(captured[0]).toBe("question");
  expect(captured[1]).toMatchObject({ content: "Newest", attachments: [{ type: "image", base64: "image-bytes" }],
    selection_tutor_context: { selected_text: "source" }, auto_route: false, persona: "", llm_selection: null,
    notebook_references: [], history_references: ["history"], language: "en" });
  expect(controller.getThread("question").input).toBe("");
  expect(fixture.clients).toHaveLength(0);
});

it("rejected retention leaves busy input and resources available", () => {
  const { controller } = mount();
  act(() => {
    controller.updateThread("question", previous => ({ ...previous, input: "Keep me", isStreaming: true }));
    controller.setInputRetentionHandler(() => false);
  });
  let accepted;
  act(() => { accepted = controller.sendMessage({ questionKey: "question", content: "Keep me", attachments: [{ type: "file", url: "resource" }] }); });
  expect(accepted).toBe(false);
  expect(controller.getThread("question").input).toBe("Keep me");
  expect(fixture.clients).toHaveLength(0);
});

it("retained dispatch waits for its matching receipt and reduces late events only into their original turn", async () => {
  const { controller } = mount();
  let first!: ReturnType<QuizFollowupController["startRetainedMessage"]>;
  act(() => { first = controller.startRetainedMessage("question", request("a")); });
  const old = fixture.clients[0];
  let admitted = false;
  void first.then(() => { admitted = true; });
  await act(async () => { old.emit(event("session", "wrong", "", { client_submission_id: "other" })); });
  expect(admitted).toBe(false);
  await act(async () => {
    old.emit(event("session", "turn-a", "", { client_submission_id: "a" }));
    await first;
    old.emit(event("content", "turn-a", "A"));
  });
  let second!: ReturnType<QuizFollowupController["startRetainedMessage"]>;
  act(() => { second = controller.startRetainedMessage("question", request("c")); });
  const newest = fixture.clients[1];
  await act(async () => { newest.emit(event("session", "turn-c", "", { client_submission_id: "c" })); await second; });
  act(() => {
    newest.emit(event("content", "turn-c", "C"));
    old.emit(event("content", "turn-a", " historical"));
    old.emit(event("error", "turn-a", "Old failure", { turn_terminal: true }));
    old.emit(event("done", "turn-a", "", { assistant_message_id: 10 }));
    old.close();
  });
  const state = controller.getThread("question");
  expect(state.activeTurnId).toBe("turn-c");
  expect(state.error).toBeNull();
  expect(screen.getByTestId("busy")).toHaveTextContent("true");
  const assistants = state.messages.filter(message => message.role === "assistant");
  expect(assistants.map(message => message.content)).toEqual(["A historical", "C"]);
  expect(assistants[0].id).toBe(10);
  expect(newest.disconnect).not.toHaveBeenCalled();
  act(() => { newest.emit(event("done", "turn-c")); });
});

it("named busy rejection rejects only the matching retained dispatch", async () => {
  const { controller } = mount();
  let pending!: ReturnType<QuizFollowupController["startRetainedMessage"]>;
  act(() => { pending = controller.startRetainedMessage("question", request("c")); });
  const rejection = expect(pending).rejects.toMatchObject({ code: "active_turn_conflict" });
  await act(async () => {
    fixture.clients[0].emit(event("error", "", "Busy", { reason: "active_turn_conflict", turn_terminal: true, client_submission_id: "c" }));
    await rejection;
  });
  expect(controller.getThread("question").isStreaming).toBe(false);
});

it("an uncertain card reply retries the same command identity without creating a new question", async () => {
  const { controller } = mount();
  act(() => { controller.sendMessage({ questionKey: "question", content: "Question", attachments: [] }); });
  const client = fixture.clients[0];
  act(() => { client.emit(event("session", "turn-a")); });
  client.sendAwaitingAck.mockRejectedValueOnce(new Error("ACK lost")).mockResolvedValueOnce(true);
  await act(async () => { expect(await controller.submitAskUserReply("question", { text: "B" })).toBe(false); });
  act(() => { controller.updateThread("question", previous => ({ ...previous, isStreaming: true })); });
  await act(async () => { expect(await controller.submitAskUserReply("question", { text: "B" })).toBe(true); });
  const commands = client.sendAwaitingAck.mock.calls.map(call => call[0]);
  expect(commands).toHaveLength(2);
  expect(commands[0].command_id).toEqual(expect.any(String));
  expect(commands[0].command_id).toBe(commands[1].command_id);
  expect(commands[0].type).toBe("submit_user_reply");
  expect(controller.getThread("question").messages.filter(message => message.role === "user")).toHaveLength(1);
  act(() => { client.emit(event("done", "turn-a")); });
});

it("a principal change retires an uncertain runner before its delayed connection can send", async () => {
  vi.useFakeTimers();
  try {
    const { controller } = mount();
    fixture.connected = false;
    let pending!: ReturnType<QuizFollowupController["startRetainedMessage"]>;
    act(() => { pending = controller.startRetainedMessage("question", request("c")); });
    const rejection = expect(pending).rejects.toMatchObject({ code: "unconfirmed" });
    await act(async () => {
      fixture.principal = "user:b";
      window.dispatchEvent(new Event("fixture:principal-changed"));
      fixture.clients[0].connected = true;
      await vi.advanceTimersByTimeAsync(20_000);
      await rejection;
    });
    expect(fixture.clients[0].send).not.toHaveBeenCalled();
    expect(fixture.clients[0].disconnect).toHaveBeenCalled();
  } finally { vi.useRealTimers(); }
});

it("busy retry reuses its optimistic user row instead of displaying a second copy of the question", async () => {
  const { controller } = mount();
  let first!: ReturnType<QuizFollowupController["startRetainedMessage"]>;
  act(() => { first = controller.startRetainedMessage("question", request("c")); });
  const rejection = expect(first).rejects.toMatchObject({ code: "active_turn_conflict" });
  await act(async () => {
    fixture.clients[0].emit(event("error", "", "Busy", { reason: "active_turn_conflict", client_submission_id: "c", turn_terminal: true }));
    await rejection;
  });
  let retry!: ReturnType<QuizFollowupController["startRetainedMessage"]>;
  act(() => { retry = controller.startRetainedMessage("question", request("c")); });
  await act(async () => {
    fixture.clients[1].emit(event("session", "turn-c", "", { client_submission_id: "c" }));
    await retry;
  });
  expect(controller.getThread("question").messages.filter(message => message.role === "user")).toHaveLength(1);
  expect(controller.getThread("question").messages.filter(message => message.role === "assistant")).toHaveLength(0);
  act(() => { fixture.clients[1].emit(event("done", "turn-c")); });
});

it("a failed notebook binding never retries the old account's entry under a new principal", async () => {
  let rejectWrite!: (error: Error) => void;
  const write = new Promise<never>((_yes, no) => { rejectWrite = no; });
  vi.mocked(updateNotebookEntry).mockReturnValueOnce(write);
  const { controller } = mount();
  act(() => { controller.openFollowupTab({ questionKey: "question", notebookEntryId: 42 } as QuizFollowupTabContext); });
  let pending!: ReturnType<QuizFollowupController["startRetainedMessage"]>;
  act(() => { pending = controller.startRetainedMessage("question", request("c")); });
  await act(async () => {
    fixture.clients[0].emit(event("session", "turn-c", "", { client_submission_id: "c" }));
    await pending;
  });
  expect(updateNotebookEntry).toHaveBeenCalledTimes(1);
  await act(async () => {
    fixture.principal = "user:b";
    window.dispatchEvent(new Event("fixture:principal-changed"));
    rejectWrite(new Error("old request failed"));
  });
  expect(updateNotebookEntry).toHaveBeenCalledTimes(1);
  expect(controller.getThread("question").error).toBeNull();
});

it("an explicit recovered card command identity is honored instead of reusing an older uncertain one", async () => {
  const { controller } = mount();
  act(() => { controller.sendMessage({ questionKey: "question", content: "Question", attachments: [] }); });
  const client = fixture.clients[0];
  act(() => { client.emit(event("session", "turn-a")); });
  client.sendAwaitingAck.mockRejectedValueOnce(new Error("ACK lost")).mockResolvedValueOnce(true);
  await act(async () => { expect(await controller.submitAskUserReply("question", { text: "B", commandId: "old-command" })).toBe(false); });
  act(() => { controller.updateThread("question", previous => ({ ...previous, isStreaming: true })); });
  await act(async () => { expect(await controller.submitAskUserReply("question", { text: "B", commandId: "recovered-command" })).toBe(true); });
  expect(client.sendAwaitingAck.mock.calls.map(call => call[0].command_id)).toEqual(["old-command", "recovered-command"]);
  act(() => { client.emit(event("done", "turn-a")); });
});
