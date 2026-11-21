import assert from "node:assert/strict";
import test from "node:test";
import { CommandDeliveryError } from "../features/chat/transport/command-delivery";

import {
  buildCancelTurn,
  buildSubmitUserReply,
} from "../contracts/parse/turn-command";
import {
  TurnRuntimeClient,
  type RuntimeScheduler,
} from "../features/chat/transport/TurnRuntimeClient";
import {
  SOCKET_CONNECTING,
  SOCKET_OPEN,
  type TurnSocket,
} from "../features/chat/transport/socket";

class FakeSocket implements TurnSocket {
  readyState = SOCKET_CONNECTING;
  sent: Record<string, unknown>[] = [];
  private listeners = new Map<
    string,
    Array<(event: { data: unknown }) => void>
  >();

  addEventListener(
    type: string,
    listener: (event: { data: unknown }) => void,
  ): void {
    const rows = this.listeners.get(type) ?? [];
    rows.push(listener);
    this.listeners.set(type, rows);
  }

  send(data: string): void {
    this.sent.push(JSON.parse(data) as Record<string, unknown>);
  }

  close(): void {
    this.readyState = 3;
    this.emit("close");
  }

  open(): void {
    this.readyState = SOCKET_OPEN;
    this.emit("open");
  }

  message(value: unknown): void {
    this.emit("message", {
      data: typeof value === "string" ? value : JSON.stringify(value),
    });
  }

  private emit(
    type: string,
    event: { data: unknown } = { data: undefined },
  ): void {
    for (const listener of this.listeners.get(type) ?? []) listener(event);
  }
}

class FakeScheduler implements RuntimeScheduler {
  tasks: Array<() => void> = [];
  setTimeout(callback: () => void): unknown {
    this.tasks.push(callback);
    return callback;
  }
  clearTimeout(handle: unknown): void {
    this.tasks = this.tasks.filter((task) => task !== handle);
  }
  runNext(): void {
    this.tasks.shift()?.();
  }
}

function stream(seq: number, type = "content"): Record<string, unknown> {
  return {
    type,
    turn_id: "turn-1",
    session_id: "session-1",
    seq,
    timestamp: seq,
    content: `token-${seq}`,
    metadata: {},
    protocol_version: "2.0",
  };
}

function harness(expected: { expectedSubmissionId?: string; expectedSessionId?: string; expectedTurnId?: string; isCurrentScope?: () => boolean } = {}) {
  const sockets: FakeSocket[] = [];
  const scheduler = new FakeScheduler();
  const events: Array<{ type?: string; seq?: number }> = [];
  const states: string[] = [];
  const diagnostics: string[] = [];
  const reconciliations: unknown[] = [];
  const client = new TurnRuntimeClient({
    ...expected,
    socketFactory: () => {
      const socket = new FakeSocket();
      sockets.push(socket);
      return socket;
    },
    scheduler,
    random: () => 0.5,
    maxBufferedGap: 3,
    replayProbeDelayMs: 5_000,
    onEvent: (event) => events.push(event),
    onStateChange: (state) => states.push(state),
    onDiagnostic: (value) => diagnostics.push(value),
    onReconcile: (cursor) => reconciliations.push(cursor),
  });
  return {
    client,
    diagnostics,
    events,
    reconciliations,
    scheduler,
    sockets,
    states,
  };
}

test("reconnect resumes from the persisted cursor through a different worker", () => {
  const { client, scheduler, sockets, states } = harness();
  client.setResumeCursor("turn-1", 8);
  client.connect();
  sockets[0].open();
  assert.equal(sockets[0].sent[0].type, "resume_from");
  assert.equal(sockets[0].sent[0].seq, 8);

  sockets[0].close();
  assert.equal(states.at(-1), "recovering");
  scheduler.runNext();
  sockets[1].open();
  assert.equal(sockets[1].sent[0].seq, 8);
});

