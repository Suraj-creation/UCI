import { expect as baseExpect, type Page, type WebSocketRoute } from '@playwright/test'
import { randomUUID } from 'node:crypto'
import { existsSync, readFileSync, writeFileSync } from 'node:fs'
import path from 'node:path'
import { DatabaseSync } from 'node:sqlite'

const expect = baseExpect.configure({ timeout: 20000 })
type Worker = 'worker-a' | 'worker-b' | 'worker-c' | 'worker-d'
type Config = {
  home: string
  otherWorkspace: string
  workers: Record<Worker, { url: string; id: string }>
}
type Frame = {
  type: string
  turn_id?: string
  session_id?: string
  seq?: number
  after_seq?: number
  command_type?: string
  command_id?: string
  accepted?: boolean
  status?: string
  owner_id?: string
}
type Turn = {
  id: string
  session_id: string
  status: string
  owner_id: string
  retryable: number
  failure_code: string
}
type Trace = {
  direction: 'command' | 'event'
  worker: Worker
  frame: Frame
  observedWorkspace?: string
}

/** Routes only this page's turn socket. Every response comes from the native worker. */
export class WorkerRelay {
  readonly config: Config
  readonly scenarioId = randomUUID().replaceAll('-', '')
  readonly trace: Trace[] = []
  readonly legacyRequests: string[] = []
  private sockets = new Set<WebSocket>()
  private primary?: WebSocketRoute
  private browserURL?: URL
  private cancelBarrier?: Promise<void>
  destination: Worker = 'worker-a'

  constructor() {
    this.config = JSON.parse(readFileSync(process.env.DEEPTUTOR_MULTI_WORKER_CONFIG!, 'utf8'))
    if (!existsSync(path.join(this.config.home, '.multiworker-fixture')))
      throw Error('Missing fixture marker')
    for (const worker of Object.values(this.config.workers)) {
      if (new URL(worker.url).hostname !== '127.0.0.1') throw Error('Expected loopback fixture')
    }
  }

  private connect(worker: Worker, target: URL) {
    const url = new URL(target.pathname + target.search, this.config.workers[worker].url)
    url.protocol = 'ws:'
    const socket = new WebSocket(url)
    this.sockets.add(socket)
    socket.addEventListener('error', () => {})
    socket.addEventListener('close', () => this.sockets.delete(socket))
    return socket
  }

  async install(page: Page) {
    await page.addInitScript(key => {
      const observed = new WeakSet<WebSocket>()
      const add = EventTarget.prototype.addEventListener
      EventTarget.prototype.addEventListener = function (type, listener, options) {
        if (
          type === 'message' &&
          this instanceof WebSocket &&
          new URL(this.url).pathname === '/ws' &&
          !observed.has(this)
        ) {
          observed.add(this)
          add.call(this, 'message', event => {
            const frame = JSON.parse((event as MessageEvent<string>).data)
            if (!frame.turn_id || !Number.isInteger(frame.seq)) return
            const received = JSON.parse(sessionStorage.getItem(key) || '{}')
            const sequences = received[frame.turn_id] ?? []
            sequences.push(frame.seq)
            received[frame.turn_id] = sequences
            sessionStorage.setItem(key, JSON.stringify(received))
          })
        }
        return add.call(this, type, listener, options)
      }
    }, 'test-received-' + this.scenarioId)
    page.on('request', request => {
      if (/^\/api\/chat(?:\/|$)/.test(new URL(request.url()).pathname))
        this.legacyRequests.push(request.url())
    })
    await page.routeWebSocket(
      url => url.pathname === '/ws',
      route => {
        const first = this.destination
        const target = new URL(route.url())
        this.browserURL = target
        this.primary = route
        const upstreams = new Map<Worker, WebSocket>()
        const socketFor = (worker: Worker) => {
          const existing = upstreams.get(worker)
          if (existing) return existing
          const socket = this.connect(worker, target)
          upstreams.set(worker, socket)
          socket.onmessage = event => {
            const frame = JSON.parse(String(event.data)) as Frame
            this.trace.push({ direction: 'event', worker, frame })
            route.send(String(event.data))
          }
          if (worker === first) socket.addEventListener('close', () => route.close({ code: 1012 }))
          return socket
        }
        socketFor(first)
        route.onMessage(async raw => {
          const frame = JSON.parse(raw.toString()) as Frame
          const worker =
            frame.type === 'cancel_turn'
              ? 'worker-c'
              : frame.type === 'submit_user_reply'
                ? 'worker-d'
                : first
          const socket = socketFor(worker)
          this.trace.push({ direction: 'command', worker, frame })
          if (frame.type === 'cancel_turn' && this.cancelBarrier) await this.cancelBarrier
          const send = () => socket.send(raw.toString())
          if (socket.readyState === WebSocket.OPEN) send()
          else socket.addEventListener('open', send, { once: true })
        })
        route.onClose(() => {
          for (const socket of upstreams.values()) socket.close()
          if (this.primary === route) this.primary = undefined
        })
      }
    )
  }

