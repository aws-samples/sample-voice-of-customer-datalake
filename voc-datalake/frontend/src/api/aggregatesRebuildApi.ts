/**
 * @fileoverview Replay limits (8.00.00): what a reprocess job changed, item by item, and the rebuild of a scope's
 * counters an admin starts from the app (lambda/shared/aggregates_rebuild_routes.py; docs/categories.md,
 * docs/processing-pipeline.md).
 *
 * - `GET /settings/categories/reprocess/{job_id}/changes`: the job's comparison, the first reviews it rewrote with
 *   each changed field before and after (a review's words are named, never copied).
 * - `POST /settings/aggregates/rebuild {date_from, date_to}` (202) and `GET /settings/aggregates/rebuild`: the
 *   scope's newest rebuild and its newest daily check (the daily aggregates reconciliation's result).
 *
 * The scope is the editor's (workspace/configScope.ts), as the reprocess job's. Every answer goes through a lenient
 * Zod schema: the panel polls while a rebuild runs, so a drifted field must not crash the poll.
 *
 * @module api/aggregatesRebuildApi
 */
import { z } from 'zod'
import type { RequestScope } from './baseUrl'
import { fetchApi } from './client'
import { post } from './requestKit'

const count = z.number().int().nonnegative().catch(0)
const optionalText = z.string().optional().catch(undefined)
const figure = z.number().catch(0)

/** A list whose rows each parse with `schema`; a row that does not is dropped, never the whole list. */
function lenientList<T>(schema: z.ZodType<T>) {
  return z.array(z.unknown()).catch([]).transform((rows) => rows.flatMap((row) => {
    const parsed = schema.safeParse(row)
    return parsed.success ? [parsed.data] : []
  }))
}

const JOB_STATUSES = ['queued', 'running', 'completed', 'failed', 'cancelled'] as const
type RebuildStatus = typeof JOB_STATUSES[number]
const TERMINAL: ReadonlySet<RebuildStatus> = new Set(['completed', 'failed', 'cancelled'])

/** The widest range one rebuild covers (`MAX_RANGE_DAYS` in lambda/shared/aggregates_rebuild_jobs.py). */
export const MAX_REBUILD_DAYS = 92

const RebuildJobSchema = z.object({
  job_id: z.string().min(1),
  // An unknown status reads as failed: a panel must never poll forever on a state it cannot recognise.
  status: z.enum(JOB_STATUSES).catch('failed'),
  date_from: z.string().catch(''),
  date_to: z.string().catch(''),
  days_total: count,
  days_done: count,
  items: count,
  rows_written: count,
  rows_unchanged: count,
  rows_zeroed: count,
  rows_conflicted: count,
  days_unsettled: count,
  days_too_large: count,
  days_empty: count,
  started_by: z.string().catch(''),
  created_at: z.string().catch(''),
  finished_at: optionalText,
  current_day: optionalText,
  error: optionalText,
})
export type RebuildJob = z.infer<typeof RebuildJobSchema>

const CHECK_STATUSES = ['match', 'mismatch', 'unsettled', 'too_large'] as const

const MismatchSchema = z.object({
  pk: z.string().catch(''),
  day: z.string().catch(''),
  field: z.string().catch(''),
  stored: figure,
  expected: figure,
})

const CheckSchema = z.object({
  day: z.string().catch(''),
  checked_at: z.string().catch(''),
  // A status this app does not know reads as a mismatch, so it is looked at rather than taken as a match.
  status: z.enum(CHECK_STATUSES).catch('mismatch'),
  items: count,
  rows_checked: count,
  mismatched_rows: count,
  mismatches: lenientList(MismatchSchema),
  repair: z.string().nullable().optional().catch(null).transform((value) => value ?? null),
})
export type AggregatesCheck = z.infer<typeof CheckSchema>

interface RebuildState {
  job: RebuildJob | null
  lastCheck: AggregatesCheck | null
}

const EnvelopeSchema = z.object({ job: z.unknown().optional(), last_check: z.unknown().optional() }).catch({})

function parsedOrNull<T>(schema: z.ZodType<T>, value: unknown): T | null {
  const parsed = schema.safeParse(value)
  return parsed.success ? parsed.data : null
}

export function normalizeRebuildState(raw: unknown): RebuildState {
  const { job, last_check: lastCheck } = EnvelopeSchema.parse(raw)
  return { job: parsedOrNull(RebuildJobSchema, job), lastCheck: parsedOrNull(CheckSchema, lastCheck) }
}

export function isTerminalRebuild(job: Pick<RebuildJob, 'status'>): boolean {
  return TERMINAL.has(job.status)
}

const FieldChangeSchema = z.object({
  field: z.string().catch(''),
  values_kept: z.boolean().catch(false),
  before: z.unknown().optional(),
  after: z.unknown().optional(),
})
const ItemChangeSchema = z.object({
  feedback_id: z.string().catch(''),
  source_platform: z.string().catch(''),
  fields: z.array(FieldChangeSchema).catch([]),
})

const ChangesSchema = z.object({
  job_id: z.string().catch(''),
  items: lenientList(ItemChangeSchema),
  total: count,
  kept_limit: count,
  truncated: z.boolean().catch(false),
})
export type ReprocessChanges = z.infer<typeof ChangesSchema>

export function normalizeChanges(raw: unknown): ReprocessChanges {
  return ChangesSchema.parse(raw)
}

export interface RebuildRange { date_from: string; date_to: string }

const REBUILD = '/settings/aggregates/rebuild'

export const rebuildStateKey = () => ['aggregates-rebuild'] as const
export const reprocessChangesKey = (jobId: string) => ['category-reprocess-changes', jobId] as const

export const aggregatesRebuildApi = {
  getState: async (scope: RequestScope = 'workspace'): Promise<RebuildState> =>
    normalizeRebuildState(await fetchApi<unknown>(REBUILD, { method: 'GET' }, scope)),

  start: async (range: RebuildRange, scope: RequestScope = 'workspace'): Promise<RebuildJob | null> =>
    normalizeRebuildState(await fetchApi<unknown>(REBUILD, post(range), scope)).job,

  getChanges: async (jobId: string, scope: RequestScope = 'workspace'): Promise<ReprocessChanges> =>
    normalizeChanges(await fetchApi<unknown>(
      `/settings/categories/reprocess/${encodeURIComponent(jobId)}/changes`, { method: 'GET' }, scope)),
}
