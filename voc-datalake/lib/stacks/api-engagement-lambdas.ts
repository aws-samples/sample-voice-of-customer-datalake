/**
 * VocApiStack's people-facing API Lambdas: logs, users, feedback forms (the
 * embeddable widget), anonymous ballots and chat sessions.
 * Resources are created on the stack itself — see api-context.ts.
 */
import * as cdk from 'aws-cdk-lib';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as path from 'path';
import { acknowledgeNag, resourceFinding } from '../utils/nag-ack';
import { getEnabledPlugins, loadPlugins } from '../plugin-loader';
import { snapStartFunctionProps } from '../utils/snapstart';
import { PII_REDACTION_ENV, piiDetectionStatement } from '../utils/pii-redaction';
import { FEEDBACK_FORM_API_FUNCTION_BASE_NAME, USERS_API_FUNCTION_BASE_NAME } from '../utils/function-names';
import { AGGREGATES_VERSION_PARTITION, grantCacheVersionBump, grantWorkspaceCacheVersionBump } from '../utils/cache-version-grants';
import { appVersion } from '../utils/connector-version';
import { grantExactReads, grantKeyScopedWrites, grantWrites } from '../utils/table-write-grants';
import { WRITE_AUDIT_PARTITION } from '../utils/write-audit-grants';
import { IDENTITY_PARTITIONS } from '../utils/identity-rows';
import {
  grantFreezeRefusalReads, grantRequestWorkspace, grantWorkspaceMembershipReads, grantWorkspaceResolution,
} from '../utils/workspace-resolution-grants';
import { WORKSPACE_ID_PATTERN, WORKSPACE_RAW_LAYER_PREFIX } from './core-buckets';
import type { ApiStackContext } from './api-context';
import { OPS_ALERTS_NAG_REASON, opsAlertsWiring } from './dlq-alarms';
import { grantLogsDiagnostics } from './api-logs-diagnostics';
import { readsCustomModelRegistry } from '../utils/custom-models';
import { workspaceListingQueryStatement } from '../utils/workspace-listing-grant';
import { PUBLIC_WIDGET_ORIGIN } from './api-gateway';

export interface EngagementLambdas {
  logsLambda: lambda.Function;
  usersLambda: lambda.Function;
  feedbackFormLambda: lambda.Function;
  ballotsLambda: lambda.Function;
  chatLambda: lambda.Function;
}

/** What the engagement Lambdas take from the data builder (see `DataLambdas`). */
export interface EngagementInputs {
  enabledSourcesEnv: string;
}

/** The chat API Lambda's timeout (voc-chat-api, lambda/api/chat_handler.py): a chat route's write lands within it of
 *  its fresh workspace resolution, so the workspace hard delete's fence depends on it (docs/multi-workspace.md,
 *  "Export and delete", step 4: the fence is at least the status cache's TTL plus the longer of it and
 *  CHAT_STREAM_TIMEOUT plus a minute; api-stack-assist-workers.test.ts holds it there). */
export const CHAT_API_TIMEOUT = cdk.Duration.seconds(30);

/** A membership's two rows (lambda/shared/workspace_members.py): `WS#{ws}` / `MEMBER#{sub}` and `USER#{sub}` / `WS#{ws}`. */
const MEMBERSHIP_PARTITIONS = ['USER#*', 'WS#*'];
/** A workspace's audit partition, the only one the users API writes in voc-workspaces (lib/utils/audit-row-guard.ts). */
const WORKSPACE_AUDIT_PARTITION = 'AUDIT#WS#*';

/** A workspace form's lookup row in voc-workspaces (lambda/shared/workspace_routing.py): `FORM#{form id}` / `META`. */
const FORM_LOOKUP_PARTITION = 'FORM#*';

/**
 * The feedback forms API in a workspace (docs/multi-workspace.md, "Public and non-user entry points"): the signed-in
 * routes resolve X-Workspace-Id through the stack's one workspace-resolution policy (lib/utils/workspace-resolution-
 * grants.ts: GetItem on `WS#*` and `AUDIT#WS#*`, PutItem on `AUDIT#WS#*` only, which also covers a workspace form's
 * `form_deleted` audit row; and the live platform-admin check), and a workspace's form has a lookup row `FORM#{id}` the
 * public routes read (GetItem), its create writes (a conditional PutItem) and its delete removes (a conditional
 * DeleteItem): `dynamodb:LeadingKeys` `FORM#*` for those three, nothing else of the table (no Query, Scan or
 * UpdateItem). The row is routing configuration, not customer data (lib/customer-data-deletes.test.ts names it).
 */
