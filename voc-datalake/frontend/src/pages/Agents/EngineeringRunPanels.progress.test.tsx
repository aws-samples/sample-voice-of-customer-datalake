/**
 * @fileoverview An agent's facts (EngineeringRunPanels.tsx `AgentFacts`): a last-progress time of 0, a lease that never
 * reported progress, or below, reads as none, never as a date in 1970; a real one as its age.
 */
import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { AgentFacts } from './EngineeringRunPanels'
import { parseOverview } from '../../api/engineeringRunsApi'
import type { EngineeringAgent } from '../../api/engineeringRunsApi'

const NOW = Date.UTC(2026, 11, 21, 22, 0, 0)

/** A finished hunter's lane, read as the overview reads one (its other fields at their defaults). */
function agent(lastProgressAt: number | null): EngineeringAgent {
  const [lane] = parseOverview({
    run: { run_id: 'RUN1' }, agents: [{ agent: 'hunter-2', role: 'hunter', status: 'done', started_at: NOW / 1000 - 3600, attempt: 1 }],
  }).agents
  if (lane === undefined) throw new Error('the overview dropped the lane')
  return { ...lane, last_progress_at: lastProgressAt }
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
