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

export interface ConfigurationSummary {
  organization_name: string;
  programme_title: string;
  programme_key: string;
  cohort_label: string;
  starts_on: string;
  ends_on: string;
  sessions: { key: string; title: string; activity?: string | null }[];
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
  configuration_summary?: ConfigurationSummary | null;
  configuration?: {
    operations: {
      op: string;
      display_name?: string;
      title?: string;
      node_label?: string;
      display_label?: string;
      starts_on?: string;
      ends_on?: string;
    }[];
  };
}

export interface InvitePreview {
  organization: string;
  role_key: string;
  email: string;
  account_exists: boolean;
}

export interface InstitutionContextEntry {
  zone: "institutional";
  membership_id: string;
  role_key: string;
  status: string;
  org_display_name: string;
  run_key: string | null;
  run_label: string | null;
}

export interface InstitutionMe {
  person: { id: string; email: string; display_name: string; email_verified: boolean };
  memberships: { id: string; role_key: string; status: string }[];
  contexts: ({ zone: "personal"; context_ref_id: string } | InstitutionContextEntry)[];
  permissions: Record<string, string[]>;
}

export interface RunSummary {
  key: string;
  label: string;
  status: string;
  learners_active: number;
  learners_invited: number;
  undeliverable: number;
  instructors: number;
  submissions_week: number;
  feedback_pending: number;
  evidence_week: number;
}

export interface Dashboard {
  roles: string[];
  runs: RunSummary[];
  programmes?: { key: string; title: string; published_version: number | null }[];
  releases_pending?: { id: string; status: string; template_id: string; created_at: string }[];
  provisioning_failed?: { release_id: string; item_key: string; kind: string; last_error: string | null }[];
  readiness_missing?: string[];
  usage?: { month: string; estimated_cost: number; cap: number | null };
  break_glass_requested?: number;
}

export interface RunNode {
  key: string;
  title: string;
  node_label: string;
  release_at: string | null;
  session_at: string | null;
  external_link: string | null;
  slots: { key: string; slot_kind: string }[];
}

export interface Material {
  key: string;
  title: string;
  kind: string;
  purpose: string;
  external_link: string | null;
  download: string | null;
}

export interface PersonRow {
  membership_id: string;
  role_key: string;
  status: string;
  display_name: string;
  email?: string;
  runs?: { run: string; enrollment_id?: string; assignment_id?: string; status: string }[];
  invite?: { invite_id: string; expires_at: string; delivery: string | null; usable: boolean } | null;
}

export interface RosterRow {
  line_no: number;
  email: string;
  name: string;
  role: string;
  run: string;
  outcome: string;
  reasons: string[];
  warnings: string[];
}

export interface RosterPreview {
  import_id: string;
  status: string;
  counts: Record<string, number>;
  rows: RosterRow[];
  ignored_columns: string[];
  expires_at: string;
}

export interface ConversationSummary {
  id: string;
  title: string;
  updated_at: number;
}

export interface ConversationMessage {
  id: number;
  role: string;
  content: string;
  created_at: number | string;
}

export interface EvidenceRecord {
  evidence_id: string;
  person_id: string;
  kind: string;
  source: string;
  advisory: boolean;
  result: { band?: string; criteria?: Record<string, string>; comment?: string; confirms?: boolean };
  node_key: string;
  slot_key: string;
  created_at: string;
}

export interface SubmissionRow {
  submission_id: string;
  text: string | null;
  link: string | null;
  status: string;
  feedback: string | null;
  node_key: string;
  slot_key: string;
  created_at: string;
}

export interface Visibility {
  evidence_learner_level: string[];
  evidence_export: string[];
  break_glass: string;
  break_glass_max_hours: number;
  personal_memory_enabled: boolean;
  submissions: string;
}

export interface BreakGlass {
  id: string;
  status: string;
  reason_code: string;
  reason?: string;
  hours: number;
  created_at: string;
  expires_at: string | null;
  cannot_be_approved?: string | null;
}

const withContext = (contextId: string): RequestInit => ({ headers: { "X-AVEN-Context": contextId } });
const audited: RequestInit = { headers: { "X-AVEN-Request": "1" } };
const q = (value: string) => encodeURIComponent(value);

