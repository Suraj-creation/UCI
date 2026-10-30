#!/usr/bin/env node
/**
 * Runs the deterministic e2e fixture stack (spec/egm/design_draft.md TP14):
 * a throwaway DEEPTUTOR_HOME, the backend on loopback with the scripted model
 * (DEEPTUTOR_TURN_E2E_FIXTURE=1), the Next dev server, then Playwright's
 * `lesson-journeys` project. Everything is torn down and the home deleted.
 *
 * Usage (from web/): node scripts/e2e-fixture-stack.mjs [extra playwright args]
 * Env: DEEPTUTOR_PYTHON (default ../.venv python), E2E_BACKEND_PORT (8011), E2E_WEB_PORT (3011)
 */
import { spawn, spawnSync } from "node:child_process";
import { copyFileSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const webDir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const repoDir = path.resolve(webDir, "..");
const isWin = process.platform === "win32";
const python =
  process.env.DEEPTUTOR_PYTHON ||
  path.join(repoDir, ".venv", isWin ? "Scripts/python.exe" : "bin/python");
const backendPort = process.env.E2E_BACKEND_PORT || "8011";
const webPort = process.env.E2E_WEB_PORT || "3011";
const apiBase = `http://127.0.0.1:${backendPort}`;
const webBase = `http://127.0.0.1:${webPort}`;

// Throwaway home seeded the same way CI seeds pytest (.github/workflows/tests.yml).
const home = mkdtempSync(path.join(tmpdir(), "deeptutor-e2e-"));
const settingsDir = path.join(home, "data", "user", "settings");
mkdirSync(settingsDir, { recursive: true });
writeFileSync(path.join(settingsDir, "main.yaml"), "system:\n  language: en\nlogging:\n  level: WARNING\n");
copyFileSync(
  path.join(repoDir, "tests", "fixtures", "ci_model_catalog.json"),
  path.join(settingsDir, "model_catalog.json"),
);

// Lesson flags are on inside the throwaway stack only; the journeys exercise them.
const fixtureEnv = {
  ...process.env,
  DEEPTUTOR_HOME: home,
  DEEPTUTOR_TURN_E2E_FIXTURE: "1",
  DEEPTUTOR_LESSON_EXPLORATIONS: process.env.DEEPTUTOR_LESSON_EXPLORATIONS ?? "1",
  DEEPTUTOR_LESSON_READER: process.env.DEEPTUTOR_LESSON_READER ?? "1",
  DEEPTUTOR_LESSON_GENERATION: process.env.DEEPTUTOR_LESSON_GENERATION ?? "1",
};
const children = [];

function start(name, cmd, args, env, cwd) {
  const child = spawn(cmd, args, { cwd, env, stdio: ["ignore", "pipe", "pipe"], shell: isWin && cmd === "npx" });
  child.stdout.on("data", (d) => process.env.E2E_VERBOSE && process.stdout.write(`[${name}] ${d}`));
  child.stderr.on("data", (d) => process.env.E2E_VERBOSE && process.stderr.write(`[${name}] ${d}`));
  children.push(child);
  return child;
}

async function waitFor(url, label, timeoutMs) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    try {
      const res = await fetch(url);
      if (res.status < 500) return;
    } catch {
      /* not up yet */
    }
    await new Promise((r) => setTimeout(r, 1000));
  }
  throw new Error(`${label} did not come up at ${url} within ${timeoutMs / 1000}s (set E2E_VERBOSE=1 for logs)`);
}

function teardown() {
  for (const child of children) {
    if (child.exitCode !== null || !child.pid) continue;
    if (isWin) spawnSync("taskkill", ["/pid", String(child.pid), "/T", "/F"], { stdio: "ignore" });
    else child.kill("SIGTERM");
  }
  rmSync(home, { recursive: true, force: true });
}

let exitCode = 1;
try {
  start("backend", python, ["-m", "deeptutor_cli.main", "serve", "--host", "127.0.0.1", "--port", backendPort], fixtureEnv, repoDir);
  await waitFor(`${apiBase}/health/live`, "backend", 120_000);
  start(
    "web",
    "npx",
    ["next", "dev", "-H", "127.0.0.1", "-p", webPort],
    { ...process.env, NEXT_PUBLIC_API_BASE: apiBase, NEXT_TELEMETRY_DISABLED: "1" },
    webDir,
  );
  await waitFor(`${webBase}/chat`, "web", 240_000);
  // Async, not spawnSync: a blocked event loop stops draining the backend's
  // piped stdout/stderr, and once the pipe fills the backend blocks on a log
  // write mid-run.
  exitCode = await new Promise((resolve) => {
    const run = spawn(
      "npx",
      // One worker: every journey shares one fixture backend and one dev server,
      // and parallel workers made the suite timing-dependent.
      ["playwright", "test", "--project=lesson-journeys", "--workers=1", ...process.argv.slice(2)],
      {
        cwd: webDir,
        stdio: "inherit",
        shell: isWin,
        env: { ...process.env, WEB_BASE_URL: webBase, E2E_API_BASE: apiBase, DEEPTUTOR_TURN_E2E_FIXTURE: "1" },
      },
    );
    run.on("exit", (code) => resolve(code ?? 1));
    run.on("error", () => resolve(1));
  });
} catch (err) {
  console.error(String(err));
} finally {
  teardown();
}
process.exit(exitCode);
