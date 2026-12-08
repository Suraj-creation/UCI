'use client'

import { useState } from 'react'
import { useSearchParams } from 'next/navigation'
import { ArrowRight, BookOpen, ListTree } from 'lucide-react'
import { ConceptMap } from './ConceptMap'
import { Materials } from './Materials'
import { instituteRequest, type Subject } from './model'
import styles from './institute.module.css'

type Draft = {
  title: string
  anchor: string
  topics: string[]
  prerequisites: string[]
  topic_prerequisites?: Record<string, string[]>
  id?: string
}
const empty = (): Draft => ({ title: '', anchor: '', topics: [], prerequisites: [] })
const sections = ['Overview', 'Books Attachments', 'Concept map', 'Practice', 'Chapters'] as const

export function SubjectView({
  subject,
  update,
  open,
}: {
  subject: Subject
  update: (s: Subject) => void
  open: (id: string) => void
}) {
  const params = useSearchParams()
  const tab = sections.find(section => section === params.get('section')) ?? 'Overview'
  function setTab(section: (typeof sections)[number]) {
    const url = new URL(window.location.href)
    url.searchParams.set('section', section)
    window.history.replaceState(null, '', url)
  }
  const [drafts, setDrafts] = useState<Draft[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [sourceRevision, setSourceRevision] = useState('')
  const resume = subject.chapters.find(c => c.id === subject.last_chapter_id) ?? subject.chapters[0]
  async function outline() {
    setBusy(true)
    setError('')
    try {
      const data = await instituteRequest<{ chapters: Draft[]; source_revision: string }>(
        '/subjects/' + subject.id + '/outline'
      )
      if (!data.chapters.length)
        throw new Error('No chapter headings found. Enter the outline manually.')
      setDrafts(data.chapters.map(ch => ({ ...empty(), ...ch })))
      setSourceRevision(data.source_revision)
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }
  async function save() {
    setBusy(true)
    setError('')
    try {
      const data = await instituteRequest<{ subject: Subject }>(
        '/subjects/' + subject.id + '/chapters',
        {
          chapters: drafts.map(d => ({
            ...d,
            topic_prerequisites: Object.fromEntries(
              Object.entries(d.topic_prerequisites ?? {})
                .filter(([key]) => d.topics.includes(key))
                .map(([key, items]) => [key, items.map(name => name.trim()).filter(Boolean)])
            ),
            topics: d.topics.map(x => x.trim()).filter(Boolean),
            prerequisites: d.prerequisites.map(x => x.trim()).filter(Boolean),
          })),
          source_revision: sourceRevision || undefined,
        }
      )
      update(data.subject)
      setDrafts([])
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }
  function field(index: number, patch: Partial<Draft>) {
    setDrafts(rows => rows.map((r, i) => (i === index ? { ...r, ...patch } : r)))
  }
  return (
    <>
      <nav className={styles.tabs} aria-label="Subject sections">
        {sections.map(t => (
          <button
            type="button"
            key={t}
            aria-current={tab === t ? 'page' : undefined}
            onClick={() => setTab(t)}
          >
            {t}
          </button>
        ))}
      </nav>
      {tab === 'Overview' && (
        <section className={styles.panel}>
          <BookOpen size={24} />
          <h2>{resume?.title ?? 'Prepare your first chapter'}</h2>
          <p>
            {subject.goal ||
              (resume
                ? 'Continue from your saved chapter position.'
                : 'Attach your core book, then review the chapter outline.')}
          </p>
          <button
            className={styles.primary}
            onClick={() =>
              resume
                ? open(resume.id)
                : setTab(
                    subject.materials.some(m => m.role === 'core')
                      ? 'Chapters'
                      : 'Books Attachments'
                  )
            }
          >
            {resume
              ? 'Resume chapter'
              : subject.materials.some(m => m.role === 'core')
                ? 'Plan chapters'
                : 'Add core book'}
            <ArrowRight size={15} />
          </button>
        </section>
      )}
      {tab === 'Books Attachments' && <Materials subject={subject} update={update} />}
      {tab === 'Concept map' && <ConceptMap subject={subject} />}
      {(tab === 'Chapters' || tab === 'Practice') && (
        <section className={styles.stack}>
          <div className={styles.heading}>
            <h2>{tab}</h2>
            {tab === 'Chapters' && <ListTree size={22} />}
          </div>
          {tab === 'Practice' && (
            <p>Open a chapter and choose Practice to check your understanding.</p>
          )}
          {subject.chapters.map((c, i) => (
            <button className={styles.chapterRow} key={c.id} onClick={() => open(c.id)}>
              <span>{i + 1}</span>
              <strong>{c.title}</strong>
              <span>{c.topics.length} topics</span>
              <ArrowRight size={16} />
            </button>
          ))}
          {!subject.chapters.length && (
            <p className={styles.meta}>Your confirmed chapters will appear here.</p>
          )}
          {tab === 'Chapters' && (
            <>
              <div className={styles.row}>
                {subject.chapters.length > 0 && (
                  <button
                    className={styles.secondary}
                    disabled={busy}
                    onClick={() => {
                      setSourceRevision('')
                      setDrafts(
                        subject.chapters.map(ch => ({
                          id: ch.id,
                          title: ch.title,
                          anchor: ch.anchor,
                          topics: ch.topics.map(t => t.title),
                          prerequisites: [],
                          topic_prerequisites: Object.fromEntries(
                            ch.topics.map(t => [t.title, t.prerequisites.map(p => p.title)])
                          ),
                        }))
                      )
                    }}
                  >
                    Edit chapter outline
                  </button>
                )}
                <button
                  className={styles.secondary}
                  disabled={busy || !subject.materials.some(m => m.role === 'core')}
                  onClick={() => void outline()}
                >
                  {busy ? 'Working…' : 'Suggest outline from core book'}
                </button>
                <button
                  className={styles.secondary}
                  disabled={busy}
                  onClick={() => setDrafts(r => [...r, empty()])}
                >
                  Add chapter manually
                </button>
              </div>
              {drafts.length > 0 && (
                <form
                  className={styles.stack}
                  onSubmit={e => {
                    e.preventDefault()
                    void save()
                  }}
                >
                  <h3>Review chapter outline</h3>
                  {drafts.map((r, i) => (
                    <fieldset className={styles.panel} key={i}>
                      <legend>Chapter {i + 1}</legend>
                      <label>
                        Chapter title
                        <input
                          required
                          maxLength={160}
                          value={r.title}
                          onChange={e => field(i, { title: e.target.value })}
                        />
                      </label>
                      <label>
                        First source page or unit
                        <input
                          inputMode="numeric"
                          pattern="[0-9]+"
                          placeholder="1"
                          value={r.anchor}
                          onChange={e => field(i, { anchor: e.target.value })}
                        />
                      </label>
                      <label>
                        Topics, one per line
                        <textarea
                          rows={2}
                          value={r.topics.join('\n')}
                          onChange={e => field(i, { topics: e.target.value.split('\n') })}
                        />
                      </label>
                      <label>
                        Prerequisites, one per line
                        <textarea
                          rows={2}
                          value={r.prerequisites.join('\n')}
                          onChange={e => field(i, { prerequisites: e.target.value.split('\n') })}
                        />
                      </label>
                      <details>
                        <summary>Prerequisites by topic</summary>
                        {r.topics
                          .filter(x => x.trim())
                          .map((title, k) => (
                            <label key={k}>
                              {title}
                              <textarea
                                rows={2}
                                placeholder="One prerequisite per line"
                                value={(r.topic_prerequisites?.[title] ?? r.prerequisites).join(
                                  '\n'
                                )}
                                onChange={e =>
                                  field(i, {
                                    topic_prerequisites: {
                                      ...r.topic_prerequisites,
                                      [title]: e.target.value.split('\n'),
                                    },
                                  })
                                }
                              />
                            </label>
                          ))}
                      </details>
                      <button
                        type="button"
                        className={styles.secondary}
                        onClick={() => setDrafts(rows => rows.filter((_, j) => i !== j))}
                      >
                        Remove from draft
                      </button>
                    </fieldset>
                  ))}
                  <button disabled={busy} className={styles.primary}>
                    Confirm chapters
                  </button>
                </form>
              )}
              {error && <p role="alert">{error}</p>}
            </>
          )}
        </section>
      )}
    </>
  )
}
