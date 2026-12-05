import React from "react";
import { createPortal } from "react-dom";
import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import UtilityLayout from "@/app/(utility)/layout";
import WorkspaceLayout from "@/app/(workspace)/layout";
import SettingsLayout from "@/app/(settings)/layout";
import NestedSettingsLayout from "@/app/(settings)/settings/layout";
import SettingsMain from "@/components/settings/SettingsMain";
import { apiFetch } from "@/lib/api";
import { fetchAuthStatus, type AuthStatus } from "@/lib/auth";
import { updateRecoveryPrincipal } from "@/lib/recovery-principal";
import {
  CompanionHost,
  useCompanionHost,
  ConversationUnavailable,
} from "@/features/companion/CompanionHost";
import { readCompanionAccess } from "@/features/companion/access";
import { orAbsent } from "@/features/companion/lazy";
import { Dialog } from "@/shared/ui/Dialog";
import { useSettingsAccess } from "@/features/settings/navigation/SettingsAccessProvider";
import { visibleSettingsPages } from "@/features/settings/navigation/settings-pages";
import { resolveSettingsKey } from "@/features/settings/navigation/settings-nav";

const controls = vi.hoisted(() => ({
  has: true,
  mobile: false,
  push: vi.fn(),
  providers: 0,
}));
const settings = vi.hoisted(() => ({
  hasUnsavedChanges: false,
  draftState: "clean",
  saving: false,
  applying: false,
  toast: "",
  saveDraft: vi.fn(async () => true),
  setActiveSection: vi.fn(),
  applyCatalog: vi.fn(),
  discardDraft: vi.fn(),
}));
vi.mock("@/features/settings/store/SettingsStore", () => ({
  useSettings: () => settings,
}));
vi.mock("@/features/settings/store", () => {
  const Provider = ({ children }: { children: React.ReactNode }) => children;
  return {
    SettingsProvider: Provider,
    UiSettingsProvider: Provider,
    ModelCatalogProvider: Provider,
    SettingsDraftProvider: Provider,
  };
});
vi.mock("@/components/settings/SettingsNav", () => ({
  default: () => <button>section item</button>,
}));
vi.mock("@/components/settings/SettingsLoadStatusBanner", () => ({
  SettingsLoadStatusBanner: () => null,
}));
vi.mock("@/components/settings/SettingsTourOverlay", () => ({
  SettingsTourOverlay: () => null,
}));
vi.mock("next/navigation", () => ({
  usePathname: () => window.location.pathname,
  useSearchParams: () => new URLSearchParams(window.location.search),
  useRouter: () => ({ push: controls.push }),
}));
vi.mock("next/link", () => ({
  default: (props: React.ComponentProps<"a">) => <a {...props} />,
}));
vi.mock("next/image", () => ({
  default: () => <span data-testid="brand-image" />,
}));
vi.mock("react-i18next", () => ({
  useTranslation: () => ({ t: (key: string) => key }),
}));
vi.mock("@/hooks/useDevice", () => ({
  useDevice: () => ({ isMobile: controls.mobile }),
}));
vi.mock("@/lib/api", () => ({ apiFetch: vi.fn() }));
vi.mock("@/lib/auth", () => ({ fetchAuthStatus: vi.fn() }));
vi.mock("@/components/access/CapabilityAccessContext", () => ({
  CapabilityAccessProvider: ({ children }: { children: React.ReactNode }) => (
    <>{children}</>
  ),
  useCapabilityAccess: () => ({ has: () => controls.has }),
}));
vi.mock("@/components/sidebar/UtilitySidebar", () => ({
  default: () => <nav>utility</nav>,
}));
vi.mock("@/components/sidebar/WorkspaceSidebar", () => ({
  default: () => <nav>workspace</nav>,
}));
vi.mock("@/components/tasks/TaskBoardRuntime", () => ({
  default: ({ children }: { children: React.ReactNode }) => children,
}));
vi.mock("@/components/workspaces/WorkspaceRuntimeBoundary", () => ({
  WorkspaceRuntimeBoundary: ({ children }: { children: React.ReactNode }) =>
    children,
}));
vi.mock("@/context/ReadingContext", () => ({
  ReadingProvider: ({ children }: { children: React.ReactNode }) => children,
}));
vi.mock("@/features/chat", async () => {
  // The real adapter context, so the workspace child reads an actual runtime;
  // the provider count still proves there is exactly one.
  const { ChatStateAdapterProvider } =
    await import("@/features/chat/ChatStateAdapter");
  return {
    ChatRuntimeProvider: ({ children }: { children: React.ReactNode }) => {
      controls.providers++;
      return <ChatStateAdapterProvider>{children}</ChatStateAdapterProvider>;
    },
  };
});

let status: AuthStatus | null;
const native = (): AuthStatus => ({
  enabled: true,
  authenticated: true,
  user_id: "alice",
  role: "user",
});
const grant = (overrides: Record<string, unknown> = {}) => ({
  active: null,
  options: [
    {
      profile_id: "p",
      model_id: "m",
      profile_name: "Profile",
      model_name: "Model",
      model: "model",
      provider: "local",
      is_active_default: false,
    },
  ],
  companion: {
    principal: "user:alice",
    requestedWorkspace: "ws_a",
    workspace: "ws_a",
    writable: true,
    chatAllowed: true,
    learningRestricted: false,
    stt: null,
    tts: null,
    ...overrides,
  },
});
const reply = (value: unknown = grant(), code = 200) =>
  ({ ok: code === 200, status: code, json: async () => value }) as Response;
function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((r) => {
    resolve = r;
  });
  return { promise, resolve };
}
function location(path = "/memory?dt_workspace=ws_a") {
  window.history.replaceState({ next: "preserved" }, "", path);
}
const launcher = () => screen.queryByRole("button", { name: "companion.open" });
const shell = (mode: "workspace" | "utility" | "settings" = "utility") =>
  mode === "workspace" ? (
    <WorkspaceLayout>
      <p>page</p>
    </WorkspaceLayout>
  ) : mode === "settings" ? (
    <SettingsLayout>
      <NestedSettingsLayout>
        <p>page</p>
      </NestedSettingsLayout>
    </SettingsLayout>
  ) : (
    <UtilityLayout>
      <p>page</p>
    </UtilityLayout>
  );
