/**
 * The counters' two workers (VocProcessingStack, 8.00.00; docs/processing-pipeline.md; handlers in
 * lambda/jobs/aggregates_check/, which recount with the aggregator's own bucketing, shared/counter_dimensions.py, so no `aggregator/` in their bundle):
 *
 * - `voc-aggregates-check`, the daily aggregates reconciliation (G134, handler.py): at 04:20 UTC (an EventBridge rule:
 *   pay per use, on by default) it recounts yesterday's counters of the deployment and every active workspace from
 *   yesterday's stored items and compares them with the stored rows. It rewrites nothing. Least privilege:
 *     - voc-feedback: Query of `gsi1-by-date` only, on the day partitions `DATE#*` and `WS#<one id>#DATE#*`;
 *     - voc-aggregates: GetItem and BatchGetItem held by `dynamodb:LeadingKeys` to the counter rows (`METRIC#*`,
 *       `WS#<one id>#METRIC#*`) and its own result rows; PutItem of its result rows only (`AGGREGATES_CHECK`,
 *       `WS#<one id>#AGGREGATES_CHECK`); its run row for the migration (`grantScheduledRunRecord`);
 *     - voc-workspaces: the listing partition `WORKSPACES` (an id and a status), the migration's freeze and the
 *       cut-over's mark;
 *     - its own async invoke (a hand-over of the rest of a day), the Core key. No Scan, no update, no delete.
 * - `voc-aggregates-rebuild`, the rebuild an admin starts from Administration (G135, rebuild.py; the settings API
 *   invokes it by name): one scope and date range per job. Least privilege:
 *     - voc-feedback: the same day Query;
 *     - voc-aggregates: Query of `gsi2-by-workspace-counter` on `COUNTERS` and `WS#<one id>#COUNTERS` (the scope's
 *       counter rows, keys only; no Scan since 8.00.00, review cdk-01), GetItem and BatchGetItem; PutItem only on `METRIC#*` and `WS#<one id>#METRIC#*` (the
 *       counters, absolute and conditional); UpdateItem only on the job partitions (`JOB#category_reprocess`,
 *       `WS#<one id>#JOB#category_reprocess`: claim, checkpoint, finish, the replay lock) and the scope's
 *       `METRIC#meta` (the earliest-date watermark, the data version);
 *     - voc-workspaces: a workspace's status (it stops for one being deleted);
 *     - voc-agents: GetItem of the layout backfills' marks (`PLAN#registry_backfill`: a deployment job waits for the
 *       deployment counters' mark, lambda/jobs/retention/layout_backfills.py);
 *     - its own async invoke, the Core key, the `jobs` publish (its end notice: the namespace's managed policy and
 *       `REALTIME_HTTP_DNS`, given by lib/stacks/daily-rollups.ts `grantRealtimePublish`, pinned by
 *       agent-runtime-realtime.test.ts). No delete anywhere.
 *   (8.00.00, G114) It also runs once a day at 05:10 UTC (an EventBridge rule, `{mode: after_cancel}`: pay per use) to
 *   rebuild the days a cancelled workspace delete left stale (after_cancel.py; its grants: `grantAfterCancel`).
 * Neither has reserved concurrency (free; one rebuild per scope by the lock; the check is one run a day). No async
 * retry: the check's next day reads again, a rebuild's job row says how it ended.
 */
import * as cdk from 'aws-cdk-lib';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as events from 'aws-cdk-lib/aws-events';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as logs from 'aws-cdk-lib/aws-logs';
import { Construct } from 'constructs';

import { AGGREGATES_CHECK_FUNCTION_BASE_NAME, AGGREGATES_REBUILD_FUNCTION_BASE_NAME } from '../utils/function-names';
import { LOG_RETENTION } from '../utils/log-retention';
import { grantScheduledRunRecord } from '../utils/scheduled-run-grant';
import { grantKeyScopedWrites, projectedQuery } from '../utils/table-write-grants';
import {
  createDailyJob, type DailyJobProps, grantInvokeByName, jobLambdaCode, scheduleWorker, workerRole,
} from '../utils/worker-lambda';
import {
  grantMigrationFreezeRead, grantMigrationMarkRead, grantWorkspaceAttributeRead, grantWorkspaceStatusRead,
} from '../utils/workspace-resolution-grants';
import { WORKSPACE_ID_PATTERN } from './core-buckets';
import { LAYOUT_BACKFILL_MARK_PARTITION } from './retention-layout-backfills';
import { WORKSPACE_DATE_PARTITIONS } from './workspace-export-worker';

