import { defineConfig, devices } from "@playwright/test";

const BASE_URL =
  process.env.WEB_BASE_URL ||
  process.env.NEXT_PUBLIC_API_BASE ||
  "http://localhost:3000";
const SERIAL_MODE = process.env.PW_SERIAL === "1";

export default defineConfig({
  testDir: "./tests",
  fullyParallel: !SERIAL_MODE,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: SERIAL_MODE ? 1 : undefined,
  reporter: [["html", { open: "never" }], ["list"]],
  use: {
    baseURL: BASE_URL,
    trace: "on-first-retry",
  },
  projects: [
    {
      name: "ui-audit",
      testMatch: "**/*.audit.ts",
      testIgnore: [
        "**/epub-reader.audit.ts",
        "**/e2e/turn-lifecycle.audit.ts",
        "**/e2e/multi-worker-turns.audit.ts",
        "**/e2e/lesson-journeys.audit.ts",
        "**/e2e/explainer-journeys.audit.ts",
        "**/e2e/figure-journeys.audit.ts",
        "**/e2e/living-document-receipts.audit.ts",
        "**/e2e/living-document-sources.audit.ts",
      ],
      use: { ...devices["Desktop Chrome"] },
    },
    {
      // Deterministic model fixture (spec/egm/design_draft.md TP14). Start the
      // stack with `node scripts/e2e-fixture-stack.mjs`, which runs this project.
      name: "lesson-journeys",
      testMatch: "**/e2e/lesson-journeys.audit.ts",
      use: { ...devices["Desktop Chrome"] },
    },
    {
      // Opt-in only: node scripts/e2e-fixture-stack.mjs --explainer.
      name: "explainer-journeys",
      testMatch: "**/e2e/explainer-journeys.audit.ts",
      retries: 0,
      use: { ...devices["Desktop Chrome"] },
    },
    {
      // Stored lesson figures, no model call: node scripts/e2e-fixture-stack.mjs --figures.
      name: "figure-journeys",
      testMatch: "**/e2e/figure-journeys.audit.ts",
      use: { ...devices["Desktop Chrome"] },
    },
    {
      // Drawn/visible receipts harness on the scripted reader model:
      // node scripts/e2e-fixture-stack.mjs --living-document. Runs on the
      // installed Google Chrome (Playwright's own Chromium build is not cached).
      name: "living-document",
      testMatch: ["**/e2e/living-document-receipts.audit.ts", "**/e2e/living-document-sources.audit.ts"],
      retries: 0,
      use: { ...devices["Desktop Chrome"], channel: "chrome", viewport: { width: 1600, height: 1000 }, actionTimeout: 15_000 },
    },
    {
      name: "critical-turns",
      testMatch: "**/e2e/turn-lifecycle.audit.ts",
      use: { ...devices["Desktop Chrome"] },
    },
    {
      name: "multi-worker-turns-desktop",
      testMatch: "**/e2e/multi-worker-turns.audit.ts",
      use: { ...devices["Desktop Chrome"], reducedMotion: "reduce" },
    },
    {
      name: "multi-worker-turns-mobile",
      testMatch: "**/e2e/multi-worker-turns.audit.ts",
      use: { ...devices["iPhone 13"], reducedMotion: "reduce" },
    },
    {
      name: "epub-reader-chromium",
      testMatch: "**/epub-reader.audit.ts",
      use: { ...devices["Desktop Chrome"] },
    },
    {
      name: "epub-reader-webkit",
      testMatch: "**/epub-reader.audit.ts",
      use: { ...devices["iPhone 13"] },
    },
  ],
});
