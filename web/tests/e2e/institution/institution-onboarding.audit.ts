import { expect, test, type Page } from "@playwright/test";

async function ownerBackend(page: Page) {
  await page.context().addCookies([{ name: "aven_at", value: "test-session", domain: "localhost", path: "/" }]);
  await page.route("**/api/**", (route) => {
    const path = new URL(route.request().url()).pathname;
    let body: unknown = {};
    let status = 200;
    if (path === "/api/auth/status") { status = 404; body = { error: { code: "not_found" } }; }
    if (path === "/api/inst/me") body = {
      person: { id: "p", email: "owner@example.org", display_name: "Alex", email_verified: true },
      memberships: [{ id: "m", role_key: "owner", status: "active" }],
      contexts: [{ zone: "institutional", membership_id: "m", role_key: "owner", status: "active", org_display_name: "Fintech School", run_key: null, run_label: null }],
      permissions: { m: ["dashboard.read", "config.read", "config.approve", "people.read", "people.import", "people.invite"] },
    };
    if (path === "/api/inst/dashboard") body = { roles: ["owner"], runs: [], programmes: [], readiness_missing: [], releases_pending: [] };
    if (path === "/api/inst/facts" || path === "/api/inst/releases") body = [];
    return route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });
  });
}

test("a new owner can find setup guidance and the operator handoff", async ({ page }) => {
  await ownerBackend(page);
  await page.goto("/institution");
  await page.getByRole("link", { name: "Get started", exact: true }).first().click();
  await expect(page.getByRole("heading", { name: "Prepare your programme", exact: true })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Set up your institution", exact: true })).toBeVisible();
  await expect(page.getByText("Your platform operator prepares the programme and cohort. You review the proposed changes before anything is published.")).toBeVisible();
  await page.getByRole("link", { name: "Review programme changes", exact: true }).click();
  await expect(page.getByText("No programme changes to review")).toBeVisible();
});

test("empty readiness explains the missing configuration instead of suggesting launch is complete", async ({ page }) => {
  await ownerBackend(page);
  await page.goto("/institution/readiness");
  await expect(page.getByText("Waiting for your first configuration")).toBeVisible();
  await expect(page.getByText("Requirements appear after your platform operator submits the first programme configuration.")).toBeVisible();
  await expect(page.getByText("Ready to launch", { exact: true })).toHaveCount(0);
});

test("the institution shell fits a phone and keeps navigation accessible", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await ownerBackend(page);
  await page.goto("/institution");
  await expect(page.getByRole("heading", { name: "Overview", exact: true })).toBeVisible();
  await expect(page.getByRole("navigation", { name: "Institution", exact: true })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  await page.getByRole("link", { name: "Get started", exact: true }).first().click();
  await expect(page.getByRole("heading", { name: "Prepare your programme", exact: true })).toBeVisible();
  await page.mouse.move(250, 600);
  await page.mouse.wheel(0, 2200);
  await expect(page.getByRole("heading", { name: "Three words to know" })).toBeInViewport();
});

test("readiness uses a labelled age policy and saves only an explicit selection", async ({ page }) => {
  await ownerBackend(page);
  let recorded: unknown;
  await page.route("**/api/inst/facts*", (route) => {
    if (route.request().method() === "POST") {
      recorded = route.request().postDataJSON();
      return route.fulfill({ status: 204 });
    }
    return route.fulfill({ contentType: "application/json", body: JSON.stringify([
      { fact_key: "age_policy", gate: "apply", value: null, stated_by: null, stated_at: null },
    ]) });
  });
  await page.goto("/institution/readiness");
  await expect(page.getByRole("button", { name: "Save requirement" })).toBeDisabled();
  await page.getByRole("combobox", { name: "Learner age policy", exact: true }).selectOption("adult_only");
  await page.getByRole("button", { name: "Save requirement" }).click();
  await expect(page.getByRole("status")).toContainText("Requirement saved.");
  expect(recorded).toEqual({ fact_key: "age_policy", value: "adult_only" });
});
