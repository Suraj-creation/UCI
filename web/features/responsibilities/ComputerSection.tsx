'use client'
import { useCallback, useId, useLayoutEffect, useRef, useState, type FormEvent } from 'react'
import Link from 'next/link'
import { useTranslation } from 'react-i18next'
import { PAGE_SECTION_TITLE_CLASS } from '@/components/layout/FeaturePage'
import { RECOVERY_PRINCIPAL_CHANGED } from '@/lib/recovery-principal'
import { Button, Field, InlineAlert, StatusChip } from '@/shared/ui'
import { ReadFailure } from './api'
import {
  computerAccessDenied,
  computerDisposition,
  computerRecoveryKey,
  forgetComputerCommand,
  readComputer,
  readComputerArtifact,
  readComputerRecovery,
  rememberComputerCommand,
  validComputerDraft,
  type ComputerAction,
  type ComputerEnvelope,
  type ComputerRecovery,
  type ComputerRun,
  type ComputerView,
  type ReadingWindow,
} from './computerApi'
import type { Summary } from './model'
import { newId } from './pending'
import type { Qualified } from './useAvailability'

type Props = {
  gate: Qualified
  record: Summary
  writeDisabled: boolean
  viewHref?: string
  focused?: boolean
}
type Read =
  { kind: 'loading' | 'hidden' | 'checking' | 'failed' } | { kind: 'ready'; view: ComputerView }
type Monitor = {
  signal: AbortSignal
  view: ComputerView | null
  working: boolean
  refresh: (invalidate?: boolean) => void
  hide: () => void
}
type Notice = 'confirmed' | 'refused' | 'downloadFailed'

const prefix = 'responsibilitiesComputer.'
const runChanged = 'deeptutor:responsibility-computer-changed'
const queuedOrExecuting = (run: ComputerRun) =>
  run.status === 'queued' || run.status === 'executing'
const cleanupNeeded = (run: ComputerRun) => run.status === 'cleanup_required'
const canCancel = (run: ComputerRun) =>
  queuedOrExecuting(run) ||
  run.status === 'owner_control' ||
  run.status === 'stopping' ||
  cleanupNeeded(run)
const pollFast = (run: ComputerRun) => canCancel(run) || run.status === 'stopping'
const inputClass =
  'min-h-11 w-full min-w-0 rounded-lg border border-input bg-background px-3 py-2 text-base focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-60'
const buttonClass = 'min-h-11 max-w-full whitespace-normal'

function FixtureForm({
  run,
  disabled,
  submit,
}: {
  run: ComputerRun
  disabled: boolean
  submit: (action: ComputerAction) => void
}) {
  const { t } = useTranslation()
  const [draft, setDraft] = useState(run.draft ?? 'North reading room')
  const [window, setWindow] = useState<ReadingWindow>(run.window ?? 'morning')
  const saved = run.stage === 'filled' && run.draft === draft && run.window === window
  const valid = validComputerDraft(draft)
  const revision = { run_id: run.run_id, expected_revision: run.revision }

  function fill(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!disabled && valid && !saved) submit({ operation: 'fill', ...revision, draft, window })
  }

  return (
    <form onSubmit={fill} className="space-y-3 rounded-lg border border-border p-3">
      <div className="flex flex-wrap items-start gap-3">
        <Field
          label={t(prefix + 'draft')}
          hint={t(prefix + 'draftHint')}
          className="min-w-0 flex-[2_1_14rem]"
        >
          <input
            className={inputClass}
            value={draft}
            maxLength={80}
            disabled={disabled}
            autoComplete="off"
            spellCheck={false}
            onChange={event => setDraft(event.target.value)}
          />
        </Field>
        <Field label={t(prefix + 'window')} className="min-w-0 flex-1 basis-32">
          <select
            className={inputClass}
            disabled={disabled}
            value={window}
            onChange={event =>
              setWindow(event.target.value === 'afternoon' ? 'afternoon' : 'morning')
            }
          >
            <option value="morning">{t(prefix + 'morning')}</option>
            <option value="afternoon">{t(prefix + 'afternoon')}</option>
          </select>
        </Field>
      </div>
      <div className="flex flex-wrap gap-2">
        <Button
          type="submit"
          variant="secondary"
          className={buttonClass}
          disabled={disabled || !valid || saved}
        >
          {t(prefix + 'fill')}
        </Button>
        {run.stage === 'filled' && (
          <Button
            className={buttonClass}
            disabled={disabled || !saved}
            onClick={() => submit({ operation: 'generate', ...revision })}
          >
            {t(prefix + 'generate')}
          </Button>
        )}
      </div>
    </form>
  )
}

