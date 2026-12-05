import React from 'react'
import { createInstance } from 'i18next'
import { I18nextProvider } from 'react-i18next'
import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import ResponsibilitiesRoute from '@/app/(workspace)/responsibilities/page'
import type {
  SchemaCommandEnvelope,
  SchemaCommandResult,
  SchemaHistoryEntry,
  SchemaResponsibilityDetail,
  SchemaResponsibilitySummary,
} from '@/contracts/generated/api'
import { updateRecoveryPrincipal } from '@/lib/recovery-principal'
import { stageResponsibilityDraft } from '@/lib/responsibility-draft'
import { listPending, remember } from '@/features/responsibilities/pending'
import en from '@/locales/en/app.json'
import zh from '@/locales/zh/app.json'
import de from '@/locales/de/app.json'
import pl from '@/locales/pl/app.json'
import fr from '@/locales/fr/app.json'
import uk from '@/locales/uk/app.json'
import contract from '../../spec/egm/persistent-personal-agent/implementation/slice_01_locale_contract.json'
import {
  availability,
  change,
  commandId,
  detail,
  epoch,
  owner,
  parentId,
  receipt,
  requestId,
  snapshot,
  stamp,
} from './fixtures/responsibilities'

const nativeAuth = vi.hoisted(() => ({
  enabled: true,
  authenticated: true,
  isAdmin: false,
  userId: 'alice',
  statusAvailable: true,
  loading: false,
  learningPolicy: null,
}))
const navigation = vi.hoisted(() => ({ push: vi.fn() }))
vi.mock('@/hooks/useAuthStatus', () => ({ useAuthStatus: () => nativeAuth }))
vi.mock('next/navigation', () => ({
  usePathname: () => '/responsibilities',
  useSearchParams: () => new URLSearchParams(window.location.search),
  useRouter: () => navigation,
}))
vi.mock('next/link', () => ({
  default: ({ prefetch, ...props }: React.ComponentProps<'a'> & { prefetch?: boolean }) => (
    <a {...props} data-prefetch={String(prefetch)} />
  ),
}))

// Typed wire fixtures exercise the real validators, API client, controller, and UI.
// A live socket is deliberately never opened unless the test requests it.
class Feed extends EventTarget {
  static all: Feed[] = []
  closed = false
  constructor(
    public url: string,
    public options: EventSourceInit
  ) {
    super()
    Feed.all.push(this)
  }
  close() {
    this.closed = true
  }
  open() {
    this.dispatchEvent(new Event('open'))
  }
  error() {
    this.dispatchEvent(new Event('error'))
  }
  changed(record: SchemaResponsibilitySummary) {
    const envelope = { ...change(record.last_seq), record }
    this.dispatchEvent(
      new MessageEvent('responsibility_changed', {
        data: JSON.stringify(envelope),
        lastEventId: envelope.cursor,
      })
    )
  }
}
const dictionaries: Record<string, Record<string, string>> = { en, zh, de, pl, fr, uk }
let language = createInstance()
const text = (key: keyof typeof en) => language.t(key)
function page() {
  return render(
    <I18nextProvider i18n={language}>
      <ResponsibilitiesRoute />
    </I18nextProvider>
  )
}
function history(reason: string, seq: number): SchemaHistoryEntry {
  return {
    actor_id: 'alice',
    command_id: commandId,
    committed_at: stamp,
    control_version: 1,
    from_state: 'accepted',
    to_state: 'waiting',
    reason,
    record_version: 2,
    scope_version: 1,
    transition_seq: seq,
  }
}
type Reply = 'applied' | 'rejected' | 'unknown'
function server(initial: SchemaResponsibilityDetail | null = null, reply: Reply = 'applied') {
  let current = initial
  let original: SchemaCommandResult | null = null
  const posts: SchemaCommandEnvelope[] = []
  const calls: { url: string; method: string }[] = []
  const fetch = vi.fn(async (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
    const url = String(input),
      method = init?.method ?? 'GET'
    calls.push({ url, method })
    expect(url).toContain('dt_workspace=ws_test')
    expect(init?.credentials).toBe('include')
    if (url.includes('/availability')) return Response.json(availability)
    expect(new Headers(init?.headers).get('X-Responsibility-Context')).toBe(owner.reviewedContext)
    if (url.includes('/snapshot'))
      return Response.json({
        ...snapshot(current?.record.last_seq ?? 0),
        records: current ? [current.record] : [],
      })
    if (method === 'POST') {
      const envelope: SchemaCommandEnvelope = JSON.parse(String(init?.body))
      posts.push(envelope)
      if (reply === 'unknown') return new Response('offline', { status: 503 })
      if (reply === 'rejected')
        return Response.json(
          {
            ...receipt(current?.record.last_seq ?? 1),
            command_id: envelope.command_id,
            operation: envelope.command.operation,
            outcome: 'rejected',
            reason: 'version_conflict',
            record: current?.record ?? null,
            scope_version: current?.scope.scope_version ?? null,
          } satisfies SchemaCommandResult,
          { status: 409 }
        )
      const command = envelope.command
      const previous = current
      const seq = (current?.record.last_seq ?? 0) + 1
      const scopeVersion =
        command.operation === 'revise'
          ? (previous?.scope.scope_version ?? 0) + 1
          : (previous?.scope.scope_version ?? 1)
      const state =
        command.operation === 'pause'
          ? 'paused'
          : command.operation === 'cancel'
            ? 'cancelled'
            : command.operation === 'revise' &&
                current?.record.state === 'paused' &&
                !command.resume_after_revision
              ? 'paused'
              : 'waiting'
      current = detail(seq)
      current = {
        ...current,
        record: {
          ...current.record,
          state,
          scope_version: scopeVersion,
          allowed_commands:
            state === 'cancelled'
              ? ['revise']
              : state === 'paused'
                ? ['resume', 'cancel', 'revise']
                : ['pause', 'cancel', 'revise'],
          title:
            'scope' in command
              ? command.scope.title
              : (initial?.scope.title ?? current.scope.title),
        },
        scope: {
          ...current.scope,
          ...('scope' in command ? command.scope : previous?.scope),
          scope_version: scopeVersion,
        },
        history: [history('tracking_accepted', 1), history('execution_unavailable', 2)],
      }
      return Response.json({
        ...receipt(seq),
        command_id: envelope.command_id,
        operation: command.operation,
        record: current.record,
        scope_version: current.scope.scope_version,
      } satisfies SchemaCommandResult)
    }
    if (url.includes('/commands/')) return original
      ? Response.json(original)
      : new Response('still offline', { status: 503 })
    if (url.includes('/inbox')) return Response.json({ read_only: false, items: [], has_more: false, next_after: null })
    if (url.includes('/responsibilities/' + parentId) && current) return Response.json(current)
    throw Error('Unexpected lifecycle request: ' + method + ' ' + url)
  })
  vi.stubGlobal('fetch', fetch)
  return {
    posts,
    calls,
    fetch,
    replace(value: SchemaResponsibilityDetail) {
      current = value
    },
    original(value: SchemaCommandResult) {
      original = value
    },
  }
}
async function selected(initial = detail(), reply: Reply = 'applied') {
  window.history.replaceState(
    null,
    '',
    '/responsibilities?responsibility=' + parentId + '&dt_workspace=ws_test'
  )
  const http = server(initial, reply)
  const view = page()
  await screen.findByRole('heading', { name: initial.scope.title })
  await waitFor(() => expect(Feed.all).toHaveLength(1))
  return { ...http, view }
}
function fillDraft() {
  for (const [key, value] of [
    ['responsibilities.titleLabel', '<img src=x onerror=alert(1)>'],
    ['responsibilities.outcomeLabel', 'Review the chapter'],
  ] as const)
    fireEvent.change(screen.getByLabelText(text(key)), { target: { value } })
  fireEvent.change(screen.getByLabelText(language.t('responsibilities.criterion', { number: 1 })), {
    target: { value: 'Summarize ideas' },
  })
  fireEvent.click(screen.getByRole('button', { name: text('responsibilities.addCriterion') }))
  fireEvent.change(screen.getByLabelText(language.t('responsibilities.criterion', { number: 2 })), {
    target: { value: 'Write questions' },
  })
}
beforeEach(async () => {
  sessionStorage.clear()
  navigation.push.mockReset()
  Feed.all = []
  vi.stubGlobal('EventSource', Feed)
  window.history.replaceState(null, '', '/responsibilities?dt_workspace=ws_test')
  updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: 'alice' })
  language = createInstance()
  await language.init({
    lng: 'en',
    fallbackLng: 'en',
    ns: ['app'],
    defaultNS: 'app',
    keySeparator: false,
    resources: Object.fromEntries(
      Object.entries(dictionaries).map(([locale, app]) => [locale, { app }])
    ),
    interpolation: { escapeValue: false },
    returnNull: false,
    returnEmptyString: false,
  })
})
afterEach(() => {
  cleanup()
  updateRecoveryPrincipal(null)
  vi.unstubAllGlobals()
  window.history.replaceState(null, '', '/')
})

