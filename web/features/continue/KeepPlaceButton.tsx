'use client'

import Link from 'next/link'
import { useLayoutEffect, useRef, useState, useSyncExternalStore } from 'react'
import { Bookmark, Check } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { RECOVERY_PRINCIPAL_CHANGED, recoveryAccountRevision, recoveryPrincipal } from '@/lib/recovery-principal'
import { activeWorkspaceId } from '@/lib/workspace-scope'
import { Button } from '@/shared/ui'
import { checkPlace, deviceLink, keepPlace, type ContinuePlace, type PlaceOutcome } from './model'

type Props = { workspace: string; place: ContinuePlace | (() => ContinuePlace | undefined) }
type Result = { state: 'idle' | 'saving' | 'checking' | 'saved' | 'unconfirmed' | 'error'; target?: ContinuePlace }

const accountScope = () => JSON.stringify([recoveryPrincipal(), recoveryAccountRevision()])
function subscribe(listener: () => void) {
  window.addEventListener(RECOVERY_PRINCIPAL_CHANGED, listener)
  return () => window.removeEventListener(RECOVERY_PRINCIPAL_CHANGED, listener)
}

export default function KeepPlaceButton({ workspace, place }: Props) {
  const account = useSyncExternalStore(subscribe, accountScope, () => '')
  const key = JSON.stringify([account, workspace, typeof place === 'function' ? null : deviceLink(workspace, place)])
  return <ScopedKeepPlace key={key} workspace={workspace} place={place} account={account} />
}

function ScopedKeepPlace({ workspace, place, account }: Props & { account: string }) {
  const { t } = useTranslation()
  const request = useRef<AbortController | null>(null)
  const [result, setResult] = useState<Result>({ state: 'idle' })
  useLayoutEffect(() => () => {
    request.current?.abort()
    request.current = null
  }, [])

  async function run(checkOriginal: boolean) {
    if (request.current || !recoveryPrincipal()?.startsWith('user:') || account !== accountScope() || activeWorkspaceId() !== workspace) return
    const target = checkOriginal ? result.target : typeof place === 'function' ? place() : place
    if (!target) { setResult({ state: 'error' }); return }
    const checkOnly = checkOriginal || (result.state === 'unconfirmed' && result.target && deviceLink(workspace, result.target) === deviceLink(workspace, target))
    const operation = new AbortController()
    request.current = operation
    const path = window.location.pathname + window.location.search
    const current = () => request.current === operation && !operation.signal.aborted && accountScope() === account &&
      activeWorkspaceId() === workspace && window.location.pathname + window.location.search === path
    let outcome: PlaceOutcome = 'unconfirmed'
    try {
      if (!checkOnly) {
        setResult({ state: 'saving', target })
        const writeSignal = AbortSignal.any([operation.signal, AbortSignal.timeout(8_000)])
        outcome = await keepPlace(workspace, target, writeSignal).catch(() => 'unconfirmed' as const)
      }
      if (outcome === 'unconfirmed' && current()) {
        setResult({ state: 'checking', target })
        const readSignal = AbortSignal.any([operation.signal, AbortSignal.timeout(15_000)])
        outcome = await checkPlace(workspace, target, readSignal).catch(() => 'unconfirmed' as const)
      }
      if (current()) setResult({ state: outcome === 'rejected' ? 'error' : outcome, target })
      else if (request.current === operation) setResult({ state: 'idle' })
    } finally {
      if (request.current === operation) request.current = null
    }
  }

  const busy = result.state === 'saving' || result.state === 'checking'
  return <div className="flex min-w-0 flex-wrap items-center gap-x-2">
    <Button variant="ghost" className="min-h-11" onClick={() => void run(false)} disabled={busy}>
      {result.state === 'saved' ? <Check aria-hidden size={16} /> : <Bookmark aria-hidden size={16} />}
      {t('continue.keepPlace')}
    </Button>
    <span role="status" className="text-xs text-muted-foreground">
      {result.state === 'saved' && t('continue.placeSaved')}
      {result.state === 'error' && t('continue.placeError')}
      {result.state === 'checking' && t('continue.placeChecking')}
      {result.state === 'unconfirmed' && t('continue.placeUnconfirmed')}
    </span>
    {result.state === 'unconfirmed' && <Button variant="secondary" className="min-h-11" onClick={() => void run(true)}>{t('studyReview.checkSaved')}</Button>}
    {result.state === 'saved' && result.target && <Link href={deviceLink(workspace, result.target)} prefetch={false}
      className="inline-flex min-h-11 items-center px-1 text-xs font-medium text-primary hover:underline focus-visible:outline-ring">{t('continue.deviceLink')}</Link>}
  </div>
}
