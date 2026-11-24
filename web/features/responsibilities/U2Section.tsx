'use client'
import { useCallback, useLayoutEffect, useRef, useState, type ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { PAGE_SECTION_TITLE_CLASS } from '@/components/layout/FeaturePage'
import { RECOVERY_PRINCIPAL_CHANGED } from '@/lib/recovery-principal'
import { Button, InlineAlert, StatusChip } from '@/shared/ui'
import { ReadFailure } from './api'
import { useEffectsStrings } from './effectsStrings'
import type { Summary } from './model'
import { forgetU2, newId, readU2Original, rememberU2, type U2Original } from './pending'
import { artifactAccessChanged } from './stream'
import { readU2, readU2Artifact, u2Disposition, type U2Artifact, type U2View } from './u2Api'
import { readU2Evidence } from './u2Evidence'
import { U2SourceEvidence } from './U2SourceEvidence'
import type { Qualified } from './useAvailability'

type Props = {
  gate: Qualified
  record: Summary
  evidenceRouteQuery?: string
  readCurrent: boolean
  startDisabled: boolean
  showUnavailable?: boolean
}
type Ready = { kind: 'ready'; view: U2View; checkedAt: number }
type Read =
  | { kind: 'loading' | 'hidden' | 'unavailable' | 'failed' | 'mismatch' }
  | { kind: 'checkingAccess' | 'accessFailed'; previous: Ready | null }
  | Ready
type Loaded = { view: U2View; saved: U2Original | null }
type ReadWatch = {
  signal: AbortSignal
  view: U2View | null
  pathname: string
  load: () => Promise<Loaded | undefined>
  hide: () => void
}
const statusLabels = {
  not_started: 'Not started',
  queued: 'Queued',
  running: 'Running',
  paused: 'Paused',
  blocked: 'Blocked',
  complete: 'Complete',
  cancelled: 'Cancelled',
  done: 'Done',
  interrupted: 'Interrupted',
} as const
const stageLabels = {
  learning: 'Learning fit',
  access: 'Access and limitations',
  synthesis: 'Synthesis',
  challenge: 'Challenge',
} as const
const notices = {
  confirmed: 'The saved start was confirmed.',
  refused: 'The start was refused.',
  retryRefused: 'The retry was refused. You can still check the saved result.',
  downloadFailed: 'The artifact could not be downloaded. Refresh the study and try again.',
} as const
const prefix = 'responsibilitiesU2.'
const accessRetryDelays = [1_000, 2_000, 4_000]

function saveBlob(blob: Blob, name: U2Artifact['name']) {
  const href = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = href
  link.download = name
  document.body.append(link)
  try {
    link.click()
  } finally {
    link.remove()
    setTimeout(() => URL.revokeObjectURL(href), 0)
  }
}

function denied(error: unknown) {
  return error instanceof ReadFailure && (error.status === 401 || error.status === 403)
}

export default function U2Section(props: Props) {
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
  return <U2Panel key={key} {...props} />
}

function U2Panel({ gate, record, evidenceRouteQuery, readCurrent, startDisabled, showUnavailable }: Props) {
  const { owner, current, availability } = gate
  const { responsibility_id: id, scope_version: scope, control_version: control } = record
  const epoch = availability.store_epoch
  const { t } = useTranslation()
  const strings = useEffectsStrings()
  const monitor = useRef<ReadWatch | null>(null)
  const activeRequest = useRef<AbortSignal | null>(null)
  const freshness = useRef(0)
  const [read, setRead] = useState<Read>({ kind: 'loading' })
  const [original, setOriginal] = useState<U2Original | null>(null)
  const [storageFailed, setStorageFailed] = useState(false)
  const [confirmed, setConfirmed] = useState(false)
  const [busy, setBusy] = useState(false)
  const [notice, setNotice] = useState<keyof typeof notices | null>(null)
  const [evidenceEpoch, setEvidenceEpoch] = useState(0)
  const evidenceEnabled = evidenceRouteQuery !== undefined
  const writableParent =
    readCurrent &&
    !startDisabled &&
    !availability.read_only &&
    record.state === 'waiting' &&
    record.blocker === 'execution_unavailable'

  const live = useCallback((signal: AbortSignal) => !signal.aborted && current(), [current])

  useLayoutEffect(() => {
    const lifetime = new AbortController()
    const watch: ReadWatch = { signal: lifetime.signal, view: null, pathname: window.location.pathname, load, hide }
    monitor.current = watch
    let request: { controller: AbortController; result: Promise<Loaded | undefined> } | undefined
    let latest: Ready | null = null
    let initial = true
    let generation = 0
    let accessUnconfirmed = false
    let repairAttempt: number | null = null
    let retryDelay = 0
    let timer: number | undefined
    let resumeRead = false

    function clearRead() {
      window.clearTimeout(timer)
      timer = undefined
      request?.controller.abort()
      request = undefined
    }

    function hide(kind: 'hidden' | 'unavailable' = 'hidden') {
      lifetime.abort()
      clearRead()
      watch.view = null
      latest = null
      setRead({ kind })
      setOriginal(null)
    }

    function load() {
      if (!live(watch.signal) || timer !== undefined) return Promise.resolve(undefined)
      if (document.hidden) {
        resumeRead = true
        return Promise.resolve(undefined)
      }
      if (request) return request.result
      resumeRead = false
      if (accessUnconfirmed) setRead({ kind: 'checkingAccess', previous: latest })
      const controller = new AbortController()
      const result = requestView(controller, generation)
      request = { controller, result }
      return result
    }

    async function requestView(controller: AbortController, version: number) {
      const visibleRead = () => !controller.signal.aborted && live(watch.signal) && !document.hidden
      try {
        const view = await readU2(owner, id, controller.signal)
        if (!visibleRead()) return
        if (!view) {
          hide(initial ? 'unavailable' : 'hidden')
          return
        }
        if (version !== generation) return
        initial = false
        const matches = view.scope_version === scope && view.control_version === control
        repairAttempt = null
        accessUnconfirmed = false
        latest = matches ? { kind: 'ready', view, checkedAt: Date.now() } : null
        watch.view = latest?.view ?? null
        setRead(latest ?? { kind: 'mismatch' })
        try {
          const saved = readU2Original(owner, epoch, id)
          setOriginal(saved)
          setStorageFailed(false)
          if (matches) return { view, saved }
        } catch {
          setStorageFailed(true)
        }
      } catch (error) {
        if (!visibleRead()) return
        if (denied(error)) {
          hide()
          return
        }
        if (version !== generation) return
        const nextDelay = repairAttempt === null ? undefined : accessRetryDelays[repairAttempt]
        if (nextDelay !== undefined) retryDelay = nextDelay
        else {
          watch.view = null
          repairAttempt = null
          setRead(accessUnconfirmed ? { kind: 'accessFailed', previous: latest } : { kind: 'failed' })
        }
      } finally {
        if (request?.controller === controller) {
          request = undefined
          scheduleRepair()
        }
      }
    }

    function scheduleRepair() {
      if (repairAttempt === null || !live(watch.signal) || document.hidden || request || timer !== undefined) return
      if (retryDelay === 0) void load()
      else timer = window.setTimeout(() => {
        timer = undefined
        retryDelay = 0
        if (repairAttempt !== null) repairAttempt += 1
        scheduleRepair()
      }, retryDelay)
    }

    const invalidateEvidence = () => {
      if (evidenceEnabled) setEvidenceEpoch(epoch => epoch + 1)
    }
    const boundary = () => {
      if (!current()) hide()
    }
    const popped = () => {
      boundary()
      if (evidenceEnabled) {
        freshness.current += 1
        invalidateEvidence()
      }
    }
    const changed = (event: Event) => {
      if (!live(watch.signal) || (event as CustomEvent).detail !== owner.reviewedContext) return
      freshness.current += 1
      invalidateEvidence()
      generation += 1
      accessUnconfirmed = true
      watch.view = null
      if (repairAttempt === null) {
        repairAttempt = 0
        retryDelay = 0
        setRead({ kind: 'checkingAccess', previous: latest })
      }
      scheduleRepair()
    }
    const visibility = () => {
      if (!live(watch.signal)) return
      if (document.hidden) {
        freshness.current += 1
        invalidateEvidence()
        if (request) resumeRead = true
        clearRead()
      } else if (repairAttempt !== null) scheduleRepair()
      else if (resumeRead) void load()
    }

    window.addEventListener(RECOVERY_PRINCIPAL_CHANGED, boundary)
    window.addEventListener('popstate', popped)
    window.addEventListener(artifactAccessChanged, changed)
    document.addEventListener('visibilitychange', visibility)
    setRead({ kind: 'loading' })
    setOriginal(null)
    setBusy(false)
    void load()
    return () => {
      lifetime.abort()
      clearRead()
      monitor.current = null
      window.removeEventListener(RECOVERY_PRINCIPAL_CHANGED, boundary)
      window.removeEventListener('popstate', popped)
      window.removeEventListener(artifactAccessChanged, changed)
      document.removeEventListener('visibilitychange', visibility)
    }
  }, [control, current, epoch, evidenceEnabled, id, live, owner, scope])

  useLayoutEffect(() => {
    freshness.current += 1
  }, [readCurrent, writableParent])

  async function work(action: (watch: ReadWatch) => Promise<unknown>, expectedView?: U2View) {
    const watch = monitor.current
    if (
      !watch || !live(watch.signal) || activeRequest.current === watch.signal || document.hidden ||
      (expectedView && watch.view !== expectedView)
    ) return
    const { signal } = watch
    activeRequest.current = signal
    setBusy(true)
    setNotice(null)
    try {
      await action(watch)
    } finally {
      if (activeRequest.current === signal) {
        activeRequest.current = null
        if (live(signal)) setBusy(false)
      }
    }
  }

  async function settle(saved: U2Original, watch: ReadWatch, action: 'start' | 'retry' | 'lookup') {
    const { signal } = watch
    const result = await u2Disposition(owner, id, saved, signal, action !== 'lookup')
    if (!live(signal)) return
    if (result === 'denied') {
      watch.hide()
    } else if (result === 'refused' && action === 'retry') {
      setNotice('retryRefused')
      await watch.load()
    } else if (result !== 'unresolved') {
      try {
        forgetU2(owner, epoch, id, saved.command_id)
        setOriginal(null)
      } catch {
        setStorageFailed(true)
      }
      if (result === 'confirmed' && saved.scope_version === scope) setConfirmed(true)
      setNotice(result)
      await watch.load()
    }
  }

  if (!strings || !current() || read.kind === 'loading' || read.kind === 'hidden') return null
  if (read.kind === 'unavailable') {
    return showUnavailable && readCurrent ? (
      <p role="status" className="text-sm text-muted-foreground">
        {t('responsibilities.outputsUnavailable', 'No outputs are available for this responsibility.')}
      </p>
    ) : null
  }
  const view = read.kind === 'ready' ? read.view : null
  const run = view?.run_id
  const source = evidenceEnabled && view?.status === 'complete' && view.verification && readCurrent
    ? view.artifacts.find(artifact => artifact.name === 'sources.jsonl')
    : undefined
  const accessNeedsCheck = read.kind === 'checkingAccess' || read.kind === 'accessFailed'
  const observed = accessNeedsCheck ? read.previous : read.kind === 'ready' ? read : null
  const inspection = availability.read_only || !!view?.read_only
  const canSubmit =
    view?.status === 'not_started' &&
    view.execution_authority === null &&
    writableParent &&
    !inspection &&
    !storageFailed &&
    !confirmed &&
    !busy
  const canStart = canSubmit && !original
  const canRetry =
    canSubmit && original?.scope_version === scope && original.control_version === control

  function writeWindowOpen() {
    return Date.now() < Date.parse(availability.evaluation_expires_at ?? '')
  }

  function start() {
    if (!view || !canStart || !writeWindowOpen()) return
    void work(async watch => {
      let saved: U2Original
      try {
        const command = { command_id: newId(), scope_version: scope, control_version: control }
        rememberU2(owner, epoch, id, command)
        saved = command
        setOriginal(saved)
      } catch {
        setStorageFailed(true)
        return
      }
      await settle(saved, watch, 'start')
    }, view)
  }

  function retry(saved: U2Original) {
    if (!view || !canRetry || !writeWindowOpen()) return
    void work(async watch => {
      const revision = freshness.current
      const fresh = await watch.load()
      if (
        !live(watch.signal) ||
        freshness.current !== revision ||
        !writeWindowOpen() ||
        !fresh ||
        fresh.view.read_only ||
        fresh.view.execution_authority !== null ||
        fresh.view.status !== 'not_started' ||
        fresh.saved?.command_id !== saved.command_id ||
        fresh.saved.scope_version !== saved.scope_version ||
        fresh.saved.control_version !== saved.control_version
      )
        return
      await settle(saved, watch, 'retry')
    }, view)
  }

  function download(artifact: U2Artifact) {
    if (!view?.run_id || !readCurrent || busy) return
    const run = view.run_id
    void work(async watch => {
      const revision = freshness.current
      const stillCurrent = () => live(watch.signal) && freshness.current === revision && !document.hidden
      try {
        const blob = await readU2Artifact(owner, id, run, artifact, watch.signal)
        if (stillCurrent()) saveBlob(blob, artifact.name)
      } catch (error) {
        if (!stillCurrent()) return
        if (denied(error)) watch.hide()
        else setNotice('downloadFailed')
      }
    }, view)
  }

  async function inspectEvidence(run: string, artifact: U2Artifact, signal: AbortSignal) {
    const watch = monitor.current
    if (!watch) return
    const revision = freshness.current
    const stillCurrent = () => {
      if (signal.aborted || !live(watch.signal) || !readCurrent ||
        window.location.pathname !== watch.pathname ||
        new URLSearchParams(window.location.search).toString() !== evidenceRouteQuery ||
        freshness.current !== revision || document.hidden || watch.view?.status !== 'complete' ||
        watch.view.run_id !== run) return false
      return watch.view.artifacts.some(candidate => candidate.name === artifact.name &&
        candidate.bytes === artifact.bytes && candidate.sha256 === artifact.sha256)
    }
    if (!stillCurrent()) return
    try {
      const records = await readU2Evidence(owner, id, run, artifact, signal)
      if (stillCurrent()) return records
    } catch (error) {
      if (!stillCurrent()) return
      if (denied(error)) watch.hide()
      else throw error
    }
  }

  const title = t(prefix + 'title', 'U2 learning-resource study')
  return (
    <section className="min-w-0 space-y-3 border-t border-border pt-5" aria-label={title}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className={PAGE_SECTION_TITLE_CLASS}>{title}</h3>
        <Button variant="secondary" disabled={busy || read.kind === 'checkingAccess'} onClick={() => void work(watch => watch.load())}>
          {accessNeedsCheck ? t(prefix + 'refreshAccess') : t(prefix + 'refresh', 'Refresh U2')}
        </Button>
      </div>
      <p className="text-sm text-muted-foreground">{t(prefix + 'description')}</p>
      {inspection && (
        <InlineAlert>{t('responsibilities.inspectionOnly', 'Inspection only')}</InlineAlert>
      )}
      {read.kind === 'mismatch' || !readCurrent ? (
        <InlineAlert tone="warning">
          {t(prefix + 'stale', 'Refresh after the responsibility view catches up.')}
        </InlineAlert>
      ) : read.kind === 'checkingAccess' ? (
        <p role="status" className="text-sm text-muted-foreground">{t(prefix + 'checkingAccess')}</p>
      ) : read.kind === 'accessFailed' ? (
        <InlineAlert tone="warning">{t(prefix + 'accessFailed')}</InlineAlert>
      ) : read.kind === 'failed' ? (
        <InlineAlert tone="warning">
          {t(prefix + 'readFailed', 'The U2 study could not be loaded.')}
        </InlineAlert>
      ) : null}
      {storageFailed && (
        <InlineAlert tone="warning">
          {t(prefix + 'storageFailed', 'This tab could not safely store or recover a start command.')}
        </InlineAlert>
      )}
      {notice && (
        <InlineAlert tone={notice === 'confirmed' ? 'success' : 'warning'}>
          {t(prefix + notice, notices[notice])}
        </InlineAlert>
      )}
      {original && (
        <InlineAlert tone="warning">
          {t('responsibilities.receiptPending', 'The start is not confirmed yet.')}{' '}
          <span className="break-all text-xs">{original.command_id}</span>
          <div className="mt-2 flex flex-wrap gap-2">
            <Button
              variant="secondary"
              disabled={busy}
              onClick={() => void work(watch => settle(original, watch, 'lookup'))}
            >
              {t('responsibilities.checkReceipt', 'Check saved result')}
            </Button>
            {original.control_version !== undefined && (
              <Button variant="secondary" disabled={!canRetry} onClick={() => retry(original)}>
                {t(prefix + 'retrySavedStart', 'Retry saved start')}
              </Button>
            )}
          </div>
        </InlineAlert>
      )}
      {view?.status === 'not_started' && (
        <Button disabled={!canStart} onClick={start}>
          {t(prefix + 'start', 'Start U2 study')}
        </Button>
      )}
      {observed && readCurrent && (
        <StudyDetails
          view={observed.view}
          checkedAt={observed.checkedAt}
          accessCurrent={!!view}
          busy={busy}
          download={download}
          sourcePreview={source && run && (
            <U2SourceEvidence
              key={JSON.stringify([evidenceEpoch, evidenceRouteQuery, run, source.bytes, source.sha256])}
              run={run}
              disabled={busy}
              read={signal => inspectEvidence(run, source, signal)}
            />
          )}
        />
      )}
    </section>
  )
}

function StudyDetails({
  view,
  checkedAt,
  accessCurrent,
  busy,
  download,
  sourcePreview,
}: {
  view: U2View
  checkedAt: number
  accessCurrent: boolean
  busy: boolean
  download: (artifact: U2Artifact) => void
  sourcePreview: ReactNode
}) {
  const { t, i18n } = useTranslation()
  const { assumptions, verification, execution_authority: authority } = view
  const status = (value: keyof typeof statusLabels) => t(prefix + 'status.' + value, statusLabels[value])
  const time = (value: string) => (
    <time dateTime={value}>{new Date(value).toLocaleString(i18n.language)}</time>
  )
  const assumptionsRows = [
    [t(prefix + 'background', 'Background'), assumptions.background],
    [t(prefix + 'goal', 'Goal'), assumptions.goal],
    [t(prefix + 'language', 'Language'), assumptions.language],
    [t(prefix + 'accessibility', 'Accessibility'), assumptions.accessibility],
    [t(prefix + 'timeBudget', 'Study time (minutes)'), assumptions.time_minutes.toLocaleString(i18n.language)],
  ]
  const verificationRows = verification && [
    [t(prefix + 'mechanical', 'Mechanical checks'), t(prefix + 'passed', 'Passed')],
    [
      t(prefix + 'substantive', 'Substantive check'),
      verification.substantive === 'fixture_supported'
        ? t(prefix + 'fixtureSupported', 'Fixture-supported')
        : t(prefix + 'inconclusive', 'Inconclusive'),
    ],
    [t(prefix + 'acceptance', 'Human acceptance'), t(prefix + 'notRecorded', 'Not recorded')],
  ]
  if (verification && verificationRows && accessCurrent) {
    const delivery = verification.delivery === 'owner_download_withdrawn'
      ? t(prefix + 'downloadsWithdrawn', 'All downloads were withdrawn.')
      : verification.delivery === 'owner_download_partial'
        ? t(prefix + 'downloadsPartial', 'Some downloads were withdrawn.')
        : t(prefix + 'downloadAvailable', 'Owner download available; nothing sent externally')
    verificationRows.push([t(prefix + 'delivery', 'Delivery'), delivery])
  }
  return (
    <>
      <div className="space-y-1 text-sm" role="status">
        <StatusChip>{status(view.status)}</StatusChip>
        <p className="text-muted-foreground">
          {t(prefix + 'lastChecked', {
            defaultValue: 'Last checked {{checkedAt}}. Refresh for current progress.',
            checkedAt: new Date(checkedAt).toLocaleString(i18n.language),
          })}
        </p>
        {authority ? (
          <>
            <p>
              {authority === 'frozen'
                ? t(prefix + 'executionFrozen', 'Execution frozen for inspection.')
                : t(prefix + 'executionExpired', 'The study deadline has passed.')}
            </p>
            <p>
              {t(prefix + 'retainedSlots', {
                defaultValue: 'Execution slots retained · {{slots}}',
                slots: view.retained_execution_slots.toLocaleString(i18n.language),
              })}
            </p>
          </>
        ) : view.reason && <p className="[overflow-wrap:anywhere]">{view.reason}</p>}
        {view.started_at && (
          <p>{t(prefix + 'started', 'Started:')} {time(view.started_at)}</p>
        )}
        {view.deadline_at && (
          <p>{t(prefix + 'deadline', 'Deadline:')} {time(view.deadline_at)}</p>
        )}
      </div>
      <h4 className="text-sm font-medium">{t(prefix + 'assumptions', 'Learner assumptions')}</h4>
      <dl className="space-y-1 text-sm">
        {assumptionsRows.map(([label, value]) => (
          <div className="[overflow-wrap:anywhere]" key={label}>
            <dt className="inline text-muted-foreground">{label}: </dt>
            <dd className="inline">{value}</dd>
          </div>
        ))}
      </dl>
      {!!view.attempts.length && (
        <>
          <h4 className="text-sm font-medium">{t(prefix + 'attempts', 'Stage attempts')}</h4>
          <ol className="divide-y divide-border text-sm">
            {view.attempts.map(attempt => (
              <li className="space-y-1 py-2 [overflow-wrap:anywhere]" key={attempt.stage + ':' + attempt.attempt_no}>
                <div className="flex flex-wrap items-center gap-2">
                  <span>
                    {t(prefix + 'stage.' + attempt.stage, stageLabels[attempt.stage])}{' '}
                    #{attempt.attempt_no.toLocaleString(i18n.language)}
                  </span>
                  <StatusChip>
                    {authority && attempt.status === 'running'
                      ? t(prefix + 'recordedRunning', 'Last recorded as running')
                      : status(attempt.status)}
                  </StatusChip>
                </div>
                <p className="text-xs text-muted-foreground">
                  {time(attempt.started_at)}
                  {attempt.finished_at && <> – {time(attempt.finished_at)}</>}
                </p>
                <code className="text-xs text-muted-foreground">{attempt.worker_id}</code>
                {attempt.reason && <p>{attempt.reason}</p>}
                {attempt.checkpoint_sha256 && (
                  <p className="text-xs text-muted-foreground">
                    {t(prefix + 'checkpoint', 'Checkpoint SHA-256:')} <code>{attempt.checkpoint_sha256}</code>
                  </p>
                )}
              </li>
            ))}
          </ol>
        </>
      )}
      {verificationRows && (
        <>
          <h4 className="text-sm font-medium">{t(prefix + 'verification', 'Verification')}</h4>
          <dl className="space-y-1 text-sm">
            {verificationRows.map(([label, value]) => (
              <div key={label}>
                <dt className="inline text-muted-foreground">{label}: </dt>
                <dd className="inline">{value}</dd>
              </div>
            ))}
          </dl>
        </>
      )}
      {accessCurrent && view.run_id && !!view.artifacts.length && (
        <>
          <h4 className="text-sm font-medium">{t(prefix + 'artifacts', 'Owner artifacts')}</h4>
          <ul className="space-y-2">
            {view.artifacts.map(artifact => (
              <li className="space-y-1" key={artifact.name}>
                <Button
                  variant="secondary"
                  disabled={busy}
                  aria-label={t(prefix + 'download', { defaultValue: 'Download {{name}}', name: artifact.name })}
                  onClick={() => download(artifact)}
                >
                  {artifact.name}
                </Button>
                <p className="text-xs text-muted-foreground [overflow-wrap:anywhere]">
                  {t(prefix + 'bytes', {
                    defaultValue: '{{size}} bytes',
                    size: artifact.bytes.toLocaleString(i18n.language),
                  })}{' · '}
                  {t(prefix + 'sha256', 'SHA-256:')} <code>{artifact.sha256}</code>
                </p>
                {artifact.name === 'sources.jsonl' && sourcePreview}
              </li>
            ))}
          </ul>
        </>
      )}
    </>
  )
}
