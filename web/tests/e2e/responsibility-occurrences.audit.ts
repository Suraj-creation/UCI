import { openEvaluationTool } from './fixtures/evaluation-navigation'
import { submitOriginal } from './fixtures/responsibility-command'
import { expect, test, type APIRequestContext } from '@playwright/test'
import { createHash, randomUUID } from 'node:crypto'
import { existsSync, readFileSync, renameSync, unlinkSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { setTimeout as delay } from 'node:timers/promises'
import { isAvailabilityBusy } from '../../features/responsibilities/api'
import { parseAvailability, parseError } from '../../features/responsibilities/model'
import type { Occurrence, OccurrencesView } from '../../features/responsibilities/occurrenceApi'
import type { U2View } from '../../features/responsibilities/u2Api'

type Account = { username: string; password: string; uid: string }
type Fixture = { alice: Account; bob: Account; carol: Account; workspaces: string[]; instance: string }
type OwnerProcess = { instance: string; pid: number }
type WorkerObservation = { operation: string; owner_pid: number; run_id: string; stage: string;
  attempt_no: number; status: number; signed: boolean }
type ProcessBoundary = { boundary: string; generation: number; owner_pid: number; workers: Record<string, number> }
type Receipt = { command_id: string; operation: string; duplicate: boolean; policy_id: string | null;
  occurrence_id: string | null; notice_id: string | null; intent_id: string | null }
type EffectDetail = { action: { action_id: string; digest: string; payload: { body: string } } | null;
  approval: { approval_id: string; review_revision: number; review_context: string; status: string } | null;
  attempt: { attempt_id: string; outcome: string;
    observed_invocations: number; committed_effects: number } | null;
  lookups: unknown[] }
type ReceiverOperation = { operation_id: string; account_id: string; action_id: string;
  invocations: number; committed_effects: number }

const prefix = '/api/responsibilities/v1'
const artifacts = ['decision_report.md', 'comparison.csv', 'sources.jsonl', 'verification.md']
const iso = (value: string | null | undefined) => value ? new Date(value).toISOString() : null
const sha = (content: Buffer) => createHash('sha256').update(content).digest('hex')

function jsonLines<T>(file: string): T[] {
  if (!existsSync(file)) return []
  return readFileSync(file, 'utf8').split('\n').slice(0, -1).map(line => JSON.parse(line))
}

test.use({ serviceWorkers: 'block' })

test('closed occurrences retain a bounded grant, a restarted run and an owner-only notice', async (
  { page, baseURL, context, playwright }, info
) => {
  test.setTimeout(360_000)
  page.setDefaultTimeout(35_000)
  expect(baseURL).toMatch(/^http:\/\/127\.0\.0\.1:\d+$/)
  const origin = new URL(baseURL!).origin
  const home = process.env.DEEPTUTOR_HOME!
  const fixture: Fixture = JSON.parse(readFileSync(join(home, 'browser-fixture.json'), 'utf8'))
  const mobile = info.project.name === 'n6-mobile'
  const account = mobile ? fixture.carol : fixture.alice
  const workspace = mobile ? '' : fixture.workspaces[0]
  const query = new URLSearchParams({ dt_workspace: workspace }).toString()
  const title = 'Recurring Python resource study · ' + info.project.name
  const hold = join(home, 'u2-hold-access-checkpoint')
  const restart = join(home, 'restart-server')
  const clock = join(home, 'occurrence-clock')
  const receiver = () => {
    const state: { operations: ReceiverOperation[] } = JSON.parse(readFileSync(join(home, 'effects-receiver-state.json'), 'utf8'))
    return state.operations.filter(operation => operation.account_id === account.uid)
  }
  const date = mobile ? '2024-01-18' : '2024-01-14'
  const nextDate = mobile ? '2024-01-19' : '2024-01-15'
  const overLimitDate = mobile ? '2024-01-20' : '2024-01-16'
  const at = (time: string, day = date) => day + 'T' + time + ':00.000Z'
  async function advance(time: string, day = date) {
    const temporary = clock + '.' + randomUUID()
    writeFileSync(temporary, at(time, day), { flag: 'wx', mode: 0o600 })
    try {
      for (let attempt = 0; ; attempt++) {
        try {
          renameSync(temporary, clock)
          break
        } catch (error) {
          if (attempt === 10 || !['EPERM', 'EACCES', 'EBUSY'].includes((error as NodeJS.ErrnoException).code ?? '')) throw error
          await delay(25)
        }
      }
    } finally {
      if (existsSync(temporary)) unlinkSync(temporary)
    }
  }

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
    const path = new URL(request.url()).pathname
    if (path.startsWith('/api/') && !['GET', 'HEAD'].includes(request.method())) {
      writes.push(request.method() + ' ' + path)
    }
  })
  const button = (name: string) => page.getByRole('button', { name, exact: true })
  const instance = async () => {
    const reply = await context.request.get('/api/evaluation-instance', { maxRedirects: 0 })
    expect(reply.status()).toBe(200)
    return await reply.json() as OwnerProcess
  }
  const posted = (path: string) => page.waitForResponse(reply => new URL(reply.url()).pathname === path
    && reply.request().method() === 'POST')

  await advance('08:59')
  await page.goto('/login?next=' + encodeURIComponent('/responsibilities?' + query), {
    waitUntil: 'domcontentloaded', timeout: 150_000,
  })
  await page.getByLabel('Email or username').fill(account.username, { timeout: 100_000 })
  await page.getByLabel('Password', { exact: true }).fill(account.password)
  await button('Sign in').click()
  await expect(button('Accept a responsibility')).toBeEnabled({ timeout: 130_000 })
  await button('Accept a responsibility').click()
  await page.getByLabel('Title', { exact: true }).fill(title)
  await page.getByLabel('Outcome', { exact: true }).fill('Recommend one Python resource and provide a study plan')
  await page.getByLabel('Criterion 1', { exact: true }).fill('Compare three resources using the curated offline fixtures')
  const admitted = posted(prefix + '/commands')
  await page.getByRole('dialog').getByRole('button', { name: 'Accept and track', exact: true }).click()
  const admission = await admitted
  expect(admission.status()).toBe(200)
  const { record } = await admission.json()
  expect(record).toMatchObject({ state: 'waiting', blocker: 'execution_unavailable' })
  const heading = page.getByRole('heading', { name: title, exact: true })
  const entry = page.getByRole('link', { name: 'View ' + title, exact: true })
  const showsParent = () => new URL(page.url()).searchParams.get('responsibility') === record.responsibility_id
  await expect(heading.or(entry).first()).toBeVisible({ timeout: 30_000 })
  if (!(await heading.isVisible()) && !showsParent()) {
    await entry.click({ timeout: 5_000 }).catch((error: Error) => {
      if (error.name !== 'TimeoutError' || !showsParent()) throw error
    })
  }
  await expect(heading).toBeVisible({ timeout: 30_000 })
  const parent = prefix + '/responsibilities/' + record.responsibility_id
  const occurrencePath = parent + '/occurrences'
  const commandPath = occurrencePath + '/commands'
  const scoped = (path: string, scope = query) => path + '?' + scope
  const readDeferrals: { status: number; reason: string | null }[] = []
  async function nativeGet(request: APIRequestContext, url: string, headers?: Record<string, string>) {
    const pathname = new URL(url, origin).pathname
    const originalReceipt = pathname.startsWith(commandPath + '/')
    for (const backoff of [0, 350, 1000, 2500]) {
      if (backoff) await delay(backoff)
      const reply = await request.get(url, { headers, timeout: 8000, maxRedirects: 0 })
      if (reply.status() !== 503) return reply
      const proof = parseError(await reply.json())
      expect(isAvailabilityBusy(proof.code)).toBe(true)
      expect(proof.outcome).toBe(originalReceipt || proof.code === 'operation_unfinished' ? 'unknown' : 'not_applied')
      if (originalReceipt) expect(proof.command_id).toBe(pathname.split('/').at(-1))
      readDeferrals.push({ status: 503, reason: proof.code })
    }
    throw Error('The exact scoped GET remained busy: ' + url)
  }
  async function availability(request: APIRequestContext, url: string) {
    for (const backoff of [0, 350, 1000, 2500]) {
      if (backoff) await delay(backoff)
      const reply = await nativeGet(request, url)
      expect(reply.status()).toBe(200)
      const value = parseAvailability(await reply.json())
      if (value.available || !isAvailabilityBusy(value.reason)) return value
      readDeferrals.push({ status: 200, reason: value.reason })
    }
    throw Error('The exact scoped availability read remained busy: ' + url)
  }
  const authority = await availability(context.request, scoped(prefix + '/availability'))
  expect(authority).toMatchObject({ available: true, read_only: false,
    principal_id: account.uid, workspace_id: workspace, instance_id: fixture.instance })
  await openEvaluationTool(page, 'Test routines')
  const region = page.getByRole('region', { name: 'Synthetic occurrences', exact: true })
  const refresh = region.getByRole('button', { name: 'Refresh occurrences', exact: true })
  const grant = region.getByRole('button', { name: 'Authorize synthetic routine', exact: true })
  await expect(grant).toBeEnabled({ timeout: 20_000 })
  expect(writes).toEqual(['POST /api/auth/login', 'POST ' + prefix + '/commands'])
  await region.getByLabel('Grant kind', { exact: true }).selectOption('reusable')
  await region.getByLabel('Maximum occurrences', { exact: true }).fill('2')
  await region.getByLabel('Time zone', { exact: true }).fill('UTC')
  await region.getByLabel('Scheduled time', { exact: true }).fill('09:00')
  await region.getByLabel('Grace minutes', { exact: true }).fill('15')
  await region.getByRole('checkbox', { name: 'Schedule', exact: true }).setChecked(mobile)
  await region.getByRole('checkbox', { name: 'Event', exact: true }).setChecked(!mobile)
  await region.getByLabel('Quiet hours start', { exact: true }).fill('08:00')
  await region.getByLabel('Quiet hours end', { exact: true }).fill('10:00')
  await region.getByLabel('Maximum notices per day', { exact: true }).fill('2')
  const review = page.getByRole('dialog', { name: 'Authorize synthetic routine', exact: true })
  const confirm = review.getByRole('button', { name: 'Confirm authorization', exact: true })
  await expect(confirm).toHaveCount(0)
  await grant.click()
  await expect(review.getByText(/authorizes up to 2 synthetic occurrence/i)).toBeVisible()
  await expect(review.getByText(title, { exact: true })).toBeVisible()
  await expect(review.getByText('Daily at 09:00 (UTC), 15 min grace', { exact: true })).toBeVisible()
  await expect(review.getByText('Quiet hours 08:00–10:00', { exact: true })).toBeVisible()
  await expect(confirm).toBeEnabled()
  expect(writes).toEqual(['POST /api/auth/login', 'POST ' + prefix + '/commands'])
  const configured = posted(commandPath)
  await confirm.click()
  const configuredReply = await configured
  expect(configuredReply.status(), await configuredReply.text()).toBe(200)
  const configuration: Receipt = await configuredReply.json()
  expect(configuration).toMatchObject({ operation: 'configure', duplicate: false, occurrence_id: null,
    notice_id: null, intent_id: null })
  const configuredBody = configuredReply.request().postDataJSON()
  const trigger = mobile ? 'schedule' : 'event'
  const schedule = { zone: 'UTC', minute_of_day: 540, grace_minutes: 15, triggers: [trigger],
    quiet_start_minute: 480, quiet_end_minute: 600, max_notices_per_day: 2 }
  expect(configuredBody).toMatchObject({ command_id: configuration.command_id, command: { operation: 'configure',
    expected_scope_version: record.scope_version, expected_control_version: record.control_version,
    expected_policy_revision: 0, grant_kind: 'reusable', reuse_grant_id: null, max_occurrences: 2, schedule } })
  const expiry = Date.parse(configuredBody.command.expires_at)
  expect(expiry).toBeGreaterThan(Date.now())
  expect(expiry).toBeLessThanOrEqual(Date.parse(authority.evaluation_expires_at!))

  const reviewed = (await configuredReply.request().allHeaders())['x-responsibility-context']
  expect(reviewed).toBeTruthy()
  expect(JSON.parse(Buffer.from(reviewed, 'base64url').toString('utf8')).slice(0, 4))
    .toEqual([1, account.uid, workspace, fixture.instance])
  const headers = { 'X-Responsibility-Context': reviewed }
  const read = async <T>(path: string): Promise<T> => {
    const reply = await nativeGet(context.request, scoped(path), headers)
    expect(reply.status(), await reply.text()).toBe(200)
    return await reply.json() as T
  }
  const view = () => read<OccurrencesView>(occurrencePath)
  const fresh = (snapshot: OccurrencesView) => ({ expected_scope_version: snapshot.scope_version,
    expected_control_version: snapshot.control_version, expected_policy_revision: snapshot.policy?.revision ?? 0 })
  const signalFor = (snapshot: OccurrencesView) => {
    expect(snapshot.due_slot).toBeTruthy()
    return { command_id: randomUUID(), command: { operation: 'signal', ...fresh(snapshot), trigger: 'event',
      event_id: randomUUID(), slot_at: snapshot.due_slot } }
  }
  const submitSignal = async (signal: ReturnType<typeof signalFor>) => {
    const reply = await submitOriginal(signal.command_id, () => context.request.post(scoped(commandPath), {
      headers, data: signal, timeout: 8000, maxRedirects: 0,
    }))
    expect(reply.status(), await reply.text()).toBe(200)
    return await reply.json() as Receipt
  }
  const beforeDue = await view()
  expect(beforeDue).toMatchObject({ responsibility_id: record.responsibility_id, read_only: false,
    control_version: configuredBody.command.expected_control_version, due_slot: null, occurrences: [], policy: {
      policy_id: configuration.policy_id, state: 'active', grant_kind: 'reusable', max_occurrences: 2,
      admissions_used: 0,
    } })
  expect(iso(beforeDue.observed_at)).toBe(at('08:59'))
  expect(await read<Receipt>(commandPath + '/' + configuration.command_id)).toMatchObject(configuration)
  expect((await context.request.get(scoped(occurrencePath), { maxRedirects: 0 })).status()).toBe(403)

  const priorOwner = await instance()
  expect(priorOwner.instance).toBe(fixture.instance)
  const observations = () => jsonLines<WorkerObservation>(join(home, 'u2-worker-observations.jsonl'))
  writeFileSync(hold, record.responsibility_id, { flag: 'wx' })
  let firstOccurrence: Occurrence | undefined
  let event: Receipt | undefined
  try {
    await advance('09:00')
    if (!mobile) {
      await refresh.click()
      const signalEvent = region.getByRole('button', { name: 'Signal synthetic event', exact: true })
      const staleScope = page.getByRole('status')
        .filter({ hasText: 'This view may be out of date. Refresh before making a change.' })
        .getByRole('button', { name: 'Retry loading', exact: true })
      const failedRoutine = region.getByText('Synthetic occurrences could not be loaded.', { exact: true })
      await expect(async () => {
        if (await staleScope.isVisible()) await staleScope.click()
        else if (await failedRoutine.isVisible()) await refresh.click()
        await expect(signalEvent).toBeEnabled({ timeout: 3_000 })
      }).toPass({ timeout: 30_000, intervals: [150, 350, 1_000] })
      const signalled = posted(commandPath)
      await signalEvent.click()
      const reply = await signalled
      expect(reply.status(), await reply.text()).toBe(200)
      const signal: ReturnType<typeof signalFor> = reply.request().postDataJSON()
      expect(signal.command).toMatchObject({ operation: 'signal', trigger: 'event', event_id: expect.any(String) })
      expect(iso(signal.command.slot_at)).toBe(at('09:00'))
      event = await reply.json() as Receipt
      expect(event).toMatchObject({ command_id: signal.command_id, operation: 'signal', duplicate: false,
        policy_id: configuration.policy_id })
      expect(event.occurrence_id).toBeTruthy()
      expect(await submitSignal(signal)).toEqual({ ...event, duplicate: true })
      expect(await submitSignal({ ...signal, command_id: randomUUID() })).toMatchObject({ occurrence_id: event.occurrence_id })
    }
    await expect.poll(async () => {
      const snapshot = await view()
      const row = snapshot.occurrences.find(item => item.trigger === trigger)
      if (!row?.run_id || !observations().some(event => event.operation === 'checkpoint_held'
        && event.owner_pid === priorOwner.pid && event.run_id === row.run_id
        && event.stage === 'access' && event.attempt_no === 1 && event.status === 503 && event.signed)) return false
      firstOccurrence = row
      expect(iso(snapshot.due_slot)).toBe(at('09:00'))
      expect(snapshot.policy?.admissions_used).toBe(1)
      expect(snapshot.occurrences).toHaveLength(1)
      return true
    }, { timeout: 65_000, intervals: [250, 500] }).toBe(true)

    if (!firstOccurrence) throw new Error('The admitted occurrence never reached the access checkpoint')
    expect(firstOccurrence).toMatchObject({ disposition: 'admitted', policy_revision: beforeDue.policy?.revision })
    if (event) expect(firstOccurrence.occurrence_id).toBe(event.occurrence_id)
    expect(iso(firstOccurrence.slot_at)).toBe(at('09:00'))
    const runPath = parent + '/u2/' + firstOccurrence.run_id
    const cut = await read<U2View>(runPath)
    const learning = cut.attempts.find(attempt => attempt.stage === 'learning')
    expect(learning).toMatchObject({ attempt_no: 1, status: 'done', checkpoint_sha256: expect.stringMatching(/^[0-9a-f]{64}$/) })
    expect(cut.attempts).toContainEqual(expect.objectContaining({ stage: 'access', attempt_no: 1, status: 'running', checkpoint_sha256: null }))

    writeFileSync(restart, '', { flag: 'wx' })
    await expect.poll(() => existsSync(restart), { timeout: 80_000 }).toBe(false)
    const replacement = await instance()
    expect(replacement.instance).toBe(priorOwner.instance)
    expect(replacement.pid).not.toBe(priorOwner.pid)
    const boundaries = jsonLines<ProcessBoundary>(join(home, 'u2-worker-processes.jsonl'))
    const prior = boundaries.find(row => row.boundary === 'before_restart' && row.owner_pid === priorOwner.pid)
    const after = boundaries.find(row => row.boundary === 'after_restart' && row.owner_pid === replacement.pid)
    if (!prior || !after) throw new Error('The verifier did not record both restart boundaries')
    expect(Object.keys(prior.workers).sort()).toEqual(['w_u2-access', 'w_u2-challenge', 'w_u2-learning', 'w_u2-synthesis'])
    expect(new Set(Object.values(prior.workers)).size).toBe(4)
    expect(after).toMatchObject({ workers: prior.workers, generation: prior.generation + 1 })
    const recovered = await read<U2View>(runPath)
    expect(recovered.attempts).toContainEqual(learning)
    expect(recovered.attempts).toContainEqual(expect.objectContaining({ stage: 'access', attempt_no: 1,
      status: 'interrupted', reason: 'owner_restart' }))
    expect((await view()).occurrences).toEqual([expect.objectContaining({
      occurrence_id: firstOccurrence.occurrence_id, run_id: firstOccurrence.run_id,
    })])
  } finally {
    if (existsSync(hold)) unlinkSync(hold)
  }

  const admittedOccurrence = firstOccurrence
  const historyPath = parent + '/u2/' + admittedOccurrence.run_id
  const firstRow = (snapshot: OccurrencesView) => snapshot.occurrences.find(row => row.occurrence_id === admittedOccurrence.occurrence_id)
  await expect.poll(async () => {
    const row = firstRow(await view())
    return [row?.work_state, row?.notice?.state]
  }, { timeout: 70_000 }).toEqual(['complete', 'deferred'])
  const deferred = firstRow(await view())!.notice!
  expect(deferred.digest).toMatch(/^[0-9a-f]{64}$/)
  expect(deferred).toMatchObject({ acknowledged_at: null, fake: null })
  expect(receiver()).toEqual([])
  const finished = await read<U2View>(historyPath)
  expect(finished).toMatchObject({ status: 'complete', run_id: admittedOccurrence.run_id })
  expect(finished.attempts).toHaveLength(5)
  expect(finished.attempts).toContainEqual(expect.objectContaining({ stage: 'access', attempt_no: 2, status: 'done' }))

  await refresh.click()
  await expect(region.getByText(/deferred/i).first()).toBeVisible()
  const acknowledge = region.getByRole('button', { name: /acknowledge/i })
  await expect(acknowledge).toHaveCount(0)
  const workTools = page.url()
  const inbox = page.getByRole('region', { name: 'Inbox', exact: true })
  async function openResults() {
    await page.getByRole('link', { name: 'Inbox', exact: true }).click()
    await inbox.getByRole('button', { name: 'Results', exact: true }).click()
  }
  await openResults()
  await expect(inbox.getByText('No results in this view', { exact: true })).toBeVisible()
  await page.goBack()
  await expect(page).toHaveURL(workTools)
  await advance('10:00')
  await expect.poll(async () => firstRow(await view())?.notice?.state, { timeout: 15_000 }).toBe('available')
  const afterQuiet = await view()
  expect(afterQuiet.due_slot).toBeNull()
  const released = firstRow(afterQuiet)!.notice!
  expect(released).toMatchObject({ notice_id: deferred.notice_id, digest: deferred.digest,
    acknowledged_at: null, fake: null })
  expect(iso(released.available_at)).toBe(at('10:00'))
  await refresh.click()
  await expect(acknowledge).toBeEnabled()

  const beforeOpening = writes.length
  await openResults()
  const viewResult = inbox.getByRole('link', { name: 'View result', exact: true })
  await expect(viewResult).toHaveCount(1)
  const resultUrl = new URL((await viewResult.getAttribute('href'))!, origin)
  expect(Object.fromEntries(resultUrl.searchParams)).toMatchObject({
    responsibility: record.responsibility_id, view: 'result', occurrence: admittedOccurrence.occurrence_id,
    notice: deferred.notice_id, dt_workspace: workspace,
  })
  await viewResult.click()
  await expect(page).toHaveURL(resultUrl.href)
  await expect(acknowledge).toBeEnabled()
  await expect(region.getByRole('button', { name: 'Prepare fake notice', exact: true })).toHaveCount(0)
  expect(writes).toHaveLength(beforeOpening)

  expect(finished.artifacts.map(artifact => artifact.name)).toEqual(artifacts)
  expect(deferred.digest).toBe(finished.artifacts[0].sha256)
  expect(firstRow(afterQuiet)?.report).toEqual(finished.artifacts[0])
  const download = page.waitForEvent('download')
  await region.getByRole('button', { name: 'Download decision report', exact: true }).click()
  const file = await download
  expect(file.suggestedFilename()).toBe('decision_report.md')
  await file.saveAs(info.outputPath('decision_report.md'))
  for (const [index, artifact] of finished.artifacts.entries()) {
    const output = info.outputPath(artifact.name)
    let bytes: Buffer
    if (index === 0) {
      bytes = readFileSync(output)
    } else {
      const reply = await context.request.get(scoped(historyPath + '/artifacts/' + artifact.name), { headers, maxRedirects: 0 })
      expect(reply.status()).toBe(200)
      bytes = await reply.body()
      writeFileSync(output, bytes)
    }
    expect(bytes.length).toBe(artifact.bytes)
    expect(sha(bytes)).toBe(artifact.sha256)
  }

  const acknowledging = posted(commandPath)
  await acknowledge.click()
  const acknowledgedReply = await acknowledging
  expect(acknowledgedReply.status()).toBe(200)
  const acknowledged: Receipt = await acknowledgedReply.json()
  expect(acknowledged).toMatchObject({ operation: 'acknowledge', notice_id: deferred.notice_id })
  const acknowledgedNotice = firstRow(await view())?.notice
  expect(acknowledgedNotice).toMatchObject({ state: 'acknowledged', notice_id: deferred.notice_id })
  expect(iso(acknowledgedNotice?.acknowledged_at)).toBe(at('10:00'))
  await page.getByRole('link', { name: 'Back to Inbox', exact: true }).click()
  await expect(inbox.getByRole('button', { name: 'Results', exact: true })).toHaveAttribute('aria-pressed', 'true')
  await expect(inbox.getByText('No results in this view', { exact: true })).toBeVisible()
  await inbox.getByRole('button', { name: 'Acknowledged results', exact: true }).click()
  await expect(viewResult).toHaveCount(1)
  await expect(viewResult).toHaveAttribute('href', expect.stringContaining('notice=' + deferred.notice_id))
  await page.getByRole('navigation', { name: 'Responsibilities navigation', exact: true })
    .getByRole('link', { name: 'Responsibilities', exact: true }).click()
  await expect(entry).toBeVisible({ timeout: 30_000 })
  await entry.click()
  await openEvaluationTool(page, 'Test routines')
  await expect(page).toHaveURL(workTools)
  await expect(region).toBeVisible({ timeout: 30_000 })

  let fakeOperation: ReceiverOperation | undefined
  const originalWidths: number[] = []
  const effectCommands = parent + '/effect-commands'
  {
    const target = region.getByRole('combobox', { name: 'Fake target and audience', exact: true })
    const prepare = region.getByRole('button', { name: 'Prepare fake notice', exact: true })
    await expect(prepare).toBeDisabled()
    await target.selectOption({ label: 'test-recipient · test-audience' })
    const preparing = posted(commandPath)
    await prepare.click()
    const preparedReply = await preparing
    expect(preparedReply.status(), await preparedReply.text()).toBe(200)
    const prepared: Receipt = await preparedReply.json()
    expect(prepared).toMatchObject({ operation: 'prepare_fake', notice_id: deferred.notice_id,
      intent_id: expect.any(String) })
    expect(preparedReply.request().postDataJSON().command).toMatchObject({ operation: 'prepare_fake',
      notice_id: deferred.notice_id, target: 'test-recipient', audience: 'test-audience' })
    const detail = () => read<EffectDetail>(parent + '/effects/' + prepared.intent_id)
    expect((await detail()).action).toBeNull()
    expect(receiver()).toEqual([])
    const preparer = join(home, 'effects-start-' + info.project.name)
    writeFileSync(preparer, '', { flag: 'wx' })
    await expect.poll(() => existsSync(preparer), { timeout: 90_000 }).toBe(false)

    const exact = await detail()
    expect(exact.approval?.status).toBe('pending')
    expect(exact.action?.payload.body).toContain(deferred.digest)
    await openEvaluationTool(page, 'Test actions')
    const effects = page.getByRole('region', { name: 'Test actions', exact: true })
    const exactReview = effects.getByRole('article', { name: 'Exact action review', exact: true })
    await expect.poll(() => exactReview.getByTestId('effect-full-content').textContent()).toBe(exact.action!.payload.body)
    await expect(exactReview.getByText('test-recipient', { exact: true })).toBeVisible()
    await expect(exactReview.getByText('test-audience', { exact: true })).toBeVisible()
    expect(receiver()).toEqual([])
    const scenario = join(home, 'effects-scenario')
    writeFileSync(scenario, 'lost_result', { flag: 'wx' })
    try {
      const approving = posted(effectCommands)
      await effects.getByRole('button', { name: 'Approve and run test action', exact: true }).click()
      const approved = await approving
      expect(approved.status(), await approved.text()).toBe(200)
      expect(approved.request().postDataJSON().command).toMatchObject({ operation: 'approve',
        intent_id: prepared.intent_id, action_id: exact.action?.action_id, digest: exact.action?.digest,
        approval_id: exact.approval?.approval_id, review_revision: exact.approval?.review_revision,
        review_context: exact.approval?.review_context })
      await expect.poll(async () => (await detail()).attempt?.outcome, { timeout: 25_000 }).toBe('unknown')
      await expect(effects.getByText('The original test effect is unknown. No confirmation of success or failure is available.',
        { exact: true })).toBeVisible()
      const original = (await detail()).attempt!
      const originalNotice = firstRow(await view())?.notice?.fake
      expect(originalNotice).toMatchObject({ intent_id: prepared.intent_id, effect_certainty: 'unknown',
        operation_id: expect.any(String) })
      const originalOperation = originalNotice!.operation_id
      expect(receiver()).toEqual([expect.objectContaining({ operation_id: originalOperation,
        action_id: exact.action?.action_id, invocations: 1, committed_effects: 1 })])
      await openEvaluationTool(page, 'Test routines')
      const savedAction = region.getByRole('link', { name: 'View saved action', exact: true })
      const href = await savedAction.getAttribute('href')
      const originalUrl = new URL(href!, origin)
      expect(Object.fromEntries(originalUrl.searchParams)).toEqual({
        responsibility: record.responsibility_id, intent: prepared.intent_id, dt_workspace: workspace,
      })
      const expiry = new Date(Date.now() + 10 * 60_000).toISOString()
      const alternate = await context.request.post(scoped(effectCommands), { headers, data: {
        command_id: randomUUID(),
        command: {
          operation: 'request_intent', request_id: randomUUID(), permission_name: 'Independent test document',
          accept_preparation: true, forward_expires_at: expiry, recovery_expires_at: expiry,
          expected_record_version: record.record_version, expected_scope_version: record.scope_version,
          expected_control_version: record.control_version,
          draft: { operation: 'document.update', target: 'test-document', expected_version: 1, content: 'Independent fixture' },
        },
      } })
      expect(alternate.status(), await alternate.text()).toBe(200)
      const alternateIntent: string = (await alternate.json()).intent_id
      expect(alternateIntent).not.toBe(prepared.intent_id)
      const beforeOriginalRead = [...writes]
      const heading = exactReview.getByRole('heading', { name: 'Exact action review', exact: true })
      const originalOutcome = exactReview.getByText('The original test effect is unknown. No confirmation of success or failure is available.',
        { exact: true })
      const viewport = page.viewportSize()!
      const openOriginal = async () => {
        await openEvaluationTool(page, 'Test routines')
        await expect(savedAction).toHaveAttribute('href', href!)
        await savedAction.focus()
        await expect(savedAction).toBeFocused()
        await Promise.all([page.waitForEvent('domcontentloaded'), savedAction.press('Enter')])
        await expect(page).toHaveURL(originalUrl.href)
        await expect(heading).toBeFocused({ timeout: 30_000 })
        await expect(originalOutcome).toBeVisible()
        expect(await originalOutcome.evaluate(element => element.scrollWidth <= element.clientWidth + 1)).toBe(true)
        expect((await detail()).attempt?.attempt_id).toBe(original.attempt_id)
      }
      for (const width of mobile ? [viewport.width] : [1440, 820, 360]) {
        if (!mobile) await page.setViewportSize({ ...viewport, width })
        await openOriginal()
        if (!originalWidths.length) {
          await effects.getByRole('button', { name: /test-document/ }).click()
          await expect(exactReview.getByText(alternateIntent, { exact: true })).toBeVisible()
          await expect(page).toHaveURL(originalUrl.href)
          await openOriginal()
          await openOriginal()
        }
        originalWidths.push(width)
      }
      if (!mobile) await page.setViewportSize(viewport)
      expect(writes).toEqual(beforeOriginalRead)
      expect(receiver()).toEqual([expect.objectContaining({
        operation_id: originalOperation, invocations: 1, committed_effects: 1,
      })])
      const lookingUp = posted(effectCommands)
      await effects.getByRole('button', { name: 'Check original outcome', exact: true }).click()
      const checked = await lookingUp
      expect(checked.status(), await checked.text()).toBe(200)
      expect(checked.request().postDataJSON().command).toMatchObject({ operation: 'lookup',
        intent_id: prepared.intent_id, action_id: exact.action?.action_id })
      await expect.poll(async () => (await detail()).attempt?.outcome, { timeout: 25_000 }).toBe('succeeded')
      const resolved = await detail()
      expect(resolved.attempt).toMatchObject({ attempt_id: original.attempt_id,
        observed_invocations: 1, committed_effects: 1 })
      expect(resolved.lookups).toHaveLength(1)
      const actual = receiver()
      expect(actual).toEqual([expect.objectContaining({ operation_id: originalOperation,
        invocations: 1, committed_effects: 1 })])
      fakeOperation = actual[0]
      expect(firstRow(await view())?.notice?.fake).toMatchObject({ intent_id: prepared.intent_id,
        operation_id: originalOperation, effect_certainty: 'succeeded' })
      await openEvaluationTool(page, 'Test routines')
      await expect(savedAction).toHaveAttribute('href', href!)
    } finally {
      unlinkSync(scenario)
    }
  }

  await advance('09:00', nextDate)
  const second = mobile ? undefined : await submitSignal(signalFor(await view()))
  await expect.poll(async () => (await view()).policy?.admissions_used).toBe(2)
  const final = await view()
  expect(final.occurrences).toHaveLength(2)
  const secondRow = final.occurrences.find(row => row.occurrence_id !== admittedOccurrence.occurrence_id)
  expect(secondRow).toMatchObject({ trigger, disposition: 'admitted' })
  if (second) expect(secondRow?.occurrence_id).toBe(second.occurrence_id)
  expect(secondRow?.run_id).toBeTruthy()
  expect(secondRow?.run_id).not.toBe(admittedOccurrence.run_id)
  expect(iso(secondRow?.slot_at)).toBe(at('09:00', nextDate))
  await expect.poll(async () => (await view()).occurrences.find(row => row.occurrence_id === secondRow?.occurrence_id)?.work_state,
    { timeout: 70_000 }).toBe('complete')

  await advance('09:00', overLimitDate)
  if (!mobile) await submitSignal(signalFor(await view()))
  await expect.poll(async () => (await view()).occurrences.length).toBe(3)
  const bounded = await view()
  expect(bounded.policy?.admissions_used).toBe(2)
  expect(bounded.occurrences[2]).toMatchObject({ trigger, disposition: 'suppressed', reason: 'grant_exhausted',
    run_id: null, work_state: null })
  expect(iso(bounded.occurrences[2].slot_at)).toBe(at('09:00', overLimitDate))
  const parentReply = await context.request.get(scoped(parent), { maxRedirects: 0 })
  expect(parentReply.status()).toBe(200)
  expect(await parentReply.json()).toMatchObject({ record })

  const bob = await playwright.request.newContext({ baseURL })
  try {
    expect((await bob.post('/api/auth/login', { data: { username: fixture.bob.username,
      password: fixture.bob.password }, maxRedirects: 0 })).status()).toBe(200)
    const bobQuery = 'dt_workspace='
    const scope = await availability(bob, scoped(prefix + '/availability', bobQuery))
    expect(scope).toMatchObject({ available: true, read_only: false, principal_id: fixture.bob.uid,
      workspace_id: '', instance_id: fixture.instance, store_epoch: authority.store_epoch })
    const bobHeaders = { 'X-Responsibility-Context': Buffer.from(JSON.stringify([1, scope.principal_id,
      scope.workspace_id, scope.instance_id, scope.store_epoch])).toString('base64url') }
    for (const path of [occurrencePath, commandPath + '/' + acknowledged.command_id, historyPath,
      ...artifacts.map(name => historyPath + '/artifacts/' + name)]) {
      const denied = await nativeGet(bob, scoped(path, bobQuery), bobHeaders)
      expect(denied.status()).toBe(404)
      const body = await denied.text()
      expect(body).not.toContain(deferred.notice_id)
      expect(body).not.toContain(admittedOccurrence.run_id!)
    }
    const denied = await bob.post(scoped(commandPath, bobQuery), { headers: bobHeaders, maxRedirects: 0, data: {
      command_id: randomUUID(), command: { operation: 'acknowledge', ...fresh(final), notice_id: deferred.notice_id },
    } })
    expect(denied.status()).toBe(404)
  } finally {
    await bob.dispose()
  }

  expect(writes).toEqual(['POST /api/auth/login', 'POST ' + prefix + '/commands',
    'POST ' + commandPath, ...(mobile ? [] : ['POST ' + commandPath]), 'POST ' + commandPath,
    'POST ' + commandPath, 'POST ' + effectCommands, 'POST ' + effectCommands])
  expect(receiver()).toEqual(fakeOperation ? [fakeOperation] : [])
  expect(outside).toEqual([])
  await openEvaluationTool(page, 'Test routines')
  await region.scrollIntoViewIfNeeded()
  await page.screenshot({ path: info.outputPath('occurrences.png'), animations: 'disabled', scale: 'css' })
  writeFileSync(info.outputPath('observations.json'), JSON.stringify({ configuration, deferred, released,
    acknowledged, event, bounded, fakeOperation, originalWidths, readDeferrals, artifacts: finished.artifacts,
    browserExternalRequests: outside.length }, null, 2))
})
