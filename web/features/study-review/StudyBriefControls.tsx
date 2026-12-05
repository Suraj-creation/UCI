'use client'

import Link from 'next/link'
import { useCallback, useEffect, useRef, useState, type RefObject } from 'react'
import { useTranslation } from 'react-i18next'
import { randomUuid } from '@/lib/random-uuid'
import { withSessionStorage } from '@/shared/storage'
import { Button, InlineAlert } from '@/shared/ui'
import {
  admitPracticeBrief,
  answerPracticeBrief,
  practiceBriefEnabled,
  previewPracticeBriefSource,
  StudyReviewHttpError,
  studyReviewDenied,
  type BriefAdmission,
  type BriefAnswer,
  type PracticeRoutineSource,
} from './api'
import { briefFocuses, reviewHref, type BriefFocus, type ReviewScope, type ReviewTarget, type StudyBrief } from './model'
import { isReviewScopeCurrent, useStudyReviewRead, useStudyReviewScope } from './useStudyReview'

const focusLabels = {
  explain: 'Explain the idea',
  apply: 'Apply it to an example',
  compare: 'Compare the ideas',
} as const

function commandKey(scope: ReviewScope, kind: 'admit' | 'answer', ...identity: (number | string)[]) {
  return 'aven.study-brief:' + encodeURIComponent(JSON.stringify([scope.principal, scope.workspace, kind, ...identity]))
}

export function readCommand<T>(key: string, validate: (value: T) => boolean): T | null {
  try {
    const raw = withSessionStorage(storage => storage.getItem(key))
    const saved = raw ? JSON.parse(raw) as T : null
    return saved && validate(saved) ? saved : null
  } catch {
    return null
  }
}

export function storeCommand(key: string, command: object): boolean {
  try {
    withSessionStorage(storage => storage.setItem(key, JSON.stringify(command)))
    return true
  } catch {
    return false
  }
}

export function clearCommand(key: string) {
  try {
    withSessionStorage(storage => storage.removeItem(key))
  } catch {
    // A later retry still uses the same saved command.
  }
}

export function useBriefRequest(scope: ReviewScope, refresh: () => void, shared?: RefObject<AbortController | null>) {
  const local = useRef<AbortController | null>(null)
  const controller = shared ?? local
  const [busy, setBusy] = useState(false)
  const [failure, setFailure] = useState(false)

  useEffect(() => () => {
    const operation = controller.current
    controller.current = null
    operation?.abort()
  }, [controller])

  async function run<T>(work: (signal: AbortSignal) => Promise<T>, applied: (value: T) => void, conflict?: () => void) {
    if (controller.current || !isReviewScopeCurrent(scope)) return
    const operation = new AbortController()
    controller.current = operation
    const timeout = setTimeout(() => operation.abort(), 10_000)
    setBusy(true)
    setFailure(false)
    try {
      const result = await work(operation.signal)
      if (!operation.signal.aborted && isReviewScopeCurrent(scope)) applied(result)
    } catch (error) {
      if (controller.current !== operation || !isReviewScopeCurrent(scope)) return
      if (studyReviewDenied(error)) refresh()
      else {
        if (error instanceof StudyReviewHttpError && error.status === 409) conflict?.()
        setFailure(true)
      }
    } finally {
      clearTimeout(timeout)
      if (controller.current === operation) {
        controller.current = null
        setBusy(false)
      }
    }
  }

  return { run, busy, failure, inFlight: () => controller.current !== null }
}

function useBriefAvailability(scope: ReviewScope | null, workspace: string, active = true) {
  const read = useCallback((signal: AbortSignal) => practiceBriefEnabled(workspace, signal), [workspace])
  return useStudyReviewRead(scope, active ? 'practice-brief' : null, read)
}

export function PracticeBriefControls({ workspace, entryId }: { workspace: string; entryId: number }) {
  const scope = useStudyReviewScope(workspace)
  const { view, refresh } = useBriefAvailability(scope, workspace)
  if (!scope || view.kind !== 'ready' || !view.data || !isReviewScopeCurrent(scope)) return null
  return <BriefEntry key={JSON.stringify([scope.principal, workspace, entryId])} scope={scope} entryId={entryId} refresh={refresh} />
}

