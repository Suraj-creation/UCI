"use client";

import type { ReactNode } from "react";

export function Card({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="rounded-xl border border-[var(--border)] bg-[var(--card)] p-6 shadow-sm">
      <h1 className="mb-4 text-xl font-semibold">{title}</h1>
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
}: {
  label: string;
  type?: string;
  value: string;
  onChange: (value: string) => void;
  autoComplete?: string;
}) {
  return (
    <label className="mb-3 block text-sm">
      <span className="mb-1 block text-[var(--muted-foreground)]">{label}</span>
      <input
        className="w-full rounded-md border border-[var(--border)] bg-[var(--background)] px-3 py-2"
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
}: {
  children: ReactNode;
  onClick: () => void;
  disabled?: boolean;
  tone?: "primary" | "secondary";
}) {
  const style =
    tone === "primary"
      ? "bg-[var(--primary)] text-[var(--primary-foreground)]"
      : "border border-[var(--border)] bg-transparent";
  return (
    <button
      type="button"
      className={`rounded-md px-4 py-2 text-sm font-medium disabled:opacity-50 ${style}`}
      onClick={onClick}
      disabled={disabled}
    >
      {children}
    </button>
  );
}

export function Notice({ kind, children }: { kind: "error" | "ok"; children: ReactNode }) {
  if (!children) return null;
  const color = kind === "error" ? "text-red-600" : "text-green-700";
  return (
    <p role={kind === "error" ? "alert" : "status"} className={`mt-3 text-sm ${color}`}>
      {children}
    </p>
  );
}
