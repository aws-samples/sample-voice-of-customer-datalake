/**
 * The scheduled cross-run Learn pass (lambda/engineering/learning/cross_run.py, docs/autonomous-engineering.md
 * "The scheduled cross-run Learn pass"), in the engineering runtime (with the engineering agents, on by default):
 *
 *   EventBridge Scheduler, weekly (Mondays 06:00 UTC), ENABLED by default, DISABLED with -c engineeringCrossRunLearn=off
 *     ──(its own role: invoke the runtime, nothing else)──▶ voc-engineering-runtime {action: learn_cross_run}
 *   voc-engineering-runtime ──▶ itself, one asynchronous invocation per flow {action: learn_cross_run, flow}
 *
 * The grants, on the runtime's role (beside Learn's own, engineering-runtime.ts grantLearning and grantRunEnd):
 * - `s3:ListBucket` on the workspace bucket with `s3:prefix` held to the transcripts' index (`CrossRunListsIndex`): the
 *   index's flows, a flow's days and a day's runs, by prefix only;
 * - `s3:GetObject` on the runs' manifests (`CrossRunReadsManifests`), read only (a manifest's key is the layout's, never
 *   listed);
 * - `s3:PutObject` on `ws/<scope>/learn/*` under each scope a grant names (`default` and any one workspace id,
 *   core-buckets.ts `engineeringGrantScopesOf`; `CrossRunRecords`): a flow's weekly record, create-only (the bucket refuses
 *   a put without If-None-Match);
 * - `dynamodb:GetItem`, `PutItem` and `UpdateItem` on the flows' cross-run partitions only (`WS#<scope>#LEARN#*` under
 *   each scope a grant names, `CrossRunRows`): the week's claim and outcome (create-only in code) and the month's spend
 *   (ADD); never a delete.
 * The model call (Converse on the allowlisted models), the spend ledger's ADDs and a flow's month total, the skills',
 * the roles' lessons' and the runs' rows, the gate records and the invoke of itself are grants it holds already. No
 * agent role and no API role gains anything here. A schedule costs nothing while it is disabled, and one invocation a
 * week, plus one per flow, when it is enabled (tenet 7).
 */
import * as cdk from 'aws-cdk-lib';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as lambda from 'aws-cdk-lib/aws-lambda';
import type * as s3 from 'aws-cdk-lib/aws-s3';
import * as scheduler from 'aws-cdk-lib/aws-scheduler';
import type { Construct, IConstruct } from 'constructs';

import { acknowledgeNag, resourceFinding } from '../utils/nag-ack';
import { engineeringFamilyPartitions } from '../utils/engineering-partitions';
import { engineeringKeysOf, engineeringObjectArns } from './core-buckets';
import { addEngineeringWrite } from './engineering-core-writes';

/** The CDK context key of the weekly schedule (`weekly`, the default, or `off`; anything else fails the synth). */
const CROSS_RUN_CONTEXT_KEY = 'engineeringCrossRunLearn';
/** The schedule's cron (UTC): Mondays at 06:00, the first hours of the ISO week the pass keys its record by. */
export const CROSS_RUN_SCHEDULE = 'cron(0 6 ? * MON *)';
/** The flows' cross-run partitions (learning/cross_run.py learn_pk), `WS#<scope>#LEARN#*` under each scope an
 *  engineering grant names (8.00.00, lib/utils/engineering-partitions.ts: never `WS#*#LEARN#*`). */
const crossRunPartitions = (scope: IConstruct): string[] => engineeringFamilyPartitions(scope, 'LEARN');

/** `-c engineeringCrossRunLearn`: nothing, '' or `weekly` enables the schedule; `off` leaves it disabled. */
function crossRunEnabled(scope: Construct): boolean {
  const raw: unknown = scope.node.tryGetContext(CROSS_RUN_CONTEXT_KEY);
  if (raw === undefined || raw === null || raw === '' || raw === 'weekly') return true;
  if (raw === 'off') return false;
  throw new Error(`-c ${CROSS_RUN_CONTEXT_KEY} is weekly or off (weekly by default).`);
}

/**
 * The Agents API's copy of the setting (8.00.00, G204: lambda/shared/agents_engineering_learn_routes.py
 * `CROSS_RUN_LEARN_ENV`), so a hand start of the pass is refused while the schedule is off.
 */