const CHECK_MEMORY_MB = 512;
const REBUILD_MEMORY_MB = 1024;
const FEEDBACK_BY_DATE_INDEX = 'gsi1-by-date';
const WORKSPACE_COUNTER_INDEX = 'gsi2-by-workspace-counter';
/** The day partitions of gsi1-by-date both workers Query: the deployment's and one workspace's. */
export const DAY_PARTITIONS = ['DATE#*', WORKSPACE_DATE_PARTITIONS];
/** The counter rows (lambda/shared/metric_keys.py), the deployment's and one workspace id's. */
export const COUNTER_PARTITIONS = ['METRIC#*', `WS#${WORKSPACE_ID_PATTERN}#METRIC#*`];
/** The check's result rows (lambda/shared/aggregates_check.py `check_partition`). */
export const CHECK_PARTITIONS = ['AGGREGATES_CHECK', `WS#${WORKSPACE_ID_PATTERN}#AGGREGATES_CHECK`];
/** The replay jobs' partitions (lambda/shared/reprocess_jobs.py `job_partition`), where a rebuild's job row lives. */
export const JOB_PARTITIONS = ['JOB#category_reprocess', `WS#${WORKSPACE_ID_PATTERN}#JOB#category_reprocess`];
/** The scope's watermark and data version (lambda/shared/earliest_date.py `meta_partition`). */
export const META_PARTITIONS = ['METRIC#meta', `WS#${WORKSPACE_ID_PATTERN}#METRIC#meta`];
/** The counters index partitions (lambda/shared/metric_keys.py `counter_listing_partition`): the deployment's and one
 *  workspace id's. */
const COUNTER_LISTING_PARTITIONS = ['COUNTERS', `WS#${WORKSPACE_ID_PATTERN}#COUNTERS`];
/** (8.00.00, G114) The daily run after cancelled workspace deletes (lambda/jobs/aggregates_check/after_cancel.py, LOCKSTEP:
 * `MODE`, `ROW_ATTRIBUTES`; the stale days: lambda/shared/stale_counter_days.py). At 05:10 UTC, after the check. */
export const AFTER_CANCEL_MODE = 'after_cancel';
const AFTER_CANCEL_DAILY = { hour: '5', minute: '10' };
/** The delete job rows' partition in voc-workspaces (lambda/shared/workspace_deletes.py `JOB_PARTITION`). */
const DELETE_JOB_PARTITION = 'WSDELETE';
/** What the run reads of a cancelled delete's job row (after_cancel.py `ROW_ATTRIBUTES`). */
export const AFTER_CANCEL_ROW_ATTRIBUTES = ['pk', 'sk', 'status', 'workspace_id', 'counters_rebuild', 'deleting_at',
  'cancelled_at'];
/** What it reads of a workspace's stale days row (`WSDELETE` / `{ws}#STALE`). */
export const STALE_DAYS_READ_ATTRIBUTES = ['pk', 'sk', 'stale_days'];
/** What it writes: the job row's `counters_rebuild`, the stale days (taken out, or a pre-8.00.00 delete's added). */
export const AFTER_CANCEL_WRITE_ATTRIBUTES = ['pk', 'sk', 'counters_rebuild', 'stale_days'];
/** A workspace's job partition (the rebuild jobs it starts: their rows, and the replay lock a dead holder frees). */
const WORKSPACE_JOB_PARTITION = `WS#${WORKSPACE_ID_PATTERN}#JOB#category_reprocess`;
/** The partition of voc-workspaces that lists every workspace (lambda/shared/platform_workspaces.py `LISTING_PK`). */
const WORKSPACE_LISTING_PK = 'WORKSPACES';

