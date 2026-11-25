import { useId, type ReactNode } from 'react'
import { BarChart3, CalendarClock, ChevronDown, FileSearch, Monitor, NotebookPen, Send, Waypoints } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import styles from './EvaluationTool.module.css'

const tools = {
  study: FileSearch,
  planning: Waypoints,
  usage: BarChart3,
  actions: Send,
  routines: CalendarClock,
  memory: NotebookPen,
  computer: Monitor,
} as const

export type EvaluationToolKind = keyof typeof tools
export function isEvaluationTool(value: string | null): value is EvaluationToolKind {
  return value !== null && Object.hasOwn(tools, value)
}

export function EvaluationTool({ kind, open, onChoose, children }: {
  kind: EvaluationToolKind
  open: boolean
  onChoose: (kind: EvaluationToolKind) => void
  children: ReactNode
}) {
  const { t } = useTranslation()
  const name = useId()
  const Icon = tools[kind]
  const title = t('responsibilities.tools.' + kind)
  return (
    <details name="responsibility-work-tool" open={open}
      onToggle={event => {
        if (!open && event.currentTarget.open && event.currentTarget.isConnected) onChoose(kind)
      }}
      className={`group min-w-0 rounded-xl border border-border bg-background ${styles.tool}`}>
      <summary aria-labelledby={name}
        className="grid min-h-14 cursor-pointer list-none grid-cols-[auto_minmax(0,1fr)_auto] items-start gap-3 rounded-xl px-3 py-3 hover:bg-muted/60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring sm:px-4 [&::-webkit-details-marker]:hidden">
        <Icon aria-hidden className="mt-1 size-4 shrink-0 text-muted-foreground" />
        <span className="min-w-0 [overflow-wrap:anywhere]">
          <span id={name} className="block text-sm font-semibold">{title}</span>
          <span className="mt-0.5 block text-sm leading-5 text-muted-foreground">
            {t('responsibilities.tools.' + kind + 'Description')}
          </span>
        </span>
        <ChevronDown aria-hidden className="mt-1 size-4 shrink-0 text-muted-foreground transition-transform duration-[var(--motion-fast)] group-open:rotate-180 motion-reduce:transition-none" />
      </summary>
      <div className={`min-w-0 space-y-4 border-t border-border px-3 py-4 sm:px-4 [&>section]:border-t-0 [&>section]:pt-0 ${styles.contents}`}>
        {children}
      </div>
    </details>
  )
}

export function EmptyEvaluationTools() {
  const { t } = useTranslation()
  return (
    <p className={`rounded-xl border border-dashed border-border px-4 py-5 text-sm text-muted-foreground ${styles.empty}`}>
      {t('responsibilities.evaluationToolsEmpty')}
    </p>
  )
}
