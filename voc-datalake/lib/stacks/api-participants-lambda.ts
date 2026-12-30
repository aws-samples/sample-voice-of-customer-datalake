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
import { grantExactReads, keyScopedWriteStatement } from '../utils/table-write-grants';
import { emailSenderOf, sesSendStatement } from '../utils/email-sender';
import { appVersion } from '../utils/connector-version';
import { DIGEST_KEY_PARAMETER_ENV, digestKeyParameterName, grantDeploymentParameter } from '../utils/deployment-parameters';
import {
  ENGAGEMENT_API_FUNCTION_BASE_NAME, RETENTION_FUNCTION_BASE_NAME, SETTINGS_API_FUNCTION_BASE_NAME,
} from '../utils/function-names';
import type { ApiStackContext } from './api-context';
import { functionArnByName } from './api-assist-workers';
import {
  grantRequestWorkspace, grantWorkspaceSlugGuardRead,
} from '../utils/workspace-resolution-grants';
import { WORKSPACE_ID_PATTERN, WORKSPACE_RAW_FEATURE_REQUESTS_OBJECTS } from './core-buckets';

/** API Gateway still cuts the REST path at 29 s; the self-invoked send slices get the full minute. */
const ENGAGEMENT_TIMEOUT = cdk.Duration.seconds(60);

/** DynamoDB and SES at ≤ 10/s; 512 MB reached 98.6 % CPU p95 on 2026-11-09, one step up (lib/sizing/policy.ts). */
const ENGAGEMENT_MEMORY_MB = 1024;

/** A queued send continuation older than this is dropped to the failure destination. */
const ENGAGEMENT_MAX_EVENT_AGE = cdk.Duration.hours(1);

/** (8.00.00, G82) The erasure job partitions the boards' raw-copy sweep rows sit in (lambda/shared/
 *  feature_requests_raw_gone.py `queue_sweep`): the deployment's, and one workspace id's. */
const ERASURE_JOB_PARTITIONS = ['JOB#erasure', `WS#${WORKSPACE_ID_PATTERN}#JOB#erasure`];
/** (8.00.00, review cdk-02) What a sweep row holds (feature_requests_raw_gone.py `SWEEP_ROW_ATTRIBUTES`, LOCKSTEP): the
 *  role's one write there is a PutItem of these attributes alone, so it can write no erasure job row (a job needs its
 *  `field`, `value_hash` and `legal_basis`); a participant's erasure by id is started through the settings API. */
export const SWEEP_ROW_ATTRIBUTES = ['pk', 'sk', 'kind', 'entries', 'status', 'queued_at', 'cutoff', 'workspace_id'];

