/**
 * @fileoverview 7.499.00 (TENETS.md D5): an erasure by email names the erased marker on the engineering runs the person
 * started or acted on (lambda/jobs/retention/engineering_actors.py) and leaves a run still under way as it is. The
 * job's details show how many records it changed (`engineering_actors_cleared`) and how many runs it left under way
 * (`engineering_runs_under_way`, so an admin runs the erasure again once they end), each once above 0.
 */
import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { ErasureJobDetails } from './erasureParts'
import { normalizeErasureJob, normalizeErasureJobs } from '../../api/sourceProfilesApi'
import { jobReport } from './erasureOutcome'

const COUNTS = { engineering_actors_cleared: 7, engineering_runs_under_way: 2 }
const ROW = { status: 'completed', field: 'email', value_hash: 'h' }

/** The job's details as the panel shows them, for a completed job row with `counts`. */
function shownWith(counts: Record<string, unknown>) {
  const job = normalizeErasureJob({ job: { job_id: 'er_d', ...ROW, ...counts } })
  if (job === null) throw new Error('the fixture job did not normalize')
  render(<ErasureJobDetails job={job} report={jobReport(job)} />)
}

describe('an erasure\'s engineering runs', () => {
  it('reads both counts from the job row, absent or malformed reading as 0', () => {
    const [counted, absent, odd] = normalizeErasureJobs({ jobs: [
      { job_id: 'er_a', ...ROW, ...COUNTS },
      { job_id: 'er_b', ...ROW },
      { job_id: 'er_c', ...ROW, engineering_runs_under_way: 'two' },
    ] })
    expect([counted, absent, odd].map((each) => [each?.engineering_actors_cleared, each?.engineering_runs_under_way]))
      .toStrictEqual([[7, 2], [0, 0], [0, 0]])
  })

  it('shows the records changed and the runs left under way', () => {
    shownWith(COUNTS)
    expect(screen.getByText('Engineering run records that no longer name the person: 7')).toBeInTheDocument()
    expect(screen.getByText(
      'Engineering runs left as they were because they were still under way (run the erasure again once they end): 2'))
      .toBeInTheDocument()
  })

  it('shows neither at 0', () => {
    shownWith({})
    expect(screen.queryByText(/^Engineering run/)).not.toBeInTheDocument()
  })
})
