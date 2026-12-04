import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useState } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ChatMessageList } from '@/features/chat/messages'
import { branchAtMessage } from '@/features/continue/model'
import ChatResearchConnection, { type ResearchLaunch } from '@/features/study-review/ChatResearchConnection'
import { ResearchConnectionCards } from '@/features/study-review/ResearchConnectionCards'
import ResearchConnectionResult from '@/features/study-review/ResearchConnectionResult'
import StudyReviewInbox from '@/features/study-review/StudyReviewInbox'
import { reviewEnabled } from '@/features/study-review/api'
import { forgetPendingResearch, readPendingResearch, rememberPendingResearch } from '@/features/study-review/pending'
import {
  arxivLink, focusResearchQuestion, lastResearchReply, normalizeDraft, parseResearchDetail, parseResearchItem,
  planResearchReturn, researchConnectionHref, researchConnectionTarget, researchPair, researchReturnAnchor,
  researchReturnHref, type ResearchOrigin,
} from '@/features/study-review/research'
import { initI18n } from '@/i18n/init'
import { updateRecoveryPrincipal } from '@/lib/recovery-principal'

initI18n('en')

const { fetch } = vi.hoisted(() => ({ fetch: vi.fn<typeof globalThis.fetch>() }))
vi.mock('next/navigation', () => ({ useRouter: () => ({ replace: vi.fn() }) }))

const ws = 'biology_lab'
const session = 'road-chat'
const RESEARCH = '/api/study-reviews/research-connections'
const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/
const workId = '0fd57293-1f5e-478d-ad6c-d217a9315fe4'
const target = { id: workId, revision: 1 }
const scope = { principal: 'user:pilot', workspace: ws, canPrepare: true, researchEnabled: true }
const question = 'Why does a road network with changing travel times behave differently from a textbook graph?'
const launch: ResearchLaunch = { answerMessageId: 12, question: { id: 11, text: question } }
const query = 'time dependent A* potentials road routing'
const digest = 'b'.repeat(64)

const origin: ResearchOrigin = {
  workspace_id: ws, session_id: session, question_message_id: 11, answer_message_id: 12, branch_id: 12,
  mode: 'chat', source_digest: 'a'.repeat(64), older_source: false,
}
const settings = { public_query: query, goal: 'Explain how arrival time changes the estimate', depth: 'overview' as const }
const item = (over: Record<string, unknown> = {}) => ({
  id: workId, revision: 1, status: 'working', phase: 'reading', reason: '',
  created_at: 1700000000, updated_at: 1700000100, expires_at: 1700604800, deadline_at: 1700000300,
  source_withdrawn: false, origin, request: settings, source_title: 'Road networks', ...over,
})
const withdrawn = (over: Record<string, unknown> = {}) => item({
  source_withdrawn: true, origin: null, request: null, source_title: null, result: null, ...over,
})

// The real arXiv record (metadata is CC0): https://export.arxiv.org/api/query?id_list=2207.00381v2
const abstract = 'By generalizing A* potentials to time dependency, i.e. the estimate of the distance from a vertex to the target ' +
  'also depends on the time of day when the vertex is visited, we achieve significantly faster query times than previously possible.'
const quote = 'By generalizing A* potentials to time dependency, i.e. the estimate of the distance from a vertex to the target also depends on the time of day when the vertex is visited'
const source = {
  source_id: 'S1', versioned_arxiv_id: '2207.00381v2', canonical_url: 'https://arxiv.org/abs/2207.00381v2',
  title: 'Combining Predicted and Live Traffic with Time-Dependent A* Potentials',
  published_at: '2022-07-01T12:40:14Z', fetched_at: '2026-12-03T15:32:52Z', abstract_digest: 'c'.repeat(64),
}
const claim = (over: Record<string, unknown> = {}) => ({
  claim_id: 'C1', text: 'The authors make the A* distance estimate depend on the time of day a vertex is reached.',
  source_id: 'S1', locator: { start: abstract.indexOf(quote), end: abstract.indexOf(quote) + [...quote].length, unit: 'unicode_code_point' },
  quote, evidence_scope: 'abstract', limitation: 'Abstract-level evidence; it does not establish current industry use.', ...over,
})
const result = (over: Record<string, unknown> = {}) => ({
  version: 1, work_id: workId, revision: 1, status: 'ready',
  origin: { workspace_id: ws, session_id: session, question_message_id: 11, answer_message_id: 12, branch_id: 12, mode: 'chat', source_digest: 'a'.repeat(64) },
  claims: [claim()], sources: [source], reason: '', ...over,
})
const ready = (over: Record<string, unknown> = {}, res: Record<string, unknown> = {}) =>
  item({ status: 'ready', phase: 'verified', result: result(res), ...over })
const preview = (body: Record<string, unknown>) => ({
  origin, source_title: 'Road networks',
  request: { public_query: body.public_query, goal: body.goal, depth: body.depth },
  destinations: [
    { kind: 'arxiv', host: 'export.arxiv.org', provider: '', model: '', sends: ['public_query'] },
    { kind: 'model', host: 'models.example.test', provider: 'fixture', model: 'fixture-model', sends: ['public_query', 'goal', 'depth', 'public_evidence'] },
  ],
  limits: {
    deadline_seconds: 300, retention_days: 7, max_attempts: 3, arxiv_queries_per_attempt: 1, max_papers: 3, model_dispatches: 2,
    max_output_tokens_per_dispatch: 3072, max_evidence_bytes: 24576, max_abstract_chars: 6000,
  },
  proposal_digest: digest,
})

type Call = { method: string; path: string; params: URLSearchParams; body: Record<string, unknown> | undefined }
let calls: Call[] = []
let server: (call: Call) => Response | Promise<Response> = () => Response.json({ detail: 'Not found' }, { status: 404 })
const where = (method: string, path: string) => calls.filter(call => call.method === method && call.path === path)
const previews = () => where('POST', RESEARCH + '/preview')
const admissions = () => where('POST', RESEARCH)

beforeEach(() => {
  window.history.replaceState(null, '', '/chat/' + session + '?dt_workspace=' + ws)
  updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: 'pilot' })
  sessionStorage.clear()
  calls = []
  server = () => Response.json({ detail: 'Not found' }, { status: 404 })
  fetch.mockReset()
  fetch.mockImplementation(async (input, init) => {
    const url = new URL(String(input), window.location.origin)
    const call = { method: init?.method ?? 'GET', path: url.pathname, params: url.searchParams, body: init?.body ? JSON.parse(String(init.body)) : undefined }
    calls.push(call)
    if (url.pathname === '/api/workspaces') return Response.json([])
    return server(call)
  })
  vi.stubGlobal('fetch', fetch)
})

afterEach(() => {
  cleanup()
  updateRecoveryPrincipal(null)
  vi.unstubAllGlobals()
  Reflect.deleteProperty(navigator, 'mediaDevices')
  Reflect.deleteProperty(window, 'speechSynthesis')
})

/** A server for the research routes. Per-test knobs override the defaults. */
function research(over: {
  admit?: (call: Call, n: number) => Response | Promise<Response>
  command?: (call: Call) => Response
  list?: () => unknown[]
  detail?: () => unknown
  stop?: (call: Call, n: number) => Response | Promise<Response>
} = {}) {
  let admitted = 0
  let stopped = 0
  server = call => {
    if (call.method === 'POST' && call.path === RESEARCH + '/preview') return Response.json(preview(call.body!))
    if (call.method === 'POST' && call.path === RESEARCH) {
      return over.admit ? over.admit(call, ++admitted) : Response.json(item({ status: 'queued', phase: 'queued', result: null }), { status: 201 })
    }
    if (call.path.startsWith(RESEARCH + '/commands/')) return over.command?.(call) ?? Response.json({ detail: { code: 'receipt_missing' } }, { status: 404 })
    if (call.method === 'POST' && call.path.endsWith('/stop')) return over.stop ? over.stop(call, ++stopped) : Response.json(item({ status: 'stopping' }))
    if (call.method === 'GET' && call.path === RESEARCH) return Response.json({ items: over.list?.() ?? [] })
    if (call.method === 'GET' && call.path.startsWith(RESEARCH + '/')) return over.detail ? Response.json(over.detail()) : Response.json(ready())
    if (call.path === '/api/study-reviews') return Response.json({ items: [] })
    return Response.json({ detail: 'Not found' }, { status: 404 })
  }
}

