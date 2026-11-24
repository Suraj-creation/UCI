import { useEffect, useLayoutEffect } from "react";
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";

import {
  AskUserOptions,
  extractAskUserPayload,
} from "@/components/chat/home/AskUserOptions";
import {
  buildChatVisiblePath,
  ChatStateAdapterProvider,
  useChatStateAdapter,
} from "@/features/chat/ChatStateAdapter";
import { initI18n } from "@/i18n/init";
import { readFailedSubmissions } from "@/lib/failed-submissions";
import { updateRecoveryPrincipal } from "@/lib/recovery-principal";

const sessionId = "biology-session";
const path = `/chat/${sessionId}`;
const detailUrl = `/api/sessions/${sessionId}`;

class TestSocket extends EventTarget {
  static instances: TestSocket[] = [];
  readyState = 0;
  sent: Array<{ type: string; turn_id?: string; parent_message_id?: number; client_submission_id?: string }> = [];

  constructor() {
    super();
    TestSocket.instances.push(this);
  }

  open() {
    this.readyState = 1;
    this.dispatchEvent(new Event("open"));
  }

  send(data: string) {
    this.sent.push(JSON.parse(data));
  }

  close() {
    this.readyState = 3;
    this.dispatchEvent(new Event("close"));
  }

  frame(type: string, seq: number, metadata = {}, content = "") {
    this.dispatchEvent(new MessageEvent("message", {
      data: JSON.stringify({
        protocol_version: "2.0", type, session_id: sessionId, turn_id: "remote-turn",
        seq, stage: "", timestamp: Date.now() / 1_000, metadata, content,
      }),
    }));
  }

  refuseStart(submissionId: string | undefined) {
    this.dispatchEvent(new MessageEvent("message", {
      data: JSON.stringify({
        protocol_version: "2.0", type: "protocol_error", session_id: sessionId, turn_id: "",
        error_code: "start_turn_rejected", retryable: true,
        message: "The session already has an active turn.",
        client_submission_id: submissionId,
      }),
    }));
  }
}

function Harness() {
  const {
    loadSession, registerCompanionRouteReady, restoreBranchView,
    sendMessage, state, submitUserReply, switchBranch,
  } = useChatStateAdapter();
  useEffect(() => {
    void loadSession(sessionId);
  }, [loadSession]);
  useLayoutEffect(() => {
    if (state.sessionId !== sessionId) return;
    return registerCompanionRouteReady({ pathname: path, rawWorkspace: "", sessionKey: sessionId });
  }, [registerCompanionRouteReady, state.sessionId]);
  const messages = buildChatVisiblePath(state.messages, state.selectedBranches).messages;
  const card = extractAskUserPayload(messages.at(-1)?.events);
  return (
    <>
      <button onClick={() => void sendMessage("My draft")}>Send own turn</button>
      <button onClick={() => restoreBranchView(sessionId, { null: 1 })}>Open saved branch</button>
      <button onClick={() => switchBranch(2, 6)}>Switch follow-up</button>
      <p>{state.sessionUnavailable ? "No conversation access" : state.sessionTitle}</p>
      {state.submissionFailed && <p role="status">Unsent submission retained</p>}
      <ul>{messages.map((message, index) => <li key={index}>{message.content}</li>)}</ul>
      {card && <AskUserOptions data={card} onSubmit={submitUserReply} />}
    </>
  );
}

function openChat(hasBranches = false) {
  initI18n("en");
  window.history.replaceState(null, "", path);
  updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: "alice" });
  vi.stubGlobal("WebSocket", TestSocket);
  const now = Date.now() / 1_000;
  const message = (id: number, role: "user" | "assistant", content: string) => ({
    id, role, content, session_id: sessionId, created_at: now, events: [], attachments: [],
    parent_message_id: id > 1 ? id - 1 : null,
  });
  const server = {
    denied: false,
    updatedAt: now,
    status: "completed",
    active: null as string | null,
    branches: {},
    branchWrites: [] as unknown[],
    messages: [message(1, "user", "Summarize chlorophyll"), message(2, "assistant", "Chlorophyll absorbs light.")],
  };
  if (hasBranches) {
    server.messages.push({ ...message(3, "user", "Summarize respiration"), parent_message_id: null });
    server.messages.push(message(4, "assistant", "ATP is produced."));
    server.branches = { null: 3 };
  }
  vi.stubGlobal("fetch", async (input: string, init?: RequestInit) => {
    const { pathname } = new URL(input, window.location.origin);
    if (pathname === `${detailUrl}/activity`) {
      return server.denied ? new Response(null, { status: 404 })
        : Response.json({ updated_at: server.updatedAt, active_turn_id: server.active });
    }
    if (pathname === `${detailUrl}/branch-selection`) {
      server.branchWrites.push(JSON.parse(String(init?.body)));
      return Response.json({});
    }
    if (pathname === detailUrl) {
      return Response.json({
        id: sessionId, session_id: sessionId, title: "Biology",
        updated_at: server.updatedAt, status: server.status,
        preferences: { selected_branches: server.branches },
        messages: server.messages,
        active_turns: server.active ? [{ id: server.active, session_id: sessionId, status: server.status }] : [],
      });
    }
    return new Response(null, { status: 404 });
  });
  render(<ChatStateAdapterProvider><Harness /></ChatStateAdapterProvider>);
  return { server, message };
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.useRealTimers();
  updateRecoveryPrincipal(null);
  TestSocket.instances = [];
  window.localStorage.clear();
  window.history.replaceState(null, "", "/");
});

