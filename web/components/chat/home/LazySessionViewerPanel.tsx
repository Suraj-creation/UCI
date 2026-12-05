"use client";

import dynamic from "next/dynamic";
import {
  forwardRef,
  useCallback,
  useEffect,
  useImperativeHandle,
  useRef,
  useState,
} from "react";
import type {
  SessionViewerPanelHandle,
  SessionViewerPanelProps,
} from "./SessionViewerPanel";
import { recoveryPrincipal } from "@/lib/recovery-principal";
import { activeWorkspaceId } from "@/lib/workspace-scope";

export type { SessionViewerPanelHandle } from "./SessionViewerPanel";

// The viewer's activity, follow-up, and consultation UI is only needed once
// the panel opens or an event requests a tab.
const LoadedSessionViewerPanel = dynamic(
  () => import("./SessionViewerPanel"),
  { ssr: false },
);

type QueuedCall = {
  scope: string;
  run: (panel: SessionViewerPanelHandle) => void;
  cancel?(): void;
};

// Calls still queued when the page unmounts: [scope, calls, expiry]. The
// first reply's /chat -> /chat/<id> hop remounts the page with the same scope,
// and a live goto lands about then; a mount within 2 s adopts them. Every
// unmount overwrites it, so nothing is adopted twice. (A tuple: /chat's eager
// bundle is at its budget.)
let carried: [string, QueuedCall[], number] | undefined;

const LazySessionViewerPanel = forwardRef<
  SessionViewerPanelHandle,
  SessionViewerPanelProps
>(function LazySessionViewerPanel(props, ref) {
  const panelRef = useRef<SessionViewerPanelHandle | null>(null);
  const queuedCalls = useRef<QueuedCall[]>([]);
  const [loadRequested, setLoadRequested] = useState(props.open);
  const scope = JSON.stringify([props.sessionId, recoveryPrincipal(), activeWorkspaceId()]);
  // Once opened, stay mounted. Unmounting on close cut the slide-out short
  // (the panel vanished while the chat column was still easing back) and
  // threw away the open tabs.
  if (props.open && !loadRequested) setLoadRequested(true);

  // Warm the chunk once the page goes idle, so the first open slides in with
  // the chat column's squeeze instead of trailing it by a network fetch.
  // Opportunistic: where requestIdleCallback is missing the first open simply
  // loads on demand, as before.
  useEffect(() => {
    if (typeof window.requestIdleCallback !== "function") return;
    const id = window.requestIdleCallback(
      () => void import("./SessionViewerPanel"),
      { timeout: 4000 },
    );
    return () => window.cancelIdleCallback(id);
  }, []);

  const callPanel = useCallback(
    (run: QueuedCall["run"], cancel?: () => void) => {
      if (panelRef.current) {
        run(panelRef.current);
      } else {
        queuedCalls.current.push({ scope, run, cancel });
        setLoadRequested(true);
      }
    },
    [scope],
  );

  // Chat events and attachment clicks can arrive while the panel chunk is
  // loading. Replay them in order once its imperative ref becomes available.
  const setPanelRef = useCallback(
    (panel: SessionViewerPanelHandle | null) => {
      panelRef.current = panel;
      if (!panel) return;
      const calls = queuedCalls.current;
      queuedCalls.current = [];
      for (const call of calls) {
        if (call.scope === scope) call.run(panel);
        else call.cancel?.();
      }
    },
    [scope],
  );
  useEffect(() => {
    if (carried?.[0] === scope && Date.now() < carried[2]) {
      for (const call of carried[1]) callPanel(call.run);
    }
    return () => {
      const calls = queuedCalls.current.filter(call => call.scope === scope);
      queuedCalls.current = queuedCalls.current.filter(call => call.scope !== scope);
      for (const call of calls) call.cancel?.();
      // A call that can be cancelled (it owes an answer) has just been answered.
      carried = [scope, calls.filter(call => !call.cancel), Date.now() + 2e3];
    };
  }, [scope, callPanel]);

  useImperativeHandle(
    ref,
    () => ({
      openFileTab: (attachment) =>
        callPanel((panel) => panel.openFileTab(attachment)),
      openWebTab: (url) => callPanel((panel) => panel.openWebTab(url)),
      openMarkdownNoteTab: () =>
        callPanel((panel) => panel.openMarkdownNoteTab()),
      openQuizFollowupTab: (context) =>
        callPanel((panel) => panel.openQuizFollowupTab(context)),
      openSelectionTutorTab: (selection, language, question) =>
        callPanel((panel) => panel.openSelectionTutorTab(selection, language, question)),
      // A dropped request resolves without authority rather than hanging.
      prepareSelectionTutorTab: (selection, language) =>
        new Promise((resolve, reject) =>
          callPanel((panel) =>
            panel.prepareSelectionTutorTab(selection, language).then(resolve, reject),
            () => resolve({ status: "failed" }),
          ),
        ),
      revealTab: (tabId) => callPanel((panel) => panel.revealTab(tabId)),
      openGeogebraTab: (payload) =>
        callPanel((panel) => panel.openGeogebraTab(payload)),
      openSubagentTab: (callId, label, events, focus) =>
        callPanel((panel) => panel.openSubagentTab(callId, label, events, focus)),
      focusActivityHome: () => callPanel((panel) => panel.focusActivityHome()),
      documentAction: (payload) =>
        callPanel((panel) => panel.documentAction(payload)),
      readDocumentContext: () => panelRef.current?.readDocumentContext(),
      openDocumentPeek: (peek, presentation) =>
        callPanel((panel) => panel.openDocumentPeek(peek, presentation)),
      openDocumentAttachment: (sessionId, attachment) =>
        callPanel((panel) => panel.openDocumentAttachment(sessionId, attachment)),
      openDocumentSource: source => callPanel(panel => panel.openDocumentSource(source)),
    }),
    [callPanel],
  );

  return loadRequested || props.open ? (
    <LoadedSessionViewerPanel {...props} ref={setPanelRef} />
  ) : null;
});

export default LazySessionViewerPanel;
