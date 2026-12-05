'use client'

import Link from 'next/link'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { randomUuid } from '@/lib/random-uuid'
import { Button, Field, InlineAlert } from '@/shared/ui'
import { admitProposal, previewProposalSource, type ProposalAdmission, type ProposalSource } from './api'
import { reviewHref, type ReviewScope, type ReviewTarget } from './model'
import { clearCommand, readCommand, storeCommand, useBriefRequest } from './StudyBriefControls'

export default function WorkspaceProposal({ scope, refresh }: { scope: ReviewScope; refresh: () => void }) {
  const { t } = useTranslation()
  const key = 'aven.workspace-proposal:' + encodeURIComponent(JSON.stringify([scope.principal, scope.workspace]))
  const [pending, setPending] = useState(() => readCommand<ProposalAdmission>(key, item =>
    typeof item.filename === 'string' && typeof item.command_id === 'string' && /^[a-f0-9]{64}$/.test(item.source_revision)))
  const [filename, setFilename] = useState(pending?.filename ?? '')
  const [source, setSource] = useState<ProposalSource | null>(null)
  const [saved, setSaved] = useState<ReviewTarget | null>(null)
  const [storageFailed, setStorageFailed] = useState(false)
  const { run, busy, failure, inFlight } = useBriefRequest(scope, refresh)

  function start() {
    if (inFlight()) return
    const command = pending ?? (source && {
      command_id: randomUuid(), filename: source.filename, source_revision: source.source_revision,
    })
    if (!command) return
    if (!storeCommand(key, command)) {
      setStorageFailed(true)
      return
    }
    setStorageFailed(false)
    setPending(command)
    void run(signal => admitProposal(scope.workspace, command, signal), target => {
      clearCommand(key)
      setPending(null)
      setSaved(target)
      refresh()
    }, () => {
      clearCommand(key)
      setPending(null)
      setSource(null)
    })
  }

  return <section aria-label={t('Course file proposal')} className="space-y-3 rounded-xl border border-border p-4">
    <h2 className="font-medium">{t('Course file proposal')}</h2>
    <p className="text-sm">{t('Choose a Markdown or text file at the top of this workspace. The specialist reads a passage from that file and suggests a folder. You decide where to keep it.')}</p>
    {saved ? <Link href={reviewHref(saved, scope.workspace)} prefetch={false} className="inline-flex min-h-11 items-center text-primary underline">
      {t('Open proposal')}</Link> : <>
      <Field label={t('Course filename')}><input className="min-h-11 w-full rounded-lg border border-border bg-background px-3"
        value={filename} maxLength={120} disabled={busy || !!pending} onChange={event => {
          setFilename(event.target.value)
          setSource(null)
        }} /></Field>
      {source && <p className="break-words text-sm">{source.workspace_name} / {source.filename}<br />
        {t('Source revision')} <code className="break-all">{source.source_revision}</code></p>}
      {storageFailed && <InlineAlert tone="danger">{t('This browser could not save the request for recovery.')}</InlineAlert>}
      {failure && <InlineAlert tone="danger">{pending ? t('Retry to recover the original proposal.') : t('Check the filename and current file version.')}</InlineAlert>}
      {pending || source ? <Button disabled={busy} onClick={start}>
        {pending ? t('Recover proposal') : t('Ask for a folder proposal')}</Button>
        : <Button variant="secondary" disabled={busy || !filename.trim()} onClick={() =>
          void run(signal => previewProposalSource(scope.workspace, filename.trim(), signal), setSource)}>{t('Review read scope')}</Button>}
    </>}
  </section>
}
