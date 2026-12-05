import React from 'react'
import { createInstance } from 'i18next'
import { I18nextProvider } from 'react-i18next'
import { act, cleanup, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { ensureHandoffStrings } from '@/features/responsibilities/handoffStrings'
import { PlanningHandoffSection } from '@/features/responsibilities/PlanningHandoffSection'
import type { Qualified } from '@/features/responsibilities/useAvailability'
import { updateRecoveryPrincipal } from '@/lib/recovery-principal'
import en from '@/locales/en/app.json'
import { availability, owner, parentId, stamp, summary } from './fixtures/responsibilities'
import {
  assignment,
  attempt,
  handoffView,
  plan,
  proposal,
  type Json,
} from './fixtures/planning-handoff'

const P = 'responsibilitiesHandoff.'
const word = (key: string, options?: Record<string, unknown>) => language.t(P + key, options)
let language = createInstance()
let fetch: ReturnType<typeof vi.fn>
let live = true
const gate = (): Qualified => ({ owner, availability, current: () => live })
const errorBody = (code: string) => ({
  protocol_version: '1.0',
  error: { code, message: code, outcome: 'not_applied' },
})
const view = (over: Json = {}) => Response.json(handoffView(over))
const flush = (ms = 0) => act(async () => void (await vi.advanceTimersByTimeAsync(ms)))
function mount(record = summary(1), g = gate(), expanded = true) {
  const tree = (r: typeof record, gt: Qualified, open: boolean) => (
    <I18nextProvider i18n={language}>
      <p data-testid="parent">{r.state}</p>
      <PlanningHandoffSection gate={gt} record={r} expanded={open} />
    </I18nextProvider>
  )
  const out = render(tree(record, g, expanded))
  return { ...out, update: (r: typeof record, gt = g, open = expanded) => out.rerender(tree(r, gt, open)) }
}
beforeEach(async () => {
  language = createInstance()
  await language.init({
    lng: 'en',
    fallbackLng: 'en',
    ns: ['app'],
    defaultNS: 'app',
    keySeparator: false,
    // A copy: i18next merges added bundles into the object it was given.
    resources: { en: { app: { ...en } } },
    interpolation: { escapeValue: false },
  })
  // The handoff strings are not in app.json: load them through the production loader.
  await ensureHandoffStrings(language, 'en')
  vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout', 'Date'] })
  vi.setSystemTime(new Date('2026-11-15T10:00:00Z'))
  live = true
  updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: 'alice' })
  fetch = vi.fn(async () => view())
  vi.stubGlobal('fetch', fetch)
})
afterEach(() => {
  cleanup()
  updateRecoveryPrincipal(null)
  vi.unstubAllGlobals()
  vi.useRealTimers()
})

