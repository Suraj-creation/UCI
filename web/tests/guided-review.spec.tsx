import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { StrictMode } from 'react'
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
const openPath = '/api/study-reviews/' + target.id + '/guided/open'
const source = '/learning/mastery/plant-energy?dt_workspace=biology-lab&objective=objective-2'
const base = {
  ...target, version: 1, phase: 'question', source_kind: 'mastery', position: 1, total: 1,
  used_help: false, title: 'ATP is made by chemiosmosis', source_title: 'The chemiosmosis lesson',
  source_label: 'Chemiosmosis', source_href: source, question: 'What drives ATP synthesis?',
  hint: null, answer: null, reference: null, due_at: null, answered: 0, assisted: 0, can_write: true,
  can_remind: true,
}
const uuid = expect.stringMatching(/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/)
const projectedCheck = {
  ...base, version: 5, phase: 'due', question: 'How does the proton gradient do work?',
  due_at: 1795350000,
  // A malformed projection must not render these cues or previous answers on the check screen.
  hint: 'The gradient powers ATP synthase', answer: 'Earlier response', reference: 'The saved reference',
}

const formattedQuestion = [
  'Which idea connects **force** and *acceleration* to $F = ma$?',
  '1. Explain the first step.',
  '2. Use the variable `mass`.',
  '',
  'Use the [variable name](/fixture-material) in your reasoning.',
  '![Unneeded figure](/fixture-image.svg)',
  '<button id="raw-question-control">Raw control</button>',
].join('\n')

beforeEach(() => {
  window.sessionStorage.clear()
  window.history.replaceState(null, '', guidedReviewHref(target, scope.workspace))
  updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: 'pilot' })
  fetch.mockReset()
  vi.stubGlobal('fetch', fetch)
})

afterEach(() => {
  cleanup()
  vi.useRealTimers()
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
  fireEvent.click(screen.getByRole('button', { name: 'Schedule check' }))
  expect(await screen.findByRole('heading', { name: 'Later check scheduled' })).toHaveFocus()
  expect(screen.queryByText('The saved reference')).not.toBeInTheDocument()
  expect(sent).toEqual([
    { command_id: uuid, revision: 2, version: 1, action: 'help' },
    { command_id: uuid, revision: 2, version: 2, action: 'answer', answer: 'My explanation' },
    { command_id: uuid, revision: 2, version: 3, action: 'advance', window: { tz: expect.any(String), start: 480, end: 1260 } },
  ])
  expect(new Set(sent.map(command => command.command_id)).size).toBe(3)
})

it('routes a due check directly to its cue-free guided projection and reveals comparison only after submission', async () => {
  const submitted: Record<string, unknown>[] = []
  let state: Record<string, unknown> = projectedCheck
  fetch.mockImplementation(async (input, options) => {
    if (new URL(String(input), window.location.origin).pathname === openPath) return Response.json({ counted: false })
    assertRequest(input)
    if (options?.method === 'POST') {
      submitted.push(JSON.parse(String(options.body)))
      state = { ...base, version: 6, phase: 'checked', question: projectedCheck.question,
        answer: 'My independent explanation', reference: 'The saved reference' }
    }
    return Response.json(state)
  })
  render(<ResponsibilitiesPage />)
  expect(await screen.findByRole('heading', { name: 'Later check' })).toBeVisible()
  expect(screen.getByRole('heading', { name: projectedCheck.question })).toBeVisible()
  expect(screen.getByText('Revision 2')).toBeVisible()
  for (const cue of [base.title, base.source_title, base.source_label, projectedCheck.hint, projectedCheck.answer, projectedCheck.reference]) {
    expect(screen.queryByText(cue)).not.toBeInTheDocument()
  }
  expect(screen.queryByRole('link', { name: 'Back to saved review' })).not.toBeInTheDocument()
  expect(screen.queryByRole('link', { name: 'Open learning source' })).not.toBeInTheDocument()
  expect(screen.queryByRole('button', { name: 'Show reference answer' })).not.toBeInTheDocument()
  fireEvent.change(screen.getByRole('textbox', { name: 'Your response' }), { target: { value: 'My independent explanation' } })
  fireEvent.click(screen.getByRole('button', { name: 'Submit check' }))
  expect(await screen.findByRole('heading', { name: 'Check complete' })).toBeVisible()
  expect(screen.getByText('My independent explanation')).toBeVisible()
  expect(screen.getByText('The saved reference')).toBeVisible()
  expect(screen.getByRole('link', { name: 'Back to saved review' })).toHaveAttribute('href', reviewHref(target, scope.workspace))
  expect(submitted).toEqual([{ command_id: uuid, revision: 2, version: 5, action: 'check', answer: 'My independent explanation' }])
})

it.each([
  ['question', base],
  ['comparison', { ...base, phase: 'comparison', reference: 'A **saved reference** has $a = F/m$.' }],
  ['due', projectedCheck],
] as const)('renders the stored question as safe Markdown and math in %s (AC-81)', async (phase, projection) => {
  route({ get: () => Response.json({ ...projection, question: formattedQuestion }) })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)

  const heading = await screen.findByRole('heading', { name: /^Which idea connects force and acceleration to/, level: 2 })
  const prompt = within(heading)
  expect(prompt.getByText('force').tagName).toBe('STRONG')
  expect(prompt.getByText('acceleration').tagName).toBe('EM')
  expect(prompt.getAllByRole('listitem')).toHaveLength(2)
  expect(prompt.getByText('mass').tagName).toBe('CODE')
  await waitFor(() => expect(heading.querySelector('.katex')).toBeInTheDocument())
  expect(prompt.getByText('variable name')).toBeVisible()
  expect(prompt.getByText('Unneeded figure')).toBeVisible()
  expect(prompt.queryByRole('link')).not.toBeInTheDocument()
  expect(prompt.queryByRole('img')).not.toBeInTheDocument()
  expect(heading.querySelector('#raw-question-control')).not.toBeInTheDocument()

  if (phase === 'comparison') {
    expect(screen.getByRole('heading', { name: 'Compare with the reference', level: 1 })).toHaveFocus()
    expect(screen.getByText('saved reference').tagName).toBe('STRONG')
    await waitFor(() => expect(document.querySelectorAll('.katex')).toHaveLength(2))
  } else {
    expect(heading).toHaveFocus()
  }
  if (phase === 'due') {
    for (const cue of [base.title, base.source_title, base.source_label, projectedCheck.hint, projectedCheck.answer, projectedCheck.reference]) {
      expect(screen.queryByText(cue)).not.toBeInTheDocument()
    }
  }
})