function BriefEntry({ scope, entryId, refresh }: { scope: ReviewScope; entryId: number; refresh: () => void }) {
  const { t } = useTranslation()
  const { workspace } = scope
  const key = commandKey(scope, 'admit', entryId)
  const [pending, setPending] = useState(() => readCommand<BriefAdmission>(key, value =>
    typeof value.command_id === 'string' && value.practice_entry_id === entryId && /^[0-9a-f]{64}$/.test(value.source_revision),
  ))
  const [source, setSource] = useState<PracticeRoutineSource | null>(null)
  const [host, setHost] = useState<'model' | 'local' | 'managed'>('model')
  const [saved, setSaved] = useState<ReviewTarget | null>(null)
  const [storageFailed, setStorageFailed] = useState(false)
  const { run, busy, failure, inFlight } = useBriefRequest(scope, refresh)

  function start() {
    if (inFlight()) return
    const command = pending ?? (source && {
      command_id: randomUuid(), practice_entry_id: entryId, source_revision: source.source_revision,
      ...(host !== 'model' && source.worker ? { placement: { ...source.worker, host } } : {}),
    })
    if (!command) return
    if (!storeCommand(key, command)) {
      setStorageFailed(true)
      return
    }
    setPending(command)
    setStorageFailed(false)
    void run(signal => admitPracticeBrief(workspace, command, signal), target => {
      clearCommand(key)
      setPending(null)
      setSource(null)
      setSaved(target)
    }, () => {
      clearCommand(key)
      setPending(null)
      setSource(null)
    })
  }

  return <section aria-label={t('Study brief')} className="mt-5 space-y-3 rounded-xl border border-border bg-card p-4">
    <h2 className="font-medium">{t('Study brief')}</h2>
    {storageFailed && <InlineAlert tone="danger">{t('This browser could not save the request for recovery.')}</InlineAlert>}
    {failure && <InlineAlert tone="danger">{pending
      ? t('AVEN could not confirm the save. Retry with the original request.')
      : t('Check this Practice question again before starting a brief.')}</InlineAlert>}
    {saved ? <Link href={reviewHref(saved, workspace)} prefetch={false}
      className="inline-flex min-h-11 items-center font-medium text-primary underline underline-offset-4">{t('Open study brief')}</Link>
      : pending ? <Button variant="secondary" disabled={busy} onClick={start}>{t('Retry starting study brief')}</Button>
        : source ? <div className="space-y-3">
          <p className="break-words text-sm font-medium">{source.source_label}</p>
          {source.worker && <label className="block space-y-1 text-sm">
            <span>{t('Run this brief on')}</span>
            <select className="block min-h-11 w-full rounded-md border border-border bg-background px-2"
              disabled={busy} value={host} onChange={event => setHost(event.target.value as typeof host)}>
              <option value="model">{t('AVEN service with your selected model')}</option>
              <option value="managed">{t('Enrolled worker with cited excerpts')} · {source.worker.worker_id}</option>
              <option value="local">{t('AVEN service with the same excerpt adapter')}</option>
            </select>
            {host === 'managed' && <span className="block">{t('Only this approved question and your focus go to the worker. You can close this client after starting.')}</span>}
          </label>}
          <div className="flex flex-wrap gap-2">
            <Button disabled={busy} onClick={start}>{t('Start study brief')}</Button>
            <Button variant="secondary" disabled={busy} onClick={() => setSource(null)}>{t('Cancel')}</Button>
          </div>
        </div> : <Button variant="secondary" disabled={busy} onClick={() =>
          void run(signal => previewPracticeBriefSource(workspace, entryId, signal), setSource)}>
          {t('Prepare a study brief')}
        </Button>}
  </section>
}

export function StudyBriefQuestion({ scope, target, brief, canWrite, awaitingFocus, refresh, controller }: {
  scope: ReviewScope
  target: ReviewTarget
  brief: StudyBrief
  canWrite: boolean
  awaitingFocus: boolean
  refresh: () => void
  controller: RefObject<AbortController | null>
}) {
  const { t } = useTranslation()
  const key = commandKey(scope, 'answer', target.id, target.revision, brief.blocker_id)
  const [pending, setPending] = useState(() => readCommand<BriefAnswer>(key, value =>
    typeof value.command_id === 'string' && value.revision === target.revision &&
    value.blocker_id === brief.blocker_id && briefFocuses.includes(value.focus),
  ))
  const [focus, setFocus] = useState<BriefFocus | ''>(pending?.focus ?? '')
  const [storageFailed, setStorageFailed] = useState(false)
  const { run, busy, failure, inFlight } = useBriefRequest(scope, refresh, controller)
  const { view } = useBriefAvailability(scope, scope.workspace, canWrite && awaitingFocus)

  useEffect(() => {
    if (brief.focus) clearCommand(key)
  }, [brief.focus, key])

  if (brief.focus) return <InlineAlert tone="success">
    <p>{t('Brief focus saved')}</p>
    <p>{t(focusLabels[brief.focus])}</p>
  </InlineAlert>
  if (!awaitingFocus || !canWrite || view.kind !== 'ready' || !view.data) return null

  function submit() {
    if (!canWrite || !focus || inFlight()) return
    const command = pending ?? { command_id: randomUuid(), revision: target.revision, blocker_id: brief.blocker_id, focus }
    if (!storeCommand(key, command)) {
      setStorageFailed(true)
      return
    }
    setPending(command)
    setStorageFailed(false)
    void run(signal => answerPracticeBrief(scope.workspace, target, command, signal), () => {
      clearCommand(key)
      refresh()
    }, () => {
      clearCommand(key)
      refresh()
    })
  }

  return <form onSubmit={event => { event.preventDefault(); submit() }} className="space-y-3 rounded-xl border border-border p-4">
    <p role="status" className="text-sm font-medium">{t('Needs your focus')}</p>
    {storageFailed && <InlineAlert tone="danger">{t('This browser could not save the request for recovery.')}</InlineAlert>}
    {failure && <InlineAlert tone="danger">{t('AVEN could not confirm the save. Retry with the original request.')}</InlineAlert>}
    <fieldset disabled={busy || !!pending} className="space-y-2">
      <legend className="mb-2 break-words font-medium">
        {brief.question === 'What should this brief focus on?' ? t('What should this brief focus on?') : brief.question}
      </legend>
      {briefFocuses.map(choice => <label key={choice} className="flex min-h-11 items-center gap-2 text-sm">
        <input name="brief-focus" type="radio" value={choice} checked={focus === choice} onChange={() => setFocus(choice)} />
        {t(focusLabels[choice])}
      </label>)}
    </fieldset>
    <Button type="submit" disabled={busy || !focus}>{pending ? t('Retry saving focus') : t('Save focus')}</Button>
  </form>
}
