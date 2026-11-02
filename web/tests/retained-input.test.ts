import test, { mock } from "node:test";
import assert from "node:assert/strict";
import {
  createRetainedInputLedger,
  retentionScopeKey,
  type RetainInput,
} from "../features/chat/model/retained-input";
import { storeFailedSubmissionDetailed, readFailedSubmission } from "../lib/failed-submissions";
import { updateRecoveryPrincipal } from "../lib/recovery-principal";
import { browserStorage } from "../shared/storage";

const scope = { principal: "user:learner", workspaceId: "workspace-a" };
const target = {
  kind: "home_unit" as const, key: "unit-a", revision: "revision-a",
  source: { sessionId: "home-a", messageId: "message-a", unitId: "unit-a", revision: "revision-a" },
};
const full = { local: "full" as const, session: "none" as const };

function setup() {
  let active: typeof scope | null = scope;
  let sequence = 0;
  const ledger = createRetainedInputLedger({
    scope, currentScope: () => active, newId: () => `id-${++sequence}`,
    persist: (_key, submission) => ({ submissionId: submission.submissionId!, ...full }),
  });
  return { ledger, changeScope: (next: typeof scope | null) => { active = next; } };
}

function question(content: string, extra: Record<string, unknown> = {}): RetainInput {
  return { intentId: `intent-${content}`, target, kind: "new_question", payload: {
    type: "start_turn", content, ...extra,
  } } as RetainInput;
}

test("full wire payload survives caller mutation and uncertain retries without normalizing empty fields", () => {
  const { ledger } = setup();
  const original = question("Why?", {
    attachments: [
      { type: "image", base64: "answer-image-bytes", filename: "answer.png", mime_type: "image/png" },
      { type: "image", url: "https://files.example/diagram.png", filename: "diagram.png" },
    ],
    notebook_references: [{ notebook_id: "notebook", record_ids: ["record"] }],
    history_references: [], book_references: [{ book_id: "book", page_ids: ["page"] }],
    question_notebook_references: [7], memory_references: [{ id: "memory" }],
    language: "zh", persona: "", llm_selection: null, knowledge_bases: [], tools: [],
    config: { selection: { passage: "original passage", empty: [], cleared: null }, zero: 0, enabled: false },
    selection_tutor_context: { source_session_id: "home-a", source_message_id: 9, selected_text: "original passage" },
    followup_question_context: { answer_image_filenames: ["answer.png"] },
    explanation_intent: { experience_id: "experience", intent_id: "intent-Why?", epoch: 3 },
  });
  const retained = ledger.retain(original);
  assert.equal(retained.accepted, true);
  if (!retained.accepted) return;
  assert.equal(retained.input.scope, retentionScopeKey(scope));
  assert.equal(retained.input.submissionId, "id-1");
  const attempt = ledger.beginDispatch("id-1", "reserved-session");
  assert.ok(attempt);
  const expected = {
    type: "start_turn", content: "Why?", client_submission_id: "id-1", session_id: "reserved-session",
    attachments: [
      { type: "image", base64: "answer-image-bytes", filename: "answer.png", mime_type: "image/png" },
      { type: "image", url: "https://files.example/diagram.png", filename: "diagram.png" },
    ],
    notebook_references: [{ notebook_id: "notebook", record_ids: ["record"] }],
    history_references: [], book_references: [{ book_id: "book", page_ids: ["page"] }],
    question_notebook_references: [7], memory_references: [{ id: "memory" }],
    language: "zh", persona: "", llm_selection: null, knowledge_bases: [], tools: [],
    config: { selection: { passage: "original passage", empty: [], cleared: null }, zero: 0, enabled: false },
    selection_tutor_context: { source_session_id: "home-a", source_message_id: 9, selected_text: "original passage" },
    followup_question_context: { answer_image_filenames: ["answer.png"] },
    explanation_intent: { experience_id: "experience", intent_id: "intent-Why?", epoch: 3 },
  };
  (original.payload as { content: string }).content = "changed";
  ((original.payload as { attachments: Array<{ base64?: string }> }).attachments)[0].base64 = "changed";
  assert.deepEqual(attempt.payload, expected);
  assert.equal(Object.hasOwn(attempt.payload, "reply_language_override"), false);
  assert.ok(Object.isFrozen(attempt.payload));
  assert.ok(Object.isFrozen((attempt.payload as { attachments: unknown[] }).attachments[0]));
  assert.equal(ledger.transition("id-1", attempt.generation, { outcome: "unconfirmed" }), true);
  assert.equal(ledger.retry("id-1").accepted, true);
  assert.equal(ledger.beginDispatch("id-1", "different-session"), null);
  assert.equal(ledger.transition("id-1", attempt.generation, { outcome: "unadmitted" }), true);
  const retry = ledger.beginDispatch("id-1", "different-session");
  assert.ok(retry);
  assert.deepEqual(retry.payload, expected);
  assert.equal(retry.submissionId, attempt.submissionId);
});

