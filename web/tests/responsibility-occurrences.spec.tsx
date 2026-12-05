import '@testing-library/jest-dom/vitest'
import { createHash, webcrypto } from 'node:crypto'
import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { createInstance } from 'i18next'
import { I18nextProvider } from 'react-i18next'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import OccurrencesSection from '@/features/responsibilities/OccurrencesSection'
import { ensureEffectsStrings } from '@/features/responsibilities/effectsStrings'
import { readOccurrences } from '@/features/responsibilities/occurrenceApi'
import { artifactAccessChanged } from '@/features/responsibilities/stream'
import { updateRecoveryPrincipal } from '@/lib/recovery-principal'
import {
  availability,
  commandId,
  owner,
  parentId,
  stamp,
  summary,
} from './fixtures/responsibilities'

const path = '/api/responsibilities/v1/responsibilities/' + parentId + '/occurrences'
const gate = { owner, availability, current: () => true }
const i18n = createInstance()
const fetchMock = vi.fn<(url: string, options: RequestInit) => Promise<Response>>()
const view = (patch: Record<string, unknown> = {}) =>
  Response.json({
    responsibility_id: parentId,
    scope_version: 1,
    control_version: 1,
    read_only: false,
    observed_at: stamp,
    due_slot: null,
    policy: null,
    occurrences: [],
    fake_targets: [],
    ...patch,
  })
const posts = () => fetchMock.mock.calls.filter(([, options]) => options.method === 'POST')
const button = (name: string) => screen.getByRole('button', { name })
const authorizeName = 'Authorize synthetic routine'

function tree(overrides: Partial<React.ComponentProps<typeof OccurrencesSection>> = {}) {
  return (
    <I18nextProvider i18n={i18n}>
      <OccurrencesSection
        gate={gate}
        record={summary()}
        readCurrent
        writeDisabled={false}
        {...overrides}
      />
    </I18nextProvider>
  )
}

beforeEach(async () => {
  await i18n.init({
    lng: 'en',
    fallbackLng: 'en',
    defaultNS: 'app',
    keySeparator: false,
    interpolation: { escapeValue: false },
    resources: { en: { app: {} } },
  })
  await ensureEffectsStrings(i18n, 'en')
  updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: 'alice' })
  sessionStorage.clear()
  fetchMock.mockReset()
  fetchMock.mockImplementation(async () => view())
  vi.stubGlobal('fetch', fetchMock)
})

afterEach(() => {
  cleanup()
  updateRecoveryPrincipal(null)
  vi.unstubAllGlobals()
})

it('requires an informed click and writes a closed configure envelope with reviewed context', async () => {
  fetchMock.mockImplementation(async (_url, options) => {
    if (options.method === 'GET') return view({ observed_at: '2100-01-01T12:00:00Z' })
    const saved = JSON.parse(String(options.body))
    return Response.json({
      command_id: saved.command_id,
      operation: 'configure',
      duplicate: false,
      policy_id: commandId,
      occurrence_id: null,
      notice_id: null,
      intent_id: null,
    })
  })
  render(tree())
  fireEvent.click(await screen.findByRole('button', { name: authorizeName }))
  expect(posts()).toHaveLength(0)
  expect(screen.getByText(/authorizes up to 1 synthetic occurrence/i)).toBeInTheDocument()
  fireEvent.click(button('Confirm authorization'))
  await waitFor(() => expect(posts()).toHaveLength(1))
  const [url, options] = posts()[0]
  expect(new URL(url, window.location.origin).pathname).toBe(path + '/commands')
  expect(new Headers(options.headers).get('X-Responsibility-Context')).toBe(owner.reviewedContext)
  expect(JSON.parse(String(options.body))).toEqual({
    command_id: expect.stringMatching(
      /^[\da-f]{8}-[\da-f]{4}-4[\da-f]{3}-[89ab][\da-f]{3}-[\da-f]{12}$/
    ),
    command: {
      operation: 'configure',
      expected_scope_version: 1,
      expected_control_version: 1,
      expected_policy_revision: 0,
      grant_kind: 'named',
      reuse_grant_id: null,
      max_occurrences: 1,
      expires_at: availability.evaluation_expires_at,
      schedule: {
        zone: 'UTC',
        minute_of_day: 720,
        grace_minutes: 30,
        triggers: ['schedule'],
        quiet_start_minute: null,
        quiet_end_minute: null,
        max_notices_per_day: 1,
      },
    },
  })
  await screen.findByText('Saved command confirmed.')
})

