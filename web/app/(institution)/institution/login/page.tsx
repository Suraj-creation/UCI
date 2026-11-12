"use client";

import { useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { InstitutionApiError, institutionApi } from "@/lib/institution-api";
import { Button, Card, Field, Notice } from "../_ui";

function LoginForm() {
  const router = useRouter();
  // The institution dashboard arrives with sub-draft F (S8); until then "/" is the landing page.
  const next = useSearchParams().get("next") ?? "/";
  const safeNext = next.startsWith("/") && !next.startsWith("//") ? next : "/";
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async () => {
    setBusy(true);
    setError("");
    try {
      await institutionApi.login(email, password);
      router.replace(safeNext);
    } catch (err) {
      setError(err instanceof InstitutionApiError ? err.message : "Sign-in failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <Card title="Sign in">
      <Field label="Email" type="email" value={email} onChange={setEmail} autoComplete="username" />
      <Field label="Password" type="password" value={password} onChange={setPassword} autoComplete="current-password" />
      <div className="flex items-center gap-3">
        <Button onClick={submit} disabled={busy || !email || !password}>
          Sign in
        </Button>
        <a className="text-sm underline" href="/institution/reset">
          Forgot password?
        </a>
      </div>
      <Notice kind="error">{error}</Notice>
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