describe('research helpers', () => {
  // 1 user, 2 original answer, 3 regenerated sibling answer, 4 an edited question on another root branch
  const user = (id: number, parent: number | null, extra: object = {}) => ({ id, role: 'user', parentMessageId: parent, ...extra })
  const assistant = (id: number, parent: number | null) => ({ id, role: 'assistant', parentMessageId: parent })
  const tree = [user(1, null), assistant(2, 1), assistant(3, 1), user(4, null), assistant(5, 4)]

  it('plans the exact return: focus, one local restore, or unavailable', () => {
    const anchor = { question: 1, branch: 2 }
    expect(planResearchReturn(tree, [1, 2], anchor, false)).toEqual({ kind: 'focus' })
    const plan = planResearchReturn(tree, [1, 3], anchor, false)
    expect(plan).toEqual({ kind: 'restore', branches: branchAtMessage(tree, 2, 1) })
    expect(branchAtMessage(tree, 2, 1)).toEqual({ '1': 2, null: 1 })
    // Judged again after the single restore: the leaf must now be visible, or it is unavailable.
    expect(planResearchReturn(tree, [1, 3], anchor, true)).toEqual({ kind: 'unavailable' })
    expect(planResearchReturn(tree, [1, 2], anchor, true)).toEqual({ kind: 'focus' })
  })

  it('never substitutes the question’s own path when the approved branch cannot show it', () => {
    // The leaf is missing, the question is missing, or the question exists but is not on the leaf’s chain.
    expect(planResearchReturn(tree, [4, 5], { question: 1, branch: 99 }, false)).toEqual({ kind: 'unavailable' })
    expect(planResearchReturn(tree, [1, 2], { question: 99, branch: 2 }, false)).toEqual({ kind: 'unavailable' })
    expect(planResearchReturn(tree, [4, 5], { question: 4, branch: 2 }, false)).toEqual({ kind: 'unavailable' })
    // The leaf must be an assistant reply and the question a learner question that is not a Continue turn.
    expect(planResearchReturn(tree, [1, 2], { question: 1, branch: 1 }, false)).toEqual({ kind: 'unavailable' })
    expect(planResearchReturn(tree, [1, 2], { question: 2, branch: 2 }, false)).toEqual({ kind: 'unavailable' })
    const lesson = [user(1, null), assistant(2, 1), user(3, 2, { lessonContinue: true }), assistant(4, 3)]
    expect(planResearchReturn(lesson, [1, 2, 3, 4], { question: 3, branch: 4 }, false)).toEqual({ kind: 'unavailable' })
  })

  it('builds the return link from the approved origin only', () => {
    const href = researchReturnHref(origin, ws)!
    const url = new URL(href, 'http://localhost')
    expect(url.pathname).toBe('/chat/' + session)
    expect(Object.fromEntries(url.searchParams)).toEqual({ research_question: '11', research_branch: '12', dt_workspace: ws })
    expect(researchReturnAnchor(url.searchParams)).toEqual({ question: 11, branch: 12 })
    for (const legacy of ['message', 'study_message', 'branch']) expect(url.searchParams.has(legacy)).toBe(false)
    expect(researchReturnHref({ ...origin, session_id: 'a/b' }, ws)).toContain('/chat/a%2Fb?')
    expect(researchReturnHref(origin, 'other_workspace')).toBeNull()
    expect(researchReturnHref({ ...origin, workspace_id: 'other_workspace' }, ws)).toBeNull()
    expect(researchReturnHref(null, ws)).toBeNull()
    expect(researchReturnHref({ ...origin, question_message_id: 0 }, ws)).toBeNull()
    expect(researchReturnHref({ ...origin, branch_id: 1.5 }, ws)).toBeNull()
    expect(researchReturnHref({ ...origin, session_id: '' }, ws)).toBeNull()
    for (const bad of ['0', '-3', '1.5', '', 'x', null]) {
      expect(researchReturnAnchor(new URLSearchParams(bad === null ? 'research_branch=2' : { research_question: bad, research_branch: '2' }))).toBeNull()
    }
  })

  it('links only a versioned arXiv id whose URL is exactly its canonical abstract page', () => {
    expect(arxivLink(source)).toBe('https://arxiv.org/abs/2207.00381v2')
    expect(arxivLink({ versioned_arxiv_id: 'hep-th/9901001v1', canonical_url: 'https://arxiv.org/abs/hep-th/9901001v1' })).toBe('https://arxiv.org/abs/hep-th/9901001v1')
    for (const bad of [
      { versioned_arxiv_id: '2207.00381', canonical_url: 'https://arxiv.org/abs/2207.00381' },
      { versioned_arxiv_id: '2207.00381v2', canonical_url: 'javascript:alert(1)' },
      { versioned_arxiv_id: '2207.00381v2', canonical_url: 'https://evil.example/abs/2207.00381v2' },
      { versioned_arxiv_id: '2207.00381v2', canonical_url: 'https://arxiv.org/abs/2207.00381v1' },
      { versioned_arxiv_id: '2207.00381v2', canonical_url: 'http://arxiv.org/abs/2207.00381v2' },
      { versioned_arxiv_id: '2207.00381v2', canonical_url: 'https://arxiv.org/abs/2207.00381v2?x=1' },
      { versioned_arxiv_id: 'javascript:alert(1)v1', canonical_url: 'https://arxiv.org/abs/javascript:alert(1)v1' },
    ]) expect(arxivLink(bad)).toBeNull()
  })

  it('reads a research target with the same rules as a review target', () => {
    expect(researchConnectionTarget(new URLSearchParams({ research_connection: workId, revision: '3' }))).toEqual({ id: workId, revision: 3 })
    const href = new URL(researchConnectionHref({ id: workId, revision: 3 }, 'lab space'), 'http://localhost')
    expect(href.pathname).toBe('/responsibilities')
    expect(href.searchParams.get('dt_workspace')).toBe('lab space')
    expect(href.searchParams.has('study_review')).toBe(false)
    expect(researchConnectionTarget(href.searchParams)).toEqual({ id: workId, revision: 3 })
    for (const revision of ['0', '-1', '3.5', '', 'x', '9007199254740993']) {
      expect(researchConnectionTarget(new URLSearchParams({ research_connection: workId, revision }))).toBeNull()
    }
    expect(researchConnectionTarget(new URLSearchParams({ research_connection: 'a b', revision: '1' }))).toBeNull()
    expect(researchConnectionTarget(new URLSearchParams({ research_connection: '', revision: '1' }))).toBeNull()
    expect(researchConnectionTarget(new URLSearchParams({ study_review: workId, revision: '1' }))).toBeNull()
  })

  it('offers research only on a reply whose preceding visible message is a real question', () => {
    const settled = () => true
    const lesson = [user(1, null), assistant(2, 1), user(3, 2, { lessonContinue: true }), assistant(4, 3)]
    expect(lastResearchReply(lesson, [1, 2, 3, 4], settled)).toEqual({ answer: 2, question: 1 })
    expect(researchPair(lesson, [1, 2, 3, 4], 4, settled)).toBeUndefined()
    expect(lastResearchReply(tree, [1, 3], settled)).toEqual({ answer: 3, question: 1 })
    expect(lastResearchReply(tree, [1, 3], message => message.id !== 3)).toBeUndefined()
    expect(lastResearchReply([user(-5, null), assistant(6, -5)], [-5, 6], settled)).toBeUndefined()
    expect(lastResearchReply([], [], settled)).toBeUndefined()
  })

  it('normalizes the public query and refuses blank, long or control-character text', () => {
    expect(normalizeDraft('  time   dependent\nA*  ', '  goal \t here ')).toEqual({ query: 'time dependent A*', goal: 'goal here' })
    expect(normalizeDraft('   ', '')).toBeNull()
    expect(normalizeDraft('x'.repeat(160), '')).toEqual({ query: 'x'.repeat(160), goal: '' })
    expect(normalizeDraft('x'.repeat(161), '')).toBeNull()
    expect(normalizeDraft('ok', 'g'.repeat(401))).toBeNull()
    expect(normalizeDraft('bell\u0007', '')).toBeNull()
    expect(normalizeDraft('ok', 'null\u0000byte')).toBeNull()
    expect(normalizeDraft('c1\u0085control', '')).toBeNull()
    expect(normalizeDraft('vertical\u000btab', '')).toBeNull()
  })

  it('moves focus to the original question and marks it for the focus ring', () => {
    const host = document.createElement('div')
    host.innerHTML = '<div data-chat-message-id="11" data-research-return="question"></div><div data-chat-message-id="12"></div>'
    document.body.append(host)
    const [first, second] = [...host.children] as HTMLElement[]
    expect(focusResearchQuestion(host, 12)).toBe(true)
    expect(document.activeElement).toBe(second)
    expect(second).toHaveAttribute('data-research-return', 'question')
    expect(first).not.toHaveAttribute('data-research-return')
    expect(focusResearchQuestion(host, 99)).toBe(false)
    expect(focusResearchQuestion(null, 12)).toBe(false)
    host.remove()
  })

  it('parses only the exact contract and drops content from a withdrawn item', () => {
    expect(parseResearchItem(item()).phase).toBe('reading')
    expect(parseResearchDetail(ready(), target).result?.claims).toHaveLength(1)
    const leaky = parseResearchDetail({ ...withdrawn(), origin, request: settings, source_title: 'Road networks', result: result() })
    expect(leaky).toMatchObject({ source_withdrawn: true, origin: null, request: null, source_title: null, result: null })
    for (const bad of [
      item({ status: 'withdrawn' }), item({ status: 'invented' }), item({ phase: 'searching' }), item({ id: 'a b' }), item({ revision: 0 }),
      item({ created_at: '1700000000' }), item({ source_withdrawn: undefined }), item({ origin: { ...origin, mode: 'text' } }),
      item({ origin: { ...origin, branch_id: 13 } }), item({ request: { ...settings, depth: 'deep' } }),
      ready({}, { claims: [claim(), claim({ claim_id: 'C2' }), claim({ claim_id: 'C2' })] }), ready({}, { claims: [claim({ source_id: 'S2' })] }),
      ready({}, { claims: [claim({ evidence_scope: 'full_text' })] }), ready({}, { reason: 'because' }), ready({}, { version: 2 }),
      ready({}, { work_id: 'other' }), ready({}, { status: 'partial' }), ready({}, { origin: { ...result().origin, branch_id: 99 } }),
      item({ status: 'working', result: result() }),
    ]) expect(() => parseResearchDetail(bad), JSON.stringify(bad).slice(0, 60)).toThrow()
    expect(() => parseResearchDetail(ready({ id: 'someone-else' }), target)).toThrow()
    expect(() => parseResearchDetail(ready({ revision: 2 }, { revision: 2 }), target)).toThrow()
  })

  it('treats research availability as absent unless every gate passed', async () => {
    const answer = (body: object) => { server = () => Response.json(body) }
    answer({ enabled: true, can_prepare: true, research_enabled: true })
    expect(await reviewEnabled(ws, new AbortController().signal)).toMatchObject({ enabled: true, researchEnabled: true })
    answer({ enabled: true, can_prepare: true })
    expect(await reviewEnabled(ws, new AbortController().signal)).not.toHaveProperty('researchEnabled')
    answer({ enabled: false, research_enabled: true })
    expect(await reviewEnabled(ws, new AbortController().signal)).not.toHaveProperty('researchEnabled')
    answer({ enabled: true, research_enabled: 'yes' })
    expect(await reviewEnabled(ws, new AbortController().signal)).not.toHaveProperty('researchEnabled')
  })

  it('keeps a pending admission per principal, workspace and session', () => {
    const command = { session_id: session, answer_message_id: 12, ...settings, proposal_digest: digest, command_id: crypto.randomUUID() }
    rememberPendingResearch(scope, command)
    expect(readPendingResearch(scope, session)).toEqual(command)
    expect(readPendingResearch({ ...scope, principal: 'user:other' }, session)).toBeNull()
    expect(readPendingResearch({ ...scope, workspace: 'other_workspace' }, session)).toBeNull()
    expect(readPendingResearch(scope, 'another-chat')).toBeNull()
    forgetPendingResearch(scope, { ...command, command_id: crypto.randomUUID() })
    expect(readPendingResearch(scope, session)).toEqual(command)
    forgetPendingResearch(scope, command)
    expect(readPendingResearch(scope, session)).toBeNull()
    rememberPendingResearch(scope, { ...command, proposal_digest: 'short' })
    expect(readPendingResearch(scope, session)).toBeNull()
    expect(JSON.stringify([...Array(sessionStorage.length).keys()].map(i => sessionStorage.getItem(sessionStorage.key(i)!)))).not.toContain(question)
  })
})

