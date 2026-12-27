/**
 * The scheduled jobs' running rows (lambda/shared/scheduled_runs.py, 3h-M1 item 6; docs/multi-workspace.md
 * "Quiescence"): a job writes a row of its run of the deployment's branch in voc-aggregates, in its own partition,
 * before it reads the migration's freeze, then puts it again as ended, so the migration sees a run already under way. The rows sit beside
 * the migration's lock and its runs' record (`MIGRATION#lock`, `MIGRATION#runs`), operational rows that expire
 * (`ttl`), never a workspace's and never customer data.
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import type * as iam from 'aws-cdk-lib/aws-iam';

import { grantKeyScopedWrites } from './table-write-grants';

/** The head of each job's runs' partition, `MIGRATION#job_runs#<job>` (LOCKSTEP with scheduled_runs.py
 *  `RUNS_PARTITION_PREFIX`). One partition per job since 8.00.00, so each job's PutItem is held to its own rows: before,
 *  every job's rows shared `MIGRATION#job_runs`, and one job's role could overwrite another's live row (IAM cannot pin
 *  the sort key). */
export const SCHEDULED_RUNS_PARTITION_PREFIX = 'MIGRATION#job_runs#';
/** The jobs that record their deployment runs (LOCKSTEP with scheduled_runs.py `RECORDED_JOBS`; voc-retention's
 *  `retention_window` writes its rows through its own table-wide grant). */
export type ScheduledJob = 'memory_scanner' | 'memory_retention' | 'briefing_dispatch' | 'agent_heartbeat'
  | 'cost_rollup' | 'adoption_rollup' | 'radar_scan' | 'aggregates_check';

/** `job`'s runs' partition (scheduled_runs.py `runs_partition`). */
export function scheduledRunsPartition(job: ScheduledJob | 'retention_window'): string {
  return `${SCHEDULED_RUNS_PARTITION_PREFIX}${job}`;
}
/** What a run row's puts write (LOCKSTEP with scheduled_runs.py `deployment_run` and `RunRow`): the key, the job, its
 *  start, when it can no longer be running, when it ended, the row's ttl, and (7.612.00) since when its run only waits
 *  for the migration lock (`WAITING`: a daily window's tries, not counted as a run under way). */
const SCHEDULED_RUN_ATTRIBUTES = [
  'pk', 'sk', 'job', 'started_at', 'ends_by', 'ended_at', 'ttl', 'waiting_since',
] as const;

/** PutItem of a run's row in `job`'s own partition ({@link scheduledRunsPartition}) only, its fields only and no value
 *  returned, with the key actions a write needs: nothing else of the table (no other job's rows), no delete (TTL
 *  removes the rows) and no read. */
export function grantScheduledRunRecord(role: iam.IRole, aggregatesTable: dynamodb.ITable, job: ScheduledJob): void {
  grantKeyScopedWrites(aggregatesTable, role, ['PutItem'], [scheduledRunsPartition(job)], SCHEDULED_RUN_ATTRIBUTES,
    { noReturnValues: true });
}
