"use client";

import { useEffect, useState } from "react";
import { InstitutionApiError, clearFragment, institutionApi, useFragmentToken } from "@/lib/institution-api";
import { Card, Notice } from "../_ui";

export default function VerifyPage() {
  const { token, ready } = useFragmentToken();
  const [state, setState] = useState<{ ok?: string; error?: string }>({});

  useEffect(() => {
    if (!token) return;
    institutionApi.confirmVerify(token).then(
      () => {
        clearFragment();
        setState({ ok: "Your email address is confirmed." });
      },
      (err) => setState({ error: err instanceof InstitutionApiError ? err.message : "Confirmation failed." }),
    );
  }, [token]);

  return (
    <Card level={1} title="Confirm email">
      <Notice kind="ok">{state.ok}</Notice>
      <Notice kind="error">{state.error ?? (ready && !token ? "This link is incomplete." : "")}</Notice>
    </Card>
  );
}
