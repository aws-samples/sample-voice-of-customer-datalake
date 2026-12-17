/**
 * The condition of a scheduled job's run record (lib/utils/scheduled-run-grant.ts `grantScheduledRunRecord`,
 * lambda/shared/scheduled_runs.py; 3h-M1 item 6): a PutItem of voc-aggregates' `MIGRATION#job_runs` rows held to a run
 * row's fields, no value returned. A file of its own, so the tests of the six roles that hold it import it alone.
 */
export const SCHEDULED_RUN_RECORD_CONDITION = {
  'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['MIGRATION#job_runs'] },
  'ForAllValues:StringEquals': {
    'dynamodb:Attributes': ['pk', 'sk', 'job', 'started_at', 'ends_by', 'ended_at', 'ttl', 'waiting_since'],
  },
  StringEqualsIfExists: { 'dynamodb:ReturnValues': ['NONE'] },
} as const;
