import React from "react";
import { render, renderHook, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { useAuthStatus } from "@/hooks/useAuthStatus";
import {
  PRIMARY_NAV_HREFS,
  navVisibleUnderPolicy,
} from "@/components/sidebar/nav-entries";
import { fetchAuthStatus } from "@/lib/auth";
import { SidebarNav } from "@/components/sidebar/SidebarNav";
import { availability, owner } from "./fixtures/responsibilities";

// Even a positive rollout cannot grant a learner an unlisted surface.
vi.mock("@/features/responsibilities/useAvailability", () => ({
  useAvailability: () => ({
    qualified: { availability, owner, current: () => true },
    status: "ready",
    retry: vi.fn(),
  }),
}));
vi.mock("next/navigation", () => ({
  usePathname: () => "/chat",
  useSearchParams: () => new URLSearchParams("dt_workspace=ws_test"),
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

vi.mock("@/lib/auth", () => ({ fetchAuthStatus: vi.fn() }));
beforeEach(() => vi.mocked(fetchAuthStatus).mockReset());

it.each([
  [["reading"], ["/learning"]],
  [["books"], ["/learning"]],
  [["chat"], ["/chat", "/learning", "/kanban"]],
  [[], []],
] as [string[], string[]][])(
  "filters the actual nav entries for %j",
  (allowed, expected) => {
    expect(
      PRIMARY_NAV_HREFS.filter(href => navVisibleUnderPolicy(href, allowed))
    ).toEqual(expected);
    expect(navVisibleUnderPolicy("/settings", allowed)).toBe(true);
  }
);

it("keeps the full navigation for accounts without a learning policy", () => {
  expect(
    PRIMARY_NAV_HREFS.every(href => navVisibleUnderPolicy(href, null))
  ).toBe(true);
});

it.each([undefined, [], ["reading"]])(
  "loads policy surfaces and mirrors backend defaults for %j",
  async surfaces => {
    vi.mocked(fetchAuthStatus).mockResolvedValue({
      enabled: true,
      authenticated: true,
      user_id: "alice",
      role: "user",
      learning_policy: {
        age_band: "13-15",
        locked_persona: "",
        allowed_capabilities: [],
        default_capability: "chat",
        allowed_surfaces: surfaces,
      },
    });
    const { result } = renderHook(() => useAuthStatus());
    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(result.current.learningPolicy?.allowedSurfaces).toEqual(
      surfaces?.length ? surfaces : ["chat", "reading"]
    );
  }
);

it("keeps Responsibilities hidden for a native learning-policy account even with positive feature availability", async () => {
  vi.mocked(fetchAuthStatus).mockResolvedValue({
    enabled: true,
    authenticated: true,
    user_id: "alice",
    role: "user",
    learning_policy: {
      age_band: "13-15",
      locked_persona: "",
      allowed_capabilities: [],
      default_capability: "chat",
      allowed_surfaces: ["chat", "reading", "responsibilities"],
    },
  });
  render(
    <SidebarNav collapsed={false} onHomeClick={vi.fn()} onNavigate={vi.fn()} />
  );
  await waitFor(() =>
    expect(screen.queryByRole("link", { name: "Learning Space" })).toBeNull()
  );
  expect(
    screen.queryByRole("link", { name: "responsibilities.title" })
  ).toBeNull();
  expect(
    navVisibleUnderPolicy("/responsibilities", [
      "chat",
      "reading",
      "responsibilities",
    ])
  ).toBe(false);
});
