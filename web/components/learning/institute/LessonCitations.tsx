'use client'

import { useId, useState } from 'react'
import { Tooltip } from '@/shared/ui/Tooltip'
import type { Session } from './model'
import styles from './institute.module.css'

type Citation = Session['blocks'][number]['citations'][number]

export function LessonCitations({ citations }: { citations: Citation[] }) {
  const [open, setOpen] = useState<string | null>(null)
  const listId = useId()
  const pages = new Map<string, { source: Citation; excerpts: Set<string> }>()
  for (const citation of citations) {
    const key = citation.source_id + ':' + citation.anchor
    const page = pages.get(key) ?? { source: citation, excerpts: new Set<string>() }
    page.excerpts.add(citation.supporting_quote || citation.quote)
    pages.set(key, page)
  }
  if (!pages.size) return null
  const expanded = open ? pages.get(open) : undefined
  return (
    <div className={styles.citations} aria-label="Citations">
      <div className={styles.sourcePages}>
        {[...pages].map(([key, { source }]) => (
          <Tooltip key={key} label={source.title} side="top">
            <button
              className={styles.sourcePage}
              type="button"
              aria-expanded={open === key}
              aria-controls={open === key ? listId : undefined}
              aria-label={'Source page ' + source.anchor}
              onClick={() => setOpen(open === key ? null : key)}
            >
              {/^\d+$/.test(source.anchor) ? 'p. ' : ''}
              {source.anchor}
            </button>
          </Tooltip>
        ))}
      </div>
      {expanded && (
        <div className={styles.sourceExcerpt} id={listId}>
          {[...expanded.excerpts].filter(Boolean).map(text => (
            <blockquote key={text}>{text}</blockquote>
          ))}
        </div>
      )}
    </div>
  )
}
