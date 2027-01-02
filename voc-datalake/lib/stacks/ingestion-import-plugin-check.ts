/**
 * An S3-triggered ingestor's check of whether a run's workspace has the plugin on (8.00.00;
 * plugins/s3_import/ingestor/handler.py `_plugin_paused`, plugins/_shared/base_ingestor.py `plugin_enabled_in`): the
 * S3 import API refuses a new upload link in a workspace without the plugin on, but a link issued before still lands
 * its file, and the ingestor then leaves it unread. An S3-triggered plugin is deployment-only (no workspace enables it,
 * lambda/shared/workspace_plugin_settings.py `DEPLOYMENT_ONLY_PLUGINS`): it is on in a workspace while the deployment
 * enables it and the workspace is active and not a paused trial, so its role reads that much of the workspace's `META`
 * (../utils/plugin-pause-grants.ts), never a `PLUGIN#` row. Pay per use: one GetItem per run in a workspace.
 */
import type * as cdk from 'aws-cdk-lib';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import type * as lambda from 'aws-cdk-lib/aws-lambda';

import { grantLateUploadHandOff } from './ingestion-late-uploads';
import { grantDeploymentOnlyPluginCheck } from '../utils/plugin-pause-grants';

/** Let `fn`, an S3-triggered ingestor, read whether a workspace has its plugin on; `enabledPluginIds` the deployment's
 *  enabled plugins (its `ENABLED_SOURCES`). */
function grantImportPluginCheck(
  fn: lambda.Function, workspacesTable: dynamodb.ITable, enabledPluginIds: readonly string[],
): void {
  const role = fn.role;
  if (role === undefined) throw new Error('an S3-triggered ingestor has no role');
  const env = grantDeploymentOnlyPluginCheck(role, workspacesTable, enabledPluginIds);
  for (const [name, value] of Object.entries(env)) fn.addEnvironment(name, value);
}

/** What `fn`, an S3-triggered ingestor, needs for an upload it refuses: the late upload's hand-off
 *  (ingestion-late-uploads.ts) and the plugin check above. */
export function grantRefusedUploadHandling(stack: cdk.Stack, fn: lambda.Function, workspacesTable: dynamodb.ITable,
  enabledPluginIds: readonly string[], uniqueName: (baseName: string) => string): void {
  grantLateUploadHandOff(stack, fn, uniqueName);
  grantImportPluginCheck(fn, workspacesTable, enabledPluginIds);
}
