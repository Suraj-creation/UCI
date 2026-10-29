/* global document, innerWidth */
// These globals are evaluated only inside Playwright's browser callbacks.
import { createRequire } from "node:module";
import { writeFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import path from "node:path";
const root = path.dirname(fileURLToPath(import.meta.url));
const require = createRequire(
  process.env.PLAYWRIGHT_PACKAGE_JSON ??
    path.resolve(root, "../../../products/deeptutor/web/package.json"),
);
const { chromium } = require("playwright");
const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({
  viewport: { width: 1440, height: 1000 },
  deviceScaleFactor: 1,
});
const errors = [];
page.on("pageerror", (e) => errors.push(String(e)));
await page.goto("file://" + root + "/exploration.html");
await page.evaluate(() => document.fonts.ready);
await page.locator(".reference img").last().waitFor({ state: "visible" });
const images = await page
  .locator("img")
  .evaluateAll((xs) =>
    xs
      .map((x) => ({ alt: x.alt, complete: x.complete, w: x.naturalWidth }))
      .filter((x) => !x.complete || !x.w),
  );
await page.screenshot({ path: root + "/previews/report-desktop.png" });
await page.locator("#s2").evaluate((x) => x.scrollIntoView({ block: "start" }));
await page.screenshot({ path: root + "/previews/research-board.png" });
await page.locator("#s4").evaluate((x) => x.scrollIntoView({ block: "start" }));
await page.screenshot({ path: root + "/previews/report-concepts.png" });
await page.locator('[data-filter="G"]').click();
const visible = await page.locator("[data-category]:visible .card").count();
if (visible !== 3) throw Error("Category filter failed: " + visible);
await page.locator("#reverse").click();
if ((await page.locator("#reverse").getAttribute("aria-pressed")) !== "true")
  throw Error("Reverse control failed");
await page.locator("#G2 details").evaluate((x) => (x.open = true));
await page.locator("#G2").evaluate((x) => x.scrollIntoView({ block: "start" }));
await page.screenshot({ path: root + "/previews/report-reversed.png" });
await page.locator("#reverse").click();
await page.locator('[data-filter="all"]').click();
const links = await page
  .locator("a[href]")
  .evaluateAll((xs) =>
    xs
      .map((x) => x.getAttribute("href"))
      .filter((x) => !x.startsWith("http") && !x.startsWith("#")),
  );
const { access } = await import("node:fs/promises");
for (const href of links) await access(path.join(root, href));
await page.setViewportSize({ width: 390, height: 844 });
await page.goto("file://" + root + "/exploration.html");
await page.evaluate(() => document.fonts.ready);
await page.screenshot({ path: root + "/previews/report-mobile.png" });
const overflow = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth);
if (overflow) throw Error("Mobile page overflow");
await page.locator("#s4").evaluate((x) => x.scrollIntoView({ block: "start" }));
await page.screenshot({ path: root + "/previews/report-mobile-concepts.png" });
await browser.close();
const result = {
  checked: "2026-10-29",
  concepts: 21,
  categoryFilterVisible: visible,
  reverseControl: true,
  brokenImages: images,
  localLinksChecked: links.length,
  pageErrors: errors,
  mobileOverflow: overflow,
};
await writeFile(root + "/report-validation.json", JSON.stringify(result, null, 2) + "\n");
console.log(JSON.stringify(result, null, 2));
if (images.length || errors.length) process.exitCode = 1;
