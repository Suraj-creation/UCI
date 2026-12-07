import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { expect, it, vi } from 'vitest'
import { ChapterSession } from '@/components/learning/institute/ChapterSession'
import { instituteRequest, type SessionResponse } from '@/components/learning/institute/model'

vi.mock('@/components/learning/institute/model', async importOriginal => ({
  ...(await importOriginal<typeof import('@/components/learning/institute/model')>()),
  instituteRequest: vi.fn(),
}))

it('keeps the chapter composer available while answering session practice', async () => {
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
      mode: 'chat',
      completed: false,
      block_index: 0,
      blocks: [
        {
          id: 'b1',
          topic_id: 'velocity',
          prerequisite_id: 'slope',
          text: 'Slope is rise divided by run.',
          lesson_version: 2,
          citations: [
            { title: 'Motion', anchor: '1', source_id: 'core', quote: 'Rise divided by run.' },
          ],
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
  fireEvent.change(screen.getByLabelText('Ask about this part'), {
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
        text: 'session',
        expected_revision: 3,
      }),
      expect.anything()
    )
  )
  const submit = await screen.findByRole('button', { name: 'Check answer' })
  expect((submit as HTMLButtonElement).disabled).toBe(true)
  expect((screen.getByLabelText('Ask about this part') as HTMLTextAreaElement).value).toBe(
    'Why is this a ratio?'
  )
  fireEvent.click(screen.getByRole('group', { name: 'Your answer' }).querySelector('input')!)
  fireEvent.click(submit)
  await waitFor(() =>
    expect(instituteRequest).toHaveBeenCalledWith(
      '/subjects/physics/chapters/motion/actions',
      expect.objectContaining({ action: 'answer', text: 'Rise over run', check_id: 'check-1' }),
      expect.anything()
    )
  )
  expect(((await screen.findByLabelText('Ask about this part')) as HTMLTextAreaElement).value).toBe(
    'Why is this a ratio?'
  )
  const composer = screen.getByRole('form', { name: 'Chapter composer' })
  expect(composer.contains(screen.getByRole('radio', { name: 'Quiet' }))).toBe(true)
  vi.mocked(instituteRequest).mockResolvedValueOnce({
    ...result,
    session: { ...result.session, mode: 'steps', revision: 5 },
  })
  fireEvent.click(screen.getByRole('radio', { name: 'Step by step' }))
  await waitFor(() =>
    expect((screen.getByRole('radio', { name: 'Step by step' }) as HTMLInputElement).checked).toBe(
      true
    )
  )
  vi.mocked(instituteRequest).mockResolvedValueOnce({
    ...result,
    session: {
      ...result.session,
      mode: 'steps',
      revision: 6,
      questions: [
        {
          id: 'q1',
          mode: 'chat',
          block_id: 'b1',
          text: 'What is slope?',
          answer: 'The change in rise over run.',
        },
        {
          id: 'q2',
          mode: 'steps',
          block_id: 'b1',
          text: 'Why is this a ratio?',
          answer: '1. Find the rise.\n\n2. Find the run.\n\n3. Divide.',
        },
      ],
    },
  })
  fireEvent.click(screen.getByRole('button', { name: 'Send question' }))
  await waitFor(() =>
    expect(instituteRequest).toHaveBeenCalledWith(
      '/subjects/physics/chapters/motion/actions',
      expect.objectContaining({ action: 'question', block_id: 'b1', text: 'Why is this a ratio?' }),
      expect.anything()
    )
  )
  expect(await screen.findByText('The change in rise over run.')).toBeTruthy()
  expect(await screen.findByText('Find the rise.')).toBeTruthy()
  expect(screen.queryByText('Find the run.')).toBeNull()
  fireEvent.click(screen.getByRole('button', { name: 'Next step', exact: true }))
  expect(await screen.findByText('Find the run.')).toBeTruthy()
  expect(screen.queryByText('Divide.')).toBeNull()
})

