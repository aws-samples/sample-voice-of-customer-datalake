/**
 * Assistant panel layout and navigation with the transport mocked: the wide
 * (page / full screen) sidebar and the header buttons it replaces from `lg` up,
 * the error line, export labels, restoring the last conversation after a
 * reload, and that starting or picking a conversation closes the drawer and
 * drops a stale suggestion draft. Wave 4: a half-typed message belongs to ITS
 * conversation; `/chat` shows one visible title; the header's secondary actions
 * have visible labels in "More actions"; the context chip wraps.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { act } from 'react'
import { EventType } from '@ag-ui/core'
import { screen, within } from '@testing-library/react'
import { at } from '@test/defined'
import { stubElementScrollIntoView } from '@test/stubScrollTo'
import type { ApprovalCardProps } from '../types'

const agent = await vi.hoisted(async () => (await import('@test/assistantDoubles')).createScriptedRunAgent())
const { scripts } = agent

vi.mock('../agui/client', agent.clientModule)
vi.mock('../sessions/sessionsApi', agent.sessionsModule)

vi.mock('../approvals/ApprovalCard', () => ({
  default: ({ toolCall }: ApprovalCardProps) => <div data-testid="approval-card">{toolCall.name}</div>,
}))

vi.mock('./exportMarkdown', async (importOriginal) => {
  const actual = await importOriginal<typeof import('./exportMarkdown')>()
  return { ...actual, downloadMarkdown: vi.fn() }
})

import { getSession } from '../sessions/sessionsApi'
import { downloadMarkdown } from './exportMarkdown'
import { useAssistantUiStore, useThreadStore } from '../store/assistantStore'
import { useComposerDrafts } from '../store/composerDrafts'
import { textRunEvents as textRun } from '@test/assistantDoubles'
import { openPanel, openSessionsDrawer, renderChatPage, typeAndSend } from '@test/assistantPanelHarness'
import type { User } from '@test/assistantPanelHarness'

const SUGGESTION = 'Summarize this project and its personas'

function composer(): HTMLElement {
  return screen.getByLabelText('Message the assistant')
}

async function send(user: User, text: string, answer: string) {
  scripts.push(textRun(`r-${answer}`, `a-${answer}`, answer))
  await user.type(composer(), text)
  await user.keyboard('{Enter}')
  await screen.findByText(answer)
}

/** The floating panel with one question answered, which then shows as an open conversation. */
async function panelWithFirstAnswer(): Promise<User> {
  const user = await openPanel()
  await send(user, 'First question', 'First answer.')
  return user
}

/** Pick the suggestion (sets the draft) and send it, leaving the draft state set but the composer empty. */
async function sendSuggestion(user: User) {
  scripts.push(textRun('r-s', 'a-s', 'Suggestion answered.'))
  await user.click(screen.getByRole('button', { name: SUGGESTION }))
  expect(composer()).toHaveValue(SUGGESTION)
  await user.click(composer())
  await user.keyboard('{Enter}')
  await screen.findByText('Suggestion answered.')
}

/** The header's "More actions": the panel's first (an answer with Regenerate has a More menu of its own below it). */
function headerMore(): HTMLElement {
  return at(screen.getAllByRole('button', { name: 'More actions' }), 0, 'More actions')
}

/** New chat: the header More menu's first item (two actions beside the window's controls, design system rule 10). */
async function startNewChat(user: User) {
  await user.click(headerMore())
  await user.click(screen.getByRole('menuitem', { name: 'New chat' }))
}

function drawer(): HTMLElement | null {
  return screen.queryByRole('complementary', { name: 'Past conversations' })
}

/** The open-conversation row (not its close button) for the given first question. */
function openRow(scope: HTMLElement, question: string): HTMLElement {
  const list = within(scope).getByRole('list', { name: 'Open' })
  return within(list).getByRole('button', { name: new RegExp(`^(New reply )?${question}$`) })
}

/** Open the sessions drawer and switch to the open conversation that began with `question`. */
async function pickFromDrawer(user: User, question: string) {
  await user.click(openRow(await openSessionsDrawer(user), question))
}

