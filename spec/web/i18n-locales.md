# Web i18n-locales

## Overview

Language normalization, lazy locale loading and React i18next bridge, with shipped language dictionaries and English key baseline.

## Key files

This contract owns 21 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/i18n/I18nClientBridge.tsx` | `I18nClientBridge` |
| `web/i18n/I18nProvider.tsx` | `I18nProvider` |
| `web/i18n/index.ts` | Re-export facade |
| `web/i18n/init.ts` | `initI18n`, `ensureLanguage` |
| `web/i18n/languages.ts` | `APP_LANGUAGES`, `AppLanguage`, `isAppLanguage`, `normalizeLanguage` |
| `web/locales/de/app.json` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/locales/de/common.json` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/locales/de/handoff.json` | Lazy planning-handoff strings (50 flat `responsibilitiesHandoff.*` keys); no JS/TS export declaration |
| `web/locales/en/app.json` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/locales/en/common.json` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/locales/en/handoff.json` | Lazy planning-handoff strings (50 flat `responsibilitiesHandoff.*` keys); no JS/TS export declaration |
| `web/locales/fr/app.json` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/locales/fr/common.json` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/locales/fr/handoff.json` | Lazy planning-handoff strings (50 flat `responsibilitiesHandoff.*` keys); no JS/TS export declaration |
| `web/locales/pl/app.json` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/locales/pl/handoff.json` | Lazy planning-handoff strings (50 flat `responsibilitiesHandoff.*` keys); no JS/TS export declaration |
| `web/locales/uk/app.json` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/locales/uk/handoff.json` | Lazy planning-handoff strings (50 flat `responsibilitiesHandoff.*` keys); no JS/TS export declaration |
| `web/locales/zh/app.json` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/locales/zh/common.json` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/locales/zh/handoff.json` | Lazy planning-handoff strings (50 flat `responsibilitiesHandoff.*` keys); no JS/TS export declaration |

## Interface

- web/i18n/I18nClientBridge.tsx: `[web/i18n/I18nClientBridge.tsx:I18nClientBridge]` — `I18nClientBridge({ children }: { children: React.ReactNode })`.
- web/i18n/I18nProvider.tsx: `[web/i18n/I18nProvider.tsx:I18nProvider]` — `I18nProvider({ language, enabled = true, children, }: { language: AppLanguage | string; enabled?: boolean; children: React.ReactNode; })`.
- `web/i18n/index.ts` forwards `export { I18nProvider } from "./I18nProvider";`; `export { I18nClientBridge } from "./I18nClientBridge";`; `export { initI18n, normalizeLanguage } from "./init";`; `export type { AppLanguage } from "./init";`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/i18n/I18nProvider.tsx:I18nProvider]`, `[web/i18n/I18nClientBridge.tsx:I18nClientBridge]`, `[web/i18n/init.ts:initI18n]`, `[web/i18n/languages.ts:normalizeLanguage]`, `[web/i18n/languages.ts:AppLanguage]`.
- web/i18n/init.ts: `[web/i18n/init.ts:initI18n]` — `initI18n(language?: unknown)`; `[web/i18n/init.ts:ensureLanguage]` — `ensureLanguage(language: AppLanguage)`.
- `web/i18n/init.ts` forwards `export { APP_LANGUAGES, isAppLanguage, normalizeLanguage } from "./languages";`; `export type { AppLanguage } from "./languages";`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/i18n/languages.ts:APP_LANGUAGES]`, `[web/i18n/languages.ts:isAppLanguage]`, `[web/i18n/languages.ts:normalizeLanguage]`, `[web/i18n/languages.ts:AppLanguage]`.
- web/i18n/languages.ts: `[web/i18n/languages.ts:APP_LANGUAGES]`; `[web/i18n/languages.ts:AppLanguage]`; `[web/i18n/languages.ts:isAppLanguage]` — `isAppLanguage(value: unknown): value is AppLanguage`; `[web/i18n/languages.ts:normalizeLanguage]` — `normalizeLanguage(value: unknown): AppLanguage`.

### Lesson experience strings (PR1, owner decision OD8)

Three new keys are added to en, zh, de and pl:
- "The passage this was about is no longer in the lesson."
- "This passage is on another version of the conversation."
- "Not checked against the source on this storage backend."

fr and uk are deferred and fall back to English, within their audit floors.

### Lesson experience strings (PR2)

Four more keys are added to en, zh, de and pl: "Available when this part finishes", "Explore this part", "Lesson mode" and "Explore replies part by part". fr and uk fall back to English.

## Depends on / used by

External imports: `i18next`, `react`, `react-i18next`.
Cross-contract implementation dependencies: `web/context/AppShellContext.tsx`.
Observed direct importers: `web/app/layout.tsx`, `web/components/settings/ModelCards.tsx`, `web/components/settings/ServiceConfigEditor.tsx`, `web/components/settings/SettingsOverview.tsx`, `web/components/settings/shared.tsx`, `web/context/AppShellContext.tsx`, `web/context/app-shell-storage.ts`, `web/features/settings/store/SettingsStore.tsx`, `web/hooks/useSetupSync.ts`, `web/lib/datetime.ts`, `web/lib/tool-availability.ts`.

## Invariants

- `[web/i18n/languages.ts:APP_LANGUAGES]` offers en/zh/fr/de/uk/pl; `[web/i18n/languages.ts:normalizeLanguage]` maps supported names/region prefixes to those codes and otherwise English.
- `[web/i18n/init.ts:initI18n]` initializes once, eagerly loads English, sets fallback English, one `app` namespace, disabled key separator/interpolation escaping, and disallows null/empty translations.
- `[web/i18n/init.ts:ensureLanguage]` dynamically loads the five non-English app bundles only when missing. `[web/i18n/I18nProvider.tsx:I18nProvider]` waits for the requested bundle/language, ignores cancelled completion and synchronizes document language before rendering children.


## Side Effects

- `[web/i18n/I18nProvider.tsx:I18nProvider]` changes the global i18next language/resource store and assigns document.documentElement.lang after a noncancelled bundle load. `[web/i18n/init.ts:initI18n]` initializes the singleton at the provider module boundary; dynamic bundle imports are asynchronous.


## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.


## Slice 1 implementation delta — 2026-11-12

The preceding source snapshot and historical claims remain unchanged. This dated addition describes the reviewed tracking slice; final whole-slice review is pending.

All six existing locale catalogs en/zh/de/pl/fr/uk receive 69 responsibility keys with identical placeholders (including {{version}}/{{title}}); EN/ZH match frozen supplied values, DE/PL/FR/UK are translated, German uses established informal address. Existing expiry/inspection labels and locale-aware absolute times are reused. No loader/fallback policy changed. Six-locale rendered accessible review names, history/control/recovery strings and parity/audit pass; broader fallback output remains disclosed rather than implying full unrelated catalog translation. [Tests](tests.md).


## November 12, 2026 correction to the initial Slice 1 evidence

The four new lifecycle keys are `criteriaGroup`, `criterion`, `addCriterion` and `removeCriterion`, all under `responsibilities.`. The latter numbered criterion and removal labels interpolate `{{number}}`. Each of the six catalogs now exposes 73 lifecycle entries. The original 69-entry contract and every preexisting catalog value are preserved.


## Slice 2 implementation delta — 2026-11-15

The preceding text and corrections remain unchanged. This dated addition describes the handoff keys; the independent implementation review and results record are still being completed.

All six catalogs (en/zh/de/pl/fr/uk) gain 50 identical-key entries for the planning-handoff section. The keys are flat strings in each `app.json` under the prefix `responsibilitiesHandoff.` (for example `responsibilitiesHandoff.handoffTitle`), not under `responsibilities.`: a recorded deviation from the plan, which had named the existing `responsibilities` object. The 73 lifecycle entries and every earlier value are unchanged. Placeholders (`{{version}}`, `{{number}}`, `{{count}}`, `{{limit}}`, `{{time}}`, `{{worker}}` and the like) are identical across catalogs. No loader or fallback policy changed. [Feature](features-responsibilities.md).


## Slice 2 correction: lazy handoff bundle — 2026-11-15

The 50 `responsibilitiesHandoff.*` keys no longer live in `app.json` (the English catalog is statically imported into the root app shell that every route ships; measured +4 KB there). Each language keeps them, with identical keys and values, in `web/locales/<lang>/handoff.json`. [web/features/responsibilities/handoffStrings.ts](features-responsibilities.md) loads the active language's file and the English one on demand with `addResourceBundle(lng, 'app', bundle, true, false)` (deep merge, no overwrite, idempotent) into the same single `app` namespace, so `defaultNS`, `keySeparator: false`, the key names and every `t()` call are unchanged and `initI18n`/`ensureLanguage` are untouched. `i18n_parity.mjs` requires `handoff.json` with the English key set in every locale directory; `i18n_audit.mjs` merges it into each catalog for coverage/placeholder checks and resolves `t(PREFIX + "key")` through file-level string constants, so the section's static keys are audited.


## Slice 3 implementation delta — 2026-11-16

The preceding text, corrections and the Slice 2 lazy-bundle correction remain unchanged. This dated addition describes the second lazy bundle; the independent implementation review and the results record (`slice_03_results.md`) are still being completed.

Each of the six languages (en/zh/de/pl/fr/uk) gains `web/locales/<lang>/accounting.json` with the same 39 flat `responsibilitiesAccounting.*` keys (for example `responsibilitiesAccounting.accountingTitle`); none is added to `app.json`, so no shared bundle grows and the English catalog statically imported into the root shell is unchanged. [web/features/responsibilities/accountingStrings.ts](features-responsibilities.md) loads the active language's file and the English one on demand with `addResourceBundle(lng, 'app', bundle, true, false)` into the single `app` namespace, exactly as `handoffStrings.ts` does, so `defaultNS`, `keySeparator: false`, `initI18n` and `ensureLanguage` are untouched. `LAZY_BUNDLES` in `web/scripts/i18n_parity.mjs` and `web/scripts/i18n_audit.mjs` now lists `["handoff.json", "accounting.json"]`: parity requires `accounting.json` in every locale directory with exactly the English key set, and the audit merges it into each catalog for coverage and placeholder checks. The 50 handoff keys, the 73 lifecycle entries and every earlier value are unchanged. [Feature](features-responsibilities.md).


## Slice 3 review copy correction — 2026-11-16

`accountingLimitSetup` is the 39th flat accounting key in all six lazy bundles. Missing/ambiguous setup is distinct from shared capacity, and `accountingWaitingSharedCapacityInUse` promises no continuation in en/zh/de/pl/fr/uk. No accounting string moved into the shared app catalog.

## Slice 4 lazy strings — 2026-11-16

The selected test-effects section owns `web/locales/{en,zh,de,pl,fr,uk}/effects.json` with matching 148-key bundles, loaded only through feature-local `effectsStrings.ts`. Each of the six `accounting.json` bundles has 20 additive keys for exact combined units/attribution, remaining within allowance and quarantine. The effects keys include read-only historical inspection, original human decisions/times and return-to-current controls. Failure/final-usage/stop wording does not falsely attribute local zero-call evidence to a receiver. Parity/audit scripts explicitly include the new lazy namespace. Source/key coverage is distinct from fluency review and from actual browser verification; [N4 results](../egm/persistent-personal-agent/implementation/slice_04_results.md) records the exercised languages/surfaces.

The latest scoped i18n check reports 4,242/4,242 used keys in en/zh/de/uk/pl and 4,182/4,242 in French with the existing English fallback. The unrelated potential-literal report remains. These exact scoped checks do not claim complete translation fluency or a browser/full-build pass.
