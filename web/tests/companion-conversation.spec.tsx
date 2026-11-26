import { Fragment, StrictMode, useLayoutEffect, useReducer, type ComponentProps } from "react";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  ChatStateAdapterProvider,
  useChatStateAdapter,
} from "@/features/chat/ChatStateAdapter";
import ChatWorkspace from "@/features/chat/components/ChatWorkspace";
import { CompanionConversation } from "@/features/companion/CompanionConversation";
import { CompanionHost } from "@/features/companion/CompanionHost";
import { initI18n } from "@/i18n/init";
import { type AuthStatus } from "@/lib/auth";
import { RECOVERY_PRINCIPAL_CHANGED, updateRecoveryPrincipal } from "@/lib/recovery-principal";
import { activeWorkspaceId } from "@/lib/workspace-scope";
import { availability as availabilityFixture } from "./fixtures/responsibilities";

// Integrated fixture: the real adapter, the real chat page (which publishes
// route readiness), the real host and the real conversation child. Only the
// browser (WebSocket, MediaRecorder, Audio, fetch) and the page's own data
// sources are replaced.
const ui = vi.hoisted(() => ({
  router: { push: vi.fn(), replace: vi.fn() },
  shell: { setActiveSessionId: vi.fn(), language: "en" },
  capabilities: [
    { value: "", label: "Chat", description: "", icon: () => null, allowedTools: [], defaultTools: [] },
  ],
  collections: [] as never[],
  refresh: vi.fn(),
  autoplay: false,
  searchKey: "",
  search: null as URLSearchParams | null,
}));
vi.mock("@/hooks/useVoiceAutoplay", () => ({
  useVoiceAutoplay: () => ({ autoplayEnabled: ui.autoplay }),
}));
vi.mock("@/features/chat/controllers/useChatRouteSession", () => ({
  useChatRouteSession: () => {
    const routed = /^\/chat\/([^/]+)/.exec(window.location.pathname);
    return { sessionId: routed ? decodeURIComponent(routed[1]) : null, router: ui.router };
  },
}));
vi.mock("next/navigation", async (original) => ({
  ...(await original<typeof import("next/navigation")>()),
  useRouter: () => ui.router,
  usePathname: () => window.location.pathname,
  useSearchParams: () => {
    if (ui.search === null || ui.searchKey !== window.location.search) {
      ui.searchKey = window.location.search;
      ui.search = new URLSearchParams(window.location.search);
    }
    return ui.search;
  },
}));
vi.mock("next/link", () => ({
  default: ({ prefetch, ...props }: ComponentProps<"a"> & { prefetch?: boolean }) => {
    void prefetch;
    return <a {...props} />;
  },
}));
vi.mock("@/features/capabilities/useCapabilityCatalog", () => ({
  useCapabilityCatalog: () => ({
    capabilities: ui.capabilities,
    visibleCapabilities: ui.capabilities,
    isLoading: false,
  }),
}));
vi.mock("@/context/AppShellContext", () => ({ useAppShell: () => ui.shell }));
vi.mock("@/hooks/useChatWorkspaces", () => ({
  useChatWorkspaces: () => ({ workspaces: ui.collections, error: "" }),
}));
vi.mock("@/hooks/useComposerResources", () => ({
  useComposerResources: () => ({ skills: ui.collections, mcp: ui.collections }),
}));
vi.mock("@/hooks/useContextBudget", () => ({ useContextBudget: () => null }));
vi.mock("@/hooks/useLLMOptions", () => ({
  useLLMOptions: () => ({
    options: ui.collections, activeDefault: null, loading: false, error: "", refresh: ui.refresh,
  }),
}));
vi.mock("@/lib/courses-api", () => ({ listCourses: async () => [] }));
vi.mock("@/features/knowledge/api/catalog", () => ({ listKnowledgeBases: async () => [] }));
vi.mock("@/components/chat/home/StarterSuggestions", () => ({ default: () => null }));
vi.mock("@/lib/partners-api", async (original) => ({
  ...(await original<typeof import("@/lib/partners-api")>()), listPartners: async () => [],
}));
vi.mock("@/lib/partner-groups-api", async (original) => ({
  ...(await original<typeof import("@/lib/partner-groups-api")>()), listPartnerGroups: async () => [],
}));
vi.mock("@/lib/subagents-api", () => ({
  listSubagentConnections: async () => [], getSubagentSettings: async () => ({ consult_budget: 3 }),
}));
vi.mock("@/lib/tools-settings", () => ({
  getEnabledOptionalTools: async () => [], invalidateEnabledOptionalToolsCache: vi.fn(),
}));
vi.mock("@/lib/file-attachments", async (original) => ({
  ...(await original<typeof import("@/lib/file-attachments")>()),
  readFileAsDataUrl: vi.fn(async () => "data:text/plain;base64,dGV4dA=="),
}));
vi.mock("@/lib/notifications", () => ({ notify: vi.fn() }));
const world = vi.hoisted(() => ({ status: null as unknown }));
vi.mock("@/lib/auth", async (original) => ({
  ...(await original<typeof import("@/lib/auth")>()),
  fetchAuthStatus: vi.fn(async () => {
    const { updateRecoveryPrincipal: update } = await import("@/lib/recovery-principal");
    update(world.status as AuthStatus | null);
    return world.status;
  }),
}));
initI18n("en");

/* -------------------------------------------------------------------------- */
/* Browser doubles                                                            */
/* -------------------------------------------------------------------------- */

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

class Recorder {
  static isTypeSupported = () => true;
  static instances: Recorder[] = [];
  state = "inactive";
  mimeType = "audio/webm;codecs=opus";
  ondataavailable: ((event: { data: Blob }) => void) | null = null;
  onstop: (() => void) | null = null;
  onerror: (() => void) | null = null;
  constructor() { Recorder.instances.push(this); }
  start = vi.fn(() => { this.state = "recording"; });
  stop = vi.fn(() => { this.state = "inactive"; this.onstop?.(); });
  chunk(size = 3) { this.ondataavailable?.({ data: new Blob([new Uint8Array(size)]) }); }
}

class Speaker {
  static instances: Speaker[] = [];
  pause = vi.fn(); removeAttribute = vi.fn(); load = vi.fn();
  play = vi.fn(() => Promise.resolve());
  onended: (() => void) | null = null; onerror: (() => void) | null = null;
  constructor() { Speaker.instances.push(this); }
}

class Source {
  static instances: Source[] = [];
  constructor(readonly url: string) { Source.instances.push(this); }
  close() {}
  addEventListener() {}
  removeEventListener() {}
}

// A serialised IndexedDB stand-in for the page's own composer drafts.
class DraftDatabase {
  records = new Map<string, Record<string, unknown>>();
  private tail = Promise.resolve();
  install() {
    vi.stubGlobal("indexedDB", { open: () => {
      const request = { result: { transaction: () => this.transaction(), close() {} }, onsuccess: () => {} };
      void Promise.resolve().then(() => request.onsuccess());
      return request;
    } });
  }
  private transaction() {
    const operations: Array<(rows: Map<string, Record<string, unknown>>) => void> = [];
    const store = {
      get: (key: string) => {
        const read: { result?: unknown; onsuccess?: () => void } = {};
        operations.push((rows) => { read.result = structuredClone(rows.get(key)); read.onsuccess?.(); });
        return read;
      },
      put: (value: Record<string, unknown>, key: string) => operations.push((rows) => { rows.set(key, structuredClone(value)); }),
      delete: (key: string) => operations.push((rows) => { rows.delete(key); }),
    };
    const tx = { objectStore: () => store, oncomplete: () => {}, onabort: () => {}, error: new Error("fixture") };
    this.tail = this.tail.then(() => {
      const rows = new Map(this.records);
      for (const operation of operations) operation(rows);
      this.records = rows;
      tx.oncomplete();
    });
    return tx;
  }
}

/* -------------------------------------------------------------------------- */
/* Network world                                                              */
/* -------------------------------------------------------------------------- */

const STT_VALIDATOR = "a".repeat(64);
const TTS_VALIDATOR = "b".repeat(64);
const MODELS = [
  { profile_id: "profile-1", model_id: "model-1", profile_name: "Profile One", model_name: "Model One", model: "model-one", provider: "local", is_active_default: false },
  { profile_id: "profile-2", model_id: "model-2", profile_name: "Profile Two", model_name: "Model Two", model: "model-two", provider: "local", is_active_default: false },
];
const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });
const audioResponse = () =>
  ({ ok: true, status: 200, blob: async () => new Blob(["audio"], { type: "audio/mpeg" }) }) as Response;
function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((yes) => { resolve = yes; });
  return { promise, resolve };
}

type Call = { method: string; url: URL; init: RequestInit };
const net = {
  calls: [] as Call[],
  options: MODELS as unknown[],
  voice: { stt: STT_VALIDATOR as string | null, tts: TTS_VALIDATOR as string | null },
  companion: {} as Record<string, unknown>,
  grantStatus: 200,
  grantGate: null as Promise<void> | null,
  stt: (async () => json({ text: "transcribed words" })) as (init: RequestInit) => Promise<Response>,
  tts: (async () => audioResponse()) as (init: RequestInit) => Promise<Response>,
  availability: (async () => json({ ...availabilityFixture, workspace_id: "ws_a" })) as () => Promise<Response>,
  session: null as null | (() => Response),
};
const native = (id = "alice", extra: Record<string, unknown> = {}): AuthStatus =>
  ({ enabled: true, authenticated: true, user_id: id, role: "user", ...extra }) as AuthStatus;
const SINGLE_USER = { enabled: false, authenticated: true } as AuthStatus;

