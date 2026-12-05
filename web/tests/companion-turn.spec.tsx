import { useLayoutEffect } from "react";
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { ChatStateAdapterProvider, useChatStateAdapter } from "@/features/chat/ChatStateAdapter";
import ChatWorkspace from "@/features/chat/components/ChatWorkspace";
import { ChatMessageList } from "@/features/chat/messages/ChatMessageList";
import ToastViewport from "@/components/common/ToastViewport";
import { initI18n } from "@/i18n/init";
import { updateRecoveryPrincipal } from "@/lib/recovery-principal";
import { apiFetch } from "@/lib/api";

vi.mock("@/hooks/useVoiceAutoplay", () => ({ useVoiceAutoplay: () => ({ autoplayEnabled: true }) }));
vi.mock("@/lib/api", async (original) => ({
  ...(await original<typeof import("@/lib/api")>()), apiFetch: vi.fn(),
}));
const ui = vi.hoisted(() => ({
  dictation: null as ((text: string) => void) | null,
  router: { push: vi.fn(), replace: vi.fn() }, params: new URLSearchParams(),
  shell: { setActiveSessionId: vi.fn(), language: "en" },
  capabilities: [{ value: "", label: "Chat", description: "", icon: () => null, allowedTools: [], defaultTools: [] }],
  collections: [] as never[], refresh: vi.fn(), languageWait: null as Promise<boolean> | null,
}));
vi.mock("@/features/chat/controllers/useChatRouteSession", () => ({
  useChatRouteSession: () => ({ sessionId: null, router: ui.router }),
}));
vi.mock("next/navigation", async original => ({
  ...(await original<typeof import("next/navigation")>()), useRouter: () => ui.router,
  useSearchParams: () => ui.params, usePathname: () => window.location.pathname,
}));
vi.mock("@/features/capabilities/useCapabilityCatalog", () => ({
  useCapabilityCatalog: () => ({ capabilities: ui.capabilities, visibleCapabilities: ui.capabilities, isLoading: false }),
}));
vi.mock("@/context/AppShellContext", () => ({ useAppShell: () => ui.shell }));
vi.mock("@/hooks/useChatWorkspaces", () => ({ useChatWorkspaces: () => ({ workspaces: ui.collections, error: "" }) }));
vi.mock("@/hooks/useComposerResources", () => ({ useComposerResources: () => ({ skills: ui.collections, mcp: ui.collections }) }));
vi.mock("@/hooks/useContextBudget", () => ({ useContextBudget: () => null }));
vi.mock("@/hooks/useLLMOptions", () => ({ useLLMOptions: () => ({
  options: ui.collections, activeDefault: null, loading: false, error: "", refresh: ui.refresh,
}) }));
vi.mock("@/lib/courses-api", () => ({ listCourses: async () => [] }));
vi.mock("@/features/knowledge/api/catalog", () => ({ listKnowledgeBases: async () => [] }));
vi.mock("@/components/chat/home/StarterSuggestions", () => ({ default: () => null }));
vi.mock("@/lib/partners-api", async original => ({ ...(await original<typeof import("@/lib/partners-api")>()), listPartners: async () => [] }));
vi.mock("@/lib/partner-groups-api", async original => ({ ...(await original<typeof import("@/lib/partner-groups-api")>()), listPartnerGroups: async () => [] }));
vi.mock("@/lib/subagents-api", () => ({ listSubagentConnections: async () => [], getSubagentSettings: async () => ({ consult_budget: 3 }) }));
vi.mock("@/lib/tools-settings", () => ({ getEnabledOptionalTools: async () => [], invalidateEnabledOptionalToolsCache: vi.fn() }));
vi.mock("@/hooks/useVoiceRecorder", () => ({
  useVoiceRecorder: (append: (text: string) => void) => {
    ui.dictation = append;
    return { state: "idle", toggle() {}, error: null };
  },
}));
vi.mock("@/lib/file-attachments", async original => ({
  ...(await original<typeof import("@/lib/file-attachments")>()),
  readFileAsDataUrl: vi.fn(async () => "data:text/plain;base64,dGV4dA=="),
}));
vi.mock("@/features/chat/controllers/reply-language-save", async original => {
  const actual = await original<typeof import("@/features/chat/controllers/reply-language-save")>();
  return { waitForReplyLanguageSave: (...args: Parameters<typeof actual.waitForReplyLanguageSave>) =>
    ui.languageWait ?? actual.waitForReplyLanguageSave(...args) };
});
vi.mock("@/lib/auth", async original => ({
  ...(await original<typeof import("@/lib/auth")>()),
  fetchAuthStatus: vi.fn(async () => ({ enabled: false, authenticated: true })),
}));
initI18n("en");

class Socket extends EventTarget {
  static instances: Socket[] = [];
  readyState = 0;
  sent: Record<string, unknown>[] = [];
  onWrite?: (command: Record<string, unknown>) => void;
  constructor(readonly url: string) { super(); Socket.instances.push(this); }
  open() { this.readyState = 1; this.dispatchEvent(new Event("open")); }
  close() { this.readyState = 3; this.dispatchEvent(new Event("close")); }
  send(data: string) {
    const frame = JSON.parse(data);
    this.sent.push(frame);
    this.onWrite?.(frame);
  }
  receive(frame: Record<string, unknown>) {
    this.dispatchEvent(new MessageEvent("message", {
      data: JSON.stringify({ protocol_version: "2.0", ...frame }),
    }));
  }
  event(type: string, seq: number, metadata = {}, turn = "native-turn", content = "") {
    this.receive({ type, seq, session_id: "native-session", turn_id: turn, metadata, content, timestamp: seq });
  }
}
let chat: ReturnType<typeof useChatStateAdapter>;
function useObservedChat() {
  const value = useChatStateAdapter();
  useLayoutEffect(() => { chat = value; }, [value]);
  return value;
}
function Harness() {
  const value = useObservedChat();
  return <ChatMessageList messages={value.state.messages} isStreaming={value.state.isStreaming}
    sessionId={value.state.sessionId} onCopyAssistantMessage={vi.fn()} onRegenerateMessage={vi.fn()} />;
}
function mount() {
  const view = render(<ChatStateAdapterProvider><Harness /></ChatStateAdapterProvider>);
  return view;
}
function input() {
  return { target: { principal: "single-user", rawWorkspace: "builtinGeneral", workspace: "",
    sessionKey: chat.state.sessionKey!, sessionId: chat.state.sessionId },
    text: "My draft", submissionId: "db506fab-5a69-45e3-9818-7ffe35427a77",
    selection: { profile_id: "reviewed-profile", model_id: "reviewed-model" }, current: () => true };
}
beforeEach(() => {
  vi.useFakeTimers();
  vi.stubGlobal("WebSocket", Socket);
  new DraftDatabase().install();
  window.history.replaceState(null, "", "/chat?dt_workspace=builtinGeneral");
  updateRecoveryPrincipal({ enabled: false, authenticated: true });
});
afterEach(() => {
  cleanup();
  window.localStorage.clear();
  window.sessionStorage.clear();
  updateRecoveryPrincipal(null);
  vi.unstubAllGlobals();
  vi.useRealTimers();
  Socket.instances = [];
  ui.languageWait = null;
  vi.clearAllMocks();
});

it("reserves the selected key before two ordinary sends can overwrite the pending user row", () => {
  mount();
  act(() => { chat.sendMessage("first"); chat.sendMessage("second"); });
  expect(chat.state.messages.filter(row => row.role === "user").map(row => row.content)).toEqual(["first"]);
});


function start(candidate = input()) {
  let result!: ReturnType<typeof chat.submitCompanionText>;
  act(() => { result = chat.submitCompanionText(candidate); });
  return result;
}
async function open(socket = Socket.instances.at(-1)!) {
  await act(async () => {
    socket.open();
    await vi.advanceTimersByTimeAsync(500);
  });
  return socket;
}
function bind(socket: Socket) { act(() => socket.event("session", 1)); }
function finish(socket: Socket, ids = true) {
  act(() => {
    socket.event("content", 2, {}, "native-turn", "Native reply.");
    socket.event("done", 3, ids ? {
      status: "completed", user_message_id: 41, assistant_message_id: 42,
    } : { status: "completed" });
  });
}
function speechRequests() {
  return vi.mocked(apiFetch).mock.calls.filter(([url]) => String(url).includes("/api/voice/tts"));
}
it("binds one reviewed submission during the physical write and suppresses fresh autoplay even after minimize", async () => {
  mount();
  let panelOpen = true;
  const reviewed = { ...input(), current: () => panelOpen };
  const original = chat.state.sessionKey;
  const sent = start(reviewed);
  expect(await start({ ...reviewed, text: "second" })).toBe("blocked");
  act(() => { chat.sendMessage("racing native writer"); });
  const socket = Socket.instances[0];
  expect(new URL(socket.url, window.location.origin).searchParams.toString()).toBe(
    "dt_workspace=builtinGeneral&expected_principal=single-user&expected_workspace=");
  socket.onWrite = frame => { if (frame.type === "start_turn") socket.event("session", 1); };
  await open(socket);
  expect(await sent).toBe("locally_queued");
  expect(socket.sent).toHaveLength(1);
  expect(socket.sent[0]).toMatchObject({ type: "start_turn", protocol_version: "2.0",
    content: reviewed.text, client_submission_id: reviewed.submissionId,
    workspace_id: "", llm_selection: reviewed.selection, config: { origin_surface: "coworker" } });
  expect(chat.state.messages[0].requestSnapshot?.llmSelection).toEqual(reviewed.selection);
  expect(chat.companionBinding).toMatchObject({ originalKey: original, sessionKey: "native-session",
    sessionId: "native-session", turnId: "native-turn", phase: "running" });
  panelOpen = false;
  finish(socket);
  act(() => socket.event("done", 3, { user_message_id: 90, assistant_message_id: 91 }));
  expect(chat.companionBinding).toMatchObject({ userMessageId: 41, assistantMessageId: 42, phase: "completed" });
  expect(chat.state.messages.map(m => [m.role, m.id])).toEqual([["user", 41], ["assistant", 42]]);
  expect(screen.getByText("My draft")).toBeVisible();
  expect(screen.getByText("Native reply.")).toBeVisible();
  expect(chat.state.messages[1].suppressAutoplay).toBe(true);
  await act(async () => { await vi.advanceTimersByTimeAsync(1); });
  expect(speechRequests()).toHaveLength(0);
  expect(socket.sent.filter(frame => frame.type === "cancel_turn")).toHaveLength(0);

  act(() => { chat.sendMessage("Ordinary follow-up"); });
  const other = await open();
  expect(other).not.toBe(socket);
  expect(other.sent[0].parent_message_id).toBe(42);
  // Only the Coworker panel declares a surface; an ordinary chat send never does.
  expect(other.sent[0].config ?? {}).not.toHaveProperty("origin_surface");
  expect(chat.companionBinding).toBeNull();
  act(() => socket.event("done", 99, { user_message_id: 811, assistant_message_id: 812 }));
  expect(chat.state.isStreaming).toBe(true);
  act(() => {
    other.event("session", 1, {}, "ordinary");
    other.event("content", 2, {}, "ordinary", "Ordinary reply.");
    other.event("done", 3, { user_message_id: 43, assistant_message_id: 44 }, "ordinary");
  });
  expect(chat.state.messages[1].suppressAutoplay).toBe(true);
  await act(async () => { await vi.advanceTimersByTimeAsync(1); });
  expect(speechRequests()).toHaveLength(1);
});

