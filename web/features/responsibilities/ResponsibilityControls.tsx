'use client'
import { useEffect, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button, Dialog, InlineAlert } from '@/shared/ui'
import type { Control, Summary } from './model'
import type { Lifecycle } from './useLifecycle'

export type Confirmation = { operation: Exclude<Control, 'revise'>; record: Summary }
export function ResponsibilityControls({
  record,
  disabled,
  onChoose,
}: {
  record: Summary
  disabled: boolean
  onChoose: (action: Control) => void
}) {
  const { t } = useTranslation()
  return (
    <div className="flex flex-wrap gap-2">
      {(['revise', 'resume', 'pause', 'cancel'] as const).filter(op => record.allowed_commands.includes(op)).map(op => (
        <Button key={op} variant={op === 'revise' ? 'primary' : op === 'cancel' ? 'ghost' : 'secondary'}
          className={`min-h-11 max-w-full whitespace-normal ${op === 'cancel' ? 'text-destructive' : ''}`}
          disabled={disabled} onClick={() => onChoose(op)}>
          {t('responsibilities.' + op)}
        </Button>
      ))}
    </div>
  )
}
export function ConfirmControl({
  confirmation,
  latest,
  lifecycle,
  disabled,
  onClose,
}: {
  confirmation: Confirmation
  latest: Summary | null
  lifecycle: Lifecycle
  disabled: boolean
  onClose: () => void
}) {
  const { t } = useTranslation()
  const mounted = useRef(false)
  useEffect(() => {
    mounted.current = true
    return () => {
      mounted.current = false
    }
  }, [])
  const { operation } = confirmation
  const [record, setRecord] = useState(confirmation.record)
  const [submitted, setSubmitted] = useState(false)
  const changed =
    !latest ||
    latest.responsibility_id !== record.responsibility_id ||
    latest.record_version !== record.record_version ||
    latest.scope_version !== record.scope_version ||
    latest.control_version !== record.control_version
  const allowed = latest?.allowed_commands.includes(operation) === true
  const conflict = changed || (submitted && lifecycle.notice === 'versionConflict')
  async function confirm() {
    if (disabled || conflict || lifecycle.busy || !allowed) return
    setSubmitted(true)
    await lifecycle.submit(
      {
        operation,
        responsibility_id: record.responsibility_id,
        expected_record_version: record.record_version,
        expected_scope_version: record.scope_version,
        expected_control_version: record.control_version,
      },
      () => {
        if (mounted.current) onClose()
      }
    )
  }
  return (
    <Dialog
      open
      title={t('responsibilities.' + operation + 'Title')}
      closeLabel={t('responsibilities.close')}
      onClose={onClose}
      busy={lifecycle.busy}
      className="[&>footer]:flex-wrap"
      footer={
        <>
          <Button variant="secondary" disabled={lifecycle.busy} onClick={onClose}>
            {t('responsibilities.close')}
          </Button>
          <Button
            variant={operation === 'cancel' ? 'danger' : 'primary'}
            disabled={disabled || conflict || lifecycle.busy || !allowed}
            className="min-h-11 max-w-full whitespace-normal"
            onClick={() => void confirm()}
          >
            {t('responsibilities.' + operation)}
          </Button>
        </>
      }
    >
      <p className="break-words font-medium [overflow-wrap:anywhere]">{record.title}</p>
      <p className="my-2 text-sm text-muted-foreground">
        {t('responsibilities.recordVersion', { version: record.record_version })} ·{' '}
        {t('responsibilities.scopeVersion', { version: record.scope_version })}
      </p>
      {operation !== 'pause' && (
        <p className="text-sm">{t('responsibilities.' + operation + 'Explanation')}</p>
      )}
      {conflict && <InlineAlert tone="warning" className="grid grid-cols-[auto_minmax(0,1fr)] [&>div:last-child]:col-start-2" action={
        <Button variant="secondary" className="min-h-11 max-w-full whitespace-normal" disabled={lifecycle.busy} onClick={() => {
          if (!disabled && changed && latest?.responsibility_id === record.responsibility_id) {
            setRecord(latest)
            setSubmitted(false)
          } else lifecycle.retry()
        }}>
          {t('responsibilities.refresh')}
        </Button>
      }>{t('responsibilities.versionConflict')}</InlineAlert>}
      {!conflict && !allowed && <InlineAlert>{t('responsibilities.controlNoLongerAvailable')}</InlineAlert>}
      {lifecycle.notice && lifecycle.notice !== 'versionConflict' && (
        <InlineAlert tone="warning">{t('responsibilities.' + lifecycle.notice)}</InlineAlert>
      )}
    </Dialog>
  )
}
