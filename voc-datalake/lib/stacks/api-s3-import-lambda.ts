/**
 * VocApiStack's S3 import API (`voc-s3-import-api`, lambda/api/s3_import_handler.py):
 * the admin-only explorer over VocIngestionStack's import bucket. Resources are
 * created on the stack itself (logical ids unchanged) — see api-context.ts.
 *
 * `POST /s3-import/reprocess` (issue #144, docs/data-lake-structure.md) re-runs one file
 * through the `s3_import` ingestor, reached BY NAME like every ingestor the API
 * invokes (`POST /sources/{source}/run`, api-data-lambdas.ts): VocIngestionStack
 * deploys first, and a construct reference would add a cross-stack export.
 *
 * Every route serves both paths (lambda/api/s3_import_handler.py, docs/multi-workspace.md): with X-Workspace-Id it
 * resolves the workspace (the stack's one workspace-resolution policy and the live platform-admin check,
 * grantRequestWorkspace) and acts on that workspace's ws/{ws}/<source>/<file> objects and its run rows. The bucket
 * grant stays bucket-wide: the deployment's path needs the root keys and IAM's * matches /, so the handler builds the
 * workspace's prefix from the resolved workspace only.
 */
import * as cdk from 'aws-cdk-lib';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import { s3ImportPlugin } from '../plugin-capabilities';
import { getPluginsWithIngestor, type PluginManifest } from '../plugin-loader';
import { ingestorFunctionBaseName } from './dlq-alarms';
import { functionArnByName } from './api-assist-workers';
import type { ApiStackContext } from './api-context';
import { WORKSPACE_ID_PATTERN } from './core-buckets';
import { IMPORT_STAGED_EXPIRATION_DAYS } from './ingestion-stack';
import { grantRequestWorkspace } from '../utils/workspace-resolution-grants';
import { grantDeploymentOnlyPluginCheck } from '../utils/plugin-pause-grants';
import { grantWriteAudit } from '../utils/write-audit-grants';

/** The S3 import plugin (`infrastructure.s3Trigger`, lib/plugin-capabilities.ts: never its id, TENETS.md tenet 5). */
const S3_IMPORT_PLUGIN_ID = s3ImportPlugin();
/** The reprocess run rows (`SOURCE_RUN#s3_import` / `<run id>`, lambda/shared/s3_import_runs.py SOURCE_RUN_PK). */
export const S3_IMPORT_RUN_PARTITION = `SOURCE_RUN#${S3_IMPORT_PLUGIN_ID}`;
/** A workspace's reprocess run rows (`WS#{ws}#SOURCE_RUN#s3_import`, shared/run_rows.py source_run_partition): ONE
 *  workspace id (WORKSPACE_ID_PATTERN, never `*`, which also matches `#`), the partition the ingestor's run there moves. */
export const S3_IMPORT_WORKSPACE_RUN_PARTITION = `WS#${WORKSPACE_ID_PATTERN}#${S3_IMPORT_RUN_PARTITION}`;

/** Whether VocIngestionStack creates the s3_import ingestor in this deployment (plugin enabled, ingestor on). */
function s3ImportIngestorDeployed(enabledPlugins: readonly PluginManifest[]): boolean {
  return getPluginsWithIngestor([...enabledPlugins]).some((plugin) => plugin.id === S3_IMPORT_PLUGIN_ID);
}

/**
 * The reprocess grants: invoke exactly the s3_import ingestor (unqualified ARN by
 * name), and Put/Get/Update/Query on the aggregates table pinned by `dynamodb:LeadingKeys`
 * to the run partitions (the deployment's and one workspace's), so the role can write nothing else there
 * (StringLike: the workspace's partition is a pattern). Returns the env
 * the handler reads, empty when the ingestor is not deployed (the route then
 * answers "not configured").
 */
