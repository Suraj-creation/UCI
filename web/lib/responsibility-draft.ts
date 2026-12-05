import { randomUuid } from './random-uuid'
import { recoveryPrincipal, RECOVERY_PRINCIPAL_CHANGED } from './recovery-principal'
import { activeWorkspaceId, scopedUrl } from './workspace-scope'

export type ResponsibilityDraftScope = { principal: string; workspace: string; proof: string }
export type ResponsibilityDraftReference =
  | { sessionId: null }
  | { sessionId: string; title: string; reply?: string }
export const RESPONSIBILITY_AVAILABILITY_CHANGED = 'deeptutor:responsibility-availability'
type Offer = {
  scope: ResponsibilityDraftScope
  reference: ResponsibilityDraftReference | null
  generation: symbol
  source: string
  destination: string
  expiresAt: number
  discard: () => void
}

const draftLifetimeMs = 45_000
const navigationEvents = [RECOVERY_PRINCIPAL_CHANGED, 'deeptutor:before-workspace-switch', 'popstate', 'pagehide']
let offer: Offer | null = null

function locationKey() {
  return window.location.pathname + window.location.search
}

function sameAccountWorkspace(scope: ResponsibilityDraftScope) {
  return !!scope.proof && recoveryPrincipal() === scope.principal && activeWorkspaceId() === scope.workspace
}

/** The URL carries an opaque presentation hint. The receiver still qualifies its own read. */
export function stageResponsibilityDraft(
  scope: ResponsibilityDraftScope,
  reference: ResponsibilityDraftReference | null,
  generation = Symbol(),
): string | null {
  const source = locationKey()
  const pathname = window.location.pathname
  if (
    !sameAccountWorkspace(scope) ||
    !/^\/chat(?:\/[\w-]+)?$/.test(pathname) ||
    (reference && pathname !== (reference.sessionId ? '/chat/' + reference.sessionId : '/chat'))
  ) return null
  const destination = scopedUrl('/responsibilities?draft=' + randomUuid(), scope.workspace)
  offer?.discard()
  const availabilityChanged = (event: Event) => {
    const changed = (event as CustomEvent<Partial<ResponsibilityDraftScope>>).detail
    if (changed?.principal === scope.principal && changed.workspace === scope.workspace) discard()
  }
  const discard = () => {
    clearTimeout(timer)
    for (const event of navigationEvents) window.removeEventListener(event, discard)
    window.removeEventListener(RESPONSIBILITY_AVAILABILITY_CHANGED, availabilityChanged)
    if (offer?.discard === discard) offer = null
  }
  const timer = setTimeout(discard, draftLifetimeMs)
  offer = { scope, reference, generation, source, destination, expiresAt: Date.now() + draftLifetimeMs, discard }
  for (const event of navigationEvents) window.addEventListener(event, discard, { once: true })
  window.addEventListener(RESPONSIBILITY_AVAILABILITY_CHANGED, availabilityChanged)
  return destination
}

/** A source can retire its generation while the navigation is still pending. */
export function retireResponsibilityDraftSource(generation: symbol) {
  if (offer?.generation === generation && locationKey() !== offer.destination) offer.discard()
}

/** Called by the root navigator after a route commit. Only this transition may keep the offer. */
export function observeResponsibilityDraftRoute(pathname: string | null) {
  if (!offer || !pathname || window.location.pathname !== pathname) return
  const location = locationKey()
  if (location !== offer.source && location !== offer.destination) offer.discard()
}

/** Consume once after a fresh, writable native admission read. A mismatch destroys the reference. */
export function takeResponsibilityDraft(scope: ResponsibilityDraftScope): ResponsibilityDraftReference | null {
  const staged = offer
  if (!staged) return null
  staged.discard()
  if (
    Date.now() >= staged.expiresAt || locationKey() !== staged.destination || !sameAccountWorkspace(scope) ||
    scope.principal !== staged.scope.principal || scope.workspace !== staged.scope.workspace ||
    scope.proof !== staged.scope.proof
  ) return null
  return staged.reference
}
