'use client'

import { useState } from 'react'
import { ArrowRight } from 'lucide-react'
import { statusLabel, type Subject } from './model'
import styles from './institute.module.css'

export function ConceptMap({ subject }: { subject: Subject }) {
  const [view, setView] = useState<'map' | 'list'>('map')
  const [chapterId, setChapterId] = useState(subject.last_chapter_id ?? '')
  const chapter = subject.chapters.find(ch => ch.id === chapterId) ?? subject.chapters[0]
  const core = subject.materials.find(source => source.role === 'core')
  if (!chapter) return <p>Add chapters and topics to build the concept map.</p>
  return (
    <section className={styles.stack}>
      <div className={styles.heading}>
        <h2>Concept map</h2>
        <div className={styles.modes} aria-label="Map presentation">
          {(['map', 'list'] as const).map(value => (
            <button key={value} aria-pressed={view === value} onClick={() => setView(value)}>
              {value === 'map' ? 'Map' : 'List'}
            </button>
          ))}
        </div>
      </div>
      <label>
        Chapter
        <select value={chapter.id} onChange={event => setChapterId(event.target.value)}>
          {subject.chapters.map(ch => (
            <option key={ch.id} value={ch.id}>
              {ch.title}
            </option>
          ))}
        </select>
      </label>
      {chapter.topics.map(topic => (
        <details className={styles.mapItem} key={topic.id}>
          <summary>
            {view === 'map' ? (
              <span className={styles.edge}>
                <span>
                  {topic.prerequisites.map(p => p.title).join(' + ') || 'No mapped prerequisite'}
                </span>
                <ArrowRight size={16} aria-label="is a prerequisite for" />
                <strong>{topic.title}</strong>
              </span>
            ) : (
              topic.title
            )}
          </summary>
          <p>
            {core?.title ?? 'Core book'} · {chapter.anchor || chapter.title}
          </p>
          <p>Topic evidence · {statusLabel(topic.status)}</p>
          {topic.prerequisites.map(p => (
            <p key={p.id}>
              {p.title} · {statusLabel(p.status)}
            </p>
          ))}
        </details>
      ))}
    </section>
  )
}
