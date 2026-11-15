/**
 * Institutional profile, end to end in a browser (sub-draft F §F15) against
 * mocked `/api/*` responses. The backend contracts are covered by
 * tests/institution (pytest, real PostgreSQL); this proves the pages:
 * profile detection, the learner's cohort tutor, transcript safety, the
 * visibility statement, and that a personal backend never sees /api/inst.
 */
import { expect, test, type Page, type Route } from "@playwright/test";

// Let the real proxy reach the mocked backend even when this suite runs against
// an institution-profile dev server. Authentication is still controlled by each mock.
test.beforeEach(async ({ context }) => {
  const host = new URL(test.info().project.use.baseURL ?? "http://localhost:3000").hostname;
  await context.addCookies([{ name: "aven_at", value: "test-session", domain: host, path: "/" }]);
});

const ME = {
  person: { id: "P1", email: "learner@example.org", display_name: "Learner", email_verified: true },
  memberships: [{ id: "M1", role_key: "learner", status: "active" }],
  contexts: [
    { zone: "personal", context_ref_id: "CP" },
    { zone: "institutional", membership_id: "M1", role_key: "learner", status: "active",
      org_display_name: "Fintech School", run_key: "cohort-03", run_label: "Launchpad cohort 03" },
  ],
  permissions: { M1: ["content.read", "evidence.submit.self", "programme.read"] },
};

const json = (route: Route, body: unknown, status = 200) =>
  route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });

async function institutionalBackend(page: Page, tutorText = "Hello, learner.") {
  const seen: { url: string; context: string | null }[] = [];
  await page.route("**/api/**", (route) => {
    const url = new URL(route.request().url());
    const path = url.pathname;
    seen.push({ url: path, context: route.request().headers()["x-aven-context"] ?? null });
    if (path === "/api/auth/status") return json(route, { error: { code: "not_found", message: "Not found.", request_id: "r" } }, 404);
    if (path === "/api/inst/me") return json(route, ME);
    if (path === "/api/inst/contexts") return json(route, { context_ref_id: "CTX1", zone: "institutional" });
    if (path === "/api/inst/runs/cohort-03/nodes") {
      return json(route, [{ key: "s01", title: "UPI and real-time payments", node_label: "session", release_at: null,
        session_at: null, external_link: null, slots: [{ key: "s01-lab", slot_kind: "lab" }] }]);
    }
    if (path === "/api/inst/runs/cohort-03/nodes/s01/materials") {
      return json(route, [{ key: "notes", title: "Session notes", kind: "document", purpose: "core", external_link: null, download: null }]);
    }
    if (path === "/api/inst/conversations") return json(route, []);
    if (path.startsWith("/api/inst/me/")) return json(route, []);
    if (path === "/api/inst/visibility") {
      return json(route, { evidence_learner_level: [], evidence_export: [], break_glass: "maker_checker",
        break_glass_max_hours: 72, personal_memory_enabled: false, submissions: "formative_only" });
    }
    if (path === "/api/inst/tutor/turns") {
      const sse = [
        `event: session\ndata: ${JSON.stringify({ session_id: "S1", turn_id: "T1" })}\n\n`,
        `event: delta\ndata: ${JSON.stringify({ text: tutorText })}\n\n`,
        `event: done\ndata: ${JSON.stringify({ message_id: 2 })}\n\n`,
      ].join("");
      return route.fulfill({ status: 200, contentType: "text/event-stream", body: sse });
    }
    return json(route, {});
  });
  return seen;
}

for (const loginPath of [
  "/institution/login?next=%2Finstitution",
  "/institution/login",
  "/institution/login?next=%2F%5Coutside.invalid",
]) {
  test(`signing in replaces cached signed-out state from ${loginPath}`, async ({ page }) => {
    let signedIn = false;
    const owner = {
      ...ME,
      memberships: [{ id: "M1", role_key: "owner", status: "active" }],
      contexts: [],
      permissions: { M1: ["dashboard.read", "people.read", "people.import", "config.read"] },
    };
    await page.route("**://outside.invalid/**", (route) => route.fulfill({ body: "Unexpected external redirect" }));
    await page.route("**/api/**", (route) => {
      const path = new URL(route.request().url()).pathname;
      if (path === "/api/auth/status") {
        return json(route, { error: { code: "not_found", message: "Not found.", request_id: "r" } }, 404);
      }
      if (path === "/api/inst/auth/login") {
        signedIn = true;
        return route.fulfill({ status: 204, headers: { "Set-Cookie": "aven_at=demo-session; Path=/; HttpOnly; SameSite=Lax" } });
      }
      if (path === "/api/inst/me") {
        return signedIn ? json(route, owner) : json(route, { error: { code: "auth.required", message: "Sign in." } }, 401);
      }
      if (path === "/api/inst/auth/refresh") {
        return json(route, { error: { code: "auth.required", message: "Sign in." } }, 401);
      }
      if (path === "/api/inst/dashboard") return json(route, { roles: ["owner"], runs: [], programmes: [] });
      return json(route, {});
    });

    const signedOut = page.waitForResponse((response) =>
      new URL(response.url()).pathname === "/api/inst/me" && response.status() === 401,
    );
    await page.goto(loginPath);
    await signedOut;
    await page.getByLabel("Email", { exact: true }).fill("owner@example.org");
    await page.getByLabel("Password", { exact: true }).fill("test-password-123");
    await page.getByRole("button", { name: "Sign in", exact: true }).click();

    await expect(page).toHaveURL(/\/institution$/);
    await expect(page.getByRole("heading", { name: "Cohorts", exact: true })).toBeVisible();
    await expect(page.getByRole("link", { name: "Overview", exact: true })).toBeVisible();
    await expect(page.getByRole("button", { name: "Sign out", exact: true })).toBeVisible();
  });
}

