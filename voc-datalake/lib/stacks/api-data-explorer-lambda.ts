/**
 * VocApiStack's Data Explorer API (`voc-data-explorer-api`, lambda/api/data_explorer_handler.py): the admin-only
 * browser over the raw data bucket and the feedback table. Resources are created on the stack itself (logical ids
 * unchanged) — see api-context.ts; built by api-assistant-lambdas.ts at the point it always was.
 *
 * Raw data is immutable and customer data is never deleted: read + put (new objects; the handler refuses to
 * overwrite raw/), no s3:DeleteObject*, and no dynamodb:DeleteItem — only the in-place UpdateItem edit.
 * On both paths (lambda/api/data_explorer_handler.py): with X-Workspace-Id it acts in that workspace, its objects
 * the bucket's ws/{ws}/… and its reviews in its partitions. The S3 grant stays bucket-wide (the deployment's path
 * needs the root keys, and IAM's `*` matches `/`): the handler builds the workspace's root from the resolved scope
 * only, and refuses ws/ deployment-wide (decision 1's soft isolation, as the S3 import API's).
 */
import * as cdk from 'aws-cdk-lib';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import {
  AGGREGATES_VERSION_PARTITION, grantCacheVersionBump, grantWorkspaceCacheVersionBump,
} from '../utils/cache-version-grants';
import { PII_REDACTION_ENV, piiDetectionStatement } from '../utils/pii-redaction';
import { appVersion } from '../utils/connector-version';
import { grantRequestWorkspace } from '../utils/workspace-resolution-grants';
import { grantExactReads } from '../utils/table-write-grants';
import type { ApiStackContext } from './api-context';
import { WORKSPACE_PROTOTYPE_OBJECTS } from './core-buckets';

/** The Data Explorer API's role and Lambda (construct ids `DataExplorerLambdaRole`, `DataExplorerApi`). */
export function createDataExplorerLambda(ctx: ApiStackContext): lambda.Function {
  const { stack, allowedOrigin, apiLayer, apiCode: createApiLambdaCode } = ctx;
  const { feedbackTable, aggregatesTable, kmsKey, rawDataBucket, processingQueueUrl, processingQueueArn } = ctx.props;
  const dataExplorerRole = ctx.role('DataExplorerLambdaRole');
  rawDataBucket.grantRead(dataExplorerRole);
  rawDataBucket.grantPut(dataExplorerRole);
  // No prototype is ever its to write or delete: the deployment's, and since 3h-S7 a workspace's (ws/{one id}/
  // prototypes/*, HTML a distribution serves), refused by IAM too, not only by the handler's workspace root.
  dataExplorerRole.addToPolicy(new iam.PolicyStatement({
    effect: iam.Effect.DENY,
    actions: ['s3:PutObject', 's3:DeleteObject'],
    resources: [rawDataBucket.arnForObjects('prototypes/*'), rawDataBucket.arnForObjects(WORKSPACE_PROTOTYPE_OBJECTS)],
  }));
  // (8.00.00, G148) Its reads of a record exactly: the by-id index's Query and the record's GetItem (an edit's read
  // and read-back, data_explorer_handler.py), beside the in-place UpdateItem; no Scan, no batch read.
  grantExactReads(feedbackTable, dataExplorerRole, ['GetItem', 'Query'], ['UpdateItem']);
  // Read-only: the categories config a category edit is validated against
  // (shared/feedback_category.py, the same rules as FeedbackEditApi) and the source profiles, the deployment's
  // SETTINGS#… rows or, in a workspace, its own WS#{ws}#SETTINGS#… rows (GetItem only, table-wide).
  aggregatesTable.grant(dataExplorerRole, 'dynamodb:GetItem');
  // The data_version bump after a feedback edit (docs/caching.md); an edit in a workspace bumps the workspace's own
  // (`WS#{one id}#METRIC#meta`).
  grantCacheVersionBump(aggregatesTable, dataExplorerRole, AGGREGATES_VERSION_PARTITION);
  grantWorkspaceCacheVersionBump(aggregatesTable, dataExplorerRole);
  kmsKey.grantEncryptDecrypt(dataExplorerRole);
  dataExplorerRole.addToPolicy(new iam.PolicyStatement({ actions: ['sqs:SendMessage'], resources: [processingQueueArn] }));
  // A put to raw/ that is re-queued gets its source's PII policy first.
  dataExplorerRole.addToPolicy(piiDetectionStatement());
  // A request's X-Workspace-Id, as the S3 import API resolves it (lib/utils/workspace-resolution-grants.ts).
  const dataExplorerWorkspaceEnv = grantRequestWorkspace(ctx.props.workspacesTable, dataExplorerRole, ctx.props.userPool);

  return new lambda.Function(stack, 'DataExplorerApi', {
    functionName: ctx.uniqueName('voc-data-explorer-api'),
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: 'data_explorer_handler.lambda_handler',
    code: createApiLambdaCode('data_explorer_handler.py'),
    role: dataExplorerRole,
    timeout: cdk.Duration.seconds(30),
    memorySize: 1024, // CPU-bound: memory buys vCPU; keep CPU <= 60% of the share
    environment: {
      RAW_DATA_BUCKET: rawDataBucket.bucketName,
      // The connector-version of a raw object it creates (connector `data_explorer`, lambda/shared/raw_versions.py).
      APP_VERSION: appVersion(),
      FEEDBACK_TABLE: feedbackTable.tableName,
      AGGREGATES_TABLE: aggregatesTable.tableName,
      PROCESSING_QUEUE_URL: processingQueueUrl,
      ...PII_REDACTION_ENV,
      ...dataExplorerWorkspaceEnv,
      ALLOWED_ORIGIN: allowedOrigin,
      POWERTOOLS_SERVICE_NAME: 'voc-data-explorer-api',
      LOG_LEVEL: 'INFO',
    },
    layers: [apiLayer],
    logGroup: ctx.logGroup('DataExplorerApiLogs', ctx.uniqueName('voc-data-explorer-api')),
  });
}
