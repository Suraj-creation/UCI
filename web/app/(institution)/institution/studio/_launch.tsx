"use client";

import { type ReactNode, useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { institutionApi } from "@/lib/institution-api";
import { institutionStudioApi, type CohortReadiness, type InstitutionTutorReadiness } from "@/lib/institution-studio-api";
import { errorText, useInstitution } from "../_shell";
import { ActionLink, Button, Card, Field, LoadingState, Notice } from "../_ui";

type Fact = Awaited<ReturnType<typeof institutionApi.facts>>[number];

/** Publishing, tutor approval and cohort activation remain distinct owner decisions. */
export function StudioLaunch({ cohortKey, children }: { cohortKey: string; children?: ReactNode }) {
  const { t } = useTranslation();
  const { can } = useInstitution();
  const [cohort, setCohort] = useState<CohortReadiness | null>(null);
  const [tutor, setTutor] = useState<InstitutionTutorReadiness | null>(null);
  const [facts, setFacts] = useState<Fact[]>([]);
  const [values, setValues] = useState<Record<string, string>>({});
  const [daily, setDaily] = useState("10000");
  const [monthly, setMonthly] = useState("10");
  const [concurrent, setConcurrent] = useState("1");
  const [confirmed, setConfirmed] = useState(false);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const refresh = useCallback(() => Promise.all([
    institutionStudioApi.cohortReadiness(cohortKey), institutionStudioApi.tutorReadiness(), institutionApi.facts(),
  ]).then(([nextCohort, nextTutor, nextFacts]) => {
    setCohort(nextCohort); setTutor(nextTutor); setFacts(nextFacts);
  }), [cohortKey]);
  useEffect(() => { void refresh().catch((err) => setError(errorText(t, err))); }, [refresh, t]);

  const act = async (name: string, operation: () => Promise<unknown>) => {
    setBusy(name); setError(""); setNotice("");
    try { await operation(); await refresh(); }
    catch (err) {
      setError(errorText(t, err));
      await refresh().catch(() => undefined);
    } finally { setBusy(""); }
  };
  const labels: Record<string, string> = {
    age_policy: t("Learner age policy"), content_rights_attested_by: t("Permission to use learning materials"),
    roster_source: t("Learner roster source"), success_criteria: t("Programme success criteria"), contract_signed: t("Institution agreement"),
  };
  const hints: Record<string, string> = {
    roster_source: t("Describe where these student details came from."),
    success_criteria: t("Describe the learning outcomes your institution expects."),
    contract_signed: t("Enter the reference for the agreement your institution has actually signed."),
    content_rights_attested_by: t("Name the person confirming your institution has permission to use the learning materials."),
  };
  const quotas = { learner_daily_tokens: Number(daily), org_monthly_cost: Number(monthly), concurrent_turns: Number(concurrent) };
  const quotasValid = Number.isInteger(quotas.learner_daily_tokens) && quotas.learner_daily_tokens >= 1 && quotas.learner_daily_tokens <= 1_000_000 && Number.isFinite(quotas.org_monthly_cost) && quotas.org_monthly_cost >= 0.01 && quotas.org_monthly_cost <= 1000 && Number.isInteger(quotas.concurrent_turns) && quotas.concurrent_turns >= 1 && quotas.concurrent_turns <= 10;
  const demo = cohort?.mode === "local_demo" && tutor?.local_demo_supported;
  const approvalAvailable = !!tutor?.configured && !!tutor.can_approve && can("config.apply");
  const missingDeclarations = (cohort?.missing_facts ?? []).filter((key) => Object.hasOwn(labels, key));

  return <div className="space-y-6">
    <Card title={t("Launch this cohort")} description={t("Publishing prepares the curriculum. Confirm the real launch requirements, approve the institution tutor and explicitly activate the cohort before enrolling students.")}>
      {!cohort || !tutor ? <>{!error && <LoadingState />}{error && <Button tone="secondary" onClick={() => void act("refresh", async () => undefined)} loading={busy === "refresh"}>{t("Retry")}</Button>}</> : <div className="space-y-6">
        <p className="text-sm"><span className="text-muted-foreground">{t("Cohort status")}: </span><strong>{t(cohort.status)}</strong></p>
        {cohort.missing_facts.includes("configuration_complete") && <p role="status" className="text-sm text-muted-foreground">{t("Wait for the approved configuration to finish publishing before activating this cohort.")}</p>}
        {missingDeclarations.length > 0 && <section aria-label={t("Launch requirements")} className="space-y-4">
          <h3 className="text-sm font-semibold">{t("Required declarations")}</h3>
          {missingDeclarations.map((key) => <div key={key} className="rounded-lg border border-border p-4">
            <p className="mb-3 text-sm text-muted-foreground">{hints[key] ?? t("Record only information your institution can confirm.")}</p>
            {can("config.approve") ? <form onSubmit={(event) => {
              event.preventDefault();
              void act(key, async () => { await institutionApi.stateFact(key, values[key].trim()); setNotice(t("Requirement saved.")); });
            }}>
              {key === "age_policy" ? <label className="mb-3 block text-sm"><span className="mb-1 block text-muted-foreground">{labels[key]}</span><select className="min-h-11 w-full rounded-lg border border-input bg-background px-3 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring" required value={values[key] ?? ""} disabled={!!busy} onChange={(event) => setValues((current) => ({ ...current, [key]: event.target.value }))}><option value="">{t("Choose a policy")}</option><option value="adult_only">{t("Adults only (18+)")}</option></select></label> : <Field label={labels[key] ?? key.replaceAll("_", " ")} value={values[key] ?? ""} onChange={(value) => setValues((current) => ({ ...current, [key]: value }))} disabled={!!busy} required maxLength={500} />}
              <Button type="submit" tone="secondary" aria-label={t("Save {{requirement}}", { requirement: labels[key] ?? key })} loading={busy === key} disabled={!!busy || !values[key]?.trim()}>{t("Save requirement")}</Button>
            </form> : <p className="text-sm">{labels[key] ?? key.replaceAll("_", " ")} · {t("Not stated")}</p>}
          </div>)}
        </section>}
        <section aria-label={t("Institution tutor")} className="rounded-lg border border-border p-4 sm:p-5">
          <h3 className="text-sm font-semibold">{t("Institution tutor")}</h3>
          <p className="mt-2 break-words text-sm">{tutor.model_label ?? t("No institution tutor configured")}</p>
          <p role="status" className="mt-2 text-sm font-medium">{tutor.tutor_ready ? t("Tutor ready") : t("Tutor setup incomplete")}</p>
          {tutor.missing_requirements.length > 0 && <ul className="mt-3 list-inside list-disc space-y-1 text-sm text-muted-foreground">{tutor.missing_requirements.map((requirement) => <li key={requirement}>{t(requirement.replaceAll("_", " "))}</li>)}</ul>}
          {tutor.limitations.length > 0 && <ul className="mt-3 space-y-2 text-sm text-muted-foreground">{tutor.limitations.map((limitation) => <li key={limitation}>{t(limitation)}</li>)}</ul>}
          {!tutor.tutor_ready && approvalAvailable ? <form className="mt-5" onSubmit={(event) => {
            event.preventDefault();
            if (!confirmed || !quotasValid) return;
            void act("approve", async () => { await (demo ? institutionStudioApi.approveDemoTutor(quotas) : institutionStudioApi.approveTutor(quotas)); setConfirmed(false); });
          }}>
            {demo && <p className="mb-4 text-sm leading-relaxed text-muted-foreground">{t("This approval is for a local demo. It does not confirm production pricing, region, retention or agreements.")}</p>}
            <div className="grid gap-x-4 sm:grid-cols-3">
              <Field label={t("Daily token limit per learner")} type="number" value={daily} onChange={(value) => { setDaily(value); setConfirmed(false); }} min={1} max={1_000_000} step={1} required disabled={!!busy} />
              <Field label={demo ? t("Reference monthly cost cap (USD)") : t("Monthly cost cap (USD)")} type="number" value={monthly} onChange={(value) => { setMonthly(value); setConfirmed(false); }} min={0.01} max={1000} step={0.01} required disabled={!!busy} />
              <Field label={t("Concurrent tutor turns")} type="number" value={concurrent} onChange={(value) => { setConcurrent(value); setConfirmed(false); }} min={1} max={10} step={1} required disabled={!!busy} />
            </div>
            <label className="mb-4 flex min-h-11 items-start gap-2 text-sm leading-relaxed"><input type="checkbox" className="mt-1 h-4 w-4 shrink-0 accent-primary" checked={confirmed} onChange={(event) => setConfirmed(event.target.checked)} required disabled={!!busy} />{demo ? t("I approve this configured tutor for a local demo only.") : t("I approve this configured tutor for this institution.")}</label>
            <Button type="submit" loading={busy === "approve"} disabled={!!busy || !confirmed || !quotasValid}>{demo ? t("Approve local demo tutor") : t("Approve institution tutor")}</Button>
          </form> : !tutor.tutor_ready && <p className="mt-4 text-sm leading-relaxed text-muted-foreground">{t("Your platform team must finish the institution tutor configuration before approval.")}</p>}
          {tutor.tutor_ready && tutor.quotas && <p className="mt-3 text-sm text-muted-foreground">{t("Daily token limit per learner")}: {tutor.quotas.learner_daily_tokens} · {t("Monthly cost cap (USD)")}: {tutor.quotas.org_monthly_cost} · {t("Concurrent tutor turns")}: {tutor.quotas.concurrent_turns}</p>}
        </section>
        {cohort.status === "active" ? <p role="status" className="text-sm font-medium">{t("Cohort active. Students can join and open their released sessions.")}</p> : <div className="space-y-3">
          <p className="text-sm text-muted-foreground">{t("Activation opens this cohort. Declarations and tutor approval are checked again by the server.")}</p>
          {can("config.apply") && <Button onClick={() => void act("activate", () => institutionStudioApi.activateCohort(cohortKey))} loading={busy === "activate"} disabled={!!busy || !cohort.can_activate}>{t("Activate cohort")}</Button>}
        </div>}
        <div className="flex flex-wrap items-center gap-x-6 gap-y-3"><Button tone="secondary" onClick={() => void act("refresh", async () => undefined)} loading={busy === "refresh"} disabled={!!busy}>{t("Refresh launch checks")}</Button><ActionLink href="/institution/readiness">{t("Review launch readiness")}</ActionLink></div>
        <details className="text-xs text-muted-foreground"><summary className="cursor-pointer py-2">{t("Recorded requirements")}</summary><dl className="mt-2 space-y-2">{facts.map((fact) => <div key={fact.fact_key}><dt>{labels[fact.fact_key] ?? (fact.fact_key === "llm_routes_approved" ? t("Approved AI providers") : fact.fact_key.replaceAll("_", " "))}</dt><dd className="mt-1">{fact.value == null ? t("Not stated") : typeof fact.value === "object" ? t("Recorded") : String(fact.value)}</dd></div>)}</dl></details>
      </div>}
      <Notice kind="error">{error}</Notice><Notice kind="ok">{notice}</Notice>
    </Card>
    {cohort?.status === "active" && children}
  </div>;
}