it('keeps images and links inert in a prompt without rich Markdown (AC-81)', async () => {
  route({ get: () => Response.json({
    ...projectedCheck, question: 'Name the process. ![Unneeded figure](/fixture-image.svg) [Variable name](/fixture-material)',
  }) })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  const heading = await screen.findByRole('heading', { name: /^Name the process/, level: 2 })
  expect(within(heading).queryByRole('img')).not.toBeInTheDocument()
  expect(within(heading).queryByRole('link')).not.toBeInTheDocument()
  expect(within(heading).getByText('Variable name')).toBeVisible()
  expect(within(heading).getByText('Unneeded figure')).toBeVisible()
})

it('keeps a question written entirely as image alternative text readable (AC-81)', async () => {
  route({ get: () => Response.json({
    ...projectedCheck, question: '![What does the dotted line mean?](/fixture-image.svg)',
  }) })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  const heading = await screen.findByRole('heading', { name: 'What does the dotted line mean?', level: 2 })
  expect(heading).toHaveFocus()
  expect(within(heading).queryByRole('img')).not.toBeInTheDocument()
  expect(heading.querySelector('[src], [href]')).not.toBeInTheDocument()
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
  expect(recorded).toHaveBeenCalledExactlyOnceWith({ command_id: uuid, revision: 2, version: 1, action: 'reveal' })
})

/* ── The native (Practice-bound) check, its recovery and its truthful states (FIRST_SLICE.md 2.2-2.5, 6.1, 8.3) ── */

const nowSeconds = () => Math.floor(Date.now() / 1000)
const practiceDue = {
  ...base, version: 5, phase: 'due', binding: 'practice', source_kind: 'practice',
  question: 'Which gas do plants release?', due_at: 1795350000, title: null, source_title: null, source_label: null,
  source_href: null, hint: null, answer: null, reference: null,
  check: { kind: 'objective', options: { A: 'Carbon dioxide', B: 'Oxygen' }, multi: false },
}
const proseDue = { ...practiceDue, check: { kind: 'prose', options: null, multi: false } }

it('renders native guided choice labels as inert Markdown while keeping them selectable (AC-81)', async () => {
  route({ get: () => Response.json({
    ...practiceDue,
    check: {
      ...practiceDue.check,
      options: {
        A: '![Diagram label](/fixture-image.svg) [Study material](/fixture-material) and $O_2$',
        B: 'A second option',
      },
    },
  }) })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)

  const answers = within(await screen.findByRole('group', { name: 'Your answer' }))
  const choice = await answers.findByRole('radio', { name: /^A Diagram label Study material/ })
  expect(answers.getByText('Diagram label')).toBeVisible()
  expect(answers.getByText('Study material')).toBeVisible()
  expect(answers.queryByRole('img')).not.toBeInTheDocument()
  expect(answers.queryByRole('link')).not.toBeInTheDocument()
  await waitFor(() => expect(choice.closest('label')?.querySelector('.katex')).toBeInTheDocument())
  fireEvent.click(choice)
  expect(choice).toBeChecked()
  expect(screen.getByRole('button', { name: 'Submit check' })).toBeEnabled()
})

const recorded = (over: Record<string, unknown> = {}) => ({
  state: 'recorded', refusal: null, rating: 'good', correct: true, self_report: false,
  recorded_at: nowSeconds(), native_due_at: nowSeconds() + 3 * 86_400, preceded_by_native: false, ...over,
})
const checkedView = (outcome: Record<string, unknown> | null, over: Record<string, unknown> = {}) => ({
  ...practiceDue, phase: 'checked', version: 7, answer: 'B', reference: 'B. Oxygen', submitted_at: nowSeconds(),
  check: practiceDue.check, outcome, ...over,
})
const receipt = (commandId: string, over: Record<string, unknown> = {}) => ({
  command_id: commandId, action: 'guided:check', review_id: target.id, revision: 2, accepted_at: nowSeconds(), available: true, ...over,
})
const pendingKey = () => 'aven.check:' + encodeURIComponent(JSON.stringify(['user:pilot', scope.workspace, target.id, 2]))

type Handlers = {
  get: () => Response | Promise<Response>
  post?: (command: Record<string, unknown>) => Response | Promise<Response>
  command?: (id: string) => Response | Promise<Response>
  open?: () => Response
}
function route({ get, post, command, open }: Handlers) {
  const posts: Record<string, unknown>[] = []
  const lookups: string[] = []
  const opens: { url: URL; method: string | undefined; body: unknown }[] = []
  fetch.mockImplementation(async (input, options) => {
    const url = new URL(String(input), window.location.origin)
    if (url.pathname === openPath) {
      opens.push({ url, method: options?.method, body: JSON.parse(String(options?.body)) })
      return open?.() ?? Response.json({ counted: true })
    }
    const lookup = /^\/api\/study-reviews\/commands\/([0-9a-f-]+)$/.exec(url.pathname)
    if (lookup) {
      lookups.push(lookup[1])
      return command!(lookup[1])
    }
    assertRequest(input)
    if (options?.method !== 'POST') return get()
    const body = JSON.parse(String(options.body))
    posts.push(body)
    return post!(body)
  })
  return { posts, lookups, opens }
}
const problem = (status: number, code?: string) => Response.json(code ? { detail: { code, message: code } } : { detail: 'x' }, { status })
const visible = { selector: ':not([aria-live])' }

