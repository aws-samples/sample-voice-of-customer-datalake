/**
 * @fileoverview An agent's Budget & models tab under the model check (S4b): a saved role model the check fails now
 * stays its select's option, said so (`unavailable_models`), so the select shows what is saved; a passing model is
 * offered as before.
 */
import { describe, it, expect, vi } from 'vitest'
import { screen, waitFor, within } from '@testing-library/react'
import { renderWithQueryClient } from '../../test/query-client'
import { draftOf } from './agentDraft'
import { normalizeAgent } from '../../api/agentsApi'

const OPUS55 = 'global.anthropic.claude-opus-5-5'
const SONNET55 = 'global.anthropic.claude-sonnet-5-5'

vi.mock('../../api/client', () => ({
  api: {
    getModelSettings: () => Promise.resolve({
      available_models: [{ key: 'sonnet55', id: SONNET55, label: 'Claude Sonnet 5.5', description: '', not_confirmed: false }],
      unavailable_models: [{ key: 'opus55', id: OPUS55, label: 'Claude Opus 5.5', description: '' }],
    }),
  },
}))

const { ModelsSection } = await import('./AgentSections')

const AGENT = normalizeAgent({ agent_id: 'ag_1', name: 'Scout', enabled: true, workflow_id: 'wf_1' })
if (AGENT === null) throw new Error('fixture agent did not normalise')

describe('an agent\'s role models under the model check', () => {
  it('keeps a saved model the check fails as its option, said so, and offers the passing ones', async () => {
    const draft = { ...draftOf(AGENT), models: { ...draftOf(AGENT).models, orchestrator: OPUS55 } }
    renderWithQueryClient(<ModelsSection draft={draft} readOnly={false} onChange={() => {}} />)
    const select = screen.getByLabelText('Planner')
    await waitFor(() => { expect(within(select).queryAllByRole('option').length).toBeGreaterThan(1) })
    expect([within(select).queryAllByRole('option').map((option) => option.textContent),
      select instanceof HTMLSelectElement ? select.value : '']).toStrictEqual([
      ['Settings default', 'Claude Sonnet 5.5', 'Claude Opus 5.5 (does not pass the model check now)'], OPUS55])
  })
})
