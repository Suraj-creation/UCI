/** Non-student configuration drafts use the same authenticated transport as the institution API. */
import { apiFetch, apiUrl } from "@/shared/api/client";
import { InstitutionApiError, type ConfigurationSummary, type InstitutionErrorBody, type PlanChange } from "./institution-api";

export interface StudioBody {
  organization: { display_name: string; category: string };
  programme: { existing_key: string; title: string; key: string; sessions: { title: string; key: string; activity: string }[] };
  cohort: { label: string; key: string; starts_on: string; ends_on: string };
  facts: { age_policy: string; content_rights_attested_by: string };
}

export interface StudioDraft {
  id: string;
  revision: number;
  status: string;
  release_id: string | null;
  updated_at: string;
  body: StudioBody;
}

export interface StudioState {
  organization: { key: string; display_name: string; category: string };
  programmes: { key: string; title: string; published_version: number | null }[];
  drafts: StudioDraft[];
  roster_columns?: Record<string, string>;
}

export interface StudioPreview {
  draft_id: string;
  revision: number;
  plan_hash: string;
  changes: PlanChange[];
  impact: Record<string, number>;
  provisioning_items: string[];
  template: string;
  cohort_key?: string;
  programme_key?: string;
  configuration_summary?: ConfigurationSummary;
}

export interface TutorQuotas {
  learner_daily_tokens: number;
  org_monthly_cost: number;
  concurrent_turns: number;
}

export interface InstitutionTutorReadiness {
  model_label: string | null;
  local_demo_supported: boolean;
  configured: boolean;
  approved: boolean;
  can_approve: boolean;
  tutor_ready: boolean;
  missing_requirements: string[];
  limitations: string[];
  quotas: TutorQuotas | null;
}

export interface CohortReadiness {
  status: string;
  missing_facts: string[];
  tutor_ready: boolean;
  can_activate: boolean;
  mode: "local_demo" | "deployment";
}

async function request<T>(path: string, method = "GET", payload?: unknown): Promise<T> {
  const response = await apiFetch(apiUrl(`/api/inst${path}`), {
    method,
    headers: { "Content-Type": "application/json" },
    ...(payload === undefined ? {} : { body: JSON.stringify(payload) }),
    skipAuthRedirect: true,
  });
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    const error = (body as InstitutionErrorBody | null)?.error;
    throw new InstitutionApiError(response.status, error?.code ?? "unknown", error?.message ?? "Request failed.", error?.details);
  }
  return body as T;
}

const key = encodeURIComponent;
export const institutionStudioApi = {
  state: () => request<StudioState>("/studio"),
  draft: (id: string) => request<StudioDraft>(`/studio/drafts/${key(id)}`),
  create: (body: StudioBody) => request<StudioDraft>("/studio/drafts", "POST", { body }),
  save: (id: string, revision: number, body: StudioBody) => request<StudioDraft>(`/studio/drafts/${key(id)}`, "PUT", { revision, body }),
  preview: (id: string) => request<StudioPreview>(`/studio/drafts/${key(id)}/preview`, "POST", {}),
  submit: (id: string, revision: number, planHash: string) => request<{ release_id: string; status: string }>(`/studio/drafts/${key(id)}/submit`, "POST", { revision, plan_hash: planHash }),
  apply: (id: string) => request<{ status: string }>(`/releases/${key(id)}/apply`, "POST", {}),
  resume: (id: string) => request<{ status: string }>(`/releases/${key(id)}/resume`, "POST", {}),
  tutorReadiness: () => request<InstitutionTutorReadiness>("/studio/tutor"),
  approveDemoTutor: (quotas: TutorQuotas) => request<{ status: string }>("/studio/tutor/approve-demo", "POST", { confirmed: true, quotas }),
  approveTutor: (quotas: TutorQuotas) => request<{ status: string }>("/studio/tutor/approve", "POST", { confirmed: true, quotas }),
  cohortReadiness: (cohort: string) => request<CohortReadiness>(`/runs/${key(cohort)}/readiness`),
  activateCohort: (cohort: string) => request<{ status: "active" }>(`/runs/${key(cohort)}/activate`, "POST", {}),
};