beforeEach(() => {
  controls.has = true;
  controls.mobile = false;
  controls.providers = 0;
  controls.push.mockReset();
  settings.hasUnsavedChanges = false;
  settings.draftState = "clean";
  settings.toast = "";
  settings.saveDraft.mockClear();
  settings.applyCatalog.mockClear();
  settings.discardDraft.mockClear();
  HTMLElement.prototype.scrollTo = vi.fn();
  status = native();
  updateRecoveryPrincipal(status);
  location();
  vi.mocked(fetchAuthStatus)
    .mockReset()
    .mockImplementation(async () => {
      updateRecoveryPrincipal(status);
      return status;
    });
  vi.mocked(apiFetch).mockReset().mockResolvedValue(reply());
});
afterEach(() => {
  cleanup();
  updateRecoveryPrincipal(null);
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

it.each(["utility", "workspace", "settings"] as const)(
  "%s shell waits for authoritative grants before exposing its launcher",
  async (mode) => {
    location(
      mode === "workspace"
        ? "/chat?dt_workspace=ws_a"
        : mode === "settings"
          ? "/settings?dt_workspace=ws_a"
          : undefined,
    );
    const pending = deferred<Response>();
    vi.mocked(apiFetch).mockReturnValue(pending.promise);
    render(shell(mode));
    expect(launcher()).toBeNull();
    expect(screen.getByText("page")).toBeVisible();
    await act(async () => pending.resolve(reply()));
    await waitFor(() => expect(launcher()).toBeVisible());
    expect(controls.providers).toBe(mode === "workspace" ? 1 : 0);
  },
);
it("legacy mode needs resolved auth-off proof", async () => {
  status = { enabled: false, authenticated: false };
  updateRecoveryPrincipal(status);
  vi.mocked(apiFetch).mockResolvedValue(
    reply(grant({ principal: "single-user" })),
  );
  render(shell());
  await waitFor(() => expect(launcher()).toBeVisible());
});
it("closes Coworker while a saved review is open in guided mode", async () => {
  const summary = "/responsibilities?study_review=review-a&revision=1&dt_workspace=ws_a";
  location(summary);
  const { rerender } = render(<CompanionHost mode="handoff" />);
  await waitFor(() => expect(launcher()).toBeVisible());
  fireEvent.click(launcher()!);
  expect(await screen.findByRole("dialog")).toBeVisible();

  location(summary + "&guided=1");
  rerender(<CompanionHost mode="handoff" />);
  await waitFor(() => expect(launcher()).toBeNull());
  expect(screen.queryByRole("dialog")).toBeNull();

  location(summary);
  rerender(<CompanionHost mode="handoff" />);
  await waitFor(() => expect(launcher()).toBeVisible());
});
it("resolves an initially unknown principal from fresh auth without trusting optimistic shell state", async () => {
  updateRecoveryPrincipal(null);
  render(shell());
  expect(launcher()).toBeNull();
  await waitFor(() => expect(launcher()).toBeVisible());
  expect(fetchAuthStatus).toHaveBeenCalledWith({ force: true });
});
it("supports effect replay without losing its explicit open action", async () => {
  render(<React.StrictMode>{shell()}</React.StrictMode>);
  await waitFor(() => expect(launcher()).toBeVisible());
  fireEvent.click(launcher()!);
  await waitFor(() => expect(screen.getByRole("dialog")).toBeVisible());
});
it("opens a scoped anonymous handoff only after an explicit click", async () => {
  render(shell());
  await waitFor(() => expect(launcher()).toBeVisible());
  fireEvent.click(launcher()!);
  expect(await screen.findByRole("dialog")).toBeVisible();
  fireEvent.click(
    screen.getByRole("button", { name: "companion.openConversation" }),
  );
  await waitFor(() =>
    expect(controls.push).toHaveBeenCalledWith(
      "/chat?companion=open&dt_workspace=ws_a",
    ),
  );
  expect(controls.providers).toBe(0);
});

it.each([
  ["wrong owner", grant({ principal: "user:bob" })],
  ["wrong requested scope", grant({ requestedWorkspace: "ws_b" })],
  ["archived workspace", grant({ writable: false })],
  ["denied chat", grant({ chatAllowed: false })],
  ["unknown policy", grant({ learningRestricted: null })],
  ["invalid validator", grant({ stt: "not-a-validator" })],
  ["missing validator", grant({ tts: undefined })],
  ["null normalized scope", grant({ workspace: null })],
  ["zero models", { ...grant(), options: [] }],
  [
    "bad model",
    { ...grant(), options: [{ ...grant().options[0], model_id: null }] },
  ],
  [
    "implicit active model",
    { ...grant(), active: { profile_id: "unknown", model_id: "m" } },
  ],
] as const)(
  "withholds private children on %s despite optimistic capability defaults",
  async (_name, value) => {
    location("/chat?dt_workspace=ws_a");
    vi.mocked(apiFetch).mockResolvedValue(
      reply(value as ReturnType<typeof grant>),
    );
    render(
      <CompanionHost mode="workspace">
        <p>private editor</p>
      </CompanionHost>,
    );
    await waitFor(() => expect(apiFetch).toHaveBeenCalled());
    await act(async () => {});
    expect(launcher()).toBeNull();
    expect(screen.queryByText("private editor")).toBeNull();
  },
);
it.each(["network", "403", "unavailable auth"])(
  "fails closed on %s",
  async (kind) => {
    if (kind === "network")
      vi.mocked(apiFetch).mockRejectedValue(new Error("offline"));
    if (kind === "403")
      vi.mocked(apiFetch).mockResolvedValue(reply(grant(), 403));
    if (kind === "unavailable auth") status = null;
    render(shell());
    await act(async () => {});
    expect(launcher()).toBeNull();
  },
);
it("uses no-store explicitly scoped projection including empty and encoded raw scopes", async () => {
  for (const workspace of ["", "raw /+&é"]) {
    vi.mocked(apiFetch).mockResolvedValue(
      reply(grant({ requestedWorkspace: workspace, workspace: "" })),
    );
    const signal = new AbortController().signal;
    await readCompanionAccess(workspace, signal);
    const [url, options] = vi.mocked(apiFetch).mock.lastCall!;
    const parsed = new URL(String(url), window.location.origin);
    expect(parsed.searchParams.get("companion_workspace")).toBe(workspace);
    expect(parsed.searchParams.get("dt_workspace")).toBe(workspace);
    expect(options).toEqual({
      signal,
      cache: "no-store",
      skipAuthRedirect: true,
    });
  }
});
it("accepts native nullable optional model metadata while retaining strict voice null/hex checks", async () => {
  vi.mocked(apiFetch).mockResolvedValue(
    reply({
      ...grant(),
      options: [
        {
          ...grant().options[0],
          reasoning_effort: null,
          supported_reasoning_efforts: null,
        },
      ],
    } as unknown as ReturnType<typeof grant>),
  );
  render(shell());
  await waitFor(() => expect(launcher()).toBeVisible());
});
it.each([
  "/login",
  "/register",
  "/admin/users",
  "/handoff",
  "/session-handoff",
  "/chatty",
  "/public",
])("stays dark on excluded route %s", async (path) => {
  location(path + "?dt_workspace=ws_a");
  render(shell());
  await act(async () => {});
  expect(launcher()).toBeNull();
  expect(apiFetch).not.toHaveBeenCalled();
});
it.each([
  ["/chat", ["chat"], true],
  ["/chat/id", ["chat"], true],
  ["/learning/reading", ["chat", "reading"], true],
  ["/learning/reading/id", ["chat", "reading"], true],
  ["/learning/reading", ["reading"], false],
  ["/learning/reading", ["chat"], false],
  ["/learning/reading-other", ["chat", "reading"], false],
  ["/learning/mastery", ["chat", "reading"], false],
  ["/kanban", ["chat"], false],
  ["/settings", ["chat", "reading"], false],
  ["/memory", ["chat", "reading"], false],
] as const)(
  "learner route %s with surfaces %j has explicit eligibility %s",
  async (path, surfaces, allowed) => {
    status = {
      ...native(),
      learning_policy: {
        age_band: "13-15",
        locked_persona: "",
        allowed_capabilities: ["chat"],
        default_capability: "chat",
        allowed_surfaces: [...surfaces],
      },
    };
    vi.mocked(apiFetch).mockResolvedValue(
      reply(grant({ learningRestricted: true })),
    );
    location(path + "?dt_workspace=ws_a");
    render(shell("workspace"));
    await act(async () => {});
    if (allowed) await waitFor(() => expect(launcher()).toBeVisible());
    else expect(launcher()).toBeNull();
  },
);
it("withholds a route denied by its active capability without a second locked notice", async () => {
  controls.has = false;
  location("/chat?dt_workspace=ws_a");
  render(shell("workspace"));
  await act(async () => {});
  expect(launcher()).toBeNull();
  expect(screen.getAllByText("Feature locked")).toHaveLength(1);
});
it("retires A before B and rejects A's late grant even while B remains unresolved", async () => {
  const a = deferred<Response>();
  const b = deferred<Response>();
  vi.mocked(apiFetch).mockReturnValueOnce(a.promise).mockReturnValue(b.promise);
  render(shell());
  await waitFor(() => expect(apiFetch).toHaveBeenCalledTimes(1));
  const oldSignal = vi.mocked(apiFetch).mock.calls[0][1]?.signal;
  await act(async () => {
    status = null;
    updateRecoveryPrincipal(null);
  });
  expect(launcher()).toBeNull();
  expect(oldSignal?.aborted).toBe(true);
  await act(async () => {
    status = { ...native(), user_id: "bob" };
    updateRecoveryPrincipal(status);
  });
  await waitFor(() => expect(apiFetch).toHaveBeenCalledTimes(2));
  await act(async () => a.resolve(reply()));
  expect(launcher()).toBeNull();
  await act(async () => b.resolve(reply(grant({ principal: "user:bob" }))));
  await waitFor(() => expect(launcher()).toBeVisible());
});
it("rejects a late workspace grant and does not flash its private child on rerender", async () => {
  const a = deferred<Response>();
  const b = deferred<Response>();
  vi.mocked(apiFetch).mockReturnValueOnce(a.promise).mockReturnValue(b.promise);
  const view = render(shell());
  await waitFor(() => expect(apiFetch).toHaveBeenCalledTimes(1));
  location("/memory?dt_workspace=ws_b");
  view.rerender(shell());
  expect(launcher()).toBeNull();
  await act(async () => a.resolve(reply()));
  expect(launcher()).toBeNull();
  await act(async () =>
    b.resolve(reply(grant({ requestedWorkspace: "ws_b", workspace: "ws_b" }))),
  );
  await waitFor(() => expect(launcher()).toBeVisible());
});
it("hides during passive focus and revokes an open view on a changed policy", async () => {
  render(shell());
  await waitFor(() => expect(launcher()).toBeVisible());
  fireEvent.click(launcher()!);
  await screen.findByRole("dialog");
  const auth = deferred<AuthStatus | null>();
  vi.mocked(fetchAuthStatus).mockReturnValue(auth.promise);
  fireEvent.focus(window);
  expect(screen.queryByRole("dialog")).toBeNull();
  expect(launcher()).toBeNull();
  await act(async () =>
    auth.resolve({
      ...native(),
      learning_policy: {
        age_band: "13-15",
        locked_persona: "",
        allowed_capabilities: ["chat"],
        default_capability: "chat",
        allowed_surfaces: ["reading"],
      },
    }),
  );
  expect(launcher()).toBeNull();
});

function EditorProbe() {
  const host = useCompanionHost();
  const [draft, setDraft] = React.useState("");
  return (
    <>
      <input
        aria-label="draft"
        value={draft}
        onChange={(e) => setDraft(e.target.value)}
      />
      <output>{host.open ? "expanded" : "minimized"}</output>
      <button onClick={host.minimize}>minimize</button>
      <button
        onClick={() => {
          void host.verify();
        }}
      >
        verify
      </button>
    </>
  );
}
it("keeps a scoped editor during action verification and rejects the effect until proof returns", async () => {
  location("/chat?dt_workspace=ws_a");
  render(
    <CompanionHost mode="workspace">
      <EditorProbe />
    </CompanionHost>,
  );
  await screen.findByRole("textbox", { name: "draft" });
  fireEvent.change(screen.getByRole("textbox"), { target: { value: "typed" } });
  const pending = deferred<Response>();
  vi.mocked(apiFetch).mockReturnValue(pending.promise);
  fireEvent.click(launcher()!);
  await waitFor(() => expect(apiFetch).toHaveBeenCalledTimes(2));
  expect(screen.getByRole("textbox")).toHaveValue("typed");
  expect(screen.getByText("minimized")).toBeVisible();
  expect(launcher()).toBeDisabled();
  await act(async () => pending.resolve(reply()));
  expect(screen.getByText("expanded")).toBeVisible();
  expect(screen.getByRole("textbox")).toHaveValue("typed");
  fireEvent.click(screen.getByRole("button", { name: "minimize" }));
  expect(screen.getByRole("textbox")).toHaveValue("typed");
});
it("a changed selection refuses the captured open action and actual denial retires the editor", async () => {
  location("/chat?dt_workspace=ws_a");
  render(
    <CompanionHost mode="workspace">
      <EditorProbe />
    </CompanionHost>,
  );
  await screen.findByRole("textbox");
  vi.mocked(apiFetch).mockResolvedValue(
    reply({ ...grant(), active: { profile_id: "p", model_id: "m" } }),
  );
  fireEvent.click(launcher()!);
  await waitFor(() => expect(launcher()).not.toBeDisabled());
  expect(screen.getByText("minimized")).toBeVisible();
  vi.mocked(apiFetch).mockResolvedValue(reply(grant({ writable: false })));
  fireEvent.click(launcher()!);
  await waitFor(() => expect(screen.queryByRole("textbox")).toBeNull());
});
it("guards physical clicks and late completion after a location changes without a React render", async () => {
  render(shell());
  await waitFor(() => expect(launcher()).toBeVisible());
  const oldButton = launcher()!;
  location("/admin/users?dt_workspace=ws_a");
  fireEvent.click(oldButton);
  await act(async () => {});
  expect(screen.queryByRole("dialog")).toBeNull();
  expect(apiFetch).toHaveBeenCalledTimes(1);
});
it("does not consume workspace presentation hints before the qualified C5 runtime bridge", async () => {
  location("/chat?companion=open&other=preserved&dt_workspace=ws_a");
  render(shell("workspace"));
  await waitFor(() => expect(launcher()).toBeVisible());
  expect(window.location.search).toContain("companion=open");
  expect(window.history.state).toEqual({ next: "preserved" });
  expect(screen.queryByRole("dialog")).toBeNull();
  expect(controls.push).not.toHaveBeenCalled();
});
it("removes the floating host while the drawer is open and restores it after close", async () => {
  controls.mobile = true;
  render(shell());
  await waitFor(() => expect(launcher()).toBeVisible());
  fireEvent.click(screen.getByRole("button", { name: "Open navigation" }));
  expect(launcher()).toBeNull();
  fireEvent.keyDown(window, { key: "Escape" });
  await waitFor(() => expect(launcher()).toBeVisible());
});
it("withholds the launcher behind another modal", async () => {
  render(shell());
  await waitFor(() => expect(launcher()).toBeVisible());
  const modal = document.createElement("div");
  modal.setAttribute("role", "dialog");
  modal.setAttribute("aria-modal", "true");
  await act(async () => document.body.appendChild(modal));
  expect(launcher()).toBeNull();
  await act(async () => modal.remove());
  await waitFor(() => expect(launcher()).toBeVisible());
});
it("restores keyboard focus to its launcher after Escape closes the handoff dialog", async () => {
  render(shell());
  await waitFor(() => expect(launcher()).toBeVisible());
  launcher()!.focus();
  await act(async () => { fireEvent.click(launcher()!); });
  await screen.findByRole("dialog");
  fireEvent.keyDown(window, { key: "Escape" });
  await waitFor(() => expect(launcher()).toHaveFocus());
});
it("mount/focus/open/close never start mic, voice, chat, canonical writes, streams or persistence", async () => {
  const mic = vi.fn();
  Object.defineProperty(navigator, "mediaDevices", {
    configurable: true,
    value: { getUserMedia: mic },
  });
  const source = vi.fn();
  const socket = vi.fn();
  const audio = vi.fn();
  vi.stubGlobal("EventSource", source);
  vi.stubGlobal("WebSocket", socket);
  vi.stubGlobal("Audio", audio);
  const storage = vi.spyOn(Storage.prototype, "setItem");
  render(shell());
  await waitFor(() => expect(launcher()).toBeVisible());
  fireEvent.focus(window);
  await waitFor(() => expect(launcher()).toBeVisible());
  await act(async () => { fireEvent.click(launcher()!); });
  await screen.findByRole("dialog");
  fireEvent.keyDown(window, { key: "Escape" });
  await waitFor(() => expect(launcher()).toBeVisible());
  expect(mic).not.toHaveBeenCalled();
  expect(source).not.toHaveBeenCalled();
  expect(socket).not.toHaveBeenCalled();
  expect(audio).not.toHaveBeenCalled();
  expect(storage).not.toHaveBeenCalled();
  for (const [url, options] of vi.mocked(apiFetch).mock.calls) {
    expect(String(url)).toContain(
      "/api/settings/llm-options?companion_workspace=",
    );
    expect(options?.method ?? "GET").toBe("GET");
  }
});

it("SettingsMain renders an optional flow slot after its wrapping toolbar", () => {
  settings.draftState = "unsaved";
  const { container } = render(
    <SettingsMain floating={<button>float fixture</button>}>
      <p>settings page</p>
    </SettingsMain>,
  );
  const rail = screen.getByRole("button", {
    name: "float fixture",
  }).parentElement!;
  const toolbar = screen
    .getByRole("button", { name: "Apply changes" })
    .closest('[data-tour="tour-actions"]')!;
  expect(rail.parentElement).toBe(toolbar.parentElement);
  expect(
    toolbar.compareDocumentPosition(rail) & Node.DOCUMENT_POSITION_FOLLOWING,
  ).toBeTruthy();
  expect(container.querySelectorAll("[data-settings-shell]")).toHaveLength(1);
});
it("SettingsMain no-slot keeps its toolbar and return navigation without a rail", () => {
  settings.draftState = "unsaved";
  const { container } = render(
    <SettingsMain>
      <p>settings page</p>
    </SettingsMain>,
  );
  expect(container.querySelector("[data-companion-rail]")).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "Apply changes" }));
  expect(settings.applyCatalog).toHaveBeenCalledOnce();
  fireEvent.click(screen.getAllByRole("button", { name: "Back to app" })[0]);
  expect(controls.push).toHaveBeenCalledWith("/");
});
it.each(["sections", "leave"] as const)(
  "Settings owned %s modal immediately removes the host and retires pending handoff",
  async (kind) => {
    location("/settings/general?dt_workspace=ws_a");
    settings.hasUnsavedChanges = kind === "leave";
    render(shell("settings"));
    await waitFor(() => expect(launcher()).toBeVisible());
    fireEvent.click(launcher()!);
    await screen.findByRole("dialog", { name: "companion.name" });
    const pending = deferred<Response>();
    vi.mocked(apiFetch).mockReturnValue(pending.promise);
    fireEvent.click(
      screen.getByRole("button", { name: "companion.openConversation" }),
    );
    await waitFor(() => expect(apiFetch).toHaveBeenCalledTimes(3));
    const trigger =
      kind === "sections"
        ? screen.getByRole("button", { name: "Settings sections" })
        : screen.getAllByRole("button", { name: "Back to app" })[0];
    act(() => trigger.focus());
    fireEvent.click(trigger);
    expect(launcher()).toBeNull();
    expect(screen.queryByRole("dialog", { name: "companion.name" })).toBeNull();
    const title = kind === "sections" ? "Settings" : "Keep your changes?";
    const modal = screen.getByRole("dialog", { name: title });
    expect(modal).toBeVisible();
    await waitFor(() =>
      expect(modal).toContainElement(document.activeElement as HTMLElement),
    );
    await act(async () => pending.resolve(reply()));
    expect(controls.push).not.toHaveBeenCalled();
    fireEvent.keyDown(modal, { key: "Escape" });
    await waitFor(() => expect(launcher()).toBeVisible());
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(trigger).toHaveFocus();
  },
);
it("actual Settings group and nested shell keep denied host content dark without duplicate notices", async () => {
  location("/settings/general?dt_workspace=ws_a");
  vi.mocked(apiFetch).mockResolvedValue(reply(grant({ writable: false })));
  const { container } = render(shell("settings"));
  await act(async () => {});
  expect(launcher()).toBeNull();
  expect(screen.getByText("page")).toBeVisible();
  expect(screen.queryByText("Feature locked")).toBeNull();
  expect(container.querySelectorAll("[data-settings-shell]")).toHaveLength(1);
  expect(
    container.querySelector("[data-companion-rail]"),
  ).toBeEmptyDOMElement();
  expect(container.querySelector("[data-companion-rail]")).toHaveClass(
    "empty:hidden",
  );
  expect(controls.providers).toBe(0);
});

