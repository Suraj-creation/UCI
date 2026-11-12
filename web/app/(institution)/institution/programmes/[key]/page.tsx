"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { institutionApi } from "@/lib/institution-api";
import { Card, Notice } from "../../_ui";
import { errorText, useInstitution } from "../../_shell";

type Programme = {
  title: string;
  current_version: number | null;
  nodes: { key: string; title: string; node_label: string; slots: { key: string; slot_kind: string }[];
    bindings: { key: string; title: string; processing_status: string }[] }[];
};

export default function ProgrammePage() {
  const { t } = useTranslation();
  const { key } = useParams<{ key: string }>();
  const { me } = useInstitution();
  const [data, setData] = useState<Programme | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    if (me) institutionApi.programme(key).then((d) => setData(d as unknown as Programme), (err) => setError(errorText(t, err)));
  }, [me, key, t]);
  return (
    <Card title={data?.title ?? key}>
      <Notice kind="error">{error}</Notice>
      {data && (
        <>
          <p className="mb-3 text-sm">{t("Version")} {data.current_version ?? "—"}</p>
          <ul className="space-y-2 text-sm">
            {data.nodes.map((n) => (
              <li key={n.key} className={n.node_label === "phase" ? "font-semibold" : "pl-4"}>
                {n.title}
                {n.slots.length > 0 && <span className="text-[var(--muted-foreground)]"> · {n.slots.map((s) => t(s.slot_kind)).join(", ")}</span>}
                {n.bindings.map((b) => (
                  <span key={b.key} className="ml-2 rounded border border-[var(--border)] px-1 text-xs">{b.title}: {t(b.processing_status)}</span>
                ))}
              </li>
            ))}
          </ul>
        </>
      )}
    </Card>
  );
}
