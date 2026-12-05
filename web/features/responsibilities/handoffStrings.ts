'use client'
import { useEffect, useState } from 'react'
import type { i18n as I18n } from 'i18next'
import { useTranslation } from 'react-i18next'
import { normalizeLanguage, type AppLanguage } from '@/i18n/languages'

// The planning-handoff strings are not part of the global English bundle. Each
// language keeps them in locales/<lang>/handoff.json, loaded on demand into the
// single `app` namespace with the same flat `responsibilitiesHandoff.*` keys.
type Bundle = Record<string, string>
const bundles: Record<AppLanguage, () => Promise<{ default: Bundle }>> = {
  en: () => import('@/locales/en/handoff.json'),
  zh: () => import('@/locales/zh/handoff.json'),
  fr: () => import('@/locales/fr/handoff.json'),
  de: () => import('@/locales/de/handoff.json'),
  uk: () => import('@/locales/uk/handoff.json'),
  pl: () => import('@/locales/pl/handoff.json'),
}
const PROBE = 'responsibilitiesHandoff.handoffTitle'

// English is always added as the per-key fallback for the active language.
const wanted = (language: AppLanguage): AppLanguage[] =>
  language === 'en' ? ['en'] : ['en', language]
const loaded = (i18n: I18n, language: AppLanguage) =>
  wanted(language).every(lng => i18n.getResource(lng, 'app', PROBE) !== undefined)

/** Adds the handoff strings for `language` and English; idempotent, never overwrites. */
export async function ensureHandoffStrings(i18n: I18n, language: AppLanguage) {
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
export function useHandoffStrings(): boolean {
  const { i18n } = useTranslation()
  const language = normalizeLanguage(i18n.language)
  const ready = loaded(i18n, language)
  const [, refresh] = useState(0)
  useEffect(() => {
    if (ready) return
    let cancelled = false
    ensureHandoffStrings(i18n, language).then(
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
