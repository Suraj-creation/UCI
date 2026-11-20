'use client'

import { useCallback, useId, useLayoutEffect, useRef, useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { PAGE_SECTION_TITLE_CLASS } from '@/components/layout/FeaturePage'
import { RECOVERY_PRINCIPAL_CHANGED } from '@/lib/recovery-principal'
import { Button, Dialog, InlineAlert } from '@/shared/ui'
import {
  artifactReferenceFor,
  artifactSourceFor,
  memoryDenied,
  memoryDisposition,
  readMemory,
  recallMemory,
  recoveryFor,
  recoveryKey,
  savedRecovery,
  saveRecovery,
  type Artifact,
  type Envelope,
  type Memory,
  type MemoryAction,
  type Recovery,
  type Source,
  type View,
} from './memoryApi'
import type { Summary } from './model'
import { newId } from './pending'
import { artifactAccessChanged } from './stream'
import { readU2Artifact } from './u2Api'
import type { Qualified } from './useAvailability'

const keyPrefix = 'responsibilitiesMemory.'
const fieldClass = 'min-h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm'
const metadataClass = 'break-words text-xs text-muted-foreground [overflow-wrap:anywhere]'
const plainTextClass = 'whitespace-pre-wrap break-words text-sm [overflow-wrap:anywhere]'

type Props = { gate: Qualified; record: Summary; writeDisabled: boolean }
type Editor = {
  source: Source['reference'] | null
  previous: Memory | null
  text: string
  restricted: boolean
  expiration: string
}
type Removal = { memory: Memory } | { artifact: Artifact }
type Notice = 'confirmed' | 'refused' | 'unresolved' | 'unavailable' | 'downloadFailed'

function withinLifetime(view: View): View {
  const now = Date.now()
  const expired = (entry: { expires_at: string | null }) =>
    entry.expires_at !== null && Date.parse(entry.expires_at) <= now
  return {
    ...view,
    reviews: view.reviews.filter(review => !expired(review)),
    memories: view.memories.map(memory =>
      memory.text !== null && expired(memory)
        ? { ...memory, text: null, source: null, approval_digest: null, state: 'expiry_pending' }
        : memory
    ),
  }
}

function useMemoryStrings() {
  const { t, i18n } = useTranslation()
  return {
    label: (key: string) => t(keyPrefix + key),
    date: (iso: string) => new Date(iso).toLocaleString(i18n.language),
    scope: (version: number) => t('responsibilities.scopeVersion', { version }),
  }
}

function SourceDetails({ source }: { source: Source }) {
  const { label, date } = useMemoryStrings()
  const reference = source.reference
  return (
    <dl className={metadataClass}>
      <dt className="font-medium">
        {label(reference.kind === 'notice' ? 'noticeSource' : 'artifactSource')}
      </dt>
      <dd>
        {reference.name} · {date(source.published_at)}
      </dd>
      <dd>
        {label('run')} {reference.run_id}
      </dd>
      {source.occurrence_id && (
        <dd>
          {label('occurrence')} {source.occurrence_id}
          {source.observed_at && ' · ' + date(source.observed_at)}
        </dd>
      )}
      {reference.kind === 'notice' && (
        <dd>
          {label('notice')} {reference.notice_id}
        </dd>
      )}
      <dd>
        {label('sha256')} <code>{reference.sha256}</code>
      </dd>
      <dd>
        {label('attempt')} {source.attempt_no} · <code>{source.checkpoint_sha256}</code>
      </dd>
    </dl>
  )
}

function MemoryNotes({ memory }: { memory: Memory }) {
  const { label, date, scope } = useMemoryStrings()
  return (
    <>
      {memory.text !== null && (
        <p className={plainTextClass} dir="auto">
          {memory.text}
        </p>
      )}
      <p className={metadataClass}>
        {label(memory.state)} · {label(memory.basis)} · {scope(memory.scope_version)}
        {memory.restricted && <> · {label('restricted')}</>}
      </p>
      <p className={metadataClass}>
        {label('approved')} {date(memory.approved_at)} · {label('owner')} {memory.approved_by}
        {' · '}
        {memory.expires_at
          ? label('expires') + ' ' + date(memory.expires_at)
          : label('untilRemoved')}
      </p>
      {memory.source && <SourceDetails source={memory.source} />}
    </>
  )
}

function localDateValue(expiry: string | null) {
  if (!expiry) return ''
  const value = new Date(expiry)
  return new Date(value.getTime() - value.getTimezoneOffset() * 60_000).toISOString().slice(0, 16)
}

function DraftForm({
  editor,
  disabled,
  onChange,
  onCancel,
  onSubmit,
}: {
  editor: Editor
  disabled: boolean
  onChange: (editor: Editor) => void
  onCancel: () => void
  onSubmit: (text: string, restricted: boolean, expiresAt: string | null) => void
}) {
  const { label } = useMemoryStrings()
  const { text, restricted, expiration } = editor
  const priorExpiration = editor.previous?.expires_at ?? null
  const initialExpiration = localDateValue(priorExpiration)
  const id = useId()

  function submit(event: FormEvent) {
    event.preventDefault()
    if (text.trim() && !disabled) {
      const expiresAt =
        expiration === initialExpiration
          ? priorExpiration
          : expiration
            ? new Date(expiration).toISOString()
            : null
      onSubmit(text, restricted, expiresAt)
    }
  }
  return (
    <form className="space-y-3 rounded-lg border border-border p-3" onSubmit={submit}>
      {(editor.source || editor.previous?.source) && (
        <p className="text-sm">
          {label('sourcePrompt')} {editor.source?.name ?? editor.previous?.source?.reference.name}
        </p>
      )}
      <div className="space-y-1 text-sm">
        <label className="block" htmlFor={id}>
          {label('memoryText')}
        </label>
        <textarea
          className={fieldClass}
          id={id}
          rows={3}
          required
          maxLength={4000}
          value={text}
          onChange={event => onChange({ ...editor, text: event.target.value })}
          disabled={disabled}
        />
      </div>
      <label className="flex items-center gap-2 text-sm">
        <input
          type="checkbox"
          checked={restricted}
          onChange={event => onChange({ ...editor, restricted: event.target.checked })}
          disabled={disabled}
        />
        {label('restricted')}
      </label>
      <label className="block space-y-1 text-sm">
        <span>{label('expiryInput')}</span>
        <input
          className={fieldClass}
          type="datetime-local"
          value={expiration}
          onChange={event => onChange({ ...editor, expiration: event.target.value })}
          disabled={disabled}
        />
      </label>
      <div className="flex flex-wrap gap-2">
        <Button type="submit" disabled={disabled || !text.trim()}>
          {label('createReview')}
        </Button>
        <Button type="button" variant="secondary" onClick={onCancel} disabled={disabled}>
          {label('cancel')}
        </Button>
      </div>
    </form>
  )
}

export default function MemorySection(props: Props) {
  const { gate, record } = props
  const key = JSON.stringify([
    gate.owner.principal,
    gate.owner.workspace,
    gate.owner.reviewedContext,
    gate.availability.store_epoch,
    record.responsibility_id,
    record.scope_version,
  ])
  return <MemoryPanel key={key} {...props} />
}

function MemoryPanel({ gate, record, writeDisabled }: Props) {
  const { owner, current } = gate
  const { responsibility_id: id, scope_version: version } = record
  const { label, date, scope } = useMemoryStrings()
  const titleId = useId()
  const storageKey = recoveryKey(owner, gate.availability.store_epoch, id)
  const [view, setView] = useState<View | null>(null)
  const [readFailed, setReadFailed] = useState(false)
  const [notice, setNotice] = useState<Notice | null>(null)
  const [busy, setBusy] = useState(false)
  const [pending, setPending] = useState<Recovery | null>(null)
  const [canRetry, setCanRetry] = useState(false)
  const [editor, setEditor] = useState<Editor | null>(null)
  const [removal, setRemoval] = useState<Removal | null>(null)
  const [query, setQuery] = useState('')
  const [hits, setHits] = useState<readonly Memory[] | null>(null)
  const [offset, setOffset] = useState(0)
  const lifetime = useRef<AbortController | null>(null)
  const channel = useRef<BroadcastChannel | null>(null)
  const exactCommand = useRef<Envelope | null>(null)
  const inFlight = useRef(false)
  const readSequence = useRef(0)
  const write = !!view && !view.read_only && !writeDisabled && !busy && !pending

  const clear = useCallback(() => {
    setView(null)
    setReadFailed(false)
    setHits(null)
    setEditor(null)
    setRemoval(null)
    setPending(null)
    exactCommand.current = null
    setCanRetry(false)
    setQuery('')
    setNotice(null)
  }, [])
  const load = useCallback(
    async (signal: AbortSignal, page: number) => {
      const sequence = ++readSequence.current
      try {
        const value = await readMemory(owner, id, page, signal)
        if (signal.aborted || !current() || sequence !== readSequence.current || document.hidden)
          return
        if (value.scope_version !== version) return clear()
        setReadFailed(false)
        setView(withinLifetime(value))
        setOffset(page)
      } catch (error) {
        if (signal.aborted || !current() || sequence !== readSequence.current) return
        if (memoryDenied(error)) clear()
        else {
          setView(null)
          setHits(null)
          setReadFailed(true)
        }
      }
    },
    [clear, current, id, owner, version]
  )

  useLayoutEffect(() => {
    const controller = new AbortController()
    lifetime.current = controller
    function refreshPrivateContent() {
      if (controller.signal.aborted || !current()) return
      readSequence.current += 1
      setView(null)
      setHits(null)
      setRemoval(null)
      setEditor(draft => (draft && !draft.source && !draft.previous ? draft : null))
      if (!document.hidden) void load(controller.signal, 0)
    }
    const boundary = () => {
      if (current()) return
      controller.abort()
      clear()
    }
    channel.current =
      typeof BroadcastChannel === 'function' ? new BroadcastChannel(storageKey) : null
    channel.current?.addEventListener('message', refreshPrivateContent)
    window.addEventListener(RECOVERY_PRINCIPAL_CHANGED, boundary)
    document.addEventListener('visibilitychange', refreshPrivateContent)
    if (current()) {
      const recovery = savedRecovery(storageKey)
      setPending(recovery)
      setCanRetry(false)
      if (recovery) setNotice('unresolved')
      void load(controller.signal, 0)
    }
    return () => {
      controller.abort()
      exactCommand.current = null
      channel.current?.close()
      channel.current = null
      window.removeEventListener(RECOVERY_PRINCIPAL_CHANGED, boundary)
      document.removeEventListener('visibilitychange', refreshPrivateContent)
    }
  }, [clear, current, load, storageKey])

  useLayoutEffect(() => {
    if (!view) return
    const expiries = [
      ...view.reviews,
      ...view.memories.filter(memory => memory.text !== null),
      ...(hits ?? []),
    ].flatMap(entry => (entry.expires_at ? [Date.parse(entry.expires_at)] : []))
    if (expiries.length === 0) return
    const remaining = Math.min(...expiries) - Date.now()
    const timer = window.setTimeout(
      () => {
        const signal = lifetime.current?.signal
        if (!signal || signal.aborted || !current()) return
        readSequence.current += 1
        setView(null)
        setHits(null)
        setEditor(null)
        setRemoval(null)
        void load(signal, offset)
      },
      Math.max(0, Math.min(remaining, 2_147_483_647))
    )
    return () => window.clearTimeout(timer)
  }, [current, hits, load, offset, view])

  async function work(
    action: (signal: AbortSignal) => Promise<void>,
    failure: Notice = 'unavailable'
  ) {
    const signal = lifetime.current?.signal
    if (!signal || signal.aborted || !current() || inFlight.current) return
    inFlight.current = true
    setBusy(true)
    setNotice(null)
    try {
      await action(signal)
    } catch (error) {
      if (signal.aborted || !current()) return
      if (failure === 'downloadFailed') {
        await load(signal, offset)
        if (!signal.aborted && current()) setNotice('downloadFailed')
      } else if (memoryDenied(error)) clear()
      else setNotice(failure)
    } finally {
      inFlight.current = false
      if (!signal.aborted && current()) setBusy(false)
    }
  }

  function settle(recovery: Recovery, mode: 'post' | 'check' | 'retry') {
    setHits(null)
    return work(async signal => {
      const original = exactCommand.current
      const lookup = () => memoryDisposition(owner, id, recovery, signal)
      let outcome =
        mode === 'post' && original
          ? await memoryDisposition(owner, id, recovery, signal, original)
          : await lookup()
      if (
        mode === 'retry' &&
        outcome === 'unresolved' &&
        original &&
        !signal.aborted &&
        current()
      ) {
        outcome = await memoryDisposition(owner, id, recovery, signal, original)
      }
      if (outcome === 'refused' && mode !== 'check' && (await lookup()) === 'confirmed')
        outcome = 'confirmed'
      if (signal.aborted || !current()) return
      if (outcome === 'denied') return clear()
      if (outcome === 'unresolved') {
        setRemoval(null)
        setNotice(outcome)
        await load(signal, offset)
        return
      }
      saveRecovery(storageKey, null)
      exactCommand.current = null
      setCanRetry(false)
      setPending(null)
      setRemoval(null)
      if (outcome === 'confirmed') {
        setEditor(null)
        channel.current?.postMessage('changed')
        if (recovery.operation === 'withdraw')
          window.dispatchEvent(new CustomEvent(artifactAccessChanged, { detail: owner.reviewedContext }))
      }
      await load(signal, offset)
      if (!signal.aborted && current()) setNotice(outcome)
    })
  }

  function send(command: MemoryAction) {
    if (!write || !current() || inFlight.current) return
    const envelope = { command_id: newId(), command }
    const recovery = recoveryFor(envelope)
    exactCommand.current = envelope
    setCanRetry(true)
    saveRecovery(storageKey, recovery)
    setPending(recovery)
    void settle(recovery, 'post')
  }

  function reload(page: number) {
    void work(async signal => {
      setHits(null)
      await load(signal, page)
    })
  }

  function search(event: FormEvent) {
    event.preventDefault()
    if (!query.trim() || !view || pending) return
    setHits(null)
    void work(async signal => {
      const sequence = readSequence.current
      const matches = await recallMemory(owner, id, query, signal)
      if (!signal.aborted && current() && !document.hidden && sequence === readSequence.current) {
        const now = Date.now()
        setHits(
          matches.filter(
            memory =>
              memory.scope_version === version &&
              memory.approved_by === gate.availability.principal_id &&
              (memory.expires_at === null || Date.parse(memory.expires_at) > now)
          )
        )
      }
    })
  }

  function download(artifact: Artifact) {
    void work(async signal => {
      const blob = await readU2Artifact(owner, id, artifact.run_id, artifact, signal)
      if (signal.aborted || !current()) return
      const href = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = href
      link.download = artifact.name
      document.body.appendChild(link)
      try {
        link.click()
      } finally {
        link.remove()
        setTimeout(() => URL.revokeObjectURL(href), 0)
      }
    }, 'downloadFailed')
  }

  function edit(source: Editor['source'], previous: Editor['previous']) {
    setEditor({
      source,
      previous,
      text: previous?.text ?? '',
      restricted: previous?.restricted ?? false,
      expiration: localDateValue(previous?.expires_at ?? null),
    })
  }

  if (!view || !current()) {
    return readFailed && current() ? (
      <InlineAlert title={label('unavailable')}>
        {notice && (
          <p role="status" className="mb-2 text-sm">
            {label(notice)}
          </p>
        )}
        <div className="flex flex-wrap gap-2">
          <Button variant="secondary" onClick={() => reload(0)} disabled={busy}>
            {label('refresh')}
          </Button>
          {pending && (
            <Button
              variant="secondary"
              onClick={() => void settle(pending, 'check')}
              disabled={busy}
            >
              {label('check')}
            </Button>
          )}
        </div>
      </InlineAlert>
    ) : null
  }

  const confirmationTitle = removal && 'memory' in removal ? 'delete' : 'withdraw'
  return (
    <section className="min-w-0 space-y-4 border-t border-border pt-4" aria-labelledby={titleId}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 id={titleId} className={PAGE_SECTION_TITLE_CLASS}>
          {label('title')}
        </h3>
        <Button variant="secondary" onClick={() => reload(offset)} disabled={busy}>
          {label('refresh')}
        </Button>
      </div>
      {notice && (
        <p role="status" className="text-sm">
          {label(notice)}
        </p>
      )}
      {pending && (
        <div className="flex flex-wrap gap-2">
          <Button variant="secondary" onClick={() => void settle(pending, 'check')} disabled={busy}>
            {label('check')}
          </Button>
          {canRetry && (
            <Button
              variant="secondary"
              onClick={() => void settle(pending, 'retry')}
              disabled={busy || writeDisabled || view.read_only}
            >
              {label('retry')}
            </Button>
          )}
          {!canRetry && (
            <Button
              variant="secondary"
              disabled={busy}
              onClick={() => {
                saveRecovery(storageKey, null)
                setPending(null)
                setNotice(null)
                reload(offset)
              }}
            >
              {label('dismissCheck')}
            </Button>
          )}
        </div>
      )}
      {editor ? (
        <DraftForm
          editor={editor}
          disabled={!write}
          onChange={setEditor}
          onCancel={() => setEditor(null)}
          onSubmit={(text, restricted, expires_at) =>
            send({
              operation: 'propose',
              text,
              restricted,
              expires_at,
              expected_scope_version: version,
              previous_id: editor.previous?.memory_id ?? null,
              source: editor.source,
            })
          }
        />
      ) : (
        <Button disabled={!write} onClick={() => edit(null, null)}>
          {label('propose')}
        </Button>
      )}
      {view.pending_review_cleanup > 0 && (
        <p role="status" className="text-sm">
          {label('reviewCleanup')} ({view.pending_review_cleanup})
        </p>
      )}
      {view.reviews.length > 0 && (
        <div className="space-y-2">
          <h4 className="text-sm font-semibold">{label('pending')}</h4>
          {view.reviews.map(review => (
            <article
              key={review.review_id}
              className="space-y-2 rounded-lg border border-border p-3"
            >
              <p id={titleId + review.review_id} className={plainTextClass} dir="auto">
                {review.text}
              </p>
              <p className={metadataClass}>
                {scope(review.scope_version)} ·{' '}
                {label(review.source ? 'owner_interpretation' : 'owner_statement')}
                {' · '}
                {review.expires_at
                  ? label('expires') + ' ' + date(review.expires_at)
                  : label('untilRemoved')}
                {review.restricted && <> · {label('restricted')}</>}
              </p>
              {review.previous_id && (
                <p className={metadataClass}>
                  {label('corrects')} {review.previous_id}
                </p>
              )}
              {review.source && <SourceDetails source={review.source} />}
              <div className="flex flex-wrap gap-2">
                <Button
                  disabled={!write || review.scope_version !== version}
                  aria-describedby={titleId + review.review_id}
                  onClick={() =>
                    send({
                      operation: 'approve',
                      expected_scope_version: version,
                      review_id: review.review_id,
                      review_digest: review.digest,
                    })
                  }
                >
                  {label('approve')}
                </Button>
                <Button
                  variant="secondary"
                  disabled={!write}
                  aria-describedby={titleId + review.review_id}
                  onClick={() =>
                    send({
                      operation: 'reject',
                      expected_scope_version: version,
                      review_id: review.review_id,
                      review_digest: review.digest,
                    })
                  }
                >
                  {label('reject')}
                </Button>
              </div>
            </article>
          ))}
        </div>
      )}
      <div className="space-y-2">
        <form className="flex flex-wrap items-end gap-2" onSubmit={search}>
          <label className="block min-w-0 flex-1 space-y-1 text-sm">
            <span>{label('query')}</span>
            <input
              className={fieldClass}
              value={query}
              maxLength={200}
              required
              disabled={busy}
              onChange={event => {
                setQuery(event.target.value)
                setHits(null)
              }}
            />
          </label>
          <Button type="submit" variant="secondary" disabled={!query.trim() || busy || !!pending}>
            {label('recall')}
          </Button>
        </form>
        {hits && (
          <ul
            className="space-y-2 rounded-lg border border-border p-3"
            aria-label={label('recall')}
          >
            {hits.length === 0 && <li className="text-sm">{label('noMatches')}</li>}
            {hits.map(memory => (
              <li key={memory.memory_id}>
                <MemoryNotes memory={memory} />
              </li>
            ))}
          </ul>
        )}
      </div>
      <details
        className="space-y-2"
        open={view.memories.some(memory => memory.state === 'active') || undefined}
      >
        <summary className="cursor-pointer text-sm font-semibold">
          {label('versions')} ({view.memories.length})
        </summary>
        <ol className="divide-y divide-border">
          {view.memories.map(memory => (
            <li key={memory.memory_id} className="space-y-2 py-2">
              <MemoryNotes memory={memory} />
              <div className="flex flex-wrap gap-2">
                {memory.state === 'active' && memory.scope_version === version && (
                  <Button variant="secondary" disabled={!write} onClick={() => edit(null, memory)}>
                    {label('correct')}
                  </Button>
                )}
                {(memory.state === 'active' ||
                  memory.state === 'expiry_pending' ||
                  memory.state === 'expired') && (
                  <Button
                    variant="secondary"
                    disabled={!write}
                    onClick={() => setRemoval({ memory })}
                  >
                    {label('delete')}
                  </Button>
                )}
              </div>
            </li>
          ))}
        </ol>
      </details>
      <details className="space-y-2">
        <summary className="cursor-pointer text-sm font-semibold">{label('artifacts')}</summary>
        {view.artifacts.length === 0 && <p className="text-sm">{label('noArtifacts')}</p>}
        <ul className="divide-y divide-border">
          {view.artifacts.map(artifact => (
            <li key={artifact.run_id + '/' + artifact.name} className="space-y-2 py-2">
              <h4 className="break-words text-sm font-medium">{artifact.name}</h4>
              <p className={metadataClass}>
                {artifact.withdrawn
                  ? label('withdrawn')
                  : label(artifact.intact ? 'verified' : 'corrupt')}
                {' · '}
                {scope(artifact.scope_version)} · {date(artifact.published_at)} · {artifact.bytes} B
              </p>
              <p className={metadataClass}>
                {label('run')} {artifact.run_id} · {label('attempt')} {artifact.attempt_no}
              </p>
              {artifact.occurrence_id && (
                <p className={metadataClass}>
                  {label('occurrence')} {artifact.occurrence_id}
                </p>
              )}
              <p className={metadataClass}>
                {label('sha256')} <code>{artifact.sha256}</code>
              </p>
              {!artifact.withdrawn && (
                <div className="flex flex-wrap gap-2">
                  {artifact.intact && (
                    <>
                      <Button
                        variant="secondary"
                        disabled={busy}
                        onClick={() => download(artifact)}
                      >
                        {label('download')}
                      </Button>
                      <Button
                        variant="secondary"
                        disabled={!write || artifact.scope_version !== version}
                        onClick={() => edit(artifactSourceFor(artifact), null)}
                      >
                        {label('proposeFrom')}
                      </Button>
                    </>
                  )}
                  <Button
                    variant="secondary"
                    disabled={!write}
                    onClick={() => setRemoval({ artifact })}
                  >
                    {label('withdraw')}
                  </Button>
                </div>
              )}
            </li>
          ))}
        </ul>
        {(offset > 0 || view.next_artifact_offset !== null) && (
          <div className="flex flex-wrap gap-2">
            {offset > 0 && (
              <Button
                variant="secondary"
                onClick={() => reload(Math.max(0, offset - 12))}
                disabled={busy}
              >
                {label('previous')}
              </Button>
            )}
            {view.next_artifact_offset !== null && (
              <Button
                variant="secondary"
                onClick={() => reload(view.next_artifact_offset ?? 0)}
                disabled={busy}
              >
                {label('next')}
              </Button>
            )}
          </div>
        )}
      </details>
      {removal && (
        <Dialog
          open
          title={label(confirmationTitle)}
          description={label(confirmationTitle + 'Explanation')}
          busy={busy}
          closeLabel={label('cancel')}
          onClose={() => setRemoval(null)}
          footer={
            <Button
              disabled={!write}
              onClick={() =>
                send(
                  'memory' in removal
                    ? {
                        operation: 'delete',
                        memory_id: removal.memory.memory_id,
                        expected_scope_version: version,
                      }
                    : {
                        operation: 'withdraw',
                        source: artifactReferenceFor(removal.artifact, removal.artifact.run_id),
                        expected_scope_version: version,
                      }
                )
              }
            >
              {label('confirm')}
            </Button>
          }
        >
          <p className={plainTextClass}>
            {'memory' in removal ? removal.memory.text : removal.artifact.name}
          </p>
        </Dialog>
      )}
    </section>
  )
}