it.each(Object.keys(dictionaries))(
  'ships every reviewed lifecycle key and placeholder in %s',
  locale => {
    const expected = Object.keys(contract.en)
    const additions = [
      'criteriaGroup', 'criterion', 'addCriterion', 'removeCriterion', 'draftAction', 'draftFromReply',
      'draftUnavailable', 'sourceConversation', 'replyReference', 'trackingOnly', 'trackingReviewDescription',
      'trackingWindow', 'checkingAcceptance', 'trackingAccepted', 'returnConversation', 'activityView',
      'outputsView', 'overviewView', 'toolsView', 'detailNavigation', 'outputsUnavailable', 'updatedAt',
      'ownerAccount', 'sourceNewConversation', 'submittingAcceptance', 'acceptanceUnknown',
      'openAccepted', 'openOriginalReceipt', 'originalReceiptConfirmed', 'checkingWorkspaceAccess',
      'accessCheckFailed', 'accessDeniedTitle', 'accessDeniedDescription',
      'sourceReadFailed', 'nextTrackingAction', 'legacyReceipt',
      'controlNoLongerAvailable', 'evaluationRuntimeRequired', 'evaluationToolsTitle',
      'evaluationToolsDescription', 'evaluationToolsEmpty', 'evaluationOutputsDescription', 'criteriaHint',
      ...['study', 'planning', 'usage', 'actions', 'routines', 'memory', 'computer'].flatMap(
        tool => ['tools.' + tool, 'tools.' + tool + 'Description']
      ),
    ].map(key => 'responsibilities.' + key)
    const entries = dictionaries[locale]
    expect(
      Object.keys(entries)
        .filter(key => key.startsWith('responsibilities.'))
        .sort()
    ).toEqual([...expected, ...additions].sort())
    for (const key of expected) {
      expect(entries[key].trim()).not.toBe('')
      expect(entries[key].match(/{{\w+}}/g) ?? []).toEqual(
        contract.en[key as keyof typeof contract.en].match(/{{\w+}}/g) ?? []
      )
      if (locale === 'en' || locale === 'zh') {
        // Keep the archived locale contract and name intentional copy updates.
        const revised: Record<string, { en: string; zh: string }> = {
          'responsibilities.connectionLost': {
            en: 'Live updates are disconnected. Saved information is still available.',
            zh: '实时更新已断开。仍可查看已保存的信息。',
          },
          'responsibilities.intro': {
            en: 'Save the outcomes you want to track and see what changed.',
            zh: '保存想要跟踪的目标，并查看后续变化。',
          },
          'responsibilities.emptyDescription': {
            en: 'Save an outcome and the checks that will tell you it is done.',
            zh: '保存目标，以及判断它是否完成的条件。',
          },
          'responsibilities.waitingExplanation': {
            en: 'Your outcome is saved for tracking. Automatic execution is unavailable, so work has not started.',
            zh: '目标已保存以便跟踪。自动执行不可用，因此工作尚未开始。',
          },
          'responsibilities.noExecution': {
            en: 'Automatic execution is unavailable for tracked outcomes.',
            zh: '跟踪中的目标无法自动执行。',
          },
        }
        const copy = revised[key]?.[locale] ?? contract[locale][key as keyof typeof contract.en]
        expect(entries[key]).toBe(copy)
      }
    }
    for (const key of additions) {
      expect(entries[key].trim()).not.toBe('')
      expect(entries[key].match(/{{\w+}}/g) ?? []).toEqual(dictionaries.en[key].match(/{{\w+}}/g) ?? [])
    }
  }
)

