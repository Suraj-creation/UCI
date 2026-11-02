import { expect, it } from "vitest";
import { ExplanationNarrationClient } from "@/features/chat/transport/ExplanationNarrationClient";

it.each(["tts_quota", "tts_auth", "tts_model", "tts_rate_limit", "tts_timeout"])("preserves safe %s speech failures without provider text", async code => {
  const scope = { principal: "test", workspaceId: "" };
  const client = new ExplanationNarrationClient({ scope, currentScope: () => scope,
    fetch: async () => new Response(JSON.stringify({ detail: { code, message: "untrusted upstream secret" } }), { status: 502 }) });
  await expect(client.synthesize({ script: "A full explanation.", narration: { id: "turn", revision: "r1",
    targetRevision: "target", deliveryRole: "full", scriptDigest: "r1", complete: true } }, new AbortController().signal))
    .rejects.toMatchObject({ code });
  client.dispose();
});

it("does not surface arbitrary provider errors as player messages", async () => {
  const scope = { principal: "test", workspaceId: "" };
  const client = new ExplanationNarrationClient({ scope, currentScope: () => scope,
    fetch: async () => new Response(JSON.stringify({ detail: { code: "untrusted upstream secret" } }), { status: 502 }) });
  await expect(client.synthesize({ script: "A full explanation.", narration: { id: "turn", revision: "r1",
    targetRevision: "target", deliveryRole: "full", scriptDigest: "r1", complete: true } }, new AbortController().signal))
    .rejects.toMatchObject({ code: "tts_unavailable", message: "tts_unavailable" });
  client.dispose();
});
