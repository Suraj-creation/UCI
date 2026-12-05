"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import { useTranslation } from "react-i18next";
import { courseFeed, type CourseFeedView } from "@/lib/course-feed-api";
import { useStudyReviewScope, isReviewScopeCurrent } from "@/features/study-review/useStudyReview";
import type { ReviewScope } from "@/features/study-review/model";

const statusText = {
  available: "A read-only feed is available for this course.",
  current: "Up to date with the course feed.",
  behind: "New course changes are waiting to be checked.",
  changed: "The course feed permission changed. Review the new source before connecting.",
  deleted: "The provider removed this course feed.",
  revoked: "The provider withdrew access to this course feed.",
  unavailable: "The feed could not be verified. Updates are hidden until it is available.",
  unconfigured: "",
} as const;

export default function CourseFeedPanel({ courseId }: { courseId: string }) {
  const search = useSearchParams();
  const scope = useStudyReviewScope(search.get("dt_workspace") ?? search.get("workspace") ?? "");
  if (!scope) return null;
  return <ScopedFeed key={JSON.stringify([courseId, scope.principal, scope.workspace])} courseId={courseId} scope={scope} />;
}

function ScopedFeed({ courseId, scope }: { courseId: string; scope: ReviewScope }) {
  const { t } = useTranslation();
  const [view, setView] = useState<CourseFeedView | null>(null);
  const [error, setError] = useState(false);
  const [busy, setBusy] = useState(false);
  const active = useRef<AbortController | null>(null);
  const load = useCallback(async (command?: Parameters<typeof courseFeed>[2]) => {
    if (!isReviewScopeCurrent(scope)) return;
    if (active.current && !command) return;
    active.current?.abort();
    const request = new AbortController();
    active.current = request;
    if (command) setBusy(true);
    try {
      const result = await courseFeed(courseId, request.signal, command);
      if (!request.signal.aborted && isReviewScopeCurrent(scope)) { setView(result); setError(false); }
    } catch {
      if (!request.signal.aborted) { setView(null); setError(true); }
    } finally {
      if (active.current === request) { active.current = null; setBusy(false); }
    }
  }, [courseId, scope]);

  useEffect(() => {
    void load();
    const timer = window.setInterval(() => { if (!document.hidden) void load(); }, 15_000);
    const refresh = () => { if (!document.hidden) void load(); };
    document.addEventListener("visibilitychange", refresh);
    window.addEventListener("focus", refresh);
    return () => {
      clearInterval(timer);
      document.removeEventListener("visibilitychange", refresh);
      window.removeEventListener("focus", refresh);
      active.current?.abort();
      active.current = null;
    };
  }, [load]);

  if (!view && !error) return null;
  const button = "rounded-md border border-[var(--border)] px-3 py-2 text-sm disabled:opacity-50";
  return (
    <section className="mt-4 rounded-2xl border border-[var(--border)] bg-[var(--card)] p-4" aria-label={t("Course feed")}>
      <h2 className="font-serif text-lg font-semibold">{t("Course feed")}</h2>
      {view?.origin && <p className="mt-1 text-sm">{view.origin}</p>}
      <p role="status" className="mt-1 text-sm">{t(statusText[view?.status ?? "unavailable"])}</p>
      {view?.last_success != null && <p className="mt-1 text-sm text-[var(--muted-foreground)]">
        {t("Last successful check")} <time dateTime={new Date(view.last_success * 1000).toISOString()}>{new Date(view.last_success * 1000).toLocaleString()}</time>
      </p>}
      {view && view.alerts.length > 0 && <ul className="mt-3 space-y-2">
        {view.alerts.map(alert => <li key={alert.id}>
          <p>{alert.title ?? t("Removed course item")}</p>
          <p className="text-xs text-[var(--muted-foreground)]">{alert.origin} · {alert.item_id} · {t("Revision")} {alert.revision}</p>
        </li>)}
      </ul>}
      <div className="mt-3 flex flex-wrap gap-2">
        {view?.binding && (view.status === "available" || view.status === "changed") && <button className={button}
          disabled={busy} onClick={() => void load({ action: "connect", binding: view.binding!, generation: view.generation })}>{t("Connect read-only feed")}</button>}
        {view?.connected && <>
          <button className={button} disabled={busy} onClick={() => void load({ action: "check", generation: view.generation })}>{t("Check for changes")}</button>
          <button className={button} disabled={busy} onClick={() => void load({ action: "disconnect", generation: view.generation })}>{t("Disconnect feed")}</button>
        </>}
        {error && <button className={button} disabled={busy} onClick={() => void load()}>{t("Refresh")}</button>}
      </div>
    </section>
  );
}
