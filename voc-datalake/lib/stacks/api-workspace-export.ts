/**
 * What the workspaces API's export routes need (VocApiStack; lambda/api/workspaces_handler.py,
 * docs/multi-workspace.md "Export and delete"): `POST /me/workspaces/current/export` starts the job, `GET …/export`
 * reads its status, `POST …/export/link` signs a 15-minute download link. The job itself, `voc-workspace-export`,
 * is VocProcessingStack's (workspace-export-worker.ts), reached here by name (Processing deploys first).
 *
 * The workspaces API's role gains: PutItem, UpdateItem and Query on `WS#{one id}#JOB#export` in voc-aggregates (the
 * lock, the queued row, a failed start's outcome and release, the newest export), GetObject under
 * `ws/{one id}/exports/*` (it signs the download link), and the invoke of the job by name. Since 8.00.00 all but the
 * writes in its customer-managed policy in VocCoreStack ({@link workspaceJobsPolicy}).
 */
import * as cdk from 'aws-cdk-lib';
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as lambda from 'aws-cdk-lib/aws-lambda';

import { WORKSPACE_EXPORT_FUNCTION_BASE_NAME } from '../utils/function-names';
import { acknowledgeNag } from '../utils/nag-ack';
import { s3ObjectSuppressions } from '../utils/nag-suppressions';
import { grantKeyScopedWrites } from '../utils/table-write-grants';
import { invokeByNameStatement } from '../utils/worker-lambda';
import type { ApiStackContext } from './api-context';
import { corePolicyFor } from './api-core-policies';
import { WORKSPACE_EXPORTS_PREFIX } from './core-buckets';
import { EXPORT_JOB_PARTITION } from './workspace-export-worker';

/** The workspaces API role's customer-managed policy in VocCoreStack (8.00.00, api-core-policies.ts). */
export const WORKSPACE_JOBS_POLICY_ID = 'WorkspacesApiJobsPolicy';

/**
 * The workspaces API role's customer-managed policy in VocCoreStack (8.00.00, api-core-policies.ts): its export's and,
 * with the hard delete, its delete's job starts (by name: the jobs are VocProcessingStack's), their job partitions'
 * Queries and the export's download signing, none a write of a table the audit-row guard covers (the jobs' writes stay
 * inline, under it). The role's inline policy was past its 70% size check. The export routes are on every deployment,
 * so the policy and its export are too: the hard delete's flag changes its content only.
 */
export function workspaceJobsPolicy(ctx: ApiStackContext, role: iam.IRole): iam.ManagedPolicy {
  return corePolicyFor(ctx, role, WORKSPACE_JOBS_POLICY_ID,
    'The workspaces API\'s export and delete jobs: their starts, their lock and job reads, the export\'s download link');
}

/** PutItem and UpdateItem of one workspace's job partition in voc-aggregates (its lock and its job rows) on `role`, and
 *  its Query in `policy` (the role's {@link workspaceJobsPolicy}). */
export function grantJobPartition(role: iam.IRole, policy: iam.ManagedPolicy,
  aggregatesTable: ApiStackContext['props']['aggregatesTable'], partition: string, sid: string): void {
  grantKeyScopedWrites(aggregatesTable, role, ['PutItem', 'UpdateItem'], [partition]);
  policy.addStatements(new iam.PolicyStatement({
    sid,
    actions: ['dynamodb:Query'],
    resources: [aggregatesTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [partition] } },
  }));
}

/** The export routes' grants and where they find the job (env). */
export function grantWorkspaceExportRoutes(ctx: ApiStackContext, workspacesLambda: lambda.Function): void {
  const { aggregatesTable, rawDataBucket } = ctx.props;
  const role = workspacesLambda.role;
  if (role === undefined) throw new Error('the workspaces API has no role');
  const policy = workspaceJobsPolicy(ctx, role);
  const exportFunctionName = ctx.uniqueName(WORKSPACE_EXPORT_FUNCTION_BASE_NAME);
  grantJobPartition(role, policy, aggregatesTable, EXPORT_JOB_PARTITION, 'QueryWorkspaceExportJobs');
  const exportObjects = rawDataBucket.arnForObjects(`${WORKSPACE_EXPORTS_PREFIX}*`);
  policy.addStatements(new iam.PolicyStatement({
    sid: 'SignWorkspaceExportDownloads',
    actions: ['s3:GetObject'],
    resources: [exportObjects],
  }));
  // ws/{one id}/exports/*: a workspace's export, signed for download (each object's name is the job's, never a
  // caller's); acknowledged on the policy, VocCoreStack's (VocApiStack's stack-wide list held it before 8.00.00).
  acknowledgeNag(policy, s3ObjectSuppressions([exportObjects]));
  policy.addStatements(invokeByNameStatement(cdk.Stack.of(policy), [exportFunctionName], 'StartWorkspaceExport'));
  workspacesLambda.addEnvironment('AGGREGATES_TABLE', aggregatesTable.tableName);
  workspacesLambda.addEnvironment('RAW_DATA_BUCKET', rawDataBucket.bucketName);
  workspacesLambda.addEnvironment('EXPORT_FUNCTION', exportFunctionName);
}
