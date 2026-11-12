"use client";

import { useParams } from "next/navigation";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import { InstitutionApiError, type RosterPreview, institutionApi } from "@/lib/institution-api";
import { Button, Card, Notice } from "../../../_ui";
import { Table, errorText, useInstitution } from "../../../_shell";

const OUTCOMES = ["invite", "already_invited", "add_to_run", "no_change", "reject"] as const;

/** Roster upload → preview → commit → rollback (D6, F8). The preview writes nothing. */
export default function RosterImportPage() {
  const { t } = useTranslation();
  const { key } = useParams<{ key: string }>();
  useInstitution();
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<RosterPreview | null>(null);
  const [onlyRejects, setOnlyRejects] = useState(false);
  const [committed, setCommitted] = useState<{ rollback_until: string | null } | null>(null);
  const [plan, setPlan] = useState<Awaited<ReturnType<typeof institutionApi.rosterRollbackPlan>> | null>(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const explain = (err: unknown) => {
    if (err instanceof InstitutionApiError) {
      if (err.code === "roster.stale") return t("Something changed since your preview. Upload the file again.");
      if (err.code === "roster.expired") return t("This preview expired. Upload the file again.");
      if (err.code === "readiness.missing") return t("State where rosters come from on the Readiness page first.");
    }
    return errorText(t, err);
  };

  const upload = async () => {
    if (!file) return;
    setBusy(true);
    setError("");
    setCommitted(null);
    setPlan(null);
    try {
      setPreview(await institutionApi.rosterPreview(file, key));
    } catch (err) {
      setError(explain(err));
    } finally {
      setBusy(false);
    }
  };

  const commit = async () => {
    if (!preview) return;
    setBusy(true);
    setError("");
    try {
      setCommitted(await institutionApi.rosterCommit(preview.import_id));
    } catch (err) {
      setError(explain(err));
    } finally {
      setBusy(false);
    }
  };

  const rollback = async () => {
    if (!preview) return;
    setBusy(true);
    try {
      const done = await institutionApi.rosterRollback(preview.import_id);
      setMessage(`${t("Rolled back")}: ${JSON.stringify(done.counts)}`);
      setPlan(null);
    } catch (err) {
      setError(explain(err));
    } finally {
      setBusy(false);
    }
  };

  const counts = preview?.counts ?? {};
  const invite = counts.invite ?? 0;
  const add = counts.add_to_run ?? 0;
  const rows = (preview?.rows ?? []).filter((r) => !onlyRejects || r.outcome === "reject");
  return (
    <Card title={t("Import a roster")}>
      <p className="mb-3 text-sm">
        {t("Upload a CSV export. Every learner row needs the adult confirmation column (yes, y, true or 1).")}
      </p>
      <input type="file" accept=".csv,text/csv" aria-label={t("Roster file")}
        onChange={(e) => setFile(e.target.files?.[0] ?? null)} className="mb-3 block text-sm" />
      <Button onClick={upload} disabled={!file || busy}>{t("Preview")}</Button>
      <Notice kind="error">{error}</Notice>
      <Notice kind="ok">{message}</Notice>
      {preview && (
        <section className="mt-6" aria-live="polite">
          <ul className="mb-3 flex flex-wrap gap-2 text-sm">
            {OUTCOMES.map((o) => <li key={o} className="rounded-full border border-[var(--border)] px-3 py-0.5">{t(o)}: {counts[o] ?? 0}</li>)}
          </ul>
          {preview.ignored_columns.length > 0 && (
            <p className="mb-2 text-sm">{t("Ignored columns")}: {preview.ignored_columns.join(", ")}</p>
          )}
          <label className="mb-2 flex items-center gap-2 text-sm">
            <input type="checkbox" checked={onlyRejects} onChange={(e) => setOnlyRejects(e.target.checked)} />
            {t("Show only rejected rows")}
          </label>
          <Table caption={t("Roster preview")} head={[t("Line"), t("Email"), t("Name"), t("Role"), t("Cohort"), t("Outcome"), t("Reasons")]}
            rows={rows.map((r) => [r.line_no, r.email, r.name, t(r.role), r.run, t(r.outcome),
              [...r.reasons.map((x) => t(x)), ...r.warnings].join("; ")])} />
          {!committed ? (
            <div className="mt-4">
              <Button onClick={commit} disabled={busy || invite + add === 0}>
                {`${t("Invite")} ${invite}, ${t("add to this cohort")} ${add}`}
              </Button>
            </div>
          ) : (
            <div className="mt-4 space-y-2 text-sm">
              <p role="status">{t("Imported.")} {committed.rollback_until && `${t("You can roll back until")} ${new Date(committed.rollback_until).toLocaleString()}.`}</p>
              {!plan ? (
                <Button tone="secondary" onClick={async () => setPlan(await institutionApi.rosterRollbackPlan(preview.import_id))}>
                  {t("Roll back…")}
                </Button>
              ) : (
                <>
                  <p>{t("Rolling back undoes rows nobody has acted on. These are kept")}: {JSON.stringify(plan.counts)}</p>
                  <Button onClick={rollback} disabled={busy}>{t("Confirm rollback")}</Button>
                </>
              )}
            </div>
          )}
        </section>
      )}
    </Card>
  );
}