function SectionVisibility({ section }: { section: string }) {
  const owner = useSettingsAccess();
  if (!owner.resolved) return <p>settings pending</p>;
  return (
    <p>
      {visibleSettingsPages(owner).some(
        (page) => page.key === resolveSettingsKey(section),
      )
        ? "settings allowed"
        : "settings unavailable"}
    </p>
  );
}
function settingsSection(section: string) {
  return (
    <SettingsLayout>
      <NestedSettingsLayout>
        <SectionVisibility section={section} />
      </NestedSettingsLayout>
    </SettingsLayout>
  );
}
it.each([
  ["attachments", false, false],
  ["attachments", true, true],
  ["general", false, true],
  ["unknown-section", true, false],
] as const)(
  "uses native Settings visibility for %s with admin=%s",
  async (section, admin, allowed) => {
    status = { ...native(), is_admin: admin, role: admin ? "admin" : "user" };
    location(`/settings/${section}?dt_workspace=ws_a`);
    render(settingsSection(section));
    await screen.findByText(
      allowed ? "settings allowed" : "settings unavailable",
    );
    await act(async () => {});
    if (allowed) await waitFor(() => expect(launcher()).toBeVisible());
    else expect(launcher()).toBeNull();
  },
);
it.each([false, true])(
  "withholds Settings until its actual owner resolves, then admin=%s",
  async (admin) => {
    const owner = deferred<AuthStatus | null>();
    status = { ...native(), is_admin: admin, role: admin ? "admin" : "user" };
    vi.mocked(fetchAuthStatus).mockImplementation(async (options) =>
      options?.force ? status : owner.promise,
    );
    location("/settings/attachments?dt_workspace=ws_a");
    render(settingsSection("attachments"));
    expect(screen.getByText("settings pending")).toBeVisible();
    await act(async () => {});
    expect(launcher()).toBeNull();
    await act(async () => owner.resolve(status));
    await screen.findByText(
      admin ? "settings allowed" : "settings unavailable",
    );
    if (admin) await waitFor(() => expect(launcher()).toBeVisible());
    else expect(launcher()).toBeNull();
  },
);
it("rechecks fresh Settings visibility even when its persistent owner still allows the section", async () => {
  status = { ...native(), is_admin: true, role: "admin" };
  location("/settings/attachments?dt_workspace=ws_a");
  render(settingsSection("attachments"));
  await waitFor(() => expect(launcher()).toBeVisible());
  status = native();
  fireEvent.focus(window);
  await act(async () => {});
  expect(screen.getByText("settings allowed")).toBeVisible();
  expect(launcher()).toBeNull();
});
it("keeps utility-owned Settings progress eligible without a standalone Settings owner", async () => {
  location("/settings/progress?dt_workspace=ws_a");
  render(shell("utility"));
  await waitFor(() => expect(launcher()).toBeVisible());
});

