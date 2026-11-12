"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { type BreakGlass, institutionApi } from "@/lib/institution-api";
import { Button, Card, Notice } from "../_ui";
import { Table, errorText, useInstitution } from "../_shell";

/** Break-glass requests (E8): a different Person decides; only the requester reads. */
export default function AccessRequestsPage() {
  const { t } = useTranslation();
  const { me } = useInstitution();
  const [rows, setRows] = useState<BreakGlass[]>([]);
  const [error, setError] = useState("");
  const load = useCallback(() => { institutionApi.breakGlass().then(setRows, (err) => setError(errorText(t, err))); }, [t]);
  useEffect(() => { if (me) load(); }, [me, load]);
  const decide = async (id: string, decision: "approve" | "deny" | "revoke") => {
    setError("");
    try {
      await institutionApi.decideBreakGlass(id, decision);
      load();
    } catch (err) {
      setError(errorText(t, err));
    }
  };
  return (
    <Card title={t("Access requests")}>
      <p className="mb-3 text-sm">
        {t("Temporary access to a learner's cohort conversations. Another administrator must approve, and the learner is told.")}
      </p>
      <Notice kind="error">{error}</Notice>
      <Table caption={t("Access requests")} head={[t("Requested"), t("Reason"), t("Hours"), t("Status"), ""]}
        rows={rows.map((r) => [
          new Date(r.created_at).toLocaleString(), t(r.reason_code), r.hours,
          r.cannot_be_approved === "single_admin" ? t("Cannot be approved: no second administrator") : t(r.status),
          <span key="a" className="flex gap-2">
            {r.status === "requested" && <Button tone="secondary" onClick={() => void decide(r.id, "approve")}>{t("Approve")}</Button>}
            {r.status === "requested" && <Button tone="secondary" onClick={() => void decide(r.id, "deny")}>{t("Deny")}</Button>}
            {r.status === "approved" && <Link className="underline" href={`/institution/break-glass/${r.id}`}>{t("Open")}</Link>}
            {(r.status === "approved" || r.status === "requested") && (
              <Button tone="secondary" onClick={() => void decide(r.id, "revoke")}>{t("Close")}</Button>
            )}
          </span>,
        ])} />
    </Card>
  );
}
