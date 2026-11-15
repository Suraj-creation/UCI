"use client";

import { useTranslation } from "react-i18next";
import type { ConfigurationSummary } from "@/lib/institution-api";

/** Readable, immutable proposal values. The backend resolves existing programme versions. */
export function ConfigurationSummaryView({ summary }: { summary: ConfigurationSummary }) {
  const { t } = useTranslation();
  return <section aria-label={t("Proposed configuration")} className="mb-6 rounded-lg border border-border bg-secondary/30 p-4">
    <h3 className="mb-3 text-sm font-semibold">{t("Proposed configuration")}</h3>
    <dl className="grid gap-4 text-sm sm:grid-cols-2">
      <div><dt className="text-muted-foreground">{t("Institution name")}</dt><dd className="mt-1 break-words font-medium">{summary.organization_name}</dd></div>
      <div><dt className="text-muted-foreground">{t("Programme")}</dt><dd className="mt-1 break-words font-medium">{summary.programme_title}</dd></div>
      <div><dt className="text-muted-foreground">{t("Cohort")}</dt><dd className="mt-1 break-words font-medium">{summary.cohort_label}</dd></div>
      <div><dt className="text-muted-foreground">{t("Cohort dates")}</dt><dd className="mt-1 space-y-1"><p>{t("Start date")}: <time dateTime={summary.starts_on}>{summary.starts_on}</time></p><p>{t("End date")}: <time dateTime={summary.ends_on}>{summary.ends_on}</time></p></dd></div>
      {summary.sessions.length > 0 && <div className="sm:col-span-2"><dt className="text-muted-foreground">{t("Sessions")}</dt><dd className="mt-1"><ol className="list-inside list-decimal space-y-2">{summary.sessions.map((session, index) => <li key={session.key || index} className="break-words">{session.title}{session.activity && <span className="text-muted-foreground"> · {t(session.activity)}</span>}</li>)}</ol></dd></div>}
    </dl>
  </section>;
}
