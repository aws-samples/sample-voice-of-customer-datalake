/**
 * The agent decision email (8.00.00, G258; docs/autonomous-agents.md "When a run needs a human"): with
 * `-c emailFrom` only, VocProcessingStack gets `voc-agent-decision-mail` (lambda/agents/decision_mail/handler.py),
 * which the conductor invokes by name, asynchronously and once, when a run enters `needs_human`
 * (lambda/agents/decision_mail/request.py, `DECISION_MAIL_FUNCTION`), and the settings API is told the email exists
 * (`AGENT_DECISION_MAIL=on`, so `PUT /settings/my-decision-email` saves and the SPA shows the setting). Without the
 * flag none of it is built: no function, no grant, no variable, and the setting is hidden.
 *
 * The worker's role, exactly what its code calls:
 * - voc-agents GetItem (the agent's META and the run's row, the deployment's or a workspace's keys; no write);
 * - voc-aggregates Query, PutItem and UpdateItem only in the opt-in partitions ({@link DECISION_MAIL_PARTITIONS},
 *   `dynamodb:LeadingKeys`): the scope's opt-ins, the run's send guard (a conditional put) and the day's count (one
 *   conditional update); no delete;
 * - voc-workspaces GetItem of a member's role and the workspace's status, the resolver's projections only (a
 *   workspace's admins, an owner still a member: lambda/shared/request_workspace.py `current_role`);
 * - Cognito AdminGetUser + AdminListGroupsForUser on the user pool (each person re-checked before a send);
 * - `ses:SendEmail` from exactly the configured address (lib/utils/email-sender.ts `sesSendStatement`, the
 *   engagement API's statement);
 * - the KMS key the tables are encrypted with.
 * No retry (a redrive could only repeat what the send guard already refuses), no schedule, no fixed cost.
 */
import * as cdk from 'aws-cdk-lib';
import type * as cognito from 'aws-cdk-lib/aws-cognito';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as kms from 'aws-cdk-lib/aws-kms';
import type * as lambda from 'aws-cdk-lib/aws-lambda';
import type { Construct, Node } from 'constructs';

import { emailSenderOf, sesSendStatement } from '../utils/email-sender';
import { grantKeyScopedWrites } from '../utils/table-write-grants';
import { createWorkerFunction, workerRole } from '../utils/worker-lambda';
import { grantWorkspaceMembershipReads } from '../utils/workspace-resolution-grants';
import { WORKSPACE_ID_PATTERN } from './core-buckets';

export const DECISION_MAIL_FUNCTION_BASE_NAME = 'voc-agent-decision-mail';
/** The conductor's variable naming the worker (lambda/agents/decision_mail/request.py `FUNCTION_ENV`). */
export const DECISION_MAIL_FUNCTION_ENV = 'DECISION_MAIL_FUNCTION';
/** The settings API's switch (lambda/shared/agent_decision_mail.py `ENABLED_ENV`, `ENABLED_VALUE`). */
const SETTINGS_ENV = 'AGENT_DECISION_MAIL';
/** The opt-in partitions (lambda/shared/agent_decision_mail.py `partition`): the deployment's and one workspace's. */
export const DECISION_MAIL_PARTITIONS = ['AGENTMAIL', `WS#${WORKSPACE_ID_PATTERN}#AGENTMAIL`];

export interface DecisionMailProps {
  /** The owning stack's prefix-aware `uniqueName()`. */
  uniqueName: (baseName: string) => string;
  layer: lambda.ILayerVersion;
  kmsKey: kms.IKey;
  agentsTable: dynamodb.ITable;
  aggregatesTable: dynamodb.ITable;
  workspacesTable: dynamodb.ITable;
  userPool: cognito.IUserPool;
}

/** The settings API's variables: `AGENT_DECISION_MAIL=on` with `-c emailFrom`, nothing without it. */
export function decisionMailSettingsEnv(node: Node): Record<string, string> {
  return emailSenderOf(node) === undefined ? {} : { [SETTINGS_ENV]: 'on' };
}

/** The worker, with `-c emailFrom` only: its physical name (the conductor invokes it by name), else undefined. */
export function createDecisionMailWorker(scope: Construct, props: DecisionMailProps): string | undefined {
  const sender = emailSenderOf(scope.node);
  if (sender === undefined) return undefined;
  const stack = cdk.Stack.of(scope);
  const { uniqueName, agentsTable, aggregatesTable, workspacesTable, userPool, kmsKey } = props;
  const role = workerRole(scope, 'DecisionMailRole');
  agentsTable.grant(role, 'dynamodb:GetItem');
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'QueryDecisionMailRows',
    actions: ['dynamodb:Query'],
    resources: [aggregatesTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': DECISION_MAIL_PARTITIONS } },
  }));
  grantKeyScopedWrites(aggregatesTable, role, ['PutItem', 'UpdateItem'], DECISION_MAIL_PARTITIONS);
  const workspaceEnv = grantWorkspaceMembershipReads(workspacesTable, role);
  userPool.grant(role, 'cognito-idp:AdminGetUser', 'cognito-idp:AdminListGroupsForUser');
  role.addToPrincipalPolicy(sesSendStatement(stack, sender));
  kmsKey.grantEncryptDecrypt(role);
  const functionName = uniqueName(DECISION_MAIL_FUNCTION_BASE_NAME);
  createWorkerFunction(scope, 'AgentDecisionMail', {
    tree: 'agents',
    functionName,
    handler: 'agents/decision_mail/handler.lambda_handler',
    role,
    layer: props.layer,
    // A few reads and at most one send per opted-in person of the scope (lib/sizing/policy.ts OPTIONAL_FUNCTION_SIZES).
    timeout: cdk.Duration.minutes(1),
    memorySize: 256,
    serviceName: DECISION_MAIL_FUNCTION_BASE_NAME,
    environment: {
      AGENTS_TABLE: agentsTable.tableName,
      AGGREGATES_TABLE: aggregatesTable.tableName,
      USER_POOL_ID: userPool.userPoolId,
      EMAIL_FROM: sender.address,
      ...workspaceEnv,
    },
  });
  return functionName;
}