it.each(Object.keys(dictionaries))(
  'renders translated review and accessible names in %s with explicit tracking consent',
  async locale => {
    expect(dictionaries[locale]['responsibilities.formTitle']).toBeTypeOf('string')
    await language.changeLanguage(locale)
    const http = server()
    const view = page()
    const open = await screen.findByRole('button', {
      name: dictionaries[locale]['responsibilities.new'] ?? contract.en['responsibilities.new'],
    })
    await waitFor(() => expect(open).toBeEnabled())
    fireEvent.click(open)
    const dialog = screen.getByRole('dialog', {
      name: dictionaries[locale]['responsibilities.formTitle'],
    })
    expect(
      within(dialog).getByText(dictionaries[locale]['responsibilities.trackingOnly'])
    ).toBeVisible()
    expect(
      within(dialog).getByText(dictionaries[locale]['responsibilities.trackingReviewDescription'])
    ).toBeVisible()
    expect(
      within(dialog).getByRole('button', { name: dictionaries[locale]['responsibilities.accept'] })
    ).toBeDisabled()
    fillDraft()
    expect(http.posts).toHaveLength(0)
    fireEvent.click(
      within(dialog).getByRole('button', { name: dictionaries[locale]['responsibilities.accept'] })
    )
    await waitFor(() => expect(http.posts).toHaveLength(1))
    expect(http.posts[0].command).toMatchObject({
      operation: 'admit',
      accept_tracking: true,
      scope: {
        execution_policy: 'tracking_only',
        outcome: 'Review the chapter',
        completion_criteria: ['Summarize ideas', 'Write questions'],
      },
    })
    await screen.findByText(text('responsibilities.waitingExecutorUnavailable'))
    expect(screen.queryByRole('dialog')).toBeNull()
    expect(document.querySelector('img')).toBeNull()
    expect(
      screen.getByRole('link', {
        name: language.t('responsibilities.openDetail', { title: '<img src=x onerror=alert(1)>' }),
      })
    ).toHaveAttribute('href', expect.stringContaining('dt_workspace=ws_test'))
    expect(navigation.push).toHaveBeenCalledWith(
      '/responsibilities?responsibility=' + parentId + '&dt_workspace=ws_test'
    )
    view.unmount()
    expect(Feed.all.every(feed => feed.closed)).toBe(true)
  }
)

it('opens an explicit Coworker reference without a write or persisted draft and accepts only reviewed fields', async () => {
  window.history.replaceState(null, '', '/chat/session_a?dt_workspace=ws_test')
  const href = stageResponsibilityDraft(
    { principal: owner.principal, workspace: owner.workspace, proof: owner.reviewedContext! },
    { sessionId: 'session_a', title: 'A reading conversation', reply: 'The selected coworker reply' },
  )!
  window.history.replaceState(null, '', href)
  const http = server()
  const view = page()
  const dialog = await screen.findByRole('dialog', { name: text('responsibilities.formTitle') })
  expect(window.location.search).toBe('?dt_workspace=ws_test')
  expect(within(dialog).getByText('Owner account alice')).toBeVisible()
  expect(
    within(dialog).getByText(text('responsibilities.trackingOnly')).compareDocumentPosition(
      within(dialog).getByLabelText(text('responsibilities.titleLabel'))
    ) & Node.DOCUMENT_POSITION_FOLLOWING
  ).toBeTruthy()
  expect(within(dialog).getByText('The selected coworker reply')).toBeInTheDocument()
  expect(within(dialog).getByLabelText(text('responsibilities.outcomeLabel'))).toHaveValue('')
  expect(http.posts).toHaveLength(0)
  expect(JSON.stringify(sessionStorage)).not.toContain('The selected coworker reply')
  fillDraft()
  fireEvent.click(within(dialog).getByRole('button', { name: text('responsibilities.accept') }))
  await waitFor(() => expect(navigation.push).toHaveBeenCalledWith(
    '/responsibilities?responsibility=' + parentId + '&view=overview&dt_workspace=ws_test',
  ))
  expect(http.posts).toHaveLength(1)
  expect(JSON.stringify(http.posts)).not.toContain('The selected coworker reply')
  expect(JSON.stringify(sessionStorage)).not.toContain('A reading conversation')
  expect(screen.queryByRole('dialog')).toBeNull()
  view.unmount()
})

it('names an untitled new Coworker conversation in its blank review', async () => {
  window.history.replaceState(null, '', '/chat?dt_workspace=ws_test')
  const href = stageResponsibilityDraft(
    { principal: owner.principal, workspace: owner.workspace, proof: owner.reviewedContext! },
    { sessionId: null },
  )!
  window.history.replaceState(null, '', href)
  const http = server()
  page()
  const dialog = await screen.findByRole('dialog', { name: text('responsibilities.formTitle') })
  expect(within(dialog).getByText('New conversation (no title)')).toBeVisible()
  expect(within(dialog).getByRole('textbox', { name: text('responsibilities.outcomeLabel') })).toHaveValue('')
  expect(http.posts).toHaveLength(0)
})

