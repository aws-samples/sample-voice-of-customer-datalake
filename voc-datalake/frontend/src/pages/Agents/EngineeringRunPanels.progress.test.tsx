/**
 * @fileoverview An agent's facts (EngineeringRunPanels.tsx `AgentFacts`): a last-progress time of 0, a lease that never
 * reported progress, or below, reads as none, never as a date in 1970; a real one as its age.
 */
import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { AgentFacts } from './EngineeringRunPanels'
import type { EngineeringAgent } from '../../api/engineeringRunsApi'

const NOW = Date.UTC(2026, 11, 21, 22, 0, 0)

function agent(lastProgressAt: number | null): EngineeringAgent {
  return {
    agent: 'hunter-2', role: 'hunter', task_id: null, status: 'done', continuation: 0, started_at: NOW / 1000 - 3600,
    step: null, microvm_state: null, microvm_age: null, heartbeat_age: null, last_progress_at: lastProgressAt,
    stuck_why: null, recent_tools: [], microvm_seconds: 0, tokens: [], cost_usd: null, attempt: 1, commit: null,
    skill_label: null, model: null, last_exit: null, last_failure: null, card: null, card_version: null,
    harness: 'native', model_choice: null, model_fallback: null,
  }
}

/** What the facts say for Last progress. */
function lastProgress(): string {
  const term = screen.getByText('Last progress')
  return term.nextElementSibling?.textContent ?? ''
}

describe('AgentFacts: last progress', () => {
  it('shows none for a progress time of 0 or none, and an age for a real one', () => {
    const seen = [0, -5, null, NOW / 1000 - 1800].map((at) => {
      const { unmount } = render(<AgentFacts agent={agent(at)} now={NOW} />)
      const text = lastProgress()
      unmount()
      return text
    })
    expect(seen).toStrictEqual(['—', '—', '—', '30 min. ago'])
  })
})
