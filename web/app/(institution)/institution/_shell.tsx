"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { type ReactNode, useCallback, useEffect, useMemo } from "react";
import { useTranslation } from "react-i18next";

import { useAuthStatus } from "@/hooks/useAuthStatus";
import { logout } from "@/lib/auth";
import { InstitutionApiError, type ConversationMessage, type InstitutionMe } from "@/lib/institution-api";

const PUBLIC = ["/institution/login", "/institution/invite", "/institution/verify", "/institution/reset"];

/** Every permission the caller holds through any active membership (UI shaping only, F10). */
export function permissionsOf(me: InstitutionMe | null): Set<string> {
  return new Set(Object.values(me?.permissions ?? {}).flat());
}

/** Signed-in institutional Person, or a redirect to ``/institution/login``. */
export function useInstitution(): { me: InstitutionMe | null; loading: boolean; can: (p: string) => boolean } {
  const status = useAuthStatus();
  const router = useRouter();
  const pathname = usePathname();
  useEffect(() => {
    if (status.loading) return;
    if (!status.authenticated || !status.institution) {
      router.replace(`/institution/login?next=${encodeURIComponent(pathname)}`);
    }
  }, [status.loading, status.authenticated, status.institution, router, pathname]);
  const perms = useMemo(() => permissionsOf(status.institution), [status.institution]);
  const can = useCallback((p: string) => perms.has(p), [perms]);
  return { me: status.institution, loading: status.loading, can };
}

export function errorText(t: (key: string) => string, err: unknown): string {
  if (err instanceof InstitutionApiError) return err.message;
  return t("Something went wrong. Try again.");
}

/** Header for signed-in institution pages; hidden on sign-in and invitation pages. */
export function InstitutionHeader() {
  const { t } = useTranslation();
  const pathname = usePathname();
  const status = useAuthStatus();
  const perms = useMemo(() => permissionsOf(status.institution), [status.institution]);
  if (PUBLIC.some((p) => pathname.startsWith(p)) || !status.institution) return null;
  const links: [string, string, boolean][] = [
    ["/institution", t("Overview"), perms.has("dashboard.read")],
    ["/institution/people", t("People"), perms.has("people.read") && perms.has("people.import")],
    ["/institution/releases", t("Releases"), perms.has("config.read")],
    ["/institution/readiness", t("Readiness"), perms.has("config.read")],
    ["/institution/usage", t("Usage"), perms.has("usage.read")],
    ["/institution/access-requests", t("Access requests"), perms.has("conversation.break_glass.request")],
    ["/institution/privacy", t("Privacy"), true],
  ];
  return (
    <header className="mb-6 flex flex-wrap items-center gap-x-4 gap-y-2 border-b border-[var(--border)] pb-3 text-sm">
      <Link href="/chat" className="font-medium underline-offset-4 hover:underline">
        {t("Personal space")}
      </Link>
      <nav aria-label={t("Institution")} className="flex flex-wrap gap-x-4 gap-y-1">
        {links.filter(([, , show]) => show).map(([href, label]) => (
          <Link
            key={href}
            href={href}
            aria-current={pathname === href ? "page" : undefined}
            className={pathname === href ? "font-semibold" : "text-[var(--muted-foreground)] hover:underline"}
          >
            {label}
          </Link>
        ))}
      </nav>
      <button
        type="button"
        className="ml-auto text-[var(--muted-foreground)] hover:underline"
        onClick={() => void logout().then(() => (window.location.href = "/institution/login"))}
      >
        {t("Sign out")}
      </button>
    </header>
  );
}

/**
 * Transcripts render as plain text: no HTML, no Markdown, no diagrams (F6, F15).
 * Learner-steerable model output must stay inert in privileged views.
 */
export function Transcript({ messages }: { messages: ConversationMessage[] }) {
  const { t } = useTranslation();
  return (
    <ol className="space-y-3" aria-label={t("Conversation")}>
      {messages.map((m) => (
        <li key={m.id} className="rounded-md border border-[var(--border)] p-3">
          <p className="mb-1 text-xs font-semibold text-[var(--muted-foreground)]">
            {m.role === "user" ? t("Learner") : t("Tutor")}
          </p>
          <p className="whitespace-pre-wrap break-words text-sm">{m.content}</p>
        </li>
      ))}
    </ol>
  );
}

export function Table({ caption, head, rows }: { caption: string; head: string[]; rows: ReactNode[][] }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[32rem] border-collapse text-sm">
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr>
            {head.map((h) => (
              <th key={h} scope="col" className="border-b border-[var(--border)] px-2 py-1.5 text-left font-semibold">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((cells, i) => (
            <tr key={i} className="border-b border-[var(--border)] last:border-0">
              {cells.map((cell, j) =>
                j === 0 ? (
                  <th key={j} scope="row" className="px-2 py-1.5 text-left font-normal">{cell}</th>
                ) : (
                  <td key={j} className="px-2 py-1.5">{cell}</td>
                ),
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
