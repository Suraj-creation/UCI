import { fireEvent, render, screen, within } from '@testing-library/react'
import { expect, it } from 'vitest'
import { ChapterNotes } from '@/components/learning/institute/ChapterNotes'
import type { Chapter, Session } from '@/components/learning/institute/model'

const chapter: Chapter = {
  id: 'c',
  title: 'Differential calculus',
  anchor: '14',
  topics: [{ id: 't', title: 'Higher derivatives', status: 'covered', prerequisites: [] }],
}
const session: Session = {
  id: 's',
  chapter_id: 'c',
  revision: 1,
  block_index: 0,
  mode: 'steps',
  completed: false,
  blocks: [
    {
      id: 'b',
      topic_id: 't',
      text: 'Differentiate repeatedly.',
      citations: [
        { title: 'Core book', anchor: '14', source_id: 'core', quote: 'Successive derivatives' },
      ],
    },
  ],
  notes: [
    { id: 'n', block_id: 'b', text: 'The chain rule contributes one factor per differentiation.' },
  ],
  questions: [],
  evidence: [],
  pending_check: null,
}
function mount() {
  render(
    <ChapterNotes
      chapter={chapter}
      session={session}
      path="/subjects/course/chapters/c"
      goToBlock={() => {}}
    />
  )
}

it('shows four real chapter download formats and restores focus on Escape', () => {
  mount()
  const trigger = screen.getByRole('button', { name: 'Export chapter' })
  fireEvent.click(trigger)
  const menu = screen.getByRole('group', { name: 'Chapter export formats' })
  for (const format of [/PDF/, /Word document/, /PowerPoint/, /Markdown/]) {
    expect(within(menu).getByRole('button', { name: format })).toBeEnabled()
  }
  fireEvent.keyDown(document, { key: 'Escape' })
  expect(screen.queryByRole('group', { name: 'Chapter export formats' })).toBeNull()
  expect(trigger).toHaveFocus()
})

it('lets the learner preview a note or pin it open with the disclosure button', () => {
  mount()
  const note = screen.getByRole('article')
  const toggle = within(note).getByRole('button', { name: 'Higher derivatives' })
  expect(toggle).toHaveAttribute('aria-expanded', 'false')
  fireEvent.mouseEnter(note)
  expect(within(note).getByRole('button', { name: 'Source page 14' })).toBeVisible()
  fireEvent.mouseLeave(note)
  expect(toggle).toHaveAttribute('aria-expanded', 'false')
  fireEvent.click(toggle)
  expect(toggle).toHaveAttribute('aria-expanded', 'true')
  expect(within(note).getByRole('button', { name: 'Source page 14' })).toBeVisible()
})