function grantReprocess(ctx: ApiStackContext, role: iam.Role, ingestorDeployed: boolean): Record<string, string> {
  if (!ingestorDeployed) return {};
  const ingestorName = ctx.uniqueName(ingestorFunctionBaseName(S3_IMPORT_PLUGIN_ID));
  role.addToPolicy(new iam.PolicyStatement({
    actions: ['lambda:InvokeFunction'],
    resources: [functionArnByName(ctx, ingestorName)],
  }));
  const { aggregatesTable } = ctx.props;
  role.addToPolicy(new iam.PolicyStatement({
    // Query: the duplicate-run check reads the run partition (s3_import_runs.refuse_running_duplicate).
    actions: ['dynamodb:PutItem', 'dynamodb:GetItem', 'dynamodb:UpdateItem', 'dynamodb:Query'],
    resources: [aggregatesTable.tableArn],
    conditions: {
      'ForAllValues:StringLike': {
        'dynamodb:LeadingKeys': [S3_IMPORT_RUN_PARTITION, S3_IMPORT_WORKSPACE_RUN_PARTITION],
      },
    },
  }));
  return { S3_IMPORT_INGESTOR_FUNCTION: ingestorName, AGGREGATES_TABLE: aggregatesTable.tableName };
}

/** *enabledPlugins*: the stack's enabled plugins (loaded once, in api-stack.ts). */
export function createS3ImportLambda(ctx: ApiStackContext, enabledPlugins: readonly PluginManifest[]): lambda.Function {
  const { stack, allowedOrigin, apiLayer, apiCode: createApiLambdaCode } = ctx;
  const { kmsKey, s3ImportBucket, workspacesTable, userPool, aggregatesTable } = ctx.props;

  const s3ImportRole = ctx.role('S3ImportLambdaRole');
  s3ImportBucket.grantReadWrite(s3ImportRole);
  // Also the aggregates table's CMK for the run rows.
  kmsKey.grantEncryptDecrypt(s3ImportRole);
  const reprocessEnv = grantReprocess(ctx, s3ImportRole, s3ImportIngestorDeployed(enabledPlugins));
  // X-Workspace-Id as the manual import resolves it: the stack's one workspace-resolution policy (membership reads, a
  // platform admin's entry audited) and the live platform-admin check in Cognito.
  const workspaceEnv = grantRequestWorkspace(workspacesTable, s3ImportRole, userPool);
  // An import in a workspace needs the s3_import plugin on there (the PR #606 review): a deployment-only plugin, on
  // while the deployment enables it and the workspace is active and not a paused trial (8.00.00, plugin-pause-grants.ts).
  const pluginCheckEnv = grantDeploymentOnlyPluginCheck(s3ImportRole, workspacesTable,
    enabledPlugins.map((plugin) => plugin.id));
  // (8.00.00, G139) A write's audit row, the deployment's (a workspace's goes through the resolution policy).
  grantWriteAudit(aggregatesTable, s3ImportRole);

  return new lambda.Function(stack, 'S3ImportApi', {
    functionName: ctx.uniqueName('voc-s3-import-api'),
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: 's3_import_handler.lambda_handler',
    code: createApiLambdaCode('s3_import_handler.py'),
    role: s3ImportRole,
    timeout: cdk.Duration.seconds(30),
    memorySize: 1024, // CPU-bound: memory buys vCPU; keep CPU <= 60% of the share
    environment: {
      S3_IMPORT_BUCKET: s3ImportBucket.bucketName, ALLOWED_ORIGIN: allowedOrigin,
      // The reprocess 404 names the import bucket's real staged-file expiry (lambda/api/s3_import_handler.py).
      IMPORT_STAGED_EXPIRATION_DAYS: String(IMPORT_STAGED_EXPIRATION_DAYS),
      POWERTOOLS_SERVICE_NAME: 'voc-s3-import-api', LOG_LEVEL: 'INFO', ...reprocessEnv, ...workspaceEnv,
      ...pluginCheckEnv,
      // The write audit's table (lambda/shared/write_audit.py), with or without the reprocess.
      AGGREGATES_TABLE: aggregatesTable.tableName,
    },
    layers: [apiLayer],
    logGroup: ctx.logGroup('S3ImportApiLogs', ctx.uniqueName('voc-s3-import-api')),
  });
}
