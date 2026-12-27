/**
 * The audit of voc-projects' TTL removals, `voc-projects-ttl-audit` (8.01.00, G123, TENETS.md D5; VocProcessingStack,
 * added by bin/voc-datalake.ts through {@link addProjectsTtlAudit} only with `-c enableProjectsTtl=true`, so a default
 * deployment gains nothing; handler lambda/jobs/projects_ttl_audit/handler.py; docs/deployment.md "Projects TTL"):
 *
 *   voc-projects (TTL on `ttl`, its stream KEYS_ONLY: lib/stacks/core-stack.ts, the same flag)
 *     ──REMOVE by dynamodb.amazonaws.com / Service only (an event filter)──▶ voc-projects-ttl-audit
 *     ──▶ one `AUDIT#delete` row per removed key in voc-projects (kind `ttl_expired`, ids only), put only if absent
 *
 * Before 8.01.00 the TTL removed rows with no record, which is why the flag waited for the owner's go. The role, pinned
 * by projects-ttl-audit.test.ts: the stream's reads (the event source's own grant), PutItem on voc-projects held to the
 * `AUDIT#delete` partition (the audit-row guard names this role that partition's writer, lib/utils/audit-row-guard.ts),
 * the Core key, the failure queue's send; no read of any row, no update, no delete. A batch that fails is retried,
 * bisected until its failing record is alone, and after its retries its shard range goes to the failure queue
 * (`voc-projects-ttl-audit-failures`, 14 days, nothing consumes it), so a gap is visible and can be replayed within the
 * stream's 24 hours. Fixed cost: none (tenet 7): a stream's reads by Lambda are free, the function runs only when the
 * TTL removes a row (the filter drops every other record before an invocation), the queue holds what fails.
 */
import * as cdk from 'aws-cdk-lib';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import type * as kms from 'aws-cdk-lib/aws-kms';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as logs from 'aws-cdk-lib/aws-logs';
import { Construct } from 'constructs';

import { LOG_RETENTION } from '../utils/log-retention';
import { DeploymentNaming } from '../utils/naming';
import { retriedStreamSource, streamFailureQueue } from '../utils/stream-source';
import { grantKeyScopedWrites } from '../utils/table-write-grants';
import { jobLambdaCode, processingLayerOf, workerRole } from '../utils/worker-lambda';

/** The function's and its failure queue's base names. */
export const PROJECTS_TTL_AUDIT_FUNCTION_BASE_NAME = 'voc-projects-ttl-audit';
const PROJECTS_TTL_AUDIT_FAILURES_BASE_NAME = 'voc-projects-ttl-audit-failures';
/** The construct id under the stack (the audit-row guard names the role by its path: `/ProjectsTtlAudit/Role`). */
export const PROJECTS_TTL_AUDIT_ID = 'ProjectsTtlAudit';
/** The one partition the role puts (lambda/shared/delete_audit.py AUDIT_PK). */
export const PROJECTS_TTL_AUDIT_PARTITION = 'AUDIT#delete';
/** The identity a TTL removal carries in its stream record (the event filter's, and the handler's own check). */
export const TTL_USER_IDENTITY: Readonly<{ type: string; principalId: string }> = {
  type: 'Service', principalId: 'dynamodb.amazonaws.com',
};
const PROJECTS_TTL_AUDIT_MEMORY_MB = 256;

export interface ProjectsTtlAuditProps {
  readonly deploymentPrefix?: string;
  /** voc-projects, with its stream (KEYS_ONLY): VocCoreStack gives it one only with `-c enableProjectsTtl=true`. */
  readonly projectsTable: dynamodb.ITable;
  readonly kmsKey: kms.IKey;
  /** The layer to run on; by default the stack's own processing layer. */
  readonly layer?: lambda.ILayerVersion;
}

/** Only TTL's own removals invoke it: every other change of voc-projects is dropped before an invocation. */
const TTL_REMOVALS_ONLY = [lambda.FilterCriteria.filter({
  eventName: lambda.FilterRule.isEqual('REMOVE'),
  userIdentity: {
    type: lambda.FilterRule.isEqual(TTL_USER_IDENTITY.type),
    principalId: lambda.FilterRule.isEqual(TTL_USER_IDENTITY.principalId),
  },
})];

/** The TTL removals' audit (see the module's doc) on `stack`; the function. */
export function addProjectsTtlAudit(stack: cdk.Stack, props: ProjectsTtlAuditProps): lambda.Function {
  if (props.projectsTable.tableStreamArn === undefined) {
    throw new Error('voc-projects has no stream: its TTL audit is built only with -c enableProjectsTtl=true');
  }
  const scope = new Construct(stack, PROJECTS_TTL_AUDIT_ID);
  const naming = new DeploymentNaming(stack, props.deploymentPrefix);
  const functionName = naming.uniqueName(PROJECTS_TTL_AUDIT_FUNCTION_BASE_NAME);

  const role = workerRole(scope, 'Role');
  // Its one write: a new AUDIT#delete row (put only if absent, lambda/shared/delete_audit.py record_delete_once).
  grantKeyScopedWrites(props.projectsTable, role, ['PutItem'], [PROJECTS_TTL_AUDIT_PARTITION]);
  props.kmsKey.grantEncryptDecrypt(role);

  const fn = new lambda.Function(scope, 'Function', {
    functionName,
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: 'jobs/projects_ttl_audit/handler.lambda_handler',
    code: jobLambdaCode('projects_ttl_audit'),
    role,
    // A batch is at most 100 PutItems.
    timeout: cdk.Duration.minutes(1),
    memorySize: PROJECTS_TTL_AUDIT_MEMORY_MB,
    environment: {
      PROJECTS_TABLE: props.projectsTable.tableName,
      POWERTOOLS_SERVICE_NAME: PROJECTS_TTL_AUDIT_FUNCTION_BASE_NAME,
      LOG_LEVEL: 'INFO',
    },
    logGroup: new logs.LogGroup(scope, 'Logs', {
      logGroupName: `/aws/lambda/${functionName}`,
      retention: LOG_RETENTION,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    }),
    layers: [processingLayerOf(stack, props.layer, PROJECTS_TTL_AUDIT_FUNCTION_BASE_NAME)],
  });
  const failures = streamFailureQueue(scope, 'Failures', naming.uniqueName(PROJECTS_TTL_AUDIT_FAILURES_BASE_NAME),
    props.kmsKey);
  fn.addEventSource(retriedStreamSource(props.projectsTable, failures, TTL_REMOVALS_ONLY));
  return fn;
}
