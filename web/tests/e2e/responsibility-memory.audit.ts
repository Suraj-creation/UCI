import { openEvaluationTool } from './fixtures/evaluation-navigation'
import { expect, test, type Response, type Route } from '@playwright/test'
import { createHash, randomUUID } from 'node:crypto'
import { existsSync, readFileSync, renameSync, unlinkSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { setTimeout as delay } from 'node:timers/promises'
import type {
  SchemaAvailability,
  SchemaMemoryView,
  SchemaOccurrenceView,
  SchemaU2Receipt,
} from '../../contracts/generated/api'

type Account = { username: string; password: string; uid: string }
type Fixture = {
  alice: Account
  bob: Account
  carol: Account
  workspaces: string[]
  instance: string
}

const prefix = '/api/responsibilities/v1'
const fixtureText = 'For the fixture, use short Python reading notes.'
const correction = 'For the fixture, use detailed Python reading notes.'
const digest = (bytes: Buffer) => createHash('sha256').update(bytes).digest('hex')
const reviewed = (scope: SchemaAvailability) =>
  Buffer.from(
    JSON.stringify([
      1,
      scope.principal_id,
      scope.workspace_id,
      scope.instance_id,
      scope.store_epoch,
    ])
  ).toString('base64url')

async function setClock(home: string, value: string) {
  const path = join(home, 'occurrence-clock')
  const temp = path + '.' + randomUUID()
  writeFileSync(temp, value, { flag: 'wx', mode: 0o600 })
  try {
    for (let attempt = 0; ; attempt += 1) {
      try {
        renameSync(temp, path)
        return
      } catch (error) {
        if (
          attempt >= 10 ||
          !['EPERM', 'EACCES', 'EBUSY'].includes((error as NodeJS.ErrnoException).code ?? '')
        )
          throw error
        await delay(25)
      }
    }
  } finally {
    if (existsSync(temp)) unlinkSync(temp)
  }
}

test.use({ serviceWorkers: 'block' })

test.beforeEach(async ({ context }) => {
  await context.addInitScript(() => document.addEventListener('DOMContentLoaded', () => {
    // Keep the development issue badge off the mobile confirmation controls.
    const style = document.createElement('style')
    style.textContent = 'nextjs-portal { display: none !important }'
    document.head.appendChild(style)
  }))
})

test('owner reviews exact evidence, recovers a lost receipt, and removes the memory history', async ({
  page,
  baseURL,
  context,
  playwright,
}, info) => {
  test.setTimeout(330_000)
  page.setDefaultTimeout(40_000)
  expect(baseURL).toMatch(/^http:\/\/127\.0\.0\.1:\d+$/)
  const backend = process.env.N7_EVALUATION_BACKEND!
  expect(backend).toMatch(/^http:\/\/127\.0\.0\.1:\d+$/)
  const home = process.env.DEEPTUTOR_HOME!
  const fixture: Fixture = JSON.parse(readFileSync(join(home, 'browser-fixture.json'), 'utf8'))
  const mobile = info.project.name.endsWith('-mobile')
  const user = mobile ? fixture.carol : fixture.alice
  const workspace = mobile ? '' : fixture.workspaces[0]
  const scoped = (path: string) => path + '?' + new URLSearchParams({ dt_workspace: workspace })
  const origin = new URL(baseURL!).origin
  const outside: string[] = []
  const decisions: string[] = []
  page.on('request', request => {
    if (request.method() === 'POST' && new URL(request.url()).pathname.endsWith('/memory/commands'))
      decisions.push(request.postDataJSON().command.operation)
  })
  await context.route(
    address => ['http:', 'https:'].includes(address.protocol) && address.origin !== origin,
    route => {
      outside.push(route.request().url())
      return route.abort('blockedbyclient')
    }
  )
  const hmr = new URL(origin)
  hmr.protocol = 'ws:'
  await context.routeWebSocket(
    address => address.origin !== hmr.origin || address.pathname !== '/_next/webpack-hmr',
    socket => {
      outside.push(socket.url())
      return socket.close({ code: 1008, reason: 'Outside evaluation origin' })
    }
  )
  const posted = (path: string) =>
    page.waitForResponse(
      reply => new URL(reply.url()).pathname === path && reply.request().method() === 'POST'
    )
  const button = (name: string) => page.getByRole('button', { name, exact: true })
  let headers: Record<string, string> = {}
  const native = (path: string, data?: object) =>
    context.request.fetch(backend + scoped(path), {
      method: data ? 'POST' : 'GET',
      data,
      headers,
      maxRedirects: 0,
      timeout: 20_000,
    })
  const read = async <T>(path: string) => {
    const reply = await native(path)
    expect(reply.status(), await reply.text()).toBe(200)
    return (await reply.json()) as T
  }

  await page.goto('/login?next=' + encodeURIComponent(scoped('/responsibilities')), {
    waitUntil: 'domcontentloaded',
  })
  await page.getByLabel('Email or username').fill(user.username, { timeout: 120_000 })
  await page.getByLabel('Password', { exact: true }).fill(user.password)
  await button('Sign in').click()
  await expect(button('Accept a responsibility')).toBeEnabled({ timeout: 130_000 })
  const authority = await read<SchemaAvailability>(prefix + '/availability')
  expect(authority).toMatchObject({
    available: true,
    principal_id: user.uid,
    workspace_id: workspace,
    instance_id: fixture.instance,
  })
  headers = { 'X-Responsibility-Context': reviewed(authority) }

  // Set up real predecessor records through their own native lifecycle. The
  // browser below handles every N7 decision and never submits on its own.
  const parentReply = await native(prefix + '/commands', {
    command_id: randomUUID(),
    protocol_version: '1.0',
    command: {
      operation: 'admit',
      accept_tracking: true,
      request_id: randomUUID(),
      scope: {
        title: 'Review Python resources',
        outcome: 'Compare three resources and retain source evidence',
        completion_criteria: ['Publish the bounded study evidence'],
        execution_policy: 'tracking_only',
      },
    },
  })
  expect(parentReply.status(), await parentReply.text()).toBe(200)
  const { record } = await parentReply.json()
  const parent = prefix + '/responsibilities/' + record.responsibility_id
  const memoryPath = parent + '/memory'
  const contextCut = {
    expected_scope_version: record.scope_version,
    expected_control_version: record.control_version,
  }
  let run: string
  let noticeId: string | null = null
  if (mobile) {
    await setClock(home, '2024-01-18T08:59:00.000Z')
    const occurrencePath = parent + '/occurrences'
    const armed = await native(occurrencePath + '/commands', {
      command_id: randomUUID(),
      command: {
        operation: 'configure',
        ...contextCut,
        expected_policy_revision: 0,
        grant_kind: 'named',
        reuse_grant_id: null,
        max_occurrences: 1,
        expires_at: authority.evaluation_expires_at,
        schedule: {
          zone: 'UTC',
          minute_of_day: 540,
          grace_minutes: 30,
          triggers: ['schedule'],
          quiet_start_minute: null,
          quiet_end_minute: null,
          max_notices_per_day: 1,
        },
      },
    })
    expect(armed.status(), await armed.text()).toBe(200)
    await setClock(home, '2024-01-18T09:00:00.000Z')
    const occurrences = () => read<SchemaOccurrenceView>(occurrencePath)
    await expect
      .poll(async () => (await occurrences()).occurrences[0]?.notice?.state, { timeout: 85_000 })
      .toBe('available')
    const [occurrence] = (await occurrences()).occurrences
    run = occurrence.run_id!
    noticeId = occurrence.notice!.notice_id
    const acknowledged = await native(occurrencePath + '/commands', {
      command_id: randomUUID(),
      command: {
        operation: 'acknowledge',
        ...contextCut,
        expected_policy_revision: 1,
        notice_id: noticeId,
      },
    })
    expect(acknowledged.status(), await acknowledged.text()).toBe(200)
  } else {
    const started = await native(parent + '/u2/commands', {
      command_id: randomUUID(),
      ...contextCut,
    })
    expect(started.status(), await started.text()).toBe(200)
    run = ((await started.json()) as SchemaU2Receipt).run_id
  }
  const memoryView = () => read<SchemaMemoryView>(memoryPath)
  await expect.poll(async () => (await memoryView()).artifacts.length, { timeout: 85_000 }).toBe(4)
  const clean = await memoryView()
  expect(clean).toMatchObject({ reviews: [], memories: [], pending_review_cleanup: 0 })
  const report = clean.artifacts.find(item => item.name === 'decision_report.md')!
  expect(report).toMatchObject({ run_id: run, intact: true, withdrawn: false, notice_id: noticeId })

  const destination =
    '/responsibilities?' +
    new URLSearchParams({ responsibility: record.responsibility_id, dt_workspace: workspace, view: 'tools', tool: 'memory' })
  await page.goto(destination, { waitUntil: 'domcontentloaded' })
  const panel = page.getByRole('region', { name: 'Governed memory', exact: true })
  const control = (name: string) => panel.getByRole('button', { name, exact: true })
  const catalogue = panel.getByText('Retained artifacts', { exact: true })
  const reportRow = panel
    .getByRole('listitem')
    .filter({ has: page.getByRole('heading', { name: 'decision_report.md', exact: true }) })
  const reportButton = (name: string) => reportRow.getByRole('button', { name, exact: true })
  const syncPanel = async () => {
    await expect(async () => {
      if (!(await panel.isVisible()) && (await button('Refresh memory').isVisible()))
        await button('Refresh memory').click()
      await expect(control('Propose a memory')).toBeEnabled({ timeout: 1_500 })
    }).toPass({ timeout: 65_000 })
  }
  const send = async (name: string) => {
    const request = posted(memoryPath + '/commands')
    await control(name).click()
    const reply = await request
    expect(reply.status(), await reply.text()).toBe(200)
    await expect(panel.getByText('Memory change confirmed.', { exact: true })).toBeVisible({
      timeout: 20_000,
    })
    return reply.request().postDataJSON()
  }
  await syncPanel()
  await catalogue.click()
  const downloaded = page.waitForEvent('download')
  await reportButton('Download artifact').click()
  const file = await downloaded
  expect(file.suggestedFilename()).toBe(report.name)
  expect(digest(readFileSync((await file.path())!))).toBe(report.sha256)
  expect((await memoryView()).memories).toEqual([])
  await reportButton('Propose memory from this version').click()
  await panel.getByLabel('Memory text', { exact: true }).fill(fixtureText)
  await send('Review proposal')
  const draft = await memoryView()
  expect(draft.memories).toEqual([])
  expect(draft.reviews).toEqual([
    expect.objectContaining({
      text: fixtureText,
      source: expect.objectContaining({
        reference: expect.objectContaining({
          run_id: run,
          sha256: report.sha256,
          ...(noticeId ? { notice_id: noticeId, kind: 'notice' } : { kind: 'artifact' }),
        }),
      }),
    }),
  ])

  const instance = async () =>
    (await (await context.request.get(backend + '/api/evaluation-instance')).json()).pid
  const oldHolder = await instance()
  const restart = join(home, 'restart-server')
  writeFileSync(restart, '', { flag: 'wx' })
  await expect.poll(() => existsSync(restart), { timeout: 80_000 }).toBe(false)
  expect(await instance()).not.toBe(oldHolder)
  await page.reload({ waitUntil: 'domcontentloaded' })
  await syncPanel()
  expect(await memoryView()).toMatchObject({ reviews: draft.reviews, memories: [] })
  const approved = await send('Approve memory')
  expect(approved.command).toMatchObject({
    operation: 'approve',
    review_id: draft.reviews[0].review_id,
    review_digest: draft.reviews[0].digest,
  })
  await panel.getByLabel('Search approved memory', { exact: true }).fill('short reading')
  await control('Recall').click()
  await expect(
    panel.getByRole('list', { name: 'Recall', exact: true }).getByText(fixtureText)
  ).toBeVisible()
  await control('Correct memory').click()
  await panel.getByLabel('Memory text', { exact: true }).fill(correction)
  await send('Review proposal')
  await send('Approve memory')
  expect((await memoryView()).memories).toEqual([
    expect.objectContaining({
      text: correction,
      state: 'active',
      previous_id: draft.reviews[0].review_id,
    }),
    expect.objectContaining({ text: fixtureText, state: 'superseded' }),
  ])

  const removal = mobile ? 'Delete memory' : 'Withdraw artifact access'
  if (mobile) await control(removal).click()
  else {
    await catalogue.click()
    await reportButton(removal).click()
  }
  const removed = posted(memoryPath + '/commands')
  await page
    .getByRole('dialog', { name: removal })
    .getByRole('button', { name: 'Confirm', exact: true })
    .click()
  expect((await removed).status()).toBe(200)
  const finalState = mobile ? 'deleted' : 'withdrawn'
  expect((await memoryView()).memories).toEqual(
    Array(2).fill(
      expect.objectContaining({
        text: null,
        approval_digest: null,
        state: finalState,
      })
    )
  )
  const originalUrl = await native(parent + '/u2/' + run + '/artifacts/decision_report.md')
  expect(originalUrl.status()).toBe(mobile ? 200 : 404)
  if (!mobile) {
    await page.getByRole('link', { name: 'Outputs', exact: true }).click()
    const partial = page.getByText('Some downloads were withdrawn.', { exact: true })
    const readFailed = page.getByText('The U2 study could not be loaded.', { exact: true })
    await expect(partial.or(readFailed)).toBeVisible({ timeout: 25_000 })
    await expect(button('Download decision_report.md')).toHaveCount(0)
    if (await readFailed.isVisible()) {
      // Access invalidation already hid the links. Refresh the scoped read;
      // the browser must never repeat the committed withdrawal to recover it.
      await expect(button('Download comparison.csv')).toHaveCount(0)
      await button('Refresh U2').click()
      console.log(JSON.stringify({ project: info.project.name, refreshedAfterWithdrawal: true }))
    }
    await expect(partial).toBeVisible({ timeout: 25_000 })
    await expect(button('Download comparison.csv')).toBeEnabled()
    await expect(page.getByText(/Mechanical checks/)).toBeVisible()

    const sources = clean.artifacts.find(item => item.name === 'sources.jsonl')!
    const sourcesPath = parent + '/u2/' + run + '/artifacts/sources.jsonl'
    const inspect = button('Inspect source evidence')
    const hide = button('Hide source evidence')
    const preview = page.getByRole('region', { name: 'Source evidence', exact: true })
    await inspect.click()
    await expect(preview.getByRole('listitem')).toHaveCount(23)
    await hide.click()
    const captured = Promise.withResolvers<unknown>()
    const held = Promise.withResolvers<void>()
    const drained = Promise.withResolvers<void>()
    await page.route(url => url.pathname === sourcesPath, async route => {
      try {
        const reply = await route.fetch({ maxRedirects: 0, timeout: 15_000 })
        captured.resolve(reply.status())
        await held.promise
        await route.fulfill({ response: reply })
      } catch (error) {
        // A canceled browser request can close interception before late fulfillment.
        captured.resolve(error)
      } finally {
        drained.resolve()
      }
    }, { times: 1 })
    try {
      await inspect.click()
      expect(await captured.promise).toBe(200)
      await expect(preview.getByRole('status')).toHaveText('Checking source evidence…')
      const withdrawn = await native(memoryPath + '/commands', {
        command_id: randomUUID(),
        command: {
          operation: 'withdraw',
          expected_scope_version: record.scope_version,
          source: { kind: 'artifact', run_id: run, name: sources.name, sha256: sources.sha256 },
        },
      })
      expect(withdrawn.status(), await withdrawn.text()).toBe(200)
      await expect(preview).toHaveCount(0)
      await expect(inspect.or(hide)).toHaveCount(0)
    } finally {
      held.resolve()
    }
    await drained.promise
    await expect(preview).toHaveCount(0)
    expect((await native(sourcesPath)).status()).toBe(404)
    await expect(button('Download comparison.csv')).toBeEnabled()
    await expect(button('Download sources.jsonl')).toHaveCount(0)
    await openEvaluationTool(page, 'Reviewed memory')
    await syncPanel()
  }

  // The rejection commits at the owner. Its response is lost to the browser.
  await control('Propose a memory').click()
  await panel.getByLabel('Memory text', { exact: true }).fill('Synthetic draft to discard.')
  await send('Review proposal')
  let rejectionId: string | undefined
  let rejectedReviewId: string | undefined
  const commandPath = (address: URL) => address.pathname === memoryPath + '/commands'
  const cutReply = async (route: Route) => {
    const request = route.request()
    const submitted = request.method() === 'POST' ? request.postDataJSON() : null
    if (submitted?.command.operation === 'reject') {
      const reply = await route.fetch({ maxRetries: 0 })
      expect(reply.status()).toBe(200)
      rejectionId = submitted.command_id
      rejectedReviewId = submitted.command.review_id
      await route.abort('failed')
    } else {
      await route.continue()
    }
  }
  await page.route(commandPath, cutReply)
  await control('Reject proposal').click()
  await expect(control('Check original result')).toBeEnabled({ timeout: 25_000 })
  expect(rejectionId).toBeTruthy()
  expect(rejectedReviewId).toBeTruthy()
  await page.unroute(commandPath, cutReply)
  const waitForRead = (path: string) => page.waitForResponse(reply => {
    const address = new URL(reply.url())
    return reply.request().method() === 'GET' && address.origin === origin && address.pathname === path
  })
  const assertReadScope = async (reply: Response) => {
    expect((await reply.request().allHeaders())['x-responsibility-context']).toBe(headers['X-Responsibility-Context'])
    expect(new URL(reply.url()).searchParams.get('dt_workspace') ?? '').toBe(workspace)
  }
  const firstDetail = waitForRead(parent)
  await page.reload({ waitUntil: 'domcontentloaded' })
  let detail = await firstDetail
  const scope = page.getByRole('region', { name: 'Current scope', exact: true })
  for (const backoff of [150, 350]) {
    if (detail.status() !== 503) break
    await assertReadScope(detail)
    const refusal = await detail.json()
    expect(refusal).toMatchObject({
      protocol_version: '1.0',
      error: { code: 'operation_unfinished', outcome: 'unknown' },
    })
    expect(refusal.error.command_id ?? null).toBeNull()
    await expect(scope.getByText('Could not load responsibilities.', { exact: true })).toBeVisible()
    const retry = scope.getByRole('button', { name: 'Retry loading', exact: true })
    await expect(retry).toBeEnabled()
    console.log(JSON.stringify({ project: info.project.name, delayedParentRead: record.responsibility_id, recheckAfterMs: backoff }))
    await delay(backoff)
    const repaired = waitForRead(parent)
    await retry.click()
    detail = await repaired
  }
  expect(detail.status()).toBe(200)
  await assertReadScope(detail)
  expect(await detail.json()).toMatchObject({
    record: { responsibility_id: record.responsibility_id, scope_version: record.scope_version },
    scope: { instance_id: authority.instance_id },
  })
  await expect(control('Check original result')).toBeEnabled({ timeout: 45_000 })
  await expect(control('Retry exact command')).toHaveCount(0)
  const checkOriginal = async () => {
    const received = waitForRead(memoryPath + '/commands/' + rejectionId)
    await control('Check original result').click()
    const receipt = await received
    await assertReadScope(receipt)
    return receipt
  }
  let recovered = await checkOriginal()
  for (const backoff of [150, 350]) {
    if (recovered.status() !== 503) break
    expect(await recovered.json()).toMatchObject({
      protocol_version: '1.0',
      error: { code: 'queue_full', outcome: 'unknown', command_id: rejectionId },
    })
    await expect(panel.getByText('The result is unknown. Check the original command before starting another change.', { exact: true })).toBeVisible()
    await expect(control('Check original result')).toBeEnabled()
    console.log(JSON.stringify({ project: info.project.name, busyReceipt: rejectionId, recheckAfterMs: backoff }))
    await delay(backoff)
    recovered = await checkOriginal()
  }
  expect(recovered.status()).toBe(200)
  expect(await recovered.json()).toMatchObject({
    command_id: rejectionId,
    operation: 'reject',
    subject_id: rejectedReviewId,
  })
  await expect(panel.getByText('Memory change confirmed.', { exact: true })).toBeVisible()
  const finalMemory = await memoryView()
  expect(finalMemory.reviews).toEqual([])

  const outsider = await playwright.request.newContext({ baseURL: backend })
  try {
    const { username, password } = fixture.bob
    const login = await outsider.post('/api/auth/login', { data: { username, password } })
    expect(login.status()).toBe(200)
    const availability = await outsider.get(prefix + '/availability')
    expect(availability.status()).toBe(200)
    const denied = await outsider.get(memoryPath, {
      headers: { 'X-Responsibility-Context': reviewed(await availability.json()) },
    })
    expect(denied.status()).toBe(404)
  } finally {
    await outsider.dispose()
  }
  expect(decisions).toEqual([
    'propose',
    'approve',
    'propose',
    'approve',
    mobile ? 'delete' : 'withdraw',
    'propose',
    'reject',
  ])
  expect(outside).toEqual([])
  await panel.scrollIntoViewIfNeeded()
  await page.screenshot({
    path: info.outputPath('memory.png'),
    animations: 'disabled',
    scale: 'css',
  })
  writeFileSync(
    info.outputPath('observations.json'),
    JSON.stringify(
      {
        source: noticeId ? 'N6 notice' : 'N5 artifact',
        recoveredPreview: true,
        lostRejectReceipt: true,
        sourcePreviewWithdrawal: !mobile,
        finalStates: finalMemory.memories.map(entry => entry.state),
        browserExternalRequests: outside.length,
      },
      null,
      2
    )
  )
})
