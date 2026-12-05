import { apiFetch, apiUrl } from "@/lib/api";
import type { SchemaActivityEvidence, SchemaActivityEvidenceEvent, SchemaAnchorInfo, SchemaReceiptRow } from "@/contracts/generated/api";
import type { ReaderGotoPayload } from "@/lib/reading-reader-action";
import type { VerifiedPassage } from "@/lib/reading-citations";
import { normalizeReadingMaterialRevision } from "@/lib/reading-turn-state";

export type EvidenceState = "seen" | "not-seen" | "unconfirmed";
export type EvidenceRow = SchemaActivityEvidenceEvent & { state: EvidenceState };

/** Events arrive oldest first. Visibility and follow-through belong to the
 * evidence across its appearances in this conversation. */
export function evidenceRows({ events, receipts }: SchemaActivityEvidence): EvidenceRow[] {
  const states = new Map<string, EvidenceState>();
  for (const receipt of receipts) {
    const id = receipt.target_id;
    if (receipt.ever_visible || receipt.state === "visible") states.set(id, "seen");
    else if (states.get(id) !== "seen" && ["held", "hidden", "failed", "off_page"].includes(receipt.state)) {
      states.set(id, "not-seen");
    }
  }
  const rows = new Map<string, EvidenceRow>();
  for (const event of events) {
    const previous = rows.get(event.target_id);
    rows.delete(event.target_id);
    rows.set(event.target_id, {
      ...event,
      follow_through: event.follow_through || previous?.follow_through === true,
      state: states.get(event.target_id) ?? "unconfirmed",
    });
  }
  return Array.from(rows.values()).reverse();
}

async function getReceipts(sessionId: string, signal: AbortSignal, view?: "activity") {
  const query = new URLSearchParams({ session_id: sessionId });
  if (view) query.set("view", view);
  const response = await apiFetch(apiUrl(`/api/reading/receipts?${query}`), { cache: "no-store", signal });
  if (!response.ok) throw new Error("Evidence list unavailable");
  return response.json();
}

export function loadEvidence(sessionId: string, signal: AbortSignal): Promise<SchemaActivityEvidence> {
  return getReceipts(sessionId, signal, "activity");
}

export async function refreshEvidenceReceipts(sessionId: string, signal: AbortSignal, evidence: SchemaActivityEvidence) {
  const recent: SchemaReceiptRow[] = await getReceipts(sessionId, signal);
  // The ordinary read validates recent turns. Preserve the older turns already
  // validated by the conversation-wide read, including their sticky visibility.
  const key = (row: SchemaReceiptRow) => JSON.stringify([row.turn_id, row.target_id, row.surface]);
  const receipts = new Map(evidence.receipts.map(row => [key(row), row]));
  for (const row of recent) receipts.set(key(row), row);
  return { events: evidence.events, receipts: [...receipts.values()] };
}

export type EvidenceResolution =
  | { status: "current"; peek: ReaderGotoPayload }
  | { status: "stale"; pageId: string }
  | { status: "not_found" | "forbidden" };

/** Resolve again when the learner chooses the stale page offer. The page
 * may have disappeared, or the source may have changed a second time. */
export async function resolveEvidence(id: string, signal: AbortSignal): Promise<EvidenceResolution> {
  const response = await apiFetch(apiUrl(`/api/reading/anchors/${encodeURIComponent(id)}`), {
    cache: "no-store", signal,
  });
  if (response.status === 404) return { status: "not_found" };
  if (response.status === 403) return { status: "forbidden" };
  if (!response.ok) throw new Error("Passage unavailable");
  const info: SchemaAnchorInfo = await response.json();
  const revision = normalizeReadingMaterialRevision(info.revision);
  if (info.evidence_id !== id || !info.material_id || !revision || !Number.isInteger(info.locator) || info.locator < 1) {
    throw new Error("Invalid passage");
  }
  if (info.status === "stale") {
    return { status: "stale", pageId: `${info.material_id}@${revision}#${info.locator}` };
  }
  if (info.status !== "current") throw new Error("Invalid passage status");
  return {
    status: "current",
    peek: {
      reader_action: "goto", material_id: info.material_id, locator: info.locator, expectedRevision: revision,
      ...(info.anchored ? {
        verified: true,
        quote: info.text,
        anchor: { id, rects: info.rects, continuation: info.continuation },
      } : {}),
    },
  };
}

/** A claim/side opens only the verified address carried by its own turn. */
export async function resolveVerifiedPassage(passage: VerifiedPassage, signal: AbortSignal): Promise<EvidenceResolution> {
  const resolved = await resolveEvidence(passage.targetId, signal);
  if (resolved.status !== "current") return resolved;
  const peek = resolved.peek;
  if (!peek.verified || peek.material_id !== passage.materialId ||
      peek.expectedRevision !== passage.revision || peek.locator !== passage.locator) {
    return { status: "not_found" };
  }
  return resolved;
}
