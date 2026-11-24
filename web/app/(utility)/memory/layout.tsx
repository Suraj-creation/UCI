// Workbench breakpoints follow the content width after the AppShell sidebar.
export default function MemoryLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <main className="flex h-full min-h-0 flex-col bg-[var(--background)] [container:memory-workbench/inline-size]">
      {children}
    </main>
  );
}
