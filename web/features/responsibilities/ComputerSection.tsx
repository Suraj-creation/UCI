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
  keepComputerControl,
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
  | { kind: 'loading' | 'hidden' | 'failed' }
  | { kind: 'checking'; form?: ComputerRun }
  | { kind: 'ready'; view: ComputerView }
type CommandLane = 'forward' | 'stop'
type Monitor = {
  signal: AbortSignal
  view: ComputerView | null
  generation: number
  working: Set<CommandLane>
  refresh: (invalidate?: boolean) => void
  hide: () => void
  clearContact: () => void
}
type Notice = 'confirmed' | 'takeoverSaved' | 'cancelSaved' | 'refused' | 'downloadFailed'

const prefix = 'responsibilitiesComputer.'
const runChanged = 'deeptutor:responsibility-computer-changed'
const queuedOrExecuting = (run: ComputerRun) =>
  run.status === 'queued' || run.status === 'executing'
const cleanupNeeded = (run: ComputerRun) => run.status === 'cleanup_required'
const canCancel = (run: ComputerRun) =>
  queuedOrExecuting(run) ||
  run.status === 'owner_control' ||
  (run.status === 'stopping' && run.reason === 'owner_takeover') ||
  (cleanupNeeded(run) && run.reason !== 'job_identity_conflict')
const pollFast = (run: ComputerRun) => canCancel(run) || run.status === 'stopping'
const editableRun = (view: ComputerView | null) => {
  const run = view?.run
  return !view?.read_only && view?.runtime.available && (!view.session_control || view.session_control.role === 'controller') && run?.status === 'owner_control' &&
    run.mode === 'owner' && !run.in_flight && run.stage !== 'generated' ? run : undefined
}
const inputClass =
  'min-h-11 w-full min-w-0 rounded-lg border border-input bg-background px-3 py-2 text-base focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-60'
const buttonClass = 'min-h-11 max-w-full whitespace-normal'
const runReasons: Record<string, string> = {
  evaluation_expired: 'expired',
  step_unconfirmed: 'unconfirmed',
  cancelled_outcome_unknown: 'unconfirmed',
  owner_restart_outcome_unknown: 'unconfirmed',
  owner_restart: 'restarted',
  controller_contact_lost: 'contactLost',
  cleanup_unconfirmed: 'cleanup',
  process_stop_unconfirmed: 'processStop',
  scratch_cleanup_unconfirmed: 'scratchCleanup',
  profile_cleanup_unconfirmed: 'profileCleanup',
  job_identity_conflict: 'quarantined',
  account_access_lost: 'authority',
  scope_revised: 'authority',
  parent_control_changed: 'authority',
  payer_authority_lost: 'authority',
}

