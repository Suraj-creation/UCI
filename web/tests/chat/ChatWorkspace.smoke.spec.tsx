import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { useLayoutEffect, useState } from 'react'

import { initI18n } from '@/i18n/init'
import type { ChatState, MessageItem } from '@/features/chat/ChatStateAdapter'
import type { StreamEvent } from '@/features/chat/model/protocol'
import { buildVisiblePath } from '@/lib/message-branches'
import { updateRecoveryPrincipal } from '@/lib/recovery-principal'

initI18n('en')

/**
 * Smoke coverage for the chat home surface (DT-21 top-15 gap #2).
 *
 * The page has never been imported by any vitest file, so its streaming
 * state machine and the submission-failure banner had no regression
 * protection. These tests mount the real ChatWorkspace with the
 * ChatStateAdapter mocked at its boundary: state transitions are injected
 * the way the adapter's provider would deliver them (rerender with the
 * next state), while heavy leaf surfaces (composer, message list,
 * pickers via next/dynamic) stay as capturing stubs so the file under
 * test is ChatWorkspace's own wiring.
 */

const fixture = vi.hoisted(() => ({
  adapter: {
    state: null as unknown as ChatState,
    setTools: vi.fn(),
    setCapability: vi.fn(),
    configureSession: vi.fn(),
    setKBs: vi.fn(),
    setLLMSelection: vi.fn(),
    setPersonaSelection: vi.fn(),
    setResourceSelection: vi.fn(),
    setReplyLanguageOverride: vi.fn(() => Promise.resolve()),
    sendMessage: vi.fn(),
    cancelStreamingTurn: vi.fn(),
    submitUserReply: vi.fn(async () => true),
    regenerateLastMessage: vi.fn(),
    resendLastMessage: vi.fn(),
    deleteTurn: vi.fn(),
    editMessage: vi.fn(),
    switchBranch: vi.fn(),
    restoreBranchView: vi.fn((_sessionId: string, branches: Record<string, number>) => {
      fixture.adapter.state = { ...fixture.adapter.state, selectedBranches: branches }
    }),
    newSession: vi.fn(() => 'draft:general'),
    loadSession: vi.fn(async () => []),
    showCachedSession: vi.fn(() => false),
    selectedSessionKey: undefined as string | undefined,
    registerCompanionRouteReady: vi.fn(() => () => {}),
    loadMessageTrace: vi.fn(async () => undefined),
    releaseMessageTrace: vi.fn(),
    renameSessionTitle: vi.fn(async () => undefined),
    setCourseId: vi.fn(),
  },
  routeSessionId: null as string | null,
  /** The page's query string, as `useSearchParams` reports it. */
  search: '',
  /** Render only the branch path the learner sees, as the real transcript does. */
  branchView: false,
  /** The private-review availability for this learner; null means unavailable. */
  reviewScope: null as { principal: string; workspace: string; canPrepare: boolean; researchEnabled?: boolean } | null,
  transcriptGate: null as Promise<void> | null,
  router: { push: vi.fn(), replace: vi.fn() },
  composerProps: null as Record<string, unknown> | null,
  listProps: null as {
    messages: MessageItem[]
    isStreaming: boolean
    canResendLastTurn: boolean
    onFindResearch?: (messageId: number) => void
  } | null,
  setActiveSessionId: vi.fn(),
}))

vi.mock('@/features/chat/ChatStateAdapter', () => ({
  useChatStateAdapter: () => fixture.adapter,
}))

vi.mock('@/features/chat/controllers/useChatRouteSession', () => ({
  useChatRouteSession: () => ({
    sessionId: fixture.routeSessionId,
    router: fixture.router,
  }),
}))

vi.mock('next/navigation', async importOriginal => {
  const actual = await importOriginal<typeof import('next/navigation')>()
  return {
    ...actual,
    useSearchParams: () => new URLSearchParams(fixture.search),
  }
})

vi.mock('@/features/study-review/useStudyReview', async importOriginal => ({
  ...await importOriginal<typeof import('@/features/study-review/useStudyReview')>(),
  useStudyReviewAvailability: () => fixture.reviewScope,
}))

vi.mock('next/dynamic', async () => {
  const { createElement, lazy, Suspense } = await import('react')
  return { default: (loader: () => Promise<unknown>) => {
    // Exercise the deferred transcript and lesson controls with heavy pickers stubbed.
    if (!/ChatMessageList|InteractiveLessonControls|QuietLessonPlayer|ChatResearchConnection/.test(String(loader))) return () => null
    // Named loaders resolve to the component; default-export loaders resolve to its module, as next/dynamic accepts.
    const Loaded = lazy(async () => {
      const loaded = await loader() as React.ComponentType<object> | { default: React.ComponentType<object> }
      return { default: 'default' in loaded ? loaded.default : loaded }
    })
    return (props: object) => createElement(Suspense, { fallback: null }, createElement(Loaded, props))
  } }
})