function grantBody() {
  const status = world.status as AuthStatus;
  const workspace = activeWorkspaceId();
  return {
    active: null,
    options: net.options,
    companion: {
      principal: status.enabled === false ? "single-user" : "user:" + status.user_id,
      requestedWorkspace: workspace,
      workspace: workspace === "builtinGeneral" ? "" : workspace,
      writable: true,
      chatAllowed: true,
      learningRestricted: !!status.learning_policy,
      stt: net.voice.stt,
      tts: net.voice.tts,
      ...net.companion,
    },
  };
}
async function route(input: RequestInfo | URL, init: RequestInit = {}): Promise<Response> {
  const url = new URL(String(input), window.location.origin);
  net.calls.push({ method: (init.method ?? "GET").toUpperCase(), url, init });
  if (url.pathname === "/api/settings/llm-options") {
    // A held grant read keeps a verify() pending at a precise point.
    if (net.grantGate) await net.grantGate;
    return net.grantStatus === 200 ? json(grantBody()) : json({}, net.grantStatus);
  }
  if (url.pathname === "/api/voice/stt") return net.stt(init);
  if (url.pathname === "/api/voice/tts") return net.tts(init);
  if (url.pathname === "/api/responsibilities/v1/availability") return net.availability();
  if (url.pathname.startsWith("/api/sessions/"))
    return net.session ? net.session() : json({}, 503);
  return json({});
}
const calls = (path: string) => net.calls.filter((call) => call.url.pathname === path);
const sttCalls = () => calls("/api/voice/stt");
const ttsCalls = () => calls("/api/voice/tts");
const availabilityCalls = () => calls("/api/responsibilities/v1/availability");
const grantCalls = () => calls("/api/settings/llm-options");

/* -------------------------------------------------------------------------- */
/* Harness                                                                    */
/* -------------------------------------------------------------------------- */

const CHAT = "/chat?dt_workspace=builtinGeneral";
const harness = { page: true, rerender: () => {} };
let chat: ReturnType<typeof useChatStateAdapter>;
function Observer() {
  const value = useChatStateAdapter();
  useLayoutEffect(() => {
    chat = value;
  }, [value]);
  return null;
}
// The workspace layout: one boundary keyed by workspace, one adapter, one host
// carrying the real conversation, and the routed page (remounted per path like
// the app router remounts /chat and /chat/[sessionId]).
function App() {
  const [, force] = useReducer((n: number) => n + 1, 0);
  useLayoutEffect(() => {
    harness.rerender = force;
  }, []);
  const workspace = new URLSearchParams(window.location.search).get("dt_workspace") ?? "";
  const path = window.location.pathname;
  return (
    <Fragment key={workspace}>
      <ChatStateAdapterProvider>
        <Observer />
        <CompanionHost mode="workspace">
          <CompanionConversation />
        </CompanionHost>
        <main>{harness.page && path.startsWith("/chat") ? <ChatWorkspace key={path} /> : null}</main>
      </ChatStateAdapterProvider>
    </Fragment>
  );
}

async function settle(ms = 0) {
  await act(async () => {
    await vi.advanceTimersByTimeAsync(ms);
    for (let i = 0; i < 4; i++) await vi.advanceTimersByTimeAsync(0);
  });
}
async function mountApp(url = CHAT, page = true, strict = false) {
  window.history.replaceState(null, "", url);
  harness.page = page;
  const view = render(strict ? <StrictMode><App /></StrictMode> : <App />);
  await settle(20);
  return view;
}
/** Hold every grant read so a verify() stays pending; the returned call releases it. */
function holdGrant() {
  const gate = deferred<void>();
  net.grantGate = gate.promise;
  return async () => {
    net.grantGate = null;
    await act(async () => { gate.resolve(); });
    await settle();
  };
}
async function navigate(url: string) {
  await act(async () => {
    window.history.replaceState(null, "", url);
    harness.rerender();
  });
  await settle(20);
}
async function click(element: Element, ms = 0) {
  await act(async () => { fireEvent.click(element); });
  await settle(ms);
}

const launcher = () => screen.queryByRole("button", { name: "Open coworker" });
const dialog = () => screen.getByRole("dialog");
const panel = () => within(dialog());
const editor = () => panel().getByRole("textbox", { name: "Message draft" }) as HTMLTextAreaElement;
const sendButton = () => panel().getByRole("button", { name: "Send" });
const statusText = () => dialog().querySelector('[role="status"][aria-live="polite"]')?.textContent ?? "";
const type = (text: string) => fireEvent.change(editor(), { target: { value: text } });
async function openPanel() {
  // A keyboard user reaches the launcher first; focus is what Escape must restore.
  launcher()!.focus();
  await click(launcher()!, 20);
  return dialog();
}
async function closePanel() {
  await click(panel().getByRole("button", { name: "Close coworker" }), 20);
}
function pickModel(name: string) {
  const select = panel().getByRole("combobox", { name: /Conversation model/ }) as HTMLSelectElement;
  const option = within(select).getByRole("option", { name: new RegExp(name) }) as HTMLOptionElement;
  fireEvent.change(select, { target: { value: option.value } });
}

function allSent() { return Socket.instances.flatMap((socket) => socket.sent); }
const starts = () => allSent().filter((frame) => frame.type === "start_turn");
async function open(socket = Socket.instances.at(-1)!) {
  await act(async () => {
    socket.open();
    await vi.advanceTimersByTimeAsync(500);
  });
  return socket;
}
function bind(socket: Socket) { act(() => socket.event("session", 1)); }
function finish(socket: Socket, content = "Native reply.") {
  act(() => {
    socket.event("content", 2, {}, "native-turn", content);
    socket.event("done", 3, { status: "completed", user_message_id: 41, assistant_message_id: 42 });
  });
}
/** Type, pick a model, click Send once and let the local queue write the start. */
async function sendTyped(text: string, model = "Model Two") {
  type(text);
  pickModel(model);
  await click(sendButton());
  const socket = Socket.instances.at(-1)!;
  await open(socket);
  return socket;
}
/** A complete companion turn: send, matching BIND, DONE with positive ids. */
async function completeTurn(text = "Please summarise my day") {
  const socket = await sendTyped(text);
  bind(socket);
  finish(socket);
  await settle();
  return socket;
}
async function record(transcript?: string) {
  if (transcript !== undefined) net.stt = async () => json({ text: transcript });
  await click(panel().getByRole("button", { name: "Record a message" }));
  act(() => Recorder.instances.at(-1)!.chunk());
  await click(panel().getByRole("button", { name: "Finish and transcribe" }));
}
const play = () => panel().queryByRole("button", { name: "Play aloud" });
const cancelButton = () => panel().queryByRole("button", { name: "Cancel response" });

let stopTrack: ReturnType<typeof vi.fn>;
let mediaDescriptor: PropertyDescriptor | undefined;
let urlDescriptors: Array<[string, PropertyDescriptor | undefined]> = [];
function restore(target: object, key: string, descriptor: PropertyDescriptor | undefined) {
  if (descriptor) Object.defineProperty(target, key, descriptor);
  else Reflect.deleteProperty(target, key);
}
function useMedia(permission?: () => Promise<MediaStream>) {
  stopTrack = vi.fn();
  const stream = { getTracks: () => [{ stop: stopTrack }] } as unknown as MediaStream;
  Object.defineProperty(navigator, "mediaDevices", {
    configurable: true,
    value: { getUserMedia: vi.fn(permission ?? (async () => stream)) },
  });
}

beforeEach(() => {
  vi.useFakeTimers();
  vi.stubGlobal("WebSocket", Socket);
  vi.stubGlobal("MediaRecorder", Recorder);
  vi.stubGlobal("Audio", Speaker);
  vi.stubGlobal("EventSource", Source);
  vi.stubGlobal("fetch", vi.fn(route));
  new DraftDatabase().install();
  mediaDescriptor = Object.getOwnPropertyDescriptor(navigator, "mediaDevices");
  urlDescriptors = ["createObjectURL", "revokeObjectURL"].map((key) => [key, Object.getOwnPropertyDescriptor(URL, key)]);
  Object.defineProperty(URL, "createObjectURL", { configurable: true, value: vi.fn(() => "blob:synthetic") });
  Object.defineProperty(URL, "revokeObjectURL", { configurable: true, value: vi.fn() });
  useMedia();
  Object.assign(net, {
    calls: [], options: MODELS, voice: { stt: STT_VALIDATOR, tts: TTS_VALIDATOR }, companion: {}, grantStatus: 200, grantGate: null,
    stt: async () => json({ text: "transcribed words" }),
    tts: async () => audioResponse(),
    availability: async () => json({ ...availabilityFixture, workspace_id: "ws_a" }),
    session: null,
  });
  ui.autoplay = false;
  ui.search = null;
  harness.page = true;
  world.status = SINGLE_USER;
  updateRecoveryPrincipal(SINGLE_USER);
  window.history.replaceState(null, "", CHAT);
  HTMLElement.prototype.scrollTo = vi.fn();
});
afterEach(() => {
  cleanup();
  window.localStorage.clear();
  window.sessionStorage.clear();
  updateRecoveryPrincipal(null);
  restore(navigator, "mediaDevices", mediaDescriptor);
  for (const [key, descriptor] of urlDescriptors) restore(URL, key, descriptor);
  vi.unstubAllGlobals();
  vi.useRealTimers();
  Socket.instances = [];
  Recorder.instances = [];
  Speaker.instances = [];
  Source.instances = [];
  vi.clearAllMocks();
});

/* -------------------------------------------------------------------------- */
/* 1. Route readiness                                                         */
/* -------------------------------------------------------------------------- */

