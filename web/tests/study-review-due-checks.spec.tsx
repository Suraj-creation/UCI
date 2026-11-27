import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import DueChecks from '@/features/study-review/DueChecks'
import { StudyReviewInboxPage } from '@/features/study-review/StudyReviewInbox'
import { updateRecoveryPrincipal } from '@/lib/recovery-principal'

const { fetch } = vi.hoisted(() => ({ fetch: vi.fn<typeof globalThis.fetch>() }))
vi.mock('react-i18next', async () => {
  const locale = (await import('@/locales/en/app.json')).default as Record<string, string>
  return { useTranslation: () => ({ i18n: { language: 'en' }, t: (key: string, variables: Record<string, string | number> = {}) =>
    (locale[key] ?? key).replace(/{{(\w+)}}/g, (_, name) => String(variables[name] ?? '')) }) }
})

const scope = { principal: 'user:pilot', workspace: 'biology_lab' }
const review = '0fd57293-1f5e-478d-ad6c-d217a9315fe4'
const noticeId = 'a'.repeat(32)
const scheduled = Date.UTC(2026, 10, 23, 19, 20) / 1000
const due = scheduled + 12 * 3600
function notice(over: Record<string, unknown> = {}) {
  return {
    notice_id: noticeId, review_id: review, revision: 2, due_at: due, available_at: due + 60,
    href: '/responsibilities?study_review=' + review + '&revision=2&guided=1&dt_workspace=' + scope.workspace,
    why: { trigger: 'check_due', rule_id: 's1.check_due.v1', scheduled_at: scheduled, due_at: due,
      window: { tz: 'UTC', start: 480, end: 1260 } },
    // A response must never make the section show these.
    title: 'Derivative of ln x', source_title: 'Calculus notes',
    ...over,
  }
}
const list = (...items: object[]) => Response.json({ items, count: items.length })
const posts = () => fetch.mock.calls.filter(call => call[1]?.method === 'POST')
const gets = () => fetch.mock.calls.filter(call => !call[1]?.method || call[1].method === 'GET')

