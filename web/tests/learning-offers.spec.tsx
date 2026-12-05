import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import LearningOfferPreview from '@/features/learning-offers/LearningOfferPreview'
import LearningOffersPage from '@/features/learning-offers/LearningOffersPage'
import { useLearningOffers } from '@/features/learning-offers/useLearningOffers'
import { updateRecoveryPrincipal } from '@/lib/recovery-principal'

const { fetch, push } = vi.hoisted(() => ({ fetch: vi.fn<typeof globalThis.fetch>(), push: vi.fn() }))
vi.mock('next/navigation', () => ({ useRouter: () => ({ push }), useSearchParams: () => new URLSearchParams(window.location.search) }))
vi.mock('@/components/workspaces/WorkspaceScopeLabel', () => ({
  WorkspaceScopeLabel: ({ workspace }: { workspace: string }) => workspace,
}))
vi.mock('react-i18next', async () => {
  const locale = (await import('@/locales/en/app.json')).default as Record<string, string>
  return { useTranslation: () => ({
    i18n: { language: 'en' },
    t: (key: string, variables: Record<string, string | number> = {}) =>
      (locale[key] ?? key).replace(/{{(\w+)}}/g, (_, name) => String(variables[name] ?? '')),
  }) }
})

const workspace = 'biology-lab'
const principal = 'user:learner'
const goodUrl = '/learning/mastery/photosynthesis?dt_workspace=biology-lab'
const checked = 1795348800
const mastery = {
  id: 'offer-master', kind: 'mastery', title: 'Electron transport', source_title: 'Cell biology',
  status: 'available', wake_at: null, due_at: checked - 3600,
  checked_at: checked, evidence_at: checked - 86400, version: 4,
}
const practice = {
  ...mastery, id: 'offer-practice', kind: 'practice', title: 'ATP synthase',
  source_title: 'Respiration quiz', version: 1,
}
const base = {
  phase: 'visible',
  preferences: {
    revision: 7, enabled: true, sources: ['mastery', 'practice'], days: [0, 1, 2, 3, 4, 5, 6],
    start_minute: 0, end_minute: 1440, daily_cap: 2, timezone: 'UTC',
  },
  items: [mastery, practice],
  history: [],
  sources: [
    { kind: 'mastery', status: 'checked', checked_at: checked },
    { kind: 'practice', status: 'checked', checked_at: checked },
  ],
}

function Page() {
  const controller = useLearningOffers(workspace, principal)
  return <LearningOffersPage workspace={workspace} controller={controller} />
}

beforeEach(() => {
  window.history.replaceState(null, '', '/responsibilities?view=inbox&filter=offers&dt_workspace=' + workspace)
  updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: 'learner' })
  fetch.mockReset()
  push.mockReset()
  vi.stubGlobal('fetch', fetch)
})

afterEach(() => {
  cleanup()
  vi.useRealTimers()
  updateRecoveryPrincipal(null)
  vi.unstubAllGlobals()
})

it('shows one inline suggestion and opens the server-provided scoped objective after checking its version', async () => {
  fetch.mockImplementation(async (input, options) => {
    const url = new URL(String(input), window.location.origin)
    expect(url.searchParams.get('dt_workspace')).toEqual(workspace)
    if (options?.method === 'POST') {
      expect(url.pathname).toBe('/api/learning-offers/offer-master/action')
      expect(JSON.parse(String(options.body))).toEqual({ action: 'open', version: 4 })
      return Response.json({ href: goodUrl })
    }
    return Response.json(base)
  })
  render(<LearningOfferPreview workspace={workspace} principal={principal} />)
  expect(await screen.findByRole('heading', { name: 'Electron transport' })).toBeVisible()
  expect(screen.queryByText('ATP synthase')).not.toBeInTheDocument()
  expect(screen.queryByText('Manage suggestion')).not.toBeInTheDocument()
  const card = screen.getByTestId('offer-offer-master')
  fireEvent.click(within(card).getByText('Why this suggestion?'))
  expect(within(card).getByText('Cell biology')).toBeVisible()
  expect(screen.getByRole('link', { name: 'All study suggestions' })).toHaveAttribute('href', '/responsibilities?view=inbox&filter=offers&dt_workspace=' + workspace)
  fireEvent.click(screen.getByRole('button', { name: 'Review this objective' }))
  await waitFor(() => expect(push).toHaveBeenCalledWith(goodUrl))
})

