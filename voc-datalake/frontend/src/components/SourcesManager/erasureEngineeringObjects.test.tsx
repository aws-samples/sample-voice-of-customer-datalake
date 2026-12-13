/**
 * @fileoverview 7.582.00 (TENETS.md D5): an erasure by email deletes, in the engineering bucket, every version of the
 * files of the ended engineering runs that named the person (lambda/jobs/retention/engineering_objects.py). The job's
 * details show how many versions holding data it deleted (`engineering_objects_erased`), once above 0. The owner's
 * "Fix it first" (12-13): an erasure deletes the voice sessions whose evidence cites what it erased, every version of
 * their files (lambda/jobs/retention/voice_scratch.py), shown the same way (`voice_sessions_erased`).
 */
import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { ErasureJobDetails } from './erasureParts'
import { normalizeErasureJob, normalizeErasureJobs } from '../../api/sourceProfilesApi'
import { jobReport } from './erasureOutcome'

const ROW = { status: 'completed', field: 'email', value_hash: 'h' }
const SHOWN = 'Engineering run files deleted, every version of each (a run that named the person): 12'

/** The job's details as the panel shows them, for a completed job row with `counts`. */
function shownWith(counts: Record<string, unknown>) {
  const job = normalizeErasureJob({ job: { job_id: 'er_d', ...ROW, ...counts } })
  if (job === null) throw new Error('the fixture job did not normalize')
  render(<ErasureJobDetails job={job} report={jobReport(job)} />)
}

describe('an erasure\'s engineering run files', () => {
  it('reads the count from the job row, absent or malformed reading as 0', () => {
    const [counted, absent, odd] = normalizeErasureJobs({ jobs: [
      { job_id: 'er_a', ...ROW, engineering_objects_erased: 12 },
      { job_id: 'er_b', ...ROW },
      { job_id: 'er_c', ...ROW, engineering_objects_erased: 'twelve' },
    ] })
    expect([counted, absent, odd].map((each) => each?.engineering_objects_erased)).toStrictEqual([12, 0, 0])
  })

  it('shows the versions deleted', () => {
    shownWith({ engineering_objects_erased: 12 })
    expect(screen.getByText(SHOWN)).toBeInTheDocument()
  })

  it('shows nothing at 0', () => {
    shownWith({})
    expect(screen.queryByText(/^Engineering run files/)).not.toBeInTheDocument()
  })
})

describe('an erasure\'s voice sessions', () => {
  const VOICE = 'Voice sessions deleted, every version of their files (their evidence cited an erased review): 3'

  it('reads the count from the job row, absent or malformed reading as 0', () => {
    const [counted, absent, odd] = normalizeErasureJobs({ jobs: [
      { job_id: 'er_a', ...ROW, voice_sessions_erased: 3 },
      { job_id: 'er_b', ...ROW },
      { job_id: 'er_c', ...ROW, voice_sessions_erased: 'three' },
    ] })
    expect([counted, absent, odd].map((each) => each?.voice_sessions_erased)).toStrictEqual([3, 0, 0])
  })

  it('shows the sessions deleted', () => {
    shownWith({ voice_sessions_erased: 3 })
    expect(screen.getByText(VOICE)).toBeInTheDocument()
  })

  it('shows nothing at 0', () => {
    shownWith({})
    expect(screen.queryByText(/^Voice sessions deleted/)).not.toBeInTheDocument()
  })
})
