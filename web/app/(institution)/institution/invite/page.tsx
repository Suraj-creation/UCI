"use client";

import { useEffect, useState } from "react";
import {
  InstitutionApiError,
  type InvitePreview,
  clearFragment,
  institutionApi,
  useFragmentToken,
} from "@/lib/institution-api";
import { Button, Card, Field, Notice } from "../_ui";

/** `/institution/invite#token=...` — the token never reaches a server log (A12). */
export default function InvitePage() {
  const { token, ready } = useFragmentToken();
  const [preview, setPreview] = useState<InvitePreview | null>(null);
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [done, setDone] = useState(false);

  useEffect(() => {
    if (!token) return;
    institutionApi.previewInvite(token).then(setPreview, (err) =>
      setError(err instanceof InstitutionApiError ? err.message : "This invitation is invalid."),
    );
  }, [token]);

  const accept = async () => {
    setError("");
    try {
      await institutionApi.claimInvite(token, preview?.account_exists ? undefined : password);
      clearFragment();
      setDone(true);
    } catch (err) {
      if (err instanceof InstitutionApiError && err.code === "invite.login_required") {
        setError("Sign in with the invited email address in this browser, then open the link again.");
      } else {
        setError(err instanceof InstitutionApiError ? err.message : "Could not accept the invitation.");
      }
    }
  };

  if (done) {
    return (
      <Card title="Invitation accepted">
        <p className="text-sm">
          You can now <a className="underline" href="/institution/login">sign in</a>.
        </p>
      </Card>
    );
  }
  return (
    <Card title={preview ? `Join ${preview.organization}` : "Invitation"}>
      {preview && (
        <>
          <p className="mb-4 text-sm">
            Invited as <strong>{preview.role_key}</strong> for {preview.email}.
          </p>
          {!preview.account_exists && (
            <Field
              label="Choose a password (12 characters or more)"
              type="password"
              value={password}
              onChange={setPassword}
              autoComplete="new-password"
            />
          )}
          <Button onClick={accept} disabled={!preview.account_exists && password.length < 12}>
            Accept invitation
          </Button>
        </>
      )}
      <Notice kind="error">{error || (ready && !token ? "This invitation link is incomplete." : "")}</Notice>
    </Card>
  );
}