describe('AssistantPanel layout', () => {
  beforeEach(() => {
    // The stub's restore is this hook's teardown (vitest runs a returned function after each test).
    const restoreScrollIntoView = stubElementScrollIntoView()
    scripts.length = 0
    vi.mocked(getSession).mockClear()
    vi.mocked(downloadMarkdown).mockClear()
    useThreadStore.getState().reset()
    useAssistantUiStore.getState().reset()
    return restoreScrollIntoView
  })

  describe('wide sidebar', () => {
    it('on /chat shows the sidebar only from lg up', () => {
      renderChatPage()
      const nav = screen.getByRole('navigation', { name: 'Conversations' })
      expect(nav).toHaveClass('hidden', 'lg:flex')
    })

    it('on /chat titles the sidebar with an h2 and its groups with h3, so no level is skipped (E2E F9)', () => {
      renderChatPage()
      const nav = screen.getByRole('navigation', { name: 'Conversations' })
      expect(within(nav).getByRole('heading', { level: 2, name: 'Conversations' })).toHaveClass('sr-only')
      expect(within(nav).getByRole('heading', { level: 3, name: 'History' })).toBeInTheDocument()
      expect(within(nav).queryByRole('heading', { level: 4 })).not.toBeInTheDocument()
    })

    it('on /chat hides the header Past conversations from lg up, where the sidebar replaces it', () => {
      renderChatPage()
      expect(screen.getByRole('button', { name: 'Past conversations' })).toHaveClass('lg:hidden')
      // New chat is the More menu's item (two actions beside the window's controls, design system rule 10).
      expect(screen.queryByRole('button', { name: 'New chat' })).not.toBeInTheDocument()
    })

    it('in the floating bubble has no sidebar and keeps the header buttons at every width', async () => {
      await openPanel()
      expect(screen.queryByRole('navigation', { name: 'Conversations' })).not.toBeInTheDocument()
      expect(screen.getByRole('button', { name: 'More actions' })).not.toHaveClass('lg:hidden')
      expect(screen.getByRole('button', { name: 'Past conversations' })).not.toHaveClass('lg:hidden')
    })

    it('in floating full screen shows the sidebar', async () => {
      await openPanel()
      act(() => {
        useAssistantUiStore.setState({ mode: 'fullscreen' })
      })
      // (the sidebar's own New conversation, the header's New chat an item of its More menu)
      const sidebar = screen.getByRole('navigation', { name: 'Conversations' })
      expect(within(sidebar).getByRole('button', { name: 'New conversation' })).toBeInTheDocument()
      expect(screen.queryByRole('button', { name: 'New chat' })).not.toBeInTheDocument()
    })

    it('limits the conversation to a reading column on /chat', () => {
      renderChatPage()
      expect(screen.getByText('How can I help?').closest('.max-w-3xl')).toHaveClass('mx-auto', 'w-full')
    })

    it('uses the full card width for the conversation in the bubble', async () => {
      await openPanel()
      expect(screen.getByText('How can I help?').closest('.max-w-3xl')).toBeNull()
    })
  })

  it('on /chat is never modal or trapped, even when the stored mode is full screen', () => {
    useAssistantUiStore.setState({ mode: 'fullscreen' })
    renderChatPage()
    expect(screen.getByRole('region', { name: 'Assistant' })).not.toHaveAttribute('aria-modal')
  })

  describe('error line', () => {
    it('shows a run error as an alert with the message', async () => {
      scripts.push([
        { type: EventType.RUN_STARTED, threadId: 't', runId: 'r1' },
        { type: EventType.RUN_ERROR, message: 'boom' },
      ])
      const user = await openPanel()
      await user.type(composer(), 'Hi')
      await user.keyboard('{Enter}')
      expect(await screen.findByRole('alert')).toHaveTextContent('Something went wrong: boom')
    })

    it('shows no alert for a successful answer', async () => {
      const user = await openPanel()
      await send(user, 'Hi', 'Hello there.')
      expect(screen.queryByRole('alert')).not.toBeInTheDocument()
    })
  })

  it('exports the conversation with translated speaker labels', async () => {
    const user = await openPanel()
    await send(user, 'What is up?', 'Not much.')
    // Wave 4: export sits in the header's labelled "More actions" menu.
    await user.click(headerMore())
    await user.click(screen.getByRole('menuitem', { name: 'Export conversation (Markdown)' }))
    expect(downloadMarkdown).toHaveBeenCalledExactlyOnceWith(
      'assistant-conversation.md',
      expect.stringContaining('## You\n\nWhat is up?\n\n## Assistant\n\nNot much.'),
    )
  })

  it('after a reload loads the conversation that was last in view', () => {
    useAssistantUiStore.setState({ activeThreadId: 'saved-1' })
    renderChatPage()
    expect(getSession).toHaveBeenCalledExactlyOnceWith('saved-1')
  })

  describe('New chat', () => {
    it('closes the sessions drawer', async () => {
      const user = await panelWithFirstAnswer()
      await openSessionsDrawer(user)
      expect(drawer()).toBeInTheDocument()
      await startNewChat(user)
      expect(drawer()).not.toBeInTheDocument()
    })

    it('starts with an empty composer, not the earlier suggestion', async () => {
      const user = await openPanel()
      await sendSuggestion(user)
      await startNewChat(user)
      expect(screen.queryByText('Suggestion answered.')).not.toBeInTheDocument()
      expect(composer()).toHaveValue('')
    })
  })

  describe('picking a conversation', () => {
    it('closes the sessions drawer', async () => {
      const user = await panelWithFirstAnswer()
      await startNewChat(user)
      await pickFromDrawer(user, 'First question')
      expect(drawer()).not.toBeInTheDocument()
      expect(screen.getByText('First answer.')).toBeInTheDocument()
    })

    it('shows it with an empty composer, not the suggestion picked elsewhere', async () => {
      const user = await panelWithFirstAnswer()
      await startNewChat(user)
      await sendSuggestion(user)
      await pickFromDrawer(user, 'First question')
      expect(screen.getByText('First answer.')).toBeInTheDocument()
      expect(composer()).toHaveValue('')
    })
  })
})