let capturedVerifier: (() => Promise<unknown>) | undefined;
function CaptureVerifier() {
  const host = useCompanionHost();
  React.useLayoutEffect(() => {
    capturedVerifier = host.verify;
  }, [host.verify]);
  return <p>editor {host.auth.userId}</p>;
}
// A refocus that returns the same proof keeps the view and its verifier (see
// the refocus tests at the end of this file); one that returns a different
// proof rebuilds the view and retires the old verifier.
it.each(["replacement", "denial-regrant", "changed-proof-recheck"])(
  "rejects a retired verifier before any request after %s",
  async (boundary) => {
    location("/chat?dt_workspace=ws_a");
    const view = render(
      <CompanionHost mode="workspace">
        <CaptureVerifier />
      </CompanionHost>,
    );
    await screen.findByText("editor alice");
    const retired = capturedVerifier!;
    if (boundary === "replacement") {
      status = { ...native(), user_id: "bob" };
      vi.mocked(apiFetch).mockResolvedValue(
        reply(grant({ principal: "user:bob" })),
      );
      await act(async () => updateRecoveryPrincipal(status));
      await screen.findByText("editor bob");
    } else {
      if (boundary === "denial-regrant") {
        vi.mocked(apiFetch).mockResolvedValue(reply(grant(), 403));
        fireEvent.focus(window);
        await waitFor(() =>
          expect(screen.queryByText("editor alice")).toBeNull(),
        );
        await act(async () => {});
        vi.mocked(apiFetch).mockResolvedValue(reply());
      } else {
        vi.mocked(apiFetch).mockResolvedValue(
          reply({ ...grant(), active: { profile_id: "p", model_id: "m" } }),
        );
      }
      const before = capturedVerifier;
      fireEvent.focus(window);
      await screen.findByText("editor alice");
      await waitFor(() => expect(capturedVerifier).not.toBe(before));
    }
    const authReads = vi.mocked(fetchAuthStatus).mock.calls.length;
    const grantReads = vi.mocked(apiFetch).mock.calls.length;
    let result: unknown;
    await act(async () => {
      result = await retired();
    });
    expect(result).toBeNull();
    expect(fetchAuthStatus).toHaveBeenCalledTimes(authReads);
    expect(apiFetch).toHaveBeenCalledTimes(grantReads);
    await act(async () => {
      result = await capturedVerifier!();
    });
    expect(result).not.toBeNull();
    const activeSuccessor = capturedVerifier!;
    const readsBeforeUnmount = vi.mocked(apiFetch).mock.calls.length;
    const authBeforeUnmount = vi.mocked(fetchAuthStatus).mock.calls.length;
    view.unmount();
    await act(async () => {
      result = await activeSuccessor();
    });
    expect(result).toBeNull();
    expect(apiFetch).toHaveBeenCalledTimes(readsBeforeUnmount);
    expect(fetchAuthStatus).toHaveBeenCalledTimes(authBeforeUnmount);
  },
);

