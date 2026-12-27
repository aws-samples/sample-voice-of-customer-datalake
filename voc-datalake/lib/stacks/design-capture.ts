/**
 * `voc-design-capture` (VocIngestionStack): reads ONE live website's design in the AWS-managed
 * AgentCore browser for a `website` design reference (docs/company-context.md). The settings API
 * (VocApiStack) starts it by async invoke of its deterministic name (DESIGN_CAPTURE_FUNCTION). Its second
 * action, `design_logo_render`, draws a GitHub reference's (sanitised) SVG logo to a PNG with the same grants.
 *
 * Its own least-privilege role:
 * - the managed browser (Start/Stop on aws.browser.v1, the stream connect on `*`), as web_reviews;
 * - bedrock:InvokeModel on the curated allowlist (the vision call on the utility surface, the logo pick on enrichment);
 * - voc-aggregates GetItem on the design-system, model-settings and default-model partitions only, UpdateItem on the
 *   design-system partition only (`dynamodb:LeadingKeys`), and KMS for the table; since part 2b of company context
 *   per workspace, a tenant workspace's design-system partition too (`WS#{one id}#SETTINGS#design_system`: the
 *   event's workspace, written by the settings API from the request's resolved membership);
 * - s3:PutObject on the raw bucket's `company-context/design/logo_preview_*` keys (the logo candidate's
 *   preview, downloaded through the SSRF-guarded fetch, or the PNG the browser rendered from an SVG logo and
 *   its sanitised SVG) and `company-context/design/icons_*` (the page's icons, copied locally), and the same two
 *   under a tenant workspace's `ws/{one id}/company-context/design/`; no read, no delete, no other prefix;
 * - since 7.341.00, GetItem of a workspace's `META` status in voc-workspaces (the capture and the render skip a
 *   workspace that is not active);
 * - nothing else: no secrets, no queue.
 *
 * The bundle is the worker (lambda/design_capture), the three web_reviews browser modules flat beside
 * it, plugins/_shared (agentcore_browser logs through it) and lambda/shared; the ingestion layer carries
 * websocket-client. Resources are created on the stack itself (logical ids `DesignCapture*`).
 */
import { MODEL_CHECK_PARTITION, MODEL_DEFAULT_PARTITION } from '../utils/model-allowlist';
import * as cdk from 'aws-cdk-lib';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as kms from 'aws-cdk-lib/aws-kms';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as logs from 'aws-cdk-lib/aws-logs';
import { LOG_RETENTION } from '../utils/log-retention';
import type * as s3 from 'aws-cdk-lib/aws-s3';
import { acknowledgeNag } from '../utils/nag-ack';
import { grantClaudeModels } from '../utils/claude-model-grant';
import { rootPluginAssetExcludes } from '../utils/lambda-asset-excludes';
import { pythonLambdaAsset } from '../utils/python-lambda-asset';
import { DESIGN_CAPTURE_FUNCTION_BASE_NAME } from '../utils/function-names';
import { browserPlugin } from '../plugin-capabilities';
import { BROWSER_STREAM_SUPPRESSION, managedBrowserStatements } from './ingestion-roles';
import { WORKSPACE_DESIGN_PREFIX, WORKSPACE_ID_PATTERN } from './core-buckets';
import { grantWorkspaceStatusRead } from '../utils/workspace-resolution-grants';

/** The aggregates partitions the worker reads (shared/company_context.py, shared/model_config.py). */
export const DESIGN_SYSTEM_PARTITION = 'SETTINGS#design_system';
/** A tenant workspace's design system partition, one workspace id (shared/company_context.py design_system_key). */
export const WORKSPACE_DESIGN_SYSTEM_PARTITION = `WS#${WORKSPACE_ID_PATTERN}#${DESIGN_SYSTEM_PARTITION}`;
export const MODEL_SETTINGS_PARTITION = 'SETTINGS#model';
/** A workspace's AI-model picks, one workspace id (lambda/shared/model_config.py `picks_key`, 8.00.00): read by a call
 *  attributed to that workspace. */
export const WORKSPACE_MODEL_SETTINGS_PARTITION = `WS#${WORKSPACE_ID_PATTERN}#${MODEL_SETTINGS_PARTITION}`;
/** A logo preview's and a reference's icon folder's names in a design prefix (the deployment's or a workspace's). */
export const LOGO_PREVIEW_NAME = 'logo_preview_';
export const DESIGN_ICONS_NAME = 'icons_';
/** Where a logo candidate's preview is stored (shared/extracted_design.py LOGO_PREVIEW_PREFIX), its sanitised SVG too. */
export const LOGO_PREVIEW_PREFIX = `company-context/design/${LOGO_PREVIEW_NAME}`;
/** Where a website reference's copied icons are stored (shared/extracted_design.py ICONS_PREFIX). */
export const DESIGN_ICONS_PREFIX = `company-context/design/${DESIGN_ICONS_NAME}`;
/** One page and one vision call; the browser session itself is capped at 120 s in the worker. */
export const DESIGN_CAPTURE_TIMEOUT = cdk.Duration.minutes(5);
export const DESIGN_CAPTURE_MEMORY_MB = 512;
/** The browser plugin's modules the worker reuses (copied flat beside it). */
const REUSED_BROWSER_MODULES = ['agentcore_browser.py', 'cdp_client.py', 'block_detection.py'];
const OWN_TREE_EXCLUDE = '/lambda/design_capture/';
/** The plugin whose ingestor drives the AgentCore browser (`infrastructure.ingestor.browser`, lib/plugin-capabilities.ts:
 *  never its id, TENETS.md tenet 5). */
