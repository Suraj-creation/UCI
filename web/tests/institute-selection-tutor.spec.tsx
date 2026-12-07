import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { createElement, useRef, useState } from 'react'
import { expect, it, vi } from 'vitest'
import ChapterSelectionTutor from '@/components/learning/institute/ChapterSelectionTutor'
import type { ChapterQuestion } from '@/components/learning/institute/model'
import { initI18n } from '@/i18n/init'

initI18n('en')

const allActions = ['explain', 'example', 'analogy', 'simplify', 'derive']
const passage = 'rise divided by run'
const otherPassage = 'the horizontal change'

type Turn = Parameters<Parameters<typeof ChapterSelectionTutor>[0]['onTurn']>[0]

function renderTutor({
  stored = [],
  availableActions = allActions,
}: {
  stored?: ChapterQuestion[]
  availableActions?: readonly string[]
} = {}) {
  const submit = vi.fn(async (turn: Turn): Promise<ChapterQuestion> => ({
    ...turn,
    id: 'new-reply',
    block_id: 'slope',
    answer: 'A reply from Little AVEN.',
  }))

  function Harness() {
    const [questions, setQuestions] = useState(stored)
    const conversation = useRef<HTMLElement>(null)
    return (
      <>
        <p>Outside the lesson</p>
        <section ref={conversation} aria-label="Chapter conversation">
          <p>A learner message</p>
          <div data-institute-answer-passage="first-answer" tabIndex={-1}>
            <div className="md-renderer">
              <p>Rise is the vertical change.</p>
              <p>A useful ratio</p>
            </div>
          </div>
          <div data-institute-answer-passage="second-answer" tabIndex={-1}>
            <div className="md-renderer">
              <p>Slope describes steepness.</p>
              <p>A useful ratio</p>
            </div>
          </div>
        </section>
        <ChapterSelectionTutor
          topic="Slope"
          mode="chat"
          questions={questions}
          additionalRoot={conversation}
          availableActions={availableActions}
          busy={false}
          onTurn={async turn => {
            const reply = await submit(turn)
            setQuestions(previous => [...previous, reply])
            return true
          }}
        >
          {(cap, lessonRef) => (
            <>
              <header>
                <h2>Slope</h2>
                {cap}
              </header>
              <div ref={lessonRef} tabIndex={-1}>
                <div className="md-renderer">
                  <p>
                    The slope is <span>{passage}</span>.
                  </p>
                  <p>
                    Run is <span>{otherPassage}</span>.
                  </p>
                  <p>
                    <span className="katex">
                      <span className="katex-mathml">
                        {createElement(
                          'math',
                          null,
                          createElement(
                            'semantics',
                            null,
                            createElement('mrow'),
                            createElement(
                              'annotation',
                              { encoding: 'application/x-tex' },
                              'x^2 + 1'
                            )
                          )
                        )}
                      </span>
                      <span className="katex-html" data-testid="painted-formula" aria-hidden="true">
                        <span>x</span>
                        <span>²</span>
                        <span> + 1</span>
                      </span>
                    </span>
                  </p>
                </div>
              </div>
            </>
          )}
        </ChapterSelectionTutor>
      </>
    )
  }

  render(<Harness />)
  return { submit }
}

function selectContents(element: HTMLElement) {
  const range = document.createRange()
  range.selectNodeContents(element)
  const selection = window.getSelection()!
  selection.removeAllRanges()
  selection.addRange(range)
  fireEvent(document, new Event('selectionchange'))
}

it('opens a whole-part conversation without sending and keeps its mode local', async () => {
  const { submit } = renderTutor()
  const cap = screen.getByRole('button', { name: 'Ask Little AVEN about this part' })
  act(() => cap.focus())
  fireEvent.click(cap)
  const dialog = within(screen.getByRole('dialog', { name: 'Little AVEN' }))
  expect(dialog.getByText(/Whole part/)).toBeInTheDocument()
  expect(submit).not.toHaveBeenCalled()
  expect(dialog.getByRole('radio', { name: 'Chat' })).toBeChecked()
  expect(dialog.getByRole('radio', { name: 'Quiet' })).toBeEnabled()
  expect(dialog.getByRole('radio', { name: 'Interactive' })).toBeEnabled()
  const question = dialog.getByRole('textbox', { name: 'Ask Little AVEN' })
  await waitFor(() => expect(question).toHaveFocus())
  fireEvent.click(dialog.getByRole('radio', { name: 'Step by step' }))
  fireEvent.change(question, { target: { value: 'Why does it work?' } })
  fireEvent.click(dialog.getByRole('button', { name: 'Send question' }))
  expect(await dialog.findByText('A reply from Little AVEN.')).toBeInTheDocument()
  expect(submit).toHaveBeenCalledWith({
    text: 'Why does it work?',
    mode: 'steps',
    selection: '',
    learning_action: 'ask',
  })

  fireEvent.keyDown(window, { key: 'Escape' })
  await waitFor(() => expect(cap).toHaveFocus())
  fireEvent.click(cap)
  const reopened = within(screen.getByRole('dialog', { name: 'Little AVEN' }))
  expect(reopened.getByRole('radio', { name: 'Chat' })).toBeChecked()
  expect(reopened.getByText('A reply from Little AVEN.')).toBeInTheDocument()
})

