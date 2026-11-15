"use client";

import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { type PersonRow, institutionApi } from "@/lib/institution-api";
import { Button, Card, EmptyState, Field, LoadingState, Notice } from "../_ui";
import { Table, errorText, useInstitution } from "../_shell";

/** Everyone in the institution, with the actions each caller's permissions allow (D6, F5). */
export default function PeoplePage() {
  const { t } = useTranslation();
  const { me, can } = useInstitution();
  const [rows, setRows] = useState<PersonRow[] | null>(null);
  const [query, setQuery] = useState("");
  const [email, setEmail] = useState("");
  const [role, setRole] = useState("learner");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");

  const load = useCallback(() => {
    institutionApi.people({ q: query }).then(setRows, (err) => setError(errorText(t, err)));
  }, [query, t]);
  useEffect(() => { if (me) load(); }, [me, load]);

  const act = async (fn: () => Promise<unknown>, done: string) => {
    setError(""); setNotice(""); setBusy(true);
    try {
      await fn();
      setNotice(done);
      load();
    } catch (err) {
      setError(errorText(t, err));
    } finally { setBusy(false); }
  };

  return (
    <div className="space-y-6">
      <p className="max-w-prose text-sm leading-relaxed text-muted-foreground">{t("An invitation gives someone an institution membership. Enroll learners in a cohort from its roster import page.")}</p>
      <Notice kind="error">{error}</Notice><Notice kind="ok">{notice}</Notice>
      {can("people.invite") && (
        <Card title={t("Invite someone")} description={t("Use the email address they will sign in with. They will choose a password when they accept.")}>
          <form onSubmit={(e) => { e.preventDefault(); void act(() => institutionApi.invite(email, role), t("Invitation created.")); }}>
          <Field label={t("Email")} type="email" required value={email} onChange={setEmail} />
          <label className="mb-3 block text-sm">
            <span className="mb-1 block text-[var(--muted-foreground)]">{t("Role")}</span>
            <select className="min-h-11 w-full rounded-lg border border-input bg-background px-3 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
              value={role} onChange={(e) => setRole(e.target.value)}>
              <option value="learner">{t("learner")}</option>
              <option value="instructor">{t("instructor")}</option>
            </select>
          </label>
          <p className="mb-4 text-sm text-muted-foreground">{role === "learner" ? t("Learners join cohorts and use the tutor for assigned sessions.") : t("Instructors review submitted work in their assigned cohorts.")}</p>
          <Button type="submit" loading={busy} disabled={!email || busy}>
            {t("Send invitation")}
          </Button>
          </form>
        </Card>
      )}
      <Card title={t("People")}>
        <Field label={t("Search")} value={query} onChange={setQuery} />
        {!rows && !error && <LoadingState />}
        {rows?.length === 0 && <EmptyState title={query ? t("No matching people") : t("No people yet")}>{query ? t("Try another name or email address.") : t("Invite your first learner or instructor to get started.")}</EmptyState>}
        {rows && rows.length > 0 && <Table caption={t("People")} head={[t("Name"), t("Email"), t("Role"), t("Status"), t("Cohorts"), ""]}
          rows={rows.map((p) => [
            p.display_name || "—", p.email ?? "", t(p.role_key), t(p.invite?.delivery === "undeliverable" ? "undeliverable" : p.status),
            (p.runs ?? []).map((r) => r.run).join(", "),
            <span key="a" className="flex flex-wrap gap-2">
              {p.invite && can("people.invite") && (
                <Button tone="secondary" onClick={() => void act(() => institutionApi.resendInvite(p.invite!.invite_id), t("Invitation created."))}>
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
          ])} />}
      </Card>
    </div>
  );
}
