"use client";

import { useTranslation } from "react-i18next";
import type { StudioBody, StudioState } from "@/lib/institution-studio-api";
import { Button, Card, Field } from "../_ui";

const selectStyle = "min-h-11 w-full rounded-lg border border-input bg-background px-3 text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring";

export function StudioCurriculum({ body, programmes, disabled, onChange }: {
  body: StudioBody; programmes: StudioState["programmes"]; disabled: boolean; onChange: (body: StudioBody) => void;
}) {
  const { t } = useTranslation();
  const programme = (patch: Partial<StudioBody["programme"]>) => onChange({ ...body, programme: { ...body.programme, ...patch } });
  return <fieldset disabled={disabled} className="min-w-0 space-y-6">
    <Card title={t("1. Your institution")} description={t("Use the name your learners recognize. Names can be written in Hindi or any other language.")}>
      <Field label={t("Institution name")} value={body.organization.display_name} onChange={(display_name) => onChange({ ...body, organization: { ...body.organization, display_name } })} maxLength={200} autoComplete="organization" required />
    </Card>
    <Card title={t("2. Programme and sessions")} description={t("Create a curriculum or use a published programme for your new cohort.")}>
      <label className="mb-4 block text-sm"><span className="mb-1 block text-muted-foreground">{t("Programme")}</span>
        <select className={selectStyle} value={body.programme.existing_key} onChange={(event) => programme({ existing_key: event.target.value })}>
          <option value="">{t("Create a new programme")}</option>
          {programmes.filter((item) => item.published_version != null).map((item) => <option key={item.key} value={item.key}>{item.title}</option>)}
        </select></label>
      {!body.programme.existing_key && <>
        <Field label={t("Programme title")} value={body.programme.title} onChange={(title) => programme({ title })} required maxLength={300} />
        <div className="mt-5 space-y-3">
          {body.programme.sessions.map((session, index) => <div key={index} className="rounded-lg border border-border p-4">
            <div className="grid gap-x-4 sm:grid-cols-[minmax(0,1fr)_180px]">
              <Field label={t("Session {{number}} title", { number: index + 1 })} value={session.title} onChange={(title) => programme({ sessions: body.programme.sessions.map((row, i) => i === index ? { ...row, title } : row) })} maxLength={300} required />
              <label className="mb-3 block text-sm"><span className="mb-1 block text-muted-foreground">{t("Session {{number}} activity", { number: index + 1 })}</span>
                <select className={selectStyle} value={session.activity} onChange={(event) => programme({ sessions: body.programme.sessions.map((row, i) => i === index ? { ...row, activity: event.target.value } : row) })}>
                  {["concept", "case", "lab", "reading", "assessment", "project", "discussion"].map((activity) => <option key={activity} value={activity}>{t(activity)}</option>)}
                </select></label>
            </div>
            {body.programme.sessions.length > 1 && <Button tone="secondary" aria-label={t("Remove session {{number}}", { number: index + 1 })} onClick={() => programme({ sessions: body.programme.sessions.filter((_, i) => i !== index) })}>{t("Remove session")}</Button>}
          </div>)}
          <Button tone="secondary" disabled={body.programme.sessions.length >= 100} onClick={() => programme({ sessions: [...body.programme.sessions, { title: "", key: "", activity: "concept" }] })}>{t("Add session")}</Button>
        </div>
      </>}
    </Card>
    <Card title={t("3. Cohort and requirements")} description={t("A cohort is one group taking your programme between these dates.")}>
      <Field label={t("Cohort name")} value={body.cohort.label} onChange={(label) => onChange({ ...body, cohort: { ...body.cohort, label } })} maxLength={200} required />
      <div className="grid gap-x-4 sm:grid-cols-2"><Field label={t("Start date")} type="date" value={body.cohort.starts_on} onChange={(starts_on) => onChange({ ...body, cohort: { ...body.cohort, starts_on } })} required />
        <Field label={t("End date")} type="date" value={body.cohort.ends_on} min={body.cohort.starts_on || undefined} onChange={(ends_on) => onChange({ ...body, cohort: { ...body.cohort, ends_on } })} required /></div>
      <label className="mb-4 block text-sm"><span className="mb-1 block text-muted-foreground">{t("Learner age policy")}</span>
        <select className={selectStyle} value={body.facts.age_policy} onChange={(event) => onChange({ ...body, facts: { ...body.facts, age_policy: event.target.value } })} required>
          <option value="">{t("Choose a policy")}</option><option value="adult_only">{t("Adults only (18+)")}</option>
        </select></label>
      <Field label={t("Content rights confirmed by")} value={body.facts.content_rights_attested_by} onChange={(content_rights_attested_by) => onChange({ ...body, facts: { ...body.facts, content_rights_attested_by } })} maxLength={200} required />
      <p className="text-sm leading-relaxed text-muted-foreground">{t("Enter the name or role of the person confirming your institution has permission to use the learning materials.")}</p>
    </Card>
  </fieldset>;
}