it.each([
  { marker: '', entry: 'direct', counted: true },
  { marker: '&entry=due_checks', entry: 'due_checks', counted: true },
  { marker: '&entry=continue', entry: 'continue', counted: false },
  { marker: '&entry=invalid', entry: 'direct', counted: true },
])('records the initial due navigation as $entry after resolving its scoped projection (AC-76)', async ({ marker, entry, counted }) => {
  const canonical = '/responsibilities?study_review=' + target.id + '&revision=2&dt_workspace=biology-lab&guided=1&section=practice'
  window.history.replaceState(null, '', canonical + marker + '#check')
  let release!: () => void
  const projection = new Promise<void>(resolve => { release = resolve })
  const { opens, posts } = route({
    get: async () => { await projection; return Response.json(practiceDue) },
    open: () => Response.json({ counted }),
  })

  render(<StrictMode><ResponsibilitiesPage /></StrictMode>)
  await waitFor(() => expect(fetch).toHaveBeenCalled())
  expect(opens).toEqual([])
  await act(async () => release())

  expect(await screen.findByRole('heading', { name: practiceDue.question })).toBeVisible()
  expect(opens).toEqual([{
    url: new URL(openPath + '?dt_workspace=biology-lab', window.location.origin),
    method: 'POST', body: { command_id: uuid, revision: 2, entry },
  }])
  expect(window.location.pathname + window.location.search + window.location.hash).toBe(canonical + '#check')
  expect(posts).toEqual([])
})

it('keeps one open per due navigation through polling and focus and gives a fresh visit a new command (AC-76)', async () => {
  vi.useFakeTimers()
  const { opens } = route({ get: () => Response.json(practiceDue), open: () => Response.json({ counted: false }) })
  const mount = () => render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  const first = mount()
  await act(async () => { await vi.advanceTimersByTimeAsync(0) })
  expect(screen.getByRole('heading', { name: practiceDue.question })).toBeVisible()
  expect(opens).toHaveLength(1)

  await act(async () => { await vi.advanceTimersByTimeAsync(5_000) })
  await act(async () => { fireEvent.focus(window); await vi.advanceTimersByTimeAsync(0) })
  expect(fetch.mock.calls.filter(([, options]) => !options?.method)).toHaveLength(3)
  expect(opens).toHaveLength(1)

  first.unmount()
  mount()
  await act(async () => { await vi.advanceTimersByTimeAsync(0) })
  expect(opens).toHaveLength(2)
  expect(opens[1].body).toEqual({ command_id: uuid, revision: 2, entry: 'direct' })
  expect(opens[1].body).not.toEqual(opens[0].body)
})

it('does not record a late projection once the learner navigates to another revision in the same workspace (AC-76)', async () => {
  let release!: () => void
  const projection = new Promise<void>(resolve => { release = resolve })
  const { opens } = route({ get: async () => { await projection; return Response.json(practiceDue) } })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  await waitFor(() => expect(fetch).toHaveBeenCalled())
  // The URL can change while the previous revision is still mounted and its read is in flight.
  window.history.pushState(null, '', guidedReviewHref({ ...target, revision: 3 }, scope.workspace))
  await act(async () => release())
  expect(opens).toEqual([])
})

it('records one open when focus replaces the initial read before any projection (AC-76)', async () => {
  window.history.replaceState(null, '', guidedReviewHref(target, scope.workspace, 'continue'))
  let reads = 0
  let release!: () => void
  const projection = new Promise<void>(resolve => { release = resolve })
  const { opens } = route({ get: async () => {
    if (++reads === 1) await projection
    return Response.json(practiceDue)
  } })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  await waitFor(() => expect(reads).toBe(1))
  expect(opens).toEqual([])
  await act(async () => { fireEvent.focus(window) })
  expect(await screen.findByRole('heading', { name: practiceDue.question })).toBeVisible()
  expect(opens).toEqual([{
    url: new URL(openPath + '?dt_workspace=biology-lab', window.location.origin),
    method: 'POST', body: { command_id: uuid, revision: 2, entry: 'continue' },
  }])
  await act(async () => release())
  expect(reads).toBe(2)
  expect(opens).toHaveLength(1)
})

it('records the first due view after a transient arrival error (AC-76)', async () => {
  let reads = 0
  const { opens } = route({ get: () => ++reads === 1
    ? Response.json({}, { status: 503 })
    : Response.json(practiceDue) })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  fireEvent.click(await screen.findByRole('button', { name: 'Check status' }))
  expect(await screen.findByRole('heading', { name: practiceDue.question })).toBeVisible()
  await waitFor(() => expect(opens).toHaveLength(1))
  expect(opens[0].body).toMatchObject({ revision: 2, entry: 'direct' })
})

it('does not count a scheduled view becoming due in the background or a submission from that view (AC-76)', async () => {
  vi.useFakeTimers()
  let current: Record<string, unknown> = { ...practiceDue, phase: 'scheduled', question: null }
  const { opens, posts } = route({
    get: () => Response.json(current),
    post: () => Response.json(checkedView(recorded())),
  })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  await act(async () => { await vi.advanceTimersByTimeAsync(0) })
  expect(screen.getByRole('heading', { name: 'Later check scheduled' })).toBeVisible()

  current = practiceDue
  await act(async () => { await vi.advanceTimersByTimeAsync(5_000) })
  expect(screen.getByRole('heading', { name: practiceDue.question })).toBeVisible()
  await act(async () => { fireEvent.focus(window); await vi.advanceTimersByTimeAsync(0) })
  expect(opens).toEqual([])

  fireEvent.click(screen.getByRole('radio', { name: /Oxygen/ }))
  fireEvent.click(screen.getByRole('button', { name: 'Submit check' }))
  await act(async () => { await vi.advanceTimersByTimeAsync(0) })
  expect(posts).toEqual([{ command_id: uuid, revision: 2, version: 5, action: 'check', answer: 'B' }])
  expect(opens).toEqual([])
})
const livePolite = () => document.querySelector('[aria-live="polite"]') as HTMLElement

