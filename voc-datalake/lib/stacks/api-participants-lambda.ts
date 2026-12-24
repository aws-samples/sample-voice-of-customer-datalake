/**
 * VocApiStack's engagement API: ONE Lambda, `voc-engagement-api` (lambda/api/engagement_handler.py),
 * serving the participants routes (/participants/*, the public POST /unsubscribe) and the
 * feature-request board (/feature-requests/*). One function, not two, for the stack's resource
 * budget and because both domains write the participants table (a board "promote" creates people
 * and a list).
 *
 * `POST /participants/asks` records the ask and its recipients, then async-invokes THIS function by
 * name (`{"engagement_job": "send_ask", …}`); each invocation sends a slice and re-invokes itself
 * with the next cursor. So the function carries the async failure destination (#253) and no retry
 * — a hidden re-drive could email a recipient twice. Creating or editing a board request async-invokes
 * it the same way (`{"engagement_job": "enrich_feature_request", …}`) for the request's enrichment.
 *
 * Resources are created on the stack itself — see api-context.ts.
 */
import * as cdk from 'aws-cdk-lib';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import { grantClaudeModels } from '../utils/claude-model-grant';
import { emailSenderOf, sesSendStatement } from '../utils/email-sender';
import { appVersion } from '../utils/connector-version';
import type { ApiStackContext } from './api-context';
import { functionArnByName } from './api-assist-workers';
import {
  grantMigrationFreezeRead, grantMigrationMarkRead, grantWorkspaceMembershipReads, grantWorkspaceSlugGuardRead,
} from '../utils/workspace-resolution-grants';
import { WORKSPACE_RAW_FEATURE_REQUESTS_OBJECTS } from './core-buckets';

/** Base physical name (before `uniqueName()`); also its POWERTOOLS_SERVICE_NAME. */
const ENGAGEMENT_API_FUNCTION_BASE_NAME = 'voc-engagement-api';

/** API Gateway still cuts the REST path at 29 s; the self-invoked send slices get the full minute. */
const ENGAGEMENT_TIMEOUT = cdk.Duration.seconds(60);

/** DynamoDB and SES at ≤ 10/s; 512 MB reached 98.6 % CPU p95 on 2026-11-09, one step up (lib/sizing/policy.ts). */
const ENGAGEMENT_MEMORY_MB = 1024;

/** A queued send continuation older than this is dropped to the failure destination. */
const ENGAGEMENT_MAX_EVENT_AGE = cdk.Duration.hours(1);