it("keeps a finished ordinary runner on its original cursor before a successor exists", async () => {
  mount();
  act(() => { chat.sendMessage("First question"); });
  const first = await open(); bind(first); finish(first);
  act(() => first.event("session_meta", 1, { title: "Foreign title" }, "foreign-turn"));
  expect(chat.state.sessionTitle).toBe("");
  act(() => {
    first.event("content", 4, {}, "native-turn", "Extra old content");
    first.event("session_meta", 5, { title: "Original title", mastery_session_mode: "outline" });
  });
  expect(chat.state.sessionTitle).toBe("Original title");
  expect(chat.state.masterySessionMode).toBeNull();
  expect(chat.state.messages.at(-1)?.content).toBe("Native reply.");
  act(() => first.close());
  await act(async () => { await vi.advanceTimersByTimeAsync(3_000); });
  const reopened = await open();
  expect(reopened.sent).toEqual([{ type: "resume_from", protocol_version: "2.0", turn_id: "native-turn", seq: 5 }]);
});

it.each(["direct", "unavailable", "logout"] as const)("isolates editor text and staged files on a %s account switch", async route => {
  const db = new DraftDatabase(); db.install();
  const bobKey = "bob:builtinGeneral:/chat";
  db.records.set(bobKey, { text: "Bob's saved question", attachments: [] });
  const alice = { enabled: true, authenticated: true, user_id: "alice" };
  const bob = { enabled: true, authenticated: true, user_id: "bob" };
  const { fetchAuthStatus } = await import("@/lib/auth");
  let status: Awaited<ReturnType<typeof fetchAuthStatus>> = alice;
  await vi.mocked(fetchAuthStatus).withImplementation(async () => status, async () => {
    updateRecoveryPrincipal(alice);
    const { view, editor } = await mountWorkspace();
    const picker = view.container.querySelector<HTMLInputElement>('input[type="file"][multiple]')!;
    fireEvent.change(editor, { target: { value: "Alice's private question" } });
    await act(async () => { fireEvent.change(picker, { target: { files: [new File(["private"], "alice.txt", { type: "text/plain" })] } }); });
    expect(screen.getByRole("button", { name: "Remove alice.txt" })).toBeVisible();
    if (route === "unavailable") {
      status = null;
      await act(async () => { updateRecoveryPrincipal(null, "unavailable"); });
      expect(screen.getByRole("textbox")).toHaveValue("Alice's private question");
    }
    if (route === "logout") {
      status = { enabled: true, authenticated: false };
      await act(async () => { updateRecoveryPrincipal(status); });
      expect(screen.getByRole("textbox")).toHaveValue("");
      expect(screen.queryByRole("button", { name: "Remove alice.txt" })).toBeNull();
    }
    status = bob;
    await act(async () => { updateRecoveryPrincipal(bob); });
    const nextEditor = screen.getByRole("textbox");
    expect(nextEditor).toHaveValue("Bob's saved question");
    expect(screen.queryByRole("button", { name: "Remove alice.txt" })).toBeNull();
    fireEvent.change(nextEditor, { target: { value: "Edited by Bob" } });
    await act(async () => { await saveOnSwitch(); });
    expect(db.records.get(bobKey)).toMatchObject({ text: "Edited by Bob", attachments: [] });
  });
});

it.each(["ordinary", "companion"] as const)("delivers the first turn's title during the %s follow-up", async origin => {
  mount();
  act(() => { chat.sendMessage("First question"); });
  const first = await open(); bind(first); finish(first);
  await act(async () => { await vi.advanceTimersByTimeAsync(5_100); });
  if (origin === "ordinary") act(() => { chat.sendMessage("Follow-up question"); });
  else start({ ...input(), text: "Follow-up question" });
  const next = await open();
  expect(next).not.toBe(first);
  expect(next.sent.map(frame => frame.type)).toEqual(["start_turn"]);
  act(() => {
    next.event("session", 1, {}, "next-turn");
    first.event("session_meta", 1, { title: "Foreign title" }, "foreign-turn");
    first.receive({ type: "session_meta", seq: 4, turn_id: "native-turn", session_id: "elsewhere",
      metadata: { title: "Foreign session" }, timestamp: 4 });
  });
  expect(chat.state.sessionTitle).toBe("");
  act(() => {
    first.event("content", 4, {}, "native-turn", "Obsolete answer");
    first.event("session_meta", 5, { title: "Generated title", mastery_session_mode: "outline" });
    first.event("done", 6, { user_message_id: 81, assistant_message_id: 82 });
    next.event("content", 2, {}, "next-turn", "Follow-up answer");
  });
  expect(chat.state.sessionTitle).toBe("Generated title");
  expect(chat.state.masterySessionMode).toBeNull();
  expect(chat.state.isStreaming).toBe(true);
  expect(chat.state.messages.at(-1)?.content).toBe("Follow-up answer");
  await act(async () => { await vi.advanceTimersByTimeAsync(10_100); });
  expect(first.readyState).toBe(3);
  expect(next.readyState).toBe(1);
  act(() => next.close());
  await act(async () => { await vi.advanceTimersByTimeAsync(3_000); });
  const reopened = await open();
  expect(reopened.sent).toEqual([{ type: "resume_from", protocol_version: "2.0", turn_id: "next-turn", seq: 2 }]);
});

it.each(["principal", "unmount"])("closes a detached title socket on %s change", async change => {
  const view = mount();
  const sent = start(); const first = await open(); await sent; bind(first); finish(first);
  act(() => { chat.sendMessage("Follow-up"); });
  const next = await open();
  expect(first.readyState).toBe(1);
  act(() => {
    if (change === "unmount") view.unmount();
    else updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: "other" });
  });
  expect(first.readyState).toBe(3);
  expect(next.readyState).toBe(3);
});

it.each(["principal", "selection", "generation", "unmount"] as const)(
  "settles an unsent wait when its %s changes, without writing on the old socket", async change => {
    const view = mount();
    let current = true;
    const pending = start({ ...input(), current: () => current });
    const old = Socket.instances[0];
    act(() => {
      if (change === "principal") updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: "other" });
      if (change === "selection") chat.newSession();
      if (change === "generation") current = false;
      if (change === "unmount") view.unmount();
    });
    await open(old);
    expect(await pending).toBe("not_sent");
    expect(old.sent).toEqual([]);
    if (change === "generation") {
      expect(chat.state.messages).toHaveLength(1);
      expect(chat.state.messages[0]).toMatchObject({ role: "user", failedSubmission: true, content: "My draft" });
    }
  },
);

it("leaves the occupied ordinary runner and a second author's proposed text intact", async () => {
  mount();
  const proposed = input();
  act(() => { chat.sendMessage("native writer"); });
  expect(await start(proposed)).toBe("blocked");
  expect(proposed.text).toBe("My draft");
  const socket = await open();
  expect(Socket.instances).toHaveLength(1);
  expect(socket.url).not.toContain("expected_principal");
  expect(socket.sent.map(frame => frame.content)).toEqual(["native writer"]);
});

it("refuses mismatched destination, mode, and unresolved chat route before opening a socket", async () => {
  mount();
  const reviewed = input();
  for (const target of [
    { ...reviewed.target, principal: "user:unexpected" }, { ...reviewed.target, rawWorkspace: "" },
    { ...reviewed.target, workspace: "unproved" }, { ...reviewed.target, sessionKey: "new" },
    { ...reviewed.target, sessionId: "different" },
  ]) expect(await start({ ...reviewed, target })).toBe("blocked");
  act(() => chat.configureSession({ workspaceId: "other-general-alias" }));
  expect(await start(reviewed)).toBe("blocked");
  act(() => chat.configureSession({ workspaceId: "builtinGeneral", workspaceMode: "immersive_reading" }));
  expect(await start(reviewed)).toBe("blocked");
  act(() => chat.configureSession({ workspaceMode: null }));
  window.history.replaceState(null, "", "/chat/not-loaded?dt_workspace=builtinGeneral");
  expect(await start(reviewed)).toBe("blocked");
  expect(Socket.instances).toHaveLength(0);
});

it.each(["accepted", "declined", "timeout", "selected-away", "disconnected"] as const)(
  "returns the scoped cancel result for %s and awaits the actual terminal stream", async outcome => {
    mount();
    const sent = start();
    expect(await chat.cancelCompanionTurn(chat.companionBinding!)).toBe("unavailable");
    const socket = await open();
    expect(await sent).toBe("locally_queued");
    bind(socket);
    const bound = chat.companionBinding!;
    if (outcome === "selected-away") {
      act(() => chat.newSession());
      expect(await chat.cancelCompanionTurn(bound)).toBe("unavailable");
      expect(socket.sent).toHaveLength(1);
      return;
    }
    const verdict = chat.cancelCompanionTurn(bound);
    const cancel = socket.sent.at(-1)!;
    expect(cancel).toMatchObject({ type: "cancel_turn", turn_id: "native-turn", protocol_version: "2.0" });
    if (outcome === "timeout") await act(async () => { await vi.advanceTimersByTimeAsync(30_001); });
    else if (outcome === "disconnected") act(() => socket.close());
    else act(() => socket.receive({ type: "command_ack", command_id: cancel.command_id,
      command_type: "cancel_turn", accepted: outcome === "accepted", turn_id: "native-turn",
      error_code: "", message: "" }));
    expect(await verdict).toBe(outcome === "accepted" ? "acknowledged" : outcome === "declined" ? "refused" : "unknown");
    expect(chat.state.isStreaming).toBe(true);
    expect(chat.companionBinding?.phase).toBe("running");
    expect(socket.sent.filter(frame => frame.type === "cancel_turn")).toHaveLength(1);
  },
);

it("keeps a write exception uncertain and never queues its start for replay", async () => {
  mount();
  const sent = start();
  const socket = Socket.instances[0];
  socket.onWrite = () => { throw new Error("write outcome unknown"); };
  await open(socket);
  expect(await sent).toBe("unknown");
  expect(chat.companionBinding?.phase).toBe("unknown");
  expect(chat.state.messages.some(m => m.failedSubmission)).toBe(false);
  act(() => socket.close());
  await act(async () => { await vi.advanceTimersByTimeAsync(5000); });
  if (Socket.instances.length > 1) await open();
  expect(Socket.instances.flatMap(sock => sock.sent).filter(frame => frame.type === "start_turn")).toHaveLength(1);
});



