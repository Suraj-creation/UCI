'use client'

import { useState } from 'react'
import { PracticeAnswerField } from '@/components/learning/practice/PracticeAnswerField'
import type { Session } from './model'
import { LessonText } from './LessonText'
import styles from './institute.module.css'

export function ChapterCheck({
  check,
  topic,
  busy,
  onAnswer,
  onSkip,
}: {
  check: NonNullable<Session['pending_check']>
  topic?: string
  busy: boolean
  onAnswer: (answer: string) => void
  onSkip: () => void
}) {
  const [answer, setAnswer] = useState('')
  const options = Object.fromEntries(
    (check.choices ?? []).map((choice, i) => [String.fromCharCode(65 + i), choice])
  )
  return (
    <form
      className={styles.check}
      onSubmit={event => {
        event.preventDefault()
        if (answer.trim()) onAnswer(options[answer] ?? answer)
      }}
    >
      <div>
        <h3>Practice check</h3>
        {topic && <p className={styles.meta}>{topic}</p>}
      </div>
      <LessonText text={check.prompt} />
      <div className={styles.checkAnswers}>
        <PracticeAnswerField
          id={check.id}
          multi={false}
          options={options}
          answer={answer}
          onChange={setAnswer}
          disabled={busy}
          inertMarkdown
        />
      </div>
      <div className={styles.pacedControls}>
        <button className={styles.primary} disabled={busy || !answer.trim()}>
          Check answer
        </button>
        <button type="button" className={styles.secondary} disabled={busy} onClick={onSkip}>
          Skip this check
        </button>
      </div>
    </form>
  )
}
