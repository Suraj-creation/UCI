import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { OfferCard } from '@/features/learning-offers/OfferCard'
import LearningOffersPage from '@/features/learning-offers/LearningOffersPage'
import { useLearningOffers } from '@/features/learning-offers/useLearningOffers'
import OfferReviewBrief from '@/features/study-review/OfferReviewBrief'
import StudyReviewResultPage from '@/features/study-review/StudyReviewResultPage'
import { offerReviewHref, offerReviewTarget, reviewHref } from '@/features/study-review/model'
import type { OfferReviewTarget } from '@/features/study-review/model'
import { invalidateStudyReviews } from '@/features/study-review/useStudyReview'
import { updateRecoveryPrincipal } from '@/lib/recovery-principal'

const { fetch, replace } = vi.hoisted(() => ({ fetch: vi.fn<typeof globalThis.fetch>(), replace: vi.fn() }))
vi.mock('next/navigation', () => ({ useRouter: () => ({ replace, push: vi.fn() }) }))
vi.mock('react-i18next', async () => {
  const locale = (await import('@/locales/en/app.json')).default as Record<string, string>
  return { useTranslation: () => ({
    i18n: { language: 'en' },
    t: (key: string, variables: Record<string, string | number> = {}) =>
      (locale[key] ?? key).replace(/{{(\w+)}}/g, (_, name) => String(variables[name] ?? '')),
  }) }
})

const scope = { principal: 'user:pilot', workspace: 'biology-lab' }
const target = { id: 'ab'.repeat(16), version: 7 }
const sourceHref = '/learning/mastery/plant-energy?dt_workspace=biology-lab&objective=objective-2'
const preview = {
  offer_id: target.id, offer_version: target.version, source_kind: 'mastery',
  source_title: 'Plant energy', source_label: 'Explain ATP synthesis',
  source_revision: 'ab'.repeat(32), source_href: sourceHref,
  title: 'Review ATP synthesis', criteria: ['Review how ATP is made'],
}
const saved = {
  id: '0fd57293-1f5e-478d-ad6c-d217a9315fe4', revision: 1, title: preview.title,
  source_title: preview.source_title, source_label: preview.source_label, source_kind: 'mastery',
  source_href: sourceHref, source_revision: preview.source_revision, session_id: null,
  status: 'queued', older_source: false, created_at: 1700000000, updated_at: 1700000001,
}

beforeEach(() => {
  sessionStorage.clear()
  window.history.replaceState(null, '', offerReviewHref(target, scope.workspace))
  updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: 'pilot' })
  fetch.mockReset()
  replace.mockReset()
  vi.stubGlobal('fetch', fetch)
})

afterEach(() => {
  cleanup()
  updateRecoveryPrincipal(null)
  vi.unstubAllGlobals()
})

it('carries the exact offer version into a read-only private brief that can be cancelled', async () => {
  const close = vi.fn()
  fetch.mockImplementation(async (input, request) => {
    expect(request?.method).toBeUndefined()
    const parsed = new URL(String(input), window.location.origin)
    expect(parsed.pathname).toBe('/api/study-reviews/offers/' + target.id)
    expect(parsed.searchParams.get('version')).toBe('7')
    expect(parsed.searchParams.get('dt_workspace')).toBe(scope.workspace)
    return Response.json(preview)
  })
  const query = new URL(offerReviewHref(target, scope.workspace), window.location.origin).searchParams
  expect(offerReviewTarget(query)).toEqual(target)
  query.set('offer_version', '7.1')
  expect(offerReviewTarget(query)).toBeNull()
  render(<OfferReviewBrief scope={scope} target={target} close={close} />)
  const dialog = await screen.findByRole('dialog', { name: 'Review brief' })
  expect(await within(dialog).findByText(preview.source_label)).toBeVisible()
  expect(within(dialog).getByText('Private to you')).toBeVisible()
  expect(within(dialog).getByRole('textbox', { name: 'Review title' })).toHaveValue(preview.title)
  expect(within(dialog).queryByRole('button', { name: 'Edit source' })).not.toBeInTheDocument()
  fireEvent.click(within(dialog).getByRole('button', { name: 'Cancel' }))
  expect(close).toHaveBeenCalledOnce()
  expect(fetch).toHaveBeenCalledTimes(1)
})

