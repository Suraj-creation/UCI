import { devices, expect, test, type BrowserContext, type Locator, type Page } from '@playwright/test'
import { existsSync, readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import type { SchemaCommandEnvelope, SchemaCommandResult, SchemaSnapshot } from '../../contracts/generated/api'

type Account = { username: string; password: string }
type Fixture = { alice: Account; bob: Account; workspaces: string[]; instance: string }
const prefix = '/api/responsibilities/v1'
const commands = prefix + '/commands'

const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true })

async function ready(page: Page, locator: Locator) {
  let attempts = 0
  await expect(async () => {
    const retry = button(page, 'Retry loading').first()
    if (attempts < 3 && (await retry.isVisible()) && (await retry.isEnabled())) {
      attempts++
      await retry.click()
    }
    await expect(locator).toBeEnabled({ timeout: 3_000 })
  }).toPass({ timeout: 50_000, intervals: [500, 1000, 2000] })
}

test.use({ serviceWorkers: 'block' })

test('a desktop and a phone share one canonical parent and recover from stale access', async ({
  page, context, browser, baseURL,
}, info) => {
  test.setTimeout(240_000)
  expect(baseURL).toMatch(/^http:\/\/127\.0\.0\.1:\d+$/)
  const home = process.env.DEEPTUTOR_HOME!
  const fixture: Fixture = JSON.parse(readFileSync(join(home, 'browser-fixture.json'), 'utf8'))
  const workspace = fixture.workspaces[0]
  const query = new URLSearchParams({ dt_workspace: workspace })
  const scoped = (path: string) => path + '?' + query
  const origin = new URL(baseURL!).origin
  const phone = await browser.newContext({ ...devices['Pixel 7'], baseURL, serviceWorkers: 'block' })
  const outsider = await browser.newContext({ baseURL, serviceWorkers: 'block' })
  const offOrigin: string[] = []
  async function contain(client: BrowserContext) {
    await client.route(url => ['http:', 'https:'].includes(url.protocol) && url.origin !== origin, route => {
      offOrigin.push(new URL(route.request().url()).origin)
      return route.abort('blockedbyclient')
    })
    const hmr = new URL('/_next/webpack-hmr', origin)
    hmr.protocol = 'ws:'
    await client.routeWebSocket(url => url.pathname !== hmr.pathname || url.origin !== hmr.origin, socket => {
      offOrigin.push(new URL(socket.url()).origin)
      return socket.close()
    })
  }
  async function signIn(client: BrowserContext, account: Account) {
    const { username, password } = account
    const response = await client.request.post('/api/auth/login', { data: { username, password } })
    expect(response.status()).toBe(200)
  }
  const commandResponse = (target: Page) => target.waitForResponse(response =>
    new URL(response.url()).pathname === commands && response.request().method() === 'POST',
  )
  async function control(target: Page, label: string) {
    await ready(target, button(target, label))
    await button(target, label).click()
    await target.getByRole('dialog').getByRole('button', { name: label, exact: true }).click()
  }
  async function snapshot(client: BrowserContext): Promise<SchemaSnapshot> {
    const response = await client.request.get(scoped(prefix + '/snapshot'))
    expect(response.status(), await response.text()).toBe(200)
    return response.json()
  }

  let releaseStale = () => {}
  try {
    await Promise.all([contain(context), contain(phone), contain(outsider)])
    await Promise.all([signIn(context, fixture.alice), signIn(phone, fixture.alice), signIn(outsider, fixture.bob)])
    await page.goto(scoped('/responsibilities'))
    const title = 'One responsibility across two browsers'
    const admit = button(page, 'Accept a responsibility')
    await ready(page, admit)
    await admit.click()
    await page.getByLabel('Title', { exact: true }).fill(title)
    await page.getByLabel('Outcome', { exact: true }).fill('Keep a single account of the work across two browsers.')
    await page.getByLabel('Criterion 1', { exact: true }).fill('Verify the original command disposition.')
    const admitted = commandResponse(page)
    await button(page, 'Accept and track').click()
    const accepted = await admitted
    expect(accepted.status(), await accepted.text()).toBe(200)
    const original: SchemaCommandResult = await accepted.json()
    const id = original.record!.responsibility_id
    const detail = prefix + '/responsibilities/' + id
    const parentUrl = '/responsibilities?' + new URLSearchParams({ responsibility: id, dt_workspace: workspace })
    const phonePage = await phone.newPage()
    const phoneNetwork = await phone.newCDPSession(phonePage)
    await phoneNetwork.send('Network.enable')
    const phoneStreams = new Map<string, { cursor: string; lastHeartbeat: number }>()
    const phoneChanges = new Map<string, string>()
    let heartbeats = 0
    phoneNetwork.on('Network.responseReceived', ({ requestId, response }) => {
      if (response.status !== 200 || response.mimeType !== 'text/event-stream') return
      const url = new URL(response.url)
      const cursor = url.searchParams.get('cursor')
      if (url.origin === origin && url.pathname === prefix + '/events' &&
        url.searchParams.get('dt_workspace') === workspace && cursor)
        phoneStreams.set(requestId, { cursor, lastHeartbeat: 0 })
    })
    phoneNetwork.on('Network.loadingFinished', ({ requestId }) => { phoneStreams.delete(requestId) })
    phoneNetwork.on('Network.loadingFailed', ({ requestId }) => { phoneStreams.delete(requestId) })
    phoneNetwork.on('Network.eventSourceMessageReceived', event => {
      const stream = phoneStreams.get(event.requestId)
      if (!stream) return
      if (event.eventName === 'stream_heartbeat' && event.data === '{}') stream.lastHeartbeat = ++heartbeats
      if (event.eventName === 'responsibility_changed') phoneChanges.set(event.eventId, event.data)
    })
    await phonePage.goto(parentUrl)
    await ready(phonePage, button(phonePage, 'Cancel responsibility'))
    await expect(phonePage.getByRole('heading', { name: title })).toBeVisible()
    const before = await snapshot(context)
    expect(await snapshot(phone)).toEqual(before)
    expect((await outsider.request.get(scoped(detail))).status()).toBe(403)
    expect((await outsider.request.get(detail)).status()).toBe(404)
    await expect.poll(() => phoneStreams.size, { timeout: 30_000, message: 'Phone has an open scoped SSE connection' })
      .toBeGreaterThan(0)

    // Delay a real phone command at transport so the desktop can commit a
    // competing control before the original request reaches the native owner.
    let recordCommand!: (command: SchemaCommandEnvelope) => void
    const captured = new Promise<SchemaCommandEnvelope>(resolve => { recordCommand = resolve })
    const hold = new Promise<void>(resolve => { releaseStale = resolve })
    await phonePage.route(url => url.pathname === commands, async route => {
      const envelope = route.request().postDataJSON() as SchemaCommandEnvelope
      if (envelope.command.operation !== 'cancel') return route.continue()
      recordCommand(envelope)
      await hold
      await route.continue()
    }, { times: 1 })
    const remoteCancel = commandResponse(phonePage)
    await control(phonePage, 'Cancel responsibility')
    const stale = await captured
    const pause = commandResponse(page)
    await control(page, 'Pause tracking')
    const pauseReply = await pause
    expect(pauseReply.status(), await pauseReply.text()).toBe(200)
    const paused: SchemaCommandResult = await pauseReply.json()
    // The phone has not received its POST response. The visible selected detail
    // must observe the desktop's stream update before that response is released.
    expect(paused).toMatchObject({ outcome: 'applied', record: { responsibility_id: id, state: 'paused' } })
    expect(paused.cursor).toBeTruthy()
    await expect.poll(() => {
      const frame = paused.cursor && phoneChanges.get(paused.cursor)
      return frame ? JSON.parse(frame) : null
    }, { timeout: 15_000, message: 'Phone received the exact pause over its scoped SSE connection' }).toMatchObject({
      event: 'responsibility_changed',
      cursor: paused.cursor,
      seq: paused.last_seq,
      command_id: paused.command_id,
      record: paused.record,
    })
    const phoneDetail = phonePage.getByRole('region', { name: 'Current scope', exact: true })
    await expect(phoneDetail.getByRole('status').filter({ hasText: 'Paused' })).toBeVisible({ timeout: 15_000 })
    const versionLabel = 'Record version ' + paused.record!.record_version + ' · Scope version ' + paused.record!.scope_version
    await expect(phoneDetail.getByText(versionLabel, { exact: true })).toBeVisible()
    releaseStale()
    const cancelReply = await remoteCancel
    expect(cancelReply.status(), await cancelReply.text()).toBe(409)
    const rejected: SchemaCommandResult = await cancelReply.json()
    expect(rejected).toMatchObject({
      command_id: stale.command_id, outcome: 'rejected', reason: 'version_conflict', transition_ids: [],
    })
    const originalLookup = await context.request.get(scoped(commands + '/' + stale.command_id))
    expect(originalLookup.status()).toBe(200)
    expect(await originalLookup.json()).toEqual(rejected)
    const replay = await context.request.post(scoped(commands), { data: stale })
    expect(replay.headers()['x-responsibility-duplicate']).toBe('true')
    expect(await replay.json()).toEqual(rejected)
    await ready(phonePage, button(phonePage, 'Resume tracking'))
    await expect(phonePage.getByRole('dialog').getByText(/This responsibility changed/)).toHaveCount(1)
    // Resume can be ready from HTTP before the post-conflict SSE stream opens.
    // A fresh pulse on that connection arms silence detection before shutdown.
    await phonePage.bringToFront()
    const heartbeatFloor = heartbeats
    await expect.poll(() => [...phoneStreams.values()].some(stream =>
      stream.cursor === paused.cursor && stream.lastHeartbeat > heartbeatFloor
    ), { timeout: 30_000, message: 'Phone received a fresh heartbeat on the current paused stream' }).toBe(true)

    // The launcher replaces the actual owner against the retained store while
    // only the phone loses its ability to verify the reconnect.
    let offline = true
    let abortedReads = 0
    await phonePage.route(url => url.pathname === prefix + '/availability', route => {
      if (!offline) return route.continue()
      abortedReads++
      return route.fulfill({ status: 500, contentType: 'text/plain', body: 'Internal Server Error' })
    })
    const restart = join(home, 'restart-server')
    writeFileSync(restart, '', { flag: 'wx' })
    await expect.poll(() => existsSync(restart), { timeout: 60_000 }).toBe(false)
    await expect.poll(() => abortedReads, { timeout: 60_000 }).toBeGreaterThan(0)
    await expect(phonePage.getByRole('heading', { name: title })).toBeVisible()
    await expect(button(phonePage, 'Resume tracking')).toBeDisabled()
    await expect(phonePage.getByText(/Checking for the latest saved changes|This view may be out of date/))
      .toBeVisible()
    await info.attach('phone-stale-cut', { body: await phonePage.screenshot(), contentType: 'image/png' })
    offline = false
    await ready(phonePage, button(phonePage, 'Resume tracking'))
    const phoneCut = await snapshot(phone)
    expect(phoneCut).toEqual(await snapshot(context))
    expect(phoneCut.records).toEqual([paused.record])
    expect(phoneCut.store_epoch).toBe(before.store_epoch)
    const final = await context.request.get(scoped(detail))
    expect(final.status()).toBe(200)
    expect((await final.json()).history.map((row: { reason: string }) => row.reason)).not.toContain('cancelled')
    expect(offOrigin).toEqual([])
    console.log(JSON.stringify({ sameParent: true, staleControl: 'version_conflict', ownerRestart: true,
      phoneRecovered: true, offOrigin: offOrigin.length }))
  } finally {
    releaseStale()
    await Promise.all([phone.close(), outsider.close()])
  }
})