it('a Practice objective check shows only the question and options, with verbal confidence anchors and Skip selected', async () => {
  let state: Record<string, unknown> = practiceDue
  const { posts } = route({
    get: () => Response.json(state),
    post: command => {
      state = checkedView(recorded())
      return Response.json(state)
    },
  })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  expect(await screen.findByRole('heading', { name: 'Check after guided review' })).toBeVisible()
  expect(screen.getByRole('heading', { name: 'Which gas do plants release?' })).toHaveFocus()
  for (const cue of ['Reference answer', 'Show worked example', 'Open learning source']) expect(screen.queryByText(cue)).not.toBeInTheDocument()
  expect(screen.getByRole('group', { name: 'Your answer' })).toContainElement(screen.getByRole('radio', { name: /Oxygen/ }))
  expect(screen.queryByRole('textbox')).not.toBeInTheDocument()
  const chips = screen.getByRole('group', { name: 'How sure are you? (optional)' })
  expect([...chips.querySelectorAll('label')].map(label => label.textContent)).toEqual(['Skip', 'Guessing', 'Unsure', 'Fairly sure', 'Certain'])
  expect(screen.getByRole('radio', { name: 'Skip' })).toBeChecked()
  expect(screen.getByRole('button', { name: 'Submit check' })).toBeDisabled()
  fireEvent.click(screen.getByRole('radio', { name: /Oxygen/ }))
  fireEvent.click(screen.getByRole('radio', { name: 'Fairly sure' }))
  fireEvent.click(screen.getByRole('button', { name: 'Submit check' }))
  expect(await screen.findByText(/^Recorded in Practice: Good\. Next due \S+/, visible)).toBeVisible()
  expect(posts).toEqual([{ command_id: uuid, revision: 2, version: 5, action: 'check', answer: 'B', confidence: 3 }])
  expect(screen.getByRole('heading', { name: 'Check complete' })).toHaveFocus()
  expect(screen.queryByRole('button', { name: 'Submit check' })).not.toBeInTheDocument()
  await waitFor(() => expect(livePolite()).toHaveTextContent(/^Recorded in Practice: Good, next due /))
  expect(window.sessionStorage.getItem(pendingKey())).toBeNull()
})

it('a Practice prose check is rated by the learner, with no confidence scale, and is labelled as self-rated', async () => {
  let state: Record<string, unknown> = proseDue
  const { posts } = route({
    get: () => Response.json(state),
    post: command => {
      if (command.action === 'check') state = { ...proseDue, phase: 'submitted', version: 6, answer: 'It releases oxygen',
        reference: 'Oxygen', needs_rating: true, submitted_at: nowSeconds() }
      else state = checkedView(recorded({ rating: 'hard', correct: null, self_report: true, native_due_at: nowSeconds() + 600 }),
        { check: proseDue.check, answer: 'It releases oxygen', reference: 'Oxygen' })
      return Response.json(state)
    },
  })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  const box = await screen.findByRole('textbox', { name: 'Your response' })
  expect(screen.queryByRole('group', { name: 'How sure are you? (optional)' })).not.toBeInTheDocument()
  fireEvent.change(box, { target: { value: 'It releases oxygen' } })
  fireEvent.keyDown(box, { key: 'Enter', ctrlKey: true })
  const rating = await screen.findByRole('heading', { name: 'How did you do?' })
  await waitFor(() => expect(rating).toHaveFocus())
  expect(screen.getByText('Oxygen')).toBeVisible()
  expect(screen.queryByRole('textbox')).not.toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: /^Hard / }))
  const line = await screen.findByText('Recorded in Practice as your own rating: Hard. Next due in 10 minutes.')
  await waitFor(() => expect(line).toHaveFocus())
  expect(screen.getByText('Self-rated')).toBeVisible()
  expect(posts).toEqual([
    { command_id: uuid, revision: 2, version: 5, action: 'check', answer: 'It releases oxygen' },
    { command_id: uuid, revision: 2, version: 6, action: 'rate', rating: 'hard' },
  ])
})

it('never says recorded for a pending link and never offers a resubmit for a saved check', async () => {
  route({ get: () => Response.json(checkedView({ ...recorded(), state: 'pending', recorded_at: null, native_due_at: null, correct: null }, { phase: 'submitted' })) })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  expect(await screen.findByText('Saving to Practice…')).toBeVisible()
  expect(screen.queryByText(/Recorded in Practice/)).not.toBeInTheDocument()
  expect(screen.queryByText(/Next due/)).not.toBeInTheDocument()
  for (const name of ['Submit check', 'Submit again', /^Again /]) expect(screen.queryByRole('button', { name })).not.toBeInTheDocument()
  expect(screen.queryByRole('textbox')).not.toBeInTheDocument()
})

it('refetches a pending outcome on its own and shows the recorded one without a reload (FINAL F6)', async () => {
  vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] })
  try {
    let state: Record<string, unknown> = checkedView(
      { ...recorded(), state: 'pending', recorded_at: null, native_due_at: null, correct: null }, { phase: 'submitted' })
    route({ get: () => Response.json(state) })
    render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
    await act(async () => { await vi.advanceTimersByTimeAsync(0) })
    expect(screen.getByText('Saving to Practice…')).toBeVisible()
    state = checkedView(recorded())
    await act(async () => { await vi.advanceTimersByTimeAsync(5_000) })
    expect(screen.queryByText('Saving to Practice…')).not.toBeInTheDocument()
    expect(screen.getByText(/^Recorded in Practice/)).toBeVisible()
  } finally {
    vi.useRealTimers()
  }
})

