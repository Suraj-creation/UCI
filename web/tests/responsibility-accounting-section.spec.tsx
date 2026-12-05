import React from 'react'
import { createInstance } from 'i18next'
import { I18nextProvider } from 'react-i18next'
import { act, cleanup, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { AccountingSection } from '@/features/responsibilities/AccountingSection'
import { ensureAccountingStrings } from '@/features/responsibilities/accountingStrings'
import type { Qualified } from '@/features/responsibilities/useAvailability'
import { updateRecoveryPrincipal } from '@/lib/recovery-principal'
import de from '@/locales/de/accounting.json'
import en from '@/locales/en/accounting.json'
import enApp from '@/locales/en/app.json'
import fr from '@/locales/fr/accounting.json'
import pl from '@/locales/pl/accounting.json'
import uk from '@/locales/uk/accounting.json'
import zh from '@/locales/zh/accounting.json'
import { availability, owner, summary } from './fixtures/responsibilities'

// The view of the slice 3 design (section 10.1), built here: the endpoint is coded against that
// table and these tests do not depend on a generated contract.
type Json = Record<string, unknown>
const P = 'responsibilitiesAccounting.'
const word = (key: string, options?: Record<string, unknown>) => language.t(P + key, options)
const title = (bundle: Record<string, string>) => bundle[P + 'accountingTitle']
const number = (n: number) => n.toLocaleString('en')
const unitNames = ['attempts', 'checkpoint_bytes', 'fixture_units'] as const
const unitRow = (unit: string, over: Json = {}): Json => ({
  unit,
  measured_by: unit === 'fixture_units' ? 'work_report' : 'owner',
  allowance: unit === 'attempts' ? 4 : unit === 'checkpoint_bytes' ? 1048576 : 40,
  used: 0,
  in_use_now: 0,
  uncertain: 0,
  set_aside_for_recovery: unit === 'fixture_units' ? 8 : 0,
  remaining: unit === 'attempts' ? 4 : unit === 'checkpoint_bytes' ? 1048576 : 32,
  overrun: 0,
  ...over,
})
const legRow = (unit: string, over: Json = {}): Json => ({
  unit,
  reserved: unit === 'attempts' ? 1 : unit === 'checkpoint_bytes' ? 278528 : 16,
  consumed: 0,
  settled: 0,
  uncertain: 0,
  released: 0,
  overrun: 0,
  ...over,
})
const attemptRow = (over: Json = {}, legs: Json = {}): Json => ({
  scope_version: 1,
  attempt_no: 1,
  state: 'open',
  outcome: 'in_progress',
  units: unitNames.map(unit => legRow(unit, unit === 'fixture_units' ? legs : {})),
  ...over,
})
function accountingView(over: Json = {}): Json {
  const { state, blocker, record_version, scope_version, control_version, last_seq } = summary(1)
  return {
    protocol_version: '1.0',
    responsibility_id: summary(1).responsibility_id,
    observed_at: '2026-11-15T10:00:00Z',
    synthetic_exercise: true,
    parent: { state, blocker, record_version, scope_version, control_version, last_seq },
    accounting_revision: 1,
    units: unitNames.map(unit => unitRow(unit)),
    attempts: [],
    waiting: [],
    constraint: null,
    uncertain_resolution: 'original_work_report_only',
    ...over,
  }
}
const errorBody = (code: string) => ({
  protocol_version: '1.0',
  error: { code, message: code, outcome: 'not_applied' },
})
let language = createInstance()
let fetch: ReturnType<typeof vi.fn>
let live = true
const gate = (): Qualified => ({ owner, availability, current: () => live })
const view = (over: Json = {}) => Response.json(accountingView(over))
const flush = (ms = 0) => act(async () => void (await vi.advanceTimersByTimeAsync(ms)))
function mount(record = summary(1), g = gate(), expanded = true) {
  const tree = (r: typeof record, gt: Qualified, open: boolean) => (
    <I18nextProvider i18n={language}>
      <AccountingSection gate={gt} record={r} expanded={open} />
    </I18nextProvider>
  )
  const out = render(tree(record, g, expanded))
  return { ...out, update: (r: typeof record, gt = g, open = expanded) => out.rerender(tree(r, gt, open)) }
}
const card = (title: string) => screen.getByRole('article', { name: word(title) })
const cell = (article: HTMLElement, label: string) =>
  within(article).getByText(word(label)).nextElementSibling?.textContent
beforeEach(async () => {
  language = createInstance()
  await language.init({
    lng: 'en',
    fallbackLng: 'en',
    ns: ['app'],
    defaultNS: 'app',
    keySeparator: false,
    // A copy: i18next merges added bundles into the object it was given.
    resources: { en: { app: { ...enApp } } },
    interpolation: { escapeValue: false },
  })
  // The accounting strings are not in app.json: load them through the production loader.
  await ensureAccountingStrings(language, 'en')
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

it('shows used, in use now, uncertain, set aside and remaining in plain language', async () => {
  // After a stopped try and a second try in progress: 1 used, 16 in use, 15 uncertain.
  const stopped = attemptRow(
    { attempt_no: 1, state: 'settled', outcome: 'stopped_without_full_report' },
    { consumed: 1, settled: 1, uncertain: 15, released: 0 }
  )
  const later = attemptRow(
    { attempt_no: 2, state: 'settled', outcome: 'reported_later' },
    { consumed: 2, settled: 2, released: 14 }
  )
  const done = attemptRow(
    { attempt_no: 3, state: 'settled', outcome: 'reported' },
    { consumed: 4, settled: 4, released: 12 }
  )
  const over = attemptRow(
    { attempt_no: 4, state: 'settled', outcome: 'reported_more_than_set_aside' },
    { consumed: 17, settled: 17, overrun: 1 }
  )
  const open = attemptRow({ attempt_no: 5 }, { consumed: 2 })
  fetch.mockImplementation(async () =>
    view({
      accounting_revision: 7,
      units: [
        unitRow('attempts', { used: 1, in_use_now: 1, remaining: 2 }),
        unitRow('checkpoint_bytes', { used: 300, in_use_now: 278528, remaining: 769748 }),
        unitRow('fixture_units', { used: 1, in_use_now: 16, uncertain: 15, remaining: 0 }),
      ],
      attempts: [open, over, done, later, stopped],
    })
  )
  mount()
  await flush()
  expect(screen.getByRole('heading', { name: word('accountingTitle') })).toBeTruthy()
  expect(screen.getByText(word('accountingTestUnitsNote'))).toBeTruthy()
  const tries = card('accountingUnitAttempts')
  expect([
    cell(tries, 'accountingUsed'),
    cell(tries, 'accountingInUseNow'),
    cell(tries, 'accountingUncertain'),
    cell(tries, 'accountingRemaining'),
  ]).toEqual(['1', '1', '0', '2'])
  // Recovery is only ever set aside for test units.
  expect(within(tries).queryByText(word('accountingSetAside'))).toBeNull()
  const saved = card('accountingUnitCheckpointBytes')
  expect([
    cell(saved, 'accountingUsed'),
    cell(saved, 'accountingInUseNow'),
    cell(saved, 'accountingRemaining'),
  ]).toEqual([number(300), number(278528), number(769748)])
  const testUnits = card('accountingUnitFixtureUnits')
  expect([
    cell(testUnits, 'accountingUsed'),
    cell(testUnits, 'accountingInUseNow'),
    cell(testUnits, 'accountingUncertain'),
    cell(testUnits, 'accountingSetAside'),
    cell(testUnits, 'accountingRemaining'),
  ]).toEqual(['1', '16', '15', '8', '0'])
  expect(within(testUnits).getByText(word('accountingMeasuredByReport'))).toBeTruthy()
  expect(within(tries).getByText(word('accountingMeasuredByOwner'))).toBeTruthy()
  expect(screen.getByText(word('accountingUncertainNote'))).toBeTruthy()
  // One line per try, newest first, with the outcome in words and no raw wire value.
  const list = screen.getByRole('list', { name: word('accountingAttemptsHeading') })
  const rows = within(list).getAllByRole('listitem')
  expect(rows.map(r => r.querySelector('[data-outcome]')?.textContent)).toEqual([
    word('accountingOutcomeInProgress'),
    word('accountingOutcomeOverrun'),
    word('accountingOutcomeReported'),
    word('accountingOutcomeReportedLater'),
    word('accountingOutcomeStopped'),
  ])
  expect(rows[4].textContent).toContain(word('accountingAttemptLabel', { number: 1, version: 1 }))
  expect(
    within(rows[4]).getByText(
      word('accountingAttemptLine', {
        unit: word('accountingUnitFixtureUnits'),
        setAside: 16,
        used: 1,
        uncertain: 15,
        givenBack: 0,
      })
    )
  ).toBeTruthy()
  expect(within(rows[1]).getByText(word('accountingAttemptOver'))).toBeTruthy()
  expect(screen.getByRole('region').textContent).not.toMatch(
    /stopped_without|reported_later|fixture_units|checkpoint_bytes|in_progress|work_report/
  )
  // Nothing to act on, and no waiting explanation while nothing blocks new work.
  expect(screen.queryAllByRole('button')).toHaveLength(0)
  expect(screen.queryByText(word('accountingWaitingHeading'))).toBeNull()
  // A first view with no tries says so.
  cleanup()
  fetch.mockImplementation(async () => view())
  mount()
  await flush()
  expect(screen.getByText(word('accountingNoAttempts'))).toBeTruthy()
})

it('explains each waiting reason without worker or lease words', async () => {
  const cases = [
    ['attempts_used_up', 'accountingWaitingAttemptsUsedUp', 'own_allowance'],
    ['saved_progress_space_used_up', 'accountingWaitingSavedProgressUsedUp', 'own_allowance'],
    ['test_units_used_up', 'accountingWaitingTestUnitsUsedUp', 'own_allowance'],
    ['test_units_uncertain', 'accountingWaitingTestUnitsUncertain', 'own_allowance'],
    ['overrun_recorded', 'accountingWaitingOverrunRecorded', 'own_allowance'],
    ['shared_capacity_in_use', 'accountingWaitingSharedCapacityInUse', 'shared'],
    ['no_payer', 'accountingWaitingNoAccount', 'setup'],
    ['more_than_one_payer', 'accountingWaitingMoreThanOneAccount', 'setup'],
  ] as const
  const forbidden = /worker|lease|fence|payer|reserv/i
  const seen = new Set<string>()
  for (const [reason, key, constraint] of cases) {
    fetch.mockImplementation(async () => view({ waiting: [reason], constraint }))
    const { unmount } = mount()
    await flush()
    const text = screen.getByRole('region').textContent ?? ''
    expect(text).toContain(word(key))
    expect(text).not.toMatch(forbidden)
    expect(text).not.toContain(P)
    expect(text).not.toContain(reason)
    expect(screen.getByText(word('accountingWaitingHeading'))).toBeTruthy()
    // The user can tell the own allowance from shared capacity, and nothing more about others.
    const own = screen.queryByText(word('accountingLimitOwn'))
    const shared = screen.queryByText(word('accountingLimitShared'))
    const setup = screen.queryByText('Usage limits need to be set up for your account. Ask the operator.')
    expect(!!own).toBe(constraint === 'own_allowance')
    expect(!!shared).toBe(constraint === 'shared')
    expect(!!setup).toBe(constraint === 'setup')
    expect(seen.has(word(key))).toBe(false)
    seen.add(word(key))
    unmount()
  }
  expect(seen.size).toBe(cases.length)
  // Every shipped string, in every language, is free of the internal vocabulary.
  const bundles: Record<string, Record<string, string>> = { en, zh, de, pl, fr, uk }
  for (const [lng, bundle] of Object.entries(bundles))
    for (const [key, value] of Object.entries(bundle)) {
      expect(key.startsWith(P), lng + ' ' + key).toBe(true)
      expect(value, lng + ' ' + key).not.toMatch(forbidden)
    }
  for (const bundle of Object.values(bundles))
    expect(Object.keys(bundle).sort()).toEqual(Object.keys(en).sort())
})

it('checks a closed disclosure once and revalidates it when opened', async () => {
  const record = summary(1), access = gate()
  const { update } = mount(record, access, false)
  await flush(10_000)
  expect(fetch).toHaveBeenCalledTimes(1)
  expect(screen.queryByRole('article')).toBeNull()
  fetch.mockImplementation(async () => Response.json(errorBody('not_found'), { status: 404 }))
  update(record, access, true)
  expect(screen.queryByRole('article')).toBeNull()
  await flush()
  expect(fetch).toHaveBeenCalledTimes(2)
  expect(screen.queryByRole('region')).toBeNull()
})
it('loads its strings lazily and never reads more often than every 2 s', async () => {
  // The floor holds across a fresh gate object (as after each availability read) and a view
  // that carries no interval of its own.
  const { update } = mount()
  await flush()
  expect(fetch).toHaveBeenCalledTimes(1)
  update(summary(1), gate())
  await flush(1)
  update(summary(1), gate())
  await flush(1998)
  expect(fetch).toHaveBeenCalledTimes(1)
  await flush(1)
  expect(fetch).toHaveBeenCalledTimes(2)
  // The feed advancing the parent reads at the earliest moment the floor allows, not sooner.
  await flush(500)
  update(summary(2))
  await flush(1499)
  expect(fetch).toHaveBeenCalledTimes(2)
  await flush(1)
  expect(fetch).toHaveBeenCalledTimes(3)
  cleanup()
  // Unsupported or denied stops the reads and shows nothing.
  for (const reply of [
    () => Response.json(errorBody('accounting_unsupported'), { status: 404 }),
    () => Response.json(errorBody('not_found'), { status: 404 }),
  ]) {
    fetch.mockClear()
    fetch.mockImplementation(async () => reply())
    mount()
    await flush()
    expect(screen.queryByRole('region')).toBeNull()
    expect(screen.queryByRole('status')).toBeNull()
    await flush(30000)
    expect(fetch).toHaveBeenCalledTimes(1)
    cleanup()
  }
  // The strings are not in the shared bundle and load per language on demand.
  expect(Object.keys(enApp).filter(key => key.startsWith(P))).toEqual([])
  fetch.mockImplementation(async () => view())
  vi.useRealTimers()
  await language.changeLanguage('de')
  mount()
  // German is not loaded yet: no section and no raw key, even though the read is under way.
  expect(screen.queryByRole('heading')).toBeNull()
  expect(screen.queryByText(/responsibilitiesAccounting\./)).toBeNull()
  expect(await screen.findByRole('heading', { name: title(de) })).toBeTruthy()
  // A later language change loads that language's bundle in turn.
  await act(() => language.changeLanguage('fr'))
  expect(await screen.findByRole('heading', { name: title(fr) })).toBeTruthy()
})
