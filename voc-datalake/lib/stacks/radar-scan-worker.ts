/**
 * The Radar release scan, `voc-radar-scan` (VocProcessingStack, docs/radar.md;
 * handler lambda/jobs/radar_scan/handler.py).
 *
 * Runs on a DAILY tick and on "Scan now" (async invoke by the Radar API). The
 * tick lists the active workspaces and starts one asynchronous run of this
 * function per workspace (each its own scan, lock and cadence:
 * docs/multi-workspace.md), then scans the deployment's; "Scan now" in a
 * workspace names it. A run is cheap when nothing is due: it returns after its
 * settings read unless its brand list or a source profile names a Radar brand
 * and its cadence in Settings -> Radar has elapsed. Results come only from OUR
 * web-search gateway; no competitor site is crawled.
 *
 * Least privilege:
 *   - voc-radar: GetItem / PutItem / Query (release records, scan state, the lock, a workspace's owner list) and
 *     UpdateItem only on the version rows (`SETTINGS#radar`, one workspace id's `WS#{ws}#SETTINGS#radar`); no
 *     Delete — the lock is released by expiring it;
 *   - voc-workspaces: Query of the `WORKSPACES` listing partition only (the tick's fan-out) and the status GetItem
 *     (`grantWorkspaceStatusRead`: a workspace's scan writes only while it is active), and the migration's freeze
 *     row's GetItem, its keys only (`grantMigrationFreezeRead`: the tick skips the deployment's scan while frozen),
 *     and the cut-over's mark's, its keys and `migrated_to` (`grantMigrationMarkRead`: and once moved, 7.581.00);
 *   - lambda:InvokeFunction on this function only (the tick's per-workspace runs);
 *   - aggregates: GetItem (source profiles, our brand name, the model picker), and PutItem of the deployment's scan's
 *     run row in its own `MIGRATION#job_runs#radar_scan` only (`grantScheduledRunRecord`: the migration sees a scan under way);
 *   - Bedrock: the allowlisted text models ('utility' surface) + the Titan embedder;
 *   - bedrock-agentcore:InvokeGateway on the web-search gateway, when deployed;
 *   - ssm:GetParameter on exactly the Exa key parameter (`lib/utils/radar-exa-parameter.ts`), read
 *     decrypted when an admin stored a key (no KMS grant: the AWS-managed aws/ssm key);
 *   - ssm:GetParameter on a workspace's own Exa key, `{prefix}/ws_<one id>/credentials/_radar_exa`, with kms:Decrypt
 *     through SSM for that name (`lib/utils/workspace-secrets.ts` `grantWorkspaceRadarExaKeyRead`).
 * Its feeds are fetched through the SSRF-guarded opener; Exa is called at api.exa.ai.
 *
 * Beside it, the deployment's Exa key cleanup on the stack's delete (radar-exa-key-cleanup.ts, 8.00.00): in this stack,
 * not VocApiStack's, whose resource budget it would spend (api-engagement-budget.test.ts).
 */
import * as cdk from 'aws-cdk-lib';
import * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as events from 'aws-cdk-lib/aws-events';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as kms from 'aws-cdk-lib/aws-kms';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as logs from 'aws-cdk-lib/aws-logs';
import { LOG_RETENTION } from '../utils/log-retention';
import { Construct } from 'constructs';

import { RADAR_SCAN_FUNCTION_BASE_NAME } from '../utils/function-names';
import { PY_LAMBDA_ASSET_EXCLUDES, WORKER_TREE_ASSET_EXCLUDES } from '../utils/lambda-asset-excludes';
import { pythonLambdaAsset } from '../utils/python-lambda-asset';
import { grantCacheVersionBump, grantWorkspaceRadarVersionBump, RADAR_VERSION_PARTITION } from '../utils/cache-version-grants';
import { grantClaudeModels } from '../utils/claude-model-grant';
import { grantEmbeddingModel } from '../utils/memory-recall-grant';
import { radarExaParameterName, radarExaParameterStatement } from '../utils/radar-exa-parameter';
import { grantScheduledRunRecord } from '../utils/scheduled-run-grant';
import { scheduleWorker, workerRole } from '../utils/worker-lambda';
import { workspaceListingQueryStatement } from '../utils/workspace-listing-grant';
import { cleanUpRadarExaKeyOnStackDelete } from './radar-exa-key-cleanup';
import {
  grantMigrationFreezeRead, grantMigrationMarkRead, grantWorkspaceStatusRead,
} from '../utils/workspace-resolution-grants';
import { grantWorkspaceRadarExaKeyRead } from '../utils/workspace-secrets';

