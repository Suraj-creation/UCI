"use client";

import { useState } from "react";
import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { useTranslation } from "react-i18next";
import { InstitutionApiError, institutionApi } from "@/lib/institution-api";
import { normalizeInternalReturnPath } from "@/shared/auth/return-url";
import { Button, Card, Field, Notice } from "../_ui";

function LoginForm() {
  const { t } = useTranslation();
  const safeNext = normalizeInternalReturnPath(useSearchParams().get("next"), "/institution");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async () => {
    setBusy(true);
    setError("");
    try {
      await institutionApi.login(email, password);
      // Recreate the auth cache and the shared layout's auth hooks after the
      // server sets the session cookies; client routing retains signed-out state.
      window.location.replace(safeNext);
    } catch (err) {
      setError(err instanceof InstitutionApiError ? err.message : t("Sign-in failed."));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Card title={t("Sign in")} level={1} description={t("Continue to your institution's learning workspace.")}>
      <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); void submit(); }}>
        <Field label={t("Email")} type="email" value={email} onChange={setEmail} autoComplete="username" required />
        <Field label={t("Password")} type="password" value={password} onChange={setPassword} autoComplete="current-password" required />
        <Notice kind="error">{error}</Notice>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <Button type="submit" loading={busy} disabled={busy || !email || !password}>{t("Sign in")}</Button>
          <a className="inline-flex min-h-11 items-center text-sm text-muted-foreground underline-offset-4 hover:underline" href="/institution/reset">{t("Forgot password?")}</a>
        </div>
      </form>
    </Card>
  );
}

export default function InstitutionLoginPage() {
  return (
    <Suspense>
      <LoginForm />
    </Suspense>
  );
}
