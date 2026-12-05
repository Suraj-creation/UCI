import { toolResultScope } from "@/lib/tool-event";
/**
 * Bridge from a reading tool's result to the reader pane.
 *
 * The reading tools signal UI intent on their `ToolResult.metadata` under
 * `reader_action` — `goto` to move the view, `annotate` to surface a mark the
 * assistant just made, or `switch_tab` to bind the workspace to another source.
 * The chat forwards that as a DOM event and the reader pane
 * listens; neither side imports the other, so the chat needs no knowledge of the
 * reader and vice versa (the same seam the visualize-prompt bridge uses).
 *
 * The extraction is defensive because the metadata crosses the wire: anything
 * unrecognised is dropped rather than dispatched.
 */

/** Event name the reader pane listens on. */
export const READER_ACTION_EVENT = "dt:reader-action";
/**
 * Fired once a turn finishes, saying whether it ever moved the reader.
 *
 * The model is asked to call `reader_goto` for each passage it discusses, and
 * mostly does — but not always, and a turn that cites `[p.5]` while the reader
 * sits on page 1 looks broken regardless of whose fault it is. The pane uses
 * this to fall back to the first citation in the answer, so the view follows the
 * *answer* rather than the model's diligence.
 */
export const READER_TURN_END_EVENT = "dt:reader-turn-end";

/** Turns that have already moved the reader, so the fallback stays quiet. */
const movedTurns = new Set<string>();
/** Bound so a long session cannot accumulate ids forever. */
const MAX_TRACKED_TURNS = 64;

function rememberMoved(turnId: string): void {
  if (!turnId) return;
  if (movedTurns.size >= MAX_TRACKED_TURNS) movedTurns.clear();
  movedTurns.add(turnId);
}

export type ReaderEmphasis = "highlight" | "underline" | "outline";
export type ReaderZoom = "fit_width" | "fit_page" | "passage";
export type ReaderPresentation =
  | "peek"
  | "focused"
  | "workspace"
  | "minimized"
  | "closed";

/** What chat needs to open a document it has not loaded (TP2 `material`). */
export interface ReaderMaterialInfo {
  title: string;
  filename: string;
  kind: string;
  unit_count: number;
}

export interface ReaderActionPayload {
  material_id?: string;
  reader_action: "goto" | "annotate" | "switch_tab" | "present";
  locator?: number;
  quote?: string;
  annotation?: Record<string, unknown>;
  /** goto: whether the quote was found on that locator. Absent on old events. */
  verified?: boolean;
  emphasis?: ReaderEmphasis;
  zoom?: ReaderZoom;
  presentation?: ReaderPresentation;
  material?: ReaderMaterialInfo;
  expectedRevision?: number;
  /** The server's evidence anchor, unparsed: see `anchorFrom`. */
  anchor?: unknown;
  /** False when the event belongs to a conversation that is not on screen. */
  visible?: boolean;
  /** The live chat session receiving the action. */
  sessionId?: string;
}

const pick = <T extends string>(value: unknown, allowed: readonly T[]) =>
  allowed.includes(value as T) ? (value as T) : undefined;

const EMPHASES = ["highlight", "underline", "outline"] as const;
const ZOOMS = ["fit_width", "fit_page", "passage"] as const;
const PRESENTATIONS = [
  "peek",
  "focused",
  "workspace",
  "minimized",
  "closed",
] as const;

/**
 * Extract a reader action from a stream event's metadata, or null.
 *
 * A tool's own `ToolResult.metadata` does not arrive at the top level of the
 * event: the dispatcher nests it under `tool_metadata`, alongside its own trace
 * keys (see `core/agentic/tool_dispatch.py`). Reading the top level only —
 * which looks right and type-checks fine — silently finds nothing, so the
 * reader never moves. The top level is still checked as a fallback in case a
 * caller emits the event directly.
 */
