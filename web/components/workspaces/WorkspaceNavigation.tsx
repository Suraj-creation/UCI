'use client'

import { Suspense, useEffect } from 'react'
import { usePathname, useRouter, useSearchParams } from 'next/navigation'
import { observeResponsibilityDraftRoute } from '@/lib/responsibility-draft'
import { activeWorkspaceId, registerWorkspaceNavigator, selectWorkspace } from '@/lib/workspace-scope'

function DraftRouteObserver() {
  const pathname = usePathname()
  const query = useSearchParams()
  useEffect(() => observeResponsibilityDraftRoute(pathname), [pathname, query])
  return null
}

/** Cross-store navigation disposes client runtimes. Links own their scope explicitly. */
export function WorkspaceNavigation() {
  const router = useRouter()
  useEffect(() => registerWorkspaceNavigator(path => {
    const target = new URL(path, window.location.origin)
    if (window.location.pathname === '/chat' && target.pathname === '/chat' &&
        target.searchParams.get('dt_workspace') !== activeWorkspaceId()) {
      // This page's server route is unchanged. The search parameter updates
      // the workspace runtime boundary without a competing route transition.
      window.history.pushState(null, '', path)
    } else {
      router.push(path)
    }
  }), [router])
  useEffect(() => {
    const follow = (event: MouseEvent) => {
      const anchor = (event.target as Element).closest?.('a[href]') as HTMLAnchorElement | null
      if (!anchor || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey ||
          event.button !== 0 || anchor.target === '_blank' || anchor.hasAttribute('download')) return
      const url = new URL(anchor.href)
      if (url.origin !== window.location.origin) return
      const target = url.searchParams.get('dt_workspace') ?? url.searchParams.get('workspace') ?? ''
      if (target !== activeWorkspaceId()) {
        event.preventDefault()
        event.stopImmediatePropagation()
        void selectWorkspace(target, url.toString())
      }
    }
    document.addEventListener('click', follow, true)
    return () => document.removeEventListener('click', follow, true)
  }, [])
  return <Suspense fallback={null}><DraftRouteObserver /></Suspense>
}
