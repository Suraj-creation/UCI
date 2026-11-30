import { webcrypto } from "node:crypto";
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { useLayoutEffect } from "react";
import { ChatStateAdapterProvider, useChatStateAdapter, type ChatState } from "@/features/chat/ChatStateAdapter";
import ChatWorkspace from "@/features/chat/components/ChatWorkspace";
import { initI18n } from "@/i18n/init";
import { lessonUnitsMetadata } from "@/lib/lesson-units";

const caps = vi.hoisted(() => ({ explorations: true, reader: true, generation: true, grounded_exploration_anchors: true,
  explainer: true, quiet: true, atomic_retirement: true, guarded_admission: true, checkpoint_cas: true,
  explanation_narration: true, strict_narration: true }));
const principal = vi.hoisted(() => ({ principal: "single-user", resolution: "confirmed" as const }));
const content = "The first complete concept is displayed.";
// Opaque here: the figures flag is off, so only the live reconcile is checked.
const FIGURES = [{ v: "fig1", unit_id: "writer-sent" }];
const commands: Array<Record<string, unknown>> = [];
const sockets: Socket[] = [];
let terminalStatus: string | undefined = "completed";
let live!: ChatState;
initI18n("en");
vi.mock("next/navigation", () => ({
  usePathname: () => window.location.pathname,
  useSearchParams: () => new URLSearchParams(window.location.search),
  useRouter: () => ({ replace: () => { throw new Error("Quiet owner must not navigate"); } }),
}));
vi.mock("next/dynamic", async original => {
  const { default: dynamic } = await original<typeof import("next/dynamic")>();
  // This integration requires the real deferred transcript and its renderer
  // receipts. The workspace pickers and other optional surfaces stay outside it.
  return { default: (loader: Parameters<typeof dynamic>[0], options: Parameters<typeof dynamic>[1]) =>
    String(loader).includes("ChatMessageList") ? dynamic(loader, options) : () => null };
});
vi.mock("@/lib/recovery-principal", () => ({
  recoveryPrincipal: () => principal.principal,
  recoveryPrincipalSnapshot: () => principal,
  recoveryAccountRevision: () => 0,
  RECOVERY_PRINCIPAL_CHANGED: "fixture:principal",
}));
vi.mock("@/features/capabilities/useCapabilityCatalog", () => ({ useCapabilityCatalog: () => ({
  capabilities: [{ value: "", label: "Chat", allowedTools: [], defaultTools: [] }],
  visibleCapabilities: [{ value: "", label: "Chat", allowedTools: [] }], isLoading: false,
}) }));
vi.mock("@/context/AppShellContext", () => ({ useAppShell: () => ({ setActiveSessionId: () => {}, language: "en" }) }));
vi.mock("@/hooks/useChatWorkspaces", () => ({ useChatWorkspaces: () => ({ workspaces: [], error: "" }) }));
vi.mock("@/hooks/useWorkspaceBinding", () => ({ useWorkspaceBinding: () => ({ selectWorkspace: () => {}, error: "", pending: false }) }));
vi.mock("@/hooks/useComposerResources", () => ({ useComposerResources: () => ({ skills: [], mcp: [] }) }));
vi.mock("@/hooks/useLLMOptions", () => ({ useLLMOptions: () => ({ options: [], activeDefault: null, loading: false, error: "", refresh: () => {} }) }));
vi.mock("@/hooks/useContextBudget", () => ({ useContextBudget: () => null }));
vi.mock("@/lib/courses-api", () => ({ listCourses: async () => [] }));
vi.mock("@/lib/session-api", async original => ({ ...await original<typeof import("@/lib/session-api")>(),
  getLessonCapabilities: async () => caps, fetchSessionAskHint: async () => "", updateSessionOrganization: async () => ({}),
}));
vi.mock("@/features/knowledge/api/catalog", () => ({ listKnowledgeBases: async () => [] }));
vi.mock("@/lib/subagents-api", () => ({ getSubagentSettings: async () => ({ consult_budget: 3 }), listSubagentConnections: async () => [] }));
vi.mock("@/lib/tools-settings", () => ({ getEnabledOptionalTools: async () => [], invalidateEnabledOptionalToolsCache: () => {} }));
vi.mock("@/components/common/MarkdownRenderer", () => ({ default: ({ content }: { content: string }) => <p>{content}</p> }));
vi.mock("@/components/chat/home/ChatComposer", () => ({ default: ({ onSendQuietLesson }: {
  onSendQuietLesson?: (content: string) => Promise<unknown>;
}) => <button disabled={!onSendQuietLesson} onClick={() => { void onSendQuietLesson?.("Teach this concept"); }}>Start Quiet</button> }));
vi.mock("@/components/chat/home/StarterSuggestions", () => ({ default: () => null }));
vi.mock("@/components/chat/home/TurnNavigator", () => ({ TurnNavigator: () => null }));
vi.mock("@/components/chat/preview/FilePreviewDrawer", () => ({ default: () => null }));
vi.mock("@/components/chat/home/LazySessionViewerPanel", () => ({ default: () => null }));

