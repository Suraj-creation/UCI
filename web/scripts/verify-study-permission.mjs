import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { chromium, devices, expect } from "@playwright/test";

// Run against the packaged client and the disposable study_permission_preview backend.
const [origin, loginFile] = process.argv.slice(2);
if (!origin || new URL(origin).hostname !== "127.0.0.1" || !loginFile) {
  throw new Error("Expected a loopback preview URL and its demo-logins.json");
}
const accounts = JSON.parse(await readFile(loginFile, "utf8"));
assert.equal(accounts.learner.username, "demo-learner");
assert.equal(accounts.standard.username, "demo-guardian");
const browser = await chromium.launch({
  ...(process.env.PW_CHROMIUM_PATH ? { executablePath: process.env.PW_CHROMIUM_PATH } : {}),
});
try {
  const desktop = await browser.newContext({ viewport: { width: 1280, height: 800 }, locale: "en-US" });
  const phone = await browser.newContext({ ...devices["Pixel 7"], locale: "en-US" });
  async function signIn(context, account, section) {
    const response = await context.request.post(origin + "/api/auth/login", {
      data: { username: account.username, password: account.password },
    });
    assert.equal(response.status(), 200);
    const page = await context.newPage();
    await page.goto(origin + "/settings#" + section, { waitUntil: "domcontentloaded" });
    return page;
  }
  const guardian = await signIn(desktop, accounts.standard, "guardian");
  await guardian.getByRole("button", { name: /demo-learner/ }).click();
  const learner = await signIn(phone, accounts.learner, "learner-profile");
  const tomorrow = new Date(Date.now() + 86400000);
  const local = new Date(tomorrow.getTime() - tomorrow.getTimezoneOffset() * 60000);
  await guardian.getByLabel("Permission end time").fill(local.toISOString().slice(0, 16));
  await guardian.getByRole("button", { name: "Propose permission" }).click();
  await expect(guardian.getByText("Awaiting the learner’s decision")).toBeVisible();
  await learner.reload();
  await learner.getByRole("button", { name: "Accept permission" }).click();
  await learner.getByRole("button", { name: "Check due Practice items" }).click();
  const question = "Which fraction equals one half?";
  await expect(learner.getByText(question, { exact: false })).toBeVisible();
  await learner.reload();
  await expect(learner.getByText(question, { exact: false })).toBeVisible();
  await expect(guardian.getByText(question, { exact: false })).toHaveCount(0);
  await guardian.reload();
  await guardian.getByRole("button", { name: /demo-learner/ }).click();
  await guardian.getByRole("button", { name: "Revoke permission" }).click();
  await expect(guardian.getByText("Revoked by the guardian")).toBeVisible();
  await learner.reload();
  await expect(learner.getByText("Revoked by the guardian")).toBeVisible();
  await expect(learner.getByText(question, { exact: false })).toHaveCount(0);
  console.log("Packaged Chromium: guardian proposal, phone acceptance, Practice result, reload, guardian privacy, revocation and stale return passed.");
} finally {
  await browser.close();
}
