/**
 * VocApiStack's plugin webhooks' shared role (`WebhookLambdaRole`) and its grants: the processing queue, the shared
 * secret, the source policy's reads and the workspaces' routing reads and credentials (plugins/_shared/base_webhook.py).
 * Created on the stack itself (logical ids unchanged) — see api-context.ts; built by api-stack.ts at the point it always
 * was, which then grants each webhook its own raw-archive prefix and creates its Lambda (`createWebhookLambda`).
 */
import * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as kms from 'aws-cdk-lib/aws-kms';
import {
  grantDefaultGuardRead, grantMigrationFreezeRead, grantMigrationMarkRead,
  grantWorkspaceAttributeRead, grantWorkspaceStatusRead, PLUGIN_ROW_KEY, PLUGIN_ROW_PARTITIONS,
} from '../utils/workspace-resolution-grants';
import { WORKSPACE_PARAMETER_BASE_PATH, grantWorkspaceParameterRead } from '../utils/workspace-secrets';
import { piiDetectionStatement } from '../utils/pii-redaction';
import type { ApiStackContext } from './api-context';

/** The webhooks' shared role, and the environment naming the workspaces' credentials parameters it may read. */
export interface WebhookRole {
  webhookRole: iam.Role;
  webhookWorkspaceSecrets: Record<string, string>;
}

/**
 * The webhook role's reach into the workspaces (docs/multi-workspace.md, "Public and non-user entry points"):
 * GetItem on voc-workspaces' `WS#*` partitions only, of a `META`'s status only (`grantWorkspaceStatusRead`: `pk`,
 * `sk`, `status`, `dynamodb:Attributes`, with the projection the code always sends, lambda/shared/ws_repo.py
 * STATUS_READ_ATTRIBUTES), so IAM keeps a MEMBER# row's email and name out of reach, and of `PLUGIN#*` rows their
 * key only (the workspace enabled the plugin, 7.14.00); no write. And GetParameter
 * (and kms:Decrypt through SSM) on `voc/ws/{one workspace id}/credentials/{plugin}` of the webhook plugins only
 * (decision 19, lib/utils/workspace-secrets.ts). Returns the parameter prefix's environment.
 */
function grantWebhookWorkspaces(ctx: ApiStackContext, role: iam.Role, workspacesTable: dynamodb.ITable,
  pluginIds: readonly string[], kmsKey: kms.IKey): Record<string, string> {
  grantWorkspaceStatusRead(role, workspacesTable);
  // Since 7.14.00 a delivery is taken in only for a workspace that enabled the plugin: its PLUGIN# row's key.
  grantWorkspaceAttributeRead(role, workspacesTable, PLUGIN_ROW_KEY, PLUGIN_ROW_PARTITIONS);
  // The old address's route (7.465.00): a delivery on /webhooks/{plugin} reads M3's mark and freeze row. Those two
  // and the default slug's guard serve M3's freeze (M3-2, 7.551.00, plugins/_shared/base_webhook.py): a
  // deployment-wide delivery answers a retryable 503 while the freeze stands, and so does one routed to the
  // workspace the mark or the guard names.
  grantMigrationMarkRead(role, workspacesTable);
  grantMigrationFreezeRead(role, workspacesTable);
  grantDefaultGuardRead(role, workspacesTable);
  return grantWorkspaceParameterRead(ctx.stack, role, ctx.prefixed(WORKSPACE_PARAMETER_BASE_PATH), kmsKey, pluginIds);
}

/** The webhooks' shared role (`WebhookLambdaRole`) for the plugins `pluginIds` (those with a webhook). */
export function createWebhookRole(ctx: ApiStackContext, pluginIds: readonly string[]): WebhookRole {
  const { aggregatesTable, kmsKey, processingQueueArn, secretsArn, workspacesTable } = ctx.props;
  const webhookRole = ctx.role('WebhookLambdaRole');
  // No feedback-table grant: a webhook only archives to raw/ and queues to SQS.
  kmsKey.grantEncryptDecrypt(webhookRole);
  webhookRole.addToPolicy(new iam.PolicyStatement({ actions: ['sqs:SendMessage'], resources: [processingQueueArn] }));
  // The shared secret, for a delivery to /webhooks/{plugin} (no workspace): off workspaces only (8.00.00).
  if (secretsArn !== undefined) {
    webhookRole.addToPolicy(new iam.PolicyStatement({ actions: ['secretsmanager:GetSecretValue'], resources: [secretsArn] }));
  }
  // A delivery gets its source's PII policy (profile row in aggregates) before archive + queue.
  aggregatesTable.grant(webhookRole, 'dynamodb:GetItem');
  webhookRole.addToPolicy(piiDetectionStatement());
  // A workspace's endpoint, /webhooks/{plugin}/{ws} (plugins/_shared/base_webhook.py): the workspace's META read
  // (GetItem on WS#* only, of its routing attributes only: is it active), and its webhook plugins' own credentials
  // parameters read (decision 19), the names built from the routed workspace only (any one workspace id: only the
  // code keeps a delivery to its own, decision 1's soft isolation), and no other plugin's.
  const webhookWorkspaceSecrets = grantWebhookWorkspaces(ctx, webhookRole, workspacesTable, pluginIds, kmsKey);
  return { webhookRole, webhookWorkspaceSecrets };
}
