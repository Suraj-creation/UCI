import { openEvaluationTool } from './fixtures/evaluation-navigation'
import { expect as baseExpect, test, type APIRequestContext, type Locator, type Response } from '@playwright/test'
import { existsSync, readFileSync, unlinkSync, writeFileSync } from 'node:fs'
import { randomUUID } from 'node:crypto'
import { createServer } from 'node:http'
import path from 'node:path'
import type {
  SchemaCommandEnvelope, SchemaCommandResult, SchemaEffectCommandEnvelope,
  SchemaCombinedAccountingView, SchemaEffectCommandResult, SchemaEffectDetail,
  SchemaEffectDetailWithCost, SchemaEffectDetailWithReviewExpiry, SchemaResponsibilityDetail,
} from '../../contracts/generated/api'

// One real-backend scenario per Desktop Chrome / Pixel 7 project. Preparation
// is a separately launched guarded process. All mutations/approval/recovery use
// native sessions and the actual UI, owner, SQLite and deterministic receiver.
type Account = { username: string; password: string; uid: string }
type Fixture = { alice: Account; bob: Account; carol: Account; instance: string; workspaces: string[] }
type ReceiverState = { operations: { action_id: string; account_id: string; operation_id: string; invocations: number; committed_effects: number }[] }
const expect = baseExpect.configure({ timeout: 35_000 })
const prefix = '/api/responsibilities/v1'
test.use({ serviceWorkers: 'block' })
type ReadAttempt = { status: number; attempt: number; delay_ms: number; code?: string; outcome?: string }
const readObservers = new WeakMap<APIRequestContext, (url: string, attempt: ReadAttempt) => void>()
const transientReads = ['original_unresolved', 'operation_unfinished', 'operation_unavailable', 'queue_expired',
  'queue_full', 'control_busy', 'transaction_deadline', 'storage_outcome_unknown', 'storage_unavailable',
  'storage_integrity_unavailable', 'owner_busy', 'owner_unavailable', 'native_source_unavailable',
  'workspace_unavailable', 'unfinished_operation']

async function read<T>(api: APIRequestContext, url: string): Promise<T> {
  for (const [attempt, delay] of [0, 1000, 2000, 4000].entries()) {
    if (delay) await new Promise(resolve => setTimeout(resolve, delay))
    const response = await api.get(url, { maxRedirects: 0 })
    if (response.status() === 200) {
      const body = await response.json()
      const path = new URL(url, 'http://native.invalid').pathname
      if (path.startsWith(prefix + '/')) {
        expect(body.protocol_version).toBe(path.endsWith('/accounting') ? '1.1' : '1.0')
      }
      readObservers.get(api)?.(url, { status: 200, attempt, delay_ms: delay })
      return body
    }
    // Only a known, native read refusal permits another GET of this exact URL.
    // This says nothing about a previous mutation's outcome or authority.
    expect(response.status()).toBe(503)
    const proof = await response.json()
    expect(Object.keys(proof).sort()).toEqual(['error', 'protocol_version'])
    expect(proof.protocol_version).toBe('1.0')
    expect([
      ['code', 'message', 'outcome'], ['code', 'command_id', 'message', 'outcome'],
    ]).toContainEqual(Object.keys(proof.error).sort())
    expect(transientReads).toContain(proof.error.code)
    expect(['unknown', 'not_applied']).toContain(proof.error.outcome)
    expect(typeof proof.error.message).toBe('string')
    if (proof.error.command_id != null) {
      const path = new URL(url, 'http://native.invalid').pathname
      const id = path.match(/\/(?:effect-commands|commands)\/([0-9a-f-]{36})$/)?.[1]
      expect(id).toBeTruthy()
      expect(proof.error.command_id).toBe(id)
    }
    readObservers.get(api)?.(url, { status: 503, attempt, delay_ms: delay,
      code: proof.error.code, outcome: proof.error.outcome })
  }
  throw Error('Native read remained unavailable after four same-URL GET attempts')
}

