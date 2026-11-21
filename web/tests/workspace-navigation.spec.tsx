import { act, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { createInstance } from 'i18next'
import { useState } from 'react'
import { I18nextProvider } from 'react-i18next'
import { expect, it, vi } from 'vitest'
import { WorkspaceNavigation } from '@/components/workspaces/WorkspaceNavigation'
import { WorkspaceRuntimeBoundary } from '@/components/workspaces/WorkspaceRuntimeBoundary'
import { WorkspaceSwitcher } from '@/components/workspaces/WorkspaceSwitcher'
import { selectWorkspace } from '@/lib/workspace-scope'
import { invalidateClientCache, withClientCache } from '@/lib/client-cache'
import { updateRecoveryPrincipal } from '@/lib/recovery-principal'
import { listWorkspaces } from '@/lib/workspaces-api'
import en from '@/locales/en/app.json'

const fixture = vi.hoisted(() => ({ push: vi.fn(), query: new URLSearchParams() }))
vi.mock('next/navigation', () => ({
  useRouter: () => ({ push: fixture.push }),
  usePathname: () => window.location.pathname,
  useSearchParams: () => fixture.query,
}))

it('waits for draft persistence and uses the router when a cross-workspace link changes the page', async () => {
  window.history.replaceState(null, '', '/chat?dt_workspace=first')
  let saved!: () => void
  const saving = new Promise<void>(resolve => { saved = resolve })
  const save = (event: Event) => (event as CustomEvent<Promise<void>[]>).detail.push(saving)
  window.addEventListener('deeptutor:before-workspace-switch', save)
  render(<><WorkspaceNavigation /><a href="/learning?dt_workspace=second">Second workspace</a></>)
  fireEvent.click(screen.getByText('Second workspace'))
  expect(fixture.push).not.toHaveBeenCalled()
  await act(async () => saved())
  expect(fixture.push).toHaveBeenCalledWith('/learning?dt_workspace=second')
  // A real document navigation would change location; only the router is called.
  expect(window.location.search).toBe('?dt_workspace=first')
  window.removeEventListener('deeptutor:before-workspace-switch', save)
})

it('commits a fresh chat workspace switch to browser history after draft transfer', async () => {
  window.history.replaceState(null, '', '/chat?dt_workspace=first')
  const originalLength = window.history.length
  let transferred!: () => void
  const transfer = new Promise<void>(resolve => { transferred = resolve })
  render(<WorkspaceNavigation />)

  const switching = selectWorkspace('second', '/chat?course=lesson#composer', { beforeNavigate: () => transfer })
  await act(async () => {})
  expect(window.location.search).toBe('?dt_workspace=first')
  expect(window.history.length).toBe(originalLength)

  await act(async () => { transferred(); await switching })
  expect(window.location.pathname + window.location.search + window.location.hash)
    .toBe('/chat?course=lesson&dt_workspace=second#composer')
  expect(window.history.length).toBe(originalLength + 1)
  expect(fixture.push).not.toHaveBeenCalled()
})

it('lets the latest navigation win when several switches await a draft', async () => {
  render(<WorkspaceNavigation />)
  const first = selectWorkspace('first', '/chat')
  const second = selectWorkspace('second', '/learning')
  await Promise.all([first, second])
  expect(fixture.push).toHaveBeenCalledExactlyOnceWith('/learning?dt_workspace=second')
})

it('resets content for query-only switches and back navigation, but retains it within one workspace', () => {
  function Content() {
    const [value, setValue] = useState('')
    return <input aria-label="Local state" value={value} onChange={event => setValue(event.target.value)} />
  }
  fixture.query = new URLSearchParams('dt_workspace=first')
  const view = render(<WorkspaceRuntimeBoundary><Content /></WorkspaceRuntimeBoundary>)
  fireEvent.change(screen.getByRole('textbox'), { target: { value: 'First workspace only' } })
  fixture.query = new URLSearchParams('dt_workspace=first&tab=files')
  view.rerender(<WorkspaceRuntimeBoundary><Content /></WorkspaceRuntimeBoundary>)
  expect(screen.getByRole('textbox')).toHaveValue('First workspace only')
  for (const scope of ['second', 'first']) {
    fixture.query = new URLSearchParams(`dt_workspace=${scope}`)
    view.rerender(<WorkspaceRuntimeBoundary><Content /></WorkspaceRuntimeBoundary>)
    expect(screen.getByRole('textbox')).toHaveValue('')
  }
})

it('does not let invalidated in-flight requests overwrite fresh cache entries', async () => {
  let finishOld!: (value: string) => void
  const old = withClientCache('scope-regression', () => new Promise<string>(resolve => { finishOld = resolve }))
  invalidateClientCache('scope-regression')
  await withClientCache('scope-regression', async () => 'fresh')
  finishOld('stale')
  await old
  expect(await withClientCache('scope-regression', async () => 'unexpected')).toBe('fresh')
})

it('coalesces registration reads within the current account and does not reuse another account’s catalog', async () => {
  const authenticate = (name: string) => updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: name })
  let finish!: (response: Response) => void
  const fetch = vi.fn()
    .mockImplementationOnce(() => new Promise<Response>(resolve => { finish = resolve }))
    .mockResolvedValueOnce(Response.json({ workspaces: [] }))
  vi.stubGlobal('fetch', fetch)
  invalidateClientCache('workspaces:')
  try {
    authenticate('alice')
    const first = listWorkspaces(true)
    const second = listWorkspaces(true)
    finish(Response.json({ workspaces: [{ workspace_id: 'private' }] }))
    await expect(first).resolves.toEqual([{ workspace_id: 'private' }])
    await expect(second).resolves.toEqual([{ workspace_id: 'private' }])
    expect(fetch).toHaveBeenCalledTimes(1)
    authenticate('bob')
    await expect(listWorkspaces()).resolves.toEqual([])
    expect(fetch).toHaveBeenCalledTimes(2)
  } finally {
    updateRecoveryPrincipal(null)
    invalidateClientCache('workspaces:')
    vi.unstubAllGlobals()
  }
})

it('shows checking and retryable workspace access before claiming a workspace is unavailable', async () => {
  const language = createInstance()
  await language.init({ lng: 'en', resources: { en: { translation: en } } })
  fixture.query = new URLSearchParams('dt_workspace=private')
  window.history.replaceState(null, '', '/chat?dt_workspace=private')
  updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: 'alice' })
  invalidateClientCache('workspaces:')
  let fail!: (reason: Error) => void
  const fetch = vi.fn()
    .mockImplementationOnce(() => new Promise<Response>((_resolve, reject) => { fail = reject }))
    .mockResolvedValueOnce(Response.json({ workspaces: [] }))
  vi.stubGlobal('fetch', fetch)
  const view = render(<I18nextProvider i18n={language}><WorkspaceSwitcher /></I18nextProvider>)
  try {
    expect(screen.getByRole('option', { name: 'Checking workspace access' })).toBeVisible()
    await act(async () => fail(Error('Connection timed out')))
    expect(screen.getByRole('option', { name: 'Could not check access' })).toBeVisible()
    expect(screen.queryByRole('option', { name: 'Workspace unavailable' })).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: en['responsibilities.retryRead'] }))
    await waitFor(() => expect(screen.getByRole('option', { name: 'Workspace unavailable' })).toBeVisible())
  } finally {
    view.unmount()
    updateRecoveryPrincipal(null)
    invalidateClientCache('workspaces:')
    vi.unstubAllGlobals()
  }
})
