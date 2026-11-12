/**
 * Typed client for the institutional API (`/api/inst/*`, G §5.4).
 *
 * Session cookies are httpOnly and same-site; every call sends credentials.
 * Tokens from email links are read from the URL fragment and travel only in
 * POST bodies, never in a URL.
 */
import { useSyncExternalStore } from "react";
import { apiFetch, apiUrl } from "@/shared/api/client";

export interface InstitutionErrorBody {
  error: { code: string; message: string; request_id: string; details?: unknown };
}

export class InstitutionApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
    public details?: unknown,
  ) {
    super(message);
  }
}

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await apiFetch(apiUrl(`/api/inst${path}`), {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    skipAuthRedirect: true,
  });
  if (response.status === 204) return undefined as T;
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    const error = (body as InstitutionErrorBody | null)?.error;
    throw new InstitutionApiError(
      response.status,
      error?.code ?? "unknown",
      error?.message ?? "Request failed.",
      error?.details,
    );
  }
  return body as T;
}

const post = <T>(path: string, body: unknown = {}) =>
  call<T>(path, { method: "POST", body: JSON.stringify(body) });

export interface PlanChange {
  kind: string;
  key: string;
  action: string;
}

export interface Release {
  id: string;
  status: string;
  template: string;
  plan: {
    changes: PlanChange[];
    impact: Record<string, number>;
    provisioning_items: string[];
    plan_hash: string;
  };
  plan_hash: string;
  submitted_by: string;
  approved_by: string | null;
  approval_comment: string | null;
  created_at: string;
  applied_at: string | null;
}

export interface InvitePreview {
  organization: string;
  role_key: string;
  email: string;
  account_exists: boolean;
}

export const institutionApi = {
  login: (email: string, password: string) => post<void>("/auth/login", { email, password }),
  logout: () => post<void>("/auth/logout"),
  me: () => call<{ person: { email: string; display_name: string }; memberships: { role_key: string; status: string }[] }>("/me"),
  previewInvite: (token: string) => post<InvitePreview>("/invites/preview", { token }),
  claimInvite: (token: string, password?: string) => post<void>("/invites/claim", { token, password }),
  confirmVerify: (token: string) => post<void>("/auth/verify/confirm", { token }),
  requestReset: (email: string) => post<void>("/auth/reset/request", { email }),
  confirmReset: (token: string, password: string) => post<void>("/auth/reset/confirm", { token, password }),
  release: (id: string) => call<Release>(`/releases/${encodeURIComponent(id)}`),
  approve: (id: string, comment: string) =>
    post<{ status: string }>(`/releases/${encodeURIComponent(id)}/approve`, { comment }),
  reject: (id: string, comment: string) =>
    post<{ status: string }>(`/releases/${encodeURIComponent(id)}/reject`, { comment }),
};

const noSubscription = () => () => {};

/**
 * `#token=...` from the URL fragment (never sent to the server). `ready` is
 * false during server rendering and hydration, so "missing token" is only
 * shown once the browser value is known.
 */
export function useFragmentToken(): { token: string; ready: boolean } {
  const hash = useSyncExternalStore(noSubscription, () => window.location.hash, () => "");
  const ready = useSyncExternalStore(noSubscription, () => true, () => false);
  return { token: new URLSearchParams(hash.replace(/^#/, "")).get("token") ?? "", ready };
}

/** Drop a used token from the address bar and history entry. */
export function clearFragment(): void {
  window.history.replaceState(null, "", window.location.pathname + window.location.search);
}
