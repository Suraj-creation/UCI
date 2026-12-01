'use client'

import { useTranslation } from 'react-i18next'
import { parsePairedCopy } from './pairedNotes'

export function PairedCopyFacts({ content }: { content: string }) {
  const { t } = useTranslation()
  const proposal = parsePairedCopy(content)
  if (!proposal) return null
  return (
    <dl className="grid min-w-0 gap-3 text-sm sm:grid-cols-2">
      <div className="break-all">
        <dt className="text-muted-foreground">{t('Source file')}</dt>
        <dd>{proposal.directory}/{proposal.source}</dd>
      </div>
      <div className="break-all">
        <dt className="text-muted-foreground">{t('New file')}</dt>
        <dd>{proposal.directory}/{proposal.destination}</dd>
      </div>
      <div className="break-all">
        <dt className="text-muted-foreground">{t('Source revision (SHA-256)')}</dt>
        <dd>{proposal.source_revision}</dd>
      </div>
      <div className="break-all">
        <dt className="text-muted-foreground">{t('Source identity and size')}</dt>
        <dd>{proposal.source_identity} · {proposal.byte_length} {t('bytes')}</dd>
      </div>
      <div className="break-all">
        <dt className="text-muted-foreground">{t('Device and directory grant')}</dt>
        <dd>{proposal.device} · {proposal.grant_id} · {proposal.generation}</dd>
      </div>
    </dl>
  )
}
