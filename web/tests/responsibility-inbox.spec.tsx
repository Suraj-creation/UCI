import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import Inbox from '@/features/responsibilities/Inbox'
import { artifactAccessChanged } from '@/features/responsibilities/stream'
import type { Lifecycle } from '@/features/responsibilities/useLifecycle'
import { updateRecoveryPrincipal } from '@/lib/recovery-principal'
import { availability, owner, parentId, summary, snapshot } from './fixtures/responsibilities'

const uuid = (n: number) => '00000000-0000-4000-8000-' + String(n).padStart(12, '0')
const { fetch, recover } = vi.hoisted(() => ({ fetch: vi.fn(), recover: vi.fn() }))
vi.mock('react-i18next', () => ({ useTranslation: () => ({ t: (key: string) => key, i18n: { language: 'en' } }) }))
vi.mock('next/link', () => ({
  default: ({ prefetch: _prefetch, onClick, ...props }: React.ComponentProps<'a'> & { prefetch?: boolean }) => (
    <a {...props} onClick={event => { onClick?.(event); event.preventDefault() }} />
  ),
}))

function page(pending: Lifecycle['pending'] = [], initialFilter: 'decisions' | 'results' | 'reconciliation' = 'decisions', pilots = false) {
  const gate = { owner, availability, current: () => true }
  const lifecycle = { cut: { ...snapshot(1), records: [summary(1)] }, readCurrent: true, pending, recover, busy: false, storageFailed: false }
  render(<Inbox gate={gate} lifecycle={lifecycle} initialFilter={initialFilter}
    studyReviewScope={pilots ? { principal: owner.principal, workspace: owner.workspace } : null} showOffers={pilots} />)
}

beforeEach(() => {
  window.history.replaceState(null, '', '/responsibilities?view=inbox&dt_workspace=ws_test')
  fetch.mockReset()
  recover.mockReset()
  vi.stubGlobal('fetch', fetch)
})
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

it('keeps the native Results filter and offers a separate suggestions link when both pilots are available', async () => {
  fetch.mockResolvedValue(Response.json({ read_only: false, has_more: false, next_after: null, items: [] }))
  page([], 'decisions', true)
  expect(screen.getByRole('button', { name: 'responsibilitiesInbox.results' })).toBeVisible()
  expect(screen.queryByRole('button', { name: 'studyReview.ready' })).toBeNull()
  expect(screen.getByRole('link', { name: 'learningOffers.tab' })).toHaveAttribute(
    'href', '/responsibilities?view=inbox&filter=offers&dt_workspace=ws_test'
  )
  expect(await screen.findByText('responsibilitiesInbox.noDecisions')).toBeVisible()
})

it('links two decisions on the same parent to their exact opaque action and review without writing', async () => {
  const now = new Date()
  const expires_at = new Date(Date.now() + 180_000).toISOString()
  fetch.mockImplementation(async () => Response.json({ read_only: false, has_more: false, next_after: null, items: [1, 2].map(i => ({
    kind: 'decision', responsibility_id: parentId, scope_version: 1, available_at: now.toISOString(),
    intent_id: uuid(i), action_id: uuid(i + 10), approval_id: uuid(i + 20), review_revision: i, expires_at,
    operation: i === 1 ? 'message.send' : 'document.update', target: i === 1 ? 'test-recipient' : 'test-document',
    audience: i === 1 ? 'test-audience' : null,
  })) }))
  page()
  const links = await screen.findAllByRole('link', { name: 'responsibilitiesInbox.reviewAction' })
  expect(links).toHaveLength(2)
  expect(links[0]).toHaveAttribute('href', expect.stringContaining('approval=' + uuid(21) + '&revision=1'))
  expect(links[1]).toHaveAttribute('href', expect.stringContaining('approval=' + uuid(22) + '&revision=2'))
  expect(fetch.mock.calls[0][0]).toContain('/inbox?filter=decisions&dt_workspace=ws_test')
  expect(fetch.mock.calls[0][1]).toMatchObject({ method: 'GET', headers: expect.objectContaining({ 'X-Responsibility-Context': owner.reviewedContext }) })
})

