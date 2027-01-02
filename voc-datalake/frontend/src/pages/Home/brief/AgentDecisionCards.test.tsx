/**
 * @fileoverview Home's agent decision cards per role (AgentDecisionCards.tsx, 8.00.00): "Make the decision" for the
 * admins the agents API lets decide (pages/Agents/useAgentsAdmin.ts), "Review the run" for everyone else. Outside a
 * workspace the deployment's `admins`; inside one its admins by their own membership, the deployment's group granting
 * nothing there (a workspace admin outside `admins` decides; a deployment admin who is the workspace's editor reviews).
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { screen } from '@testing-library/react'
import { WAITING_RUN } from '@test/waitingRun'
import { renderWithQueryClient } from '@test/query-client'
import { TestRouter } from '@test/TestRouter'
import { adminFlag, resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import { normalizeAgent } from '../../../api/agentsApi'
import { setCurrentWorkspace } from '../../../workspace/currentWorkspace'
import type { Agent } from '../../../api/agentsApi'

vi.mock('../../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))
vi.mock('../../../store/authStore', async (importOriginal) =>
  (await import('@test/fetchApiRoutes')).authStoreWithOriginal(importOriginal))

const { default: AgentDecisionCards } = await import('./AgentDecisionCards')

const ACME = { id: 'ws_01JCACME0000000000000000A1', slug: 'acme', name: 'Acme', role: 'admin' } as const

/** The waiting agent, as the sidebar badge's `/agents` query reads it (the server's shape, parsed). */
function waitingAgent(): Agent {
  const agent = normalizeAgent({
    agent_id: 'ag_1', name: 'Scout', enabled: true, workflow_id: 'wf_1', owner_sub: 'admin-sub',
    stats: { last_run_status: 'needs_human', last_run_id: 'run_1' },
  })
  if (agent === null) throw new Error('fixture agent does not parse')
  return agent
}

function renderCards(role: 'admin' | 'editor' | null, run: Record<string, unknown> = WAITING_RUN) {
  routeFetchApi({
    'GET /agents/ag_1/runs/run_1': () => ({ run }),
    'GET /me/workspaces': () => ({ workspaces: role === null ? [] : [{ ...ACME, role }] }),
  })
  renderWithQueryClient(<TestRouter><AgentDecisionCards agents={[waitingAgent()]} onClose={() => undefined} /></TestRouter>)
}

beforeEach(() => {
  resetFetchApi()
  setCurrentWorkspace(null)
  adminFlag.isAdmin = false
})
afterEach(() => {
  setCurrentWorkspace(null)
  adminFlag.isAdmin = true
})

describe('the decision card\'s link', () => {
  it.each([
    [true, 'Make the decision'],
    [false, 'Review the run'],
  ])('outside a workspace: deployment admin=%s gets "%s"', async (deploymentAdmin, label) => {
    adminFlag.isAdmin = deploymentAdmin
    renderCards(null)
    expect(await screen.findByRole('link', { name: label })).toHaveAttribute('href', '/agents/ag_1/runs')
  })

  it('inside a workspace: its admin outside the deployment\'s admins makes the decision', async () => {
    setCurrentWorkspace(ACME)
    renderCards('admin')
    expect(await screen.findByRole('link', { name: 'Make the decision' })).toHaveAttribute('href', '/agents/ag_1/runs')
  })

  it('inside a workspace: a deployment admin who is its editor only reviews the run', async () => {
    adminFlag.isAdmin = true
    setCurrentWorkspace({ ...ACME, role: 'editor' })
    renderCards('editor')
    expect(await screen.findByRole('link', { name: 'Review the run' })).toHaveAttribute('href', '/agents/ag_1/runs')
    expect(screen.queryByRole('link', { name: 'Make the decision' })).toBeNull()
  })
})

describe('the AI judge on the decision card (8.00.00)', () => {
  it('shows its recommendation and rationale: a decision it took part in is never silent', async () => {
    const judge = { by: 'ai_judge', status: 'recommended', applied: 'ai_then_human', decision: 'accept',
      rationale: 'The remaining objection is minor.' }
    renderCards(null, { ...WAITING_RUN, needs_human: { ...WAITING_RUN.needs_human, judge } })
    expect(await screen.findByText('The AI judge recommends: accept and continue')).toBeInTheDocument()
    expect(screen.getByText('The remaining objection is minor.')).toBeInTheDocument()
  })
})
