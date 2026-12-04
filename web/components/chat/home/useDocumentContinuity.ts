"use client";

import { useEffect, useRef, useState } from "react";

import {
  INITIAL_DOCUMENT_SESSION,
  hasDocumentTab,
  type DocumentSessionState,
} from "@/features/chat/model/document-session";
import {
  continuityWrite,
  createDocumentWriter,
  noteWrittenDocument,
  setDocumentOpen,
} from "@/features/chat/model/document-continuity";
import { updateDocumentSession } from "@/lib/session-api";

/**
 * Keeps where the user left the chat's document with the conversation, and
 * tells the "Continue reading" chip whether a document tab is open.
 *
 * Writes only what the reducer calls the user's own (`userPage`,
 * `userPresentation`), debounced; a user close clears it. Lives in the lazy
 * panel, so `/chat` itself carries none of it.
 */
export function useDocumentContinuity(
  sessionId: string | null,
  session: DocumentSessionState,
): void {
  const [writer] = useState(() =>
    createDocumentWriter(
      // Looked up when a write is sent, not when the panel mounts.
      (id, document, options) => updateDocumentSession(id, document, options),
      noteWrittenDocument,
    ),
  );
  const previous = useRef({ session, sessionId });

  const open = hasDocumentTab(session);
  useEffect(() => {
    if (!sessionId) return;
    setDocumentOpen(sessionId, open);
    return () => setDocumentOpen(sessionId, false);
  }, [sessionId, open]);

  useEffect(() => {
    const before = previous.current;
    previous.current = { session, sessionId };
    // A draft that has just been given its id writes what it already holds.
    const baseline =
      before.sessionId === sessionId ? before.session : INITIAL_DOCUMENT_SESSION;
    const write = sessionId ? continuityWrite(baseline, session) : null;
    if (!sessionId || !write) return;
    if (write.kind === "clear") writer.clear(sessionId);
    else writer.put(sessionId, write.document);
  }, [session, sessionId, writer]);

  // Never lose the last move: send what is waiting when the panel goes away
  // or the page is hidden.
  useEffect(() => {
    const flush = () => writer.flush();
    const onHide = () => {
      if (document.visibilityState === "hidden") flush();
    };
    document.addEventListener("visibilitychange", onHide);
    window.addEventListener("pagehide", flush);
    return () => {
      document.removeEventListener("visibilitychange", onHide);
      window.removeEventListener("pagehide", flush);
      flush();
    };
  }, [writer]);
}
