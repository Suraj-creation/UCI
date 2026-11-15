"use client";

import Link from "next/link";
import Image from "next/image";
import { ArrowLeft, BookOpen, CheckSquare, ChevronRight, ClipboardList, Home, LifeBuoy, LogOut, PenLine, ShieldCheck, Users, Wallet } from "lucide-react";
import { EmptyState } from "./_ui";
import { usePathname, useRouter } from "next/navigation";
import { type ReactNode, useCallback, useEffect, useMemo, useRef } from "react";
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

/** One theme-aware shell for all institution screens; public account pages stay focused. */
export function InstitutionFrame({ children }: { children: ReactNode }) {
  const scrollRoot = useRef<HTMLDivElement>(null);
  const { t } = useTranslation();
  const pathname = usePathname();
  const status = useAuthStatus();
  const perms = useMemo(() => permissionsOf(status.institution), [status.institution]);
  useEffect(() => { if (scrollRoot.current) scrollRoot.current.scrollTop = 0; }, [pathname]);
  const publicPage = PUBLIC.some((p) => pathname.startsWith(p));
  const brand = <Link href="/institution" className="flex min-h-11 items-center gap-2.5 text-lg font-semibold tracking-tight">
    <Image src="/favicon.svg" width={28} height={28} alt="" />{"AVEN"}
  </Link>;
  if (publicPage) return <div ref={scrollRoot} className="h-dvh overflow-y-auto bg-background px-5 py-8 text-foreground sm:py-12">
    <div className="mx-auto max-w-md">{brand}<p className="mb-10 mt-2 text-sm text-muted-foreground">{t("Your institution workspace")}</p>
      <main id="institution-content">{children}</main>
      <p className="mt-6 text-sm leading-relaxed text-muted-foreground">{t("New here? Use the invitation link sent by your institution.")}</p>
    </div>
  </div>;
  const links = [
    { href: "/institution", label: perms.has("dashboard.read") ? t("Overview") : t("Your cohorts"), icon: Home, show: true },
    { href: "/institution/get-started", label: t("Get started"), icon: LifeBuoy, show: perms.has("config.read") },
    { href: "/institution/studio", label: t("Institution studio"), icon: PenLine, show: perms.has("config.write") },
    { href: "/institution/people", label: t("People"), icon: Users, show: perms.has("people.read") && perms.has("people.import") },
    { href: "/institution/releases", label: t("Programme changes"), icon: BookOpen, show: perms.has("config.read") },
    { href: "/institution/readiness", label: t("Launch readiness"), icon: CheckSquare, show: perms.has("config.read") },
    { href: "/institution/usage", label: t("Usage"), icon: Wallet, show: perms.has("usage.read") },
    { href: "/institution/access-requests", label: t("Access requests"), icon: ClipboardList, show: perms.has("conversation.break_glass.request") },
    { href: "/institution/privacy", label: t("Privacy"), icon: ShieldCheck, show: true },
  ].filter((l) => l.show);
  const active = links.find((l) => l.href === pathname) ?? links.find((l) => l.href !== "/institution" && pathname.startsWith(l.href + "/"));
  const org = status.institution?.contexts.find((c) => c.zone === "institutional");
  const orgName = org?.zone === "institutional" ? org.org_display_name : t("Institution");
  const title = active?.label ?? (pathname.includes("/learn/") ? t("Your cohort") : pathname.includes("/runs/") ? t("Cohort") : t("Programme"));
  return <div ref={scrollRoot} className="h-dvh overflow-y-auto bg-background text-foreground lg:grid lg:grid-cols-[224px_minmax(0,1fr)]">
    <a href="#institution-content" className="sr-only z-50 rounded-lg bg-card p-3 focus:not-sr-only focus:fixed focus:left-4 focus:top-4">{t("Skip to content")}</a>
    <aside className="border-b border-border bg-secondary/40 lg:sticky lg:top-0 lg:flex lg:h-screen lg:flex-col lg:border-b-0 lg:border-r">
      <div className="px-5 pb-3 pt-5 lg:px-6 lg:pb-6 lg:pt-7">{brand}
        <p className="mt-3 truncate text-sm font-medium" title={orgName}>{orgName}</p>
      </div>
      <nav aria-label={t("Institution")} className="flex gap-1 overflow-x-auto px-3 pb-3 lg:flex-col lg:overflow-visible lg:px-3">
        {links.map(({ href, label, icon: Icon }) => <Link key={href} href={href} aria-current={pathname === href || (href !== "/institution" && pathname.startsWith(href + "/")) ? "page" : undefined}
          className={`flex min-h-11 shrink-0 items-center gap-3 rounded-lg px-3 text-sm transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring ${active?.href === href ? "bg-accent font-medium text-foreground" : "text-muted-foreground hover:bg-muted hover:text-foreground"}`}>
          <Icon className="h-4 w-4 shrink-0" aria-hidden />{label}
        </Link>)}
      </nav>
      <div className="hidden border-t border-border px-5 py-5 lg:mt-auto lg:block">
        <p className="truncate text-sm font-medium">{status.institution?.person.display_name || status.institution?.person.email}</p>
        <Link href="/chat" className="mt-3 flex min-h-11 items-center gap-2 text-sm text-muted-foreground hover:text-foreground"><ArrowLeft className="h-4 w-4" aria-hidden />{t("Personal space")}</Link>
      </div>
    </aside>
    <div className="min-w-0">
      <header className="flex min-h-16 items-center justify-between gap-4 border-b border-border px-5 sm:px-8 lg:px-10">
        <div className="flex min-w-0 items-center gap-2 text-sm text-muted-foreground"><span className="truncate">{t("Institution")}</span><ChevronRight className="h-3 w-3 shrink-0" aria-hidden /><span className="truncate text-foreground">{title}</span></div>
        <button type="button" className="inline-flex min-h-11 shrink-0 items-center gap-2 rounded-lg px-2 text-sm text-muted-foreground hover:bg-muted hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
          onClick={() => void logout().then(() => window.location.assign("/institution/login"))}><LogOut className="h-4 w-4" aria-hidden />{t("Sign out")}</button>
      </header>
      <main id="institution-content" className="mx-auto max-w-7xl px-5 py-7 sm:px-8 lg:px-10 lg:py-9">
        <div className="mb-7 flex items-center justify-between gap-4"><h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
          <Link href="/chat" className="text-sm text-muted-foreground underline-offset-4 hover:underline lg:hidden">{t("Personal space")}</Link>
        </div>
        {children}
      </main>
    </div>
  </div>;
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
  const { t } = useTranslation();
  if (!rows.length) return <EmptyState title={t("Nothing to show yet")}>{t("Records will appear here as your institution starts using this area.")}</EmptyState>;
  return (
    <div className="max-w-full overflow-x-auto">
      <table className="w-full min-w-[32rem] border-collapse text-sm">
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr>
            {head.map((h, i) => (
              <th key={i} scope="col" className="border-b border-[var(--border)] px-3 py-3 text-left font-semibold">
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
                  <th key={j} scope="row" className="px-3 py-3 text-left font-normal">{cell}</th>
                ) : (
                  <td key={j} className="px-3 py-3">{cell}</td>
                ),
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
