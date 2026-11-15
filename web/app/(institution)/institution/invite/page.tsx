"use client";

import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import {
  InstitutionApiError,
  type InvitePreview,
  clearFragment,
  institutionApi,
  useFragmentToken,
} from "@/lib/institution-api";
import { Button, Card, Field, LoadingState, Notice } from "../_ui";

/** `/institution/invite#token=...` — the token never reaches a server log (A12). */
export default function InvitePage() {
  const { t } = useTranslation();
  const [busy, setBusy] = useState(false);
  const { token, ready } = useFragmentToken();
  const [preview, setPreview] = useState<InvitePreview | null>(null);
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [done, setDone] = useState(false);

  useEffect(() => {
    if (!token) return;
    institutionApi.previewInvite(token).then(setPreview, (err) =>
      setError(err instanceof InstitutionApiError ? err.message : t("This invitation is invalid.")),
    );
  }, [token, t]);

  const accept = async () => {
    setError(""); setBusy(true);
    try {
      await institutionApi.claimInvite(token, preview?.account_exists ? undefined : password);
      clearFragment();
      setDone(true);
    } catch (err) {
      if (err instanceof InstitutionApiError && err.code === "invite.login_required") {
        setError(t("Sign in with the invited email address in this browser, then open the link again."));
      } else {
        setError(err instanceof InstitutionApiError ? err.message : t("Could not accept the invitation."));
      }
    } finally { setBusy(false); }
  };

  if (done) {
    return (
      <Card level={1} title={t("Invitation accepted")}>
        <p className="text-sm">
          {t("Your membership is ready. Sign in to open your institution workspace.")}
          <a className="mt-4 inline-flex min-h-11 items-center font-medium text-primary underline" href="/institution/login">{t("Sign in")}</a>
        </p>
      </Card>
    );
  }
  return (
    <Card level={1} title={preview ? t("Join {{organization}}", { organization: preview.organization }) : t("Invitation")} description={t("Accept your invitation to join your institution in AVEN.")}>
      {!preview && !error && token && <LoadingState />}
      {preview && (
        <>
          <p className="mb-4 text-sm">
            {t("Role")}: <strong>{t(preview.role_key)}</strong><br />{preview.email}
          </p>
          {!preview.account_exists && (
            <Field
              label={t("Choose a password (12 characters or more)")}
              type="password"
              value={password}
              onChange={setPassword}
              autoComplete="new-password"
              maxLength={128}
            />
          )}
          <p className="mb-4 text-sm leading-relaxed text-muted-foreground">{t("Your personal chats, notes and uploads remain private to you.")}</p>
          <Button onClick={accept} loading={busy} disabled={busy || (!preview.account_exists && password.length < 12)}>
            {t("Accept invitation")}
          </Button>
        </>
      )}
      <Notice kind="error">{error || (ready && !token ? t("This invitation link is incomplete.") : "")}</Notice>
    </Card>
  );
}