it("adopts a parked turn on a selected idle chat and replays its private question", async () => {
  const { server, message } = openChat();
  await screen.findByText("Chlorophyll absorbs light.");
  server.messages.push(message(3, "user", "Quiz me on my other device"));
  server.updatedAt += 1;
  server.active = "remote-turn";
  server.status = "waiting_input";
  fireEvent(window, new Event("focus"));
  expect(await screen.findByText("Quiz me on my other device")).toBeVisible();
  const socket = TestSocket.instances.at(-1)!;
  act(() => {
    socket.open();
    socket.frame("session", 1);
    socket.frame("tool_result", 2, {
      tool_call_id: "quiz",
      tool_metadata: { ask_user: { questions: [
        { id: "q1", prompt: "Which pigment absorbs light?", options: [{ label: "Chlorophyll" }] },
      ] } },
    });
  });
  expect(await screen.findByText("Which pigment absorbs light?")).toBeVisible();
  await act(async () => fireEvent.click(screen.getByRole("button", { name: "Send own turn" })));
  expect(socket.sent.some(message => message.type === "start_turn")).toBe(false);
  expect(screen.queryByText("My draft")).not.toBeInTheDocument();

  act(() => {
    socket.frame("progress", 3, {
      ask_user_resolved: true, ask_user_tool_call_id: "quiz",
      answers: [{ questionId: "q1", text: "Chlorophyll" }],
    });
    socket.frame("content", 4, {}, "Correct answer from the phone.");
    socket.frame("done", 5, { status: "completed", user_message_id: 3, assistant_message_id: 4 });
  });
  expect(await screen.findByText("Correct answer from the phone.")).toBeVisible();
});

it("picks up a turn that started and finished between idle-browser reads", async () => {
  const { server, message } = openChat();
  await screen.findByText("Biology");
  server.messages.push(message(3, "user", "Where are pigments?"));
  server.messages.push(message(4, "assistant", "In the thylakoid membrane."));
  server.updatedAt += 2;
  expect(await screen.findByText("In the thylakoid membrane.")).toBeVisible();
  expect(TestSocket.instances).toHaveLength(0);
});

it("retains the original submission when a remote turn wins the send race", async () => {
  const { server, message } = openChat();
  await screen.findByText("Chlorophyll absorbs light.");
  await act(async () => fireEvent.click(screen.getByRole("button", { name: "Send own turn" })));
  const writer = TestSocket.instances.at(-1)!;
  act(() => writer.open());
  await waitFor(() => expect(writer.sent.find(frame => frame.type === "start_turn")).toBeDefined());
  const submissionId = writer.sent.find(frame => frame.type === "start_turn")?.client_submission_id;
  expect(submissionId).toBeTruthy();
  act(() => writer.refuseStart(submissionId));
  expect(await screen.findByText("Unsent submission retained")).toBeVisible();

  server.messages.push(message(3, "user", "A phone started this turn"));
  server.updatedAt += 1;
  server.active = "remote-turn";
  server.status = "running";
  fireEvent(window, new Event("focus"));
  expect(await screen.findByText("A phone started this turn")).toBeVisible();
  const observer = TestSocket.instances.at(-1)!;
  act(() => observer.open());
  expect(observer.sent).toContainEqual(expect.objectContaining({ type: "subscribe_turn", turn_id: "remote-turn" }));
  expect(observer.sent.some(frame => frame.type === "start_turn")).toBe(false);
  expect(readFailedSubmissions(sessionId)).toContainEqual(expect.objectContaining({
    submissionId, content: "My draft",
  }));
});

it("removes a previously read transcript after a scoped activity read is denied", async () => {
  const { server } = openChat();
  await screen.findByText("Chlorophyll absorbs light.");
  server.denied = true;
  fireEvent(window, new Event("focus"));
  expect(await screen.findByText("No conversation access")).toBeVisible();
  expect(screen.queryByText("Chlorophyll absorbs light.")).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Send own turn" }));
  await waitFor(() => expect(TestSocket.instances).toHaveLength(0));
});

it("keeps a restored branch local through transcript refresh and the next send", async () => {
  const { server, message } = openChat(true);
  await screen.findByText("ATP is produced.");
  fireEvent.click(screen.getByRole("button", { name: "Open saved branch" }));
  expect(await screen.findByText("Chlorophyll absorbs light.")).toBeVisible();

  server.messages.push({ ...message(5, "user", "A new question on the restored branch"), parent_message_id: 2 });
  server.updatedAt += 1;
  fireEvent(window, new Event("focus"));
  expect(await screen.findByText("A new question on the restored branch")).toBeVisible();
  expect(screen.queryByText("ATP is produced.")).not.toBeInTheDocument();
  expect(server.branchWrites).toHaveLength(0);

  await act(async () => fireEvent.click(screen.getByRole("button", { name: "Send own turn" })));
  const socket = TestSocket.instances.at(-1)!;
  act(() => socket.open());
  await waitFor(() => {
    expect(socket.sent).toContainEqual(expect.objectContaining({ type: "start_turn", parent_message_id: 5 }));
  });
});

it("writes only the deliberately switched branch when another branch was restored locally", async () => {
  const { server, message } = openChat(true);
  server.messages.push({ ...message(5, "user", "First follow-up"), parent_message_id: 2 });
  server.messages.push({ ...message(6, "user", "Second follow-up"), parent_message_id: 2 });
  await screen.findByText("ATP is produced.");
  fireEvent.click(screen.getByRole("button", { name: "Open saved branch" }));
  expect(await screen.findByText("Chlorophyll absorbs light.")).toBeVisible();
  fireEvent.click(screen.getByRole("button", { name: "Switch follow-up" }));
  expect(server.branchWrites).toEqual([{ selected_branches: { null: 3, 2: 6 } }]);
});
