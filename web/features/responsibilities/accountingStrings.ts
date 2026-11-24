'use client'
import { useEffect, useState } from 'react'
import type { i18n as I18n } from 'i18next'
import { useTranslation } from 'react-i18next'
import { normalizeLanguage, type AppLanguage } from '@/i18n/languages'

// The accounting strings are not part of the global English bundle. Each language keeps them
// in locales/<lang>/accounting.json, loaded on demand into the single `app` namespace with the
// same flat `responsibilitiesAccounting.*` keys (the pattern of handoffStrings.ts).
type Bundle = Record<string, string>
const bundles: Record<AppLanguage, () => Promise<{ default: Bundle }>> = {
  en: () => import('@/locales/en/accounting.json'),
  zh: () => import('@/locales/zh/accounting.json'),
  fr: () => import('@/locales/fr/accounting.json'),
  de: () => import('@/locales/de/accounting.json'),
  uk: () => import('@/locales/uk/accounting.json'),
  pl: () => import('@/locales/pl/accounting.json'),
}
const PROBE = 'responsibilitiesAccounting.accountingTitle'

// English is always added as the per-key fallback for the active language.
const wanted = (language: AppLanguage): AppLanguage[] =>
  language === 'en' ? ['en'] : ['en', language]
const loaded = (i18n: I18n, language: AppLanguage) =>
  wanted(language).every(lng => i18n.getResource(lng, 'app', PROBE) !== undefined)

/** Adds the accounting strings for `language` and English; idempotent, never overwrites. */
export async function ensureAccountingStrings(i18n: I18n, language: AppLanguage) {
  await Promise.all(
    wanted(language)
      .filter(lng => i18n.getResource(lng, 'app', PROBE) === undefined)
      .map(async lng => {
        const bundle = (await bundles[lng]()).default
        i18n.addResourceBundle(lng, 'app', bundle, true, false)
      })
  )
}

/** True once the strings for the current language are in the store; reloads on a language change. */
export function useAccountingStrings(): boolean {
  const { i18n } = useTranslation()
  const language = normalizeLanguage(i18n.language)
  const ready = loaded(i18n, language)
  const [, refresh] = useState(0)
  useEffect(() => {
    if (ready) return
    let cancelled = false
    ensureAccountingStrings(i18n, language).then(
      () => {
        if (!cancelled) refresh(n => n + 1)
      },
      () => undefined
    )
    return () => {
      cancelled = true
    }
  }, [i18n, language, ready])
  return ready
}
