import { InstitutionHeader } from "./institution/_shell";

export default function InstitutionLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen bg-[var(--background)] text-[var(--foreground)]">
      <main className="mx-auto w-full max-w-5xl px-4 py-8">
        <InstitutionHeader />
        {children}
      </main>
    </div>
  );
}
