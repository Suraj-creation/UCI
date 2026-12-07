'use client'

import { useEffect, useRef, useState } from 'react'
import { Download, FileText, Presentation, ChevronDown } from 'lucide-react'
import { apiFetch, apiUrl } from '@/lib/api'
import { scopedUrl } from '@/lib/workspace-scope'
import { LessonText } from './LessonText'
import type { Chapter, Session } from './model'
import styles from './institute.module.css'

const formats = [
  { ext: 'pdf', label: 'PDF', detail: 'Printable chapter', icon: FileText },
  { ext: 'docx', label: 'Word document', detail: 'Editable document', icon: FileText },
  { ext: 'pptx', label: 'PowerPoint', detail: 'Presentation slides', icon: Presentation },
  { ext: 'md', label: 'Markdown', detail: 'Plain text with headings', icon: FileText },
] as const

export function ChapterNotes({
  chapter,
  session,
  path,
  goToBlock,
}: {
  chapter: Chapter
  session: Session
  path: string
  goToBlock: (blockId: string) => void
}) {
  const [open, setOpen] = useState(false)
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const [pinned, setPinned] = useState<string | null>(null)
  const [preview, setPreview] = useState<string | null>(null)
  const [showAll, setShowAll] = useState(false)
  const popup = useRef<HTMLDivElement>(null)
  const trigger = useRef<HTMLButtonElement>(null)
  useEffect(() => {
    if (!open) return
    const outside = (e: PointerEvent) => {
      if (!popup.current?.contains(e.target as Node)) setOpen(false)
    }
    const escape = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setOpen(false)
        trigger.current?.focus()
      }
    }
    document.addEventListener('pointerdown', outside)
    document.addEventListener('keydown', escape)
    return () => {
      document.removeEventListener('pointerdown', outside)
      document.removeEventListener('keydown', escape)
    }
  }, [open])
  async function download(ext: string) {
    setBusy(ext)
    setError('')
    try {
      const res = await apiFetch(apiUrl(scopedUrl('/api/institute' + path + '/export/' + ext)))
      if (!res.ok) throw new Error('Could not export this chapter.')
      const url = URL.createObjectURL(await res.blob())
      const link = document.createElement('a')
      link.href = url
      link.download = chapter.title.replace(/[<>:"/\\|?*]/g, '-') + '.' + ext
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.setTimeout(() => URL.revokeObjectURL(url), 1000)
      setOpen(false)
      trigger.current?.focus()
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy('')
    }
  }
  const currentBlockId = session.blocks[session.block_index]?.id
  const notes = [...session.notes]
    .reverse()
    .sort((a, b) => Number(b.block_id === currentBlockId) - Number(a.block_id === currentBlockId))
  return (
    <section className={styles.noteSection}>
      <div className={styles.heading}>
        <h3>Chapter notes</h3>
        <div className={styles.exportWrap} ref={popup}>
          <button
            ref={trigger}
            className={styles.secondary}
            aria-label="Export chapter"
            aria-expanded={open}
            disabled={!session.blocks.length}
            onClick={() => setOpen(!open)}
          >
            <Download size={15} />
            Export
          </button>
          {open && (
            <div className={styles.exportMenu} role="group" aria-label="Chapter export formats">
              {formats.map(({ ext, label, detail, icon: Icon }) => (
                <button key={ext} disabled={Boolean(busy)} onClick={() => void download(ext)}>
                  <Icon size={18} />
                  <span>
                    <strong>{label}</strong>
                    <small>{busy === ext ? 'Preparing…' : detail + ' · .' + ext}</small>
                  </span>
                </button>
              ))}
            </div>
          )}
        </div>
      </div>
      {error && <p role="alert">{error}</p>}
      {(showAll ? notes : notes.slice(0, 3)).map(note => {
        const block = session.blocks.find(b => b.id === note.block_id)
        const title = chapter.topics.find(t => t.id === block?.topic_id)?.title
        const expanded = (preview ?? pinned) === note.id
        return (
          <article
            key={note.id}
            className={styles.note}
            onMouseEnter={() => setPreview(note.id)}
            onMouseLeave={() => setPreview(null)}
          >
            <button
              className={styles.noteToggle}
              aria-expanded={expanded}
              onClick={() => {
                setPreview(null)
                setPinned(pinned === note.id ? null : note.id)
              }}
            >
              <span>{title || 'Chapter note'}</span>
              <ChevronDown size={14} />
            </button>
            {expanded ? (
              <>
                <LessonText text={note.text} />
                {block?.citations
                  .filter(
                    (c, i, citations) =>
                      citations.findIndex(
                        other => other.source_id === c.source_id && other.anchor === c.anchor
                      ) === i
                  )
                  .map(c => (
                    <small key={c.source_id + ':' + c.anchor}>
                      {c.title} · {c.anchor}
                    </small>
                  ))}
                {block && block.id !== currentBlockId && (
                  <button className={styles.secondary} onClick={() => goToBlock(block.id)}>
                    Open teaching block
                  </button>
                )}
              </>
            ) : (
              <div className={styles.noteExcerpt}>
                <LessonText text={note.text} />
              </div>
            )}
          </article>
        )
      })}
      {notes.length > 3 && (
        <button className={styles.secondary} onClick={() => setShowAll(!showAll)}>
          {showAll ? 'Show recent notes' : 'Show all ' + notes.length + ' notes'}
        </button>
      )}
      {!notes.length && <p className={styles.meta}>Notes appear as you study.</p>}
    </section>
  )
}