it('clears old results immediately on matching invalidation and never POSTs during refresh', async () => {
  const now = new Date().toISOString()
  fetch.mockResolvedValueOnce(Response.json({ read_only: false, has_more: false, next_after: null, items: [{
    kind: 'result', responsibility_id: parentId, scope_version: 1, available_at: now, occurrence_id: uuid(40),
    run_id: uuid(41), notice_id: uuid(42), acknowledged_at: null,
    report: { name: 'decision_report.md', sha256: '1'.repeat(64), bytes: 40 },
  }] })).mockImplementationOnce(() => new Promise(() => {}))
  // React can commit the new route before window.location updates during client navigation.
  page([], 'results')
  expect(await screen.findByRole('link', { name: 'responsibilitiesInbox.viewResult' })).toBeVisible()
  act(() => window.dispatchEvent(new CustomEvent(artifactAccessChanged, { detail: owner.reviewedContext })))
  expect(screen.queryByRole('link', { name: 'responsibilitiesInbox.viewResult' })).toBeNull()
  expect(fetch.mock.calls.every(call => call[1]?.method === 'GET')).toBe(true)
})

it('recovers the exact saved lifecycle receipt through the existing controller', async () => {
  fetch.mockResolvedValueOnce(Response.json({ read_only: false, has_more: false, next_after: null, items: [] }))
  page([{ command_id: uuid(55), request_id: uuid(56), operation: 'admit', created_at: Date.now() }])
  fireEvent.click(screen.getByRole('button', { name: 'responsibilitiesInbox.reconciliation' }))
  await act(async () => fireEvent.click(screen.getByRole('button', { name: 'responsibilities.checkReceipt' })))
  expect(recover).toHaveBeenCalledExactlyOnceWith(uuid(55))
})

it('reads the durable unknown attempt with empty browser storage and links only the original operation', async () => {
  fetch.mockResolvedValue(Response.json({ read_only: false, has_more: false, next_after: null, items: [{
    kind: 'reconciliation', responsibility_id: parentId, scope_version: 1, available_at: new Date().toISOString(),
    intent_id: uuid(50), action_id: uuid(51), approval_id: uuid(52), attempt_id: uuid(53),
    outcome: 'unknown', usage_state: 'unknown', stop_state: 'unknown', operation: 'document.update',
  }] }))
  page([], 'reconciliation')
  const link = await screen.findByRole('link', { name: 'responsibilitiesInbox.viewOperation' })
  expect(link).toHaveAttribute('href', expect.stringContaining('view=reconcile'))
  expect(link).toHaveAttribute('href', expect.stringContaining('action=' + uuid(51) + '&approval=' + uuid(52) + '&attempt=' + uuid(53)))
  expect(fetch.mock.calls[0][0]).toContain('/inbox?filter=reconciliation&dt_workspace=ws_test')
  expect(fetch.mock.calls.every(call => call[1]?.method === 'GET')).toBe(true)
  expect(recover).not.toHaveBeenCalled()
})

it('returns to the first filtered page when the server refuses a stale anchor', async () => {
  const now = new Date().toISOString()
  const expires_at = new Date(Date.now() + 180_000).toISOString()
  const row = {
    kind: 'decision', responsibility_id: parentId, scope_version: 1, available_at: now,
    intent_id: uuid(64), action_id: uuid(65), approval_id: uuid(66), review_revision: 1, expires_at,
    operation: 'message.send', target: 'test-recipient', audience: 'test-audience',
  }
  fetch
    .mockResolvedValueOnce(Response.json({ read_only: false, items: [row], has_more: true, next_after: 'cursor-for-first-page' }))
    .mockResolvedValueOnce(Response.json({ protocol_version: '1.0', error: { code: 'inbox_cursor_stale', message: 'Inbox cursor changed.', outcome: 'not_applied' } }, { status: 409 }))
    .mockResolvedValueOnce(Response.json({ read_only: false, items: [], has_more: false, next_after: null }))
  page()
  fireEvent.click(await screen.findByRole('button', { name: 'responsibilitiesInbox.next' }))
  expect(await screen.findByText('responsibilitiesInbox.pageChanged')).toBeVisible()
  expect(await screen.findByText('responsibilitiesInbox.noDecisions')).toBeVisible()
  expect(fetch.mock.calls.map(call => call[0])).toEqual([
    expect.stringContaining('/inbox?filter=decisions&dt_workspace=ws_test'),
    expect.stringContaining('/inbox?filter=decisions&after=cursor-for-first-page&dt_workspace=ws_test'),
    expect.stringContaining('/inbox?filter=decisions&dt_workspace=ws_test'),
  ])
})