test("only newest input is runnable and deliberate recovery receives a fresh causal ID", () => {
  const { ledger } = setup();
  ledger.retain(question("B"));
  ledger.retain(question("C"));
  assert.equal(ledger.getSnapshot().latestId, "id-2");
  assert.equal(ledger.get("id-1")?.status, "superseded");
  assert.equal(ledger.get("id-1")?.retirementId, null);
  assert.equal(ledger.beginDispatch("id-1"), null);
  assert.deepEqual(ledger.retry("id-1"), { accepted: false, reason: "superseded" });
  assert.deepEqual(ledger.retain(question("B", { client_submission_id: "id-1" })),
    { accepted: false, reason: "superseded" });
  const restored = ledger.restore("id-1", { intentId: "restore-B" });
  assert.equal(restored.accepted, true);
  if (!restored.accepted) return;
  assert.equal(restored.input.submissionId, "id-3");
  assert.equal(restored.input.payload.content, "B");
  assert.equal(ledger.get("id-2")?.status, "superseded");
  assert.equal(ledger.getSnapshot().records.length, 3);
});

test("a late generation can update only its own historical binding", () => {
  const { ledger } = setup();
  ledger.retain(question("A"));
  const attempt = ledger.beginDispatch("id-1");
  assert.ok(attempt);
  ledger.retain(question("C"));
  const retirementId = ledger.get("id-1")?.retirementId;
  assert.ok(retirementId);
  assert.equal(ledger.transition("id-1", attempt.generation, {
    outcome: "accepted", submissionId: "id-1", sessionId: "session-a", turnId: "turn-a",
  }), true);
  assert.equal(ledger.get("id-1")?.status, "superseded");
  assert.equal(ledger.get("id-1")?.turnId, "turn-a");
  assert.equal(ledger.get("id-1")?.retirementId, retirementId);
  assert.equal(ledger.getSnapshot().latestId, "id-2");
  const current = ledger.get("id-2");
  assert.equal(ledger.transition("id-1", attempt.generation + 1, { outcome: "failed" }), false);
  assert.equal(ledger.get("id-2"), current);
});

test("a retirement receipt without terminal turn evidence cannot release a dispatched obsolete input", () => {
  const { ledger } = setup();
  ledger.retain(question("A"));
  ledger.beginDispatch("id-1");
  ledger.retain(question("C"));
  assert.equal(ledger.recordRetirement("id-1", { disposition: "settled", session_id: "session" }), false);
  assert.equal(ledger.get("id-1")?.retirement, null);
});

test("an admitted generation cannot be rebound or downgraded by a delayed admission result", () => {
  const { ledger } = setup();
  ledger.retain(question("A"));
  const attempt = ledger.beginDispatch("id-1");
  assert.ok(attempt);
  ledger.transition("id-1", attempt.generation, {
    outcome: "accepted", submissionId: "id-1", sessionId: "session", turnId: "correct-turn",
  });
  const admitted = ledger.get("id-1");
  assert.equal(ledger.transition("id-1", attempt.generation, {
    outcome: "accepted", submissionId: "id-1", sessionId: "session", turnId: "wrong-turn",
  }), false);
  assert.equal(ledger.transition("id-1", attempt.generation, { outcome: "unconfirmed" }), false);
  assert.equal(ledger.get("id-1"), admitted);
});

