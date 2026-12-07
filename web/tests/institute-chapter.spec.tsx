import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { expect, it, vi } from 'vitest'
import { ChapterSession } from '@/components/learning/institute/ChapterSession'
import { instituteRequest, type SessionResponse } from '@/components/learning/institute/model'

vi.mock('@/hooks/useVoiceRecorder', () => ({ useVoiceRecorder: () => ({ state: 'idle' }) }))
vi.mock('@/components/learning/institute/model', async importOriginal => ({
  ...(await importOriginal<typeof import('@/components/learning/institute/model')>()),
  instituteRequest: vi.fn(),
}))

it('practices the prerequisite of the resumed teaching block', async () => {
  const chapter = {
    id: 'motion',
    title: 'Motion',
    anchor: '1',
    topics: [
      {
        id: 'velocity',
        title: 'Velocity',
        status: 'upcoming',
        prerequisites: [{ id: 'slope', title: 'Slope', status: 'untested' }],
      },
    ],
  }
  const subject = {
    id: 'physics',
    name: 'Physics',
    goal: '',
    chapters: [chapter],
    materials: [],
    last_chapter_id: chapter.id,
  }
  const result: SessionResponse = {
    subject,
    session: {
      id: 'saved',
      chapter_id: chapter.id,
      revision: 3,
      mode: 'steps',
      completed: false,
      block_index: 0,
      blocks: [
        {
          id: 'b1',
          topic_id: 'velocity',
          prerequisite_id: 'slope',
          text: 'Slope is rise divided by run.',
          citations: [],
        },
      ],
      pending_check: null,
      notes: [],
      questions: [],
      evidence: [],
    },
  }
  vi.mocked(instituteRequest).mockResolvedValue(result)
  render(<ChapterSession subject={subject} chapter={chapter} updateSubject={vi.fn()} />)
  await screen.findByRole('heading', { name: 'Slope' })
  fireEvent.change(screen.getByLabelText('Ask about this chapter'), {
    target: { value: 'Why is this a ratio?' },
  })
  vi.mocked(instituteRequest).mockResolvedValueOnce({
    ...result,
    session: {
      ...result.session,
      revision: 4,
      pending_check: {
        id: 'check-1',
        prompt: 'Which ratio is slope?',
        choices: ['Rise over run', 'Run over rise'],
      },
    },
  })
  fireEvent.click(screen.getByRole('button', { name: 'Practice', exact: true }))
  await waitFor(() =>
    expect(instituteRequest).toHaveBeenCalledWith(
      '/subjects/physics/chapters/motion/actions',
      expect.objectContaining({
        action: 'practice',
        topic_id: 'velocity',
        prerequisite_id: 'slope',
        expected_revision: 3,
      }),
      expect.anything()
    )
  )
  const submit = await screen.findByRole('button', { name: 'Check answer' })
  expect((submit as HTMLButtonElement).disabled).toBe(true)
  expect(screen.queryByRole('textbox')).toBeNull()
  fireEvent.click(screen.getAllByRole('radio')[0])
  fireEvent.click(submit)
  await waitFor(() =>
    expect(instituteRequest).toHaveBeenCalledWith(
      '/subjects/physics/chapters/motion/actions',
      expect.objectContaining({ action: 'answer', text: 'Rise over run', check_id: 'check-1' }),
      expect.anything()
    )
  )
  expect(
    ((await screen.findByLabelText('Ask about this chapter')) as HTMLTextAreaElement).value
  ).toBe('Why is this a ratio?')
})
