import test from "node:test";
import assert from "node:assert/strict";
import { createRetainedInputLedger, type RetainInput } from "../features/chat/model/retained-input";
import {
  SubmissionSettlementClient,
  createSubmissionAdmissionPump,
  type AdmissionAttempt,
  type AdmissionResult,
} from "../features/chat/transport/SubmissionSettlementClient";

const scope = { principal: "user:learner", workspaceId: "original workspace" };
const target = { kind: "home_unit" as const, key: "unit", revision: "revision",
  source: { sessionId: "home", messageId: "message", unitId: "unit", revision: "revision" } };
const question = (content: string): RetainInput => ({ intentId: content, target, kind: "new_question",
  payload: { type: "start_turn", content, config: { selection: content }, attachments: [{ type: "image", base64: content }] } });

function setup() {
  let active: typeof scope | null = scope;
  let id = 0;
  const ledger = createRetainedInputLedger({ scope, currentScope: () => active, newId: () => `id-${++id}`,
    persist: (_key, submission) => ({ submissionId: submission.submissionId!, local: "full", session: "none" }) });
  let time = 0;
  const delays: number[] = [];
  return { ledger, currentScope: () => active, changeScope: (next: typeof scope | null) => { active = next; },
    now: () => time, delay: async (ms: number) => { delays.push(ms); time += ms; }, delays };
}

const accepted = (attempt: AdmissionAttempt): AdmissionResult => ({ outcome: "accepted",
  submissionId: attempt.submissionId,
  sessionId: attempt.payload.type === "start_turn" && attempt.payload.session_id ? attempt.payload.session_id : "session",
  turnId: `turn-${attempt.submissionId}` });

test("settlement pins original scope and preserves stable IDs in the exact HTTP body", async () => {
  const requests: Array<{ url: string; init?: RequestInit }> = [];
  const client = new SubmissionSettlementClient({ currentScope: () => scope,
    fetch: async (url, init) => { requests.push({ url: String(url), init });
      return new Response(JSON.stringify({ disposition: "fenced_unadmitted", session_id: "reserved", turn_id: null })); } });
  assert.deepEqual(await client.settle({ scope, submissionId: "old", retirementId: "retirement" }),
    { disposition: "fenced_unadmitted", session_id: "reserved" });
  assert.equal(requests[0].url, "/api/sessions/submission-settlement?dt_workspace=original+workspace");
  assert.deepEqual(JSON.parse(String(requests[0].init?.body)), { submission_id: "old", retirement_id: "retirement" });
  assert.equal(requests[0].init?.cache, "no-store");
});

test("a response after scope change grants no settlement authority", async () => {
  let active = scope;
  const client = new SubmissionSettlementClient({ currentScope: () => active,
    fetch: async () => { active = { ...scope, principal: "user:other" };
      return new Response(JSON.stringify({ disposition: "settled", session_id: "session", turn_id: "turn" })); } });
  await assert.rejects(client.settle({ scope, submissionId: "old", retirementId: "retirement" }), /scope/i);
});

test("malformed or contradictory settlement receipts never release pending input", async () => {
  for (const body of [
    { disposition: "settled", session_id: "session" },
    { disposition: "waiting", session_id: "", turn_id: "turn" },
    { disposition: "fenced_unadmitted", session_id: "session", turn_id: "unexpected" },
    { disposition: "unknown", session_id: "session" },
  ]) {
    const client = new SubmissionSettlementClient({ currentScope: () => scope,
      fetch: async () => new Response(JSON.stringify(body)) });
    await assert.rejects(client.settle({ scope, submissionId: "old", retirementId: "retirement" }));
  }
});

