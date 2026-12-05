import { act, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import WorkspaceProposal from '@/features/study-review/WorkspaceProposal'
import { reviewHref } from '@/features/study-review/model'
import { updateRecoveryPrincipal } from '@/lib/recovery-principal'

afterEach(() => {
  act(() => updateRecoveryPrincipal(null))
  vi.unstubAllGlobals()
})

it('shows the exact workspace and revision, then recovers the same request after disconnect', async () => {
  window.history.replaceState(null, '', '/responsibilities?dt_workspace=algebra')
  updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: 'adult' })
  sessionStorage.clear()
  const digest = 'a'.repeat(64)
  const scope = { principal: 'user:adult', workspace: 'algebra' }
  const target = { id: '7c6077c7-ca42-4583-b1de-ddd6d93d15cd', revision: 1 }
  const admissions: object[] = []
  vi.stubGlobal('fetch', vi.fn<typeof fetch>(async (url, init) => {
    const parsed = new URL(String(url), window.location.origin)
    expect(parsed.searchParams.get('dt_workspace')).toBe('algebra')
    const body = JSON.parse(String(init?.body))
    if (parsed.pathname.endsWith('/source')) {
      expect(body).toEqual({ filename: 'triangles.md' })
      return Response.json({ ...body, workspace_id: 'algebra', workspace_name: 'Algebra',
        source_revision: digest })
    }
    admissions.push(body)
    if (admissions.length === 1) throw Error('lost reply')
    return Response.json(target)
  }))
  const original = render(<WorkspaceProposal scope={scope} refresh={vi.fn()} />)
  fireEvent.change(screen.getByLabelText('Course filename'), { target: { value: 'triangles.md' } })
  fireEvent.click(screen.getByRole('button', { name: 'Review read scope' }))
  expect(await screen.findByText(digest)).toBeVisible()
  expect(screen.getByText(/Algebra \/ triangles.md/)).toBeVisible()
  expect(admissions).toHaveLength(0)
  fireEvent.click(screen.getByRole('button', { name: 'Ask for a folder proposal' }))
  await screen.findByRole('alert')
  original.unmount()
  render(<WorkspaceProposal scope={scope} refresh={vi.fn()} />)
  fireEvent.click(screen.getByRole('button', { name: 'Recover proposal' }))
  expect(await screen.findByRole('link', { name: 'Open proposal' })).toHaveAttribute('href', reviewHref(target, scope.workspace))
  expect(admissions).toHaveLength(2)
  expect(admissions[0]).toEqual({ filename: 'triangles.md', source_revision: digest, command_id: expect.any(String) })
  expect(admissions[1]).toEqual(admissions[0])
})
