import { afterEach, describe, expect, it, vi } from "vitest";

import { spaceEntries } from "@/components/space-switcher/space-entries";
import { parseSse, type InstitutionContextEntry } from "@/lib/institution-api";
import { institutionalGate, isInstitutionalProfile } from "@/lib/proxy-policy";
import { refreshInstitutionalSession } from "@/shared/api/client";

const entry = (over: Partial<InstitutionContextEntry>): InstitutionContextEntry => ({
  zone: "institutional", membership_id: "m1", role_key: "learner", status: "active",
  org_display_name: "Fintech School", run_key: "cohort-03", run_label: "Launchpad cohort 03", ...over,
});

describe("space switcher rows (F4)", () => {
  it("links learners to their cohort and staff to the dashboard", () => {
    const rows = spaceEntries([
      entry({}),
      entry({ membership_id: "m2", role_key: "advisor", run_key: null, run_label: null }),
    ]);
    expect(rows.map((r) => [r.label, r.href])).toEqual([
      ["Fintech School · Launchpad cohort 03", "/institution/learn/cohort-03"],
      ["Fintech School", "/institution"],
    ]);
  });

  it("shows inactive memberships disabled with a reason", () => {
    const [pending, suspended] = spaceEntries([
      entry({ status: "pending" }),
      entry({ membership_id: "m3", status: "suspended", run_key: "cohort-04", run_label: "c4" }),
    ]);
    expect(pending.href).toBeNull();
    expect(pending.reason).toBe("Accept your invitation");
    expect(suspended.reason).toBe("Access paused by your institution");
  });
});

describe("server-sent events (E3)", () => {
  it("parses complete blocks and keeps the partial rest", () => {
    const raw = 'event: session\ndata: {"session_id":"s","turn_id":"t"}\n\nevent: delta\ndata: {"text":"Hi"}\n\nevent: do';
    const { events, rest } = parseSse(raw);
    expect(events.map((e) => e.event)).toEqual(["session", "delta"]);
    expect(rest).toBe("event: do");
  });
});

describe("institutional proxy gate (F3)", () => {
  it("is off unless the profile says institutional", () => {
    expect(isInstitutionalProfile(undefined)).toBe(false);
    expect(isInstitutionalProfile("Institutional")).toBe(true);
  });

  it("lets sign-in pages through and sends everything else to sign in", () => {
    expect(institutionalGate("/institution/login", false)).toBe("next");
    expect(institutionalGate("/institution/invite", false)).toBe("next");
    expect(institutionalGate("/login", true)).toBe("login");
    expect(institutionalGate("/chat", false)).toBe("login");
    expect(institutionalGate("/chat", true)).toBe("next");
  });
});

describe("single-flight refresh (F3, review B1)", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("refreshes once for many parallel 401s", async () => {
    const calls: string[] = [];
    vi.stubGlobal("fetch", vi.fn(async (url: string) => {
      calls.push(String(url));
      if (String(url).includes("/api/inst/me")) return new Response("", { status: 401 });
      return new Response(null, { status: 204 });
    }));
    const results = await Promise.all([refreshInstitutionalSession(), refreshInstitutionalSession(),
      refreshInstitutionalSession()]);
    expect(results).toEqual([true, true, true]);
    expect(calls.filter((c) => c.includes("/auth/refresh"))).toHaveLength(1);
  });

  it("does not refresh when another tab already did", async () => {
    const calls: string[] = [];
    vi.stubGlobal("fetch", vi.fn(async (url: string) => {
      calls.push(String(url));
      return new Response("{}", { status: 200 });
    }));
    expect(await refreshInstitutionalSession()).toBe(true);
    expect(calls.some((c) => c.includes("/auth/refresh"))).toBe(false);
  });
});
