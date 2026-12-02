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
  onChoose: (kind: EvaluationToolKind | null) => void
  children: ReactNode
}) {
  const { t } = useTranslation()
  const name = useId()
  const Icon = tools[kind]
  const title = t('responsibilities.tools.' + kind)
  return (
    <details name="responsibility-work-tool" open={open}
      className={`group min-w-0 border-b border-border bg-background first:border-t ${styles.tool}`}>
      <summary aria-labelledby={name} onClick={event => {
        event.preventDefault()
        onChoose(open ? null : kind)
      }}
        className="grid min-h-14 cursor-pointer list-none grid-cols-[auto_minmax(0,1fr)_auto] items-center gap-3 rounded-sm px-1 py-3.5 hover:bg-muted/50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring sm:px-2 [&::-webkit-details-marker]:hidden">
        <span className="grid size-9 place-items-center rounded-lg bg-muted text-muted-foreground group-open:bg-primary/10 group-open:text-primary"><Icon aria-hidden className="size-[1.125rem]" /></span>
        <span className="min-w-0 [overflow-wrap:anywhere]">
          <span id={name} className="block text-[0.9375rem] font-semibold leading-5">{title}</span>
          <span className="mt-0.5 block text-sm leading-5 text-muted-foreground">
            {t('responsibilities.tools.' + kind + 'Description')}
          </span>
        </span>
        <ChevronDown aria-hidden className="mt-1 size-4 shrink-0 text-muted-foreground transition-transform duration-[var(--motion-fast)] group-open:rotate-180 motion-reduce:transition-none" />
      </summary>
      <div className={`min-w-0 space-y-4 rounded-md bg-muted/30 px-3 py-4 mb-3 sm:ms-12 sm:px-4 [&>section]:border-t-0 [&>section]:pt-0 ${styles.contents}`}>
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