test("duplicates are dropped and bounded out-of-order events are restored", () => {
  const { client, events, scheduler, sockets } = harness();
  client.connect();
  sockets[0].open();
  sockets[0].message(stream(2));
  sockets[0].message(stream(1));
  sockets[0].message(stream(1));
  assert.deepEqual(
    events.map((event) => event.seq),
    [1, 2],
  );
  assert.equal(scheduler.tasks.length, 1);
});

test("large sequence gaps request reconciliation instead of emitting", () => {
  const { client, events, reconciliations, sockets } = harness();
  client.setResumeCursor("turn-1", 1);
  client.connect();
  sockets[0].open();
  sockets[0].message(stream(8));
  assert.equal(events.length, 0);
  assert.deepEqual(reconciliations, [{ turnId: "turn-1", afterSeq: 1 }]);
  assert.deepEqual(sockets[0].sent.at(-1), {
    type: "resume_from",
    turn_id: "turn-1",
    seq: 1,
    protocol_version: "2.0",
  });
});

test("a bounded missing frame triggers durable replay and releases buffered done", () => {
  const { client, events, reconciliations, scheduler, sockets } = harness();
  client.connect();
  sockets[0].open();
  sockets[0].message(stream(1));
  sockets[0].message(stream(3, "done"));

  assert.deepEqual(
    events.map((event) => event.seq),
    [1],
  );
  scheduler.runNext();
  assert.deepEqual(reconciliations, [{ turnId: "turn-1", afterSeq: 1 }]);
  assert.equal(sockets[0].sent.at(-1)?.type, "resume_from");
  assert.equal(sockets[0].sent.at(-1)?.seq, 1);

  sockets[0].message(stream(2, "stage_end"));
  assert.deepEqual(
    events.map((event) => event.seq),
    [1, 2, 3],
  );
  assert.equal(events.at(-1)?.type, "done");
  assert.equal(scheduler.tasks.length, 0);
});

test("an idle non-terminal stream probes durable replay for a missed done", () => {
  const { client, events, reconciliations, scheduler, sockets } = harness();
  client.connect();
  sockets[0].open();
  sockets[0].message(stream(1));

  assert.equal(scheduler.tasks.length, 1);
  scheduler.runNext();
  assert.deepEqual(reconciliations, [{ turnId: "turn-1", afterSeq: 1 }]);
  assert.equal(sockets[0].sent.at(-1)?.type, "resume_from");

  sockets[0].message(stream(2, "done"));
  assert.deepEqual(
    events.map((event) => event.type),
    ["content", "done"],
  );
  assert.equal(scheduler.tasks.length, 0);
});

test("a stale React resume cursor cannot rewind the live transport", () => {
  const { client } = harness();
  client.setResumeCursor("turn-1", 8);
  client.setResumeCursor("turn-1", 3);
  assert.deepEqual(client.cursor, { turnId: "turn-1", afterSeq: 8 });

  client.setResumeCursor("turn-2", 0);
  assert.deepEqual(client.cursor, { turnId: "turn-2", afterSeq: 0 });
});

test("heartbeats and invalid or future frames never become chat events", () => {
  const { client, diagnostics, events, sockets } = harness();
  client.connect();
  sockets[0].open();
  sockets[0].message({ type: "pong", protocol_version: "2.0" });
  sockets[0].message({ type: "future", content: "private" });
  sockets[0].message("not json");
  assert.equal(events.length, 0);
  assert.equal(diagnostics.length, 2);
  assert.doesNotMatch(diagnostics.join(" "), /private/);
});

