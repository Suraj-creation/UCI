"use client";

import { useEffect, useId, useRef, useState, type FormEvent } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useTranslation } from "react-i18next";
import type { ReviewScope } from "@/features/study-review/model";
import { isReviewScopeCurrent, useStudyReviewScope } from "@/features/study-review/useStudyReview";
import { classroomWorksheet, type ClassroomView, type Worksheet } from "@/lib/classroom-api";
import { scopedUrl } from "@/lib/workspace-scope";
import { Button, Field, InlineAlert } from "@/shared/ui";

const inputClass = "w-full rounded-lg border border-input bg-background p-2 text-sm";
const prefix = "classroomWorksheet.";

export function WorksheetContent({ worksheet }: { worksheet: Worksheet }) {
  return (
    <div className="space-y-2 rounded-lg border border-border p-3 [overflow-wrap:anywhere]">
      <h3 className="text-sm font-semibold">{worksheet.title}</h3>
      <p className="whitespace-pre-wrap text-sm">{worksheet.body}</p>
    </div>
  );
}

export default function CourseClassroomPanel({ courseId }: { courseId: string }) {
  const search = useSearchParams();
  const scope = useStudyReviewScope(search.get("dt_workspace") ?? search.get("workspace") ?? "");
  if (!scope || !isReviewScopeCurrent(scope)) return null;
  return <ScopedClassroom key={JSON.stringify([courseId, scope.principal, scope.workspace])} courseId={courseId} scope={scope} />;
}

function ScopedClassroom({ courseId, scope }: { courseId: string; scope: ReviewScope }) {
  const { t } = useTranslation();
  const section = useId();
  const [view, setView] = useState<ClassroomView | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [edit, setEdit] = useState<{ title: string; body: string; revision: number } | null>(null);
  const pending = useRef<AbortController | null>(null);
  const reading = useRef<AbortController | null>(null);

  useEffect(() => {
    function refresh() {
      if (document.hidden || pending.current || !isReviewScopeCurrent(scope)) return;
      reading.current?.abort();
      const controller = new AbortController();
      reading.current = controller;
      const current = () => !controller.signal.aborted && reading.current === controller &&
        !pending.current && isReviewScopeCurrent(scope);
      void classroomWorksheet(courseId, scope.workspace, controller.signal).then(next => {
        if (!current()) return;
        setView(next);
        if (!next) setEdit(null);
      }).catch(() => {
        if (current()) {
          setView(null);
          setEdit(null);
        }
      });
    }
    refresh();
    const poll = window.setInterval(refresh, 5000);
    window.addEventListener("focus", refresh);
    document.addEventListener("visibilitychange", refresh);
    return () => {
      window.removeEventListener("focus", refresh);
      document.removeEventListener("visibilitychange", refresh);
      window.clearInterval(poll);
      reading.current?.abort();
      reading.current = null;
      pending.current?.abort();
      pending.current = null;
    };
  }, [courseId, scope]);

  async function submit(command: NonNullable<Parameters<typeof classroomWorksheet>[3]>) {
    if (pending.current || !isReviewScopeCurrent(scope)) return;
    reading.current?.abort();
    reading.current = null;
    const controller = new AbortController();
    pending.current = controller;
    const current = () => !controller.signal.aborted && pending.current === controller &&
      isReviewScopeCurrent(scope);
    setBusy(true);
    setError(null);
    try {
      const next = await classroomWorksheet(courseId, scope.workspace, controller.signal, command);
      if (!current()) return;
      setView(next);
      if (command.action === "save" || !next) setEdit(null);
    } catch (problem) {
      if (current()) {
        setError(problem instanceof Error && problem.message === "changed" ? "changed" : "unavailable");
        const fresh = await classroomWorksheet(courseId, scope.workspace, controller.signal).catch(() => null);
        if (current()) {
          setView(fresh);
          if (!fresh) setEdit(null);
        }
      }
    } finally {
      if (current()) {
        pending.current = null;
        setBusy(false);
      }
    }
  }

  if (!view || !isReviewScopeCurrent(scope)) return null;
  const { draft, reviewed, shared } = view;
  const save = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (edit) void submit({ action: "save", ...edit });
  };

  return (
    <section aria-labelledby={section} className="mt-4 min-w-0 space-y-3 rounded-2xl border border-border bg-card p-4">
      <div>
        <h2 id={section} className="text-sm font-semibold">{t(prefix + "title")}</h2>
        <p className="text-sm text-muted-foreground">{view.class_name}</p>
      </div>
      {error && <InlineAlert tone="warning">{t(prefix + error)}</InlineAlert>}
      {view.review_expired && <InlineAlert>{t(prefix + "reviewExpired")}</InlineAlert>}
      {view.role === "student" ? (
        shared ? <WorksheetContent worksheet={shared} /> : <p className="text-sm">{t(prefix + "none")}</p>
      ) : (
        <>
          {edit ? (
            <form className="space-y-3" onSubmit={save}>
              <Field label={t(prefix + "worksheetTitle")}>
                <input id={section + "-title"} required maxLength={160} className={inputClass} value={edit.title}
                  onChange={event => setEdit({ ...edit, title: event.target.value })} />
              </Field>
              <Field label={t(prefix + "worksheetBody")}>
                <textarea id={section + "-body"} required maxLength={2400} rows={5} className={inputClass} value={edit.body}
                  onChange={event => setEdit({ ...edit, body: event.target.value })} />
              </Field>
              <div className="flex flex-wrap gap-2">
                <Button type="submit" disabled={busy || !edit.title.trim() || !edit.body.trim()} loading={busy}>
                  {t(prefix + "save")}
                </Button>
                <Button variant="secondary" onClick={() => setEdit(null)} disabled={busy}>
                  {t(prefix + "cancel")}
                </Button>
              </div>
            </form>
          ) : (
            <>
              {draft && <WorksheetContent worksheet={draft} />}
              <div className="flex flex-wrap gap-2">
                <Button variant="secondary" disabled={busy} onClick={() => setEdit({
                  title: draft?.title ?? "",
                  body: draft?.body ?? "",
                  revision: draft?.revision ?? 0,
                })}>
                  {t(prefix + (draft ? "edit" : "draft"))}
                </Button>
                {draft && !reviewed && (
                  <Button loading={busy} onClick={() => void submit({ action: "review", revision: draft.revision, digest: draft.digest })}>
                    {t(prefix + "review", { revision: draft.revision })}
                  </Button>
                )}
              </div>
            </>
          )}
          {reviewed && !edit && (
            <div className="space-y-2">
              <p className="text-sm font-medium">
                {t(prefix + "audience", { name: reviewed.class_name, revision: reviewed.roster_revision })}
              </p>
              <ul className="list-inside list-disc text-sm [overflow-wrap:anywhere]">
                {reviewed.recipients.map(name => <li key={name}>{name}</li>)}
              </ul>
              {reviewed.parent_id && reviewed.intent_id ? (
                <Link className="inline-flex min-h-11 items-center text-sm underline underline-offset-4"
                  href={scopedUrl("/responsibilities?" + new URLSearchParams({
                    responsibility: reviewed.parent_id, intent: reviewed.intent_id, view: "tools", tool: "actions",
                  }).toString(), scope.workspace)}>
                  {t(prefix + "openApproval")}
                </Link>
              ) : (
                <Button loading={busy} onClick={() => void submit({ action: "stage", review_id: reviewed.id })}>
                  {t(prefix + "prepareApproval")}
                </Button>
              )}
            </div>
          )}
        </>
      )}
    </section>
  );
}
