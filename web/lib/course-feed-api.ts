import { apiFetch, apiUrl } from "@/lib/api";

export interface CourseFeedView {
  status: "unconfigured" | "available" | "behind" | "current" | "unavailable" | "changed" | "deleted" | "revoked";
  connected: boolean;
  generation: number;
  binding: string | null;
  origin: string | null;
  last_success: number | null;
  cursor: number;
  alerts: { id: string; item_id: string; revision: number; kind: "updated" | "deleted"; origin: string; title: string | null }[];
}

type Command = { action: "connect" | "check" | "disconnect"; binding?: string; generation: number };

export async function courseFeed(course: string, signal: AbortSignal, command?: Command): Promise<CourseFeedView | null> {
  const response = await apiFetch(apiUrl(`/api/courses/${encodeURIComponent(course)}/feed`), {
    cache: "no-store", signal,
    ...(command && { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(command) }),
  });
  if (response.status === 401 || response.status === 403 || response.status === 404) return null;
  if (!response.ok) throw new Error("Feed unavailable");
  const view: CourseFeedView = await response.json();
  return view.status === "unconfigured" ? null : view;
}
