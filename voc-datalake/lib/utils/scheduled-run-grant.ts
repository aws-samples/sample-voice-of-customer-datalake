/**
 * The scheduled jobs' running rows (lambda/shared/scheduled_runs.py, 3h-M1 item 6; docs/multi-workspace.md
 * "Quiescence"): a job writes a row of its run of the deployment's branch in voc-aggregates before it reads the
 * migration's freeze, then puts it again as ended, so the migration sees a run already under way. The rows sit beside
 * the migration's lock and its runs' record (`MIGRATION#lock`, `MIGRATION#runs`), operational rows that expire
 * (`ttl`), never a workspace's and never customer data.
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import type * as iam from 'aws-cdk-lib/aws-iam';

import { grantKeyScopedWrites } from './table-write-grants';

/** The runs' partition (LOCKSTEP with lambda/shared/scheduled_runs.py `RUNS_PARTITION`). */
export const SCHEDULED_RUNS_PARTITION = 'MIGRATION#job_runs';
/** What a run row's puts write (LOCKSTEP with scheduled_runs.py `deployment_run` and `RunRow`): the key, the job, its
 *  start, when it can no longer be running, when it ended, the row's ttl, and (7.612.00) since when its run only waits
 *  for the migration lock (`WAITING`: a daily window's tries, not counted as a run under way). */
const SCHEDULED_RUN_ATTRIBUTES = [
  'pk', 'sk', 'job', 'started_at', 'ends_by', 'ended_at', 'ttl', 'waiting_since',
] as const;

/** PutItem of a run's row in {@link SCHEDULED_RUNS_PARTITION} only, its fields only and no value returned, with the
 *  key actions a write needs: nothing else of the table, no delete (TTL removes the rows) and no read. */
export function grantScheduledRunRecord(role: iam.IRole, aggregatesTable: dynamodb.ITable): void {
  grantKeyScopedWrites(aggregatesTable, role, ['PutItem'], [SCHEDULED_RUNS_PARTITION], SCHEDULED_RUN_ATTRIBUTES,
    { noReturnValues: true });
}