export function readerActionFrom(event: {
  type?: string;
  metadata?: unknown;
}): ReaderActionPayload | null {
  if (event?.type !== "tool_result") return null;
  const raw = toolResultScope(event.metadata);
  if (!raw) return null;

  const action = pick(raw.reader_action, [
    "goto",
    "annotate",
    "switch_tab",
    "present",
  ] as const);
  if (!action) return null;
  const presentation = pick(raw.presentation, PRESENTATIONS);
  // A presentation change without a valid state says nothing.
  if (action === "present" && !presentation) return null;

  const payload: ReaderActionPayload = { reader_action: action };
  if (typeof raw.material_id === "string" && raw.material_id) {
    payload.material_id = raw.material_id;
  }
  if (typeof raw.material_revision === "number" && Number.isSafeInteger(raw.material_revision) && raw.material_revision > 0) {
    payload.expectedRevision = raw.material_revision;
  }
  const locator = Number(raw.locator);
  if (Number.isInteger(locator) && locator >= 1) payload.locator = locator;
  if (typeof raw.quote === "string" && raw.quote) payload.quote = raw.quote;
  if (raw.annotation && typeof raw.annotation === "object") {
    payload.annotation = raw.annotation as Record<string, unknown>;
  }
  if (typeof raw.verified === "boolean") payload.verified = raw.verified;
  const emphasis = pick(raw.emphasis, EMPHASES);
  if (emphasis) payload.emphasis = emphasis;
  const zoom = pick(raw.zoom, ZOOMS);
  if (zoom) payload.zoom = zoom;
  if (presentation) payload.presentation = presentation;
  if (raw.anchor) payload.anchor = raw.anchor;
  const material = raw.material as Record<string, unknown> | null | undefined;
  const units = Number(material?.unit_count);
  if (material && typeof material === "object" && Number.isInteger(units) && units >= 1) {
    const text = (value: unknown) => (typeof value === "string" ? value : "");
    payload.material = {
      title: text(material.title),
      filename: text(material.filename),
      kind: text(material.kind),
      unit_count: units,
    };
  }
  return payload;
}

/**
 * A `goto` or `annotate` that names its document and page: what a chat peek
 * is drawn from. An annotate is shown like a goto: the model often marks a
 * passage instead of pointing at it.
 */
export type ReaderGotoPayload = ReaderActionPayload & {
  reader_action: "goto" | "annotate";
  material_id: string;
  locator: number;
};

/** The peek a stored or live event describes, or null. Pure; safe on replay. */
export function readerPeekFrom(event: {
  type?: string;
  metadata?: unknown;
}): ReaderGotoPayload | null {
  const payload = readerActionFrom(event);
  if (
    (payload?.reader_action !== "goto" &&
      payload?.reader_action !== "annotate") ||
    !payload.material_id ||
    !payload.locator
  ) {
    return null;
  }
  // A saved mark is verified by construction (the tool refuses otherwise);
  // older annotate events just do not say so.
  if (payload.reader_action === "annotate" && payload.verified === undefined) {
    payload.verified = true;
  }
  return payload as ReaderGotoPayload;
}

/**
 * Dispatch whatever *event* means for the reader.
 *
 * Called for every stream event; almost all of them are neither a reader action
 * nor a turn ending, and cost one string comparison.
 */
export function forwardReaderAction(
  event: {
    type?: string;
    metadata?: unknown;
    turn_id?: string;
    session_id?: string;
  },
  /** False for a conversation running in the background. */
  visible = true,
): ReaderActionPayload | undefined {
  if (typeof window === "undefined") return;
  const turnId = String(event?.turn_id || "");

  const payload = readerActionFrom(event);
  if (payload) {
    if (payload.reader_action === "goto") rememberMoved(turnId);
    if (event.session_id) payload.sessionId = event.session_id;
    const unhandled = window.dispatchEvent(
      new CustomEvent(READER_ACTION_EVENT, {
        cancelable: true,
        detail: visible ? payload : { ...payload, visible },
      }),
    );
    return visible && unhandled ? payload : undefined;
  }

  if (event?.type === "done") {
    const moved = turnId ? movedTurns.has(turnId) : false;
    movedTurns.delete(turnId);
    window.dispatchEvent(
      new CustomEvent(READER_TURN_END_EVENT, { detail: { moved } }),
    );
  }
}

/** Test seam: forget which turns have moved the reader. */
export function resetReaderActionTracking(): void {
  movedTurns.clear();
}