it('discards an open draft on same-route navigation and never restores its text', async () => {
  const http = server()
  const view = page()
  const open = await screen.findByRole('button', { name: text('responsibilities.new') })
  await waitFor(() => expect(open).toBeEnabled())
  fireEvent.click(open)
  fireEvent.change(screen.getByLabelText(text('responsibilities.titleLabel')), { target: { value: 'Private draft title' } })
  const navigate = (href: string) => {
    window.history.replaceState(null, '', href)
    view.rerender(<I18nextProvider i18n={language}><ResponsibilitiesRoute /></I18nextProvider>)
  }
  navigate('/responsibilities?view=inbox&dt_workspace=ws_test')
  expect(screen.queryByRole('dialog')).toBeNull()
  navigate('/responsibilities?dt_workspace=ws_test')
  expect(screen.queryByRole('dialog')).toBeNull()
  expect(http.posts).toHaveLength(0)
})

it('links a recovered admission to the canonical parent without submitting again', async () => {
  const saved = detail().scope
  remember(owner, {
    protocol_version: '1.0',
    command_id: commandId,
    command: {
      operation: 'admit',
      request_id: requestId,
      accept_tracking: true,
      scope: { title: saved.title, outcome: saved.outcome, completion_criteria: saved.completion_criteria, execution_policy: 'tracking_only' },
    },
  }, epoch)
  const http = server(detail())
  http.original(receipt())
  page()
  const link = await screen.findByRole('link', { name: 'Open accepted responsibility' })
  expect(link).toHaveAttribute('href', '/responsibilities?responsibility=' + parentId + '&view=overview&dt_workspace=ws_test')
  expect(http.calls.filter(call => call.url.includes('/commands/')).map(call => call.url)).toEqual([
    '/api/responsibilities/v1/commands/' + commandId + '?dt_workspace=ws_test',
  ])
  expect(http.posts).toHaveLength(0)
  expect(listPending(owner, epoch)).toHaveLength(0)
})

it('rechecks the exact source conversation before returning from the accepted parent', async () => {
  window.history.replaceState(null, '', '/chat/session_a?dt_workspace=ws_test')
  const href = stageResponsibilityDraft(
    { principal: owner.principal, workspace: owner.workspace, proof: owner.reviewedContext! },
    { sessionId: 'session_a', title: 'Reading conversation' },
  )!
  window.history.replaceState(null, '', href)
  const http = server()
  const original = http.fetch.getMockImplementation()!
  let sessionWorkspace = 'moved_workspace'
  let waitForNextSessionRead: Promise<void> | undefined
  const conversationReads: string[] = []
  http.fetch.mockImplementation(async (input, init) => {
    const url = String(input)
    if (url.includes('/api/sessions/session_a')) {
      conversationReads.push(url)
      expect(init?.method ?? 'GET').toBe('GET')
      await waitForNextSessionRead
      return Response.json({ session_id: 'session_a', content_workspace_id: sessionWorkspace })
    }
    return original(input, init)
  })
  const view = page()
  const dialog = await screen.findByRole('dialog', { name: text('responsibilities.formTitle') })
  fillDraft()
  fireEvent.click(within(dialog).getByRole('button', { name: text('responsibilities.accept') }))
  const detailPath = '/responsibilities?responsibility=' + parentId + '&view=overview&dt_workspace=ws_test'
  await waitFor(() => expect(navigation.push).toHaveBeenCalledWith(detailPath))
  window.history.replaceState(null, '', detailPath)
  view.rerender(<I18nextProvider i18n={language}><ResponsibilitiesRoute /></I18nextProvider>)
  const source = await screen.findByRole('link', { name: text('responsibilities.returnConversation') })
  fireEvent.click(source)
  expect(await screen.findByText(text('responsibilities.sourceReadFailed'))).toBeVisible()
  expect(navigation.push).not.toHaveBeenCalledWith('/chat/session_a?dt_workspace=ws_test')
  sessionWorkspace = 'ws_test'
  let completeSessionRead!: () => void
  waitForNextSessionRead = new Promise<void>(resolve => { completeSessionRead = resolve })
  fireEvent.click(source)
  await waitFor(() => expect(conversationReads).toHaveLength(2))
  window.history.replaceState(null, '', detailPath.replace('view=overview', 'view=activity'))
  view.rerender(<I18nextProvider i18n={language}><ResponsibilitiesRoute /></I18nextProvider>)
  completeSessionRead()
  await waitFor(() => expect(navigation.push).toHaveBeenCalledWith('/chat/session_a?dt_workspace=ws_test'))
  expect(conversationReads.map(url => new URL(url, window.location.origin).searchParams.get('dt_workspace'))).toEqual(['ws_test', 'ws_test'])
  expect(http.posts).toHaveLength(1)
})

it('checks a settled original admission receipt from canonical activity history', async () => {
  window.history.replaceState(null, '', '/responsibilities?responsibility=' + parentId + '&view=activity&dt_workspace=ws_test')
  const http = server({ ...detail(), history: [history('tracking_accepted', 1)] })
  http.original({ ...receipt(), transition_ids: [1] })
  page()
  const check = await screen.findByRole('button', { name: 'Open original receipt' })
  expect(http.calls.some(call => call.url.includes('/commands/'))).toBe(false)
  fireEvent.click(check)
  expect(await screen.findByText(commandId)).toBeVisible()
  expect(http.calls.filter(call => call.url.includes('/commands/'))).toHaveLength(1)
  expect(http.posts).toHaveLength(0)
})

