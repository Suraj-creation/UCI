'use client'

import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Button, Field, InlineAlert } from '@/shared/ui'
import { offerSources, type OfferPhase, type OfferPreferences } from './model'

const control = 'min-h-11 w-full min-w-0 rounded-lg border border-border bg-background px-3 text-base text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring sm:text-sm'
const option = 'flex min-h-11 items-center gap-2 rounded-lg border border-border px-3 text-sm text-foreground has-[:checked]:border-primary/50 has-[:checked]:bg-primary/5'
const check = 'h-4 w-4 shrink-0 accent-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring'
const days = [0, 1, 2, 3, 4, 5, 6]
const endOfDay = 1440
const supportedTimezones = typeof Intl.supportedValuesOf === 'function' ? Intl.supportedValuesOf('timeZone') : []

function formatClock(minute: number) {
  return String(Math.floor(minute / 60)).padStart(2, '0') + ':' + String(minute % 60).padStart(2, '0')
}

function clockMinute(value: string) {
  const [hours, minutes] = value.split(':').map(Number)
  return hours * 60 + minutes
}

export function OfferPreferencesForm({ preferences, phase, busy, save, onSaved }: {
  preferences: OfferPreferences
  phase: OfferPhase
  busy: boolean
  save: (preferences: OfferPreferences) => Promise<boolean | string>
  onSaved: () => void
}) {
  const { t, i18n } = useTranslation()
  const [edit, setEdit] = useState<OfferPreferences | null>(null)
  const draft = edit ?? preferences
  const stale = edit !== null && edit.revision !== preferences.revision
  const willEnable = preferences.enabled ? draft.enabled : true
  const invalidSources = willEnable && !draft.sources.length
  const invalidDays = !draft.days.length
  const invalidWindow = !Number.isInteger(draft.start_minute) || !Number.isInteger(draft.end_minute) ||
    draft.end_minute <= draft.start_minute
  const zones = [...new Set(['UTC', ...supportedTimezones, draft.timezone])].sort()
  const endAtMidnight = draft.end_minute === endOfDay
  const change = (values: Partial<OfferPreferences>) => setEdit(current => ({ ...(current ?? preferences), ...values }))
  const weekday = (day: number, length: 'short' | 'long') => new Intl.DateTimeFormat(i18n.language, {
    weekday: length, timeZone: 'UTC',
  }).format(new Date(Date.UTC(2026, 10, 23 + day)))
  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (stale || invalidSources || invalidDays || invalidWindow || busy) return
    if (await save({ ...draft, enabled: willEnable })) onSaved()
  }

  return <form className="space-y-4 rounded-xl border border-border bg-card p-3.5 sm:p-5" onSubmit={submit}
    aria-label={t('learningOffers.settings')}>
    <p className="max-w-prose text-sm text-muted-foreground">{t('learningOffers.phase.' + phase)}</p>
    {stale && <InlineAlert tone="warning" action={
      <Button variant="secondary" onClick={() => setEdit(null)}>{t('learningOffers.loadCurrent')}</Button>
    }>{t('learningOffers.preferencesChanged')}</InlineAlert>}
    {preferences.enabled && (
      <label className={option}>
        <input className={check} type="checkbox" checked={draft.enabled} disabled={busy}
          onChange={event => change({ enabled: event.target.checked })} />
        {t('learningOffers.suggestionsOn')}
      </label>
    )}
    <fieldset disabled={busy} className="min-w-0">
      <legend className="mb-1.5 text-sm font-medium">{t('learningOffers.sources')}</legend>
      <div className="grid gap-2 sm:grid-cols-2">
        {offerSources.map(source => <label key={source} className={option}>
          <input className={check} type="checkbox" checked={draft.sources.includes(source)}
            onChange={event => change({ sources: offerSources.filter(item => item === source ? event.target.checked : draft.sources.includes(item)) })} />
          {t('learningOffers.source.' + source)}
        </label>)}
      </div>
      {invalidSources && <p className="mt-1 text-xs text-destructive">{t('learningOffers.chooseSource')}</p>}
    </fieldset>
    <fieldset disabled={busy} className="min-w-0">
      <legend className="mb-1.5 text-sm font-medium">{t('learningOffers.days')}</legend>
      <div className="flex flex-wrap gap-1.5">
        {days.map(day => <label key={day} className={option + ' px-2'}>
          <input className={check} type="checkbox" aria-label={weekday(day, 'long')} checked={draft.days.includes(day)}
            onChange={event => change({ days: days.filter(item => item === day ? event.target.checked : draft.days.includes(item)) })} />
          <span aria-hidden>{weekday(day, 'short')}</span>
        </label>)}
      </div>
      {invalidDays && <p className="mt-1 text-xs text-destructive">{t('learningOffers.chooseDay')}</p>}
    </fieldset>
    <div className="grid min-w-0 gap-3 sm:grid-cols-[minmax(0,1fr)_minmax(8rem,0.4fr)]">
      <Field label={t('learningOffers.timezone')}>
        <select className={control} value={draft.timezone} disabled={busy} onChange={event => change({ timezone: event.target.value })}>
          {zones.map(zone => <option key={zone} value={zone}>{zone}</option>)}
        </select>
      </Field>
      <Field label={t('learningOffers.dailyCap')}>
        <select className={control} value={draft.daily_cap} disabled={busy} onChange={event => change({ daily_cap: Number(event.target.value) })}>
          {[1, 2, 3].map(cap => <option key={cap} value={cap}>{cap}</option>)}
        </select>
      </Field>
      <Field label={t('learningOffers.startTime')}>
        <input type="time" className={control} required disabled={busy}
          value={Number.isInteger(draft.start_minute) ? formatClock(draft.start_minute) : ''}
          onChange={event => change({ start_minute: clockMinute(event.target.value) })} />
      </Field>
      {endAtMidnight
        ? <div className="grid gap-1.5">
          <p className="text-sm font-medium">{t('learningOffers.endTime')}</p>
          <p className="flex min-h-11 items-center text-sm text-muted-foreground">{t('learningOffers.midnight')}</p>
        </div>
        : <Field label={t('learningOffers.endTime')} error={invalidWindow ? t('learningOffers.invalidWindow') : undefined}>
          <input type="time" className={control} required disabled={busy}
            value={Number.isInteger(draft.end_minute) ? formatClock(draft.end_minute) : ''}
            onChange={event => change({ end_minute: clockMinute(event.target.value) })} />
        </Field>}
    </div>
    <label className={option + ' w-fit'}>
      <input className={check} type="checkbox" checked={endAtMidnight} disabled={busy}
        onChange={event => change({
          end_minute: event.target.checked ? endOfDay : Math.min(endOfDay - 1, Math.max(1080, draft.start_minute + 1)),
        })} />
      {t('learningOffers.untilMidnight')}
    </label>
    <Button type="submit" className="min-h-11 w-full sm:w-auto" loading={busy}
      disabled={stale || invalidSources || invalidDays || invalidWindow}>
      {t(preferences.enabled ? 'learningOffers.save' : 'learningOffers.enable')}
    </Button>
  </form>
}
