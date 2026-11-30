'use client'

import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { randomUuid } from '@/lib/random-uuid'
import { scopedUrl } from '@/lib/workspace-scope'
import {
  configurePracticeRoutine,
  controlPracticeRoutine,
  previewPracticeRoutineSource,
  readPracticeRoutine,
  studyReviewDenied,
  type PracticeRoutine,
  type PracticeRoutineAction,
  type PracticeRoutineSource,
  type PracticeRoutineView,
} from './api'
import type { ReviewScope } from './model'
import { isReviewScopeCurrent, useStudyReviewRead, useStudyReviewScope } from './useStudyReview'

const button = 'inline-flex min-h-11 items-center justify-center rounded-xl border border-border px-3 py-2 text-sm font-medium hover:bg-muted focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary disabled:opacity-50'
const primaryButton = 'inline-flex min-h-11 items-center justify-center rounded-xl bg-primary px-4 py-2 text-sm font-medium text-primary-foreground focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary disabled:opacity-50'
const input = 'mt-1 block min-h-11 w-full rounded-lg border border-border bg-background px-3 py-2 text-sm'
const graceMinutes = 15

function formatTime(minute: number) {
  return [Math.floor(minute / 60), minute % 60].map(value => String(value).padStart(2, '0')).join(':')
}

export function PracticeRoutineControls({ entryId, workspace }: { entryId: number; workspace: string }) {
  const scope = useStudyReviewScope(workspace)
  const read = useCallback((signal: AbortSignal) => readPracticeRoutine(workspace, signal), [workspace])
  const { view, refresh } = useStudyReviewRead(scope, 'practice-routine', read)
  if (!scope || view.kind !== 'ready' || !isReviewScopeCurrent(scope)) return null
  return <RoutineEditor key={JSON.stringify([scope.principal, workspace, entryId])} scope={scope}
    entryId={entryId} loaded={view.data} refresh={refresh} />
}

