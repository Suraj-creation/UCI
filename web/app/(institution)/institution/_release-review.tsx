"use client";

import { useState } from "react";
import { useTranslation } from "react-i18next";
import { institutionApi, type Release } from "@/lib/institution-api";
import { institutionStudioApi } from "@/lib/institution-studio-api";
import { errorText, useInstitution } from "./_shell";
import { ActionLink, Button, Card, Field, Notice } from "./_ui";
import { ConfigurationSummaryView } from "./_configuration-summary";

export function ReleaseReview({ release, onChanged }: { release: Release; onChanged: () => Promise<void> }) {
  const { t } = useTranslation();
  const { can } = useInstitution();
  const [comment, setComment] = useState("");
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const proposed = release.configuration?.operations ?? [];
  const summary = release.configuration_summary;
  const readableSummary = summary && Array.isArray(summary.sessions) ? summary : null;
  const act = async (action: "approve" | "reject" | "apply" | "resume" | "refresh") => {
    setBusy(action); setError("");
    try {
      if (action === "approve") await institutionApi.approve(release.id, comment);
      else if (action === "reject") await institutionApi.reject(release.id, comment);
      else if (action === "apply" || action === "resume") await institutionStudioApi[action](release.id);
      await onChanged();
    } catch (err) { setError(errorText(t, err)); }
    finally { setBusy(""); }
  };
  return <Card title={t("Review configuration change")} description={t("Approval records your decision. Applying is a separate action that publishes the approved configuration.")}>
    <dl className="mb-5 grid gap-x-4 gap-y-2 text-sm sm:grid-cols-[auto_minmax(0,1fr)]">
      <dt className="text-muted-foreground">{t("Status")}</dt><dd className="font-medium">{t(release.status.replaceAll("_", " "))}</dd>
      <dt className="text-muted-foreground">{t("Template")}</dt><dd className="break-words">{release.template}</dd>
      <dt className="text-muted-foreground">{t("Submitted")}</dt><dd>{new Date(release.created_at).toLocaleString()}</dd>
    </dl>
    {readableSummary ? <ConfigurationSummaryView summary={readableSummary} /> : proposed.length > 0 && <section aria-label={t("Proposed configuration")} className="mb-6 rounded-lg border border-border bg-secondary/30 p-4">
      <h3 className="mb-3 text-sm font-semibold">{t("Proposed configuration")}</h3>
      <dl className="space-y-3 text-sm">{proposed.map((operation, index) => {
        if (operation.op === "set_org_profile") return <div key={index}><dt className="text-muted-foreground">{t("Institution name")}</dt><dd className="mt-1 break-words font-medium">{operation.display_name}</dd></div>;
        if (operation.op === "create_definition") return <div key={index}><dt className="text-muted-foreground">{t("Programme")}</dt><dd className="mt-1 break-words font-medium">{operation.title}</dd></div>;
        if (operation.op === "add_node") return <div key={index}><dt className="text-muted-foreground">{t("Session")}</dt><dd className="mt-1 break-words">{operation.title}</dd></div>;
        if (operation.op === "create_run") return <div key={index}><dt className="text-muted-foreground">{t("Cohort")}</dt><dd className="mt-1 space-y-1"><p className="break-words font-medium">{operation.display_label}</p><p>{t("Start date")}: <time dateTime={operation.starts_on}>{operation.starts_on}</time> · {t("End date")}: <time dateTime={operation.ends_on}>{operation.ends_on}</time></p></dd></div>;
        return null;
      })}</dl>
    </section>}
    <h3 className="mb-2 text-sm font-medium">{t("What changes")}</h3>
    <ul className="mb-5 max-h-72 overflow-auto divide-y divide-border rounded-lg border border-border text-sm">
      {release.plan.changes.map((change, index) => <li key={index} className="flex flex-wrap gap-x-3 gap-y-1 px-3 py-3"><span>{t(change.action)}</span><span className="text-muted-foreground">{t(change.kind.replaceAll("_", " "))}</span><span className="min-w-0 break-all">{change.key}</span></li>)}
    </ul>
    <h3 className="mb-2 text-sm font-medium">{t("Impact")}</h3>
    <ul className="mb-5 space-y-1 text-sm text-muted-foreground">
      <li>{t("Cohorts affected")}: {release.plan.impact.runs_affected ?? 0}</li>
      <li>{t("Enrolled learners affected")}: {release.plan.impact.enrollments_affected ?? 0}</li>
      <li>{t("Learning records on removed sessions")}: {release.plan.impact.evidence_rows_on_removed_nodes ?? 0}</li>
    </ul>
    {release.status === "pending_approval" && can("config.approve") && <>
      <Field label={t("Comment (optional)")} value={comment} onChange={setComment} disabled={!!busy} maxLength={2000} />
      <div className="flex flex-wrap gap-3"><Button onClick={() => void act("approve")} loading={busy === "approve"} disabled={!!busy}>{t("Approve")}</Button><Button tone="secondary" onClick={() => void act("reject")} loading={busy === "reject"} disabled={!!busy}>{t("Reject")}</Button></div>
    </>}
    {release.approval_comment && <p className="my-3 break-words text-sm">{t("Comment")}: {release.approval_comment}</p>}
    {release.status === "approved" && can("config.apply") && <Button onClick={() => void act("apply")} loading={busy === "apply"} disabled={!!busy}>{t("Apply approved changes")}</Button>}
    {(release.status === "applied" || release.status === "degraded") && <div className="space-y-3">
      <p role="status" className="text-sm font-medium">{release.status === "degraded" ? t("Provisioning needs attention. Fix the cause, then resume provisioning.") : t("Configuration is saved. Finish provisioning before adding students.")}</p>
      {can("config.apply") && <Button tone="secondary" onClick={() => void act("resume")} loading={busy === "resume"} disabled={!!busy}>{t("Resume provisioning")}</Button>}
    </div>}
    {release.status === "complete" && <div className="space-y-3"><p role="status" className="text-sm font-medium">{t("Configuration published. Complete cohort launch checks before enrolling students.")}</p>
      <div><ActionLink href="/institution/readiness">{t("Review launch readiness")}</ActionLink></div>
    </div>}
    {release.status === "rejected" && <p className="text-sm text-muted-foreground">{t("This proposal was rejected. Start a new draft to propose revised changes.")}</p>}
    <div className="mt-4"><Button tone="secondary" onClick={() => void act("refresh")} loading={busy === "refresh"} disabled={!!busy}>{t("Refresh release status")}</Button></div>
    <Notice kind="error">{error}</Notice>
  </Card>;
}