it('retries one lost open response with the exact same offer and version', async () => {
  const requests: Array<[string, string]> = []
  fetch.mockImplementation(async (input, options) => {
    if (options?.method !== 'POST') return Response.json(base)
    requests.push([String(input), String(options.body)])
    if (requests.length === 1) throw new TypeError('Response lost')
    return Response.json({ href: goodUrl })
  })
  render(<LearningOfferPreview workspace={workspace} principal={principal} />)
  fireEvent.click(await screen.findByRole('button', { name: 'Review this objective' }))
  await waitFor(() => expect(push).toHaveBeenCalledWith(goodUrl))
  expect(requests).toEqual([
    ['/api/learning-offers/offer-master/action?dt_workspace=biology-lab', '{"action":"open","version":4}'],
    ['/api/learning-offers/offer-master/action?dt_workspace=biology-lab', '{"action":"open","version":4}'],
  ])
})

it('shows exact provenance and an unavailable approved source in the Inbox', async () => {
  fetch.mockImplementation(async () => Response.json({
    ...base, items: [mastery],
    sources: [base.sources[0], { kind: 'practice', status: 'unavailable', checked_at: checked }],
  }))
  render(<Page />)
  expect(await screen.findByRole('heading', { name: 'Electron transport' })).toBeVisible()
  const card = screen.getByTestId('offer-offer-master')
  fireEvent.click(within(card).getByText('Why this suggestion?'))
  expect(within(card).getByText('Cell biology')).toBeVisible()
  expect(within(card).getByText('This objective is due for a spaced review.')).toBeVisible()
  expect(within(card).getByText('Last checked')).toBeVisible()
  expect(within(card).getByText('Learning evidence')).toBeVisible()
  expect(screen.getByText('Couldn’t check Practice')).toBeVisible()
})

it('consents in shadow mode and submits exactly the loaded preference revision', async () => {
  const preferences = { ...base.preferences, revision: 0, enabled: false }
  fetch.mockImplementation(async (input, options) => {
    const url = new URL(String(input), window.location.origin)
    if (options?.method === 'PUT') {
      expect(url.pathname).toBe('/api/learning-offers/preferences')
      const next = JSON.parse(String(options.body))
      expect(next).toEqual({ ...preferences, enabled: true, sources: ['mastery'], daily_cap: 3 })
      return Response.json({ ...base, phase: 'shadow', items: [], preferences: { ...next, revision: 1 } })
    }
    return Response.json({ ...base, phase: 'shadow', items: [], preferences })
  })
  render(<Page />)
  await screen.findByText('Study suggestions are off in this workspace.')
  fireEvent.click(screen.getByRole('button', { name: 'Offer settings' }))
  fireEvent.click(screen.getByRole('checkbox', { name: 'Practice' }))
  fireEvent.change(screen.getByRole('combobox', { name: 'Daily limit' }), { target: { value: '3' } })
  fireEvent.click(screen.getByRole('button', { name: 'Turn on suggestions' }))
  expect(await screen.findByText('Preferences saved.')).toBeVisible()
  const settings = screen.getByRole('button', { name: 'Offer settings' })
  expect(settings).toHaveAttribute('aria-expanded', 'false')
  expect(settings).toHaveFocus()
  expect(screen.queryByRole('form', { name: 'Offer settings' })).not.toBeInTheDocument()
})