it('recovers a lost POST across remounts and separately requires a click to retry the exact original', async () => {
  fetchMock.mockImplementation(async (url, options) => {
    if (options.method === 'POST') throw Error('network')
    if (new URL(url, window.location.origin).pathname.includes('/commands/'))
      return new Response(null, { status: 404 })
    return view()
  })
  const first = render(tree())
  fireEvent.click(await screen.findByRole('button', { name: authorizeName }))
  fireEvent.click(button('Confirm authorization'))
  await screen.findByText('Command outcome is unresolved.')
  first.unmount()

  const reopened = render(tree())
  const lookup = await screen.findByRole('button', { name: 'Check occurrence receipt' })
  expect(posts()).toHaveLength(1)
  fireEvent.click(lookup)
  const original = JSON.parse(String(posts()[0][1].body))
  await waitFor(() =>
    expect(
      fetchMock.mock.calls.some(
        ([url, options]) =>
          options.method === 'GET' &&
          new URL(url, window.location.origin).pathname ===
            path + '/commands/' + original.command_id
      )
    ).toBe(true)
  )
  expect(posts()).toHaveLength(1)
  await waitFor(() => expect(button('Retry original occurrence command')).toBeEnabled())
  fireEvent.click(button('Retry original occurrence command'))
  await waitFor(() => expect(posts()).toHaveLength(2))
  expect(posts()[1][1].body).toBe(posts()[0][1].body)

  await screen.findByText('Command outcome is unresolved.')
  reopened.rerender(
    tree({ gate: { ...gate, owner: { ...owner, reviewedContext: owner.reviewedContext + 'x' } } })
  )
  await screen.findByRole('button', { name: authorizeName })
  expect(screen.queryByRole('button', { name: 'Retry original occurrence command' })).toBeNull()
  expect(posts()).toHaveLength(2)
})

it('uses receipt lookup after the policy binding changes and blocks the original POST retry', async () => {
  fetchMock.mockImplementation(async (_url, options) => {
    if (options.method === 'POST') throw Error('network')
    return view()
  })
  render(tree())
  fireEvent.click(await screen.findByRole('button', { name: authorizeName }))
  fireEvent.click(button('Confirm authorization'))
  await screen.findByText('Command outcome is unresolved.')
  fetchMock.mockImplementation(async () => view({ policy: policy() }))
  fireEvent.click(button('Refresh occurrences'))
  await screen.findByText('Active')
  expect(button('Retry original occurrence command')).toBeDisabled()
  expect(button('Check occurrence receipt')).toBeEnabled()
  expect(posts()).toHaveLength(1)
})

const policy = () => ({
  policy_id: commandId,
  revision: 2,
  state: 'active',
  grant_id: commandId,
  grant_kind: 'named',
  admissions_used: 1,
  max_occurrences: 2,
  expires_at: '2098-01-01T00:00:00Z',
  schedule: {
    zone: 'UTC',
    minute_of_day: 720,
    grace_minutes: 30,
    triggers: ['schedule', 'event'],
    quiet_start_minute: null,
    quiet_end_minute: null,
    max_notices_per_day: 1,
  },
})
const occurrence = (fake: object | null = null) => ({
  occurrence_id: commandId,
  policy_revision: 2,
  scope_version: 1,
  slot_at: stamp,
  trigger: 'event',
  disposition: 'admitted',
  reason: null,
  run_id: null,
  report: null,
  work_state: 'complete',
  notice: {
    notice_id: commandId,
    state: 'available',
    reason: null,
    digest: 'a'.repeat(64),
    available_at: stamp,
    acknowledged_at: null,
    fake,
  },
})

