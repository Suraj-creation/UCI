"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { type Release, institutionApi } from "@/lib/institution-api";
import { ActionLink, Card, EmptyState, LoadingState, Notice } from "../_ui";
import { Table, errorText, useInstitution } from "../_shell";

export default function ReleasesPage() {
  const { t } = useTranslation();
  const { me } = useInstitution();
  const [rows, setRows] = useState<Release[] | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { if (me) institutionApi.releases().then(setRows, (err) => setError(errorText(t, err))); }, [me, t]);
  return (
    <Card title={t("Programme changes")} description={t("Your platform operator submits configuration changes here. Review their impact, then approve or reject them. The operator applies approved changes.")}>
      <Notice kind="error">{error}</Notice>
      {!rows && !error && <LoadingState />}
      {rows?.length === 0 && <EmptyState title={t("No programme changes to review")} action={<ActionLink href="/institution/get-started">{t("See the setup steps")}</ActionLink>}>
        {t("Ask your platform operator to prepare your programme and first cohort. Their proposal will appear here for your review.")}
      </EmptyState>}
      {rows && rows.length > 0 && <Table caption={t("Releases")} head={[t("Submitted"), t("Template"), t("Status")]}
        rows={rows.map((r) => [
          <Link key="l" className="underline" href={`/institution/releases/${r.id}`}>{new Date(r.created_at).toLocaleString()}</Link>,
          r.template, t(r.status),
        ])} />}
    </Card>
  );
}
