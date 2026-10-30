#!/usr/bin/env node
/**
 * Runs the deterministic e2e fixture stack (spec/egm/design_draft.md TP14):
 * a throwaway DEEPTUTOR_HOME, the backend on loopback with the scripted model
 * (DEEPTUTOR_TURN_E2E_FIXTURE=1), the Next dev server, then Playwright's
 * `lesson-journeys` project. Everything is torn down and the home deleted.
 *
 * Usage (from web/): node scripts/e2e-fixture-stack.mjs [extra playwright args]
 * Env: DEEPTUTOR_PYTHON (default ../.venv python), E2E_BACKEND_PORT (8011), E2E_WEB_PORT (3011),
 *      E2E_VERBOSE=1 (echo server output live)
 * Server output always goes to test-results/fixture-logs/; its tail is printed when a run fails.
 */
import { spawn, spawnSync } from "node:child_process";
import { copyFileSync, createWriteStream, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { freemem, tmpdir, totalmem } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { configureTypeIncludes } from "./next-type-includes.mjs";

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
const logDir = path.join(webDir, "test-results", "fixture-logs");
// A throwaway Next build dir per run, like the throwaway home: the dev server
// cannot be stopped gracefully on Windows, and a cache it was killed while
// writing served /chat as 404 on the next start. The developer's .next is
// never touched.
const distDir = ".next-e2e";
rmSync(path.join(webDir, distDir), { recursive: true, force: true });
// Next rewrites the checked-in next-env.d.ts and tsconfig.json for its dist
// dir. As in scripts/build.mjs: give it a throwaway tsconfig and restore both.
const generated = ["next-env.d.ts", "tsconfig.json"].map((name) => {
  const file = path.join(webDir, name);
  return [file, readFileSync(file, "utf8")];
});
const e2eTsconfig = path.join(webDir, `tsconfig.deeptutor-e2e-${process.pid}.json`);
writeFileSync(e2eTsconfig, configureTypeIncludes(generated[1][1], distDir), "utf8");
mkdirSync(logDir, { recursive: true });

const memory = (label) =>
  console.log(`[stack] memory ${label}: ${Math.round(freemem() / 2 ** 20)} MB free of ${Math.round(totalmem() / 2 ** 20)} MB`);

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
  DEEPTUTOR_LESSON_SELECTION_ACTIONS: process.env.DEEPTUTOR_LESSON_SELECTION_ACTIONS ?? "1",
};
const children = [];

// Output is always drained into a log file (an undrained pipe blocks the
// server once it fills) and echoed live only with E2E_VERBOSE.
function start(name, cmd, args, env, cwd) {
  const logPath = path.join(logDir, `${name}.log`);
  const log = createWriteStream(logPath);
  const child = spawn(cmd, args, { cwd, env, stdio: ["ignore", "pipe", "pipe"], shell: isWin && cmd === "npx" });
  for (const stream of [child.stdout, child.stderr]) {
    stream.on("data", (d) => {
      log.write(d);
      if (process.env.E2E_VERBOSE) process.stdout.write(`[${name}] ${d}`);
    });
  }
  child.on("exit", (code) => {
    if (!stopping) console.error(`[stack] ${name} exited early with code ${code}`);
  });
  children.push({ name, child, logPath });
  return child;
}

async function waitFor(url, label, timeoutMs) {
  const deadline = Date.now() + timeoutMs;
  let last = "no response";
  while (Date.now() < deadline) {
    try {
      const res = await fetch(url);
      // 200 only: a dev server with a broken cache answers /chat with 404.
      if (res.status === 200) return;
      last = `HTTP ${res.status}`;
    } catch {
      last = "not up yet";
    }
    await new Promise((r) => setTimeout(r, 1000));
  }
  throw new Error(`${label} was not ready at ${url} within ${timeoutMs / 1000}s (last: ${last})`);
}

function printLogTails() {
  for (const { name, logPath } of children) {
    try {
      const lines = readFileSync(logPath, "utf8").trimEnd().split("\n");
      console.log(`--- ${name} log (last 40 of ${lines.length} lines, full log: ${logPath})`);
      console.log(lines.slice(-40).join("\n"));
    } catch {
      /* no log */
    }
  }
}

let stopping = false;
async function teardown() {
  stopping = true;
  for (const { child } of children) {
    if (child.exitCode !== null || !child.pid) continue;
    // Ask first; force only what is still running a few seconds later.
    if (isWin) spawnSync("taskkill", ["/pid", String(child.pid), "/T"], { stdio: "ignore" });
    else child.kill("SIGTERM");
  }
  const deadline = Date.now() + 5000;
  while (Date.now() < deadline && children.some(({ child }) => child.exitCode === null)) {
    await new Promise((r) => setTimeout(r, 250));
  }
  for (const { child } of children) {
    if (child.exitCode !== null || !child.pid) continue;
    if (isWin) spawnSync("taskkill", ["/pid", String(child.pid), "/T", "/F"], { stdio: "ignore" });
    else child.kill("SIGKILL");
  }
  rmSync(home, { recursive: true, force: true });
  rmSync(path.join(webDir, distDir), { recursive: true, force: true });
  rmSync(e2eTsconfig, { force: true });
  for (const [file, contents] of generated) writeFileSync(file, contents, "utf8");
}

let exitCode = 1;
try {
  memory("at start");
  start("backend", python, ["-m", "deeptutor_cli.main", "serve", "--host", "127.0.0.1", "--port", backendPort], fixtureEnv, repoDir);
  await waitFor(`${apiBase}/health/live`, "backend", 120_000);
  start(
    "web",
    "npx",
    ["next", "dev", "-H", "127.0.0.1", "-p", webPort],
    { ...process.env, NEXT_PUBLIC_API_BASE: apiBase, NEXT_TELEMETRY_DISABLED: "1", DEEPTUTOR_NEXT_DIST_DIR: distDir, DEEPTUTOR_NEXT_TSCONFIG: path.basename(e2eTsconfig) },
    webDir,
  );
  await waitFor(`${webBase}/chat`, "web", 240_000);
  memory("with servers up");
  // Async, not spawnSync: a blocked event loop would stop draining the
  // servers' output above.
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
  memory("at end");
  if (exitCode !== 0) printLogTails();
  await teardown();
}
process.exit(exitCode);
