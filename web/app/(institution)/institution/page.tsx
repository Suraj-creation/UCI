"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useTranslation } from "react-i18next";

import { type Dashboard, institutionApi } from "@/lib/institution-api";
import { spaceEntries } from "@/components/space-switcher/space-entries";
import { ActionLink, Card, EmptyState, LoadingState, Notice } from "./_ui";
import { Table, errorText, useInstitution } from "./_shell";

/** The overview (F7): counts only, shaped by the server for the caller's roles. */
export default function InstitutionOverviewPage() {
  const { t } = useTranslation();
  const router = useRouter();
  const { me, can } = useInstitution();
  const [data, setData] = useState<Dashboard | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!me) return;
    if (!can("dashboard.read")) {
      // Learners have no dashboard: send them to their cohort, if exactly one.
      const cohorts = spaceEntries(me.contexts.filter((c) => c.zone === "institutional") as never)
        .filter((e) => e.href && e.href !== "/institution");
      if (cohorts.length === 1) router.replace(cohorts[0].href!);
      return;
    }
    institutionApi.dashboard().then(setData, (err) => setError(errorText(t, err)));
  }, [me, can, router, t]);

  if (me && !can("dashboard.read")) {
    const cohorts = spaceEntries(me.contexts.filter((c) => c.zone === "institutional") as never);
    return (
      <Card title={t("Your cohorts")}>
        {cohorts.length === 0 ? (
          <p className="text-sm">{t("You are not part of an institution here.")}</p>
        ) : (
          <ul className="space-y-2 text-sm">
            {cohorts.map((c) => (
              <li key={c.id}>
                {c.href ? <Link className="underline" href={c.href}>{c.label}</Link> : (
                  <span>{c.label} — {t(c.reason ?? "")}</span>
                )}
              </li>
            ))}
          </ul>
        )}
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      <p className="max-w-prose text-sm leading-relaxed text-muted-foreground">{t("Your programmes, people and next steps, in one place.")}</p>
      {!data && !error && <LoadingState />}
      {data && can("config.read") && data.programmes?.length === 0 && (
        <section className="rounded-xl border border-border bg-secondary/60 p-6 sm:p-8">
          <h2 className="text-xl font-semibold tracking-tight">{t("A clear path to your first cohort")}</h2>
          <p className="mt-3 max-w-prose text-sm leading-relaxed text-muted-foreground">{can("config.write") ? t("Your workspace is ready. Open the institution studio to prepare your first programme and cohort, then review and apply it before inviting students.") : t("Your workspace is ready. Next, work with your platform operator to prepare a programme, review its launch requirements and invite your learners.")}</p>
          <div className="mt-4"><ActionLink href={can("config.write") ? "/institution/studio" : "/institution/get-started"}>{can("config.write") ? t("Open institution studio") : t("Get started")}</ActionLink></div>
        </section>
      )}
      <Notice kind="error">{error}</Notice>
      {data?.readiness_missing && data.readiness_missing.length > 0 && (
        <Card title={t("Before going live")}>
          <p className="mb-2 text-sm">{t("These readiness facts are not stated yet:")}</p>
          <ul className="list-disc pl-5 text-sm">
            {data.readiness_missing.map((fact) => <li key={fact}>{t(fact.replaceAll("_", " "))}</li>)}
          </ul>
          <Link className="mt-2 inline-block text-sm underline" href="/institution/readiness">{t("Open readiness")}</Link>
        </Card>
      )}
      {data && (
        <Card title={t("Cohorts")} description={t("Each cohort is a group of learners following a programme together.")}>
          {data.runs.length === 0 ? <EmptyState title={t("No cohorts yet.")} action={can("config.read") ? <ActionLink href="/institution/get-started">{t("See the setup steps")}</ActionLink> : undefined}>
            {can("config.write") ? t("Your cohorts appear after you approve and apply a programme configuration in the institution studio.") : t("Your cohorts will appear after the programme configuration has been approved and published by your platform operator.")}
          </EmptyState> : (
            <Table
              caption={t("Cohorts")}
              head={[t("Cohort"), t("Status"), t("Learners"), t("Invited"), t("Undeliverable"),
                t("Submissions this week"), t("Feedback pending")]}
              rows={data.runs.map((run) => [
                <Link key="k" className="underline" href={`/institution/runs/${encodeURIComponent(run.key)}`}>{run.label}</Link>,
                t(run.status), run.learners_active, run.learners_invited, run.undeliverable,
                run.submissions_week, run.feedback_pending,
              ])}
            />
          )}
        </Card>
      )}
      {data?.programmes && (
        <Card title={t("Programmes")} description={t("The curriculum, sessions and materials your cohorts follow.")}>
          {data.programmes.length === 0 && <EmptyState title={t("No programme published yet")}>{can("config.write") ? t("Create your first programme in the institution studio. Your proposal is reviewed before it is published.") : t("A programme starts with a proposed configuration from your platform operator. You can review it in Programme changes.")}</EmptyState>}
          <ul className="space-y-1 text-sm">
            {data.programmes.map((p) => (
              <li key={p.key}>
                <Link className="underline" href={`/institution/programmes/${encodeURIComponent(p.key)}`}>{p.title}</Link>
                {" · "}{p.published_version ? `${t("Version")} ${p.published_version}` : t("Not published")}
              </li>
            ))}
          </ul>
        </Card>
      )}
      {data?.releases_pending && data.releases_pending.length > 0 && (
        <Card title={t("Releases waiting for approval")}>
          <ul className="space-y-1 text-sm">
            {data.releases_pending.map((r) => (
              <li key={r.id}><Link className="underline" href={`/institution/releases/${r.id}`}>{r.template_id}</Link></li>
            ))}
          </ul>
        </Card>
      )}
      {data?.provisioning_failed && data.provisioning_failed.length > 0 && (
        <Card title={t("Provisioning needs attention")}>
          <p className="mb-2 text-sm">{can("config.apply") ? t("Open the release to retry provisioning after fixing the cause.") : t("An operator must resume these items after fixing the cause.")}</p>
          <ul className="space-y-1 text-sm">
            {data.provisioning_failed.map((item) => (
              <li key={`${item.release_id}:${item.item_key}`}><Link className="underline" href={`/institution/releases/${encodeURIComponent(item.release_id)}`}>{item.item_key}</Link> — {item.last_error ?? t("failed")}</li>
            ))}
          </ul>
        </Card>
      )}
      {data?.usage && data.runs.length > 0 && (
        <Card title={t("Usage this month")}>
          <p className="text-sm">
            {t("Estimated cost")}: {data.usage.estimated_cost}
            {data.usage.cap != null ? ` / ${data.usage.cap}` : ` (${t("no cap set")})`}
          </p>
        </Card>
      )}
      {data?.break_glass_requested ? (
        <Card title={t("Access requests")}>
          <Link className="text-sm underline" href="/institution/access-requests">
            {t("Requests waiting for a decision")}: {data.break_glass_requested}
          </Link>
        </Card>
      ) : null}
    </div>
  );
}