test("waiting retirement drains before only newest C starts with its complete context", async () => {
  const fixture = setup();
  fixture.ledger.retain(question("A"));
  fixture.ledger.beginDispatch("id-1");
  fixture.ledger.retain(question("B"));
  fixture.ledger.retain(question("C"));
  const retired: Array<{ submissionId: string; retirementId: string }> = [];
  const starts: AdmissionAttempt[] = [];
  const pump = createSubmissionAdmissionPump({ ...fixture,
    settle: async request => { retired.push(request); return retired.length === 1
      ? { disposition: "waiting", session_id: "reserved", turn_id: "old-turn" }
      : { disposition: "settled", session_id: "reserved", turn_id: "old-turn" }; },
    start: async attempt => { starts.push(attempt); return accepted(attempt); },
    reconcile: async () => ({ outcome: "unconfirmed" }),
  });
  assert.equal((await pump.run()).outcome, "admitted");
  assert.equal(retired.length, 2);
  assert.equal(retired[0].submissionId, "id-1");
  assert.equal(retired[0].retirementId, retired[1].retirementId);
  assert.deepEqual(starts.map(attempt => attempt.payload), [{ type: "start_turn", content: "C",
    config: { selection: "C" }, attachments: [{ type: "image", base64: "C" }], client_submission_id: "id-4", session_id: "reserved" }]);
  assert.equal(fixture.ledger.get("id-2")?.status, "superseded");
});

test("retirement of another passage never binds its child session to the new passage", async () => {
  const fixture = setup();
  fixture.ledger.retain(question("A"));
  fixture.ledger.beginDispatch("id-1");
  fixture.ledger.retain({ ...question("B"), target: { ...target, key: "another-passage" } });
  const starts: AdmissionAttempt[] = [];
  const pump = createSubmissionAdmissionPump({ ...fixture,
    settle: async () => ({ disposition: "fenced_unadmitted", session_id: "old-child" }),
    start: async attempt => { starts.push(attempt); return accepted(attempt); },
    reconcile: async () => ({ outcome: "unconfirmed" }),
  });
  assert.equal((await pump.run()).outcome, "admitted");
  assert.equal("session_id" in starts[0].payload, false);
});

test("drain without replacement retains uncertainty until its dispatched submission is fenced", async () => {
  const fixture = setup();
  fixture.ledger.retain(question("A"));
  fixture.ledger.beginDispatch("id-1");
  fixture.ledger.supersede();
  let waiting = true;
  const pump = createSubmissionAdmissionPump({ ...fixture,
    settle: async () => waiting ? { disposition: "waiting", session_id: "child", turn_id: "turn" }
      : { disposition: "settled", session_id: "child", turn_id: "turn" },
    start: async () => { throw new Error("Drain cannot start a question"); },
    reconcile: async () => ({ outcome: "unconfirmed" }),
  });
  assert.equal((await pump.run()).outcome, "retained");
  waiting = false;
  assert.equal((await pump.run()).outcome, "idle");
});

test("new input during settlement replaces B before admission", async () => {
  const fixture = setup();
  fixture.ledger.retain(question("A"));
  fixture.ledger.beginDispatch("id-1");
  fixture.ledger.retain(question("B"));
  const starts: string[] = [];
  const pump = createSubmissionAdmissionPump({ ...fixture,
    settle: async () => { fixture.ledger.retain(question("C"));
      return { disposition: "fenced_unadmitted", session_id: "reserved" }; },
    start: async attempt => { starts.push(attempt.payload.type === "start_turn" ? attempt.payload.content : "reply"); return accepted(attempt); },
    reconcile: async () => ({ outcome: "unconfirmed" }),
  });
  assert.equal((await pump.run()).outcome, "admitted");
  assert.deepEqual(starts, ["C"]);
});

