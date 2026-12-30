/**
 * @fileoverview The erasure running in a scope, as the person erasure panel names it (8.00.00, FX5): from its job
 * list (a queued or running job) or from a refused start's 409, whose body names the one holding the workspace's
 * one-live-erasure lock (`running_job: {job_id, started_at, phase?, waiting_until?}`, lambda/shared/erasure_jobs.py
 * `running_job`; never what it erases). Both read as one `RunningErasure`.
 *
 * @module api/runningErasure
 */
import { z } from 'zod'
import { ApiError } from '../lib/errors'
import { isLiveErasure } from './sourceProfilesApi'
import type { ErasureJob } from './sourceProfilesApi'

/** Where a running erasure is, in the words the panel has: not started yet (queued, or no phase recorded), erasing
 *  reviews, clearing exports, waiting for a running export to end (`waiting_until`), or any other phase. */
export type ErasureStage = 'starting' | 'items' | 'exports' | 'waiting' | 'other'

/** A running erasure: when it started (its claim, else its creation), its stage and, while it waits, until when. */
export interface RunningErasure {
  readonly jobId: string
  readonly startedAt: string | undefined
  readonly stage: ErasureStage
  readonly waitingUntil: string | undefined
}

const optionalText = z.string().min(1).max(64).optional().catch(undefined)
/** The worker's job id (lambda/jobs/retention/runs.py `ERASURE_JOB_ID_RE`). */
const RunningJobSchema = z.object({
  job_id: z.string().regex(/^er_[0-9a-f]{12}$/),
  started_at: optionalText,
  phase: optionalText,
  waiting_until: optionalText,
})

const HTTP_CONFLICT = 409

function stageOf(phase: string | undefined, waitingUntil: string | undefined): ErasureStage {
  if (waitingUntil !== undefined) return 'waiting'
  if (phase === undefined) return 'starting'
  return phase === 'items' || phase === 'exports' ? phase : 'other'
}

/** The erasure a refused start's 409 names, or null (another failure, or a 409 that names none: an older server, or
 *  rows it could not read). */
export function runningErasureOf(error: unknown): RunningErasure | null {
  if (!(error instanceof ApiError) || error.status !== HTTP_CONFLICT) return null
  const parsed = RunningJobSchema.safeParse(error.runningJob)
  if (!parsed.success) return null
  const { job_id: jobId, started_at: startedAt, phase, waiting_until: waitingUntil } = parsed.data
  return { jobId, startedAt, stage: stageOf(phase, waitingUntil), waitingUntil }
}

/** The newest live job of a scope's list (the list is newest first), or null. A queued job is still starting; a
 *  running one whose phase this app has no name for reads as any other phase. */
export function runningErasureIn(jobs: readonly ErasureJob[]): RunningErasure | null {
  const live = jobs.find(isLiveErasure)
  if (live === undefined) return null
  const stage = live.status === 'queued' ? 'starting' : stageOf(live.phase ?? 'other', live.waiting_until)
  return {
    jobId: live.job_id,
    startedAt: live.started_at ?? (live.created_at === '' ? undefined : live.created_at),
    stage,
    waitingUntil: live.waiting_until,
  }
}
