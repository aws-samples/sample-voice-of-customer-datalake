/**
 * The condition of a scheduled job's run record (lib/utils/scheduled-run-grant.ts `grantScheduledRunRecord`,
 * lambda/shared/scheduled_runs.py; 3h-M1 item 6): a PutItem of voc-aggregates' rows in the job's own partition,
 * `MIGRATION#job_runs#<job>` (8.00.00), held to a run row's fields, no value returned. A file of its own, so the tests
 * of the roles that hold it import it alone.
 */
import type { ScheduledJob } from '../utils/scheduled-run-grant';

export function scheduledRunRecordCondition(job: ScheduledJob) {
  return {
    'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [`MIGRATION#job_runs#${job}`] },
    'ForAllValues:StringEquals': {
      'dynamodb:Attributes': ['pk', 'sk', 'job', 'started_at', 'ends_by', 'ended_at', 'ttl', 'waiting_since'],
    },
    StringEqualsIfExists: { 'dynamodb:ReturnValues': ['NONE'] },
  } as const;
}
