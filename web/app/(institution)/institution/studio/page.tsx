"use client";

import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { InstitutionApiError, institutionApi, type Release } from "@/lib/institution-api";
import { institutionStudioApi, type StudioBody, type StudioDraft, type StudioPreview, type StudioState } from "@/lib/institution-studio-api";
import { errorText, useInstitution } from "../_shell";
import { ActionLink, Button, Card, LoadingState, Notice } from "../_ui";
import { ReleaseReview } from "../_release-review";
import { ConfigurationSummaryView } from "../_configuration-summary";
import { StudioCurriculum } from "./_curriculum";
import { StudioStudents } from "./_students";
import { StudioLaunch } from "./_launch";

const emptyBody = (state: StudioState): StudioBody => ({
  organization: { display_name: state.organization.display_name, category: state.organization.category || "training_provider" },
  programme: { existing_key: "", title: "", key: "", sessions: [{ title: "", key: "", activity: "concept" }] },
  cohort: { label: "", key: "", starts_on: "", ends_on: "" },
  facts: { age_policy: "", content_rights_attested_by: "" },
});

/** Author-only saved drafts → preview → submitted release → explicit human decisions → roster. */
export default function InstitutionStudioPage() {
  const { t } = useTranslation();
  const { me, can, loading } = useInstitution();
  const [state, setState] = useState<StudioState | null>(null);
  const [body, setBody] = useState<StudioBody | null>(null);
  const [draft, setDraft] = useState<StudioDraft | null>(null);
  const [dirty, setDirty] = useState(false);
  const [preview, setPreview] = useState<StudioPreview | null>(null);
  const [release, setRelease] = useState<Release | null>(null);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [conflict, setConflict] = useState(false);
  const [metadataStale, setMetadataStale] = useState(false);

  const selectDraft = useCallback(async (next: StudioDraft) => {
    setDraft(next); setBody(next.body); setDirty(false); setPreview(null); setRelease(null); setConflict(false);
    window.history.replaceState(null, "", `/institution/studio?draft=${encodeURIComponent(next.id)}`);
    if (next.release_id) setRelease(await institutionApi.release(next.release_id));
  }, []);
  const load = useCallback(async () => {
    setError("");
    try {
      const next = await institutionStudioApi.state(); setState(next);
      const id = new URLSearchParams(window.location.search).get("draft");
      if (id) await selectDraft(await institutionStudioApi.draft(id));
      else setBody(emptyBody(next));
    } catch (err) { setError(errorText(t, err)); }
  }, [selectDraft, t]);
  useEffect(() => { if (me && can("config.write")) void load(); }, [me, can, load]);

  const explain = (err: unknown) => {
    if (err instanceof InstitutionApiError && err.status === 409) {
      setPreview(null); setConflict(true);
      return t("The draft or institution changed since your preview. Preview again, or reload the saved draft if another edit changed its revision.");
    }
    if (err instanceof InstitutionApiError && Array.isArray(err.details)) {
      const messages = err.details.flatMap((detail: unknown) => detail && typeof detail === "object" && "message" in detail && typeof detail.message === "string" ? [detail.message] : []).slice(0, 20);
      if (messages.length) return [t("Review these setup requirements."), ...messages].join(" ");
    }
    return errorText(t, err);
  };
  const remember = (saved: StudioDraft) => {
    setDraft(saved); setBody(saved.body); setDirty(false);
    setState((current) => current ? { ...current, drafts: [saved, ...current.drafts.filter((item) => item.id !== saved.id)] } : current);
    window.history.replaceState(null, "", `/institution/studio?draft=${encodeURIComponent(saved.id)}`);
    return saved;
  };
  const save = async () => {
    if (!body) throw new Error("Studio not loaded");
    if (draft && !dirty) return draft;
    return remember(draft ? await institutionStudioApi.save(draft.id, draft.revision, body) : await institutionStudioApi.create(body));
  };
  const saveDraft = async () => {
    setBusy("save"); setError(""); setNotice("");
    try { await save(); setNotice(t("Draft saved. You can return to it from this studio.")); }
    catch (err) { setError(explain(err)); }
    finally { setBusy(""); }
  };
  const previewChanges = async () => {
    setBusy("preview"); setError(""); setNotice(""); setPreview(null);
    try {
      const saved = await save();
      const plan = await institutionStudioApi.preview(saved.id);
      if (plan.revision !== saved.revision) remember(await institutionStudioApi.draft(saved.id));
      setPreview(plan); setConflict(false);
    } catch (err) { setError(explain(err)); }
    finally { setBusy(""); }
  };
  const submit = async () => {
    if (!draft || !preview) return;
    setBusy("submit"); setError("");
    try {
      const result = await institutionStudioApi.submit(draft.id, preview.revision, preview.plan_hash);
      remember({ ...draft, status: "submitted", release_id: result.release_id }); setPreview(null);
      setRelease(await institutionApi.release(result.release_id));
    } catch (err) { setError(explain(err)); }
    finally { setBusy(""); }
  };
  const reloadDraft = async (id: string) => {
    setBusy("load"); setError(""); setNotice("");
    try { await selectDraft(await institutionStudioApi.draft(id)); }
    catch (err) { setError(errorText(t, err)); }
    finally { setBusy(""); }
  };
  const refreshRelease = async () => {
    if (!release) return;
    setBusy("release");
    try {
      const next = await institutionApi.release(release.id);
      setRelease(next);
      if (next.status === "complete") {
        setMetadataStale(true);
        // Refresh server metadata without replacing the active draft or student component.
        const current = await institutionStudioApi.state();
        setState(current);
        setMetadataStale(false);
      }
    } finally { setBusy(""); }
  };
  const startNewDraft = () => {
    if (!state || busy || dirty || metadataStale) return;
    setBody(emptyBody(state)); setDraft(null); setPreview(null); setRelease(null); setDirty(false); setError(""); setNotice(""); setConflict(false);
    window.history.replaceState(null, "", "/institution/studio");
  };
  const submitted = !!draft?.release_id;
  const complete = !!body && !!body.organization.display_name.trim() && (!!body.programme.existing_key || (!!body.programme.title.trim() && body.programme.sessions.length > 0 && body.programme.sessions.every((session) => session.title.trim()))) && !!body.cohort.label.trim() && !!body.cohort.starts_on && !!body.cohort.ends_on && body.cohort.ends_on >= body.cohort.starts_on && body.facts.age_policy === "adult_only" && !!body.facts.content_rights_attested_by.trim();
  const cohortKey = release?.plan.changes.find((change) => change.kind === "run" && change.action === "create")?.key || body?.cohort.key;

  if (loading || !me) return <LoadingState />;
  if (!can("config.write")) return <Notice kind="error">{t("Institution setup is managed by your programme team.")}</Notice>;

  return <div className="max-w-6xl space-y-6">
    <div className="max-w-prose"><h2 className="text-xl font-semibold tracking-tight">{t("Build your institution's next cohort")}</h2>
      <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{t("Name your institution, prepare a programme and set cohort dates. Review every change before you approve and apply it, then add your students.")}</p></div>
    <Notice kind="error">{error}</Notice><Notice kind="ok">{notice}</Notice>
    {!state && !error && <LoadingState />}
    {!state && error && <Button tone="secondary" onClick={() => void load()}>{t("Retry")}</Button>}
    {state && !body && !error && <LoadingState />}
    {state && !body && error && <Button tone="secondary" onClick={startNewDraft}>{t("New draft")}</Button>}
    {state && body && <div className="grid items-start gap-6 xl:grid-cols-[minmax(0,1fr)_260px]">
      <div className="min-w-0 space-y-6">
        <form onSubmit={(event) => { event.preventDefault(); void previewChanges(); }} className="space-y-6">
          <StudioCurriculum body={body} programmes={state.programmes} disabled={!!busy || submitted} onChange={(next) => { setBody(next); setDirty(true); setPreview(null); setNotice(""); }} />
          {!submitted && <div className="rounded-xl border border-border bg-card p-5"><div className="flex flex-wrap gap-3"><Button tone="secondary" onClick={() => void saveDraft()} disabled={!!busy} loading={busy === "save"}>{t("Save draft")}</Button>
            <Button type="submit" disabled={!!busy || !complete} loading={busy === "preview"}>{t("Preview changes")}</Button></div>
            <p className="mt-3 text-sm text-muted-foreground">{complete ? t("Preview checks your proposal without publishing it.") : t("You can save an incomplete draft. Complete every field and choose an age policy before previewing.")}</p>
            {body.cohort.starts_on && body.cohort.ends_on && body.cohort.ends_on < body.cohort.starts_on && <Notice kind="error">{t("The end date must be on or after the start date.")}</Notice>}
          </div>}
        </form>
        {conflict && draft && <Button tone="secondary" disabled={!!busy} onClick={() => void reloadDraft(draft.id)}>{t("Reload saved draft")}</Button>}
        {preview && <Card title={t("Review proposed changes")} description={t("Submitting creates a proposal for human approval. It does not publish these changes.")}>
          <ConfigurationSummaryView summary={preview.configuration_summary ?? {
            organization_name: body.organization.display_name,
            programme_title: body.programme.existing_key ? state.programmes.find((item) => item.key === body.programme.existing_key)?.title ?? body.programme.existing_key : body.programme.title,
            programme_key: body.programme.existing_key || body.programme.key,
            cohort_label: body.cohort.label, starts_on: body.cohort.starts_on, ends_on: body.cohort.ends_on,
            sessions: body.programme.existing_key ? [] : body.programme.sessions,
          }} />
          <ul className="mb-4 divide-y divide-border rounded-lg border border-border text-sm">{preview.changes.map((change, index) => <li key={index} className="flex flex-wrap gap-2 p-3"><span>{t(change.action)}</span><span className="text-muted-foreground">{t(change.kind.replaceAll("_", " "))}</span><span className="break-all">{change.key}</span></li>)}</ul>
          <p className="mb-4 text-sm text-muted-foreground">{t("Cohorts affected")}: {preview.impact.runs_affected ?? 0} · {t("Enrolled learners affected")}: {preview.impact.enrollments_affected ?? 0}</p>
          <Button onClick={() => void submit()} loading={busy === "submit"} disabled={!!busy || dirty}>{t("Submit for approval")}</Button>
        </Card>}
        {submitted && !release && <Card title={t("Review configuration change")}><Button tone="secondary" onClick={() => void reloadDraft(draft.id)} disabled={!!busy}>{t("Refresh release status")}</Button></Card>}
        {release && <><ReleaseReview key={release.id} release={release} onChanged={refreshRelease} />
          <div><ActionLink href={`/institution/releases/${encodeURIComponent(release.id)}`}>{t("Open release review")}</ActionLink></div></>}
        {release?.status === "complete" && cohortKey && <StudioLaunch key={cohortKey} cohortKey={cohortKey}><StudioStudents cohortKey={cohortKey} columns={state.roster_columns} /></StudioLaunch>}
      </div>
      <aside className="space-y-6 xl:sticky xl:top-6">
        <Card title={t("Your saved drafts")}><Button tone="secondary" disabled={!!busy || dirty || metadataStale} onClick={startNewDraft}>{t("New draft")}</Button>
          {dirty && <p className="mt-3 text-sm text-muted-foreground">{t("You have unsaved changes. Save before switching drafts.")}</p>}
          {state.drafts.length === 0 ? <p className="mt-4 text-sm text-muted-foreground">{t("Saved drafts appear here. Student details are never saved in a curriculum draft.")}</p> : <ul className="mt-4 divide-y divide-border">{state.drafts.map((item) => <li key={item.id} className="py-3">
            <button type="button" className="w-full rounded-lg text-left text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-50" disabled={!!busy || dirty || metadataStale} aria-current={draft?.id === item.id ? "true" : undefined} onClick={() => void reloadDraft(item.id)}>
              <span className="block break-words font-medium">{item.body.cohort.label || item.body.programme.title || t("Untitled draft")}</span><span className="mt-1 block text-xs text-muted-foreground">{t(item.status)} · {new Date(item.updated_at).toLocaleDateString()}</span>
            </button></li>)}</ul>}
        </Card>
        <Card title={t("Your next steps")}><ol className="space-y-3 text-sm text-muted-foreground"><li>{t("1. Save and preview your setup")}</li><li>{t("2. Submit for human approval")}</li><li>{t("3. Apply the approved changes")}</li><li>{t("4. Preview and invite students")}</li></ol></Card>
      </aside>
    </div>}
  </div>;
}
