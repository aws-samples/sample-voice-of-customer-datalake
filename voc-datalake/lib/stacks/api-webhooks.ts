/**
 * VocApiStack's plugin webhooks (`voc-webhook-<plugin>`, plugins/<id>/webhook/handler.py on
 * plugins/_shared/base_webhook.py): one shared role and one Lambda per enabled plugin with a webhook. Resources are
 * created on the stack itself (logical ids unchanged) — see api-context.ts; built by api-stack.ts at the point it
 * always was, so template order holds.
 */
import * as cdk from 'aws-cdk-lib';
import * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as kms from 'aws-cdk-lib/aws-kms';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as path from 'path';
import {
  grantDefaultGuardRead, grantMigrationFreezeRead, grantMigrationMarkRead,
  grantWorkspaceAttributeRead, grantWorkspaceStatusRead, PLUGIN_ROW_KEY, PLUGIN_ROW_PARTITIONS,
} from '../utils/workspace-resolution-grants';
import { WORKSPACE_PARAMETER_BASE_PATH, grantWorkspaceParameterRead } from '../utils/workspace-secrets';
import { WORKSPACE_RAW_LAYER_PREFIX } from './core-buckets';
import {
  DEFAULT_WEBHOOK_MEMORY_MB, getPluginsWithWebhook, capitalize, pluginDirectoryIds, type PluginManifest,
} from '../plugin-loader';
import { pluginVersion } from '../utils/connector-version';
import { PII_REDACTION_ENV, piiDetectionStatement } from '../utils/pii-redaction';
import { rootPluginAssetExcludes } from '../utils/lambda-asset-excludes';
import { pythonLambdaAsset } from '../utils/python-lambda-asset';
import type { ApiStackContext } from './api-context';

/** The webhooks api-stack.ts wires: the plugins that declare one, their shared role and each plugin's Lambda. */
export interface ApiWebhooks {
  webhookPlugins: PluginManifest[];
  webhookRole: iam.Role;
  webhookLambdas: Map<string, lambda.Function>;
}

