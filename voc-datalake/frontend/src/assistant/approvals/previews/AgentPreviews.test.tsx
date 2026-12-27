/**
 * @fileoverview The agent approval cards: `update_agent` names the agent, says what the change does and shows each
 * replaced field against the stored agent; enable / disable / run / cancel name the agent (its id until it loads,
 * or when it cannot be read), and a cancel names the run.
 */
import { screen } from '@testing-library/react'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { renderWithQueryClient } from '../../../test/query-client'
import { AgentActionPreview, AgentChangesPreview } from './AgentPreviews'

const get = vi.hoisted(() => vi.fn())
vi.mock('../../../api/agentsApi', async (importOriginal) => ({
  ...await importOriginal<typeof import('../../../api/agentsApi')>(),
  agentsApi: { get },
}))

beforeEach(() => {
  get.mockReset()
})

describe('AgentChangesPreview', () => {
  it('names the agent, says what changes and shows the stored value beside the proposed one', async () => {
    get.mockResolvedValue({ agent_id: 'ag_1', name: 'Weekly triage', description: 'Checkout reviews' })

    renderWithQueryClient(<AgentChangesPreview args={{ agent_id: 'ag_1', updates: { description: 'Checkout and boarding reviews' }, change_summary: 'Widen the scope.' }} />)

    expect(await screen.findByText('Weekly triage')).toBeInTheDocument()
    expect(screen.getByText('Widen the scope.')).toBeInTheDocument()
    expect(await screen.findByText('Checkout reviews')).toBeInTheDocument()
    expect(screen.getByText('Checkout and boarding reviews')).toBeInTheDocument()
  })
})

describe('AgentActionPreview', () => {
  it('names the agent once it loads', async () => {
    get.mockResolvedValue({ agent_id: 'ag_1', name: 'Weekly triage' })

    renderWithQueryClient(<AgentActionPreview args={{ agent_id: 'ag_1' }} />)

    expect(await screen.findByText('Weekly triage')).toBeInTheDocument()
    expect(screen.queryByText(/^Run:/)).not.toBeInTheDocument()
    expect(get).toHaveBeenCalledWith('ag_1')
  })

  it('shows the agent id and the run of a cancel while the agent cannot be read', () => {
    get.mockReturnValue(new Promise(() => {}))

    renderWithQueryClient(<AgentActionPreview args={{ agent_id: 'ag_1', run_id: 'run_7' }} />)

    expect(screen.getByText('ag_1')).toBeInTheDocument()
    expect(screen.getByText('Run: run_7')).toBeInTheDocument()
  })
})