test("mutations survive unrelated events and reconnects until their matching acknowledgement", () => {
  const { client, scheduler, sockets } = harness();
  client.setResumeCursor("turn-1", 2);
  client.connect();
  sockets[0].open();
  client.cancel(buildCancelTurn("turn-1", "cancel-1"));
  client.send(
    buildSubmitUserReply({
      turnId: "turn-1",
      text: "continue",
      commandId: "reply-1",
    }),
  );
  assert.equal(sockets[0].readyState, SOCKET_OPEN);

  sockets[0].close();
  scheduler.runNext();
  sockets[1].open();
  assert.equal(
    sockets[1].sent.filter((item) => item.type === "submit_user_reply").length,
    1,
  );
  sockets[1].message(stream(3));

  sockets[1].close();
  scheduler.runNext();
  sockets[2].open();
  assert.equal(
    sockets[2].sent.filter((item) => item.type === "submit_user_reply").length,
    1,
  );
  sockets[2].message({
    type: "command_ack",
    command_id: "reply-1",
    command_type: "submit_user_reply",
    accepted: true,
    turn_id: "turn-1",
    error_code: "",
    message: "",
    protocol_version: "2.0",
  });

  sockets[2].close();
  scheduler.runNext();
  sockets[3].open();
  assert.equal(
    sockets[3].sent.filter((item) => item.type === "submit_user_reply").length,
    0,
  );
  assert.equal(
    sockets[3].sent.filter((item) => item.type === "cancel_turn").length,
    1,
  );
  sockets[3].message({
    type: "command_ack",
    command_id: "cancel-1",
    command_type: "cancel_turn",
    accepted: false,
    turn_id: "turn-1",
    error_code: "turn_not_active",
    message: "already terminal",
    protocol_version: "2.0",
  });

  sockets[3].close();
  scheduler.runNext();
  sockets[4].open();
  assert.equal(
    sockets[4].sent.filter((item) => item.type === "cancel_turn").length,
    0,
  );
});

test("stopping cancels retries and idle hidden sessions do not reconnect", () => {
  const { client, scheduler, sockets } = harness();
  client.connect();
  sockets[0].open();
  client.setPageVisible(false);
  sockets[0].close();
  assert.equal(scheduler.tasks.length, 0);

  client.setPageVisible(true);
  assert.equal(sockets.length, 2);
  client.stop();
  assert.equal(client.state, "stopped");
  assert.equal(scheduler.tasks.length, 0);
});

test("a rejected reply resolves its waiter instead of leaving the card pending", async () => {
  const { client, sockets } = harness();
  client.connect();
  sockets[0].open();

  const verdict = client.sendAwaitingAck(
    buildSubmitUserReply({
      turnId: "turn-1",
      text: "B",
      commandId: "reply-1",
    }),
  );
  sockets[0].message({
    type: "command_ack",
    command_id: "reply-1",
    command_type: "submit_user_reply",
    accepted: false,
    turn_id: "turn-1",
    error_code: "turn_not_waiting_input",
    message: "not awaiting",
    protocol_version: "2.0",
  });

  assert.equal(await verdict, false);
});

test("an accepted reply resolves true", async () => {
  const { client, sockets } = harness();
  client.connect();
  sockets[0].open();

  const verdict = client.sendAwaitingAck(
    buildSubmitUserReply({
      turnId: "turn-1",
      text: "B",
      commandId: "reply-2",
    }),
  );
  sockets[0].message({
    type: "command_ack",
    command_id: "reply-2",
    command_type: "submit_user_reply",
    accepted: true,
    turn_id: "turn-1",
    error_code: "",
    message: "",
    protocol_version: "2.0",
  });

  assert.equal(await verdict, true);
});

test("stopping releases waiters that will never be acknowledged", async () => {
  const { client, sockets } = harness();
  client.connect();
  sockets[0].open();

  const verdict = client.sendAwaitingAck(
    buildSubmitUserReply({
      turnId: "turn-1",
      text: "B",
      commandId: "reply-3",
    }),
  );
  client.stop();

  await assert.rejects(verdict, CommandDeliveryError);
});

