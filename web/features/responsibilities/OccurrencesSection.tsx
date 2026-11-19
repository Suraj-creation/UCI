'use client'
import { useCallback, useLayoutEffect, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { PAGE_SECTION_TITLE_CLASS } from '@/components/layout/FeaturePage'
import { RECOVERY_PRINCIPAL_CHANGED } from '@/lib/recovery-principal'
import { Button, Dialog, Field, InlineAlert, StatusChip } from '@/shared/ui'
import { useEffectsStrings } from './effectsStrings'
import type { Summary } from './model'
import {
  matchesOccurrenceBinding,
  occurrenceAccessDenied,
  occurrenceBinding,
  occurrenceDisposition,
  occurrenceStorage,
  readOccurrenceReport,
  readOccurrences,
  triggers,
  validConfiguration,
  type Configure,
  type Occurrence,
  type OccurrenceAction,
  type OccurrencesView,
  type OriginalOccurrenceCommand,
  type Schedule,
} from './occurrenceApi'
import { newId } from './pending'
import type { Qualified } from './useAvailability'

type Props = {
  gate: Qualified
  record: Summary
  readCurrent: boolean
  writeDisabled: boolean
}
type Read =
  { kind: 'loading' | 'hidden' | 'failed' | 'mismatch' } | { kind: 'ready'; view: OccurrencesView }
type Review = {
  view: OccurrencesView
  command: OriginalOccurrenceCommand['command']
  freshness: number
}
type Feedback =
  'confirmed' | 'refused' | 'retryRefused' | 'unresolved' | 'storageFailed' | 'downloadFailed'

const prefix = 'responsibilitiesOccurrences.'
const inputClass =
  'w-full min-w-0 rounded-lg border border-input bg-background px-3 py-2 text-sm text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring'
const controlOperations = ['pause', 'resume', 'revoke'] as const
const formatMinute = (minute: number) =>
  String(Math.floor(minute / 60)).padStart(2, '0') + ':' + String(minute % 60).padStart(2, '0')
const parseMinute = (value: string) => {
  const [hour, minute] = value.split(':').map(Number)
  return hour * 60 + minute
}
const optionalTime = (minute: number | null) => (minute === null ? '' : formatMinute(minute))
const utcLabel = (value: string) => value.replace('T', ' ').replace(/Z$|\+00:00$/, ' UTC')

export default function OccurrencesSection(props: Props) {
  const { gate, record } = props
  const key = JSON.stringify([
    gate.owner.principal,
    gate.owner.workspace,
    gate.owner.reviewedContext,
    gate.availability.store_epoch,
    record.responsibility_id,
    record.scope_version,
    record.control_version,
  ])
  return <OccurrencesPanel key={key} {...props} />
}

function OccurrencesPanel({ gate, record, readCurrent, writeDisabled }: Props) {
  const { owner, current, availability } = gate
  const { responsibility_id: id, scope_version: scope, control_version: control } = record
  const epoch = availability.store_epoch
  const { t } = useTranslation()
  const stringsReady = useEffectsStrings()
  const lifetime = useRef<AbortController | null>(null)
  const request = useRef<AbortSignal | null>(null)
  const freshness = useRef(0)
  const [read, setRead] = useState<Read>({ kind: 'loading' })
  const [original, setOriginal] = useState<OriginalOccurrenceCommand | null>(null)
  const [storageFailed, setStorageFailed] = useState(false)
  const [busy, setBusy] = useState(false)
  const [review, setReview] = useState<Review | null>(null)
  const [feedback, setFeedback] = useState<Feedback | null>(null)

  const live = useCallback((signal: AbortSignal) => !signal.aborted && current(), [current])
  const hide = useCallback(() => {
    setRead({ kind: 'hidden' })
    setOriginal(null)
    setReview(null)
  }, [])
  const load = useCallback(
    async (signal: AbortSignal) => {
      try {
        const view = await readOccurrences(owner, id, signal)
        if (!live(signal)) return
        if (!view) {
          hide()
          return
        }
        const matches = view.scope_version === scope && view.control_version === control
        setRead(matches ? { kind: 'ready', view } : { kind: 'mismatch' })
        try {
          const saved = occurrenceStorage(owner, epoch, id).read()
          setOriginal(saved)
          setStorageFailed(false)
          if (matches) return { view, saved }
        } catch {
          setStorageFailed(true)
        }
      } catch (error) {
        if (!live(signal)) return
        if (occurrenceAccessDenied(error)) hide()
        else setRead({ kind: 'failed' })
      }
    },
    [control, epoch, hide, id, live, owner, scope]
  )

  useLayoutEffect(() => {
    const abort = new AbortController()
    lifetime.current = abort
    setRead({ kind: 'loading' })
    setBusy(false)
    setReview(null)
    setOriginal(null)
    setStorageFailed(false)
    setFeedback(null)
    const boundary = () => {
      if (current()) return
      abort.abort()
      hide()
    }
    window.addEventListener(RECOVERY_PRINCIPAL_CHANGED, boundary)
    void load(abort.signal)
    return () => {
      abort.abort()
      window.removeEventListener(RECOVERY_PRINCIPAL_CHANGED, boundary)
    }
  }, [current, hide, load])

  useLayoutEffect(() => {
    freshness.current += 1
    setReview(null)
  }, [readCurrent, writeDisabled, availability, record.state, record.blocker])

  async function work(action: (signal: AbortSignal) => Promise<unknown>) {
    const signal = lifetime.current?.signal
    if (!signal || !live(signal) || request.current === signal) return
    request.current = signal
    setBusy(true)
    setFeedback(null)
    try {
      await action(signal)
    } finally {
      if (request.current === signal) {
        request.current = null
        if (live(signal)) setBusy(false)
      }
    }
  }

  async function settle(
    saved: OriginalOccurrenceCommand,
    signal: AbortSignal,
    action: 'new' | 'lookup' | 'retry'
  ) {
    const result = await occurrenceDisposition(owner, id, saved, signal, action !== 'lookup')
    if (!live(signal)) return
    if (result === 'denied') {
      hide()
      return
    }
    setFeedback(result === 'refused' && action === 'retry' ? 'retryRefused' : result)
    if (result === 'unresolved' || (result === 'refused' && action === 'retry')) return
    try {
      occurrenceStorage(owner, epoch, id).forget(saved.command_id)
    } catch {
      setStorageFailed(true)
    }
    await load(signal)
  }

  if (!stringsReady || !current() || read.kind === 'loading' || read.kind === 'hidden') return null
  const view = read.kind === 'ready' ? read.view : null
  const inspection = availability.read_only || !!view?.read_only
  const evaluationDeadline = Date.parse(availability.evaluation_expires_at ?? '')
  const windowOpen = () => Date.now() < evaluationDeadline
  const writable =
    !!view &&
    !inspection &&
    readCurrent &&
    !writeDisabled &&
    !storageFailed &&
    !busy &&
    windowOpen()
  const canSubmit = writable && !original
  const canRetry = writable && original && matchesOccurrenceBinding(original.command, view)
  const ready = record.state === 'waiting' && record.blocker === 'execution_unavailable'
  const canConfirm = canSubmit && review?.view === view

  function submit(action: OccurrenceAction, approved?: Review) {
    if (!view || !canSubmit || !windowOpen()) return
    // The review captures the exact payload and versions before the approving click.
    if (
      approved &&
      (approved !== review || !canConfirm || approved.freshness !== freshness.current)
    )
      return
    const command = approved?.command ?? { ...action, ...occurrenceBinding(view) }
    if (
      command.operation === 'configure' &&
      (!ready || !validGrantTime(command.expires_at, evaluationDeadline))
    )
      return
    void work(async signal => {
      let saved: OriginalOccurrenceCommand
      try {
        saved = { command_id: newId(), command }
        occurrenceStorage(owner, epoch, id).remember(saved)
        setOriginal(saved)
        setReview(null)
      } catch {
        setStorageFailed(true)
        return
      }
      await settle(saved, signal, 'new')
    })
  }

  function openReview(action: OccurrenceAction) {
    if (!view || !canSubmit || !windowOpen()) return
    setReview({
      view,
      command: { ...action, ...occurrenceBinding(view) },
      freshness: freshness.current,
    })
  }

  function retry(saved: OriginalOccurrenceCommand) {
    if (!canRetry || !windowOpen()) return
    void work(async signal => {
      const revision = freshness.current
      const latest = await load(signal)
      if (
        !live(signal) ||
        freshness.current !== revision ||
        !windowOpen() ||
        !latest ||
        latest.view.read_only ||
        !matchesOccurrenceBinding(saved.command, latest.view) ||
        JSON.stringify(latest.saved) !== JSON.stringify(saved)
      )
        return
      await settle(saved, signal, 'retry')
    })
  }

  function signalOccurrence(trigger: 'event' | 'context') {
    if (!view?.due_slot || !canSubmit || !windowOpen()) return
    let eventId: string
    try {
      eventId = newId()
    } catch {
      setFeedback('storageFailed')
      return
    }
    submit({ operation: 'signal', trigger, event_id: eventId, slot_at: view.due_slot })
  }

  function download(row: Occurrence) {
    if (!readCurrent || busy) return
    void work(async signal => {
      const revision = freshness.current
      const stillCurrent = () => live(signal) && freshness.current === revision
      try {
        const blob = await readOccurrenceReport(owner, id, row, signal)
        if (!stillCurrent()) return
        const href = URL.createObjectURL(blob)
        const link = document.createElement('a')
        link.href = href
        link.download = 'decision_report.md'
        document.body.append(link)
        try {
          link.click()
        } finally {
          link.remove()
          setTimeout(() => URL.revokeObjectURL(href), 0)
        }
      } catch (error) {
        if (!stillCurrent()) return
        if (occurrenceAccessDenied(error)) hide()
        else setFeedback('downloadFailed')
      }
    })
  }

  const title = t(prefix + 'title')
  const policy = view?.policy
  return (
    <section className="min-w-0 space-y-3 border-t border-border pt-5" aria-label={title}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className={PAGE_SECTION_TITLE_CLASS}>{title}</h3>
        <Button variant="secondary" disabled={busy} onClick={() => void work(load)}>
          {t(prefix + 'refresh')}
        </Button>
      </div>
      {inspection && <InlineAlert>{t(prefix + 'inspection')}</InlineAlert>}
      {read.kind === 'failed' && (
        <InlineAlert tone="warning">{t(prefix + 'readFailed')}</InlineAlert>
      )}
      {(read.kind === 'mismatch' || !readCurrent) && (
        <InlineAlert tone="warning">{t(prefix + 'stale')}</InlineAlert>
      )}
      {storageFailed && <InlineAlert tone="warning">{t(prefix + 'storageFailed')}</InlineAlert>}
      {feedback && !(storageFailed && feedback === 'storageFailed') && (
        <InlineAlert tone={feedback === 'confirmed' ? 'success' : 'warning'}>
          {t(prefix + feedback)}
        </InlineAlert>
      )}
      {original && (
        <InlineAlert tone="warning">
          <p>{t(prefix + 'pending', { operation: t(prefix + original.command.operation) })}</p>
          <p className="break-all text-xs">{original.command_id}</p>
          {canRetry && original.command.operation === 'configure' && (
            <div className="mt-2">
              <GrantDetails grant={original.command} />
            </div>
          )}
          <div className="mt-2 flex flex-wrap gap-2">
            <Button
              variant="secondary"
              disabled={busy}
              onClick={() => void work(signal => settle(original, signal, 'lookup'))}
            >
              {t(prefix + 'lookup')}
            </Button>
            {!inspection && (
              <Button variant="secondary" disabled={!canRetry} onClick={() => retry(original)}>
                {t(prefix + 'retry')}
              </Button>
            )}
          </div>
        </InlineAlert>
      )}
      {view && readCurrent && (
        <>
          <p className="text-sm text-muted-foreground">{t(prefix + 'description')}</p>
          <dl className="space-y-1 text-sm">
            <TimeFact label={t(prefix + 'observed')} value={view.observed_at} />
            <TimeFact label={t(prefix + 'due')} value={view.due_slot} />
            <TimeFact
              label={t(prefix + 'evaluationExpiry')}
              value={availability.evaluation_expires_at}
            />
          </dl>
          {policy ? (
            <div className="space-y-2 text-sm">
              <StatusChip>{t(prefix + policy.state)}</StatusChip>
              <p>
                {t(prefix + 'admissions', {
                  used: policy.admissions_used,
                  limit: policy.max_occurrences,
                })}
              </p>
              <GrantDetails grant={policy} />
            </div>
          ) : (
            <p className="text-sm">{t(prefix + 'noPolicy')}</p>
          )}
          {!inspection && (
            <>
              <ConfigureRoutine
                key={JSON.stringify([policy?.policy_id, policy?.revision])}
                view={view}
                evaluationExpiry={availability.evaluation_expires_at}
                disabled={!canSubmit || !ready}
                onReview={openReview}
              />
              {policy && (
                <div className="flex flex-wrap gap-2">
                  {controlOperations
                    .filter(operation =>
                      operation === 'revoke'
                        ? policy.state === 'active' ||
                          policy.state === 'paused' ||
                          policy.state === 'attention_required'
                        : operation === 'pause'
                          ? policy.state === 'active' || policy.state === 'attention_required'
                          : (policy.state === 'paused' || policy.state === 'attention_required') &&
                            ready
                    )
                    .map(operation => (
                      <Button
                        key={operation}
                        variant={operation === 'revoke' ? 'danger' : 'secondary'}
                        disabled={!canSubmit}
                        onClick={() => openReview({ operation })}
                      >
                        {t(prefix + operation)}
                      </Button>
                    ))}
                </div>
              )}
              {policy?.state === 'active' && ready && (
                <div className="flex flex-wrap gap-2">
                  {(['event', 'context'] as const)
                    .filter(trigger => policy.schedule.triggers.includes(trigger))
                    .map(trigger => (
                      <Button
                        key={trigger}
                        variant="secondary"
                        disabled={!canSubmit || !view.due_slot}
                        onClick={() => signalOccurrence(trigger)}
                      >
                        {t(prefix + (trigger === 'event' ? 'signalEvent' : 'signalContext'))}
                      </Button>
                    ))}
                </div>
              )}
            </>
          )}
          <h4 className="text-sm font-semibold">{t(prefix + 'history')}</h4>
          {!view.occurrences.length && <p className="text-sm">{t(prefix + 'empty')}</p>}
          <ol className="divide-y divide-border">
            {view.occurrences.map(row => (
              <OccurrenceRow
                key={JSON.stringify([row.occurrence_id, view.fake_targets])}
                row={row}
                targets={view.fake_targets}
                inspection={inspection}
                writable={canSubmit}
                busy={busy}
                submit={submit}
                download={download}
              />
            ))}
          </ol>
        </>
      )}
      {review && !inspection && (
        <Dialog
          open
          title={t(prefix + review.command.operation)}
          onClose={() => setReview(null)}
          closeLabel={t(prefix + 'close')}
          footer={
            <Button disabled={!canConfirm} onClick={() => submit(review.command, review)}>
              {t(
                prefix +
                  (review.command.operation === 'configure' ? 'confirmGrant' : 'confirmChange')
              )}
            </Button>
          }
        >
          <div className="space-y-3 text-sm">
            <p className="break-words font-medium">{record.title}</p>
            {review.command.operation === 'configure' ? (
              <>
                <p>
                  {t(
                    prefix +
                      (review.command.max_occurrences === 1 ? 'authorizationOne' : 'authorization'),
                    {
                      limit: review.command.max_occurrences,
                    }
                  )}
                </p>
                <GrantDetails grant={review.command} />
              </>
            ) : (
              <>
                <p>{t(prefix + review.command.operation + 'Description')}</p>
                {review.view.policy && <GrantDetails grant={review.view.policy} />}
              </>
            )}
            {!canConfirm && <InlineAlert tone="warning">{t(prefix + 'stale')}</InlineAlert>}
          </div>
        </Dialog>
      )}
    </section>
  )
}

function validGrantTime(value: string, deadline: number) {
  const time = Date.parse(value)
  return time > Date.now() && time <= deadline
}

function ConfigureRoutine({
  view,
  evaluationExpiry,
  disabled,
  onReview,
}: {
  view: OccurrencesView
  evaluationExpiry: string | null
  disabled: boolean
  onReview: (command: Configure) => void
}) {
  const { t } = useTranslation()
  const policy = view.policy
  const defaults = policy?.schedule
  const [zone, setZone] = useState(defaults?.zone ?? 'UTC')
  const [time, setTime] = useState(
    defaults ? formatMinute(defaults.minute_of_day) : view.observed_at.slice(11, 16)
  )
  const [grace, setGrace] = useState(String(defaults?.grace_minutes ?? 30))
  const [enabled, setEnabled] = useState<Schedule['triggers']>(defaults?.triggers ?? ['schedule'])
  const [quietStart, setQuietStart] = useState(optionalTime(defaults?.quiet_start_minute ?? null))
  const [quietEnd, setQuietEnd] = useState(optionalTime(defaults?.quiet_end_minute ?? null))
  const [noticeLimit, setNoticeLimit] = useState(String(defaults?.max_notices_per_day ?? 1))
  const [limit, setLimit] = useState(String(policy?.max_occurrences ?? 1))
  const [kind, setKind] = useState<Configure['grant_kind']>(policy?.grant_kind ?? 'named')
  const [reuse, setReuse] = useState('')
  const initialExpiry = (policy?.expires_at ?? evaluationExpiry ?? '').slice(0, 19)
  const [expiry, setExpiry] = useState(initialExpiry)
  const [error, setError] = useState(false)

  function review() {
    const command: Configure = {
      operation: 'configure',
      grant_kind: kind,
      reuse_grant_id: kind === 'reusable' ? reuse.trim() || null : null,
      expires_at:
        policy && expiry === initialExpiry
          ? policy.expires_at
          : expiry + (expiry.length === 16 ? ':00Z' : 'Z'),
      max_occurrences: Number(limit),
      schedule: {
        zone: zone.trim(),
        minute_of_day: parseMinute(time),
        grace_minutes: Number(grace),
        triggers: enabled,
        quiet_start_minute: quietStart ? parseMinute(quietStart) : null,
        quiet_end_minute: quietEnd ? parseMinute(quietEnd) : null,
        max_notices_per_day: Number(noticeLimit),
      },
    }
    if (
      !validConfiguration({ ...command, ...occurrenceBinding(view) }) ||
      !validGrantTime(command.expires_at, Date.parse(evaluationExpiry ?? ''))
    ) {
      setError(true)
      return
    }
    setError(false)
    onReview(command)
  }

  return (
    <form
      onSubmit={event => {
        event.preventDefault()
        review()
      }}
    >
      <fieldset disabled={disabled} className="space-y-3">
        <div className="grid gap-3 sm:grid-cols-2">
          <Field label={t(prefix + 'zone')}>
            <input
              className={inputClass}
              value={zone}
              required
              onChange={event => setZone(event.target.value)}
            />
          </Field>
          <Field label={t(prefix + 'dailyTime')}>
            <input
              className={inputClass}
              type="time"
              value={time}
              required
              onChange={event => setTime(event.target.value)}
            />
          </Field>
          <Field label={t(prefix + 'grace')}>
            <input
              className={inputClass}
              type="number"
              value={grace}
              min={1}
              max={120}
              required
              onChange={event => setGrace(event.target.value)}
            />
          </Field>
          <Field label={t(prefix + 'limit')}>
            <input
              className={inputClass}
              type="number"
              value={limit}
              min={1}
              max={3}
              required
              onChange={event => setLimit(event.target.value)}
            />
          </Field>
          <Field label={t(prefix + 'quietStart')}>
            <input
              className={inputClass}
              type="time"
              value={quietStart}
              onChange={event => setQuietStart(event.target.value)}
            />
          </Field>
          <Field label={t(prefix + 'quietEnd')}>
            <input
              className={inputClass}
              type="time"
              value={quietEnd}
              onChange={event => setQuietEnd(event.target.value)}
            />
          </Field>
          <Field label={t(prefix + 'noticeLimit')}>
            <input
              className={inputClass}
              type="number"
              value={noticeLimit}
              min={1}
              max={3}
              required
              onChange={event => setNoticeLimit(event.target.value)}
            />
          </Field>
          <Field label={t(prefix + 'expiry')}>
            <input
              className={inputClass}
              type="datetime-local"
              step={1}
              value={expiry}
              required
              onChange={event => setExpiry(event.target.value)}
            />
          </Field>
          <Field label={t(prefix + 'grantKind')}>
            <select
              className={inputClass}
              value={kind}
              onChange={event => setKind(event.target.value === 'reusable' ? 'reusable' : 'named')}
            >
              <option value="named">{t(prefix + 'named')}</option>
              <option value="reusable">{t(prefix + 'reusable')}</option>
            </select>
          </Field>
          {kind === 'reusable' && (
            <Field label={t(prefix + 'reuseGrant')} hint={t(prefix + 'reuseHint')}>
              <input
                className={inputClass}
                value={reuse}
                onChange={event => setReuse(event.target.value)}
              />
            </Field>
          )}
        </div>
        <fieldset className="flex flex-wrap gap-x-4 gap-y-2">
          <legend className="mb-2 text-sm font-medium">{t(prefix + 'triggers')}</legend>
          {triggers.map(trigger => (
            <label key={trigger} className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={enabled.includes(trigger)}
                onChange={event => {
                  setEnabled(
                    event.target.checked
                      ? [...enabled, trigger]
                      : enabled.filter(value => value !== trigger)
                  )
                }}
              />
              {t(prefix + trigger)}
            </label>
          ))}
        </fieldset>
        {error && <InlineAlert tone="warning">{t(prefix + 'invalidConfiguration')}</InlineAlert>}
        <Button type="submit" disabled={disabled}>
          {t(prefix + 'configure')}
        </Button>
      </fieldset>
    </form>
  )
}

function TimeFact({ label, value }: { label: string; value: string | null }) {
  const { t } = useTranslation()
  return (
    <div className="flex flex-wrap gap-x-2">
      <dt>{label}</dt>
      <dd>{value ? <time dateTime={value}>{utcLabel(value)}</time> : t(prefix + 'none')}</dd>
    </div>
  )
}

function GrantDetails({
  grant,
}: {
  grant: Pick<Configure, 'grant_kind' | 'expires_at' | 'schedule'> & {
    reuse_grant_id?: string | null
    grant_id?: string
  }
}) {
  const { t } = useTranslation()
  const { schedule, grant_kind: kind, expires_at: expiry } = grant
  const id = grant.reuse_grant_id ?? grant.grant_id
  return (
    <div className="space-y-1 text-sm">
      <p>
        {t(prefix + kind)}
        {id && (
          <>
            {' '}
            · <span className="break-all">{id}</span>
          </>
        )}
      </p>
      <dl>
        <TimeFact label={t(prefix + 'expiry')} value={expiry} />
      </dl>
      <p>
        {t(prefix + 'scheduleSummary', {
          at: formatMinute(schedule.minute_of_day),
          zone: schedule.zone,
          grace: schedule.grace_minutes,
        })}
      </p>
      <p>{schedule.triggers.map(trigger => t(prefix + trigger)).join(' · ')}</p>
      {schedule.quiet_start_minute !== null && schedule.quiet_end_minute !== null && (
        <p>
          {t(prefix + 'quietSummary', {
            start: formatMinute(schedule.quiet_start_minute),
            end: formatMinute(schedule.quiet_end_minute),
          })}
        </p>
      )}
      <p>{t(prefix + 'noticeLimitSummary', { limit: schedule.max_notices_per_day })}</p>
    </div>
  )
}

function OccurrenceRow({
  row,
  targets,
  inspection,
  writable,
  busy,
  submit,
  download,
}: {
  row: Occurrence
  targets: OccurrencesView['fake_targets']
  inspection: boolean
  writable: boolean
  busy: boolean
  submit: (action: OccurrenceAction) => void
  download: (row: Occurrence) => void
}) {
  const { t } = useTranslation()
  const [selection, setSelection] = useState('')
  const target = selection === '' ? undefined : targets[Number(selection)]
  const notice = row.notice
  const canPrepare =
    notice && !notice.fake && (notice.state === 'available' || notice.state === 'acknowledged')
  return (
    <li className="space-y-2 py-3 text-sm">
      <div className="flex flex-wrap items-center gap-2">
        <time dateTime={row.slot_at}>{utcLabel(row.slot_at)}</time>
        <StatusChip>{t(prefix + row.disposition)}</StatusChip>
        {row.work_state && <StatusChip>{t(prefix + row.work_state)}</StatusChip>}
      </div>
      <p className="text-muted-foreground">
        {t(prefix + row.trigger)} · {t(prefix + 'revision', { revision: row.policy_revision })}
      </p>
      {row.reason && <p className="break-words">{row.reason}</p>}
      {row.run_id && row.work_state === 'complete' && (
        <Button variant="secondary" disabled={busy} onClick={() => download(row)}>
          {t(prefix + 'download')}
        </Button>
      )}
      {notice && (
        <div className="space-y-2">
          <StatusChip>{t(prefix + 'notice_' + notice.state)}</StatusChip>
          {notice.reason && <p className="break-words">{notice.reason}</p>}
          <dl>
            {notice.available_at && (
              <TimeFact label={t(prefix + 'availableAt')} value={notice.available_at} />
            )}
            {notice.acknowledged_at && (
              <TimeFact label={t(prefix + 'acknowledgedAt')} value={notice.acknowledged_at} />
            )}
          </dl>
          {notice.fake && (
            <div className="break-words">
              <p>{t(prefix + 'fakeStatus', { status: notice.fake.status })}</p>
              <p>
                {t(prefix + 'fakeCertainty', {
                  certainty: notice.fake.effect_certainty ?? t(prefix + 'unknown'),
                })}
              </p>
            </div>
          )}
          {!inspection && notice.state === 'available' && (
            <Button
              variant="secondary"
              disabled={!writable}
              onClick={() => submit({ operation: 'acknowledge', notice_id: notice.notice_id })}
            >
              {t(prefix + 'acknowledge')}
            </Button>
          )}
          {!inspection && canPrepare && targets.length > 0 && (
            <div className="space-y-2">
              <Field label={t(prefix + 'fakeTarget')} hint={t(prefix + 'fakeHint')}>
                <select
                  className={inputClass}
                  value={selection}
                  disabled={!writable}
                  onChange={event => setSelection(event.target.value)}
                >
                  <option value="">{t(prefix + 'selectTarget')}</option>
                  {targets.map(({ target, audience }, index) => (
                    <option key={JSON.stringify([target, audience])} value={index}>
                      {target} · {audience}
                    </option>
                  ))}
                </select>
              </Field>
              <Button
                variant="secondary"
                disabled={!writable || !target}
                onClick={() =>
                  target &&
                  submit({ operation: 'prepare_fake', notice_id: notice.notice_id, ...target })
                }
              >
                {t(prefix + 'prepare_fake')}
              </Button>
            </div>
          )}
        </div>
      )}
    </li>
  )
}
