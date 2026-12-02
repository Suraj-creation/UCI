import { readFileSync } from "node:fs";
import { expect, test, type Locator, type Page } from "@playwright/test";

test.use({
  viewport: { width: 360, height: 780 },
  isMobile: true,
  hasTouch: true,
  contextOptions: { reducedMotion: "reduce" },
});

async function setLanguage(page: Page, language: "en" | "de") {
  await page.addInitScript((selected) => {
    localStorage.setItem("deeptutor-language", selected);
  }, language);
}

async function signInIfEnabled(page: Page) {
  const response = await page.request.get("/api/auth/status");
  expect(response.ok()).toBe(true);
  if (!(await response.json()).enabled) return;

  const ownerFile = process.env.DEEPTUTOR_COMPACT_UI_OWNER_FILE;
  test.skip(!ownerFile, "An auth-enabled audit needs a synthetic owner fixture.");
  const login = await page.request.post("/api/auth/login", {
    data: JSON.parse(readFileSync(ownerFile!, "utf8")),
  });
  expect(login.status()).toBe(200);
}

async function expectNoPageOverflow(page: Page) {
  await expect
    .poll(() =>
      page.evaluate(
        () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
      ),
    )
    .toBeLessThanOrEqual(1);
}

async function expectReachable(control: Locator) {
  await control.scrollIntoViewIfNeeded();
  await expect(control).toBeInViewport({ ratio: 0.99 });
  await control.click({ trial: true });
}

test.describe("compact workspace controls", () => {
  test.beforeEach(async ({ page }) => {
    await signInIfEnabled(page);
  });

  test("draft header fits alongside the editor and keeps actions reachable", async ({ page }) => {
    await setLanguage(page, "en");
    await page.goto("/co-writer", { waitUntil: "domcontentloaded" });
    await page.getByRole("button", { name: "New draft", exact: true }).first().tap();
    await page.waitForURL(/\/co-writer\/[a-z0-9]+$/);
    const draftId = new URL(page.url()).pathname.split("/").at(-1);

    try {
      const editor = page.getByPlaceholder("Start writing in Markdown...");
      await editor.fill("# Compact audit draft");
      await expect(page.getByRole("heading", { name: "Compact audit draft" })).toBeVisible();
      await expectNoPageOverflow(page);

      for (const name of [
        "Back to documents",
        "Rename",
        "Clear",
        "Export Markdown",
        "Export Word",
        "Save to Notebook",
        "Load Example Template",
        "Full Draft",
      ]) {
        await expectReachable(page.getByRole("button", { name, exact: true }));
      }
      await expectReachable(page.getByRole("link", { name: "Pro Vide Writing" }));

      await page.getByRole("button", { name: "Rename" }).click();
      await expect(page.getByRole("textbox", { name: "Document title" })).toBeFocused();
      await page.keyboard.press("Escape");
      await page.getByRole("button", { name: "Full Draft", exact: true }).click();
      await expect(page.getByRole("heading", { name: "Full Draft AI Edit" })).toBeVisible();
    } finally {
      await page.request.delete("/api/documents/" + draftId);
    }
  });

  test("the notebook library and reader each use the phone viewport", async ({ page }) => {
    await setLanguage(page, "en");
    const name = "Notebook navigation fixture";
    const created = await page.request.post("/api/notebooks", { data: { name } });
    expect(created.ok()).toBe(true);
    const id = (await created.json()).notebook.id;
    try {
      await page.goto("/notebooks");
      const library = page.getByRole("navigation", { name: "Notebooks", exact: true });
      await library.getByRole("button", { name: new RegExp(name) }).tap();
      await expect(page).toHaveURL(new RegExp(`/notebooks/${id}$`));
      await expect(page.getByRole("heading", { name, exact: true })).toBeVisible();
      await expect(library).toBeHidden();
      await expectReachable(page.getByRole("button", { name: "Export as Markdown" }));
      await expectNoPageOverflow(page);
      await page.getByRole("link", { name: "Notebooks", exact: true }).tap();
      await expect(library).toBeVisible();
      await expect(page).toHaveURL(/\/notebooks$/);
    } finally {
      await page.request.delete(`/api/notebooks/${id}`);
    }
  });

  test("mobile account rows keep management controls on screen", async ({ page }) => {
    await setLanguage(page, "en");
    await page.route(url => url.pathname === "/api/auth/status", route => route.fulfill({
      json: { enabled: true, authenticated: true, role: "admin", username: "fixture-owner" },
    }));
    await page.route(url => url.pathname === "/api/auth/users", route => route.fulfill({
      json: [{ id: "fixture-member", username: "Reader", role: "user", created_at: "2026-12-02" }],
    }));
    await page.goto("/admin/users");
    await expectReachable(page.getByRole("button", { name: "Add user", exact: true }));
    await expectReachable(page.getByRole("button", { name: "Manage assignments", exact: true }));
    await expectReachable(page.getByRole("button", { name: "Delete Reader", exact: true }));
    await expectNoPageOverflow(page);
  });

  test("memory layer links, selectors, and tools work at 360px", async ({ page }) => {
    await setLanguage(page, "en");
    await page.goto("/memory/l1");
    const memory = page.locator("main").last();

    await expectReachable(memory.getByRole("link", { name: "L3", exact: true }));
    await expectNoPageOverflow(page);
    await memory.getByRole("button", { name: /^Knowledge base/ }).click();
    await expectReachable(memory.getByRole("button", { name: "Refresh", exact: true }));
    await memory.getByRole("link", { name: "L2", exact: true }).click();
    await expect(page).toHaveURL(/\/memory\/l2$/);

    await expectNoPageOverflow(page);
    await memory.getByRole("button", { name: /^Knowledge base/ }).click();
    await expect(page).toHaveURL(/\/memory\/l2\/kb$/);
    await memory.getByRole("button", { name: "Line numbers" }).click();
    await memory.getByRole("button", { name: "Edit raw" }).click();
    await expect(memory.getByRole("textbox").first()).toBeVisible();
    await memory.getByRole("button", { name: "Cancel", exact: true }).click();
    await expectReachable(memory.getByRole("button", { name: "Run", exact: true }));
    await memory.getByRole("link", { name: "L3", exact: true }).click();
    await expect(page).toHaveURL(/\/memory\/l3$/);

    await expectNoPageOverflow(page);
    await memory.getByRole("button", { name: /^Knowledge scope/ }).click();
    await expect(page).toHaveURL(/\/memory\/l3\/scope$/);
    await expectReachable(memory.getByRole("button", { name: "Edit raw" }));
    await expectReachable(memory.getByRole("button", { name: "Run", exact: true }));
  });

  test("German memory tools fit next to the tablet sidebar", async ({ page }) => {
    await page.setViewportSize({ width: 820, height: 1180 });
    await setLanguage(page, "de");
    await page.goto("/memory/l3");
    const memory = page.locator("main").last();

    await expect(page.getByRole("button", { name: "Navigation öffnen" })).toBeHidden();
    await expectReachable(memory.getByRole("link", { name: "L2", exact: true }));
    await expectNoPageOverflow(page);
    await expectReachable(memory.getByRole("button", { name: "Zeilennummern" }));
    await expectReachable(memory.getByRole("button", { name: "Rohdaten bearbeiten" }));
    await expectReachable(memory.getByRole("button", {
      name: "Memory zurücksetzen (md + seen-id-Status löschen)",
    }));
  });

  test("mobile drawer contains keyboard focus and restores it when dismissed", async ({ page }) => {
    await setLanguage(page, "en");
    await page.goto("/space");
    const launcher = page.getByRole("button", { name: "Open navigation" });
    await launcher.focus();
    await page.keyboard.press("Enter");

    const drawer = page.getByRole("dialog", { name: "Navigation" });
    const close = drawer.getByRole("button", { name: "Close", exact: true });
    await expect(close).toBeFocused();
    await expect(page.locator("main").first()).toHaveAttribute("inert", "");
    await page.keyboard.press("Shift+Tab");
    expect(await drawer.evaluate((node) => node.contains(document.activeElement))).toBe(true);
    await page.keyboard.press("Tab");
    await expect(close).toBeFocused();

    for (let step = 0; step < 8; step++) {
      await page.keyboard.press("Tab");
      expect(await drawer.evaluate((node) => node.contains(document.activeElement))).toBe(true);
    }

    await page.keyboard.press("Escape");
    await expect(drawer).toBeHidden();
    await expect(launcher).toBeFocused();
    await expect(page.locator("main").first()).not.toHaveAttribute("inert");

    await launcher.click();
    await page.mouse.click(340, 100);
    await expect(drawer).toBeHidden();
    await expect(launcher).toBeFocused();
  });
});

