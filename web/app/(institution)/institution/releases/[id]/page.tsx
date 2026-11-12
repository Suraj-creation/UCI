"use client";

import { useCallback, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { InstitutionApiError, type Release, institutionApi } from "@/lib/institution-api";
import { Button, Card, Field, Notice } from "../../_ui";

const ACTION_LABEL: Record<string, string> = {
  create: "Add",
  update: "Change",
  publish: "Publish",
  upgrade: "Move to new version",
};

/** Owner/admin review of a submitted configuration release (B4). AI and
 * operators cannot approve; the server enforces that (I8). */
export default function ReleaseReviewPage() {
  const { id } = useParams<{ id: string }>();
  const [release, setRelease] = useState<Release | null>(null);
  const [comment, setComment] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => {
    institutionApi.release(id).then(setRelease, (err) => {
      if (err instanceof InstitutionApiError && err.status === 401) {
        window.location.href = `/institution/login?next=${encodeURIComponent(`/institution/releases/${id}`)}`;
        return;
      }
      setError(err instanceof InstitutionApiError ? err.message : "Could not load this release.");
    });
  }, [id]);

  useEffect(load, [load]);

  const decide = async (approve: boolean) => {
    setBusy(true);
    setError("");
    try {
      await (approve ? institutionApi.approve(id, comment) : institutionApi.reject(id, comment));
      load();
    } catch (err) {
      setError(err instanceof InstitutionApiError ? err.message : "The decision was not recorded.");
    } finally {
      setBusy(false);
    }
  };

  if (!release) {
    return (
      <Card title="Configuration release">
        <Notice kind="error">{error}</Notice>
      </Card>
    );
  }
  const { changes, impact } = release.plan;
  return (
    <Card title="Review configuration change">
      <dl className="mb-4 grid grid-cols-2 gap-y-1 text-sm">
        <dt className="text-[var(--muted-foreground)]">Status</dt>
        <dd>{release.status.replace("_", " ")}</dd>
        <dt className="text-[var(--muted-foreground)]">Template</dt>
        <dd>{release.template}</dd>
        <dt className="text-[var(--muted-foreground)]">Submitted</dt>
        <dd>{new Date(release.created_at).toLocaleString()}</dd>
      </dl>
      <h2 className="mb-2 text-sm font-semibold">What changes ({changes.length})</h2>
      <ul className="mb-4 max-h-80 overflow-auto rounded-md border border-[var(--border)] text-sm">
        {changes.map((change, index) => (
          <li key={index} className="flex gap-3 border-b border-[var(--border)] px-3 py-1.5 last:border-0">
            <span className="w-36 shrink-0 font-medium">{ACTION_LABEL[change.action] ?? change.action}</span>
            <span className="w-36 shrink-0 text-[var(--muted-foreground)]">{change.kind.replace(/_/g, " ")}</span>
            <span className="break-all">{change.key}</span>
          </li>
        ))}
      </ul>
      <h2 className="mb-2 text-sm font-semibold">Impact</h2>
      <ul className="mb-4 text-sm">
        <li>Cohorts affected: {impact.runs_affected}</li>
        <li>Enrolled learners affected: {impact.enrollments_affected}</li>
        <li>Learning records on removed sessions: {impact.evidence_rows_on_removed_nodes}</li>
      </ul>
      {release.status === "pending_approval" ? (
        <>
          <Field label="Comment (optional)" value={comment} onChange={setComment} />
          <div className="flex gap-3">
            <Button onClick={() => decide(true)} disabled={busy}>Approve</Button>
            <Button tone="secondary" onClick={() => decide(false)} disabled={busy}>Reject</Button>
          </div>
        </>
      ) : (
        release.approval_comment && <p className="text-sm">Comment: {release.approval_comment}</p>
      )}
      <Notice kind="error">{error}</Notice>
    </Card>
  );
}
