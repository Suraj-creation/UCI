"use client";

import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { institutionApi } from "@/lib/institution-api";
import { Card, Notice } from "../_ui";
import { errorText, useInstitution } from "../_shell";

export default function UsagePage() {
  const { t } = useTranslation();
  const { me } = useInstitution();
  const month = new Date().toISOString().slice(0, 7);
  const [report, setReport] = useState<Awaited<ReturnType<typeof institutionApi.usage>> | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { if (me) institutionApi.usage(month).then(setReport, (err) => setError(errorText(t, err))); }, [me, month, t]);
  return (
    <Card title={t("Usage this month")}>
      <Notice kind="error">{error}</Notice>
      {report && (
        <dl className="grid grid-cols-2 gap-y-1 text-sm">
          <dt>{t("Estimated cost")}</dt><dd>{report.total_cost}</dd>
          <dt>{t("Monthly cap")}</dt><dd>{report.quotas.org_monthly_cost ?? t("no cap set")}</dd>
          <dt>{t("Daily tokens per learner")}</dt><dd>{report.quotas.learner_daily_tokens ?? t("no cap set")}</dd>
          <dt>{t("Turns at once")}</dt><dd>{report.quotas.concurrent_turns ?? t("no cap set")}</dd>
        </dl>
      )}
    </Card>
  );
}