it('restores the list row and scroll only after a fresh scoped snapshot on return', async () => {
  const initial = detail()
  const http = server(initial)
  const view = page()
  const name = language.t('responsibilities.openDetail', { title: initial.scope.title })
  const row = await screen.findByRole('link', { name })
  const scroller = row.closest<HTMLElement>('[data-feature-page]')!
  scroller.scrollTop = 80
  const navigate = (href: string) => {
    window.history.replaceState(null, '', href)
    view.rerender(<I18nextProvider i18n={language}><ResponsibilitiesRoute /></I18nextProvider>)
  }
  // The route is committed below, as in the existing test router.
  document.addEventListener('click', event => event.preventDefault(), { once: true })
  fireEvent.click(row)
  navigate(row.getAttribute('href')!)
  await screen.findByRole('heading', { name: initial.scope.title })
  const savedFetch = http.fetch.getMockImplementation()!
  let release!: () => void
  const held = new Promise<void>(resolve => { release = resolve })
  const snapshotsBefore = http.calls.filter(call => call.url.includes('/snapshot')).length
  http.fetch.mockImplementation(async (input, init) => {
    if (String(input).includes('/snapshot')) await held
    return savedFetch(input, init)
  })
  scroller.scrollTop = 0
  navigate('/responsibilities?dt_workspace=ws_test')
  expect(screen.getByRole('link', { name })).not.toHaveFocus()
  expect(scroller.scrollTop).toBe(0)
  release()
  await waitFor(() => expect(screen.getByRole('link', { name })).toHaveFocus())
  expect(scroller.scrollTop).toBe(80)
  expect(http.calls.filter(call => call.url.includes('/snapshot'))).toHaveLength(snapshotsBefore + 1)
})

it('distinguishes submitting, checking and an unresolved original acceptance', async () => {
  const http = server(null, 'unknown')
  const standard = http.fetch.getMockImplementation()!
  let finishSubmit!: () => void
  let finishLookup!: () => void
  const submitting = new Promise<void>(resolve => { finishSubmit = resolve })
  const checking = new Promise<void>(resolve => { finishLookup = resolve })
  http.fetch.mockImplementation(async (input, init) => {
    if (init?.method === 'POST') await submitting
    if (String(input).includes('/commands/')) await checking
    return standard(input, init)
  })
  page()
  const open = await screen.findByRole('button', { name: text('responsibilities.new') })
  await waitFor(() => expect(open).toBeEnabled())
  fireEvent.click(open)
  const dialog = screen.getByRole('dialog')
  fillDraft()
  const accept = within(dialog).getByRole('button', { name: text('responsibilities.accept') })
  fireEvent.click(accept)
  expect(within(dialog).getByText('Submitting acceptance')).toBeVisible()
  expect(accept).toBeDisabled()
  finishSubmit()
  expect(await within(dialog).findByText('Checking acceptance')).toBeVisible()
  finishLookup()
  expect(await within(dialog).findByText('Acceptance receipt still unknown')).toBeVisible()
  expect(accept).toBeDisabled()
  expect(http.posts).toHaveLength(1)
  expect(listPending(owner, epoch)[0].command_id).toBe(http.posts[0].command_id)
})

it('renders the waiting blocker, immutable accepted scope, version labels, and distinct history entries', async () => {
  const reasons = [
    'tracking_accepted',
    'execution_unavailable',
    'paused',
    'resumed',
    'cancelled',
    'scope_revised',
    'scope_reopened',
  ]
  const initial = {
    ...detail(),
    history: reasons.map((reason, index) => history(reason, index + 1)),
  }
  const h = await selected(initial)
  expect(screen.getByText(text('responsibilities.waitingExplanation'))).toBeVisible()
  expect(screen.getByText(initial.scope.outcome)).toBeVisible()
  expect(screen.getByText(initial.scope.completion_criteria[0])).toBeVisible()
  expect(screen.getByText('Record version 2 · Scope version 1')).toBeVisible()
  expect(screen.getByRole('link', { name: text('responsibilities.overviewView') })).toHaveAttribute('aria-current', 'page')
  expect(screen.queryByRole('heading', { name: text('responsibilities.history') })).toBeNull()
  expect(h.calls.some(({ url }) => /\/(?:handoff|accounting|effects|u2)(?:\/|\?|$)/.test(url))).toBe(false)
  const activity = screen.getByRole('link', { name: text('responsibilities.activityView') }).getAttribute('href')!
  window.history.replaceState(null, '', activity)
  h.view.rerender(<I18nextProvider i18n={language}><ResponsibilitiesRoute /></I18nextProvider>)
  const events = screen
    .getByRole('heading', { name: text('responsibilities.history') })
    .closest('section')!
  expect(within(events).getByText(text('responsibilities.accepted'))).toBeVisible()
  expect(
    within(events).getByText(text('responsibilities.waitingExecutorUnavailable'))
  ).toBeVisible()
  for (const key of ['paused', 'resume', 'cancelled', 'revise', 'reopenCancelled'])
    expect(within(events).getByText(language.t('responsibilities.' + key))).toBeVisible()
  expect(screen.queryByRole('button', { name: /complete|running|execute/i })).toBeNull()
  expect(h.posts).toHaveLength(0)
})

it('closes the current work tool without discarding its workspace or pinned action', async () => {
  const h = await selected(detail())
  const url = new URL(window.location.href)
  url.searchParams.set('view', 'tools')
  url.searchParams.set('intent', commandId)
  window.history.replaceState(null, '', url)
  const renderCurrent = () => act(async () => {
    h.view.rerender(<I18nextProvider i18n={language}><ResponsibilitiesRoute /></I18nextProvider>)
  })
  await renderCurrent()
  const actions = screen.getByText(text('responsibilities.tools.actions'), { selector: 'summary span[id]' }).closest('summary')!
  expect(actions.parentElement).toHaveAttribute('open')
  fireEvent.click(actions)
  await renderCurrent()
  expect(actions.parentElement).not.toHaveAttribute('open')
  expect(new URLSearchParams(window.location.search).get('intent')).toBe(commandId)
  expect(new URLSearchParams(window.location.search).get('dt_workspace')).toBe('ws_test')
  fireEvent.click(actions)
  await renderCurrent()
  expect(actions.parentElement).toHaveAttribute('open')
  expect(h.posts).toHaveLength(0)
})

