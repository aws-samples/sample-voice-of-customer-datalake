/**
 * @fileoverview An erasure job's report as the API computed it (8.00.00, tenet 4: `GET /settings/erasure` `report`,
 * lambda/shared/erasure_outcome.py), read leniently: a row whose report this build cannot read, or an older server's
 * row without one, is reported by the same rules here (erasureOutcome.ts `jobReport`, held equal to the server's by
 * erasureOutcome.lockstep.test.ts). The API's report reads more than the panel holds: the jobs around one page, and
 * the deployment's owed lineage row (a daily retention window's replay).
 *
 * @module components/SourcesManager/erasureServerReport
 */
import { z } from 'zod'
import { LINEAGE_OWED_REASONS } from '../../api/sourceProfilesApi'
import type { ErasureJob } from '../../api/sourceProfilesApi'
import { jobReport } from './erasureOutcome'
import type { FollowUp, JobOutcome, JobReport, Resolved } from './erasureOutcome'

const count = z.number().int().nonnegative()
const plain = <K extends string>(kind: K) => z.object({ kind: z.literal(kind) })

const StepSchema = z.discriminatedUnion('kind', [
  z.object({ kind: z.literal('malformedRows'), malformed: count }),
  z.object({ kind: z.literal('indexRowsKeptAgain'), kept: count }),
  z.object({ kind: z.literal('malformedProjectIds'), ids: count }),
  z.object({ kind: z.literal('participants'), kept: count }),
  plain('deploymentProjects'),
  plain('agentMemory'),
  z.object({ kind: z.literal('agentMemoryAccounts'), accounts: count }),
  plain('boardBallots'),
  z.object({ kind: z.literal('boardBallotsAccounts'), accounts: count }),
  z.object({ kind: z.literal('engineeringRuns'), runs: count }),
  z.object({ kind: z.literal('engineeringRunsHeld'), runs: count, holding: z.array(z.string()), more: z.boolean() }),
  z.object({ kind: z.literal('unverifiedAccounts'), accounts: count }),
  z.object({ kind: z.literal('lineageOwed'), code: z.enum(LINEAGE_OWED_REASONS).optional(), reason: z.string() }),
  plain('filesToReview'),
])

const RESOLVED = ['lineage', 'malformedRows', 'indexRowsKeptAgain', 'participants', 'deploymentProjects', 'agentMemory',
  'agentMemoryAccounts', 'boardBallots', 'boardBallotsAccounts', 'unverifiedAccounts', 'engineeringRuns',
  'engineeringRunsHeld'] as const satisfies readonly Resolved[]
const OUTCOMES = ['queued', 'running', 'completed', 'failed', 'operator', 'rerun', 'verifiedAddress', 'filesToReview',
  'lineageOwed'] as const satisfies readonly JobOutcome[]

const ReportSchema = z.object({
  steps: z.array(StepSchema),
  resolved: z.array(z.enum(RESOLVED)),
  rerun_done: z.boolean(),
  outcome: z.enum(OUTCOMES),
})

/** The API's report of `raw` (its `report` field), or null when it has none this build can read. */
export function serverReport(raw: unknown): JobReport | null {
  const parsed = ReportSchema.safeParse(raw)
  if (!parsed.success) return null
  const steps: FollowUp[] = parsed.data.steps
  return { steps, resolved: parsed.data.resolved, rerunDone: parsed.data.rerun_done, outcome: parsed.data.outcome }
}

/** `job`'s report: the API's, else the same rules over `jobs` (its scope's list). */
export function reportOf(job: ErasureJob, jobs: readonly ErasureJob[]): JobReport {
  return serverReport(job.report) ?? jobReport(job, jobs)
}