test("admission must match the frozen dispatch session before any turn has been bound", () => {
  for (const capturedSession of [undefined, "original-session"]) {
    const { ledger } = setup();
    ledger.retain(question("A", capturedSession ? { session_id: capturedSession } : {}));
    const attempt = ledger.beginDispatch("id-1", "original-session");
    assert.ok(attempt);
    const before = ledger.get("id-1");
    assert.equal(ledger.transition("id-1", attempt.generation, {
      outcome: "accepted", submissionId: "id-1", sessionId: "other-session", turnId: "turn-a",
    }), false);
    assert.equal(ledger.get("id-1"), before);
    assert.equal(ledger.transition("id-1", attempt.generation, {
      outcome: "accepted", submissionId: "id-1", sessionId: "original-session", turnId: "turn-a",
    }), true);
  }
});

test("same-turn replies cannot accept another turn or change a known parent session", () => {
  const { ledger } = setup();
  ledger.retain(question("A"));
  const parent = ledger.beginDispatch("id-1");
  assert.ok(parent);
  ledger.transition("id-1", parent.generation, {
    outcome: "accepted", submissionId: "id-1", sessionId: "session-a", turnId: "waiting-turn",
  });
  const reply = ledger.retain({ intentId: "reply", target, kind: "ask_user_reply",
    payload: { type: "submit_user_reply", turn_id: "waiting-turn", text: "answer" } });
  assert.equal(reply.accepted, true);
  if (!reply.accepted) return;
  const attempt = ledger.beginDispatch(reply.input.submissionId);
  assert.ok(attempt);
  const before = ledger.get(reply.input.submissionId);
  for (const binding of [
    { sessionId: "session-a", turnId: "other-turn" },
    { sessionId: "other-session", turnId: "waiting-turn" },
  ]) {
    assert.equal(ledger.transition(attempt.submissionId, attempt.generation, {
      outcome: "accepted", submissionId: attempt.submissionId, ...binding,
    }), false);
    assert.equal(ledger.get(attempt.submissionId), before);
  }
  assert.equal(ledger.transition(attempt.submissionId, attempt.generation, {
    outcome: "accepted", submissionId: attempt.submissionId, sessionId: "session-a", turnId: "waiting-turn",
  }), true);
});

test("retirement cannot contradict the admitted session or turn or claim that admission never happened", () => {
  for (const retirement of [
    { disposition: "settled" as const, session_id: "other-session", turn_id: "turn-a" },
    { disposition: "settled" as const, session_id: "session-a", turn_id: "other-turn" },
    { disposition: "fenced_unadmitted" as const, session_id: "session-a" },
  ]) {
    const { ledger } = setup();
    ledger.retain(question("A"));
    const attempt = ledger.beginDispatch("id-1");
    assert.ok(attempt);
    ledger.transition("id-1", attempt.generation, {
      outcome: "accepted", submissionId: "id-1", sessionId: "session-a", turnId: "turn-a",
    });
    ledger.retain(question("C"));
    const before = ledger.get("id-1");
    assert.equal(ledger.recordRetirement("id-1", retirement), false);
    assert.equal(ledger.get("id-1"), before);
  }
});

test("a retirement session cannot contradict routing frozen before admission", () => {
  const { ledger } = setup();
  ledger.retain(question("A"));
  ledger.beginDispatch("id-1", "reserved-session");
  ledger.retain(question("C"));
  const before = ledger.get("id-1");
  assert.equal(ledger.recordRetirement("id-1", {
    disposition: "fenced_unadmitted", session_id: "other-session",
  }), false);
  assert.equal(ledger.get("id-1"), before);
  assert.equal(ledger.recordRetirement("id-1", {
    disposition: "fenced_unadmitted", session_id: "reserved-session",
  }), true);
});

test("a generic negative reconciliation cannot erase a previously proved turn", () => {
  const { ledger } = setup();
  ledger.retain(question("A"));
  const attempt = ledger.beginDispatch("id-1", "session-a");
  assert.ok(attempt);
  ledger.transition("id-1", attempt.generation, {
    outcome: "accepted", submissionId: "id-1", sessionId: "session-a", turnId: "turn-a",
  });
  ledger.retry("id-1");
  const before = ledger.get("id-1");
  assert.equal(before?.status, "unconfirmed");
  assert.equal(ledger.transition("id-1", attempt.generation, { outcome: "unadmitted" }), false);
  assert.equal(ledger.get("id-1"), before);
  assert.equal(ledger.beginDispatch("id-1"), null);
});