export interface AggregatesWorkersProps extends DailyJobProps {
  feedbackTable: dynamodb.ITable;
  workspacesTable: dynamodb.ITable;
}

/** The rebuild's: voc-agents too, for the layout backfills' marks. */
export interface AggregatesRebuildWorkerProps extends AggregatesWorkersProps {
  agentsTable: dynamodb.ITable;
}

function dayQuery(role: iam.IRole, feedbackTable: dynamodb.ITable): void {
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'QueryFeedbackDays',
    actions: ['dynamodb:Query'],
    resources: [`${feedbackTable.tableArn}/index/${FEEDBACK_BY_DATE_INDEX}`],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': DAY_PARTITIONS } },
  }));
}

function keyedReads(role: iam.IRole, sid: string, aggregatesTable: dynamodb.ITable, partitions: string[]): void {
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid,
    actions: ['dynamodb:GetItem', 'dynamodb:BatchGetItem'],
    resources: [aggregatesTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': partitions } },
  }));
}

function workerEnvironment(props: AggregatesWorkersProps): Record<string, string> {
  return {
    FEEDBACK_TABLE: props.feedbackTable.tableName,
    AGGREGATES_TABLE: props.aggregatesTable.tableName,
    WORKSPACES_TABLE: props.workspacesTable.tableName,
  };
}

/** (8.00.00, G114) What the daily run after cancelled deletes adds to the rebuild worker's role, no delete anywhere:
 * - voc-workspaces: a Query of the delete rows' partition `WSDELETE`, projected to the job row's state; a GetItem there
 *   of the stale days alone; an UpdateItem there of `counters_rebuild` and `stale_days` alone, nothing returned (IAM
 *   cannot pin the sort key: the code writes the job row's `counters_rebuild` only while it has one, and the
 *   `{ws}#STALE` rows);
 * - voc-aggregates: GetItem and PutItem of a workspace's job rows (a rebuild job it starts, read back the next day; the
 *   replay lock's dead-holder check); the lock's UpdateItem is the worker's own grant. */
function grantAfterCancel(role: iam.IRole, props: AggregatesWorkersProps): void {
  const workspacesArn = props.workspacesTable.tableArn;
  role.addToPrincipalPolicy(projectedQuery('QueryCancelledDeletes', workspacesArn, [DELETE_JOB_PARTITION],
    AFTER_CANCEL_ROW_ATTRIBUTES));
  grantWorkspaceAttributeRead(role, props.workspacesTable, STALE_DAYS_READ_ATTRIBUTES, [DELETE_JOB_PARTITION]);
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'UpdateCountersRebuildAfterCancel',
    actions: ['dynamodb:UpdateItem'],
    resources: [workspacesArn],
    conditions: {
      'ForAllValues:StringEquals': { 'dynamodb:LeadingKeys': [DELETE_JOB_PARTITION],
        'dynamodb:Attributes': AFTER_CANCEL_WRITE_ATTRIBUTES },
      StringEqualsIfExists: { 'dynamodb:ReturnValues': 'NONE' },
    },
  }));
  keyedReads(role, 'ReadWorkspaceRebuildJobs', props.aggregatesTable, [WORKSPACE_JOB_PARTITION]);
  grantKeyScopedWrites(props.aggregatesTable, role, ['PutItem'], [WORKSPACE_JOB_PARTITION]);
}

/** The daily aggregates reconciliation (G134). */
export function createAggregatesCheckWorker(scope: Construct, id: string, props: AggregatesWorkersProps): lambda.Function {
  const functionName = props.uniqueName(AGGREGATES_CHECK_FUNCTION_BASE_NAME);
  return createDailyJob(scope, id, props, {
    job: 'aggregates_check', baseName: AGGREGATES_CHECK_FUNCTION_BASE_NAME, fnId: 'AggregatesCheck',
    memorySize: CHECK_MEMORY_MB, daily: { hour: '4', minute: '20' }, partitions: CHECK_PARTITIONS,
    grant: (role) => {
      dayQuery(role, props.feedbackTable);
      keyedReads(role, 'ReadCountersAndResults', props.aggregatesTable, [...COUNTER_PARTITIONS, ...CHECK_PARTITIONS]);
      role.addToPolicy(projectedQuery('QueryWorkspaceListing', props.workspacesTable.tableArn, [WORKSPACE_LISTING_PK],
        ['pk', 'sk', 'workspace_id', 'status']));
      grantMigrationFreezeRead(role, props.workspacesTable);
      grantMigrationMarkRead(role, props.workspacesTable);
      grantScheduledRunRecord(role, props.aggregatesTable, 'aggregates_check');
      grantInvokeByName(cdk.Stack.of(scope), role, [functionName], 'HandOverTheRestOfTheDay');
    },
    environment: workerEnvironment(props),
  });
}

