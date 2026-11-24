import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import GuidedReviewPage from '@/features/study-review/GuidedReviewPage'
import StudyReviewResultPage from '@/features/study-review/StudyReviewResultPage'
import ResponsibilitiesPage from '@/features/responsibilities/ResponsibilitiesPage'
import { guidedReviewHref, reviewHref } from '@/features/study-review/model'
import { updateRecoveryPrincipal } from '@/lib/recovery-principal'

const { fetch } = vi.hoisted(() => ({ fetch: vi.fn<typeof globalThis.fetch>() }))
vi.mock('next/navigation', () => ({
  useRouter: () => ({ replace: vi.fn(), push: vi.fn() }),
  useSearchParams: () => new URLSearchParams(window.location.search),
}))
vi.mock('@/hooks/useAuthStatus', () => ({ useAuthStatus: () => ({
  loading: false, enabled: true, authenticated: true, userId: 'pilot',
}) }))
vi.mock('react-i18next', async () => {
  const locale = (await import('@/locales/en/app.json')).default as Record<string, string>
  return { useTranslation: () => ({
    i18n: { language: 'en' },
    t: (key: string, variables: Record<string, string | number> = {}) =>
      (locale[key] ?? key).replace(/{{(\w+)}}/g, (_, name) => String(variables[name] ?? '')),
  }) }
})

const scope = { principal: 'user:pilot', workspace: 'biology-lab' }
const target = { id: '0fd57293-1f5e-478d-ad6c-d217a9315fe4', revision: 2 }
const source = '/learning/mastery/plant-energy?dt_workspace=biology-lab&objective=objective-2'
const base = {
  ...target, version: 1, phase: 'question', source_kind: 'mastery', position: 1, total: 1,
  used_help: false, title: 'ATP is made by chemiosmosis', source_title: 'The chemiosmosis lesson',
  source_label: 'Chemiosmosis', source_href: source, question: 'What drives ATP synthesis?',
  hint: null, answer: null, reference: null, due_at: null, answered: 0, assisted: 0, can_write: true,
}
const projectedCheck = {
  ...base, version: 5, phase: 'due', question: 'How does the proton gradient do work?',
  due_at: 1795350000,
  // A malformed projection must not render these cues or previous answers on the check screen.
  hint: 'The gradient powers ATP synthase', answer: 'Earlier response', reference: 'The saved reference',
}

beforeEach(() => {
  window.history.replaceState(null, '', guidedReviewHref(target, scope.workspace))
  updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: 'pilot' })
  fetch.mockReset()
  vi.stubGlobal('fetch', fetch)
})

afterEach(() => {
  cleanup()
  updateRecoveryPrincipal(null)
  vi.unstubAllGlobals()
})

function assertRequest(input: RequestInfo | URL) {
  const url = new URL(String(input), window.location.origin)
  expect(url.pathname).toBe('/api/study-reviews/' + target.id + '/guided')
  expect(url.searchParams.get('revision')).toBe('2')
  expect(url.searchParams.get('dt_workspace')).toBe(scope.workspace)
}

it('launches a separate exact-revision guided route from a ready review', async () => {
  window.history.replaceState(null, '', reviewHref(target, scope.workspace))
  fetch.mockImplementation(async input => {
    expect(new URL(String(input), window.location.origin).searchParams.get('include_custody')).toBe('true')
    return Response.json({
      ...target,
      custody: { state: 'available', expires_at: Date.now() / 1000 + 3600 },
      review: {
        ...base, status: 'ready', session_id: null, older_source: false,
        created_at: 1700000000, updated_at: 1700000001, result: {
          recap: [], questions: [{ question: base.question, answer: 'A proton gradient', citations: [] }],
          worked_example: { text: 'Example', citations: [] }, checks: [],
        },
      },
    })
  })
  render(<StudyReviewResultPage scope={scope} target={target} workspace={scope.workspace} />)
  const href = '/responsibilities?study_review=' + target.id + '&revision=2&dt_workspace=biology-lab&guided=1'
  expect(await screen.findByRole('link', { name: 'Start guided review' })).toHaveAttribute('href', href)
})

it('compares a saved response and opens the delayed check state while preserving a draft through help', async () => {
  let state: Record<string, unknown> = base
  const sent: Record<string, unknown>[] = []
  fetch.mockImplementation(async (input, options) => {
    assertRequest(input)
    if (options?.method !== 'POST') return Response.json(state)
    const command = JSON.parse(String(options.body))
    sent.push(command)
    if (command.action === 'help') state = { ...base, version: 2, used_help: true, hint: 'Worked sample from this review' }
    if (command.action === 'answer') state = { ...base, version: 3, phase: 'comparison', used_help: true,
      answer: command.answer, reference: 'The saved reference', answered: 1, assisted: 1 }
    if (command.action === 'advance') state = { ...base, version: 4, phase: 'scheduled',
      question: null, due_at: 1795350000, answered: 1, assisted: 1 }
    return Response.json(state)
  })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  const response = await screen.findByRole('textbox', { name: 'Your response' })
  expect(await screen.findByRole('heading', { name: base.question })).toHaveFocus()
  fireEvent.change(response, { target: { value: 'My explanation' } })
  fireEvent.click(screen.getByRole('button', { name: 'Show worked example' }))
  expect(await screen.findByText('Worked sample from this review')).toBeVisible()
  expect(screen.getByRole('textbox', { name: 'Your response' })).toHaveValue('My explanation')
  fireEvent.click(screen.getByRole('button', { name: 'Compare my answer' }))
  expect(await screen.findByRole('heading', { name: 'Compare with the reference' })).toBeVisible()
  expect(screen.getByText('My explanation')).toBeVisible()
  expect(screen.getByText('The saved reference')).toBeVisible()
  fireEvent.click(screen.getByRole('button', { name: 'Finish guided review' }))
  expect(await screen.findByRole('heading', { name: 'Later check scheduled' })).toHaveFocus()
  expect(screen.queryByText('The saved reference')).not.toBeInTheDocument()
  expect(sent).toEqual([
    { revision: 2, version: 1, action: 'help' },
    { revision: 2, version: 2, action: 'answer', answer: 'My explanation' },
    { revision: 2, version: 3, action: 'advance' },
  ])
})

