import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import ChatStudyReview from '@/features/study-review/ChatStudyReview'
import StudyReviewInbox from '@/features/study-review/StudyReviewInbox'
import StudyReviewResultPage from '@/features/study-review/StudyReviewResultPage'
import ContinueCard from '@/features/continue/ContinueCard'
import { reviewHref, reviewTarget, selectedMessageIds } from '@/features/study-review/model'
import { readStudyReview } from '@/features/study-review/api'
import { invalidateStudyReviews } from '@/features/study-review/useStudyReview'
import { updateRecoveryPrincipal } from '@/lib/recovery-principal'

const { fetch, replace } = vi.hoisted(() => ({ fetch: vi.fn<typeof globalThis.fetch>(), replace: vi.fn() }))
vi.mock('next/navigation', () => ({ useRouter: () => ({ replace }) }))
vi.mock('react-i18next', async () => {
  const locale = (await import('@/locales/en/app.json')).default as Record<string, string>
  return { useTranslation: () => ({ i18n: { language: 'en' }, t: (key: string, variables: Record<string, string | number> = {}) =>
    (locale[key] ?? key).replace(/{{(\w+)}}/g, (_, name) => String(variables[name] ?? '')) }) }
})

const scope = { principal: 'user:pilot', workspace: 'biology_lab' }
const sessionId = 'biology-chat'
const metadata = {
  id: '0fd57293-1f5e-478d-ad6c-d217a9315fe4', revision: 2, title: 'Light reactions',
  session_id: sessionId, source_title: 'Biology class', status: 'ready', older_source: false,
  created_at: 1700000000, updated_at: 1700000001,
}
const target = { id: metadata.id, revision: metadata.revision }
const expiresAt = 1700604800
const custodyResponse = (state: string, review: object | null, revision = target.revision) => ({
  id: target.id, revision, custody: { state, expires_at: expiresAt }, review,
})
const reference = { message_id: 12, quote: 'Source quote' }
const checkedResult = {
  recap: [{ text: 'Checked content', citations: [reference] }],
  worked_example: { text: 'Example', citations: [] },
  questions: [{ question: 'How is ATP made?', answer: 'Hidden answer', citations: [reference] }],
  checks: [{ criterion: 'Cite sources', status: 'met', detail: 'All claims cite their source' }],
}

beforeEach(() => {
  window.history.replaceState(null, '', '/chat/' + sessionId + '?dt_workspace=' + scope.workspace)
  updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: 'pilot' })
  sessionStorage.clear()
  fetch.mockReset()
  vi.stubGlobal('fetch', fetch)
})

afterEach(() => {
  cleanup()
  updateRecoveryPrincipal(null)
  vi.unstubAllGlobals()
})

it('retains the exact authorized revision and workspace in a canonical review link', () => {
  const target = { id: '0fd57293-1f5e-478d-ad6c-d217a9315fe4', revision: 3 }
  const url = new URL(reviewHref(target, 'lab space'), 'http://localhost')
  expect(url.pathname).toBe('/responsibilities')
  expect(url.searchParams.get('dt_workspace')).toBe('lab space')
  expect(reviewTarget(url.searchParams)).toEqual(target)
  url.searchParams.set('revision', '3.5')
  expect(reviewTarget(url.searchParams)).toBeNull()
})

it('submits persisted selected messages in source order without duplicates or foreign rows', () => {
  const source = [19, 4, 27].map(id => ({ id, role: 'user' as const, text: 'Source', created_at: null }))
  expect(selectedMessageIds(source, [27, 27, 19, -3, 33])).toEqual([19, 27])
})

it('uses the same canonical revision link from the original Chat and Inbox Ready', async () => {
  fetch.mockImplementation(async input => {
    const url = new URL(String(input), window.location.origin)
    expect(url.searchParams.get('dt_workspace')).toBe(scope.workspace)
    expect(url.searchParams.get('session_id') === sessionId || url.searchParams.get('ready_only') === 'true').toBe(true)
    return Response.json({ items: [metadata] })
  })
  render(<>
    <ChatStudyReview scope={scope} sessionId={sessionId} launch={null} close={() => {}} canPrepare />
    <StudyReviewInbox scope={scope} filter="ready" />
  </>)
  const chat = await screen.findByRole('region', { name: 'Study reviews in this conversation' })
  const inbox = screen.getByRole('region', { name: 'Ready study reviews' })
  const chatLink = within(chat).getByRole('link', { name: 'Open review' })
  const inboxLink = await within(inbox).findByRole('link', { name: 'Open review' })
  expect(chatLink).toHaveAttribute('href', reviewHref(metadata, scope.workspace))
  expect(inboxLink.getAttribute('href')).toEqual(chatLink.getAttribute('href'))
})

