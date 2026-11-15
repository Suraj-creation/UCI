"use client";

import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { institutionApi } from "@/lib/institution-api";
import { ActionLink, Button, Card, EmptyState, Field, LoadingState, Notice } from "../_ui";
import { errorText, useInstitution } from "../_shell";

type Fact = Awaited<ReturnType<typeof institutionApi.facts>>[number];

export default function ReadinessPage() {
  const { t } = useTranslation();
  const { me, can } = useInstitution();
  const [facts, setFacts] = useState<Fact[] | null>(null);
  const [values, setValues] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const load = useCallback(() => {
    institutionApi.facts().then(setFacts, (err) => setError(errorText(t, err)));
  }, [t]);
  useEffect(() => { if (me) load(); }, [me, load]);
  const save = async (key: string) => {
    setBusy(key); setError(""); setNotice("");
    try {
      await institutionApi.stateFact(key, values[key]);
      setNotice(t("Requirement saved."));
      load();
    } catch (err) { setError(errorText(t, err)); }
    finally { setBusy(null); }
  };
  const labels: Record<string, string> = {
    age_policy: t("Learner age policy"), content_rights_attested_by: t("Permission to use learning materials"),
    roster_source: t("Learner roster source"), success_criteria: t("Programme success criteria"),
    contract_signed: t("Institution agreement"), llm_routes_approved: t("Approved AI providers"),
  };
  return <div className="max-w-4xl space-y-6">
    <p className="max-w-prose text-sm leading-relaxed text-muted-foreground">{t("Confirm the requirements your institution must meet before publishing configuration or opening a cohort. Saving a requirement does not launch the programme.")}</p>
    <Notice kind="error">{error}</Notice><Notice kind="ok">{notice}</Notice>
    {!facts && !error && <LoadingState />}
    {facts?.length === 0 && <Card title={t("Launch requirements")}>
      <EmptyState title={t("Waiting for your first configuration")} action={<ActionLink href="/institution/get-started">{t("See the setup steps")}</ActionLink>}>
        {t("Requirements appear after your platform operator submits the first programme configuration.")}
      </EmptyState>
    </Card>}
    {facts && facts.length > 0 && <>
      <p className="text-sm text-muted-foreground">{t("Recorded requirements")}: <strong className="text-foreground">{facts.filter((f) => f.value != null).length} / {facts.length}</strong></p>
      {facts.map((f) => <Card key={f.fact_key} title={labels[f.fact_key] ?? f.fact_key.replaceAll("_", " ")}
        description={f.gate === "apply" ? t("Required before configuration can be applied.") : f.gate === "go_live" ? t("Required before the cohort goes live.") : t("Institution requirement")}>
        <div className="mb-4 flex flex-wrap gap-x-6 gap-y-2 text-sm">
          <p><span className="text-muted-foreground">{t("Current value")}: </span>{f.value == null ? t("Not stated") : String(f.value)}</p>
          {f.stated_at && <p className="text-muted-foreground">{t("Last updated")}: {new Date(f.stated_at).toLocaleDateString()}</p>}
        </div>
        {f.fact_key === "llm_routes_approved" ? <p className="text-sm text-muted-foreground">{t("Approve the configured institution tutor from the cohort launch controls. Provider approval cannot be recorded as free text.")}</p> : can("config.approve") && <form className="grid items-end gap-3 sm:grid-cols-[minmax(0,1fr)_auto]" onSubmit={(e) => { e.preventDefault(); void save(f.fact_key); }}>
          {f.fact_key === "age_policy" ? <label className="mb-3 block text-sm"><span className="mb-1 block text-muted-foreground">{t("Learner age policy")}</span>
            <select className="min-h-11 w-full rounded-lg border border-input bg-background px-3 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring" required value={values[f.fact_key] ?? ""} onChange={(e) => setValues((p) => ({ ...p, [f.fact_key]: e.target.value }))}>
              <option value="">{t("Choose a policy")}</option><option value="adult_only">{t("Adults only (18+)")}</option>
            </select></label> : <Field label={t("New value")} value={values[f.fact_key] ?? ""} onChange={(v) => setValues((p) => ({ ...p, [f.fact_key]: v }))} required />}
          <div className="mb-3"><Button type="submit" loading={busy === f.fact_key} disabled={busy !== null || !values[f.fact_key]?.trim()}>{t("Save requirement")}</Button></div>
        </form>}
        <details className="mt-3 text-xs text-muted-foreground"><summary className="w-fit cursor-pointer py-2">{t("Technical reference")}</summary><code>{f.fact_key}</code>{f.stated_by && <p className="mt-2 break-all">{t("Stated by")}: {f.stated_by}</p>}</details>
      </Card>)}
    </>}
  </div>;
}