it('offers explicit notice actions for a registered fake target and distinct availability and fake status', async () => {
  const target = { target: 'test-inbox', audience: 'test-owner' }
  fetchMock.mockImplementation(async (_url, options) => {
    if (options.method === 'POST') throw Error('network')
    return view({ policy: policy(), occurrences: [occurrence()], fake_targets: [target] })
  })
  render(tree())
  expect(await screen.findByText('Notice available')).toBeInTheDocument()
  expect(button('Acknowledge notice')).toBeEnabled()
  expect(button('Prepare fake notice')).toBeDisabled()
  fireEvent.change(screen.getByRole('combobox', { name: 'Fake target and audience' }), {
    target: { value: '0' },
  })
  fireEvent.click(button('Prepare fake notice'))
  await waitFor(() => expect(posts()).toHaveLength(1))
  expect(JSON.parse(String(posts()[0][1].body)).command).toEqual({
    operation: 'prepare_fake',
    expected_scope_version: 1,
    expected_control_version: 1,
    expected_policy_revision: 2,
    notice_id: commandId,
    ...target,
  })
})

it('shows read-only history without controls or claims of acknowledgment or delivery', async () => {
  fetchMock.mockImplementation(async () =>
    view({
      read_only: true,
      policy: policy(),
      occurrences: [
        occurrence({
          intent_id: commandId,
          status: 'prepared',
          operation_id: null,
          effect_certainty: null,
        }),
      ],
    })
  )
  render(tree())
  expect(await screen.findByText('Notice available')).toBeInTheDocument()
  expect(screen.getByText('Fake effect certainty · unknown')).toBeInTheDocument()
  const savedAction = screen.getByRole('link', { name: 'View saved action' })
  const url = new URL(savedAction.getAttribute('href')!, window.location.origin)
  expect(Object.fromEntries(url.searchParams)).toEqual({
    responsibility: parentId, intent: commandId, dt_workspace: owner.workspace,
  })
  expect(screen.queryByRole('button', { name: authorizeName })).toBeNull()
  expect(screen.queryByRole('button', { name: 'Acknowledge notice' })).toBeNull()
  expect(posts()).toHaveLength(0)
})

it('checks the original notice preparation receipt before a retry can post', async () => {
  const target = { target: 'test-inbox', audience: 'test-owner' }
  let lostCommand: string | null = null
  let recorded = false
  fetchMock.mockImplementation(async (url, options) => {
    if (options.method === 'POST') {
      lostCommand = JSON.parse(String(options.body)).command_id
      throw Error('response lost after preparation')
    }
    if (new URL(url, window.location.origin).pathname === path + '/commands/' + lostCommand) {
      recorded = true
      return Response.json({
        command_id: lostCommand, operation: 'prepare_fake', duplicate: false,
        policy_id: commandId, occurrence_id: commandId, notice_id: commandId, intent_id: commandId,
      })
    }
    const fake = recorded
      ? { intent_id: commandId, status: 'queued', operation_id: null, effect_certainty: null }
      : null
    return view({ policy: policy(), occurrences: [occurrence(fake)], fake_targets: [target] })
  })
  render(tree())
  fireEvent.change(await screen.findByRole('combobox', { name: 'Fake target and audience' }), {
    target: { value: '0' },
  })
  fireEvent.click(button('Prepare fake notice'))
  await screen.findByText('Command outcome is unresolved.')
  fireEvent.click(button('Retry original occurrence command'))
  expect(await screen.findByRole('link', { name: 'View saved action' })).toBeInTheDocument()
  expect(recorded).toBe(true)
  expect(posts()).toHaveLength(1)
})

it('aborts an in-flight view when the selected responsibility changes', async () => {
  let reply!: (response: Response) => void
  fetchMock.mockImplementationOnce(
    () =>
      new Promise(resolve => {
        reply = resolve
      })
  )
  fetchMock.mockResolvedValue(new Response(null, { status: 404 }))
  const panel = render(tree())
  const signal = fetchMock.mock.calls[0][1].signal
  panel.rerender(tree({ record: { ...summary(), responsibility_id: commandId } }))
  expect(signal?.aborted).toBe(true)
  await act(async () => reply(view({ occurrences: [occurrence()] })))
  expect(screen.queryByText('Notice available')).toBeNull()
})

