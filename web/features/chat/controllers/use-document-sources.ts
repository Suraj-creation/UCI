import { useCallback, useEffect, useLayoutEffect, useRef, useSyncExternalStore } from "react";
import { recoveryPrincipal } from "@/lib/recovery-principal";
import { activeWorkspaceId } from "@/lib/workspace-scope";
import {
  getDocumentSources,
  updateDocumentSource,
  type DocumentSource,
  type DocumentSourcePatch,
} from "@/lib/session-api";

interface SourceView {
  sources: DocumentSource[];
  updating: boolean;
  hasError: boolean;
}

interface SourceScope {
  view: SourceView;
  listeners: Set<() => void>;
  read?: AbortController;
  write?: Promise<boolean>;
}

const EMPTY_VIEW: SourceView = { sources: [], updating: false, hasError: false };
const scopes = new Map<string, SourceScope>();

function sourceScope(key: string): SourceScope {
  let entry = scopes.get(key);
  if (!entry) {
    entry = { view: EMPTY_VIEW, listeners: new Set() };
    scopes.set(key, entry);
  }
  return entry;
}

function publish(entry: SourceScope, patch: Partial<SourceView>) {
  entry.view = { ...entry.view, ...patch };
  for (const listener of entry.listeners) listener();
}

function releaseIdleScope(key: string, entry: SourceScope) {
  if (entry.listeners.size || entry.write || scopes.get(key) !== entry) return;
  entry.read?.abort();
  scopes.delete(key);
}

export function useDocumentSources(sessionId: string | null, streaming: boolean, lastMessageId?: number) {
  const workspace = activeWorkspaceId();
  const key = JSON.stringify([recoveryPrincipal(), workspace, sessionId]);
  const visit = useRef<{ key: string } | null>(null);
  useLayoutEffect(() => {
    visit.current = { key };
    return () => { visit.current = null; };
  }, [key]);

  const subscribe = useCallback((listener: () => void) => {
    const entry = sourceScope(key);
    entry.listeners.add(listener);
    return () => {
      entry.listeners.delete(listener);
      releaseIdleScope(key, entry);
    };
  }, [key]);
  const getSnapshot = useCallback(() => scopes.get(key)?.view ?? EMPTY_VIEW, [key]);
  const view = useSyncExternalStore(subscribe, getSnapshot, () => EMPTY_VIEW);

  useEffect(() => {
    if (!sessionId || streaming) return;
    const entry = sourceScope(key);
    if (entry.write) return;

    entry.read?.abort();
    const read = new AbortController();
    entry.read = read;
    const setSources = (sources: DocumentSource[]) => {
      if (entry.read === read && !read.signal.aborted) publish(entry, { sources });
    };
    void getDocumentSources(sessionId, workspace, read.signal).then(
      setSources,
      () => setSources(EMPTY_VIEW.sources),
    );
    return () => {
      read.abort();
      if (entry.read === read) entry.read = undefined;
    };
  }, [sessionId, workspace, key, streaming, lastMessageId]);

  const update = useCallback((handle: string, patch: DocumentSourcePatch) => {
    if (!sessionId || streaming || visit.current?.key !== key) return;
    const entry = sourceScope(key);
    if (entry.write) return;

    entry.read?.abort();
    entry.read = undefined;
    entry.write = updateDocumentSource(sessionId, workspace, handle, patch).then(
      sources => {
        publish(entry, { sources });
        return true;
      },
      () => {
        publish(entry, { hasError: true });
        return false;
      },
    ).finally(() => {
      entry.write = undefined;
      publish(entry, { updating: false });
      releaseIdleScope(key, entry);
    });
    publish(entry, { updating: true, hasError: false });
  }, [key, sessionId, streaming, workspace]);

  const pendingUpdate = useCallback(() => {
    const current = visit.current;
    if (current?.key !== key) return Promise.resolve(false);
    return scopes.get(key)?.write?.then(saved => saved && visit.current === current);
  }, [key]);
  const isExcluded = useCallback((materialId: string) =>
    scopes.get(key)?.view.sources.some(source => !source.included && source.material_id === materialId) ?? false,
  [key]);

  return { ...view, update, pendingUpdate, isExcluded };
}
