import { act, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { PracticeBriefControls } from '@/features/study-review/StudyBriefControls'
import StudyReviewResultPage from '@/features/study-review/StudyReviewResultPage'
import { reviewHref } from '@/features/study-review/model'
import { updateRecoveryPrincipal } from '@/lib/recovery-principal'

const request = vi.fn<typeof globalThis.fetch>()
const scope = { principal: 'user:pilot', workspace: 'lab' }
const target = { id: '0fd57293-1f5e-478d-ad6c-d217a9315fe4', revision: 1 }
const blockerId = 'a0534342-d8cb-5205-b84c-e6797622214e'
const question = 'How should AVEN focus this brief?'
const digest = 'b'.repeat(64)

vi.mock('next/navigation', () => ({ useRouter: () => ({ replace: vi.fn() }) }))

beforeEach(() => {
  window.history.replaceState(null, '', '/learning/practice?question=8&dt_workspace=lab')
  updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: 'pilot' })
  sessionStorage.clear()
  request.mockReset()
  vi.stubGlobal('fetch', request)
})

afterEach(() => {
  act(() => updateRecoveryPrincipal(null))
  vi.unstubAllGlobals()
})

it('hides the Practice brief entry when the scoped gate is off', async () => {
  request.mockResolvedValue(Response.json({ enabled: false }))
  const { container } = render(<PracticeBriefControls entryId={8} workspace={scope.workspace} />)
  await waitFor(() => expect(request).toHaveBeenCalled())
  expect(container).toBeEmptyDOMElement()
})

it('pins the selected Practice question before starting and opens the saved revision', async () => {
  request.mockImplementation(async input => {
    const url = new URL(String(input), window.location.origin)
    expect(url.searchParams.get('dt_workspace')).toBe(scope.workspace)
    if (url.pathname.endsWith('/availability')) return Response.json({ enabled: true })
    if (url.pathname.endsWith('/source')) {
      return Response.json({ practice_entry_id: 8, source_revision: digest, source_label: 'Which ocean?' })
    }
    return Response.json(target)
  })
  render(<PracticeBriefControls entryId={8} workspace={scope.workspace} />)
  fireEvent.click(await screen.findByRole('button', { name: 'Prepare a study brief' }))
  expect(await screen.findByText('Which ocean?')).toBeVisible()
  const writes = () => request.mock.calls.filter(([, init]) => init?.method === 'POST')
  expect(writes()).toHaveLength(1)
  fireEvent.click(screen.getByRole('button', { name: 'Start study brief' }))
  expect(await screen.findByRole('link', { name: 'Open study brief' })).toHaveAttribute('href', reviewHref(target, scope.workspace))
  expect(JSON.parse(String(writes()[1][1]?.body))).toEqual({
    command_id: expect.any(String), practice_entry_id: 8, source_revision: digest,
  })
})

it('asks the exact saved revision for focus and keeps an identical answer command after response loss', async () => {
  window.history.replaceState(null, '', reviewHref(target, scope.workspace))
  const answers: object[] = []
  let focus: 'apply' | null = null
  request.mockImplementation(async (input, init) => {
    const url = new URL(String(input), window.location.origin)
    expect(url.searchParams.get('dt_workspace')).toBe(scope.workspace)
    if (url.pathname.endsWith('/briefs/availability')) return Response.json({ enabled: true })
    if (url.pathname.endsWith('/brief-answer')) {
      answers.push(JSON.parse(String(init?.body)))
      if (answers.length === 1) throw new TypeError('Lost acknowledgement')
      focus = 'apply'
      return Response.json({ ...target, blocker_id: blockerId, focus })
    }
    return Response.json({
      ...target, custody: { state: 'available', expires_at: 2_000_000_000 },
      review: {
        ...target, title: 'Study brief', session_id: null, source_kind: 'practice', source_title: 'Ocean exercise',
        status: focus ? 'queued' : 'blocked', reason: focus ? '' : 'brief_needs_focus',
        result: null, brief: { blocker_id: blockerId, question, focus },
      },
    })
  })
  const opened = render(<StudyReviewResultPage scope={scope} target={target} workspace={scope.workspace} />)
  expect(await screen.findByText(question)).toBeVisible()
  const save = screen.getByRole('button', { name: 'Save focus' })
  expect(save).toBeDisabled()
  fireEvent.click(screen.getByRole('radio', { name: 'Apply it to an example' }))
  fireEvent.click(save)
  await screen.findByRole('alert')
  opened.unmount()
  render(<StudyReviewResultPage scope={scope} target={target} workspace={scope.workspace} />)
  fireEvent.click(await screen.findByRole('button', { name: 'Retry saving focus' }))
  await screen.findByText('Brief focus saved')
  expect(answers).toHaveLength(2)
  expect(answers[0]).toEqual({ command_id: expect.any(String), revision: 1, blocker_id: blockerId, focus: 'apply' })
  expect(answers[1]).toEqual(answers[0])
})


it('hides the saved blocker prompt when brief availability is withdrawn', async () => {
  window.history.replaceState(null, '', reviewHref(target, scope.workspace))
  request.mockImplementation(async input => {
    if (String(input).includes('/briefs/availability')) return Response.json({ enabled: false })
    return Response.json({
      ...target, custody: { state: 'available', expires_at: 2_000_000_000 },
      review: {
        ...target, title: 'Study brief', session_id: null, source_kind: 'practice',
        status: 'blocked', reason: 'brief_needs_focus', result: null,
        brief: { blocker_id: blockerId, question, focus: null },
      },
    })
  })
  render(<StudyReviewResultPage scope={scope} target={target} workspace={scope.workspace} />)
  expect(await screen.findByRole('heading', { name: 'Study brief' })).toBeVisible()
  await waitFor(() => expect(request.mock.calls.some(([url]) => String(url).includes('/briefs/availability'))).toBe(true))
  expect(screen.queryByText(question)).not.toBeInTheDocument()
  expect(screen.queryByRole('button', { name: 'Save focus' })).not.toBeInTheDocument()
})