export function crossRunLearnEnv(scope: Construct): Record<string, string> {
  return { ENGINEERING_CROSS_RUN_LEARN: crossRunEnabled(scope) ? 'weekly' : 'off' };
}

export interface CrossRunProps {
  uniqueName: (baseName: string) => string;
  /** voc-engineering-runtime and its role. */
  runtime: lambda.IFunction;
  runtimeRole: iam.Role;
  engineeringTable: dynamodb.ITable;
  workspaceBucket: s3.IBucket;
}

/** The runtime role's grants for the pass (see the module's doc). */
function grantPass(props: CrossRunProps): void {
  const { runtimeRole: role, workspaceBucket: bucket } = props;
  // Under each scope a grant names (core-buckets.ts `engineeringGrantScopesOf`).
  // The transcripts' index (lambda/engineering/runtime/manifest.py index_key), which the pass lists by prefix.
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'CrossRunListsIndex', actions: ['s3:ListBucket'], resources: [bucket.bucketArn],
    conditions: { StringLike: { 's3:prefix': engineeringKeysOf(role, (keys) => keys.transcriptsIndex) } },
  }));
  // A run's manifests (runtime/manifest.py manifest_key; acknowledged with the run's end's grant on them,
  // engineering-runtime-grants.ts).
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'CrossRunReadsManifests', actions: ['s3:GetObject'],
    resources: engineeringObjectArns(role, bucket, (keys) => keys.manifests),
  }));
  // The flows' weekly records (learning/cross_run.py record_key).
  const records = engineeringObjectArns(role, bucket, (keys) => keys.learn);
  role.addToPrincipalPolicy(new iam.PolicyStatement({ sid: 'CrossRunRecords', actions: ['s3:PutObject'], resources: records }));
  acknowledgeNag(role, [{
    id: 'AwsSolutions-IAM5',
    reason: 'The flows\' weekly cross-run Learn records (one per flow and ISO week, known only at run time), create-only',
    findings: records.map(resourceFinding),
  }]);
  addEngineeringWrite(role, new iam.PolicyStatement({
    sid: 'CrossRunRows', actions: ['dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem'],
    resources: [props.engineeringTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': crossRunPartitions(role) } },
  }));
}

/**
 * The pass's weekly schedule, its own role (assumed by EventBridge Scheduler for this account and the default
 * schedule group only; it may invoke the runtime and nothing else), and the runtime role's grants. The schedule is created ENABLED
 * unless `-c engineeringCrossRunLearn=off`; it never retries (a missed week is the next week's).
 */
export function grantCrossRunLearn(scope: Construct, props: CrossRunProps): scheduler.CfnSchedule {
  const stack = cdk.Stack.of(scope);
  const name = props.uniqueName('voc-eng-cross-run-learn');
  // EventBridge Scheduler names the schedule's GROUP as the aws:SourceArn when it assumes the role (and checks it at
  // creation), never the schedule itself: a schedule ARN here fails CreateSchedule with "The execution role you
  // provide must allow AWS EventBridge Scheduler to assume the role" (as engineering-reactions.ts' group condition).
  const groupArn = stack.formatArn({
    service: 'scheduler', resource: 'schedule-group', resourceName: 'default', arnFormat: cdk.ArnFormat.SLASH_RESOURCE_NAME,
  });
  const invoker = new iam.Role(scope, 'EngineeringCrossRunSchedulerRole', {
    assumedBy: new iam.ServicePrincipal('scheduler.amazonaws.com', {
      conditions: { StringEquals: { 'aws:SourceAccount': stack.account }, ArnEquals: { 'aws:SourceArn': groupArn } },
    }),
  });
  invoker.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'InvokeTheRuntime', actions: ['lambda:InvokeFunction'], resources: [props.runtime.functionArn],
  }));
  grantPass(props);
  return new scheduler.CfnSchedule(scope, 'EngineeringCrossRunLearnSchedule', {
    name,
    description: 'The weekly cross-run Learn pass: proposals only, which a person accepts.',
    scheduleExpression: CROSS_RUN_SCHEDULE,
    scheduleExpressionTimezone: 'UTC',
    flexibleTimeWindow: { mode: 'OFF' },
    state: crossRunEnabled(scope) ? 'ENABLED' : 'DISABLED',
    target: {
      arn: props.runtime.functionArn,
      roleArn: invoker.roleArn,
      input: JSON.stringify({ action: 'learn_cross_run' }),
      retryPolicy: { maximumRetryAttempts: 0 },
    },
  });
}
