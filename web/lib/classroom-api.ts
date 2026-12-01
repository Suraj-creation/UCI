import { apiFetch } from "@/lib/api";
import { scopedUrl } from "@/lib/workspace-scope";

export interface Worksheet {
  id: string;
  revision: number;
  title: string;
  body: string;
  digest: string;
}

export interface ClassroomShare {
  class_name: string;
  roster_revision: number;
  recipients: string[];
  worksheet: Worksheet;
}

interface ReviewedWorksheet extends ClassroomShare {
  id: string;
  parent_id: string | null;
  intent_id: string | null;
}

export interface ClassroomView {
  class_name: string;
  role: "teacher" | "student";
  draft: Worksheet | null;
  reviewed: ReviewedWorksheet | null;
  shared: Worksheet | null;
  review_expired?: boolean;
}

type Command =
  | { action: "save"; revision: number; title: string; body: string }
  | { action: "review"; revision: number; digest: string }
  | { action: "stage"; review_id: string };

export async function classroomWorksheet(course: string, workspace: string, signal: AbortSignal, command?: Command): Promise<ClassroomView | null> {
  const response = await apiFetch(scopedUrl("/api/courses/" + encodeURIComponent(course) + "/classroom", workspace), {
    cache: "no-store",
    skipAuthRedirect: true,
    signal,
    ...(command && {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(command),
    }),
  });
  if (response.status === 401 || response.status === 403 || response.status === 404) return null;
  if (!response.ok) throw new Error(response.status === 409 ? "changed" : "unavailable");
  return response.json();
}
