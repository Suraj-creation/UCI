"use client";

import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { type PersonRow, institutionApi } from "@/lib/institution-api";
import { Button, Card, Field, Notice } from "../_ui";
import { Table, errorText, useInstitution } from "../_shell";

/** Everyone in the institution, with the actions each caller's permissions allow (D6, F5). */
export default function PeoplePage() {
  const { t } = useTranslation();
  const { me, can } = useInstitution();
  const [rows, setRows] = useState<PersonRow[]>([]);
  const [query, setQuery] = useState("");
  const [email, setEmail] = useState("");
  const [role, setRole] = useState("learner");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const load = useCallback(() => {
    institutionApi.people({ q: query }).then(setRows, (err) => setError(errorText(t, err)));
  }, [query, t]);
  useEffect(() => { if (me) load(); }, [me, load]);

  const act = async (fn: () => Promise<unknown>, done: string) => {
    setError("");
    try {
      await fn();
      setNotice(done);
      load();
    } catch (err) {
      setError(errorText(t, err));
    }
  };

  return (
    <div className="space-y-6">
      {can("people.invite") && (
        <Card title={t("Invite someone")}>
          <Field label={t("Email")} value={email} onChange={setEmail} />
          <label className="mb-3 block text-sm">
            <span className="mb-1 block text-[var(--muted-foreground)]">{t("Role")}</span>
            <select className="rounded-md border border-[var(--border)] bg-[var(--background)] px-2 py-1"
              value={role} onChange={(e) => setRole(e.target.value)}>
              <option value="learner">{t("learner")}</option>
              <option value="instructor">{t("instructor")}</option>
            </select>
          </label>
          <Button onClick={() => void act(() => institutionApi.invite(email, role), t("Invitation sent."))} disabled={!email}>
            {t("Send invitation")}
          </Button>
        </Card>
      )}
      <Card title={t("People")}>
        <Field label={t("Search")} value={query} onChange={setQuery} />
        <Notice kind="error">{error}</Notice>
        <Notice kind="ok">{notice}</Notice>
        <Table caption={t("People")} head={[t("Name"), t("Email"), t("Role"), t("Status"), t("Cohorts"), ""]}
          rows={rows.map((p) => [
            p.display_name || "—", p.email ?? "", t(p.role_key), t(p.invite?.delivery === "undeliverable" ? "undeliverable" : p.status),
            (p.runs ?? []).map((r) => r.run).join(", "),
            <span key="a" className="flex flex-wrap gap-2">
              {p.invite && can("people.invite") && (
                <Button tone="secondary" onClick={() => void act(() => institutionApi.resendInvite(p.invite!.invite_id), t("Invitation sent."))}>
                  {t("Resend")}
                </Button>
              )}
              {p.status !== "ended" && ((p.role_key === "learner" && can("people.end_learner")) || can("people.manage")) && (
                <Button tone="secondary" onClick={() => {
                  if (window.confirm(t("End this membership? Access stops at once."))) {
                    void act(() => institutionApi.endMember(p.membership_id, "left_programme"), t("Membership ended."));
                  }
                }}>{t("End membership")}</Button>
              )}
            </span>,
          ])} />
      </Card>
    </div>
  );
}
