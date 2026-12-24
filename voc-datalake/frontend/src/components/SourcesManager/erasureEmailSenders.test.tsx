/**
 * @fileoverview 7.473.00: an erasure by email deletes the email inbox's per-sender counter rows of the address
 * (lambda/jobs/retention/email_senders.py): the job's `email_senders` phase and its `email_sender_rows_deleted` count
 * are read from the job row and the count is shown in the job's details, as the other people phases' counts are.
 */
import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { ErasureJobDetails } from './erasureParts'
import { normalizeErasureJob, normalizeErasureJobs } from '../../api/sourceProfilesApi'
import { jobReport } from './erasureOutcome'

const job = { job_id: 'er_0123456789ab', status: 'running', field: 'email', value_hash: 'abc', deleted_items: 0 }

/** The fixture job, completed with `count` sender rows deleted, as the panel reads it. */
function completedJob(count: number) {
  const done = normalizeErasureJob({ job: { ...job, status: 'completed', email_sender_rows_deleted: count } })
  if (done === null) throw new Error('fixture job did not normalize')
  return done
}

describe('the email inbox sender rows of an erasure by email', () => {
  it('reads the job\'s email_senders phase', () => {
    const [running] = normalizeErasureJobs({ jobs: [{ ...job, phase: 'email_senders' }] })
    expect(running?.phase).toBe('email_senders')
  })

  it('reads the deleted sender rows\' count, absent or malformed reading as 0', () => {
    const [counted, before, odd] = normalizeErasureJobs({ jobs: [
      { ...job, email_sender_rows_deleted: 3 },
      { ...job, job_id: 'er_2' },
      { ...job, job_id: 'er_3', email_sender_rows_deleted: 'three' },
    ] })
    expect([counted?.email_sender_rows_deleted, before?.email_sender_rows_deleted, odd?.email_sender_rows_deleted])
      .toStrictEqual([3, 0, 0])
  })

  it('shows the count in the job\'s details once above 0', () => {
    const done = completedJob(3)
    render(<ErasureJobDetails job={done} report={jobReport(done)} />)
    expect(screen.getByText('Email inbox sender counts deleted: 3')).toBeInTheDocument()
  })

  it('shows no count when the job deleted no sender row', () => {
    const done = completedJob(0)
    render(<ErasureJobDetails job={done} report={jobReport(done)} />)
    expect(screen.queryByText(/Email inbox sender counts deleted/)).not.toBeInTheDocument()
  })
})
