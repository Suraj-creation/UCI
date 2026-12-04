/**
 * Evidence in this conversation (living document, C3): the passages the agent
 * showed, one row each, with what the browser reported about them.
 *
 * A read model over what already exists. The rows come from the conversation's
 * stored reader results (`reader_goto` / `reader_annotate`, each carrying a
 * `target_id`); whether the user could see a passage comes from the draw
 * receipts (`GET /api/reading/receipts`); opening a row goes through the
 * server's resolver (`GET /api/reading/anchors/{id}`). Nothing is stored here.
 *
 * Imported only by the Activity panel, so it stays in that lazy chunk:
 * `lib/session-activity.ts` (eager) only collects the raw results.
 */

import type { components } from "@/contracts/generated/api";
import type { StreamEvent } from "@/features/chat/model/protocol";
import { apiFetch, apiUrl } from "@/lib/api";
import {
  readerActionFrom,
  type ReaderEmphasis,
  type ReaderGotoPayload,
  type ReaderMaterialInfo,
} from "@/lib/reading-reader-action";
import { toolResultScope } from "@/lib/tool-event";

type AnchorInfo = components["schemas"]["AnchorInfo"];

/** A reader result's `origin` when the follow-through stage made the call. */
const FOLLOW_THROUGH = "followthrough";

