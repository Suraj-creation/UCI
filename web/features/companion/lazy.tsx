"use client";

import dynamic from "next/dynamic";

// The launcher only appears after a client-side access proof, so nothing of
// the companion is needed for the first paint. Loading it after hydration
// keeps its code (and what it pulls in) out of every page's initial scripts.
export const CompanionHost = dynamic(
  () => import("./CompanionHost").then((module) => module.CompanionHost),
  { ssr: false },
);

export const CompanionConversation = dynamic(
  () =>
    import("./CompanionConversation").then(
      (module) => module.CompanionConversation,
    ),
  { ssr: false },
);
