'use client'

import { useState } from 'react'
import { ArrowRight } from 'lucide-react'
import { LessonText } from './LessonText'
import styles from './institute.module.css'

export function PacedLesson({ text, title }: { text: string; title?: string }) {
  const [visible, setVisible] = useState(1)
  const sections = text.split(/\n\n(?=\d+\.\s)/)
  if (sections.length <= 1) return <LessonText text={text} title={title} />
  return (
    <div className={styles.paced}>
      <LessonText text={sections.slice(0, visible).join('\n\n')} title={title} />
      {visible < sections.length && (
        <div className={styles.pacedControls}>
          <button
            type="button"
            className={styles.secondary}
            onClick={() => setVisible(visible + 1)}
          >
            Next step <ArrowRight size={15} />
          </button>
          <span className={styles.meta}>
            Step {visible} of {sections.length}
          </span>
          <button
            type="button"
            className={styles.noteAction}
            onClick={() => setVisible(sections.length)}
          >
            Show all steps
          </button>
        </div>
      )}
    </div>
  )
}
