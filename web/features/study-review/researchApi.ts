import { reviewJson } from './api'
import type { ReviewTarget } from './model'
import {
  parseResearchDetail, parseResearchItem, parseResearchPreview, type ResearchAdmission, type ResearchDetail, type ResearchItem,
  type ResearchPreview, type ResearchRequest,
} from './research'

const RESEARCH = '/research-connections'

export async function previewResearchConnection(workspace: string, request: ResearchRequest, signal: AbortSignal): Promise<ResearchPreview> {
  return parseResearchPreview(await reviewJson<unknown>(workspace, RESEARCH + '/preview', signal, request), request, workspace)
}

/** Admission answers with the saved item (201), and with the same item again for an exact replay. */
export async function admitResearchConnection(workspace: string, command: ResearchAdmission, signal: AbortSignal): Promise<ResearchDetail> {
  return parseResearchDetail(await reviewJson<unknown>(workspace, RESEARCH, signal, command))
}

export async function listResearchConnections(workspace: string, query: { sessionId: string } | 'all', signal: AbortSignal): Promise<ResearchItem[]> {
  const path = RESEARCH + (query === 'all' ? '' : '?' + new URLSearchParams({ session_id: query.sessionId }).toString())
  const response = await reviewJson<{ items?: unknown }>(workspace, path, signal)
  if (!Array.isArray(response?.items)) throw new Error('Invalid research connection list')
  const items = response.items.map(parseResearchItem)
  // A withdrawn item no longer names its conversation; the server's own session filter covers it.
  return query === 'all' ? items : items.filter(item => item.source_withdrawn || item.origin?.session_id === query.sessionId)
}

export async function readResearchConnection(workspace: string, target: ReviewTarget, signal: AbortSignal): Promise<ResearchDetail> {
  const path = RESEARCH + '/' + encodeURIComponent(target.id) + '?revision=' + target.revision
  return parseResearchDetail(await reviewJson<unknown>(workspace, path, signal), target)
}

/** Callers read `receipt_missing` from the error: only that code means the command never committed. */
export async function checkResearchCommand(workspace: string, commandId: string, signal: AbortSignal): Promise<ResearchItem> {
  return parseResearchItem(await reviewJson<unknown>(workspace, RESEARCH + '/commands/' + encodeURIComponent(commandId), signal))
}

export async function stopResearchConnection(workspace: string, target: ReviewTarget, commandId: string, signal: AbortSignal): Promise<ResearchItem> {
  const item = parseResearchItem(await reviewJson<unknown>(workspace, RESEARCH + '/' + encodeURIComponent(target.id) + '/stop', signal, {
    revision: target.revision, command_id: commandId,
  }))
  if (item.id !== target.id) throw new Error('Stop response identifies a different research connection')
  return item
}
