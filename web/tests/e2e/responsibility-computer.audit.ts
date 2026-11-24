import { expect, test } from '@playwright/test'
import { createHash, randomUUID } from 'node:crypto'
import { existsSync, readFileSync, unlinkSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { setTimeout as delay } from 'node:timers/promises'

type Account = { username: string; password: string; uid: string }
type Fixture = {
  alice: Account
  bob: Account
  carol: Account
  workspaces: string[]
  instance: string
}

const prefix = '/api/responsibilities/v1'
const contextHeader = (scope: {
  principal_id: string
  workspace_id: string
  instance_id: string
  store_epoch: string
}) => ({
  'X-Responsibility-Context': Buffer.from(
    JSON.stringify([
      1,
      scope.principal_id,
      scope.workspace_id,
      scope.instance_id,
      scope.store_epoch,
    ])
  ).toString('base64url'),
})

test.use({ serviceWorkers: 'block' })
test('owner takes over a sandbox job, recovers its receipt, and verifies and withdraws the report', async ({
  baseURL,
  context,
  page,
  playwright,
}, info) => {
  test.setTimeout(260_000)
  page.setDefaultTimeout(30_000)
  const backend = process.env.N8_EVALUATION_BACKEND!
  const home = process.env.DEEPTUTOR_HOME!
  expect(backend).toMatch(/^http:\/\/127\.0\.0\.1:\d+$/)
  expect(baseURL).toMatch(/^http:\/\/127\.0\.0\.1:\d+$/)
  const fixture: Fixture = JSON.parse(readFileSync(join(home, 'browser-fixture.json'), 'utf8'))
  const mobile = info.project.name === 'n8-mobile'
  const account = mobile ? fixture.carol : fixture.alice
  const workspace = mobile ? '' : fixture.workspaces[0]
  const scoped = (path: string) => path + '?' + new URLSearchParams({ dt_workspace: workspace })
  const offOrigin: string[] = []
  const origin = new URL(baseURL!).origin
  page.on('response', async reply => {
    if (new URL(reply.url()).pathname === prefix + '/availability') {
      const state = await reply.json().catch(() => null)
      if (!state?.available)
        console.log(JSON.stringify({ availabilityStatus: reply.status(), reason: state?.reason }))
    }
  })
  await context.route(
    url => (url.protocol === 'http:' || url.protocol === 'https:') && url.origin !== origin,
    route => {
      offOrigin.push(route.request().url())
      return route.abort('blockedbyclient')
    }
  )
  const hmr = new URL(origin)
  hmr.protocol = 'ws:'
  await context.routeWebSocket(
    url => url.origin !== hmr.origin || url.pathname !== '/_next/webpack-hmr',
    socket => {
      offOrigin.push(socket.url())
      return socket.close({ code: 1008, reason: 'Outside evaluation origin' })
    }
  )

  // Use the native login route and the browser context's real cookie jar.
  // The computer exercise starts with an authenticated owner.
  const signIn = await context.request.post(origin + '/api/auth/login', {
    data: { username: account.username, password: account.password },
  })
  expect(signIn.ok()).toBeTruthy()
  await page.goto(scoped('/responsibilities'), { waitUntil: 'domcontentloaded' })
  const retryLoading = page.getByRole('button', { name: 'Retry loading', exact: true })
  const checkTracking = async () => {
    if (await retryLoading.isVisible()) await retryLoading.click()
    await expect(page.getByRole('button', { name: 'Accept a responsibility' })).toBeEnabled({
      timeout: 2_000,
    })
  }
  await expect(checkTracking).toPass({ timeout: 60_000 })

  const authority = await context.request.get(backend + scoped(prefix + '/availability'))
  expect(await authority.json()).toMatchObject({
    available: true,
    principal_id: account.uid,
    instance_id: fixture.instance,
  })
  const headers = contextHeader(await authority.json())
  const title = mobile ? 'Mobile sandbox evaluation' : 'Desktop sandbox evaluation'
  const admitted = await context.request.post(backend + scoped(prefix + '/commands'), {
    headers,
    data: {
      command_id: randomUUID(),
      protocol_version: '1.0',
      command: {
        operation: 'admit',
        request_id: randomUUID(),
        accept_tracking: true,
        scope: {
          title,
          outcome: 'Generate a worksheet report in the closed fixture',
          completion_criteria: ['Verify the report bytes'],
          execution_policy: 'tracking_only',
        },
      },
    },
  })
  expect(admitted.ok(), await admitted.text()).toBeTruthy()
  const { record } = await admitted.json()
  const parent = prefix + '/responsibilities/' + record.responsibility_id
  const computer = parent + '/computer'
  const read = async (path: string) => {
    for (let tries = 0; tries < 5; tries++) {
      const reply = await context.request.get(backend + scoped(path), { headers })
      const value = await reply.json()
      if (reply.ok()) return value
      if (!(
        reply.status() === 503 &&
        ['queue_expired', 'queue_full', 'control_busy', 'operation_unfinished'].includes(
          value.error?.code
        )
      ))
        throw Error(JSON.stringify(value))
      await delay(350 * (tries + 1))
    }
    throw Error('The observation stayed busy')
  }

  await page.goto(
    '/responsibilities?' +
      new URLSearchParams({
        responsibility: record.responsibility_id,
        dt_workspace: workspace,
        view: 'computer',
      }),
    { waitUntil: 'domcontentloaded' }
  )
  const panel = page.getByRole('region', { name: 'Computer supervision' })
  const control = (name: string) => panel.getByRole('button', { name, exact: true })
  const gate = join(home, 'n8-observe-step')
  const cleanupCut = join(home, 'n8-cut-cleanup-once')
  const waitForBrowser = () => expect.poll(() => readFileSync(gate, 'utf8'), { timeout: 25_000 }).toBe('open')
  let takeoverId = ''
  let lostCode = 0
  let withheldReceipt = true
  let takeoverPosts = 0
  let cleanupId = ''
  let cleanupCode = 0
  let cleanupPosts = 0
  let dropCleanupResponse = false
  let withheldCleanupReceipt = true
  let recoveredCleanup = false
  const runtime = (await read(computer + '/runtime')).runtime
  expect(runtime).toMatchObject({
    runtime_id: 'windows_appcontainer_worksheet',
    available: true,
    browser_version: '143.0.7499.4',
    network_policy: 'sealed_fixture',
  })
  writeFileSync(gate, '', { flag: 'wx' })
  try {
    await expect(async () => {
      if (await retryLoading.isVisible()) await retryLoading.click()
      await expect(control('Start sandbox run')).toBeEnabled({ timeout: 3_000 })
    }).toPass({ timeout: 45_000 })
    const runtimeDetails = panel.getByText('Runtime and capabilities', { exact: true })
    await runtimeDetails.focus()
    await page.keyboard.press('Enter')
    await expect(panel.getByText(/Windows AppContainer · Chromium 143\.0\.7499\.4/)).toBeVisible()
    await expect(panel.getByText(/The sealed|the sealed worksheet origin/)).toBeVisible()
    await expect(panel.getByText(/no live web, native desktop, interactive terminal/)).toBeVisible()
    expect(await panel.evaluate(node => node.scrollWidth <= node.clientWidth + 1)).toBe(true)
    await info.attach('worksheet-runtime', { body: await panel.screenshot(), contentType: 'image/png' })
    await page.route(
      url => !!takeoverId && url.pathname === computer + '/commands/' + takeoverId,
      route => withheldReceipt ? route.abort('failed') : route.continue()
    )
    await page.route(
      url => !!cleanupId && url.pathname === computer + '/commands/' + cleanupId,
      route => withheldCleanupReceipt ? route.abort('failed') : route.continue()
    )
    await page.route(
      url => url.pathname === computer + '/commands',
      async route => {
        const body = route.request().postDataJSON()
        if (body?.command?.operation === 'start')
          expect(body.command.expected_runtime).toBe(runtime.qualification)
        if (body?.command?.operation === 'cancel' && dropCleanupResponse) {
          cleanupPosts++
          cleanupId = body.command_id
          const response = await route.fetch()
          cleanupCode = response.status()
          if (cleanupCode !== 200) return route.fulfill({ response })
          return route.abort('failed')
        }
        if (body?.command?.operation !== 'takeover') return route.continue()
        takeoverPosts++
        takeoverId = body.command_id
        const response = await route.fetch()
        lostCode = response.status()
        if (lostCode !== 200) return route.fulfill({ response })
        await route.abort('failed')
      }
    )
    const runStatus = (text: string) => panel.getByRole('status').filter({ hasText: text })
    const ownerControl = runStatus('Owner control confirmed')
    const cleanupRequired = runStatus('Cleanup required')
    const startAndTakeOver = async (cutCleanup = false, startLabel = 'Start sandbox run') => {
      takeoverId = ''
      lostCode = 0
      withheldReceipt = true
      writeFileSync(gate, '')
      await control(startLabel).click()
      await expect(runStatus('Executing')).toBeVisible({ timeout: 25_000 })
      await waitForBrowser()
      if (cutCleanup) writeFileSync(cleanupCut, '', { flag: 'wx' })
      await control('Take over').click()
      await expect(control('Check original receipt')).toBeEnabled({ timeout: 25_000 })
      await expect(panel.getByText('The takeover result is unknown. Check the original receipt.')).toBeVisible()
      withheldReceipt = false
      const lookup = page.waitForResponse(response =>
        new URL(response.url()).pathname === computer + '/commands/' + takeoverId && response.ok()
      )
      await control('Check original receipt').click()
      expect(await (await lookup).json()).toMatchObject({ command_id: takeoverId, operation: 'takeover' })
      expect(lostCode).toBe(200)
      await expect(control('Check original receipt')).toHaveCount(0)
    }

    // Keep the desktop happy path and deterministically exercise cleanup on mobile.
    await startAndTakeOver(mobile)
    await expect(ownerControl.or(cleanupRequired)).toBeVisible({ timeout: 25_000 })
    if (mobile) {
      await expect(cleanupRequired).toBeVisible()
      expect(existsSync(cleanupCut)).toBe(false)
    }
    if (await cleanupRequired.isVisible()) {
      const firstTakeover = takeoverId
      const blocked = (await read(computer)).run
      expect(blocked).toMatchObject({ status: 'cleanup_required', mode: 'agent' })
      if (mobile) {
        expect(blocked.reason).toBe('cleanup_unconfirmed')
        expect((await read(computer + '/runtime')).run.reason).toBe('scratch_cleanup_unconfirmed')
        await expect(panel.getByText(/^Job stop confirmed\. Scratch cleanup is unconfirmed\./)).toBeVisible()
      }
      await expect(panel.getByText('Takeover request saved.')).toBeVisible()
      await expect(panel.getByLabel('Report draft', { exact: true })).toHaveCount(0)
      await expect(control('Start sandbox run')).toHaveCount(0)
      await info.attach('worksheet-cleanup-required', { body: await panel.screenshot(), contentType: 'image/png' })
      dropCleanupResponse = true
      await control('Retry cleanup and cancel run').click()
      const checkCleanup = control('Check cancellation receipt')
      await expect(checkCleanup).toBeEnabled({ timeout: 25_000 })
      await expect(panel.getByText('The cancellation result is unknown. Check the original receipt.')).toBeVisible()
      await expect(panel.getByLabel('Report draft', { exact: true })).toHaveCount(0)
      expect(cleanupCode).toBe(200)
      withheldCleanupReceipt = false
      const cleanupLookup = page.waitForResponse(response =>
        new URL(response.url()).pathname === computer + '/commands/' + cleanupId && response.ok()
      )
      await checkCleanup.click()
      expect(await (await cleanupLookup).json()).toMatchObject({
        command_id: cleanupId, run_id: blocked.run_id, operation: 'cancel',
      })
      await expect(checkCleanup).toHaveCount(0)
      expect(cleanupPosts).toBe(1)
      dropCleanupResponse = false
      await expect(runStatus('Cancelled')).toBeVisible({ timeout: 30_000 })
      expect((await read(computer)).run).toMatchObject({ run_id: blocked.run_id, status: 'cancelled', artifact: null })
      expect(await read(computer + '/commands/' + firstTakeover)).toMatchObject({
        command_id: firstTakeover, run_id: blocked.run_id, operation: 'takeover',
      })
      expect(takeoverPosts).toBe(1)
      console.log(JSON.stringify({ project: info.project.name, cleanup: 'original run cancelled without repeating takeover' }))
      recoveredCleanup = true
      await startAndTakeOver(false, 'Start a new worksheet')
      expect((await read(computer + '/commands/' + takeoverId)).run_id).not.toBe(blocked.run_id)
    }
    await expect(ownerControl).toBeVisible({ timeout: 25_000 })
  } finally {
    unlinkSync(gate)
    if (existsSync(cleanupCut)) unlinkSync(cleanupCut)
  }
  expect(takeoverPosts).toBe(recoveredCleanup ? 2 : 1)
  const original = await read(computer + '/commands/' + takeoverId)
  expect(original.operation).toBe('takeover')
  const afterTakeover = await read(computer)
  expect(afterTakeover.run).toMatchObject({
    status: 'owner_control',
    mode: 'owner',
    in_flight: null,
  })
  expect(
    afterTakeover.run.events.some((event: { status: string }) => event.status === 'stopping')
  ).toBeTruthy()
  const draft = panel.getByLabel('Report draft', { exact: true })
  await draft.focus()
  await draft.fill('Owner reading room')
  await page.keyboard.press('Tab')
  await expect(panel.getByLabel('Reading window', { exact: true })).toBeFocused()
  await panel.getByLabel('Reading window', { exact: true }).selectOption('afternoon')
  await control('Save form').click()
  await expect(panel.getByRole('status').filter({ hasText: 'Form saved' })).toBeVisible({
    timeout: 25_000,
  })
  await control('Generate report').click()
  await expect(control('Download report')).toBeEnabled({ timeout: 25_000 })
  const finished = await read(computer)
  const asset = computer + '/runs/' + finished.run.run_id + '/artifact'
  const download = page.waitForEvent('download')
  await control('Download report').click()
  const saved = await download
  expect(saved.suggestedFilename()).toBe('reading-report.txt')
  const contents = readFileSync((await saved.path())!)
  expect(contents.toString()).toBe('Reading room: Owner reading room\nWindow: afternoon\n')
  expect(createHash('sha256').update(contents).digest('hex')).toBe(finished.run.artifact.sha256)
  expect(await read(parent + '/memory')).toMatchObject({ memories: [], reviews: [] })

  const restart = join(home, 'restart-server')
  writeFileSync(restart, '', { flag: 'wx' })
  await expect.poll(() => existsSync(restart), { timeout: 50_000 }).toBe(false)
  await page.reload({ waitUntil: 'domcontentloaded' })
  await expect(checkTracking).toPass({ timeout: 60_000 })
  await expect(control('Download report')).toBeEnabled({ timeout: 25_000 })
  await control('Withdraw report access').click()
  await expect(control('Download report')).toHaveCount(0, { timeout: 25_000 })
  expect((await context.request.get(backend + scoped(asset), { headers })).status()).toBe(404)

  // A separate run starts from the blank logical checkpoint after the prior
  // holder completed. Cancel it with an actual browser process reserved.
  writeFileSync(gate, '', { flag: 'wx' })
  try {
    await control('Start sandbox run').click()
    await expect(panel.getByRole('status').filter({ hasText: 'Executing' })).toBeVisible()
    await waitForBrowser()
    await control('Cancel run').click()
    await expect(panel.getByRole('status').filter({ hasText: 'Cancelled' })).toBeVisible({ timeout: 30_000 })
  } finally {
    unlinkSync(gate)
  }
  const cancelled = (await read(computer)).run
  expect(cancelled.run_id).not.toBe(finished.run.run_id)
  expect(cancelled).toMatchObject({ status: 'cancelled', stage: 'blank', artifact: null })
  await expect(control('Take over')).toHaveCount(0)
  await page.evaluate(() => window.dispatchEvent(new CustomEvent('deeptutor:language', { detail: { language: 'de' } })))
  await expect(page.locator('html')).toHaveAttribute('lang', 'de', { timeout: 25_000 })
  await expect(page.getByRole('region', { name: 'Computer überwachen' }).getByText('Laufzeit und Funktionen')).toBeVisible({ timeout: 25_000 })

  const outsider = await playwright.request.newContext({ baseURL: backend })
  try {
    const { username, password } = fixture.bob
    const login = await outsider.post('/api/auth/login', { data: { username, password } })
    expect(login.ok(), await login.text()).toBeTruthy()
    const other = await outsider.get(prefix + '/availability')
    const otherHeaders = contextHeader(await other.json())
    expect((await outsider.get(computer, { headers: otherHeaders })).status()).toBe(404)
    expect((await outsider.get(asset, { headers: otherHeaders })).status()).toBe(404)
  } finally {
    await outsider.dispose()
  }
  expect(offOrigin).toEqual([])
  console.log(
    JSON.stringify({
      project: info.project.name,
      takeover: original.operation,
      report: finished.run.artifact.sha256,
      ownerRestart: true,
      withdrawn: true,
      cancelled: true,
      cleanupFaultInjected: mobile,
      recoveredCleanup,
      runtimeQualification: runtime.qualification,
      locale: 'de',
      browserEgress: offOrigin.length,
    })
  )
})