it('opens the selected passage from keyboard-accessible Home actions and keeps its quote', async () => {
  const { submit } = renderTutor()
  const selected = screen.getByText(passage)
  selectContents(selected)
  const toolbar = await screen.findByRole('toolbar', { name: 'Learning actions' })
  const buttons = within(toolbar).getAllByRole('button')
  expect(buttons.map(button => button.textContent?.trim())).toEqual([
    'Explain',
    'Example',
    'Analogy',
    'Simplify',
    'Ask Little AVEN',
  ])
  fireEvent.keyDown(window, { key: 'l', altKey: true })
  expect(buttons[0]).toHaveFocus()
  fireEvent.keyDown(buttons[0], { key: 'ArrowRight' })
  expect(buttons[1]).toHaveFocus()
  fireEvent.click(buttons[1])

  const dialog = within(screen.getByRole('dialog', { name: 'Little AVEN' }))
  expect(dialog.getByText(passage)).toBeInTheDocument()
  expect(await dialog.findByText('A reply from Little AVEN.')).toBeInTheDocument()
  expect(submit).toHaveBeenCalledWith({
    text: 'Give an example',
    mode: 'chat',
    selection: passage,
    learning_action: 'example',
  })
  expect(screen.queryByRole('toolbar')).not.toBeInTheDocument()
  expect(window.getSelection()?.isCollapsed).toBe(true)

  fireEvent.keyDown(window, { key: 'Escape' })
  await waitFor(() => expect(document.activeElement).toContainElement(selected))
})

it('offers Derive only for an entire rendered formula and sends the original TeX', async () => {
  const { submit } = renderTutor()
  selectContents(screen.getByText('²'))
  const toolbar = await screen.findByRole('toolbar', { name: 'Learning actions' })
  expect(within(toolbar).queryByRole('button', { name: /Derive/ })).not.toBeInTheDocument()

  selectContents(screen.getByTestId('painted-formula'))
  const derive = await within(toolbar).findByRole('button', { name: 'Derive step by step' })
  fireEvent.click(derive)
  await waitFor(() =>
    expect(submit).toHaveBeenCalledWith({
      text: 'Derive step by step',
      mode: 'chat',
      selection: '$x^2 + 1$',
      learning_action: 'derive',
    })
  )
})

it('shows only threads for this passage and limits quick actions to the server allowlist', async () => {
  const { submit } = renderTutor({
    availableActions: ['simplify'],
    stored: [
      {
        id: 'chapter',
        block_id: 'slope',
        mode: 'chat',
        text: 'A chapter question',
        answer: 'A reply from the chapter composer.',
      },
      {
        id: 'part',
        block_id: 'slope',
        mode: 'chat',
        selection: '',
        learning_action: 'ask',
        text: 'A whole-part question',
        answer: 'A reply about the whole part.',
      },
      {
        id: 'other',
        block_id: 'slope',
        mode: 'chat',
        selection: otherPassage,
        learning_action: 'ask',
        text: 'A different passage question',
        answer: 'A reply about the other passage.',
      },
      {
        id: 'passage',
        block_id: 'slope',
        mode: 'chat',
        selection: 'rise\n divided by run',
        learning_action: 'simplify',
        text: 'Simplify this',
        answer: 'A saved reply about this passage.',
      },
    ],
  })
  selectContents(screen.getByText('Outside the lesson'))
  expect(screen.queryByRole('toolbar')).not.toBeInTheDocument()
  selectContents(screen.getByText(passage))
  const toolbar = await screen.findByRole('toolbar', { name: 'Learning actions' })
  expect(
    within(toolbar)
      .getAllByRole('button')
      .map(button => button.textContent?.trim())
  ).toEqual(['Simplify', 'Ask Little AVEN'])

  fireEvent.click(within(toolbar).getByRole('button', { name: 'Ask Little AVEN' }))
  const dialog = within(screen.getByRole('dialog', { name: 'Little AVEN' }))
  expect(dialog.getByText('A saved reply about this passage.')).toBeInTheDocument()
  expect(dialog.queryByText('A reply from the chapter composer.')).not.toBeInTheDocument()
  expect(dialog.queryByText('A reply about the whole part.')).not.toBeInTheDocument()
  expect(dialog.queryByText('A reply about the other passage.')).not.toBeInTheDocument()
  expect(submit).not.toHaveBeenCalled()
})