function Host({ open = true, onClose }: { open?: boolean; onClose?: () => void }) {
  const [launched, setLaunched] = useState(open)
  return <ChatResearchConnection scope={scope} sessionId={session} launch={launched ? launch : null}
    close={() => { setLaunched(false); onClose?.() }} />
}
const queryBox = () => screen.getByRole('textbox', { name: 'Search words for arXiv' })
const goalBox = () => screen.getByRole('textbox', { name: /What should the connection explain/ })
const reviewButton = () => screen.getByRole('button', { name: 'Review request' })
const startButton = () => screen.getByRole('button', { name: 'Start research' })
const disclosure = () => screen.getByRole('region', { name: 'What will be shared' })

async function review(text = query) {
  fireEvent.change(queryBox(), { target: { value: text } })
  await act(async () => { fireEvent.click(reviewButton()) })
  await screen.findByRole('region', { name: 'What will be shared' })
}

describe('inline review', () => {
  it('starts empty, focuses its heading, and never prefills from the transcript', async () => {
    research()
    render(<Host />)
    expect(screen.getByRole('region', { name: 'Find a research connection' })).toBeVisible()
    expect(document.activeElement).toBe(screen.getByRole('heading', { name: 'Find a research connection' }))
    expect(queryBox()).toHaveValue('')
    expect(goalBox()).toHaveValue('')
    expect(queryBox()).toHaveAttribute('maxlength', '160')
    expect(goalBox()).toHaveAttribute('maxlength', '400')
    expect(screen.getByRole('radio', { name: 'Overview' })).toBeChecked()
    expect(screen.getByText('Only these words are sent to arXiv. Up to 160 characters.')).toBeVisible()
    expect(screen.getByText('Shared with the configured model. Leave blank to keep it out.')).toBeVisible()
    expect(screen.getByText(question)).toBeVisible()
    await act(async () => {})
    expect(calls.filter(call => call.method !== 'GET')).toHaveLength(0)
  })

  it('blocks an empty query and says why without contacting the server', async () => {
    research()
    render(<Host />)
    await act(async () => { fireEvent.click(reviewButton()) })
    expect(queryBox()).toHaveAttribute('aria-invalid', 'true')
    expect(screen.getByText('Enter search words.')).toBeVisible()
    expect(queryBox()).toHaveAccessibleDescription(/Enter search words\./)
    fireEvent.change(queryBox(), { target: { value: '   ' } })
    await act(async () => { fireEvent.click(reviewButton()) })
    expect(screen.getByText('Enter search words.')).toBeVisible()
    expect(previews()).toHaveLength(0)
    expect(screen.queryByRole('button', { name: 'Start research' })).toBeNull()
  })

  it('reviews without starting work, shows what each side receives, and withdraws a stale disclosure on any edit', async () => {
    research()
    render(<Host />)
    fireEvent.change(goalBox(), { target: { value: settings.goal } })
    fireEvent.click(screen.getByRole('radio', { name: 'Methods' }))
    await review('  time   dependent A* potentials road routing ')
    expect(previews()).toHaveLength(1)
    expect(previews()[0].body).toEqual({ session_id: session, answer_message_id: 12, public_query: query, goal: settings.goal, depth: 'methods' })
    expect(admissions()).toHaveLength(0)
    const region = disclosure()
    const arxiv = region.querySelector('[data-research-destination="arxiv"]') as HTMLElement
    expect(within(arxiv).getByText('arXiv receives')).toBeVisible()
    expect(within(arxiv).getByText(query)).toBeVisible()
    expect(within(arxiv).queryByText(settings.goal)).toBeNull()
    const model = region.querySelector('[data-research-destination="model"]') as HTMLElement
    expect(within(model).getByText('The configured model receives')).toBeVisible()
    expect(within(model).getByText(query)).toBeVisible()
    expect(within(model).getByText(settings.goal)).toBeVisible()
    expect(within(model).getByText('Methods')).toBeVisible()
    expect(within(model).getByText('Public paper abstracts')).toBeVisible()
    expect(within(region).getByText('Your conversation text and title')).toBeVisible()
    expect(within(region).getByText('Up to 3 papers. Finishes within 5 minutes. Kept for up to 7 days.')).toBeVisible()
    for (const [label, value] of [['Maximum attempts', '3'], ['arXiv searches per attempt', '1'], ['Maximum model calls', '2'], ['Maximum output tokens per model call', '3072']]) {
      expect(within(region).getByText(label).nextElementSibling).toHaveTextContent(value)
    }
    expect(document.activeElement).toBe(within(region).getByRole('heading', { name: 'What will be shared' }))

    for (const edit of [
      () => fireEvent.change(queryBox(), { target: { value: query + ' x' } }),
      () => fireEvent.change(goalBox(), { target: { value: '' } }),
      () => fireEvent.click(screen.getByRole('radio', { name: 'Overview' })),
    ]) {
      await act(async () => { fireEvent.click(reviewButton()) })
      await screen.findByRole('region', { name: 'What will be shared' })
      act(edit)
      expect(screen.queryByRole('region', { name: 'What will be shared' })).toBeNull()
      expect(screen.queryByRole('button', { name: 'Start research' })).toBeNull()
      expect(screen.getByText('Request changed. Review it again before starting.')).toBeVisible()
    }
    expect(admissions()).toHaveLength(0)
  })

  it('cancel and a failed review send nothing, and the form closes without work', async () => {
    research()
    const closed = vi.fn()
    render(<Host onClose={closed} />)
    await review()
    fireEvent.click(screen.getByRole('button', { name: 'Cancel' }))
    expect(closed).toHaveBeenCalledOnce()
    expect(screen.queryByRole('region', { name: 'Find a research connection' })).toBeNull()
    expect(admissions()).toHaveLength(0)
  })

  it('explains a refused review and a lost preview response without leaving a stale disclosure', async () => {
    server = call => call.path === RESEARCH + '/preview' ? Response.json({ detail: 'This review is unavailable.' }, { status: 404 }) : Response.json({ items: [] })
    render(<Host />)
    fireEvent.change(queryBox(), { target: { value: query } })
    await act(async () => { fireEvent.click(reviewButton()) })
    expect(await screen.findByRole('alert')).toHaveTextContent('This reply can’t be used for research.')
    server = () => { throw new TypeError('offline') }
    await act(async () => { fireEvent.click(reviewButton()) })
    expect(await screen.findByRole('alert')).toHaveTextContent('AVEN couldn’t prepare this review. Check your connection and try again.')
    expect(screen.queryByRole('region', { name: 'What will be shared' })).toBeNull()
  })

  it('refuses a preview that resolved a different question than the one shown', async () => {
    server = call => call.path === RESEARCH + '/preview'
      ? Response.json({ ...preview(call.body!), origin: { ...origin, question_message_id: 7 } }) : Response.json({ items: [] })
    render(<Host />)
    fireEvent.change(queryBox(), { target: { value: query } })
    await act(async () => { fireEvent.click(reviewButton()) })
    expect(await screen.findByRole('alert')).toHaveTextContent('Your conversation or request changed. Review the request again.')
    expect(screen.queryByRole('button', { name: 'Start research' })).toBeNull()
  })

  it('refuses a preview for another reply, workspace or a malformed shape', async () => {
    for (const bad of [
      { origin: { ...origin, answer_message_id: 13, branch_id: 13 } },
      { origin: { ...origin, workspace_id: 'other_workspace' } },
      { origin: { ...origin, session_id: 'other-chat' } },
      { proposal_digest: 'short' },
      { destinations: 'arxiv' },
      { limits: { deadline_seconds: 300 } },
    ]) {
      server = call => call.path === RESEARCH + '/preview' ? Response.json({ ...preview(call.body!), ...bad }) : Response.json({ items: [] })
      const view = render(<Host />)
      fireEvent.change(queryBox(), { target: { value: query } })
      await act(async () => { fireEvent.click(reviewButton()) })
      expect(await screen.findByRole('alert')).toBeVisible()
      expect(screen.queryByRole('region', { name: 'What will be shared' })).toBeNull()
      view.unmount()
    }
  })

  it('Start research is the approval: one command id, one request, even on a double click', async () => {
    let release!: (response: Response) => void
    research({ admit: () => new Promise<Response>(resolve => { release = resolve }) })
    const closed = vi.fn()
    render(<Host onClose={closed} />)
    await review()
    const start = startButton()
    await act(async () => { fireEvent.click(start); fireEvent.click(start) })
    expect(admissions()).toHaveLength(1)
    expect(admissions()[0].body).toEqual({
      session_id: session, answer_message_id: 12, public_query: query, goal: '', depth: 'overview', proposal_digest: digest,
      command_id: expect.stringMatching(uuid),
    })
    expect(Object.keys(admissions()[0].body!).sort()).toEqual(['answer_message_id', 'command_id', 'depth', 'goal', 'proposal_digest', 'public_query', 'session_id'])
    expect(screen.getByText('Starting research…')).toBeVisible()
    expect(sessionStorage.length).toBe(1)
    await act(async () => { release(Response.json(item({ status: 'queued', phase: 'queued', result: null }), { status: 201 })) })
    expect(closed).toHaveBeenCalledOnce()
    expect(sessionStorage.length).toBe(0)
    expect(screen.queryByText('Starting research…')).toBeNull()
  })

  it('a changed proposal (409) clears the stale content, forgets the command and asks for a fresh review', async () => {
    research({ admit: () => Response.json({ detail: { code: 'proposal_changed' } }, { status: 409 }) })
    render(<Host />)
    await review()
    await act(async () => { fireEvent.click(startButton()) })
    expect(await screen.findByRole('alert')).toHaveTextContent('Your conversation or request changed. Review the request again.')
    expect(screen.queryByRole('region', { name: 'What will be shared' })).toBeNull()
    expect(screen.queryByRole('button', { name: 'Start research' })).toBeNull()
    expect(sessionStorage.length).toBe(0)
    expect(screen.queryByRole('button', { name: 'Check whether it was saved' })).toBeNull()
    // A fresh review is possible, and its approval mints a different command id.
    await act(async () => { fireEvent.click(reviewButton()) })
    await screen.findByRole('region', { name: 'What will be shared' })
    await act(async () => { fireEvent.click(startButton()) })
    const [first, second] = admissions().map(call => call.body!.command_id)
    expect(second).not.toBe(first)
  })

  it.each(['proposal_changed', 'source_changed'])('a 409 %s asks for a fresh review', async code => {
    research({ admit: () => Response.json({ detail: { code, message: 'x' } }, { status: 409 }) })
    render(<Host />)
    await review()
    await act(async () => { fireEvent.click(startButton()) })
    expect(await screen.findByRole('alert')).toHaveTextContent('Your conversation or request changed. Review the request again.')
    expect(screen.queryByRole('region', { name: 'What will be shared' })).toBeNull()
    expect(sessionStorage.length).toBe(0)
  })

  it('a full queue (409 capacity_reached) keeps the form and preview, and a later Start is a new approval', async () => {
    research({
      admit: (_call, n) => n === 1
        ? Response.json({ detail: { code: 'capacity_reached', message: 'You already have 3 research connections in progress.' } }, { status: 409 })
        : Response.json(item({ status: 'queued', phase: 'queued', result: null }), { status: 201 }),
    })
    const closed = vi.fn()
    render(<Host onClose={closed} />)
    await review('  time dependent   A* potentials  ')
    await act(async () => { fireEvent.click(startButton()) })
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'You already have the maximum number of research connections in progress. Stop one or wait for one to finish, then try again. Your request is still here.',
    )
    expect(screen.queryByText(/changed/)).toBeNull()
    // Nothing was saved, so nothing is pending and the learner's words and the exact disclosure are still on screen.
    expect(sessionStorage.length).toBe(0)
    expect(screen.queryByRole('button', { name: 'Check whether it was saved' })).toBeNull()
    expect(queryBox()).toHaveValue('  time dependent   A* potentials  ')
    expect(disclosure()).toBeVisible()
    expect(closed).not.toHaveBeenCalled()
    expect(previews()).toHaveLength(1)
    // The learner tries again later: a new explicit click is a new approval with its own command id.
    await act(async () => { fireEvent.click(startButton()) })
    const [first, second] = admissions().map(call => call.body!.command_id)
    expect(admissions()).toHaveLength(2)
    expect(second).toMatch(uuid)
    expect(second).not.toBe(first)
    expect(admissions()[1].body).toMatchObject({ ...admissions()[0].body, command_id: second })
    expect(closed).toHaveBeenCalledOnce()
    expect(previews()).toHaveLength(1)
  })

  it.each([
    ['another coded 409', { detail: { code: 'something_new', message: 'x' } }],
    ['a plain-text 409', { detail: 'The request or review version changed. Refresh and check the current status.' }],
    ['a 409 with no body detail', {}],
  ])('%s says there was a conflict and does not claim the request changed', async (_name, body) => {
    research({ admit: () => Response.json(body, { status: 409 }) })
    render(<Host />)
    await review()
    await act(async () => { fireEvent.click(startButton()) })
    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent('AVEN couldn’t start this research because of a conflict. Check your research connections, then try again.')
    expect(alert).not.toHaveTextContent(/Review the request again|conversation or request changed/)
    expect(screen.queryByText('This reply can’t be used for research.')).toBeNull()
    expect(sessionStorage.length).toBe(0)
    expect(disclosure()).toBeVisible()
    expect(startButton()).toBeEnabled()
  })

  it('a refusal says the reply cannot be used and keeps nothing pending', async () => {
    research({ admit: () => Response.json({ detail: { code: 'source_changed' } }, { status: 422 }) })
    render(<Host />)
    await review()
    await act(async () => { fireEvent.click(startButton()) })
    expect(await screen.findByRole('alert')).toHaveTextContent('This reply can’t be used for research.')
    expect(sessionStorage.length).toBe(0)
  })

  it('a workspace switch remounts without the preview, and a switched scope sends nothing', async () => {
    research()
    const view = render(<Host key="one" />)
    await review()
    view.rerender(<Host key="two" />)
    expect(screen.queryByRole('region', { name: 'What will be shared' })).toBeNull()
    expect(queryBox()).toHaveValue('')
    await review()
    window.history.replaceState(null, '', '/chat/' + session + '?dt_workspace=other_workspace')
    await act(async () => { fireEvent.click(startButton()) })
    expect(admissions()).toHaveLength(0)
  })
})