test("missing reply ACK times out without a false server rejection or delayed send", async () => {
  const { client, sockets, scheduler } = harness();
  client.connect();
  const verdict = client.sendAwaitingAck(
    buildSubmitUserReply({ turnId: "turn-1", text: "B", commandId: "unconfirmed" }),
  );
  const rejected = assert.rejects(verdict, CommandDeliveryError);
  scheduler.runNext();
  await rejected;
  sockets[0].open();
  assert.equal(sockets[0].sent.some((item) => item.type === "submit_user_reply"), false);
  client.stop();
  assert.equal(scheduler.tasks.length, 0);
});


test("acknowledged commands get a generated command_id when crypto.randomUUID is unavailable", () => {
  const original = globalThis.crypto?.randomUUID;
  const cryptoObject = globalThis.crypto as {
    randomUUID?: typeof globalThis.crypto.randomUUID;
  };
  if (cryptoObject) cryptoObject.randomUUID = undefined;
  try {
    const { client, sockets } = harness();
    client.connect();
    sockets[0].open();
    client.send(
      buildSubmitUserReply({
        turnId: "turn-1",
        text: "A",
        answers: [{ questionId: "q", text: "B" }],
      }),
    );
    const sent = sockets[0].sent.find(
      (item) => item.type === "submit_user_reply",
    ) as Record<string, unknown>;
    assert.ok(sent, "submit_user_reply should be sent");
    assert.match(
      String(sent.command_id),
      /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/,
    );
  } finally {
    if (cryptoObject) cryptoObject.randomUUID = original;
  }
});


test("an expired cancel guard writes no frame and returns a local refusal", async () => {
  const { client, sockets } = harness();
  client.connect();
  sockets[0].open();
  const verdict = client.sendAwaitingAck(buildCancelTurn("turn-1", "local"), () => false);
  assert.equal(sockets[0].sent.length, 0);
  assert.equal(await verdict, false);
});


test("a guarded start writes exactly once even when the first generation dies before a stream event", () => {
  const { client, sockets, scheduler } = harness();
  const start = { type: "start_turn", protocol_version: "2.0", content: "one" } as const;
  client.connect();
  assert.equal(client.sendIfOpen(start, () => true), false);
  sockets[0].open();
  assert.equal(client.sendIfOpen(start, () => false), false);
  assert.equal(client.sendIfOpen(start, () => true), true);
  sockets[0].close();
  scheduler.runNext();
  sockets[1].open();
  assert.deepEqual(sockets.map(socket => socket.sent), [[start], []]);
  // Changing the current socket from inside the final guard cannot send
  // the command on the replacement generation.
  assert.equal(client.sendIfOpen(start, () => {
    client.manualRetry();
    sockets[2].open();
    return true;
  }), false);
  assert.equal(sockets[2].sent.length, 0);
});

test("lost one-shot cancellation fails without replaying and closed-before-write is refused", async () => {
  const { client, sockets, scheduler } = harness();
  const cancel = buildCancelTurn("turn-1", "scoped");
  client.connect();
  assert.equal(await client.sendAwaitingAck(cancel, () => true), false);
  sockets[0].open();
  const pending = client.sendAwaitingAck(cancel, () => true);
  assert.deepEqual(sockets[0].sent, [cancel]);
  sockets[0].close();
  await assert.rejects(pending, CommandDeliveryError);
  scheduler.runNext();
  sockets[1].open();
  assert.deepEqual(sockets[1].sent, []);
  assert.equal(scheduler.tasks.length, 0);
});

test("a guarded ACK requires the same id, turn and command type", async () => {
  const { client, sockets, scheduler } = harness();
  client.connect();
  sockets[0].open();
  const pending = client.sendAwaitingAck(buildCancelTurn("turn-1", "scoped"), () => true);
  const ack = { type: "command_ack", protocol_version: "2.0", command_id: "scoped",
    command_type: "cancel_turn", accepted: true, turn_id: "turn-1", error_code: "", message: "" };
  sockets[0].message({ ...ack, turn_id: "old-turn" });
  sockets[0].message({ ...ack, command_type: "user_input" });
  sockets[0].message({ ...ack, command_id: "old-id" });
  assert.equal(client.hasPendingCommands, true);
  sockets[0].message({ ...ack, accepted: false });
  assert.equal(await pending, false);
  assert.equal(scheduler.tasks.length, 0);
});


