/**
 * VocProcessingStack's category reprocess worker (`voc-category-reprocess`, lambda/jobs/category_reprocess/handler.py):
 * its role, bundle and Lambda. Created on the stack itself with the construct ids it always had (logical ids
 * unchanged), by processing-stack-consolidated.ts at the point it always was; started by the settings API's
 * `POST /settings/categories/reprocess` (docs/categories.md).
 */
import * as cdk from 'aws-cdk-lib';
import * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as events from 'aws-cdk-lib/aws-events';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as kms from 'aws-cdk-lib/aws-kms';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as logs from 'aws-cdk-lib/aws-logs';
import * as s3 from 'aws-cdk-lib/aws-s3';
import { LOG_RETENTION } from '../utils/log-retention';
import { grantClaudeModels } from '../utils/claude-model-grant';
import { appVersion } from '../utils/connector-version';
import { grantSilverHistoryPut, grantWorkspaceSilverHistoryPut } from '../utils/silver-history-grants';
import { grantKeyScopedWrites } from '../utils/table-write-grants';
import { jobLambdaCode, scheduleWorker } from '../utils/worker-lambda';
import { grantWorkspaceStatusAndCreatedAtReads } from '../utils/workspace-resolution-grants';
import { projectedQuery } from './adoption-rollup-worker';
import { WORKSPACE_RAW_LAYER_PREFIX } from './core-buckets';
import { ENRICH_PENDING_PARTITIONS, grantTextAnalysis } from './processing-roles';
import { grantWorkspaceDaysQuery } from './workspace-export-worker';

/**
 * Base physical name of the category reprocess worker. The settings API (in
 * VocApiStack) builds the same deterministic name for its env var and invoke
 * grant instead of importing the function: no cross-stack export to pin, and
 * the API stack already deploys after this one.
 */
export const CATEGORY_REPROCESS_FUNCTION_BASE_NAME = 'voc-category-reprocess';

/** (8.01.00, G177) The re-enrich pass's schedule (lambda/jobs/category_reprocess/pending.py): its rule's base name,
 * how often it runs and the event it sends. A scheduled rule is free; each tick is one invocation of the worker, one
 * Query per registry partition, and a model call per review stored pending (pay per use, no fixed cost). */
export const PENDING_ENRICHMENT_SCHEDULE_BASE_NAME = 'voc-pending-enrichment-schedule';
export const PENDING_ENRICHMENT_RATE = cdk.Duration.hours(1);
export const PENDING_ENRICHMENT_EVENT = { mode: 'pending' } as const;
/** The partition of voc-workspaces that lists every workspace (lambda/shared/platform_workspaces.py `LISTING_PK`),
 * and what the pass reads of it. */
const WORKSPACE_LISTING_PK = 'WORKSPACES';
export const PENDING_LISTING_ATTRIBUTES = ['pk', 'sk', 'workspace_id', 'status'];

/** What the worker reads, writes and runs with. */
interface CategoryReprocessDeps {
  feedbackTable: dynamodb.Table;
  aggregatesTable: dynamodb.Table;
  kmsKey: kms.Key;
  rawDataBucket: s3.IBucket;
  processingLayer: lambda.ILayerVersion;
  primaryLanguage: string;
  workspacesTable: dynamodb.ITable;
  /** The stack's prefix-aware physical name (VocStack.uniqueName). */
  uniqueName: (baseName: string) => string;
}

/**
 * The category reprocess worker: re-categorises stored feedback in place after
 * the category configuration changes (lambda/jobs/category_reprocess). Reads
 * voc-feedback page by page, checkpoints the job row in aggregates, and hands
 * over to a fresh async invocation of ITSELF before its 15-minute ceiling.
 *
 * Least privilege — no DeleteItem/PutItem on feedback (items are only ever
 * UPDATEd in place), raw bucket read limited to `raw/*` and, for a workspace's job
 * (7.13.00), `ws/{any one workspace id}/raw/*` (the code pins which workspace).
 */