it('asks before stopping a source and allows cancellation without a request', async () => {
  const stopped = vi.fn()
  fetch.mockImplementation(async (_input, options) => {
    if (options?.method === 'POST') {
      stopped(JSON.parse(String(options.body)))
      return Response.json({ href: null })
    }
    return Response.json({ ...base, items: stopped.mock.calls.length ? [] : [mastery] })
  })
  render(<Page />)
  const card = await screen.findByTestId('offer-offer-master')
  fireEvent.click(within(card).getByText('Manage suggestion'))
  fireEvent.click(within(card).getByRole('button', { name: 'Stop Mastery suggestions' }))
  expect(within(card).getByText('You can turn this source back on in Offer settings.')).toBeVisible()
  expect(stopped).not.toHaveBeenCalled()
  const cancel = within(card).getByRole('button', { name: 'Cancel' })
  expect(cancel).toHaveFocus()
  fireEvent.click(cancel)
  const stop = within(card).getByRole('button', { name: 'Stop Mastery suggestions' })
  expect(stop).toHaveFocus()
  expect(stopped).not.toHaveBeenCalled()
  fireEvent.click(stop)
  fireEvent.click(within(card).getByRole('button', { name: 'Stop suggestions' }))
  expect(await screen.findByText('Suggestions from that source are off.')).toBeVisible()
  expect(stopped).toHaveBeenCalledExactlyOnceWith({ action: 'stop_kind', version: 4 })
})

it('requires at least one saved day even when suggestions are turned off', async () => {
  fetch.mockImplementation(async () => Response.json(base))
  render(<Page />)
  fireEvent.click(await screen.findByRole('button', { name: 'Offer settings' }))
  fireEvent.click(screen.getByRole('checkbox', { name: 'Show study suggestions in this workspace' }))
  const days = screen.getByRole('group', { name: 'Days to show suggestions' })
  for (const day of within(days).getAllByRole('checkbox')) fireEvent.click(day)
  expect(screen.getByText('Select at least one day.')).toBeVisible()
  expect(screen.getByRole('button', { name: 'Save preferences' })).toBeDisabled()
})

it('revalidates a conflict and never leaves a withdrawn offer on screen', async () => {
  let reads = 0
  fetch.mockImplementation(async (_input, options) => {
    if (options?.method === 'POST') {
      expect(JSON.parse(String(options.body))).toEqual({ action: 'snooze_hour', version: 4 })
      return new Response(null, { status: 409 })
    }
    reads += 1
    return Response.json({ ...base, items: reads === 1 ? [mastery] : [] })
  })
  render(<Page />)
  expect(await screen.findByText('Electron transport')).toBeVisible()
  fireEvent.click(screen.getByText('Manage suggestion'))
  fireEvent.click(screen.getByRole('button', { name: 'Snooze for one hour' }))
  expect(await screen.findByText('This changed on another device. The list is up to date.')).toBeVisible()
  await waitFor(() => expect(screen.queryByText('Electron transport')).not.toBeInTheDocument())
})

it('reverses an active correction using its exact history version', async () => {
  let undone = false
  fetch.mockImplementation(async (input, options) => {
    if (options?.method === 'POST') {
      expect(String(input)).toContain('/offer-master/action')
      expect(JSON.parse(String(options.body))).toEqual({ action: 'undo', version: 8 })
      undone = true
      return Response.json({ href: null })
    }
    return Response.json({ ...base, items: undone ? [mastery] : [], history: [{
      id: 9, offer_id: mastery.id, title: mastery.title, kind: 'mastery',
      status: 'corrected', reason: 'already_know', at: checked, undo_version: undone ? null : 8,
    }] })
  })
  render(<Page />)
  const history = await screen.findByRole('region', { name: 'Offer history' })
  fireEvent.click(within(history).getByRole('button', { name: 'Undo' }))
  expect(await screen.findByRole('heading', { name: 'Electron transport' })).toBeVisible()
  expect(within(history).queryByRole('button', { name: 'Undo' })).not.toBeInTheDocument()
})

