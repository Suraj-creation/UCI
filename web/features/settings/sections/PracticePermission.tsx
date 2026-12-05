"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { apiFetch, apiUrl } from "@/lib/api";
import { scopedUrl } from "@/lib/workspace-scope";
import { newId } from "@/features/responsibilities/pending";
import { withSessionStorage } from "@/shared/storage";
import { Button, StatusChip } from "@/shared/ui";

type Permission = {
  entitlement_id: string;
  version: number;
  state: "proposed" | "accepted" | "paused" | "declined" | "stopped" | "revoked";
  expires_at: number;
  granted_by: string;
  last_checked: number | null;
};
type Report = { reason: string; permission: Permission | null; last_request_id?: string };
type Suggestion = { id: string; title: string; source_title: string };
type ReadState = { report: Report; items: Suggestion[]; resultUnavailable: boolean };

async function request<T>(url: string, body?: object): Promise<T> {
  const response = await apiFetch(apiUrl(scopedUrl(url, "")), body === undefined
    ? { cache: "no-store" }
    : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  if (!response.ok) throw new Error(String(response.status));
  return response.json();
}

const fieldStyle = "min-h-11 max-w-full rounded-md border border-border bg-background px-3 py-2 text-base sm:text-sm";

export function PracticePermission({ learnerId }: { learnerId?: string }) {
  const { t } = useTranslation();
  const path = learnerId ? "/api/study-permissions/learners/" + encodeURIComponent(learnerId) : "/api/study-permissions/me";
  const [view, setView] = useState<ReadState | null>(null);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [until, setUntil] = useState("");
  const generation = useRef(0);
  const refresh = useCallback(async () => {
    const id = ++generation.current;
    try {
      const report = await request<Report>(path);
      const grant = report.permission;
      let items: Suggestion[] = [];
      let resultUnavailable = false;
      if (!learnerId && report.reason === "available" && grant?.state === "accepted" && report.last_request_id) {
        const query = new URLSearchParams({ permission_id: grant.entitlement_id,
          version: String(grant.version), request_id: report.last_request_id });
        try { items = await request<Suggestion[]>(path + "/result?" + query); }
        catch { resultUnavailable = true; }
      }
      if (generation.current === id) setView({ report, items, resultUnavailable });
    } catch {
      if (generation.current === id) {
        setView(null);
        setNotice(t("AVEN could not check this permission."));
      }
    }
  }, [learnerId, path, t]);

  useEffect(() => {
    void refresh();
    const reopen = () => { setView(null); void refresh(); };
    const disconnect = () => {
      ++generation.current;
      setView(null);
      setNotice(t("Reconnect to check this permission."));
    };
    const visibility = () => {
      if (document.hidden) { ++generation.current; setView(null); }
      else reopen();
    };
    const timer = window.setInterval(() => { if (!document.hidden) void refresh(); }, 10000);
    window.addEventListener("pageshow", reopen);
    window.addEventListener("focus", reopen);
    window.addEventListener("offline", disconnect);
    window.addEventListener("online", reopen);
    document.addEventListener("visibilitychange", visibility);
    return () => {
      ++generation.current;
      clearInterval(timer);
      window.removeEventListener("pageshow", reopen);
      window.removeEventListener("focus", reopen);
      window.removeEventListener("offline", disconnect);
      window.removeEventListener("online", reopen);
      document.removeEventListener("visibilitychange", visibility);
    };
  }, [refresh, t]);

  const grant = view?.report.permission;
  const run = async (action: string) => {
    setBusy(true);
    setNotice("");
    ++generation.current;
    const revision = { permission_id: grant?.entitlement_id, version: grant?.version };
    try {
      if (action === "propose") {
        await request(path, { expires_at: Date.parse(until) / 1000,
          previous_id: grant?.entitlement_id ?? null, previous_version: grant?.version ?? null });
      } else if (action === "limit") {
        await request(path + "/limit", { ...revision, expires_at: Date.parse(until) / 1000 });
      } else if (action === "check" && grant) {
        const key = "aven.practice-check." + grant.entitlement_id + "." + grant.version;
        const requestId = withSessionStorage((storage) => {
          const id = storage.getItem(key) || newId();
          storage.setItem(key, id);
          return id;
        });
        await request(path + "/check", { ...revision, request_id: requestId });
        withSessionStorage((storage) => storage.removeItem(key));
      } else if (action === "revoke") {
        await request(path + "/revoke", revision);
      } else {
        await request(path + "/choice", { ...revision, action });
      }
    } catch {
      setNotice(t("The request could not be confirmed. Check the current permission before trying again."));
    } finally {
      await refresh();
      setBusy(false);
    }
  };
  const active = view?.report.reason === "available";
  const terminal = grant && ["revoked", "stopped", "declined"].includes(grant.state);
  const button = (action: string, label: string, disabled = false) => (
    <Button type="button" className="min-h-11" disabled={busy || disabled}
      variant={["accept", "check", "propose", "resume"].includes(action) ? "primary" : "secondary"}
      onClick={() => void run(action)}>{label}</Button>
  );
  const future = Date.parse(until) > Date.now();
  const states = {
    proposed: t("Awaiting the learner’s decision"), accepted: t("Accepted by the learner"),
    paused: t("Paused by the learner"), declined: t("Declined by the learner"),
    stopped: t("Stopped by the learner"), revoked: t("Revoked by the guardian"),
  };
  return (
    <section className="mt-6 min-w-0 space-y-4 border-t border-border pt-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="font-semibold">{t("Private Practice suggestions")}</h3>
        {grant && <StatusChip tone={active && grant.state === "accepted" ? "success" : "neutral"}>{states[grant.state]}</StatusChip>}
      </div>
      <p className="max-w-prose text-sm leading-relaxed text-muted-foreground">{t("Check due Practice items in the learner’s General workspace when the learner asks. Only the learner can see the suggestion. The guardian can see the permission and the time of the last check.")}</p>
      {view && !grant && <p className="text-sm">{view.report.reason === "no_permission"
        ? t("No permission has been proposed.") : t("A verified age and consent policy is required for this learner.")}</p>}
      {grant && <div className="space-y-2 text-sm">
        <dl className="flex flex-wrap gap-x-7 gap-y-2">
          <div><dt className="text-xs text-muted-foreground">{t("Expires")}</dt><dd className="font-medium">{new Date(grant.expires_at * 1000).toLocaleString()}</dd></div>
          {grant.last_checked !== null && <div><dt className="text-xs text-muted-foreground">{t("Last Practice check")}</dt><dd className="font-medium">{new Date(grant.last_checked * 1000).toLocaleString()}</dd></div>}
        </dl>
        <details><summary className="w-fit cursor-pointer rounded-sm py-2 text-xs font-medium text-muted-foreground focus-visible:outline-ring">{t("Granted by")}</summary>
          <p className="break-all text-sm">{grant.granted_by}</p>
        </details>
        {!active && !terminal && <p>{t("This permission is currently unavailable.")}</p>}
      </div>}
      {learnerId && view && (view.report.reason === "no_permission" || grant) && <div className="flex flex-wrap items-end gap-2">
        <label className="grid gap-1 text-sm">{t("Permission end time")}
          <input className={fieldStyle} type="datetime-local" value={until} onChange={e => setUntil(e.target.value)} />
        </label>
        {!grant || terminal || view.report.reason === "permission_ended"
          ? button("propose", t("Propose permission"), !future)
          : button("limit", t("Shorten permission"), !future || Date.parse(until) / 1000 >= grant.expires_at)}
        {grant && !terminal && button("revoke", t("Revoke permission"))}
      </div>}
      {!learnerId && grant && !terminal && <div className="flex flex-wrap gap-2">
        {grant.state === "proposed" && <>{active && button("accept", t("Accept permission"))}{button("decline", t("Decline"))}</>}
        {grant.state === "accepted" && <>{active && button("check", t("Check due Practice items"))}{button("pause", t("Pause"))}</>}
        {active && grant.state === "paused" && button("resume", t("Resume"))}
        {grant.state !== "proposed" && button("stop", t("Stop"))}
      </div>}
      {view?.items.map(item => <div key={item.id} className="min-w-0 border-l-2 border-primary/50 pl-3 [overflow-wrap:anywhere]"><p className="text-sm font-semibold">{item.title}</p><p className="mt-1 text-xs text-muted-foreground">{item.source_title}</p></div>)}
      {!learnerId && active && grant?.state === "accepted" && grant.last_checked !== null && !view?.items.length &&
        <p>{view?.resultUnavailable ? t("This Practice result is no longer available.") : t("No current Practice suggestion.")}</p>}
      <p role="status" className="text-sm">{notice || (!view ? t("Checking permission…") : "")}</p>
    </section>
  );
}