function ForeignModal() {
  return (
    <Dialog open title="foreign modal" onClose={() => {}}>
      <button data-autofocus>foreign focus</button>
    </Dialog>
  );
}
it.each([
  ["open", false],
  ["handoff", false],
  ["open", true],
  ["handoff", true],
] as const)(
  "retires a deferred %s when a foreign modal arrives (removed before completion=%s)",
  async (action, removeBeforeCompletion) => {
    const view = render(<>{shell()}</>);
    await waitFor(() => expect(launcher()).toBeVisible());
    if (action === "handoff") {
      fireEvent.click(launcher()!);
      await screen.findByRole("dialog", { name: "companion.name" });
    }
    const pending = deferred<Response>();
    vi.mocked(apiFetch).mockReturnValue(pending.promise);
    fireEvent.click(
      action === "open"
        ? launcher()!
        : screen.getByRole("button", { name: "companion.openConversation" }),
    );
    await waitFor(() =>
      expect(apiFetch).toHaveBeenCalledTimes(action === "open" ? 2 : 3),
    );
    view.rerender(
      <>
        {shell()}
        <ForeignModal />
      </>,
    );
    await waitFor(() =>
      expect(
        screen.getByRole("button", { name: "foreign focus" }),
      ).toHaveFocus(),
    );
    if (removeBeforeCompletion) {
      view.rerender(<>{shell()}</>);
      await waitFor(() => expect(launcher()).toBeVisible());
    }
    await act(async () => pending.resolve(reply()));
    expect(screen.queryByRole("dialog", { name: "companion.name" })).toBeNull();
    expect(controls.push).not.toHaveBeenCalled();
    if (!removeBeforeCompletion)
      expect(
        screen.getByRole("button", { name: "foreign focus" }),
      ).toHaveFocus();
  },
);
it("minimizes an already open companion for a foreign modal without reopening afterward", async () => {
  const view = render(<>{shell()}</>);
  await waitFor(() => expect(launcher()).toBeVisible());
  fireEvent.click(launcher()!);
  await screen.findByRole("dialog", { name: "companion.name" });
  view.rerender(
    <>
      {shell()}
      <ForeignModal />
    </>,
  );
  await waitFor(() =>
    expect(screen.queryByRole("dialog", { name: "companion.name" })).toBeNull(),
  );
  await waitFor(() =>
    expect(screen.getByRole("button", { name: "foreign focus" })).toHaveFocus(),
  );
  view.rerender(<>{shell()}</>);
  await waitFor(() => expect(launcher()).toBeVisible());
  expect(screen.queryByRole("dialog")).toBeNull();
});
it("blocks activation synchronously before the foreign-modal observer runs", async () => {
  render(shell());
  await waitFor(() => expect(launcher()).toBeVisible());
  const trigger = launcher()!;
  const modal = document.createElement("div");
  modal.setAttribute("role", "dialog");
  modal.setAttribute("aria-modal", "true");
  try {
    await act(async () => {
      document.body.appendChild(modal);
      fireEvent.click(trigger);
    });
    expect(apiFetch).toHaveBeenCalledTimes(1);
  } finally {
    await act(async () => modal.remove());
  }
});
function OwnedPortal() {
  const host = useCompanionHost();
  return createPortal(
    <div data-companion-dialog-owner={host.dialogOwner}>
      <Dialog open={host.open} title="owned portal" onClose={host.minimize}>
        <p>workspace presentation</p>
      </Dialog>
    </div>,
    document.body,
  );
}
it("recognizes a locally owned portalled workspace dialog", async () => {
  location("/chat?dt_workspace=ws_a");
  render(
    <CompanionHost mode="workspace">
      <OwnedPortal />
    </CompanionHost>,
  );
  await waitFor(() => expect(launcher()).toBeVisible());
  fireEvent.click(launcher()!);
  await screen.findByRole("dialog", { name: "owned portal" });
  await act(async () => {});
  expect(screen.getByRole("dialog", { name: "owned portal" })).toBeVisible();
  fireEvent.keyDown(window, { key: "Escape" });
  await waitFor(() => expect(launcher()).toBeVisible());
});
it("yields an owned workspace portal to a foreign modal without reopening it", async () => {
  location("/chat?dt_workspace=ws_a");
  const content = (
    <CompanionHost mode="workspace">
      <OwnedPortal />
    </CompanionHost>
  );
  const view = render(<>{content}</>);
  await waitFor(() => expect(launcher()).toBeVisible());
  fireEvent.click(launcher()!);
  await screen.findByRole("dialog", { name: "owned portal" });
  view.rerender(
    <>
      {content}
      <ForeignModal />
    </>,
  );
  await waitFor(() =>
    expect(screen.queryByRole("dialog", { name: "owned portal" })).toBeNull(),
  );
  await waitFor(() =>
    expect(screen.getByRole("button", { name: "foreign focus" })).toHaveFocus(),
  );
  view.rerender(<>{content}</>);
  await waitFor(() => expect(launcher()).toBeVisible());
  expect(screen.queryByRole("dialog")).toBeNull();
});
it("keeps an equal decoded proof stable when JSON object members are reordered", async () => {
  render(shell());
  await waitFor(() => expect(launcher()).toBeVisible());
  const original = grant();
  const reverse = (value: Record<string, unknown>) =>
    Object.fromEntries(Object.entries(value).reverse());
  vi.mocked(apiFetch).mockResolvedValue(
    reply({
      options: original.options.map(reverse),
      companion: reverse(original.companion),
      active: null,
    }),
  );
  fireEvent.click(launcher()!);
  await waitFor(() =>
    expect(
      screen.getByRole("dialog", { name: "companion.name" }),
    ).toBeVisible(),
  );
});
it("rejects contradictory nonempty normalized workspace while accepting trim and empty general normalization", async () => {
  vi.mocked(apiFetch).mockResolvedValue(reply(grant({ workspace: "ws_b" })));
  await expect(
    readCompanionAccess("ws_a", new AbortController().signal),
  ).rejects.toThrow();
  for (const workspace of ["ws_a", ""]) {
    vi.mocked(apiFetch).mockResolvedValue(
      reply(grant({ requestedWorkspace: " ws_a ", workspace })),
    );
    await expect(
      readCompanionAccess(" ws_a ", new AbortController().signal),
    ).resolves.toBeTruthy();
  }
});