/** What a webhook Lambda's environment is built from. */
interface WebhookEnv {
  processingQueueUrl: string;
  secretsArn: string | undefined;
  brandName: string;
  rawDataBucketName: string;
  aggregatesTableName: string;
  /** voc-workspaces and the workspaces' secret prefix, for `/webhooks/{plugin}/{ws}`. */
  workspaceEnv: Record<string, string>;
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

function createWebhookLambda(
  ctx: ApiStackContext, plugin: PluginManifest, webhookRole: iam.Role, env: WebhookEnv,
): lambda.Function {
  const { processingQueueUrl, secretsArn, brandName, rawDataBucketName, aggregatesTableName, workspaceEnv } = env;
  // Staged from the PROJECT ROOT, exactly like an ingestor bundle
  // (ingestion-stack.ts bundlePluginCode): `_shared/base_webhook.py` imports
  // `shared.aws` / `shared.logging`, which live in lambda/shared. The bundle
  // used to be rooted at plugins/ and copied only `<id>/webhook` + `_shared`,
  // so the first deployed webhook would have died on `No module named 'shared'`
  // — latent while no manifest declared a webhook. Sibling plugins are excluded
  // per id so their edits do not redeploy this function.
  const pluginIds = pluginDirectoryIds(path.join(__dirname, '../../plugins'));
  const webhookCode = pythonLambdaAsset('.', {
    exclude: rootPluginAssetExcludes(plugin.id, pluginIds),
    copy: [
      'mkdir -p /asset-output',
      `cp -r /asset-input/plugins/${plugin.id}/webhook/* /asset-output/`,
      'cp -r /asset-input/plugins/_shared /asset-output/',
      'cp -r /asset-input/lambda/shared /asset-output/',
    ],
  });

  const pascalPluginId = capitalize(plugin.id);

  return new lambda.Function(ctx.stack, `${pascalPluginId}Webhook`, {
    functionName: ctx.uniqueName(`voc-webhook-${plugin.id}`),
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: 'handler.lambda_handler',
    code: webhookCode,
    role: webhookRole,
    timeout: cdk.Duration.seconds(30),
    // The manifest's `infrastructure.webhook.memory` (schema default 256 MB; lib/sizing/policy.ts pins each).
    memorySize: plugin.infrastructure.webhook?.memory ?? DEFAULT_WEBHOOK_MEMORY_MB,
    environment: {
      PROCESSING_QUEUE_URL: processingQueueUrl,
      // The shared secret, for a delivery to /webhooks/{plugin}: off workspaces only (8.00.00; on workspaces such a
      // delivery finds no secret to verify it with and is refused, plugins/_shared/base_webhook.py).
      ...(secretsArn === undefined ? {} : { SECRETS_ARN: secretsArn }),
      BRAND_NAME: brandName,
      // The plugin identity `base_webhook.py` scopes the shared secret by (an
      // empty one is a hard ConfigurationError since issue #251). It once got
      // only PLUGIN_ID, which nothing reads, so every delivery would have
      // failed. Pinned by api-stack-webhook-env.test.ts.
      SOURCE_PLATFORM: plugin.id,
      // The connector-version of its raw archives (connector `webhook_<plugin>`, _shared/raw_archive.py).
      PLUGIN_VERSION: pluginVersion(plugin),
      // The raw archive (`raw/<plugin_id>/…`), written by `_shared/raw_archive.py`
      // like every ingestor's; the role may put only under this plugin's prefix.
      RAW_DATA_BUCKET: rawDataBucketName,
      // Source profile (PII policy, retention) — shared/source_profiles.py.
      AGGREGATES_TABLE: aggregatesTableName,
      ...workspaceEnv,
      ...PII_REDACTION_ENV,
      POWERTOOLS_SERVICE_NAME: `voc-webhook-${plugin.id}`,
      LOG_LEVEL: 'INFO',
    },
    layers: [ctx.apiLayer],
    logGroup: ctx.logGroup(`${pascalPluginId}WebhookLogs`, ctx.uniqueName(`voc-webhook-${plugin.id}`)),
  });
}

/** The webhooks of the enabled plugins that declare one: the shared role `WebhookLambdaRole` and `<Plugin>Webhook`. */
export function createWebhooks(ctx: ApiStackContext, enabledPlugins: PluginManifest[]): ApiWebhooks {
  const {
    aggregatesTable, kmsKey, rawDataBucket, processingQueueUrl, processingQueueArn, secretsArn, brandName,
    workspacesTable,
  } = ctx.props;
  const webhookPlugins = getPluginsWithWebhook(enabledPlugins);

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
  const webhookWorkspaceSecrets = grantWebhookWorkspaces(ctx, webhookRole, workspacesTable,
    webhookPlugins.map((plugin) => plugin.id), kmsKey);

  const webhookLambdas = new Map<string, lambda.Function>();
  for (const plugin of webhookPlugins) {
    // Each webhook may write only its OWN source's raw-archive prefix, like
    // every other raw/ writer in this stack (the ingestors own the rest),
    // deployment-wide and in each workspace (one workspace id per pattern).
    rawDataBucket.grantPut(webhookRole, `raw/${plugin.id}/*`);
    rawDataBucket.grantPut(webhookRole, `${WORKSPACE_RAW_LAYER_PREFIX}${plugin.id}/*`);
    const webhookFn = createWebhookLambda(ctx, plugin, webhookRole, {
      processingQueueUrl, secretsArn, brandName,
      rawDataBucketName: rawDataBucket.bucketName, aggregatesTableName: aggregatesTable.tableName,
      workspaceEnv: { WORKSPACES_TABLE: workspacesTable.tableName, ...webhookWorkspaceSecrets },
    });
    webhookLambdas.set(plugin.id, webhookFn);
  }
  return { webhookPlugins, webhookRole, webhookLambdas };
}
