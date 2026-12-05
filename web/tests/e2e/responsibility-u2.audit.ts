import { openEvaluationTool } from './fixtures/evaluation-navigation'
import { expect, test } from '@playwright/test'
import { createHash, randomUUID } from 'node:crypto'
import { existsSync, readFileSync, unlinkSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { setTimeout as delay } from 'node:timers/promises'
import type { U2View } from '../../features/responsibilities/u2Api'

type Account = { username: string; password: string; uid: string }
type Fixture = { alice: Account; bob: Account; carol: Account; workspaces: string[]; instance: string }
type OwnerProcess = { instance: string; pid: number }
type Stage = U2View['attempts'][number]['stage']
type WorkerIdentity = {
  owner_pid: number; owner_incarnation: string; worker_id: string; worker_instance_id: string
  signed: boolean; status: number
}
type WorkerActivity = WorkerIdentity & {
  operation: 'claim' | 'checkpoint' | 'checkpoint_held'
  run_id: string; stage: Stage; attempt_no: number; fence_sha256: string; input_sha256?: string
}
type WorkerHello = WorkerIdentity & { operation: 'hello' }
type WorkerObservation = WorkerHello | WorkerActivity | { operation: 'refusal' }
type ProcessBoundary = {
  boundary: 'before_restart' | 'after_restart'; generation: number; owner_pid: number
  workers: Record<string, number>
}

const prefix = '/api/responsibilities/v1'
const checksum = (content: Buffer | string) => createHash('sha256').update(content).digest('hex')
const workerFor = { learning: 'w_u2-learning', access: 'w_u2-access',
  synthesis: 'w_u2-synthesis', challenge: 'w_u2-challenge' } satisfies Record<Stage, string>
const workers = Object.values(workerFor).sort()
const holdName = 'u2-hold-access-checkpoint'
let armedHold: string | undefined

function jsonLines<T>(path: string): T[] {
  if (!existsSync(path)) return []
  return readFileSync(path, 'utf8').split('\n').slice(0, -1).map(line => JSON.parse(line))
}

const stageAttempt = (view: U2View, stage: Stage, attemptNo: number) =>
  view.attempts.find(attempt => attempt.stage === stage && attempt.attempt_no === attemptNo)

test.use({ serviceWorkers: 'block' })

test.beforeEach(async ({ context }) => {
  await context.addInitScript(() => document.addEventListener('DOMContentLoaded', () => {
    // The development issue badge covers application controls on Pixel 7.
    const style = document.createElement('style')
    style.textContent = 'nextjs-portal { display: none !important }'
    document.head.appendChild(style)
  }))
})

test.afterEach(() => {
  if (armedHold && existsSync(armedHold)) unlinkSync(armedHold)
  armedHold = undefined
})

test('U2 specialists resume through owner restart without repeating an accepted checkpoint', async (
  { page, baseURL, context, playwright }, info
) => {
  test.setTimeout(360_000)
  page.setDefaultTimeout(35_000)
  expect(baseURL).toMatch(/^http:\/\/127\.0\.0\.1:\d+$/)
  const origin = new URL(baseURL!).origin
  const home = process.env.DEEPTUTOR_HOME!
  const fixture: Fixture = JSON.parse(readFileSync(join(home, 'browser-fixture.json'), 'utf8'))
  const mobile = info.project.name === 'u2-mobile'
  const account = mobile ? fixture.carol : fixture.alice
  const workspace = mobile ? '' : fixture.workspaces[0]
  const workspaceQuery = new URLSearchParams({ dt_workspace: workspace }).toString()
  const title = 'Compare three Python API learning resources · ' + info.project.name
  const restart = join(home, 'restart-server')
  const hold = join(home, holdName)
  const workerObservations = () => jsonLines<WorkerObservation>(join(home, 'u2-worker-observations.jsonl'))
  const signedHellos = (pid: number) => workerObservations().filter((event): event is WorkerHello => event.operation === 'hello'
    && event.owner_pid === pid && event.status === 200 && event.signed)
  const waitForHellos = (pid: number) => expect.poll(
    () => [...new Set(signedHellos(pid).map(event => event.worker_id))].sort(), { timeout: 30_000 }
  ).toEqual(workers)
  const outside: string[] = []
  await context.route(url => ['http:', 'https:'].includes(url.protocol) && url.origin !== origin, route => {
    outside.push(route.request().url())
    return route.abort('blockedbyclient')
  })
  const hmr = new URL(origin)
  hmr.protocol = 'ws:'
  await context.routeWebSocket(url => url.origin !== hmr.origin || url.pathname !== '/_next/webpack-hmr', socket => {
    outside.push(socket.url())
    return socket.close({ code: 1008, reason: 'Outside evaluation origin' })
  })
  const writes: string[] = []
  page.on('request', request => {
    const url = new URL(request.url())
    if (url.pathname.startsWith('/api/') && !['GET', 'HEAD'].includes(request.method())) {
      writes.push(request.method() + ' ' + url.pathname)
    }
  })
  const button = (name: string) => page.getByRole('button', { name, exact: true })
  const region = page.getByRole('region', { name: 'U2 learning-resource study', exact: true })
  const refresh = region.getByRole('button', { name: 'Refresh U2', exact: true })
  const readFailed = region.getByText('The U2 study could not be loaded.', { exact: true })
  const waitForAction = async (action: typeof refresh) => {
    await expect(action.or(readFailed)).toBeVisible({ timeout: 35_000 })
    if (await readFailed.isVisible()) await refresh.click()
    await expect(action).toBeEnabled({ timeout: 35_000 })
  }
  const instance = async () => {
    const reply = await context.request.get('/api/evaluation-instance')
    expect(reply.status()).toBe(200)
    return await reply.json() as OwnerProcess
  }

  await page.goto('/login?next=' + encodeURIComponent('/responsibilities?' + workspaceQuery), {
    waitUntil: 'domcontentloaded', timeout: 150_000,
  })
  await page.getByLabel('Email or username').fill(account.username, { timeout: 100_000 })
  await page.getByLabel('Password', { exact: true }).fill(account.password)
  await button('Sign in').click()
  await expect(button('Accept a responsibility')).toBeEnabled({ timeout: 130_000 })
  await button('Accept a responsibility').click()
  await page.getByLabel('Title', { exact: true }).fill(title)
  await page.getByLabel('Outcome', { exact: true }).fill('Recommend one resource and provide an evidence-backed study plan')
  await page.getByLabel('Criterion 1', { exact: true }).fill('Compare three resources and preserve the evidence through interruption')
  const admitted = page.waitForResponse(reply => new URL(reply.url()).pathname === prefix + '/commands'
    && reply.request().method() === 'POST')
  await page.getByRole('dialog').getByRole('button', { name: 'Accept and track', exact: true }).click()
  const admission = await admitted
  expect(admission.status()).toBe(200)
  const { record } = await admission.json()
  expect(record).toMatchObject({ state: 'waiting', blocker: 'execution_unavailable' })
  await expect(page).toHaveURL(url => url.pathname === '/responsibilities'
    && url.searchParams.get('responsibility') === record.responsibility_id
    && url.searchParams.get('dt_workspace') === new URLSearchParams(workspaceQuery).get('dt_workspace'))
  const heading = page.getByRole('heading', { name: title, exact: true })
  const retryRead = page.getByRole('region', { name: 'Current scope', exact: true })
    .getByRole('button', { name: 'Retry loading', exact: true })
  await expect(heading.or(retryRead)).toBeVisible({ timeout: 35_000 })
  if (await retryRead.isVisible()) await retryRead.click()
  await expect(heading).toBeVisible({ timeout: 35_000 })
  const outputs = page.getByRole('link', { name: 'Outputs', exact: true })
  await openEvaluationTool(page, 'Offline sample study')

  const studyPath = prefix + '/responsibilities/' + record.responsibility_id + '/u2'
  const commandPath = studyPath + '/commands'
  const scoped = (pathname: string, query = workspaceQuery) => pathname + '?' + query
  const originalProcess = await instance()
  expect(originalProcess.instance).toBe(fixture.instance)
  await waitForHellos(originalProcess.pid)
  const start = region.getByRole('button', { name: 'Start U2 study', exact: true })
  await waitForAction(start)
  writeFileSync(hold, record.responsibility_id, { flag: 'wx' })
  armedHold = hold
  const startBodies: unknown[] = []
  if (!mobile) {
    await page.route(url => url.origin === origin && url.pathname === commandPath, async route => {
      if (route.request().method() !== 'POST') return route.continue()
      startBodies.push(route.request().postDataJSON())
      if (startBodies.length === 1) return route.abort('failed')
      return route.continue()
    })
  }
  const posted = page.waitForResponse(reply => new URL(reply.url()).pathname === commandPath
    && reply.request().method() === 'POST')
  await start.click()
  if (!mobile) {
    const retry = region.getByRole('button', { name: 'Retry saved start', exact: true })
    await expect(retry).toBeEnabled()
    await retry.click()
  }
  const startReply = await posted
  expect(startReply.status()).toBe(200)
  if (!mobile) {
    const originalBody: unknown = startReply.request().postDataJSON()
    expect(startBodies).toEqual([originalBody, originalBody])
  }
  const receipt = await startReply.json()
  expect(receipt).toMatchObject({ responsibility_id: record.responsibility_id, scope_version: record.scope_version })
  const reviewed = (await startReply.request().allHeaders())['x-responsibility-context']
  expect(reviewed).toBeTruthy()
  const contextBinding = JSON.parse(Buffer.from(reviewed, 'base64url').toString('utf8'))
  expect(contextBinding.slice(0, 4)).toEqual([1, account.uid, workspace, fixture.instance])
  const headers = { 'X-Responsibility-Context': reviewed }
  let transientReadRetries = 0
  const readStudy = async () => {
    const request = () => context.request.get(scoped(studyPath), { headers, timeout: 5000 })
    let reply = await request()
    for (const backoff of [500, 1_000]) {
      if (reply.status() !== 503) break
      const failure = await reply.json()
      expect(['operation_unfinished', 'queue_expired', 'queue_full']).toContain(failure.error?.code)
      transientReadRetries += 1
      await delay(backoff)
      reply = await request()
    }
    expect(reply.status()).toBe(200)
    return await reply.json() as U2View
  }
  const restartCut: { before?: U2View } = {}
  await expect.poll(async () => {
    const view = await readStudy()
    const ready = stageAttempt(view, 'learning', 1)?.status === 'done'
      && stageAttempt(view, 'access', 1)?.status === 'running'
      && workerObservations().some(event => event.operation === 'checkpoint_held'
        && event.owner_pid === originalProcess.pid && event.run_id === receipt.run_id
        && event.stage === 'access' && event.attempt_no === 1 && event.status === 503 && event.signed)
    if (ready) restartCut.before = view
    return ready
  }, { timeout: 45_000, intervals: [250, 500] }).toBe(true)
  const before = restartCut.before
  if (!before) throw new Error('The owner restart cut was not captured')
  expect(before.attempts).toHaveLength(2)
  const learning = stageAttempt(before, 'learning', 1)
  const access = stageAttempt(before, 'access', 1)
  expect(learning).toMatchObject({ status: 'done', worker_id: workerFor.learning })
  expect(access).toMatchObject({ status: 'running', worker_id: workerFor.access, checkpoint_sha256: null })
  const checkpoint = learning?.checkpoint_sha256
  expect(checkpoint).toMatch(/^[0-9a-f]{64}$/)

  writeFileSync(restart, '', { flag: 'wx' })
  await expect.poll(() => existsSync(restart), { timeout: 80_000 }).toBe(false)
  const replacementProcess = await instance()
  expect(replacementProcess.instance).toBe(originalProcess.instance)
  expect(replacementProcess.pid).not.toBe(originalProcess.pid)
  const after = await readStudy()
  expect(after).toMatchObject({ run_id: receipt.run_id, responsibility_id: record.responsibility_id })
  expect(stageAttempt(after, 'learning', 1)).toEqual(learning)
  expect(stageAttempt(after, 'access', 1)).toMatchObject({
    status: 'interrupted', reason: 'owner_restart', worker_instance_id: access?.worker_instance_id,
    checkpoint_sha256: null,
  })
  unlinkSync(hold)
  armedHold = undefined
  const original = await context.request.get(scoped(commandPath + '/' + receipt.command_id), { headers })
  expect(original.status()).toBe(200)
  expect(await original.json()).toEqual(receipt)

  const processBoundaries = jsonLines<ProcessBoundary>(join(home, 'u2-worker-processes.jsonl'))
  const oldWorkers = processBoundaries.find(boundary => boundary.boundary === 'before_restart'
    && boundary.owner_pid === originalProcess.pid)
  const retainedWorkers = processBoundaries.find(boundary => boundary.boundary === 'after_restart'
    && boundary.owner_pid === replacementProcess.pid)
  expect(oldWorkers).toBeDefined()
  expect(retainedWorkers).toBeDefined()
  expect(Object.keys(oldWorkers!.workers).sort()).toEqual(workers)
  expect(new Set(Object.values(oldWorkers!.workers)).size).toBe(4)
  expect(retainedWorkers).toMatchObject({ generation: oldWorkers!.generation + 1, workers: oldWorkers!.workers })

  await expect.poll(async () => (await readStudy()).status, { timeout: 65_000, intervals: [500, 1000] }).toBe('complete')
  const finished = await readStudy()
  expect(finished.run_id).toBe(receipt.run_id)
  expect(finished.attempts).toHaveLength(5)
  expect(stageAttempt(finished, 'learning', 1)).toEqual(learning)
  expect(stageAttempt(finished, 'access', 1)).toEqual(stageAttempt(after, 'access', 1))
  expect(stageAttempt(finished, 'access', 2)?.worker_instance_id).not.toBe(access?.worker_instance_id)
  await waitForHellos(replacementProcess.pid)
  const priorIncarnations = new Set(signedHellos(originalProcess.pid).map(event => event.owner_incarnation))
  const newIncarnations = new Set(signedHellos(replacementProcess.pid).map(event => event.owner_incarnation))
  expect(priorIncarnations.size).toBe(1)
  expect(newIncarnations.size).toBe(1)
  expect(newIncarnations).not.toEqual(priorIncarnations)
  const activity = workerObservations().filter((event): event is WorkerActivity =>
    event.operation !== 'hello' && event.operation !== 'refusal' && event.run_id === receipt.run_id)
  const claims = activity.filter(event => event.operation === 'claim')
  const checkpoints = activity.filter(event => event.operation === 'checkpoint')
  expect(claims.map(event => event.stage + ':' + event.attempt_no).sort()).toEqual([
    'access:1', 'access:2', 'challenge:1', 'learning:1', 'synthesis:1',
  ])
  expect(checkpoints).toHaveLength(4)
  for (const claim of claims) {
    const attempt = stageAttempt(finished, claim.stage, claim.attempt_no)
    const interrupted = claim.stage === 'access' && claim.attempt_no === 1
    const ownerPid = claim.stage === 'learning' || interrupted ? originalProcess.pid : replacementProcess.pid
    expect(claim).toMatchObject({ owner_pid: ownerPid, worker_id: workerFor[claim.stage], status: 200, signed: true })
    expect(claim.input_sha256).toMatch(/^[0-9a-f]{64}$/)
    expect(claim.fence_sha256).toMatch(/^[0-9a-f]{64}$/)
    expect(attempt).toMatchObject({ worker_id: claim.worker_id, worker_instance_id: claim.worker_instance_id,
      status: interrupted ? 'interrupted' : 'done' })
    const hello = signedHellos(ownerPid).find(event => event.worker_id === claim.worker_id
      && event.worker_instance_id === claim.worker_instance_id)
    expect(hello).toMatchObject({ owner_incarnation: claim.owner_incarnation })
    const matchingCheckpoint = activity.filter(event => event.stage === claim.stage
      && event.attempt_no === claim.attempt_no && event.operation === (interrupted ? 'checkpoint_held' : 'checkpoint'))
    expect(matchingCheckpoint).toHaveLength(1)
    expect(matchingCheckpoint[0]).toMatchObject({ fence_sha256: claim.fence_sha256, owner_pid: ownerPid,
      owner_incarnation: claim.owner_incarnation, worker_id: claim.worker_id,
      worker_instance_id: claim.worker_instance_id, status: interrupted ? 503 : 200, signed: true })
  }
  const accessClaim = activity.findIndex(event => event.operation === 'claim' && event.stage === 'access'
    && event.attempt_no === 1)
  const learningAccepted = activity.findIndex(event => event.operation === 'checkpoint' && event.stage === 'learning')
  expect(learningAccepted).toBeGreaterThanOrEqual(0)
  expect(accessClaim).toBeGreaterThan(learningAccepted)
  expect(finished.verification).toEqual({ mechanical: 'passed', substantive: 'fixture_supported',
    delivery: 'owner_download_available', human_acceptance: 'not_recorded' })
  const historyPath = studyPath + '/' + receipt.run_id
  const history = await context.request.get(scoped(historyPath), { headers })
  expect(history.status()).toBe(200)
  expect(await history.json()).toMatchObject({
    run_id: receipt.run_id, scope_version: record.scope_version, status: 'complete', attempts: finished.attempts,
  })
  const parent = await context.request.get(scoped(prefix + '/responsibilities/' + record.responsibility_id))
  expect(parent.status()).toBe(200)
  expect(await parent.json()).toMatchObject({ record })
  await refresh.click()
  await expect(region.getByText(/Last checked .* Refresh for current progress\./)).toBeVisible()
  await expect(region.getByText('Fixture-supported', { exact: true })).toBeVisible()
  await expect(region.getByText('Not recorded', { exact: true })).toBeVisible()
  await expect(region.getByText('Owner download available; nothing sent externally', { exact: true })).toBeVisible()
  await expect(region.getByText('Access and limitations #1', { exact: true })).toBeVisible()

  const files = new Map<string, string>()
  expect(finished.artifacts.map(artifact => artifact.name)).toEqual([
    'decision_report.md', 'comparison.csv', 'sources.jsonl', 'verification.md',
  ])
  for (const artifact of finished.artifacts) {
    const download = page.waitForEvent('download')
    await region.getByRole('button', { name: 'Download ' + artifact.name, exact: true }).click()
    const file = await download
    expect(file.suggestedFilename()).toBe(artifact.name)
    const output = info.outputPath(artifact.name)
    await file.saveAs(output)
    const bytes = readFileSync(output)
    expect(bytes.length).toBe(artifact.bytes)
    expect(checksum(bytes)).toBe(artifact.sha256)
    files.set(artifact.name, bytes.toString('utf8'))
  }
  const sources = files.get('sources.jsonl')!.trim().split('\n').map(line => JSON.parse(line))
  expect(sources).toHaveLength(23)
  expect(new Set(sources.map(source => source.id)).size).toBe(sources.length)
  for (const source of sources) {
    expect(checksum(source.excerpt)).toBe(source.digest)
    expect(source).toMatchObject({
      evidence_kind: 'curated_paraphrase', digest_scope: 'utf8_curated_paraphrase',
      retrieved_at: null, retrieved_url: null, acquisition_attempt: null,
    })
    expect(source.reference_urls).toContain(source.canonical_url)
  }
  expect(files.get('comparison.csv')!.trim().split('\n')).toHaveLength(4)
  expect(files.get('decision_report.md')).toContain('## Study plan')
  expect(files.get('verification.md')).toContain('access #1: owner_restart')

  const sourcesPath = historyPath + '/artifacts/sources.jsonl'
  const manifest = finished.artifacts.find(artifact => artifact.name === 'sources.jsonl')!
  const preview = region.getByRole('region', { name: 'Source evidence', exact: true })
  const inspect = region.getByRole('button', { name: 'Inspect source evidence', exact: true })
  const hide = region.getByRole('button', { name: 'Hide source evidence', exact: true })
  const previewWrites = writes.length
  await expect(inspect).toHaveCount(0)
  await outputs.click()
  await expect(page).toHaveURL(url => url.searchParams.get('view') === 'outputs')
  await waitForAction(inspect)
  const viewports = mobile ? [page.viewportSize()!.width] : [1440, 820, 360]
  for (const width of viewports) {
    if (!mobile) await page.setViewportSize({ width, height: 900 })
    const received = page.waitForResponse(reply => new URL(reply.url()).pathname === sourcesPath)
    await inspect.focus()
    await inspect.press('Enter')
    const reply = await received
    expect(reply.status()).toBe(200)
    expect(reply.request().method()).toBe('GET')
    expect((await reply.request().allHeaders())['x-responsibility-context']).toBe(headers['X-Responsibility-Context'])
    expect(reply.headers().etag).toBe('"' + manifest.sha256 + '"')
    await expect(hide).toBeFocused()
    await expect(preview).toContainText(receipt.run_id)
    await expect(preview).toContainText('Curated paraphrase')
    await expect(preview).toContainText('Retrieval details were not recorded.')
    const evidenceRows = preview.getByRole('listitem')
    await expect(evidenceRows).toHaveCount(sources.length)
    for (const [i, source] of sources.entries()) {
      const row = evidenceRows.nth(i)
      for (const expected of [source.id, source.resource, source.edition, source.locator, source.excerpt, ...source.reference_urls])
        await expect(row.getByText(expected, { exact: true }).first()).toBeVisible()
    }
    await expect(preview.locator('a, img, iframe, form, button')).toHaveCount(0)
    expect(await preview.evaluate(element =>
      element.scrollWidth <= element.clientWidth && document.documentElement.scrollWidth <= innerWidth
    )).toBe(true)
    await hide.evaluate(element => element.scrollIntoView({ block: 'center' }))
    await page.screenshot({ path: info.outputPath(`source-evidence-${width}.png`), animations: 'disabled', scale: 'css' })
    await hide.press('Space')
    await expect(preview).toBeHidden()
    await expect(inspect).toBeFocused()
  }
  // Leave Work Outputs while an authenticated response is in flight.
  const captured = Promise.withResolvers<unknown>()
  const held = Promise.withResolvers<void>()
  const drained = Promise.withResolvers<void>()
  await page.route(url => url.pathname === sourcesPath, async route => {
    try {
      const response = await route.fetch({ maxRedirects: 0, timeout: 15_000 })
      captured.resolve(response.status())
      await held.promise
      await route.fulfill({ response })
    } catch (error) {
      // A canceled browser request can close interception before late fulfillment.
      captured.resolve(error)
    } finally {
      drained.resolve()
    }
  }, { times: 1 })
  try {
    await inspect.click()
    await expect(preview.getByRole('status')).toHaveText('Checking source evidence…')
    expect(await captured.promise).toBe(200)
    await page.getByRole('link', { name: 'Activity', exact: true }).click()
    await expect(preview).toHaveCount(0)
  } finally {
    held.resolve()
  }
  await drained.promise
  await expect(preview).toHaveCount(0)
  await outputs.click()
  await waitForAction(inspect)
  await expect(inspect).toHaveAttribute('aria-expanded', 'false')
  await expect(preview).toBeHidden()
  expect(writes.slice(previewWrites)).toEqual([])
  const wrongWorkspace = mobile ? fixture.workspaces[0] : ''
  const wrongScope = 'dt_workspace=' + encodeURIComponent(wrongWorkspace)
  const deniedEvidence = await Promise.all([
    context.request.get(scoped(sourcesPath, wrongScope), { headers }),
    context.request.get(scoped(studyPath.replace(record.responsibility_id, randomUUID()) + '/' + receipt.run_id + '/artifacts/sources.jsonl'), { headers }),
    context.request.get(scoped(sourcesPath.replace(receipt.run_id, randomUUID())), { headers }),
  ])
  for (const [i, reply] of deniedEvidence.entries()) {
    expect(reply.status()).toBe(i === 0 ? 403 : 404)
    expect(await reply.text()).not.toContain(sources[0].excerpt)
  }

  const bob = await playwright.request.newContext({ baseURL })
  try {
    expect((await bob.post('/api/auth/login', { data: { username: fixture.bob.username,
      password: fixture.bob.password } })).status()).toBe(200)
    const bobQuery = 'dt_workspace='
    const access = await bob.get(scoped(prefix + '/availability', bobQuery))
    expect(access.status()).toBe(200)
    const bobScope = await access.json()
    expect(bobScope.principal_id).toBe(fixture.bob.uid)
    const bobHeader = Buffer.from(JSON.stringify([1, bobScope.principal_id, bobScope.workspace_id,
      bobScope.instance_id, bobScope.store_epoch])).toString('base64url')
    const urls = [studyPath, commandPath + '/' + receipt.command_id, historyPath,
      historyPath + '/artifacts/decision_report.md', sourcesPath]
    for (const url of urls) {
      const denied = await bob.get(scoped(url, bobQuery), { headers: { 'X-Responsibility-Context': bobHeader } })
      expect(denied.status()).toBe(404)
      expect(await denied.text()).not.toContain(receipt.run_id)
    }
  } finally {
    await bob.dispose()
  }
  expect(writes).toEqual([
    'POST /api/auth/login', 'POST ' + prefix + '/commands',
    ...(mobile ? [] : ['POST ' + commandPath]), 'POST ' + commandPath,
  ])
  expect(outside).toEqual([])
  await region.getByText('Verification', { exact: true }).scrollIntoViewIfNeeded()
  await page.screenshot({ path: info.outputPath('verification.png'), animations: 'disabled', scale: 'css' })
  writeFileSync(info.outputPath('observations.json'), JSON.stringify({ originalProcess, replacementProcess,
    oldWorkers, retainedWorkers, workerActivity: activity, receipt, finished,
    sources: sources.length, previewViewports: viewports, previewWrites: writes.length - previewWrites, transientReadRetries,
    retriedUnsentStart: !mobile, browserExternalRequests: outside.length }, null, 2))
})