it("opens one workspace dialog with an explicit conversation fallback before the chat page selects its draft", async () => {
  location("/chat?dt_workspace=ws_a");
  render(shell("workspace"));
  await waitFor(() => expect(launcher()).toBeVisible());
  fireEvent.click(launcher()!);
  const dialog = await screen.findByRole("dialog");
  expect(dialog.closest("[data-companion-dialog-owner]")).toBeTruthy();
  expect(screen.getByRole("link", { name: "Open conversation" })).toBeVisible();
  expect(screen.queryByRole("textbox")).toBeNull();
});

it("repeats the access read while the server answers busy and shows the launcher once it answers", async () => {
  vi.mocked(apiFetch)
    .mockReset()
    .mockResolvedValueOnce(reply({}, 503))
    .mockResolvedValue(reply());
  render(shell());
  expect(launcher()).toBeNull();
  await waitFor(() => expect(launcher()).toBeVisible(), { timeout: 3000 });
  expect(vi.mocked(apiFetch)).toHaveBeenCalledTimes(2);
});
it("stops after two repeats of a busy answer and fails closed", async () => {
  vi.useFakeTimers();
  try {
    vi.mocked(apiFetch).mockReset().mockResolvedValue(reply({}, 503));
    const read = readCompanionAccess("ws_a", new AbortController().signal);
    const settled = expect(read).rejects.toThrow(
      "Companion access unavailable",
    );
    await vi.advanceTimersByTimeAsync(299);
    expect(vi.mocked(apiFetch)).toHaveBeenCalledTimes(1);
    await vi.advanceTimersByTimeAsync(1);
    expect(vi.mocked(apiFetch)).toHaveBeenCalledTimes(2);
    await vi.advanceTimersByTimeAsync(1000);
    expect(vi.mocked(apiFetch)).toHaveBeenCalledTimes(3);
    await settled;
    await vi.advanceTimersByTimeAsync(5000);
    expect(vi.mocked(apiFetch)).toHaveBeenCalledTimes(3);
  } finally {
    vi.useRealTimers();
  }
});
it.each([401, 403, 404, 500, 502])(
  "does not repeat a %s answer",
  async (code) => {
    vi.useFakeTimers();
    try {
      vi.mocked(apiFetch).mockReset().mockResolvedValue(reply({}, code));
      await expect(
        readCompanionAccess("ws_a", new AbortController().signal),
      ).rejects.toThrow("Companion access unavailable");
      await vi.advanceTimersByTimeAsync(5000);
      expect(vi.mocked(apiFetch)).toHaveBeenCalledTimes(1);
    } finally {
      vi.useRealTimers();
    }
  },
);
it("abandons the busy wait as soon as the read is aborted", async () => {
  vi.useFakeTimers();
  try {
    vi.mocked(apiFetch).mockReset().mockResolvedValue(reply({}, 503));
    const controller = new AbortController();
    const settled = expect(
      readCompanionAccess("ws_a", controller.signal),
    ).rejects.toThrow("Companion access aborted");
    await vi.advanceTimersByTimeAsync(100);
    controller.abort();
    await settled;
    await vi.advanceTimersByTimeAsync(5000);
    expect(vi.mocked(apiFetch)).toHaveBeenCalledTimes(1);
  } finally {
    vi.useRealTimers();
  }
});

