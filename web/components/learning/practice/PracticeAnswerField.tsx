'use client'

import Markdown from '@/components/common/MarkdownRenderer'
import { INERT_PRACTICE_MARKDOWN, practiceMarkdown } from '@/lib/practice-content'
import { useTranslation } from 'react-i18next'

export function PracticeAnswerField({
  id,
  multi,
  options,
  answer,
  onChange,
  disabled,
  inertMarkdown = false,
}: {
  id: number | string
  multi: boolean
  options?: Record<string, string> | null
  answer: string
  onChange: (answer: string) => void
  disabled: boolean
  inertMarkdown?: boolean
}) {
  const { t } = useTranslation()
  const choices = Object.entries(options || {})
  const markdownProps = inertMarkdown ? INERT_PRACTICE_MARKDOWN : { allowHtml: false }
  return (
    <>
      {multi && (
        <p className="mt-3 text-xs text-muted-foreground">{t('Select all correct answers')}</p>
      )}
      {choices.length > 0 ? (
        <fieldset disabled={disabled} className="mt-6 grid gap-2">
          <legend className="sr-only">{t('Your answer')}</legend>
          {choices.map(([key, text]) => {
            const selected = multi ? answer.split(',').includes(key) : answer === key
            return (
              <label
                key={key}
                className={`flex cursor-pointer items-start gap-3 rounded-xl border p-3 text-sm ${selected ? 'border-primary bg-primary/5' : 'border-border hover:bg-muted/40'}`}
              >
                <input
                  type={multi ? 'checkbox' : 'radio'}
                  name={`practice-${id}`}
                  checked={selected}
                  value={key}
                  onChange={() =>
                    onChange(
                      multi
                        ? (selected
                            ? answer.split(',').filter(value => value !== key)
                            : [...answer.split(',').filter(Boolean), key]
                          )
                            .sort()
                            .join(',')
                        : key
                    )
                  }
                  className="mt-1 accent-primary"
                />
                <span className="font-semibold">{key}</span>
                <div className="min-w-0">
                  <Markdown content={practiceMarkdown(text)} {...markdownProps} className={inertMarkdown ? 'overflow-x-auto' : undefined} />
                </div>
              </label>
            )
          })}
        </fieldset>
      ) : (
        <label className="mt-6 block text-sm font-medium">
          {t('Your answer')}
          <textarea
            value={answer}
            onChange={event => onChange(event.target.value)}
            disabled={disabled}
            maxLength={20000}
            rows={5}
            placeholder={t('Try recalling the answer before revealing it.')}
            className="mt-2 block w-full resize-y rounded-xl border border-border bg-background p-3 font-normal outline-none focus:border-primary"
          />
        </label>
      )}
    </>
  )
}
