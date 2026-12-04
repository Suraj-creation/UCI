/**
 * Where the user left the chat's document, kept with the conversation (living
 * document, continuity).
 *
 * Only the user's own page and size are stored (the reducer's `userPage` and
 * `userPresentation`, which no agent action sets), a user close clears it, and
 * the web turns it into a "Continue reading" chip on reopening the
 * conversation: nothing is ever opened by itself.
 *
 * Lazy-only: imported by the document panel and the chip, never by `/chat`'s
 * eager modules.
 */

import { labelFor, runsOfMaterial } from "@/lib/reading-page-labels";
import type { ReaderMaterialInfo } from "@/lib/reading-reader-action";
import type { StoredDocumentSession } from "@/lib/session-api";
import {
  hasDocumentTab,
  type DocumentSessionState,
} from "@/features/chat/model/document-session";

const MATERIAL_ID = /^[A-Za-z0-9_-]{1,128}$/;
const PRESENTATIONS = ["focused", "workspace", "minimized"] as const;

/** A stored value read back from the server, or null when it is not usable. */
export function parseStoredDocument(value: unknown): StoredDocumentSession | null {
  if (!value || typeof value !== "object") return null;
  const row = value as Record<string, unknown>;
  const { material_id: id, revision, locator, presentation } = row;
  if (typeof id !== "string" || !MATERIAL_ID.test(id)) return null;
  if (!Number.isInteger(revision) || (revision as number) < 1) return null;
  if (!Number.isInteger(locator) || (locator as number) < 1) return null;
  return {
    material_id: id,
    revision: revision as number,
    locator: locator as number,
    presentation: PRESENTATIONS.includes(presentation as never)
      ? (presentation as StoredDocumentSession["presentation"])
      : "focused",
  };
}

/**
 * What the user themselves left in the open document, or null while there is
 * nothing of theirs to keep (no page of their own yet, or its revision is not
 * known). An agent page never counts.
 */
export function userOwnedDocument(
  state: DocumentSessionState,
): StoredDocumentSession | null {
  const page = state.userPage;
  if (!page || page.materialId !== state.materialId || page.revision === null) {
    return null;
  }
  return {
    material_id: page.materialId,
    revision: page.revision,
    locator: page.locator,
    presentation: state.userPresentation ?? "focused",
  };
}

/**
 * The user closed a document that was open: a reset to the user's own close
 * (`userHidden`), not an agent's tidy-up (it keeps the document id) and not the
 * conversation or account changing (that reset is not `userHidden`).
 */
export function isUserClose(
  previous: DocumentSessionState,
  next: DocumentSessionState,
): boolean {
  return hasDocumentTab(previous) && next.userHidden && next.materialId === null;
}

export type ContinuityWrite =
  | { kind: "put"; document: StoredDocumentSession }
  | { kind: "clear" };

const sameDocument = (a: StoredDocumentSession, b: StoredDocumentSession) =>
  a.material_id === b.material_id &&
  a.revision === b.revision &&
  a.locator === b.locator &&
  a.presentation === b.presentation;

/** What a change of the document session asks the conversation's record to do. */
export function continuityWrite(
  previous: DocumentSessionState,
  next: DocumentSessionState,
): ContinuityWrite | null {
  if (isUserClose(previous, next)) return { kind: "clear" };
  const document = userOwnedDocument(next);
  if (!document) return null;
  const before = userOwnedDocument(previous);
  return before && sameDocument(before, document) ? null : { kind: "put", document };
}

// -- the chip ---------------------------------------------------------------

export interface ContinueOffer {
  materialId: string;
  title: string;
  /** The page as the reader labels it (printed, else the PDF page); "" when it is not shown. */
  page: string;
  /** Where the document opens. */
  locator: number;
  /** A minimised document reopens focused: the user asked to read it. */
  presentation: "focused" | "workspace";
  material: ReaderMaterialInfo;
}

/**
 * What the chip offers for a stored document and the material as the server
 * now describes it, or null when it must not be offered: the material cannot
 * be opened any more (`detail` is null) or is image-only (`text_extractable`
 * false, which the reader refuses). A material re-ingested since (another
 * revision) or shorter than the stored page is offered from its start, with no
 * page claimed.
 */