beforeEach(() => {
  window.history.replaceState(null, '', '/responsibilities?view=inbox&dt_workspace=' + scope.workspace)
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

it('lists an available notice with a cue-free row and three 44 px controls (AC-46)', async () => {
  fetch.mockResolvedValue(list(notice()))
  const view = render(<DueChecks scope={scope} />)
  const section = await screen.findByRole('region', { name: 'Due checks (1)' })
  expect(within(section).getByRole('heading', { name: 'Due checks (1)' })).toBeVisible()
  expect(section.textContent).toMatch(/^Due checks \(1\)Check from guided review · scheduled .+ · due since .+/)
  expect(section.textContent).not.toMatch(/ln x|Calculus|Study review/i)
  const open = within(section).getByRole('link', { name: 'Open' })
  expect(open).toHaveAttribute('href', '/responsibilities?study_review=' + review + '&revision=2&dt_workspace=' + scope.workspace + '&guided=1&entry=due_checks')
  expect(posts()).toHaveLength(0)
  for (const control of [open, within(section).getByRole('button', { name: 'Not now' }), within(section).getByRole('button', { name: 'Stop reminders' })]) {
    expect(control.className).toContain('min-h-11')
    expect(control.className).toMatch(/min-w-11|px-/)
  }
  // The list wraps at 320 px: wrapped flex rows, wrapping text, no fixed width or horizontal scroll.
  expect(view.container.innerHTML).not.toMatch(/overflow-x|w-\[\d+px\]|whitespace-nowrap/)
  expect(section.querySelector('li')!.className).toContain('flex-wrap')
  expect(section.querySelector('li p')!.className).toContain('[overflow-wrap:anywhere]')
  expect(fetch.mock.calls[0][0]).toContain('/api/study-reviews/notices')
  expect(String(fetch.mock.calls[0][0])).toContain('dt_workspace=' + scope.workspace)
})

it('builds the Open link from the review identity, never from a server-supplied href', async () => {
  fetch.mockResolvedValue(list(notice({ href: 'https://evil.example/steal' })))
  render(<DueChecks scope={scope} />)
  const open = await screen.findByRole('link', { name: 'Open' })
  expect(open.getAttribute('href')).toMatch(/^\/responsibilities\?/)
  expect(open.getAttribute('href')).not.toContain('evil')
})

it('shows nothing for no notice, an unavailable section, or a failed read', async () => {
  fetch.mockResolvedValueOnce(list())
  const empty = render(<DueChecks scope={scope} />)
  await waitFor(() => expect(gets()).toHaveLength(1))
  expect(empty.container.textContent).toBe('')
  empty.unmount()
  fetch.mockReset()
  fetch.mockResolvedValueOnce(Response.json({ detail: 'Not found' }, { status: 404 }))
  const denied = render(<DueChecks scope={scope} />)
  await waitFor(() => expect(gets()).toHaveLength(1))
  expect(denied.container.textContent).toBe('')
  denied.unmount()
  fetch.mockReset()
  fetch.mockResolvedValueOnce(new Response('x', { status: 500 }))
  const failed = render(<DueChecks scope={scope} />)
  await waitFor(() => expect(gets()).toHaveLength(1))
  expect(failed.container.textContent).toBe('')
})

it('Not now acknowledges once without recording an open, drops the row and announces only that result (AC-76)', async () => {
  fetch.mockImplementation(async (_url, init) => init?.method === 'POST'
    ? Response.json({ state: 'acknowledged', reason: 'not_now', available_at: due })
    : fetch.mock.calls.filter(call => call[1]?.method === 'POST').length ? list() : list(notice()))
  render(<DueChecks scope={scope} />)
  const section = await screen.findByRole('region', { name: 'Due checks (1)' })
  expect(screen.getByRole('status')).toHaveTextContent('')
  fireEvent.click(within(section).getByRole('button', { name: 'Not now' }))
  await waitFor(() => expect(screen.queryByRole('region', { name: /Due checks/ })).toBeNull())
  expect(posts()).toHaveLength(1)
  const [url, init] = posts()[0]
  expect(String(url)).toContain('/api/study-reviews/notices/' + noticeId + '/acknowledge')
  expect(JSON.parse(String(init!.body))).toEqual({ command_id: expect.stringMatching(/^[0-9a-f-]{36}$/), reason: 'not_now' })
  expect(screen.getByRole('status')).toHaveTextContent('Reminder dismissed')
})

it('Stop reminders posts stop and announces "Reminders stopped"', async () => {
  fetch.mockImplementation(async (_url, init) => init?.method === 'POST'
    ? Response.json({ state: 'suppressed', reason: 'opt_in_off', available_at: due }) : list(notice()))
  render(<DueChecks scope={scope} />)
  fireEvent.click(await screen.findByRole('button', { name: 'Stop reminders' }))
  await waitFor(() => expect(screen.getByRole('status')).toHaveTextContent('Reminders stopped'))
  expect(String(posts()[0][0])).toContain('/notices/' + noticeId + '/stop')
  expect(JSON.parse(String(posts()[0][1]!.body))).toEqual({ command_id: expect.stringMatching(/^[0-9a-f-]{36}$/) })
  expect(screen.queryByRole('button', { name: 'Stop reminders' })).toBeNull()
})

it('a failed action keeps the row, says nothing changed and retries with the same command id', async () => {
  let attempt = 0
  fetch.mockImplementation(async (_url, init) => {
    if (init?.method !== 'POST') return list(notice())
    attempt += 1
    return attempt === 1 ? new Response('boom', { status: 500 })
      : Response.json({ state: 'acknowledged', reason: 'not_now', available_at: due })
  })
  render(<DueChecks scope={scope} />)
  fireEvent.click(await screen.findByRole('button', { name: 'Not now' }))
  await waitFor(() => expect(screen.getByRole('status')).toHaveTextContent('Nothing changed'))
  // M1: the failure is also visible text inside the section, not only a screen-reader line.
  const section = screen.getByRole('region', { name: 'Due checks (1)' })
  expect(section).toBeVisible()
  expect(within(section).getByText(/couldn’t update that reminder. Nothing changed/)).toBeVisible()
  fireEvent.click(screen.getByRole('button', { name: 'Not now' }))
  await waitFor(() => expect(posts()).toHaveLength(2))
  expect(JSON.parse(String(posts()[1][1]!.body)).command_id).toBe(JSON.parse(String(posts()[0][1]!.body)).command_id)
})

it('a timed-out action shows the failure as visible text, keeps the row and clears on the next action (M1)', async () => {
  vi.useFakeTimers()
  let attempt = 0
  let finishRetry!: (response: Response) => void
  fetch.mockImplementation((_url, init) => {
    if (init?.method !== 'POST') return Promise.resolve(list(notice()))
    attempt += 1
    if (attempt > 1) return new Promise<Response>(resolve => { finishRetry = resolve })
    return new Promise((_resolve, reject) => init.signal!.addEventListener('abort', () => reject(new DOMException('aborted', 'AbortError'))))
  })
  render(<DueChecks scope={scope} />)
  await act(async () => { await vi.advanceTimersByTimeAsync(0) })
  fireEvent.click(screen.getByRole('button', { name: 'Not now' }))
  await act(async () => { await vi.advanceTimersByTimeAsync(10_500) })
  const section = screen.getByRole('region', { name: 'Due checks (1)' })
  expect(within(section).getByText(/Nothing changed/)).toBeVisible()
  expect(screen.getByRole('status')).toHaveTextContent('Nothing changed')
  expect(screen.getByRole('button', { name: 'Not now' })).not.toHaveAttribute('aria-disabled')
  fireEvent.click(screen.getByRole('button', { name: 'Not now' }))
  expect(within(section).queryByText(/Nothing changed/)).toBeNull()
  await act(async () => finishRetry(Response.json({ state: 'acknowledged', reason: 'not_now', available_at: due })))
})

it('an unmount during an action reports nothing', async () => {
  fetch.mockImplementation((_url, init) => init?.method !== 'POST' ? Promise.resolve(list(notice()))
    : new Promise((_resolve, reject) => init.signal!.addEventListener('abort', () => reject(new DOMException('aborted', 'AbortError')))))
  const view = render(<DueChecks scope={scope} />)
  fireEvent.click(await screen.findByRole('button', { name: 'Not now' }))
  const error = vi.spyOn(console, 'error').mockImplementation(() => undefined)
  view.unmount()
  await Promise.resolve()
  expect(error).not.toHaveBeenCalled()
  error.mockRestore()
})

it('uses aria-disabled while busy so the focused button keeps focus (m1)', async () => {
  fetch.mockImplementation((_url, init) => init?.method !== 'POST' ? Promise.resolve(list(notice()))
    : new Promise(() => undefined))
  render(<DueChecks scope={scope} />)
  const button = await screen.findByRole('button', { name: 'Not now' })
  button.focus()
  fireEvent.click(button)
  await waitFor(() => expect(button).toHaveAttribute('aria-disabled', 'true'))
  expect(button).not.toBeDisabled()
  expect(button).toHaveFocus()
  fireEvent.click(screen.getByRole('button', { name: 'Stop reminders' }))
  expect(posts()).toHaveLength(1)
})

it('moves focus to the next row Open link after an action, and to the confirmation when the list empties (m1)', async () => {
  const other = notice({ notice_id: 'b'.repeat(32), revision: 3 })
  fetch.mockImplementation(async (_url, init) => init?.method === 'POST'
    ? Response.json({ state: 'acknowledged', reason: 'not_now', available_at: due }) : list(notice(), other))
  render(<DueChecks scope={scope} />)
  const first = (await screen.findAllByRole('button', { name: 'Not now' }))[0]
  first.focus()
  fireEvent.click(first)
  await waitFor(() => expect(screen.getByRole('region', { name: 'Due checks (1)' })).toBeVisible())
  const rest = screen.getByRole('link', { name: 'Open' })
  expect(rest.getAttribute('href')).toContain('revision=3')
  await waitFor(() => expect(rest).toHaveFocus())
  fireEvent.click(screen.getByRole('button', { name: 'Stop reminders' }))
  const confirmation = await screen.findByText('Reminders stopped', { selector: 'p:not([role])' })
  await waitFor(() => expect(confirmation).toHaveFocus())
  expect(screen.queryByRole('region', { name: /Due checks/ })).toBeNull()
})

it('keeps the last rows while a focus reload is in flight and drops them at once when the reload is unavailable (m2)', async () => {
  let reads = 0
  let release: (response: Response) => void = () => undefined
  fetch.mockImplementation(() => {
    reads += 1
    return reads === 1 ? Promise.resolve(list(notice())) : new Promise<Response>(resolve => { release = resolve })
  })
  render(<DueChecks scope={scope} />)
  await screen.findByRole('region', { name: 'Due checks (1)' })
  act(() => { window.dispatchEvent(new Event('focus')) })
  await waitFor(() => expect(reads).toBe(2))
  expect(screen.getByRole('region', { name: 'Due checks (1)' })).toBeVisible()
  await act(async () => { release(Response.json({ detail: 'Not found' }, { status: 404 })) })
  await waitFor(() => expect(screen.queryByRole('region', { name: /Due checks/ })).toBeNull())
})

it('a 409 refreshes the list without a failure message', async () => {
  fetch.mockImplementation(async (_url, init) => init?.method === 'POST'
    ? Response.json({ detail: 'changed' }, { status: 409 })
    : gets().length > 1 ? list() : list(notice()))
  render(<DueChecks scope={scope} />)
  fireEvent.click(await screen.findByRole('button', { name: 'Not now' }))
  await waitFor(() => expect(screen.queryByRole('region', { name: /Due checks/ })).toBeNull())
  expect(screen.getByRole('status')).toHaveTextContent('')
})

it('Open acknowledges the notice as opened without blocking the link', async () => {
  fetch.mockImplementation(async (_url, init) => init?.method === 'POST'
    ? Response.json({ state: 'acknowledged', reason: 'opened', available_at: due }) : list(notice()))
  render(<DueChecks scope={scope} />)
  const open = await screen.findByRole('link', { name: 'Open' })
  open.addEventListener('click', event => event.preventDefault())
  fireEvent.click(open)
  await waitFor(() => expect(posts()).toHaveLength(1))
  expect(String(posts()[0][0])).toContain('/notices/' + noticeId + '/acknowledge')
  expect(JSON.parse(String(posts()[0][1]!.body))).toMatchObject({ reason: 'opened' })
  expect(screen.getByRole('status')).toHaveTextContent('')
})

it('refreshes every 30 s while visible and never announces a background change', async () => {
  vi.useFakeTimers()
  const other = notice({ notice_id: 'b'.repeat(32), revision: 3 })
  fetch.mockImplementation(async () => gets().length > 1 ? list(notice(), other) : list(notice()))
  render(<DueChecks scope={scope} />)
  await act(async () => { await vi.advanceTimersByTimeAsync(0) })
  expect(screen.getByRole('region', { name: 'Due checks (1)' })).toBeVisible()
  await act(async () => { await vi.advanceTimersByTimeAsync(29_000) })
  expect(gets()).toHaveLength(1)
  await act(async () => { await vi.advanceTimersByTimeAsync(1_500) })
  expect(gets()).toHaveLength(2)
  expect(posts()).toHaveLength(0)
  expect(screen.getByRole('region', { name: 'Due checks (2)' })).toBeVisible()
  expect(screen.getByRole('status')).toHaveTextContent('')
})

it('removes a due check once the workspace is archived or access is revoked (404 on the next read)', async () => {
  vi.useFakeTimers()
  fetch.mockImplementation(async () => gets().length > 1
    ? Response.json({ detail: 'Not found' }, { status: 404 }) : list(notice()))
  render(<DueChecks scope={scope} />)
  await act(async () => { await vi.advanceTimersByTimeAsync(0) })
  expect(screen.getByRole('link', { name: 'Open' })).toBeVisible()
  await act(async () => { await vi.advanceTimersByTimeAsync(30_500) })
  expect(screen.queryByRole('link', { name: 'Open' })).toBeNull()
  expect(screen.queryByRole('region', { name: /Due checks/ })).toBeNull()
})

it('puts Due checks above Ready in the study-review Inbox page', async () => {
  fetch.mockImplementation(async input => String(input).includes('/notices')
    ? list(notice()) : Response.json({ items: [] }))
  render(<StudyReviewInboxPage scope={scope} filter="ready" />)
  const due = await screen.findByRole('region', { name: 'Due checks (1)' })
  const ready = screen.getByRole('region', { name: 'Ready study reviews' })
  expect(due.compareDocumentPosition(ready) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
})

it('does not show Due checks on the saved-commands page', async () => {
  fetch.mockImplementation(async () => Response.json({ items: [] }))
  render(<StudyReviewInboxPage scope={scope} filter="commands" />)
  await screen.findByRole('region', { name: 'Saved study reviews' })
  expect(fetch.mock.calls.some(call => String(call[0]).includes('/notices'))).toBe(false)
})
