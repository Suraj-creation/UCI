# Web components-ui

## Overview

Compatibility button facade and confirmation dialog over shared UI primitives.

## Key files

This contract owns 2 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/components/ui/Button.tsx` | Re-export facade |
| `web/components/ui/ConfirmDialog.tsx` | `ConfirmDialog` |

## Interface

- `web/components/ui/Button.tsx` forwards `export { Button as default, Button } from "@/shared/ui/Button";`; `export type {
   ButtonProps,
   ButtonSize,
   ButtonVariant,
 } from "@/shared/ui/Button";`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/shared/ui/Button.tsx:Button]`, `[web/shared/ui/Button.tsx:ButtonProps]`, `[web/shared/ui/Button.tsx:ButtonSize]`, `[web/shared/ui/Button.tsx:ButtonVariant]`.
- web/components/ui/ConfirmDialog.tsx: `[web/components/ui/ConfirmDialog.tsx:ConfirmDialog]` — `ConfirmDialog({ open, title, children, confirmLabel, cancelLabel, tone = "default", busy = false, busyLabel, onConfirm, onCancel, }: ConfirmDialogProps)`.

## Depends on / used by

External imports: `lucide-react`, `react`, `react-i18next`.
Cross-contract implementation dependencies: `web/shared/ui/Button.tsx` through the Button re-export facade; ConfirmDialog has no upward UI implementation dependency.
Observed direct importers: `web/app/(admin)/admin/users/page.tsx`, `web/app/(utility)/courses/[courseId]/page.tsx`, `web/components/notebook/NotebookConsole.tsx`, `web/components/notebook/NotebookRecordRow.tsx`, `web/components/settings/CodexOAuthCard.tsx`, `web/components/settings/ServiceConfigEditor.tsx`, `web/components/space/ImportWizard.tsx`, `web/components/space/ScopeEditorModal.tsx`, `web/features/multi-user/components/GuardianRelationshipsEditor.tsx`, `web/features/settings/sections/AboutSettingsSection.tsx`, `web/features/settings/sections/GuardianSettingsSection.tsx`.

## Invariants

- `[web/components/ui/ConfirmDialog.tsx:ConfirmDialog]` renders nothing when closed, sets alertdialog/aria-modal, auto-focuses Cancel, and disables cancellation/confirmation controls while busy. Escape/backdrop cancel only when not busy; inner clicks stop propagation.


## Side Effects

- ConfirmDialog owns a keydown listener only while open and invokes caller onConfirm/onCancel; it performs no deletion/network write itself. Button is a compatibility re-export of the canonical shared primitive.


- `web/components/ui/ConfirmDialog.tsx`: explicit calls to `window.addEventListener`, `window.removeEventListener`.

## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.