async function upload<T>(path: string, form: FormData): Promise<T> {
  const response = await apiFetch(apiUrl(`/api/inst${path}`), { method: "POST", body: form, skipAuthRedirect: true });
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    const error = (body as InstitutionErrorBody | null)?.error;
    throw new InstitutionApiError(response.status, error?.code ?? "unknown", error?.message ?? "Request failed.");
  }
  return body as T;
}

export const institutionApi = {
  login: (email: string, password: string) => post<void>("/auth/login", { email, password }),
  logout: () => post<void>("/auth/logout"),
  me: () => call<InstitutionMe>("/me"),
  openContext: (membershipId: string, runKey: string | null) =>
    post<{ context_ref_id: string }>("/contexts", { membership_id: membershipId, run_key: runKey }),
  dashboard: () => call<Dashboard>("/dashboard"),
  programme: (key: string) => call<Record<string, unknown>>(`/programmes/${q(key)}`),
  runSummary: (key: string) => call<RunSummary>(`/runs/${q(key)}/summary`),
  run: (key: string) => call<{ key: string; display_label: string; status: string }>(`/runs/${q(key)}`),
  runNodes: (key: string) => call<RunNode[]>(`/runs/${q(key)}/nodes`),
  materials: (run: string, node: string) => call<Material[]>(`/runs/${q(run)}/nodes/${q(node)}/materials`),
  facts: () => call<{ fact_key: string; gate: string | null; value: unknown; stated_by: string | null; stated_at: string | null }[]>("/facts"),
  stateFact: (key: string, value: string) => post<void>("/facts", { fact_key: key, value }),
  releases: () => call<Release[]>("/releases"),
  people: (params: { run?: string; role?: string; q?: string } = {}) =>
    call<PersonRow[]>(`/people?${new URLSearchParams(Object.entries(params).filter(([, v]) => v) as [string, string][])}`),
  runPeople: (run: string) => call<PersonRow[]>(`/runs/${q(run)}/people`),
  invite: (email: string, roleKey: string) => post<{ invite_id: string }>("/invites", { email, role_key: roleKey }),
  resendInvite: (id: string) => post<{ mail_queued: boolean }>(`/invites/${q(id)}/resend`),
  endMember: (id: string, reasonCode: string) => post<{ departure_id: string | null }>(`/members/${q(id)}/end`, { reason_code: reasonCode }),
  withdraw: (enrollmentId: string, reasonCode: string) =>
    post<void>(`/enrollments/${q(enrollmentId)}/withdraw`, { reason_code: reasonCode }),
  assign: (run: string, membershipId: string) =>
    post<{ assignment_id: string }>(`/runs/${q(run)}/assignments`, { membership_id: membershipId }),
  rosterPreview: (file: File, defaultRun: string) => {
    const form = new FormData();
    form.append("file", file);
    if (defaultRun) form.append("default_run", defaultRun);
    return upload<RosterPreview>("/roster-imports", form);
  },
  rosterCommit: (id: string) => post<{ status: string; rollback_until: string | null }>(`/roster-imports/${q(id)}/commit`),
  rosterRollbackPlan: (id: string) =>
    call<{ counts: Record<string, number>; rows: { line_no: number; email: string; result: string }[] }>(
      `/roster-imports/${q(id)}/rollback-plan`),
  rosterRollback: (id: string) => post<{ counts: Record<string, number> }>(`/roster-imports/${q(id)}/rollback`),
  conversations: (contextId: string) => call<ConversationSummary[]>("/conversations", withContext(contextId)),
  conversation: (contextId: string, id: string) =>
    call<ConversationSummary & { messages: ConversationMessage[] }>(`/conversations/${q(id)}`, withContext(contextId)),
  share: (contextId: string, id: string) =>
    call<{ share_id: string }>(`/conversations/${q(id)}/share`, { method: "POST", ...withContext(contextId) }),
  submit: (contextId: string, run: string, node: string, slot: string, body: { text?: string; link?: string }) =>
    call<{ submission_id: string }>(`/runs/${q(run)}/nodes/${q(node)}/slots/${q(slot)}/submissions`,
      { method: "POST", body: JSON.stringify(body), ...withContext(contextId) }),
  myEvidence: (run: string) => call<EvidenceRecord[]>(`/me/evidence?run=${q(run)}`),
  mySubmissions: (run: string) => call<SubmissionRow[]>(`/me/submissions?run=${q(run)}`),
  runEvidence: (run: string) =>
    call<{ level: "learner" | "aggregate"; records?: EvidenceRecord[]; aggregates?: { key: string; band: string; count: number }[] }>(
      `/runs/${q(run)}/evidence`),
  judge: (evidenceId: string, band: string, confirms: boolean) =>
    post<{ evidence_id: string }>(`/evidence/${q(evidenceId)}/judgements`, { band, confirms }),
  sharedConversations: (run: string) =>
    call<{ share_id: string; title: string; learner: string; shared_at: string }[]>(`/runs/${q(run)}/shared-conversations`),
  sharedConversation: (shareId: string) =>
    call<{ title: string; messages: ConversationMessage[] }>(`/shared-conversations/${q(shareId)}`, audited),
  visibility: (membershipId: string) => call<Visibility>(`/visibility?membership=${q(membershipId)}`),
  setPersonalMemory: (membershipId: string, enabled: boolean) =>
    call<void>(`/memberships/${q(membershipId)}/personal-memory`, { method: "PUT", body: JSON.stringify({ enabled }) }),
  myBreakGlass: () => call<BreakGlass[]>("/me/break-glass"),
  breakGlass: () => call<BreakGlass[]>("/break-glass"),
  decideBreakGlass: (id: string, decision: "approve" | "deny" | "revoke") =>
    post<{ status: string }>(`/break-glass/${q(id)}/${decision}`),
  breakGlassSessions: (id: string) =>
    call<{ session_id: string; title: string }[]>(`/break-glass/${q(id)}/conversations`, audited),
  breakGlassRead: (id: string, sessionId: string) =>
    call<{ title: string; messages: ConversationMessage[] }>(`/break-glass/${q(id)}/conversations/${q(sessionId)}`, audited),
  usage: (month: string) => call<{ month: string; total_cost: number; quotas: Record<string, number> }>(`/usage?month=${q(month)}`),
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

export type TutorEvent =
  | { event: "session"; data: { session_id: string; turn_id: string } }
  | { event: "delta"; data: { text: string } }
  | { event: "done"; data: { message_id: number } }
  | { event: "error"; data: { code: string; message: string } };

/** Parse a block of server-sent events (``event:``/``data:`` lines, blank-line separated). */
export function parseSse(buffer: string): { events: TutorEvent[]; rest: string } {
  const blocks = buffer.split("\n\n");
  const rest = blocks.pop() ?? "";
  const events: TutorEvent[] = [];
  for (const block of blocks) {
    let name = "";
    let data = "";
    for (const line of block.split("\n")) {
      if (line.startsWith("event: ")) name = line.slice(7);
      else if (line.startsWith("data: ")) data += line.slice(6);
    }
    if (name && data) events.push({ event: name, data: JSON.parse(data) } as TutorEvent);
  }
  return { events, rest };
}

/** One cohort-tutor turn (E3, F6). Refusals arrive as an HTTP error before any event. */
export async function* tutorTurn(
  contextId: string,
  body: { content: string; session_id?: string; node_key?: string },
  signal?: AbortSignal,
): AsyncGenerator<TutorEvent> {
  const response = await apiFetch(apiUrl("/api/inst/tutor/turns"), {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-AVEN-Context": contextId },
    body: JSON.stringify(body),
    signal,
    skipAuthRedirect: true,
  });
  if (!response.ok || !response.body) {
    const payload = (await response.json().catch(() => null)) as InstitutionErrorBody | null;
    throw new InstitutionApiError(response.status, payload?.error?.code ?? "unknown",
      payload?.error?.message ?? "The tutor could not answer.");
  }
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const parsed = parseSse(buffer);
    buffer = parsed.rest;
    for (const item of parsed.events) yield item;
  }
  if (buffer.trim()) for (const item of parseSse(buffer + "\n\n").events) yield item;
}
