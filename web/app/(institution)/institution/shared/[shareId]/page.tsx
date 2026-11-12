"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { type ConversationMessage, institutionApi } from "@/lib/institution-api";
import { Card, Notice } from "../../_ui";
import { Transcript, errorText, useInstitution } from "../../_shell";

/** A conversation a learner shared, up to the moment of sharing (E8). Plain text only. */
export default function SharedConversationPage() {
  const { t } = useTranslation();
  const { shareId } = useParams<{ shareId: string }>();
  const { me } = useInstitution();
  const [data, setData] = useState<{ title: string; messages: ConversationMessage[] } | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { if (me) institutionApi.sharedConversation(shareId).then(setData, (err) => setError(errorText(t, err))); }, [me, shareId, t]);
  return (
    <Card title={data?.title ?? t("Shared conversation")}>
      <p className="mb-3 rounded-md bg-[var(--muted)] px-3 py-2 text-xs">{t("Shared by the learner. You see it up to the moment they shared it.")}</p>
      <Notice kind="error">{error}</Notice>
      {data && <Transcript messages={data.messages} />}
    </Card>
  );
}
