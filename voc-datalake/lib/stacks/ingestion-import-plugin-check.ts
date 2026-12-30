/**
 * An S3-triggered ingestor's check of whether a run's workspace has the plugin on (8.00.00;
 * plugins/s3_import/ingestor/handler.py `_plugin_paused`, plugins/_shared/base_ingestor.py `plugin_enabled_in`): the
 * S3 import API refuses a new upload link in a workspace without the plugin on, but a link issued before the plugin
 * was turned off still lands its file, and the ingestor then leaves it unread. Its role reads the keys of its own
 * plugin's rows alone, `PLUGIN#{plugin}` / `WS#{ws}` (`dynamodb:LeadingKeys` the one partition, `dynamodb:Attributes`
 * the key), never another plugin's. Pay per use: one GetItem per run in a workspace.
 */
import type * as cdk from 'aws-cdk-lib';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import type * as lambda from 'aws-cdk-lib/aws-lambda';

import { grantLateUploadHandOff } from './ingestion-late-uploads';
import { PLUGIN_ROW_KEY, grantWorkspaceAttributeRead } from '../utils/workspace-resolution-grants';

/** Let `fn`, the S3-triggered ingestor of `pluginId`, read whether a workspace has that plugin on. */
export function grantImportPluginCheck(fn: lambda.Function, workspacesTable: dynamodb.ITable, pluginId: string): void {
  const role = fn.role;
  if (role === undefined) throw new Error('an S3-triggered ingestor has no role');
  grantWorkspaceAttributeRead(role, workspacesTable, PLUGIN_ROW_KEY, [`PLUGIN#${pluginId}`]);
}

/** What `fn`, the S3-triggered ingestor of `pluginId`, needs for an upload it refuses: the late upload's hand-off
 *  (ingestion-late-uploads.ts) and the plugin check above. */
export function grantRefusedUploadHandling(stack: cdk.Stack, fn: lambda.Function, workspacesTable: dynamodb.ITable,
  pluginId: string, uniqueName: (baseName: string) => string): void {
  grantLateUploadHandOff(stack, fn, uniqueName);
  grantImportPluginCheck(fn, workspacesTable, pluginId);
}
