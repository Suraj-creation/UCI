import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import test from "node:test";

const generatedRoot = path.resolve(process.cwd(), "contracts", "generated");

test("generated turn protocol covers the complete v2 lifecycle", () => {
  const source = fs.readFileSync(
    path.join(generatedRoot, "turn-protocol.ts"),
    "utf8",
  );

  for (const value of [
    "queued",
    "running",
    "waiting_input",
    "recovering",
    "completed",
    "failed",
    "cancelled",
    "wait_for_input",
    "worker_lost",
    "protocol_version",
    "minimum_web_protocol_version",
  ]) {
    assert.match(source, new RegExp(value));
  }
});

test("generated OpenAPI types expose backend-owned browser models", () => {
  const source = fs.readFileSync(path.join(generatedRoot, "api.ts"), "utf8");

  for (const value of [
    "TurnRequest",
    "RuntimeStatus",
    "SessionSummary",
    "ErrorEnvelope",
  ]) {
    assert.match(source, new RegExp(value));
  }
});

test("contract checks preserve CRLF targets and report substantive drift", () => {
  const web = process.cwd();
  const parent = fs.realpathSync(os.tmpdir());
  const dependencies = fs.realpathSync(path.join(web, "node_modules"));
  const fixture = fs.mkdtempSync(
    path.join(parent, "deeptutor-contract-check-#"),
  );
  const link = path.join(fixture, "node_modules");
  const script = path.join(fixture, "scripts", "generate-contracts.mjs");
  const schema = path.join(fixture, "contracts", "schema");
  const outputs = ["api.ts", "turn-protocol.ts"].map((name) =>
    path.join(fixture, "contracts", "generated", name),
  );
  const buffers = () => outputs.map((target) => fs.readFileSync(target));
  const invoke = (args: string[]) => {
    const home = fs.mkdtempSync(path.join(fixture, "home-"));
    const env: Record<string, string | undefined> = {
      DEEPTUTOR_HOME: home,
      HOME: home,
      USERPROFILE: home,
      APPDATA: home,
      LOCALAPPDATA: home,
      TEMP: home,
      TMP: home,
      TMPDIR: home,
    };
    for (const key of [
      "PATH",
      "SystemRoot",
      "WINDIR",
      "COMSPEC",
      "PATHEXT",
      "LANG",
      "LC_ALL",
    ]) {
      if (process.env[key]) env[key] = process.env[key];
    }
    return spawnSync(process.execPath, [script, ...args], {
      cwd: fixture,
      // This is a standalone Node generator. Next's ambient NODE_ENV is not required.
      env: env as NodeJS.ProcessEnv,
      encoding: "utf8",
    });
  };

  try {
    fs.mkdirSync(path.dirname(script), { recursive: true });
    fs.copyFileSync(
      path.join(web, "scripts", "generate-contracts.mjs"),
      script,
    );
    fs.mkdirSync(schema, { recursive: true });
    fs.writeFileSync(
      path.join(schema, "openapi.json"),
      JSON.stringify({
        openapi: "3.1.0",
        info: { title: "Fixture", version: "1" },
        paths: {},
      }),
    );
    fs.writeFileSync(
      path.join(schema, "turn-protocol.json"),
      JSON.stringify({
        title: "FixtureTurn",
        type: "object",
        properties: { text: { type: "string" } },
      }),
    );
    fs.symlinkSync(
      dependencies,
      link,
      process.platform === "win32" ? "junction" : "dir",
    );
    const first = invoke([]);
    assert.equal(first.status, 0, first.stderr);
    for (const target of outputs) {
      const source = fs.readFileSync(target, "utf8");
      assert.ok(source.includes("\n"));
      fs.writeFileSync(target, source.replace(/\r?\n/g, "\r\n"));
    }
    const equivalent = buffers();
    for (const args of [["--check"], []]) {
      const checked = invoke(args);
      assert.equal(checked.status, 0, checked.stderr);
      assert.deepEqual(buffers(), equivalent);
    }
    fs.appendFileSync(outputs[0], "// substantive drift\n");
    const stale = buffers();
    const rejected = invoke(["--check"]);
    assert.equal(rejected.status, 1, rejected.stderr);
    assert.match(
      rejected.stderr,
      /Generated contract is stale: contracts\/generated\/api\.ts/,
    );
    assert.deepEqual(buffers(), stale);
  } finally {
    assert.equal(path.dirname(fs.realpathSync(fixture)), parent);
    assert.ok(path.basename(fixture).startsWith("deeptutor-contract-check-"));
    if (fs.lstatSync(link, { throwIfNoEntry: false })) {
      assert.ok(fs.lstatSync(link).isSymbolicLink());
      assert.equal(fs.realpathSync(link), dependencies);
      fs.unlinkSync(link);
    }
    fs.rmSync(fixture, { recursive: true });
  }
});