it('rejects malformed closed views and a response scoped to the wrong responsibility', async () => {
  fetchMock.mockResolvedValueOnce(view({ arbitrary: 'payload' }))
  await expect(readOccurrences(owner, parentId, new AbortController().signal)).rejects.toThrow(
    'invalid_responsibility_protocol'
  )
  fetchMock.mockResolvedValueOnce(view({ responsibility_id: commandId }))
  await expect(readOccurrences(owner, parentId, new AbortController().signal)).rejects.toThrow(
    'invalid_responsibility_protocol'
  )
  const invalid = policy()
  invalid.schedule.triggers = ['schedule', 'schedule']
  fetchMock.mockResolvedValueOnce(view({ policy: invalid }))
  await expect(readOccurrences(owner, parentId, new AbortController().signal)).rejects.toThrow(
    'invalid_responsibility_protocol'
  )
})

it.each([
  ['active', 'Pause routine', 'pause'],
  ['paused', 'Resume routine', 'resume'],
  ['attention_required', 'Resume routine', 'resume'],
  ['active', 'Revoke routine', 'revoke'],
] as const)('reviews the %s policy before %s', async (state, label, operation) => {
  fetchMock.mockImplementation(async (_url, options) => {
    if (options.method === 'POST') throw Error('network')
    return view({ policy: { ...policy(), state } })
  })
  render(tree())
  fireEvent.click(await screen.findByRole('button', { name: label }))
  expect(posts()).toHaveLength(0)
  fireEvent.click(button('Confirm routine change'))
  await waitFor(() => expect(posts()).toHaveLength(1))
  expect(JSON.parse(String(posts()[0][1].body)).command).toEqual({
    operation,
    expected_scope_version: 1,
    expected_control_version: 1,
    expected_policy_revision: 2,
  })
})

it('signals only the server-provided due slot with a browser-generated synthetic event ID', async () => {
  fetchMock.mockImplementation(async (_url, options) => {
    if (options.method === 'POST') throw Error('network')
    return view({ policy: policy(), due_slot: stamp })
  })
  render(tree())
  fireEvent.click(await screen.findByRole('button', { name: 'Signal synthetic event' }))
  await waitFor(() => expect(posts()).toHaveLength(1))
  expect(JSON.parse(String(posts()[0][1].body)).command).toEqual({
    operation: 'signal',
    expected_scope_version: 1,
    expected_control_version: 1,
    expected_policy_revision: 2,
    trigger: 'event',
    slot_at: stamp,
    event_id: expect.stringMatching(
      /^[\da-f]{8}-[\da-f]{4}-4[\da-f]{3}-[89ab][\da-f]{3}-[\da-f]{12}$/
    ),
  })
})

it('downloads the owner decision report only after checking the run binding, manifest and report bytes', async () => {
  const bytes = 'fixture decision report'
  const digest = createHash('sha256').update(bytes).digest('hex')
  const run = '00000000-0000-4000-8000-000000000042'
  const row = occurrence()
  const report = { name: 'decision_report.md', sha256: digest, bytes: bytes.length }
  vi.stubGlobal('crypto', webcrypto)
  const createObjectURL = vi.fn(() => 'blob:report')
  const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {})
  vi.stubGlobal(
    'URL',
    class extends URL {
      static createObjectURL = createObjectURL
      static revokeObjectURL = vi.fn()
    }
  )
  let content = 'wrong decision report!!'
  fetchMock.mockImplementation(async url => {
    const route = new URL(url, window.location.origin).pathname
    if (route.endsWith('/artifacts/decision_report.md')) return new Response(content)
    expect(route).toBe(path)
    return view({
      policy: policy(),
      occurrences: [{ ...row, run_id: run, report, notice: { ...row.notice, digest } }],
    })
  })
  render(tree())
  const download = await screen.findByRole('button', { name: 'Download decision report' })
  fireEvent.click(download)
  await screen.findByText('The owner report could not be verified or downloaded.')
  expect(createObjectURL).not.toHaveBeenCalled()
  expect(click).not.toHaveBeenCalled()

  content = bytes
  fireEvent.click(download)
  await waitFor(() => expect(click).toHaveBeenCalledTimes(1))
  expect(createObjectURL).toHaveBeenCalledTimes(1)
  for (const [, request] of fetchMock.mock.calls) {
    expect(new Headers(request.headers).get('X-Responsibility-Context')).toBe(owner.reviewedContext)
  }
})

