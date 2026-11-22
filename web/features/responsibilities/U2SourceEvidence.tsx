'use client'
import { useId, useLayoutEffect, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button, InlineAlert } from '@/shared/ui'
import type { U2Evidence } from './u2Evidence'

type Preview =
  | { kind: 'closed' | 'loading' | 'failed' }
  | { kind: 'ready'; records: U2Evidence[] }

const prefix = 'responsibilitiesU2.'

export function U2SourceEvidence({
  run, disabled, read,
}: {
  run: string
  disabled: boolean
  read: (signal: AbortSignal) => Promise<U2Evidence[] | undefined>
}) {
  const { t } = useTranslation()
  const panel = useId()
  const pending = useRef<AbortController | null>(null)
  const [preview, setPreview] = useState<Preview>({ kind: 'closed' })
  const open = preview.kind !== 'closed'

  useLayoutEffect(() => () => pending.current?.abort(), [])

  async function toggle() {
    if (open) {
      pending.current?.abort()
      pending.current = null
      setPreview({ kind: 'closed' })
      return
    }
    const controller = new AbortController()
    pending.current = controller
    setPreview({ kind: 'loading' })
    try {
      const records = await read(controller.signal)
      if (!controller.signal.aborted)
        setPreview(records ? { kind: 'ready', records } : { kind: 'closed' })
    } catch {
      if (!controller.signal.aborted) setPreview({ kind: 'failed' })
    } finally {
      if (pending.current === controller) pending.current = null
    }
  }

  return (
    <div className="min-w-0 space-y-2">
      <Button
        variant="secondary"
        className="min-h-11"
        disabled={disabled && !open}
        aria-controls={panel}
        aria-expanded={open}
        onClick={() => void toggle()}
      >
        {open ? t(prefix + 'evidenceHide') : t(prefix + 'evidenceInspect')}
      </Button>
      <section
        id={panel}
        hidden={!open}
        aria-label={t(prefix + 'evidenceTitle')}
        className="rounded-lg border border-border bg-background p-3 text-sm [overflow-wrap:anywhere] sm:p-4"
      >
        <h5 className="font-semibold">{t(prefix + 'evidenceTitle')}</h5>
        <p className="text-xs text-muted-foreground">
          {t(prefix + 'evidenceRun')} <code>{run}</code>
        </p>
        {preview.kind === 'loading' && (
          <p role="status" className="mt-2 text-muted-foreground">{t(prefix + 'evidenceLoading')}</p>
        )}
        {preview.kind === 'failed' && (
          <div className="mt-2">
            <InlineAlert tone="warning">{t(prefix + 'evidenceFailed')}</InlineAlert>
          </div>
        )}
        {preview.kind === 'ready' && (
          <>
            <p role="status" className="mt-2 text-muted-foreground">
              {t(prefix + 'evidenceParaphrase')} · {t(prefix + 'evidenceRetrievalUnknown')}
            </p>
            <ol className="mt-2 divide-y divide-border">
              {preview.records.map(record => (
                <li className="space-y-2 py-3" key={record.id}>
                  <div className="flex flex-wrap items-baseline gap-x-2 gap-y-1">
                    <h6 className="font-medium" dir="auto">{record.resource}</h6>
                    <code className="min-w-0 text-xs text-muted-foreground">{record.id}</code>
                  </div>
                  <dl className="space-y-1 text-xs text-muted-foreground">
                    <div>
                      <dt className="inline font-medium">{t(prefix + 'evidenceEdition')} </dt>
                      <dd className="inline whitespace-pre-wrap" dir="auto">{record.edition}</dd>
                    </div>
                    <div>
                      <dt className="inline font-medium">{t(prefix + 'evidenceLocator')} </dt>
                      <dd className="inline whitespace-pre-wrap" dir="auto">{record.locator}</dd>
                    </div>
                  </dl>
                  <p className="whitespace-pre-wrap" dir="auto">{record.excerpt}</p>
                  <dl className="text-xs text-muted-foreground">
                    <dt className="font-medium">{t(prefix + 'evidenceReferences')}</dt>
                    {record.reference_urls.map(address => (
                      <dd key={address} className="whitespace-pre-wrap" dir="auto">{address}</dd>
                    ))}
                  </dl>
                </li>
              ))}
            </ol>
          </>
        )}
      </section>
    </div>
  )
}
