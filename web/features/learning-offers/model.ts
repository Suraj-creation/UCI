import { scopedUrl } from '@/lib/workspace-scope'
import { normalizeInternalReturnPath } from '@/shared/auth/return-url'

export const offerSources = ['mastery', 'practice'] as const
export type OfferSource = typeof offerSources[number]
export type OfferPhase = 'shadow' | 'visible' | 'holdout'
export type OfferAction = 'open' | 'snooze_hour' | 'snooze_tomorrow' | 'dismiss' |
  'already_know' | 'wrong_topic' | 'stop_kind' | 'undo'

export type OfferPreferences = {
  revision: number
  enabled: boolean
  sources: OfferSource[]
  timezone: string
  days: number[]
  start_minute: number
  end_minute: number
  daily_cap: number
}

export type StudyOffer = {
  id: string
  kind: OfferSource
  title: string
  source_title: string
  due_at: number
  checked_at: number
  evidence_at: number | null
  status: 'available' | 'snoozed'
  wake_at: number | null
  version: number
}

export type OfferHistory = {
  id: number
  offer_id: string
  kind: OfferSource
  status: string
  reason: string
  at: number
  title: string | null
  undo_version: number | null
}

export type OfferSourceCheck = {
  kind: OfferSource
  status: 'pending' | 'checked' | 'unavailable'
  checked_at: number | null
}

export type LearningOffersView = {
  phase: OfferPhase
  preferences: OfferPreferences
  items: StudyOffer[]
  history: OfferHistory[]
  sources: OfferSourceCheck[]
}

export function offersInboxHref(workspace: string) {
  return scopedUrl('/responsibilities?view=inbox&filter=offers', workspace)
}

export function offerDestination(href: unknown, workspace: string) {
  const path = typeof href === 'string' ? normalizeInternalReturnPath(href, '') : ''
  if (!path) return null
  const target = new URL(path, 'https://deeptutor.invalid')
  const isLearning = /^\/learning\/(?:mastery(?:\/[^/]+)+|practice)\/?$/.test(target.pathname)
  const scopes = target.searchParams.getAll('dt_workspace')
  if (!isLearning || scopes.length !== 1 || scopes[0] !== workspace || target.searchParams.has('workspace')) return null
  return path
}

export function readOfferView(value: unknown): LearningOffersView {
  const data = value as Partial<LearningOffersView> | null
  if (!data || !data.phase || !['shadow', 'visible', 'holdout'].includes(data.phase) ||
    !data.preferences || !Number.isSafeInteger(data.preferences.revision) ||
    !Array.isArray(data.preferences.sources) || !Array.isArray(data.preferences.days) ||
    typeof data.preferences.timezone !== 'string' || !Array.isArray(data.items) ||
    !Array.isArray(data.history) || !Array.isArray(data.sources)) throw new Error('Invalid study suggestions response')
  return data as LearningOffersView
}
