'use client'

import { useTranslation } from 'react-i18next'
import { Button, Field } from '@/shared/ui'

export function ReviewCriteriaFields({ criteria, change, disabled }: {
  criteria: string[]; change: (next: string[]) => void; disabled: boolean
}) {
  const { t } = useTranslation()
  return <fieldset className="min-w-0 space-y-2">
    <legend className="mb-2 text-sm font-semibold">{t('studyReview.criteria')}</legend>
    {criteria.map((criterion, index) => <div key={index} className="flex min-w-0 flex-wrap items-end gap-2 sm:flex-nowrap">
      <div className="min-w-0 flex-1"><Field label={t('studyReview.criterion', { index: index + 1 })}>
        <textarea rows={2} className="w-full rounded-lg border border-border bg-background px-3 py-2 text-base sm:text-sm"
          value={criterion} maxLength={500} disabled={disabled} required
          onChange={event => change(criteria.map((value, i) => i === index ? event.target.value : value))} />
      </Field></div>
      {criteria.length > 1 && <Button variant="ghost" className="min-h-11" aria-label={t('studyReview.removeCriterion', { index: index + 1 })}
        disabled={disabled} onClick={() => change(criteria.filter((_, i) => i !== index))}>{t('studyReview.remove')}</Button>}
    </div>)}
    {criteria.length < 20 && <Button variant="secondary" className="min-h-11" disabled={disabled}
      onClick={() => change([...criteria, ''])}>{t('studyReview.addCriterion')}</Button>}
  </fieldset>
}
