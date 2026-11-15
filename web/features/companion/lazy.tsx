"use client";

import dynamic from "next/dynamic";

// The launcher only appears after a client-side access proof, so nothing of
// the companion is needed for the first paint. Loading it after hydration
// keeps its code (and what it pulls in) out of every page's initial scripts.

const Absent = () => null;

/**
 * If the companion's code cannot be fetched the page simply has no companion:
 * a failed load must never reach the page's error boundary.
 */
export function orAbsent<T>(loading: Promise<T>): Promise<T | typeof Absent> {
  return loading.catch(() => Absent);
}

export const CompanionHost = dynamic(
  () => orAbsent(import("./CompanionHost").then((m) => m.CompanionHost)),
  { ssr: false },
);

export const CompanionConversation = dynamic(
  () =>
    import("./CompanionConversation")
      .then((m) => m.CompanionConversation)
      // The panel renders inside the host, so the host's code is already
      // loaded: offer the conversation itself rather than nothing.
      .catch(() =>
        orAbsent(import("./CompanionHost").then((m) => m.ConversationUnavailable)),
      ),
  { ssr: false },
);
