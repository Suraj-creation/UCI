'use client'

import Markdown from '@/components/common/MarkdownRenderer'
import styles from './institute.module.css'

export function LessonText({ text, title }: { text: string; title?: string }) {
  const lines = text.trim().split('\n')
  if (title && lines[0]?.replace(/^#{1,6}\s*/, '').trim() === title.trim()) lines.shift()
  return (
    <Markdown
      content={lines.join('\n').trim()}
      variant="prose"
      className={styles.lessonText}
      allowHtml={false}
      enableLinks={false}
      enableImages={false}
      enableMermaid={false}
    />
  )
}