it.each(["ordinary", "guarded"] as const)("replaces only an idle ordinary runner and reuses an idle guarded one (%s)", async origin => {
  mount();
  if (origin === "ordinary") {
    act(() => { chat.sendMessage("unsent local text"); });
    await act(async () => { await vi.advanceTimersByTimeAsync(12_500); });
  } else {
    let current = true;
    const unsent = start({ ...input(), current: () => current });
    current = false;
    await act(async () => { await vi.advanceTimersByTimeAsync(300); });
    expect(await unsent).toBe("not_sent");
  }
  const old = Socket.instances[0];
  act(() => { expect(chat.discardFailedSubmission(chat.state.messages[0].id!)).toBe(true); });
  const submitted = start({ ...input(), submissionId: "later-explicit-start" });
  const current = Socket.instances.at(-1)!;
  if (origin === "ordinary") {
    expect(old.readyState).toBe(3);
    expect(current).not.toBe(old);
    act(() => { old.open(); old.event("session", 1, {}, "retired"); old.close(); });
  } else expect(current).toBe(old);
  await open(current);
  expect(await submitted).toBe("locally_queued");
  expect(current.url).toContain("expected_principal=single-user");
  expect(current.sent.map(frame => frame.type)).toEqual(["start_turn"]);
});

it("rejects an unrelated turn before it can replace the transport resume cursor", async () => {
  mount();
  const sent = start();
  const first = await open();
  expect(await sent).toBe("locally_queued");
  bind(first);
  const bound = chat.companionBinding!;
  act(() => {
    first.event("done", 2, { user_message_id: 999, assistant_message_id: 1000 }, "old-turn");
    first.close();
  });
  await act(async () => { await vi.advanceTimersByTimeAsync(3_000); });
  const reopened = await open();
  expect(reopened.url).toBe(first.url);
  expect(reopened.sent).toEqual([{ type: "resume_from", protocol_version: "2.0", turn_id: "native-turn", seq: 1 }]);
  expect(await chat.cancelCompanionTurn(bound)).toBe("unavailable");
  finish(reopened);
  expect(chat.companionBinding?.assistantMessageId).toBe(42);
  expect(reopened.sent.some(frame => frame.type === "start_turn" || frame.type === "cancel_turn")).toBe(false);
});

it("ignores a late cancel result after a replacement turn takes the session", async () => {
  mount();
  const sent = start();
  const first = await open();
  expect(await sent).toBe("locally_queued");
  bind(first);
  const pending = chat.cancelCompanionTurn(chat.companionBinding!);
  const cancel = first.sent.at(-1)!;
  finish(first);
  act(() => { chat.sendMessage("subsequent native send"); });
  const next = await open();
  act(() => first.receive({ type: "command_ack", command_id: cancel.command_id, command_type: "cancel_turn",
    turn_id: "native-turn", accepted: true, message: "", error_code: "" }));
  expect(await pending).toBe("unknown");
  expect(next.readyState).toBe(1);
  expect(chat.state.isStreaming).toBe(true);
});

it("suppresses a legacy reply with no terminal IDs and learns IDs only from an exact revalidation", async () => {
  mount();
  const reviewed = input();
  const sent = start(reviewed);
  const socket = await open();
  expect(await sent).toBe("locally_queued");
  bind(socket);
  let respond!: (value: Response) => void;
  vi.mocked(apiFetch).mockImplementationOnce(() => new Promise(resolve => { respond = resolve; }));
  finish(socket, false);
  expect(chat.companionBinding?.assistantMessageId).toBeNull();
  expect(screen.getByText("Native reply.")).toBeVisible();
  await act(async () => { await vi.advanceTimersByTimeAsync(1); });
  expect(speechRequests()).toHaveLength(0);
  await act(async () => { respond(new Response(JSON.stringify({
    id: "native-session", status: "completed", preferences: {},
    messages: [
      { id: 81, role: "user", content: "My draft", metadata: { client_submission_id: reviewed.submissionId } },
      { id: 82, parent_message_id: 81, role: "assistant", content: "Native reply.", trace: { turn_id: "native-turn" } },
    ],
  }), { headers: { "content-type": "application/json" } })); });
  expect(chat.companionBinding).toMatchObject({ userMessageId: 81, assistantMessageId: 82 });
  expect(chat.state.messages.at(-1)?.suppressAutoplay).toBe(true);
  expect(speechRequests()).toHaveLength(0);
});



it("continues the explicitly selected native branch and refuses a selection change during connect", async () => {
  mount();
  vi.mocked(apiFetch).mockResolvedValueOnce(new Response(JSON.stringify({
    id: "native-session", status: "completed", preferences: { selected_branches: { "1": 2 } },
    messages: [
      { id: 1, role: "user", content: "Which branch?" },
      { id: 2, parent_message_id: 1, role: "assistant", content: "Chosen older reply" },
      { id: 3, parent_message_id: 1, role: "assistant", content: "Other newer reply" },
    ],
  }), { headers: { "content-type": "application/json" } }));
  await act(async () => { await chat.loadSession("native-session"); });
  const sent = start();
  const socket = await open();
  expect(await sent).toBe("locally_queued");
  expect(socket.sent[0]).toMatchObject({ parent_message_id: 2, session_id: "native-session" });
  bind(socket);
  finish(socket);
  const later = start({ ...input(), submissionId: "branch-race" });
  vi.mocked(apiFetch).mockResolvedValueOnce(new Response("{}"));
  act(() => { chat.switchBranch(1, 3); });
  const replacement = await open();
  expect(await later).toBe("not_sent");
  expect(replacement.sent).toHaveLength(0);
});



function Observer() { useObservedChat(); return null; }
async function mountWorkspace() {
  vi.mocked(apiFetch).mockImplementation(async () => new Response("{}", {
    headers: { "content-type": "application/json" },
  }));
  const view = render(<ChatStateAdapterProvider><Observer /><ChatWorkspace /><ToastViewport /></ChatStateAdapterProvider>);
  await act(async () => { await Promise.resolve(); });
  return { view, editor: screen.getByRole("textbox") as HTMLTextAreaElement };
}

it("keeps the actual ordinary editor intact when a companion wins during language preparation", async () => {
  let release!: (ready: boolean) => void;
  ui.languageWait = new Promise(resolve => { release = resolve; });
  const { editor } = await mountWorkspace();
  fireEvent.change(editor, { target: { value: "Keep my original editor" } });
  fireEvent.keyDown(editor, { key: "Enter" });
  const sent = start();
  await act(async () => { release(true); });
  expect(editor).toHaveValue("Keep my original editor");
  const socket = await open();
  expect(await sent).toBe("locally_queued");
  expect(socket.sent.map(frame => frame.content)).toEqual(["My draft"]);
});

it("evaluates a local editor claim before it persists or projects a native user row", async () => {
  mount();
  const onAdmission = vi.fn(() => false);
  act(() => { chat.sendMessage("blocked editor", undefined, undefined, undefined, undefined,
    { onAdmission }); });
  expect(chat.state.messages).toHaveLength(0);
  expect(onAdmission).toHaveBeenCalledOnce();
  expect(Socket.instances).toHaveLength(0);
});


function deferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (reason: unknown) => void;
  const promise = new Promise<T>((yes, no) => { resolve = yes; reject = no; });
  return { promise, resolve, reject };
}

// Keep transactions serialized. A read/write callback sees committed data and
// stages its changes until completion, including reads issued from onsuccess.
class DraftDatabase {
  records = new Map<string, Record<string, unknown>>();
  openGate?: Promise<void>;
  getGate?: Promise<void>;
  commitGate?: Promise<void>;
  abortNext = false;
  abortAll = false;
  starts = 0;
  private tail = Promise.resolve();

  install() {
    vi.stubGlobal("indexedDB", { open: () => {
      const request = { result: { transaction: () => this.transaction(), close() {} },
        onsuccess: () => {} };
      void Promise.resolve(this.openGate).then(() => request.onsuccess());
      return request;
    } });
  }

  private transaction() {
    const operations: Array<(rows: Map<string, Record<string, unknown>>) => Promise<void> | void> = [];
    const store = {
      get: (key: string) => {
        const read: { result?: unknown; onsuccess?: () => void } = {};
        operations.push(async rows => {
          await this.getGate;
          read.result = structuredClone(rows.get(key));
          read.onsuccess?.();
        });
        return read;
      },
      put: (value: Record<string, unknown>, key: string) => operations.push(rows => { rows.set(key, structuredClone(value)); }),
      delete: (key: string) => operations.push(rows => { rows.delete(key); }),
    };
    const tx = { objectStore: () => store, oncomplete: () => {}, onabort: () => {},
      error: new Error("fixture transaction aborted") };
    this.tail = this.tail.then(async () => {
      this.starts++;
      const rows = new Map(this.records);
      for (const operation of operations) await operation(rows);
      await this.commitGate;
      if (this.abortNext || this.abortAll) {
        this.abortNext = false;
        tx.onabort();
        return;
      }
      this.records = rows;
      tx.oncomplete();
    });
    return tx;
  }
}

it("assigns different write identities to coordinated stores of the same public draft", async () => {
  const storage = await import("@/lib/workspace-drafts");
  const db = new DraftDatabase();
  db.install();
  const draft = { text: "same", attachments: [] };
  await storage.saveWorkspaceDraft(draft);
  const first = [...db.records.values()][0].revision;
  await storage.saveWorkspaceDraft(draft);
  const second = [...db.records.values()][0].revision;
  expect(first).toEqual(expect.any(String));
  expect(second).not.toEqual(first);
  expect(await storage.readWorkspaceDraft()).toEqual(draft);
});



it("consumes an unchanged ordinary editor once via the button, before the native BIND", async () => {
  const { editor } = await mountWorkspace();
  fireEvent.change(editor, { target: { value: "Original native draft" } });
  await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Send" })); });
  expect(editor).toHaveValue("");
  expect(await start()).toBe("blocked");
  const socket = await open();
  expect(socket.sent.map(row => row.content)).toEqual(["Original native draft"]);
  expect(socket.sent[0]).not.toHaveProperty("onAdmission");
  expect(chat.state.messages[0].requestSnapshot).not.toHaveProperty("onAdmission");
  const originalKey = chat.state.sessionKey;
  bind(socket);
  expect(chat.state.promotedDraft).toEqual({ key: originalKey, submissionId: socket.sent[0].client_submission_id });
});

it.each(["edit-away-back", "prefill", "dictation", "language", "new-session", "workspace", "principal", "unmount", "configuration"] as const)(
  "keeps the real editor and writes no start when pending preparation loses %s", async change => {
    const wait = deferred<boolean>();
    ui.languageWait = wait.promise;
    const { view, editor } = await mountWorkspace();
    fireEvent.change(editor, { target: { value: "Original" } });
    await act(async () => { fireEvent.keyDown(editor, { key: "Enter" }); });
    act(() => {
      if (change === "edit-away-back") {
        fireEvent.change(editor, { target: { value: "Different" } });
        fireEvent.change(editor, { target: { value: "Original" } });
      }
      if (change === "prefill") window.dispatchEvent(new CustomEvent("dt:visualize-prompt", { detail: "Newer" }));
      if (change === "dictation") ui.dictation?.("dictated text");
      if (change === "new-session") chat.newSession();
      if (change === "workspace") window.history.replaceState(null, "", "/chat?dt_workspace=other");
      if (change === "principal") updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: "different" });
      if (change === "unmount") view.unmount();
      if (change === "configuration") chat.setLLMSelection({ profile_id: "changed", model_id: "new" });
    });
    await act(async () => { wait.resolve(change !== "language"); });
    expect(Socket.instances).toHaveLength(0);
    if (change === "configuration") {
      expect(screen.getByText("Your draft is still here. Check the conversation before sending again.")).toBeVisible();
    }
    if (["edit-away-back", "prefill", "dictation", "language", "configuration"].includes(change)) {
      expect(editor).toHaveValue(change === "prefill" ? "Newer" : change === "dictation" ? "Original dictated text" : "Original");
    }
  },
);