function grantFormRouting(ctx: ApiStackContext, role: iam.Role): Record<string, string> {
  const { workspacesTable, userPool } = ctx.props;
  const resolutionEnv = grantRequestWorkspace(workspacesTable, role, userPool);
  role.addToPolicy(new iam.PolicyStatement({
    actions: ['dynamodb:GetItem'], resources: [workspacesTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [FORM_LOOKUP_PARTITION] } },
  }));
  grantKeyScopedWrites(workspacesTable, role, ['PutItem', 'DeleteItem'], [FORM_LOOKUP_PARTITION]);
  // A form put live in a workspace is conditional on its trial (7.71.00, lambda/shared/ws_repo.py `unpaused_in`): one
  // ConditionCheck of the workspace's META in the save's own transaction, which writes nothing.
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'FormPublishUnpaused', actions: ['dynamodb:ConditionCheckItem'], resources: [workspacesTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['WS#*'] } },
  }));
  return resolutionEnv;
}

/**
 * DELETE /users/{username} also removes the user's workspace memberships (lambda/shared/workspace_members.py
 * plan_user_removal, remove_user_memberships), so the users API reaches voc-workspaces in these keys only
 * (`dynamodb:LeadingKeys`): Query on `USER#*` (the user's workspaces) and `WS#*` (another admin of a workspace);
 * GetItem on `WS#*` (the user's MEMBER# role) and `AUDIT#WS#*` (an audit row read back after a retried put); PutItem on
 * `AUDIT#WS#*` (each removal's audit row, written first; the audit-row guard names this role a writer of that
 * partition only); DeleteItem on `USER#*` and `WS#*` (the two rows; IAM cannot pin a sort key, so `META` in `WS#*` is
 * in reach of IAM and kept out by the code, which deletes MEMBER# keys only); ConditionCheckItem on `WS#*` (the other
 * admin still is one). No Scan, no UpdateItem, no BatchWriteItem.
 */
