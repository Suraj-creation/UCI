"use client";

import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { type BreakGlass, type Visibility, institutionApi } from "@/lib/institution-api";
import { Button, Card, Notice } from "../_ui";
import { errorText, useInstitution } from "../_shell";

/**
 * The visibility statement (F11), generated from policy per audience, never
 * written per customer (I9). The memory toggle and break-glass history live here.
 */
export default function PrivacyPage() {
  const { t } = useTranslation();
  const { me } = useInstitution();
  const learner = me?.memberships.find((m) => m.role_key === "learner" && m.status === "active");
  const org = me?.contexts.find((c) => c.zone === "institutional");
  const orgName = org && org.zone === "institutional" ? org.org_display_name : t("Your institution");
  const [rules, setRules] = useState<Visibility | null>(null);
  const [history, setHistory] = useState<BreakGlass[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!learner) return;
    institutionApi.visibility(learner.id).then(setRules, (err) => setError(errorText(t, err)));
    institutionApi.myBreakGlass().then(setHistory, () => setHistory([]));
  }, [learner, t]);

  const toggle = async () => {
    if (!learner || !rules) return;
    try {
      await institutionApi.setPersonalMemory(learner.id, !rules.personal_memory_enabled);
      setRules({ ...rules, personal_memory_enabled: !rules.personal_memory_enabled });
    } catch (err) {
      setError(errorText(t, err));
    }
  };

  const staffSee = rules && rules.evidence_learner_level.length > 0;
  return (
    <div className="space-y-6">
      <Card title={`${t("Who can see what in")} ${orgName}`}>
        <Notice kind="error">{error}</Notice>
        <ul className="list-disc space-y-2 pl-5 text-sm">
          <li>{t("Your instructors for a cohort can see the work you submit for feedback, the feedback (AI feedback is marked advisory) and their own judgements of it.")}</li>
          <li>{staffSee ? t("Programme staff can see your individual results.") : t("Programme staff see totals for the cohort, not your individual results.")}</li>
          <li>{t("Nobody at your institution can read your tutor conversations unless you share one with your instructors. Sharing shows a conversation up to the moment you share it.")}</li>
          {rules?.break_glass !== "disabled" && (
            <li>{t("In an exceptional case, two different administrators can approve temporary access to your conversations in a cohort. You will be told by email and on this page, with the reason and the end date.")}</li>
          )}
          <li>{t("Your personal space (personal chats, notes, memory, knowledge bases) is never visible to your institution.")}</li>
        </ul>
      </Card>
      {learner && rules && (
        <Card title={t("Personal memory")}>
          <p className="mb-3 text-sm">
            {rules.personal_memory_enabled ? t("On.") : t("Off.")}{" "}
            {t("If you turn it on, the tutor here can read your personal memory while answering. It is not copied, but the tutor's answers may reflect it, and those answers are part of the cohort conversation.")}
          </p>
          <Button tone="secondary" onClick={() => void toggle()}>
            {rules.personal_memory_enabled ? t("Turn off") : t("Turn on")}
          </Button>
        </Card>
      )}
      {history.length > 0 && (
        <Card title={t("Access to your conversations")}>
          <ul className="space-y-1 text-sm">
            {history.map((h) => (
              <li key={h.id}>
                {new Date(h.created_at).toLocaleDateString()} · {t(h.reason_code)} · {t(h.status)}
                {h.expires_at && ` · ${t("until")} ${new Date(h.expires_at).toLocaleString()}`}
              </li>
            ))}
          </ul>
        </Card>
      )}
    </div>
  );
}