function openProbe() {
  location("/chat?dt_workspace=ws_a");
  return render(
    <CompanionHost mode="workspace">
      <EditorProbe />
    </CompanionHost>,
  );
}
async function typeAndOpen() {
  await screen.findByRole("textbox", { name: "draft" });
  fireEvent.change(screen.getByRole("textbox"), { target: { value: "typed" } });
  fireEvent.click(launcher()!);
  await waitFor(() => expect(screen.getByText("expanded")).toBeVisible());
}
it("keeps the open view and its typed draft through a refocus recheck that returns the same proof, hidden meanwhile", async () => {
  openProbe();
  await typeAndOpen();
  const input = screen.getByRole("textbox");
  const pending = deferred<Response>();
  vi.mocked(apiFetch).mockReturnValue(pending.promise);
  fireEvent.focus(window);
  // Nothing private is shown or reachable while the recheck is pending...
  expect(screen.queryByRole("textbox")).toBeNull();
  expect(screen.queryByRole("button", { name: "minimize" })).toBeNull();
  expect(input.closest("[hidden]")).not.toBeNull();
  expect(input.closest("[inert]")).not.toBeNull();
  // ...but the same view is still mounted with what was typed.
  expect(input.isConnected).toBe(true);
  await act(async () => pending.resolve(reply()));
  expect(screen.getByRole("textbox")).toBe(input);
  expect(input).toHaveValue("typed");
  expect(screen.getByText("expanded")).toBeVisible();
  expect(input.closest("[hidden]")).toBeNull();
});
it("keeps the view through a return to the tab as well", async () => {
  openProbe();
  await typeAndOpen();
  const input = screen.getByRole("textbox");
  fireEvent(document, new Event("visibilitychange"));
  await waitFor(() => expect(screen.getByRole("textbox")).toBe(input));
  expect(input).toHaveValue("typed");
  expect(screen.getByText("expanded")).toBeVisible();
});
it("refuses a captured action while the recheck is pending and allows it again afterwards", async () => {
  openProbe();
  await typeAndOpen();
  const verifyButton = screen.getByRole("button", { name: "verify" });
  const pending = deferred<Response>();
  vi.mocked(apiFetch).mockReturnValue(pending.promise);
  fireEvent.focus(window);
  await waitFor(() => expect(verifyButton.closest("[hidden]")).not.toBeNull());
  await act(async () => {});
  const during = vi.mocked(apiFetch).mock.calls.length;
  fireEvent.click(verifyButton);
  await act(async () => {});
  expect(vi.mocked(apiFetch)).toHaveBeenCalledTimes(during);
  vi.mocked(apiFetch).mockResolvedValue(reply());
  await act(async () => pending.resolve(reply()));
  fireEvent.click(screen.getByRole("button", { name: "verify" }));
  await waitFor(() =>
    expect(vi.mocked(apiFetch)).toHaveBeenCalledTimes(during + 1),
  );
  expect(screen.getByRole("textbox")).toHaveValue("typed");
});
it("rebuilds the view from scratch when the recheck returns a different proof for the same owner", async () => {
  openProbe();
  await typeAndOpen();
  const input = screen.getByRole("textbox");
  vi.mocked(apiFetch).mockResolvedValue(
    reply({ ...grant(), active: { profile_id: "p", model_id: "m" } }),
  );
  fireEvent.focus(window);
  await waitFor(() => expect(input.isConnected).toBe(false));
  expect(await screen.findByRole("textbox")).toHaveValue("");
  expect(screen.getByText("minimized")).toBeVisible();
});
it("retires the view and its draft when the recheck is denied", async () => {
  openProbe();
  await typeAndOpen();
  const input = screen.getByRole("textbox");
  vi.mocked(apiFetch).mockResolvedValue(reply(grant({ writable: false })));
  fireEvent.focus(window);
  await waitFor(() => expect(input.isConnected).toBe(false));
  expect(screen.queryByRole("textbox")).toBeNull();
  expect(launcher()).toBeNull();
});
it("retires the view when the account changes during a pending recheck", async () => {
  openProbe();
  await typeAndOpen();
  const input = screen.getByRole("textbox");
  const pending = deferred<Response>();
  vi.mocked(apiFetch).mockReturnValue(pending.promise);
  fireEvent.focus(window);
  status = { ...native(), user_id: "bob", username: "bob" };
  act(() => updateRecoveryPrincipal(status));
  await waitFor(() => expect(input.isConnected).toBe(false));
  await act(async () => pending.resolve(reply()));
  expect(screen.queryByDisplayValue("typed")).toBeNull();
});
it("a companion whose code fails to load is simply absent", async () => {
  const Loaded = () => <p>loaded</p>;
  await expect(orAbsent(Promise.resolve(Loaded))).resolves.toBe(Loaded);
  const Fallback = await orAbsent<React.ComponentType>(
    Promise.reject(new Error("chunk load failed")),
  );
  const { container } = render(<Fallback />);
  expect(container).toBeEmptyDOMElement();
});

