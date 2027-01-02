/**
 * The Radar API, `voc-radar-api` (VocApiStack, docs/radar.md; handler
 * lambda/api/radar_handler.py): /radar and /radar/{proxy+}.
 *
 * Built ON the stack (stable logical id `RadarApi…`, like every api-*.ts builder).
 * Its own role (inside a workspace every route acts on that workspace's Radar, docs/multi-workspace.md):
 *   - voc-radar: GetItem / Query / BatchGetItem (brands' counters, reviews, releases, scan state) + PutItem held by IAM
 *     to the settings partitions, `SETTINGS#radar` and one workspace id's `WS#{ws}#SETTINGS#radar` (Settings ->
 *     Radar; the handler gates it to the deployment's admins, or to the workspace's admins inside one);
 *   - the stack's workspace-resolution policy (`WORKSPACES_TABLE`) and Cognito AdminListGroupsForUser /
 *     AdminGetUser on the user pool (`USER_POOL_ID`: a platform admin's entry, live-checked);
 *   - aggregates: GetItem / Query (source profiles = the brands, category access
 *     and config, and OUR per-category counters for the comparison); the brand guard a workspace's brand-list save
 *     writes (lib/utils/radar-brand-guard-grants.ts `grantBrandGuardWrite`): PutItem only in one workspace id's own
 *     `WS#{ws}#RADAR_BRAND_GUARD`, and on its `WS#{ws}#PLUGIN_CONFIG` a ConditionCheckItem and an UpdateItem of a legacy
 *     guard's `moved_at` alone (never a put: the role cannot replace a workspace's scraper or connector lists);
 *   - lambda:InvokeFunction on `voc-radar-scan` by name ("Scan now", admin);
 *   - ssm:PutParameter / DeleteParameter / GetParameter on exactly the Exa key parameter
 *     (`lib/utils/radar-exa-parameter.ts`; PUT / DELETE /radar/settings/exa-key, admin; GET reads it
 *     WITHOUT decryption for `exa_configured`), and the same three on a workspace's own key,
 *     `{prefix}/ws_<one id>/credentials/_radar_exa`, with kms:Encrypt through SSM for its put
 *     (`lib/utils/workspace-secrets.ts` `grantWorkspaceRadarExaKey`; inside a workspace, its admins);
 *   - the read cache (docs/caching.md): BatchGetItem on both tables (one call reads
 *     the data/config/Radar versions) and UpdateItem on `SETTINGS#radar` and one workspace id's
 *     `WS#{ws}#SETTINGS#radar` only (the Radar version bump after a brand-list or settings save).
 */
import * as cdk from 'aws-cdk-lib';
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as lambda from 'aws-cdk-lib/aws-lambda';

import { RADAR_API_FUNCTION_BASE_NAME, RADAR_SCAN_FUNCTION_BASE_NAME } from '../utils/function-names';
import {
  grantCacheVersionBump, grantWorkspaceRadarVersionBump, RADAR_VERSION_PARTITION, WORKSPACE_RADAR_SETTINGS_PARTITION,
} from '../utils/cache-version-grants';
import { grantBrandGuardWrite } from '../utils/radar-brand-guard-grants';
import { grantWorkspaceResolution } from '../utils/workspace-resolution-grants';
import { grantWriteAudit } from '../utils/write-audit-grants';
import { radarExaParameterName, radarExaParameterStatement } from '../utils/radar-exa-parameter';
import { grantWorkspaceRadarExaKey, WORKSPACE_PARAMETER_BASE_PATH } from '../utils/workspace-secrets';
import type { ApiStackContext } from './api-context';
import { createApiPythonFunction } from './api-python-function';

export function createRadarLambda(ctx: ApiStackContext): lambda.Function {
  const { stack, deploymentPrefix } = ctx;
  const { radarTable, aggregatesTable, kmsKey } = ctx.props;
  const scanFunctionName = ctx.uniqueName(RADAR_SCAN_FUNCTION_BASE_NAME);

  const role = ctx.role('RadarLambdaRole');
  radarTable.grant(role, 'dynamodb:GetItem', 'dynamodb:Query', 'dynamodb:BatchGetItem');
  // Its only writes are the settings rows (the brand list, the scan settings): the deployment's SETTINGS#radar and
  // a workspace's WS#{one id}#SETTINGS#radar (lambda/shared/radar_keys.py), never a review, release or scan row.
  role.addToPolicy(new iam.PolicyStatement({
    actions: ['dynamodb:PutItem'],
    resources: [radarTable.tableArn],
    conditions: { 'ForAllValues:StringLike': {
      'dynamodb:LeadingKeys': [RADAR_VERSION_PARTITION, WORKSPACE_RADAR_SETTINGS_PARTITION],
    } },
  }));
  aggregatesTable.grant(role, 'dynamodb:GetItem', 'dynamodb:Query', 'dynamodb:BatchGetItem');
  grantBrandGuardWrite(aggregatesTable, role);
  // (8.00.00, G139) A write's audit row, the deployment's (a workspace's goes through the resolution policy).
  grantWriteAudit(aggregatesTable, role);
  grantCacheVersionBump(radarTable, role, RADAR_VERSION_PARTITION);
  grantWorkspaceRadarVersionBump(radarTable, role);
  // Inside a workspace every route acts on its Radar (lambda/api/radar_handler.py): the caller's membership, and a
  // platform admin's entry (decision 2) live-checked in Cognito and audited (lambda/shared/request_workspace.py).
  const workspaceEnv = grantWorkspaceResolution(ctx.props.workspacesTable, role);
  ctx.props.userPool.grant(role, 'cognito-idp:AdminListGroupsForUser', 'cognito-idp:AdminGetUser');
  kmsKey.grantEncryptDecrypt(role);
  role.addToPolicy(new iam.PolicyStatement({
    actions: ['lambda:InvokeFunction'],
    resources: [stack.formatArn({
      service: 'lambda', resource: 'function', resourceName: scanFunctionName, arnFormat: cdk.ArnFormat.COLON_RESOURCE_NAME,
    })],
  }));
  role.addToPolicy(radarExaParameterStatement(stack, deploymentPrefix,
    ['ssm:PutParameter', 'ssm:DeleteParameter', 'ssm:GetParameter']));
  // Inside a workspace the key is its own (lambda/shared/radar_exa_routes.py): that one name in any one workspace.
  const workspaceExaEnv = grantWorkspaceRadarExaKey(stack, role, ctx.prefixed(WORKSPACE_PARAMETER_BASE_PATH), kmsKey);
  // The deployment's key goes with VocProcessingStack under -c protectData=false (8.00.00, radar-exa-key-cleanup.ts,
  // beside the scan worker that reads it: radar-scan-worker.ts).

  return createApiPythonFunction(ctx, {
    id: 'RadarApi',
    baseName: RADAR_API_FUNCTION_BASE_NAME,
    handlerFile: 'radar_handler.py',
    role,
    memorySize: 1769, // one vCPU 2026-10-23: single-threaded Python gains nothing above it (lib/sizing/policy.ts)
    environment: {
      RADAR_TABLE: radarTable.tableName,
      AGGREGATES_TABLE: aggregatesTable.tableName,
      RADAR_SCAN_FUNCTION: scanFunctionName,
      RADAR_EXA_PARAMETER: radarExaParameterName(deploymentPrefix),
      USER_POOL_ID: ctx.props.userPool.userPoolId,
      ...workspaceEnv,
      ...workspaceExaEnv,
    },
  });
}
