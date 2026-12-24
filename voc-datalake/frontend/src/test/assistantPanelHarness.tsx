/**
 * Rendering helpers shared by the assistant panel suites: the floating panel
 * opened from the launcher on a project page, the `/chat` page, and sending
 * a message from the composer.
 */
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { render } from './test-utils'
import { stubElementScrollIntoView } from './stubScrollTo'
import AssistantRoot from '../assistant/components/AssistantRoot'
import Chat from '../pages/Chat/Chat'
import { useAssistantUiStore, useThreadStore } from '../assistant/store/assistantStore'

export type User = ReturnType<typeof userEvent.setup>

/**
 * A fresh start for a panel suite's case (its `beforeEach`): jsdom's missing scrollIntoView stubbed, the scripted
 * agent's runs and scripts emptied, the thread and UI stores reset. Returns the teardown that removes the stub again.
 */
export function freshPanel(agent: { runs: unknown[]; scripts: unknown[] }): () => void {
  const restoreScrollIntoView = stubElementScrollIntoView()
  agent.runs.length = 0
  agent.scripts.length = 0
  useThreadStore.getState().reset()
  useAssistantUiStore.getState().reset()
  return restoreScrollIntoView
}

/** The floating panel, opened from the launcher on `/projects/p1`. */
export async function openPanel(): Promise<User> {
  const user = userEvent.setup()
  render(<AssistantRoot />, { initialEntries: ['/projects/p1'] })
  await clickLauncherOpen(user)
  return user
}

/** Open the sessions drawer from its header button and wait for it. */
export async function openSessionsDrawer(user: User): Promise<HTMLElement> {
  await user.click(screen.getByRole('button', { name: 'Past conversations' }))
  return screen.findByRole('complementary', { name: 'Past conversations' })
}

/** Open the floating panel from the launcher and wait for it: the panel is a lazy chunk (AssistantRoot). */
export async function clickLauncherOpen(user: User): Promise<HTMLElement> {
  // Transform the chunk before the click, so the wait below is only React's one suspended render.
  await import('../assistant/components/AssistantPanel')
  await user.click(screen.getByRole('button', { name: 'Open assistant' }))
  return screen.findByRole('dialog')
}

/**
 * The assistant as the `/chat` page, with the app shell's AssistantRoot beside
 * it as in Layout (it renders nothing on `/chat`, but starts the restore of the
 * last conversation).
 */
export function renderChatPage(): User {
  const user = userEvent.setup()
  render(<><AssistantRoot /><Chat /></>, { initialEntries: ['/chat'] })
  return user
}

/** Type into the composer and press Enter. */
export async function typeAndSend(user: User, text: string): Promise<void> {
  await user.type(screen.getByLabelText('Message the assistant'), text)
  await user.keyboard('{Enter}')
}
