import { apiFetch, apiUrl } from "@/lib/api";
import { recoveryPrincipal } from "@/lib/recovery-principal";
import { activeWorkspaceId, scopedUrl } from "@/lib/workspace-scope";
import type { SavedDocument } from "@/lib/session-api";

interface PendingWrite {
  latest: SavedDocument | null;
  bookmarks: Map<string, SavedDocument>;
  version: number;
  readyAt: number;
  wake?: () => void;
  done: Promise<void>;
}

const writes = new Map<string, PendingWrite>();

function checkpointKey(principal: string | null, workspace: string, sessionId: string): string {
  return JSON.stringify([principal, workspace, sessionId]);
}

export function pendingDocumentCheckpoint(sessionId: string): SavedDocument | null | undefined {
  return writes.get(checkpointKey(recoveryPrincipal(), activeWorkspaceId(), sessionId))?.latest;
}

export function pendingDocumentBookmarks(sessionId: string): Record<string, SavedDocument> {
  return Object.fromEntries(writes.get(checkpointKey(recoveryPrincipal(), activeWorkspaceId(), sessionId))?.bookmarks ?? []);
}

function flushBeforeLeaving() {
  for (const write of writes.values()) {
    write.readyAt = 0;
    write.wake?.();
  }
}

function flushWhenHidden() {
  if (document.visibilityState === "hidden") flushBeforeLeaving();
}

export function saveDocumentCheckpoint(sessionId: string, document: SavedDocument | null): Promise<void> {
  const principal = recoveryPrincipal();
  const workspace = activeWorkspaceId();
  const key = checkpointKey(principal, workspace, sessionId);
  const readyAt = document === null ? 0 : Date.now() + 400;
  const queued = writes.get(key);
  if (queued) {
    queued.latest = document;
    if (document) queued.bookmarks.set(document.material_id, document);
    queued.version++;
    queued.readyAt = readyAt;
    queued.wake?.();
    return queued.done;
  }
  const url = apiUrl(scopedUrl(`/api/sessions/${encodeURIComponent(sessionId)}/document-session`, workspace));
  const entry: PendingWrite = {
    latest: document,
    bookmarks: new Map(document ? [[document.material_id, document]] : []),
    version: 0,
    readyAt,
    done: Promise.resolve(),
  };
  if (!writes.size) {
    window.addEventListener("pagehide", flushBeforeLeaving);
    window.document.addEventListener("visibilitychange", flushWhenHidden);
  }
  writes.set(key, entry);
  entry.done = (async () => {
    try {
      for (;;) {
        const delay = entry.readyAt - Date.now();
        if (delay > 0) {
          await new Promise<void>((resolve) => {
            const timer = setTimeout(resolve, delay);
            entry.wake = () => { clearTimeout(timer); resolve(); };
          });
          entry.wake = undefined;
          continue;
        }
        const next = entry.latest;
        const version = entry.version;
        const bookmarks = Array.from(entry.bookmarks.values());
        if (recoveryPrincipal() !== principal) return;
        try {
          const response = await apiFetch(url, {
            method: "PUT",
            keepalive: true,
            skipAuthRedirect: true,
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              document: next,
              bookmarks: bookmarks.filter(bookmark => bookmark.material_id !== next?.material_id),
            }),
          });
          if (!response.ok) throw new Error("Reading position could not be saved");
        } catch (error) {
          // Even if an older request failed, the newer page or close still needs sending.
          if (entry.version === version) throw error;
          continue;
        }
        if (entry.version === version) return;
        for (const bookmark of bookmarks) {
          if (entry.bookmarks.get(bookmark.material_id) === bookmark) {
            entry.bookmarks.delete(bookmark.material_id);
          }
        }
      }
    } finally {
      writes.delete(key);
      if (!writes.size) {
        window.removeEventListener("pagehide", flushBeforeLeaving);
        window.document.removeEventListener("visibilitychange", flushWhenHidden);
      }
    }
  })();
  return entry.done;
}