describe('a lost admission response', () => {
  const lostFirst = (_call: Call, n: number) => { if (n === 1) throw new TypeError('Dropped response'); return Response.json(item({ status: 'queued', phase: 'queued', result: null }), { status: 201 }) }

  async function loseResponse(over: Parameters<typeof research>[0] = {}) {
    research({ admit: lostFirst, ...over })
    render(<Host />)
    await review()
    await act(async () => { fireEvent.click(startButton()) })
    expect(await screen.findByText('We could not confirm the request was saved.')).toBeVisible()
    expect(screen.queryByRole('region', { name: 'Find a research connection' })).toBeNull()
    return admissions()[0].body!
  }

  it('recovers the saved request with the same command id', async () => {
    const original = await loseResponse({
      command: () => Response.json(item({ status: 'queued', phase: 'queued' })),
      list: () => [item({ status: 'queued', phase: 'queued' })],
    })
    expect(readPendingResearch(scope, session)?.command_id).toBe(original.command_id)
    const listReads = where('GET', RESEARCH).length
    await act(async () => { fireEvent.click(screen.getByRole('button', { name: 'Check whether it was saved' })) })
    await waitFor(() => expect(where('GET', RESEARCH + '/commands/' + original.command_id)).toHaveLength(1))
    await waitFor(() => expect(readPendingResearch(scope, session)).toBeNull())
    await waitFor(() => expect(where('GET', RESEARCH).length).toBeGreaterThan(listReads))
    expect(screen.queryByText('We could not confirm the request was saved.')).toBeNull()
    expect(admissions()).toHaveLength(1)
    expect(await screen.findByRole('link', { name: 'View research progress' })).toHaveAttribute('href', researchConnectionHref({ id: workId, revision: 1 }, ws))
  })

  it('resends the original command only after the scoped receipt is missing', async () => {
    const original = await loseResponse()
    expect(screen.queryByRole('button', { name: 'Try again' })).toBeNull()
    await act(async () => { fireEvent.click(screen.getByRole('button', { name: 'Check whether it was saved' })) })
    expect(await screen.findByText('The request was not saved.')).toBeVisible()
    await act(async () => { fireEvent.click(screen.getByRole('button', { name: 'Try again' })) })
    expect(admissions()).toHaveLength(2)
    expect(admissions()[1].body).toStrictEqual(original)
    expect(admissions()[1].body!.command_id).toMatch(uuid)
    expect(where('GET', RESEARCH + '/commands/' + original.command_id)).toHaveLength(1)
    await waitFor(() => expect(readPendingResearch(scope, session)).toBeNull())
  })

  it('retires an expired receipt without resending the original approval', async () => {
    await loseResponse({ command: () => Response.json({ detail: { code: 'receipt_expired' } }, { status: 410 }) })
    await act(async () => { fireEvent.click(screen.getByRole('button', { name: 'Check whether it was saved' })) })
    expect(await screen.findByText('The saved request expired. Start a new review if you still need it.')).toBeVisible()
    expect(readPendingResearch(scope, session)).toBeNull()
    expect(admissions()).toHaveLength(1)
    expect(screen.queryByRole('button', { name: 'Try again' })).toBeNull()
  })

  it('does not call a failed lookup "not saved", and a new review waits for the earlier request', async () => {
    const original = await loseResponse({ command: () => Response.json({ detail: 'Not found' }, { status: 404 }) })
    await act(async () => { fireEvent.click(screen.getByRole('button', { name: 'Check whether it was saved' })) })
    expect(await screen.findByText('We could not confirm the request was saved.')).toBeVisible()
    expect(screen.queryByRole('button', { name: 'Try again' })).toBeNull()
    expect(readPendingResearch(scope, session)?.command_id).toBe(original.command_id)
    expect(admissions()).toHaveLength(1)
  })

  it('offers a recovered request from a reload without a form and without a new command id', async () => {
    const command = { session_id: session, answer_message_id: 12, ...settings, proposal_digest: digest, command_id: crypto.randomUUID() }
    rememberPendingResearch(scope, command)
    research({ command: () => Response.json({ detail: { code: 'receipt_missing' } }, { status: 404 }) })
    render(<Host />)
    expect(await screen.findByText('We could not confirm the request was saved.')).toBeVisible()
    expect(screen.queryByRole('textbox', { name: 'Search words for arXiv' })).toBeNull()
    expect(screen.getByText('Check the earlier request before starting another.')).toBeVisible()
    await act(async () => { fireEvent.click(screen.getByRole('button', { name: 'Check whether it was saved' })) })
    const again = await screen.findByRole('button', { name: 'Try again' })
    await act(async () => { fireEvent.click(again) })
    expect(admissions()[0].body).toStrictEqual(command)
  })

  it('keeps another principal’s pending request out of this conversation', async () => {
    const command = { session_id: session, answer_message_id: 12, ...settings, proposal_digest: digest, command_id: crypto.randomUUID() }
    rememberPendingResearch({ ...scope, principal: 'user:someone-else' }, command)
    research()
    await act(async () => { render(<Host open={false} />) })
    expect(screen.queryByRole('button', { name: 'Check whether it was saved' })).toBeNull()
  })
})