test("a personal backend never receives an /api/inst request", async ({ page }) => {
  const inst: string[] = [];
  await page.route("**/api/**", (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path.startsWith("/api/inst")) inst.push(path);
    if (path === "/api/auth/status") {
      return json(route, { enabled: false, authenticated: true, user_id: "local-admin", role: "admin", is_admin: true });
    }
    return json(route, {});
  });
  await page.goto("/chat");
  await page.waitForTimeout(1500);
  expect(inst).toEqual([]);
  await expect(page.getByRole("navigation", { name: "Spaces" })).toHaveCount(0);
});

test("a learner opens the cohort tutor and the turn carries the cohort context", async ({ page }) => {
  const seen = await institutionalBackend(page);
  await page.goto("/institution");
  await expect(page).toHaveURL(/\/institution\/learn\/cohort-03$/, { timeout: 20000 });
  await expect(page.getByRole("heading", { name: "Fintech School · Launchpad cohort 03" })).toBeVisible();
  await page.getByRole("link", { name: "UPI and real-time payments" }).click();
  await expect(page.getByText("Session notes")).toBeVisible();
  await page.getByPlaceholder("Ask the tutor about this session").fill("What is UPI?");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByText("Hello, learner.")).toBeVisible();
  const turn = seen.find((s) => s.url === "/api/inst/tutor/turns");
  expect(turn?.context).toBe("CTX1");
  // No personal session route is called from the cohort tutor (F6).
  expect(seen.some((s) => s.url.startsWith("/api/v1/sessions") || s.url.startsWith("/api/sessions"))).toBe(false);
});

test("a hostile transcript renders as inert text", async ({ page }) => {
  await institutionalBackend(page, '<img src=x onerror="window.__pwned=1"><script>window.__pwned=1</script>');
  await page.goto("/institution/learn/cohort-03/sessions/s01");
  await page.getByPlaceholder("Ask the tutor about this session").fill("hi");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByText("<img src=x", { exact: false })).toBeVisible();
  expect(await page.evaluate(() => (window as unknown as { __pwned?: number }).__pwned)).toBeUndefined();
  await expect(page.locator("ol[aria-label='Conversation'] img")).toHaveCount(0);
});

test("the privacy page states what the institution can and cannot see", async ({ page }) => {
  await institutionalBackend(page);
  await page.goto("/institution/privacy");
  await expect(page.getByText("Programme staff see totals for the cohort, not your individual results.")).toBeVisible();
  await expect(page.getByText(/Nobody at your institution can read your tutor conversations/)).toBeVisible();
  await expect(page.getByRole("heading", { name: "Personal memory" })).toBeVisible();
});