it.each(['mastery', 'practice'] as const)('gates the prepare action to available %s offers and the scoped target', kind => {
  const item = {
    ...target, kind, status: 'available' as const,
    title: preview.source_label, source_title: preview.source_title, due_at: 1700000000,
    checked_at: 1700000001, evidence_at: null, wake_at: null,
  }
  const props = { item, timezone: 'UTC', busy: false, act: async () => false }
  const view = render(<OfferCard {...props} />)
  expect(screen.queryByRole('link', { name: 'Prepare a review for later' })).not.toBeInTheDocument()
  view.rerender(<OfferCard {...props} prepareWorkspace={scope.workspace} />)
  expect(screen.getByRole('link', { name: 'Prepare a review for later' })).toHaveAttribute('href', offerReviewHref(target, scope.workspace))
  view.rerender(<OfferCard {...props} item={{ ...item, status: 'snoozed' }} prepareWorkspace={scope.workspace} />)
  expect(screen.queryByRole('link', { name: 'Prepare a review for later' })).not.toBeInTheDocument()
})

it('checks an interrupted acceptance and retries only the same held command after a proven miss', async () => {
  const submissions: Record<string, unknown>[] = []
  let lookups = 0
  fetch.mockImplementation(async (input, request) => {
    const parsed = new URL(String(input), window.location.origin)
    if (parsed.pathname.includes('/commands/')) {
      expect(parsed.pathname.endsWith(String(submissions[0].command_id))).toBe(true)
      lookups += 1
      return Response.json({ detail: lookups === 1 ? 'Unavailable' : { code: 'receipt_missing' } }, { status: 404 })
    }
    if (request?.method !== 'POST') return Response.json(preview)
    submissions.push(JSON.parse(String(request.body)))
    expect(parsed.pathname).toBe('/api/study-reviews/offers/' + target.id)
    if (submissions.length === 1) throw new TypeError('Response interrupted')
    return Response.json(saved)
  })
  render(<OfferReviewBrief scope={scope} target={target} close={() => {}} />)
  fireEvent.change(await screen.findByRole('textbox', { name: 'Review title' }), { target: { value: 'Adjusted review' } })
  fireEvent.change(screen.getByRole('textbox', { name: 'Criterion 1' }), { target: { value: 'Explain ATP production' } })
  fireEvent.click(screen.getByRole('button', { name: 'Prepare review' }))
  fireEvent.click(await screen.findByRole('button', { name: 'Check saved result' }))
  expect(await screen.findByRole('button', { name: 'Check saved result' })).toBeVisible()
  expect(screen.queryByRole('button', { name: 'Try again' })).not.toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Check saved result' }))
  fireEvent.click(await screen.findByRole('button', { name: 'Try again' }))
  await waitFor(() => expect(replace).toHaveBeenCalledWith(reviewHref(saved, scope.workspace)))
  expect(screen.queryByRole('button', { name: 'Prepare review' })).not.toBeInTheDocument()
  expect(submissions).toHaveLength(2)
  expect(submissions[0]).toEqual({
    source_revision: preview.source_revision, offer_version: target.version, command_id: expect.any(String),
    title: 'Adjusted review', criteria: ['Explain ATP production'],
  })
  expect(submissions[1]).toStrictEqual(submissions[0])
})

it.each([401, 403, 404])('retains the admission ID after a neutral %s response', async status => {
  let commandId: string | undefined
  let submissions = 0
  fetch.mockImplementation(async (input, request) => {
    const path = new URL(String(input), window.location.origin).pathname
    if (path.includes('/commands/')) {
      expect(path).toBe('/api/study-reviews/commands/' + commandId)
      return Response.json(saved)
    }
    if (request?.method === 'POST') {
      commandId = JSON.parse(String(request.body)).command_id
      submissions += 1
      return Response.json({ detail: 'Unavailable' }, { status })
    }
    return Response.json(preview)
  })
  render(<OfferReviewBrief scope={scope} target={target} close={() => {}} />)
  fireEvent.click(await screen.findByRole('button', { name: 'Prepare review' }))
  fireEvent.click(await screen.findByRole('button', { name: 'Check saved result' }))
  await waitFor(() => expect(replace).toHaveBeenCalledWith(reviewHref(saved, scope.workspace)))
  expect(submissions).toBe(1)
})

