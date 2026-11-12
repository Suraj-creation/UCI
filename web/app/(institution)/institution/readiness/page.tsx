"use client";

import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { institutionApi } from "@/lib/institution-api";
import { Button, Card, Field, Notice } from "../_ui";
import { Table, errorText, useInstitution } from "../_shell";

type Fact = Awaited<ReturnType<typeof institutionApi.facts>>[number];

/** Readiness facts per gate, with who stated each (B5, F5). Owners and admins state them. */
export default function ReadinessPage() {
  const { t } = useTranslation();
  const { me, can } = useInstitution();
  const [facts, setFacts] = useState<Fact[]>([]);
  const [values, setValues] = useState<Record<string, string>>({});
  const [error, setError] = useState("");
  const load = useCallback(() => { institutionApi.facts().then(setFacts, (err) => setError(errorText(t, err))); }, [t]);
  useEffect(() => { if (me) load(); }, [me, load]);
  const state = async (key: string) => {
    try {
      await institutionApi.stateFact(key, values[key] ?? "");
      load();
    } catch (err) {
      setError(errorText(t, err));
    }
  };
  return (
    <Card title={t("Readiness")}>
      <Notice kind="error">{error}</Notice>
      <Table caption={t("Readiness")} head={[t("Fact"), t("Needed before"), t("Value"), t("Stated by"), ""]}
        rows={facts.map((f) => [
          f.fact_key, f.gate ? t(f.gate) : "—", f.value == null ? t("Not stated") : String(f.value), f.stated_by ?? "—",
          can("config.approve") ? (
            <span key="s" className="flex items-end gap-2">
              <Field label={t("New value")} value={values[f.fact_key] ?? ""} onChange={(v) => setValues((p) => ({ ...p, [f.fact_key]: v }))} />
              <Button tone="secondary" onClick={() => void state(f.fact_key)}>{t("State")}</Button>
            </span>
          ) : null,
        ])} />
    </Card>
  );
}
