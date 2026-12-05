# Web components-chat-preview

## Overview

File preview routing and drawer with image/SVG/PDF/Office/Markdown/text/video/spreadsheet previewers; per-source hooks own loading and cleanup.

## Key files

This contract owns 15 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/components/chat/preview/FilePreviewDrawer.tsx` | `FilePreviewDrawer` |
| `web/components/chat/preview/previewerFor.ts` | `PreviewKind`, `FilePreviewSource`, `previewKindFor`, `resolveSourceUrl` |
| `web/components/chat/preview/previewers/DocxPreview.tsx` | `DocxPreview` |
| `web/components/chat/preview/previewers/FallbackPreview.tsx` | `FallbackPreview` |
| `web/components/chat/preview/previewers/ImagePreview.tsx` | `ImagePreview` |
| `web/components/chat/preview/previewers/MarkdownPreview.tsx` | `MarkdownPreview` |
| `web/components/chat/preview/previewers/OfficePdfPreview.tsx` | `OfficePdfPreview` |
| `web/components/chat/preview/previewers/OfficeTextPreview.tsx` | `OfficeTextPreview` |
| `web/components/chat/preview/previewers/PdfPreview.tsx` | `PdfPreview` |
| `web/components/chat/preview/previewers/SvgPreview.tsx` | `SvgPreview` |
| `web/components/chat/preview/previewers/TextPreview.tsx` | `TextPreview` |
| `web/components/chat/preview/previewers/VideoPreview.tsx` | `VideoPreview` |
| `web/components/chat/preview/previewers/XlsxPreview.tsx` | `XlsxPreview` |
| `web/components/chat/preview/previewers/useBinarySource.ts` | `BinarySourceState`, `useBinarySource` |
| `web/components/chat/preview/previewers/useTextSource.ts` | `TextSourceState`, `useTextSource` |

## Interface

- web/components/chat/preview/FilePreviewDrawer.tsx: `[web/components/chat/preview/FilePreviewDrawer.tsx:FilePreviewDrawer]` (default export) — `FilePreviewDrawer({ open, source, onClose, onReady }: FilePreviewDrawerProps)`. Optional `onReady` fires after the parked shell can paint.
- web/components/chat/preview/previewerFor.ts: `[web/components/chat/preview/previewerFor.ts:PreviewKind]`; `[web/components/chat/preview/previewerFor.ts:FilePreviewSource]`; `[web/components/chat/preview/previewerFor.ts:previewKindFor]` — `previewKindFor(source: FilePreviewSource): PreviewKind`; `[web/components/chat/preview/previewerFor.ts:resolveSourceUrl]` — `resolveSourceUrl(source: FilePreviewSource, apiUrl: (path: string) => string): string | null`.
- web/components/chat/preview/previewers/DocxPreview.tsx: `[web/components/chat/preview/previewers/DocxPreview.tsx:DocxPreview]` (default export) — `DocxPreview({ url }: { url: string })`.
- web/components/chat/preview/previewers/FallbackPreview.tsx: `[web/components/chat/preview/previewers/FallbackPreview.tsx:FallbackPreview]` (default export) — `FallbackPreview({ filename, url, reason, }: { filename: string; url: string | null; reason?: "legacy" | "unsupported"; })`.
- web/components/chat/preview/previewers/ImagePreview.tsx: `[web/components/chat/preview/previewers/ImagePreview.tsx:ImagePreview]` (default export) — `ImagePreview({ url, filename, }: { url: string; filename: string; })`.
- web/components/chat/preview/previewers/MarkdownPreview.tsx: `[web/components/chat/preview/previewers/MarkdownPreview.tsx:MarkdownPreview]` (default export) — `MarkdownPreview({ url }: { url: string })`.
- web/components/chat/preview/previewers/OfficePdfPreview.tsx: `[web/components/chat/preview/previewers/OfficePdfPreview.tsx:OfficePdfPreview]` (default export) — `OfficePdfPreview({ url, filename, fallback, }: { url: string; filename: string; fallback: ReactNode; })`.
- web/components/chat/preview/previewers/OfficeTextPreview.tsx: `[web/components/chat/preview/previewers/OfficeTextPreview.tsx:OfficeTextPreview]` (default export) — `OfficeTextPreview({ filename, extractedText, extractedTextUrl, url, }: { filename: string; extractedText: string | undefined; extractedTextUrl?: string | null; url: string | null; })`.
- web/components/chat/preview/previewers/PdfPreview.tsx: `[web/components/chat/preview/previewers/PdfPreview.tsx:PdfPreview]` (default export) — `PdfPreview({ url, filename, }: { url: string; filename: FilePreviewSource["filename"]; })`.
- web/components/chat/preview/previewers/SvgPreview.tsx: `[web/components/chat/preview/previewers/SvgPreview.tsx:SvgPreview]` (default export) — `SvgPreview({ url, filename, }: { url: string; filename: string; })`.
- web/components/chat/preview/previewers/TextPreview.tsx: `[web/components/chat/preview/previewers/TextPreview.tsx:TextPreview]` (default export) — `TextPreview({ url, filename, }: { url: string; filename: string; })`.
- web/components/chat/preview/previewers/VideoPreview.tsx: `[web/components/chat/preview/previewers/VideoPreview.tsx:VideoPreview]` (default export) — `VideoPreview({ url, filename, }: { url: string; filename: string; })`.
- web/components/chat/preview/previewers/XlsxPreview.tsx: `[web/components/chat/preview/previewers/XlsxPreview.tsx:XlsxPreview]` (default export) — `XlsxPreview({ url }: { url: string })`.
- web/components/chat/preview/previewers/useBinarySource.ts: `[web/components/chat/preview/previewers/useBinarySource.ts:BinarySourceState]`; `[web/components/chat/preview/previewers/useBinarySource.ts:useBinarySource]` — `useBinarySource(url: string | null, objectMimeType?: string): BinarySourceState`.
- web/components/chat/preview/previewers/useTextSource.ts: `[web/components/chat/preview/previewers/useTextSource.ts:TextSourceState]`; `[web/components/chat/preview/previewers/useTextSource.ts:useTextSource]` — `useTextSource(url: string | null, fallbackText?: string): TextSourceState`.

## Depends on / used by

External imports: `lucide-react`, `next/dynamic`, `next/navigation`, `react`, `react-i18next`.
Cross-contract implementation dependencies: `web/components/common/MarkdownRenderer.tsx`, `web/lib/api.ts`, `web/lib/code-languages.ts`, `web/lib/doc-attachments.ts`, `web/lib/learning-routes.ts`, `web/lib/reading-api.ts`, `web/lib/reading-workspace-api.ts`, `web/lib/workspace-scope.ts`, `web/shared/ui/Tooltip.tsx`.
Observed direct importers: `web/components/chat/home/MasterySourcePresentation.tsx`, `web/components/chat/home/SessionViewerPanel.tsx`, `web/components/knowledge/KbFilePreview.tsx`, `web/components/knowledge/KbFilesTab.tsx`, `web/features/chat/components/ChatWorkspace.tsx`.

## Invariants

- `[web/components/chat/preview/previewerFor.ts:previewKindFor]` tests PDF/SVG/image/video/Markdown/Office before code/plain text and fallback; MIME can compensate for missing extension. `[web/components/chat/preview/previewerFor.ts:resolveSourceUrl]` prefers supplied URL, then base64+MIME, otherwise null.
- `[web/components/chat/preview/previewers/useBinarySource.ts:useBinarySource]` checks the response content-length against25MiB before allocating, ignores aborted/superseded results and revokes created object URLs on cleanup. It does not assert a post-download byte-size guard.
- `[web/components/chat/preview/previewers/useTextSource.ts:useTextSource]` accepts inline fallback text when URL is absent; fetched response length is checked against8MiB and stale request ids cannot replace current state. The implementation performs one fetch (its comment mentioning HEAD is not a separate HEAD request).

- `[web/components/chat/preview/FilePreviewDrawer.tsx:FilePreviewDrawer]` has an explicit failure branch: `throw new Error(t("The attachment could not be downloaded."));`.
- `[web/components/chat/preview/previewers/OfficePdfPreview.tsx:OfficePdfPreview]` has an explicit failure branch: `throw new Error("Office source unavailable");`.
- `[web/components/chat/preview/previewers/OfficePdfPreview.tsx:OfficePdfPreview]` has an explicit failure branch: `throw new Error("Office source too large");`.
- `[web/components/chat/preview/previewers/OfficePdfPreview.tsx:OfficePdfPreview]` has an explicit failure branch: `throw new Error("Office source is not local");`.
- `[web/components/chat/preview/previewers/OfficePdfPreview.tsx:OfficePdfPreview]` has an explicit failure branch: `throw new Error("Office conversion unavailable");`.
- `[web/components/chat/preview/previewers/OfficePdfPreview.tsx:OfficePdfPreview]` has an explicit failure branch: `throw new Error("Office conversion returned an empty PDF");`.
- `[web/components/chat/preview/previewers/useBinarySource.ts:useBinarySource]` has an explicit failure branch: `throw new Error('HTTP ${res.status}');`.
- `[web/components/chat/preview/previewers/useBinarySource.ts:useBinarySource]` has an explicit failure branch: `throw new Error( "File is too large to preview. Use the Download button.", );`.
- `[web/components/chat/preview/previewers/useTextSource.ts:useTextSource]` has an explicit failure branch: `throw new Error('HTTP ${res.status}');`.
- `[web/components/chat/preview/previewers/useTextSource.ts:useTextSource]` has an explicit failure branch: `throw new Error( "File is too large to preview as text. Use the Download button.", );`.

## Side Effects

- Chat loads the drawer on the first pending-attachment preview request. The host waits for the closed shell and opens it in the same render that resizes the chat column. Escape can clear an opening request, and the loaded drawer continues to focus Close and handle Escape while visible. The shell stays mounted after first use and retains its header and preview during the 300 ms exit.

- Preview hooks fetch through apiFetch with AbortController, hold loading/ready/error state, abort on URL change/unmount, and binary preview optionally creates/revokes Blob URLs. Browser image/video/document renderers load the resolved URLs.


- `web/components/chat/preview/FilePreviewDrawer.tsx`: explicit calls to `setTimeout`, `requestAnimationFrame`, `cancelAnimationFrame`, `document.addEventListener`, `document.removeEventListener`, `fetch`, `apiFetch`, `router.push`.
- `web/components/chat/preview/previewers/DocxPreview.tsx`: explicit calls to `cancelAnimationFrame`, `requestAnimationFrame`.
- `web/components/chat/preview/previewers/OfficePdfPreview.tsx`: explicit calls to `apiFetch`, `URL.createObjectURL`, `URL.revokeObjectURL`.
- `web/components/chat/preview/previewers/useBinarySource.ts`: explicit calls to `apiFetch`, `URL.createObjectURL`, `URL.revokeObjectURL`.
- `web/components/chat/preview/previewers/useTextSource.ts`: explicit calls to `apiFetch`.

## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.