test("retirement can bind one authorized later attempt whose admission receipt was lost", () => {
  const { ledger } = setup();
  ledger.retain(question("A"));
  const first = ledger.beginDispatch("id-1", "pinned-session");
  assert.ok(first);
  ledger.transition("id-1", first.generation, {
    outcome: "accepted", submissionId: "id-1", sessionId: "pinned-session", turnId: "turn-one",
  });
  ledger.retry("id-1");
  ledger.transition("id-1", first.generation, {
    outcome: "retryable", submissionId: "id-1", sessionId: "pinned-session", turnId: "turn-one", status: "failed",
  });
  const second = ledger.beginDispatch("id-1");
  assert.ok(second);
  ledger.transition("id-1", second.generation, { outcome: "unconfirmed" });
  ledger.retain(question("C"));
  const retirementId = ledger.get("id-1")?.retirementId;
  assert.ok(retirementId);
  assert.equal(ledger.recordRetirement("id-1", {
    disposition: "waiting", session_id: "pinned-session", turn_id: "turn-two",
  }), true);
  assert.equal(ledger.get("id-1")?.turnId, "turn-two");
  assert.equal(ledger.get("id-1")?.retirementId, retirementId);
  assert.equal(ledger.recordRetirement("id-1", {
    disposition: "settled", session_id: "pinned-session", turn_id: "unrelated-turn",
  }), false);
  assert.equal(ledger.recordRetirement("id-1", {
    disposition: "settled", session_id: "pinned-session", turn_id: "turn-two",
  }), true);
});

test("scope changes refuse retention, replay, dispatch and stale completion", () => {
  const { ledger, changeScope } = setup();
  ledger.retain(question("A"));
  const attempt = ledger.beginDispatch("id-1");
  assert.ok(attempt);
  changeScope({ principal: "user:other", workspaceId: "workspace-a" });
  assert.deepEqual(ledger.retain(question("B")), { accepted: false, reason: "scope_changed" });
  assert.deepEqual(ledger.retry("id-1"), { accepted: false, reason: "scope_changed" });
  assert.equal(ledger.beginDispatch("id-1"), null);
  assert.equal(ledger.transition("id-1", attempt.generation, { outcome: "failed" }), false);
});

test("media-only input is retained in full live memory even when persistence fails", () => {
  const ledger = createRetainedInputLedger({ scope, currentScope: () => scope, newId: () => "media-id",
    persist: () => { throw new Error("quota"); } });
  const retained = ledger.retain(question("", { attachments: [{ type: "image", base64: "media-bytes" }] }));
  assert.equal(retained.accepted, true);
  if (!retained.accepted) return;
  assert.deepEqual(retained.fidelity, { live: "full", local: "none", session: "none" });
  assert.equal((retained.input.payload.attachments as Array<{ base64: string }>)[0].base64, "media-bytes");
});

test("card replies keep command identity and refuse attachments instead of silently stripping them", () => {
  const { ledger } = setup();
  const refused = ledger.retain({ intentId: "reply", target, kind: "ask_user_reply", payload: {
    type: "submit_user_reply", turn_id: "waiting-turn", text: "look", attachments: [{ type: "image", base64: "bytes" }],
  } } as RetainInput);
  assert.deepEqual(refused, { accepted: false, reason: "unsupported_reply_media" });
  assert.equal(ledger.getSnapshot().records.length, 0);
  const accepted = ledger.retain({ intentId: "reply", target, kind: "ask_user_reply", payload: {
    type: "submit_user_reply", turn_id: "waiting-turn", text: "answer", answers: [{ questionId: "q1", text: "answer" }],
  } });
  assert.equal(accepted.accepted, true);
  if (!accepted.accepted) return;
  const attempt = ledger.beginDispatch(accepted.input.submissionId);
  assert.ok(attempt);
  assert.equal((attempt.payload as { command_id?: string }).command_id, accepted.input.submissionId);
  assert.equal(Object.hasOwn(attempt.payload, "client_submission_id"), false);
});