it.each(["accept", "reject", "lost", "newer-edit", "changed-owner"] as const)(
  "preserves the actual editor's scoped ask-user outcome (%s)", async outcome => {
    const { editor } = await mountWorkspace();
    act(() => { chat.sendMessage("Quiz"); });
    const stream = await open();
    bind(stream);
    act(() => {
      stream.event("tool_result", 2, { tool_call_id: "question-only", tool_metadata: {
        ask_user: { questions: [{ id: "question", prompt: "Which?", options: [{ label: "Answer" }] }] },
      } });
      stream.event("done", 3, { status: "completed", user_message_id: 51, assistant_message_id: 52 });
    });
    fireEvent.change(editor, { target: { value: "My typed answer" } });
    await act(async () => { fireEvent.keyDown(editor, { key: "Enter" }); });
    const socket = await open();
    const reply = socket.sent.find(frame => frame.type === "submit_user_reply");
    expect(reply).toBeDefined();
    if (outcome === "newer-edit") fireEvent.change(editor, { target: { value: "Newer edit" } });
    if (outcome === "changed-owner") act(() => { chat.newSession(); });
    if (outcome === "lost") await act(async () => { await vi.advanceTimersByTimeAsync(30_001); });
    else await act(async () => { socket.receive({ type: "command_ack", command_id: reply!.command_id,
      command_type: "submit_user_reply", turn_id: "native-turn", accepted: outcome !== "reject",
      error_code: "", message: "" }); });
    const starts = Socket.instances.flatMap(s => s.sent).filter(frame => frame.type === "start_turn");
    expect(starts).toHaveLength(outcome === "reject" ? 2 : 1);
    if (outcome !== "changed-owner") expect(editor).toHaveValue(
      outcome === "newer-edit" ? "Newer edit" : outcome === "lost" ? "My typed answer" : "");
  }
);

it("keeps a restored legacy draft and a later same-content writer independently owned", async () => {
  const storage = await import("@/lib/workspace-drafts");
  const db = new DraftDatabase(); db.install();
  const key = "local-admin:builtinGeneral:/chat";
  const original = { text: "A", attachments: [{ filename: "a", mimeType: "text/plain" }] };
  db.records.set(key, structuredClone(original));
  const owner = storage.captureDraftOwner()!;
  const legacy = (await storage.readOwnedWorkspaceDraft(owner, () => true))!;
  expect(db.records.get(key)).toEqual(original);
  await storage.saveWorkspaceDraft({ text: "B", attachments: [] });
  await storage.saveWorkspaceDraft(original);
  expect(await storage.writeOwnedWorkspaceDraft(legacy, { text: "", attachments: [] }, () => true)).toBeNull();
  const revised = (await storage.readOwnedWorkspaceDraft(owner, () => true))!;
  await storage.saveWorkspaceDraft({ text: "", attachments: [] });
  await storage.saveWorkspaceDraft(original);
  expect(await storage.writeOwnedWorkspaceDraft(revised, { text: "older edit", attachments: [] }, () => true)).toBeNull();
  expect(await storage.readWorkspaceDraft()).toEqual(original);
  await storage.transferWorkspaceDraft("destination");
  expect(await storage.readWorkspaceDraft()).toBeUndefined();
  expect(await storage.readWorkspaceDraft("destination", "/chat")).toEqual(original);
});

it.each(["principal", "open", "get", "commit", "abort"] as const)(
  "fences an owned nonempty save and reports the transaction outcome (%s)", async boundary => {
    const storage = await import("@/lib/workspace-drafts");
    const db = new DraftDatabase(); db.install();
    const owner = storage.captureDraftOwner()!;
    const expected = (await storage.readOwnedWorkspaceDraft(owner, () => true))!;
    const replacementKey = "different:builtinGeneral:/chat";
    db.records.set(replacementKey, { text: "private replacement", attachments: [] });
    const pause = deferred<void>();
    let live = true;
    if (boundary === "principal" || boundary === "open") db.openGate = pause.promise;
    if (boundary === "get") db.getGate = pause.promise;
    if (boundary === "commit") db.commitGate = pause.promise;
    if (boundary === "abort") db.abortNext = true;
    const write = storage.writeOwnedWorkspaceDraft(expected, { text: "mine", attachments: [] }, () => live);
    if (boundary === "abort") await expect(write).rejects.toThrow(/aborted/);
    else {
      let settled = false;
      void write.then(() => { settled = true; });
      await act(async () => { await Promise.resolve(); });
      expect(settled).toBe(false);
      if (boundary === "principal") updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: "different" });
      if (boundary === "open") window.history.replaceState(null, "", "/another-route?dt_workspace=builtinGeneral");
      if (boundary === "get") live = false;
      pause.resolve();
      const receipt = await write;
      if (boundary === "commit") expect(receipt?.record?.text).toBe("mine");
      else expect(receipt).toBeNull();
    }
    expect(db.records.get(expected.key)?.text).toBe(boundary === "commit" ? "mine" : undefined);
    expect(db.records.get(replacementKey)?.text).toBe("private replacement");
  },
);

it("retires a click during initial restoration and preserves the merged draft", async () => {
  const db = new DraftDatabase(); db.install();
  db.records.set("local-admin:builtinGeneral:/chat", { text: "saved before", attachments: [] });
  const pending = deferred<void>(); db.getGate = pending.promise;
  const { editor } = await mountWorkspace();
  fireEvent.change(editor, { target: { value: "now" } });
  fireEvent.keyDown(editor, { key: "Enter" });
  await act(async () => { pending.resolve(); });
  expect(editor).toHaveValue("saved before\nnow");
  expect(screen.getByText("Draft restored. Review it before sending.")).toBeVisible();
  expect(Socket.instances).toHaveLength(0);
  expect(db.records.get("local-admin:builtinGeneral:/chat")?.text).toBe("saved before");
});



it("marks a locally accepted draft uncertain when its generation closes before BIND", async () => {
  mount();
  const sent = start();
  const first = await open();
  expect(await sent).toBe("locally_queued");
  act(() => first.close());
  expect(chat.companionBinding?.phase).toBe("unknown");
  expect(chat.state.messages.some(row => row.failedSubmission)).toBe(false);
  await act(async () => { await vi.advanceTimersByTimeAsync(2000); });
  const replacement = await open();
  expect(replacement.sent.filter(frame => frame.type === "start_turn")).toEqual([]);
  act(() => replacement.event("session", 1, {}, "uncorrelated-turn"));
  expect(chat.companionBinding?.sessionId).toBeNull();
  expect(chat.companionBinding?.turnId).toBeNull();
  act(() => { chat.sendMessage("do not overwrite uncertainty"); });
  expect(chat.state.messages.filter(row => row.role === "user")).toHaveLength(1);
});



function saveOnSwitch() {
  const pending: Promise<void>[] = [];
  window.dispatchEvent(new CustomEvent("deeptutor:before-workspace-switch", { detail: pending }));
  return Promise.all(pending);
}

it("restores the draft when a failed account check succeeds on retry", async () => {
  const { fetchAuthStatus } = await import("@/lib/auth");
  const db = new DraftDatabase();
  db.install();
  db.records.set("local-admin:builtinGeneral:/chat", { text: "Draft after reconnect", attachments: [] });
  updateRecoveryPrincipal(null, "unavailable");
  const status = { enabled: false, authenticated: true };
  vi.mocked(fetchAuthStatus).mockResolvedValueOnce(null).mockImplementation(async () => {
    updateRecoveryPrincipal(status);
    return status;
  });
  try {
    const { editor } = await mountWorkspace();
    expect(editor).toHaveValue("");
    await act(async () => { await vi.advanceTimersByTimeAsync(1_200); });
    expect(editor).toHaveValue("Draft after reconnect");
    expect(screen.getByRole("button", { name: "Send" })).toBeEnabled();
  } finally {
    vi.mocked(fetchAuthStatus).mockReset().mockResolvedValue(status);
  }
});

it("keeps typed text in the editor if a workspace switch cannot identify its owner", async () => {
  const { fetchAuthStatus } = await import("@/lib/auth");
  updateRecoveryPrincipal(null, "unavailable");
  vi.mocked(fetchAuthStatus).mockResolvedValue(null);
  try {
    const { editor } = await mountWorkspace();
    fireEvent.change(editor, { target: { value: "Do not lose this draft" } });
    await expect(saveOnSwitch()).rejects.toThrow(/account/i);
    expect(editor).toHaveValue("Do not lose this draft");
  } finally {
    vi.mocked(fetchAuthStatus).mockReset().mockResolvedValue({ enabled: false, authenticated: true });
  }
});

it("keeps existing edits exactly once when the same account recovers", async () => {
  const { fetchAuthStatus } = await import("@/lib/auth");
  const db = new DraftDatabase();
  db.install();
  db.records.set("local-admin:builtinGeneral:/chat", { text: "Saved draft", attachments: [] });
  const { editor } = await mountWorkspace();
  expect(editor).toHaveValue("Saved draft");
  fireEvent.change(editor, { target: { value: "Saved draft with unsent edits" } });
  const restoreAccount = deferred<{ enabled: boolean; authenticated: boolean }>();
  vi.mocked(fetchAuthStatus).mockReturnValueOnce(restoreAccount.promise);
  await act(async () => { updateRecoveryPrincipal(null, "unavailable"); });
  await act(async () => {
    updateRecoveryPrincipal({ enabled: false, authenticated: true });
    restoreAccount.resolve({ enabled: false, authenticated: true });
  });
  expect(screen.getByRole("textbox")).toHaveValue("Saved draft with unsent edits");
  expect(screen.getByRole("button", { name: "Send" })).toBeEnabled();
});

it("saves a draft under its verified owner when account status goes offline", async () => {
  const { fetchAuthStatus } = await import("@/lib/auth");
  const db = new DraftDatabase();
  db.install();
  const key = "local-admin:builtinGeneral:/chat";
  db.records.set(key, { text: "Verified draft", attachments: [] });
  const { editor } = await mountWorkspace();
  expect(editor).toHaveValue("Verified draft");
  vi.mocked(fetchAuthStatus).mockResolvedValue(null);
  try {
    fireEvent.change(editor, { target: { value: "Edited offline" } });
    await act(async () => { await saveOnSwitch(); });
    expect(db.records.get(key)?.text).toBe("Edited offline");
  } finally {
    vi.mocked(fetchAuthStatus).mockReset().mockResolvedValue({ enabled: false, authenticated: true });
  }
});