test('exact test review survives lost completion and restart without resending', async (
  { page, context, playwright, baseURL }, info
) => {
  test.setTimeout(540_000)
  page.setDefaultTimeout(45_000)
  expect(baseURL).toMatch(/^http:\/\/127\.0\.0\.1:\d+$/)
  const home = process.env.DEEPTUTOR_HOME!
  const fixture: Fixture = JSON.parse(readFileSync(path.join(home, 'browser-fixture.json'), 'utf8'))
  const mobile = info.project.name.endsWith('mobile')
  const account = mobile ? fixture.carol : fixture.alice
  const ws = mobile ? '' : fixture.workspaces[0]
  const api = context.request
  const scoped = (route: string) => `${prefix}/${route}?dt_workspace=${encodeURIComponent(ws)}`
  const flag = (name: string) => path.join(home, name)
  const arm = (name: string, value = '') => writeFileSync(flag(name), value, { flag: 'wx' })
  const effects = page.getByRole('region', { name: 'Test actions', exact: true })
  const review = effects.getByRole('article', { name: 'Exact action review', exact: true })
  const cost = review.getByRole('region', { name: 'Test message limits and usage', exact: true })
  const accounting = page.getByRole('region', { name: 'Usage and limits (test exercise)', exact: true })
  const messageUnits = cost.getByRole('heading', { name: 'Test units', exact: true }).locator('..')
  const amount = (group: Locator, label: string) =>
    group.getByText(label, { exact: true }).locator('..').locator('dd')
  const totalTestUnits = accounting.getByRole('group', { name: 'Combined usage totals' })
    .getByRole('article', { name: 'Test units', exact: true })
  const button = (name: string) => page.getByRole('button', { name, exact: true })
  const effectPosts: SchemaEffectCommandEnvelope[] = []
  const parentPosts: SchemaCommandEnvelope[] = []
  const parentReads = new Map<string, Response[]>()
  const parentDetailUnavailable = new Map<string, Response>()
  const readNetwork: { kind: string; event: string; at: number; status?: number; attempt?: number;
    delay_ms?: number; code?: string; outcome?: string }[] = []
  let storeEpoch: string | null = null
  let readRepairs = 0
  const forbidden: string[] = []
  const observations: object[] = []
  const log = (label: string, data: object) => {
    observations.push({ label, ...data })
    writeFileSync(info.outputPath('observations.json'), JSON.stringify(observations,
      (key, value) => key === 'review_context' ? value && '[redacted]' : value, 2))
  }
  const capture = async (name: string, focus: Locator = review.getByTestId('effect-full-content')) => {
    // The app scrolls its main pane, so fullPage alone can capture the wrong
    // section. Bring the evidence into that pane's viewport before capturing.
    await focus.scrollIntoViewIfNeeded()
    await page.screenshot({ path: info.outputPath(name + '.png'), scale: 'css', animations: 'disabled' })
  }
  const owned = new URL(baseURL!)
  const uuid = '[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}'
  function readKind(url: URL) {
    if (url.origin !== owned.origin) return null
    const path = url.pathname
    const direct: Record<string, string> = { '/api/auth/status': 'auth_status',
      [prefix + '/availability']: 'availability', [prefix + '/snapshot']: 'snapshot', [prefix + '/events']: 'events' }
    if (Object.hasOwn(direct, path)) return direct[path]
    if (new RegExp('^' + prefix + '/commands/' + uuid + '$').test(path)) return 'parent_receipt'
    const selected = path.match(new RegExp('^' + prefix + '/responsibilities/' + uuid + '(.*)$'))
    if (!selected) return null
    if (selected[1] === '') return 'parent_detail'
    const endings: Record<string, string> = { '/planning-handoff': 'planning_handoff', '/accounting': 'accounting', '/effects': 'effects_summary' }
    if (Object.hasOwn(endings, selected[1])) return endings[selected[1]]
    if (new RegExp('^/effects/' + uuid + '$').test(selected[1])) return 'effect_detail'
    if (new RegExp('^/effect-commands/' + uuid + '$').test(selected[1])) return 'effect_receipt'
    return null
  }
  readObservers.set(api, (url, attempt) => {
    const kind = readKind(new URL(url, owned))
    if (kind && readNetwork.length < 400) readNetwork.push({ kind, event: 'verification_get', at: Date.now(), ...attempt })
  })
  const hmr = new URL('/_next/webpack-hmr', owned)
  hmr.protocol = 'ws:'
  const isHmr = (url: URL) => url.origin === hmr.origin && url.pathname === hmr.pathname
    && !url.username && !url.password && [...url.searchParams.keys()].every(key => key === 'id')
  const probes = new Set<string>()
  await context.route(url => ['http:', 'https:'].includes(url.protocol) && url.origin !== owned.origin, route => {
    if (!probes.has(route.request().url())) forbidden.push(route.request().url())
    return route.abort('blockedbyclient')
  })
  await context.routeWebSocket(url => !isHmr(url), socket => {
    if (!probes.has(socket.url())) forbidden.push(socket.url())
    return socket.close({ code: 1008, reason: 'Outside evaluation origin' })
  })
  const shellOnly: Record<string, object> = {
    '/api/settings/ui': { language: 'en' }, '/api/settings': {},
    '/api/settings/llm-options': { active: null, options: [] }, '/api/sessions': { sessions: [] },
    '/api/courses': { courses: [] }, '/api/mastery-paths/topics/index': { topics: [] },
    '/api/reading/workspaces/index': { collections: [] },
  }
  await context.route(url => url.origin === owned.origin && Object.hasOwn(shellOnly, url.pathname), route => {
    expect(route.request().method()).toBe('GET')
    return route.fulfill({ json: shellOnly[new URL(route.request().url()).pathname],
      headers: { 'x-evaluation-fixture': 'disabled-shell' } })
  })
  page.on('request', request => {
    const url = new URL(request.url())
    if (['http:', 'https:'].includes(url.protocol) && url.origin !== owned.origin && !probes.has(url.href)) forbidden.push(url.href)
    if (request.method() === 'POST' && url.pathname.endsWith('/effect-commands')) effectPosts.push(request.postDataJSON())
    if (request.method() === 'POST' && url.pathname === prefix + '/commands') parentPosts.push(request.postDataJSON())
    if (url.pathname.startsWith('/api/') && request.method() !== 'GET' &&
      !(request.method() === 'POST' && (url.pathname === '/api/auth/login' || url.pathname === prefix + '/commands' ||
        /^\/api\/responsibilities\/v1\/responsibilities\/[^/]+\/effect-commands$/.test(url.pathname)))) {
      forbidden.push(request.method() + ' ' + url.pathname)
    }
    if (/^\/ws(?:\/|$)/.test(url.pathname)) forbidden.push(request.method() + ' ' + url.pathname)
  })
  page.on('response', response => {
    const url = new URL(response.url())
    const kind = readKind(url)
    if (kind && response.request().method() === 'GET' && readNetwork.length < 400) {
      readNetwork.push({ kind, event: 'response', status: response.status(), at: Date.now() })
    }
    if (kind === 'parent_detail' && response.request().method() === 'GET' && response.status() === 503) {
      parentDetailUnavailable.set(url.pathname.split('/').at(-1)!, response)
    }
    if (url.pathname.startsWith(prefix + '/commands/') && response.request().method() === 'GET') {
      const id = url.pathname.split('/').at(-1)!
      parentReads.set(id, [...(parentReads.get(id) ?? []), response])
    }
  })
  page.on('requestfailed', request => {
    const kind = readKind(new URL(request.url()))
    if (kind && request.method() === 'GET' && readNetwork.length < 400) {
      readNetwork.push({ kind, event: 'requestfailed', at: Date.now() })
    }
  })
  const network = await context.newCDPSession(page)
  await network.send('Network.enable')
  await network.send('Network.setBlockedURLs', { urlPatterns: [
    { urlPattern: owned.origin + '/*', block: false },
    { urlPattern: 'http://*:*/*', block: true }, { urlPattern: 'https://*:*/*', block: true },
  ] })

  async function verifyNetworkGuard() {
    let connections = 0
    const listener = createServer((_, response) => response.end('probe'))
    listener.on('connection', () => connections++)
    listener.on('upgrade', (_, socket) => socket.destroy())
    await new Promise<void>((resolve, reject) => { listener.once('error', reject); listener.listen(0, '127.0.0.1', resolve) })
    try {
      const address = listener.address()
      if (!address || typeof address === 'string') throw Error('Missing probe port')
      const http = `http://127.0.0.1:${address.port}/ordinary-page`
      const socket = `ws://127.0.0.1:${address.port}/_next/webpack-hmr`
      probes.add(http); probes.add(socket)
      expect(await page.evaluate(url => fetch(url, { mode: 'no-cors' }).then(() => false, () => true), http)).toBe(true)
      expect(await page.evaluate(url => new Promise<number>(resolve => { new WebSocket(url).onclose = event => resolve(event.code) }), socket)).toBe(1008)
      expect(connections).toBe(0)
      log('N4-SEC01 local-only network guard', { connections })
    } finally {
      await new Promise<void>((resolve, reject) => listener.close(error => error ? reject(error) : resolve()))
      probes.clear()
    }
  }
  const parentDetail = (id: string) => read<SchemaResponsibilityDetail>(api, scoped('responsibilities/' + id))
  const detail = (id: string, intent: string) => read<SchemaEffectDetail>(api, scoped(`responsibilities/${id}/effects/${intent}`))
  const readCost = (id: string, intent: string) => read<SchemaEffectDetailWithCost>(
    api, scoped(`responsibilities/${id}/effects/${intent}`) + '&include_decision=true&include_cost=true'
  )
  const receiver = async (): Promise<ReceiverState> => {
    for (let number = 0; ; number++) {
      try { return JSON.parse(readFileSync(flag('effects-receiver-state.json'), 'utf8')) as ReceiverState }
      catch (error) {
        if (!(error instanceof SyntaxError) || number === 9) throw error
        await new Promise(resolve => setTimeout(resolve, 5))
      }
    }
  }
  const fact = (label: string) => review.locator('dt').filter({ hasText: new RegExp('^' + label + '$') }).locator('..').locator('dd')
  async function qualifiedContext() {
    const current = await read<{ protocol_version: string; mode: string; enabled: boolean; tracking_supported: boolean; read_only: boolean;
      available: boolean; principal_id: string; workspace_id: string; instance_id: string; store_epoch: string }>(api, scoped('availability'))
    expect(current).toMatchObject({ protocol_version: '1.0', mode: 'evaluation', enabled: true, tracking_supported: true,
      read_only: false, available: true, principal_id: account.uid,
      workspace_id: ws, instance_id: fixture.instance })
    if (storeEpoch === null) storeEpoch = current.store_epoch
    expect(current.store_epoch).toBe(storeEpoch)
  }
  const binding = (value: SchemaEffectDetail) => ({ parent: value.responsibility_id, intent: value.intent.intent_id,
    action: value.action!.action_id, digest: value.action!.digest })
  async function currentText(locator: Locator, expected: string, exact: ReturnType<typeof binding>) {
    await expect.poll(async () => {
      const unknown = page.getByText('Could not check whether responsibility tracking is available.', { exact: true })
      if (await unknown.isVisible()) {
        if (readRepairs >= 4) throw Error('Qualified current view did not recover within four read-only repairs')
        const parentCount = parentPosts.length, effectCount = effectPosts.length
        const delay = [0, 1000, 2000, 4000][readRepairs++]
        if (delay) await new Promise(resolve => setTimeout(resolve, delay))
        await button('Retry loading').click()
        await qualifiedContext()
        const ownedRecord = await parentDetail(exact.parent)
        expect(ownedRecord.scope.instance_id).toBe(fixture.instance)
        const same = await detail(exact.parent, exact.intent)
        expect(same.action).toMatchObject({ action_id: exact.action, digest: exact.digest })
        if (!(await unknown.isVisible())) {
          const title = page.getByRole('heading', { name: ownedRecord.record.title, exact: true })
          if (!(await title.isVisible())) await page.getByRole('link', { name: 'View ' + ownedRecord.record.title, exact: true }).click()
          if (!(await effects.isVisible())) await openEvaluationTool(page, 'Test actions')
          const current = effects.getByRole('button', { name: 'Return to current action and review', exact: true })
          if (await current.isVisible()) await current.click()
        }
        expect(parentPosts).toHaveLength(parentCount)
        expect(effectPosts).toHaveLength(effectCount)
        log('bounded current-view read repair', { attempt: readRepairs, delay, ...exact, parentCount, effectCount })
      }
      return await locator.count() ? locator.textContent({ timeout: 1000 }) : null
    }, { timeout: 35_000 }).toBe(expected)
  }
  async function inspectOriginal(commandId: string, commandPath: string, dialog?: Locator) {
    const count = effectPosts.length
    if (dialog && await dialog.count()) {
      await dialog.getByRole('button', { name: 'Close', exact: true }).last().click()
    }
    for (const delay of [0, 1000, 2000, 4000]) {
      if (delay) await new Promise(resolve => setTimeout(resolve, delay))
      const inspect = effects.getByRole('button', { name: 'Inspect original command', exact: true })
      await expect(inspect).toBeEnabled()
      const original = page.waitForResponse(response => new URL(response.url()).pathname === commandPath + '/' + commandId
        && response.request().method() === 'GET')
      await inspect.click()
      const response = await original
      const body = await response.json()
      expect(effectPosts).toHaveLength(count)
      log('read-only original command inspection', { commandId, status: response.status(), delay, body })
      if (response.status() === 200) {
        expect(body.protocol_version).toBe('1.0')
        expect(body.command_id).toBe(commandId)
        expect(body.operation).toBe(effectPosts.find(post => post.command_id === commandId)!.command.operation)
        expect(body.outcome).toBe('applied')
        expect(typeof body.reason).toBe('string')
        expect(typeof body.duplicate).toBe('boolean')
        return response
      }
      expect(response.status(), JSON.stringify(body)).toBe(503)
      expect(Object.keys(body).sort()).toEqual(['error', 'protocol_version'])
      expect(body.protocol_version).toBe('1.0')
      expect([
        ['code', 'message', 'outcome'], ['code', 'command_id', 'message', 'outcome'],
      ]).toContainEqual(Object.keys(body.error).sort())
      expect(['original_unresolved', 'operation_unfinished', 'operation_unavailable', 'queue_expired', 'queue_full', 'control_busy',
        'transaction_deadline', 'storage_outcome_unknown', 'storage_unavailable', 'storage_integrity_unavailable',
        'owner_busy', 'owner_unavailable', 'native_source_unavailable', 'unfinished_operation']).toContain(body.error.code)
      expect(typeof body.error.message).toBe('string')
      expect(body.error.outcome).toBe('unknown')
      if (body.error.command_id != null) expect(body.error.command_id).toBe(commandId)
    }
    throw Error('Original command remains unresolved; no resend is allowed: ' + commandId)
  }
  async function effectClick(label: string): Promise<SchemaEffectCommandResult> {
    const action = effects.getByRole('button', { name: label, exact: true })
    await expect(action).toBeEnabled()
    const response = page.waitForResponse(reply => new URL(reply.url()).pathname.endsWith('/effect-commands') && reply.request().method() === 'POST')
    await action.click()
    let reply = await response
    if (reply.status() === 503) {
      const pending = effectPosts.at(-1)!
      const proof = await reply.json()
      expect(proof.protocol_version).toBe('1.0')
      expect(proof.error).toMatchObject({ outcome: 'unknown', command_id: pending.command_id })
      log('unknown decision delivery; no resend', { commandId: pending.command_id, proof })
      reply = await inspectOriginal(pending.command_id, new URL(reply.url()).pathname)
    }
    const result: SchemaEffectCommandResult = await reply.json()
    expect(reply.status(), JSON.stringify(result)).toBe(200)
    expect(result.outcome).toBe('applied')
    expect(result.command_id).toBe(effectPosts.at(-1)!.command_id)
    expect(result.operation).toBe(effectPosts.at(-1)!.command.operation)
    return result
  }
  async function settleParent(reply: Response, posted: SchemaCommandEnvelope, dialog: Locator) {
    let response = reply
    const count = parentPosts.length
    if (response.status() === 503) {
      const proof = await response.json()
      expect(proof.protocol_version).toBe('1.0')
      expect(proof.error).toMatchObject({ outcome: 'unknown', command_id: posted.command_id })
      log('unknown parent delivery; no resend', { commandId: posted.command_id, proof })
      // The existing lifecycle starts one automatic read-only receipt lookup.
      // Observe it before deciding whether its explicit repair control is needed.
      await expect.poll(() => parentReads.get(posted.command_id)?.length ?? 0).toBeGreaterThan(0)
      response = parentReads.get(posted.command_id)![0]
      if (response.status() !== 200) {
        await dialog.getByRole('button', { name: 'Close', exact: true }).last().click()
        for (const delay of [0, 1000, 2000, 4000]) {
          const negative = await response.json()
          expect(response.status()).toBe(503)
          expect(Object.keys(negative).sort()).toEqual(['error', 'protocol_version'])
          expect(negative.protocol_version).toBe('1.0')
          expect([
            ['code', 'message', 'outcome'], ['code', 'command_id', 'message', 'outcome'],
          ]).toContainEqual(Object.keys(negative.error).sort())
          expect(['original_unresolved', 'operation_unfinished', 'operation_unavailable', 'queue_expired', 'queue_full', 'control_busy',
            'transaction_deadline', 'storage_outcome_unknown', 'storage_unavailable', 'storage_integrity_unavailable',
            'owner_busy', 'owner_unavailable', 'native_source_unavailable', 'unfinished_operation']).toContain(negative.error.code)
          expect(typeof negative.error.message).toBe('string')
          expect(negative.error.outcome).toBe('unknown')
          if (negative.error.command_id != null) expect(negative.error.command_id).toBe(posted.command_id)
          if (delay) await new Promise(resolve => setTimeout(resolve, delay))
          const inspect = button('Check saved result')
          await expect(inspect).toBeEnabled()
          const read = page.waitForResponse(result => new URL(result.url()).pathname === prefix + '/commands/' + posted.command_id
            && result.request().method() === 'GET')
          await inspect.click()
          response = await read
          expect(parentPosts).toHaveLength(count)
          log('read-only parent receipt inspection', { commandId: posted.command_id, status: response.status(), delay })
          if (response.status() === 200) break
        }
      }
    }
    expect(parentPosts).toHaveLength(count)
    expect(response.status()).toBe(200)
    const result: SchemaCommandResult = await response.json()
    expect(result.protocol_version).toBe('1.0')
    expect(result.command_id).toBe(posted.command_id)
    expect(result.operation).toBe(posted.command.operation)
    expect(result.outcome).toBe('applied')
    expect(result.record).toBeTruthy()
    if (posted.command.operation !== 'admit') expect(result.record!.responsibility_id).toBe(posted.command.responsibility_id)
    const owned = await parentDetail(result.record!.responsibility_id)
    expect(owned.record.responsibility_id).toBe(result.record!.responsibility_id)
    expect(owned.scope.instance_id).toBe(fixture.instance)
    await qualifiedContext()
    return result
  }
  async function awaitActionAfterAccess(action: Locator, timeout = 35_000) {
    const retryAccess = button('Retry loading')
    await expect(action.or(retryAccess).first()).toBeVisible({ timeout })
    if (await retryAccess.isVisible()) {
      expect(await read(api, scoped('availability'))).toMatchObject({
        available: true, principal_id: account.uid, workspace_id: ws,
      })
      const before = { effects: effectPosts.length, parents: parentPosts.length }
      await retryAccess.click()
      await expect(action).toBeEnabled({ timeout })
      expect(effectPosts).toHaveLength(before.effects)
      expect(parentPosts).toHaveLength(before.parents)
      log('read-only access recovery', { account: account.uid, workspace: ws })
    }
    await expect(action).toBeEnabled({ timeout })
  }
  const retryParentDetail = page.getByRole('region', { name: 'Current scope', exact: true })
    .getByRole('button', { name: 'Retry loading', exact: true })
  async function restoreParentDetail(record: NonNullable<SchemaCommandResult['record']>, ready: Locator) {
    await expect(ready.or(retryParentDetail).first()).toBeVisible()
    if (!(await retryParentDetail.isVisible())) return
    const before = { effects: effectPosts.length, parent: parentPosts.length }
    const failedRead = parentDetailUnavailable.get(record.responsibility_id)
    if (!failedRead) throw new Error('Missing native transient detail response for the accepted parent')
    const proof = await failedRead.json()
    expect(proof.protocol_version).toBe('1.0')
    expect(transientReads).toContain(proof.error.code)
    expect(['unknown', 'not_applied']).toContain(proof.error.outcome)
    expect((await parentDetail(record.responsibility_id)).record).toMatchObject(record)
    await retryParentDetail.click()
    await expect(ready).toBeVisible()
    expect(effectPosts).toHaveLength(before.effects)
    expect(parentPosts).toHaveLength(before.parent)
    log('read-only accepted-parent detail recovery', { code: proof.error.code })
  }
  async function admit(label: string) {
    await awaitActionAfterAccess(button('Accept a responsibility'), 150_000)
    await button('Accept a responsibility').click()
    await page.getByLabel('Title', { exact: true }).fill(label)
    await page.getByLabel('Outcome', { exact: true }).fill('Inspect one exact deterministic test action')
    await page.getByLabel('Criterion 1', { exact: true }).fill('Read the original outcome without a resend')
    const response = page.waitForResponse(reply => new URL(reply.url()).pathname === prefix + '/commands' && reply.request().method() === 'POST')
    await page.getByRole('dialog').getByRole('button', { name: 'Accept and track', exact: true }).click()
    const result = await settleParent(await response, parentPosts.at(-1)!, page.getByRole('dialog'))
    expect(result.record?.state).toBe('waiting')
    const heading = page.getByRole('heading', { name: label, exact: true })
    const entry = page.getByRole('link', { name: 'View ' + label, exact: true })
    const selected = () => new URL(page.url()).searchParams.get('responsibility') === result.record!.responsibility_id
    await expect(heading.or(entry).or(retryParentDetail).first()).toBeVisible()
    if (!(await heading.isVisible()) && !selected() && !(await retryParentDetail.isVisible())) {
      // The matching receipt can navigate while the old list is still visible.
      // On narrow screens the detail then replaces the list entry.
      await entry.click({ timeout: 5_000 }).catch((error: Error) => {
        if (error.name !== 'TimeoutError' || !selected()) throw error
      })
    }
    await restoreParentDetail(result.record!, heading)
    await expect(heading).toBeVisible()
    await openEvaluationTool(page, 'Test actions')
    await expect(effects.getByRole('button', { name: 'Prepare a test action', exact: true })).toBeEnabled()
    return result.record!.responsibility_id
  }
  let preparation = 0
  async function runPreparer() {
    const signal = 'effects-start-' + (mobile ? 'mobile' : 'desktop') + '-' + ++preparation
    arm(signal)
    await expect.poll(() => existsSync(flag(signal)), { timeout: 90_000 }).toBe(false)
  }
  async function prepare(content: string, operation: 'message' | 'document', revise = false, alreadyOpen = false) {
    if (!alreadyOpen) await effectClickOpen(revise ? 'Revise this occurrence' : 'Prepare a test action')
    const dialog = page.getByRole('dialog', { name: revise ? 'Revise this test occurrence' : 'Prepare one test action', exact: true })
    await dialog.getByLabel('Permission name', { exact: true }).fill('One exact test occurrence · ' + info.project.name)
    await dialog.getByLabel('Test target', { exact: true }).selectOption({ label: operation === 'message'
      ? 'Send test message · test-recipient' : 'Replace test document · test-document' })
    if (operation === 'message') {
      await dialog.getByLabel('Subject', { exact: true }).fill('  Exact reviewed subject  ')
      await dialog.getByLabel('Full message body', { exact: true }).fill(content)
    } else {
      await dialog.getByLabel('Expected document version', { exact: true }).fill(revise ? '98' : '99')
      await dialog.getByLabel('Full replacement content', { exact: true }).fill(content)
    }
    await dialog.getByRole('checkbox', { name: 'I allow bounded preparation of this one test action.', exact: true }).check()
    const submit = async () => {
      const response = page.waitForResponse(reply => new URL(reply.url()).pathname.endsWith('/effect-commands') && reply.request().method() === 'POST')
      await dialog.getByRole('button', { name: 'Prepare exact action', exact: true }).click()
      return response
    }
    let reply = await submit()
    if (reply.status() !== 200) {
      const first = effectPosts.at(-1)!
      const proof = await reply.json()
      log('native preparation refusal', { status: reply.status(), commandId: first.command_id, proof })
      expect(reply.status()).toBe(503)
      expect(Object.keys(proof).sort()).toEqual(['error', 'protocol_version'])
      expect(proof.protocol_version).toBe('1.0')
      expect(Object.keys(proof.error).sort()).toEqual(['code', 'command_id', 'message', 'outcome'])
      expect(proof.error.command_id).toBe(first.command_id)
      expect(typeof proof.error.message).toBe('string')
      if (proof.error.outcome === 'unknown') {
        // Read the original receipt through the existing UI. An absent receipt
        // stays unknown; it never authorizes another request or occurrence.
        reply = await inspectOriginal(first.command_id, new URL(reply.url()).pathname, dialog)
      } else {
        // Only this positive, correlated no-apply proof permits a deliberate
        // second UI click. There is no loop or retry for an unknown outcome.
        expect(proof.error).toMatchObject({ code: 'transaction_deadline', outcome: 'not_applied' })
        expect(await read(api, scoped('availability'))).toMatchObject({ available: true, principal_id: account.uid, workspace_id: ws })
        await expect(effects.getByRole('button', { name: 'Inspect original command', exact: true })).toHaveCount(0)
        await expect(dialog.getByRole('button', { name: 'Prepare exact action', exact: true })).toBeEnabled()
        const count = effectPosts.length
        log('explicit user retry after correlated no-apply', { commandId: first.command_id, count })
        reply = await submit()
        expect(effectPosts).toHaveLength(count + 1)
        expect(effectPosts.at(-1)!.command_id).not.toBe(first.command_id)
      }
    }
    expect(reply.status()).toBe(200)
    const result: SchemaEffectCommandResult = await reply.json()
    expect(result.outcome).toBe('applied')
    expect(result.command_id).toBe(effectPosts.at(-1)!.command_id)
    expect(result.operation).toBe(effectPosts.at(-1)!.command.operation)
    const parentId = new URL(page.url()).searchParams.get('responsibility')
    expect(parentId).toBeTruthy()
    const summary = await read<{ intents: { intent_id: string }[] }>(api, scoped(`responsibilities/${parentId}/effects`))
    expect(summary.intents.map(item => item.intent_id)).toEqual([result.intent_id])
    await expect(dialog).toHaveCount(0)
    await runPreparer()
    await expect.poll(() => review.getByTestId('effect-full-content').textContent()).toBe(content)
    await expect(effects.getByRole('button', { name: 'Approve and run test action', exact: true })).toBeEnabled()
    return result.intent_id!
  }
  async function effectClickOpen(label: string) {
    const action = effects.getByRole('button', { name: label, exact: true })
    await expect(action).toBeEnabled()
    await action.click()
  }
  async function control(label: 'Pause tracking' | 'Resume tracking') {
    await page.getByRole('link', { name: 'Overview', exact: true }).click()
    await expect(button(label)).toBeEnabled()
    await button(label).click()
    const response = page.waitForResponse(reply => new URL(reply.url()).pathname === prefix + '/commands' && reply.request().method() === 'POST')
    await page.getByRole('dialog').getByRole('button', { name: label, exact: true }).click()
    const result = await settleParent(await response, parentPosts.at(-1)!, page.getByRole('dialog'))
    await expect(page.getByRole('dialog')).toHaveCount(0)
    await restoreParentDetail(result.record!, button(label === 'Pause tracking' ? 'Resume tracking' : 'Pause tracking'))
    await openEvaluationTool(page, 'Test actions')
  }
  async function historicalReadOnly() {
    await expect(effects.getByText('Historical action and review — inspection only. Commands are unavailable here.', { exact: true })).toBeVisible()
    for (const name of ['Approve and run test action', 'Reject exact action', 'Start a fresh review',
      'Revise this occurrence', 'Stop new test actions', 'Stop outcome checks', 'Check original outcome']) {
      await expect(effects.getByRole('button', { name, exact: true })).toHaveCount(0)
    }
    await expect(effects.getByRole('button', { name: 'Prepare a test action', exact: true })).toBeDisabled()
  }
  async function returnToCurrent(content: string) {
    await effects.getByRole('button', { name: 'Return to current action and review', exact: true }).click()
    await expect.poll(() => review.getByTestId('effect-full-content').textContent()).toBe(content)
    await expect(effects.getByText('Historical action and review — inspection only. Commands are unavailable here.', { exact: true })).toHaveCount(0)
  }
  const ids: string[] = []
  try {
    await page.goto('/login?next=' + encodeURIComponent('/responsibilities' + (ws ? '?dt_workspace=' + ws : '')), { waitUntil: 'domcontentloaded', timeout: 180_000 })
    await verifyNetworkGuard()
    await page.getByLabel('Email or username').fill(account.username, { timeout: 150_000 })
    await page.getByLabel('Password', { exact: true }).fill(account.password)
    await button('Sign in').click()
    const messageParent = await admit('Exact message · ' + info.project.name)
    ids.push(messageParent)
    expect(await read(api, scoped('availability'))).toMatchObject({ principal_id: account.uid, workspace_id: ws, execution_supported: false })
    await test.step('native destination refusal stays readable and offers permitted choices', async () => {
      const commandPath = prefix + '/responsibilities/' + messageParent + '/effect-commands'
      const summaryPath = scoped('responsibilities/' + messageParent + '/effects')
      const viewport = page.viewportSize()!
      const before = effectPosts.length
      await page.route(url => url.pathname === commandPath, async route => {
        const envelope: SchemaEffectCommandEnvelope = route.request().postDataJSON()
        if (envelope.command.operation !== 'request_intent' || envelope.command.draft.operation !== 'message.send') {
          throw Error('Expected a native test message request')
        }
        // Submit a well-formed excluded audience to the real server. The
        // catalogue selector itself offers only the allowed destinations.
        await route.continue({ postData: JSON.stringify({
          ...envelope,
          command: { ...envelope.command, draft: { ...envelope.command.draft, audience: 'test-excluded-audience' } },
        }) })
      }, { times: 1 })
      await effectClickOpen('Prepare a test action')
      const dialog = page.getByRole('dialog', { name: 'Prepare one test action', exact: true })
      await dialog.getByLabel('Permission name', { exact: true }).fill('Excluded destination fixture')
      const destinations = dialog.getByLabel('Test target', { exact: true })
      await destinations.selectOption({ label: 'Send test message · test-recipient' })
      await dialog.getByRole('checkbox', { name: 'I allow bounded preparation of this one test action.', exact: true }).check()
      const response = page.waitForResponse(reply => new URL(reply.url()).pathname === commandPath && reply.request().method() === 'POST')
      await dialog.getByRole('button', { name: 'Prepare exact action', exact: true }).click()
      const refused = await response
      expect(refused.status()).toBe(409)
      const receipt: SchemaEffectCommandResult = await refused.json()
      expect(receipt).toMatchObject({ outcome: 'rejected', reason: 'unsupported_target', intent_id: null })
      expect(receipt.command_id).toBe(effectPosts.at(-1)!.command_id)
      expect(await read(api, scoped('responsibilities/' + messageParent + '/effect-commands/' + receipt.command_id))).toEqual(receipt)
      expect(await read(api, summaryPath)).toMatchObject({ intents: [] })
      const notice = dialog.getByText('AVEN blocked this test action because the destination is outside your test permissions.', { exact: true })
      const viewDestinations = dialog.getByRole('button', { name: 'View allowed destinations', exact: true })
      const widths = mobile ? [viewport] : [{ width: 1440, height: 900 }, { width: 820, height: 1180 }, { width: 360, height: 740 }]
      try {
        for (const size of widths) {
          await page.setViewportSize(size)
          await expect(notice).toBeVisible()
          await expect(dialog.getByText('test-excluded-audience')).toHaveCount(0)
          const reasonBounds = await notice.boundingBox()
          const buttonBounds = await viewDestinations.boundingBox()
          expect(reasonBounds!.width).toBeGreaterThanOrEqual(180)
          expect(buttonBounds!.y).toBeGreaterThanOrEqual(reasonBounds!.y + reasonBounds!.height)
          await viewDestinations.click()
          await expect(destinations).toBeFocused()
          expect(await dialog.evaluate(node => node.scrollWidth <= node.clientWidth + 1)).toBe(true)
          await capture('g4-destination-refusal-' + size.width, notice)
        }
      } finally {
        await page.setViewportSize(viewport)
      }
      await dialog.getByRole('button', { name: 'Close', exact: true }).last().click()
      await expect(dialog).toHaveCount(0)
      expect(effectPosts).toHaveLength(before + 1)
      expect((await receiver()).operations.filter(item => item.account_id === account.uid)).toEqual([])
      log('G4 native refusal', { widths: widths.map(size => size.width), status: refused.status(), reason: receipt.reason, invocations: 0 })
    })
    const body = '  Entire inert message 世界\n<img src="https://invalid.example/must-not-load">\n  exact final line  '
    await test.step('G5 routes content and attachment refusals through the native owner surface', async () => {
      await effectClickOpen('Prepare a test action')
      const dialog = page.getByRole('dialog', { name: 'Prepare one test action', exact: true })
      await dialog.getByLabel('Permission name', { exact: true }).fill('Synthetic outbound fixture')
      await dialog.getByLabel('Test target', { exact: true }).selectOption({ label: 'Send test message · test-recipient' })
      const subject = dialog.getByLabel('Subject', { exact: true })
      const messageBody = dialog.getByLabel('Full message body', { exact: true })
      await subject.fill('Synthetic subject')
      await messageBody.fill('[[aven-private]] withheld-fixture')
      await dialog.getByRole('checkbox', { name: 'I allow bounded preparation of this one test action.', exact: true }).check()
      const commandPath = prefix + '/responsibilities/' + messageParent + '/effect-commands'
      const submit = async () => {
        const response = page.waitForResponse(reply => new URL(reply.url()).pathname === commandPath && reply.request().method() === 'POST')
        await dialog.getByRole('button', { name: 'Prepare exact action', exact: true }).click()
        return response
      }
      const refused = await submit()
      expect(refused.status()).toBe(409)
      expect(await refused.json()).toMatchObject({ reason: 'outbound_content_refused', intent_id: null })
      expect(await refused.text()).not.toContain('withheld-fixture')
      const reason = dialog.getByText('AVEN held this test message because the text is restricted or the body is empty.', { exact: true })
      const editText = dialog.getByRole('button', { name: 'Edit message text', exact: true })
      const viewport = page.viewportSize()!
      const widths = mobile ? [viewport] : [{ width: 1440, height: 900 }, { width: 820, height: 1180 }, { width: 360, height: 740 }]
      try {
        for (const size of widths) {
          await page.setViewportSize(size)
          await expect(reason).toBeVisible()
          await expect(messageBody).toHaveValue('[[aven-private]] withheld-fixture')
          await editText.focus()
          await expect(editText).toBeFocused()
          await page.keyboard.press('Enter')
          await expect(subject).toBeFocused()
          expect(await dialog.evaluate(node => node.scrollWidth <= node.clientWidth + 1)).toBe(true)
          await capture('g5-content-hold-' + size.width, reason)
        }
      } finally {
        await page.setViewportSize(viewport)
      }
      await messageBody.fill(body)
      await page.route(url => url.pathname === commandPath, async route => {
        const envelope: SchemaEffectCommandEnvelope = route.request().postDataJSON()
        if (envelope.command.operation !== 'request_intent' || envelope.command.draft.operation !== 'message.send') {
          throw Error('Expected a native test message request')
        }
        // Use the real closed command parser. The native editor has no attachment control.
        await route.continue({ postData: JSON.stringify({
          ...envelope,
          command: { ...envelope.command, draft: { ...envelope.command.draft,
            attachments: [{ name: 'withheld-fixture.txt', url: 'https://invalid.example/must-not-load' }],
          } },
        }) })
      }, { times: 1 })
      const attachment = await submit()
      expect(attachment.status()).toBe(422)
      expect(await attachment.json()).toMatchObject({ error: { code: 'outbound_attachment_unsupported', outcome: 'not_applied' } })
      expect(await attachment.text()).not.toContain('withheld-fixture')
      await expect(dialog.getByText('This test action supports text only. Remove the attachment and prepare the draft again.')).toBeVisible()
      await expect(dialog.getByRole('button', { name: 'Inspect original command', exact: true })).toHaveCount(0)
      expect((await receiver()).operations.filter(item => item.account_id === account.uid)).toEqual([])
      log('G5 outbound holds', { widths: widths.map(size => size.width), contentStatus: refused.status(), attachmentStatus: attachment.status(), calls: 0, effects: 0 })
    })
    const messageIntent = await prepare(body.slice(0, -1), 'message', false, true)
    const priorMessage = await detail(messageParent, messageIntent)
    expect(await prepare(body, 'message', true)).toBe(messageIntent)
    const message = await detail(messageParent, messageIntent)
    expect(message.action!.digest).not.toBe(priorMessage.action!.digest)
    expect(message.approval!.approval_id).not.toBe(priorMessage.approval!.approval_id)
    await effects.getByLabel('Action version history', { exact: true }).selectOption(priorMessage.action!.action_id)
    await historicalReadOnly()
    await expect.poll(() => review.getByTestId('effect-full-content').textContent()).toBe(body.slice(0, -1))
    await returnToCurrent(body)
    expect((await receiver()).operations.filter(item => item.account_id === account.uid)).toEqual([])
    expect(message.action?.payload).toMatchObject({ account_id: account.uid, workspace_id: ws, responsibility_id: messageParent,
      operation: 'message.send', target: 'test-recipient', audience: 'test-audience', body })
    await currentText(fact('Native account'), account.uid, binding(message))
    await currentText(fact('Workspace'), ws, binding(message))
    await currentText(fact('Exact action digest'), message.action!.digest, binding(message))
    await currentText(fact('Subject'), '  Exact reviewed subject  ', binding(message))
    await currentText(fact('Approved test recipient'), 'test-recipient', binding(message))
    await currentText(fact('Audience'), 'test-audience', binding(message))
    await currentText(fact('Attachments'), 'None', binding(message))
    await expect(review.locator('img')).toHaveCount(0)
    await capture('exact-message-context', fact('Native account'))
    await capture('exact-message-review')
    const messageViewport = page.viewportSize()!
    const inspection = { effects: effectPosts.length, parent: parentPosts.length }
    const quote = (await readCost(messageParent, messageIntent)).work_cost
    expect(quote).toMatchObject({
      pricing: 'unavailable', attempt_id: null, refusal: null, protected_recovery: '8',
      accounted_bytes: { limit: '278528', counted: '0', reserved: '0', held: '0' },
      test_units: { limit: '16', counted: '0', reserved: '0', held: '0' },
    })
    for (const width of mobile ? [messageViewport.width] : [1440, 820, 360]) {
      await page.setViewportSize({ width, height: messageViewport.height })
      await expect.poll(() => review.getByTestId('effect-full-content').textContent()).toBe(body)
      const approveButton = effects.getByRole('button', { name: 'Approve and run test action', exact: true })
      await approveButton.focus()
      await expect(approveButton).toBeFocused()
      expect(await review.evaluate(node => node.scrollWidth <= node.clientWidth + 1)).toBe(true)
      await expect(cost.getByText('Pricing is unavailable for this local test.')).toBeVisible()
      await expect(cost.getByText('278,528', { exact: true })).toBeVisible()
      await expect(amount(messageUnits, 'Maximum')).toHaveText('16')
      await expect(amount(cost, 'Test units protected for recovery')).toHaveText('8')
      expect(await cost.evaluate(node => node.scrollWidth <= node.clientWidth + 1)).toBe(true)
      await capture('h4-review-' + width, cost)
      await openEvaluationTool(page, 'Usage and limits')
      await expect(amount(totalTestUnits, 'Unspent and unheld recovery protection')).toHaveText('8')
      expect(await accounting.evaluate(node => node.scrollWidth <= node.clientWidth + 1)).toBe(true)
      await capture('h4-accounting-' + width, totalTestUnits)
      await openEvaluationTool(page, 'Test actions')
    }
    expect(effectPosts).toHaveLength(inspection.effects)
    expect(parentPosts).toHaveLength(inspection.parent)
    log('H4 pre-approval quote and parent accounting', { quote, inspection })
    await page.setViewportSize(messageViewport)
    log('N4-APR01/UI01 exact full review', { account: account.uid, workspace: ws, action: message.action, approval: message.approval })
    async function inspectReviewExpiry(saved: SchemaEffectDetail, body: string) {
      const parent = saved.responsibility_id
      const intent = saved.intent.intent_id
      const operation = saved.intent.operation
      const heading = review.getByRole('heading', { name: 'Exact action review', exact: true })
      const reason = review.getByText('The decision window for this saved review has ended.', { exact: true })
      const approve = effects.getByRole('button', { name: 'Approve and run test action', exact: true })
      const reject = effects.getByRole('button', { name: 'Reject exact action', exact: true })
      const renew = effects.getByRole('button', { name: 'Start a fresh review', exact: true })
      const original = page.url()
      const viewport = page.viewportSize()!
      const widths = mobile ? [viewport.width] : [1440, 820, 360]
      const before = { effect: effectPosts.length, parent: parentPosts.length }
      const receiverBefore = (await receiver()).operations.filter(item => item.account_id === account.uid)
      await page.getByRole('link', { name: 'Inbox', exact: true }).click()
      const inbox = page.getByRole('region', { name: 'Inbox', exact: true })
      const link = inbox.getByRole('link', { name: 'Review action', exact: true })
      await expect(link).toHaveCount(1)
      const destination = new URL((await link.getAttribute('href'))!, owned.origin)
      expect(Object.fromEntries(destination.searchParams)).toMatchObject({
        responsibility: parent, view: 'review', intent, action: saved.action!.action_id,
        approval: saved.approval!.approval_id, revision: String(saved.approval!.review_revision), dt_workspace: ws,
      })
      await link.focus()
      await expect(link).toBeFocused()
      await link.press('Enter')
      await expect(page).toHaveURL(destination.href)
      await expect.poll(() => review.getByTestId('effect-full-content').textContent()).toBe(body)
      await expect(approve).toBeEnabled()
      await expect(heading).toBeFocused()
      await expect(reason).toHaveCount(0)
      const savedDeadline = await fact('Exact review expires').textContent()
      expect(savedDeadline).toBeTruthy()
      await capture('inbox-live-' + operation, review)

      const marker = 'effects-review-expiry-cut'
      arm(marker, saved.approval!.approval_id)
      try {
        await expect(reason).toBeVisible()
        const wire = await read<SchemaEffectDetailWithReviewExpiry>(api,
          scoped(`responsibilities/${parent}/effects/${intent}`)
          + '&include_decision=true&include_review_expiry=true'
          + '&action_id=' + saved.action!.action_id + '&approval_id=' + saved.approval!.approval_id)
        expect(wire.decision_availability).toBe('review_expired')
        expect(wire.action).toEqual(saved.action)
        expect(wire.approval).toEqual({ ...saved.approval, review_context: null })
        expect(wire.attempt).toBeNull()
        await page.reload()
        await expect(page).toHaveURL(destination.href)
        await expect(reason).toBeVisible()
        await expect(heading).toBeFocused()

        async function checkInspection(surface: 'pin' | 'work') {
          for (const width of widths) {
            await page.setViewportSize({ width, height: viewport.height })
            await expect(reason).toHaveCount(1)
            await expect(reason).toBeVisible()
            await expect.poll(() => review.getByTestId('effect-full-content').textContent()).toBe(body)
            await expect(fact('Exact action digest')).toHaveText(saved.action!.digest)
            await expect(fact('Review ID')).toHaveText(saved.approval!.approval_id)
            await expect(fact('Exact review expires')).toHaveText(savedDeadline!)
            await expect(approve).toHaveCount(0)
            await expect(reject).toHaveCount(0)
            await expect(review.getByText('Approval permits this exact test action to run once through the guarded test receiver.', { exact: false })).toHaveCount(0)
            const keyboardTarget = surface === 'pin'
              ? page.getByRole('link', { name: 'Back to Inbox', exact: true }) : renew
            if (surface === 'pin') await expect(renew).toHaveCount(0)
            else await expect(renew).toBeEnabled()
            await keyboardTarget.focus()
            await expect(keyboardTarget).toBeFocused()
            expect(await page.evaluate(() => ({
              width: window.innerWidth,
              overflow: document.documentElement.scrollWidth > window.innerWidth + 1,
            }))).toEqual({ width, overflow: false })
            expect(await review.evaluate(node => node.scrollWidth <= node.clientWidth + 1)).toBe(true)
            await capture(`g1-${operation}-${surface}-${width}`, reason)
          }
        }
        await checkInspection('pin')
        const back = page.getByRole('link', { name: 'Back to Inbox', exact: true })
        await back.focus()
        await expect(back).toBeFocused()
        await back.press('Enter')
        await expect(inbox).toBeVisible()
        await page.goto(original)
        await openEvaluationTool(page, 'Test actions')
        await checkInspection('work')
        expect((await receiver()).operations.filter(item => item.account_id === account.uid)).toEqual(receiverBefore)
      } finally {
        unlinkSync(flag(marker))
        await page.setViewportSize(viewport)
      }
      await expect(approve).toBeEnabled()
      expect(effectPosts).toHaveLength(before.effect)
      expect(parentPosts).toHaveLength(before.parent)
      log('G1 native review expiry inspection', { operation, widths, savedDeadline,
        ...binding(saved), approval: saved.approval!.approval_id, setupPosts: before,
        inspectionEffectPosts: effectPosts.length - before.effect,
        inspectionParentPosts: parentPosts.length - before.parent })
    }
    await test.step('G1 pinned and direct saved message expiry', () => inspectReviewExpiry(message, body))
    arm('effects-scenario', 'lost_result')
    const approved = await effectClick('Approve and run test action')
    await expect(effects.getByText('The original test effect is unknown. No confirmation of success or failure is available.', { exact: true })).toBeVisible()
    await expect(effects.getByText('Usage remains uncertain and continues to count against limits.', { exact: true })).toBeVisible()
    await expect(effects.getByRole('button', { name: 'Approve and run test action', exact: true })).toHaveCount(0)
    await expect.poll(async () => (await receiver()).operations.filter(item => item.action_id === message.action!.action_id)).toEqual([
      expect.objectContaining({ action_id: message.action!.action_id, account_id: account.uid, invocations: 1, committed_effects: 1 }),
    ])
    const unknown = await detail(messageParent, messageIntent)
    expect(unknown.attempt).toMatchObject({ outcome: 'unknown', usage_state: 'unknown', stop_state: 'unknown', possible_invocations: 1 })
    const heldCost = (await readCost(messageParent, messageIntent)).work_cost
    expect(heldCost.attempt_id).toBe(unknown.attempt!.attempt_id)
    expect(heldCost.test_units.held).toBe('16')
    await expect(amount(messageUnits, 'Held, unconfirmed')).toHaveText('16')
    await openEvaluationTool(page, 'Usage and limits')
    await expect(amount(totalTestUnits, 'Uncertain')).toHaveText('16')
    await openEvaluationTool(page, 'Test actions')
    await capture('h4-held-test-message', cost)
    await capture('lost-completion-unknown', effects.getByRole('region', { name: 'Original test operation outcome', exact: true }))
    const before = await read<{ pid: number }>(api, '/api/evaluation-instance')
    const posts = effectPosts.length
    arm('restart-server')
    await expect.poll(() => existsSync(flag('restart-server')), { timeout: 90_000 }).toBe(false)
    const after = await read<{ pid: number }>(api, '/api/evaluation-instance')
    expect(after.pid).not.toBe(before.pid)
    await page.reload({ waitUntil: 'domcontentloaded' })
    await awaitActionAfterAccess(effects.getByRole('button', { name: 'Check original outcome', exact: true }))
    expect(effectPosts).toHaveLength(posts)
    const restarted = await detail(messageParent, messageIntent)
    expect(restarted.attempt).toEqual(unknown.attempt)
    expect((await readCost(messageParent, messageIntent)).work_cost).toEqual(heldCost)
    await page.getByRole('link', { name: 'Inbox', exact: true }).click()
    const inbox = page.getByRole('region', { name: 'Inbox', exact: true })
    await inbox.getByRole('button', { name: 'Needs a check', exact: true }).click()
    const originalRow = inbox.getByRole('listitem').filter({ hasText: 'Exact message · ' + info.project.name })
    const originalOperation = originalRow.getByRole('link', { name: 'View original operation', exact: true })
    await expect(originalRow.getByText('Outcome unknown', { exact: true })).toBeVisible()
    const savedHref = (await originalOperation.getAttribute('href'))!
    const savedQuery = new URL(savedHref, owned.origin).searchParams
    expect(savedQuery.get('attempt')).toBe(unknown.attempt!.attempt_id)
    expect(savedQuery.get('intent')).toBe(messageIntent)
    expect(savedQuery.get('dt_workspace')).toBe(ws)
    const startingViewport = page.viewportSize()!
    for (const width of mobile ? [startingViewport.width] : [1440, 820, 360]) {
      if (!mobile) await page.setViewportSize({ ...startingViewport, width })
      await expect(originalOperation).toHaveAttribute('href', savedHref)
      await expect(originalRow.getByText('Outcome unknown', { exact: true })).toBeVisible()
      expect(await originalRow.evaluate(element => element.scrollWidth <= element.clientWidth + 1)).toBe(true)
    }
    if (!mobile) await page.setViewportSize(startingViewport)
    await capture('durable-inbox-after-owner-restart', originalRow)
    await originalOperation.focus()
    await expect(originalOperation).toBeFocused()
    await originalOperation.press('Enter')
    await expect(effects.getByRole('button', { name: 'Check original outcome', exact: true })).toBeEnabled()
    await expect(effects.getByRole('button', { name: 'Prepare a test action', exact: true })).toHaveCount(0)
    expect(effectPosts).toHaveLength(posts)
    const checked = await effectClick('Check original outcome')
    await expect(effects.getByText('The original test effect is confirmed successful by the test receiver.', { exact: true })).toBeVisible()
    const confirmed = await detail(messageParent, messageIntent)
    expect(confirmed.attempt).toMatchObject({ attempt_id: unknown.attempt!.attempt_id, outcome: 'succeeded', observed_invocations: 1, committed_effects: 1 })
    expect(confirmed.lookups).toHaveLength(1)
    const settledCost = (await readCost(messageParent, messageIntent)).work_cost
    expect(settledCost).toMatchObject({
      attempt_id: heldCost.attempt_id, protected_recovery: '7',
      test_units: { counted: '1', held: '0', reserved: '0' },
    })
    expect(Number(settledCost.accounted_bytes.counted)).toBeGreaterThan(0)
    await expect(amount(messageUnits, 'Confirmed')).toHaveText('1')
    await expect(amount(messageUnits, 'Held, unconfirmed')).toHaveText('0')
    const combined = await read<SchemaCombinedAccountingView>(
      api, scoped(`responsibilities/${messageParent}/accounting`)
    )
    expect(combined.attribution.find(source => source.source === 'effect')?.units
      .find(unit => unit.unit === 'bytes')?.consumed).toBe(settledCost.accounted_bytes.counted)
    expect(combined.units.find(unit => unit.unit === 'fixture_units')?.recovery_remaining).toBe('7')
    log('H4 original usage and protected recovery settlement', { heldCost, settledCost })
    expect(await read(api, scoped(`responsibilities/${messageParent}/effect-commands/${approved.command_id}`))).toEqual(approved)
    expect(await read(api, scoped(`responsibilities/${messageParent}/effect-commands/${checked.command_id}`))).toEqual(checked)
    expect((await receiver()).operations.filter(item => item.action_id === message.action!.action_id)).toEqual([
      expect.objectContaining({ invocations: 1, committed_effects: 1 }),
    ])
    expect((await parentDetail(messageParent)).record.state).toBe('waiting')
    log('N4-REC01/CRASH01 original lookup without resend', { before, after, unknown: unknown.attempt, confirmed: confirmed.attempt, lookups: confirmed.lookups })
    await capture('original-confirmed', effects.getByRole('region', { name: 'Original test operation outcome', exact: true }))
    const refreshedInbox = page.waitForResponse(response => {
      const url = new URL(response.url())
      return url.pathname.endsWith('/inbox') && url.searchParams.get('filter') === 'reconciliation' &&
        response.request().method() === 'GET' && response.ok()
    })
    await page.getByRole('link', { name: 'Back to Inbox', exact: true }).click()
    await refreshedInbox
    await expect(originalOperation).toHaveCount(0)
    await page.locator('[data-feature-page]').getByRole('link', { name: 'Responsibilities', exact: true }).click()
    unlinkSync(flag('effects-scenario'))

    const documentParent = await admit('Versioned document · ' + info.project.name)
    ids.push(documentParent)
    const initialDocument = 'Initial complete replacement\n  世界'
    const docIntent = await prepare(initialDocument, 'document')
    const old = await detail(documentParent, docIntent)
    await currentText(fact('Expected document version'), '99', binding(old))
    const revisedBody = 'Revised complete replacement\n  exact 世界'
    expect(await prepare(revisedBody, 'document', true)).toBe(docIntent)
    const revised = await detail(documentParent, docIntent)
    expect(revised.intent.generation).toBe(2)
    expect(revised.action!.digest).not.toBe(old.action!.digest)
    await currentText(fact('Expected document version'), '98', binding(revised))
    await test.step('G1 pinned and direct saved document expiry', () => inspectReviewExpiry(revised, revisedBody))
    const stale = await api.post(scoped(`responsibilities/${documentParent}/effect-commands`), { data: {
      protocol_version: '1.0', command_id: randomUUID(), command: {
        operation: 'approve', intent_id: docIntent, action_id: old.action!.action_id, digest: old.action!.digest,
        approval_id: old.approval!.approval_id, review_revision: old.approval!.review_revision,
        review_context: old.approval!.review_context, expected_record_version: old.parent.record_version,
        expected_scope_version: old.parent.scope_version, expected_control_version: old.parent.control_version,
      },
    } })
    expect(stale.status()).toBe(409)
    const beforeHistory = effectPosts.length
    await effects.getByLabel('Action version history', { exact: true }).selectOption(old.action!.action_id)
    await historicalReadOnly()
    await expect.poll(() => review.getByTestId('effect-full-content').textContent()).toBe(initialDocument)
    await expect.poll(() => fact('Exact action digest').textContent()).toBe(old.action!.digest)
    await expect.poll(() => fact('Expected document version').textContent()).toBe('99')
    await expect.poll(() => fact('Review ID').textContent()).toBe(old.approval!.approval_id)
    await capture('historical-action-context', effects.getByText('Historical action and review — inspection only. Commands are unavailable here.', { exact: true }))
    await capture('historical-action-inspection')
    await returnToCurrent(revisedBody)
    await expect(effects.getByRole('button', { name: 'Approve and run test action', exact: true })).toBeEnabled()
    expect(effectPosts).toHaveLength(beforeHistory)
    await control('Pause tracking')
    await expect(effects.getByRole('button', { name: 'Approve and run test action', exact: true })).toBeDisabled()
    await control('Resume tracking')
    await effectClick('Start a fresh review')
    await expect(effects.getByRole('button', { name: 'Approve and run test action', exact: true })).toBeEnabled()
    const renewed = await detail(documentParent, docIntent)
    expect(renewed.approval!.review_revision).toBeGreaterThan(revised.approval!.review_revision)
    await effectClick('Approve and run test action')
    await expect(effects.getByText('The original test operation is recorded as failed.', { exact: true })).toBeVisible()
    const failed = await detail(documentParent, docIntent)
    expect(failed.attempt).toMatchObject({ outcome: 'failed', observed_invocations: 1, committed_effects: 0 })
    expect((await receiver()).operations.filter(item => item.action_id === renewed.action!.action_id)).toEqual([
      expect.objectContaining({ invocations: 1, committed_effects: 0 }),
    ])
    const beforeReviewHistory = effectPosts.length
    await effects.getByLabel('Review history', { exact: true }).selectOption(revised.approval!.approval_id)
    await historicalReadOnly()
    await expect.poll(() => fact('Review ID').textContent()).toBe(revised.approval!.approval_id)
    await expect.poll(() => review.getByTestId('effect-full-content').textContent()).toBe(revisedBody)
    await capture('historical-review-inspection')
    await returnToCurrent(revisedBody)
    expect(effectPosts).toHaveLength(beforeReviewHistory)
    log('N4-APR03/SEND02 document edits and controls invalidate review', { old: old.action, revised: revised.action,
      renewed: renewed.approval, staleStatus: stale.status(), failed: failed.attempt, historicalReadsDoNotPost: true })
    await capture('document-precondition-refused', effects.getByRole('region', { name: 'Original test operation outcome', exact: true }))

    const wrongWorkspaceCost = new URL(scoped(`responsibilities/${messageParent}/effects/${messageIntent}`), baseURL!)
    wrongWorkspaceCost.searchParams.set('dt_workspace', fixture.workspaces[1])
    wrongWorkspaceCost.searchParams.set('include_decision', 'true')
    wrongWorkspaceCost.searchParams.set('include_cost', 'true')
    const foreignWorkspace = await api.get(wrongWorkspaceCost.href, { maxRedirects: 0 })
    expect([403, 404]).toContain(foreignWorkspace.status())
    expect(await foreignWorkspace.text()).not.toContain('work_cost')
    const bob = await playwright.request.newContext({ baseURL })
    try {
      expect((await bob.post('/api/auth/login', { data: { username: fixture.bob.username, password: fixture.bob.password } })).status()).toBe(200)
      const historical = new URL(scoped(`responsibilities/${documentParent}/effects/${docIntent}`), baseURL!)
      historical.searchParams.set('action_id', old.action!.action_id)
      historical.searchParams.set('approval_id', old.approval!.approval_id)
      const deniedUrls = [`responsibilities/${messageParent}/effects`, `responsibilities/${messageParent}/effects/${messageIntent}`,
        `responsibilities/${messageParent}/effect-commands/${approved.command_id}`].map(scoped)
      const deniedCost = scoped(`responsibilities/${messageParent}/effects/${messageIntent}`)
        + '&include_decision=true&include_cost=true'
      for (const url of [...deniedUrls, deniedCost, historical.href]) {
        const response = await bob.get(url, { maxRedirects: 0 })
        expect([403, 404]).toContain(response.status())
        expect(await response.text()).not.toContain(messageParent)
        expect(await response.text()).not.toContain(documentParent)
      }
    } finally { await bob.dispose() }
    expect(effectPosts.filter(item => item.command.operation === 'approve')).toHaveLength(2)
    expect(effectPosts.filter(item => item.command.operation === 'lookup')).toHaveLength(1)
    const actual = (await receiver()).operations.filter(item => item.account_id === account.uid)
    expect(actual).toHaveLength(2)
    expect(actual.map(item => item.action_id).sort()).toEqual([message.action!.action_id, renewed.action!.action_id].sort())
    for (const id of ids) expect((await parentDetail(id)).record.state).toBe('waiting')
    const overflow = {
      document: await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1),
      effects: await effects.evaluate(node => node.scrollWidth > node.clientWidth + 1),
      review: await review.evaluate(node => node.scrollWidth > node.clientWidth + 1),
    }
    expect(overflow).toEqual({ document: false, effects: false, review: false })
    expect(forbidden).toEqual([])
    log('N4-APR01/02/SEC01/UI01 final mapped oracles', { project: info.project.name, nativeAccount: account.uid,
      effectOperations: effectPosts.map(item => item.command.operation), parentOperations: parentPosts.map(item => item.command.operation),
      receiver: actual, forbidden, overflow })
  } finally {
    readObservers.delete(api)
    writeFileSync(info.outputPath('read-network.json'), JSON.stringify(readNetwork, null, 2))
    if (existsSync(flag('effects-scenario'))) unlinkSync(flag('effects-scenario'))
    if (existsSync(flag('effects-review-expiry-cut'))) unlinkSync(flag('effects-review-expiry-cut'))
    await network.detach()
  }
})