test("invalid or ephemeral payloads leave the existing runnable input intact", () => {
  const { ledger } = setup();
  ledger.retain(question("safe"));
  for (const payload of [
    { type: "start_turn", content: "", attachments: [] },
    { type: "start_turn", content: "look", attachments: [{ type: "image", url: "blob:temporary" }] },
    { type: "start_turn", content: "bad", config: { notJson: () => 1 } },
  ]) {
    assert.deepEqual(ledger.retain({ intentId: "bad", target, kind: "new_question", payload } as RetainInput),
      { accepted: false, reason: "invalid_payload" });
  }
  assert.equal(ledger.getSnapshot().latestId, "id-1");
});

test("full recovery is paused and reconciles its captured request; stripped recovery needs review", () => {
  const saved: Parameters<typeof storeFailedSubmissionDetailed>[1][] = [];
  const original = createRetainedInputLedger({ scope, currentScope: () => scope, newId: () => "recover-id",
    persist: (_key, submission) => { saved.push(submission); return { submissionId: submission.submissionId!, ...full }; } });
  original.retain(question("recover", { attachments: [{ type: "image", base64: "original-bytes" }] }));
  original.beginDispatch("recover-id", "original-session");
  const recovery = createRetainedInputLedger({ scope, currentScope: () => scope,
    persist: (_key, submission) => ({ submissionId: submission.submissionId!, local: "text", session: "full" }) });
  const stored = { ...saved.at(-1)!, capability: "chat", savedAt: 1 };
  const restored = recovery.recover(stored, "original-session");
  assert.equal(restored.accepted, true);
  if (!restored.accepted) return;
  assert.equal(recovery.getSnapshot().latestId, null);
  assert.deepEqual(restored.fidelity, { live: "full", local: "text", session: "full" });
  assert.equal(recovery.retry("recover-id").accepted, true);
  assert.equal(recovery.beginDispatch("recover-id"), null);
  assert.equal(recovery.get("recover-id")?.status, "unconfirmed");
  assert.deepEqual(recovery.recover({ ...stored, retryRequiresReview: true,
    requestSnapshot: { content: "recover", attachments: [] } }, "original-session"),
  { accepted: false, reason: "requires_review" });
});

test("late recovery cannot replace a live request generation or replay malformed metadata", () => {
  const saved: Parameters<typeof storeFailedSubmissionDetailed>[1][] = [];
  const ledger = createRetainedInputLedger({ scope, currentScope: () => scope, newId: () => "live-id",
    persist: (_key, submission) => { saved.push(submission); return { submissionId: submission.submissionId!, ...full }; } });
  ledger.retain(question("live"));
  const beforeDispatch = { ...saved[0], capability: "chat", savedAt: 1 };
  const attempt = ledger.beginDispatch("live-id");
  assert.ok(attempt);
  const current = ledger.get("live-id");
  ledger.recover(beforeDispatch, "session");
  assert.equal(ledger.get("live-id"), current);
  const malformed = { ...beforeDispatch, submissionId: "bad-id", requestSnapshot: {
    ...(beforeDispatch.requestSnapshot as Record<string, unknown>), client_submission_id: "bad-id",
    _explainer_retained: { v: 1, scope, target, intentId: "bad", kind: "not-a-kind", localSequence: -5, status: "unknown" },
  } };
  assert.deepEqual(ledger.recover(malformed, "session"), { accepted: false, reason: "requires_review" });
  assert.equal(ledger.get("bad-id"), undefined);
});