it('checks a closed disclosure once and revalidates it when opened', async () => {
  const record = summary(1), access = gate()
  const { update } = mount(record, access, false)
  await flush(10_000)
  expect(fetch).toHaveBeenCalledTimes(1)
  expect(screen.queryByText(word('handoffSyntheticNotice'))).toBeNull()
  fetch.mockImplementation(async () => Response.json(errorBody('not_found'), { status: 404 }))
  update(record, access, true)
  expect(screen.queryByText(word('handoffSyntheticNotice'))).toBeNull()
  await flush()
  expect(fetch).toHaveBeenCalledTimes(2)
  expect(screen.queryByRole('region')).toBeNull()
})
it('never reads more often than every 2 s', async () => {
  fetch.mockImplementation(async () => view({ min_read_interval_ms: 500 }))
  mount()
  await flush()
  expect(fetch).toHaveBeenCalledTimes(1)
  await flush(1999)
  expect(fetch).toHaveBeenCalledTimes(1)
  await flush(1)
  expect(fetch).toHaveBeenCalledTimes(2)
  fetch.mockImplementation(async () => view({ min_read_interval_ms: 5000 }))
  await flush(2000)
  expect(fetch).toHaveBeenCalledTimes(3)
  await flush(4999)
  expect(fetch).toHaveBeenCalledTimes(3)
  await flush(1)
  expect(fetch).toHaveBeenCalledTimes(4)
})
it('keeps the floor when a fresh availability read replaces the gate object', async () => {
  const { update } = mount()
  await flush()
  expect(fetch).toHaveBeenCalledTimes(1)
  // Same principal, new object identity: as after each availability read or command.
  update(summary(1), gate())
  await flush(1)
  update(summary(1), gate())
  await flush(1998)
  expect(fetch).toHaveBeenCalledTimes(1)
  await flush(1)
  expect(fetch).toHaveBeenCalledTimes(2)
})
it('re-reads after the feed advances the parent at the floor', async () => {
  fetch.mockImplementation(async () => view({ min_read_interval_ms: 3000 }))
  const { update } = mount(summary(1))
  await flush()
  expect(fetch).toHaveBeenCalledTimes(1)
  await flush(500)
  update(summary(2))
  await flush(2499)
  expect(fetch).toHaveBeenCalledTimes(1)
  await flush(1)
  expect(fetch).toHaveBeenCalledTimes(2)
  // The next read is again one floor after the previous one, not sooner.
  await flush(500)
  update(summary(3))
  await flush(2499)
  expect(fetch).toHaveBeenCalledTimes(2)
  await flush(1)
  expect(fetch).toHaveBeenCalledTimes(3)
})
it.each([
  ['unsupported', () => Response.json(errorBody('handoff_unsupported'), { status: 404 })],
  ['denied', () => Response.json(errorBody('not_found'), { status: 404 })],
  ['invalid protocol', () => Response.json({ ...handoffView(), plan_adopted: true })],
])('stops on unsupported, denied or invalid protocol (%s)', async (_name, reply) => {
  fetch.mockImplementation(async () => reply())
  mount()
  await flush()
  expect(screen.queryByText(word('handoffTitle'))).toBeNull()
  expect(screen.queryByRole('status')).toBeNull()
  await flush(30000)
  expect(fetch).toHaveBeenCalledTimes(1)
})
it('marks a failed refresh stale with its observation time', async () => {
  mount()
  await flush()
  expect(screen.getByText(word('handoffTitle'))).toBeTruthy()
  expect(screen.queryByText(/refresh failed/)).toBeNull()
  fetch.mockImplementation(async () => new Response('down', { status: 503 }))
  await flush(2000)
  const time = new Date(stamp).toLocaleString('en')
  expect(screen.getByText(word('handoffStale', { time }))).toBeTruthy()
  expect(screen.getByText(word('handoffTitle'))).toBeTruthy()
  fetch.mockImplementation(async () => {
    throw new TypeError('offline')
  })
  await flush(2000)
  expect(fetch).toHaveBeenCalledTimes(3)
  expect(screen.getByText(word('handoffStale', { time }))).toBeTruthy()
  fetch.mockImplementation(async () => view())
  await flush(2000)
  expect(screen.queryByText(word('handoffStale', { time }))).toBeNull()
})
it('ignores replies after principal or selection change', async () => {
  let release: (r: Response) => void = () => {}
  fetch.mockImplementationOnce(() => new Promise<Response>(r => (release = r)))
  const { update } = mount()
  await flush()
  const other = { ...summary(1), responsibility_id: '00000000-0000-4000-8000-0000000000b2' }
  fetch.mockImplementation(async () =>
    view({
      responsibility_id: other.responsibility_id,
      assignments: [assignment({ holder_worker_id: 'second-worker' })],
    })
  )
  update(other)
  await flush()
  expect(screen.getByText(/second-worker/)).toBeTruthy()
  await act(async () => {
    release(view({ assignments: [assignment({ holder_worker_id: 'stale-worker' })] }))
    await vi.advanceTimersByTimeAsync(0)
  })
  expect(screen.queryByText(/stale-worker/)).toBeNull()
  // A principal change discards the in-flight reply.
  let late: (r: Response) => void = () => {}
  fetch.mockImplementation(() => new Promise<Response>(r => (late = r)))
  update(summary(1), { ...gate(), current: () => live })
  await flush()
  live = false
  await act(async () => {
    late(view({ assignments: [assignment({ holder_worker_id: 'gone-worker' })] }))
    await vi.advanceTimersByTimeAsync(0)
  })
  expect(screen.queryByText(/gone-worker/)).toBeNull()
})
it('labels the synthetic exercise and not-adopted proposal', async () => {
  fetch.mockImplementation(async () =>
    view({
      assignments: [assignment({ status: 'awaiting_result_validation', proposal: proposal() })],
    })
  )
  mount()
  await flush()
  expect(screen.getByText(word('handoffSyntheticNotice'))).toBeTruthy()
  expect(screen.getByText(word('handoffParentUnchanged'))).toBeTruthy()
  expect(screen.getByText(word('handoffProposalRecorded'))).toBeTruthy()
  expect(screen.getByText(word('handoffStatusAwaitingValidation'))).toBeTruthy()
  for (const id of ['research-1', 'research-2', 'synthesis', 'challenge'])
    expect(screen.getByText('Objective for ' + id)).toBeTruthy()
  expect(screen.getAllByText(word('handoffFixtureLimitsNote')).length).toBeGreaterThan(0)
  expect(plan()).toBeTruthy()
})
it('renders active, expired, absent and unknown ownership with fence and holder', async () => {
  const cases = [
    ['active', 'handoffOwnershipActive', 'w-active'],
    ['expired', 'handoffOwnershipExpired', 'w-expired'],
    ['absent', 'handoffOwnershipAbsent', null],
    ['unknown', 'handoffOwnershipUnknown', 'w-unknown'],
  ] as const
  for (const [ownership, key, holder] of cases) {
    fetch.mockImplementation(async () =>
      view({
        assignments: [assignment({ ownership, holder_worker_id: holder, fence_version: 7 })],
      })
    )
    const { unmount } = mount()
    await flush()
    expect(screen.getByText(word(key))).toBeTruthy()
    expect(screen.getByText(word('handoffFence', { version: 7 }))).toBeTruthy()
    if (holder) expect(screen.getByText(word('handoffHolder', { worker: holder }))).toBeTruthy()
    else expect(screen.queryByText(/Holder/)).toBeNull()
    unmount()
  }
})
it('renders attempts with close basis and usage', async () => {
  const closed = attempt({
    attempt_no: 1,
    status: 'interrupted',
    close_basis: 'lease_expired_fenced',
    closed_at: '2026-11-15T10:02:00Z',
  })
  const open = attempt({
    attempt_no: 2,
    fence: 3,
    usage: { commands: 9, renewals: 8, discovery_calls: 7, checkpoints: 6, checkpoint_bytes: 5 },
  })
  fetch.mockImplementation(async () =>
    view({ assignments: [assignment({ attempt_count: 2, attempts: [closed, open] })] })
  )
  mount()
  await flush()
  expect(screen.getByText(word('handoffAttemptInterrupted'))).toBeTruthy()
  expect(screen.getByText(word('handoffBasisLeaseExpiredFenced'))).toBeTruthy()
  expect(screen.getByText(word('handoffAttemptOpen'))).toBeTruthy()
  expect(screen.getAllByText(word('handoffEffectNotDispatched')).length).toBe(2)
  expect(
    screen.getByText(
      word('handoffUsage', { commands: 9, renewals: 8, discovery: 7, checkpoints: 6, bytes: 5 })
    )
  ).toBeTruthy()
})
it('renders no control and leaves the parent state label unchanged', async () => {
  fetch.mockImplementation(async () =>
    view({ parent: { ...(handoffView() as { parent: object }).parent, state: 'cancelled' } })
  )
  mount()
  await flush()
  expect(screen.getByText(word('handoffTitle'))).toBeTruthy()
  expect(screen.queryAllByRole('button')).toHaveLength(0)
  expect(screen.queryAllByRole('textbox')).toHaveLength(0)
  expect(screen.getByTestId('parent').textContent).toBe('waiting')
  expect(parentId).toBeTruthy()
})
it('renders nothing until its language bundle loads and keeps the strings out of app.json', async () => {
  expect(Object.keys(en).filter(key => key.startsWith(P))).toEqual([])
  vi.useRealTimers()
  await language.changeLanguage('de')
  mount()
  // German is not loaded yet: no section and no raw key, even though the read is under way.
  expect(screen.queryByRole('heading')).toBeNull()
  expect(screen.queryByText(/responsibilitiesHandoff\./)).toBeNull()
  expect(await screen.findByRole('heading', { name: 'Synthetische Planungsübung' })).toBeTruthy()
  // A later language change loads that language's bundle in turn.
  await act(() => language.changeLanguage('fr'))
  expect(
    await screen.findByRole('heading', { name: 'Exercice de planification synthétique' })
  ).toBeTruthy()
})