function RoutineEditor({ scope, entryId, loaded, refresh }: {
  scope: ReviewScope
  entryId: number
  loaded: PracticeRoutineView
  refresh: () => void
}) {
  const { t, i18n } = useTranslation()
  const { workspace } = scope
  const [saved, setSaved] = useState<PracticeRoutine | null>(loaded.routine)
  const [source, setSource] = useState<PracticeRoutineSource | null>(null)
  const [time, setTime] = useState(() => saved ? formatTime(saved.minute_of_day) : '18:00')
  const [zone, setZone] = useState(() => saved?.zone ?? Intl.DateTimeFormat().resolvedOptions().timeZone ?? 'UTC')
  const [days, setDays] = useState('7')
  const [runs, setRuns] = useState(() => String(saved?.max_occurrences ?? 5))
  const [consent, setConsent] = useState(false)
  const [busy, setBusy] = useState(false)
  const [feedback, setFeedback] = useState('')
  const [needsCheck, setNeedsCheck] = useState(false)
  const request = useRef<AbortController | null>(null)
  const expiry = saved ? new Date(saved.expires_at * 1000) : null
  const [now, setNow] = useState(() => Date.now())
  const expired = expiry !== null && expiry.getTime() <= now
  const currentQuestion = saved?.pin.item_id === String(entryId)

  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 60_000)
    return () => {
      const running = request.current
      request.current = null
      running?.abort()
      window.clearInterval(timer)
    }
  }, [])

  async function run<T>(work: (signal: AbortSignal) => Promise<T>, update: (value: T) => void, write = false) {
    if (request.current || !isReviewScopeCurrent(scope)) return
    const controller = new AbortController()
    request.current = controller
    const timeout = setTimeout(() => controller.abort(), 10_000)
    setBusy(true)
    setFeedback('')
    try {
      const value = await work(controller.signal)
      if (isReviewScopeCurrent(scope) && !controller.signal.aborted) update(value)
    } catch (error) {
      if (request.current !== controller || !isReviewScopeCurrent(scope)) return
      if (studyReviewDenied(error)) refresh()
      else {
        setNeedsCheck(write)
        setFeedback(write
          ? t('Check the saved routine before trying this action again.')
          : t('Could not check this Practice question. Try again.'))
      }
    } finally {
      clearTimeout(timeout)
      if (request.current === controller) {
        request.current = null
        setBusy(false)
      }
    }
  }

  function chooseSource() {
    setConsent(false)
    void run(signal => previewPracticeRoutineSource(workspace, entryId, signal), setSource)
  }

  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!source || !consent || needsCheck) return
    const [hour, minute] = time.split(':').map(Number)
    const zoneName = zone.trim()
    try {
      if (!zoneName) throw new RangeError()
      new Intl.DateTimeFormat('en', { timeZone: zoneName })
    } catch {
      setFeedback(t('Enter a valid time zone such as Europe/Paris.'))
      return
    }
    const command = {
      command_id: randomUuid(), expected_revision: saved?.revision ?? 0,
      practice_entry_id: source.practice_entry_id, source_revision: source.source_revision,
      minute_of_day: hour * 60 + minute, zone: zoneName, grace_minutes: graceMinutes,
      expires_at: Date.now() / 1000 + Number(days) * 86_400, max_occurrences: Number(runs),
    }
    void run(signal => configurePracticeRoutine(workspace, command, signal), routine => {
      setSaved(routine)
      setSource(null)
      setConsent(false)
    }, true)
  }

  function control(action: PracticeRoutineAction) {
    if (!saved || needsCheck) return
    const command = { command_id: randomUuid(), expected_revision: saved.revision, action }
    void run(signal => controlPracticeRoutine(workspace, command, signal), routine => {
      setSaved(routine)
      setSource(null)
      setConsent(false)
    }, true)
  }

  const state = saved?.state === 'revoked' ? t('Routine revoked') : expired ? t('Routine expired') :
    saved?.state === 'paused' ? t('Routine paused') : t('Routine active')

  return (
    <section aria-label={t('Practice routine')} className="mt-5 space-y-3 rounded-xl border border-border bg-card p-4">
      <h2 className="font-medium">{t('Practice routine')}</h2>
      {loaded.mode === 'shadow' && <p className="text-sm text-muted-foreground">{t('Preview mode. AVEN only records eligible times.')}</p>}
      {saved && <div className="space-y-2 text-sm">
        <p role="status" className="font-medium">{state}</p>
        <p className="break-words text-muted-foreground">{t('Weekdays at {{time}} in {{zone}}. Up to {{count}} runs.', {
          time: formatTime(saved.minute_of_day), zone: saved.zone, count: saved.max_occurrences,
        })}</p>
        {expiry && <p className="text-muted-foreground">{t('Routine ends {{date}}.', { date: expiry.toLocaleString(i18n.language) })}</p>}
        {!currentQuestion && <a className="inline-flex min-h-11 items-center underline" href={scopedUrl('/learning/practice?question=' + encodeURIComponent(saved.pin.item_id), workspace)}>
          {t('Open routine question')}
        </a>}
        {saved.state !== 'revoked' && <div className="flex flex-wrap gap-2">
          {!expired && saved.state === 'active' && <button className={button} type="button" disabled={busy || needsCheck} onClick={() => control('pause')}>
            {t('Pause routine')}
          </button>}
          {!expired && saved.state === 'paused' && <button className={button} type="button" disabled={busy || needsCheck} onClick={() => control('resume')}>
            {t('Resume routine')}
          </button>}
          <button className={button} type="button" disabled={busy || needsCheck} onClick={() => control('revoke')}>
            {t('Revoke routine')}
          </button>
        </div>}
      </div>}
      {feedback && <p role="alert" className="text-sm text-destructive">{feedback}</p>}
      {needsCheck && <button className={button} type="button" onClick={refresh}>{t('Check saved routine')}</button>}
      {!source && !needsCheck && <button className={button} type="button" disabled={busy} onClick={chooseSource}>
        {t('Use this Practice question')}
      </button>}
      {source && <form onSubmit={save} className="space-y-3">
        <p className="break-words text-sm font-medium">{source.source_label}</p>
        <div className="grid gap-3 sm:grid-cols-2">
          <label className="text-sm">{t('Weekday time')}
            <input className={input} type="time" required value={time} onChange={event => setTime(event.target.value)} />
          </label>
          <label className="min-w-0 text-sm">{t('Time zone')}
            <input className={input} required maxLength={64} value={zone} onChange={event => setZone(event.target.value)} />
          </label>
          <label className="text-sm">{t('Days until expiry')}
            <input className={input} type="number" min={1} max={30} step={1} required value={days} onChange={event => setDays(event.target.value)} />
          </label>
          <label className="text-sm">{t('Maximum runs')}
            <input className={input} type="number" min={1} max={30} step={1} required value={runs} onChange={event => setRuns(event.target.value)} />
          </label>
        </div>
        <label className="flex min-h-11 items-start gap-2 text-sm">
          <input className="mt-1 h-4 w-4 shrink-0 accent-primary" type="checkbox" checked={consent} onChange={event => setConsent(event.target.checked)} />
          {t('Allow AVEN to prepare a review for this question when it is due, within the schedule and limits above.')}
        </label>
        <div className="flex flex-wrap gap-2">
          <button className={primaryButton} type="submit" disabled={busy || needsCheck || !consent}>{t('Save weekday routine')}</button>
          <button className={button} type="button" disabled={busy} onClick={() => { setSource(null); setConsent(false); setFeedback('') }}>{t('Cancel')}</button>
        </div>
      </form>}
    </section>
  )
}