async function heldTutorStream(page: Page) {
  await institutionalBackend(page);
  await page.route("**/api/inst/conversations*", (route) => json(route, [{ id: "B", title: "Other conversation", updated_at: 1 }]));
  await page.route("**/api/inst/conversations/B*", (route) => json(route, { id: "B", title: "Other conversation", messages: [{ id: 9, role: "assistant", content: "Conversation B only", created_at: 1 }] }));
  await page.addInitScript(() => {
    const original = window.fetch.bind(window);
    const state = window as unknown as { releaseTutorA: () => void; abortedTutorA: boolean; tutorRequests: { context: string | null; body: { session_id?: string; node_key?: string } }[] };
    state.tutorRequests = [];
    window.fetch = async (input, init) => {
      const url = typeof input === "string" ? input : input instanceof URL ? input.href : input.url;
      if (new URL(url, location.origin).pathname !== "/api/inst/tutor/turns") return original(input, init);
      const body = JSON.parse(String(init?.body));
      state.tutorRequests.push({ context: new Headers(init?.headers).get("X-AVEN-Context"), body });
      const encoder = new TextEncoder();
      const event = (name: string, data: unknown) => encoder.encode(`event: ${name}\ndata: ${JSON.stringify(data)}\n\n`);
      if (body.node_key === "s02") return new Response(new ReadableStream({ start(controller) {
        controller.enqueue(event("session", { session_id: "S2", turn_id: "T2" }));
        controller.enqueue(event("delta", { text: "New cohort answer" }));
        controller.enqueue(event("done", { message_id: 12 })); controller.close();
      } }), { headers: { "Content-Type": "text/event-stream" } });
      init?.signal?.addEventListener("abort", () => { state.abortedTutorA = true; });
      return new Response(new ReadableStream({ start(controller) {
        controller.enqueue(event("session", { session_id: "S1", turn_id: "T1" }));
        controller.enqueue(event("delta", { text: "First cohort private draft" }));
        // Deliberately deliver a late chunk even after abort to test client isolation.
        state.releaseTutorA = () => { controller.enqueue(event("delta", { text: " late private chunk" })); controller.enqueue(event("done", { message_id: 2 })); controller.close(); };
      } }), { headers: { "Content-Type": "text/event-stream" } });
    };
  });
}

test("history and sharing stay disabled until the current tutor stream finishes", async ({ page }) => {
  test.setTimeout(60_000);
  await heldTutorStream(page);
  await page.goto("/institution/learn/cohort-03/sessions/s01");
  await page.getByPlaceholder("Ask the tutor about this session").fill("Question A");
  await page.getByRole("button", { name: "Send", exact: true }).click();
  await expect(page.getByText("First cohort private draft", { exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: "Other conversation", exact: true })).toBeDisabled();
  await expect(page.getByRole("button", { name: "Share with my instructors", exact: true })).toBeDisabled();
  await page.evaluate(() => (window as unknown as { releaseTutorA: () => void }).releaseTutorA());
  await page.getByRole("button", { name: "Other conversation", exact: true }).click();
  await expect(page.getByText("Conversation B only", { exact: true })).toBeVisible();
  await expect(page.locator("ol[aria-label='Conversation']")).not.toContainText("First cohort private draft");
});

test("client navigation aborts and isolates an old cohort stream and resets its conversation target", async ({ page }) => {
  test.setTimeout(60_000);
  await heldTutorStream(page);
  await page.route("**/api/inst/me?*", (route) => json(route, { ...ME, contexts: [...ME.contexts,
    { zone: "institutional", membership_id: "M1", role_key: "learner", status: "active", org_display_name: "Fintech School", run_key: "cohort-04", run_label: "Next cohort" },
  ] }));
  await page.route("**/api/inst/contexts*", (route) => json(route, { context_ref_id: route.request().postDataJSON().run_key === "cohort-04" ? "CTX2" : "CTX1" }));
  await page.route("**/api/inst/runs/cohort-04/nodes*", (route) => json(route, [{ key: "s02", title: "Second cohort topic", node_label: "session", slots: [], release_at: null, session_at: null }]));
  await page.route("**/api/inst/runs/cohort-04/nodes/s02/materials*", (route) => json(route, []));
  await page.goto("/institution/learn/cohort-03/sessions/s01");
  await page.getByPlaceholder("Ask the tutor about this session").fill("Question A");
  await page.getByRole("button", { name: "Send", exact: true }).click();
  await expect(page.getByText("First cohort private draft", { exact: true })).toBeVisible();
  // Use Next's installed App Router for a real client transition between dynamic params.
  await page.evaluate(() => (window as unknown as { next: { router: { push: (url: string) => void } } }).next.router.push("/institution/learn/cohort-04/sessions/s02"));
  await expect(page.getByRole("heading", { name: "Second cohort topic", exact: true })).toBeVisible();
  await expect.poll(() => page.evaluate(() => (window as unknown as { abortedTutorA?: boolean }).abortedTutorA)).toBe(true);
  await page.evaluate(() => (window as unknown as { releaseTutorA: () => void }).releaseTutorA());
  await expect(page.locator("ol[aria-label='Conversation']")).not.toContainText("private");
  await expect(page.getByPlaceholder("Ask the tutor about this session")).toHaveValue("");
  await expect(page.getByRole("button", { name: "Share with my instructors", exact: true })).toHaveCount(0);
  await page.getByPlaceholder("Ask the tutor about this session").fill("Question in the new cohort");
  await page.getByRole("button", { name: "Send", exact: true }).click();
  await expect(page.getByText("New cohort answer", { exact: true })).toBeVisible();
  const request = await page.evaluate(() => (window as unknown as { tutorRequests: { context: string; body: { session_id?: string } }[] }).tutorRequests.at(-1));
  expect(request?.context).toBe("CTX2");
  expect(request?.body.session_id).toBeUndefined();
});