it('keeps saved topics navigable, reveals notes on demand, and continues below the current part thread', async () => {
  const chapter = {
    id: 'calculus',
    title: 'Differential calculus',
    anchor: '14',
    topics: [
      { id: 'powers', title: 'Power rule', status: 'covered', prerequisites: [] },
      { id: 'products', title: 'Product rule', status: 'covered', prerequisites: [] },
    ],
  }
  const subject = {
    id: 'engineering',
    name: 'Engineering',
    goal: '',
    chapters: [chapter],
    materials: [],
    last_chapter_id: chapter.id,
  }
  const citation = {
    title: 'Engineering Mathematics.pdf',
    anchor: '14',
    source_id: 'book',
    quote: 'The derivative of a power uses its exponent.',
  }
  const blocks = [
    {
      id: 'first',
      topic_id: 'powers',
      lesson_version: 2,
      text: 'Start with a power of x.',
      citations: [citation],
    },
    {
      id: 'second',
      topic_id: 'products',
      lesson_version: 2,
      text: 'Differentiate the two factors separately.',
      citations: [citation],
    },
  ]
  const result: SessionResponse = {
    subject,
    session: {
      id: 'saved-calculus',
      chapter_id: chapter.id,
      revision: 7,
      mode: 'chat',
      block_index: 0,
      completed: true,
      pending_check: null,
      blocks,
      evidence: [],
      notes: [{ id: 'n1', block_id: 'first', text: 'Multiply by the exponent.' }],
      questions: [
        {
          id: 'q1',
          block_id: 'first',
          text: 'Does the power decrease?',
          answer: 'Decrease it by one.',
        },
        {
          id: 'q2',
          block_id: 'second',
          text: 'Do both factors change?',
          answer: 'Yes, one derivative per term.',
        },
      ],
    },
  }
  vi.mocked(instituteRequest).mockResolvedValue(result)
  render(<ChapterSession subject={subject} chapter={chapter} updateSubject={vi.fn()} />)
  await screen.findByRole('heading', { name: 'Power rule', level: 2 })
  expect(screen.getByText('Topic 1 of 2')).toBeTruthy()
  expect(screen.getByText('Does the power decrease?')).toBeTruthy()
  expect(screen.queryByText('Do both factors change?')).toBeNull()
  const citationLink = screen.getByText('p. 14')
  expect(screen.getByRole('button', { name: 'Source page 14' })).toBe(citationLink)
  const hint = document.getElementById(citationLink.getAttribute('aria-describedby') ?? '')
  expect(hint?.textContent).toBe('Engineering Mathematics.pdf')
  expect(hint?.classList.contains('sr-only')).toBe(true)
  expect(screen.queryByRole('dialog', { name: 'Chapter notes' })).toBeNull()
  fireEvent.click(screen.getByRole('button', { name: 'Notes', exact: true }))
  expect(await screen.findByRole('dialog', { name: 'Chapter notes' })).toBeTruthy()
  expect(screen.getByRole('button', { name: 'Export chapter' })).toBeTruthy()
  fireEvent.click(screen.getByRole('button', { name: 'Close chapter notes' }))

  vi.mocked(instituteRequest).mockResolvedValueOnce({
    ...result,
    session: { ...result.session, block_index: 1, revision: 8 },
  })
  fireEvent.click(screen.getByRole('button', { name: 'Next saved section' }))
  expect(await screen.findByText('Do both factors change?')).toBeTruthy()
  expect(screen.queryByText('Does the power decrease?')).toBeNull()
  expect(screen.getByText('Topic 2 of 2')).toBeTruthy()

  const composer = screen.getByRole('form', { name: 'Chapter composer' })
  const next = screen.getByRole('button', { name: 'Continue', exact: true })
  expect(composer.compareDocumentPosition(next) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
  vi.mocked(instituteRequest).mockResolvedValueOnce({
    ...result,
    session: {
      ...result.session,
      block_index: 2,
      revision: 9,
      blocks: [
        ...blocks,
        {
          id: 'guided',
          topic_id: 'products',
          lesson_version: 2,
          text: 'Imagine two changing quantities.',
          citations: [citation],
          part: { number: 1, total: 3, title: 'First principles' },
        },
      ],
    },
  })
  fireEvent.click(next)
  await waitFor(() =>
    expect(instituteRequest).toHaveBeenCalledWith(
      '/subjects/engineering/chapters/calculus/actions',
      expect.objectContaining({ action: 'continue', topic_id: 'products', expected_revision: 8 }),
      expect.anything()
    )
  )
  expect(await screen.findByText('Part 1 of 3')).toBeTruthy()
  expect(screen.queryByText('Do both factors change?')).toBeNull()
  vi.mocked(instituteRequest).mockResolvedValueOnce({
    ...result,
    can_continue: false,
    guided_learning: false,
    session: { ...result.session, revision: 10 },
  })
  fireEvent.click(screen.getByRole('button', { name: 'Previous saved section' }))
  expect(await screen.findByRole('heading', { name: 'Power rule', level: 2 })).toBeTruthy()
  expect(screen.queryByRole('button', { name: 'Continue', exact: true })).toBeNull()
  expect(screen.queryByRole('form', { name: 'Chapter composer' })).toBeNull()
  expect(screen.getByRole('button', { name: 'Next saved section' })).toBeTruthy()
})