export function createParticipantsLambda(ctx: ApiStackContext): lambda.Function {
  const { stack, allowedOrigin, apiLayer, apiCode } = ctx;
  const {
    participantsTable, featureRequestsTable, projectsTable, aggregatesTable, kmsKey, userPool, boardUserPool,
    frontendDomainName, rawDataBucket,
  } = ctx.props;
  const sender = emailSenderOf(stack.node);
  const functionName = ctx.uniqueName(ENGAGEMENT_API_FUNCTION_BASE_NAME);

  const role = ctx.role('EngagementLambdaRole');
  // Its own two tables, read and written (the gsi1 listings included).
  participantsTable.grantReadWriteData(role);
  featureRequestsTable.grantReadWriteData(role);
  // shared/project_access.py: the project META and its members (view / edit checks).
  projectsTable.grantReadData(role);
  // The brand name (default sender name), the categories config and the model picker (the board requests'
  // enrichment, lambda/shared/feature_requests_enrich.py): single items, no index.
  role.addToPolicy(new iam.PolicyStatement({ actions: ['dynamodb:GetItem'], resources: [aggregatesTable.tableArn] }));
  kmsKey.grantEncryptDecrypt(role);
  // The deployment writes' refusal from a workspace other than default before the flip (Promote, a new list, a list's
  // members, a new person, a project's participants: lambda/shared/project_request_scope.py refuse_deployment_write_in_workspace):
  // the request's workspace resolved without a platform admin's entry, so the membership reads alone.
  // And M3's freeze row, the cut-over's mark and the default slug's guard (M3-2, 7.551.00): while the freeze stands
  // the deployment's writes here are refused, and default's (the boards' and the enrichment's in a workspace since
  // 7.455.00 and 7.493.00); one-click unsubscribe never is (an opt-out, lambda/shared/deployment_freeze_routes.py
  // REMOVES_ACCESS).
  const workspaceEnv = grantWorkspaceMembershipReads(ctx.props.workspacesTable, role);
  // A workspace's public board page (7.514.00, lambda/shared/workspace_routing.py route_workspace_slug): the slug's
  // guard, projected, then the workspace's status, which the membership reads' projections already cover.
  grantWorkspaceSlugGuardRead(role, ctx.props.workspacesTable);
  // M3-2's freeze row and mark; its `default` guard read (`pk`, `sk`, `workspace_id`) is the slug guard read's above
  // (`SLUG#*`, the same three and `deleted_at`), so the role takes no second statement for it.
  grantMigrationFreezeRead(role, ctx.props.workspacesTable);
  grantMigrationMarkRead(role, ctx.props.workspacesTable);
  // The board requests' enrichment: one `enrichment`-surface Converse call per request, on whichever allowlisted
  // model the picker or a capacity fallback lands on (the stack's shared managed policies: no new resource).
  grantClaudeModels(role, 'invoke');
  // The boards' raw copies (lambda/shared/feature_requests_raw.py): write-once versions of each request
  // and +1, under the feature_requests prefix only, the deployment's and a workspace's (7.494.00). No read, no delete.
  rawDataBucket.grantPut(role, 'raw/feature_requests/*');
  rawDataBucket.grantPut(role, WORKSPACE_RAW_FEATURE_REQUESTS_OBJECTS);
  if (sender !== undefined) role.addToPolicy(sesSendStatement(stack, sender));
  // The send continuation invokes this function by NAME: grantInvoke() would make the role's
  // policy depend on the function that depends on the role.
  role.addToPolicy(new iam.PolicyStatement({
    actions: ['lambda:InvokeFunction'],
    resources: [functionArnByName(ctx, functionName)],
  }));

  return new lambda.Function(stack, 'EngagementApi', {
    functionName,
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: 'engagement_handler.lambda_handler',
    code: apiCode('engagement_handler.py'),
    role,
    timeout: ENGAGEMENT_TIMEOUT,
    memorySize: ENGAGEMENT_MEMORY_MB,
    retryAttempts: 0,
    maxEventAge: ENGAGEMENT_MAX_EVENT_AGE,
    onFailure: ctx.asyncFailureDestination,
    environment: {
      PARTICIPANTS_TABLE: participantsTable.tableName,
      FEATURE_REQUESTS_TABLE: featureRequestsTable.tableName,
      PROJECTS_TABLE: projectsTable.tableName,
      AGGREGATES_TABLE: aggregatesTable.tableName,
      ...workspaceEnv,
      // The boards' raw copies and their connector-version (lambda/shared/feature_requests_raw.py).
      RAW_DATA_BUCKET: rawDataBucket.bucketName,
      APP_VERSION: appVersion(),
      // '' = email sending off (POST /participants/asks answers 409 email_not_configured).
      EMAIL_FROM: sender?.address ?? '',
      FRONTEND_URL: `https://${frontendDomainName}`,
      APP_USER_POOL_ID: userPool.userPoolId,
      // The board pool exists on every deployment since 5.45.00 (core-board-auth.ts).
      BOARD_USER_POOL_ID: boardUserPool.userPoolId,
      ENGAGEMENT_FUNCTION: functionName,
      ALLOWED_ORIGIN: allowedOrigin,
      POWERTOOLS_SERVICE_NAME: ENGAGEMENT_API_FUNCTION_BASE_NAME,
      LOG_LEVEL: 'INFO',
    },
    layers: [apiLayer],
    logGroup: ctx.logGroup('EngagementApiLogs', functionName),
  });
}
