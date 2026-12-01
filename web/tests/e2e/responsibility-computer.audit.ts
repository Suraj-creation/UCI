import { expect, test, type APIResponse, type Locator } from '@playwright/test'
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

async function submitOriginal(commandId: string, send: () => Promise<APIResponse>) {
  for (let attempt = 1; ; attempt++) {
    const response = await send()
    if (response.status() !== 503 || attempt === 3) return response
    const error = (await response.json().catch(() => null))?.error
    if (error?.command_id !== commandId || error.outcome !== 'not_applied' ||
        !['queue_expired', 'queue_full', 'transaction_deadline'].includes(error.code)) return response
    await delay(attempt * 400)
  }
}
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
  browser,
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
  const handback = process.env.N8_TEST_SESSION_CONTROL === '1'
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
  const waitForControl = (control: Locator) => expect(async () => {
    if (await retryLoading.isVisible()) await retryLoading.click()
    await expect(control).toBeEnabled({ timeout: 2_000 })
  }).toPass({ timeout: 60_000 })
  await waitForControl(page.getByRole('button', { name: 'Accept a responsibility', exact: true }))

  const authority = await context.request.get(backend + scoped(prefix + '/availability'))
  expect(await authority.json()).toMatchObject({
    available: true,
    principal_id: account.uid,
    instance_id: fixture.instance,
  })
  const headers = contextHeader(await authority.json())
  const title = mobile ? 'Mobile sandbox evaluation' : 'Desktop sandbox evaluation'
  const admission = {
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
  }
  const admitted = await submitOriginal(admission.command_id, () => context.request.post(backend + scoped(prefix + '/commands'), {
    headers, data: admission,
  }))
  expect(admitted.ok(), await admitted.text()).toBeTruthy()
  const { record } = await admitted.json()
  const parent = prefix + '/responsibilities/' + record.responsibility_id
  const computer = parent + '/computer'
  const read = async (path: string, request = context.request) => {
    for (let tries = 0; tries < 5; tries++) {
      const reply = await request.get(backend + scoped(path), { headers })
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
  // Load the same record in a second authenticated browser before the laptop
  // starts its short exclusive control interval.
  const phone = handback && !mobile ? await browser.newContext({
    baseURL, viewport: { width: 360, height: 800 }, hasTouch: true, isMobile: true,
    serviceWorkers: 'block', locale: 'en-US',
  }) : null
  const watcher = phone ? await phone.newPage() : null
  if (phone && watcher) {
    await phone.route(url => /^https?:$/.test(url.protocol) && url.origin !== origin, route => {
      offOrigin.push(route.request().url())
      return route.abort('blockedbyclient')
    })
    await phone.routeWebSocket(url => url.origin !== hmr.origin, socket => {
      offOrigin.push(socket.url())
      return socket.close({ code: 1008, reason: 'Outside evaluation origin' })
    })
    expect((await phone.cookies()).length).toBe(0)
    expect((await phone.request.post(origin + '/api/auth/login', {
      data: { username: account.username, password: account.password },
    })).ok()).toBe(true)
    const nativeToken = async (browserContext: typeof context) =>
      (await browserContext.cookies([origin])).find(cookie => cookie.name === 'dt_token')
    const [controllerToken, watcherToken] = await Promise.all([nativeToken(context), nativeToken(phone)])
    expect(Boolean(controllerToken?.httpOnly && watcherToken?.httpOnly &&
      controllerToken.value !== watcherToken.value)).toBe(true)
    await watcher.goto(page.url(), { waitUntil: 'domcontentloaded' })
    const watching = watcher.getByRole('region', { name: 'Computer supervision' })
    await expect(async () => {
      const retry = watcher.getByRole('button', { name: 'Retry loading', exact: true })
      if (await retry.isVisible()) await retry.click()
      await expect(watching.getByRole('button', { name: 'Start sandbox run', exact: true }))
        .toBeEnabled({ timeout: 3_000 })
    }).toPass({ timeout: 40_000 })
  }

  writeFileSync(gate, '', { flag: 'wx' })
  try {
    await expect(async () => {
      if (await retryLoading.isVisible()) await retryLoading.click()
      await expect(control('Start sandbox run')).toBeEnabled({ timeout: 3_000 })
    }).toPass({ timeout: 45_000 })
    await expect(page.getByRole('region', { name: 'Isolated desktop' }).getByRole('status'))
      .toHaveText('Desktop work is unavailable. This service has no qualified isolated desktop host.', { timeout: 25_000 })
    const runtimeDetails = panel.getByText('Runtime and capabilities', { exact: true })
    await runtimeDetails.focus()
    await page.keyboard.press('Enter')
    await expect(panel.getByText(/Windows AppContainer · Chromium 143\.0\.7499\.4/)).toBeVisible()
    await expect(panel.getByText(/The sealed|the sealed worksheet origin/)).toBeVisible()
    await expect(panel.getByText(handback ? /Only this worksheet runs here/ : /no live web, native desktop, interactive terminal/)).toBeVisible()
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
          const response = await submitOriginal(cleanupId, () => route.fetch())
          cleanupCode = response.status()
          if (cleanupCode !== 200) return route.fulfill({ response })
          return route.abort('failed')
        }
        if (typeof body?.command_id !== 'string') return route.continue()
        if (body.command?.operation !== 'takeover') {
          return route.fulfill({ response: await submitOriginal(body.command_id, () => route.fetch()) })
        }
        takeoverPosts++
        takeoverId = body.command_id
        const response = await submitOriginal(takeoverId, () => route.fetch())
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
      await waitForBrowser()
      await expect(async () => {
        const refresh = control('Refresh run')
        if (!await runStatus('Executing').isVisible() && await refresh.isEnabled()) {
          await refresh.click()
        }
        await expect(runStatus('Executing')).toBeVisible({ timeout: 7_000 })
      }).toPass({ timeout: 50_000 })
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
  if (phone && watcher) {
    try {
      const observed = await read(computer + '/runtime', phone.request)
      const [controllerVisible, watcherVisible] = await Promise.all([
        page.evaluate(() => document.visibilityState === 'visible'),
        watcher.evaluate(() => document.visibilityState === 'visible'),
      ])
      console.log(JSON.stringify({
        watcherRole: observed.session_control?.role,
        watcherRun: observed.run?.run_id,
        watcherStatus: observed.run?.status,
        controllerVisible,
        watcherVisible,
        distinctNativeSessions: true,
      }))
      expect(controllerVisible).toBe(true)
      expect(watcherVisible).toBe(true)
      expect(observed.session_control).toMatchObject({ role: 'watch', interval_id: null })
      expect(observed.run).toMatchObject({ run_id: original.run_id, status: 'owner_control', mode: 'owner' })
      const watching = watcher.getByRole('region', { name: 'Computer supervision' })
      const watchNotice = watching.getByText('Another signed-in browser has control.', { exact: true })
      const refreshWatcher = watching.getByRole('button', { name: 'Refresh run', exact: true })
      await expect(async () => {
        if (!await watchNotice.isVisible() && await refreshWatcher.isEnabled()) {
          await refreshWatcher.click()
        }
        await expect(watchNotice).toBeVisible({ timeout: 3_000 })
      }).toPass({ timeout: 14_000 })
      await expect(watching.getByLabel('Report draft', { exact: true })).toHaveCount(0)
      await expect(watching.getByRole('button', { name: 'Hand back to AVEN' })).toHaveCount(0)
      const current = await read(computer + '/runtime')
      expect(current.run).toMatchObject({ run_id: observed.run.run_id, status: 'owner_control' })
      expect(current.session_control?.role).toBe('controller')
      const request = {
        operation: 'handback', run_id: current.run.run_id, expected_revision: current.run.revision,
        expected_scope_version: current.scope_version, expected_control_version: current.control_version,
      }
      await watcher.close()
      await control('Hand back to AVEN').click()
      await expect(async () => {
        const receiptCheck = control('Check original receipt')
        if (await receiptCheck.isVisible()) await receiptCheck.click()
        await expect(control('Download report')).toBeEnabled({ timeout: 5_000 })
      }).toPass({ timeout: 30_000 })
      const reopen = await phone.newPage()
      await reopen.goto(page.url(), { waitUntil: 'domcontentloaded' })
      const resultPanel = reopen.getByRole('region', { name: 'Computer supervision' })
      const downloadReport = resultPanel.getByRole('button', { name: 'Download report', exact: true })
      await expect(downloadReport).toBeEnabled({ timeout: 25_000 })
      const downloaded = reopen.waitForEvent('download')
      await downloadReport.click()
      const same = await read(computer)
      expect(same.run).toMatchObject({ run_id: current.run.run_id, mode: 'agent', status: 'completed' })
      expect(createHash('sha256').update(readFileSync((await (await downloaded).path())!)).digest('hex'))
        .toBe(same.run.artifact.sha256)
      await reopen.close()
      const stale = randomUUID()
      const staleResult = await submitOriginal(stale, () => context.request.post(backend + scoped(computer + '/commands'), {
        headers, data: { command_id: stale, command: request },
      }))
      expect(staleResult.status()).toBe(409)
    } finally {
      await phone.close()
    }
  } else {
    await control('Generate report').click()
  }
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
  await waitForControl(control('Download report'))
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