it('shows the latest accepted scope beside the retained revision and requires deliberate version rebinding', async () => {
  const h = await selected(detail(), 'rejected')
  fireEvent.click(screen.getByRole('button', { name: text('responsibilities.revise') }))
  fillDraft()
  fireEvent.click(screen.getByRole('button', { name: text('responsibilities.saveRevision') }))
  const dialog = screen.getByRole('dialog')
  await within(dialog).findByText(text('responsibilities.versionConflict'))
  const latest: SchemaResponsibilityDetail = {
    ...detail(2),
    scope: {
      ...detail(2).scope,
      title: 'New accepted scope',
      outcome: 'New accepted outcome',
      completion_criteria: ['New accepted criterion'],
    },
    record: { ...detail(2).record, title: 'New accepted scope' },
  }
  h.replace(latest)
  act(() => Feed.all.at(-1)!.changed(latest.record))
  const comparison = await within(dialog).findByRole('region', {
    name: text('responsibilities.currentScope'),
  })
  for (const content of ['New accepted scope', 'New accepted outcome', 'New accepted criterion'])
    expect(within(comparison).getByText(content)).toBeVisible()
  expect(screen.getByLabelText(text('responsibilities.titleLabel'))).toHaveValue(
    '<img src=x onerror=alert(1)>'
  )
  const save = within(dialog).getByRole('button', { name: text('responsibilities.saveRevision') })
  expect(save).toBeDisabled()
  fireEvent.click(within(dialog).getByRole('button', { name: text('responsibilities.refresh') }))
  expect(h.posts).toHaveLength(1)
  await waitFor(() => expect(save).toBeEnabled())
  fireEvent.click(save)
  await waitFor(() => expect(h.posts).toHaveLength(2))
  expect(h.posts[1].command).toMatchObject({
    operation: 'revise',
    expected_record_version: 3,
    expected_scope_version: 2,
    expected_control_version: 2,
    scope: {
      title: '<img src=x onerror=alert(1)>',
      completion_criteria: ['Summarize ideas', 'Write questions'],
    },
  })
})

it.each(['pause', 'resume', 'cancel'] as const)(
  'confirms %s with the currently reviewed version tuple and one stable identity',
  async operation => {
    const initial = detail()
    const record: SchemaResponsibilitySummary = {
      ...initial.record,
      state: operation === 'resume' ? 'paused' : 'waiting',
      allowed_commands: [operation, 'revise'],
    }
    const h = await selected({ ...initial, record })
    fireEvent.click(
      screen.getByRole('button', { name: language.t('responsibilities.' + operation) })
    )
    const dialog = screen.getByRole('dialog', {
      name: language.t('responsibilities.' + operation + 'Title'),
    })
    expect(h.posts).toHaveLength(0)
    expect(within(dialog).getByText('Record version 2 · Scope version 1')).toBeVisible()
    if (operation === 'resume')
      expect(within(dialog).getByText(text('responsibilities.resumeExplanation'))).toBeVisible()
    fireEvent.click(
      within(dialog).getByRole('button', { name: language.t('responsibilities.' + operation) })
    )
    await waitFor(() => expect(h.posts).toHaveLength(1))
    expect(h.posts[0].command).toEqual({
      operation,
      responsibility_id: parentId,
      expected_record_version: 2,
      expected_scope_version: 1,
      expected_control_version: 1,
    })
    expect(h.posts[0].command_id).toMatch(/^[0-9a-f-]{36}$/)
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  }
)

it('requires a new confirmation after a concurrent version change and does not send an outdated control', async () => {
  const h = await selected()
  fireEvent.click(screen.getByRole('button', { name: text('responsibilities.pause') }))
  const latest = detail(2)
  h.replace(latest)
  act(() => Feed.all[0].changed(latest.record))
  const dialog = screen.getByRole('dialog')
  await waitFor(() =>
    expect(
      within(dialog).getByRole('button', { name: text('responsibilities.pause') })
    ).toBeDisabled()
  )
  expect(within(dialog).getByText(text('responsibilities.versionConflict'))).toBeVisible()
  fireEvent.click(within(dialog).getByRole('button', { name: text('responsibilities.pause') }))
  expect(h.posts).toHaveLength(0)
  fireEvent.click(await within(dialog).findByRole('button', { name: text('responsibilities.refresh') }))
  expect(h.posts).toHaveLength(0)
  expect(within(dialog).getByText('Record version 3 · Scope version 2')).toBeVisible()
  fireEvent.click(within(dialog).getByRole('button', { name: text('responsibilities.pause') }))
  await waitFor(() => expect(h.posts).toHaveLength(1))
  expect(h.posts[0].command).toMatchObject({ expected_record_version: 3, expected_scope_version: 2, expected_control_version: 2 })
})

it('opens a fresh status confirmation after a previous version conflict', async () => {
  const h = await selected(detail(), 'rejected')
  const pause = () => screen.getByRole('button', { name: text('responsibilities.pause') })
  fireEvent.click(pause())
  const first = screen.getByRole('dialog')
  fireEvent.click(within(first).getByRole('button', { name: text('responsibilities.pause') }))
  await within(first).findByText(text('responsibilities.versionConflict'))
  const latest = detail(2)
  h.replace(latest)
  act(() => Feed.all.at(-1)!.changed(latest.record))
  await waitFor(() => expect(screen.getByRole('region', { name: text('responsibilities.currentScope') }))
    .toHaveTextContent('Record version 3 · Scope version 2'))
  fireEvent.click(within(first).getAllByRole('button', { name: text('responsibilities.close') }).at(-1)!)
  await waitFor(() => expect(pause()).toBeEnabled())
  fireEvent.click(pause())
  const next = screen.getByRole('dialog')
  expect(within(next).getByText('Record version 3 · Scope version 2')).toBeVisible()
  expect(within(next).getByRole('button', { name: text('responsibilities.pause') })).toBeEnabled()
  expect(h.posts).toHaveLength(1)
})