test("recovery reobserves retirement instead of trusting a saved contradictory fence receipt", () => {
  const saved: Parameters<typeof storeFailedSubmissionDetailed>[1][] = [];
  let id = 0;
  const original = createRetainedInputLedger({ scope, currentScope: () => scope, newId: () => `id-${++id}`,
    persist: (_key, submission) => { saved.push(submission); return { submissionId: submission.submissionId!, ...full }; } });
  original.retain(question("A"));
  const attempt = original.beginDispatch("id-1", "session-a");
  assert.ok(attempt);
  original.transition("id-1", attempt.generation, {
    outcome: "accepted", submissionId: "id-1", sessionId: "session-a", turnId: "turn-a",
  });
  original.retain(question("C"));
  original.recordRetirement("id-1", { disposition: "settled", session_id: "session-a", turn_id: "turn-a" });
  const source = saved.filter(record => record.submissionId === "id-1").at(-1)!;
  const snapshot = source.requestSnapshot as Record<string, unknown>;
  const restored = setup().ledger;
  const result = restored.recover({ ...source, capability: "chat", savedAt: 1, requestSnapshot: {
    ...snapshot, _explainer_retained: { ...(snapshot._explainer_retained as object),
      retirement: { disposition: "settled", session_id: "wrong-session", turn_id: "wrong-turn" },
    },
  } }, "session-a");
  assert.equal(result.accepted, true);
  assert.equal(restored.get("id-1")?.retirement, null);
  assert.equal(restored.get("id-1")?.sessionId, "session-a");
  assert.equal(restored.get("id-1")?.turnId, "turn-a");
});

test("recovery preserves only retry lineage already consumed by a frozen later dispatch", () => {
  for (const laterDispatched of [false, true]) {
    const saved: Parameters<typeof storeFailedSubmissionDetailed>[1][] = [];
    let id = 0;
    const original = createRetainedInputLedger({ scope, currentScope: () => scope, newId: () => `id-${++id}`,
      persist: (_key, submission) => { saved.push(submission); return { submissionId: submission.submissionId!, ...full }; } });
    original.retain(question("A"));
    const first = original.beginDispatch("id-1", "pinned-session");
    assert.ok(first);
    original.transition("id-1", first.generation, {
      outcome: "accepted", submissionId: "id-1", sessionId: "pinned-session", turnId: "turn-one",
    });
    original.retry("id-1");
    original.transition("id-1", first.generation, {
      outcome: "retryable", submissionId: "id-1", sessionId: "pinned-session", turnId: "turn-one", status: "cancelled",
    });
    if (laterDispatched) assert.ok(original.beginDispatch("id-1"));
    original.retain(question("C"));
    const source = saved.filter(record => record.submissionId === "id-1").at(-1)!;
    const restored = setup().ledger;
    assert.equal(restored.recover({ ...source, capability: "chat", savedAt: 1 }, "pinned-session").accepted, true);
    assert.equal(restored.getSnapshot().latestId, null);
    assert.equal(restored.recordRetirement("id-1", {
      disposition: "settled", session_id: "pinned-session", turn_id: "turn-two",
    }), laterDispatched);
    if (laterDispatched) {
      assert.equal(restored.recordRetirement("id-1", {
        disposition: "settled", session_id: "pinned-session", turn_id: "turn-three",
      }), false);
    }
  }
});

test("detailed persistence reports both local degradation and the surviving full tab copy", () => {
  updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: "learner" });
  const stores = { local: new Map<string, string>(), session: new Map<string, string>() };
  const patches = [
    mock.method(browserStorage, "listRaw", (area: "local" | "session", prefix: string) =>
      [...stores[area]].filter(([key]) => key.startsWith(prefix))),
    mock.method(browserStorage, "readRaw", (area: "local" | "session", key: string) => stores[area].get(key) ?? null),
    mock.method(browserStorage, "removeRaw", (area: "local" | "session", key: string) => stores[area].delete(key)),
    mock.method(browserStorage, "writeRaw", (area: "local" | "session", key: string, value: string) => {
      if (area === "local" && value.length > 800) return false;
      stores[area].set(key, value); return true;
    }),
  ];
  try {
    const receipt = storeFailedSubmissionDetailed("session", {
      content: "with image", submissionId: "quota-id", requestSnapshot: {
        content: "with image", attachments: [{ type: "image", base64: "A".repeat(2_000) }],
      },
    });
    assert.deepEqual(receipt, { submissionId: "quota-id", local: "text", session: "full" });
    assert.equal(readFailedSubmission("session")?.retryRequiresReview, undefined);
    assert.ok(JSON.stringify(readFailedSubmission("session")?.requestSnapshot).includes("A".repeat(2_000)));
  } finally {
    patches.forEach(patch => patch.mock.restore());
    updateRecoveryPrincipal(null);
  }
});