test("invalid credentials announce the native login error in the form", async ({ page }) => {
  const auth = await page.request.get("/api/auth/status");
  expect(auth.ok()).toBe(true);
  test.skip(!(await auth.json()).enabled, "Native auth must be enabled.");
  const first = await page.request.get("/api/auth/is_first_user");
  expect(first.ok()).toBe(true);
  test.skip((await first.json()).is_first_user, "Login needs a seeded account.");

  await setLanguage(page, "en");
  await page.goto("/login");
  const form = page.locator("form");
  await form.getByLabel("Email or username").fill("compact-ui-audit-invalid");
  await form.getByLabel("Password").fill("invalid-password");
  await form.getByRole("button", { name: "Sign in" }).click();
  await expect(form.getByText("Incorrect username or password")).toBeVisible();
  await expect(form.getByRole("alert")).toHaveText("Incorrect username or password");
});

test("registration announces a localized password mismatch in the form", async ({ page }) => {
  // An auth-disabled deployment treats the visitor as signed in and redirects to Chat.
  await page.route(url => url.pathname === "/api/auth/status", route => route.fulfill({
    json: { enabled: true, authenticated: false },
  }));
  await page.route(url => url.pathname === "/api/auth/is_first_user", route => route.fulfill({
    json: { is_first_user: true },
  }));
  await setLanguage(page, "de");
  await page.goto("/register");
  const form = page.locator("form");
  await form.getByLabel("E-Mail oder Benutzername").fill("compact-ui-audit-invalid");
  await form.getByLabel("Passwort", { exact: true }).fill("sample-password");
  await form.getByLabel("Passwort bestätigen").fill("different-password");
  await form.getByRole("button", { name: "Konto erstellen" }).click();
  await expect(form.getByText("Passwörter stimmen nicht überein")).toBeVisible();
  await expect(form.getByRole("alert")).toHaveText("Passwörter stimmen nicht überein");
});
