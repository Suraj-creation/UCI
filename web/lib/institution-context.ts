/**
 * Institutional context ids for the cohort tutor (F4, F15).
 *
 * Held in memory and ``sessionStorage`` per person and Run, never in a URL
 * path or ``localStorage``: another person may use the same browser later.
 * Cleared at sign-out and on the auth-boundary broadcast.
 */
import { institutionApi } from "@/lib/institution-api";

const PREFIX = "aven.inst.context.";
const memory = new Map<string, string>();

function key(personId: string, runKey: string): string {
  return `${PREFIX}${personId}:${runKey}`;
}

function session(): Storage | null {
  try {
    return typeof window === "undefined" ? null : window.sessionStorage;
  } catch {
    return null;
  }
}

export function storedContext(personId: string, runKey: string): string | null {
  const k = key(personId, runKey);
  return memory.get(k) ?? session()?.getItem(k) ?? null;
}

export async function cohortContext(personId: string, membershipId: string, runKey: string): Promise<string> {
  const existing = storedContext(personId, runKey);
  if (existing) return existing;
  const { context_ref_id } = await institutionApi.openContext(membershipId, runKey);
  const k = key(personId, runKey);
  memory.set(k, context_ref_id);
  try {
    session()?.setItem(k, context_ref_id);
  } catch {
    /* storage may be unavailable; the in-memory id still works for this tab */
  }
  return context_ref_id;
}

export function forgetContext(personId: string, runKey: string): void {
  const k = key(personId, runKey);
  memory.delete(k);
  session()?.removeItem(k);
}

export function clearInstitutionContexts(): void {
  memory.clear();
  const store = session();
  if (!store) return;
  for (let i = store.length - 1; i >= 0; i -= 1) {
    const k = store.key(i);
    if (k?.startsWith(PREFIX)) store.removeItem(k);
  }
}