it.each([false, true])(
  'paused scope revision preserves pause unless separately reviewed resume is %s',
  async resume => {
    const initial = detail()
    const h = await selected({
      ...initial,
      record: {
        ...initial.record,
        state: 'paused',
        allowed_commands: ['resume', 'cancel', 'revise'],
      },
    })
    fireEvent.click(screen.getByRole('button', { name: text('responsibilities.revise') }))
    const choice = screen.getByRole('checkbox', {
      name: text('responsibilities.resumeAfterRevision'),
    })
    expect(choice).not.toBeChecked()
    expect(
      screen.queryByRole('checkbox', { name: text('responsibilities.reopenCancelled') })
    ).toBeNull()
    if (resume) fireEvent.click(choice)
    fireEvent.click(screen.getByRole('button', { name: text('responsibilities.saveRevision') }))
    await waitFor(() => expect(h.posts).toHaveLength(1))
    expect(h.posts[0].command).toMatchObject({
      operation: 'revise',
      resume_after_revision: resume,
      reopen_cancelled: false,
      expected_record_version: 2,
      expected_scope_version: 1,
      expected_control_version: 1,
    })
  }
)

it('cancelled scope stays closed until explicit reviewed reopening is checked', async () => {
  const initial = detail()
  const h = await selected({
    ...initial,
    record: { ...initial.record, state: 'cancelled', allowed_commands: ['revise'] },
  })
  expect(screen.queryByRole('button', { name: text('responsibilities.resume') })).toBeNull()
  fireEvent.click(screen.getByRole('button', { name: text('responsibilities.revise') }))
  const reopen = screen.getByRole('checkbox', { name: text('responsibilities.reopenCancelled') })
  const save = screen.getByRole('button', { name: text('responsibilities.saveRevision') })
  expect(reopen).not.toBeChecked()
  expect(save).toBeDisabled()
  fireEvent.click(save)
  expect(h.posts).toHaveLength(0)
  fireEvent.click(reopen)
  fireEvent.click(save)
  await waitFor(() => expect(h.posts).toHaveLength(1))
  expect(h.posts[0].command).toMatchObject({
    operation: 'revise',
    reopen_cancelled: true,
    resume_after_revision: false,
  })
})

it.each(['rejected', 'unknown'] as const)(
  'keeps the editable revision draft on %s delivery without automatic resubmission',
  async reply => {
    const h = await selected(detail(), reply)
    fireEvent.click(screen.getByRole('button', { name: text('responsibilities.revise') }))
    fillDraft()
    fireEvent.click(screen.getByRole('button', { name: text('responsibilities.saveRevision') }))
    const message =
      reply === 'rejected' ? 'responsibilities.versionConflict' : 'responsibilities.deliveryUnknown'
    const dialog = screen.getByRole('dialog')
    await within(dialog).findByText(text(message))
    expect(screen.getByLabelText(text('responsibilities.titleLabel'))).toHaveValue(
      '<img src=x onerror=alert(1)>'
    )
    expect(
      screen.getByLabelText(language.t('responsibilities.criterion', { number: 1 }))
    ).toHaveValue('Summarize ideas')
    expect(h.posts).toHaveLength(1)
    if (reply === 'unknown') {
      expect(listPending(owner, epoch)).toHaveLength(1)
      expect(
        within(dialog).getByRole('button', { name: text('responsibilities.saveRevision') })
      ).toBeDisabled()
      fireEvent.click(
        within(dialog).getByRole('button', { name: text('responsibilities.checkReceipt') })
      )
      await waitFor(() =>
        expect(
          h.calls.filter(call => call.url.includes('/commands/')).length
        ).toBeGreaterThanOrEqual(2)
      )
      expect(
        h.calls
          .filter(call => call.url.includes('/commands/'))
          .every(call => call.url.includes(h.posts[0].command_id))
      ).toBe(true)
      expect(h.posts).toHaveLength(1)
    } else expect(listPending(owner, epoch)).toEqual([])
  }
)

it.each(['disabled', 'unknown', 'unverified'] as const)(
  'suppresses lifecycle data, commands and feed when availability is %s',
  async mode => {
    if (mode === 'unverified') updateRecoveryPrincipal(null)
    const fetch = vi.fn(async (_input: RequestInfo | URL): Promise<Response> => {
      if (mode === 'unknown') throw Error('availability offline')
      return Response.json({
        ...availability,
        available: false,
        enabled: false,
        reason: 'disabled',
      })
    })
    vi.stubGlobal('fetch', fetch)
    page()
    await screen.findByRole('heading', { name: mode === 'unknown' ? 'Could not check access' : text('responsibilities.unavailableTitle') })
    expect(
      screen.getByText(
        text(
          mode === 'unknown'
            ? 'responsibilities.availabilityUnknown'
            : 'responsibilities.unavailableDescription'
        )
      )
    ).toBeVisible()
    expect(screen.getByRole('button', { name: text('responsibilities.retryRead') })).toBeEnabled()
    expect(screen.queryByRole('button', { name: text('responsibilities.new') })).toBeNull()
    expect(fetch.mock.calls.every(([input]) => String(input).includes('/availability'))).toBe(true)
    expect(fetch).toHaveBeenCalledTimes(mode === 'unverified' ? 0 : 1)
    expect(Feed.all).toHaveLength(0)
  }
)

