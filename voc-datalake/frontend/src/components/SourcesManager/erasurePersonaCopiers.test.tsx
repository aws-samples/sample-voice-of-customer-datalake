/**
 * @fileoverview ErasureJobDetails (7.498.00, VBF-2): the personas an erasure by email took the person off as the one
 * who copied them (`persona_copiers_cleared`, lambda/jobs/retention/person_walks.py), shown once above 0.
 */
import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { ErasureJobDetails } from './erasureParts'
import { normalizeErasureJob } from '../../api/sourceProfilesApi'
import { jobReport } from './erasureOutcome'

function details(extra: Record<string, unknown>) {
  const job = normalizeErasureJob({ job: { job_id: 'er_1', status: 'completed', field: 'email', value_hash: 'abc', ...extra } })
  if (job === null) throw new Error('fixture job did not normalize')
  return <ErasureJobDetails job={job} report={jobReport(job)} />
}

describe('the personas an erasure took the person off as their copier', () => {
  it('shows how many, once above 0', () => {
    render(details({ persona_copiers_cleared: 3 }))
    expect(screen.getByText('Personas that no longer name who copied them: 3')).toBeInTheDocument()
  })

  it('says nothing when none was', () => {
    render(details({ persona_copiers_cleared: 0 }))
    expect(screen.queryByText(/no longer name who copied them/)).not.toBeInTheDocument()
  })
})