export interface RadarScanWorkerProps {
  uniqueName: (baseName: string) => string;
  layer: lambda.ILayerVersion;
  kmsKey: kms.IKey;
  radarTable: dynamodb.ITable;
  aggregatesTable: dynamodb.ITable;
  /** voc-workspaces: the platform's listing the schedule's tick fans out to (its WORKSPACES partition only). */
  workspacesTable: dynamodb.ITable;
  /** The deployment prefix (the Exa key parameter's name). */
  deploymentPrefix: string | undefined;
  /** The deployment-prefixed base path of the workspaces' credentials parameters (`ctx.prefixed('voc/ws')`): a
   *  workspace's scan reads its own Exa key there. */
  parameterBasePath: string;
  /** The AgentCore web-search gateway; without it (and without Exa or feeds) a scan records `web_search_unavailable`. */
  webSearch?: { url: string; arn: string; toolName: string };
}

/** Only `jobs/radar_scan`, `jobs/__init__.py` and `shared/` reach this bundle (and its hash). */
function radarScanCode(): lambda.Code {
  return pythonLambdaAsset('lambda', {
    exclude: [
      '/jobs/*', '!/jobs/__init__.py', '!/jobs/radar_scan/',
      '/aggregator/', '/api/', '/processor/', '/research/',
      ...WORKER_TREE_ASSET_EXCLUDES, ...PY_LAMBDA_ASSET_EXCLUDES,
    ],
    copy: [
      'mkdir -p /asset-output/jobs',
      'cp /asset-input/jobs/__init__.py /asset-output/jobs/',
      'cp -r /asset-input/jobs/radar_scan /asset-output/jobs/',
      'cp -r /asset-input/shared /asset-output/',
    ],
  });
}

