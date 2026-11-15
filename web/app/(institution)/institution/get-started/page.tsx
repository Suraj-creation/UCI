"use client";

import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { type Dashboard, institutionApi } from "@/lib/institution-api";
import { Card, LoadingState, Notice } from "../_ui";
import { errorText, useInstitution } from "../_shell";
import { SetupSteps } from "../_setup";

export default function GetStartedPage() {
  const { t } = useTranslation();
  const { me, can } = useInstitution();
  const [data, setData] = useState<Dashboard | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    if (!me || !can("config.read")) return;
    institutionApi.dashboard().then(setData, (err) => setError(errorText(t, err)));
  }, [me, can, t]);
  return <div className="max-w-4xl space-y-6">
    <p className="max-w-prose text-sm leading-relaxed text-muted-foreground">{t("Start with your programme, then bring in your people. Your institution and each learner's personal space stay separate.")}</p>
    <Notice kind="error">{error}</Notice>
    {me && !can("config.read") ? <Notice kind="error">{t("Institution setup is managed by your programme team.")}</Notice> :
      <Card title={t("Set up your institution")}>
        {data ? <SetupSteps data={data} canWrite={can("config.write")} /> : !error && <LoadingState />}
      </Card>}
    <Card title={t("Three words to know")}>
      <dl className="grid gap-5 sm:grid-cols-3">{[
        [t("Programme"), t("The curriculum: sessions, materials and activities.")],
        [t("Cohort"), t("The people taking a particular delivery of that programme.")],
        [t("Programme changes"), can("config.write") ? t("A proposed configuration that you review, approve and explicitly apply.") : t("A proposed configuration that you approve before the operator publishes it.")],
      ].map(([term, description]) => <div key={term}><dt className="text-sm font-medium">{term}</dt><dd className="mt-2 text-sm leading-relaxed text-muted-foreground">{description}</dd></div>)}</dl>
    </Card>
  </div>;
}
