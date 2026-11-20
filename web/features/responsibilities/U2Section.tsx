'use client'
import { useCallback, useLayoutEffect, useRef, useState } from 'react'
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
import type { Qualified } from './useAvailability'

type Props = {
  gate: Qualified
  record: Summary
  readCurrent: boolean
  startDisabled: boolean
}
type Read =
  | { kind: 'loading' | 'checking' | 'hidden' | 'failed' | 'mismatch' }
  | { kind: 'ready'; view: U2View; checkedAt: number }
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

function U2Panel({ gate, record, readCurrent, startDisabled }: Props) {
  const { owner, current, availability } = gate
  const { responsibility_id: id, scope_version: scope, control_version: control } = record
  const epoch = availability.store_epoch
  const { t } = useTranslation()
  const strings = useEffectsStrings()
  const lifetime = useRef<AbortController | null>(null)
  const activeRequest = useRef<AbortSignal | null>(null)
  const freshness = useRef(0)
  const readVersion = useRef(0)
  const [read, setRead] = useState<Read>({ kind: 'loading' })
  const [original, setOriginal] = useState<U2Original | null>(null)
  const [storageFailed, setStorageFailed] = useState(false)
  const [confirmed, setConfirmed] = useState(false)
  const [busy, setBusy] = useState(false)
  const [notice, setNotice] = useState<keyof typeof notices | null>(null)
  const writableParent =
    readCurrent &&
    !startDisabled &&
    !availability.read_only &&
    record.state === 'waiting' &&
    record.blocker === 'execution_unavailable'

  const live = useCallback((signal: AbortSignal) => !signal.aborted && current(), [current])
  const load = useCallback(
    async (signal: AbortSignal) => {
      if (!live(signal)) return
      const version = ++readVersion.current
      const currentRead = () => live(signal) && version === readVersion.current
      try {
        const view = await readU2(owner, id, signal)
        if (!currentRead()) return
        if (!view) {
          setRead({ kind: 'hidden' })
          setOriginal(null)
          return
        }
        const matches = view.scope_version === scope && view.control_version === control
        setRead(matches ? { kind: 'ready', view, checkedAt: Date.now() } : { kind: 'mismatch' })
        try {
          const saved = readU2Original(owner, epoch, id)
          setOriginal(saved)
          setStorageFailed(false)
          if (matches) return { view, saved }
        } catch {
          setStorageFailed(true)
        }
      } catch (error) {
        if (!currentRead()) return
        if (denied(error)) {
          setRead({ kind: 'hidden' })
          setOriginal(null)
        } else setRead({ kind: 'failed' })
      }
    },
    [control, epoch, id, live, owner, scope]
  )

  useLayoutEffect(() => {
    const abort = new AbortController()
    lifetime.current = abort
    const boundary = () => {
      if (current()) return
      abort.abort()
      setRead({ kind: 'hidden' })
      setOriginal(null)
    }
    const changed = (event: Event) => {
      if (!live(abort.signal) || (event as CustomEvent).detail !== owner.reviewedContext) return
      freshness.current++
      setRead(previous => previous.kind === 'hidden' ? previous : { kind: 'checking' })
      void load(abort.signal)
    }
    window.addEventListener(RECOVERY_PRINCIPAL_CHANGED, boundary)
    window.addEventListener(artifactAccessChanged, changed)
    void load(abort.signal)
    return () => {
      abort.abort()
      window.removeEventListener(RECOVERY_PRINCIPAL_CHANGED, boundary)
      window.removeEventListener(artifactAccessChanged, changed)
    }
  }, [current, live, load, owner.reviewedContext])

  useLayoutEffect(() => {
    freshness.current += 1
  }, [readCurrent, writableParent])

  async function work(action: (signal: AbortSignal) => Promise<unknown>) {
    const signal = lifetime.current?.signal
    if (!signal || !live(signal) || activeRequest.current === signal) return
    activeRequest.current = signal
    setBusy(true)
    setNotice(null)
    try {
      await action(signal)
    } finally {
      if (activeRequest.current === signal) {
        activeRequest.current = null
        if (live(signal)) setBusy(false)
      }
    }
  }

  async function settle(saved: U2Original, signal: AbortSignal, action: 'start' | 'retry' | 'lookup') {
    const result = await u2Disposition(owner, id, saved, signal, action !== 'lookup')
    if (!live(signal)) return
    if (result === 'denied') {
      setRead({ kind: 'hidden' })
      setOriginal(null)
    } else if (result === 'refused' && action === 'retry') {
      setNotice('retryRefused')
      await load(signal)
    } else if (result !== 'unresolved') {
      try {
        forgetU2(owner, epoch, id, saved.command_id)
        setOriginal(null)
      } catch {
        setStorageFailed(true)
      }
      if (result === 'confirmed' && saved.scope_version === scope) setConfirmed(true)
      setNotice(result)
      await load(signal)
    }
  }

  if (!strings || !current() || read.kind === 'loading' || read.kind === 'hidden') return null
  const view = read.kind === 'ready' ? read.view : null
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
    if (!canStart || !writeWindowOpen()) return
    void work(async signal => {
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
      await settle(saved, signal, 'start')
    })
  }

  function retry(saved: U2Original) {
    if (!canRetry || !writeWindowOpen()) return
    void work(async signal => {
      const revision = freshness.current
      const fresh = await load(signal)
      if (
        !live(signal) ||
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
      await settle(saved, signal, 'retry')
    })
  }

  function download(artifact: U2Artifact) {
    if (!view?.run_id || !readCurrent || busy) return
    const run = view.run_id
    void work(async signal => {
      const revision = freshness.current
      const stillCurrent = () => live(signal) && freshness.current === revision
      try {
        const blob = await readU2Artifact(owner, id, run, artifact, signal)
        if (stillCurrent()) saveBlob(blob, artifact.name)
      } catch (error) {
        if (!stillCurrent()) return
        if (denied(error)) {
          setRead({ kind: 'hidden' })
          setOriginal(null)
        } else setNotice('downloadFailed')
      }
    })
  }

  const title = t(prefix + 'title', 'U2 learning-resource study')
  return (
    <section className="min-w-0 space-y-3 border-t border-border pt-5" aria-label={title}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className={PAGE_SECTION_TITLE_CLASS}>{title}</h3>
        <Button variant="secondary" disabled={busy} onClick={() => void work(load)}>
          {t(prefix + 'refresh', 'Refresh U2')}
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
      ) : read.kind === 'checking' ? (
        <p role="status" className="text-sm text-muted-foreground">{t('responsibilities.reconciling')}</p>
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
              onClick={() => void work(signal => settle(original, signal, 'lookup'))}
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
      {read.kind === 'ready' && readCurrent && (
        <StudyDetails view={read.view} checkedAt={read.checkedAt} busy={busy} download={download} />
      )}
    </section>
  )
}

function StudyDetails({
  view,
  checkedAt,
  busy,
  download,
}: {
  view: U2View
  checkedAt: number
  busy: boolean
  download: (artifact: U2Artifact) => void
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
    [
      t(prefix + 'delivery', 'Delivery'),
      verification.delivery === 'owner_download_withdrawn'
        ? t(prefix + 'downloadsWithdrawn', 'All downloads were withdrawn.')
        : verification.delivery === 'owner_download_partial'
          ? t(prefix + 'downloadsPartial', 'Some downloads were withdrawn.')
          : t(prefix + 'downloadAvailable', 'Owner download available; nothing sent externally'),
    ],
  ]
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
      {view.run_id && !!view.artifacts.length && (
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
              </li>
            ))}
          </ul>
        </>
      )}
    </>
  )
}