describe('conversation and Inbox projection', () => {
  const rows = () => [
    item({ id: 'aaaaaaaa-0000-4000-8000-000000000001', status: 'queued', phase: 'queued' }),
    ready({ id: 'aaaaaaaa-0000-4000-8000-000000000002', origin: { ...origin, mode: 'quiet', older_source: true } }, { work_id: 'aaaaaaaa-0000-4000-8000-000000000002' }),
    item({ id: 'aaaaaaaa-0000-4000-8000-000000000003', status: 'partial', reason: 'insufficient_support', origin: { ...origin, mode: 'lesson' } }),
    withdrawn({ id: 'aaaaaaaa-0000-4000-8000-000000000004', status: 'ready' }),
    item({ id: 'aaaaaaaa-0000-4000-8000-000000000005', status: 'failed', reason: 'a_reason_added_later' }),
  ]

  it('shows the same work id and revision link in the conversation and in Inbox Ready', async ({ onTestFinished }) => {
    // Only the initial projections belong to this case. Keep later background polls under test control.
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] })
    onTestFinished(() => { vi.useRealTimers() })
    research({ list: rows })
    await act(async () => { render(<>
      <ChatResearchConnection scope={scope} sessionId={session} launch={null} close={() => {}} />
      <StudyReviewInbox scope={scope} filter="ready" />
    </>) })
    const chat = screen.getByRole('region', { name: 'Research connections for this conversation' })
    const inbox = screen.getByRole('region', { name: 'Research connections' })
    expect(inbox.querySelectorAll('[data-research-connection-id]')).toHaveLength(5)
    expect(chat.querySelectorAll('[data-research-connection-id]')).toHaveLength(5)
    const second = 'aaaaaaaa-0000-4000-8000-000000000002'
    const chatCard = chat.querySelector(`[data-research-connection-id="${second}"]`) as HTMLElement
    const inboxCard = inbox.querySelector(`[data-research-connection-id="${second}"]`) as HTMLElement
    const href = researchConnectionHref({ id: second, revision: 1 }, ws)
    expect(within(chatCard).getByRole('link', { name: 'Open research connection' })).toHaveAttribute('href', href)
    expect(within(inboxCard).getByRole('link', { name: 'Open research connection' })).toHaveAttribute('href', href)
    expect(href).not.toContain('study_review=')
    expect(within(inboxCard).getByText('From Quiet')).toBeVisible()
    expect(within(inboxCard).getByText('Your conversation changed after this request. The return link opens the original branch.')).toBeVisible()
    expect(within(inboxCard).getByRole('status')).toHaveTextContent('Ready to review')
    const queued = inbox.querySelector('[data-research-connection-id$="0001"]') as HTMLElement
    expect(within(queued).getByRole('link', { name: 'View research progress' })).toBeVisible()
    expect(within(queued).getByRole('list', { name: 'Progress' })).toHaveTextContent('Waiting to start')
    const partial = inbox.querySelector('[data-research-connection-id$="0003"]') as HTMLElement
    expect(within(partial).getByRole('link', { name: 'Open partial research connection' })).toBeVisible()
    expect(within(partial).getByText('The abstracts did not support a claim strong enough to show.')).toBeVisible()
    const gone = inbox.querySelector('[data-research-connection-id$="0004"]') as HTMLElement
    expect(within(gone).queryByRole('link')).toBeNull()
    expect(within(gone).getByText('The question or answer this came from was removed or changed, so this result is no longer shown.')).toBeVisible()
    expect(gone.textContent).not.toContain(query)
    const failed = inbox.querySelector('[data-research-connection-id$="0005"]') as HTMLElement
    expect(within(failed).getByText('AVEN couldn’t finish this research. Start a new request if you still need it.')).toBeVisible()
  })

  it('reads research only when the pilot gate is on, and keeps research ids off the review route', async () => {
    research({ list: rows })
    const view = render(<StudyReviewInbox scope={{ principal: scope.principal, workspace: ws }} filter="ready" />)
    await waitFor(() => expect(where('GET', '/api/study-reviews').length).toBeGreaterThan(0))
    expect(calls.some(call => call.path.startsWith(RESEARCH))).toBe(false)
    expect(screen.queryByRole('region', { name: 'Research connections' })).toBeNull()
    view.unmount()
    render(<StudyReviewInbox scope={{ principal: scope.principal, workspace: ws, researchEnabled: true }} filter="commands" />)
    await act(async () => {})
    expect(calls.some(call => call.path.startsWith(RESEARCH))).toBe(false)
    expect(calls.every(call => !call.path.startsWith('/api/study-reviews/0'))).toBe(true)
  })

  it('stays out of a conversation with nothing to show', async () => {
    research()
    render(<ChatResearchConnection scope={scope} sessionId={session} launch={null} close={() => {}} />)
    await act(async () => {})
    expect(screen.queryByRole('region')).toBeNull()
  })
})

