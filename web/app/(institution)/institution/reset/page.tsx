"use client";

import { useState } from "react";
import { InstitutionApiError, clearFragment, institutionApi, useFragmentToken } from "@/lib/institution-api";
import { Button, Card, Field, Notice } from "../_ui";

/** Without a token: request a reset email. With `#token=...`: choose a new password. */
export default function ResetPage() {
  const { token } = useFragmentToken();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [ok, setOk] = useState("");
  const [error, setError] = useState("");

  const run = async (action: () => Promise<void>, message: string) => {
    setError("");
    setOk("");
    try {
      await action();
      setOk(message);
    } catch (err) {
      setError(err instanceof InstitutionApiError ? err.message : "Something went wrong.");
    }
  };

  if (token) {
    return (
      <Card level={1} title="Choose a new password">
        <Field label="New password (12 characters or more)" type="password" value={password}
          onChange={setPassword} autoComplete="new-password" />
        <Button disabled={password.length < 12}
          onClick={() => run(async () => {
            await institutionApi.confirmReset(token, password);
            clearFragment();
          }, "Password changed. You have been signed out everywhere; sign in again.")}>
          Change password
        </Button>
        <Notice kind="ok">{ok}</Notice>
        <Notice kind="error">{error}</Notice>
      </Card>
    );
  }
  return (
    <Card level={1} title="Reset your password">
      <Field label="Email" type="email" value={email} onChange={setEmail} autoComplete="username" />
      <Button disabled={!email}
        onClick={() => run(() => institutionApi.requestReset(email),
          "If an account exists for this address, a reset link is on its way.")}>
        Send reset link
      </Button>
      <Notice kind="ok">{ok}</Notice>
      <Notice kind="error">{error}</Notice>
    </Card>
  );
}
