"use client";

import { ChevronRight } from "lucide-react";
import Link from "next/link";
import { useTranslation } from "react-i18next";
import type { Dashboard } from "@/lib/institution-api";

/** A numbered workflow guide. It does not claim launch or setup completion. */
export function SetupSteps({ data, canWrite = false }: { data: Dashboard; canWrite?: boolean }) {
  const { t } = useTranslation();
  const steps = [
    { title: t("Prepare your programme"), detail: canWrite ? t("Use the institution studio to name your institution, build your programme and set cohort dates. Preview, approve and apply your changes before adding students.") : t("Your platform operator prepares the programme and cohort. You review the proposed changes before anything is published."),
      href: canWrite ? "/institution/studio" : "/institution/releases", action: canWrite ? t("Open institution studio") : t("Review programme changes") },
    { title: t("Confirm launch requirements"), detail: t("Record your age policy, content permissions and launch requirements. Requirements appear with your programme configuration."),
      href: "/institution/readiness", action: t("Review launch readiness") },
    { title: t("Bring people into AVEN"), detail: t("Invite learners and instructors. Once a cohort exists, import its roster to enroll learners in the right group."),
      href: "/institution/people", action: t("Manage invitations") },
    { title: t("Open your first cohort"), detail: t("A cohort is one delivery of a programme. Open it to manage people, review submitted work and see shared conversations."),
      href: data.runs[0] ? `/institution/runs/${encodeURIComponent(data.runs[0].key)}` : "/institution",
      action: data.runs.length ? t("Open cohort") : t("Back to overview") },
  ];
  return <ol className="divide-y divide-border">
    {steps.map((s, i) => <li key={s.title} className="grid gap-3 py-6 first:pt-1 sm:grid-cols-[40px_minmax(0,1fr)] sm:gap-4">
      <span className="flex h-9 w-9 items-center justify-center rounded-full border border-border bg-secondary text-sm text-muted-foreground">{i + 1}</span>
      <div><h3 className="font-medium">{s.title}</h3><p className="mt-2 max-w-prose text-sm leading-relaxed text-muted-foreground">{s.detail}</p>
        <Link href={s.href} className="mt-2 inline-flex min-h-11 items-center gap-1 text-sm font-medium text-primary hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring">{s.action}<ChevronRight className="h-4 w-4" aria-hidden /></Link>
      </div>
    </li>)}
  </ol>;
}
