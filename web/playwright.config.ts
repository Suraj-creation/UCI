import { defineConfig, devices } from "@playwright/test";

const BASE_URL =
  process.env.WEB_BASE_URL ||
  process.env.NEXT_PUBLIC_API_BASE ||
  "http://localhost:3000";
const SERIAL_MODE = process.env.PW_SERIAL === "1";
const multiWorkerSuite = process.env.DEEPTUTOR_MULTI_WORKER_CONFIG
  ? "**/e2e/multi-worker-local.audit.ts"
  : "**/e2e/multi-worker-turns.audit.ts";
// Optional explicit browser for hosts without the pinned Playwright build.
// Unset (the qualified host), launch behavior is unchanged.
const CHROMIUM_PATH = process.env.PW_CHROMIUM_PATH;
const browserLaunch = CHROMIUM_PATH
  ? { launchOptions: { executablePath: CHROMIUM_PATH } }
  : {};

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
        "**/e2e/multi-worker-local.audit.ts",
        "**/e2e/responsibility-lifecycle.audit.ts",
        "**/e2e/responsibility-continuity.audit.ts",
        "**/e2e/companion.audit.ts",
        "**/e2e/study-review.audit.ts",
        "**/e2e/learning-offers.audit.ts",
        "**/e2e/offer-review.audit.ts",
        "**/e2e/planning-handoff.audit.ts",
        "**/e2e/responsibility-accounting.audit.ts",
        "**/e2e/responsibility-effects.audit.ts",
        "**/e2e/responsibility-u2.audit.ts",
        "**/e2e/responsibility-occurrences.audit.ts",
        "**/e2e/responsibility-memory.audit.ts",
        "**/e2e/responsibility-computer.audit.ts",
        "**/e2e/lesson-journeys.audit.ts",
        "**/e2e/explainer-journeys.audit.ts",
        "**/e2e/figure-journeys.audit.ts",
        "**/e2e/history-search.audit.ts",
        "**/e2e/native-check.audit.ts",
        "**/e2e/research-connection.audit.ts",
        "**/e2e/living-document-receipts.audit.ts",
        "**/e2e/living-document-sources.audit.ts",
      ],
      use: { ...devices["Desktop Chrome"], ...browserLaunch },
    },
    {
      name: "responsibilities-desktop",
      testMatch: "**/e2e/responsibility-lifecycle.audit.ts",
      use: {
        ...devices["Desktop Chrome"],
        reducedMotion: "reduce",
        ...browserLaunch,
      },
    },
    {
      name: "responsibilities-mobile",
      testMatch: "**/e2e/responsibility-lifecycle.audit.ts",
      use: { ...devices["Pixel 7"], reducedMotion: "reduce", ...browserLaunch },
    },
    {
      name: "native-continuity",
      testMatch: "**/e2e/responsibility-continuity.audit.ts",
      use: { ...devices["Desktop Chrome"], reducedMotion: "reduce", ...browserLaunch },
    },
    {
      name: "handoff-desktop",
      testMatch: "**/e2e/planning-handoff.audit.ts",
      use: {
        ...devices["Desktop Chrome"],
        reducedMotion: "reduce",
        ...browserLaunch,
      },
    },
    {
      name: "handoff-mobile",
      testMatch: "**/e2e/planning-handoff.audit.ts",
      use: { ...devices["Pixel 7"], reducedMotion: "reduce", ...browserLaunch },
    },
    {
      name: "accounting-desktop",
      testMatch: "**/e2e/responsibility-accounting.audit.ts",
      use: {
        ...devices["Desktop Chrome"],
        reducedMotion: "reduce",
        ...browserLaunch,
      },
    },
    {
      name: "accounting-mobile",
      testMatch: "**/e2e/responsibility-accounting.audit.ts",
      use: { ...devices["Pixel 7"], reducedMotion: "reduce", ...browserLaunch },
    },
    {
      name: "effects-desktop",
      testMatch: "**/e2e/responsibility-effects.audit.ts",
      use: { ...devices["Desktop Chrome"], reducedMotion: "reduce", ...browserLaunch },
    },
    {
      name: "effects-mobile",
      testMatch: "**/e2e/responsibility-effects.audit.ts",
      use: { ...devices["Pixel 7"], reducedMotion: "reduce", ...browserLaunch },
    },
    {
      name: "u2-desktop",
      testMatch: "**/e2e/responsibility-u2.audit.ts",
      use: { ...devices["Desktop Chrome"], reducedMotion: "reduce", ...browserLaunch },
    },
    {
      name: "u2-mobile",
      testMatch: "**/e2e/responsibility-u2.audit.ts",
      use: { ...devices["Pixel 7"], reducedMotion: "reduce", ...browserLaunch },
    },
    {
      name: "n6-desktop",
      testMatch: "**/e2e/responsibility-occurrences.audit.ts",
      use: { ...devices["Desktop Chrome"], reducedMotion: "reduce", ...browserLaunch },
    },
    {
      name: "n6-mobile",
      testMatch: "**/e2e/responsibility-occurrences.audit.ts",
      use: { ...devices["Pixel 7"], reducedMotion: "reduce", ...browserLaunch },
    },
    {
      name: "n7-desktop",
      testMatch: "**/e2e/responsibility-memory.audit.ts",
      use: { ...devices["Desktop Chrome"], reducedMotion: "reduce", ...browserLaunch },
    },
    {
      name: "n7-mobile",
      testMatch: "**/e2e/responsibility-memory.audit.ts",
      use: { ...devices["Pixel 7"], reducedMotion: "reduce", ...browserLaunch },
    },
    {
      name: "n8-desktop",
      testMatch: "**/e2e/responsibility-computer.audit.ts",
      use: { ...devices["Desktop Chrome"], reducedMotion: "reduce", ...browserLaunch },
    },
    {
      name: "n8-mobile",
      testMatch: "**/e2e/responsibility-computer.audit.ts",
      use: { ...devices["Pixel 7"], reducedMotion: "reduce", ...browserLaunch },
    },
    {
      name: "companion-desktop",
      testMatch: "**/e2e/companion.audit.ts",
      use: {
        ...devices["Desktop Chrome"],
        reducedMotion: "reduce",
        ...browserLaunch,
      },
    },
    {
      name: "companion-mobile",
      testMatch: "**/e2e/companion.audit.ts",
      use: { ...devices["Pixel 7"], reducedMotion: "reduce", ...browserLaunch },
    },
    {
      name: "study-review-cross-device",
      testMatch: "**/e2e/study-review.audit.ts",
      use: {
        ...devices["Desktop Chrome"],
        contextOptions: { reducedMotion: "reduce" },
        ...browserLaunch,
      },
    },
    {
      // Run by `verify_responsibility_slice.py --phase research-connection-browser`.
      name: "research-connection-browser",
      testMatch: "**/e2e/research-connection.audit.ts",
      use: {
        ...devices["Desktop Chrome"],
        contextOptions: { reducedMotion: "reduce" },
        ...browserLaunch,
      },
    },
    {
      name: "learning-offers-browser",
      testMatch: "**/e2e/learning-offers.audit.ts",
      use: {
        ...devices["Desktop Chrome"],
        viewport: { width: 1280, height: 800 },
        contextOptions: { reducedMotion: "reduce" },
        ...browserLaunch,
      },
    },
    {
      name: "offer-review-browser",
      testMatch: "**/e2e/offer-review.audit.ts",
      use: {
        ...devices["Desktop Chrome"],
        viewport: { width: 1280, height: 800 },
        contextOptions: { reducedMotion: "reduce" },
        ...browserLaunch,
      },
    },
    ...["native-check-browser", "canonical-study-review-browser"].map((name) => ({
      name,
      testMatch: "**/e2e/native-check.audit.ts",
      use: {
        ...devices["Desktop Chrome"],
        viewport: { width: 1280, height: 800 },
        contextOptions: { reducedMotion: "reduce" },
        ...browserLaunch,
      },
    })),
    {
      // Run by `verify_responsibility_slice.py --phase history-search-browser`.
      name: "history-search-desktop",
      testMatch: "**/e2e/history-search.audit.ts",
      use: {
        ...devices["Desktop Chrome"],
        viewport: { width: 1280, height: 800 },
        contextOptions: { reducedMotion: "reduce" },
        ...browserLaunch,
      },
    },
    {
      name: "history-search-mobile",
      testMatch: "**/e2e/history-search.audit.ts",
      use: {
        ...devices["Pixel 7"],
        viewport: { width: 360, height: 780 },
        contextOptions: { reducedMotion: "reduce" },
        ...browserLaunch,
      },
    },
    {
      // Deterministic model fixture (spec/egm/design_draft_slice1.md TP14). Start the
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
      use: { ...devices["Desktop Chrome"], channel: "chrome", viewport: { width: 1600, height: 1000 }, actionTimeout: 15_000, screenshot: "only-on-failure" },
    },
    {
      name: "critical-turns",
      testMatch: "**/e2e/turn-lifecycle.audit.ts",
      use: { ...devices["Desktop Chrome"] },
    },
    {
      name: "multi-worker-turns-desktop",
      testMatch: multiWorkerSuite,
      use: { ...devices["Desktop Chrome"], contextOptions: { reducedMotion: "reduce" } },
    },
    {
      name: "multi-worker-turns-mobile",
      testMatch: multiWorkerSuite,
      use: { ...devices["iPhone 13"], contextOptions: { reducedMotion: "reduce" } },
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