/** `material_id@revision#locator`, with `:start-end` for a passage (as the server's grammar). */
const TARGET = /^([^@#\s]+)@(\d+)#(\d+)(?::(\d+)-(\d+))?$/;

export interface EvidenceRow {
  /** The evidence id (`target_id`): material, revision, page and range. */
  id: string;
  materialId: string;
  /** The PDF page (the id's locator). */
  locator: number;
  /** The printed page label the result carried; "" when the document has none. */
  pageLabel: string;
  /** The source's title; "" when the result did not carry one. */
  title: string;
  /** The passage kind (`statement`, `definition`, `heading`, …); "" for a bare page. */
  kind: string;
  /** The section the passage sits in; "" when unknown. */
  section: string;
  /** The id names a character range; false for a bare jump to a page. */
  anchored: boolean;
  /** The latest showing came from the follow-through stage (the user asked to see it). */
  followThrough: boolean;
  emphasis: ReaderEmphasis;
  /** For opening the document without a lookup; absent on older events. */
  material?: ReaderMaterialInfo;
}

/**
 * Seen: a `visible` receipt exists. Not seen: receipts exist and none says
 * visible (held, hidden, failed, or drawn out of view). Unconfirmed: no
 * receipt at all. Never inferred from the answer or the row itself.
 */
export type EvidenceSeen = "seen" | "not_seen" | "unconfirmed";

export interface EvidenceEntry extends EvidenceRow {
  seen: EvidenceSeen;
}

/** A draw receipt row, as `GET /api/reading/receipts` returns it. */
export type ReceiptRow = components["schemas"]["ReceiptRow"];

const text = (value: unknown) =>
  typeof value === "string"
    ? value.trim()
    : typeof value === "number"
      ? String(value)
      : "";

/**
 * One row per evidence id, newest first.
 *
 * *results* are the conversation's reader `tool_result` events, oldest first.
 * A passage shown again moves to the top and takes the latest showing's
 * origin. Anything that is not a goto/annotate with a well-formed target id is
 * skipped: the id is what receipts and the resolver key on.
 */
export function buildEvidenceRows(results: readonly StreamEvent[]): EvidenceRow[] {
  const rows = new Map<string, EvidenceRow>();
  for (const event of results) {
    const action = readerActionFrom(event);
    if (action?.reader_action !== "goto" && action?.reader_action !== "annotate") continue;
    const meta = toolResultScope(event.metadata);
    const id = text(meta?.target_id);
    const target = TARGET.exec(id);
    if (!target) continue;
    const locator = Number(target[3]);
    if (locator < 1) continue;
    const row: EvidenceRow = {
      id,
      materialId: target[1],
      locator,
      pageLabel: text(meta?.page_label),
      title: action.material?.title || action.material?.filename || "",
      kind: text(meta?.passage_kind),
      section: text(meta?.section),
      anchored: target[4] !== undefined,
      followThrough: text(meta?.origin) === FOLLOW_THROUGH,
      emphasis: action.emphasis ?? "highlight",
      ...(action.material ? { material: action.material } : {}),
    };
    // Delete first so a showing again counts as the newest.
    rows.delete(id);
    rows.set(id, row);
  }
  return [...rows.values()].reverse();
}

/**
 * Attach what the receipts say. Seen is sticky: a `visible` receipt on any
 * surface or turn for the id counts (the server's own rule, `ever_visible`).
 */
export function withReceipts(
  rows: readonly EvidenceRow[],
  receipts: readonly Pick<ReceiptRow, "target_id" | "state" | "ever_visible">[],
): EvidenceEntry[] {
  const reported = new Map<string, boolean>();
  for (const receipt of receipts) {
    const visible = receipt.ever_visible === true || receipt.state === "visible";
    reported.set(receipt.target_id, visible || reported.get(receipt.target_id) === true);
  }
  return rows.map((row) => ({
    ...row,
    seen: !reported.has(row.id) ? "unconfirmed" : reported.get(row.id) ? "seen" : "not_seen",
  }));
}

const isReceipt = (row: unknown): row is ReceiptRow =>
  !!row &&
  typeof row === "object" &&
  typeof (row as ReceiptRow).target_id === "string" &&
  typeof (row as ReceiptRow).state === "string";

/**
 * The session's draw receipts. A failed read is no receipts at all, which
 * leaves every row unconfirmed rather than guessing.
 */
export async function fetchReceipts(sessionId: string): Promise<ReceiptRow[]> {
  try {
    const response = await apiFetch(
      apiUrl(`/api/reading/receipts?session_id=${encodeURIComponent(sessionId)}`),
      { cache: "no-store", skipAuthRedirect: true },
    );
    if (!response.ok) return [];
    const body: unknown = await response.json();
    return Array.isArray(body) ? body.filter(isReceipt) : [];
  } catch {
    return [];
  }
}

/** What opening a row came to. */
export type EvidenceResolution =
  /** The passage is where it was: open the document at its range. */
  | { status: "current"; open: ReaderGotoPayload }
  /** The document changed since: say so, and offer its page (`open`). */
  | { status: "stale"; open: ReaderGotoPayload }
  /** The id names nothing (the document or the range is gone). */
  | { status: "not_found" }
  /** The lookup itself failed (network, access). */
  | { status: "error" };

function pagePayload(row: EvidenceRow, info: AnchorInfo): ReaderGotoPayload {
  return {
    reader_action: "goto",
    material_id: info.material_id,
    locator: info.locator,
    emphasis: row.emphasis,
    ...(row.material ? { material: row.material } : {}),
  };
}

/**
 * The document-open payload for a resolved id. A passage opens with the
 * server's text and rectangles, drawn as given and keyed by the evidence id
 * (so the panel's draw receipt lands on it); a bare page opens without a mark.
 */
function openPayload(row: EvidenceRow, info: AnchorInfo): ReaderGotoPayload {
  const page = pagePayload(row, info);
  if (!info.anchored || !info.text) return page;
  return {
    ...page,
    quote: info.text,
    verified: true,
    anchor: {
      id: info.evidence_id,
      rects: info.rects ?? [],
      occurrence: 1,
      occurrences: 1,
      match: "exact",
    },
  };
}

/** Resolve a row's id: `current`, `stale` or `not_found` (404), else `error`. */
export async function resolveEvidence(row: EvidenceRow): Promise<EvidenceResolution> {
  let response: Response;
  try {
    response = await apiFetch(
      // The id holds `#`, which must travel as %23 or it becomes a URL fragment.
      apiUrl(`/api/reading/anchors/${encodeURIComponent(row.id)}`),
      { cache: "no-store", skipAuthRedirect: true },
    );
  } catch {
    return { status: "error" };
  }
  if (response.status === 404) return { status: "not_found" };
  if (!response.ok) return { status: "error" };
  let info: AnchorInfo;
  try {
    info = (await response.json()) as AnchorInfo;
  } catch {
    return { status: "error" };
  }
  if (info.status === "current") return { status: "current", open: openPayload(row, info) };
  if (info.status === "stale") return { status: "stale", open: pagePayload(row, info) };
  return { status: "error" };
}