it("offers the conversation instead of vanishing when the panel's code could not load", async () => {
  location("/memory?dt_workspace=ws_a");
  render(
    <CompanionHost mode="workspace">
      <ConversationUnavailable />
    </CompanionHost>,
  );
  await waitFor(() => expect(launcher()).toBeVisible());
  fireEvent.click(launcher()!);
  const dialog = await screen.findByRole("dialog");
  expect(dialog.closest("[data-companion-dialog-owner]")).toBeTruthy();
  fireEvent.click(
    screen.getByRole("button", { name: "companion.openConversation" }),
  );
  expect(controls.push).toHaveBeenCalledWith("/chat?dt_workspace=ws_a");
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
});
it("retires the view when the refocus recheck cannot read auth status, which clears the identity app-wide", async () => {
  openProbe();
  await typeAndOpen();
  const input = screen.getByRole("textbox");
  vi.mocked(fetchAuthStatus).mockImplementation(async () => {
    updateRecoveryPrincipal(null);
    return null;
  });
  fireEvent.focus(window);
  await waitFor(() => expect(input.isConnected).toBe(false));
  expect(screen.queryByDisplayValue("typed")).toBeNull();
});
it("keeps the open conversation path in the fallback's Open conversation", async () => {
  location("/chat/s-1?dt_workspace=ws_a");
  render(
    <CompanionHost mode="workspace">
      <ConversationUnavailable />
    </CompanionHost>,
  );
  await waitFor(() => expect(launcher()).toBeVisible());
  fireEvent.click(launcher()!);
  await screen.findByRole("dialog");
  fireEvent.click(
    screen.getByRole("button", { name: "companion.openConversation" }),
  );
  expect(controls.push).toHaveBeenCalledWith("/chat/s-1?dt_workspace=ws_a");
});
