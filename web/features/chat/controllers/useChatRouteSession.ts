"use client";

import { usePathname, useRouter } from "next/navigation";
import { useMemo } from "react";

export function routeSessionId(value: string | undefined): string | null {
  const normalized = value?.trim() ?? "";
  return normalized || null;
}

export function shouldRevalidateCachedSession(input: {
  routeSessionId: string | null;
  selectedSessionId: string | null;
  hasCachedMessages: boolean;
  isStreaming: boolean;
}): boolean {
  return Boolean(
    input.routeSessionId &&
    input.hasCachedMessages &&
    !input.isStreaming &&
    input.routeSessionId === input.selectedSessionId,
  );
}

export function useChatRouteSession() {
  const pathname = usePathname();
  const router = useRouter();
  const sessionId = useMemo(
    () => {
      const match = /^\/chat\/([^/]+)\/?$/.exec(pathname ?? "");
      if (!match) return null;
      try { return routeSessionId(decodeURIComponent(match[1])); }
      catch { return null; }
    },
    [pathname],
  );
  return { router, sessionId };
}
