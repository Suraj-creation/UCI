"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { type ConversationMessage, institutionApi } from "@/lib/institution-api";
import { Card, Notice } from "../../_ui";
import { Transcript, errorText, useInstitution } from "../../_shell";

/** The requester's time-boxed, audited read (E8). Plain text only (F15). */
export default function BreakGlassReaderPage() {
  const { t } = useTranslation();
  const { id } = useParams<{ id: string }>();
  const { me } = useInstitution();
  const [sessions, setSessions] = useState<{ session_id: string; title: string }[]>([]);
  const [open, setOpen] = useState<{ title: string; messages: ConversationMessage[] } | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { if (me) institutionApi.breakGlassSessions(id).then(setSessions, (err) => setError(errorText(t, err))); }, [me, id, t]);
  return (
    <Card title={t("Approved access")}>
      <p className="mb-3 rounded-md bg-[var(--muted)] px-3 py-2 text-xs">{t("Every read is recorded, and the learner can see that this access exists.")}</p>
      <Notice kind="error">{error}</Notice>
      <ul className="mb-4 space-y-1 text-sm">
        {sessions.map((s) => (
          <li key={s.session_id}>
            <button type="button" className="underline" onClick={() => institutionApi.breakGlassRead(id, s.session_id).then(setOpen, (err) => setError(errorText(t, err)))}>
              {s.title}
            </button>
          </li>
        ))}
      </ul>
      {open && <Transcript messages={open.messages} />}
    </Card>
  );
}