it('shows the saved review section and revision as separately readable metadata', async () => {
  const href = reviewHref(metadata, scope.workspace, 'practice')
  fetch.mockResolvedValue(Response.json({ items: [
    { ...metadata, href, kind: 'review', section: 'practice', kept: true },
  ] }))
  render(<ContinueCard workspace={scope.workspace} principal={scope.principal} />)
  const list = await screen.findByRole('region', { name: /^Continue$/ })
  expect(within(list).getByText('Practice', { exact: true })).toBeVisible()
  expect(within(list).getByText('Revision 2', { exact: true })).toBeVisible()
  expect(within(list).getByRole('link', { name: 'Open review — Light reactions' })).toHaveAttribute('href', href)
})

it('pins the selected source at approval and resends the original command only after a scoped missing receipt', async () => {
  const admissions: Record<string, unknown>[] = []
  const lookups: string[] = []
  const sourceSelection = { session_id: sessionId, branch_id: 12, message_ids: [5, 12] }
  fetch.mockImplementation(async (input, init) => {
    const url = new URL(String(input), window.location.origin)
    switch (url.pathname) {
      case '/api/study-reviews/source':
        expect(url.searchParams.get('branch_id')).toBe('12')
        return Response.json({ session_id: sessionId, source_title: metadata.source_title, branch_id: 12, messages: [
          { id: 5, role: 'user', text: 'How do light reactions work?', created_at: null },
          { id: 12, role: 'assistant', text: 'They use energy from light.', created_at: null },
        ] })
      case '/api/study-reviews/preview':
        expect(JSON.parse(String(init?.body))).toEqual(sourceSelection)
        return Response.json({ source_revision: 'pinned-digest', title: metadata.title, source_title: metadata.source_title, criteria: ['Cite the selected messages'], message_count: 2 })
      case '/api/study-reviews':
        if (init?.method !== 'POST') return Response.json({ items: [] })
        admissions.push(JSON.parse(String(init.body)))
        if (admissions.length === 1) throw new TypeError('Dropped response')
        return Response.json(metadata)
      default:
        lookups.push(url.pathname.split('/').at(-1)!)
        return Response.json({ detail: lookups.length === 1 ? 'Not found' : { code: 'receipt_missing' } }, { status: 404 })
    }
  })

  const props = { scope, sessionId, canPrepare: true, close: () => {
    rendered.rerender(<ChatStudyReview scope={scope} sessionId={sessionId} launch={null} close={() => {}} canPrepare />)
  } }
  const rendered = render(<ChatStudyReview {...props} launch={{ messageId: 12, branchId: 12 }} />)
  expect(await screen.findByRole('checkbox', { name: /They use energy/ })).toBeChecked()
  fireEvent.click(screen.getByRole('checkbox', { name: /How do light reactions/ }))
  await act(async () => { fireEvent.click(screen.getByRole('button', { name: 'Review brief' })) })
  const brief = await screen.findByRole('dialog', { name: 'Review brief' })
  expect(within(brief).getByText('Private to you')).toBeVisible()
  fireEvent.change(within(brief).getByRole('textbox', { name: 'Review title' }), { target: { value: 'My study review' } })
  await act(async () => { fireEvent.click(within(brief).getByRole('button', { name: 'Prepare review' })) })
  await act(async () => { fireEvent.click(screen.getByRole('button', { name: 'Check saved result' })) })
  expect(await screen.findByRole('button', { name: 'Check saved result' })).toBeVisible()
  expect(screen.queryByRole('button', { name: 'Try again' })).toBeNull()
  await act(async () => { fireEvent.click(screen.getByRole('button', { name: 'Check saved result' })) })
  await act(async () => { fireEvent.click(screen.getByRole('button', { name: 'Try again' })) })
  expect(admissions).toHaveLength(2)
  expect(admissions[0]).toEqual({ ...sourceSelection, source_revision: 'pinned-digest', command_id: expect.any(String), title: 'My study review', criteria: ['Cite the selected messages'] })
  expect(lookups).toEqual([admissions[0].command_id, admissions[0].command_id])
  expect(admissions[1]).toStrictEqual(admissions[0])
})

