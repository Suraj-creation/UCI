'use client'

import { useRef, useState, type KeyboardEvent } from 'react'
import { ArrowRight, Bell, CalendarClock } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/shared/ui'
import { deviceTimeZone, formatMinute, formatMoment } from './guidedFormat'
import type { GuidedReview, GuidedWindow } from './model'
import { readReminderHours, rememberReminderHours } from './pending'
import { ReviewDate } from './ReviewCards'

const prefix = 'studyReview.guided.'
const DEFAULT_HOURS = { start: 480, end: 1260 }
const select = 'min-h-11 rounded-lg border border-border bg-background px-3 text-base focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring'

type Hours = { start: number; end: number }
const validHours = (hours: Hours) => hours.start >= 0 && hours.end <= 1440 && hours.end - hours.start >= 60

function initialHours(window: GuidedWindow | null): Hours {
  return window ? { start: window.start, end: window.end } : readReminderHours() ?? DEFAULT_HOURS
}

/** The reminder hours, with the device zone shown; the choice is a snapshot for this one check. */
function HoursField({ hours, onChange, disabled }: { hours: Hours; onChange: (hours: Hours) => void; disabled: boolean }) {
  const { t } = useTranslation()
  const [open, setOpen] = useState(false)
  const toggle = useRef<HTMLButtonElement>(null)
  const valid = validHours(hours)
  function escape(event: KeyboardEvent) {
    if (event.key !== 'Escape' || !open) return
    event.stopPropagation()
    setOpen(false)
    toggle.current?.focus()
  }
  return <div className="space-y-2" onKeyDown={escape}>
    <Button ref={toggle} type="button" variant="ghost" className="min-h-11" aria-expanded={open}
      onClick={() => setOpen(value => !value)}>{t(prefix + 'changeHours')}</Button>
    {open && <div className="flex flex-wrap items-end gap-3">
      <label className="space-y-1 text-sm font-medium">
        <span className="block">{t(prefix + 'hoursStart')}</span>
        <select className={select} value={hours.start} disabled={disabled}
          onChange={event => onChange({ ...hours, start: Number(event.target.value) })}>
          {Array.from({ length: 24 }, (_, hour) => <option key={hour} value={hour * 60}>{formatMinute(hour * 60)}</option>)}
        </select>
      </label>
      <label className="space-y-1 text-sm font-medium">
        <span className="block">{t(prefix + 'hoursEnd')}</span>
        <select className={select} value={hours.end} disabled={disabled}
          onChange={event => onChange({ ...hours, end: Number(event.target.value) })}>
          {Array.from({ length: 24 }, (_, index) => <option key={index} value={(index + 1) * 60}>{formatMinute((index + 1) * 60)}</option>)}
        </select>
      </label>
      {!valid && <p role="alert" className="basis-full text-sm text-destructive">{t(prefix + 'hoursInvalid')}</p>}
    </div>}
  </div>
}

/**
 * The last step of the guided review: that a check follows, and whether to be reminded in AVEN. The reminder hours
 * always go with the request (the server records the window whether or not a reminder is wanted, FIRST_SLICE.md 9.4).
 * The preview names no absolute time: the server decides when, or whether, the check opens (8.7).
 */