test("contradictory settlement preserves old authority and never routes or starts C", async () => {
  for (const receipt of [
    { disposition: "settled" as const, session_id: "other-session", turn_id: "other-turn" },
    { disposition: "fenced_unadmitted" as const, session_id: "session-a" },
  ]) {
    const fixture = setup();
    fixture.ledger.retain(question("A"));
    const first = fixture.ledger.beginDispatch("id-1");
    assert.ok(first);
    fixture.ledger.transition("id-1", first.generation, {
      outcome: "accepted", submissionId: "id-1", sessionId: "session-a", turnId: "turn-a",
    });
    const retainedC = fixture.ledger.retain(question("C"));
    assert.equal(retainedC.accepted, true);
    if (!retainedC.accepted) return;
    const obsolete = fixture.ledger.get("id-1");
    let starts = 0;
    const pump = createSubmissionAdmissionPump({ ...fixture, settle: async () => receipt,
      start: async attempt => { starts += 1; return accepted(attempt); },
      reconcile: async () => ({ outcome: "unconfirmed" }),
    });
    assert.deepEqual(await pump.run(), { outcome: "retained", submissionId: retainedC.input.submissionId, reason: "unconfirmed" });
    assert.equal(starts, 0);
    assert.equal(fixture.ledger.get("id-1"), obsolete);
    assert.equal(fixture.ledger.get(retainedC.input.submissionId)?.dispatchPayload, null);
  }
});

test("retiring a first dispatch uses its frozen reserved session even before a receipt", async () => {
  const fixture = setup();
  fixture.ledger.retain(question("A"));
  fixture.ledger.beginDispatch("id-1", "reserved-session");
  fixture.ledger.retain(question("C"));
  const requests: Array<string | undefined> = [];
  const pump = createSubmissionAdmissionPump({ ...fixture,
    settle: async request => { requests.push(request.sessionId);
      return { disposition: "fenced_unadmitted", session_id: "reserved-session" }; },
    start: async attempt => ({ ...accepted(attempt), sessionId: "reserved-session" }),
    reconcile: async () => ({ outcome: "unconfirmed" }),
  });
  assert.equal((await pump.run()).outcome, "admitted");
  assert.deepEqual(requests, ["reserved-session"]);
});

test("a card reply resumes its waiting turn and later interruption retires the parent submission", async () => {
  const fixture = setup();
  fixture.ledger.retain(question("A"));
  const first = fixture.ledger.beginDispatch("id-1");
  assert.ok(first);
  fixture.ledger.transition("id-1", first.generation, {
    outcome: "accepted", submissionId: "id-1", sessionId: "session", turnId: "waiting-turn",
  });
  fixture.ledger.retain({ intentId: "reply", target, kind: "ask_user_reply",
    payload: { type: "submit_user_reply", turn_id: "waiting-turn", text: "answer" } });
  const settlements: string[] = [];
  const starts: string[] = [];
  const pump = createSubmissionAdmissionPump({ ...fixture,
    settle: async request => { settlements.push(request.submissionId);
      return { disposition: "settled", session_id: "session", turn_id: "waiting-turn" }; },
    start: async attempt => { starts.push(attempt.payload.type); return {
      outcome: "accepted", submissionId: attempt.submissionId, sessionId: "session",
      turnId: attempt.payload.type === "submit_user_reply" ? "waiting-turn" : "new-turn",
    }; },
    reconcile: async () => ({ outcome: "unconfirmed" }),
  });
  assert.equal((await pump.run()).outcome, "admitted");
  assert.deepEqual(settlements, []);
  assert.deepEqual(starts, ["submit_user_reply"]);
  fixture.ledger.retain(question("C"));
  assert.equal((await pump.run()).outcome, "admitted");
  assert.deepEqual(settlements, ["id-1"]);
  assert.deepEqual(starts, ["submit_user_reply", "start_turn"]);
});

test("fenced-unadmitted uses named busy backoff without changing the captured request", async () => {
  const fixture = setup();
  fixture.ledger.retain(question("A"));
  fixture.ledger.beginDispatch("id-1");
  fixture.ledger.retain(question("C"));
  const starts: AdmissionAttempt[] = [];
  const pump = createSubmissionAdmissionPump({ ...fixture,
    settle: async () => ({ disposition: "fenced_unadmitted", session_id: "reserved" }),
    start: async attempt => { starts.push(attempt); return starts.length <= 5
      ? { outcome: "busy", code: "active_turn_conflict" } : accepted(attempt); },
    reconcile: async () => ({ outcome: "unconfirmed" }),
  });
  assert.equal((await pump.run()).outcome, "admitted");
  assert.deepEqual(fixture.delays, [100, 200, 400, 800, 1_000]);
  assert.equal(new Set(starts.map(attempt => attempt.submissionId)).size, 1);
  assert.ok(starts.every(attempt => JSON.stringify(attempt.payload) === JSON.stringify(starts[0].payload)));
});