it('shows a refused link as not recorded, with its reason and no way to send it again', async () => {
  route({ get: () => Response.json(checkedView({ ...recorded(), state: 'refused', refusal: 'native_conflict', recorded_at: null, native_due_at: null, correct: null })) })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  expect(await screen.findByText('Not recorded in Practice.')).toBeVisible()
  expect(screen.getByText('The Practice question changed before your check could be saved.')).toBeVisible()
  expect(screen.queryByText(/^Recorded in Practice/)).not.toBeInTheDocument()
  expect(screen.queryByRole('button', { name: /Submit/ })).not.toBeInTheDocument()
})

it('looks up the receipt after the network drops, shows Check saved, and never posts a second time (AC-38)', async () => {
  let committed = false
  const { posts, lookups } = route({
    get: () => Response.json(committed ? checkedView(recorded()) : practiceDue),
    post: () => {
      committed = true
      throw new TypeError('Network dropped after the server committed')
    },
    command: id => Response.json(receipt(id)),
  })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  fireEvent.click(await screen.findByRole('radio', { name: /Oxygen/ }))
  fireEvent.click(screen.getByRole('button', { name: 'Submit check' }))
  expect(await screen.findByText('Check saved', visible)).toBeVisible()
  await waitFor(() => expect(livePolite()).toHaveTextContent(/Check saved|Recorded in Practice/))
  expect(await screen.findByText(/^Recorded in Practice: Good/, visible)).toBeVisible()
  expect(posts).toHaveLength(1)
  expect(lookups).toEqual([posts[0].command_id])
  expect(screen.queryByRole('button', { name: /Submit/ })).not.toBeInTheDocument()
  expect(window.sessionStorage.getItem(pendingKey())).toBeNull()
})

it.each([
  ['a receipt for a check that is no longer available', (id: string) => Response.json(receipt(id, { available: false }))],
  ['a retired review', () => problem(404, 'review_unavailable')],
])('says this check is no longer available for %s and offers no resubmit (AC-63)', async (_, answer) => {
  const { posts } = route({
    get: () => Response.json(practiceDue),
    post: () => { throw new TypeError('Network dropped') },
    command: id => answer(id),
  })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  fireEvent.click(await screen.findByRole('radio', { name: /Oxygen/ }))
  fireEvent.click(screen.getByRole('button', { name: 'Submit check' }))
  expect(await screen.findByText('This check is no longer available.')).toBeVisible()
  expect(screen.queryByRole('button', { name: /Submit|Again/ })).not.toBeInTheDocument()
  expect(screen.queryByRole('radio')).not.toBeInTheDocument()
  expect(posts).toHaveLength(1)
  expect(window.sessionStorage.getItem(pendingKey())).toBeNull()
})

it('offers Submit again, with the same command id and payload, only when the receipt never committed', async () => {
  let committed = false
  const { posts, lookups } = route({
    get: () => Response.json(committed ? checkedView(recorded()) : practiceDue),
    post: () => {
      if (posts.length === 1) throw new TypeError('Never reached the server')
      committed = true
      return Response.json(checkedView(recorded()))
    },
    command: () => problem(404, 'receipt_missing'),
  })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  fireEvent.click(await screen.findByRole('radio', { name: /Oxygen/ }))
  fireEvent.click(screen.getByRole('radio', { name: 'Certain' }))
  fireEvent.click(screen.getByRole('button', { name: 'Submit check' }))
  expect(await screen.findByText('Not saved yet. Submit again?')).toBeVisible()
  expect(window.sessionStorage.getItem(pendingKey())).not.toBeNull()
  fireEvent.click(screen.getByRole('button', { name: 'Submit again' }))
  expect(await screen.findByText(/^Recorded in Practice: Good/, visible)).toBeVisible()
  expect(posts).toHaveLength(2)
  expect(posts[1]).toEqual(posts[0])
  expect(lookups).toEqual([posts[0].command_id])
})

it('says it could not confirm when the lookup itself fails, and offers only another lookup', async () => {
  const { posts, lookups } = route({
    get: () => Response.json(practiceDue),
    post: () => problem(503),
    command: () => problem(503),
  })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  fireEvent.click(await screen.findByRole('radio', { name: /Oxygen/ }))
  fireEvent.click(screen.getByRole('button', { name: 'Submit check' }))
  expect(await screen.findByText(/couldn’t confirm whether your check was saved/)).toBeVisible()
  expect(screen.queryByRole('button', { name: /Submit/ })).not.toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Check again' }))
  await waitFor(() => expect(lookups).toHaveLength(2))
  expect(posts).toHaveLength(1)
})

it('recovers a check sent before the page loaded by asking for its receipt, without posting (V8)', async () => {
  const commandId = '4b0d3a9e-5d9c-4d3e-8d5f-3f6f7a1b2c3d'
  window.sessionStorage.setItem(pendingKey(), JSON.stringify({ command_id: commandId, action: 'check', version: 5, answer: 'B' }))
  const { posts, lookups } = route({
    get: () => Response.json(checkedView(recorded())),
    command: id => Response.json(receipt(id)),
  })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  expect(await screen.findByText('Check saved', visible)).toBeVisible()
  expect(lookups).toEqual([commandId])
  expect(posts).toEqual([])
  await waitFor(() => expect(window.sessionStorage.getItem(pendingKey())).toBeNull())
})

