/**
 * A chat run the model check refused: the stream Lambda ends it with RUN_ERROR code `model_unavailable` before
 * any model call. The panel shows it as an error that says what to do, in its own words (not the server's English, not
 * a stuck spinner), and to an administrator a link to Administration -> AI models, where the verdicts and Check again
 * are.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { EventType } from '@ag-ui/core'
import { screen, waitFor } from '@testing-library/react'
import { MODEL_UNAVAILABLE_CODE } from '@stream/assistant/contract'
import type { AguiEvent } from '../agui/sse'

const agent = await vi.hoisted(async () => (await import('@test/assistantDoubles')).createScriptedRunAgent())
const { scripts } = agent
const viewer = vi.hoisted(() => ({ isAdmin: true }))

vi.mock('../agui/client', agent.clientModule)
vi.mock('../sessions/sessionsApi', agent.sessionsModule)
vi.mock('../../store/authStore', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../../store/authStore')>()
  return { ...actual, useIsAdmin: () => viewer.isAdmin }
})

import { freshPanel, openPanel, typeAndSend as send } from '@test/assistantPanelHarness'

const NO_MODEL = 'No model is available for this right now: check Administration -> AI models (GET /settings/model lists what can run).'
const refusedRun: AguiEvent[] = [
  { type: EventType.RUN_STARTED, threadId: 't', runId: 'r1' },
  { type: EventType.RUN_ERROR, message: NO_MODEL, code: MODEL_UNAVAILABLE_CODE },
]

describe('AssistantPanel — a run the model check refused', () => {
  beforeEach(() => {
    viewer.isAdmin = true
    return freshPanel(agent)
  })

  it('says what to do in its own words, and links an administrator to the AI models page', async () => {
    scripts.push(refusedRun)
    const user = await openPanel()
    await send(user, 'What is up?')
    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent('No AI model can run the assistant right now.')
    expect(alert).not.toHaveTextContent('GET /settings/model')
    expect(screen.getByRole('link', { name: 'Open AI models' })).toHaveAttribute('href', '/admin/ai')
    await waitFor(() => expect(screen.getByLabelText('Message the assistant')).toBeEnabled())
  })

  it('shows a member the same words with no link they cannot open', async () => {
    viewer.isAdmin = false
    scripts.push(refusedRun)
    const user = await openPanel()
    await send(user, 'What is up?')
    expect(await screen.findByRole('alert')).toHaveTextContent('An administrator can check which models')
    expect(screen.queryByRole('link', { name: 'Open AI models' })).toBeNull()
  })
})