test("busy observation stops at fifteen seconds and leaves the latest payload retryable", async () => {
  const fixture = setup();
  fixture.ledger.retain(question("C"));
  const pump = createSubmissionAdmissionPump({ ...fixture,
    settle: async () => { throw new Error("no obsolete input"); },
    start: async () => ({ outcome: "busy", code: "active_turn_conflict" }),
    reconcile: async () => ({ outcome: "unconfirmed" }),
  });
  const result = await pump.run();
  assert.deepEqual(result, { outcome: "retained", submissionId: "id-1", reason: "busy" });
  assert.equal(fixture.delays.reduce((sum, value) => sum + value, 0), 15_000);
  assert.equal(fixture.ledger.retry("id-1").accepted, true);
});

test("lost admission receipt reconciles the same ID before any resend", async () => {
  const fixture = setup();
  fixture.ledger.retain(question("C"));
  let starts = 0;
  let reconciles = 0;
  const pump = createSubmissionAdmissionPump({ ...fixture,
    settle: async () => { throw new Error("no obsolete input"); },
    start: async () => { starts += 1; return { outcome: "unconfirmed" }; },
    reconcile: async attempt => { reconciles += 1; return accepted(attempt); },
  });
  assert.deepEqual(await pump.run(), { outcome: "retained", submissionId: "id-1", reason: "unconfirmed" });
  fixture.ledger.retry("id-1");
  assert.equal((await pump.run()).outcome, "admitted");
  assert.equal(starts, 1);
  assert.equal(reconciles, 1);
});

test("authoritative unadmitted reconciliation permits only the identical uncertain request", async () => {
  const fixture = setup();
  fixture.ledger.retain(question("C"));
  const requests: string[] = [];
  let reconciled = false;
  const pump = createSubmissionAdmissionPump({ ...fixture,
    settle: async () => { throw new Error("no obsolete input"); },
    start: async attempt => { requests.push(JSON.stringify(attempt.payload));
      return requests.length === 1 ? { outcome: "unconfirmed" } : accepted(attempt); },
    reconcile: async () => { reconciled = true; return { outcome: "unadmitted" }; },
  });
  await pump.run();
  assert.equal((await pump.run()).outcome, "admitted");
  assert.equal(reconciled, true);
  assert.equal(requests.length, 2);
  assert.equal(requests[0], requests[1]);
});

test("an unadmitted result from start returns retained after one call without a microtask loop", async () => {
  const fixture = setup();
  fixture.ledger.retain(question("C"));
  let starts = 0;
  const pump = createSubmissionAdmissionPump({ ...fixture,
    settle: async () => { throw new Error("no obsolete input"); },
    start: async () => { starts += 1; if (starts > 1) throw new Error("unexpected immediate resend");
      return { outcome: "unadmitted" }; },
    reconcile: async () => ({ outcome: "unconfirmed" }),
  });
  assert.deepEqual(await pump.run(), { outcome: "retained", submissionId: "id-1", reason: "unconfirmed" });
  assert.equal(starts, 1);
  assert.equal(fixture.ledger.get("id-1")?.status, "unconfirmed");
});

