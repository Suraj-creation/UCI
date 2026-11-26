'use client'

import Link from 'next/link'
import { useCallback, useEffect, useId, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { randomUuid } from '@/lib/random-uuid'
import { Button } from '@/shared/ui'
import { acknowledgeNotice, listDueNotices, stopNotice, StudyReviewHttpError, studyReviewDenied } from './api'
import { formatMoment } from './guidedFormat'
import { guidedReviewHref, type DueNotice, type ReviewScope } from './model'
import { invalidateStudyReviews, isReviewScopeCurrent, useStudyReviewRead } from './useStudyReview'

const openLink = 'inline-flex min-h-11 min-w-11 items-center justify-center rounded-lg bg-primary px-3 text-sm font-medium text-primary-foreground hover:opacity-90 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring'

/**
 * The learner's due checks (FIRST_SLICE.md 6.2, AC-46). A row names the check by its times only:
 * a title or source would cue the answer, so none is read from the response. The section is empty
 * (and silent) while the learner has no available notice, is not a pilot member, or the workspace
 * was archived or access was revoked: the server then answers 404 and the rows go away.
 */
export default function DueChecks({ scope }: { scope: ReviewScope }) {
  const { t, i18n } = useTranslation()
  const headingId = useId()
  const { workspace } = scope
  const read = useCallback((signal: AbortSignal) => listDueNotices(workspace, signal), [workspace])
  const { view } = useStudyReviewRead(scope, 'due-checks', read, 30_000)
  const [settled, setSettled] = useState<ReadonlySet<string>>(new Set())
  const [busy, setBusy] = useState(false)
  // Only the learner's own actions are announced, never a change the poll found.
  const [said, setSaid] = useState('')
  // One command id per notice and action, so a retry after a lost reply is the same command.
  const commands = useRef(new Map<string, string>())
  const operation = useRef<AbortController | null>(null)
  useEffect(() => () => operation.current?.abort(), [])

  const items = (view.kind === 'ready' ? view.data : []).filter(item => !settled.has(item.notice_id))

  async function run(item: DueNotice, verb: 'not_now' | 'stop') {
    if (busy || !isReviewScopeCurrent(scope)) return
    const memo = item.notice_id + ':' + verb
    const command_id = commands.current.get(memo) ?? randomUuid()
    commands.current.set(memo, command_id)
    const controller = new AbortController()
    const timeout = setTimeout(() => controller.abort(), 10_000)
    operation.current = controller
    setBusy(true)
    setSaid('')
    try {
      if (verb === 'stop') await stopNotice(workspace, item.notice_id, { command_id }, controller.signal)
      else await acknowledgeNotice(workspace, item.notice_id, { command_id, reason: 'not_now' }, controller.signal)
      if (controller.signal.aborted || !isReviewScopeCurrent(scope)) return
      commands.current.delete(memo)
      setSettled(previous => new Set(previous).add(item.notice_id))
      setSaid(t(verb === 'stop' ? 'studyReview.due.stopped' : 'studyReview.due.dismissed'))
      invalidateStudyReviews(workspace)
    } catch (failure) {
      if (controller.signal.aborted || !isReviewScopeCurrent(scope)) return
      // A conflict or a denial means the list is stale: read it again and say nothing.
      if (studyReviewDenied(failure) || (failure instanceof StudyReviewHttpError && failure.status === 409)) invalidateStudyReviews(workspace)
      else setSaid(t('studyReview.due.failed'))
    } finally {
      clearTimeout(timeout)
      if (operation.current === controller) operation.current = null
      setBusy(false)
    }
  }

  function opened(item: DueNotice) {
    // The link navigates regardless; the acknowledgement only lowers the count.
    void acknowledgeNotice(workspace, item.notice_id, { command_id: randomUuid(), reason: 'opened' }, new AbortController().signal)
      .then(() => invalidateStudyReviews(workspace), () => undefined)
  }

  return <>
    {items.length > 0 && <section aria-labelledby={headingId} className="min-w-0 space-y-2 rounded-xl border border-border bg-card p-3.5 sm:p-4">
      <h2 id={headingId} className="text-sm font-semibold">{t('studyReview.due.title', { count: items.length })}</h2>
      <ul className="divide-y divide-border">
        {items.map(item => {
          const rowId = headingId + item.notice_id
          const scheduled = typeof item.why?.scheduled_at === 'number' ? item.why.scheduled_at : null
          const dueSince = formatMoment(i18n.language, item.due_at)
          return <li key={item.notice_id} className="flex min-w-0 flex-wrap items-center justify-between gap-x-3 gap-y-2 py-2.5 first:pt-0 last:pb-0">
            <p id={rowId} className="min-w-0 flex-1 basis-56 text-sm [overflow-wrap:anywhere]">
              {scheduled !== null
                ? t('studyReview.due.row', { scheduled: formatMoment(i18n.language, scheduled), due: dueSince })
                : t('studyReview.due.rowNoSchedule', { due: dueSince })}
            </p>
            <div className="flex min-w-0 flex-wrap items-center gap-1">
              <Link href={guidedReviewHref({ id: item.review_id, revision: item.revision }, workspace)} prefetch={false} aria-describedby={rowId}
                onClick={() => opened(item)} className={openLink}>
                {t('studyReview.due.open')}
              </Link>
              <Button variant="ghost" className="min-h-11 min-w-11" aria-describedby={rowId} disabled={busy} onClick={() => void run(item, 'not_now')}>
                {t('studyReview.due.notNow')}
              </Button>
              <Button variant="ghost" className="min-h-11 min-w-11" aria-describedby={rowId} disabled={busy} onClick={() => void run(item, 'stop')}>
                {t('studyReview.due.stop')}
              </Button>
            </div>
          </li>
        })}
      </ul>
    </section>}
    <p role="status" className="sr-only">{said}</p>
  </>
}