it("retains unread saved content across failed restoration, a repeated managed save and later admission", async () => {
  const db = new DraftDatabase(); db.install();
  const key = "local-admin:builtinGeneral:/chat";
  db.records.set(key, { text: "Unread text", attachments: [] });
  db.abortAll = true;
  const { editor } = await mountWorkspace();
  expect(editor).toHaveValue("");
  fireEvent.change(editor, { target: { value: "First attempt" } });
  db.abortAll = false;
  await act(async () => { await saveOnSwitch(); });
  expect(db.records.get(key)?.text).toBe("Unread text\nFirst attempt");
  fireEvent.change(editor, { target: { value: "Updated" } });
  await act(async () => { await saveOnSwitch(); });
  expect(db.records.get(key)?.text).toBe("Unread text\nUpdated");
  await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Send" })); });
  expect(db.records.get(key)?.text).toBe("Unread text");
  expect(editor).toHaveValue("");
});

it("refuses a stale failed-restore merge at the transaction after the editor changes", async () => {
  const db = new DraftDatabase(); db.install();
  const key = "local-admin:builtinGeneral:/chat";
  db.records.set(key, { text: "Prior", attachments: [] }); db.abortAll = true;
  const { editor } = await mountWorkspace();
  db.abortAll = false;
  fireEvent.change(editor, { target: { value: "First" } });
  const gate = deferred<void>(); db.getGate = gate.promise;
  const saving = saveOnSwitch();
  await act(async () => { await Promise.resolve(); });
  fireEvent.change(editor, { target: { value: "Newer" } });
  gate.resolve();
  await expect(saving).rejects.toThrow(/changed/);
  expect(db.records.get(key)?.text).toBe("Prior");
  expect(editor).toHaveValue("Newer");
});

it("preserves a successor record when another writer commits ahead of delayed managed cleanup", async () => {
  const storage = await import("@/lib/workspace-drafts");
  const db = new DraftDatabase(); db.install();
  await storage.saveWorkspaceDraft({ text: "Recovered", attachments: [] });
  const { editor } = await mountWorkspace();
  expect(editor).toHaveValue("Recovered");
  const gate = deferred<void>();
  db.openGate = gate.promise;
  await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Send" })); });
  expect(editor).toHaveValue("");
  db.openGate = undefined;
  await storage.saveWorkspaceDraft({ text: "Replacement", attachments: [] });
  await act(async () => { gate.resolve(); });
  expect(await storage.readWorkspaceDraft()).toEqual({ text: "Replacement", attachments: [] });
});

it("preserves the latest attachment set when a pending ordinary send loses its selection", async () => {
  const { editor, view } = await mountWorkspace();
  const picker = view.container.querySelector<HTMLInputElement>('input[type="file"][multiple]')!;
  const add = async (name: string) => {
    await act(async () => { fireEvent.change(picker, { target: { files: [new File(["x"], name, { type: "text/plain" })] } }); });
  };
  await add("first.txt");
  fireEvent.change(editor, { target: { value: "with attachment" } });
  const wait = deferred<boolean>(); ui.languageWait = wait.promise;
  await act(async () => { fireEvent.keyDown(editor, { key: "Enter" }); });
  fireEvent.click(screen.getByRole("button", { name: "Remove first.txt" }));
  await add("later.txt");
  await act(async () => { wait.resolve(true); });
  expect(Socket.instances).toHaveLength(0);
  expect(editor).toHaveValue("with attachment");
  ui.languageWait = null;
  await act(async () => { fireEvent.keyDown(editor, { key: "Enter" }); });
  const socket = await open();
  expect(socket.sent[0].attachments).toMatchObject([{ filename: "later.txt" }]);
});

it("retires late restored file bytes after the original editor unmounts", async () => {
  const db = new DraftDatabase(); db.install();
  const key = "local-admin:builtinGeneral:/chat";
  db.records.set(key, { text: "Restored", attachments: [{ filename: "note.txt", base64: "eA==", mimeType: "text/plain" }] });
  const wait = deferred<string>();
  const { readFileAsDataUrl } = await import("@/lib/file-attachments");
  vi.mocked(readFileAsDataUrl).mockImplementation(() => wait.promise);
  const { editor, view } = await mountWorkspace();
  fireEvent.keyDown(editor, { key: "Enter" });
  view.unmount();
  await act(async () => { wait.resolve("data:text/plain;base64,eA=="); });
  expect(Socket.instances).toHaveLength(0);
  expect(db.records.get(key)?.text).toBe("Restored");
  vi.mocked(readFileAsDataUrl).mockResolvedValue("data:text/plain;base64,dGV4dA==");
});



it("refuses an older reference selection with the same number of entries", async () => {
  const { editor } = await mountWorkspace();
  act(() => { chat.setResourceSelection({ skills: ["first"], mcp: [] }); });
  const wait = deferred<boolean>(); ui.languageWait = wait.promise;
  fireEvent.change(editor, { target: { value: "Use current resources" } });
  await act(async () => { fireEvent.keyDown(editor, { key: "Enter" }); });
  act(() => { chat.setResourceSelection({ skills: ["second"], mcp: [] }); });
  await act(async () => { wait.resolve(true); });
  expect(Socket.instances).toHaveLength(0);
  expect(chat.state.resourceSelection.skills).toEqual(["second"]);
  expect(editor).toHaveValue("Use current resources");
});

it("leaves the ordinary editor claim unconsumed on exception and releases the same key", async () => {
  mount();
  await act(async () => { await chat.sendMessage("failed claim", undefined, undefined, undefined, undefined,
    { onAdmission: () => { throw new Error("retired editor"); } }); });
  expect(chat.state.messages).toEqual([]);
  const sent = start();
  await open();
  expect(await sent).toBe("locally_queued");
});

it("keeps an existing session's uncertain start linked to exact persisted evidence", async () => {
  mount();
  vi.mocked(apiFetch).mockResolvedValueOnce(new Response(JSON.stringify({
    id: "native-session", status: "completed", messages: [], preferences: {},
  })));
  await act(async () => { await chat.loadSession("native-session"); });
  const reviewed = input();
  const pending = start(reviewed);
  const sock = await open();
  expect(await pending).toBe("locally_queued");
  vi.mocked(apiFetch).mockResolvedValueOnce(new Response(JSON.stringify({
    id: "native-session", status: "completed", preferences: {}, messages: [
      { id: 91, role: "user", content: "My draft", metadata: { client_submission_id: reviewed.submissionId } },
      { id: 92, role: "assistant", parent_message_id: 91, content: "Native persisted",
        trace: { turn_id: "recovered" }, events: [{ type: "done", turn_id: "recovered", metadata: { status: "completed" } }] },
    ],
  })));
  await act(async () => { sock.close(); });
  expect(chat.companionBinding).toMatchObject({ phase: "completed", turnId: "recovered", userMessageId: 91, assistantMessageId: 92 });
  expect(chat.state.messages.at(-1)?.suppressAutoplay).toBe(true);
  expect(sock.sent.map(frame => frame.type)).toEqual(["start_turn"]);
});


it("refuses an ordinary-looking session whose selected reply still has a mastery card", async () => {
  mount();
  vi.mocked(apiFetch).mockResolvedValueOnce(new Response(JSON.stringify({
    id: "native-session", status: "completed", preferences: {}, messages: [
      { id: 1, role: "user", content: "Ask me" },
      { id: 2, parent_message_id: 1, role: "assistant", content: "Which?",
        events: [{ type: "tool_result", turn_id: "previous", metadata: { tool_call_id: "card",
          tool_metadata: { mastery_question: { question_id: "q", prompt: "Which?" } } } }] },
    ],
  })));
  await act(async () => { await chat.loadSession("native-session"); });
  expect(await start()).toBe("blocked");
  expect(Socket.instances).toHaveLength(0);
});


it("fix1 keeps a record-then-throw submission live through late BIND and the ordinary writer", async () => {
  const { editor } = await mountWorkspace();
  const interloper = "Keep this for later";
  fireEvent.change(editor, { target: { value: interloper } });
  const reviewed = input();
  const sent = start(reviewed);
  const socket = Socket.instances[0];
  socket.onWrite = () => { throw new Error("completion of write unknown"); };
  await open(socket);
  expect(await sent).toBe("unknown");
  expect(chat.state.messages.at(-1)?.events?.some(e => e.metadata?.turn_terminal)).toBe(false);
  socket.onWrite = undefined;
  bind(socket);
  await act(async () => { fireEvent.keyDown(editor, { key: "Enter" }); });
  expect(chat.state.isStreaming).toBe(true);
  expect(editor).toHaveValue(interloper);
  act(() => { chat.sendMessage("independent ordinary surface"); });
  expect(socket.sent.filter(f => f.type === "start_turn").map(f => f.client_submission_id)).toEqual([reviewed.submissionId]);
  finish(socket);
  expect(chat.companionBinding).toMatchObject({ submissionId: reviewed.submissionId, phase: "completed", userMessageId: 41, assistantMessageId: 42 });
});

it("fix1 rejects active-turn info before it can change the physical resume target", async () => {
  mount();
  const sent = start(); const socket = await open(); await sent; bind(socket);
  act(() => {
    socket.receive({ type: "active_turn_info", turn_id: "different", status: "running", owner_id: "worker" });
    socket.close();
  });
  await act(async () => { await vi.advanceTimersByTimeAsync(2000); });
  const successor = await open();
  expect(successor.sent.filter(f => f.type === "resume_from")).toEqual([
    { type: "resume_from", turn_id: "native-turn", seq: 1, protocol_version: "2.0" },
  ]);
});
it("fix1 ignores unaddressed protocol errors from a later generation before BIND", async () => {
  mount(); const sent = start(); const socket = await open(); await sent;
  act(() => socket.close());
  await act(async () => { await vi.advanceTimersByTimeAsync(2000); });
  const successor = await open();
  act(() => successor.receive({ type: "protocol_error", error_code: "start_turn_rejected", message: "old",
    retryable: false, session_id: "", turn_id: "" }));
  expect(chat.companionBinding?.phase).toBe("unknown");
  expect(chat.state.messages.some(row => row.failedSubmission)).toBe(false);
});
it.each([false, true])("fix1 discards delayed known-turn history before effects on a replacement (grace expired=%s)", async expired => {
  mount(); const sent = start(); const first = await open(); await sent; bind(first);
  if (expired) {
    finish(first);
    await act(async () => { await vi.advanceTimersByTimeAsync(16_000); });
  }
  const delayed = deferred<Response>();
  vi.mocked(apiFetch).mockImplementationOnce(() => delayed.promise);
  const reading = chat.loadSession("native-session", { revalidate: true });
  if (!expired) finish(first);
  act(() => { chat.sendMessage("A replacement ordinary turn"); });
  const replacement = await open();
  act(() => {
    replacement.event("session", 1, {}, "replacement");
    replacement.event("content", 2, {}, "replacement", "Replacement reply");
    replacement.event("done", 3, { user_message_id: 43, assistant_message_id: 44 }, "replacement");
  });
  await act(async () => {
    delayed.resolve(new Response(JSON.stringify({ id: "native-session", status: "running", preferences: {}, messages: [],
      active_turns: [{ id: "stale-fetch", turn_id: "stale-fetch", status: "running" }] })));
    await reading;
    await vi.advanceTimersByTimeAsync(400);
  });
  expect(chat.state.messages.at(-1)?.id).toBe(44);
  expect(chat.state.isStreaming).toBe(false);
  expect(Socket.instances).toHaveLength(2);
  expect(Socket.instances.flatMap(s => s.sent).some(f => f.turn_id === "stale-fetch")).toBe(false);
});

