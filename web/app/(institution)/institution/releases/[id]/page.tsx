"use client";

import { useCallback, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { useTranslation } from "react-i18next";
import { institutionApi, type Release } from "@/lib/institution-api";
import { ReleaseReview } from "../../_release-review";
import { errorText, useInstitution } from "../../_shell";
import { ActionLink, Button, LoadingState, Notice } from "../../_ui";

/** Human review and explicit application share the same controls as the studio. */
export default function ReleaseReviewPage() {
  const { id } = useParams<{ id: string }>();
  const { t } = useTranslation();
  const { me, can } = useInstitution();
  const [release, setRelease] = useState<Release | null>(null);
  const [error, setError] = useState("");
  const load = useCallback(() => institutionApi.release(id).then(
    (next) => { setRelease(next); setError(""); },
    (err) => setError(errorText(t, err)),
  ), [id, t]);
  useEffect(() => { if (me && can("config.read")) void load(); }, [me, can, load]);
  if (me && !can("config.read")) return <Notice kind="error">{t("Institution setup is managed by your programme team.")}</Notice>;
  return <div className="max-w-4xl space-y-6">
    <Notice kind="error">{error}</Notice>
    {!release && !error && <LoadingState />}
    {error && <Button tone="secondary" onClick={() => void load()}>{t("Retry")}</Button>}
    {release && <ReleaseReview key={release.id} release={release} onChanged={load} />}
    {can("config.write") && <ActionLink href="/institution/studio">{t("Return to institution studio")}</ActionLink>}
  </div>;
}
