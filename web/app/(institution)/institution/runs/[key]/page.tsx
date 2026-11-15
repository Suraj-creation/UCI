"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { type EvidenceRecord, type PersonRow, type RunSummary, institutionApi } from "@/lib/institution-api";
import { ActionLink, Button, Card, Notice } from "../../_ui";
import { Table, errorText, useInstitution } from "../../_shell";
import { StudioLaunch } from "../../studio/_launch";

type Tab = "people" | "evidence" | "shared";

/** One cohort for staff and its instructors (F5, F9). Every tab is its own authorized read. */
export default function RunPage() {
  const { t } = useTranslation();
  const { key } = useParams<{ key: string }>();
  const { me, can } = useInstitution();
  const [tab, setTab] = useState<Tab>("people");
  const [summary, setSummary] = useState<RunSummary | null>(null);
  const [people, setPeople] = useState<PersonRow[]>([]);
  const [evidence, setEvidence] = useState<Awaited<ReturnType<typeof institutionApi.runEvidence>> | null>(null);
  const [shared, setShared] = useState<Awaited<ReturnType<typeof institutionApi.sharedConversations>>>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!me) return;
    institutionApi.runSummary(key).then(setSummary, (err) => setError(errorText(t, err)));
  }, [me, key, t]);

  useEffect(() => {
    if (!me) return;
    if (tab === "people") institutionApi.runPeople(key).then(setPeople, (err) => setError(errorText(t, err)));
    if (tab === "evidence") institutionApi.runEvidence(key).then(setEvidence, (err) => setError(errorText(t, err)));
    if (tab === "shared") institutionApi.sharedConversations(key).then(setShared, (err) => setError(errorText(t, err)));
  }, [me, key, tab, t]);

  const judge = async (record: EvidenceRecord, confirms: boolean) => {
    try {
      await institutionApi.judge(record.evidence_id, record.result.band ?? "meets", confirms);
      setEvidence(await institutionApi.runEvidence(key));
    } catch (err) {
      setError(errorText(t, err));
    }
  };

  const tabs: [Tab, string, boolean][] = [
    ["people", t("People"), true],
    ["evidence", t("Evidence"), true],
    ["shared", t("Shared conversations"), can("conversation.read.shared")],
  ];
  return (
    <div className="space-y-6">
    {can("config.read") && <StudioLaunch key={key} cohortKey={key}>{can("people.import") && <ActionLink href={`/institution/runs/${encodeURIComponent(key)}/import`}>{t("Import a roster")}</ActionLink>}</StudioLaunch>}
    <Card title={summary?.label ?? key}>
      {summary && (
        <p className="mb-4 text-sm text-[var(--muted-foreground)]">
          {t("Learners")}: {summary.learners_active} · {t("Invited")}: {summary.learners_invited} · {t("Instructors")}: {summary.instructors}
          {can("people.import") && !can("config.read") && summary.status === "active" && (
            <> · <Link className="underline" href={`/institution/runs/${encodeURIComponent(key)}/import`}>{t("Import a roster")}</Link></>
          )}
        </p>
      )}
      <div role="tablist" className="mb-4 flex gap-2">
        {tabs.filter(([, , show]) => show).map(([id, label]) => (
          <button key={id} role="tab" type="button" aria-selected={tab === id}
            className={`rounded-md px-3 py-1 text-sm ${tab === id ? "bg-[var(--accent)] font-medium" : ""}`}
            onClick={() => { setError(""); setTab(id); }}>{label}</button>
        ))}
      </div>
      <Notice kind="error">{error}</Notice>
      {tab === "people" && (
        <Table caption={t("People")} head={[t("Name"), t("Role"), t("Status")]}
          rows={people.map((p) => [p.display_name || p.email || "—", t(p.role_key), t(p.status)])} />
      )}
      {tab === "evidence" && evidence?.level === "aggregate" && (
        <>
          <p className="mb-2 text-sm">{t("Your institution shares totals only with your role.")}</p>
          <Table caption={t("Evidence")} head={[t("Session"), t("Band"), t("Records")]}
            rows={(evidence.aggregates ?? []).map((a) => [a.key, t(a.band), a.count])} />
        </>
      )}
      {tab === "evidence" && evidence?.level === "learner" && (
        <Table caption={t("Evidence")} head={[t("Session"), t("Activity"), t("Band"), t("Source"), ""]}
          rows={(evidence.records ?? []).map((r) => [
            r.node_key, r.slot_key, t(r.result.band ?? ""),
            r.advisory ? t("AI feedback — advisory") : t("Instructor judgement"),
            r.advisory && can("evidence.judge") ? (
              <span key="j" className="flex gap-2">
                <Button tone="secondary" onClick={() => void judge(r, true)}>{t("Confirm")}</Button>
              </span>
            ) : null,
          ])} />
      )}
      {tab === "shared" && (
        <ul className="space-y-1 text-sm">
          {shared.length === 0 && <li>{t("No conversations have been shared.")}</li>}
          {shared.map((s) => (
            <li key={s.share_id}>
              <Link className="underline" href={`/institution/shared/${s.share_id}`}>{s.title}</Link> — {s.learner}
            </li>
          ))}
        </ul>
      )}
    </Card>
    </div>
  );
}