it('reveals checked answers on demand and removes result content when access is revoked', async () => {
  let allowed = true
  let latestRevision = 2
  fetch.mockImplementation(async input => {
    const url = new URL(String(input), window.location.origin)
    expect(url.searchParams.get('revision')).toBe('2')
    expect(url.searchParams.get('include_custody')).toBe('true')
    return allowed ? Response.json(custodyResponse('available', {
      ...metadata, latest_revision: latestRevision, result: checkedResult,
    })) : Response.json({ detail: 'Not found' }, { status: 404 })
  })
  window.history.replaceState(null, '', reviewHref(target, scope.workspace))
  render(<StudyReviewResultPage scope={scope} target={target} workspace={scope.workspace} />)
  expect(await screen.findByText('Checked content')).toBeVisible()
  expect(screen.getByText(/^Saved review expires/)).toBeVisible()
  const practice = screen.getByRole('heading', { name: 'Practice' })
  expect(screen.getByRole('link', { name: 'Practice' })).toHaveAttribute('href', '#' + practice.id)
  expect(practice.compareDocumentPosition(screen.getByRole('heading', { name: 'Checks' })) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
  expect(screen.getByRole('region', { name: 'Checks' })).toBeVisible()
  expect(screen.queryByText('Hidden answer')).toBeNull()
  fireEvent.click(screen.getByRole('button', { name: 'Show answer' }))
  expect(screen.getByText('Hidden answer')).toBeVisible()
  latestRevision = 3
  act(() => invalidateStudyReviews(scope.workspace))
  expect(await screen.findByRole('link', { name: 'Open revision 3' })).toHaveAttribute('href', reviewHref({ ...target, revision: 3 }, scope.workspace))
  expect(screen.queryByRole('button', { name: 'Ask for changes' })).toBeNull()
  expect(screen.getByText('Checked content')).toBeVisible()
  fireEvent.click(screen.getAllByRole('button', { name: 'Open source message 12' })[0])
  expect(screen.getByRole('dialog', { name: 'Source message' })).toHaveTextContent('Source quote')
  await act(async () => invalidateStudyReviews(scope.workspace))
  expect(screen.getByRole('dialog', { name: 'Source message' })).toHaveTextContent('Source quote')
  expect(screen.getByText('Hidden answer')).toBeVisible()
  allowed = false
  act(() => invalidateStudyReviews(scope.workspace))
  expect(await screen.findByText('This review is unavailable.')).toBeVisible()
  expect(screen.queryByText(metadata.title)).toBeNull()
  expect(screen.queryByText('Checked content')).toBeNull()
  expect(screen.queryByText('Source quote')).toBeNull()
  expect(screen.queryByRole('button', { name: 'Export Markdown' })).toBeNull()

  allowed = true
  act(() => invalidateStudyReviews(scope.workspace))
  expect(await screen.findByText('Checked content')).toBeVisible()
  expect(screen.queryByRole('dialog', { name: 'Source message' })).toBeNull()
  expect(screen.queryByText('Source quote')).toBeNull()
  expect(screen.queryByText('Hidden answer')).toBeNull()
  fireEvent.click(screen.getAllByRole('button', { name: 'Open source message 12' })[0])
  expect(screen.getByRole('dialog', { name: 'Source message' })).toHaveTextContent('Source quote')
})


it('discards a selected citation when access is being checked or a different revision opens', async () => {
  const oldTarget = { id: metadata.id, revision: 2 }
  const nextTarget = { id: metadata.id, revision: 3 }
  fetch.mockImplementation(async input => {
    const revision = Number(new URL(String(input), window.location.origin).searchParams.get('revision'))
    return Response.json(custodyResponse('available', { ...metadata, revision, branch_id: revision + 40, source_revision: String(revision).repeat(64), result: {
      recap: [{ text: 'Checked content ' + revision, citations: [{ message_id: 12, quote: 'Quote from revision ' + revision }] }],
      worked_example: { text: 'Example', citations: [] },
      questions: [],
      checks: [],
    } }, revision))
  })
  window.history.replaceState(null, '', reviewHref(oldTarget, scope.workspace))
  const rendered = render(<StudyReviewResultPage scope={scope} target={oldTarget} workspace={scope.workspace} />)
  fireEvent.click(await screen.findByRole('button', { name: 'Open source message 12' }))
  expect(screen.getByRole('dialog', { name: 'Source message' })).toHaveTextContent('Quote from revision 2')

  rendered.rerender(<StudyReviewResultPage scope={scope} target={oldTarget} workspace={scope.workspace} checking />)
  expect(screen.queryByRole('dialog', { name: 'Source message' })).toBeNull()
  expect(screen.queryByText('Checked content 2')).toBeNull()

  window.history.replaceState(null, '', reviewHref(nextTarget, scope.workspace))
  rendered.rerender(<StudyReviewResultPage scope={scope} target={nextTarget} workspace={scope.workspace} />)
  expect(await screen.findByText('Checked content 3')).toBeVisible()
  expect(screen.queryByRole('dialog', { name: 'Source message' })).toBeNull()
  expect(screen.queryByText('Quote from revision 2')).toBeNull()
  fireEvent.click(screen.getByRole('button', { name: 'Open source message 12' }))
  const dialog = screen.getByRole('dialog', { name: 'Source message' })
  expect(dialog).toHaveTextContent('Quote from revision 3')
  const link = within(dialog).getByRole('link').getAttribute('href')!
  const url = new URL(link, window.location.origin)
  expect(url.pathname).toBe('/chat/' + sessionId)
  expect(url.searchParams.get('dt_workspace')).toBe(scope.workspace)
  expect(url.searchParams.get('branch')).toBe('43')
})

it('closes protected controls and fences a delayed blob when custody changes', async () => {
  let state = 'available'
  let releaseBlob!: (blob: Blob) => void
  const blob = vi.fn(() => new Promise<Blob>(resolve => { releaseBlob = resolve }))
  const click = vi.spyOn(HTMLAnchorElement.prototype, 'click')
  let exportSignal: AbortSignal | null | undefined
  fetch.mockImplementation(async (input, init) => {
    if (String(input).includes('/download?')) {
      exportSignal = init?.signal
      const response = new Response()
      response.blob = blob
      return response
    }
    return Response.json(custodyResponse(state, state === 'available' ? { ...metadata, result: checkedResult } : null))
  })
  window.history.replaceState(null, '', reviewHref(target, scope.workspace))
  const local = JSON.stringify(localStorage)
  try {
    render(<StudyReviewResultPage scope={scope} target={target} workspace={scope.workspace} />)
    fireEvent.click(await screen.findByRole('button', { name: 'Export Markdown' }))
    await act(async () => {})
    expect(blob).toHaveBeenCalledOnce()
    fireEvent.click(screen.getByRole('button', { name: 'Show answer' }))
    expect(screen.getByText('Hidden answer')).toBeVisible()
    fireEvent.click(screen.getAllByRole('button', { name: 'Open source message 12' })[0])
    expect(screen.getByRole('dialog')).toHaveTextContent('Source quote')

    state = 'source_withdrawn'
    act(() => invalidateStudyReviews(scope.workspace))
    expect(await screen.findByText(/The source changed or was removed/)).toBeVisible()
    expect(screen.getByRole('heading', { name: 'Study review' })).toBeVisible()
    expect(screen.getByText('Revision 2')).toBeVisible()
    expect(screen.queryByRole('dialog')).toBeNull()
    for (const text of [metadata.title, 'Checked content', 'Hidden answer', 'Source quote']) {
      expect(screen.queryByText(text)).toBeNull()
    }
    expect(screen.getAllByRole('link').map(link => link.textContent)).toEqual(['Back to Inbox'])
    expect(screen.queryAllByRole('button')).toHaveLength(0)
    expect(exportSignal?.aborted).toBe(true)

    state = 'available'
    act(() => invalidateStudyReviews(scope.workspace))
    expect(await screen.findByText('Checked content')).toBeVisible()
    expect(screen.queryByRole('dialog')).toBeNull()
    expect(screen.queryByText('Hidden answer')).toBeNull()
    await act(async () => releaseBlob(new Blob(['old protected bytes'])))
    expect(click).not.toHaveBeenCalled()

    state = 'expired_cleanup_pending'
    act(() => invalidateStudyReviews(scope.workspace))
    expect(await screen.findByText(/AVEN is still clearing its stored copy/)).toBeVisible()
    state = 'expired_removed'
    act(() => invalidateStudyReviews(scope.workspace))
    expect(await screen.findByText(/AVEN removed the saved content from its active review store/)).toBeVisible()
    expect(screen.getByText('Manage downloaded copies where you saved them.')).toBeVisible()
    expect(screen.queryByText('Checked content')).toBeNull()
    expect(screen.queryAllByRole('button')).toHaveLength(0)
    expect(JSON.stringify(localStorage)).toBe(local)
    expect(sessionStorage.length).toBe(0)
  } finally {
    click.mockRestore()
  }
})

it('ignores a delayed response from the previous revision', async () => {
  let releaseRead!: (value: Response) => void
  let delayedSignal: AbortSignal | null | undefined
  fetch.mockImplementation(async (input, init) => {
    const revision = Number(new URL(String(input), window.location.origin).searchParams.get('revision'))
    if (revision === 2) {
      delayedSignal = init?.signal
      return new Promise<Response>(resolve => { releaseRead = resolve })
    }
    return Response.json(custodyResponse('expired_removed', null, revision))
  })
  const next = { ...target, revision: 3 }
  window.history.replaceState(null, '', reviewHref(target, scope.workspace))
  const result = render(<StudyReviewResultPage scope={scope} target={target} workspace={scope.workspace} />)
  expect(delayedSignal?.aborted).toBe(false)
  window.history.replaceState(null, '', reviewHref(next, scope.workspace))
  result.rerender(<StudyReviewResultPage scope={scope} target={next} workspace={scope.workspace} />)
  expect(await screen.findByText('Revision 3')).toBeVisible()
  expect(delayedSignal?.aborted).toBe(true)
  await act(async () => releaseRead(Response.json(custodyResponse('available', { ...metadata, result: checkedResult }))))
  expect(screen.getByText('Revision 3')).toBeVisible()
  expect(screen.queryByText('Checked content')).toBeNull()
})

it.each([
  { ...custodyResponse('source_withdrawn', null), revision: 3 },
  { ...custodyResponse('source_withdrawn', null), id: 'somewhere-else' },
  custodyResponse('invented_status', null),
  custodyResponse('expired_removed', { ...metadata, result: checkedResult }),
  custodyResponse('available', null),
  custodyResponse('available', { ...metadata, revision: 3, result: checkedResult }),
  custodyResponse('available', { ...metadata, status: 'withdrawn', result: null }),
  { ...custodyResponse('source_withdrawn', null), custody: { state: 'source_withdrawn', expires_at: '1700604800' } },
  { ...custodyResponse('source_withdrawn', null), title: 'Private extra field' },
])('rejects misplaced or malformed custody data (%#)', async payload => {
  fetch.mockResolvedValue(Response.json(payload))
  await expect(readStudyReview(scope.workspace, target, new AbortController().signal)).rejects.toThrow()
})

function resultPage(review: Record<string, unknown>) {
  fetch.mockImplementation(async () => Response.json(custodyResponse('available', { ...metadata, ...review })))
  window.history.replaceState(null, '', reviewHref(target, scope.workspace))
  return render(<StudyReviewResultPage scope={scope} target={target} workspace={scope.workspace} />)
}

it('says one question is held back for the later check only while the server holds one back', async () => {
  const held = resultPage({ result: checkedResult, held_back: 1 })
  expect(await screen.findByText('One question is held back for your later check.')).toBeVisible()
  held.unmount()
  resultPage({ result: checkedResult, held_back: 0 })
  expect(await screen.findByText('Checked content')).toBeVisible()
  expect(screen.queryByText(/held back/)).toBeNull()
})

const forbiddenClaim = /provider|billed|\bbill|charged|finished|\bstopped\b|\bterminated\b/i

it.each([
  { status: 'queued', reason: 'provider_unavailable', copy: null, chip: 'Queued' },
  { status: 'failed', reason: 'provider_unavailable', copy: 'AVEN couldn’t finish this review. You can retry it from this revision.' },
  { status: 'failed', reason: 'attempts_exhausted', copy: 'AVEN couldn’t finish this review. You can retry it from this revision.' },
  { status: 'failed', reason: 'budget_exhausted',
    copy: 'This review reached today’s study-review allowance for your account. You can retry it once the allowance renews.' },
  { status: 'cancelled', reason: 'owner_cancelled', copy: null, chip: 'Cancelled' },
  { status: 'stopping', reason: null, copy: 'AVEN is checking whether the running step has ended.' },
  { status: 'stop_not_confirmed', reason: null, copy: 'AVEN is still holding usage for the last step.' },
])('shows only AVEN-side copy for $status/$reason and never claims what the provider did (AC-48)', async ({ status, reason, copy, chip }) => {
  resultPage({ status, reason, result: null })
  if (copy) expect(await screen.findByText(copy)).toBeVisible()
  else expect((await screen.findAllByText(chip!)).length).toBeGreaterThan(0)
  const page = document.body.textContent ?? ''
  expect(page).not.toMatch(forbiddenClaim)
  if (status !== 'failed' || reason !== 'budget_exhausted') expect(page).not.toMatch(/allowance/)
})

it('keeps every English status and notice string free of provider, stopped, finished or billing claims', async () => {
  const locale = (await import('@/locales/en/app.json')).default as Record<string, string>
  const keys = Object.keys(locale).filter(key => /^studyReview\.(notice|status)\./.test(key))
  expect(keys).toContain('studyReview.notice.budget_exhausted')
  for (const key of keys) expect(locale[key], key).not.toMatch(forbiddenClaim)
})

function continueItem(over: Record<string, unknown>) {
  return { ...metadata, kind: 'review', href: reviewHref(metadata, scope.workspace) + '&guided=1', ...over }
}

it('labels a due check "Check due" with no title or source, and says when Practice already saw the item', async () => {
  fetch.mockResolvedValue(Response.json({ items: [
    continueItem({ guided: 'due', title: null, source_title: null, check_notice: 'available' }),
  ] }))
  const first = render(<ContinueCard workspace={scope.workspace} principal={scope.principal} />)
  const list = await screen.findByRole('region', { name: /^Continue$/ })
  expect(within(list).getByText('Check due')).toBeVisible()
  expect(within(list).getByRole('link', { name: 'Start later check' })).toHaveAttribute('href',
    '/responsibilities?study_review=' + metadata.id + '&revision=2&dt_workspace=' + scope.workspace + '&guided=1&entry=continue')
  expect(fetch.mock.calls.every(call => call[1]?.method !== 'POST')).toBe(true)
  expect(list.textContent).not.toMatch(/Light reactions|Biology class|practised/)
  first.unmount()
  fetch.mockResolvedValue(Response.json({ items: [
    continueItem({ guided: 'due', title: null, source_title: null, check_notice: 'suppressed',
      check_notice_reason: 'superseded_by_native', practised_at: 1700003000 }),
  ] }))
  render(<ContinueCard workspace={scope.workspace} principal={scope.principal} />)
  const again = await screen.findByRole('region', { name: /^Continue$/ })
  expect(within(again).getByText(/^You practised this in Practice on .+\. You can still take the check\.$/)).toBeVisible()
  expect(within(again).getByText('Check due')).toBeVisible()
})

it.each([
  { check_outcome: 'pending', label: 'Saving to Practice…' },
  { check_outcome: 'refused', label: 'Not recorded in Practice.' },
  { check_outcome: null, label: 'Check submitted' },
])('labels a submitted check by the link’s true state: $label', async ({ check_outcome, label }) => {
  fetch.mockResolvedValue(Response.json({ items: [
    continueItem({ guided: 'submitted', check_outcome, check_notice: 'acknowledged' }),
  ] }))
  render(<ContinueCard workspace={scope.workspace} principal={scope.principal} />)
  const list = await screen.findByRole('region', { name: /^Continue$/ })
  expect(within(list).getByText(label)).toBeVisible()
  expect(within(list).queryByText('Check due')).toBeNull()
  expect(within(list).getByRole('link').getAttribute('href')).not.toContain('entry=')
  // A pending write is never reported as recorded.
  if (check_outcome === 'pending') expect(list.textContent).not.toMatch(/Recorded in Practice/)
})