test("guard invalidation that retires the generation before its write is a local refusal", async () => {
  const { client, sockets } = harness();
  client.connect();
  sockets[0].open();
  const verdict = await client.sendAwaitingAck(buildCancelTurn("turn-1", "retired"), () => {
    sockets[0].close();
    return false;
  });
  assert.equal(verdict, false);
  assert.deepEqual(sockets[0].sent, []);
});

test("guarded submission binds only its own SESSION before accepting content or adopting a cursor", () => {
  const { client, sockets, events } = harness({ expectedSubmissionId: "c", expectedSessionId: "session-1" });
  client.connect();
  sockets[0].open();
  sockets[0].message({ ...stream(1), turn_id: "old-turn" });
  sockets[0].message({ ...stream(1, "session"), turn_id: "old-turn", metadata: { client_submission_id: "a" } });
  sockets[0].message({ type: "active_turn_info", turn_id: "old-turn", session_id: "session-1", protocol_version: "2.0" });
  assert.equal(events.length, 0);
  sockets[0].message({ ...stream(1, "session"), turn_id: "turn-c", metadata: { client_submission_id: "c" } });
  sockets[0].message({ ...stream(2), turn_id: "turn-c" });
  sockets[0].message({ ...stream(3, "done"), turn_id: "old-turn" });
  sockets[0].message({ ...stream(3), turn_id: "turn-c" });
  assert.deepEqual(events.map(event => [event.type, event.seq]), [["session", 1], ["content", 2], ["content", 3]]);
  assert.deepEqual(client.cursor, { turnId: "turn-c", afterSeq: 3 });
  client.stop();
});

test("guarded reconnect ignores foreign session, turn, and admission error without changing its cursor", () => {
  const { client, sockets, events } = harness({ expectedSubmissionId: "c", expectedSessionId: "session-1", expectedTurnId: "turn-c" });
  client.setResumeCursor("turn-c", 4);
  client.connect();
  sockets[0].open();
  sockets[0].message({ ...stream(5), turn_id: "old-turn" });
  sockets[0].message({ ...stream(5), turn_id: "turn-c", session_id: "other-session" });
  sockets[0].message({ type: "protocol_error", error_code: "active_turn_conflict", message: "old busy", retryable: true, client_submission_id: "a", protocol_version: "2.0" });
  assert.equal(events.length, 0);
  sockets[0].message({ ...stream(5), turn_id: "turn-c" });
  assert.deepEqual(events.map(event => event.seq), [5]);
  assert.deepEqual(client.cursor, { turnId: "turn-c", afterSeq: 5 });
  client.stop();
});

test("a guarded outbox cannot reconnect and replay an uncertain start after its scope changes", () => {
  let current = true;
  const { client, sockets, scheduler } = harness({ expectedSubmissionId: "c", isCurrentScope: () => current });
  client.connect();
  sockets[0].open();
  client.send({ type: "start_turn", content: "Question c", client_submission_id: "c", protocol_version: "2.0" });
  sockets[0].close();
  current = false;
  scheduler.runNext();
  sockets[1]?.open();
  assert.equal(sockets.flatMap(socket => socket.sent).filter(command => command.type === "start_turn").length, 1);
  assert.equal(client.state, "stopped");
  client.stop();
});

test("a delayed replay probe cannot reconcile after the originating scope changes", () => {
  let current = true;
  const { client, sockets, scheduler, reconciliations } = harness({ expectedSubmissionId: "c", expectedTurnId: "turn-1", isCurrentScope: () => current });
  client.connect();
  sockets[0].open();
  sockets[0].message(stream(1));
  current = false;
  scheduler.runNext();
  assert.deepEqual(reconciliations, []);
  assert.equal(client.state, "stopped");
  client.stop();
});
