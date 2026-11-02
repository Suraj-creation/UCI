import type { SessionMessage } from "./session-api";

/** Read explicit stored identity; never infer it from a session's latest turn. */
export function sessionMessageTurnId(
  message: Pick<SessionMessage, "trace" | "metadata">,
): string | undefined {
  const canonical = message.trace?.turn_id;
  const legacy = message.metadata?.turn_id;
  for (const value of [canonical, legacy]) {
    if (value != null && (typeof value !== "string" || !value.trim())) return undefined;
  }
  if (canonical && legacy && canonical !== legacy) return undefined;
  return canonical ?? (typeof legacy === "string" ? legacy : undefined);
}
