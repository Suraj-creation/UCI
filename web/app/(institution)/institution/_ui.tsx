"use client";

import type { InputHTMLAttributes, ReactNode } from "react";
import Link from "next/link";
import { useTranslation } from "react-i18next";
import { ArrowRight, Inbox } from "lucide-react";
import { Button as SharedButton, type ButtonProps } from "@/shared/ui/Button";

export function Card({ title, children, description, action, level = 2 }: { level?: 1 | 2; title: string; children: ReactNode; description?: string; action?: ReactNode }) {
  const Heading = level === 1 ? "h1" : "h2";
  return (
    <section className="min-w-0 rounded-xl border border-border bg-card p-5 sm:p-6">
      <div className="mb-5 flex flex-wrap items-start justify-between gap-3">
        <div><Heading className={level === 1 ? "text-2xl font-semibold tracking-tight" : "text-base font-semibold tracking-tight"}>{title}</Heading>
          {description && <p className="mt-1 max-w-prose text-sm leading-relaxed text-muted-foreground">{description}</p>}
        </div>
        {action}
      </div>
      {children}
    </section>
  );
}

export function Field({
  label,
  type = "text",
  value,
  onChange,
  autoComplete,
  ...props
}: {
  label: string;
  type?: string;
  value: string;
  onChange: (value: string) => void;
  autoComplete?: string;
} & Omit<InputHTMLAttributes<HTMLInputElement>, "value" | "onChange">) {
  return (
    <label className="mb-3 block text-sm">
      <span className="mb-1 block text-[var(--muted-foreground)]">{label}</span>
      <input
        {...props}
        className="min-h-11 w-full rounded-lg border border-input bg-background px-3 py-2 text-foreground placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
        type={type}
        value={value}
        autoComplete={autoComplete}
        onChange={(event) => onChange(event.target.value)}
      />
    </label>
  );
}

export function Button({
  children,
  onClick,
  disabled,
  tone = "primary",
  ...props
}: {
  children: ReactNode;
  onClick?: ButtonProps["onClick"];
  disabled?: boolean;
  tone?: "primary" | "secondary";
} & Omit<ButtonProps, "variant">) {
  return (
    <SharedButton
      {...props}
      variant={tone}
      className="min-h-11"
      onClick={onClick}
      disabled={disabled}
    >
      {children}
    </SharedButton>
  );
}

export function Notice({ kind, children }: { kind: "error" | "ok"; children: ReactNode }) {
  if (!children) return null;
  const color = kind === "error" ? "border-destructive/30 text-destructive" : "border-border text-foreground";
  return (
    <p role={kind === "error" ? "alert" : "status"} className={`my-3 rounded-lg border px-4 py-3 text-sm leading-relaxed ${color}`}>
      {children}
    </p>
  );
}

export function ActionLink({ href, children }: { href: string; children: ReactNode }) {
  return <Link href={href} className="inline-flex min-h-11 items-center gap-2 rounded-lg text-sm font-medium text-primary underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring">
    {children}<ArrowRight className="h-4 w-4 shrink-0" aria-hidden />
  </Link>;
}

export function EmptyState({ title, children, action }: { title: string; children: ReactNode; action?: ReactNode }) {
  return <div className="py-6">
    <Inbox className="mb-3 h-6 w-6 text-muted-foreground" aria-hidden />
    <h3 className="text-sm font-medium">{title}</h3>
    <p className="mt-2 max-w-prose text-sm leading-relaxed text-muted-foreground">{children}</p>
    {action && <div className="mt-3">{action}</div>}
  </div>;
}

export function LoadingState() {
  const { t } = useTranslation();
  return <div role="status" className="space-y-4 py-8"><span className="text-sm text-muted-foreground">{t("Loading institution...")}</span>
    <div className="h-3 w-2/3 rounded bg-muted" /><div className="h-3 w-1/3 rounded bg-muted" />
  </div>;
}