export function ScheduleStep({ practice, total, busy, refusals, remindable, onSchedule }: {
  practice: boolean; total: number; busy: boolean; refusals: number
  /** False while reminders are in shadow: the control is not shown (FIRST_SLICE.md 2.3 V6). */
  remindable: boolean
  onSchedule: (schedule: { remind: boolean; window: GuidedWindow }) => void
}) {
  const { t } = useTranslation()
  const [ticked, setRemind] = useState(false)
  const remind = remindable && ticked
  const [seenRefusals, setSeenRefusals] = useState(refusals)
  // A refused reminder unticks the box, so the next press schedules the check without one.
  if (seenRefusals !== refusals) {
    setSeenRefusals(refusals)
    setRemind(false)
  }
  const [hours, setHours] = useState<Hours>(() => initialHours(null))
  const tz = deviceTimeZone()
  const valid = !remind || validHours(hours)
  const summary = formatMinute(hours.start) + '–' + formatMinute(hours.end)
  return <div className="space-y-3 border-t border-border pt-4">
    <p className="flex items-start gap-2 text-sm font-medium">
      <CalendarClock aria-hidden size={18} className="mt-0.5 shrink-0 text-primary" />
      <span>{t(prefix + (practice ? 'schedulePractice' : total > 1 ? 'schedulePrivate' : 'scheduleSame'))}</span>
    </p>
    {remindable && <label className="flex min-h-11 items-center gap-3 text-sm">
      <input type="checkbox" className="size-5 shrink-0 accent-primary" checked={remind} disabled={busy}
        onChange={event => setRemind(event.target.checked)} />
      <span>{t(prefix + 'remindLabel', { hours: summary, tz })}</span>
    </label>}
    {remindable && remind && <HoursField hours={hours} onChange={setHours} disabled={busy} />}
    <Button className="min-h-11 w-full sm:w-auto" disabled={busy || !valid} onClick={() => {
      if (!remind) return onSchedule({ remind: false, window: { tz, ...(validHours(hours) ? hours : DEFAULT_HOURS) } })
      rememberReminderHours(hours)
      onSchedule({ remind: true, window: { tz, ...hours } })
    }}>{t(prefix + 'scheduleCheck')}<ArrowRight aria-hidden size={16} /></Button>
  </div>
}

/** A reminder is offered again only while its notice was never released (FIRST_SLICE.md 6.1.1). */
function canRemind(state: GuidedReview) {
  const notice = state.notice
  return state.can_write && state.can_remind && !state.remind &&
    (!notice || (notice.state === 'suppressed' && notice.reason === 'opt_in_off' && notice.available_at === null))
}

/** The scheduled view: the due time and the reminder's true state, with its stop and re-enable controls. */
export function ScheduledView({ state, busy, onRemind, onStop }: {
  state: GuidedReview; busy: boolean
  onRemind: (window: GuidedWindow) => void; onStop: () => void
}) {
  const { t, i18n } = useTranslation()
  const [hours, setHours] = useState<Hours>(() => initialHours(state.window))
  const tz = state.window?.tz ?? deviceTimeZone()
  const shown = state.window ?? { tz, ...hours }
  const valid = validHours(hours)
  return <div className="space-y-4 rounded-xl border border-border bg-card p-4">
    <div className="flex min-w-0 items-start gap-3">
      <CalendarClock aria-hidden size={20} className="mt-0.5 shrink-0 text-primary" />
      <div className="min-w-0 space-y-1">
        <p className="text-sm font-semibold">{t(prefix + 'available')}{' '}<ReviewDate value={state.due_at} /></p>
        <p className="text-sm text-muted-foreground">{t(prefix + 'comeBack')}</p>
        {state.practised_at != null && <p className="text-sm text-muted-foreground">
          {t(prefix + 'practisedNote', { date: formatMoment(i18n.language, state.practised_at) })}
        </p>}
      </div>
    </div>
    <div className="flex min-w-0 flex-wrap items-center gap-x-4 gap-y-1 border-t border-border pt-3">
      <p className="flex items-center gap-2 text-sm text-muted-foreground">
        <Bell aria-hidden size={16} />
        {state.remind
          ? t(prefix + 'reminderOn', { hours: formatMinute(shown.start) + '–' + formatMinute(shown.end), tz: shown.tz })
          : t(prefix + 'reminderOff')}
      </p>
      {state.can_write && state.remind && <Button variant="ghost" className="min-h-11" disabled={busy} onClick={onStop}>
        {t(prefix + 'stopReminder')}
      </Button>}
    </div>
    {canRemind(state) && <div className="space-y-1">
      <Button variant="ghost" className="min-h-11" disabled={busy || !valid} onClick={() => {
        rememberReminderHours(hours)
        onRemind({ tz, ...hours })
      }}>{t(prefix + 'remindMe')}</Button>
      <HoursField hours={hours} onChange={setHours} disabled={busy} />
    </div>}
  </div>
}