function persistedPair(submission: string) {
  return [
    { role: "user", id: 41, content: "My draft", metadata: { client_submission_id: submission } },
    { role: "assistant", id: 42, parent_message_id: 41, content: "Native reply.", trace: { turn_id: "native-turn" } },
  ];
}
it("fix1 keeps the current no-ID reply when lagging history includes only an earlier suppressed reply", async () => {
  mount(); const initial = input(); const sent = start(initial); const first = await open(); await sent; bind(first); finish(first);
  const second = { ...input(), submissionId: "second-companion", text: "Second question" };
  const sent2 = start(second); const next = await open(); await sent2;
  const delayed = deferred<Response>();
  vi.mocked(apiFetch).mockImplementationOnce(() => delayed.promise);
  act(() => { next.event("session", 1, {}, "second-turn"); next.event("content", 2, {}, "second-turn", "Different reply");
    next.event("done", 3, { status: "completed" }, "second-turn"); });
  await act(async () => { delayed.resolve(new Response(JSON.stringify({ id: "native-session", status: "completed",
    preferences: {}, messages: persistedPair(initial.submissionId) }))); });
  expect(chat.state.messages.at(-1)).toMatchObject({ content: "Different reply", suppressAutoplay: true });
  expect(chat.companionBinding).toMatchObject({ submissionId: second.submissionId, turnId: "second-turn", assistantMessageId: null });
});

it.each([true, false])("fix1 retires only a proven newer selected native descendant (background=%s)", async background => {
  mount(); const initial = input(); const sent = start(initial); const socket = await open(); await sent; bind(socket); finish(socket);
  const pair = persistedPair(initial.submissionId);
  const later = [...pair,
    { role: "user", id: 81, parent_message_id: 42, content: "Next", metadata: { client_submission_id: "other" } },
    { role: "assistant", id: 82, parent_message_id: 81, content: "Answer", trace: { turn_id: "other-turn" } },
  ];
  const load = async (messages: unknown[]) => {
    vi.mocked(apiFetch).mockResolvedValueOnce(new Response(JSON.stringify({ id: "native-session", status: "completed",
      preferences: {}, messages })));
    await act(async () => { await chat.loadSession("native-session", { revalidate: background }); });
  };
  await load([...pair, { role: "assistant", id: 67, parent_message_id: 41, content: "Sibling", trace: { turn_id: "other-sibling" } }]);
  expect(chat.companionBinding?.turnId).toBe("native-turn");
  await load(later);
  expect(chat.companionBinding).toBeNull();
  expect(chat.state.messages.find(row => row.id === 42)?.suppressAutoplay).toBe(true);
  expect(chat.state.messages.at(-1)?.suppressAutoplay).toBeUndefined();
});

it.each(["put", "clear"])("fix1 records committed %s lineage despite typing before transaction completion", async kind => {
  const db = new DraftDatabase(); db.install();
  const key = "local-admin:builtinGeneral:/chat";
  db.records.set(key, { text: "Initial", attachments: [] });
  const { editor } = await mountWorkspace();
  const gate = deferred<void>(); db.commitGate = gate.promise;
  let oldSwitch: Promise<unknown> | undefined;
  if (kind === "put") {
    fireEvent.change(editor, { target: { value: "First write" } });
    oldSwitch = saveOnSwitch().then(() => "saved", () => "stale editor");
  } else await act(async () => { fireEvent.keyDown(editor, { key: "Enter" }); });
  await act(async () => { await Promise.resolve(); });
  fireEvent.change(editor, { target: { value: "Newer input" } });
  await act(async () => { gate.resolve(); await oldSwitch; });
  expect(db.records.get(key)?.text).toBe(kind === "put" ? "First write" : undefined);
  await act(async () => { await saveOnSwitch(); });
  expect(editor).toHaveValue("Newer input");
  expect(db.records.get(key)?.text).toBe("Newer input");
});

it.each(["own", "different", "own-newer", "own-rewritten"])(
  "fix1 only the admitted submission may retain its pending draft clear across promotion (%s)", async which => {
    const db = new DraftDatabase(); db.install();
    const key = "local-admin:builtinGeneral:/chat";
    db.records.set(key, { text: "Initial", attachments: [] });
    const { editor } = await mountWorkspace();
    const delayed = deferred<void>();
    db.openGate = delayed.promise;
    await act(async () => { fireEvent.keyDown(editor, { key: "Enter" }); });
    db.openGate = undefined;
    let socket = Socket.instances[0];
    if (which === "different") {
      await act(async () => { await vi.advanceTimersByTimeAsync(12_500); });
      act(() => { chat.discardFailedSubmission(chat.state.messages[0].id!); });
      const winner = start({ ...input(), submissionId: "different-submission" }); socket = await open(); await winner;
    } else await open(socket);
    bind(socket);
    if (which === "own-newer") fireEvent.change(editor, { target: { value: "Newer editor" } });
    if (which === "own-rewritten") {
      const storage = await import("@/lib/workspace-drafts");
      await storage.saveWorkspaceDraft({ text: "Written elsewhere", attachments: [] });
    }
    await act(async () => { delayed.resolve(); });
    expect(db.records.get(key)?.text).toBe(which === "own" ? undefined : which === "own-rewritten" ? "Written elsewhere" : "Initial");
    if (which === "own-newer") expect(editor).toHaveValue("Newer editor");
    if (which === "different") {
      expect(editor).toHaveValue("");
      fireEvent.change(editor, { target: { value: "New ordinary draft" } });
      await act(async () => { await saveOnSwitch(); });
      expect(db.records.get(key)?.text).toBe("Initial\nNew ordinary draft");
    }
  }
);



it("fix1 refuses a stale active summary read for an unknown binding that already has an exact turn ID", async () => {
  mount();
  const detail = (rows: object[], active?: string) => new Response(JSON.stringify({
    id: "native-session", status: active ? "running" : "completed", preferences: {}, messages: rows,
    active_turns: active ? [{ id: active, turn_id: active, status: "running" }] : [],
  }));
  vi.mocked(apiFetch).mockResolvedValueOnce(detail([]));
  await act(async () => { await chat.loadSession("native-session"); });
  const proposal = input();
  const sent = start(proposal); const original = await open(); await sent;
  const pair = persistedPair(proposal.submissionId);
  vi.mocked(apiFetch).mockResolvedValueOnce(detail(pair));
  await act(async () => { original.close(); });
  expect(chat.companionBinding).toMatchObject({ phase: "unknown", turnId: "native-turn", assistantMessageId: 42 });
  const gate = deferred<Response>();
  vi.mocked(apiFetch).mockImplementationOnce(() => gate.promise);
  const oldRead = chat.loadSession("native-session", { revalidate: true });
  vi.mocked(apiFetch).mockResolvedValueOnce(detail(pair, "replacement-owner"));
  await act(async () => { await chat.loadSession("native-session"); });
  const replacement = await open();
  expect(replacement.sent.some(f => f.turn_id === "replacement-owner")).toBe(true);
  const prior = structuredClone(replacement.sent);
  await act(async () => { gate.resolve(detail(pair, "native-turn")); await oldRead; await vi.advanceTimersByTimeAsync(300); });
  expect(replacement.sent).toEqual(prior);
  expect(chat.companionBinding).toBeNull();
  expect(chat.state.isStreaming).toBe(true);
});



it("fix2 transfers foreground active-turn recovery to its own native socket before projecting it", async () => {
  mount();
  const proposal = input();
  const sent = start(proposal); const companion = await open(); await sent; bind(companion);
  vi.mocked(apiFetch).mockResolvedValueOnce(new Response(JSON.stringify({
    id: "native-session", status: "running", preferences: {}, messages: persistedPair(proposal.submissionId),
    active_turns: [{ id: "other-active", turn_id: "other-active", status: "running" }],
  })));
  await act(async () => { await chat.loadSession("native-session"); });
  expect(companion.sent.filter(frame => frame.turn_id === "other-active")).toEqual([]);
  expect(companion.readyState).toBe(3);
  expect(chat.companionBinding).toBeNull();
  const other = await open();
  expect(other).not.toBe(companion);
  expect(other.url).not.toContain("expected_principal");
  const follows = other.sent.filter(frame => frame.type === "resume_from" || frame.type === "subscribe_turn");
  expect(follows.map(frame => frame.turn_id)).toEqual(["other-active"]);
  act(() => {
    companion.event("content", 2, {}, "native-turn", "Retired content");
    other.event("session", 1, {}, "other-active");
    other.event("content", 2, {}, "other-active", "Selected active answer");
    other.event("done", 3, { status: "completed", user_message_id: 71, assistant_message_id: 72 }, "other-active");
  });
  expect(chat.state.messages.at(-1)?.content).toContain("Selected active answer");
  expect(chat.state.messages.some(row => row.content.includes("Retired content"))).toBe(false);
  expect(chat.state.isStreaming).toBe(false);
});

it.each(["legacy", "revision", "edited", "rewritten", "failed-restore", "partial-attachment"] as const)(
  "fix2 saves the surviving ordinary editor once across a foreign BIND (%s)", async kind => {
    const db = new DraftDatabase(); db.install();
    const key = "local-admin:builtinGeneral:/chat";
    const attachment = { filename: "note.txt", mimeType: "text/plain", base64: "dGV4dA==" };
    const missingBytes = { filename: "missing.txt", mimeType: "text/plain" };
    const expectedAttachments = kind === "partial-attachment" ? [missingBytes, attachment] : [attachment];
    const initial = { text: "Already restored", attachments: expectedAttachments };
    const storage = await import("@/lib/workspace-drafts");
    if (kind === "legacy") db.records.set(key, structuredClone(initial));
    else await storage.saveWorkspaceDraft(initial);
    db.abortAll = kind === "failed-restore";
    const { editor } = await mountWorkspace();
    db.abortAll = false;
    const edited = kind === "failed-restore" ? "Edited after failure" :
      kind === "edited" ? "Edited before promotion" : "Already restored";
    if (kind === "failed-restore") {
      expect(editor).toHaveValue("");
      fireEvent.change(editor, { target: { value: edited } });
      await act(async () => { await saveOnSwitch(); });
    } else {
      expect(editor).toHaveValue("Already restored");
      const remove = screen.getByRole("button", { name: "Remove note.txt" });
      if (kind === "edited") {
        fireEvent.change(editor, { target: { value: edited } });
        fireEvent.click(remove);
      }
    }
    if (kind === "rewritten") await storage.saveWorkspaceDraft({ text: "Other tab", attachments: [] });
    const result = start();
    const socket = await open(); await result;
    await act(async () => { socket.event("session", 1); });
    expect(editor).toHaveValue(edited);
    await act(async () => { await saveOnSwitch(); });
    const expectedText = kind === "rewritten" ? "Other tab\n" + edited :
      kind === "failed-restore" ? initial.text + "\n" + edited : edited;
    const remainingAttachments = kind === "edited" ? [] : expectedAttachments;
    expect(await storage.readWorkspaceDraft()).toEqual({ text: expectedText, attachments: remainingAttachments });
    fireEvent.change(editor, { target: { value: "Newest" } });
    await act(async () => { await saveOnSwitch(); });
    expect(await storage.readWorkspaceDraft()).toEqual({
      text: kind === "rewritten" ? "Other tab\nNewest" : kind === "failed-restore" ? initial.text + "\nNewest" : "Newest",
      attachments: remainingAttachments,
    });
  },
);



