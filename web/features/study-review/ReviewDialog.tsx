'use client'

import { createPortal } from 'react-dom'
import { useTranslation } from 'react-i18next'
import { Dialog, type DialogProps } from '@/shared/ui/Dialog'
import { cn } from '@/shared/ui/styles'

export function ReviewDialog({ className, ...props }: DialogProps) {
  const { t } = useTranslation()
  // The chat transcript uses a scroll mask. Keep modal focus and content above it.
  return typeof document === 'undefined' ? null : createPortal(<Dialog closeLabel={t('studyReview.close')} {...props}
    className={cn('max-h-[calc(100dvh-2rem)] [&>header_button]:min-h-11 [&>header_button]:min-w-11', className)} />, document.body)
}
