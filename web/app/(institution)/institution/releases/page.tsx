"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { type Release, institutionApi } from "@/lib/institution-api";
import { Card, Notice } from "../_ui";
import { Table, errorText, useInstitution } from "../_shell";

export default function ReleasesPage() {
  const { t } = useTranslation();
  const { me } = useInstitution();
  const [rows, setRows] = useState<Release[]>([]);
  const [error, setError] = useState("");
  useEffect(() => { if (me) institutionApi.releases().then(setRows, (err) => setError(errorText(t, err))); }, [me, t]);
  return (
    <Card title={t("Releases")}>
      <Notice kind="error">{error}</Notice>
      <Table caption={t("Releases")} head={[t("Submitted"), t("Template"), t("Status")]}
        rows={rows.map((r) => [
          <Link key="l" className="underline" href={`/institution/releases/${r.id}`}>{new Date(r.created_at).toLocaleString()}</Link>,
          r.template, t(r.status),
        ])} />
    </Card>
  );
}
