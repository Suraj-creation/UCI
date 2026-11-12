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
import { listPending } from '@/features/responsibilities/pending'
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
  owner,
  parentId,
  receipt,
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
const text = (key: keyof typeof contract.en) => language.t(key)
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
  const posts: SchemaCommandEnvelope[] = []
  const calls: { url: string; method: string }[] = []
  const fetch = vi.fn(async (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
    const url = String(input),
      method = init?.method ?? 'GET'
    calls.push({ url, method })
    expect(url).toContain('dt_workspace=ws_test')
    expect(init?.credentials).toBe('include')
    if (url.includes('/availability')) return Response.json(availability)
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
    if (url.includes('/commands/')) return new Response('still offline', { status: 503 })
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
    ['responsibilities.criteriaLabel', 'Summarize ideas\nWrite questions'],
  ] as const)
    fireEvent.change(screen.getByLabelText(text(key)), { target: { value } })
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
    const expected = Object.keys(contract.en).sort()
    const entries = dictionaries[locale]
    expect(
      Object.keys(entries)
        .filter(key => key.startsWith('responsibilities.'))
        .sort()
    ).toEqual(expected)
    for (const key of expected) {
      expect(entries[key].trim()).not.toBe('')
      expect(entries[key].match(/{{\w+}}/g) ?? []).toEqual(
        contract.en[key as keyof typeof contract.en].match(/{{\w+}}/g) ?? []
      )
      if (locale === 'en' || locale === 'zh')
        expect(entries[key]).toBe(contract[locale][key as keyof typeof contract.en])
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
      within(dialog).getByText(dictionaries[locale]['responsibilities.noExecution'])
    ).toBeVisible()
    expect(
      within(dialog).getByText(dictionaries[locale]['responsibilities.planningOnly'])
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
    scope: { title: '<img src=x onerror=alert(1)>' },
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
    expect(screen.getByLabelText(text('responsibilities.criteriaLabel'))).toHaveValue(
      'Summarize ideas\nWrite questions'
    )
    expect(h.posts).toHaveLength(1)
    if (reply === 'unknown') {
      expect(listPending(owner)).toHaveLength(1)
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
    } else expect(listPending(owner)).toEqual([])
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
    await screen.findByRole('heading', { name: text('responsibilities.unavailableTitle') })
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