function grantDeletedUserMemberships(ctx: ApiStackContext, role: iam.Role): void {
  const { workspacesTable } = ctx.props;
  const scoped = (actions: string[], partitions: string[]) => new iam.PolicyStatement({
    actions, resources: [workspacesTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': partitions } },
  });
  role.addToPolicy(scoped(['dynamodb:Query'], MEMBERSHIP_PARTITIONS));
  role.addToPolicy(scoped(['dynamodb:GetItem'], [WORKSPACE_AUDIT_PARTITION, 'WS#*']));
  role.addToPolicy(scoped(['dynamodb:ConditionCheckItem'], ['WS#*']));
  grantKeyScopedWrites(workspacesTable, role, ['PutItem'], [WORKSPACE_AUDIT_PARTITION]);
  grantKeyScopedWrites(workspacesTable, role, ['DeleteItem'], MEMBERSHIP_PARTITIONS);
}

export function createEngagementLambdas(ctx: ApiStackContext, inputs: EngagementInputs): EngagementLambdas {
  const { stack, allowedOrigin, apiLayer, apiCode: createApiLambdaCode } = ctx;
  const {
    feedbackTable, aggregatesTable, projectsTable, conversationsTable, kmsKey, userPool, processingQueueUrl,
    processingQueueArn, brandName, participantsTable, rawDataBucket, primaryLanguage,
  } = ctx.props;

  // Logs API — also runs alerting (Settings → Logs → Alerts): it creates and
  // deletes the CloudWatch alarms at runtime and manages the topic's email
  // recipients, so it gets the alert targets by name and exact-resource grants.
  const logsRole = ctx.role('LogsLambdaRole');
  // Alert settings (UpdateItem, shared/ops_alerts_service.py); DELETE /logs/validation/{source} clears that
  // source's LOGS#validation#<source> rows, or one workspace's WS#{ws}#LOGS#validation#<source> for its admins,
  // with batches of deletes (BatchWriteItem), after its record (the PutItem below).
  // (8.00.00, G148) Exactly the reads it makes: GetItem (the alert settings, a run), Query (a source's or a workspace's
  // LOGS#validation#<source> rows, the processing logs) and BatchGetItem (every source's breaker in one read for System
  // → Environment, shared/system_environment.py read_circuits); no Scan, no stream read, no DescribeTable. Then the
  // alerts row's UpdateItem with the key's write actions.
  grantExactReads(aggregatesTable, logsRole, ['GetItem', 'Query', 'BatchGetItem']);
  grantWrites(aggregatesTable, logsRole, ['UpdateItem']);
  grantKeyScopedWrites(aggregatesTable, logsRole, ['BatchWriteItem'],
    ['LOGS#validation#*', `WS#${WORKSPACE_ID_PATTERN}#LOGS#validation#*`]);
  // The deployment's clear is recorded first: its AUDIT#delete row (lambda/shared/delete_audit.py), a new row each time;
  // the role is that partition's audit writer only (lib/utils/audit-row-guard.ts).
  // (8.00.00, G139) and each accepted write's audit row, the deployment's (lambda/shared/write_audit.py).
  grantKeyScopedWrites(aggregatesTable, logsRole, ['PutItem'], ['AUDIT#delete', WRITE_AUDIT_PARTITION]);
  // The logs routes resolve X-Workspace-Id (the stack's one resolution policy: its AUDIT#WS#* put also takes the
  // audit row of a workspace's clear, written before it); the live platform-admin check's Cognito reads below.
  const logsWorkspaceEnv = grantRequestWorkspace(ctx.props.workspacesTable, logsRole, userPool);
  // (8.00.00, G177) System → Environment counts each active workspace's reviews waiting for their enrichment
  // (lambda/shared/enrichment_pending_counts.py): the workspaces' listing, that one partition.
  logsRole.addToPolicy(workspaceListingQueryStatement(ctx.props.workspacesTable, 'QueryWorkspaceListing'));
  kmsKey.grantDecrypt(logsRole);
  const opsAlerts = opsAlertsWiring({
    stack,
    uniqueName: ctx.uniqueName,
    enabledPlugins: getEnabledPlugins(loadPlugins(path.join(__dirname, '../../plugins')), ctx.props.enabledSources),
  });
  for (const statement of opsAlerts.statements) logsRole.addToPolicy(statement);
  acknowledgeNag(logsRole, [{
    id: 'AwsSolutions-IAM5',
    reason: OPS_ALERTS_NAG_REASON,
    // The prefixed write grant, and cloudwatch:DescribeAlarms (read-only list call, authorized against alarm:*).
    findings: opsAlerts.alarmArns.map(resourceFinding),
  }]);

  // The alert writes are a platform admin's (alarms on the deployment's own Lambdas, docs/multi-workspace.md): the
  // live check reads the caller's groups and account (lambda/shared/platform_admin_gate.py), with the Cognito reads
  // grantRequestWorkspace gave the role above.

  // Administration → Logs diagnostics: log search, failure-queue peek (api-logs-diagnostics.ts).
  const diagnosticsEnv = grantLogsDiagnostics(ctx, logsRole, {
    opsAlertsQueues: opsAlerts.environment.OPS_ALERTS_QUEUES ?? '',
    // A plain string (the stack's name), not a token: no cross-stack reference.
    coreStackName: cdk.Stack.of(userPool).stackName,
  });

  const logsLambda = new lambda.Function(stack, 'LogsApi', {
    functionName: ctx.uniqueName('voc-logs-api'),
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: 'logs_handler.lambda_handler',
    code: createApiLambdaCode('logs_handler.py'),
    role: logsRole,
    timeout: cdk.Duration.seconds(30),
    memorySize: 1769, // one vCPU 2026-10-23: single-threaded Python gains nothing above it (lib/sizing/policy.ts)
    environment: { AGGREGATES_TABLE: aggregatesTable.tableName, ...logsWorkspaceEnv, ALLOWED_ORIGIN: allowedOrigin, POWERTOOLS_SERVICE_NAME: 'voc-logs-api', LOG_LEVEL: 'INFO', ENABLED_SOURCES: inputs.enabledSourcesEnv, ...diagnosticsEnv, WEB_SEARCH_ENABLED: ctx.props.webSearchGatewayUrl !== undefined ? 'true' : 'false', ...opsAlerts.environment },
    layers: [apiLayer],
    logGroup: ctx.logGroup('LogsApiLogs', ctx.uniqueName('voc-logs-api')),
  });
  // System → Environment names each surface's effective model, a -c customModels pick included (no model call).
  readsCustomModelRegistry(logsLambda);

  // Users API
  const usersRole = ctx.role('UsersLambdaRole');
  // ListGroups + ListUsersInGroup: GET /users reads memberships per group
  // (a constant few calls) instead of AdminListGroupsForUser per user (E2E F10).
  usersRole.addToPolicy(new iam.PolicyStatement({
    actions: ['cognito-idp:ListUsers', 'cognito-idp:ListGroups', 'cognito-idp:ListUsersInGroup', 'cognito-idp:AdminGetUser', 'cognito-idp:AdminListGroupsForUser', 'cognito-idp:AdminCreateUser', 'cognito-idp:AdminUpdateUserAttributes', 'cognito-idp:AdminAddUserToGroup', 'cognito-idp:AdminRemoveUserFromGroup', 'cognito-idp:AdminResetUserPassword', 'cognito-idp:AdminEnableUser', 'cognito-idp:AdminDisableUser', 'cognito-idp:AdminDeleteUser'],
    resources: [userPool.userPoolArn],
  }));
  // Per-user category access rows (CATEGORY_ACCESS / USER#{sub}) live in
  // aggregates: read and write one item. BatchGetItem: the user list reads
  // every listed user's USERFLAGS row in one call (shared/user_flags.py). PutItem also writes the
  // AUDIT#platform-admins rows of a platform-admin grant or revoke, the one audit partition the audit-row guard
  // lets this role put (lib/utils/audit-row-guard.ts); GetItem reads one back after a retried put.
  // The platform-admin route needs no new Cognito action: AdminAddUserToGroup, AdminRemoveUserFromGroup,
  // AdminListGroupsForUser and ListUsersInGroup are in the statement above.
  // (8.00.00, G64) and `IDENTITY#{hash}` / `{sub}`: which account an address named, remembered at a create and before a
  // delete (lambda/shared/identity_rows.py), put by the table-wide PutItem here.
  aggregatesTable.grant(usersRole, 'dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:BatchGetItem');
  // Its one Query: those rows read back for an erasure's accounts (identity_rows.remembered, shared/erasure_accounts.py),
  // the base table only, on the identity partitions alone.
  usersRole.addToPolicy(new iam.PolicyStatement({
    sid: 'QueryRememberedAccounts', actions: ['dynamodb:Query'], resources: [aggregatesTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [...IDENTITY_PARTITIONS] } },
  }));
  // (8.00.00, G79) An erasure's accounts request (lambda/shared/erasure_accounts.py, voc-retention's `accounts` phase):
  // the board pool's account of the erased address, read and deleted; no other action on that pool.
  usersRole.addToPolicy(new iam.PolicyStatement({
    actions: ['cognito-idp:AdminGetUser', 'cognito-idp:AdminDeleteUser'],
    resources: [ctx.props.boardUserPool.userPoolArn],
  }));
  // The config_version bump after a category-access save (docs/caching.md).
  grantCacheVersionBump(aggregatesTable, usersRole, AGGREGATES_VERSION_PARTITION);
  grantDeletedUserMemberships(ctx, usersRole);
  // Category access inside a workspace (7.456.00): the routes resolve X-Workspace-Id for that workspace's admins
  // (lambda/shared/request_workspace.py; the live platform-admin check's Cognito actions are in the statement above),
  // and a save bumps that workspace's own config version. The row's put is the table-wide PutItem above.
  grantWorkspaceResolution(ctx.props.workspacesTable, usersRole);
  grantWorkspaceCacheVersionBump(aggregatesTable, usersRole);
  // M3's freeze row, the cut-over's mark and the default slug's guard (M3-2, 7.551.00) come with that policy (the
  // stack's one workspace-resolution policy holds the three reads): a write that creates or raises access is refused
  // while the freeze stands, and so is a write that names default's workspace, the one the mark or the guard names
  // (the resolver's middleware).
  kmsKey.grantEncryptDecrypt(usersRole);

  const usersLambda = new lambda.Function(stack, 'UsersApi', {
    functionName: ctx.uniqueName(USERS_API_FUNCTION_BASE_NAME),
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: 'users_handler.lambda_handler',
    code: createApiLambdaCode('users_handler.py'),
    role: usersRole,
    timeout: cdk.Duration.seconds(30),
    memorySize: 512, // CPU: 63.2 % p95 at 256 MB, 2026-10-18 (lib/sizing/policy.ts)
    environment: { USER_POOL_ID: userPool.userPoolId, BOARD_USER_POOL_ID: ctx.props.boardUserPool.userPoolId, AGGREGATES_TABLE: aggregatesTable.tableName, WORKSPACES_TABLE: ctx.props.workspacesTable.tableName, ALLOWED_ORIGIN: allowedOrigin, POWERTOOLS_SERVICE_NAME: 'voc-users-api', LOG_LEVEL: 'INFO' },
    layers: [apiLayer],
    logGroup: ctx.logGroup('UsersApiLogs', ctx.uniqueName('voc-users-api')),
  });

  // Feedback Form API
  const feedbackFormRole = ctx.role('FeedbackFormLambdaRole');
  // Form configs and submissions (Put + Update); DELETE /feedback-forms/{id} deletes, in the FEEDBACK_FORM partition
  // (a workspace's: WS#{one id}#FEEDBACK_FORM), the form's config row FORM#<id> and the rows that belong to it
  // (schema version 2, 7.55.00): its revision snapshots FORMREV#<id>#*, kept settings FORMSETTINGS#<id>#* (8.00.00) and
  // daily funnel counters FORMFUNNEL#<id>#*;
  // and its test responses, which live in their own partition beside it, FEEDBACK_FORM_TEST (a workspace's:
  // WS#{one id}#FEEDBACK_FORM_TEST; <id>#*: the one voc-retention may delete in, retention-worker.ts). DELETE
  // …/responses?test=true deletes the test ones alone. The funnel's visit rows (FORMSESSION#) expire by ttl. No other
  // delete. The PutItem also writes a deployment form's delete record and its test responses' (AUDIT#delete, before
  // the delete; the audit-row guard names this role that partition's writer, lib/utils/audit-row-guard.ts); a
  // workspace form's go in voc-workspaces' AUDIT#WS#* (the workspace-resolution policy below). (8.00.00, G148) Its
  // reads: GetItem (a form, a revision, a settings row) and Query (a form partition's rows, its revisions and funnel
  // counters); no batch read of voc-aggregates, no Scan.
  grantExactReads(aggregatesTable, feedbackFormRole, ['GetItem', 'Query'], ['PutItem', 'UpdateItem']);
  grantKeyScopedWrites(aggregatesTable, feedbackFormRole, ['DeleteItem'], [
    'FEEDBACK_FORM', `WS#${WORKSPACE_ID_PATTERN}#FEEDBACK_FORM`,
    'FEEDBACK_FORM_TEST', `WS#${WORKSPACE_ID_PATTERN}#FEEDBACK_FORM_TEST`]);
  const formRoutingEnv = grantFormRouting(ctx, feedbackFormRole);
  // (8.00.00, G148) a form's responses, results and report: one Query per form partition (feedback_form_handler.py
  // _partition_rows, query_partition), nothing else of voc-feedback.
  grantExactReads(feedbackTable, feedbackFormRole, ['Query']);
  kmsKey.grantEncryptDecrypt(feedbackFormRole);
  feedbackFormRole.addToPolicy(new iam.PolicyStatement({ actions: ['sqs:SendMessage'], resources: [processingQueueArn] }));
  // A submission gets its source's PII policy before it is queued.
  feedbackFormRole.addToPolicy(piiDetectionStatement());
  // No AI: this role also serves the four unauthenticated widget routes, so it holds no lambda:InvokeFunction, no
  // jobs-table action and no model grant (TENETS.md tenet 6, least privilege; pinned by
  // api-stack-feedback-forms-v2.test.ts). A form's AI draft (POST /settings/form-drafts, GET
  // /settings/form-drafts/{job_id}) is the SETTINGS API's (lambda/shared/forms_v2_draft_routes.py, api-routes.ts),
  // whose role already owns the assist job rows, its assist twin and the Bedrock grant.
  // The submission as the widget sent it (lambda/shared/feedback_form_raw.py): write-once, under the
  // feedback_form source's own prefix only (the source id is fixed, not per form). No read, no delete.
  rawDataBucket.grantPut(feedbackFormRole, 'raw/feedback_form/*');
  // A workspace's form keeps its copy under that workspace's bronze layer (one workspace id per pattern).
  rawDataBucket.grantPut(feedbackFormRole, `${WORKSPACE_RAW_LAYER_PREFIX}feedback_form/*`);
  // Participant attribution (lambda/shared/feedback_form_participants.py): a submit carrying an ask's
  // response token reads that token row and its recipient's row (a deleted ask's token attributes nothing),
  // and marks the recipient (and the ask's count) responded.
  // Two single-item actions on the table itself — no index, no query, no delete.
  feedbackFormRole.addToPolicy(new iam.PolicyStatement({
    actions: ['dynamodb:GetItem', 'dynamodb:UpdateItem'],
    resources: [participantsTable.tableArn],
  }));

  const feedbackFormLambda = new lambda.Function(stack, 'FeedbackFormApi', {
    ...snapStartFunctionProps(stack), // GET /feedback-forms cold start (lib/utils/snapstart.ts)
    functionName: ctx.uniqueName(FEEDBACK_FORM_API_FUNCTION_BASE_NAME),
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: 'feedback_form_handler.lambda_handler',
    code: createApiLambdaCode('feedback_form_handler.py'),
    role: feedbackFormRole,
    timeout: cdk.Duration.seconds(30),
    memorySize: 1024, // CPU-bound: 512 MB breached 70 % (3.00.00 capacity, lib/sizing/policy.ts)
    environment: {
      AGGREGATES_TABLE: aggregatesTable.tableName,
      FEEDBACK_TABLE: feedbackTable.tableName,
      PROCESSING_QUEUE_URL: processingQueueUrl,
      PARTICIPANTS_TABLE: participantsTable.tableName,
      BRAND_NAME: brandName,
      // The language a version 1 form without one is migrated to (D15), as the processor gets it.
      PRIMARY_LANGUAGE: primaryLanguage ?? 'en',
      // X-Workspace-Id on the signed-in routes, and a workspace form's FORM#{id} lookup row (voc-workspaces).
      ...formRoutingEnv,
      // The raw copy of each submission and its connector-version (lambda/shared/feedback_form_raw.py).
      RAW_DATA_BUCKET: rawDataBucket.bucketName,
      APP_VERSION: appVersion(),
      ...PII_REDACTION_ENV,
      // Two origins since 8.00.00 (shared/public_route_cors.py). ALLOWED_ORIGIN is the site's origin, as every
      // other API Lambda's (`allowedOrigin`: `isDev ? '*' : https://<frontend>`), so the signed-in form routes
      // (/feedback-forms, /{form_id}, /submissions, /stats, results, responses, import, report) never answer '*'.
      // PUBLIC_ALLOWED_ORIGIN is '*' (PUBLIC_WIDGET_ORIGIN), DELIBERATELY, and answered only on the four public routes
      // (/feedback-forms/{form_id}/config, /submit, /events, /iframe): lambda/api/static/feedback-widget.js fetches
      // them from the CUSTOMER's own site, a domain this stack has never heard of and cannot enumerate, so any single
      // value would break every embed. It moves for no context (`-c environment=dev` changes ALLOWED_ORIGIN only).
      // The preflight of every route is API Gateway's mock (browserPreflight, api-gateway.ts), answering the same two
      // origins (the public routes PUBLIC_WIDGET_ORIGIN, the signed-in ones the site's), and a CORS header
      // never grants access to a caller that is not a browser: the signed-in routes carry the Cognito authorizer.
      ALLOWED_ORIGIN: allowedOrigin,
      PUBLIC_ALLOWED_ORIGIN: PUBLIC_WIDGET_ORIGIN,
      POWERTOOLS_SERVICE_NAME: 'voc-feedback-form-api',
      LOG_LEVEL: 'INFO',
    },
    layers: [apiLayer],
    logGroup: ctx.logGroup('FeedbackFormApiLogs', ctx.uniqueName('voc-feedback-form-api')),
  });

  // Anonymous Ballots API (voting sessions)
  //
  // Its OWN Lambda, its own role and its own resource tree, because two of its
  // routes are served without credentials. A public route carved out of the
  // authenticated /projects proxy is the shape that once left form update,
  // delete and submission reads anonymous (see api-stack.test.ts), and the
  // feedback-form routes are public for a customer widget rather than for this.
  //
  // ONE WRITABLE TABLE: the aggregates table, which holds both the voting
  // session records and the prioritization ballots (plus a single GetItem on the
  // projects table, below, for the project-access gate). Deliberately NO feedback
  // table and NO processing-queue grant — a ballot is a decision record, not
  // customer voice, so it must never be enriched, given a sentiment or assigned
  // a persona. The absent grants are what enforce that rather than remember it.
  //
  // THREE ACTIONS, not `grantReadWriteData`. That convenience method hands over
  // Query, Scan, DeleteItem, BatchGetItem and BatchWriteItem across the WHOLE
  // aggregates table, which also holds every feedback-form configuration and
  // every signed-in reviewer's ballot — and this is the one function in the
  // stack that two unauthenticated routes can reach. The handler reads one item
  // at a time (`get_item`), creates a session (`put_item`) and upserts
  // (`update_item`); it never lists, never deletes, never writes in bulk. So a
  // caller who found a flaw in it still cannot enumerate the table or erase
  // anybody's vote. `ballots Lambda IAM grants` in api-stack.test.ts pins both
  // the three actions and the absence of the rest.
  //
  // `UpdateItem` also covers the ballot write's TRANSACTION, and no fourth action
  // is needed for it. `TransactWriteItems` is authorised per PARTICIPANT rather
  // than as an action of its own, and both of that transaction's participants are
  // `Update` — the ballot record, and the row's freeze mark plus the counter a row
  // delete fences on. It needs no `ConditionCheckItem`, because the row's condition
  // rides on its own `Update` rather than on a separate `ConditionCheck`; that
  // shape is what keeps this role at three actions.
  const ballotsRole = ctx.role('BallotsLambdaRole');
  aggregatesTable.grant(ballotsRole, 'dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem');
  // ONE read on the projects table: opening a session is gated on the caller's
  // edit access to the row's project (shared/project_access.py), which needs
  // that project's META. GetItem only — no Query/Scan, so a flaw here still
  // cannot enumerate projects.
  projectsTable.grant(ballotsRole, 'dynamodb:GetItem');
  kmsKey.grantEncryptDecrypt(ballotsRole);
  // A room vote in a workspace (7.301.00): the facilitator routes resolve the caller's membership through the projects
  // seam (shared/project_request_scope.py, off until the flip; no platform-admin entry, so no Cognito grant), and a
  // phone's routed vote checks its workspace is still active (shared/workspace_routing.py `route_vote_id`). Reads of
  // the role and status attributes only; the VOTE#{id} routing row is in voc-aggregates, under the grant above.
  // And M3's freeze row, the cut-over's mark and the default slug's guard (M3-2): a facilitator's or a phone's write on
  // the deployment's board, or on a board of default's workspace (the one the mark or the guard names), is refused
  // while the freeze stands.
  const ballotsWorkspaceEnv = grantWorkspaceMembershipReads(ctx.props.workspacesTable, ballotsRole);
  grantFreezeRefusalReads(ballotsRole, ctx.props.workspacesTable);
  // (8.00.00) A workspace's room vote opened or closed leaves one audit row in that workspace's AUDIT#WS#{ws}
  // (lambda/shared/write_audit.py: the actor's kind, the row's and project's ids; the deployment's goes to
  // voc-aggregates' AUDIT#write#{day}, under the grant above). PutItem alone, on that partition alone; the audit-row
  // guard names the role a writer of those two partitions (lib/utils/audit-row-guard.ts).
  grantKeyScopedWrites(ctx.props.workspacesTable, ballotsRole, ['PutItem'], [WORKSPACE_AUDIT_PARTITION]);

  const ballotsLambda = new lambda.Function(stack, 'BallotsApi', {
    functionName: ctx.uniqueName('voc-ballots-api'),
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: 'ballots_handler.lambda_handler',
    code: createApiLambdaCode('ballots_handler.py'),
    role: ballotsRole,
    timeout: cdk.Duration.seconds(30),
    // Power Tuning 2026-10-06 picked 512, pinned 1024; superseded 2026-10-18 (90.9 % p95 at 1024 MB,
    // lib/sizing/policy.ts)
    memorySize: 1769, // CPU-bound: 90.9 % p95 at 1024 MB, projected 60.6 % at 1536 → one vCPU (lib/sizing/policy.ts)
    environment: {
      AGGREGATES_TABLE: aggregatesTable.tableName,
      PROJECTS_TABLE: projectsTable.tableName,
      // The SAME origin every other API Lambda gets, not '*'. A phone reaches
      // the ballot page by opening `/vote/{id}` on this app's own CloudFront
      // domain, so the browser sends that domain as its Origin exactly as it
      // does for every other page — being unauthenticated changes nothing about
      // where the page is served from. And '*' here would loosen the three
      // FACILITATOR routes too, which live on this same function.
      ALLOWED_ORIGIN: allowedOrigin,
      POWERTOOLS_SERVICE_NAME: 'voc-ballots-api',
      LOG_LEVEL: 'INFO',
      // Named for the shared resolution module's live check, which these routes never run (the projects seam does not
      // elevate): no Cognito grant goes with it, so a later call that did elevate would be refused, not elevated.
      USER_POOL_ID: userPool.userPoolId,
      ...ballotsWorkspaceEnv,
    },
    layers: [apiLayer],
    logGroup: ctx.logGroup('BallotsApiLogs', ctx.uniqueName('voc-ballots-api')),
  });

  // Chat API: saved conversations only. chat_handler.py reads CONVERSATIONS_TABLE and
  // nothing else, and makes no model call (the assistant itself is voc-chat-stream).
  const chatRole = ctx.role('ChatLambdaRole');
  // The caller's own conversations: save (Put), rename (Update), DELETE /chat/conversations/{id} (Delete). No batch.
  // (8.00.00, G148) Its reads exactly: a conversation's GetItem and the list's Query (chat_handler.py); no Scan.
  grantExactReads(conversationsTable, chatRole, ['GetItem', 'Query'], ['PutItem', 'UpdateItem', 'DeleteItem']);
  kmsKey.grantEncryptDecrypt(chatRole);
  // Inside a workspace the caller's conversations are theirs there: the routes resolve the caller's own membership
  // (no platform-admin entry, as the stream Lambda: no Cognito look-up and no audit row, so only the membership reads).
  // And M3's freeze row, the cut-over's mark and the default slug's guard (M3-2): a save outside a workspace, or in
  // default's workspace (the one the mark or the guard names), is refused while the freeze stands.
  const chatWorkspaceEnv = grantWorkspaceMembershipReads(ctx.props.workspacesTable, chatRole);
  // (8.00.00, G18) A deleted conversation's record in a workspace is also copied into that workspace's own audit,
  // AUDIT#WS#{ws} (lambda/shared/delete_audit.py workspace_twin): a new row's put there only (the audit-row guard
  // names this role that partition's writer, lib/utils/audit-row-guard.ts).
  grantKeyScopedWrites(ctx.props.workspacesTable, chatRole, ['PutItem'], [WORKSPACE_AUDIT_PARTITION]);
  grantFreezeRefusalReads(chatRole, ctx.props.workspacesTable);

  const chatLambda = new lambda.Function(stack, 'ChatApi', {
    functionName: ctx.uniqueName('voc-chat-api'),
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: 'chat_handler.lambda_handler',
    code: createApiLambdaCode('chat_handler.py'),
    role: chatRole,
    timeout: CHAT_API_TIMEOUT,
    memorySize: 1024, // CPU-bound: memory buys vCPU; keep CPU <= 60% of the share
    environment: {
      CONVERSATIONS_TABLE: conversationsTable.tableName, ALLOWED_ORIGIN: allowedOrigin, POWERTOOLS_SERVICE_NAME: 'voc-chat-api', LOG_LEVEL: 'INFO',
      // Named for the shared resolution module's live check, which these routes never run (elevate=False): no
      // Cognito grant goes with it, so a later call that did elevate would be refused, not silently elevated.
      USER_POOL_ID: userPool.userPoolId,
      ...chatWorkspaceEnv,
      // Its release (M3-2, 7.551.00): it refuses writes under M3's freeze, and M1 holds every function that says its
      // release to the checkout's before M3 runs (scripts/workspaces/migrate_default.py); one that says none is not.
      APP_VERSION: appVersion(),
    },
    layers: [apiLayer],
    logGroup: ctx.logGroup('ChatApiLogs', ctx.uniqueName('voc-chat-api')),
  });

  return { logsLambda, usersLambda, feedbackFormLambda, ballotsLambda, chatLambda };
}