describe('time limit passed', () => {
  const T = 1_800_000_000
  const note = 'The time limit has passed. This should end shortly.'
  const cards = (items: ReturnType<typeof item>[]) => render(<ResearchConnectionCards items={items.map(parseResearchItem)} workspace={ws} />)

  afterEach(() => { vi.useRealTimers() })

  it.each(['queued', 'working', 'stopping'])('says so once a %s item passes its deadline, and not before', async status => {
    vi.useFakeTimers({ now: (T + 100) * 1000 })
    cards([item({ status, deadline_at: T + 300 })])
    expect(screen.queryByText(note)).toBeNull()
    await act(async () => { await vi.advanceTimersByTimeAsync(199_000) })
    expect(screen.queryByText(note)).toBeNull()
    await act(async () => { await vi.advanceTimersByTimeAsync(2_000) })
    expect(screen.getByText(note)).toBeVisible()
    // It only reads the clock: no request of any kind was made.
    expect(fetch).not.toHaveBeenCalled()
  })

  it('shows the line right away for an item that is already past its deadline', async () => {
    vi.useFakeTimers({ now: (T + 301) * 1000 })
    cards([item({ status: 'working', deadline_at: T + 300 })])
    // The clock is read in a timer rather than during render, so the line appears on the next tick.
    await act(async () => { await vi.advanceTimersByTimeAsync(1) })
    expect(screen.getByText(note)).toBeVisible()
    expect(fetch).not.toHaveBeenCalled()
  })

  it.each(['ready', 'partial', 'failed', 'blocked', 'cancelled', 'stop_not_confirmed'])('never shows it for a %s item', status => {
    vi.useFakeTimers({ now: (T + 900) * 1000 })
    cards([item({ status, deadline_at: T + 300 }), withdrawn({ id: 'aaaaaaaa-0000-4000-8000-000000000009', status: 'working', deadline_at: T + 300 })])
    expect(screen.queryByText(note)).toBeNull()
  })

  it('is shown on the result page of a running item past its deadline without making a new request', async () => {
    research({ detail: () => item({ status: 'working', phase: 'drafting', deadline_at: 1_700_000_300 }) })
    window.history.replaceState(null, '', researchConnectionHref(target, ws))
    render(<ResearchConnectionResult scope={{ principal: scope.principal, workspace: ws }} target={target} workspace={ws} checking={false} canWrite />)
    expect(await screen.findByText(note)).toBeVisible()
    expect(calls.filter(call => call.method !== 'GET')).toEqual([])
    expect(where('GET', `${RESEARCH}/${workId}`)).toHaveLength(1)
  })

  it('is absent from the result page of an item still inside its time limit', async () => {
    research({ detail: () => item({ status: 'working', phase: 'drafting', deadline_at: Math.floor(Date.now() / 1000) + 3_600 }) })
    window.history.replaceState(null, '', researchConnectionHref(target, ws))
    render(<ResearchConnectionResult scope={{ principal: scope.principal, workspace: ws }} target={target} workspace={ws} checking={false} canWrite />)
    await screen.findByRole('button', { name: 'Stop research' })
    expect(screen.queryByText(note)).toBeNull()
  })
})

