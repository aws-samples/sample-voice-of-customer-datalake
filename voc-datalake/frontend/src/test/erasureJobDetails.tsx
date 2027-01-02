/**
 * @fileoverview The erasure panel's job details as an admin sees them, for a completed erasure by email whose job row
 * holds `counts` (the SourcesManager counters' tests).
 */
import { render } from '@testing-library/react'
import { ErasureJobDetails } from '../components/SourcesManager/erasureParts'
import { jobReport } from '../components/SourcesManager/erasureOutcome'
import { normalizeErasureJob } from '../api/sourceProfilesApi'

/** A completed erasure by email's row, before its counts. */
export const COMPLETED_EMAIL_ERASURE = { status: 'completed', field: 'email', value_hash: 'h' }

/** The job's details rendered for a completed job row with `counts`. */
export function renderErasureDetailsWith(counts: Record<string, unknown>): void {
  const job = normalizeErasureJob({ job: { job_id: 'er_d', ...COMPLETED_EMAIL_ERASURE, ...counts } })
  if (job === null) throw new Error('the fixture job did not normalize')
  render(<ErasureJobDetails job={job} report={jobReport(job)} />)
}
