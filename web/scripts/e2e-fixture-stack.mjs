#!/usr/bin/env node
/**
 * Runs the deterministic e2e fixture stack (spec/egm/design_draft_slice1.md TP14):
 * a throwaway DEEPTUTOR_HOME, the backend on loopback with the scripted model
 * (DEEPTUTOR_TURN_E2E_FIXTURE=1), the Next dev server, then Playwright's
 * `lesson-journeys` project. Everything is torn down and the home deleted.
 *
 * Usage (from web/): node scripts/e2e-fixture-stack.mjs [--explainer | --figures | --living-document] [extra playwright args]
 * --explainer opts into the separate scripted Quiet journey and test-only
 * completion/TTS server. It does not change the default legacy lesson project.
 * --figures turns the lesson figures flag on, seeds stored figure lessons
 * (tests/e2e/fixtures/figure-seed.py) and runs the `figure-journeys` project.
 * --living-document writes the reader fixture PDFs into the throwaway home
 * (tests/e2e/fixtures/living-document-pdfs.py), keeps the living_document flag on
 * and runs the `living-document` project (the receipts harness, installed Chrome).
 * Env: DEEPTUTOR_PYTHON (default ../.venv python), E2E_BACKEND_PORT (8011), E2E_WEB_PORT (3011),
 *      E2E_VERBOSE=1 (echo server output live)
 * Server output always goes to test-results/fixture-logs/; its tail is printed when a run fails.
 */