it('clears protected titles on a revoked read and ignores a late previous-account response', async () => {
  fetch.mockImplementationOnce(async () => Response.json(base))
  fetch.mockImplementationOnce(async () => new Response(null, { status: 404 }))
  let finish: (response: Response) => void = () => {}
  fetch.mockImplementationOnce(() => new Promise(resolve => { finish = resolve }))
  render(<Page />)
  expect(await screen.findByText('Electron transport')).toBeVisible()
  fireEvent.focus(window)
  expect(await screen.findByText('Study suggestions are unavailable.')).toBeVisible()
  expect(screen.queryByText('Electron transport')).not.toBeInTheDocument()
  fireEvent.focus(window)
  await waitFor(() => expect(fetch).toHaveBeenCalledTimes(3))
  act(() => updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: 'other' }))
  await act(async () => finish(Response.json(base)))
  expect(screen.queryByText('Electron transport')).not.toBeInTheDocument()
})

it('rechecks a restored auth snapshot before showing the same account’s offers and unlocks aborted actions', async () => {
  let reads = 0
  let confirm: (response: Response) => void = () => {}
  let oldAction: (response: Response) => void = () => {}
  fetch.mockImplementation(async (_input, options) => {
    if (options?.method === 'POST') return new Promise(resolve => { oldAction = resolve })
    reads += 1
    if (reads === 1) return Response.json(base)
    return new Promise(resolve => { confirm = resolve })
  })
  render(<Page />)
  fireEvent.click(await screen.findByRole('button', { name: 'Review this objective' }))
  expect(screen.getByRole('button', { name: 'Review this objective' })).toBeDisabled()

  act(() => updateRecoveryPrincipal(null, 'unavailable'))
  expect(screen.queryByText('Electron transport')).not.toBeInTheDocument()
  act(() => updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: 'learner' }))
  expect(screen.queryByText('Electron transport')).not.toBeInTheDocument()
  await act(async () => confirm(Response.json(base)))
  expect(await screen.findByRole('button', { name: 'Review this objective' })).toBeEnabled()

  await act(async () => oldAction(Response.json({ href: goodUrl })))
  expect(push).not.toHaveBeenCalled()
})

const correctionProjection = { ...base, items: [], history: [{
  id: 10, offer_id: mastery.id, title: mastery.title, kind: 'mastery',
  status: 'corrected', reason: 'already_know', at: checked, undo_version: 8,
}] }

it('loads Offer History even when a full read takes longer than the compact preview deadline', async () => {
  vi.useFakeTimers()
  fetch.mockImplementation((_input, options) => new Promise((resolve, reject) => {
    const finish = setTimeout(() => resolve(Response.json(correctionProjection)), 9_000)
    options?.signal?.addEventListener('abort', () => {
      clearTimeout(finish)
      reject(options.signal?.reason)
    }, { once: true })
  }))
  render(<Page />)
  await act(async () => { await vi.advanceTimersByTimeAsync(9_000) })
  const history = screen.getByRole('region', { name: 'Offer history' })
  expect(history).toHaveTextContent('Electron transport')
  expect(within(history).getByRole('button', { name: 'Undo' })).toBeEnabled()
})

it('keeps one in-flight history read when phone foreground events arrive together', async () => {
  let finish: (response: Response) => void = () => {}
  fetch.mockImplementation(() => new Promise(resolve => { finish = resolve }))
  render(<Page />)
  expect(fetch).toHaveBeenCalledTimes(1)
  const signal = fetch.mock.calls[0][1]?.signal
  fireEvent.focus(window)
  fireEvent(document, new Event('visibilitychange'))
  fireEvent(window, new Event('online'))
  expect(signal?.aborted).toBe(false)
  expect(fetch).toHaveBeenCalledTimes(1)
  await act(async () => finish(Response.json(correctionProjection)))
  expect(await screen.findByRole('region', { name: 'Offer history' })).toHaveTextContent('Electron transport')
})