export function continueOffer(
  stored: StoredDocumentSession,
  detail: unknown,
): ContinueOffer | null {
  if (!detail || typeof detail !== "object") return null;
  const row = detail as Record<string, unknown>;
  if (row.text_extractable === false) return null;
  const title =
    (typeof row.title === "string" && row.title.trim()) ||
    (typeof row.filename === "string" && row.filename.trim()) ||
    "";
  if (!title) return null;
  const unitCount = typeof row.unit_count === "number" ? row.unit_count : 0;
  const unchanged =
    row.revision === stored.revision &&
    (unitCount <= 0 || stored.locator <= unitCount);
  const locator = unchanged ? stored.locator : 1;
  return {
    materialId: stored.material_id,
    title,
    page:
      unchanged && row.unit === "page"
        ? labelFor(runsOfMaterial(detail), locator) || String(locator)
        : "",
    locator,
    presentation: stored.presentation === "workspace" ? "workspace" : "focused",
    material: {
      title: typeof row.title === "string" ? row.title : "",
      filename: typeof row.filename === "string" ? row.filename : "",
      kind: typeof row.render_mode === "string" ? row.render_mode : "",
      unit_count: unitCount,
    },
  };
}

// -- the writer --------------------------------------------------------------

export interface DocumentWriter {
  /** The user's page or size changed: written once they pause. */
  put(sessionId: string, document: StoredDocumentSession): void;
  /** The user closed the document: cleared at once. */
  clear(sessionId: string): void;
  /** Sends what is waiting now (the panel is going away). */
  flush(): void;
}

export const DOCUMENT_WRITE_DELAY_MS = 1200;

type Send = (
  sessionId: string,
  document: StoredDocumentSession | null,
  options?: { keepalive?: boolean },
) => Promise<unknown>;

/**
 * Debounced, last write wins, in order. A pending write is never dropped: a
 * write for another conversation sends the waiting one first, and `flush`
 * sends it when the panel unmounts. Best effort: a failed write is forgotten
 * (the next change writes again) and never surfaces.
 */
export function createDocumentWriter(
  send: Send,
  onWritten: (sessionId: string, document: StoredDocumentSession | null) => void = () => {},
  delayMs = DOCUMENT_WRITE_DELAY_MS,
): DocumentWriter {
  let pending: { sessionId: string; document: StoredDocumentSession } | null = null;
  let timer: ReturnType<typeof setTimeout> | undefined;
  let queue: Promise<unknown> = Promise.resolve();
  // What was last sent per conversation, so an unchanged state is not re-sent.
  const sent = new Map<string, string | null>();

  const key = (document: StoredDocumentSession | null) =>
    document ? JSON.stringify(document) : null;
  const stop = () => {
    if (timer !== undefined) clearTimeout(timer);
    timer = undefined;
  };
  const deliver = (
    sessionId: string,
    document: StoredDocumentSession | null,
    keepalive: boolean,
  ) => {
    const wanted = key(document);
    if (sent.get(sessionId) === wanted && sent.has(sessionId)) return;
    sent.set(sessionId, wanted);
    onWritten(sessionId, document);
    queue = queue
      .then(() => send(sessionId, document, keepalive ? { keepalive: true } : undefined))
      .catch(() => {
        sent.delete(sessionId);
      });
  };
  const flush = (keepalive: boolean) => {
    stop();
    const waiting = pending;
    pending = null;
    if (waiting) deliver(waiting.sessionId, waiting.document, keepalive);
  };

  return {
    put(sessionId, document) {
      if (pending && pending.sessionId !== sessionId) flush(false);
      pending = { sessionId, document };
      stop();
      timer = setTimeout(() => flush(false), delayMs);
    },
    clear(sessionId) {
      if (pending?.sessionId === sessionId) {
        stop();
        pending = null;
      }
      deliver(sessionId, null, false);
    },
    flush() {
      flush(true);
    },
  };
}

// -- what the chip needs to know ---------------------------------------------

interface Continuity {
  /** A document tab (shown or minimised) exists in the panel. */
  open: boolean;
  /** What this page last wrote for the conversation; undefined until it writes. */
  written: StoredDocumentSession | null | undefined;
}

const NONE: Continuity = { open: false, written: undefined };
const known = new Map<string, Continuity>();
const listeners = new Set<() => void>();

function update(sessionId: string, patch: Partial<Continuity>) {
  const current = known.get(sessionId) ?? NONE;
  const next = { ...current, ...patch };
  if (next.open === current.open && next.written === current.written) return;
  known.set(sessionId, next);
  listeners.forEach((listener) => listener());
}

/** The panel's: whether this conversation's document tab exists. */
export function setDocumentOpen(sessionId: string, open: boolean): void {
  update(sessionId, { open });
}

/** The writer's: what the conversation's record now holds, as this page wrote it. */
export function noteWrittenDocument(
  sessionId: string,
  document: StoredDocumentSession | null,
): void {
  update(sessionId, { written: document });
}

/** The stored object itself (a `useSyncExternalStore` snapshot). */
export function getContinuity(sessionId: string): Continuity {
  return known.get(sessionId) ?? NONE;
}

export function subscribeContinuity(listener: () => void): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

/** Test seam: forget everything between cases. */
export function resetContinuity(): void {
  known.clear();
  listeners.forEach((listener) => listener());
}
