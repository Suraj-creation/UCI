import React from "react";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { SidebarNav } from "@/components/sidebar/SidebarNav";
import { availability, owner } from "./fixtures/responsibilities";
import {
  readNavLayout,
  writeNavLayout,
  resolveNavLayout,
} from "@/lib/sidebar-layout";
import {
  PRIMARY_NAV_HREFS,
  PRIMARY_NAV,
  DEFAULT_COLLAPSED_NAV,
  SECONDARY_NAV,
} from "@/components/sidebar/nav-entries";

const rollout = vi.hoisted(() => ({ available: false }));
const nativeAuth = vi.hoisted(() => ({
  enabled: true,
  authenticated: true,
  isAdmin: false,
  userId: "alice",
  statusAvailable: true,
  loading: false,
  learningPolicy: null,
}));
vi.mock("@/features/responsibilities/useAvailability", () => ({
  useAvailability: () => ({
    qualified: rollout.available
      ? { availability, owner, current: () => true }
      : null,
    status: rollout.available ? "ready" : "off",
    retry: vi.fn(),
  }),
}));
vi.mock("@/hooks/useAuthStatus", () => ({
  useAuthStatus: () => nativeAuth,
}));
vi.mock("next/navigation", () => ({
  usePathname: () => "/chat",
  useSearchParams: () => new URLSearchParams(window.location.search),
}));
vi.mock("next/link", () => ({
  default: ({
    prefetch,
    ...props
  }: React.ComponentProps<"a"> & { prefetch?: boolean }) => (
    <a {...props} data-prefetch={String(prefetch)} />
  ),
}));
vi.mock("react-i18next", () => ({
  useTranslation: () => ({ t: (key: string) => key }),
}));
let previousUrl: string;
beforeEach(() => {
  previousUrl = window.location.href;
  window.history.replaceState(null, "", "/chat?dt_workspace=ws_test");
  localStorage.clear();
  rollout.available = false;
});
afterEach(() => {
  cleanup();
  window.history.replaceState(null, "", previousUrl);
  expect(window.location.href).toBe(previousUrl);
});

it("new profiles see five primary entries and two folded features", () => {
  expect(readNavLayout()).toBeNull();
  const resolved = resolveNavLayout(
    PRIMARY_NAV_HREFS.filter(href => href !== "/responsibilities"),
    readNavLayout(),
    DEFAULT_COLLAPSED_NAV
  );
  expect(resolved.visible).toEqual([
    "/chat",
    "/partners",
    "/learning",
    "/space",
    "/kanban",
  ]);
  expect(resolved.collapsed).toEqual(["/co-writer", "/agents"]);
  expect(resolved.customized).toBe(false);
  expect(SECONDARY_NAV.map(item => item.href)).toEqual(["/settings"]);
});

it("eligible new profiles see Responsibilities after Task Board without an LLM requirement", () => {
  const resolved = resolveNavLayout(
    PRIMARY_NAV_HREFS,
    null,
    DEFAULT_COLLAPSED_NAV
  );
  expect(resolved.visible).toEqual([
    "/chat",
    "/partners",
    "/learning",
    "/space",
    "/kanban",
    "/responsibilities",
  ]);
  expect(resolved.collapsed).toEqual(["/co-writer", "/agents"]);
  expect(
    PRIMARY_NAV.find(entry => entry.href === "/responsibilities")?.requires
  ).toBeUndefined();
});

it("a later available feature rejoins a saved custom order next to its shipped neighbor", async () => {
  expect(window.location.pathname).toBe("/chat");
  expect(owner.principal).toBe("user:" + nativeAuth.userId);
  expect(availability.principal_id).toBe(nativeAuth.userId);
  expect(availability.workspace_id).toBe(owner.workspace);
  expect(new URLSearchParams(window.location.search).get("dt_workspace")).toBe(
    owner.workspace
  );
  const order = [
    "/space",
    "/chat",
    "/kanban",
    "/partners",
    "/learning",
    "/co-writer",
    "/agents",
  ];
  writeNavLayout({ order, collapsed: ["/partners", "/agents"] });
  const props = { collapsed: false, onHomeClick: vi.fn(), onNavigate: vi.fn() };
  const view = render(<SidebarNav {...props} />);
  expect(
    screen.queryByRole("link", { name: "responsibilities.title" })
  ).toBeNull();
  expect(readNavLayout()).toEqual({
    order,
    collapsed: ["/partners", "/agents"],
  });
  rollout.available = true;
  view.rerender(<SidebarNav {...props} />);
  await waitFor(() =>
    expect(
      screen.getByRole("link", { name: "responsibilities.title" })
    ).toBeVisible()
  );
  const links = screen
    .getAllByRole("link")
    .map(link => link.getAttribute("href"));
  expect(
    screen.getByRole("link", { name: "responsibilities.title" })
  ).toHaveAttribute("href", "/responsibilities?dt_workspace=ws_test");
  expect(links.indexOf("/responsibilities?dt_workspace=ws_test")).toBe(
    links.indexOf("/kanban") + 1
  );
  const merged = resolveNavLayout(
    PRIMARY_NAV_HREFS,
    readNavLayout(),
    DEFAULT_COLLAPSED_NAV
  );
  expect(merged.order).toEqual([
    "/space",
    "/chat",
    "/kanban",
    "/responsibilities",
    "/partners",
    "/learning",
    "/co-writer",
    "/agents",
  ]);
  expect(merged.collapsed).toEqual(["/partners", "/agents"]);
  expect(readNavLayout()).toEqual({
    order,
    collapsed: ["/partners", "/agents"],
  });
});

it("storage round trips an intentionally expanded layout without reapplying defaults", () => {
  writeNavLayout({ order: PRIMARY_NAV_HREFS, collapsed: [] });
  expect(readNavLayout()).toEqual({ order: PRIMARY_NAV_HREFS, collapsed: [] });
  expect(
    resolveNavLayout(PRIMARY_NAV_HREFS, readNavLayout(), DEFAULT_COLLAPSED_NAV)
      .collapsed
  ).toEqual([]);
});
