import '@testing-library/jest-dom/vitest'
import { act, cleanup, render, screen, waitFor, within } from '@testing-library/react'
import { createInstance } from 'i18next'
import { I18nextProvider } from 'react-i18next'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { EffectRevisionDiff } from '@/features/responsibilities/EffectRevisionDiff'
import { parseEffectDetail } from '@/features/responsibilities/effectsModel'
import { ensureEffectsStrings } from '@/features/responsibilities/effectsStrings'
import { RECOVERY_PRINCIPAL_CHANGED } from '@/lib/recovery-principal'
import { availability, owner, parentId, summary } from './fixtures/responsibilities'
import { effectStamp, historyViews, intentId, messagePayload } from './fixtures/responsibility-effects'

const i18n = createInstance()
const gate = { owner, availability, current: () => true }
const fetchMock = vi.fn<(url: string, options: RequestInit) => Promise<Response>>()
const history = historyViews()

function comparison(prior: unknown = history.historical, record = summary(1), access = gate) {
  return (
    <I18nextProvider i18n={i18n}>
      <EffectRevisionDiff
        prior={parseEffectDetail(prior)}
        gate={access}
        record={record}
        now={Date.parse(effectStamp)}
      />
    </I18nextProvider>
  )
}

beforeEach(async () => {
  await i18n.init({ lng: 'en', defaultNS: 'app', keySeparator: false })
  await ensureEffectsStrings(i18n, 'en')
  fetchMock.mockReset()
  vi.stubGlobal('fetch', fetchMock)
})

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

it('compares the exact historical message with the currently authorized action over a scoped GET', async () => {
  const current = history.current
  fetchMock.mockResolvedValueOnce(Response.json({
    ...current,
    permission: { ...current.permission, audience: 'test-new-audience' },
    action: { ...current.action, payload: { ...current.action.payload, audience: 'test-new-audience' } },
  }))
  const { container } = render(comparison())
  const region = within(await screen.findByRole('region', { name: 'Compare action versions' }))
  expect(await region.findByText('Current complete content')).toBeInTheDocument()
  expect(region.getByText(messagePayload().body, { normalizer: value => value })).toBeInTheDocument()
  for (const text of ['test-recipient', 'test-new-target', 'test-audience', 'test-new-audience']) {
    expect(region.getByText(text)).toBeInTheDocument()
  }
  expect(region.getByText('Awaiting human decision')).toBeInTheDocument()
  expect(region.getByText('Earlier review invalidated')).toBeInTheDocument()
  expect(region.getAllByText('Changed')).toHaveLength(4)
  expect(region.queryByRole('button')).toBeNull()
  expect(container.querySelector('img, iframe, script')).toBeNull()
  expect(fetchMock).toHaveBeenCalledTimes(1)
  const [url, options] = fetchMock.mock.calls[0]
  const path = new URL(url, location.origin)
  expect(path.pathname).toBe('/api/responsibilities/v1/responsibilities/' + parentId + '/effects/' + intentId)
  expect(path.searchParams.has('action_id')).toBe(false)
  expect(options.method).toBe('GET')
  expect(new Headers(options.headers).get('X-Responsibility-Context')).toBe(owner.reviewedContext)
})

it('compares the exact document replacements and expected versions', async () => {
  function document(detail: typeof history.current, expected_version: number, content: string) {
    const { subject: _subject, body: _body, audience: _audience, ...base } = messagePayload()
    const operation = 'document.update'
    const target = 'test-document'
    return {
      ...detail,
      intent: { ...detail.intent, operation, target },
      permission: { ...detail.permission, operation, target, audience: null },
      action: { ...detail.action, payload: {
        ...base, permission_id: detail.permission.permission_id, operation, target, expected_version, content,
      } },
    }
  }
  const old = document(history.historical, 47, 'Prior replacement text')
  fetchMock.mockResolvedValueOnce(Response.json(document(history.current, 48, 'Current replacement text')))
  render(comparison(old))
  expect(await screen.findByText('Current replacement text')).toBeInTheDocument()
  for (const text of ['Prior replacement text', '47', '48']) expect(screen.getByText(text)).toBeInTheDocument()
})

it('discards an in-flight current action when the parent cut changes', async () => {
  let respond!: (reply: Response) => void
  fetchMock.mockImplementationOnce(() => new Promise(resolve => { respond = resolve }))
  const panel = render(comparison())
  await waitFor(() => expect(respond).toBeDefined())
  const signal = fetchMock.mock.calls[0][1].signal
  panel.rerender(comparison(history.historical, { ...summary(1), control_version: 2 }))
  expect(signal?.aborted).toBe(true)
  await act(async () => respond(Response.json(history.current)))
  expect(screen.queryByText('Current complete content')).toBeNull()
  expect(screen.queryByText(messagePayload().body, { normalizer: value => value })).toBeNull()
})

it('refuses to render a current response for a different owner even when its intent and parent match', async () => {
  const view = history.current
  fetchMock.mockResolvedValueOnce(Response.json({
    ...view, action: { ...view.action, payload: { ...view.action.payload, account_id: 'somebody-else' } },
  }))
  render(comparison())
  expect(await screen.findByText('Current action comparison unavailable.')).toBeInTheDocument()
  expect(screen.queryByText('Current complete content')).toBeNull()
  expect(screen.queryByText(messagePayload().body, { normalizer: value => value })).toBeNull()
})

it('clears an already displayed comparison when the principal loses access', async () => {
  let authorized = true
  fetchMock.mockResolvedValueOnce(Response.json(history.current))
  render(comparison(history.historical, summary(1), { ...gate, current: () => authorized }))
  expect(await screen.findByText('Current complete content')).toBeInTheDocument()
  authorized = false
  act(() => window.dispatchEvent(new Event(RECOVERY_PRINCIPAL_CHANGED)))
  expect(screen.queryByRole('region', { name: 'Compare action versions' })).toBeNull()
})
