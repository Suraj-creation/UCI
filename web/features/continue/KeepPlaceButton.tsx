'use client'

import Link from 'next/link'
import { useEffect, useRef, useState } from 'react'
import { Bookmark, Check } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/shared/ui'
import { deviceLink, keepPlace, type ContinuePlace } from './model'

export default function KeepPlaceButton({ workspace, place }: {
  workspace: string
  place: ContinuePlace | (() => ContinuePlace | undefined)
}) {
  const { t } = useTranslation()
  const request = useRef<AbortController | null>(null)
  const [state, setState] = useState<'idle' | 'saving' | 'saved' | 'error'>('idle')
  const [handoffHref, setHandoffHref] = useState<string | null>(null)
  useEffect(() => () => {
    request.current?.abort()
    request.current = null
  }, [])

  async function save() {
    if (request.current) return
    const target = typeof place === 'function' ? place() : place
    if (!target) { setState('error'); return }
    const operation = new AbortController()
    request.current = operation
    const timer = window.setTimeout(() => operation.abort(), 8000)
    setState('saving')
    setHandoffHref(null)
    try {
      await keepPlace(workspace, target, operation.signal)
      if (request.current === operation) {
        setState('saved')
        setHandoffHref(deviceLink(workspace, target))
      }
    } catch {
      if (request.current === operation) setState('error')
    } finally {
      window.clearTimeout(timer)
      if (request.current === operation) request.current = null
    }
  }

  return <div className="flex min-w-0 flex-wrap items-center gap-x-2">
    <Button variant="ghost" className="min-h-11" onClick={() => void save()} disabled={state === 'saving'}>
      {state === 'saved' ? <Check aria-hidden size={16} /> : <Bookmark aria-hidden size={16} />}
      {t('continue.keepPlace')}
    </Button>
    <span role="status" className="text-xs text-muted-foreground">
      {state === 'saved' ? t('continue.placeSaved') : state === 'error' ? t('continue.placeError') : ''}
    </span>
    {state === 'saved' && handoffHref && <Link href={handoffHref} prefetch={false}
      className="inline-flex min-h-11 items-center px-1 text-xs font-medium text-primary hover:underline focus-visible:outline-ring">{t('continue.deviceLink')}</Link>}
  </div>
}
