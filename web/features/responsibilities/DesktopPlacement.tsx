import { useEffect, useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/shared/ui'
import { apiFetch } from '@/shared/api/client'
import { url } from './api'
import type { Qualified } from './useAvailability'

export function DesktopPlacement({ gate, id }: { gate: Qualified; id: string }) {
  const { t } = useTranslation()
  const [attempt, setAttempt] = useState(0)
  const { owner, current } = gate
  const request = useMemo(() => ({ owner, current, id, attempt }), [owner, current, id, attempt])
  const [result, setResult] = useState<{
    request: typeof request
    status: 'hidden' | 'unavailable' | 'offline'
  } | null>(null)
  useEffect(() => {
    const { owner, current, id } = request
    const controller = new AbortController()
    async function read() {
      if (!current() || !owner.reviewedContext) return
      try {
        const endpoint = url(owner, '/responsibilities/' + encodeURIComponent(id) + '/computer/desktop-host')
        const response = await apiFetch(endpoint, {
          headers: { 'X-Responsibility-Context': owner.reviewedContext }, signal: controller.signal,
          credentials: 'include', cache: 'no-store', mode: 'same-origin', redirect: 'error', skipAuthRedirect: true,
        })
        const info = response.ok ? await response.json() : null
        if (controller.signal.aborted || !current()) return
        if ([401, 403, 404].includes(response.status)) setResult({ request, status: 'hidden' })
        else setResult({ request, status: info?.available === false && info.reason === 'no_qualified_isolated_desktop'
          ? 'unavailable' : 'offline' })
      } catch {
        if (!controller.signal.aborted && current()) setResult({ request, status: 'offline' })
      }
    }
    void read()
    return () => controller.abort()
  }, [request])
  if (!current() || result?.request !== request || result.status === 'hidden') return null
  return <section className="space-y-2 py-3" aria-label={t('Isolated desktop')}>
    <h3 className="text-sm font-semibold">{t('Isolated desktop')}</h3>
    <p className="text-sm text-muted-foreground" role="status">{result.status === 'offline'
      ? t('AVEN could not check the desktop host.')
      : t('Desktop work is unavailable. This service has no qualified isolated desktop host.')}</p>
    <Button variant="secondary" onClick={() => setAttempt(value => value + 1)}>{t('Check desktop host')}</Button>
  </section>
}