  prompt(scenario: string) {
    return `Please explain the study. [[multiworker:${this.scenarioId}:${scenario}]]`
  }

  async disconnect() {
    if (!this.primary) throw Error('No browser socket to disconnect')
    this.destination = 'worker-b'
    await this.primary.close({ code: 1012, reason: 'Fixture reconnect' })
  }

  release() {
    writeFileSync(path.join(this.config.home, this.scenarioId + '.release'), '')
  }

  holdCancellation(): () => void {
    let release!: () => void
    this.cancelBarrier = new Promise<void>(resolve => {
      release = resolve
    })
    return release
  }

  stopOwner() {
    this.destination = 'worker-b'
    writeFileSync(path.join(this.config.home, 'stop-owner'), '')
  }

  private query<T>(sql: string, id: string): T[] {
    const db = new DatabaseSync(path.join(this.config.home, 'data/user/chat_history.db'), {
      readOnly: true,
    })
    try {
      db.exec('PRAGMA busy_timeout = 3000')
      return db.prepare(sql).all(id) as T[]
    } finally {
      db.close()
    }
  }

  turn(id: string) {
    return this.query<Turn>(
      'SELECT id, session_id, status, owner_id, retryable, failure_code FROM turns WHERE id=?',
      id
    )[0]
  }

  storedSequences(id: string) {
    return this.query<{ seq: number }>(
      'SELECT seq FROM turn_events WHERE turn_id=? ORDER BY seq',
      id
    ).map(row => row.seq)
  }

  turnIds() {
    return [
      ...new Set(
        this.trace
          .filter(t => t.direction === 'event' && t.frame.seq && t.frame.turn_id)
          .map(t => t.frame.turn_id!)
      ),
    ]
  }

  async firstTurn() {
    await expect.poll(() => this.turnIds().length).toBeGreaterThan(0)
    const id = this.turnIds()[0]
    expect(this.turn(id).owner_id).toBe(this.config.workers['worker-a'].id)
    return id
  }

  receivedSequences(page: Page): Promise<Record<string, number[]>> {
    return page.evaluate(
      key => JSON.parse(sessionStorage.getItem(key) || '{}'),
      'test-received-' + this.scenarioId
    )
  }

  async requireCompleteReplay(page: Page, id: string) {
    await expect.poll(() => this.turn(id).status).toBe('completed')
    await expect
      .poll(async () => {
        const stored = this.storedSequences(id)
        const delivered = (await this.receivedSequences(page))[id] ?? []
        return (
          stored.length > 1 &&
          stored.every((seq, i) => seq === i + 1) &&
          JSON.stringify(stored) === JSON.stringify(delivered)
        )
      })
      .toBe(true)
  }

  async observe(session: string, scope?: string) {
    if (!this.browserURL) throw Error('No browser turn socket')
    const target = new URL(this.browserURL)
    if (scope !== undefined) {
      target.searchParams.set('dt_workspace', scope)
      target.searchParams.set('expected_workspace', scope)
      target.searchParams.set('expected_principal', 'single-user')
    }
    const socket = this.connect('worker-d', target)
    return new Promise<Frame>((resolve, reject) => {
      const timer = setTimeout(() => {
        socket.close()
        reject(Error('Observer timed out'))
      }, 10000)
      socket.onopen = () => {
        const frame = { type: 'check_active_turn', protocol_version: '2.0', session_id: session }
        this.trace.push({
          direction: 'command',
          worker: 'worker-d',
          observedWorkspace: scope ?? '',
          frame,
        })
        socket.send(JSON.stringify(frame))
      }
      socket.onmessage = event => {
        const frame = JSON.parse(String(event.data)) as Frame
        if (frame.type !== 'active_turn_info') return
        this.trace.push({
          direction: 'event',
          worker: 'worker-d',
          observedWorkspace: scope ?? '',
          frame,
        })
        clearTimeout(timer)
        socket.close()
        resolve(frame)
      }
      socket.onclose = () => {
        clearTimeout(timer)
        reject(Error('Observer closed before its reply'))
      }
    })
  }

  close() {
    for (const socket of this.sockets) socket.close()
  }
}
