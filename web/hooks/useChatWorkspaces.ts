"use client";

import { useEffect, useState, useSyncExternalStore } from "react";

import { fetchAuthStatus } from "@/lib/auth";
import { recoveryPrincipal, RECOVERY_PRINCIPAL_CHANGED } from "@/lib/recovery-principal";
import { subscribeSessionChanges } from "@/lib/session-events";
import {
  listWorkspaces,
  type ChatWorkspaceRegistration,
} from "@/lib/workspaces-api";

function subscribePrincipal(notify: () => void) {
  window.addEventListener(RECOVERY_PRINCIPAL_CHANGED, notify);
  return () => window.removeEventListener(RECOVERY_PRINCIPAL_CHANGED, notify);
}

export type WorkspaceCatalogStatus = "loading" | "ready" | "unknown";
type Catalog = { key: string; workspaces: ChatWorkspaceRegistration[]; error: string; status: WorkspaceCatalogStatus };
const empty: Catalog = { key: "", workspaces: [], error: "", status: "loading" };

/**
 * The workspaces a conversation can be filed under.
 *
 * Only the user-created ones: ``system`` is a read-only configuration snapshot
 * and ``general`` is the absence of a binding, so neither is a destination. A
 * workspace is created and renamed from settings, and a conversation is moved
 * from three different surfaces (composer pill, sidebar row menu, chat header),
 * so every surface reloads on the same signal the session list uses instead of
 * each keeping its own idea of what exists.
 */
export function useChatWorkspaces() {
  const principal = useSyncExternalStore(subscribePrincipal, recoveryPrincipal, () => null);
  const [attempt, setAttempt] = useState(0);
  const [catalog, setCatalog] = useState<Catalog>(empty);
  const key = JSON.stringify([principal, attempt]);

  useEffect(() => {
    let alive = true;
    let sequence = 0;
    async function refresh(force: boolean) {
      const request = ++sequence;
      const current = () => alive && request === sequence && recoveryPrincipal() === principal;
      try {
        if (!principal) {
          await fetchAuthStatus({ force });
          if (current()) setCatalog({ ...empty, key, status: "unknown" });
          return;
        }
        const rows = await listWorkspaces(force);
        if (current()) setCatalog({ key, workspaces: rows.filter(row => row.kind === "workspace"), error: "", status: "ready" });
      } catch (err) {
        if (current()) setCatalog({ ...empty, key, status: "unknown", error: err instanceof Error ? err.message : String(err) });
      }
    }
    void refresh(attempt > 0);
    const unsubscribe = subscribeSessionChanges(() => { void refresh(true); });
    return () => {
      alive = false;
      unsubscribe();
    };
  }, [attempt, key, principal]);

  const { workspaces, error, status } = catalog.key === key ? catalog : empty;
  return { workspaces, error, status, retry: () => setAttempt(previous => previous + 1) };
}
