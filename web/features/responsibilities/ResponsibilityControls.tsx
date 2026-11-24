'use client'
import { useEffect, useRef } from 'react'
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
      {record.allowed_commands.map(op => (
        <Button key={op} variant="secondary" disabled={disabled} onClick={() => onChoose(op)}>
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
  const { operation, record } = confirmation
  const changed =
    !latest ||
    latest.record_version !== record.record_version ||
    latest.scope_version !== record.scope_version ||
    latest.control_version !== record.control_version
  async function confirm() {
    if (disabled || changed || lifecycle.busy || !latest?.allowed_commands.includes(operation))
      return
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
      footer={
        <>
          <Button variant="secondary" disabled={lifecycle.busy} onClick={onClose}>
            {t('responsibilities.close')}
          </Button>
          <Button
            variant={operation === 'cancel' ? 'danger' : 'primary'}
            disabled={disabled || changed || lifecycle.busy}
            onClick={() => void confirm()}
          >
            {t('responsibilities.' + operation)}
          </Button>
        </>
      }
    >
      <p className="break-words font-medium">{record.title}</p>
      <p className="my-2 text-sm text-muted-foreground">
        {t('responsibilities.recordVersion', { version: record.record_version })} ·{' '}
        {t('responsibilities.scopeVersion', { version: record.scope_version })}
      </p>
      {operation !== 'pause' && (
        <p className="text-sm">{t('responsibilities.' + operation + 'Explanation')}</p>
      )}
      {changed && <InlineAlert tone="warning">{t('responsibilities.versionConflict')}</InlineAlert>}
      {lifecycle.notice && !(changed && lifecycle.notice === 'versionConflict') && (
        <InlineAlert tone="warning">{t('responsibilities.' + lifecycle.notice)}</InlineAlert>
      )}
    </Dialog>
  )
}