it('restores the revalidated page and opened row focus when returning from a review', async () => {
  const now = new Date().toISOString()
  const expires_at = new Date(Date.now() + 180_000).toISOString()
  fetch.mockImplementation(async (input: string) => {
    const second = input.includes('after=original-page-anchor')
    const row = {
      kind: 'decision', responsibility_id: parentId, scope_version: 1, available_at: now,
      intent_id: uuid(second ? 72 : 71), action_id: uuid(second ? 82 : 81), approval_id: uuid(second ? 92 : 91),
      review_revision: 1, expires_at, operation: 'document.update', target: 'test-document', audience: null,
    }
    return Response.json({ read_only: false, items: [row], has_more: !second, next_after: second ? null : 'original-page-anchor' })
  })
  page()
  fireEvent.click(await screen.findByRole('button', { name: 'responsibilitiesInbox.next' }))
  const link = await screen.findByRole('link', { name: 'responsibilitiesInbox.reviewAction' })
  expect(link).toHaveAttribute('href', expect.stringContaining('approval=' + uuid(92)))
  fireEvent.click(link)
  cleanup()
  page()
  const returned = await screen.findByRole('link', { name: 'responsibilitiesInbox.reviewAction' })
  expect(returned).toHaveAttribute('href', expect.stringContaining('approval=' + uuid(92)))
  await waitFor(() => expect(returned).toHaveFocus())
  expect(fetch.mock.calls.at(-1)?.[0]).toContain('after=original-page-anchor')
})

it('shows Due checks above Ready results in the Results filter, with no title or source text (AC-46)', async () => {
  updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: 'alice' })
  const review = '0fd57293-1f5e-478d-ad6c-d217a9315fe4'
  fetch.mockImplementation(async (input: string) => {
    if (input.includes('/api/study-reviews/notices')) {
      return Response.json({ count: 1, items: [{
        notice_id: 'c'.repeat(32), review_id: review, revision: 1, due_at: 1_700_000_000, available_at: 1_700_000_100,
        href: '/responsibilities?study_review=' + review, why: { trigger: 'check_due', scheduled_at: 1_699_950_000 },
        title: 'Derivative of ln x', source_title: 'Calculus',
      }] })
    }
    if (input.includes('/api/study-reviews')) return Response.json({ items: [] })
    return Response.json({ read_only: false, has_more: false, next_after: null, items: [] })
  })
  try {
    page([], 'results', true)
    const due = await screen.findByRole('region', { name: 'studyReview.due.title' })
    const ready = screen.getByRole('region', { name: 'studyReview.readyRegion' })
    expect(due.compareDocumentPosition(ready) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
    for (const name of ['studyReview.due.open', 'studyReview.due.notNow', 'studyReview.due.stop']) {
      expect(within(due).getByRole(name === 'studyReview.due.open' ? 'link' : 'button', { name }).className).toContain('min-h-11')
    }
    expect(due.textContent).not.toMatch(/ln x|Calculus/)
    expect(fetch.mock.calls.every(call => call[1]?.method === 'GET' || call[1]?.method === undefined)).toBe(true)
  } finally {
    updateRecoveryPrincipal(null)
  }
})

it('shows no Due checks outside the Results filter or without a study-review pilot scope', async () => {
  updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: 'alice' })
  fetch.mockImplementation(async () => Response.json({ read_only: false, has_more: false, next_after: null, items: [] }))
  try {
    page([], 'decisions', true)
    expect(await screen.findByText('responsibilitiesInbox.noDecisions')).toBeVisible()
    cleanup()
    page([], 'results', false)
    expect(await screen.findByText('responsibilitiesInbox.noResults')).toBeVisible()
    expect(fetch.mock.calls.some(call => String(call[0]).includes('/api/study-reviews/notices'))).toBe(false)
  } finally {
    updateRecoveryPrincipal(null)
  }
})