test("matching failed-turn retry proof permits one new generation with the same ID and request", async () => {
  for (const status of ["failed", "cancelled"] as const) {
    const fixture = setup();
    fixture.ledger.retain(question("A"));
    const first = fixture.ledger.beginDispatch("id-1", "pinned-session");
    assert.ok(first);
    fixture.ledger.transition("id-1", first.generation, {
      outcome: "accepted", submissionId: "id-1", sessionId: "pinned-session", turnId: "prior-turn",
    });
    fixture.ledger.retry("id-1");
    const starts: AdmissionAttempt[] = [];
    const pump = createSubmissionAdmissionPump({ ...fixture,
      settle: async () => { throw new Error("no obsolete input"); },
      reconcile: async () => ({ outcome: "retryable", submissionId: "id-1", sessionId: "pinned-session",
        turnId: "prior-turn", status }),
      start: async attempt => { starts.push(attempt); return {
        outcome: "accepted", submissionId: attempt.submissionId, sessionId: "pinned-session", turnId: "retry-turn",
      }; },
    });
    assert.deepEqual(await pump.run(), { outcome: "admitted", submissionId: "id-1", sessionId: "pinned-session", turnId: "retry-turn" });
    assert.equal(starts.length, 1);
    assert.equal(starts[0].generation, first.generation + 1);
    assert.equal(JSON.stringify(starts[0].payload), JSON.stringify(first.payload));
    assert.equal(fixture.ledger.transition("id-1", first.generation, {
      outcome: "accepted", submissionId: "id-1", sessionId: "pinned-session", turnId: "late-turn",
    }), false);
  }
});

test("C drains an authorized retried turn after its SESSION receipt was lost", async () => {
  const fixture = setup();
  fixture.ledger.retain(question("A"));
  const first = fixture.ledger.beginDispatch("id-1", "pinned-session");
  assert.ok(first);
  fixture.ledger.transition("id-1", first.generation, {
    outcome: "accepted", submissionId: "id-1", sessionId: "pinned-session", turnId: "turn-one",
  });
  fixture.ledger.retry("id-1");
  fixture.ledger.transition("id-1", first.generation, {
    outcome: "retryable", submissionId: "id-1", sessionId: "pinned-session", turnId: "turn-one", status: "failed",
  });
  assert.ok(fixture.ledger.beginDispatch("id-1"));
  const inputC = fixture.ledger.retain(question("C"));
  assert.equal(inputC.accepted, true);
  if (!inputC.accepted) return;
  const retirements: Array<{ submissionId: string; retirementId: string }> = [];
  const starts: AdmissionAttempt[] = [];
  const pump = createSubmissionAdmissionPump({ ...fixture,
    settle: async request => { retirements.push(request); return { disposition: retirements.length === 1 ? "waiting" : "settled",
      session_id: "pinned-session", turn_id: "turn-two" }; },
    start: async attempt => { starts.push(attempt); return accepted(attempt); },
    reconcile: async () => { throw new Error("obsolete input uses settlement"); },
  });
  assert.equal((await pump.run()).outcome, "admitted");
  assert.equal(starts.length, 1);
  assert.equal(starts[0].submissionId, inputC.input.submissionId);
  assert.equal((starts[0].payload as { content: string; session_id: string }).content, "C");
  assert.equal((starts[0].payload as { session_id: string }).session_id, "pinned-session");
  assert.equal(retirements[0].submissionId, "id-1");
  assert.equal(retirements[0].retirementId, retirements[1].retirementId);
  assert.equal(fixture.ledger.get("id-1")?.turnId, "turn-two");
});

