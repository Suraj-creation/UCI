import React from 'react'
import { createInstance } from 'i18next'
import { I18nextProvider } from 'react-i18next'
import { act, cleanup, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { AccountingSection } from '@/features/responsibilities/AccountingSection'
import { ensureAccountingStrings } from '@/features/responsibilities/accountingStrings'
import { combinedView, combinedUnit, planningHeldView } from './fixtures/responsibility-effects'
import { availability, owner, summary } from './fixtures/responsibilities'
import enApp from '@/locales/en/app.json'
let language = createInstance()
const P = 'responsibilitiesAccounting.'
beforeEach(async () => {
  language = createInstance()
  await language.init({
    lng: 'en',
    fallbackLng: 'en',
    ns: ['app'],
    defaultNS: 'app',
    keySeparator: false,
    resources: { en: { app: { ...enApp } } },
    interpolation: { escapeValue: false },
  })
  await ensureAccountingStrings(language, 'en')
  vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout', 'Date'] })
})
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  vi.useRealTimers()
})
it('renders combined exact totals, original-work attribution, remaining recovery and quarantines without rounding', async () => {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () =>
      Response.json(
        combinedView({
          units: ['attempts', 'bytes', 'fixture_units', 'execution_slots'].map(u =>
            combinedUnit(
              u,
              u === 'fixture_units'
                ? { uncertain: '15', recovery_remaining: '7', remaining: '0', over_limit: '2' }
                : {}
            )
          ),
          payer_quarantined: true,
          provider_quarantined: true,
          waiting: ['payer_evidence_conflict'],
        })
      )
    )
  )
  render(
    <I18nextProvider i18n={language}>
      <AccountingSection
        gate={{ owner, availability, current: () => true }}
        record={summary(1)}
      />
    </I18nextProvider>
  )
  await act(async () => {
    await vi.advanceTimersByTimeAsync(0)
  })
  expect(screen.getByText(language.t(P + 'accountingCombinedCoverage'))).toBeTruthy()
  const totals = screen.getByRole('group', { name: language.t(P + 'accountingCombinedTotals') })
  expect(within(totals).getAllByText('9,007,199,254,740,993')).toHaveLength(4)
  expect(within(totals).getByText('7')).toBeTruthy()
  expect(within(totals).getByText('15')).toBeTruthy()
  // The protected recovery partition is included in v1.1 `remaining`, so this total
  // cannot inherit v1.0's claim that the entire amount is available for new work.
  expect(
    within(totals).getAllByText(language.t(P + 'accountingCombinedRemaining'))
  ).toHaveLength(4)
  expect(within(totals).queryByText(language.t(P + 'accountingRemaining'))).toBeNull()
  expect(screen.getByText(language.t(P + 'accountingPayerQuarantined'))).toBeTruthy()
  expect(screen.getByText(language.t(P + 'accountingProviderQuarantined'))).toBeTruthy()
  for (const source of ['Planning', 'Content', 'Preparation', 'Effect', 'Recovery'])
    expect(screen.getByText(language.t(P + 'accountingSource' + source))).toBeTruthy()
})

it('shows the planning-held execution place as unavailable and attributes it to planning', async () => {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => Response.json(planningHeldView()))
  )
  render(
    <I18nextProvider i18n={language}>
      <AccountingSection
        gate={{ owner, availability, current: () => true }}
        record={summary(1)}
      />
    </I18nextProvider>
  )
  await act(async () => {
    await vi.advanceTimersByTimeAsync(0)
  })
  const totals = screen.getByRole('group', { name: language.t(P + 'accountingCombinedTotals') })
  const slot = within(totals).getByRole('article', {
    name: language.t(P + 'accountingExecutionSlots'),
  })
  expect(
    within(slot).getByText(language.t(P + 'accountingAllowance')).nextElementSibling
      ?.textContent
  ).toBe('1')
  expect(
    within(slot).getByText(language.t(P + 'accountingCombinedReserved')).nextElementSibling
      ?.textContent
  ).toBe('1')
  expect(
    within(slot).getByText(language.t(P + 'accountingCombinedRemaining')).nextElementSibling
      ?.textContent
  ).toBe('0')
  const planning = screen
    .getByText(language.t(P + 'accountingSourcePlanning'))
    .closest('details')!
  planning.open = true
  const attributedSlot = within(planning).getByRole('article', {
    name: language.t(P + 'accountingExecutionSlots'),
  })
  expect(
    within(attributedSlot).getByText(language.t(P + 'accountingCombinedReserved'))
      .nextElementSibling?.textContent
  ).toBe('1')
})

it('explains shared occupancy without naming another parent or account', async () => {
  const own = planningHeldView()
  const units = (own.units as ReturnType<typeof combinedUnit>[]).map(unit => ({
    ...unit,
    consumed: '0',
    reserved: '0',
    recovery_remaining: unit.unit === 'fixture_units' ? '8' : '0',
    remaining: unit.allowance,
  }))
  const attribution = own.attribution.map(source => ({
    ...source,
    units: source.units.map(unit => ({
      ...unit,
      consumed: '0',
      reserved: '0',
      recovery_remaining: '0',
      remaining: unit.allowance,
    })),
  }))
  vi.stubGlobal(
    'fetch',
    vi.fn(async () =>
      Response.json({ ...own, units, attribution, waiting: ['shared_capacity_in_use'] })
    )
  )
  render(
    <I18nextProvider i18n={language}>
      <AccountingSection
        gate={{ owner, availability, current: () => true }}
        record={summary(1)}
      />
    </I18nextProvider>
  )
  await act(async () => {
    await vi.advanceTimersByTimeAsync(0)
  })
  expect(screen.getByText(language.t(P + 'accountingLimitShared'))).toBeTruthy()
  const totals = screen.getByRole('group', { name: language.t(P + 'accountingCombinedTotals') })
  const slot = within(totals).getByRole('article', {
    name: language.t(P + 'accountingExecutionSlots'),
  })
  expect(
    within(slot).getByText(language.t(P + 'accountingCombinedReserved')).nextElementSibling
      ?.textContent
  ).toBe('0')
  expect(
    within(slot).getByText(language.t(P + 'accountingCombinedRemaining')).nextElementSibling
      ?.textContent
  ).toBe('1')
  expect(screen.queryByText(language.t(P + 'accountingPayerQuarantined'))).toBeNull()
})