it('can ask about a passage in one saved answer while excluding cross-answer selections', async () => {
  const { submit } = renderTutor()
  const answer = screen.getByText('Rise is the vertical change.')
  selectContents(answer)
  await screen.findByRole('toolbar', { name: 'Learning actions' })

  selectContents(screen.getByRole('region', { name: 'Chapter conversation' }))
  await waitFor(() => expect(screen.queryByRole('toolbar')).not.toBeInTheDocument())

  selectContents(answer)
  const toolbar = await screen.findByRole('toolbar', { name: 'Learning actions' })
  fireEvent.click(within(toolbar).getByRole('button', { name: 'Explain' }))
  await waitFor(() =>
    expect(submit).toHaveBeenCalledWith({
      mode: 'chat',
      text: 'Explain this',
      selection: 'Rise is the vertical change.',
      source_question_id: 'first-answer',
      learning_action: 'explain',
    })
  )
  fireEvent.keyDown(window, { key: 'Escape' })
  await waitFor(() => expect(document.activeElement).toContainElement(answer))
})

it('retries a failed quick action in the same passage', async () => {
  const { submit } = renderTutor()
  submit.mockRejectedValueOnce(new Error('Request failed'))
  selectContents(screen.getByText(otherPassage))
  const toolbar = await screen.findByRole('toolbar', { name: 'Learning actions' })
  fireEvent.click(within(toolbar).getByRole('button', { name: 'Simplify' }))
  const dialog = within(screen.getByRole('dialog', { name: 'Little AVEN' }))
  expect(await dialog.findByRole('alert')).toBeInTheDocument()
  fireEvent.click(dialog.getByRole('button', { name: 'Retry' }))
  expect(await dialog.findByText('A reply from Little AVEN.')).toBeInTheDocument()
  expect(submit).toHaveBeenCalledTimes(2)
  expect(submit).toHaveBeenLastCalledWith({
    mode: 'chat',
    text: 'Simplify this',
    selection: otherPassage,
    learning_action: 'simplify',
  })
})

it('keys identical selections by the answer they came from', async () => {
  const { submit } = renderTutor({
    stored: [
      {
        id: 'first-thread',
        block_id: 'slope',
        mode: 'chat',
        selection: 'A useful ratio',
        source_question_id: 'first-answer',
        learning_action: 'ask',
        text: 'About the first answer',
        answer: 'The first scoped reply.',
      },
      {
        id: 'second-thread',
        block_id: 'slope',
        mode: 'chat',
        selection: 'A useful ratio',
        source_question_id: 'second-answer',
        learning_action: 'ask',
        text: 'About the second answer',
        answer: 'The second scoped reply.',
      },
    ],
  })
  const [, fromSecond] = screen.getAllByText('A useful ratio')
  selectContents(fromSecond)
  const toolbar = await screen.findByRole('toolbar', { name: 'Learning actions' })
  fireEvent.click(within(toolbar).getByRole('button', { name: 'Ask Little AVEN' }))
  const dialog = within(screen.getByRole('dialog', { name: 'Little AVEN' }))
  expect(dialog.getByText('The second scoped reply.')).toBeInTheDocument()
  expect(dialog.queryByText('The first scoped reply.')).not.toBeInTheDocument()
  fireEvent.change(dialog.getByRole('textbox', { name: 'Ask Little AVEN' }), {
    target: { value: 'How do I use this ratio?' },
  })
  fireEvent.click(dialog.getByRole('button', { name: 'Send question' }))
  expect(await dialog.findByText('A reply from Little AVEN.')).toBeInTheDocument()
  expect(submit).toHaveBeenCalledWith({
    mode: 'chat',
    text: 'How do I use this ratio?',
    selection: 'A useful ratio',
    source_question_id: 'second-answer',
    learning_action: 'ask',
  })
})
