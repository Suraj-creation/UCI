"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Building2, User } from "lucide-react";
import { useTranslation } from "react-i18next";

import { useAuthStatus } from "@/hooks/useAuthStatus";
import type { InstitutionContextEntry } from "@/lib/institution-api";
import { spaceEntries } from "./space-entries";

/**
 * The institutional space switcher (F4, F13). Rendered only when the backend is
 * an institutional deployment; personal installs never see it, and it never
 * joins the persisted personal sidebar layout.
 */
export function SpaceSwitcher({ collapsed = false }: { collapsed?: boolean }) {
  const { t } = useTranslation();
  const pathname = usePathname();
  const { institution } = useAuthStatus();
  if (!institution) return null;
  const entries = spaceEntries(
    institution.contexts.filter((c): c is InstitutionContextEntry => c.zone === "institutional"),
  );
  const inPersonal = !pathname.startsWith("/institution");
  const row = "flex min-h-8 items-center gap-2 rounded-md px-2.5 py-1.5 text-[13px]";
  const active = "bg-[var(--accent)] font-medium text-[var(--foreground)]";
  const idle = "text-foreground/85 hover:bg-background/60";
  if (collapsed) {
    return (
      <nav aria-label={t("Spaces")} className="flex flex-col items-center gap-1 py-1">
        <Link href="/chat" aria-label={t("Personal")} className={`${row} ${inPersonal ? active : idle}`}>
          <User size={15} />
        </Link>
        <Link href="/institution" aria-label={t("Institution")} className={`${row} ${inPersonal ? idle : active}`}>
          <Building2 size={15} />
        </Link>
      </nav>
    );
  }
  return (
    <nav aria-label={t("Spaces")} className="shrink-0 border-b border-[var(--border)] px-2 pb-2 pt-1">
      <Link href="/chat" className={`${row} ${inPersonal ? active : idle}`}>
        <User size={15} />
        <span>{t("Personal")}</span>
      </Link>
      {entries.map((entry) =>
        entry.href ? (
          <Link
            key={entry.id}
            href={entry.href}
            className={`${row} ${pathname.startsWith(entry.href) ? active : idle}`}
          >
            <Building2 size={15} />
            <span className="truncate">{entry.label}</span>
          </Link>
        ) : (
          <div key={entry.id} aria-disabled className={`${row} cursor-not-allowed text-muted-foreground/60`}>
            <Building2 size={15} />
            <span className="truncate">
              {entry.label}
              <span className="block text-[11px]">{t(entry.reason ?? "")}</span>
            </span>
          </div>
        ),
      )}
    </nav>
  );
}