describe('assistant panel (wave 4)', () => {
  beforeEach(() => {
    stubElementScrollIntoView()
    scripts.length = 0
    useThreadStore.getState().reset()
    useAssistantUiStore.getState().reset()
    useComposerDrafts.getState().reset()
  })

  it('keeps an unsent draft with its own conversation and never shows it in a new one', async () => {
    const user = await openPanel()
    scripts.push(textRun('r1', 'a1', 'First answer.'))
    await typeAndSend(user, 'First question')
    await screen.findByText('First answer.')
    await user.type(composer(), 'the')
    await startNewChat(user)
    expect(composer()).toHaveValue('')
    await user.click(screen.getByRole('button', { name: 'Past conversations' }))
    const drawer = await screen.findByRole('complementary', { name: 'Past conversations' })
    await user.click(within(within(drawer).getByRole('list', { name: 'Open' })).getByRole('button', { name: 'First question' }))
    expect(composer()).toHaveValue('the')
  })

  it('forgets a draft once it is sent', async () => {
    const user = await openPanel()
    scripts.push(textRun('r1', 'a1', 'Answer.'))
    await typeAndSend(user, 'Question')
    await screen.findByText('Answer.')
    expect(useComposerDrafts.getState().drafts).toStrictEqual({})
  })

  it('on /chat shows no second visible title: the panel heading is for screen readers only', () => {
    renderChatPage()
    expect(screen.getByRole('heading', { level: 2, name: 'Assistant' })).toHaveClass('sr-only')
  })

  it('puts export and notifications under a labelled "More actions" menu', async () => {
    const user = await openPanel()
    await user.click(screen.getByRole('button', { name: 'More actions' }))
    const menu = screen.getByRole('menu', { name: 'More actions' })
    expect([
      within(menu).getByRole('menuitem', { name: 'Export conversation (Markdown)' }),
      within(menu).getByRole('menuitemcheckbox', { name: /notif/iu }),
    ]).toHaveLength(2)
  })

  it('wraps a long page-context chip instead of truncating it (200 % zoom)', async () => {
    await openPanel()
    const chip = screen.getByText(/^Using:/u)
    expect([chip.className.includes('truncate'), chip.className.includes('break-words')]).toStrictEqual([false, true])
  })
})
