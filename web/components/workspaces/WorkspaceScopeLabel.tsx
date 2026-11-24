'use client'

import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { recoveryPrincipal } from '@/lib/recovery-principal'
import { activeWorkspaceId } from '@/lib/workspace-scope'
import { listWorkspaces } from '@/lib/workspaces-api'

export function WorkspaceScopeLabel({ workspace }: { workspace: string }) {
  const { t } = useTranslation()
  const principal = recoveryPrincipal()
  const scope = JSON.stringify([principal, workspace])
  const [label, setLabel] = useState<{ scope: string; name: string } | null>(null)
  useEffect(() => {
    if (!workspace || !principal) return
    let live = true
    void listWorkspaces().then(rows => {
      if (!live || recoveryPrincipal() !== principal || activeWorkspaceId() !== workspace) return
      const name = rows.find(row => row.workspace_id === workspace && row.status === 'ready')?.display_name
      if (name?.trim()) setLabel({ scope, name })
    }).catch(() => {
      // The reviewed workspace ID is still available if its display name could not be loaded.
    })
    return () => { live = false }
  }, [principal, scope, workspace])

  return <>{workspace ? t('Workspace {{name}}', { name: label?.scope === scope ? label.name : workspace }) : t('General workspace')}</>
}
