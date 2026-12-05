"use client";

import { lazy, Suspense, useEffect, useState } from "react";
import { Loader2 } from "lucide-react";
import { useTranslation } from "react-i18next";
import { FeaturePage, PageHeader } from "@/components/layout/FeaturePage";
import { listCoWriterDocuments, type CoWriterDocumentSummary } from "@/lib/co-writer-api";

const CoWriterShelf = lazy(() => import("./CoWriterShelf"));

function LoadingDrafts() {
  const { t } = useTranslation();
  return (
    <>
      <PageHeader title={t("Co-Writer")} description={t("Manage your markdown drafts and projects.")} />
      <div className="flex items-center justify-center gap-2 py-20 text-[12.5px] text-[var(--muted-foreground)]">
        <Loader2 size={16} className="animate-spin" />
        {t("Loading drafts…")}
      </div>
    </>
  );
}

export default function CoWriterHomePage() {
  const [shelf, setShelf] = useState<{ documents: CoWriterDocumentSummary[]; error: string } | null>(null);

  useEffect(() => {
    let current = true;
    void listCoWriterDocuments().then(
      documents => { if (current) setShelf({ documents, error: "" }); },
      error => {
        if (current) {
          setShelf({ documents: [], error: error instanceof Error ? error.message : String(error) });
        }
      },
    );
    return () => { current = false; };
  }, []);

  return (
    <FeaturePage>
      {shelf ? (
        <Suspense fallback={<LoadingDrafts />}>
          <CoWriterShelf initialDocuments={shelf.documents} initialError={shelf.error} />
        </Suspense>
      ) : <LoadingDrafts />}
    </FeaturePage>
  );
}
