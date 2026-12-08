'use client'

import { useEffect, useRef, useState } from 'react'
import type { Chapter, Topic, Session } from './model'
import { statusLabel } from './model'
import styles from './institute.module.css'

export function Timeline({
  chapter,
  evidence,
  activeTopic,
  savedTopics,
  canStartTopic = true,
  openTopic,
  correct,
  practise,
  teach,
  busy,
}: {
  chapter: Chapter
  evidence: Session['evidence']
  activeTopic?: string
  savedTopics?: ReadonlySet<string>
  canStartTopic?: boolean
  openTopic?: (topic: Topic) => void
  correct: (topic: Topic, id: string) => void
  practise: (topic: Topic, id: string) => void
  teach?: (topic: Topic, id: string) => void
  busy: boolean
}) {
  const [pin, setPin] = useState<{ topic: string; active?: string } | null>(null)
  const pinned = pin?.active === activeTopic ? pin?.topic : undefined
  const [hover, setHover] = useState<string | null>(null)
  const [expanded, setExpanded] = useState(true)
  const rail = useRef<HTMLDivElement>(null)
  const selectedId = pinned ?? activeTopic ?? chapter.topics[0]?.id
  useEffect(() => {
    const element = rail.current
    if (!element || !expanded) return
    function revealSelection() {
      if (!element) return
      const button = element.querySelector<HTMLButtonElement>('button[aria-pressed="true"]')
      if (!button) return
      const parent = element.getBoundingClientRect()
      const selected = button.getBoundingClientRect()
      if (selected.left < parent.left) element.scrollLeft += selected.left - parent.left - 4
      else if (selected.right > parent.right)
        element.scrollLeft += selected.right - parent.right + 4
    }
    revealSelection()
    if (typeof ResizeObserver === 'undefined') return
    const observer = new ResizeObserver(revealSelection)
    observer.observe(element)
    return () => observer.disconnect()
  }, [selectedId, expanded])
  const topic =
    chapter.topics.find(t => t.id === (hover ?? pinned ?? activeTopic)) ?? chapter.topics[0]
  return (
    <section className={styles.timeline} aria-label="Live mastery timeline">
      <div className={styles.heading}>
        <h3>Mastery timeline</h3>
        <button
          className={styles.secondary}
          type="button"
          aria-expanded={expanded}
          onClick={() => setExpanded(!expanded)}
        >
          {expanded ? 'Collapse' : 'Expand'}
        </button>
      </div>
      {expanded && (
        <>
          <div ref={rail} className={styles.rail} onMouseLeave={() => setHover(null)}>
            {chapter.topics.map((t, i) => (
              <div className={styles.station} key={t.id}>
                <button
                  className={styles.topic}
                  aria-pressed={selectedId === t.id}
                  data-selected={topic?.id === t.id}
                  onMouseEnter={() => setHover(t.id)}
                  onFocus={() => setHover(t.id)}
                  onBlur={() => setHover(null)}
                  onClick={() => setPin({ topic: t.id, active: activeTopic })}
                >
                  <span>
                    Topic {i + 1} · {statusLabel(t.status)}
                  </span>
                  <strong>{t.title}</strong>
                </button>
                <div className={styles.requirements}>
                  <strong>Prerequisites</strong>
                  {t.prerequisites.length ? (
                    t.prerequisites.map(p => (
                      <span key={p.id}>
                        {p.title} · {statusLabel(p.status)}
                      </span>
                    ))
                  ) : (
                    <span>No prerequisites mapped</span>
                  )}
                </div>
              </div>
            ))}
          </div>
          {topic && (
            <details
              key={topic.id}
              className={styles.detail}
              open={hover || pinned ? true : undefined}
            >
              <summary>{topic.title} · details and evidence</summary>
              {openTopic && (canStartTopic || savedTopics?.has(topic.id)) && (
                <button
                  type="button"
                  className={styles.secondary}
                  disabled={busy || activeTopic === topic.id}
                  onClick={() => openTopic(topic)}
                >
                  {activeTopic === topic.id
                    ? 'Current topic'
                    : savedTopics?.has(topic.id)
                      ? 'Open topic'
                      : 'Start topic'}
                </button>
              )}
              <p>
                {topic.source_start
                  ? 'Source pages ' +
                    topic.source_start +
                    (topic.source_end && topic.source_end !== topic.source_start
                      ? '–' + topic.source_end
                      : '')
                  : 'Core section · ' + (chapter.anchor || chapter.title)}
              </p>
              {Boolean(topic.concepts?.length) && (
                <ul aria-label="Concepts in this section">
                  {topic.concepts?.map(c => (
                    <li key={c.title + c.locator}>
                      {c.title} · p. {c.locator}
                    </li>
                  ))}
                </ul>
              )}
              {evidence
                .filter(e => e.topic_id === topic.id)
                .map(e => (
                  <p key={e.id}>
                    {e.kind === 'learner_reported' ? 'Learner statement' : 'Practice evidence'} ·{' '}
                    {e.reason || e.text}
                  </p>
                ))}
              {topic.prerequisites.map(p => (
                <div className={styles.heading} key={p.id}>
                  <span>
                    {p.title} · {statusLabel(p.status)}
                  </span>
                  {teach && (
                    <button
                      disabled={busy}
                      className={styles.secondary}
                      onClick={() => teach(topic, p.id)}
                    >
                      Explain prerequisite
                    </button>
                  )}
                  <button
                    disabled={busy}
                    className={styles.secondary}
                    onClick={() => practise(topic, p.id)}
                  >
                    Check understanding
                  </button>
                  <button
                    disabled={busy}
                    className={styles.secondary}
                    onClick={() => correct(topic, p.id)}
                  >
                    I understand this
                  </button>
                </div>
              ))}
            </details>
          )}
        </>
      )}
    </section>
  )
}
