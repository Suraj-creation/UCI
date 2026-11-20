import { createHash, webcrypto } from "node:crypto";
import { afterEach, expect, it, vi } from "vitest";
import { ExplanationNarrationClient, type NarrationRequest } from "@/features/chat/transport/ExplanationNarrationClient";
import type { TurnRuntimeClient, TurnRuntimeClientOptions } from "@/features/chat/transport/TurnRuntimeClient";
import type { ExplanationTarget } from "@/features/chat/model/explanation";
import type { StartTurnCommand } from "@/contracts/generated/turn-protocol";

const scope = { principal: "user", workspaceId: "" };
const hash = (text: string) => createHash("sha256").update(text).digest("hex");
const script = "The complete explanation is delivered.";
const sourceRevision = hash("Displayed concept.");
afterEach(() => { vi.unstubAllGlobals(); });

it("reuses ledger retirement proof when Home narration is retired before a child narration request", async () => {
  vi.stubGlobal("crypto", webcrypto);
  const commands: StartTurnCommand[] = [];
  const retirements = new Map<string, string>();
  const request = vi.fn(async (_input: RequestInfo | URL, init?: RequestInit) => {
    const body = JSON.parse(init?.body as string);
    const previous = retirements.get(body.submission_id);
    if (previous && previous !== body.retirement_id) return new Response(JSON.stringify({ detail: "Already superseded by another retirement" }), { status: 409 });
    retirements.set(body.submission_id, body.retirement_id);
    const command = commands.find(item => item.client_submission_id === body.submission_id)!;
    return new Response(JSON.stringify({ disposition: "settled", session_id: command.session_id,
      turn_id: `derived-${commands.indexOf(command) + 1}` }));
  });
  const client = new ExplanationNarrationClient({ scope, currentScope: () => scope, fetch: request,
    createRuntime: (options: TurnRuntimeClientOptions) => ({
      cursor: { turnId: null }, connect() {}, stop() {},
      send(command: StartTurnCommand) {
        if (command.type !== "start_turn") return;
        commands.push(command);
        const turnId = `derived-${commands.length}`;
        queueMicrotask(() => {
          const frame = { protocol_version: "2.0" as const, turn_id: turnId, session_id: command.session_id!,
            timestamp: 1, source: "explanation_narration", stage: "", content: "" };
          options.onEvent({ ...frame, type: "session", seq: 1, metadata: { client_submission_id: command.client_submission_id } });
          options.onEvent({ ...frame, type: "result", seq: 2, metadata: { result: { v: 1, narration_turn_id: turnId,
            target_revision: command.explanation_request!.answer_revision || command.explanation_request!.unit_hash,
            narration_revision: hash(script), script, script_hash: hash(script), finish_reason: "stop",
            delivery_role: command.explanation_request!.delivery_role, prompt_version: "narration-v1", language: "en" } } });
          options.onEvent({ ...frame, type: "done", seq: 3, metadata: { status: "completed" } });
        });
      },
    } as unknown as TurnRuntimeClient),
  });
  const home: ExplanationTarget = { kind: "home_unit", key: "home:2", revision: sourceRevision,
    source: { sessionId: "home", messageId: "2", unitId: "1-12345678", revision: sourceRevision } };
  const base: NarrationRequest = { v: 1, source_message_id: 2, source_revision: sourceRevision,
    unit_id: "1-12345678", unit_hash: sourceRevision, branch_leaf_message_id: 2,
    question_message_id: 1, language: "en", prompt_version: "narration-v1", delivery_role: "full" };
  const child: ExplanationTarget = { kind: "exploration_answer", key: "child:4", revision: hash("Child answer."),
    source: home.source, answer: { sessionId: "child", messageId: "4", turnId: "child-turn" } };
  const signal = new AbortController().signal;
  try {
    expect((await client.request({ sessionId: "home", target: home, request: base, intentId: "home" }, signal)).narration.id).toBe("derived-1");
    expect(await client.retire(signal)).toBe(true);
    expect(await client.retire(signal)).toBe(true);
    const value = await client.request({ sessionId: "child", target: child, intentId: "child", request: {
      ...base, target_kind: "exploration_answer", source_session_id: "home", answer_message_id: 4,
      answer_turn_id: "child-turn", answer_revision: child.revision, answer_branch_leaf_message_id: 4,
      question_message_id: 3, delivery_role: "clarification",
    } }, signal);
    expect(value.narration).toMatchObject({ id: "derived-2", targetRevision: child.revision, deliveryRole: "clarification" });
    expect(commands).toHaveLength(2);
    expect(request).toHaveBeenCalledTimes(1);
    expect(retirements.size).toBe(1);
  } finally { client.dispose(); }
});