it('keeps an exhausted native availability busy response distinct from confirmed unavailability', async () => {
  const fetch = vi.fn(async () => Response.json({
    ...availability,
    available: false,
    tracking_supported: false,
    reason: 'queue_expired',
  }))
  vi.stubGlobal('fetch', fetch)
  page()
  await screen.findByRole('heading', { name: 'Could not check access' })
  expect(screen.queryByRole('heading', { name: text('responsibilities.unavailableTitle') })).toBeNull()
  expect(screen.getByRole('button', { name: text('responsibilities.retryRead') })).toBeEnabled()
  expect(fetch).toHaveBeenCalledTimes(3)
  expect(Feed.all).toHaveLength(0)
})

it('explains a missing evaluation clock without offering a tracking action', async () => {
  const http = server()
  http.fetch.mockImplementation(async () => Response.json({
    ...availability, available: false, reason: 'occurrence_clock_unavailable',
  }))
  page()
  expect(await screen.findByText(text('responsibilities.evaluationRuntimeRequired'))).toBeVisible()
  expect(screen.queryByRole('button', { name: text('responsibilities.new') })).toBeNull()
  expect(http.posts).toHaveLength(0)
})

it.each([1, 20])('preserves every criterion on a title-only revision of %i items', async count => {
  const initial = detail()
  const criteria = Array.from({ length: count }, (_, i) =>
    i === 0 ? '\u001cRead α\nExplain 🪴\u001f' : 'Item ' + i
  )
  const h = await selected({
    ...initial,
    scope: { ...initial.scope, completion_criteria: criteria },
  })
  fireEvent.click(screen.getByRole('button', { name: text('responsibilities.revise') }))
  criteria.forEach((value, i) => {
    expect(
      screen.getByLabelText(language.t('responsibilities.criterion', { number: i + 1 }))
    ).toHaveValue(value)
  })
  fireEvent.change(screen.getByLabelText(text('responsibilities.titleLabel')), {
    target: { value: 'Only the title changed' },
  })
  const save = screen.getByRole('button', { name: text('responsibilities.saveRevision') })
  expect(save).toBeEnabled()
  fireEvent.click(save)
  await waitFor(() => expect(h.posts).toHaveLength(1))
  expect(h.posts[0].command).toMatchObject({ scope: { completion_criteria: criteria } })
})

it('edits an individual criterion and removes only that item at the array bounds', async () => {
  const initial = detail()
  const first = Array.from({ length: 20 }, (_, i) => 'Criterion ' + i)
  const h = await selected({ ...initial, scope: { ...initial.scope, completion_criteria: first } })
  fireEvent.click(screen.getByRole('button', { name: text('responsibilities.revise') }))
  const add = screen.getByRole('button', { name: text('responsibilities.addCriterion') })
  expect(add).toBeDisabled()
  fireEvent.click(
    screen.getByRole('button', {
      name: language.t('responsibilities.removeCriterion', { number: 2 }),
    })
  )
  expect(add).toBeEnabled()
  fireEvent.click(add)
  const last = screen.getByLabelText(language.t('responsibilities.criterion', { number: 20 }))
  const save = screen.getByRole('button', { name: text('responsibilities.saveRevision') })
  expect(save).toBeDisabled()
  fireEvent.change(last, { target: { value: '🌱'.repeat(1001) } })
  expect(save).toBeDisabled()
  fireEvent.change(last, { target: { value: '🌱'.repeat(1000) } })
  expect(save).toBeEnabled()
  expect(h.posts).toHaveLength(0)
  fireEvent.click(save)
  await waitFor(() => expect(h.posts).toHaveLength(1))
  expect(h.posts[0].command).toMatchObject({
    scope: { completion_criteria: [first[0], ...first.slice(2), '🌱'.repeat(1000)] },
  })
})

it('closes a reviewed draft on account mismatch before a local account notification', async () => {
  window.history.replaceState(null, '', '/responsibilities')
  const emptyAvailability = { ...availability, workspace_id: '' }
  const observed: string[] = []
  let sessionAccount = 'alice'
  const fetch = vi.fn(async (path: string, init: RequestInit) => {
    if (path.includes('/availability')) return Response.json(emptyAvailability)
    const condition = new Headers(init.headers).get('X-Responsibility-Context')!
    const binding = JSON.parse(atob(condition.replaceAll('-', '+').replaceAll('_', '/')))
    expect(binding).toEqual([1, 'alice', '', availability.instance_id, availability.store_epoch])
    if (path.includes('/snapshot')) {
      const cut = snapshot(0)
      const cursor = btoa(
        JSON.stringify({
          account_id: 'alice',
          seq: 0,
          store_epoch: cut.store_epoch,
          v: 1,
          workspace_id: '',
        })
      )
        .replaceAll('+', '-')
        .replaceAll('/', '_')
        .replace(/=+$/, '')
      return Response.json({ ...cut, cursor })
    }
    if (init.method === 'POST') {
      observed.push(sessionAccount)
      return Response.json(
        {
          protocol_version: '1.0',
          error: {
            outcome: 'not_applied',
            code: 'scope_denied',
            message: 'Scope denied.',
          },
        },
        { status: 403 }
      )
    }
    throw Error('Unexpected request')
  })
  vi.stubGlobal('fetch', fetch)
  page()
  const open = await screen.findByRole('button', { name: text('responsibilities.new') })
  await waitFor(() => expect(open).toBeEnabled())
  fireEvent.click(open)
  fillDraft()
  sessionAccount = 'bob'
  fireEvent.click(screen.getByRole('button', { name: text('responsibilities.accept') }))
  await screen.findByRole('heading', { name: text('responsibilities.accessDeniedTitle') })
  expect(observed).toEqual(['bob'])
  expect(screen.queryByRole('dialog')).toBeNull()
  expect(listPending({ ...owner, workspace: '' }, epoch)).toEqual([])
})
