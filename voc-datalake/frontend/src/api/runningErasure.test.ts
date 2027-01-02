/**
 * (8.00.00, FX5) The running erasure read from a refused start's 409 (its body's `running_job`, carried by the client's
 * `apiErrorFor`) and from a scope's job list.
 */
import { describe, expect, it } from 'vitest'
import { apiErrorFor } from './client'
import { normalizeErasureJobs } from './sourceProfilesApi'
import { runningErasureIn, runningErasureOf } from './runningErasure'
import { ApiError } from '../lib/errors'

const ERROR = 'An erasure is already running in this workspace; wait for it to finish'
const JOB = { job_id: 'er_00000000abcd', started_at: '2026-12-30T09:40:09+00:00', phase: 'exports',
  waiting_until: '2026-12-30T09:56:09+00:00' }

function conflict(body: unknown): Promise<ApiError> {
  return apiErrorFor(new Response(JSON.stringify(body), { status: 409 }))
}

describe('runningErasureOf', () => {
  it('reads the erasure a 409 body names, through the client', async () => {
    const error = await conflict({ success: false, error: ERROR, running_job: JOB })
    expect(error.message).toBe(ERROR)
    expect(runningErasureOf(error)).toStrictEqual({ jobId: JOB.job_id, startedAt: JOB.started_at, stage: 'waiting',
      waitingUntil: JOB.waiting_until })
  })

  it('names the stage from the phase when nothing waits', async () => {
    const items = await conflict({ success: false, error: ERROR, running_job: { job_id: JOB.job_id, phase: 'items' } })
    expect(runningErasureOf(items)?.stage).toBe('items')
    const other = await conflict({ success: false, error: ERROR, running_job: { job_id: JOB.job_id, phase: 'boards' } })
    expect(runningErasureOf(other)?.stage).toBe('other')
    const starting = await conflict({ success: false, error: ERROR, running_job: { job_id: JOB.job_id } })
    expect(runningErasureOf(starting)?.stage).toBe('starting')
  })

  it.each([
    ['no running_job', { success: false, error: ERROR }],
    ['a malformed job id', { success: false, error: ERROR, running_job: { job_id: 'jane@example.com' } }],
    ['a list, not an object', { success: false, error: ERROR, running_job: [JOB] }],
  ])('is null for a 409 with %s', async (_name, body) => {
    expect(runningErasureOf(await conflict(body))).toBeNull()
  })

  it('is null for another status or a non-API error', () => {
    expect(runningErasureOf(new ApiError(400, ERROR, undefined, undefined, undefined, undefined, JOB))).toBeNull()
    expect(runningErasureOf(new Error(ERROR))).toBeNull()
  })
})

describe('runningErasureIn', () => {
  const base = { field: 'author', value_hash: 'f'.repeat(64), started_by: 'admin', created_at: '2026-12-30T09:40:00Z' }

  it('is the newest live job: a queued one starting, from its creation', () => {
    const jobs = normalizeErasureJobs({ jobs: [{ ...base, job_id: 'er_00000000aaaa', status: 'queued' },
      { ...base, job_id: 'er_00000000bbbb', status: 'running', phase: 'items' }] })
    expect(runningErasureIn(jobs)).toStrictEqual({ jobId: 'er_00000000aaaa', startedAt: base.created_at, stage: 'starting',
      waitingUntil: undefined })
  })

  it('reads a running job from its claim and its wait, and an unnamed phase as another one', () => {
    const waiting = normalizeErasureJobs({ jobs: [{ ...base, ...JOB, status: 'running' }] })
    expect(runningErasureIn(waiting)).toStrictEqual({ jobId: JOB.job_id, startedAt: JOB.started_at, stage: 'waiting',
      waitingUntil: JOB.waiting_until })
    const unnamed = normalizeErasureJobs({ jobs: [{ ...base, job_id: JOB.job_id, status: 'running', phase: 'quarantine' }] })
    expect(runningErasureIn(unnamed)?.stage).toBe('other')
  })

  it('is null when every job has ended', () => {
    expect(runningErasureIn(normalizeErasureJobs({ jobs: [{ ...base, job_id: JOB.job_id, status: 'completed' }] }))).toBeNull()
  })
})