/** The rebuild an admin starts (G135). */
export function createAggregatesRebuildWorker(scope: Construct, id: string,
  props: AggregatesRebuildWorkerProps): lambda.Function {
  const worker = new Construct(scope, id);
  const functionName = props.uniqueName(AGGREGATES_REBUILD_FUNCTION_BASE_NAME);
  const role = workerRole(worker, 'AggregatesRebuildRole');
  const { aggregatesTable } = props;
  dayQuery(role, props.feedbackTable);
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'QueryListedCounters',
    actions: ['dynamodb:Query'],
    resources: [`${aggregatesTable.tableArn}/index/${WORKSPACE_COUNTER_INDEX}`],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': COUNTER_LISTING_PARTITIONS } },
  }));
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'ReadLayoutBackfillMarks',
    actions: ['dynamodb:GetItem'],
    resources: [props.agentsTable.tableArn],
    conditions: { 'ForAllValues:StringEquals': { 'dynamodb:LeadingKeys': [LAYOUT_BACKFILL_MARK_PARTITION] } },
  }));
  // The counter rows by key (the recount's targets, and a workspace's listed rows read whole); the job's own row comes
  // back from its claim and checkpoint (UpdateItem's ALL_NEW), so no read of the job partitions.
  keyedReads(role, 'ReadCounters', aggregatesTable, COUNTER_PARTITIONS);
  grantKeyScopedWrites(aggregatesTable, role, ['PutItem'], COUNTER_PARTITIONS);
  grantKeyScopedWrites(aggregatesTable, role, ['UpdateItem'], [...JOB_PARTITIONS, ...META_PARTITIONS]);
  grantWorkspaceStatusRead(role, props.workspacesTable);
  grantAfterCancel(role, props);
  props.kmsKey.grantEncryptDecrypt(role);
  grantInvokeByName(cdk.Stack.of(scope), role, [functionName], 'HandOverTheRestOfTheRange');
  const fn = new lambda.Function(worker, 'AggregatesRebuild', {
    functionName,
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: 'jobs/aggregates_check/rebuild.lambda_handler',
    code: jobLambdaCode('aggregates_check'),
    role,
    timeout: cdk.Duration.minutes(15),
    memorySize: REBUILD_MEMORY_MB,
    // Async-invoked by the settings API; a hidden re-drive would race the job's own claim. The job row records it.
    retryAttempts: 0,
    environment: { ...workerEnvironment(props), AGENTS_TABLE: props.agentsTable.tableName,
      POWERTOOLS_SERVICE_NAME: AGGREGATES_REBUILD_FUNCTION_BASE_NAME,
      LOG_LEVEL: 'INFO' },
    layers: [props.layer],
    logGroup: new logs.LogGroup(worker, 'AggregatesRebuildLogs', {
      logGroupName: `/aws/lambda/${functionName}`,
      retention: LOG_RETENTION,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    }),
  });
  // (8.00.00, G114) the daily run after cancelled workspace deletes: an EventBridge rule, pay per use (its name no
  // longer than the check's own schedule rule, so the deployment prefix budget is unchanged).
  scheduleWorker(worker, 'AggregatesRebuildAfterCancelSchedule', fn,
    props.uniqueName(`${AGGREGATES_REBUILD_FUNCTION_BASE_NAME}-daily`), events.Schedule.cron(AFTER_CANCEL_DAILY),
    events.RuleTargetInput.fromObject({ mode: AFTER_CANCEL_MODE }));
  return fn;
}
