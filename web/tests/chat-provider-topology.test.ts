import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";

const source = (relative: string) =>
  fs.readFileSync(path.resolve(process.cwd(), relative), "utf8");

test("workspace owns one runtime and Reading does not nest another", () => {
  assert.match(source("app/(workspace)/layout.tsx"), /ChatRuntimeProvider/);
  assert.doesNotMatch(
    source("app/(workspace)/learning/reading/layout.tsx"),
    /ChatRuntimeProvider|ChatStateAdapterProvider/,
  );
});

test("Mastery study inherits the workspace runtime without nesting", () => {
  assert.doesNotMatch(
    source("app/(workspace)/learning/mastery/[pathId]/sessions/layout.tsx"),
    /ChatRuntimeProvider/,
  );
});

test("the runtime provider mounts one live state owner", () => {
  const provider = source("features/chat/ChatRuntimeProvider.tsx");
  assert.match(provider, /ChatStateAdapterProvider/);
  assert.doesNotMatch(
    provider,
    /createChatStore|ChatActions|ChatStoreProvider/,
  );
  assert.match(provider, /cannot be nested/);
});

test("companion hosts stay route-local with exactly one workspace runtime", () => {
  const workspace = source("app/(workspace)/layout.tsx");
  assert.equal((workspace.match(/<ChatRuntimeProvider>/g) ?? []).length, 1);
  assert.equal((workspace.match(/<CompanionHost/g) ?? []).length, 1);
  assert.match(workspace, /floating=\{<CompanionHost mode="workspace"/);
  for (const file of [
    "app/(utility)/layout.tsx",
    "app/(settings)/settings/layout.tsx",
  ]) {
    const layout = source(file);
    assert.equal((layout.match(/<CompanionHost/g) ?? []).length, 1);
    assert.match(layout, /mode="handoff"/);
    assert.doesNotMatch(
      layout,
      /ChatRuntimeProvider|ChatStateAdapterProvider|useChatStateAdapter/,
    );
  }
  assert.doesNotMatch(source("app/(settings)/layout.tsx"), /AppShell/);
  assert.doesNotMatch(source("app/(settings)/layout.tsx"), /CompanionHost/);
  assert.match(
    source("app/(settings)/layout.tsx"),
    /<CapabilityGate>\{children\}<\/CapabilityGate>/,
  );
  assert.match(
    source("app/(settings)/settings/layout.tsx"),
    /<SettingsMain floating=\{<CompanionHost mode="handoff"/,
  );
  for (const file of [
    "app/layout.tsx",
    "app/(auth)/layout.tsx",
    "app/(admin)/layout.tsx",
  ]) {
    assert.doesNotMatch(
      source(file),
      /CompanionHost|ChatRuntimeProvider|ChatStateAdapterProvider/,
    );
  }
  assert.doesNotMatch(
    source("features/companion/CompanionHost.tsx"),
    /ChatRuntimeProvider|useChatStateAdapter|ChatStateAdapterProvider/,
  );
});