export function createParticipantsLambda(ctx: ApiStackContext): lambda.Function {
  const { stack, allowedOrigin, apiLayer, apiCode } = ctx;
  const {
    participantsTable, featureRequestsTable, projectsTable, aggregatesTable, kmsKey, userPool, boardUserPool,
    frontendDomainName, rawDataBucket,
  } = ctx.props;
  const sender = emailSenderOf(stack.node);
  const functionName = ctx.uniqueName(ENGAGEMENT_API_FUNCTION_BASE_NAME);

  const role = ctx.role('EngagementLambdaRole');
  // Its own two tables, read and written (the gsi1 listings included). (8.00.00, G148) Their reads exactly: GetItem,
  // Query, BatchGetItem (a list's people, shared/participants_tables.py) and ConditionCheckItem (a transaction's
  // checks, participants_tables.py, feature_requests_store.py); no Scan, no stream read, no DescribeTable. Every
  // write as before (grantReadWriteData's four).
  for (const table of [participantsTable, featureRequestsTable]) {
    grantExactReads(table, role, ['GetItem', 'Query', 'BatchGetItem', 'ConditionCheckItem'],
      ['PutItem', 'UpdateItem', 'DeleteItem', 'BatchWriteItem']);
  }
  // shared/project_access.py: the project's META, which holds its owner and members (view / edit checks:
  // shared/project_gate.py read_gate_meta, shared/project_writes.py project_live): GetItem (G148). And a participant
  // link's transaction checks that META beside the link (8.00.00, G116: shared/participants_lists.py
  // link_while_project_stands, shared/project_writes.py project_writable_condition): ConditionCheckItem, which reads
  // no more than the GetItem. No write.
  grantExactReads(projectsTable, role, ['GetItem', 'ConditionCheckItem']);
  // The brand name (default sender name), the categories config and the model picker (the board requests'
  // enrichment, lambda/shared/feature_requests_enrich.py): single items, no index.
  role.addToPolicy(new iam.PolicyStatement({ actions: ['dynamodb:GetItem'], resources: [aggregatesTable.tableArn] }));
  // (8.00.00, G82) A deleted or late board row's raw copies: the sweep row, then voc-retention's sweep (mode
  // `board_raw_gone`, invoked by name, below). (Review cdk-02) A participant erased by id starts the boards erasure of
  // their address through the settings API, as the caller (lambda/shared/participant_supports.py: a synchronous invoke
  // of voc-settings-api, below), so this role writes no erasure job row and takes no erasure lock.
  role.addToPrincipalPolicy(keyScopedWriteStatement(aggregatesTable, ['PutItem'], ERASURE_JOB_PARTITIONS,
    SWEEP_ROW_ATTRIBUTES, { noReturnValues: true }));
  const retentionFunctionName = ctx.uniqueName(RETENTION_FUNCTION_BASE_NAME);
  const settingsFunctionName = ctx.uniqueName(SETTINGS_API_FUNCTION_BASE_NAME);
  kmsKey.grantEncryptDecrypt(role);
  // The participants routes act in the request's workspace (8.00.00, lambda/shared/participants_access.py
  // participants_scope): its admins, or a platform admin who entered it (the live check in the user pool, and the
  // entry's audit row in AUDIT#WS#*), through the stack's one workspace-resolution managed policy; it also covers the
  // boards' resolution without an entry (elevate=False).
  // And M3's freeze row, the cut-over's mark and the default slug's guard (M3-2, 7.551.00): while the freeze stands
  // the deployment's writes here are refused, and default's (the boards' and the enrichment's in a workspace since
  // 7.455.00 and 7.493.00); one-click unsubscribe never is (an opt-out, lambda/shared/deployment_freeze_routes.py
  // REMOVES_ACCESS): their reads are in the same resolution policy, so the role takes no inline copy.
  const workspaceEnv = grantRequestWorkspace(ctx.props.workspacesTable, role, userPool);
  // A workspace's public board page (7.514.00, lambda/shared/workspace_routing.py route_workspace_slug): the slug's
  // guard, projected, then the workspace's status, which the membership reads' projections already cover.
  grantWorkspaceSlugGuardRead(role, ctx.props.workspacesTable);
  // The board requests' enrichment: one `enrichment`-surface Converse call per request, on whichever allowlisted
  // model the picker or a capacity fallback lands on (the stack's shared managed policies: no new resource).
  grantClaudeModels(role, 'invoke');
  // The boards' raw copies (lambda/shared/feature_requests_raw.py): write-once versions of each request
  // and +1, under the feature_requests prefix only, the deployment's and a workspace's (7.494.00). No read, no delete.
  rawDataBucket.grantPut(role, 'raw/feature_requests/*');
  rawDataBucket.grantPut(role, WORKSPACE_RAW_FEATURE_REQUESTS_OBJECTS);
  if (sender !== undefined) role.addToPolicy(sesSendStatement(stack, sender));
  // (8.00.00, G79) The deployment's digest key (lib/utils/deployment-parameters.ts): an `anyone` board's daily counters
  // and a +1's delete record name a person's address by its HMAC (shared/deployment_digest.py); GetParameter on that
  // one name and the key's Decrypt through SSM for it alone.
  const digestKeyName = digestKeyParameterName(ctx.prefixed);
  grantDeploymentParameter(stack, role, kmsKey, digestKeyName, 'read');
  // The send continuation invokes this function by NAME: grantInvoke() would make the role's
  // policy depend on the function that depends on the role.
  role.addToPolicy(new iam.PolicyStatement({
    actions: ['lambda:InvokeFunction'],
    resources: [functionArnByName(ctx, functionName), functionArnByName(ctx, retentionFunctionName),
      functionArnByName(ctx, settingsFunctionName)],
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
      // (8.00.00, G82) the retention worker (VocProcessingStack), by name: a board row's raw-copy sweep
      RETENTION_FUNCTION: retentionFunctionName,
      // (review cdk-02) the settings API, by name: a participant's erasure by id starts the boards erasure there
      SETTINGS_FUNCTION: settingsFunctionName,
      [DIGEST_KEY_PARAMETER_ENV]: digestKeyName,
      ALLOWED_ORIGIN: allowedOrigin,
      POWERTOOLS_SERVICE_NAME: ENGAGEMENT_API_FUNCTION_BASE_NAME,
      LOG_LEVEL: 'INFO',
    },
    layers: [apiLayer],
    logGroup: ctx.logGroup('EngagementApiLogs', functionName),
  });
}