vi.mock('@/features/capabilities/useCapabilityCatalog', () => ({
  useCapabilityCatalog: () => ({
    capabilities: [
      {
        value: '',
        label: 'Chat',
        description: '',
        allowedTools: ['web_search', 'reason'],
        defaultTools: [],
      },
    ],
    visibleCapabilities: [{ value: '', label: 'Chat', description: '', allowedTools: [] }],
    isLoading: false,
  }),
}))

vi.mock('@/context/AppShellContext', () => ({
  useAppShell: () => ({
    setActiveSessionId: fixture.setActiveSessionId,
    language: 'en',
  }),
}))

vi.mock('@/hooks/useChatWorkspaces', () => ({
  useChatWorkspaces: () => ({ workspaces: [], error: '' }),
}))

vi.mock('@/hooks/useWorkspaceBinding', () => ({
  useWorkspaceBinding: () => ({
    selectWorkspace: vi.fn(),
    error: '',
    pending: false,
  }),
}))

vi.mock('@/hooks/useComposerResources', () => ({
  useComposerResources: () => ({ skills: [], mcp: [] }),
}))

vi.mock('@/hooks/useLLMOptions', () => ({
  useLLMOptions: () => ({
    options: [],
    activeDefault: null,
    loading: false,
    error: '',
    refresh: vi.fn(),
  }),
}))

vi.mock('@/hooks/useContextBudget', () => ({
  useContextBudget: () => null,
}))

vi.mock('@/lib/courses-api', () => ({
  listCourses: vi.fn(async () => []),
}))

vi.mock('@/lib/session-api', () => ({
  fetchSessionAskHint: vi.fn(async () => ''),
  getLessonCapabilities: vi.fn(async () => ({
    explorations: false, reader: false, generation: false, grounded_exploration_anchors: false,
  })),
  updateSessionOrganization: vi.fn(async () => ({})),
}))

vi.mock('@/features/knowledge/api/catalog', () => ({
  listKnowledgeBases: vi.fn(async () => []),
}))

vi.mock('@/lib/subagents-api', () => ({
  getSubagentSettings: vi.fn(async () => ({ consult_budget: 3 })),
}))

vi.mock('@/lib/tools-settings', () => ({
  getEnabledOptionalTools: vi.fn(async () => []),
  invalidateEnabledOptionalToolsCache: vi.fn(),
}))

vi.mock('@/lib/notifications', () => ({
  notify: vi.fn(),
}))

vi.mock('@/lib/chat-export', () => ({
  downloadChatMarkdown: vi.fn(),
}))

vi.mock('@/components/chat/home/ChatComposer', () => ({
  default: (
    props: Record<string, unknown> & {
      isStreaming?: boolean
      onSend?: (content: string) => void
    }
  ) => {
    fixture.composerProps = props
    return (
      <div data-testid="composer" data-streaming={props.isStreaming ? 'true' : 'false'}>
        <button type="button" onClick={() => props.onSend?.('Explain photosynthesis')}>
          Send
        </button>
      </div>
    )
  },
}))

vi.mock('@/features/chat/messages/ChatMessageList', () => ({
  ChatMessageList: (props: {
    messages: MessageItem[]
    isStreaming: boolean
    canResendLastTurn: boolean
    selectedBranches?: Record<string, number>
    onFindResearch?: (messageId: number) => void
  }) => {
    if (fixture.transcriptGate) throw fixture.transcriptGate
    fixture.listProps = props
    const shown = fixture.branchView ? buildVisiblePath(props.messages, props.selectedBranches).messages : props.messages
    return (
      <div data-testid="message-list" data-streaming={props.isStreaming ? 'true' : 'false'}>
        {shown.map((message, index) => (
          <div key={message.id ?? index} data-role={message.role} data-chat-message-id={message.id}>
            {message.content}
          </div>
        ))}
      </div>
    )
  },
}))

vi.mock('@/components/chat/home/StarterSuggestions', () => ({
  default: () => <div data-testid="starter-suggestions" />,
}))

vi.mock('@/components/chat/home/TurnNavigator', () => ({
  TurnNavigator: ({ entries }: { entries: unknown[] }) => <output data-testid="turn-count">{entries.length}</output>,
}))

vi.mock('@/components/chat/preview/FilePreviewDrawer', () => ({
  default: () => null,
}))

vi.mock('@/components/watching/WatchingWorkspace', () => ({
  WatchingSessionBridge: () => null,
  WatchingSurface: () => null,
}))

vi.mock('@/components/watching/WatchingPane', () => ({
  WatchingPane: () => null,
  WATCHING_ASK_EVENT: 'dt:watching-ask',
}))

const { default: ChatWorkspace } = await import('@/features/chat/components/ChatWorkspace')

function emptyChatState(): ChatState {
  return {
    sessionKey: 'draft:general',
    sessionId: null,
    sessionTitle: '',
    enabledTools: [],
    activeCapability: '',
    workspaceMode: null,
    knowledgeBases: [],
    llmSelection: null,
    masteryPathId: null,
    masterySessionMode: null,
    workspaceId: null,
    courseId: '',
    personaSelection: '',
    resourceSelection: { skills: [], mcp: [] },
    messages: [],
    isStreaming: false,
    currentStage: '',
    language: 'en',
    replyLanguageOverride: null,
    selectedBranches: {},
    lastTurnFailed: false,
    submissionFailed: false,
    submissionNeedsReview: false,
    submissionNotSaved: false,
  }
}

