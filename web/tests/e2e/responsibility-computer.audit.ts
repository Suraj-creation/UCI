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
  test.setTimeout(220_000)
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
  writeFileSync(gate, '', { flag: 'wx' })
  let takeoverId = ''
  let lostCode = 0
  try {
    await expect(async () => {
      if (await retryLoading.isVisible()) await retryLoading.click()
      await expect(control('Start sandbox run')).toBeEnabled({ timeout: 3_000 })
    }).toPass({ timeout: 45_000 })
    await page.route(
      url => url.pathname === computer + '/commands',
      async route => {
        const body = route.request().postDataJSON()
        if (body?.command?.operation !== 'takeover') return route.continue()
        takeoverId = body.command_id
        const response = await route.fetch()
        lostCode = response.status()
        if (lostCode !== 200) return route.fulfill({ response })
        await route.abort('failed')
      }
    )
    await control('Start sandbox run').click()
    await expect(panel.getByRole('status').filter({ hasText: 'Executing' })).toBeVisible({
      timeout: 25_000,
    })
    await control('Take over').click()
    await expect(async () => {
      if (await retryLoading.isVisible()) await retryLoading.click()
      if (await control('Check original receipt').isVisible())
        await control('Check original receipt').click()
      await expect(panel.getByText('Owner control confirmed', { exact: true }).first()).toBeVisible(
        {
          timeout: 2_000,
        }
      )
    }).toPass({ timeout: 45_000 })
  } finally {
    unlinkSync(gate)
  }
  expect(lostCode).toBe(200)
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
  await panel.getByLabel('Report draft', { exact: true }).fill('Owner reading room')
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
      browserEgress: offOrigin.length,
    })
  )
})