describe("route readiness", () => {
  it("names the launcher and places the draft before model selection", async () => {
    await mountApp();
    expect(within(launcher()!).getByText("Coworker")).toBeVisible();

    await openPanel();
    const model = panel().getByRole("combobox", { name: "Conversation model" });
    expect(editor().compareDocumentPosition(model) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });

  it("shows the editor only once the real chat page has selected its fresh draft", async () => {
    await mountApp(CHAT, false);
    await openPanel();
    expect(panel().getByRole("link", { name: "Open conversation" })).toBeVisible();
    expect(screen.queryByRole("textbox")).toBeNull();

    harness.page = true;
    await act(async () => { harness.rerender(); });
    await settle();

    expect(editor()).toBeVisible();
    expect(panel().queryByRole("link", { name: "Open conversation" })).toBeNull();
    expect(panel().getByText("New conversation")).toBeVisible();
  });

  it("offers only the Open conversation link when no page publishes readiness", async () => {
    await mountApp(CHAT, false);
    await openPanel();
    expect(panel().getByRole("link", { name: "Open conversation" })).toHaveAttribute(
      "href", "/chat?dt_workspace=builtinGeneral",
    );
    expect(screen.queryByRole("textbox")).toBeNull();
    expect(panel().queryByRole("button", { name: "Send" })).toBeNull();
    expect(Socket.instances).toHaveLength(0);
  });

  it("renders exactly one dialog and marks it with its owning host", async () => {
    await mountApp();
    await openPanel();
    const dialogs = screen.getAllByRole("dialog");
    expect(dialogs).toHaveLength(1);
    expect(dialogs[0].closest("[data-companion-dialog-owner]")).not.toBeNull();
    expect(launcher()).toBeNull();
  });
});

/* -------------------------------------------------------------------------- */
/* 2. Presentation hint                                                       */
/* -------------------------------------------------------------------------- */

describe("presentation hint", () => {
  const HINT = "/chat?companion=open&dt_workspace=builtinGeneral&keep=1";

  it("opens once after readiness without a click and strips only the hint from the URL", async () => {
    await mountApp(HINT, false);
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(ui.router.replace).not.toHaveBeenCalled();

    harness.page = true;
    await act(async () => { harness.rerender(); });
    await settle(20);

    expect(screen.getAllByRole("dialog")).toHaveLength(1);
    expect(editor()).toBeVisible();
    expect(window.location.search).toBe("?dt_workspace=builtinGeneral&keep=1");
    expect(ui.router.replace).not.toHaveBeenCalled();
  });

  it("does not reopen on re-render after the user closes it, even while the URL still carries the hint", async () => {
    await mountApp(HINT);
    expect(screen.getAllByRole("dialog")).toHaveLength(1);
    await closePanel();
    expect(screen.queryByRole("dialog")).toBeNull();

    // Reintroduce the same hint on the current document after it was consumed.
    window.history.replaceState(null, "", HINT);
    await act(async () => { harness.rerender(); });
    await settle(20);
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(launcher()).toBeVisible();

    await navigate("/chat?dt_workspace=builtinGeneral&keep=1");
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(ui.router.replace).not.toHaveBeenCalled();
  });
});

/* -------------------------------------------------------------------------- */
/* 3, 4. Voice and text turn                                                  */
/* -------------------------------------------------------------------------- */

describe("a voice and text turn", () => {
  const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;

  it("sends exactly the edited text with the chosen model on the explicit click, then plays the reply on request", async () => {
    await mountApp();
    await openPanel();
    type("Remind me");
    await record();

    expect(sttCalls()).toHaveLength(1);
    expect((sttCalls()[0].init.headers as Record<string, string>)["X-DeepTutor-Voice-Selection"]).toBe(STT_VALIDATOR);
    expect(editor()).toHaveValue("Remind me transcribed words");
    expect(statusText()).toContain("Draft ready");

    type("Remind me to call Dr. Lee");
    await settle(30_000);
    expect(Socket.instances).toHaveLength(0);
    expect(starts()).toHaveLength(0);

    pickModel("Model Two");
    await act(async () => {
      fireEvent.click(sendButton());
      fireEvent.click(sendButton());
    });
    await settle();
    const socket = await open(Socket.instances.at(-1)!);

    expect(starts()).toHaveLength(1);
    expect(starts()[0]).toMatchObject({
      type: "start_turn",
      content: "Remind me to call Dr. Lee",
      llm_selection: { profile_id: "profile-2", model_id: "model-2" },
    });
    expect(starts()[0].client_submission_id).toMatch(UUID);
    expect(editor()).toHaveValue("");

    bind(socket);
    finish(socket);
    await settle();

    expect(panel().getByText("Native reply.")).toBeVisible();
    expect(chat.state.messages.map((row) => [row.role, row.id, row.content])).toEqual([
      ["user", 41, "Remind me to call Dr. Lee"],
      ["assistant", 42, "Native reply."],
    ]);
    // The ordinary transcript loads its renderer asynchronously on the first send.
    await act(async () => { await vi.dynamicImportSettled(); });
    for (const text of ["Remind me to call Dr. Lee", "Native reply."])
      expect(screen.getAllByText(text).some((node) => !node.closest('[role="dialog"]'))).toBe(true);

    expect(ttsCalls()).toHaveLength(0);
    await click(play()!);
    expect(ttsCalls()).toHaveLength(1);
    expect(JSON.parse(String(ttsCalls()[0].init.body))).toEqual({ text: "Native reply." });
    expect((ttsCalls()[0].init.headers as Record<string, string>)["X-DeepTutor-Voice-Selection"]).toBe(TTS_VALIDATOR);
    expect(Speaker.instances).toHaveLength(1);

    await click(panel().getByRole("button", { name: "Stop audio" }));
    expect(Speaker.instances[0].pause).toHaveBeenCalled();
    expect(play()).not.toBeNull();
    expect(ttsCalls()).toHaveLength(1);
    expect(allSent().filter((frame) => frame.type === "cancel_turn")).toHaveLength(0);
    // Voice and text only ever used the ordinary chat transport and voice routes.
    expect(net.calls.filter((call) => call.url.pathname.startsWith("/api/responsibilities"))).toEqual([]);
    expect(
      net.calls.filter((call) => call.method !== "GET").map((call) => call.url.pathname).sort(),
    ).toEqual(["/api/voice/stt", "/api/voice/tts"]);
  });

  it("separates a transcript from a typed draft with exactly one space, and none when one is already there", async () => {
    await mountApp();
    await openPanel();
    type("First note");
    await record("second");
    expect(editor()).toHaveValue("First note second");

    type("Trailing space ");
    await record("third");
    expect(editor()).toHaveValue("Trailing space third");
    expect(sttCalls()).toHaveLength(2);
  });

  it("never speaks a companion reply on its own, even with the autoplay preference on", async () => {
    ui.autoplay = true;
    await mountApp();
    await openPanel();
    const socket = await completeTurn();
    await act(async () => { await vi.dynamicImportSettled(); });
    await settle(5_000);
    expect(ttsCalls()).toHaveLength(0);
    expect(Speaker.instances).toHaveLength(0);

    await click(play()!);
    expect(ttsCalls()).toHaveLength(1);

    // Control: the preference is live, so an unrelated ordinary reply does autoplay.
    act(() => { chat.sendMessage("Ordinary follow-up"); });
    const other = await open();
    expect(other).not.toBe(socket);
    // The completed socket can receive its title while the new turn owns the conversation.
    expect(socket.readyState).toBe(1);
    act(() => {
      other.event("session", 1, {}, "ordinary");
      other.event("content", 2, {}, "ordinary", "Ordinary reply.");
      other.event("done", 3, { user_message_id: 43, assistant_message_id: 44 }, "ordinary");
    });
    await settle(5_000);
    expect(ttsCalls().length).toBeGreaterThan(1);
    await settle(15_000);
    expect(socket.readyState).toBe(3);
  });
});

/* -------------------------------------------------------------------------- */
/* 5. Model picker                                                            */
/* -------------------------------------------------------------------------- */

describe("model picker", () => {
  it("starts unset even with a single option and keeps Send disabled until a model is chosen", async () => {
    net.options = [MODELS[0]];
    await mountApp();
    await openPanel();
    type("Hello");
    const select = panel().getByRole("combobox", { name: /Conversation model/ }) as HTMLSelectElement;
    expect(select.value).toBe("");
    expect(sendButton()).toBeDisabled();

    pickModel("Model One");
    expect(sendButton()).toBeEnabled();
  });

  it("never writes the panel's choice to the native session", async () => {
    await mountApp();
    const before = chat.state.llmSelection;
    await openPanel();
    pickModel("Model One");
    pickModel("Model Two");
    expect(chat.state.llmSelection).toEqual(before);
  });

  it("reuses a native selection that is allowed and ignores one that is not", async () => {
    await mountApp();
    act(() => chat.setLLMSelection({ profile_id: "profile-2", model_id: "model-2" }));
    await openPanel();
    const select = () => panel().getByRole("combobox", { name: /Conversation model/ }) as HTMLSelectElement;
    expect(select().selectedOptions[0]).toHaveTextContent("Model Two");
    expect(chat.state.llmSelection).toEqual({ profile_id: "profile-2", model_id: "model-2" });
    type("Use the native pair");
    await click(sendButton());
    await open();
    expect(starts()[0].llm_selection).toEqual({ profile_id: "profile-2", model_id: "model-2" });

    cleanup();
    Socket.instances = [];
    await mountApp();
    act(() => chat.setLLMSelection({ profile_id: "retired", model_id: "gone" }));
    await openPanel();
    expect(select().value).toBe("");
  });

  it("refuses to send a model that is no longer in the refreshed grant", async () => {
    await mountApp();
    await openPanel();
    type("Hello");
    pickModel("Model One");
    net.options = [MODELS[1]];

    await click(sendButton());

    expect(Socket.instances).toHaveLength(0);
    expect(starts()).toHaveLength(0);
    expect(editor()).toHaveValue("Hello");
    expect((panel().getByRole("combobox", { name: /Conversation model/ }) as HTMLSelectElement).value).toBe("");
    expect(sendButton()).toBeDisabled();
  });
});

/* -------------------------------------------------------------------------- */
/* 6. Draft lifetime                                                          */
/* -------------------------------------------------------------------------- */

describe("draft lifetime", () => {
  it("keeps a typed draft across minimise and reopen on the same scope", async () => {
    await mountApp();
    await openPanel();
    type("Draft I am still writing");
    await closePanel();
    expect(screen.queryByRole("textbox", { name: "Message draft" })).toBeNull();
    expect(document.body.textContent).not.toContain("Draft I am still writing");

    await openPanel();
    expect(editor()).toHaveValue("Draft I am still writing");
  });

  it("keeps the open panel and its draft when the window regains focus with unchanged access", async () => {
    await mountApp();
    await openPanel();
    type("Draft I am still writing");
    const field = editor();

    await act(async () => { fireEvent.focus(window); });
    await settle(20);

    expect(screen.getByRole("dialog")).toBeVisible();
    expect(editor()).toBe(field);
    expect(editor()).toHaveValue("Draft I am still writing");
    expect(starts()).toHaveLength(0);
  });

  it("ignores Escape while a refocus recheck hides the panel", async () => {
    await mountApp();
    await openPanel();
    type("still mine");
    const release = holdGrant();
    await act(async () => { fireEvent.focus(window); });
    await settle();
    expect(screen.queryByRole("dialog")).toBeNull();
    await act(async () => { fireEvent.keyDown(document.body, { key: "Escape" }); });
    await release();
    expect(dialog()).toBeVisible();
    expect(editor()).toHaveValue("still mine");
  });

  it("does not take focus back from an element the user moved to while the panel was hidden", async () => {
    const other = document.createElement("button");
    other.textContent = "elsewhere";
    document.body.appendChild(other);
    try {
      await mountApp();
      await openPanel();
      await settle(20);
      expect(editor()).toHaveFocus();
      const release = holdGrant();
      await act(async () => { fireEvent.focus(window); });
      await settle();
      act(() => other.focus());
      await release();
      expect(dialog()).toBeVisible();
      expect(other).toHaveFocus();
    } finally {
      other.remove();
    }
  });

  it("keeps the panel hidden and retries when a refocus recheck meets a server fault", async () => {
    await mountApp();
    await openPanel();
    type("survives a hiccup");
    net.grantStatus = 500;
    await act(async () => { fireEvent.focus(window); });
    await settle(20);
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(document.querySelector('[data-companion-dialog-owner] [role="dialog"]')).not.toBeNull();
    net.grantStatus = 200;
    await settle(2_100);
    expect(dialog()).toBeVisible();
    expect(editor()).toHaveValue("survives a hiccup");
    expect(starts()).toHaveLength(0);
  });

  it("retires the panel once the bounded recheck retries are exhausted", async () => {
    await mountApp();
    await openPanel();
    type("gone after retries");
    net.grantStatus = 500;
    await act(async () => { fireEvent.focus(window); });
    await settle(20);
    await settle(2_100);
    expect(document.querySelector('[data-companion-dialog-owner] [role="dialog"]')).not.toBeNull();
    await settle(5_100);
    expect(document.querySelector('[data-companion-dialog-owner] [role="dialog"]')).toBeNull();
    expect(document.body.textContent).not.toContain("gone after retries");
  });

  it("does not stay hidden forever when a refocus recheck never answers", async () => {
    await mountApp();
    await openPanel();
    type("waiting");
    const release = holdGrant();
    await act(async () => { fireEvent.focus(window); });
    await settle(20);
    expect(screen.queryByRole("dialog")).toBeNull();
    // The deadline treats the silent read as a transient fault and retries.
    net.grantGate = null;
    await settle(10_000);
    await settle(2_100);
    expect(dialog()).toBeVisible();
    expect(editor()).toHaveValue("waiting");
    await release();
  });

  it("keeps an active recording through a refocus, as after a microphone permission prompt", async () => {
    await mountApp();
    await openPanel();
    type("kept text");
    await click(panel().getByRole("button", { name: "Record a message" }));
    act(() => Recorder.instances[0].chunk());
    expect(statusText()).toContain("Listening");

    await act(async () => { fireEvent.focus(window); });
    await settle(20);

    expect(screen.getByRole("dialog")).toBeVisible();
    expect(statusText()).toContain("Listening");
    expect(Recorder.instances).toHaveLength(1);
    expect(editor()).toHaveValue("kept text");
  });

  it("releases an active recording on minimise without transcribing it", async () => {
    await mountApp();
    await openPanel();
    type("kept text");
    await click(panel().getByRole("button", { name: "Record a message" }));
    act(() => Recorder.instances[0].chunk());
    expect(statusText()).toContain("Listening");

    await closePanel();
    await settle(5_000);
    expect(stopTrack).toHaveBeenCalledTimes(1);
    expect(Recorder.instances[0].stop).toHaveBeenCalled();
    expect(sttCalls()).toHaveLength(0);

    await openPanel();
    expect(editor()).toHaveValue("kept text");
    expect(statusText()).not.toContain("Listening");
    expect(panel().getByRole("button", { name: "Record a message" })).toBeEnabled();
  });

  it("stops playing audio on minimise and offers a fresh Play on reopen", async () => {
    await mountApp();
    await openPanel();
    await completeTurn();
    await click(play()!);
    expect(panel().getByRole("button", { name: "Stop audio" })).toBeVisible();

    await closePanel();
    expect(Speaker.instances[0].pause).toHaveBeenCalled();
    expect(URL.revokeObjectURL).toHaveBeenCalledTimes(1);

    await openPanel();
    expect(panel().queryByRole("button", { name: "Stop audio" })).toBeNull();
    expect(play()).not.toBeNull();
    expect(ttsCalls()).toHaveLength(1);
  });

  it("drops the draft and every tracked control when the account changes", async () => {
    await mountApp();
    await openPanel();
    await completeTurn();
    type("a follow-up I never sent");
    expect(play()).not.toBeNull();

    world.status = native("bob");
    await act(async () => { updateRecoveryPrincipal(native("bob")); });
    await settle(20);

    expect(document.body.textContent).not.toContain("a follow-up I never sent");
    expect(screen.queryByRole("dialog")).toBeNull();
    // The adapter reset with the account; the page selects its fresh draft again.
    await act(async () => { harness.page = false; harness.rerender(); });
    harness.page = true;
    await act(async () => { harness.rerender(); });
    await settle(20);
    await openPanel();
    expect(editor()).toHaveValue("");
    expect(play()).toBeNull();
    expect(cancelButton()).toBeNull();
    expect(document.body.textContent).not.toContain("Native reply.");
  });

  it("drops the draft and every tracked control when the workspace changes", async () => {
    await mountApp();
    await openPanel();
    await completeTurn();
    type("workspace A draft");

    await navigate("/chat?dt_workspace=ws_b");
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(document.body.textContent).not.toContain("workspace A draft");
    await openPanel();
    expect(editor()).toHaveValue("");
    expect(play()).toBeNull();
    expect(cancelButton()).toBeNull();
    expect(document.body.textContent).not.toContain("Native reply.");
  });

  it("drops the draft and tracked controls when another conversation is selected", async () => {
    await mountApp();
    await openPanel();
    await completeTurn();
    type("draft for the first conversation");
    expect(play()).not.toBeNull();

    act(() => { chat.newSession({ workspaceId: "builtinGeneral" }); });
    await settle(20);
    expect(document.body.textContent).not.toContain("draft for the first conversation");
    expect(play()).toBeNull();
    expect(cancelButton()).toBeNull();

    // The page selects the new draft as its own: the editor starts empty.
    await act(async () => { harness.page = false; harness.rerender(); });
    harness.page = true;
    await act(async () => { harness.rerender(); });
    await settle(20);
    expect(editor()).toHaveValue("");
    expect(play()).toBeNull();
  });
});

/* -------------------------------------------------------------------------- */
/* 7. Authorisation of Play and Cancel                                        */
/* -------------------------------------------------------------------------- */

describe("authorisation of Play and Cancel", () => {
  it("keeps the chat page's capability form per account and drops an unscoped entry", async () => {
    window.localStorage.setItem("dt:chat:capability-config:native-session", '{"quizConfig":{"topic":"old"}}');
    await mountApp("/chat/native-session?dt_workspace=builtinGeneral");
    const { recoveryPrincipal } = await import("@/lib/recovery-principal");
    const scoped = `dt:chat:capability-config:${encodeURIComponent(recoveryPrincipal()!)}:native-session`;
    const names = Array.from({ length: window.localStorage.length }, (_, i) => window.localStorage.key(i) ?? "")
      .filter((name) => name.startsWith("dt:chat:capability-config:"));
    expect(names).toEqual([scoped]);
    expect(window.localStorage.getItem(scoped)).not.toContain("old");
    window.localStorage.clear();
  });

  it("offers neither once the panel has forgotten its binding", async () => {
    await mountApp();
    await openPanel();
    const socket = await sendTyped("Tell me about tomorrow");
    bind(socket);
    // The user dismisses the panel (retiring any handoff), the page moves to the
    // server conversation, and a fresh panel opens without the tracked submission.
    await closePanel();
    finish(socket);
    await navigate("/chat/native-session?dt_workspace=builtinGeneral");
    expect(screen.queryByRole("dialog")).toBeNull();
    await openPanel();

    expect(panel().getByText("Native reply.")).toBeVisible();
    expect(chat.companionBinding).toMatchObject({ phase: "completed", assistantMessageId: 42 });
    expect(play()).toBeNull();
    expect(cancelButton()).toBeNull();
  });

  it("offers no Play for a reply on a branch other than the visible one", async () => {
    await mountApp();
    await openPanel();
    await completeTurn("Which branch?");
    expect(play()).not.toBeNull();

    net.session = () => json({
      id: "native-session", status: "completed", preferences: { selected_branches: { "41": 43 } },
      messages: [
        { id: 41, role: "user", content: "Which branch?" },
        { id: 42, parent_message_id: 41, role: "assistant", content: "Native reply." },
        { id: 43, parent_message_id: 41, role: "assistant", content: "A different branch reply." },
      ],
    });
    await act(async () => { await chat.loadSession("native-session"); });
    await settle(20);

    expect(chat.companionBinding).toMatchObject({ assistantMessageId: 42 });
    expect(panel().getByText("A different branch reply.")).toBeVisible();
    expect(play()).toBeNull();
    expect(cancelButton()).toBeNull();
  });

  it("offers no Cancel for an unbound start and only then for the bound running turn", async () => {
    await mountApp();
    await openPanel();
    const socket = await sendTyped("Long task please");
    expect(starts()).toHaveLength(1);
    expect(cancelButton()).toBeNull();
    expect(play()).toBeNull();

    bind(socket);
    await settle();
    expect(cancelButton()).not.toBeNull();
    expect(play()).toBeNull();

    finish(socket);
    await settle();
    expect(cancelButton()).toBeNull();
    expect(play()).not.toBeNull();
  });

  it("offers neither for an ordinary-origin reply that never involved the panel", async () => {
    await mountApp();
    act(() => { chat.sendMessage("Ordinary question"); });
    const ordinary = await open();
    act(() => {
      ordinary.event("session", 1, {}, "ordinary");
      ordinary.event("content", 2, {}, "ordinary", "Ordinary reply.");
    });
    // The page follows the BIND to the server conversation, as the app router does.
    await navigate("/chat/native-session?dt_workspace=builtinGeneral");
    await openPanel();
    expect(statusText()).toContain("Conversation is responding");
    expect(cancelButton()).toBeNull();
    act(() => ordinary.event("done", 3, { user_message_id: 51, assistant_message_id: 52 }, "ordinary"));
    await settle();
    expect(panel().getByText("Ordinary reply.")).toBeVisible();
    expect(play()).toBeNull();
    expect(cancelButton()).toBeNull();
    expect(chat.companionBinding).toBeNull();
  });

  it("loses Play when an ordinary follow-up takes the conversation after a companion turn", async () => {
    await mountApp();
    await openPanel();
    const socket = await completeTurn();
    await navigate("/chat/native-session?dt_workspace=builtinGeneral");
    expect(play()).not.toBeNull();

    act(() => { chat.sendMessage("Ordinary follow-up"); });
    const other = await open();
    expect(other).not.toBe(socket);
    // The completed socket can receive its title while the new turn owns the conversation.
    expect(socket.readyState).toBe(1);
    await settle();
    expect(play()).toBeNull();
    expect(cancelButton()).toBeNull();
    act(() => {
      other.event("session", 1, {}, "ordinary");
      other.event("content", 2, {}, "ordinary", "Ordinary reply.");
      other.event("done", 3, { user_message_id: 43, assistant_message_id: 44 }, "ordinary");
    });
    await settle();
    expect(panel().getByText("Ordinary reply.")).toBeVisible();
    expect(play()).toBeNull();
    await settle(15_000);
    expect(socket.readyState).toBe(3);
  });

  describe("Cancel response", () => {
    async function runningTurn() {
      await mountApp();
      await openPanel();
      const socket = await sendTyped("Do the long thing");
      bind(socket);
      await settle();
      await click(cancelButton()!);
      const command = socket.sent.find((frame) => frame.type === "cancel_turn")!;
      return { socket, command };
    }
    const ack = (socket: Socket, command: Record<string, unknown>, accepted: boolean) =>
      act(() => socket.receive({
        type: "command_ack", command_id: command.command_id, command_type: "cancel_turn",
        accepted, turn_id: "native-turn", error_code: "", message: "",
      }));

    it("asks the native runner once and reports an acknowledged cancel", async () => {
      const { socket, command } = await runningTurn();
      expect(command).toMatchObject({ type: "cancel_turn", turn_id: "native-turn" });
      expect(statusText()).toContain("Cancel requested");
      expect(allSent().filter((frame) => frame.type === "cancel_turn")).toHaveLength(1);

      ack(socket, command, true);
      await settle();
      expect(statusText()).toContain("Cancel acknowledged");
      expect(panel().queryByText("Cancellation could not be confirmed")).toBeNull();
    });

    it.each(["declined", "timeout", "disconnected"] as const)(
      "reports that cancellation could not be confirmed when it is %s", async (outcome) => {
        const { socket, command } = await runningTurn();
        if (outcome === "declined") ack(socket, command, false);
        if (outcome === "timeout") await settle(30_001);
        if (outcome === "disconnected") act(() => socket.close());
        await settle();
        expect(panel().getByText("Cancellation could not be confirmed")).toBeVisible();
        expect(statusText()).not.toContain("Cancel acknowledged");
      },
    );
  });
});

/* -------------------------------------------------------------------------- */
/* 8. A typed "yes"                                                           */
/* -------------------------------------------------------------------------- */

const scheduleSaved = "Saved as a scheduled chat job (not a work item)";

describe("a typed yes", () => {
  it("shows scheduling confirmed by the scoped chat tool, independent of the reply wording", async () => {
    await mountApp();
    await openPanel();
    const socket = await sendTyped("Remind me about the chapter");
    bind(socket);
    act(() => {
      socket.event("tool_result", 2, { tool: "cron" }, "native-turn", "Could not schedule");
      socket.event("tool_result", 3, { tool: "calendar", tool_metadata: { job_id: "other" } }, "native-turn", "Unrelated result");
    });
    await settle();
    expect(panel().queryByText(scheduleSaved)).toBeNull();
    act(() => socket.event("tool_result", 4, { tool: "cron", tool_metadata: { job_id: "scheduled-1" } }, "native-turn", "Task stored"));
    await settle();
    expect(panel().getByText(scheduleSaved)).toBeVisible();
    expect(scheduleSaved).toBe("Saved as a scheduled chat job (not a work item)");
    expect(document.body.textContent).not.toContain("Scheduled task saved");
    // The Coworker panel declares its surface, so the server mounts no cron tool for it (AC-18).
    expect(starts()[0]).toMatchObject({ config: { origin_surface: "coworker" } });
    expect(panel().getByText("Remind me about the chapter", { exact: true })).toBeVisible();
    expect(panel().getByRole("link", { name: "Open conversation" })).toHaveAttribute("href", "/chat/native-session?dt_workspace=builtinGeneral");
  });
  it("is one ordinary chat message and no responsibility or canonical request", async () => {
    await mountApp();
    await openPanel();
    const socket = await sendTyped("yes");
    bind(socket);
    finish(socket);
    await settle();

    expect(allSent().map((frame) => frame.type)).toEqual(["start_turn"]);
    expect(starts()[0]).toMatchObject({ content: "yes" });
    expect(starts()[0]).not.toHaveProperty("responsibility");
    expect(net.calls.filter((call) => call.url.pathname.startsWith("/api/responsibilities"))).toEqual([]);
    expect(net.calls.filter((call) => call.method !== "GET")).toEqual([]);
    expect(chat.state.messages[0]).toMatchObject({ role: "user", content: "yes" });
  });
});

/* -------------------------------------------------------------------------- */
/* 9. Refusals                                                                */
/* -------------------------------------------------------------------------- */

describe("refusals", () => {
  it("sends nothing and keeps the text when the access proof changed at Send time", async () => {
    await mountApp();
    await openPanel();
    type("Keep this text");
    pickModel("Model Two");
    net.options = [...MODELS, { ...MODELS[0], profile_id: "profile-3", model_id: "model-3", model_name: "Model Three" }];

    await click(sendButton());
    expect(Socket.instances).toHaveLength(0);
    expect(starts()).toHaveLength(0);
    expect(editor()).toHaveValue("Keep this text");

    // Each retry is an explicit user action against the refreshed proof.
    await click(sendButton());
    await open();
    expect(starts()).toHaveLength(1);
  });

  it("sends nothing and leaves no private text when access is denied at Send time", async () => {
    await mountApp();
    await openPanel();
    type("Private words");
    pickModel("Model Two");
    net.grantStatus = 403;

    await click(sendButton());

    expect(Socket.instances).toHaveLength(0);
    expect(starts()).toHaveLength(0);
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(document.body.textContent).not.toContain("Private words");
  });

  it.each([
    ["the chat surface is removed", { allowed_surfaces: ["reading"], allowed_capabilities: ["chat"] }],
    ["the capability is removed", { allowed_surfaces: ["chat"], allowed_capabilities: ["reading"] }],
  ])("withdraws the panel and its private text when a learning policy applies and %s", async (_name, policy) => {
    await mountApp();
    await openPanel();
    type("Do not leave this behind");
    expect(editor()).toBeVisible();

    world.status = { ...SINGLE_USER, learning_policy: { age_band: "13-15", locked_persona: "", default_capability: "chat", ...policy } };
    net.companion = { learningRestricted: true, stt: null, tts: null };
    await act(async () => { fireEvent.focus(window); });
    await settle(20);

    expect(screen.queryByRole("dialog")).toBeNull();
    expect(screen.queryByRole("textbox", { name: "Message draft" })).toBeNull();
    expect(launcher()).toBeNull();
    expect(document.body.textContent).not.toContain("Do not leave this behind");
    expect(starts()).toHaveLength(0);
  });

  it("points an unknown submission to the conversation and never starts a second turn", async () => {
    await mountApp();
    await openPanel();
    type("Did this go out?");
    pickModel("Model Two");
    await click(sendButton());
    const socket = Socket.instances.at(-1)!;
    socket.onWrite = () => { throw new Error("write outcome unknown"); };
    await open(socket);

    expect(panel().getByText("Open the conversation to check this message")).toBeVisible();
    expect(panel().getByRole("link", { name: "Open conversation" })).toBeVisible();
    expect(sendButton()).toBeDisabled();
    // The native row holds the text of an unknown write; the editor does not.
    expect(editor()).toHaveValue("");

    await click(sendButton());
    act(() => socket.close());
    await settle(10_000);
    if (Socket.instances.length > 1) await open();
    expect(starts()).toHaveLength(1);
  });

  it("keeps the text and points to the conversation when the start never reached the transport", async () => {
    await mountApp();
    await openPanel();
    type("Nobody heard this");
    pickModel("Model Two");
    await click(sendButton());
    await settle(60_000);

    expect(starts()).toHaveLength(0);
    expect(panel().getByText("Open the conversation to check this message")).toBeVisible();
    expect(panel().getByRole("link", { name: "Open conversation" })).toBeVisible();
    expect(editor()).toHaveValue("Nobody heard this");
    await click(sendButton());
    expect(starts()).toHaveLength(0);
  });
});

/* -------------------------------------------------------------------------- */
/* 10. Edits after dispatch                                                   */
/* -------------------------------------------------------------------------- */

describe("edits after dispatch", () => {
  it("clears the sent revision once it is queued", async () => {
    await mountApp();
    await openPanel();
    await sendTyped("Sent as typed");
    expect(editor()).toHaveValue("");
  });

  it("takes the sent text out of the editor at dispatch and keeps only text typed afterwards", async () => {
    await mountApp();
    await openPanel();
    type("Sent revision");
    pickModel("Model Two");
    await click(sendButton());
    const socket = Socket.instances.at(-1)!;
    // Dispatched but not yet written: the sent revision is already gone.
    expect(starts()).toHaveLength(0);
    expect(editor()).toHaveValue("");

    type("a late thought");
    await open(socket);

    expect(starts()).toHaveLength(1);
    expect(starts()[0]).toMatchObject({ content: "Sent revision" });
    expect(editor()).toHaveValue("a late thought");
  });

  it("gives the sent text back ahead of newer text when it never reached the transport", async () => {
    await mountApp();
    await openPanel();
    type("Sent revision");
    pickModel("Model Two");
    await click(sendButton());
    type("typed meanwhile");
    await settle(60_000);

    expect(starts()).toHaveLength(0);
    expect(editor()).toHaveValue("Sent revision\ntyped meanwhile");
  });

  it("gives the sent text back with a hand-over notice when a native send took the conversation first", async () => {
    await mountApp();
    await openPanel();
    type("Raced text");
    pickModel("Model Two");
    const release = holdGrant();
    await click(sendButton());
    act(() => { chat.sendMessage("racing native"); });
    await release();
    await open();

    expect(starts().map((frame) => frame.content)).toEqual(["racing native"]);
    expect(editor()).toHaveValue("Raced text");
    expect(panel().getByText("Use the conversation to continue this step")).toBeVisible();
  });
});

/* -------------------------------------------------------------------------- */
/* 11. Own-BIND promotion                                                     */
/* -------------------------------------------------------------------------- */

describe("own-BIND promotion", () => {
  const BOUND = "/chat/native-session?dt_workspace=builtinGeneral";

  async function boundTurn() {
    await mountApp();
    await openPanel();
    const socket = await sendTyped("Start a long job");
    bind(socket);
    await settle();
    return socket;
  }

  it("reopens at the server conversation with the tracked turn authorised and later edits preserved", async () => {
    const socket = await boundTurn();
    expect(ui.router.replace).toHaveBeenCalledWith(BOUND, { scroll: false });
    type("a thought after sending");

    await navigate(BOUND);

    expect(screen.getAllByRole("dialog")).toHaveLength(1);
    expect(dialog().closest("[data-companion-dialog-owner]")).not.toBeNull();
    expect(editor()).toHaveValue("a thought after sending");
    expect(cancelButton()).not.toBeNull();

    finish(socket);
    await settle();
    expect(panel().getByText("Native reply.")).toBeVisible();
    expect(play()).not.toBeNull();
    expect(cancelButton()).toBeNull();
    expect(editor()).toHaveValue("a thought after sending");
    expect(starts()).toHaveLength(1);
  });

  it("stays closed when the user closed the panel before navigation", async () => {
    await boundTurn();
    await closePanel();
    await navigate(BOUND);
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(launcher()).toBeVisible();
  });

  it("stays closed when a foreign modal took over before navigation", async () => {
    await boundTurn();
    const modal = document.createElement("div");
    modal.setAttribute("role", "dialog");
    modal.setAttribute("aria-modal", "true");
    await act(async () => { document.body.appendChild(modal); });
    expect(screen.queryByRole("dialog", { name: "Coworker" })).toBeNull();
    await act(async () => { modal.remove(); });
    await settle();

    await navigate(BOUND);
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(launcher()).toBeVisible();
  });

  it("stays closed after an unrelated page is visited before the server conversation", async () => {
    await boundTurn();
    await navigate("/memory?dt_workspace=builtinGeneral");
    expect(screen.queryByRole("dialog")).toBeNull();
    await navigate(BOUND);
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(launcher()).toBeVisible();
  });

  it("is not reopened by a BIND that arrives after the panel was closed", async () => {
    await mountApp();
    await openPanel();
    const socket = await sendTyped("Closed before bind");
    await closePanel();
    bind(socket);
    await settle();
    finish(socket);
    await navigate(BOUND);
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(launcher()).toBeVisible();
  });
});

/* -------------------------------------------------------------------------- */
/* 12. Tracking link                                                          */
/* -------------------------------------------------------------------------- */

describe("tracking link", () => {
  const WORKSPACE = "/chat?dt_workspace=ws_a";
  const link = () => panel().queryByRole("link", { name: "View tracked responsibilities" });
  const inMinutes = (minutes: number) =>
    new Date(Date.now() + minutes * 60_000).toISOString().replace(/\.\d+Z$/, "Z");
  async function mountNative(status: AuthStatus = native()) {
    world.status = status;
    updateRecoveryPrincipal(status);
    await mountApp(WORKSPACE);
    await openPanel();
  }
  const offer = (over: Record<string, unknown>) => async () =>
    json({ ...availabilityFixture, workspace_id: "ws_a", ...over });

  it("renders a scoped link for a native principal whose availability is qualified for this workspace", async () => {
    await mountNative();
    expect(link()).toHaveAttribute("href", "/responsibilities?dt_workspace=ws_a");
    expect(availabilityCalls()).toHaveLength(1);
  });

  it("lets the draft action wrap a long single-word label inside a narrow panel", async () => {
    await mountNative();
    // German "Verantwortlichkeit entwerfen" left the 206 px dialog when the word could not break.
    const draft = panel().getByRole("button", { name: "Draft a responsibility" });
    expect(draft.className.split(/\s+/)).toEqual(
      expect.arrayContaining(["max-w-full", "whitespace-normal", "[overflow-wrap:anywhere]"]),
    );
  });

  it.each([
    ["off", offer({ enabled: false, available: false, reason: "disabled" })],
    ["unqualified", offer({ available: false, reason: "not_ready" })],
    ["expired", offer({ evaluation_expires_at: "2020-01-01T00:00:00Z" })],
    ["for another owner", offer({ principal_id: "bob" })],
    ["for another workspace", offer({ workspace_id: "ws_b" })],
    ["unknown", async () => { throw new Error("availability offline"); }],
  ])("hides the link when availability is %s", async (_name, availability) => {
    net.availability = availability;
    await mountNative();
    expect(availabilityCalls()).toHaveLength(1);
    expect(link()).toBeNull();
  });

  it("hides the link once the evaluation window ends while the panel is open", async () => {
    net.availability = offer({ evaluation_expires_at: inMinutes(1), inspection_until: inMinutes(2) });
    await mountNative();
    expect(link()).not.toBeNull();
    net.availability = offer({ evaluation_expires_at: "2020-01-01T00:00:00Z" });
    await settle(61_000);
    expect(link()).toBeNull();
  });

  it("never offers the link in single-user mode or to a learning-policy account, and never asks", async () => {
    await mountApp(WORKSPACE);
    await openPanel();
    expect(link()).toBeNull();
    expect(availabilityCalls()).toHaveLength(0);
    cleanup();

    const learner = native("alice", {
      learning_policy: { age_band: "13-15", locked_persona: "", allowed_capabilities: ["chat"], default_capability: "chat", allowed_surfaces: ["chat"] },
    });
    net.companion = { learningRestricted: true, stt: null, tts: null };
    await mountNative(learner);
    expect(link()).toBeNull();
    expect(availabilityCalls()).toHaveLength(0);
  });

  it("opening and toggling the panel creates no stream and no write, and one availability read per open", async () => {
    await mountNative();
    const before = availabilityCalls().length;
    for (let i = 0; i < 3; i++) {
      await closePanel();
      await openPanel();
    }
    expect(Source.instances).toHaveLength(0);
    expect(availabilityCalls().length - before).toBe(3);
    expect(link()).not.toBeNull();
    expect(net.calls.filter((call) => call.method !== "GET")).toEqual([]);
    expect(Socket.instances).toHaveLength(0);
  });
});

/* -------------------------------------------------------------------------- */
/* 13. Accessibility and focus                                                */
/* -------------------------------------------------------------------------- */

describe("accessibility and focus", () => {
  const escape = async () => {
    await act(async () => { fireEvent.keyDown(window, { key: "Escape" }); });
    await settle(20);
  };

  it("Escape while microphone permission is pending releases the late stream and returns focus to the launcher", async () => {
    const permission = deferred<MediaStream>();
    useMedia(() => permission.promise);
    await mountApp();
    await openPanel();
    await click(panel().getByRole("button", { name: "Record a message" }));
    expect(statusText()).toContain("Waiting for microphone permission");

    await escape();
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(launcher()).toHaveFocus();

    const track = vi.fn();
    await act(async () => { permission.resolve({ getTracks: () => [{ stop: track }] } as unknown as MediaStream); });
    await settle();
    expect(track).toHaveBeenCalledTimes(1);
    expect(Recorder.instances).toHaveLength(0);
    expect(sttCalls()).toHaveLength(0);
  });

  it("Escape while transcribing aborts the upload, ends the capture and returns focus to the launcher", async () => {
    const upload = deferred<Response>();
    await mountApp();
    await openPanel();
    type("existing");
    net.stt = () => upload.promise;
    await record();
    expect(statusText()).toContain("Transcribing");
    const signal = sttCalls()[0].init.signal!;
    expect(signal.aborted).toBe(false);

    await escape();
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(launcher()).toHaveFocus();
    expect(signal.aborted).toBe(true);
    expect(stopTrack).toHaveBeenCalled();

    await act(async () => { upload.resolve(json({ text: "late words" })); });
    await settle();
    await openPanel();
    expect(editor()).toHaveValue("existing");
  });

  it("Escape while speech is loading aborts the request, plays nothing and returns focus to the launcher", async () => {
    await mountApp();
    await openPanel();
    await completeTurn();
    const synthesis = deferred<Response>();
    net.tts = () => synthesis.promise;
    await click(play()!);
    expect(statusText()).toContain("Preparing audio");
    const signal = ttsCalls()[0].init.signal!;

    await escape();
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(launcher()).toHaveFocus();
    expect(signal.aborted).toBe(true);

    await act(async () => { synthesis.resolve(audioResponse()); });
    await settle();
    expect(Speaker.instances).toHaveLength(0);
  });

  it("moves focus to the page's main region when access is denied under the focused editor", async () => {
    await mountApp();
    await openPanel();
    await settle(20);
    expect(editor()).toHaveFocus();

    net.grantStatus = 403;
    await act(async () => { fireEvent.focus(window); });
    await settle(20);

    expect(screen.queryByRole("textbox", { name: "Message draft" })).toBeNull();
    const main = document.querySelector("main")!;
    expect(document.activeElement).toBe(main);
    expect(main).toHaveAttribute("tabindex", "-1");
  });

  it("keeps the polite status separate from the reply transcript", async () => {
    await mountApp();
    await openPanel();
    await completeTurn();
    expect(panel().getByText("Native reply.")).toBeVisible();
    const status = dialog().querySelector('[role="status"][aria-live="polite"]')!;
    expect(status).not.toBeNull();
    expect(status.textContent).toMatch(/Ready/);
    for (const live of dialog().querySelectorAll('[role="status"], [aria-live]'))
      expect(live.textContent).not.toContain("Native reply.");
  });

  it("gives every control the panel owns a 44 px target across its states", async () => {
    world.status = native();
    updateRecoveryPrincipal(native());
    await mountApp("/chat?dt_workspace=ws_a");
    await openPanel();
    const targets = () =>
      Array.from(dialog().querySelectorAll<HTMLElement>("button, a[href], select"))
        .filter((node) => !node.closest("header"));
    const check = (expected: string[]) => {
      const name = (node: HTMLElement) =>
        node instanceof HTMLSelectElement ? "Conversation model" : node.textContent!.trim();
      expect(targets().map(name)).toEqual(
        expect.arrayContaining(expected),
      );
      for (const node of targets()) expect(node.className, node.outerHTML).toMatch(/\bmin-h-11\b/);
    };
    check(["Conversation model", "Record a message", "Send", "View tracked responsibilities"]);

    await click(panel().getByRole("button", { name: "Record a message" }));
    act(() => Recorder.instances[0].chunk());
    check(["Discard recording", "Finish and transcribe", "Send"]);
    await click(panel().getByRole("button", { name: "Discard recording" }));

    const socket = await sendTyped("Targets please");
    bind(socket);
    await settle();
    check(["Cancel response", "Send"]);
    finish(socket);
    await settle();
    check(["Play aloud", "Record a message", "Send"]);
    await click(play()!);
    check(["Stop audio", "Record a message", "Send"]);
  });

  it("gives the dialog's Close control a 44 px target as well", async () => {
    await mountApp();
    await openPanel();
    // The shared Dialog owns its Close button, so the panel sizes it through
    // a rule on the dialog root that targets the header's button.
    const close = panel().getByRole("button", { name: "Close coworker" });
    expect(close.closest("header")?.parentElement).toBe(dialog());
    expect(dialog().className).toContain("[&>header_button]:min-h-11");
    expect(dialog().className).toContain("[&>header_button]:min-w-11");
  });
});

/* -------------------------------------------------------------------------- */
/* 14. Missing voice                                                          */
/* -------------------------------------------------------------------------- */

describe("missing voice", () => {
  const COPY = [
    "Recording is unavailable for this account",
    "Speech playback is unavailable for this account",
    "Recording is unavailable in this browser",
    "Microphone permission denied",
  ];
  const shown = () => COPY.filter((copy) => dialog().textContent?.includes(copy));

  it("keeps the draft editable and sendable when the account has no speech-to-text", async () => {
    net.voice.stt = null;
    await mountApp();
    await openPanel();
    expect(shown()).toEqual(["Recording is unavailable for this account"]);
    expect(panel().queryByRole("button", { name: "Record a message" })).toBeNull();

    const socket = await sendTyped("Typing still works");
    expect(starts()).toHaveLength(1);
    expect(starts()[0]).toMatchObject({ content: "Typing still works" });
    expect(socket.readyState).toBe(1);
  });

  it("explains missing text-to-speech instead of offering Play", async () => {
    net.voice.tts = null;
    await mountApp();
    await openPanel();
    await completeTurn();
    expect(shown()).toEqual(["Speech playback is unavailable for this account"]);
    expect(play()).toBeNull();
    expect(panel().getByText("Native reply.")).toBeVisible();
  });

  it("explains a browser without MediaRecorder and keeps the editor usable", async () => {
    vi.stubGlobal("MediaRecorder", undefined);
    await mountApp();
    await openPanel();
    expect(shown()).toEqual(["Recording is unavailable in this browser"]);
    expect(panel().queryByRole("button", { name: "Record a message" })).toBeNull();
    type("Still typing");
    expect(editor()).toHaveValue("Still typing");
  });

  it("reports a refused microphone permission separately from the unavailable cases", async () => {
    useMedia(async () => { throw Object.assign(new Error("denied"), { name: "NotAllowedError" }); });
    await mountApp();
    await openPanel();
    expect(shown()).toEqual([]);
    await click(panel().getByRole("button", { name: "Record a message" }));
    expect(shown()).toEqual(["Microphone permission denied"]);
    expect(sttCalls()).toHaveLength(0);
  });
});

/* -------------------------------------------------------------------------- */
/* Review round 1: settlement, displayed-state rechecks, retirement           */
/* -------------------------------------------------------------------------- */

describe("a Send that outlives the panel", () => {
  it("is written exactly once after a minimise and leaves the editor settled, not stuck sending", async () => {
    await mountApp();
    await openPanel();
    type("Close me early");
    pickModel("Model Two");
    await click(sendButton());
    const socket = Socket.instances.at(-1)!;
    expect(starts()).toHaveLength(0);

    await closePanel();
    await open(socket);
    expect(starts()).toHaveLength(1);
    expect(starts()[0]).toMatchObject({ content: "Close me early" });

    await openPanel();
    expect(statusText()).not.toContain("Sending message");
    expect(editor()).toHaveValue("");
    expect(panel().queryByText("Open the conversation to check this message")).toBeNull();
    expect(chat.state.messages.filter((row) => row.failedSubmission)).toEqual([]);

    // Not stuck: once the turn ends the person can send again.
    bind(socket);
    finish(socket);
    await settle();
    type("Second message");
    // Binding to the server conversation starts the picker unset again.
    pickModel("Model Two");
    expect(sendButton()).toBeEnabled();
    await click(sendButton());
    await open();
    expect(starts().map((frame) => frame.content)).toEqual(["Close me early", "Second message"]);
  });

  it("sends nothing and keeps the text when the panel is minimised while the access check is pending", async () => {
    await mountApp();
    await openPanel();
    type("Not yet dispatched");
    pickModel("Model Two");
    const release = holdGrant();
    await click(sendButton());
    await closePanel();
    await release();

    expect(Socket.instances).toHaveLength(0);
    expect(starts()).toHaveLength(0);
    await openPanel();
    expect(editor()).toHaveValue("Not yet dispatched");
    expect(statusText()).not.toContain("Sending message");
    expect(sendButton()).toBeEnabled();
  });
});

describe("what is displayed is what is sent", () => {
  it("sends nothing when the text and model changed while the access check was pending", async () => {
    await mountApp();
    await openPanel();
    type("A");
    pickModel("Model One");
    const release = holdGrant();
    await click(sendButton());
    type("AB");
    pickModel("Model Two");
    await release();

    expect(Socket.instances).toHaveLength(0);
    expect(starts()).toHaveLength(0);
    expect(editor()).toHaveValue("AB");
    const select = panel().getByRole("combobox", { name: /Conversation model/ }) as HTMLSelectElement;
    expect(select.selectedOptions[0]).toHaveTextContent("Model Two");
    expect(statusText()).toContain("Draft ready");

    // The next explicit click sends exactly what is shown now.
    await click(sendButton());
    await open();
    expect(starts()).toHaveLength(1);
    expect(starts()[0]).toMatchObject({
      content: "AB",
      llm_selection: { profile_id: "profile-2", model_id: "model-2" },
    });
  });
});

describe("Send while a capture is active", () => {
  it("stays disabled while requesting permission, listening and transcribing", async () => {
    const permission = deferred<MediaStream>();
    const upload = deferred<Response>();
    useMedia(() => permission.promise);
    net.stt = () => upload.promise;
    await mountApp();
    await openPanel();
    type("Typed before recording");
    pickModel("Model Two");
    expect(sendButton()).toBeEnabled();

    await click(panel().getByRole("button", { name: "Record a message" }));
    expect(statusText()).toContain("Waiting for microphone permission");
    expect(sendButton()).toBeDisabled();

    await act(async () => {
      permission.resolve({ getTracks: () => [{ stop: stopTrack }] } as unknown as MediaStream);
    });
    await settle();
    expect(statusText()).toContain("Listening");
    expect(sendButton()).toBeDisabled();

    act(() => Recorder.instances.at(-1)!.chunk());
    await click(panel().getByRole("button", { name: "Finish and transcribe" }));
    expect(statusText()).toContain("Transcribing");
    expect(sendButton()).toBeDisabled();
    expect(Socket.instances).toHaveLength(0);

    await act(async () => { upload.resolve(json({ text: "and dictated" })); });
    await settle();
    expect(editor()).toHaveValue("Typed before recording and dictated");
    expect(sendButton()).toBeEnabled();
    expect(starts()).toHaveLength(0);
  });
});

describe("cancel feedback lifetime", () => {
  async function cancelled(accepted: boolean) {
    await mountApp();
    await openPanel();
    const socket = await sendTyped("Do the long thing");
    bind(socket);
    await settle();
    await click(cancelButton()!);
    const command = socket.sent.find((frame) => frame.type === "cancel_turn")!;
    act(() => socket.receive({
      type: "command_ack", command_id: command.command_id, command_type: "cancel_turn",
      accepted, turn_id: "native-turn", error_code: "", message: "",
    }));
    await settle();
    return socket;
  }

  it("drops 'Cancel acknowledged' once the bound turn is no longer running", async () => {
    const socket = await cancelled(true);
    expect(statusText()).toContain("Cancel acknowledged");
    finish(socket);
    type("The next thing");
    await settle();
    expect(statusText()).toContain("Draft ready");
    expect(statusText()).not.toContain("Cancel acknowledged");
  });

  it("drops 'Cancellation could not be confirmed' once the bound turn is no longer running", async () => {
    const socket = await cancelled(false);
    expect(panel().getByText("Cancellation could not be confirmed")).toBeVisible();
    finish(socket);
    await settle();
    expect(panel().queryByText("Cancellation could not be confirmed")).toBeNull();
  });
});

describe("fallback to the conversation", () => {
  it.each([
    ["no page published readiness", false],
    ["the conversation failed to load", true],
  ])("keeps the conversation id in the link when %s on /chat/<id>", async (_name, page) => {
    await mountApp("/chat/missing-session?dt_workspace=builtinGeneral", page);
    await openPanel();
    expect(panel().getByText("Continue in the workspace conversation")).toBeVisible();
    expect(panel().getByRole("link", { name: "Open conversation" })).toHaveAttribute(
      "href", "/chat/missing-session?dt_workspace=builtinGeneral",
    );
    expect(screen.queryByRole("textbox", { name: "Message draft" })).toBeNull();
  });

  it("removes the temporary tabindex from main once focus moves on", async () => {
    await mountApp();
    await openPanel();
    await settle(20);
    net.grantStatus = 403;
    await act(async () => { fireEvent.focus(window); });
    await settle(20);
    const main = document.querySelector("main")!;
    expect(document.activeElement).toBe(main);
    expect(main).toHaveAttribute("tabindex", "-1");

    const other = document.createElement("button");
    document.body.appendChild(other);
    await act(async () => { other.focus(); });
    expect(main).not.toHaveAttribute("tabindex");
    other.remove();
  });
});

describe("handoff retirement", () => {
  const BOUND = "/chat/native-session?dt_workspace=builtinGeneral";
  async function stagedHandoff() {
    await mountApp();
    await openPanel();
    const socket = await sendTyped("Start a long job");
    bind(socket);
    type("late thought");
    await settle();
    return socket;
  }

  it("is not revived after a denied intermediate route (learning-policy account)", async () => {
    const learner = native("alice", {
      learning_policy: {
        age_band: "13-15", locked_persona: "", allowed_capabilities: ["chat"],
        default_capability: "chat", allowed_surfaces: ["chat"],
      },
    });
    world.status = learner;
    updateRecoveryPrincipal(learner);
    net.companion = { learningRestricted: true, stt: null, tts: null };
    await stagedHandoff();

    await navigate("/partners?dt_workspace=builtinGeneral");
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(launcher()).toBeNull();

    await navigate(BOUND);
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(launcher()).toBeVisible();
    expect(document.body.textContent).not.toContain("late thought");
    await openPanel();
    expect(editor()).toHaveValue("");
    expect(cancelButton()).toBeNull();
  });

  it("is retired by a recovery-principal event", async () => {
    await stagedHandoff();
    await act(async () => { window.dispatchEvent(new Event(RECOVERY_PRINCIPAL_CHANGED)); });
    await settle(20);
    await navigate(BOUND);
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(launcher()).toBeVisible();
    expect(document.body.textContent).not.toContain("late thought");
  });

  it("is retired by the window regaining focus", async () => {
    await stagedHandoff();
    await act(async () => { fireEvent.focus(window); });
    await settle(20);
    await navigate(BOUND);
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(launcher()).toBeVisible();
    expect(document.body.textContent).not.toContain("late thought");
  });

  it("is retired when access is denied at the destination and later regained", async () => {
    await stagedHandoff();
    net.grantStatus = 403;
    await navigate(BOUND);
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(launcher()).toBeNull();

    net.grantStatus = 200;
    await act(async () => { fireEvent.focus(window); });
    await settle(20);
    expect(launcher()).toBeVisible();
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(document.body.textContent).not.toContain("late thought");
  });
});

describe("route-ready publication", () => {
  const route = (sessionKey: string) => ({ pathname: "/chat", rawWorkspace: "builtinGeneral", sessionKey });

  it("lets a stale disposer run last without clearing a newer publication", async () => {
    await mountApp(CHAT, false);
    let first!: () => void;
    let second!: () => void;
    act(() => {
      first = chat.registerCompanionRouteReady(route("first"));
      second = chat.registerCompanionRouteReady(route("second"));
    });
    expect(chat.companionRouteReady).toEqual(route("second"));

    act(() => first());
    expect(chat.companionRouteReady).toEqual(route("second"));
    act(() => first());
    expect(chat.companionRouteReady).toEqual(route("second"));

    act(() => second());
    expect(chat.companionRouteReady).toBeNull();
    // A retired publication cannot be resurrected by an older disposer.
    act(() => first());
    expect(chat.companionRouteReady).toBeNull();
  });
});

describe("StrictMode", () => {
  const BOUND = "/chat/native-session?dt_workspace=builtinGeneral";

  it("opens one dialog and consumes the hint once", async () => {
    await mountApp("/chat?companion=open&dt_workspace=builtinGeneral&keep=1", true, true);
    expect(screen.getAllByRole("dialog")).toHaveLength(1);
    expect(editor()).toBeVisible();
    expect(window.location.search).toBe("?dt_workspace=builtinGeneral&keep=1");
    expect(ui.router.replace).not.toHaveBeenCalled();
    await closePanel();
    await settle(1_000);
    expect(screen.queryByRole("dialog")).toBeNull();
  });

  it("adopts the own-BIND handoff once and does not reopen after the user closes it", async () => {
    await mountApp(CHAT, true, true);
    await openPanel();
    const socket = await sendTyped("Start a long job");
    bind(socket);
    type("a thought after sending");
    await settle();

    await navigate(BOUND);
    expect(screen.getAllByRole("dialog")).toHaveLength(1);
    expect(editor()).toHaveValue("a thought after sending");
    expect(cancelButton()).not.toBeNull();
    expect(starts()).toHaveLength(1);

    await closePanel();
    await settle(1_000);
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(launcher()).toBeVisible();
  });
});

describe("tracking link on a raw general-workspace alias", () => {
  it("is suppressed when the native availability owner does not match the raw alias", async () => {
    world.status = native();
    updateRecoveryPrincipal(native());
    // The server answers for the normalised general workspace; the page's raw
    // alias is not that owner, so no link may be built for it.
    net.availability = async () => json({ ...availabilityFixture, workspace_id: "" });
    await mountApp(CHAT);
    await openPanel();
    expect(availabilityCalls()).toHaveLength(1);
    expect(panel().queryByRole("link", { name: "View tracked responsibilities" })).toBeNull();
  });
});

/* -------------------------------------------------------------------------- */
/* Safe, localised failures and non-ordinary sessions                         */
/* -------------------------------------------------------------------------- */

describe("voice failures", () => {
  const LEAK = "private upstream detail";

  it.each([
    ["a transport failure", async () => { throw new Error(LEAK); }, "Transcription failed. Your draft is still here"],
    ["a provider error", async () => json({ detail: LEAK }, 502), "Transcription failed. Your draft is still here"],
    ["a changed voice grant", async () => json({ detail: LEAK }, 403), "Voice configuration changed. Open the coworker again to refresh"],
    ["an oversized clip", async () => json({ detail: LEAK }, 413), "Recording exceeded the size or time limit"],
    ["an empty transcript", async () => json({ text: "  " }), "No speech was transcribed"],
  ])("explains %s without leaking it and keeps the draft", async (_name, stt, copy) => {
    net.stt = stt;
    await mountApp();
    await openPanel();
    type("Keep me");
    await record();

    expect(panel().getByRole("alert")).toHaveTextContent(copy);
    expect(document.body.textContent).not.toContain(LEAK);
    expect(editor()).toHaveValue("Keep me");
    expect(panel().getByRole("button", { name: "Record a message" })).toBeEnabled();
  });

  it.each([
    ["a provider error", async () => json({ detail: LEAK }, 502), "Audio could not be played"],
    ["a changed voice grant", async () => json({ detail: LEAK }, 403), "Voice configuration changed. Open the coworker again to refresh"],
    ["an over-long reply", async () => json({ detail: "voice_input_too_long" }, 400), "This reply exceeds the playback limit"],
  ])("explains playback failing with %s without leaking it", async (_name, tts, copy) => {
    net.tts = tts;
    await mountApp();
    await openPanel();
    await completeTurn();
    await click(play()!);

    expect(panel().getByRole("alert")).toHaveTextContent(copy);
    expect(document.body.textContent).not.toContain(LEAK);
    expect(Speaker.instances).toHaveLength(0);
    expect(play()).not.toBeNull();
  });
});

describe("reply rendering", () => {
  it("shows a reply as plain text, never as markup", async () => {
    await mountApp();
    await openPanel();
    const socket = await sendTyped("Say something risky");
    bind(socket);
    finish(socket, "<b>bold</b><img src=x onerror=alert(1)>");
    await settle();

    expect(panel().getByText("<b>bold</b><img src=x onerror=alert(1)>")).toBeVisible();
    expect(dialog().querySelector("b, img")).toBeNull();
  });
});

describe("sessions the panel does not drive", () => {
  it("hands a reading-mode conversation over to the native surface without an editor", async () => {
    await mountApp();
    await openPanel();
    expect(editor()).toBeVisible();

    act(() => chat.configureSession({ workspaceMode: "immersive_reading" }));
    await settle();

    expect(panel().getByText("Use the conversation to continue this step")).toBeVisible();
    expect(panel().getByRole("link", { name: "Open conversation" })).toBeVisible();
    expect(panel().queryByRole("textbox", { name: "Message draft" })).toBeNull();
    expect(panel().queryByRole("button", { name: "Send" })).toBeNull();
  });

  it("withdraws the panel and its private text when the current route stops being eligible", async () => {
    await mountApp();
    await openPanel();
    type("Left on a page that lost access");

    await navigate("/admin/users?dt_workspace=builtinGeneral");

    expect(screen.queryByRole("dialog")).toBeNull();
    expect(launcher()).toBeNull();
    expect(document.body.textContent).not.toContain("Left on a page that lost access");
    expect(document.activeElement).toBe(document.querySelector("main"));
  });
});

/* -------------------------------------------------------------------------- */
/* 15. Locale catalogs                                                        */
/* -------------------------------------------------------------------------- */

describe("locale catalogs", () => {
  const LOCALES = ["en", "zh", "fr", "de", "uk", "pl"] as const;
  const read = (path: string) => readFileSync(fileURLToPath(new URL(path, import.meta.url)), "utf8");
  const catalog = (locale: string) =>
    JSON.parse(read(`../locales/${locale}/app.json`)) as Record<string, string>;
  // Every English key the component can hand to t(): its literals that are
  // sentences (the recorder/speech tables' source messages end in a period and
  // are never translated; their destination copy is).
  const source = read("../features/companion/CompanionConversation.tsx");
  const used = Array.from(
    new Set(
      [...source.matchAll(/"([A-Z][^"\\]*)"/g)].map((match) => match[1]).filter((text) => !text.endsWith(".")),
    ),
  );
  const structural = ["companion.name", "companion.open", "companion.close"];

  it("discovers the keys the component translates", () => {
    expect(used).toEqual(expect.arrayContaining([
      "Open conversation", "Message draft", "Record a message", "Send", "Play aloud", "Stop audio",
      "Cancellation could not be confirmed", "View tracked responsibilities", "Ready", "Draft ready",
      "Voice configuration changed. Open the coworker again to refresh", "Microphone permission denied",
    ]));
    expect(used.length).toBeGreaterThan(35);
  });

  it.each(LOCALES)("%s defines a non-empty value for every key", (locale) => {
    const entries = catalog(locale);
    const missing = [...used, ...structural].filter((key) => typeof entries[key] !== "string" || !entries[key].trim());
    expect(missing).toEqual([]);
  });

  it.each(LOCALES.filter((locale) => locale !== "en"))("%s translates every key rather than echoing English", (locale) => {
    const entries = catalog(locale);
    const english = catalog("en");
    const echoed = used.filter((key) => entries[key] === key);
    const structuralEchoed = structural.filter((key) => entries[key] === english[key]);
    expect([...echoed, ...structuralEchoed]).toEqual([]);
  });
});
