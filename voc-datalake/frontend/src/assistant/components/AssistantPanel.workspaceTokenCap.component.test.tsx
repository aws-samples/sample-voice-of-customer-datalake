/**
 * A chat run refused because its workspace used its daily tokens (8.00.00, the optional `-c workspaceDailyTokens`
 * cap): the stream Lambda ends it with RUN_ERROR code `workspace_token_cap` before any model call. The panel says so in
 * its own words (the person's language, not the server's English inside "Something went wrong"), with no link to the
 * AI models page (no model is at fault), and the composer opens again.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { EventType } from '@ag-ui/core'
import { screen, waitFor } from '@testing-library/react'
import { WORKSPACE_TOKEN_CAP_CODE } from '@stream/assistant/contract'
import type { AguiEvent } from '../agui/sse'

const agent = await vi.hoisted(async () => (await import('@test/assistantDoubles')).createScriptedRunAgent())
const { scripts } = agent

vi.mock('../agui/client', agent.clientModule)
vi.mock('../sessions/sessionsApi', agent.sessionsModule)

import { freshPanel, openPanel, typeAndSend as send } from '@test/assistantPanelHarness'

const SERVER_WORDS = 'Server words that the panel does not show'
const cappedRun: AguiEvent[] = [
  { type: EventType.RUN_STARTED, threadId: 't', runId: 'r1' },
  { type: EventType.RUN_ERROR, message: SERVER_WORDS, code: WORKSPACE_TOKEN_CAP_CODE },
]

describe('AssistantPanel — a run refused by the workspace\'s daily token cap', () => {
  beforeEach(() => freshPanel(agent))

  /** Send one message into a run the cap refuses; answers the alert the panel shows. */
  async function sendCapped(): Promise<HTMLElement> {
    scripts.push(cappedRun)
    const user = await openPanel()
    await send(user, 'What is up?')
    return screen.findByRole('alert')
  }

  it('says the workspace used today\'s tokens and when the assistant works again', async () => {
    const alert = await sendCapped()
    expect(alert).toHaveTextContent("This workspace has used today's AI tokens.")
    expect(alert).toHaveTextContent('after midnight UTC')
    expect(alert).not.toHaveTextContent(SERVER_WORDS)
  })

  it('links to no AI models page and opens the composer again', async () => {
    await sendCapped()
    expect(screen.queryByRole('link', { name: 'Open AI models' })).toBeNull()
    await waitFor(() => expect(screen.getByLabelText('Message the assistant')).toBeEnabled())
  })
})
