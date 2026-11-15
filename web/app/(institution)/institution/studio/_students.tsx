"use client";

import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { InstitutionApiError, institutionApi, type RosterPreview } from "@/lib/institution-api";
import { errorText, Table, useInstitution } from "../_shell";
import { ActionLink, Button, Card, Field, LoadingState, Notice } from "../_ui";

type Student = { name: string; email: string; adult: boolean };
const emptyStudent = (): Student => ({ name: "", email: "", adult: false });
const csvCell = (value: string) => `"${value.replaceAll('"', '""')}"`;

/** Student text exists in component memory and the existing roster preview service only. */
export function StudioStudents({ cohortKey, columns }: { cohortKey: string; columns?: Record<string, string> }) {
  const { t } = useTranslation();
  const { can } = useInstitution();
  const [students, setStudents] = useState<Student[]>([emptyStudent()]);
  const [source, setSource] = useState("");
  const [sourceRecorded, setSourceRecorded] = useState<boolean | null>(null);
  const [preview, setPreview] = useState<RosterPreview | null>(null);
  const [committed, setCommitted] = useState(false);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const loadFacts = useCallback(async () => {
    try {
      const facts = await institutionApi.facts();
      setSourceRecorded(facts.some((fact) => fact.fact_key === "roster_source" && fact.value != null && String(fact.value).trim() !== ""));
    } catch (err) { setError(errorText(t, err)); }
  }, [t]);
  useEffect(() => { if (can("people.import")) void loadFacts(); }, [can, loadFacts]);

  const update = (index: number, patch: Partial<Student>) => {
    setStudents((rows) => rows.map((row, i) => i === index ? { ...row, ...patch } : row));
    setPreview(null); setCommitted(false); setError("");
  };
  const explain = (err: unknown) => {
    if (err instanceof InstitutionApiError && ["roster.stale", "roster.expired"].includes(err.code)) {
      setPreview(null);
      return t("This student preview changed or expired. Preview the students again before confirming.");
    }
    if (err instanceof InstitutionApiError && err.code === "readiness.missing") {
      setSourceRecorded(false);
      return t("Record the learner roster source before previewing students.");
    }
    return errorText(t, err);
  };
  const previewStudents = async () => {
    setBusy("preview"); setError(""); setPreview(null);
    try {
      const headers = ["email", "given_name", "role", "run", "adult_confirmed"].map((canonical) => csvCell(columns?.[canonical] ?? canonical)).join(",");
      const csv = [headers, ...students.map((student) =>
        [student.email.trim(), student.name.trim(), "learner", cohortKey, student.adult ? "yes" : "no"].map(csvCell).join(","))].join("\r\n");
      setPreview(await institutionApi.rosterPreview(new File([csv], "students.csv", { type: "text/csv;charset=utf-8" }), cohortKey));
    } catch (err) { setError(explain(err)); }
    finally { setBusy(""); }
  };
  const confirm = async () => {
    if (!preview) return;
    setBusy("commit"); setError("");
    try {
      await institutionApi.rosterCommit(preview.import_id);
      setCommitted(true);
      setStudents([emptyStudent()]);
    } catch (err) { setError(explain(err)); }
    finally { setBusy(""); }
  };
  const valid = students.length > 0 && students.every((row) => row.name.trim() && /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(row.email.trim()) && row.adult);
  const actionable = (preview?.counts.invite ?? 0) + (preview?.counts.add_to_run ?? 0);
  if (!can("people.import")) return <Card title={t("Add students")}><p className="text-sm text-muted-foreground">{t("Your programme team manages student enrollment.")}</p></Card>;

  return <Card title={t("Add students")} description={t("Enter each student's details and confirm they are an adult. Preview first, then confirm to create invitations and cohort enrollment.")}>
    {sourceRecorded === null && !error && <LoadingState />}
    {sourceRecorded === null && error && <Button tone="secondary" onClick={() => { setError(""); void loadFacts(); }}>{t("Retry")}</Button>}
    {sourceRecorded === false && <div className="mb-6 rounded-lg border border-border bg-secondary/40 p-4">
      <p className="mb-3 text-sm text-muted-foreground">{t("Record where these student details came from before importing them.")}</p>
      {can("config.approve") ? <form onSubmit={async (event) => {
        event.preventDefault(); setBusy("source"); setError("");
        try { await institutionApi.stateFact("roster_source", source.trim()); setSourceRecorded(true); }
        catch (err) { setError(errorText(t, err)); }
        finally { setBusy(""); }
      }}><Field label={t("Learner roster source")} value={source} onChange={setSource} required maxLength={500} disabled={!!busy} />
        <Button type="submit" disabled={!!busy || !source.trim()} loading={busy === "source"}>{t("Save roster source")}</Button></form> : <ActionLink href="/institution/readiness">{t("Review launch readiness")}</ActionLink>}
    </div>}
    {!committed && <form onSubmit={(event) => { event.preventDefault(); void previewStudents(); }}>
      <fieldset disabled={!!busy || sourceRecorded !== true} className="min-w-0 space-y-4">
        {students.map((student, index) => <div key={index} className="rounded-lg border border-border p-4">
          <div className="grid gap-x-4 sm:grid-cols-2"><Field label={t("Student {{number}} name", { number: index + 1 })} value={student.name} onChange={(name) => update(index, { name })} maxLength={100} autoComplete="off" required />
            <Field label={t("Student {{number}} email", { number: index + 1 })} type="email" value={student.email} onChange={(email) => update(index, { email })} maxLength={254} autoComplete="off" required /></div>
          <div className="flex flex-wrap items-center justify-between gap-3"><label className="flex min-h-11 items-center gap-2 text-sm"><input type="checkbox" checked={student.adult} onChange={(event) => update(index, { adult: event.target.checked })} required className="h-4 w-4 accent-primary" />{t("Student {{number}} is 18 or older", { number: index + 1 })}</label>
            {students.length > 1 && <Button tone="secondary" aria-label={t("Remove student {{number}}", { number: index + 1 })} onClick={() => { setStudents((rows) => rows.filter((_, i) => i !== index)); setPreview(null); }}>{t("Remove")}</Button>}</div>
        </div>)}
        <div className="flex flex-wrap gap-3"><Button tone="secondary" onClick={() => { setStudents((rows) => [...rows, emptyStudent()]); setPreview(null); }} disabled={students.length >= 50}>{t("Add another student")}</Button>
          <Button type="submit" loading={busy === "preview"} disabled={!valid}>{t("Preview students")}</Button></div>
      </fieldset>
    </form>}
    {preview && <section className="mt-6" aria-label={t("Student preview")}>
      <Table caption={t("Roster preview")} head={[t("Name"), t("Email"), t("Outcome"), t("Reasons")]} rows={preview.rows.map((row) => [row.name, row.email, t(row.outcome), [...row.reasons.map((reason) => t(reason)), ...row.warnings].join("; ")])} />
      {!committed && <div className="mt-4"><p className="mb-3 text-sm text-muted-foreground">{t("Invitations")}: {preview.counts.invite ?? 0} · {t("Add to cohort")}: {preview.counts.add_to_run ?? 0} · {t("Rejected")}: {preview.counts.reject ?? 0}</p>
        <Button onClick={() => void confirm()} disabled={!!busy || actionable === 0 || (preview.counts.reject ?? 0) > 0} loading={busy === "commit"}>{t("Confirm student invitations")}</Button>
        {(preview.counts.reject ?? 0) > 0 && <p className="mt-3 text-sm text-muted-foreground">{t("Correct rejected rows and preview again before confirming.")}</p>}</div>}
    </section>}
    {committed && <><Notice kind="ok">{t("Students added. Invitations and enrollment follow the outcomes shown above.")}</Notice><Button tone="secondary" onClick={() => { setCommitted(false); setPreview(null); }}>{t("Add more students")}</Button></>}
    <Notice kind="error">{error}</Notice>
    <div className="mt-4 flex flex-wrap gap-x-6"><ActionLink href={`/institution/runs/${encodeURIComponent(cohortKey)}/import`}>{t("Import a CSV instead")}</ActionLink><ActionLink href={`/institution/runs/${encodeURIComponent(cohortKey)}`}>{t("Open cohort")}</ActionLink></div>
  </Card>;
}