test("known positive admission cannot be resent on absent or mismatched retry evidence", async () => {
  for (const evidence of [
    { outcome: "unadmitted" as const },
    { outcome: "retryable" as const, submissionId: "id-1", sessionId: "wrong-session", turnId: "prior-turn", status: "failed" as const },
    { outcome: "retryable" as const, submissionId: "id-1", sessionId: "pinned-session", turnId: "wrong-turn", status: "failed" as const },
    { outcome: "retryable" as const, submissionId: "wrong-submission", sessionId: "pinned-session", turnId: "prior-turn", status: "cancelled" as const },
  ]) {
    const fixture = setup();
    fixture.ledger.retain(question("A"));
    const first = fixture.ledger.beginDispatch("id-1", "pinned-session");
    assert.ok(first);
    fixture.ledger.transition("id-1", first.generation, {
      outcome: "accepted", submissionId: "id-1", sessionId: "pinned-session", turnId: "prior-turn",
    });
    fixture.ledger.retry("id-1");
    let starts = 0;
    const pump = createSubmissionAdmissionPump({ ...fixture,
      settle: async () => { throw new Error("no obsolete input"); }, reconcile: async () => evidence,
      start: async attempt => { starts += 1; return accepted(attempt); },
    });
    assert.deepEqual(await pump.run(), { outcome: "retained", submissionId: "id-1", reason: "unconfirmed" });
    assert.equal(starts, 0);
    assert.equal(fixture.ledger.get("id-1")?.sessionId, "pinned-session");
    assert.equal(fixture.ledger.get("id-1")?.turnId, "prior-turn");
  }
});

test("cancellation during retirement leaves C retained and ignores the late fence response", async () => {
  const fixture = setup();
  fixture.ledger.retain(question("A"));
  fixture.ledger.beginDispatch("id-1");
  fixture.ledger.retain(question("C"));
  let release!: (value: { disposition: "fenced_unadmitted"; session_id: string }) => void;
  let starts = 0;
  const pump = createSubmissionAdmissionPump({ ...fixture,
    settle: () => new Promise(resolve => { release = resolve; }),
    start: async attempt => { starts += 1; return accepted(attempt); },
    reconcile: async () => ({ outcome: "unconfirmed" }),
  });
  const controller = new AbortController();
  const pending = pump.run({ signal: controller.signal });
  controller.abort();
  assert.deepEqual(await pending, { outcome: "stale" });
  release({ disposition: "fenced_unadmitted", session_id: "reserved" });
  await Promise.resolve();
  assert.equal(starts, 0);
  assert.equal(fixture.ledger.get("id-1")?.retirement, null);
  assert.equal(fixture.ledger.getSnapshot().latestId, "id-2");
});

test("a newer pump generation admits C while an obsolete start ignores cancellation", async () => {
  const fixture = setup();
  fixture.ledger.retain(question("A"));
  let release!: (value: AdmissionResult) => void;
  let oldAttempt!: AdmissionAttempt;
  const pump = createSubmissionAdmissionPump({ ...fixture,
    settle: async () => ({ disposition: "fenced_unadmitted", session_id: "reserved" }),
    start: attempt => attempt.payload.type === "start_turn" && attempt.payload.content === "A"
      ? new Promise(resolve => { oldAttempt = attempt; release = resolve; }) : Promise.resolve(accepted(attempt)),
    reconcile: async () => ({ outcome: "unconfirmed" }),
  });
  const oldRun = pump.run();
  fixture.ledger.retain(question("C"));
  const current = await pump.run();
  assert.equal(current.outcome, "admitted");
  release(accepted(oldAttempt));
  assert.deepEqual(await oldRun, { outcome: "stale" });
  const latestId = fixture.ledger.getSnapshot().latestId!;
  assert.equal(fixture.ledger.get(latestId)?.payload.type, "start_turn");
  assert.equal((fixture.ledger.get(latestId)?.payload as { content: string }).content, "C");
  assert.equal(fixture.ledger.get(latestId)?.status, "admitted");
});

test("a stale receipt cannot admit another submission or survive a scope change", async () => {
  for (const changeScope of [false, true]) {
    const fixture = setup();
    fixture.ledger.retain(question("C"));
    const pump = createSubmissionAdmissionPump({ ...fixture,
      settle: async () => { throw new Error("no obsolete input"); },
      start: async attempt => {
        if (changeScope) fixture.changeScope({ ...scope, workspaceId: "another" });
        return { ...accepted(attempt), submissionId: "wrong-submission" };
      },
      reconcile: async () => ({ outcome: "unconfirmed" }),
    });
    assert.notEqual((await pump.run()).outcome, "admitted");
    assert.notEqual(fixture.ledger.get("id-1")?.status, "admitted");
  }
});