describe('result page', () => {
  function page(props: { canWrite?: boolean; workspace?: string } = {}) {
    window.history.replaceState(null, '', researchConnectionHref(target, ws))
    return render(<ResearchConnectionResult scope={{ principal: scope.principal, workspace: ws }} target={target} workspace={props.workspace ?? ws}
      checking={false} canWrite={props.canWrite ?? true} />)
  }
  const detail = (value: unknown) => research({ detail: () => value })

  it('shows a checked connection as text with the abstract-based label and one validated arXiv link', async () => {
    detail(ready({}, {
      claims: [claim({ text: 'Claim with <b>x</b> and <script>bad()</script>', quote: 'Quote <b>x</b> [link](https://evil.example)' })],
      sources: [source, { ...source, source_id: 'S2', versioned_arxiv_id: '2207.00382v1', canonical_url: 'javascript:alert(1)', title: 'Second paper' }],
    }))
    const { container } = page()
    expect(await screen.findByText('Claim with <b>x</b> and <script>bad()</script>')).toBeVisible()
    expect(container.querySelector('b, script')).toBeNull()
    expect(container.querySelector('blockquote')).toHaveTextContent('Quote <b>x</b> [link](https://evil.example)')
    expect(screen.getByText('Checked by a model against paper abstracts. Not an independent confirmation.')).toBeVisible()
    expect(screen.getByText(/Abstract-level evidence; it does not establish current industry use\./)).toBeVisible()
    expect(screen.getByText('Evidence scope: Paper abstract only')).toBeVisible()
    const links = [...container.querySelectorAll('a[href^="http"]')] as HTMLAnchorElement[]
    expect(links.map(link => link.getAttribute('href'))).toEqual(['https://arxiv.org/abs/2207.00381v2', 'https://arxiv.org/abs/2207.00381v2'])
    for (const link of links) {
      expect(link).toHaveAttribute('rel', 'noopener noreferrer')
      expect(link).toHaveAttribute('target', '_blank')
    }
    expect(container.querySelector('a[href^="javascript"]')).toBeNull()
    expect(screen.getAllByText('arXiv:2207.00382v1').every(node => node.tagName !== 'A')).toBe(true)
    expect(screen.getByText(source.title, { selector: 'p.font-medium' })).toBeVisible()
    expect(screen.getByRole('status')).toHaveTextContent('Ready to review')
    expect(calls.every(call => call.method === 'GET')).toBe(true)
  })

  it('shows the reason and the captured papers as dated abstract evidence for a partial result with no claims, and never generated prose', async () => {
    detail(item({ status: 'partial', phase: 'verified', reason: 'insufficient_support', result: result({ status: 'partial', claims: [], reason: 'insufficient_support' }) }))
    const { container } = page()
    expect(await screen.findByText('The abstracts did not support a claim strong enough to show.')).toBeVisible()
    expect(screen.queryByRole('heading', { name: 'Connections' })).toBeNull()
    expect(container.querySelector('blockquote, [data-research-claim]')).toBeNull()
    expect(screen.queryByText(/Checked by a model/)).toBeNull()
    // The captured paper stays visible as evidence, with its identity, its dates and the abstract-only label.
    expect(screen.getByRole('heading', { name: 'Papers' })).toBeVisible()
    expect(screen.getByText('Papers captured for this request, shown as dated evidence. Abstracts only. No claim is made from them.')).toBeVisible()
    expect(screen.getByText(source.title, { selector: 'p.font-medium' })).toBeVisible()
    expect(screen.getByRole('link', { name: 'arXiv:2207.00381v2' })).toHaveAttribute('href', 'https://arxiv.org/abs/2207.00381v2')
    const dates = [...container.querySelectorAll('li time')]
    expect(dates.map(date => date.getAttribute('datetime'))).toEqual(['2022-07-01T12:40:14.000Z', '2026-12-03T15:32:52.000Z'])
    expect(dates[1]).toHaveTextContent(/^Fetched /)
    expect(screen.getByText('Partial result available').closest('[role="status"]')).not.toBeNull()
  })

  it('shows nothing about papers when a partial result captured none', async () => {
    detail(item({ status: 'partial', phase: 'verified', reason: 'no_evidence', result: result({ status: 'partial', claims: [], sources: [], reason: 'no_evidence' }) }))
    page()
    expect(await screen.findByText('No public paper supported this connection.')).toBeVisible()
    expect(screen.queryByRole('heading', { name: 'Papers' })).toBeNull()
    expect(screen.queryByText(/dated evidence/)).toBeNull()
  })

  it('shows the supported subset of a partial result with its reason', async () => {
    detail(item({ status: 'partial', phase: 'verified', result: result({ status: 'partial', reason: 'evidence_conflict' }) }))
    page()
    expect(await screen.findByText(claim().text)).toBeVisible()
    expect(screen.getByText('The papers disagree, so no claim is shown as settled.')).toBeVisible()
  })

  it('shows a withdrawn connection without the query, title, claims or return link', async () => {
    detail(withdrawn({ status: 'ready' }))
    page()
    expect(await screen.findByText('The question or answer this came from was removed or changed, so this result is no longer shown.')).toBeVisible()
    expect(document.body.textContent).not.toContain(query)
    expect(document.body.textContent).not.toContain('Road networks')
    expect(screen.queryByRole('link', { name: 'Back to your question' })).toBeNull()
    expect(screen.queryByRole('button', { name: 'Stop research' })).toBeNull()
    expect(screen.getByText('Source withdrawn').closest('[role="status"]')).not.toBeNull()
  })

  it('still lets the owner stop running work whose source was withdrawn, without showing any of its content', async () => {
    research({ detail: () => withdrawn({ status: 'working', phase: 'reading' }), stop: () => Response.json(withdrawn({ status: 'stopping', phase: 'reading' })) })
    page()
    const stop = await screen.findByRole('button', { name: 'Stop research' })
    expect(document.body.textContent).not.toContain(query)
    await act(async () => { fireEvent.click(stop) })
    expect(where('POST', `${RESEARCH}/${workId}/stop`)).toHaveLength(1)
    expect(where('POST', `${RESEARCH}/${workId}/stop`)[0].body).toEqual({ revision: 1, command_id: expect.stringMatching(uuid) })
    cleanup()
    page({ canWrite: false })
    await screen.findByText('The question or answer this came from was removed or changed, so this result is no longer shown.')
    expect(screen.queryByRole('button', { name: 'Stop research' })).toBeNull()
  })

  it('says when the approved question is on an older branch', async () => {
    detail(ready({ origin: { ...origin, older_source: true } }))
    page()
    expect(await screen.findByText('Your conversation changed after this request. The return link opens the original branch.')).toBeVisible()
    expect(screen.getByRole('link', { name: 'Back to your question' })).toBeVisible()
  })

  it('returns to the exact question and leaf, only from the origin workspace', async () => {
    detail(ready())
    page()
    const back = await screen.findByRole('link', { name: 'Back to your question' })
    expect(back).toHaveAttribute('href', researchReturnHref(origin, ws))
    cleanup()
    detail(ready({ origin: { ...origin, workspace_id: 'other_workspace' } }))
    page()
    expect(await screen.findByText(claim().text)).toBeVisible()
    expect(screen.queryByRole('link', { name: 'Back to your question' })).toBeNull()
  })

  it('treats a private 404 as unavailable and shows nothing of the item', async () => {
    server = () => Response.json({ detail: 'Not found' }, { status: 404 })
    page()
    expect(await screen.findByText('This research connection is unavailable or has expired.')).toBeVisible()
    expect(screen.queryByRole('link', { name: 'Back to your question' })).toBeNull()
    expect(document.body.textContent).not.toContain(query)
  })

  it('treats a null target as unavailable without contacting the server', async () => {
    render(<ResearchConnectionResult scope={{ principal: scope.principal, workspace: ws }} target={null} workspace={ws} checking={false} canWrite />)
    expect(await screen.findByText('This research connection is unavailable or has expired.')).toBeVisible()
    expect(calls.filter(call => call.path.startsWith(RESEARCH))).toHaveLength(0)
  })

  it('refuses a response for another revision or id', async () => {
    detail(ready({ revision: 2 }, { revision: 2 }))
    page()
    expect(await screen.findByRole('button', { name: 'Check status' })).toBeVisible()
    expect(screen.queryByText(claim().text)).toBeNull()
  })

  it('shows progress while running, offers Stop only to someone who can write, and reuses the id to retry', async () => {
    const stops: Call[] = []
    research({
      detail: () => item({ phase: 'drafting' }),
      stop: (call, n) => {
        stops.push(call)
        if (n === 1) throw new TypeError('Dropped response')
        return Response.json(item({ status: 'stopping' }))
      },
    })
    page({ canWrite: false })
    expect(await screen.findByRole('list', { name: 'Progress' })).toHaveTextContent('Drafting the connection')
    expect(screen.queryByRole('button', { name: 'Stop research' })).toBeNull()
    cleanup()
    page()
    const stopButton = await screen.findByRole('button', { name: 'Stop research' })
    await act(async () => { fireEvent.click(stopButton) })
    expect(await screen.findByText('AVEN couldn’t confirm the stop request. Try stopping again, or check the status.')).toBeVisible()
    await act(async () => { fireEvent.click(screen.getByRole('button', { name: 'Try stopping again' })) })
    expect(stops).toHaveLength(2)
    expect(stops[0].path).toBe(`${RESEARCH}/${workId}/stop`)
    expect(stops[0].body).toEqual({ revision: 1, command_id: expect.stringMatching(uuid) })
    expect(stops[1].body).toStrictEqual(stops[0].body)
    expect(admissions()).toHaveLength(0)
  })

  it('names a stop that is not yet confirmed and never starts research itself', async () => {
    detail(item({ status: 'stopping' }))
    page()
    expect(await screen.findByText('AVEN is checking whether the running step has ended.')).toBeVisible()
    expect(screen.queryByRole('button', { name: 'Stop research' })).toBeNull()
    expect(calls.every(call => call.method === 'GET')).toBe(true)
  })

  it('explains a lifecycle reason it does not know generically', async () => {
    detail(item({ status: 'failed', reason: 'worker_lease_expired' }))
    page()
    expect(await screen.findByText('AVEN couldn’t finish this research. Start a new request if you still need it.')).toBeVisible()
  })
})

