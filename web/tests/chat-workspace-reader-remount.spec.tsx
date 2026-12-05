import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { forwardRef, useImperativeHandle } from "react";
import { afterEach, expect, it, vi } from "vitest";
import { ChatStateAdapterProvider, useChatStateAdapter } from "@/features/chat/ChatStateAdapter";
import type { StreamEvent } from "@/features/chat/model/protocol";
import ChatWorkspace from "@/features/chat/components/ChatWorkspace";
import { initI18n } from "@/i18n/init";
import { READER_ACTION_EVENT } from "@/lib/reading-reader-action";

// The first reply's /chat -> /chat/<id> hop remounts ChatWorkspace. A live
// goto that lands while the remounted page is still reading its capabilities
// must still reach the panel (living document, criterion 0).

const fixture = vi.hoisted(() => ({
  caps: { living_document: true } as Record<string, unknown>,
  pending: false,
  resolveCaps: undefined as (() => void) | undefined,
  emit: undefined as ((event: StreamEvent) => void) | undefined,
  actions: [] as unknown[],
}));
initI18n("en");
vi.mock("next/navigation", () => ({
  usePathname: () => window.location.pathname,
  useSearchParams: () => new URLSearchParams(window.location.search),
  useRouter: () => ({ replace: () => {}, push: () => {} }),
}));
vi.mock("next/dynamic", () => ({ default: () => () => null }));
vi.mock("@/features/chat/transport/UnifiedTurnClient", () => ({
  UnifiedTurnClient: class {
    constructor(emit: (event: StreamEvent) => void) { fixture.emit = emit; }
    get connected() { return true; }
    connect() {}
    disconnect() {}
    send() {}
    async sendAwaitingAck() { return true; }
    setResumeState() {}
  },
}));
vi.mock("@/lib/recovery-principal", async (original) => ({
  ...await original<typeof import("@/lib/recovery-principal")>(),
  recoveryPrincipal: () => "single-user",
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
  // Pending models the remounted page waiting on its capabilities request.
  getLessonCapabilities: () => {
    const caps = { reader: false, generation: false, explorations: false, grounded_exploration_anchors: false,
      selection_actions: [], ...fixture.caps };
    return fixture.pending ? new Promise(resolve => { fixture.resolveCaps = () => resolve(caps); }) : Promise.resolve(caps);
  },
  fetchSessionAskHint: async () => "", updateSessionOrganization: async () => ({}),
}));
vi.mock("@/features/knowledge/api/catalog", () => ({ listKnowledgeBases: async () => [] }));
vi.mock("@/lib/subagents-api", () => ({ getSubagentSettings: async () => ({ consult_budget: 3 }), listSubagentConnections: async () => [] }));
vi.mock("@/lib/tools-settings", () => ({ getEnabledOptionalTools: async () => [], invalidateEnabledOptionalToolsCache: () => {} }));
vi.mock("@/components/chat/home/ChatComposer", () => ({ default: () => null }));
vi.mock("@/components/chat/home/StarterSuggestions", () => ({ default: () => null }));
vi.mock("@/components/chat/home/TurnNavigator", () => ({ TurnNavigator: () => null }));
vi.mock("@/components/chat/preview/FilePreviewDrawer", () => ({ default: () => null }));
vi.mock("@/components/chat/home/LazySessionViewerPanel", () => ({
  default: forwardRef(function Panel(_props, ref) {
    useImperativeHandle(ref, () => ({ documentAction: (payload: unknown) => fixture.actions.push(payload) }));
    return null;
  }),
}));

afterEach(() => {
  vi.unstubAllGlobals();
  fixture.pending = false;
  fixture.resolveCaps = undefined;
  fixture.emit = undefined;
  fixture.caps = { living_document: true };
  fixture.actions = [];
});

function stubFetch() {
  vi.stubGlobal("fetch", vi.fn(async () => new Response("{}", { status: 404 })));
}

const goto = { reader_action: "goto", material_id: "m1", locator: 2, presentation: "focused" };
const dispatchGoto = () =>
  act(() => {
    window.dispatchEvent(new CustomEvent(READER_ACTION_EVENT, { detail: goto }));
  });
const settle = () => act(async () => {
  await new Promise((resolve) => setTimeout(resolve, 0));
});
const mount = async () => {
  const view = render(<ChatStateAdapterProvider><ChatWorkspace /></ChatStateAdapterProvider>);
  await settle();
  return view;
};

function Send() {
  const { sendMessage } = useChatStateAdapter();
  return <button onClick={() => sendMessage("Show me the definition")}>Send test turn</button>;
}

it("delivers a cold first turn target once after reading capabilities resolve", async () => {
  window.history.replaceState(null, "", "/chat");
  stubFetch();
  fixture.pending = true;
  const turn = { session_id: "chat-1", turn_id: "read-turn", timestamp: Date.now() / 1000,
    content: "", source: "immersive_reading", stage: "responding" };
  const visit = (route: string) => (
    <ChatStateAdapterProvider readerRoute={route}><Send /><ChatWorkspace /></ChatStateAdapterProvider>
  );
  const view = render(visit("/chat"));
  fireEvent.click(screen.getByRole("button", { name: "Send test turn" }));
  await waitFor(() => expect(fixture.emit).toBeDefined());
  await act(async () => fixture.emit?.({ ...turn, type: "session", seq: 1, metadata: {} }));
  await act(async () => fixture.emit?.({ ...turn, type: "tool_result", seq: 2,
    metadata: { tool: "reader_goto", tool_metadata: goto } }));
  expect(fixture.actions).toEqual([]);
  view.rerender(visit("/chat/chat-1"));
  await act(async () => fixture.resolveCaps?.());
  await waitFor(() => expect(fixture.actions).toEqual([expect.objectContaining(goto)]));
  await settle();
  expect(fixture.actions).toHaveLength(1);
});

it("keeps forwarding live reader actions while a remounted page re-reads its capabilities", async () => {
  window.history.replaceState(null, "", "/chat");
  stubFetch();
  const first = await mount();
  // The first page has read its flag: a goto reaches the panel.
  await waitFor(async () => {
    fixture.actions = [];
    await dispatchGoto();
    expect(fixture.actions).toEqual([goto]);
  });
  first.unmount();

  // The hop: a new page instance whose capabilities have not answered yet.
  fixture.pending = true;
  fixture.actions = [];
  const second = await mount();
  await dispatchGoto();
  expect(fixture.actions).toEqual([goto]);
  second.unmount();
});

it("still honours the kill switch once the capabilities say it is off", async () => {
  window.history.replaceState(null, "", "/chat");
  stubFetch();
  fixture.caps = { living_document: false };
  // Mounting settles the (off) flag; then a goto goes nowhere.
  const view = await mount();
  await dispatchGoto();
  expect(fixture.actions).toEqual([]);
  view.unmount();

  // And a remount starts from that last answer (off), not from on.
  fixture.pending = true;
  const again = await mount();
  await dispatchGoto();
  expect(fixture.actions).toEqual([]);
  again.unmount();
});