it('withholds a stale report across a scoped invalidation and keeps its acknowledged notice', async () => {
  const bytes = 'fixture decision report'
  const digest = createHash('sha256').update(bytes).digest('hex')
  const run = '00000000-0000-4000-8000-000000000042'
  const row = occurrence()
  const completed = {
    ...row,
    run_id: run,
    report: { name: 'decision_report.md', sha256: digest, bytes: bytes.length },
    notice: { ...row.notice, digest, state: 'acknowledged', acknowledged_at: stamp },
  }
  let answerDownload!: (response: Response) => void
  let answerRefresh!: (response: Response) => void
  let invalidated = false
  vi.stubGlobal('crypto', webcrypto)
  const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {})
  fetchMock.mockImplementation(async url => {
    const route = new URL(url, window.location.origin).pathname
    if (route.endsWith('/artifacts/decision_report.md'))
      return new Promise(resolve => { answerDownload = resolve })
    expect(route).toBe(path)
    if (invalidated) return new Promise(resolve => { answerRefresh = resolve })
    return view({ occurrences: [completed] })
  })
  render(tree())
  const download = await screen.findByRole('button', { name: 'Download decision report' })
  const invalidate = (context: string) =>
    act(() => window.dispatchEvent(new CustomEvent(artifactAccessChanged, { detail: context })))
  invalidate('foreign-context')
  expect(download).toBeEnabled()
  fireEvent.click(download)
  await waitFor(() => expect(answerDownload).toBeDefined())
  invalidated = true
  invalidate(owner.reviewedContext)
  await waitFor(() => expect(answerRefresh).toBeDefined())
  const artifactRequest = fetchMock.mock.calls.find(([url]) =>
    new URL(url, window.location.origin).pathname.endsWith('/artifacts/decision_report.md')
  )
  expect(artifactRequest?.[1].signal?.aborted).toBe(true)
  expect(screen.queryByRole('button', { name: 'Download decision report' })).toBeNull()
  expect(screen.getByText('Notice acknowledged')).toBeInTheDocument()
  await act(async () => answerDownload(new Response(bytes)))
  expect(click).not.toHaveBeenCalled()

  const staleRefresh = answerRefresh
  invalidate(owner.reviewedContext)
  expect(answerRefresh).toBe(staleRefresh)
  await act(async () => staleRefresh(view({ occurrences: [completed] })))
  await waitFor(() => expect(answerRefresh).not.toBe(staleRefresh))
  expect(screen.queryByRole('button', { name: 'Download decision report' })).toBeNull()
  await act(async () => answerRefresh(view({ occurrences: [{ ...completed, report: null }] })))
  expect(screen.queryByRole('button', { name: 'Download decision report' })).toBeNull()
  expect(screen.getByText('Decision report access was withdrawn.')).toBeInTheDocument()
  expect(screen.getByText('Notice acknowledged')).toBeInTheDocument()
  expect(posts()).toHaveLength(0)
  click.mockRestore()
})