describe('keyboard use', () => {
  it('fills, reviews, starts and reaches the return link with Tab, Space and Enter alone', async () => {
    const user = userEvent.setup()
    research()
    render(<Host />)
    expect(document.activeElement).toBe(screen.getByRole('heading', { name: 'Find a research connection' }))
    await user.tab()
    expect(queryBox()).toHaveFocus()
    await user.keyboard(query)
    await user.tab()
    expect(goalBox()).toHaveFocus()
    await user.tab()
    expect(screen.getByRole('radio', { name: 'Overview' })).toHaveFocus()
    await user.keyboard('{ArrowRight}')
    expect(screen.getByRole('radio', { name: 'Methods' })).toBeChecked()
    await user.tab()
    expect(reviewButton()).toHaveFocus()
    await user.keyboard(' ')
    await screen.findByRole('region', { name: 'What will be shared' })
    expect(previews()[0].body).toMatchObject({ public_query: query, depth: 'methods' })
    expect(document.activeElement).toBe(screen.getByRole('heading', { name: 'What will be shared' }))
    await user.tab()
    expect(startButton()).toHaveFocus()
    await user.keyboard('{Enter}')
    await waitFor(() => expect(admissions()).toHaveLength(1))
    expect(admissions()[0].body).toMatchObject({ public_query: query, depth: 'methods' })
  })

  it('Enter in the search words reviews the request', async () => {
    const user = userEvent.setup()
    research()
    render(<Host />)
    await user.click(queryBox())
    await user.keyboard(query + '{Enter}')
    await screen.findByRole('region', { name: 'What will be shared' })
    expect(admissions()).toHaveLength(0)
  })

  it('reaches Back to your question with Tab and announces progress in a status region', async () => {
    const user = userEvent.setup()
    research({ detail: () => ready() })
    window.history.replaceState(null, '', researchConnectionHref(target, ws))
    render(<ResearchConnectionResult scope={{ principal: scope.principal, workspace: ws }} target={target} workspace={ws} checking={false} canWrite />)
    await screen.findByText(claim().text)
    await user.tab()
    expect(screen.getByRole('link', { name: 'Back to Inbox' })).toHaveFocus()
    await user.tab()
    expect(screen.getByRole('link', { name: 'Back to your question' })).toHaveFocus()
    expect(screen.getByRole('status')).toHaveTextContent('Ready to review')
  })
})

describe('opening and returning start no playback, microphone, speech or model call', () => {
  function probe() {
    const play = vi.spyOn(HTMLMediaElement.prototype, 'play').mockResolvedValue(undefined)
    const getUserMedia = vi.fn()
    const speak = vi.fn()
    Object.defineProperty(navigator, 'mediaDevices', { configurable: true, value: { getUserMedia } })
    Object.defineProperty(window, 'speechSynthesis', { configurable: true, value: { speak, cancel: vi.fn() } })
    return { play, getUserMedia, speak }
  }

  it.each(['chat', 'lesson', 'quiet', 'interactive'] as const)('opening a %s result reads it and does nothing else', async mode => {
    const audio = probe()
    research({ detail: () => ready({ origin: { ...origin, mode } }) })
    window.history.replaceState(null, '', researchConnectionHref(target, ws))
    render(<ResearchConnectionResult scope={{ principal: scope.principal, workspace: ws }} target={target} workspace={ws} checking={false} canWrite />)
    expect(await screen.findByText(claim().text)).toBeVisible()
    const back = screen.getByRole('link', { name: 'Back to your question' })
    expect(back).toHaveAttribute('href', researchReturnHref({ ...origin, mode }, ws))
    await act(async () => { await new Promise(resolve => setTimeout(resolve, 50)) })
    expect(audio.play).not.toHaveBeenCalled()
    expect(audio.getUserMedia).not.toHaveBeenCalled()
    expect(audio.speak).not.toHaveBeenCalled()
    expect(document.querySelectorAll('audio, video')).toHaveLength(0)
    const sent = calls.filter(call => call.path.startsWith('/api/') && call.path !== '/api/workspaces')
    // The only reads are the result itself and the workspace name shown beside the title.
    expect(sent.every(call => call.method === 'GET' && (call.path.startsWith(RESEARCH + '/') || call.path === '/api/settings/workspace/registrations'))).toBe(true)
    expect(sent.some(call => /voice|tts|stt|ask-hint|preview/.test(call.path))).toBe(false)
  })

  it('opening the review in Quiet or Interactive contacts only the owner’s own list', async () => {
    const audio = probe()
    research()
    render(<Host />)
    await act(async () => { await new Promise(resolve => setTimeout(resolve, 50)) })
    fireEvent.change(queryBox(), { target: { value: 'edit without sending' } })
    fireEvent.click(screen.getByRole('radio', { name: 'Methods' }))
    expect(calls.filter(call => call.method !== 'GET')).toHaveLength(0)
    expect(audio.play).not.toHaveBeenCalled()
    expect(audio.getUserMedia).not.toHaveBeenCalled()
    expect(audio.speak).not.toHaveBeenCalled()
  })
})

describe('the reply action', () => {
  const user = { id: 1, role: 'user' as const, content: 'teach me slope', parentMessageId: null }
  const reply = (id: number, parent: number, extra: object = {}) => ({
    id, role: 'assistant' as const, content: 'A line rises.', events: [], parentMessageId: parent, ...extra,
  })
  const divider = { id: 3, role: 'user' as const, content: 'Continue the lesson.', lessonContinue: true, parentMessageId: 2 }

  function list(messages: Parameters<typeof ChatMessageList>[0]['messages'], props: Partial<Parameters<typeof ChatMessageList>[0]> = {}) {
    const onFindResearch = vi.fn()
    const view = render(<ChatMessageList messages={messages} isStreaming={false} onCopyAssistantMessage={async () => undefined}
      onRegenerateMessage={() => undefined} onFindResearch={onFindResearch} {...props} />)
    return { ...view, onFindResearch }
  }

  it('appears on a settled reply in Chat and in the first Step by step stretch, and sends the reply id', () => {
    const { onFindResearch, container } = list([user, reply(2, 1)])
    const action = screen.getByRole('button', { name: 'Find a research connection' })
    expect(action).toHaveAttribute('data-research-action', 'reply')
    expect(container.querySelectorAll('[data-research-action]')).toHaveLength(1)
    fireEvent.click(action)
    expect(onFindResearch).toHaveBeenCalledExactlyOnceWith(2)
  })

  it('is hidden for a lesson Continue stretch, an unsettled or unsaved reply, or without the pilot', () => {
    list([user, reply(2, 1), divider, reply(4, 3)], { lessonMode: true })
    expect(screen.getAllByRole('button', { name: 'Find a research connection' })).toHaveLength(1)
    cleanup()
    list([user, reply(-5, 1)])
    expect(screen.queryByRole('button', { name: 'Find a research connection' })).toBeNull()
    cleanup()
    list([user, reply(2, 1, { events: [{ type: 'error', source: 'chat', stage: 'responding', content: 'boom', timestamp: 1, metadata: { turn_terminal: true } }] })])
    expect(screen.queryByRole('button', { name: 'Find a research connection' })).toBeNull()
    cleanup()
    list([user, reply(2, 1)], { isStreaming: true })
    expect(screen.queryByRole('button', { name: 'Find a research connection' })).toBeNull()
    cleanup()
    list([user, reply(2, 1)], { onFindResearch: undefined })
    expect(screen.queryByRole('button', { name: 'Find a research connection' })).toBeNull()
  })
})
