"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { type EvidenceRecord, type RunNode, institutionApi } from "@/lib/institution-api";
import { Card, Notice } from "../../_ui";
import { errorText, useInstitution } from "../../_shell";

/** Cohort home for a learner (F5): released sessions, schedule, own progress. */
export default function CohortHomePage() {
  const { t } = useTranslation();
  const { run } = useParams<{ run: string }>();
  const { me } = useInstitution();
  const [nodes, setNodes] = useState<RunNode[] | null>(null);
  const [progress, setProgress] = useState<EvidenceRecord[]>([]);
  const [error, setError] = useState("");
  const entry = me?.contexts.find((c) => c.zone === "institutional" && c.run_key === run);

  useEffect(() => {
    if (!me) return;
    institutionApi.runNodes(run).then(setNodes, (err) => setError(errorText(t, err)));
    institutionApi.myEvidence(run).then(setProgress, () => setProgress([]));
  }, [me, run, t]);

  const title = entry && entry.zone === "institutional" ? `${entry.org_display_name} · ${entry.run_label}` : run;
  if (entry && entry.zone === "institutional" && entry.status === "pending") {
    return <Card title={title}><p className="text-sm">{t("Accept your invitation to start.")}</p></Card>;
  }
  return (
    <div className="space-y-6">
      <Card title={title}>
        <p className="mb-4 text-sm">
          <Link className="underline" href="/institution/privacy">{t("What your institution can see")}</Link>
        </p>
        <Notice kind="error">{error}</Notice>
        {nodes && nodes.length === 0 && <p className="text-sm">{t("Your first session is not open yet.")}</p>}
        <ul className="space-y-2">
          {(nodes ?? []).filter((n) => n.node_label !== "phase").map((node) => (
            <li key={node.key} className="rounded-md border border-[var(--border)] p-3 text-sm">
              <Link className="font-medium underline" href={`/institution/learn/${encodeURIComponent(run)}/sessions/${encodeURIComponent(node.key)}`}>
                {node.title}
              </Link>
              {node.session_at && <span className="ml-2 text-[var(--muted-foreground)]">{new Date(node.session_at).toLocaleString()}</span>}
              {node.external_link && (
                <a className="ml-2 underline" href={node.external_link} rel="noopener noreferrer" target="_blank">{t("Live session link")}</a>
              )}
            </li>
          ))}
        </ul>
      </Card>
      <Card title={t("My progress")}>
        {progress.length === 0 ? <p className="text-sm">{t("No feedback yet. Submit work in a session to get feedback.")}</p> : (
          <ul className="space-y-1 text-sm">
            {progress.map((r) => (
              <li key={r.evidence_id}>
                {r.node_key} · {r.slot_key}: <strong>{t(r.result.band ?? "")}</strong>{" "}
                <span className="text-[var(--muted-foreground)]">
                  {r.advisory ? t("AI feedback — advisory") : t("Confirmed by your instructor")}
                </span>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}