export function createCategoryReprocessWorker(stack: cdk.Stack, deps: CategoryReprocessDeps): lambda.Function {
  const functionName = deps.uniqueName(CATEGORY_REPROCESS_FUNCTION_BASE_NAME);
  const role = new iam.Role(stack, 'CategoryReprocessRole', {
    assumedBy: new iam.ServicePrincipal('lambda.amazonaws.com'),
  });
  // The deployment's job Scans; a workspace's Queries its own gsi1 days (Scans only for an old cursor or no created_at).
  deps.feedbackTable.grant(role, 'dynamodb:Scan', 'dynamodb:GetItem', 'dynamodb:UpdateItem');
  grantWorkspaceDaysQuery(role, deps.feedbackTable);
  // Category config + model-picker override (GetItem); the job row and its
  // lock are only ever UPDATEd by the worker (claim, checkpoint, finish,
  // release). Creating jobs (PutItem) and the latest-job lookup (Query) are
  // the settings API's, not the worker's.
  deps.aggregatesTable.grant(role, 'dynamodb:GetItem', 'dynamodb:UpdateItem');
  deps.rawDataBucket.grantRead(role, 'raw/*');
  // A workspace's own job (7.13.00) replays that workspace's bronze: read only, on ws/{any one workspace id}/raw/*
  // (the pattern matches exactly one id segment, any id; the code pins which: the job's scope, shared/ws_repo.py).
  deps.rawDataBucket.grantRead(role, `${WORKSPACE_RAW_LAYER_PREFIX}*`);
  // The item as it was before each reprocess update (lambda/shared/silver_provenance.py): write-once Put only,
  // under silver/ for a deployment item and ws/{any one workspace id}/silver/ for a workspace's (the code pins which).
  grantSilverHistoryPut(deps.rawDataBucket, role);
  grantWorkspaceSilverHistoryPut(deps.rawDataBucket, role);
  deps.kmsKey.grantEncryptDecrypt(role);
  // A workspace job stops when it is not active (7.28.00) and walks its days from its creation.
  grantWorkspaceStatusAndCreatedAtReads(role, deps.workspacesTable);
  // 'enrichment'/'utilities' surfaces are repointable via the picker (issue #96).
  grantClaudeModels(role, 'invoke');
  grantTextAnalysis(role, ['comprehend:DetectSentiment', 'comprehend:DetectDominantLanguage']);
  grantPendingEnrichment(role, deps);
  // Self hand-over: a deterministic ARN, not `fn.grantInvoke(role)` — the
  // function depends on its role, so a role policy GetAtt-ing the function
  // would be a CloudFormation cycle (same pattern as the api-stack job Lambdas).
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'SelfInvoke',
    actions: ['lambda:InvokeFunction'],
    resources: [stack.formatArn({ service: 'lambda', resource: 'function', resourceName: functionName, arnFormat: cdk.ArnFormat.COLON_RESOURCE_NAME })],
  }));

  // The job's package (its handler, the re-enrich pass beside it: 8.01.00), `jobs/__init__.py` and `shared/`.
  const code = jobLambdaCode('category_reprocess');

  const fn = new lambda.Function(stack, 'CategoryReprocessWorker', {
    functionName,
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: 'jobs/category_reprocess/handler.lambda_handler',
    code,
    role,
    timeout: cdk.Duration.minutes(15),
    memorySize: 1024,
    // Async-invoked; a hidden re-drive would re-pay a page of model calls and
    // race the checkpoint. The job row records failures for the UI instead.
    retryAttempts: 0,
    environment: {
      FEEDBACK_TABLE: deps.feedbackTable.tableName,
      AGGREGATES_TABLE: deps.aggregatesTable.tableName,
      WORKSPACES_TABLE: deps.workspacesTable.tableName,
      RAW_DATA_BUCKET: deps.rawDataBucket.bucketName,
      // The Silver contract's pipeline_version (lambda/shared/silver_provenance.py).
      APP_VERSION: appVersion(),
      PRIMARY_LANGUAGE: deps.primaryLanguage,
      POWERTOOLS_SERVICE_NAME: CATEGORY_REPROCESS_FUNCTION_BASE_NAME,
      LOG_LEVEL: 'INFO',
    },
    layers: [deps.processingLayer],
    logGroup: new logs.LogGroup(stack, 'CategoryReprocessLogs', {
      logGroupName: deps.uniqueName(`/aws/lambda/${CATEGORY_REPROCESS_FUNCTION_BASE_NAME}`),
      retention: LOG_RETENTION,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    }),
  });
  // (8.01.00, G177) The re-enrich pass, every hour: the event `{mode: 'pending'}` (handler.py `lambda_handler`).
  scheduleWorker(stack, 'PendingEnrichmentSchedule', fn, deps.uniqueName(PENDING_ENRICHMENT_SCHEDULE_BASE_NAME),
    events.Schedule.rate(PENDING_ENRICHMENT_RATE), events.RuleTargetInput.fromObject(PENDING_ENRICHMENT_EVENT));
  return fn;
}

/**
 * (8.01.00, G177) The re-enrich pass's own grants (lambda/jobs/category_reprocess/pending.py): a Query of the
 * pending registry's partitions in voc-aggregates (the deployment's and one workspace id's) and the DeleteItem of a
 * row once its review is enriched or gone, both held there by `dynamodb:LeadingKeys` (its lease row is an UpdateItem,
 * the table's already); and the workspaces' listing in voc-workspaces, ids and status only. Its item reads and
 * in-place updates, raw reads, Silver puts, model and Comprehend calls are the job's grants above.
 */
function grantPendingEnrichment(role: iam.Role, deps: CategoryReprocessDeps): void {
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'QueryPendingRegistry',
    actions: ['dynamodb:Query'],
    resources: [deps.aggregatesTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [...ENRICH_PENDING_PARTITIONS] } },
  }));
  grantKeyScopedWrites(deps.aggregatesTable, role, ['DeleteItem'], ENRICH_PENDING_PARTITIONS);
  role.addToPolicy(projectedQuery('QueryWorkspaceListing', deps.workspacesTable.tableArn, [WORKSPACE_LISTING_PK],
    PENDING_LISTING_ATTRIBUTES));
}