export function createRadarScanWorker(scope: Construct, id: string, props: RadarScanWorkerProps): void {
  // A plain construct with the same id keeps every logical id the class form had.
  const worker = new Construct(scope, id);
  const { uniqueName, kmsKey, radarTable, aggregatesTable, webSearch } = props;
  const functionName = uniqueName(RADAR_SCAN_FUNCTION_BASE_NAME);
  const { region } = cdk.Stack.of(worker);

  const role = workerRole(worker, 'RadarScanRole');
  // 'utility' surface (release extraction, repointable via the picker) + the Titan embedder (dedupe).
  grantClaudeModels(role, 'invoke');
  grantEmbeddingModel(role, region);
  // (8.00.00, G71) ConditionCheckItem: a "Scan now"'s outcome keeps its requester only while the lock still names them
  // (handler.py `_put_last`, one transaction with the LAST put).
  radarTable.grant(role, 'dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:Query', 'dynamodb:ConditionCheckItem');
  // The Radar version bump after the scan records its outcome (docs/caching.md): the deployment's, or the
  // workspace's own row for a workspace's scan.
  grantCacheVersionBump(radarTable, role, RADAR_VERSION_PARTITION);
  grantWorkspaceRadarVersionBump(radarTable, role);
  // The schedule's tick fans out one run per active workspace (lambda/jobs/radar_scan/handler.py fan_out): the
  // platform's listing of workspaces (one partition, read only), and an asynchronous invoke of this function alone.
  role.addToPolicy(workspaceListingQueryStatement(props.workspacesTable));
  // A workspace's scan writes only while the workspace is active (its META status, projected: 4d-1).
  grantWorkspaceStatusRead(role, props.workspacesTable);
  // The tick skips the deployment's scan while the migration's freeze is set, or once the deployment moved
  // (handler.py `_deployment_frozen`, 7.581.00): the freeze row, its keys only, and the mark, its keys and
  // `migrated_to`.
  grantMigrationFreezeRead(role, props.workspacesTable);
  grantMigrationMarkRead(role, props.workspacesTable);
  role.addToPolicy(new iam.PolicyStatement({
    actions: ['lambda:InvokeFunction'],
    resources: [cdk.Stack.of(worker).formatArn({
      service: 'lambda', resource: 'function', resourceName: functionName, arnFormat: cdk.ArnFormat.COLON_RESOURCE_NAME,
    })],
  }));
  aggregatesTable.grant(role, 'dynamodb:GetItem');
  // The deployment's scan records its run for the migration before it reads the freeze (handler.py `handle_event`,
  // lambda/shared/scheduled_runs.py: 3h-M1 item 6): PutItem of a run row in its own `MIGRATION#job_runs#radar_scan` only.
  grantScheduledRunRecord(role, aggregatesTable, 'radar_scan');
  kmsKey.grantEncryptDecrypt(role);
  role.addToPolicy(radarExaParameterStatement(cdk.Stack.of(worker), props.deploymentPrefix, ['ssm:GetParameter']));
  // A workspace's scan reads its own Exa key (lambda/shared/radar_exa_key.py `load_workspace_exa_key`): that one name
  // in any one workspace, decrypted through SSM.
  const workspaceExaEnv = grantWorkspaceRadarExaKeyRead(cdk.Stack.of(worker), role, props.parameterBasePath, kmsKey);

  const environment: Record<string, string> = {
    RADAR_TABLE: radarTable.tableName,
    AGGREGATES_TABLE: aggregatesTable.tableName,
    RADAR_EXA_PARAMETER: radarExaParameterName(props.deploymentPrefix),
    ...workspaceExaEnv,
    WORKSPACES_TABLE: props.workspacesTable.tableName,
    POWERTOOLS_SERVICE_NAME: RADAR_SCAN_FUNCTION_BASE_NAME,
    LOG_LEVEL: 'INFO',
  };
  if (webSearch) {
    environment.WEB_SEARCH_GATEWAY_URL = webSearch.url;
    environment.WEB_SEARCH_TOOL_NAME = webSearch.toolName;
    role.addToPolicy(new iam.PolicyStatement({ actions: ['bedrock-agentcore:InvokeGateway'], resources: [webSearch.arn] }));
  }

  const fn = new lambda.Function(worker, 'RadarScan', {
    functionName,
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: 'jobs/radar_scan/handler.lambda_handler',
    code: radarScanCode(),
    role,
    timeout: cdk.Duration.minutes(15),
    memorySize: 512,
    // A hidden re-drive would re-pay the searches and model calls; the next tick catches up.
    retryAttempts: 0,
    // A throttled run (the tick's fan-out) waits at most this long; a later one is dropped and the next tick catches up.
    maxEventAge: cdk.Duration.hours(1),
    environment,
    layers: [props.layer],
    logGroup: new logs.LogGroup(worker, 'RadarScanLogs', {
      logGroupName: `/aws/lambda/${functionName}`,
      retention: LOG_RETENTION,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    }),
  });

  // 05:45 UTC daily; the handler decides whether the cadence (daily / weekly / monthly) is due.
  scheduleWorker(worker, 'RadarScanSchedule', fn, uniqueName('voc-radar-scan-schedule'),
    events.Schedule.cron({ hour: '5', minute: '45' }),
    events.RuleTargetInput.fromObject({ mode: 'scheduled' }));
  // The deployment's key goes with this stack under -c protectData=false (at the stack's root: `RadarExaKeyCleanup…`).
  cleanUpRadarExaKeyOnStackDelete(cdk.Stack.of(worker), props.deploymentPrefix, uniqueName);
}