it('keeps the answer and says Practice is unavailable when nothing was written (V7)', async () => {
  const { lookups } = route({
    get: () => Response.json(practiceDue),
    post: () => problem(503, 'native_source_unavailable'),
  })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  fireEvent.click(await screen.findByRole('radio', { name: /Oxygen/ }))
  fireEvent.click(screen.getByRole('button', { name: 'Submit check' }))
  expect(await screen.findByText('Practice is temporarily unavailable. Your check is still due.')).toBeVisible()
  expect(screen.getByRole('radio', { name: /Oxygen/ })).toBeChecked()
  expect(screen.getByRole('button', { name: 'Submit check' })).toBeEnabled()
  expect(lookups).toEqual([])
  expect(window.sessionStorage.getItem(pendingKey())).toBeNull()
})

it('replaces a stale check control with the other device\'s result, focuses it and announces it once (AC-14, AC-62)', async () => {
  let committed = false
  route({
    get: () => Response.json(committed ? checkedView(recorded(), { submitted_at: 1795353600 }) : practiceDue),
    post: () => {
      committed = true
      return problem(409)
    },
  })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  fireEvent.click(await screen.findByRole('radio', { name: /Oxygen/ }))
  fireEvent.click(screen.getByRole('button', { name: 'Submit check' }))
  const message = await screen.findByRole('heading', { name: /^This check was submitted on another device at / })
  await waitFor(() => expect(message).toHaveFocus())
  expect(screen.getByText(/^Recorded in Practice: Good/, visible)).toBeVisible()
  expect(screen.queryByRole('button', { name: 'Submit check' })).not.toBeInTheDocument()
  expect(screen.queryByText('This review changed. Check the current question before submitting.')).not.toBeInTheDocument()
  expect(livePolite().textContent).toBe(message.textContent)
  expect(window.sessionStorage.getItem(pendingKey())).toBeNull()
})

