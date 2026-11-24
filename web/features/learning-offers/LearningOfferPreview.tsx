'use client'

import Link from 'next/link'
import { useTranslation } from 'react-i18next'
import { ArrowRight, GraduationCap } from 'lucide-react'
import { offersInboxHref } from './model'
import { OfferCard, offerLinkClass } from './OfferCard'
import { useLearningOffers, type LearningOfferController } from './useLearningOffers'

type Props = { workspace: string; principal: string; compact?: boolean; canPrepareReview?: boolean }

export function OffersFeedback({ feedback }: { feedback: LearningOfferController['feedback'] }) {
  const { t } = useTranslation()
  return feedback ? <p role={feedback.tone === 'warning' ? 'alert' : 'status'}
    className={'text-sm ' + (feedback.tone === 'warning' ? 'text-foreground' : 'text-muted-foreground')}>
    {t('learningOffers.feedback.' + feedback.key)}
  </p> : null
}

export default function LearningOfferPreview({ workspace, principal, compact = false, canPrepareReview = false }: Props) {
  const { t } = useTranslation()
  const controller = useLearningOffers(workspace, principal, true)
  const { view, act, busy, feedback } = controller
  if (view.kind !== 'ready') return null
  const { items, phase, preferences } = view.data
  const item = phase === 'visible' && preferences.enabled ? items.find(row => row.status === 'available') : undefined
  const inboxHref = offersInboxHref(workspace)
  const all = <Link className={offerLinkClass} href={inboxHref} prefetch={false}>
    {compact && <GraduationCap aria-hidden size={16} className="shrink-0" />}
    {t('learningOffers.all')}<ArrowRight aria-hidden size={15} className="shrink-0" />
  </Link>

  if (compact) return <div className="min-w-0 border-t border-border pt-1">{all}</div>
  return (
    <section aria-label={t('learningOffers.title')} className="mx-auto w-full min-w-0 max-w-[960px] space-y-2 px-6 py-2">
      <OffersFeedback feedback={feedback} />
      {item ? <OfferCard key={item.id} item={item} timezone={preferences.timezone} busy={busy} act={act}
        chatInboxHref={inboxHref} prepareWorkspace={canPrepareReview ? workspace : undefined} /> : all}
      {view.data.sources.filter(source => source.status === 'unavailable').map(source => (
        <p key={source.kind} className="text-sm text-muted-foreground">
          {t('learningOffers.check.unavailable', { source: t('learningOffers.source.' + source.kind) })}
        </p>
      ))}
    </section>
  )
}