it('returns focus to the Inbox controls if the original suggestion is gone', async () => {
  fetch.mockImplementation(async input => String(input).includes('/api/study-reviews/offers/')
    ? Response.json(preview)
    : Response.json({
      phase: 'visible', items: [], history: [], sources: [],
      preferences: { revision: 1, enabled: true, sources: ['mastery'], timezone: 'UTC',
        days: [0], start_minute: 0, end_minute: 1440, daily_cap: 2 },
    }))
  function Page({ prepareOffer }: { prepareOffer?: OfferReviewTarget }) {
    const controller = useLearningOffers(scope.workspace, scope.principal)
    return <LearningOffersPage workspace={scope.workspace} controller={controller} reviewScope={scope}
      canPrepareReview prepareOffer={prepareOffer} />
  }
  const page = render(<Page prepareOffer={target} />)
  await screen.findByText(preview.source_label)
  fireEvent.click(screen.getByRole('button', { name: 'Cancel' }))
  expect(replace).toHaveBeenCalledWith('/responsibilities?view=inbox&filter=offers&dt_workspace=biology-lab', { scroll: false })
  page.rerender(<Page />)
  await waitFor(() => expect(screen.getByRole('button', { name: 'Offer settings' })).toHaveFocus())
})

it.each([404, 409])('withholds an unavailable or changed brief (%s)', async status => {
  fetch.mockImplementation(async () => Response.json({ detail: { code: 'offer_changed' } }, { status }))
  render(<OfferReviewBrief scope={scope} target={target} close={() => {}} />)
  expect(await screen.findByText(status === 404 ? 'This suggestion is unavailable.' :
    'This suggestion changed. Return to Study Suggestions to open a new brief.')).toBeVisible()
  expect(screen.queryByRole('button', { name: 'Prepare review' })).not.toBeInTheDocument()
  expect(screen.queryByRole('textbox', { name: 'Review title' })).not.toBeInTheDocument()
})

it('retains a real native source link and withholds passages after withdrawal', async () => {
  let withdrawn = false
  const result = {
    recap: [{ text: 'ATP review content', citations: [{ message_id: 1, quote: 'Authorized passage' }] }],
    worked_example: { text: 'Example', citations: [] }, questions: [], checks: [],
  }
  fetch.mockImplementation(async () => Response.json({
    id: saved.id, revision: saved.revision,
    custody: { state: withdrawn ? 'source_withdrawn' : 'available', expires_at: 1700604800 },
    review: withdrawn ? null : { ...saved, status: 'ready', result },
  }))
  window.history.replaceState(null, '', reviewHref(saved, scope.workspace))
  render(<StudyReviewResultPage scope={scope} target={saved} workspace={scope.workspace} />)
  expect(await screen.findByText(preview.source_label)).toBeVisible()
  fireEvent.click(await screen.findByRole('button', { name: 'Open source passage 1' }))
  const citation = screen.getByRole('dialog', { name: 'Source passage' })
  expect(citation).toHaveTextContent('Authorized passage')
  expect(within(citation).getByRole('link', { name: 'Open learning source' })).toHaveAttribute('href', sourceHref)
  expect(within(citation).queryByRole('link', { name: 'Open conversation' })).not.toBeInTheDocument()
  withdrawn = true
  act(() => invalidateStudyReviews(scope.workspace))
  expect(await screen.findByText(/The source changed or was removed/)).toBeVisible()
  expect(screen.queryByText('Authorized passage')).not.toBeInTheDocument()
  expect(screen.queryByText('ATP review content')).not.toBeInTheDocument()
  expect(screen.queryByRole('link', { name: 'Open learning source' })).not.toBeInTheDocument()
})