it("fix3 seeds the only recovery cursor from B after completed A's parked-card runner expired", async () => {
  mount(); const proposal = input(); const sent = start(proposal); const a = await open(); await sent; bind(a);
  act(() => {
    a.event("tool_result", 2, { tool_call_id: "parked-A", tool_metadata: {
      ask_user: { questions: [{ id: "q", prompt: "Which?", options: [{ label: "Answer" }] }] },
    } });
    a.event("done", 3, { status: "completed", user_message_id: 41, assistant_message_id: 42 });
  });
  await act(async () => { await vi.advanceTimersByTimeAsync(16_000); });
  expect(a.readyState).toBe(3);
  expect(chat.companionBinding?.turnId).toBe("native-turn");
  vi.mocked(apiFetch).mockResolvedValueOnce(new Response(JSON.stringify({
    id: "native-session", status: "running", updated_at: Date.now() / 1000, preferences: {},
    messages: persistedPair(proposal.submissionId), active_turns: [{ id: "B", turn_id: "B", status: "running" }],
  })));
  await act(async () => { await chat.loadSession("native-session"); });
  const b = await open();
  expect(b.sent.filter(f => f.type === "resume_from" || f.type === "subscribe_turn").map(f => f.turn_id)).toEqual(["B"]);
  const earlier = chat.state.messages.find(row => row.id === 42)!;
  expect(earlier).toMatchObject({ content: "Native reply.", suppressAutoplay: true });
  act(() => {
    a.event("content", 4, {}, "native-turn", "late A");
    b.event("content", 1, {}, "native-turn", "late A");
    b.receive({ type: "active_turn_info", turn_id: "native-turn", status: "running", owner_id: "retired" });
    b.event("session", 1, {}, "B"); b.event("content", 2, {}, "B", "Current B reply");
    b.event("done", 3, { status: "completed", user_message_id: 71, assistant_message_id: 72 }, "B");
  });
  expect(chat.state.messages.find(row => row.id === 42)).toEqual(earlier);
  const recovered = chat.state.messages.find(row => row.id === 72);
  expect(recovered).toMatchObject({ role: "assistant", content: "Current B reply", parentMessageId: 71 });
  expect(recovered?.suppressAutoplay).toBeUndefined();
  expect(chat.state.messages.filter(row => row.role === "user").map(row => row.id)).toEqual([41]);
  expect(screen.getByText("Native reply.")).toBeVisible();
  expect(screen.getByText("Current B reply")).toBeVisible();
  await act(async () => { await vi.advanceTimersByTimeAsync(1); });
  expect(speechRequests()).toHaveLength(1);
  expect(chat.state.messages.some(row => row.content.includes("late A"))).toBe(false);
  expect(chat.companionBinding).toBeNull();
  act(() => { chat.sendMessage("After B"); });
  const c = await open();
  expect(c).not.toBe(b);
  expect(c.sent.map(f => f.type)).toEqual(["start_turn"]);
  expect(c.sent[0].parent_message_id).toBe(72);
  act(() => {
    c.event("session", 1, {}, "C"); c.event("content", 2, {}, "C", "Current C reply");
    c.event("done", 3, { user_message_id: 81, assistant_message_id: 82 }, "C");
  });
  expect(chat.state.messages.map(row => row.id)).toEqual([41, 42, 72, 81, 82]);
  expect(screen.getByText("Current C reply")).toBeVisible();
});

function recoveryHistory(rows: object[], running = true, assistantId?: number) {
  return new Response(JSON.stringify({
    id: "native-session", status: running ? "running" : "completed", updated_at: Date.now() / 1000,
    preferences: {}, messages: rows, active_turns: running
      ? [{ id: "B", turn_id: "B", status: "running", assistant_message_id: assistantId }] : [],
  }));
}

it("fix4 reuses the identified history assistant even when another branch is stored last", async () => {
  mount();
  const rows = [...persistedPair("A"),
    { id: 71, role: "user", content: "Real B question", parent_message_id: 42 },
    { id: 72, role: "assistant", content: "Known B", parent_message_id: 71, trace: { turn_id: "B", last_seq: 2 } },
    { id: 91, role: "assistant", content: "Sibling", parent_message_id: 41, trace: { turn_id: "sibling" } }];
  vi.mocked(apiFetch).mockResolvedValueOnce(recoveryHistory(rows));
  await act(async () => { await chat.loadSession("native-session"); });
  const b = await open();
  act(() => {
    b.event("session", 1, {}, "B");
    b.event("content", 2, {}, "B", "Known B");
    b.event("content", 3, {}, "B", " continued");
    b.event("done", 4, { user_message_id: 71, assistant_message_id: 72 }, "B");
  });
  expect(chat.state.messages.map(row => [row.id, row.content])).toEqual([
    [41, "My draft"], [42, "Native reply."], [71, "Real B question"],
    [72, "Known B continued"], [91, "Sibling"],
  ]);
  expect(screen.getByText("Known B continued")).toBeVisible();
});

it.each([true, false])("fix4 keeps a legacy recovered answer through lagging history (still running=%s)", async running => {
  mount(); const earlier = persistedPair("A");
  vi.mocked(apiFetch).mockResolvedValueOnce(recoveryHistory(earlier));
  await act(async () => { await chat.loadSession("native-session"); });
  const b = await open();
  vi.mocked(apiFetch).mockResolvedValueOnce(recoveryHistory(earlier, running));
  await act(async () => {
    b.event("session", 1, {}, "B"); b.event("content", 2, {}, "B", "Legacy B");
    b.event("done", 3, { status: "completed" }, "B");
  });
  const local = chat.state.messages.find(row => row.content === "Legacy B");
  expect(local?.id).toBeLessThan(0);
  expect(local?.parentMessageId).toBeUndefined();
  expect(chat.state.messages.map(row => row.content)).toEqual(["My draft", "Native reply.", "Legacy B"]);
  expect(screen.getByText("Legacy B")).toBeVisible();
  expect(chat.state.isStreaming).toBe(false);
  expect(Socket.instances).toHaveLength(1);
  vi.mocked(apiFetch).mockResolvedValueOnce(recoveryHistory([...earlier,
    { id: 71, role: "user", content: "Real B question", parent_message_id: 42 },
    { id: 72, role: "assistant", content: "Persisted B", parent_message_id: 71, trace: { turn_id: "B" } }], false));
  await act(async () => { await chat.loadSession("native-session", { revalidate: true }); });
  expect(chat.state.messages.map(row => row.id)).toEqual([41, 42, 71, 72]);
  expect(screen.getByText("Persisted B")).toBeVisible();
});

it("fix4 streams into the empty native assistant named by the active turn summary", async () => {
  mount();
  vi.mocked(apiFetch).mockResolvedValueOnce(recoveryHistory([...persistedPair("A"),
    { id: 71, role: "user", content: "Real B question", parent_message_id: 42 },
    { id: 72, role: "assistant", content: "", parent_message_id: 71 }], true, 72));
  await act(async () => { await chat.loadSession("native-session"); });
  const b = await open();
  act(() => { b.event("session", 1, {}, "B"); b.event("content", 2, {}, "B", "B reply"); });
  expect(chat.state.messages.map(row => row.id)).toEqual([41, 42, 71, 72]);
  expect(chat.state.messages.at(-1)).toMatchObject({ role: "assistant", content: "B reply", parentMessageId: 71 });
  act(() => b.event("done", 3, { user_message_id: 71, assistant_message_id: 72 }, "B"));
  expect(chat.state.messages.map(row => row.id)).toEqual([41, 42, 71, 72]);
});

it("fix4 uses the DONE assistant ID when history has no turn tag and replay has no text", async () => {
  mount();
  vi.mocked(apiFetch).mockResolvedValueOnce(recoveryHistory([...persistedPair("A"),
    { id: 71, role: "user", content: "Real B question", parent_message_id: 42 },
    { id: 72, role: "assistant", content: "Already saved B", parent_message_id: 71 }]));
  await act(async () => { await chat.loadSession("native-session"); });
  const b = await open();
  act(() => {
    b.event("session", 1, {}, "B");
    b.event("done", 2, { user_message_id: 71, assistant_message_id: 72 }, "B");
  });
  expect(chat.state.messages.map(row => row.id)).toEqual([41, 42, 71, 72]);
  expect(chat.state.messages.at(-1)).toMatchObject({ content: "Already saved B", parentMessageId: 71, trace: { turn_id: "B" } });
  expect(screen.getByText("Already saved B")).toBeVisible();
});

it("fix4 keeps the physical replay owner through a foreground read without an active summary", async () => {
  mount();
  const rows = [...persistedPair("A"),
    { id: 71, role: "user", content: "B question", parent_message_id: 42 },
    { id: 72, role: "assistant", content: "B", parent_message_id: 71, trace: { turn_id: "B", last_seq: 2 } },
    { id: 91, role: "assistant", content: "Sibling", parent_message_id: 41, trace: { turn_id: "other" } }];
  vi.mocked(apiFetch).mockResolvedValueOnce(recoveryHistory(rows));
  await act(async () => { await chat.loadSession("native-session"); });
  const b = await open();
  act(() => b.event("session", 1, {}, "B"));
  vi.mocked(apiFetch).mockResolvedValueOnce(recoveryHistory(rows, false));
  await act(async () => { await chat.loadSession("native-session"); });
  act(() => {
    b.event("content", 2, {}, "B", "B"); b.event("content", 3, {}, "B", " reply");
    b.event("done", 4, { user_message_id: 71, assistant_message_id: 72 }, "B");
  });
  expect(chat.state.messages.find(row => row.id === 72)?.content).toBe("B reply");
  expect(chat.state.messages.find(row => row.id === 91)?.content).toBe("Sibling");
  expect(Socket.instances).toHaveLength(1);
});