it('schedules with a reminder, the hours disclosure closes on Escape, and the scheduled view tells the truth about it', async () => {
  const lastComparison = { ...base, version: 3, phase: 'comparison', position: 2, total: 2, answer: 'Mine', reference: 'The saved reference', answered: 1 }
  let state: Record<string, unknown> = lastComparison
  const { posts } = route({
    get: () => Response.json(state),
    post: command => {
      if (command.action === 'advance') state = { ...base, version: 4, phase: 'scheduled', question: null, due_at: 1795350000,
        remind: true, window: command.window, notice: { state: 'deferred', reason: 'quiet', available_at: null } }
      else state = { ...(state as object), version: 5, remind: false, notice: { state: 'suppressed', reason: 'opt_in_off', available_at: null } }
      return Response.json(state)
    },
  })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  expect(await screen.findByText('One question from this review is held back for your later check, about 12 hours from now.')).toBeVisible()
  fireEvent.click(screen.getByRole('checkbox', { name: /^Remind me in AVEN \(08:00–21:00, \S+\)$/ }))
  const toggle = screen.getByRole('button', { name: 'Change hours' })
  fireEvent.click(toggle)
  fireEvent.change(screen.getByRole('combobox', { name: 'From' }), { target: { value: '540' } })
  fireEvent.change(screen.getByRole('combobox', { name: 'Until' }), { target: { value: '540' } })
  expect(screen.getByText('Choose hours that are at least one hour apart.')).toBeVisible()
  expect(screen.getByRole('button', { name: 'Schedule check' })).toBeDisabled()
  fireEvent.keyDown(screen.getByRole('combobox', { name: 'From' }), { key: 'Escape' })
  expect(screen.queryByRole('combobox', { name: 'From' })).not.toBeInTheDocument()
  expect(toggle).toHaveFocus()
  fireEvent.click(toggle)
  fireEvent.change(screen.getByRole('combobox', { name: 'Until' }), { target: { value: '1200' } })
  fireEvent.click(screen.getByRole('button', { name: 'Schedule check' }))
  expect(await screen.findByRole('heading', { name: 'Later check scheduled' })).toHaveFocus()
  expect(posts[0]).toEqual({ command_id: uuid, revision: 2, version: 3, action: 'advance', remind: true,
    window: { tz: expect.any(String), start: 540, end: 1200 } })
  expect(await screen.findByText(/^Reminder on \(09:00–20:00, /)).toBeVisible()
  await waitFor(() => expect(livePolite()).toHaveTextContent(/^Check scheduled for .*Reminder on\.$/))
  expect(screen.queryByRole('button', { name: 'Remind me in AVEN' })).not.toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Stop reminders for this check' }))
  expect(await screen.findByText('No reminder for this check.')).toBeVisible()
  expect(posts[1]).toEqual({ command_id: uuid, revision: 2, version: 4, action: 'remind', remind: false })
  expect(livePolite()).toHaveTextContent('Reminders stopped.')
  expect(screen.getByRole('button', { name: 'Remind me in AVEN' })).toBeVisible()
})

it('does not offer to turn a reminder back on once its notice was released, and says so when the server refuses', async () => {
  const released = { ...base, version: 4, phase: 'scheduled', question: null, due_at: 1795350000, remind: false,
    notice: { state: 'suppressed', reason: 'opt_in_off', available_at: 1795353600 } }
  route({ get: () => Response.json(released) })
  const { unmount } = render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  expect(await screen.findByText('No reminder for this check.')).toBeVisible()
  expect(screen.queryByRole('button', { name: 'Remind me in AVEN' })).not.toBeInTheDocument()
  unmount()
  const open = { ...released, notice: null }
  route({ get: () => Response.json(open), post: () => problem(409) })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  fireEvent.click(await screen.findByRole('button', { name: 'Remind me in AVEN' }))
  expect(await screen.findByText('Reminders are not available for this check.')).toBeVisible()
})

it('saves a private check\'s self-assessment once and records nothing as Practice', async () => {
  let state: Record<string, unknown> = { ...base, version: 6, phase: 'checked', question: 'How does the proton gradient do work?',
    answer: 'Mine', reference: 'The saved reference', self_assessment: null }
  const { posts } = route({
    get: () => Response.json(state),
    post: command => {
      state = { ...state, version: 7, self_assessment: command.self_assessment }
      return Response.json(state)
    },
  })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  expect(await screen.findByRole('heading', { name: 'How did it go?' })).toBeVisible()
  expect(screen.queryByText(/Practice:/)).not.toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Partly' }))
  expect(await screen.findByText('You marked this: Partly.')).toBeVisible()
  expect(screen.queryByRole('button', { name: 'Got it' })).not.toBeInTheDocument()
  expect(posts).toEqual([{ command_id: uuid, revision: 2, version: 6, action: 'self_assess', self_assessment: 'partly' }])
})

it('keeps the delayed check cue-free for a Practice binding even when a response carries cues', async () => {
  route({ get: () => Response.json({ ...practiceDue, hint: 'A hint', answer: 'Earlier', reference: 'B. Oxygen',
    outcome: recorded(), practised_at: 1795000000, title: 'Leaky title', needs_rating: true }) })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  expect(await screen.findByRole('heading', { name: 'Which gas do plants release?' })).toBeVisible()
  for (const cue of ['A hint', 'Earlier', 'B. Oxygen', 'Leaky title']) expect(screen.queryByText(cue)).not.toBeInTheDocument()
  expect(screen.queryByText(/Recorded in Practice/)).not.toBeInTheDocument()
  expect(screen.queryByRole('heading', { name: 'How did you do?' })).not.toBeInTheDocument()
})

it('looks a stored command up once, however often the parent rebuilds the target', async () => {
  const commandId = '4b0d3a9e-5d9c-4d3e-8d5f-3f6f7a1b2c3d'
  window.sessionStorage.setItem(pendingKey(), JSON.stringify({ command_id: commandId, action: 'check', version: 5, answer: 'B' }))
  const { posts, lookups } = route({
    get: () => Response.json(practiceDue),
    command: () => problem(404, 'receipt_missing'),
  })
  const { rerender } = render(<GuidedReviewPage scope={scope} target={{ ...target }} workspace={scope.workspace} />)
  expect(await screen.findByText('Not saved yet. Submit again?')).toBeVisible()
  rerender(<GuidedReviewPage scope={scope} target={{ ...target }} workspace={scope.workspace} />)
  rerender(<GuidedReviewPage scope={scope} target={{ ...target }} workspace={scope.workspace} />)
  expect(screen.getByText('Not saved yet. Submit again?')).toBeVisible()
  expect(lookups).toEqual([commandId])
  expect(posts).toEqual([])
})

/* ── Review round 1: recovery, the schedule request and truthful copy ── */

const lastComparison = { ...base, version: 3, phase: 'comparison', answer: 'Mine', reference: 'The saved reference', answered: 1 }

it('rates a prose check after its lost reply is recovered, without a reload (F1)', async () => {
  let committed = false
  let rated = false
  const { posts, lookups } = route({
    get: () => Response.json(rated ? checkedView(recorded({ rating: 'good', correct: null, self_report: true }),
      { check: proseDue.check, answer: 'It releases oxygen' })
      : committed ? { ...proseDue, phase: 'submitted', version: 6, answer: 'It releases oxygen',
        reference: 'Oxygen', needs_rating: true, submitted_at: nowSeconds() } : proseDue),
    post: command => {
      if (command.action === 'check') {
        committed = true
        throw new TypeError('Network dropped after the server committed')
      }
      rated = true
      return Response.json(checkedView(recorded({ rating: 'good', correct: null, self_report: true }), { check: proseDue.check, answer: 'It releases oxygen' }))
    },
    command: id => Response.json(receipt(id)),
  })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  fireEvent.change(await screen.findByRole('textbox', { name: 'Your response' }), { target: { value: 'It releases oxygen' } })
  fireEvent.click(screen.getByRole('button', { name: 'Submit check' }))
  expect(await screen.findByRole('heading', { name: 'How did you do?' })).toBeVisible()
  expect(screen.getByText('Check saved', visible)).toBeVisible()
  fireEvent.click(screen.getByRole('button', { name: /^Good|^Mastered/ }))
  expect(await screen.findByText(/^Recorded in Practice as your own rating/)).toBeVisible()
  expect(posts.map(post => post.action)).toEqual(['check', 'rate'])
  expect(posts[1]).toMatchObject({ version: 6, rating: 'good' })
  expect(lookups).toEqual([posts[0].command_id])
})

it('sends the reminder hours with a schedule that has no reminder, and says nothing about a time it cannot know (F2, F9)', async () => {
  let state: Record<string, unknown> = lastComparison
  const { posts } = route({
    get: () => Response.json(state),
    post: command => {
      state = { ...base, version: 4, phase: 'scheduled', question: null, due_at: 1795350000, remind: false, window: command.window }
      return Response.json(state)
    },
  })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  expect(await screen.findByText('Your later check repeats this question, about 12 hours from now.')).toBeVisible()
  expect(screen.getByRole('checkbox', { name: /^Remind me in AVEN/ })).not.toBeChecked()
  fireEvent.click(screen.getByRole('button', { name: 'Schedule check' }))
  expect(await screen.findByRole('heading', { name: 'Later check scheduled' })).toBeVisible()
  expect(posts).toEqual([{ command_id: uuid, revision: 2, version: 3, action: 'advance',
    window: { tz: expect.any(String), start: 480, end: 1260 } }])
  expect(posts[0]).not.toHaveProperty('remind')
})

it('shows no remind control while reminders are in shadow, and offers none after scheduling (V6)', async () => {
  let state: Record<string, unknown> = { ...lastComparison, can_remind: false }
  const { posts } = route({
    get: () => Response.json(state),
    post: command => {
      state = { ...base, can_remind: false, version: 4, phase: 'scheduled', question: null, due_at: 1795350000,
        remind: false, window: command.window,
        notice: { state: 'suppressed', reason: 'opt_in_off', available_at: null } }
      return Response.json(state)
    },
  })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  expect(await screen.findByRole('button', { name: 'Schedule check' })).toBeVisible()
  expect(screen.queryByRole('checkbox', { name: /^Remind me in AVEN/ })).not.toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Schedule check' }))
  expect(await screen.findByText('No reminder for this check.')).toBeVisible()
  expect(posts[0]).not.toHaveProperty('remind')
  expect(screen.queryByRole('button', { name: 'Remind me in AVEN' })).not.toBeInTheDocument()
})

it('unticks a refused reminder, says nothing was scheduled, and then schedules without it (F3)', async () => {
  let state: Record<string, unknown> = lastComparison
  const { posts } = route({
    get: () => Response.json(state),
    post: command => {
      if (command.remind) return problem(409)
      state = { ...base, version: 4, phase: 'scheduled', question: null, due_at: 1795350000, remind: false, window: command.window }
      return Response.json(state)
    },
  })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  fireEvent.click(await screen.findByRole('checkbox', { name: /^Remind me in AVEN/ }))
  fireEvent.click(screen.getByRole('button', { name: 'Schedule check' }))
  expect(await screen.findByText(/^Nothing was scheduled\. Reminders may not be available/)).toBeVisible()
  expect(screen.queryByText('This review changed. Check the current question before submitting.')).not.toBeInTheDocument()
  expect(screen.getByRole('checkbox', { name: /^Remind me in AVEN/ })).not.toBeChecked()
  fireEvent.click(screen.getByRole('button', { name: 'Schedule check' }))
  expect(await screen.findByRole('heading', { name: 'Later check scheduled' })).toBeVisible()
  expect(posts[0]).toMatchObject({ action: 'advance', remind: true })
  expect(posts[1]).toMatchObject({ action: 'advance', window: { start: 480, end: 1260 } })
  expect(posts[1]).not.toHaveProperty('remind')
})

it('uses non-claiming copy for the private check and never says unaided (F4)', async () => {
  const locale = (await import('@/locales/en/app.json')).default as Record<string, string>
  route({ get: () => Response.json(projectedCheck) })
  const { container } = render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  expect(await screen.findByRole('heading', { name: 'Later check' })).toBeVisible()
  expect(screen.getByRole('button', { name: 'Submit check' })).toBeVisible()
  expect(container.textContent).not.toMatch(/unaided/i)
  for (const [key, value] of Object.entries(locale)) {
    if (key.startsWith('studyReview.guided.') || key.startsWith('continue.guided.')) expect(value, key).not.toMatch(/unaided|without help/i)
  }
})

it('holds a question back only when the review has more than one (F5)', async () => {
  route({ get: () => Response.json({ ...lastComparison, position: 3, total: 3 }) })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  expect(await screen.findByText(/^One question from this review is held back for your later check/)).toBeVisible()
})

it('keeps the stored command and says it could not confirm when the receipt lookup is not authorised (F6)', async () => {
  const commandId = '4b0d3a9e-5d9c-4d3e-8d5f-3f6f7a1b2c3d'
  window.sessionStorage.setItem(pendingKey(), JSON.stringify({ command_id: commandId, action: 'check', version: 5, answer: 'B' }))
  const { posts, lookups } = route({ get: () => Response.json(practiceDue), command: () => problem(401) })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  expect(await screen.findByText(/couldn’t confirm whether your check was saved/)).toBeVisible()
  expect(screen.queryByText('This check is no longer available.')).not.toBeInTheDocument()
  expect(window.sessionStorage.getItem(pendingKey())).not.toBeNull()
  expect(lookups).toEqual([commandId])
  expect(posts).toEqual([])
})

it('forgets a stored command that never committed when another command already settled the check (F7)', async () => {
  const commandId = '4b0d3a9e-5d9c-4d3e-8d5f-3f6f7a1b2c3d'
  window.sessionStorage.setItem(pendingKey(), JSON.stringify({ command_id: commandId, action: 'check', version: 5, answer: 'B' }))
  const { posts, lookups } = route({
    get: () => Response.json(checkedView(recorded())),
    command: () => problem(404, 'receipt_missing'),
  })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  expect(await screen.findByText(/^Recorded in Practice: Good/, visible)).toBeVisible()
  await waitFor(() => expect(lookups).toEqual([commandId]))
  await waitFor(() => expect(window.sessionStorage.getItem(pendingKey())).toBeNull())
  expect(screen.queryByText('Not saved yet. Submit again?')).not.toBeInTheDocument()
  expect(screen.queryByRole('button', { name: 'Submit again' })).not.toBeInTheDocument()
  expect(posts).toEqual([])
})

it('says the plain review changed, not that this device submitted, when a rating meets a 409 (F8)', async () => {
  let rated = false
  route({
    get: () => Response.json(rated ? checkedView(recorded({ rating: 'easy', correct: null, self_report: true }), { check: proseDue.check })
      : { ...proseDue, phase: 'submitted', version: 6, answer: 'Mine', reference: 'Oxygen', needs_rating: true, submitted_at: nowSeconds() }),
    post: () => {
      rated = true
      return problem(409)
    },
  })
  render(<GuidedReviewPage scope={scope} target={target} workspace={scope.workspace} />)
  fireEvent.click(await screen.findByRole('button', { name: /^Easy / }))
  await waitFor(() => expect(screen.queryByRole('heading', { name: 'How did you do?' })).not.toBeInTheDocument())
  expect(screen.queryByText(/submitted on another device/)).not.toBeInTheDocument()
})
