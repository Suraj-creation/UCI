import { act, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import { PracticeBriefControls } from '@/features/study-review/StudyBriefControls'
import { updateRecoveryPrincipal } from '@/lib/recovery-principal'

afterEach(() => {
  act(() => updateRecoveryPrincipal(null))
  vi.unstubAllGlobals()
})

it('shows the enrolled placement and pins its generation when the learner selects it', async () => {
  window.history.replaceState(null, '', '/learning/practice?question=7&dt_workspace=course')
  updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: 'learner' })
  sessionStorage.clear()
  const worker = { worker_id: 'w_course', generation: 3 }
  const target = { id: 'bcc86566-8549-4831-9b85-72974ed68296', revision: 1 }
  const digest = 'a'.repeat(64)
  const commands: object[] = []
  vi.stubGlobal('fetch', vi.fn<typeof fetch>(async (url, init) => {
    if (String(url).includes('/availability')) return Response.json({ enabled: true })
    if (String(url).includes('/source')) return Response.json({ practice_entry_id: 7, source_label: 'Geometry',
      source_revision: digest, worker })
    commands.push(JSON.parse(String(init?.body)))
    return Response.json(target)
  }))
  render(<PracticeBriefControls workspace="course" entryId={7} />)
  fireEvent.click(await screen.findByRole('button', { name: 'Prepare a study brief' }))
  fireEvent.change(await screen.findByRole('combobox'), { target: { value: 'managed' } })
  expect(screen.getByText(/Only this approved question/)).toBeVisible()
  fireEvent.click(screen.getByRole('button', { name: 'Start study brief' }))
  await screen.findByRole('link', { name: 'Open study brief' })
  expect(commands).toEqual([{ command_id: expect.any(String), practice_entry_id: 7, source_revision: digest,
    placement: { ...worker, host: 'managed' } }])
})
