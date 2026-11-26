'use client'

import { forwardRef } from 'react'
import { useTranslation } from 'react-i18next'
import { Button, StatusChip } from '@/shared/ui'
import type { PracticeRating } from '@/lib/practice-api'
import { formatDue } from './guidedFormat'
import type { GuidedOutcome, GuidedSelfAssessment } from './model'

const prefix = 'studyReview.guided.'
const chip = 'flex min-h-11 min-w-11 cursor-pointer items-center justify-center rounded-lg border px-3 text-sm has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-ring '
export const confidenceLevels = [1, 2, 3, 4] as const
type Confidence = typeof confidenceLevels[number]

/** The optional "How sure are you?" scale: verbal anchors, with Skip selected by default. */
export function ConfidenceChips({ name, value, onChange, disabled }: {
  name: string; value: Confidence | null; onChange: (value: Confidence | null) => void; disabled: boolean
}) {
  const { t } = useTranslation()
  const options: [Confidence | null, string][] = [
    [null, t(prefix + 'confidence.skip')], ...confidenceLevels.map(level => [level, t(prefix + 'confidence.' + level)] as [Confidence, string]),
  ]
  return <fieldset disabled={disabled} className="space-y-2">
    <legend className="text-sm font-medium">{t(prefix + 'confidence.legend')}</legend>
    <div className="flex flex-wrap gap-2">
      {options.map(([level, label]) => <label key={label}
        className={chip + (value === level ? 'border-primary bg-primary/5 font-medium' : 'border-border hover:bg-muted/40')}>
        <input type="radio" name={name} className="sr-only" checked={value === level} onChange={() => onChange(level)} />
        {label}
      </label>)}
    </div>
  </fieldset>
}

const ratings: { value: PracticeRating; label: string; description: string }[] = [
  { value: 'again', label: 'Again', description: 'Practice again this round' },
  { value: 'hard', label: 'Hard', description: 'I needed a hint' },
  { value: 'good', label: 'Mastered', description: 'Review in a few days' },
  { value: 'easy', label: 'Easy', description: 'I knew it confidently' },
]

/** A prose check is graded by the learner, after seeing the reference: the rating is a self-report. */
export const RatingGroup = forwardRef<HTMLHeadingElement, { disabled: boolean; onRate: (rating: PracticeRating) => void }>(
  function RatingGroup({ disabled, onRate }, heading) {
    const { t } = useTranslation()
    return <div role="group" aria-labelledby="guided-rating-heading" className="space-y-2">
      <h3 id="guided-rating-heading" ref={heading} tabIndex={-1} className="text-sm font-semibold focus-visible:outline-ring">
        {t(prefix + 'ratingLegend')}
      </h3>
      <p className="text-xs text-muted-foreground">{t(prefix + 'ratingHint')}</p>
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        {ratings.map(rating => <button key={rating.value} type="button" disabled={disabled}
          aria-label={`${t(rating.label)} ${t(rating.description)}`} onClick={() => onRate(rating.value)}
          className="min-h-11 rounded-xl border border-border p-3 text-left transition hover:border-primary hover:bg-primary/5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:cursor-not-allowed disabled:opacity-35">
          <span className="block text-sm font-semibold">{t(rating.label)}</span>
          <span className="mt-1 block text-xs text-muted-foreground">{t(rating.description)}</span>
        </button>)}
      </div>
    </div>
  },
)

/** The private check records nothing in Practice; the learner's own reading of it is saved once. */
export function SelfAssessment({ value, disabled, onChoose }: {
  value: GuidedSelfAssessment | null; disabled: boolean; onChoose: (choice: GuidedSelfAssessment) => void
}) {
  const { t } = useTranslation()
  const choices: GuidedSelfAssessment[] = ['got_it', 'partly', 'not_yet']
  if (value) return <p className="text-sm text-muted-foreground">{t(prefix + 'self.saved', { choice: t(prefix + 'self.' + value) })}</p>
  return <div role="group" aria-labelledby="guided-self-heading" className="space-y-2">
    <h3 id="guided-self-heading" className="text-sm font-semibold">{t(prefix + 'self.legend')}</h3>
    <div className="flex flex-wrap gap-2">
      {choices.map(choice => <Button key={choice} variant="secondary" className="min-h-11" disabled={disabled}
        onClick={() => onChoose(choice)}>{t(prefix + 'self.' + choice)}</Button>)}
    </div>
  </div>
}

/**
 * What the outcome link says, and no more: a pending link is "Saving", never "Recorded"; a refused
 * one says nothing was recorded. Practice owns the schedule, so the due date is only shown once recorded.
 */
export const OutcomeLine = forwardRef<HTMLParagraphElement, { outcome: GuidedOutcome }>(function OutcomeLine({ outcome }, ref) {
  const { t, i18n } = useTranslation()
  const rating = t(prefix + 'rating.' + outcome.rating)
  const due = formatDue(i18n.language, outcome.native_due_at)
  const focus = 'scroll-mt-5 rounded-sm text-sm font-medium focus-visible:outline-ring'
  if (outcome.state === 'pending') {
    return <p ref={ref} tabIndex={-1} className={focus}>{t(prefix + 'outcome.saving')}</p>
  }
  if (outcome.state === 'refused') {
    return <div className="space-y-1">
      <p ref={ref} tabIndex={-1} className={focus}>{t(prefix + 'outcome.refused')}</p>
      {outcome.refusal && <p className="text-sm text-muted-foreground">{t(prefix + 'outcome.refused.' + outcome.refusal)}</p>}
    </div>
  }
  const key = prefix + 'outcome.recorded' + (outcome.self_report ? 'Self' : '') + (due ? '' : 'NoDue')
  return <div className="space-y-1">
    <p ref={ref} tabIndex={-1} className={focus}>{t(key, { rating, due })}</p>
    <div className="flex flex-wrap gap-2">
      {outcome.correct !== null && <StatusChip tone={outcome.correct ? 'success' : 'warning'}>
        {t(prefix + (outcome.correct ? 'outcome.correct' : 'outcome.incorrect'))}
      </StatusChip>}
      {outcome.self_report && <StatusChip tone="neutral">{t(prefix + 'outcome.selfRated')}</StatusChip>}
    </div>
    {outcome.preceded_by_native && <p className="text-sm text-muted-foreground">{t(prefix + 'outcome.preceded')}</p>}
  </div>
})
