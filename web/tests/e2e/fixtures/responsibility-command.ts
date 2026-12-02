import type { APIResponse } from '@playwright/test'
import { setTimeout as delay } from 'node:timers/promises'

export async function submitOriginal(commandId: string, send: () => Promise<APIResponse>) {
  for (let attempt = 1; ; attempt++) {
    const response = await send()
    if (response.status() !== 503 || attempt === 3) return response
    const error = (await response.json().catch(() => null))?.error
    if (error?.command_id !== commandId || error.outcome !== 'not_applied' ||
        !['queue_expired', 'queue_full', 'transaction_deadline'].includes(error.code)) return response
    await delay(attempt * 400)
  }
}