function streamEvent(
  type: StreamEvent['type'],
  content: string,
  extra: Partial<StreamEvent> = {}
): StreamEvent {
  return {
    type,
    source: 'chat',
    stage: 'responding',
    content,
    timestamp: Date.now() / 1000,
    ...extra,
  } as StreamEvent
}

function renderWorkspace() {
  return render(<ChatWorkspace />)
}

/** Move the mocked adapter to its next state the way its provider would. */
function applyState(patch: Partial<ChatState>) {
  fixture.adapter.state = { ...fixture.adapter.state, ...patch }
}

describe('ChatWorkspace smoke', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    fixture.router.replace.mockReset()
    updateRecoveryPrincipal(null)
    window.history.replaceState(null, '', '/chat')
    fixture.routeSessionId = null
    fixture.search = ''
    fixture.branchView = false
    fixture.reviewScope = null
    fixture.composerProps = null
    fixture.listProps = null
    fixture.adapter.state = emptyChatState()
    fixture.adapter.selectedSessionKey = undefined
  })

  it('recovers lesson controls after a failed startup check without starting a lesson', async () => {
    const { getLessonCapabilities } = await import('@/lib/session-api')
    vi.mocked(getLessonCapabilities).mockRejectedValueOnce(new TypeError('offline')).mockResolvedValue({
      explorations: true, reader: true, generation: true, grounded_exploration_anchors: true,
      explainer: true, quiet: true, atomic_retirement: true, guarded_admission: true,
      checkpoint_cas: true, explanation_narration: true, strict_narration: true,
    })
    const view = renderWorkspace()
    await act(async () => {})
    expect(fixture.composerProps?.onSendQuietLesson).toBeUndefined()
    fireEvent(window, new Event('online'))
    await waitFor(() => expect(fixture.composerProps?.onSendQuietLesson).toBeTypeOf('function'))
    expect(fixture.adapter.sendMessage).not.toHaveBeenCalled()
    view.unmount()
  })

  it('aligns a cold saved session when the deferred transcript commits', async () => {
    fixture.routeSessionId = 'saved'
    window.history.replaceState(null, '', '/chat/saved')
    applyState({ sessionKey: 'saved', sessionId: 'saved',
      messages: [{ id: 1, role: 'user', content: 'Saved question' }] })
    let release!: () => void
    fixture.transcriptGate = new Promise(resolve => { release = resolve })
    // Drain the old load-time frames while only the placeholder has a height.
    const frames: FrameRequestCallback[] = []
    const raf = vi.spyOn(window, 'requestAnimationFrame').mockImplementation(callback => frames.push(callback))
    const view = renderWorkspace()
    try {
      await act(async () => {})
      const root = view.container.querySelector<HTMLElement>('[data-chat-scroll-root]')!
      let top = 0
      Object.defineProperties(root, {
        clientHeight: { value: 200 },
        scrollHeight: { get: () => root.querySelector('[data-testid="message-list"]') ? 1200 : 200 },
        scrollTop: { get: () => top, set: (value: number) => { top = Math.min(value, root.scrollHeight - root.clientHeight) } },
      })
      act(() => { while (frames.length) frames.shift()!(performance.now()) })
      expect(screen.queryByTestId('message-list')).toBeNull()
      expect(screen.getByTestId('turn-count')).toHaveTextContent('0')
      await act(async () => { fixture.transcriptGate = null; release() })
      expect(within(screen.getByTestId('message-list')).getByText('Saved question')).toBeInTheDocument()
      expect(screen.getByTestId('turn-count')).toHaveTextContent('1')
      expect(root.scrollTop).toBe(1000)
      fireEvent.wheel(root, { deltaY: -50 })
      root.scrollTop = 300
      act(() => { while (frames.length) frames.shift()!(performance.now()) })
      expect(root.scrollTop).toBe(300)
    } finally {
      fixture.transcriptGate = null
      view.unmount()
      raf.mockRestore()
    }
  })

  it('renders the empty draft home and bootstraps a new session', async () => {
    const view = renderWorkspace()

    // The draft session is created once on mount (no session id in the URL).
    await waitFor(() => expect(fixture.adapter.newSession).toHaveBeenCalledTimes(1))
    expect(fixture.adapter.newSession).toHaveBeenCalledWith({
      workspaceId: null,
    })

    // Empty home: greeting heading, starter suggestions, idle composer.
    const heading = screen.getByRole('heading', { level: 1 })
    expect(heading.textContent).toMatch(
      /What would you like to learn|Good morning|Good afternoon|Good evening|It's late|Morning —|Afternoon —|Evening —|Burning the midnight/
    )
    expect(screen.getByTestId('starter-suggestions')).toBeInTheDocument()
    expect(screen.getByTestId('composer')).toHaveAttribute('data-streaming', 'false')
    expect(screen.queryByTestId('message-list')).toBeNull()

    // Header affordances exist; export actions stay disabled with no turns.
    expect(screen.getByRole('button', { name: 'Download Markdown' })).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Save to Notebook' })).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Activity' })).toBeEnabled()

    // The active session is published to the app shell for the sidebar.
    expect(fixture.setActiveSessionId).toHaveBeenCalledWith(null)

    // A first send goes through the adapter's sendMessage.
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Send' }))
    })
    expect(fixture.adapter.sendMessage).toHaveBeenCalledWith(
      'Explain photosynthesis',
      [],
      expect.objectContaining({ _course_id: '' }),
      [],
      [],
      expect.anything(),
      [],
      undefined,
      []
    )
    view.unmount()
  })

  it('offers Interactive in Home, sends its actual mode, and leaves listening off until explicitly enabled', async () => {
    const { getLessonCapabilities } = await import('@/lib/session-api')
    vi.mocked(getLessonCapabilities).mockResolvedValue({
      explorations: true, reader: true, generation: true, grounded_exploration_anchors: true,
      explainer: true, quiet: true, interactive: true, atomic_retirement: true, guarded_admission: true,
      checkpoint_cas: true, explanation_narration: true, strict_narration: true,
    })
    updateRecoveryPrincipal({ enabled: false, authenticated: false })
    const view = renderWorkspace()
    await waitFor(() => expect(fixture.composerProps?.onSendInteractiveLesson).toBeTypeOf('function'))
    expect(fixture.composerProps?.showLearningModes).toBe(true)
    await act(async () => {
      await (fixture.composerProps?.onSendInteractiveLesson as (text: string) => Promise<unknown>)('Teach me fractions')
    })
    expect(fixture.adapter.sendMessage.mock.calls.at(-1)?.[5]).toMatchObject({ lessonStart: true, learningMode: 'interactive' })
    // The lesson player loads on demand (next/dynamic), so wait for it.
    expect(await screen.findByRole('group', { name: 'Interactive lesson' })).toBeInTheDocument()
    expect(await screen.findByText('Microphone off')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Enable listening' })).toBeDisabled()
    expect(fixture.composerProps?.quietMode).toBe(true)
    view.unmount()
  })

  it('cancels an initial Interactive start if the learner changes mode during fresh authorization', async () => {
    const { getLessonCapabilities } = await import('@/lib/session-api')
    const caps = { explorations: true, reader: true, generation: true, grounded_exploration_anchors: true,
      explainer: true, quiet: true, interactive: true, atomic_retirement: true, guarded_admission: true,
      checkpoint_cas: true, explanation_narration: true, strict_narration: true }
    vi.mocked(getLessonCapabilities).mockResolvedValue(caps)
    updateRecoveryPrincipal({ enabled: false, authenticated: false })
    const view = renderWorkspace()
    await waitFor(() => expect(fixture.composerProps?.onSendInteractiveLesson).toBeTypeOf('function'))
    let resolve!: (value: typeof caps) => void
    vi.mocked(getLessonCapabilities).mockImplementationOnce(() => new Promise(yes => { resolve = yes }))
    let starting!: Promise<unknown>
    await act(async () => { starting = (fixture.composerProps?.onSendInteractiveLesson as (text: string) => Promise<unknown>)('Fractions') })
    act(() => { (fixture.composerProps?.onLearningModeChange as () => void)() })
    await act(async () => { resolve(caps); await starting })
    expect(fixture.adapter.sendMessage).not.toHaveBeenCalled()
    expect(screen.queryByRole('group', { name: 'Interactive lesson' })).toBeNull()
    view.unmount()
  })

  it('walks the streaming turn: sent → streaming → done', async () => {
    const view = renderWorkspace()
    await waitFor(() => expect(fixture.adapter.newSession).toHaveBeenCalled())

    // The adapter applies the optimistic user row once the turn starts.
    applyState({
      sessionId: 's-1',
      isStreaming: true,
      messages: [
        { id: 1, role: 'user', content: 'Explain photosynthesis' },
        { id: 2, role: 'assistant', content: '', events: [] },
      ],
    })
    view.rerender(<ChatWorkspace />)

    expect(await screen.findByTestId('message-list')).toHaveAttribute('data-streaming', 'true')
    expect(
      within(screen.getByTestId('message-list')).getByText('Explain photosynthesis')
    ).toBeInTheDocument()
    expect(screen.getByTestId('composer')).toHaveAttribute('data-streaming', 'true')

    // Stream deltas land on the assistant row's event log.
    applyState({
      messages: [
        { id: 1, role: 'user', content: 'Explain photosynthesis' },
        {
          id: 2,
          role: 'assistant',
          content: 'Plants convert',
          events: [streamEvent('content', 'Plants convert')],
        },
      ],
    })
    view.rerender(<ChatWorkspace />)
    expect(
      within(screen.getByTestId('message-list')).getByText('Plants convert')
    ).toBeInTheDocument()
    expect(fixture.listProps?.messages[1].events).toHaveLength(1)

    // The turn settles: streaming flags drop on both surfaces.
    applyState({
      isStreaming: false,
      messages: [
        { id: 1, role: 'user', content: 'Explain photosynthesis' },
        {
          id: 2,
          role: 'assistant',
          content: 'Plants convert sunlight into sugar.',
          events: [
            streamEvent('content', 'Plants convert'),
            streamEvent('done', '', { metadata: { status: 'completed' } }),
          ],
        },
      ],
    })
    view.rerender(<ChatWorkspace />)
    expect(screen.getByTestId('message-list')).toHaveAttribute('data-streaming', 'false')
    expect(screen.getByTestId('composer')).toHaveAttribute('data-streaming', 'false')
    // No error banner while the turn is healthy.
    expect(screen.queryByRole('alert')).toBeNull()
    view.unmount()
  })

  it('keeps the live Quiet owner when its first server session is named, but stays silent after a remount', async () => {
    const { getLessonCapabilities } = await import('@/lib/session-api')
    vi.mocked(getLessonCapabilities).mockResolvedValue({
      explorations: true, reader: true, generation: true, grounded_exploration_anchors: true,
      explainer: true, quiet: true, atomic_retirement: true, guarded_admission: true,
      checkpoint_cas: true, explanation_narration: true, strict_narration: true,
    })
    updateRecoveryPrincipal({ enabled: false, authenticated: false })
    let navigate!: () => void
    function PageRoute() {
      const [route, setRoute] = useState(0)
      useLayoutEffect(() => { navigate = () => setRoute(value => value + 1) }, [])
      return <ChatWorkspace key={route} />
    }
    fixture.router.replace.mockImplementation((url: string) => {
      window.history.replaceState(null, '', url)
      fixture.routeSessionId = decodeURIComponent(new URL(url, window.location.origin).pathname.split('/')[2] || '') || null
      navigate()
    })
    const view = render(<PageRoute />)
    await waitFor(() => expect(fixture.composerProps?.onSendQuietLesson).toBeTypeOf('function'))
    await act(async () => {
      await (fixture.composerProps?.onSendQuietLesson as (content: string) => Promise<unknown>)('Teach me TCP')
    })
    const liveOwner = await screen.findByRole('group', { name: 'Quiet lesson' })
    expect(liveOwner.compareDocumentPosition(screen.getByTestId('composer')) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
    expect(screen.getByTestId('composer')).not.toContainElement(liveOwner)
    const intent = fixture.adapter.sendMessage.mock.calls.at(-1)?.[5]?.explanationIntent
    expect(intent).toMatchObject({ experience_id: expect.any(String), intent_id: expect.any(String) })
    applyState({ sessionKey: 'quiet-session', sessionId: 'quiet-session', isStreaming: true,
      messages: [{ id: -1, role: 'user', content: 'Teach me TCP', requestSnapshot: {
        learningMode: 'quiet', explanationIntent: intent,
      } as MessageItem['requestSnapshot'] }] })
    await act(async () => { view.rerender(<PageRoute />) })
    expect(window.location.pathname).toBe('/chat/quiet-session')
    expect(screen.getByRole('group', { name: 'Quiet lesson' })).toBe(liveOwner)
    expect(liveOwner.compareDocumentPosition(await screen.findByTestId('message-list')) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
    expect(screen.getByTestId('message-list')).not.toContainElement(liveOwner)
    expect(fixture.composerProps?.quietMode).toBe(true)

    view.unmount()
    fixture.routeSessionId = 'quiet-session'
    render(<PageRoute />)
    await act(async () => {})
    expect(screen.queryByRole('group', { name: 'Quiet lesson' })).toBeNull()
    expect(fixture.composerProps?.quietMode).toBe(false)
  })

  it('shows the submission-failure banner and resends from it', async () => {
    const view = renderWorkspace()
    await waitFor(() => expect(fixture.adapter.newSession).toHaveBeenCalled())

    applyState({
      sessionId: 's-1',
      submissionFailed: true,
      lastTurnFailed: true,
      messages: [
        { id: 1, role: 'user', content: 'Explain photosynthesis' },
        {
          id: 2,
          role: 'user',
          content: 'Hello offline',
          failedSubmission: true,
        },
      ],
    })
    view.rerender(<ChatWorkspace />)

    const banner = screen.getByRole('alert')
    expect(banner).toHaveAttribute('data-submission-error', 'true')
    expect(banner).toHaveTextContent(
      "Couldn't reach the server. Please check your connection and retry."
    )
    // The unsent row renders as part of the transcript, marked by its flag.
    await waitFor(() => expect(fixture.listProps?.messages.at(-1)?.failedSubmission).toBe(true))

    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Resend' }))
    })
    expect(fixture.adapter.resendLastMessage).toHaveBeenCalledTimes(1)

    // The degraded variant (recovered text, lost context) explains itself
    // and offers no resend that would drop the missing context.
    applyState({ submissionNeedsReview: true })
    view.rerender(<ChatWorkspace />)
    expect(screen.getByRole('alert')).toHaveTextContent(
      'Message text was saved, but its attachments or settings could not be restored. Copy it and send again.'
    )
    expect(screen.queryByRole('button', { name: 'Resend' })).toBeNull()
    view.unmount()
  })

  it('surfaces a retryable failure when the URL session cannot be loaded', async () => {
    fixture.routeSessionId = 's-404'
    fixture.adapter.loadSession.mockRejectedValue(new Error('gone'))
    const view = renderWorkspace()

    // Loading overlay first, then the terminal, retryable failure state.
    expect(await screen.findByRole('button', { name: 'Retry' })).toBeInTheDocument()
    expect(fixture.adapter.loadSession).toHaveBeenCalledWith(
      's-404',
      expect.objectContaining({ revalidate: false })
    )

    fixture.adapter.loadSession.mockResolvedValue([])
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Retry' }))
    })
    await waitFor(() => expect(fixture.adapter.loadSession).toHaveBeenCalledTimes(2))
    view.unmount()
  })
  it('sends a lesson Continue turn through sendMessage with the stretch id', async () => {
    const { getLessonCapabilities } = await import('@/lib/session-api')
    vi.mocked(getLessonCapabilities).mockResolvedValueOnce({
      explorations: false, reader: false, generation: true, grounded_exploration_anchors: false,
    })
    fixture.routeSessionId = 's1'
    applyState({
      sessionId: 's1',
      lessonMode: true,
      messages: [
        { id: 1, role: 'user', content: 'teach me', parentMessageId: null },
        { id: 2, role: 'assistant', content: 'A. Next: B', parentMessageId: 1, lesson: { stretch: true, next: 'B' } },
      ],
    })
    renderWorkspace()
    await waitFor(() =>
      expect(fixture.listProps).toMatchObject({ lessonGeneration: true, lessonMode: true }),
    )
    act(() => {
      ;(fixture.listProps as unknown as { onContinueLesson: (id: number) => void }).onContinueLesson(2)
    })
    expect(fixture.adapter.sendMessage).toHaveBeenCalledWith(
      'Continue the lesson.',
      undefined,
      undefined,
      undefined,
      undefined,
      { lessonContinue: { stretchMessageId: 2 } },
    )
  })
  describe('Teach me this step by step', () => {
    async function mount(generation: boolean, patch: Partial<ChatState> = {}) {
      const { getLessonCapabilities } = await import('@/lib/session-api')
      vi.mocked(getLessonCapabilities).mockResolvedValue({
        explorations: false, reader: false, generation, grounded_exploration_anchors: false,
      })
      applyState(patch)
      renderWorkspace()
      // Let the capabilities read settle.
      await act(async () => {})
      await waitFor(() => expect(fixture.composerProps).not.toBeNull())
    }
    const lessonStart = () =>
      (fixture.composerProps as { onSendLessonStart?: (content: string) => void }).onSendLessonStart

    it('is offered only with the generation flag on, in ordinary chat', async () => {
      await mount(true)
      expect(lessonStart()).toBeTypeOf('function')
    })

    it('is not offered without the generation flag', async () => {
      await mount(false)
      expect(lessonStart()).toBeUndefined()
    })

    it('is not offered in mastery or immersive reading workspace modes', async () => {
      await mount(true, { workspaceMode: 'mastery_path' })
      expect(lessonStart()).toBeUndefined()
      cleanup()
      await mount(true, { workspaceMode: 'immersive_reading' })
      expect(lessonStart()).toBeUndefined()
    })

    it('sends through sendMessage with lessonStart, while a normal Send omits it', async () => {
      await mount(true)
      await act(async () => {
        lessonStart()?.('Teach me slope')
      })
      await waitFor(() => expect(fixture.adapter.sendMessage).toHaveBeenCalledTimes(1))
      expect(fixture.adapter.sendMessage.mock.calls[0][0]).toBe('Teach me slope')
      expect(fixture.adapter.sendMessage.mock.calls[0][5]).toMatchObject({ lessonStart: true })

      fixture.adapter.sendMessage.mockClear()
      await act(async () => {
        fireEvent.click(screen.getByRole('button', { name: 'Send' }))
      })
      expect(fixture.adapter.sendMessage.mock.calls[0][5]).not.toHaveProperty('lessonStart')
    })
  })
  describe('Research connection', () => {
    const asker = (id: number, parent: number | null, content: string): MessageItem => ({ id, role: 'user', content, parentMessageId: parent })
    const answer = (id: number, parent: number, content: string): MessageItem => ({ id, role: 'assistant', content, parentMessageId: parent })
    // Question 1 has two answers (2 and a regenerated 3); question 4 is a different root branch.
    const transcript = [
      asker(1, null, 'Why is the sky blue?'), answer(2, 1, 'Rayleigh scattering.'), answer(3, 1, 'A shorter regenerated answer.'),
      asker(4, null, 'A different question'), answer(5, 4, 'A different answer.'),
    ]
    const entry = 'Find a research connection'
    const scope = { principal: 'user:pilot', workspace: 'biology_lab', canPrepare: true, researchEnabled: true }
    const requests: string[] = []

    function visit(search: string, branches: Record<string, number>, messages: MessageItem[] = transcript) {
      fixture.search = search
      fixture.branchView = true
      fixture.routeSessionId = 'saved'
      window.history.replaceState(null, '', '/chat/saved' + (search ? '?' + search : ''))
      fixture.adapter.selectedSessionKey = 'saved'
      applyState({ sessionKey: 'saved', sessionId: 'saved', messages, selectedBranches: branches,
        workspaceId: new URLSearchParams(search).get('dt_workspace') })
    }
    function audioProbes() {
      const play = vi.spyOn(HTMLMediaElement.prototype, 'play').mockResolvedValue(undefined)
      const getUserMedia = vi.fn()
      const speak = vi.fn()
      Object.defineProperty(navigator, 'mediaDevices', { configurable: true, value: { getUserMedia } })
      Object.defineProperty(window, 'speechSynthesis', { configurable: true, value: { speak, cancel: vi.fn() } })
      return { play, getUserMedia, speak, total: () => play.mock.calls.length + getUserMedia.mock.calls.length + speak.mock.calls.length }
    }
    const playbackOrModel = () => requests.filter(url => /voice|tts|speech|stt|ask-hint|\/api\/chat|\/ws/.test(url))

    beforeEach(() => {
      requests.length = 0
      vi.stubGlobal('fetch', vi.fn(async (input: RequestInfo | URL) => {
        requests.push(String(input))
        return Response.json({ items: [] })
      }))
    })
    afterEach(() => {
      vi.unstubAllGlobals()
      Reflect.deleteProperty(navigator, 'mediaDevices')
      Reflect.deleteProperty(window, 'speechSynthesis')
    })

    it('returns to the approved answer branch with one local restore, focuses the question, and starts nothing', async () => {
      const { fetchSessionAskHint } = await import('@/lib/session-api')
      const audio = audioProbes()
      visit('research_question=1&research_branch=2', { '1': 3 })
      renderWorkspace()
      await waitFor(() => expect(fixture.adapter.restoreBranchView).toHaveBeenCalledTimes(1))
      expect(fixture.adapter.restoreBranchView).toHaveBeenCalledWith('saved', { '1': 2, null: 1 })
      const list = await screen.findByTestId('message-list')
      await waitFor(() => expect(within(list).getByText('Rayleigh scattering.')).toBeInTheDocument())
      expect(within(list).queryByText('A shorter regenerated answer.')).toBeNull()
      const question = list.querySelector<HTMLElement>('[data-chat-message-id="1"]')!
      await waitFor(() => expect(document.activeElement).toBe(question))
      expect(question).toHaveAttribute('data-research-return', 'question')
      expect(screen.getByText('Returned to your original question.')).toBeInTheDocument()
      expect(screen.queryByText('Original question or branch unavailable')).toBeNull()
      await act(async () => {})
      expect(fixture.adapter.restoreBranchView).toHaveBeenCalledTimes(1)
      expect(fetchSessionAskHint).not.toHaveBeenCalled()
      expect(fixture.adapter.sendMessage).not.toHaveBeenCalled()
      expect(audio.total()).toBe(0)
      expect(playbackOrModel()).toEqual([])
    })

    it('focuses the question without restoring when the approved branch is already showing', async () => {
      visit('research_question=1&research_branch=3', { null: 1, '1': 3 })
      renderWorkspace()
      const list = await screen.findByTestId('message-list')
      await waitFor(() => expect(document.activeElement).toBe(list.querySelector('[data-chat-message-id="1"]')))
      expect(fixture.adapter.restoreBranchView).not.toHaveBeenCalled()
      expect(screen.getByText('Returned to your original question.')).toBeInTheDocument()
    })

    it('says the place is unavailable, and never shows the question’s own path, when the approved branch cannot show it', async () => {
      const { fetchSessionAskHint } = await import('@/lib/session-api')
      for (const search of [
        'research_question=99&research_branch=2', // the question is gone
        'research_question=1&research_branch=99', // the approved leaf is gone
        'research_question=4&research_branch=2', // the question is not on that leaf's chain
      ]) {
        visit(search, { '1': 3 })
        const view = renderWorkspace()
        expect(await screen.findByText('Original question or branch unavailable')).toBeInTheDocument()
        expect(screen.getByRole('link', { name: 'Open the conversation' })).toHaveAttribute('href', expect.stringMatching(/^\/chat\/saved(\?|$)/))
        expect(screen.queryByText('Returned to your original question.')).toBeNull()
        expect(document.querySelector('[data-research-return]')).toBeNull()
        expect(fixture.adapter.restoreBranchView).not.toHaveBeenCalled()
        expect(fixture.adapter.state.selectedBranches).toEqual({ '1': 3 })
        expect(fetchSessionAskHint).not.toHaveBeenCalled()
        view.unmount()
        fixture.adapter.restoreBranchView.mockClear()
      }
    })

    it('a malformed return link is ignored and the page behaves as before, ask hint included', async () => {
      const { fetchSessionAskHint } = await import('@/lib/session-api')
      visit('research_question=1', { '1': 3 })
      renderWorkspace()
      await screen.findByTestId('message-list')
      await waitFor(() => expect(fetchSessionAskHint).toHaveBeenCalledWith('saved'))
      expect(fixture.adapter.restoreBranchView).not.toHaveBeenCalled()
      expect(screen.queryByText('Original question or branch unavailable')).toBeNull()
      expect(screen.queryByText('Returned to your original question.')).toBeNull()
    })

    it('leaves the legacy Continue anchor to its own parameters', async () => {
      visit('message=2&branch=2', { '1': 3 })
      renderWorkspace()
      await waitFor(() => expect(fixture.adapter.restoreBranchView).toHaveBeenCalledWith('saved', { '1': 2, null: 1 }))
      expect(document.querySelector('[data-research-return]')).toBeNull()
      expect(screen.queryByText('Returned to your original question.')).toBeNull()
    })

    it('puts the reply action in the transcript for Chat and opens the inline review for that reply', async () => {
      const audio = audioProbes()
      updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: 'pilot' })
      fixture.reviewScope = scope
      visit('dt_workspace=biology_lab', {}, [asker(1, null, 'Why is the sky blue?'), answer(2, 1, 'Rayleigh scattering.')])
      renderWorkspace()
      await screen.findByTestId('message-list')
      await waitFor(() => expect(fixture.listProps?.onFindResearch).toBeTypeOf('function'))
      expect(screen.queryByRole('button', { name: entry })).toBeNull()
      const before = audio.total()
      act(() => { fixture.listProps!.onFindResearch!(2) })
      const region = await screen.findByRole('region', { name: entry })
      expect(within(region).getByText('Why is the sky blue?')).toBeInTheDocument()
      expect(within(region).getByRole('textbox', { name: 'Search words for arXiv' })).toHaveValue('')
      expect(audio.total()).toBe(before)
      expect(playbackOrModel()).toEqual([])
    })

    it('offers no entry without the pilot flag, without write access, or while a reply is streaming', async () => {
      const messages = [asker(1, null, 'Why is the sky blue?'), answer(2, 1, 'Rayleigh scattering.')]
      for (const [reviewScope, streaming] of [
        [null, false],
        [{ ...scope, researchEnabled: undefined }, false],
        [{ ...scope, canPrepare: false }, false],
        [scope, true],
      ] as const) {
        updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: 'pilot' })
        fixture.reviewScope = reviewScope
        visit('dt_workspace=biology_lab', {}, messages)
        applyState({ isStreaming: streaming })
        const view = renderWorkspace()
        await screen.findByTestId('message-list')
        await act(async () => {})
        expect(fixture.listProps?.onFindResearch).toBeUndefined()
        expect(screen.queryByRole('button', { name: entry })).toBeNull()
        view.unmount()
      }
    })

    it.each(['quiet', 'interactive'] as const)('in %s the reply row has no action and one entry sits beside the player, starting no audio', async mode => {
      const { getLessonCapabilities } = await import('@/lib/session-api')
      vi.mocked(getLessonCapabilities).mockResolvedValue({
        explorations: true, reader: true, generation: true, grounded_exploration_anchors: true,
        explainer: true, quiet: true, interactive: true, atomic_retirement: true, guarded_admission: true,
        checkpoint_cas: true, explanation_narration: true, strict_narration: true,
      })
      const audio = audioProbes()
      updateRecoveryPrincipal({ enabled: true, authenticated: true, user_id: 'pilot' })
      fixture.reviewScope = scope
      visit('dt_workspace=biology_lab', {}, [asker(1, null, 'Why is the sky blue?'), answer(2, 1, 'Rayleigh scattering.')])
      renderWorkspace()
      const start = mode === 'quiet' ? 'onSendQuietLesson' : 'onSendInteractiveLesson'
      await waitFor(() => expect(fixture.composerProps?.[start]).toBeTypeOf('function'))
      expect(screen.queryByRole('button', { name: entry })).toBeNull()
      await act(async () => { await (fixture.composerProps?.[start] as (text: string) => Promise<unknown>)('Teach me color') })
      await screen.findByRole('group', { name: mode === 'quiet' ? 'Quiet lesson' : 'Interactive lesson' })
      const button = await screen.findByRole('button', { name: entry })
      expect(button).toHaveAttribute('data-research-action', 'audio')
      expect(screen.getAllByRole('button', { name: entry })).toHaveLength(1)
      expect(fixture.listProps?.onFindResearch).toBeUndefined()
      const before = audio.total()
      const sent = fixture.adapter.sendMessage.mock.calls.length
      await act(async () => { fireEvent.click(button) })
      const region = await screen.findByRole('region', { name: entry })
      expect(within(region).getByText('Why is the sky blue?')).toBeInTheDocument()
      expect(audio.total()).toBe(before)
      expect(fixture.adapter.sendMessage.mock.calls.length).toBe(sent)
      expect(playbackOrModel()).toEqual([])
    })
  })
})
