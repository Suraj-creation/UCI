import type { InstitutionContextEntry } from "@/lib/institution-api";

export interface SpaceEntry {
  id: string;
  label: string;
  /** Null when the entry is shown but cannot be opened. */
  href: string | null;
  /** An i18n key explaining why ``href`` is null. */
  reason: string | null;
}

const REASONS: Record<string, string> = {
  invited: "Accept your invitation",
  pending: "Accept your invitation",
  suspended: "Access paused by your institution",
  ended: "Access ended",
};

/** Switcher rows from ``/api/inst/me`` contexts (F4). Pure, for unit tests. */
export function spaceEntries(contexts: InstitutionContextEntry[]): SpaceEntry[] {
  const seenOrg = new Set<string>();
  const rows: SpaceEntry[] = [];
  for (const c of contexts) {
    const learnerRun = c.role_key === "learner" && c.run_key;
    if (!learnerRun) {
      // Staff and instructors share one organisation entry: the dashboard.
      if (seenOrg.has(c.org_display_name) && c.status === "active") continue;
      seenOrg.add(c.org_display_name);
    }
    const label = c.run_label ? `${c.org_display_name} · ${c.run_label}` : c.org_display_name;
    const usable = c.status === "active";
    rows.push({
      id: `${c.membership_id}:${c.run_key ?? ""}`,
      label: learnerRun ? label : c.org_display_name,
      href: usable ? (learnerRun ? `/institution/learn/${encodeURIComponent(c.run_key!)}` : "/institution") : null,
      reason: usable ? null : (REASONS[c.status] ?? "Unavailable"),
    });
  }
  return rows;
}