class Socket {
  readyState = 0;
  listeners: Record<string, Array<(event: { data: string }) => void>> = {};
  constructor() { sockets.push(this); queueMicrotask(() => { this.readyState = 1; this.emit("open", ""); }); }
  addEventListener(type: string, listener: (event: { data: string }) => void) { (this.listeners[type] ??= []).push(listener); }
  emit(type: string, data: string) { this.listeners[type]?.forEach(listener => listener({ data })); }
  close() { this.readyState = 3; }
  send(raw: string) {
    const command = JSON.parse(raw);
    if (command.type !== "start_turn") return;
    commands.push(command);
    if (command.capability === "explanation_narration") return;
    const frame = (type: string, seq: number, text: string, metadata: Record<string, unknown>) => this.emit("message", JSON.stringify({
      protocol_version: "2.0", type, turn_id: "root-turn", session_id: "root-session", seq, timestamp: seq,
      source: "chat", stage: "responding", content: text, metadata,
    }));
    queueMicrotask(() => {
      frame("session", 1, "", { client_submission_id: command.client_submission_id });
      frame("content", 2, content, {});
      frame("result", 3, "", { response: content, completed: !["failed", "cancelled"].includes(terminalStatus ?? "") });
      frame("done", 4, "", { status: terminalStatus, user_message_id: 1, assistant_message_id: 2,
        lesson_units: lessonUnitsMetadata(content), lesson_figures: FIGURES, lesson: { stretch: true, next: "The next concept" } });
    });
  }
}
function Observe() {
  const { state } = useChatStateAdapter();
  useLayoutEffect(() => { live = state; }, [state]);
  return null;
}
afterEach(() => { vi.unstubAllGlobals(); commands.length = 0; sockets.length = 0; });

it.each(["completed", "failed", "cancelled", undefined, "", "unknown"] as const)("admits displayed live teaching only for an authoritative %s root", async status => {
  terminalStatus = status;
  window.history.replaceState(null, "", "/chat");
  vi.stubGlobal("crypto", webcrypto);
  vi.stubGlobal("WebSocket", Socket);
  let revision = 0;
  const checkpoints: unknown[] = [];
  vi.stubGlobal("fetch", vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const path = String(input);
    if (path.includes("learning-experience")) {
      const body = JSON.parse(init?.body as string); checkpoints.push(body);
      return new Response(JSON.stringify({ ...body.checkpoint, revision: ++revision }));
    }
    if (path.includes("/api/sessions/capabilities")) return new Response(JSON.stringify(caps));
    if (path.includes("/api/settings")) return new Response(JSON.stringify({ ui: { voice_autoplay: false } }));
    throw new Error(`Unexpected fixture request ${path}`);
  }));
  const view = render(<ChatStateAdapterProvider><Observe /><ChatWorkspace /></ChatStateAdapterProvider>);
  await waitFor(() => expect(screen.getByRole("button", { name: "Start Quiet" })).toBeEnabled());
  await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Start Quiet" })); });
  await waitFor(() => expect(live.messages.at(-1)?.id).toBe(2));
  expect(live.messages[0].requestSnapshot).toMatchObject({ learningMode: "quiet", explanationIntent: { intent_id: expect.any(String) } });
  if (status && ["completed", "failed", "cancelled"].includes(status)) {
    expect(live.messages[1]).toMatchObject({ turnId: "root-turn", turnStatus: status });
  } else {
    expect(live.messages[1].turnStatus).toBeUndefined();
  }
  await waitFor(() => expect(document.querySelector('[data-chat-message-id="2"] [data-lesson-units="settled"]')).not.toBeNull());
  // The figure writer's list rides on DONE next to the units (RECONCILE_TURN).
  expect(live.messages[1].lessonFigures).toEqual(FIGURES);
  if (status === "completed") {
    await waitFor(() => expect(commands.filter(command => command.capability === "explanation_narration")).toHaveLength(1));
    expect(commands.at(-1)).toMatchObject({ session_id: "root-session", explanation_request: {
      source_message_id: 2, question_message_id: 1, unit_id: lessonUnitsMetadata(content).units[0].id,
    } });
    expect(checkpoints.length).toBeGreaterThan(0);
    await act(async () => { sockets[0].emit("message", JSON.stringify({ protocol_version: "2.0", type: "done",
      turn_id: "obsolete-turn", session_id: "root-session", seq: 1, timestamp: 5,
      source: "chat", stage: "", content: "", metadata: { status: "failed" } })); });
    expect(live.messages[1]).toMatchObject({ turnId: "root-turn", turnStatus: "completed" });
    expect(commands.filter(command => command.capability === "explanation_narration")).toHaveLength(1);
  } else {
    await act(async () => {});
    expect(commands.filter(command => command.capability === "explanation_narration")).toHaveLength(0);
    expect(checkpoints).toHaveLength(0);
  }
  view.unmount();
});