import { spawn, spawnSync } from "node:child_process";
import { randomBytes } from "node:crypto";
import { copyFileSync, createWriteStream, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { freemem, tmpdir, totalmem } from "node:os";
import { createServer } from "node:net";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { configureTypeIncludes } from "./next-type-includes.mjs";

const webDir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const repoDir = path.resolve(webDir, "..");
const isWin = process.platform === "win32";
const explainer = process.argv.slice(2).includes("--explainer");
const figures = process.argv.slice(2).includes("--figures");
const livingDocument = process.argv.slice(2).includes("--living-document");
const playwrightArgs = process.argv.slice(2).filter(
  (arg) => arg !== "--explainer" && arg !== "--figures" && arg !== "--living-document",
);
const fixtureNonce = explainer ? randomBytes(24).toString("hex") : "";
const python =
  process.env.DEEPTUTOR_PYTHON ||
  path.join(repoDir, ".venv", isWin ? "Scripts/python.exe" : "bin/python");
const backendPort = process.env.E2E_BACKEND_PORT || "8011";
const webPort = process.env.E2E_WEB_PORT || "3011";
const apiBase = `http://127.0.0.1:${backendPort}`;
const webBase = `http://127.0.0.1:${webPort}`;
const logDir = path.join(webDir, "test-results", "fixture-logs");
// Refuse an existing runtime before touching generated inputs or build state.
await requireUnusedPort(backendPort);
await requireUnusedPort(webPort);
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
if (explainer) {
  const catalogPath = path.join(settingsDir, "model_catalog.json");
  const catalog = JSON.parse(readFileSync(catalogPath, "utf8"));
  catalog.services.tts = {
    active_profile_id: "e2e-media", active_model_id: "e2e-media-model",
    profiles: [{ id: "e2e-media", name: "Scripted native-media fixture", binding: "custom",
      base_url: `${apiBase}/__fixture_audio`, api_key: "",
      models: [{ id: "e2e-media-model", model: "e2e-silent-pcm", voice: "fixture", response_format: "wav" }] }],
  };
  writeFileSync(catalogPath, JSON.stringify(catalog), "utf8");
}

// Lesson flags are on inside the throwaway stack only; the journeys exercise them.
const fixtureEnv = {
  ...process.env,
  DEEPTUTOR_HOME: home,
  DEEPTUTOR_TURN_E2E_FIXTURE: "1",
  DEEPTUTOR_LESSON_EXPLORATIONS: process.env.DEEPTUTOR_LESSON_EXPLORATIONS ?? "1",
  DEEPTUTOR_LESSON_READER: process.env.DEEPTUTOR_LESSON_READER ?? "1",
  DEEPTUTOR_LESSON_GENERATION: process.env.DEEPTUTOR_LESSON_GENERATION ?? "1",
  DEEPTUTOR_LESSON_SELECTION_ACTIONS: process.env.DEEPTUTOR_LESSON_SELECTION_ACTIONS ?? "1",
  ...(figures ? { DEEPTUTOR_LESSON_FIGURES: "1" } : {}),
  // On by default (runtime_settings); pinned so a developer's env cannot turn it off here.
  ...(livingDocument ? { DEEPTUTOR_LESSON_LIVING_DOCUMENT: "1" } : {}),
  ...(explainer ? {
    DEEPTUTOR_EXPLAINER_E2E: "1", E2E_EXPLAINER_NONCE: fixtureNonce, E2E_BACKEND_PORT: backendPort,
    DEEPTUTOR_WORKSPACE_ROOT: path.join(home, "workspace"),
    DEEPTUTOR_LESSON_EXPLORATIONS: "1", DEEPTUTOR_LESSON_READER: "1",
    DEEPTUTOR_LESSON_GENERATION: "1", DEEPTUTOR_LESSON_SELECTION_ACTIONS: "1",
    DEEPTUTOR_LESSON_EXPLAINER: "1", DEEPTUTOR_LESSON_QUIET: "1", DEEPTUTOR_LESSON_INTERACTIVE: "0",
  } : {}),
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

async function requireUnusedPort(port) {
  await new Promise((resolve, reject) => {
    const probe = createServer();
    probe.once("error", () => reject(new Error(`Refusing to reuse occupied fixture port ${port}`)));
    probe.listen(Number(port), "127.0.0.1", () => probe.close(resolve));
  });
}

// The first turn lazy-loads the server's executor. Warm it before the Next
// compiler and Chrome compete for memory on small Windows machines.
async function warmScriptedTurn() {
  const socket = new WebSocket(`ws://127.0.0.1:${backendPort}/ws`);
  try {
    await new Promise((resolve, reject) => {
      const timeout = setTimeout(() => reject(new Error("Fixture turn warm-up timed out")), 120_000);
      const finish = (error) => {
        clearTimeout(timeout);
        if (error) reject(error);
        else resolve();
      };
      socket.addEventListener("open", () => socket.send(JSON.stringify({
        protocol_version: "2.0",
        type: "start_turn",
        client_submission_id: randomBytes(12).toString("hex"),
        content: "[[e2e:direct]] What is 2 + 2?",
      })));
      socket.addEventListener("message", ({ data }) => {
        const event = JSON.parse(data);
        if (event.type === "done") finish();
        if (event.type === "protocol_error" || event.type === "error") {
          finish(new Error(`Fixture warm-up failed: ${event.error_code || event.content || event.message}`));
        }
      });
      socket.addEventListener("error", () => finish(new Error("Fixture warm-up socket failed")));
      socket.addEventListener("close", () => finish(new Error("Fixture warm-up socket closed")));
    });
  } finally {
    socket.close();
  }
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
  start("backend", python, explainer
    ? [path.join(webDir, "tests", "e2e", "fixtures", "explainer-server.py")]
    : ["-m", "deeptutor_cli.main", "serve", "--host", "127.0.0.1", "--port", backendPort], fixtureEnv, repoDir);
  await waitFor(`${apiBase}/health/live`, "backend", 120_000);
  let livingDocumentPdfs = "";
  if (livingDocument) {
    await warmScriptedTurn();
    const made = spawnSync(python, [path.join(webDir, "tests", "e2e", "fixtures", "living-document-pdfs.py"),
      path.join(home, "fixtures")], { cwd: repoDir, env: fixtureEnv, encoding: "utf8" });
    if (made.status !== 0) throw new Error(`living-document PDFs failed: ${made.stderr}`);
    livingDocumentPdfs = made.stdout.trim().split(/\r?\n/).pop();
  }
  let figureSessions = "";
  if (figures) {
    const seeded = spawnSync(python, [path.join(webDir, "tests", "e2e", "fixtures", "figure-seed.py")],
      { cwd: repoDir, env: fixtureEnv, encoding: "utf8" });
    if (seeded.status !== 0) throw new Error(`figure seed failed: ${seeded.stderr}`);
    // The last line is the JSON; anything before it is import-time logging.
    figureSessions = seeded.stdout.trim().split(/\r?\n/).pop();
  }
  start(
    "web",
    process.execPath,
    [path.join(webDir, "node_modules", "next", "dist", "bin", "next"), "dev", "-H", "127.0.0.1", "-p", webPort],
    { ...process.env, NEXT_PUBLIC_API_BASE: apiBase, NEXT_TELEMETRY_DISABLED: "1", DEEPTUTOR_NEXT_DIST_DIR: distDir, DEEPTUTOR_NEXT_TSCONFIG: path.basename(e2eTsconfig) },
    webDir,
  );
  await waitFor(`${webBase}/chat`, "web", 240_000);
  if (livingDocument) {
    // A new chat navigates to this route while its first turn is streaming.
    // Compile the dynamic route before measuring that first navigation.
    await waitFor(`${webBase}/chat/fixture-route-warmup`, "session route", 240_000);
  }
  memory("with servers up");
  // Async, not spawnSync: a blocked event loop would stop draining the
  // servers' output above.
  exitCode = await new Promise((resolve) => {
    const run = spawn(
      process.execPath,
      // One worker: every journey shares one fixture backend and one dev server,
      // and parallel workers made the suite timing-dependent.
      [path.join(webDir, "node_modules", "@playwright", "test", "cli.js"), "test",
        `--project=${explainer ? "explainer-journeys" : figures ? "figure-journeys" : livingDocument ? "living-document" : "lesson-journeys"}`,
        // Playwright empties its output directory before launching a worker.
        // Keep the live fixture logs and the receipts report outside that sweep.
        ...(livingDocument ? ["--output=test-results/living-document-browser"] : []),
        "--workers=1", ...playwrightArgs],
      {
        cwd: webDir,
        stdio: "inherit",
        shell: false,
        env: { ...process.env, WEB_BASE_URL: webBase, E2E_API_BASE: apiBase, DEEPTUTOR_TURN_E2E_FIXTURE: "1",
          DEEPTUTOR_EXPLAINER_E2E: explainer ? "1" : "0", E2E_EXPLAINER_NONCE: fixtureNonce,
          E2E_FIGURE_SESSIONS: figureSessions, E2E_LD_PDF_DIR: livingDocumentPdfs },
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
