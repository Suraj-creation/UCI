'use client'
import { useEffect, useState } from 'react'
import type { i18n as I18n } from 'i18next'
import { useTranslation } from 'react-i18next'
import { normalizeLanguage, type AppLanguage } from '@/i18n/languages'
type Bundle = Record<string, string>
const bundles: Record<AppLanguage, () => Promise<{ default: Bundle }>> = {
  en: () => import('@/locales/en/effects.json'),
  zh: () => import('@/locales/zh/effects.json'),
  fr: () => import('@/locales/fr/effects.json'),
  de: () => import('@/locales/de/effects.json'),
  uk: () => import('@/locales/uk/effects.json'),
  pl: () => import('@/locales/pl/effects.json'),
}
const probe = 'responsibilitiesEffects.effectsTitle'
const wanted = (language: AppLanguage): AppLanguage[] =>
  language === 'en' ? ['en'] : ['en', language]
const loaded = (i18n: I18n, language: AppLanguage) =>
  wanted(language).every(lng => i18n.getResource(lng, 'app', probe) !== undefined)
export async function ensureEffectsStrings(i18n: I18n, language: AppLanguage) {
  await Promise.all(
    wanted(language)
      .filter(lng => i18n.getResource(lng, 'app', probe) === undefined)
      .map(async lng => {
        i18n.addResourceBundle(lng, 'app', (await bundles[lng]()).default, true, false)
      })
  )
}
export function useEffectsStrings() {
  const { i18n } = useTranslation(),
    language = normalizeLanguage(i18n.language),
    ready = loaded(i18n, language)
  const [, refresh] = useState(0)
  useEffect(() => {
    if (ready) return
    let cancelled = false
    ensureEffectsStrings(i18n, language).then(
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