export default function ComputerSection(props: Props) {
  const {
    gate: { owner, availability, current },
    record,
  } = props
  if (!owner.reviewedContext || !current()) return null
  const key = JSON.stringify([
    owner.principal,
    owner.workspace,
    owner.reviewedContext,
    availability.store_epoch,
    availability.read_only,
    record.responsibility_id,
    record.scope_version,
    record.control_version,
  ])
  return <ComputerPanel key={key} {...props} />
}

function ComputerPanel({ gate, record, writeDisabled, viewHref, focused }: Props) {
  const { owner, availability, current } = gate
  const { responsibility_id: id, scope_version: scope, control_version: control } = record
  const storageKey = computerRecoveryKey(owner, availability.store_epoch, id)
  const stopKey = storageKey + '/stop'
  const { t, i18n } = useTranslation()
  const titleId = useId()
  const monitor = useRef<Monitor | null>(null)
  const [read, setRead] = useState<Read>({ kind: 'loading' })
  const [notice, setNotice] = useState<Notice | null>(null)
  const [pending, setPending] = useState<ComputerRecovery | null>(null)
  const [pendingStop, setPendingStop] = useState<ComputerRecovery | null>(null)
  const [storageFailed, setStorageFailed] = useState(false)
  const [busy, setBusy] = useState(false)
  const reloadRecovery = useCallback(() => {
    try {
      setPending(readComputerRecovery(storageKey))
      setPendingStop(readComputerRecovery(stopKey))
      setStorageFailed(false)
    } catch {
      setStorageFailed(true)
    }
  }, [storageKey, stopKey])

  useLayoutEffect(() => {
    const lifetime = new AbortController()
    const watch: Monitor = { signal: lifetime.signal, refresh, hide, view: null, working: false }
    monitor.current = watch
    let request: AbortController | undefined
    let timer: number | undefined

    function publish(next: Read) {
      watch.view = next.kind === 'ready' ? next.view : null
      setRead(next)
    }
    function clearRead() {
      window.clearTimeout(timer)
      request?.abort()
      request = undefined
    }
    function hide() {
      lifetime.abort()
      clearRead()
      publish({ kind: 'hidden' })
    }
    function live() {
      if (lifetime.signal.aborted) return false
      if (current()) return true
      hide()
      return false
    }
    async function poll() {
      if (!live() || document.hidden || request) return
      const next = new AbortController()
      request = next
      let delay = 10_000
      try {
        const value = await readComputer(owner, id, next.signal)
        if (next.signal.aborted || !live() || document.hidden) return
        if (value.scope_version !== scope || value.control_version !== control) {
          publish({ kind: 'checking' })
          return
        }
        publish({ kind: 'ready', view: value })
        if (value.run && pollFast(value.run)) delay = 2_000
      } catch (error) {
        if (next.signal.aborted || !live()) return
        if (computerAccessDenied(error) || (error instanceof ReadFailure && error.status === 404))
          hide()
        else publish({ kind: 'failed' })
      } finally {
        if (request === next) {
          request = undefined
          if (!document.hidden && live()) timer = window.setTimeout(poll, delay)
        }
      }
    }
    function refresh(invalidate = false) {
      if (!live()) return
      if (invalidate) {
        clearRead()
        publish({ kind: 'checking' })
      } else window.clearTimeout(timer)
      void poll()
    }
    const boundary = () => {
      live()
    }
    const changed = () => refresh()
    const visibility = () => {
      if (!live()) return
      if (document.hidden) {
        clearRead()
        if (watch.view) publish({ kind: 'checking' })
      } else refresh()
    }
    publish({ kind: 'loading' })
    setNotice(null)
    setBusy(false)
    reloadRecovery()
    window.addEventListener(RECOVERY_PRINCIPAL_CHANGED, boundary)
    window.addEventListener('popstate', boundary)
    window.addEventListener(runChanged, changed)
    document.addEventListener('visibilitychange', visibility)
    void poll()
    return () => {
      lifetime.abort()
      clearRead()
      monitor.current = null
      window.removeEventListener(RECOVERY_PRINCIPAL_CHANGED, boundary)
      window.removeEventListener('popstate', boundary)
      window.removeEventListener(runChanged, changed)
      document.removeEventListener('visibilitychange', visibility)
    }
  }, [control, current, id, owner, reloadRecovery, scope])

  const live = (watch: Monitor) => !watch.signal.aborted && current()
  const view = read.kind === 'ready' ? read.view : null
  const run = view?.run
  const inspection = availability.read_only || !!view?.read_only
  const writeOpen = () => Date.now() < Date.parse(availability.evaluation_expires_at ?? '')
  const stoppable =
    !!view &&
    !inspection &&
    !writeDisabled &&
    !pendingStop &&
    !storageFailed &&
    !busy &&
    writeOpen()
  const writable = stoppable && !pending
  const recover = pendingStop ?? pending

  async function work(action: (watch: Monitor) => Promise<void>) {
    const watch = monitor.current
    if (!watch || !live(watch) || watch.working || document.hidden || watch.view !== view) return
    watch.working = true
    setBusy(true)
    setNotice(null)
    try {
      await action(watch)
    } finally {
      watch.working = false
      if (live(watch)) setBusy(false)
    }
  }

  async function settle(
    watch: Monitor,
    original: ComputerRecovery,
    key: string,
    envelope?: ComputerEnvelope
  ) {
    let result = await computerDisposition(owner, id, original, watch.signal, envelope)
    if (!live(watch)) return
    if (envelope && result === 'unresolved')
      result = await computerDisposition(owner, id, original, watch.signal)
    if (!live(watch)) return
    if (result === 'denied') {
      watch.hide()
      return
    }
    if (result !== 'unresolved') {
      try {
        forgetComputerCommand(key, original)
        if (key === stopKey) setPendingStop(null)
        else setPending(null)
      } catch {
        setStorageFailed(true)
      }
      setNotice(result)
    }
    watch.refresh(true)
  }

  function submit(action: ComputerAction) {
    const stopping = action.operation === 'cancel'
    if (!view || !(stopping ? stoppable : writable) || !writeOpen()) return
    const key = stopping ? stopKey : storageKey
    void work(async watch => {
      let envelope: ComputerEnvelope
      let original: ComputerRecovery
      try {
        envelope = {
          command_id: newId(),
          command: {
            ...action,
            expected_scope_version: view.scope_version,
            expected_control_version: view.control_version,
          },
        }
        original = rememberComputerCommand(key, envelope)
      } catch {
        setStorageFailed(true)
        return
      }
      if (stopping) setPendingStop(original)
      else setPending(original)
      await settle(watch, original, key, envelope)
    })
  }

  function refresh() {
    const watch = monitor.current
    if (!watch || !live(watch) || watch.working) return
    reloadRecovery()
    watch.refresh(true)
  }

  function download(runId: string, artifact: ComputerRun['artifact']) {
    if (!artifact) return
    void work(async watch => {
      try {
        const blob = await readComputerArtifact(owner, id, runId, artifact, watch.signal)
        const latest = watch.view?.run
        const visible =
          (latest?.status === 'completed' &&
            latest.run_id === runId &&
            latest.artifact?.sha256 === artifact.sha256) ||
          watch.view?.previous_reports.some(
            report =>
              report.readable &&
              report.run_id === runId &&
              report.artifact.sha256 === artifact.sha256
          )
        if (!live(watch) || document.hidden || !visible) return
        const href = URL.createObjectURL(blob)
        const link = document.createElement('a')
        link.href = href
        link.download = artifact.name
        document.body.append(link)
        try {
          link.click()
        } finally {
          link.remove()
          window.setTimeout(() => URL.revokeObjectURL(href), 0)
        }
      } catch (error) {
        if (!live(watch)) return
        if (computerAccessDenied(error)) watch.hide()
        else {
          setNotice('downloadFailed')
          if (error instanceof ReadFailure && error.status === 404) watch.refresh(true)
        }
      }
    })
  }

  if (!current() || read.kind === 'hidden' || read.kind === 'loading') return null
  const ownerForm =
    run?.status === 'owner_control' &&
    run.mode === 'owner' &&
    !run.in_flight &&
    run.stage !== 'generated'
  const artifact = run?.status === 'completed' ? run.artifact : null
  const date = (value: string) => new Date(value).toLocaleString(i18n.language)
  return (
    <section aria-labelledby={titleId} className="min-w-0 space-y-3 border-t border-border pt-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 id={titleId} className={PAGE_SECTION_TITLE_CLASS}>
          {t(prefix + 'title')}
        </h3>
        {viewHref && (
          <Link href={viewHref} prefetch={false} className="text-sm underline">
            {t(focused ? 'responsibilities.currentScope' : prefix + 'focus')}
          </Link>
        )}
        <Button variant="secondary" className={buttonClass} disabled={busy} onClick={refresh}>
          {t(prefix + 'refresh')}
        </Button>
      </div>
      {inspection && <InlineAlert>{t('responsibilities.inspectionOnly')}</InlineAlert>}
      {read.kind === 'failed' && (
        <InlineAlert tone="warning">{t(prefix + 'unavailable')}</InlineAlert>
      )}
      {read.kind === 'checking' && (
        <p role="status" className="text-sm">
          {t(prefix + 'checking')}
        </p>
      )}
      {storageFailed && <InlineAlert tone="warning">{t(prefix + 'storageFailed')}</InlineAlert>}
      {notice && (
        <InlineAlert tone={notice === 'confirmed' ? 'success' : 'warning'}>
          {t(prefix + notice)}
        </InlineAlert>
      )}
      {recover && (view || read.kind === 'failed') && !busy && (
        <InlineAlert tone="warning">
          <p>{t(prefix + 'unresolved')}</p>
          <Button
            variant="secondary"
            className="mt-2 min-h-11"
            onClick={() =>
              void work(watch => settle(watch, recover, pendingStop ? stopKey : storageKey))
            }
          >
            {t(prefix + 'checkReceipt')}
          </Button>
        </InlineAlert>
      )}
      {view && (
        <>
          <p className="text-sm text-muted-foreground">{t(prefix + 'fixture')}</p>
          <div role="status" className="flex flex-wrap items-center gap-x-3 gap-y-1 text-sm">
            <StatusChip>{t(prefix + (run ? 'status.' + run.status : 'idle'))}</StatusChip>
            {run && queuedOrExecuting(run) && (
              <span>{t(prefix + (run.mode === 'agent' ? 'agentRun' : 'ownerStep'))}</span>
            )}
            {run && <span>{t(prefix + 'stage.' + run.stage)}</span>}
            {run?.in_flight && (
              <span className="text-muted-foreground">{t(prefix + 'action.' + run.in_flight)}</span>
            )}
          </div>
          {!inspection && (
            <div className="flex flex-wrap gap-2 empty:hidden">
              {view.can_start && (
                <Button
                  className={buttonClass}
                  disabled={!writable}
                  onClick={() => submit({ operation: 'start' })}
                >
                  {t(prefix + 'start')}
                </Button>
              )}
              {run && queuedOrExecuting(run) && run.mode === 'agent' && (
                <Button
                  className={buttonClass}
                  disabled={!writable}
                  onClick={() => submit({ operation: 'takeover', run_id: run.run_id })}
                >
                  {t(prefix + 'takeover')}
                </Button>
              )}
              {run && canCancel(run) && (
                <Button
                  variant="secondary"
                  className={buttonClass}
                  disabled={!stoppable}
                  onClick={() => submit({ operation: 'cancel', run_id: run.run_id })}
                >
                  {t(prefix + (cleanupNeeded(run) ? 'retryCleanup' : 'cancel'))}
                </Button>
              )}
            </div>
          )}
          {ownerForm && !inspection && (
            <FixtureForm
              key={run.run_id + ':' + run.revision}
              run={run}
              disabled={!writable}
              submit={submit}
            />
          )}
          {run && (!ownerForm || inspection) && (run.draft || run.window) && (
            <dl className="flex flex-wrap gap-x-6 gap-y-2 text-sm">
              {run.draft && (
                <div className="min-w-0">
                  <dt className="font-medium">{t(prefix + 'draft')}</dt>
                  <dd className="break-words [overflow-wrap:anywhere]">{run.draft}</dd>
                </div>
              )}
              {run.window && (
                <div>
                  <dt className="font-medium">{t(prefix + 'window')}</dt>
                  <dd>{t(prefix + run.window)}</dd>
                </div>
              )}
            </dl>
          )}
          {run && artifact && (
            <div className="space-y-2 rounded-lg border border-border p-3">
              <p className="break-words text-sm font-medium">{artifact.name}</p>
              <div className="flex flex-wrap gap-2">
                <Button
                  variant="secondary"
                  className={buttonClass}
                  disabled={busy}
                  onClick={() => download(run.run_id, artifact)}
                >
                  {t(prefix + 'download')}
                </Button>
                {!inspection && (
                  <Button
                    variant="secondary"
                    className={buttonClass}
                    disabled={!writable}
                    onClick={() => submit({ operation: 'withdraw', run_id: run.run_id })}
                  >
                    {t(prefix + 'withdraw')}
                  </Button>
                )}
              </div>
            </div>
          )}
          {!!view.previous_reports.length && (
            <details className="text-sm">
              <summary className="min-h-11 cursor-pointer py-3 font-medium">
                {t('responsibilitiesMemory.artifacts')}
              </summary>
              {view.previous_reports.map(report => (
                <div key={report.run_id} className="space-y-2 border-t border-border py-2">
                  <p className="break-words">
                    {report.artifact.name} · {report.run_id}
                  </p>
                  <div className="flex flex-wrap gap-2">
                    {report.readable && (
                      <Button
                        variant="secondary"
                        disabled={busy}
                        className={buttonClass}
                        onClick={() => download(report.run_id, report.artifact)}
                      >
                        {t(prefix + 'download')}
                      </Button>
                    )}
                    {!inspection && (
                      <Button
                        variant="secondary"
                        disabled={!writable}
                        className={buttonClass}
                        onClick={() => submit({ operation: 'withdraw', run_id: report.run_id })}
                      >
                        {t(prefix + 'withdraw')}
                      </Button>
                    )}
                  </div>
                </div>
              ))}
            </details>
          )}
          {run && (
            <details className="text-sm">
              <summary className="min-h-11 cursor-pointer py-3 font-medium">
                {t(prefix + 'activity')}
              </summary>
              <p className="text-xs text-muted-foreground">
                {t(prefix + 'expires', { time: date(run.expires_at) })}
              </p>
              {run.reason && (
                <p className="break-words text-muted-foreground [overflow-wrap:anywhere]">
                  {run.reason}
                </p>
              )}
              <ol className="divide-y divide-border">
                {[...run.events]
                  .sort((a, b) => b.sequence - a.sequence)
                  .slice(0, 8)
                  .map(event => (
                    <li
                      key={event.sequence}
                      className="flex flex-wrap justify-between gap-x-3 py-2"
                    >
                      <span>
                        {t(prefix + 'status.' + event.status)}
                        {event.action && <> · {t(prefix + 'action.' + event.action)}</>}
                      </span>
                      <time className="text-xs text-muted-foreground" dateTime={event.at}>
                        {date(event.at)}
                      </time>
                    </li>
                  ))}
              </ol>
            </details>
          )}
        </>
      )}
    </section>
  )
}