function FixtureForm({
  run,
  disabled,
  checking,
  submit,
}: {
  run: ComputerRun
  disabled: boolean
  checking: boolean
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
    <form onSubmit={fill} aria-busy={checking} className="space-y-3 rounded-lg border border-border p-3">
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
            autoComplete="off"
            spellCheck={false}
            onChange={event => setDraft(event.target.value)}
          />
        </Field>
        <Field label={t(prefix + 'window')} className="min-w-0 flex-1 basis-32">
          <select
            className={inputClass}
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
  const cleanupHelpId = useId()
  const heading = useRef<HTMLHeadingElement>(null)
  const focusedAction = useRef<HTMLButtonElement | null>(null)
  const monitor = useRef<Monitor | null>(null)
  const [read, setRead] = useState<Read>({ kind: 'loading' })
  const [notice, setNotice] = useState<Notice | null>(null)
  const [pending, setPending] = useState<ComputerRecovery | null>(null)
  const [pendingStop, setPendingStop] = useState<ComputerRecovery | null>(null)
  const [storageFailed, setStorageFailed] = useState(false)
  const [busy, setBusy] = useState(false)
  const [stopBusy, setStopBusy] = useState(false)
  useLayoutEffect(() => {
    const action = focusedAction.current
    if (!action) return
    if (action.isConnected) {
      if (!busy && !stopBusy && read.kind !== 'checking') focusedAction.current = null
      return
    }
    focusedAction.current = null
    if (current() && document.activeElement === document.body)
      heading.current?.focus({ preventScroll: true })
  }, [busy, current, read, stopBusy])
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
    const watch: Monitor = {
      signal: lifetime.signal, refresh, hide, clearContact, view: null, generation: 0, working: new Set(),
    }
    monitor.current = watch
    let request: AbortController | undefined
    let timer: number | undefined
    let heartbeatTimer: number | undefined
    let contact: { run: string; interval: string; requests: AbortController; until: number } | undefined

    function publish(next: Read) {
      watch.view = next.kind === 'ready' ? next.view : null
      setRead(next)
    }
    function clearRead() {
      window.clearTimeout(timer)
      request?.abort()
      request = undefined
    }
    function clearContact() {
      window.clearTimeout(heartbeatTimer)
      contact?.requests.abort()
      contact = undefined
    }
    function hide() {
      lifetime.abort()
      clearRead()
      clearContact()
      publish({ kind: 'hidden' })
    }
    function live() {
      if (lifetime.signal.aborted) return false
      if (current()) return true
      hide()
      return false
    }
    async function renewContact(confirmed: NonNullable<typeof contact>) {
      if (contact !== confirmed || !live() || document.hidden) return
      if (Date.now() >= confirmed.until) {
        clearContact()
        return
      }
      let delay = 4_000
      try {
        await keepComputerControl(owner, id, confirmed.run, confirmed.interval, confirmed.requests.signal)
        confirmed.until = Date.now() + 15_000
      } catch (error) {
        if (confirmed.requests.signal.aborted || !live()) return
        if (computerAccessDenied(error) || (error instanceof ReadFailure && error.status === 404)) {
          hide()
          return
        }
        if (error instanceof ReadFailure && error.status === 409) {
          clearContact()
          publish({ kind: 'checking' })
          refresh(true)
          return
        }
        delay = 750
      }
      if (contact === confirmed && !document.hidden && live()) {
        heartbeatTimer = window.setTimeout(() => void renewContact(confirmed), delay)
      }
    }
    function observeController(value: ComputerView) {
      const run = value.run
      const controller = value.session_control
      if (!run || controller?.role !== 'controller' || !controller.interval_id ||
          value.read_only || !value.runtime.available || run.mode !== 'owner' ||
          !['owner_control', 'queued', 'executing'].includes(run.status)) {
        clearContact()
        return
      }
      if (contact?.run === run.run_id && contact.interval === controller.interval_id) return
      clearContact()
      contact = {
        run: run.run_id,
        interval: controller.interval_id,
        requests: new AbortController(),
        until: Date.now() + 15_000,
      }
      void renewContact(contact)
    }
    async function poll() {
      if (!live() || document.hidden || request) return
      const next = new AbortController()
      const generation = watch.generation
      request = next
      let delay = contact ? 3_000 : 10_000
      try {
        const value = await readComputer(owner, id, next.signal)
        if (next.signal.aborted || !live() || document.hidden || generation !== watch.generation) return
        if (value.scope_version !== scope || value.control_version !== control) {
          clearContact()
          publish({ kind: 'checking' })
          return
        }
        observeController(value)
        publish({ kind: 'ready', view: value })
        if (value.run && pollFast(value.run)) delay = value.session_control ? 3_000 : 2_000
      } catch (error) {
        if (next.signal.aborted || !live() || generation !== watch.generation) return
        if (computerAccessDenied(error) || (error instanceof ReadFailure && error.status === 404))
          hide()
        else publish({ kind: 'failed' })
      } finally {
        if (request === next) {
          request = undefined
          if (!document.hidden && live()) {
            if (generation !== watch.generation) void poll()
            else timer = window.setTimeout(poll, delay)
          }
        }
      }
    }
    function refresh(invalidate = false) {
      if (!live()) return
      window.clearTimeout(timer)
      if (invalidate) {
        watch.generation += 1
        const form = editableRun(watch.view)
        watch.view = null
        setRead(previous => previous.kind === 'checking' ? previous : { kind: 'checking', form })
      }
      void poll()
    }
    const boundary = () => {
      live()
    }
    const changed = () => refresh(true)
    const visibility = () => {
      if (!live()) return
      if (document.hidden) {
        clearRead()
        clearContact()
        watch.generation += 1
        publish({ kind: 'checking' })
      } else refresh()
    }
    publish({ kind: 'loading' })
    setNotice(null)
    setBusy(false)
    setStopBusy(false)
    reloadRecovery()
    window.addEventListener(RECOVERY_PRINCIPAL_CHANGED, boundary)
    window.addEventListener('popstate', boundary)
    window.addEventListener(runChanged, changed)
    document.addEventListener('visibilitychange', visibility)
    void poll()
    return () => {
      lifetime.abort()
      clearRead()
      clearContact()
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
    !stopBusy &&
    writeOpen()
  const writable = stoppable && !pending && !busy
  const runnable = writable && !!view?.runtime.available
  const recoverForward = busy ? null : pending
  const recoverStop = stopBusy ? null : pendingStop

  async function work(action: (watch: Monitor) => Promise<void>, lane: CommandLane = 'forward') {
    const watch = monitor.current
    if (!watch || !live(watch) || watch.working.has(lane) || document.hidden || watch.view !== view) return
    watch.working.add(lane)
    const setLaneBusy = lane === 'stop' ? setStopBusy : setBusy
    setLaneBusy(true)
    setNotice(null)
    try {
      await action(watch)
    } finally {
      watch.working.delete(lane)
      if (live(watch)) setLaneBusy(false)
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
    if (result === 'confirmed' && (original.operation === 'handback' || original.operation === 'cancel')) {
      watch.clearContact()
    }
    if (result !== 'unresolved') {
      try {
        forgetComputerCommand(key, original)
        if (key === stopKey) setPendingStop(null)
        else setPending(null)
      } catch {
        setStorageFailed(true)
      }
      setNotice(
        result === 'confirmed' && original.operation === 'takeover' ? 'takeoverSaved'
          : result === 'confirmed' && original.operation === 'cancel' ? 'cancelSaved' : result
      )
    }
    watch.refresh(true)
  }

  function submit(action: ComputerAction, origin?: HTMLButtonElement) {
    const stopping = action.operation === 'cancel'
    const allowed = stopping ? stoppable : action.operation === 'withdraw' ? writable : runnable
    if (!view || !allowed || !writeOpen()) return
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
      if (origin && document.activeElement === origin) focusedAction.current = origin
      if (stopping) setPendingStop(original)
      else setPending(original)
      await settle(watch, original, key, envelope)
    }, stopping ? 'stop' : 'forward')
  }

  function refresh() {
    const watch = monitor.current
    if (!watch || !live(watch)) return
    reloadRecovery()
    watch.refresh(true)
  }

  function download(runId: string, artifact: ComputerRun['artifact']) {
    if (!artifact) return
    void work(async watch => {
      const generation = watch.generation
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
        if (!live(watch) || generation !== watch.generation || document.hidden || !visible) return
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
        if (!live(watch) || generation !== watch.generation || document.hidden) return
        if (computerAccessDenied(error)) watch.hide()
        else {
          setNotice('downloadFailed')
          if (error instanceof ReadFailure && error.status === 404) watch.refresh(true)
        }
      }
    })
  }

  if (!current() || read.kind === 'hidden' || read.kind === 'loading') return null
  const ownerForm = read.kind === 'checking' ? read.form : editableRun(view)
  const artifact = run?.status === 'completed' ? run.artifact : null
  const cleanupRequired = run?.status === 'cleanup_required'
  const cleanupRetrying = run?.status === 'stopping' && run.reason === 'cleanup_retry_in_progress'
  const showCleanupAction = !inspection && cleanupRequired && canCancel(run)
  const runReason = run?.reason && Object.hasOwn(runReasons, run.reason) ? runReasons[run.reason] : null
  const statusKey = cleanupRetrying ? 'cleanupRetrying' : run ? 'status.' + run.status : 'idle'
  const date = (value: string) => new Date(value).toLocaleString(i18n.language)
  return (
    <section aria-labelledby={titleId} className="min-w-0 space-y-3 border-t border-border pt-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 ref={heading} id={titleId} tabIndex={-1} className={PAGE_SECTION_TITLE_CLASS}>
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
        <InlineAlert tone={notice === 'refused' || notice === 'downloadFailed' ? 'warning' : 'success'}>
          {t(prefix + notice)}
        </InlineAlert>
      )}
      {(recoverForward || recoverStop) && (view || read.kind === 'failed') && (
        <InlineAlert tone="warning">
          {recoverForward && (
            <p>{t(prefix + (recoverForward.operation === 'takeover' ? 'takeoverUnresolved' : 'unresolved'))}</p>
          )}
          {recoverStop && <p>{t(prefix + 'cancelUnresolved')}</p>}
          <div className="mt-2 flex flex-wrap gap-2">
            {recoverForward && (
              <Button variant="secondary" className={buttonClass}
                onClick={() => void work(watch => settle(watch, recoverForward, storageKey))}>
                {t(prefix + 'checkReceipt')}
              </Button>
            )}
            {recoverStop && (
              <Button variant="secondary" className={buttonClass}
                onClick={() => void work(watch => settle(watch, recoverStop, stopKey), 'stop')}>
                {t(prefix + 'checkStopReceipt')}
              </Button>
            )}
          </div>
        </InlineAlert>
      )}
      {view && (
        <>
          <p className="text-sm text-muted-foreground">{t(prefix + 'fixture')}</p>
          {!view.runtime.available && (
            <InlineAlert tone="warning">{t(prefix + 'runtimeUnavailable')}</InlineAlert>
          )}
          <details className="space-y-2 text-sm">
            <summary className="min-h-11 cursor-pointer py-3 font-medium">{t(prefix + 'runtime')}</summary>
            <p>{t(prefix + 'runtimeIdentity', { version: view.runtime.browser_version, build: view.runtime.windows_build })}</p>
            <p>{t(prefix + 'runtimeSupported')}</p>
            <p>{t(prefix + 'runtimeNetwork')}</p>
            <p className="text-muted-foreground">{t(prefix + (view.session_control ? 'sealedHandoff' : 'runtimeLimited'))}</p>
            <p className="break-all font-mono text-xs text-muted-foreground">SHA-256 {view.runtime.image_sha256}</p>
          </details>
          <div role="status" className="flex flex-wrap items-center gap-x-3 gap-y-1 text-sm">
            <StatusChip>{t(prefix + statusKey)}</StatusChip>
            {run && queuedOrExecuting(run) && (
              <span>{t(prefix + (run.mode === 'agent' ? 'agentRun' : 'ownerStep'))}</span>
            )}
            {view.session_control?.role === 'sign_in' && <span>{t(prefix + 'signInAgain')}</span>}
            {view.session_control && run?.status === 'owner_control' && (
              <span>{t(prefix + (view.session_control.role === 'controller' ? 'thisSession' : 'otherSession'))}</span>
            )}
            {run?.reason === 'controller_contact_lost' && <span>{t(prefix + 'reason.contactLost')}</span>}
            {run && <span>{t(prefix + 'stage.' + run.stage)}</span>}
            {run?.in_flight && (
              <span className="text-muted-foreground">{t(prefix + 'action.' + run.in_flight)}</span>
            )}
            {run?.status === 'stopping' && (
              <p className="w-full text-muted-foreground">
                {t(prefix + (cleanupRetrying ? 'awaitingCleanup' : 'awaitingStop'))}
              </p>
            )}
            {cleanupRequired && (
              <p className="w-full text-muted-foreground">{t(prefix + 'reason.' + (runReason ?? 'cleanup'))}</p>
            )}
          </div>
          {!inspection && (
            <div className="flex flex-wrap gap-2 empty:hidden">
              {view.can_start && (
                <Button
                  className={buttonClass}
                  disabled={!runnable}
                  onClick={() => submit({ operation: 'start', expected_runtime: view.runtime.qualification })}
                >
                  {t(prefix + (run?.status === 'cancelled' ? 'startNew' : 'start'))}
                </Button>
              )}
              {view.runtime.available && view.session_control?.role !== 'sign_in' && run && queuedOrExecuting(run) && run.mode === 'agent' && (
                <Button
                  className={buttonClass}
                  disabled={!runnable}
                  onClick={event => submit({
                    operation: 'takeover', run_id: run.run_id,
                    ...(view.session_control ? { expected_revision: run.revision } : {}),
                  }, event.currentTarget)}
                >
                  {t(prefix + 'takeover')}
                </Button>
              )}
              {run?.status === 'owner_control' && view.session_control?.role === 'controller' && (
                <Button className={buttonClass} disabled={!runnable} onClick={event => submit({
                  operation: 'handback', run_id: run.run_id, expected_revision: run.revision,
                }, event.currentTarget)}>
                  {t(prefix + 'handback')}
                </Button>
              )}
              {run && canCancel(run) && (
                <Button
                  variant="secondary"
                  className={buttonClass}
                  disabled={!stoppable}
                  aria-describedby={showCleanupAction ? cleanupHelpId : undefined}
                  onClick={event => submit({ operation: 'cancel', run_id: run.run_id }, event.currentTarget)}
                >
                  {t(prefix + (cleanupNeeded(run) ? 'retryCleanup' : 'cancel'))}
                </Button>
              )}
            </div>
          )}
          {showCleanupAction && (
            <p id={cleanupHelpId} className="text-sm text-muted-foreground">
              {t(prefix + 'cleanupCancels')}
            </p>
          )}
        </>
      )}
      {ownerForm && !inspection && (
        <FixtureForm
          key={ownerForm.run_id + ':' + ownerForm.revision}
          run={ownerForm}
          disabled={!runnable}
          checking={read.kind === 'checking'}
          submit={submit}
        />
      )}
      {view && (
        <>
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
              {runReason && !cleanupRequired && (
                <p className="break-words text-muted-foreground [overflow-wrap:anywhere]">
                  {t(prefix + 'reason.' + runReason)}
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