it.each([
  {
    name: 'a busy canonical read',
    failure: async () => Response.json({
      protocol_version: '1.0',
      error: { code: 'queue_full', message: 'Queue full.', outcome: 'not_applied' },
    }, { status: 503 }),
    delays: [1_000, 2_000, 4_000],
  },
  {
    name: 'a read timeout',
    failure: async () => { throw new DOMException('Read timed out.', 'TimeoutError') },
    delays: [1_000, 2_000, 4_000],
  },
  {
    name: 'a confirmed read failure',
    failure: async () => Response.json({
      protocol_version: '1.0',
      error: { code: 'storage_integrity_unavailable', message: 'Report unavailable.', outcome: 'not_applied' },
    }, { status: 503 }),
    delays: [],
  },
])('bounds occurrence repair after $name and offers a fresh read', async ({ failure, delays }) => {
  const row = occurrence()
  const report = { name: 'decision_report.md', sha256: row.notice.digest, bytes: 42 }
  const completed = {
    ...row,
    run_id: '00000000-0000-4000-8000-000000000042',
    report,
    notice: { ...row.notice, state: 'acknowledged', acknowledged_at: stamp },
  }
  let withdrawn = false
  let failing = false
  fetchMock.mockImplementation(async (url, options) => {
    expect(new URL(url, window.location.origin).pathname).toBe(path)
    expect(options.method).toBe('GET')
    if (failing) return failure()
    return view({ occurrences: [{ ...completed, report: withdrawn ? null : report }] })
  })
  render(tree())
  expect(await screen.findByRole('button', { name: 'Download decision report' })).toBeEnabled()
  withdrawn = true
  failing = true

  vi.useFakeTimers()
  try {
    await act(async () => { window.dispatchEvent(new CustomEvent(artifactAccessChanged, { detail: owner.reviewedContext })) })
    expect(fetchMock).toHaveBeenCalledTimes(2)
    for (const [index, delay] of delays.entries()) {
      expect(screen.getByText('Access changed. Checking decision reports.')).toBeInTheDocument()
      expect(screen.queryByRole('button', { name: 'Download decision report' })).toBeNull()
      await act(async () => { await vi.advanceTimersByTimeAsync(delay) })
      expect(fetchMock).toHaveBeenCalledTimes(index + 3)
    }
    expect(screen.getByText('Current decision report access could not be checked.')).toBeInTheDocument()
    expect(screen.getByText('Notice acknowledged')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Download decision report' })).toBeNull()
    await act(async () => { await vi.advanceTimersByTimeAsync(10_000) })
    expect(fetchMock).toHaveBeenCalledTimes(2 + delays.length)

    failing = false
    await act(async () => { fireEvent.click(button('Check available downloads')) })
    expect(fetchMock).toHaveBeenCalledTimes(3 + delays.length)
    expect(screen.getByText('Decision report access was withdrawn.')).toBeInTheDocument()
    expect(screen.getByText('Notice acknowledged')).toBeInTheDocument()
    expect(posts()).toHaveLength(0)
  } finally {
    vi.useRealTimers()
  }
})

it('rejects a report that does not match its occurrence notice', async () => {
  fetchMock.mockResolvedValueOnce(view({
    occurrences: [{
      ...occurrence(),
      run_id: parentId,
      report: { name: 'decision_report.md', sha256: 'b'.repeat(64), bytes: 42 },
    }],
  }))
  await expect(readOccurrences(owner, parentId, new AbortController().signal)).rejects.toThrow(
    'invalid_responsibility_protocol'
  )
})

it.each([
  [480, null],
  [null, 600],
  [480, 480],
])('rejects an incomplete or zero-length quiet window (%s, %s)', async (start, end) => {
  const configured = policy()
  const schedule = { ...configured.schedule, quiet_start_minute: start, quiet_end_minute: end }
  fetchMock.mockResolvedValueOnce(view({ policy: { ...configured, schedule } }))
  await expect(readOccurrences(owner, parentId, new AbortController().signal)).rejects.toThrow(
    'invalid_responsibility_protocol'
  )
})

it('accepts two distinct quiet endpoints across midnight', async () => {
  const configured = policy()
  const schedule = { ...configured.schedule, quiet_start_minute: 1320, quiet_end_minute: 360 }
  fetchMock.mockResolvedValueOnce(view({ policy: { ...configured, schedule } }))
  await expect(
    readOccurrences(owner, parentId, new AbortController().signal)
  ).resolves.toMatchObject({ policy: { schedule } })
})