const BROWSER_PLUGIN = browserPlugin();

export interface DesignCaptureProps {
  aggregatesTable: dynamodb.ITable;
  /** voc-workspaces: a workspace's `META` status, read before a workspace's capture or render writes anything. */
  workspacesTable: dynamodb.ITable;
  rawDataBucket: s3.IBucket;
  kmsKey: kms.IKey;
  layer: lambda.ILayerVersion;
  allPluginIds: string[];
  functionName: string;
  logGroupName: string;
}

function designCaptureCode(allPluginIds: string[]): lambda.Code {
  const ingestor = `/asset-input/plugins/${BROWSER_PLUGIN}/ingestor`;
  return pythonLambdaAsset('.', {
    exclude: rootPluginAssetExcludes(BROWSER_PLUGIN, allPluginIds).filter((pattern) => pattern !== OWN_TREE_EXCLUDE),
    copy: [
      'mkdir -p /asset-output',
      // The worker's own test_*.py files match this glob too; the prune drops them.
      'cp /asset-input/lambda/design_capture/*.py /asset-output/',
      ...REUSED_BROWSER_MODULES.map((module) => `cp ${ingestor}/${module} /asset-output/`),
      'cp -r /asset-input/plugins/_shared /asset-output/',
      'cp -r /asset-input/lambda/shared /asset-output/',
    ],
  });
}

function designCaptureRole(stack: cdk.Stack, props: DesignCaptureProps): iam.Role {
  const { aggregatesTable, kmsKey, rawDataBucket } = props;
  const role = new iam.Role(stack, 'DesignCaptureRole', {
    assumedBy: new iam.ServicePrincipal('lambda.amazonaws.com'),
  });
  for (const statement of managedBrowserStatements(stack)) role.addToPolicy(statement);
  grantClaudeModels(role, 'invoke');
  // A tenant workspace's design system too (company context per workspace, part 2b): the reference the event names
  // is read and recorded in its workspace's partition, one workspace id in the pattern (StringLike; the deployment's
  // partitions have no wildcard, so they match exactly as before).
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'ReadDesignAndModelSettings',
    actions: ['dynamodb:GetItem'],
    resources: [aggregatesTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [
      DESIGN_SYSTEM_PARTITION, WORKSPACE_DESIGN_SYSTEM_PARTITION, MODEL_SETTINGS_PARTITION, MODEL_DEFAULT_PARTITION,
      // (the model check, read with the model settings: lambda/shared/model_config.py; a workspace's capture or
      // render resolves its model in that workspace's picks, 8.00.00)
      MODEL_CHECK_PARTITION, WORKSPACE_MODEL_SETTINGS_PARTITION] } },
  }));
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'RecordDesignReferenceOutcome',
    actions: ['dynamodb:UpdateItem'],
    resources: [aggregatesTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [
      DESIGN_SYSTEM_PARTITION, WORKSPACE_DESIGN_SYSTEM_PARTITION] } },
  }));
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'StoreLogoCandidatePreview',
    actions: ['s3:PutObject'],
    resources: [
      rawDataBucket.arnForObjects(`${LOGO_PREVIEW_PREFIX}*`), rawDataBucket.arnForObjects(`${DESIGN_ICONS_PREFIX}*`),
      rawDataBucket.arnForObjects(`${WORKSPACE_DESIGN_PREFIX}${LOGO_PREVIEW_NAME}*`),
      rawDataBucket.arnForObjects(`${WORKSPACE_DESIGN_PREFIX}${DESIGN_ICONS_NAME}*`),
    ],
  }));
  kmsKey.grantEncryptDecrypt(role);
  // A workspace's capture or render writes only while the workspace is active, as every writer of a workspace's
  // data: its `META` status alone (lambda/shared/ws_repo.py workspace_is_active), never a name, slug or member.
  grantWorkspaceStatusRead(role, props.workspacesTable);
  acknowledgeNag(role, [BROWSER_STREAM_SUPPRESSION]);
  return role;
}

export function createDesignCapture(stack: cdk.Stack, props: DesignCaptureProps): lambda.Function {
  const { aggregatesTable, rawDataBucket, layer, allPluginIds, functionName, logGroupName } = props;
  return new lambda.Function(stack, 'DesignCapture', {
    functionName,
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: 'capture_handler.lambda_handler',
    code: designCaptureCode(allPluginIds),
    role: designCaptureRole(stack, props),
    timeout: DESIGN_CAPTURE_TIMEOUT,
    memorySize: DESIGN_CAPTURE_MEMORY_MB,
    // A retry would open another billed browser session; the outcome is recorded on the reference.
    retryAttempts: 0,
    maxEventAge: cdk.Duration.hours(1),
    environment: {
      AGGREGATES_TABLE: aggregatesTable.tableName,
      WORKSPACES_TABLE: props.workspacesTable.tableName,
      RAW_DATA_BUCKET: rawDataBucket.bucketName,
      POWERTOOLS_SERVICE_NAME: DESIGN_CAPTURE_FUNCTION_BASE_NAME,
      LOG_LEVEL: 'INFO',
    },
    layers: [layer],
    logGroup: new logs.LogGroup(stack, 'DesignCaptureLogs', {
      logGroupName,
      retention: LOG_RETENTION,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    }),
  });
}