it.each(["behind", "current", "ahead", "no cursor", "missing row", "new native IDs"] as const)(
  "fix5 keeps B's represented prefix across an in-flight foreground read (%s)", async cut => {
    mount();
    const [userA, answerA] = persistedPair("A");
    const earlier = [userA, { ...answerA, trace: { turn_id: "native-turn", last_seq: 90 } }];
    const userB = { id: 71, role: "user", content: "B question", parent_message_id: 42 };
    const assistant = (content: string, lastSeq?: number, events: object[] = []) => ({
      id: 72, role: "assistant", content, parent_message_id: 71, trace: { turn_id: "B", last_seq: lastSeq }, events,
    });
    const sibling = { id: 91, role: "assistant", content: "Sibling", parent_message_id: 41, trace: { turn_id: "sibling" } };
    const initial = cut === "new native IDs" ? [...earlier, sibling] :
      [...earlier, userB, assistant("B", 2), sibling];
    vi.mocked(apiFetch).mockResolvedValueOnce(recoveryHistory(initial));
    await act(async () => { await chat.loadSession("native-session"); });
    const unchangedRows = chat.state.messages.filter(row => [41, 42, 91].includes(row.id!));
    const b = await open();
    act(() => { b.event("session", 1, {}, "B"); b.event("content", 2, {}, "B", "B"); });
    const gate = deferred<Response>();
    vi.mocked(apiFetch).mockImplementationOnce(() => gate.promise);
    const reading = chat.loadSession("native-session");
    act(() => b.event("content", 3, {}, "B", " first"));
    const live = chat.state.messages.find(row => row.trace?.turn_id === "B");
    expect(live?.content).toBe("B first");
    if (cut === "new native IDs") expect(live?.id).toBeLessThan(0);
    const saved = cut === "ahead" ? assistant("B first second", 4) :
      cut === "current" ? assistant("B first", 3) :
      cut === "no cursor" ? assistant("Unsequenced saved text", undefined, [
        { type: "content", seq: 4, turn_id: "B", content: " second", timestamp: 4 },
      ]) : assistant("B", 2);
    const fetched = cut === "missing row" ? [...earlier, userB, sibling] : [...earlier, userB, saved, sibling];
    await act(async () => { gate.resolve(recoveryHistory(fetched)); await reading; });
    expect.soft(chat.state.messages.find(row => row.id === 72)).toMatchObject({
      content: cut === "ahead" ? "B first second" : "B first", parentMessageId: 71,
    });
    // The watchdog sends the reducer's represented cut on the actual B socket.
    await act(async () => { await vi.advanceTimersByTimeAsync(190_000); });
    expect.soft(b.sent.filter(frame => frame.type === "resume_from").at(-1)).toMatchObject({
      turn_id: "B", seq: cut === "ahead" ? 4 : 3,
    });
    act(() => {
      b.event("content", 3, {}, "B", " first");
      b.event("content", 4, {}, "B", " second");
      b.event("done", 5, { user_message_id: 71, assistant_message_id: 72 }, "B");
    });
    const replies = chat.state.messages.filter(row => row.trace?.turn_id === "B");
    expect(replies).toHaveLength(1);
    expect.soft(replies[0]).toMatchObject({
      id: 72, parentMessageId: 71, rawContent: "B first second", content: "B first second", trace: { last_seq: 5 },
    });
    expect.soft(replies[0].events?.map(event => [event.seq, event.type, event.content])).toEqual([
      [2, "content", "B"], [3, "content", " first"], [4, "content", " second"], [5, "done", ""],
    ]);
    expect(replies[0].suppressAutoplay).toBeUndefined();
    expect(chat.state.messages.filter(row => [41, 42, 91].includes(row.id!))).toEqual(unchangedRows);
    expect(chat.state.messages.filter(row => row.role === "user").map(row => row.id)).toEqual([41, 71]);
    expect(chat.state.isStreaming).toBe(false);
    expect(Socket.instances).toEqual([b]);
  },
);

it("fix5 fills the full replay around an ahead trace preview in sequence order", async () => {
  mount();
  const rows = [...persistedPair("A"), { id: 71, role: "user", content: "B question", parent_message_id: 42 }];
  const reply = { id: 72, role: "assistant", parent_message_id: 71, content: "B", trace: { turn_id: "B", last_seq: 2 } };
  vi.mocked(apiFetch).mockResolvedValueOnce(recoveryHistory([...rows, reply]));
  await act(async () => { await chat.loadSession("native-session"); });
  const b = await open();
  act(() => { b.event("session", 1, {}, "B"); b.event("content", 2, {}, "B", "B"); });
  const gate = deferred<Response>();
  vi.mocked(apiFetch).mockImplementationOnce(() => gate.promise);
  const reading = chat.loadSession("native-session");
  act(() => b.event("thinking", 3, {}, "B", "Accepted reasoning"));
  await act(async () => {
    gate.resolve(recoveryHistory([...rows, { ...reply, content: "B second", trace: { turn_id: "B", last_seq: 5 },
      events: [{ type: "progress", seq: 5, turn_id: "B", content: "Progress", timestamp: 5 }] }]));
    await reading;
  });
  act(() => {
    b.event("content", 4, {}, "B", " second"); b.event("progress", 5, {}, "B", "Progress");
    b.event("content", 6, {}, "B", " last"); b.event("done", 7, { user_message_id: 71, assistant_message_id: 72 }, "B");
  });
  const result = chat.state.messages.find(row => row.id === 72);
  expect(result?.content).toBe("B second last");
  expect(result?.events?.map(event => [event.seq, event.content])).toEqual([
    [2, "B"], [3, "Accepted reasoning"], [4, " second"], [5, "Progress"], [6, " last"], [7, ""],
  ]);
});

it.each([
  { lastSeq: undefined, hasText: true }, { lastSeq: 0, hasText: true }, { lastSeq: undefined, hasText: false },
])("fix5 keeps legacy B text until replay supplies answer text (cursor=$lastSeq, text=$hasText)", async ({ lastSeq, hasText }) => {
  mount();
  const rows = [...persistedPair("A"), { id: 71, role: "user", content: "B question", parent_message_id: 42 },
    { id: 72, role: "assistant", content: "Saved B", parent_message_id: 71, trace: { turn_id: "B", last_seq: lastSeq } }];
  vi.mocked(apiFetch).mockResolvedValueOnce(recoveryHistory(rows));
  await act(async () => { await chat.loadSession("native-session"); });
  const b = await open();
  act(() => { b.event("session", 1, {}, "B"); b.event("thinking", 2, {}, "B", "Thinking"); });
  expect(chat.state.messages.find(row => row.id === 72)?.content).toBe("Saved B");
  act(() => {
    if (hasText) b.event("content", 3, {}, "B", "Saved B");
    b.event("done", hasText ? 4 : 3, { user_message_id: 71, assistant_message_id: 72 }, "B");
  });
  expect(chat.state.messages.find(row => row.id === 72)?.content).toBe("Saved B");
});

it("fix5 retains the readable native answer and accepted trace on a textless replay before its user row arrives", async () => {
  mount();
  const earlier = persistedPair("A");
  vi.mocked(apiFetch).mockResolvedValueOnce(recoveryHistory(earlier));
  await act(async () => { await chat.loadSession("native-session"); });
  const b = await open();
  act(() => { b.event("session", 1, {}, "B"); b.event("thinking", 2, {}, "B", "Reasoning"); });
  const gate = deferred<Response>();
  vi.mocked(apiFetch).mockImplementationOnce(() => gate.promise);
  const reading = chat.loadSession("native-session");
  act(() => b.event("progress", 3, {}, "B", "Progress"));
  await act(async () => {
    gate.resolve(recoveryHistory([...earlier, {
      id: 72, role: "assistant", parent_message_id: 71, content: "Saved answer", trace: { turn_id: "B" },
    }]));
    await reading;
  });
  expect.soft(chat.state.messages.at(-1)).toMatchObject({ id: 72, parentMessageId: 71, content: "Saved answer" });
  await act(async () => { await vi.advanceTimersByTimeAsync(1_000); });
  expect.soft(screen.queryByText("Saved answer")).toBeVisible();
  act(() => b.event("done", 4, { user_message_id: 71, assistant_message_id: 72 }, "B"));
  const answer = chat.state.messages.at(-1);
  expect.soft(answer?.content).toBe("Saved answer");
  expect.soft(screen.queryByText("Saved answer")).toBeVisible();
  expect(answer?.events?.map(event => event.seq)).toEqual([2, 3, 4]);
  expect(chat.state.messages.map(row => row.id)).toEqual([41, 42, 72]);
});

it.each(["committed", "aborted", "rewritten", "partial", "edited", "failed-restore"] as const)(
  "fix3 relates a staged editor put across foreign BIND only to its observed commit (%s)", async outcome => {
    const db = new DraftDatabase(); db.install();
    const key = "local-admin:builtinGeneral:/chat";
    const file = { filename: "note.txt", mimeType: "text/plain", base64: "dGV4dA==" };
    const omitted = { filename: "missing", mimeType: "application/octet-stream" };
    const original = { text: "Stored", attachments: outcome === "partial" ? [omitted, file] : [file] };
    const storage = await import("@/lib/workspace-drafts");
    await storage.saveWorkspaceDraft(original);
    db.abortAll = outcome === "failed-restore";
    const { editor } = await mountWorkspace();
    db.abortAll = false;
    const typed = outcome === "failed-restore" ? "After failed restore" : "Stored";
    if (outcome === "failed-restore") {
      fireEvent.change(editor, { target: { value: typed } });
      await act(async () => { await saveOnSwitch(); });
    }
    expect(editor).toHaveValue(typed);
    const sent = start(); const socket = await open(); await sent;
    const gate = deferred<void>(); db.commitGate = gate.promise;
    const prior = db.starts;
    const saved = saveOnSwitch().then(() => "saved", () => "retired");
    await act(async () => { await Promise.resolve(); });
    expect(db.starts).toBeGreaterThan(prior);
    // The first transaction owns the store. Queue the competing writer
    // before the promoted lifetime reads; its identical text has a new ID.
    const external = outcome === "rewritten" ? storage.saveWorkspaceDraft(original) : Promise.resolve();
    await act(async () => { await Promise.resolve(); socket.event("session", 1); });
    if (outcome === "aborted") db.abortNext = true;
    if (outcome === "edited") fireEvent.change(editor, { target: { value: "Newest" } });
    await act(async () => { gate.resolve(); await saved; await external; });
    expect(editor).toHaveValue(outcome === "edited" ? "Newest" : typed);
    await act(async () => { await saveOnSwitch(); });
    expect(await storage.readWorkspaceDraft()).toEqual({
      text: outcome === "edited" ? "Newest" : outcome === "rewritten" || outcome === "failed-restore" ?
        "Stored\n" + typed : typed,
      attachments: outcome === "rewritten" ? [file, file] : original.attachments,
    });
  },
);



it("fix3 a staged put from a subsequently consumed editor cannot represent the next draft", async () => {
  const db = new DraftDatabase(); db.install();
  const key = "local-admin:builtinGeneral:/chat";
  db.records.set(key, { text: "Stored", attachments: [] });
  const { editor } = await mountWorkspace();
  const gate = deferred<void>(); db.commitGate = gate.promise;
  const writing = saveOnSwitch().then(() => "saved", () => "retired");
  await act(async () => { await Promise.resolve(); });
  await act(async () => { fireEvent.keyDown(editor, { key: "Enter" }); });
  expect(editor).toHaveValue("");
  await act(async () => { await vi.advanceTimersByTimeAsync(12_500); });
  act(() => { chat.discardFailedSubmission(chat.state.messages[0].id!); });
  const sent = start(); const other = await open(); await sent; bind(other);
  await act(async () => { gate.resolve(); await writing; });
  fireEvent.change(editor, { target: { value: "New draft" } });
  await act(async () => { await saveOnSwitch(); });
  expect(db.records.get(key)?.text).toBe("Stored\nNew draft");
});