it('routes a due check directly to its cue-free guided projection and reveals comparison only after submission', async () => {
  const submitted: Record<string, unknown>[] = []
  let state: Record<string, unknown> = projectedCheck
  fetch.mockImplementation(async (input, options) => {
    assertRequest(input)
    if (options?.method === 'POST') {
      submitted.push(JSON.parse(String(options.body)))
      state = { ...base, version: 6, phase: 'checked', question: projectedCheck.question,
        answer: 'My independent explanation', reference: 'The saved reference' }
    }
    return Response.json(state)
  })
  render(<ResponsibilitiesPage />)
  expect(await screen.findByRole('heading', { name: 'Unaided check' })).toBeVisible()
  expect(screen.getByRole('heading', { name: projectedCheck.question })).toBeVisible()
  expect(screen.getByText('Revision 2')).toBeVisible()
  for (const cue of [base.title, base.source_title, base.source_label, projectedCheck.hint, projectedCheck.answer, projectedCheck.reference]) {
    expect(screen.queryByText(cue)).not.toBeInTheDocument()
  }
  expect(screen.queryByRole('link', { name: 'Back to saved review' })).not.toBeInTheDocument()
  expect(screen.queryByRole('link', { name: 'Open learning source' })).not.toBeInTheDocument()
  expect(screen.queryByRole('button', { name: 'Show reference answer' })).not.toBeInTheDocument()
  fireEvent.change(screen.getByRole('textbox', { name: 'Your response' }), { target: { value: 'My independent explanation' } })
  fireEvent.click(screen.getByRole('button', { name: 'Submit unaided response' }))
  expect(await screen.findByRole('heading', { name: 'Check complete' })).toBeVisible()
  expect(screen.getByText('My independent explanation')).toBeVisible()
  expect(screen.getByText('The saved reference')).toBeVisible()
  expect(screen.getByRole('link', { name: 'Back to saved review' })).toHaveAttribute('href', reviewHref(target, scope.workspace))
  expect(submitted).toEqual([{ revision: 2, version: 5, action: 'check', answer: 'My independent explanation' }])
})

it('rechecks conflicts, retains the draft on the same question, and redacts state on revoked access', async () => {
  let revoked = false
  let version = 1
  fetch.mockImplementation(async (input, options) => {
    assertRequest(input)
    if (revoked) return new Response(null, { status: 404 })
    if (options?.method === 'POST') {
      version += 1
      return Response.json({ detail: 'Changed' }, { status: 409 })
    }
    return Response.json({ ...base, version })
  })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  fireEvent.change(await screen.findByRole('textbox', { name: 'Your response' }), { target: { value: 'Keep this draft' } })
  fireEvent.click(screen.getByRole('button', { name: 'Compare my answer' }))
  expect(await screen.findByText('This review changed. Check the current question before submitting.')).toBeVisible()
  expect(await screen.findByRole('textbox', { name: 'Your response' })).toHaveValue('Keep this draft')
  revoked = true
  await act(async () => fireEvent.focus(window))
  await waitFor(() => expect(screen.queryByText(base.question)).not.toBeInTheDocument())
  expect(screen.queryByRole('textbox', { name: 'Your response' })).not.toBeInTheDocument()
  expect(await screen.findByText('This guided review is unavailable.')).toBeVisible()
})

it('reads saved progress after a reveal response is lost and shows the helped comparison', async () => {
  let state: Record<string, unknown> = base
  const recorded = vi.fn()
  fetch.mockImplementation(async (input, options) => {
    assertRequest(input)
    if (options?.method === 'POST') {
      recorded(JSON.parse(String(options.body)))
      state = { ...base, version: 2, phase: 'comparison', used_help: true, reference: 'The saved reference', assisted: 1 }
      throw new TypeError('Lost response after saving')
    }
    return Response.json(state)
  })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  fireEvent.click(await screen.findByRole('button', { name: 'Show reference answer' }))
  expect(await screen.findByText('The saved reference')).toBeVisible()
  expect(screen.getByText('Practiced with help')).toBeVisible()
  expect(screen.queryByRole('textbox', { name: 'Your response' })).not.toBeInTheDocument()
  expect(recorded).toHaveBeenCalledExactlyOnceWith({ revision: 2, version: 1, action: 'reveal' })
})
