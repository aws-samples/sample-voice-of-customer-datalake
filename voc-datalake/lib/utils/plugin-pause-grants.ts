/**
 * The read behind a deployment-only plugin's check in a workspace (8.00.00; lambda/shared/workspace_plugin_settings.py
 * `plugin_is_enabled`): no workspace enables such a plugin (the S3 import), so no `PLUGIN#` row says it is on; it is
 * on while the deployment enables it (the Lambda's `ENABLED_SOURCES`) and the workspace is active and not a paused
 * trial. The check reads that much of the workspace's `META`, and nothing else of the table.
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import type * as iam from 'aws-cdk-lib/aws-iam';

import { grantWorkspaceAttributeRead } from './workspace-resolution-grants';

/** The keys, the status and the trial of a workspace's `META` (LOCKSTEP with lambda/shared/workspace_plugin_settings.py
 *  `PAUSE_READ_ATTRIBUTES`, which lambda/shared/test/test_deployment_only_plugins.py holds equal). */
export const WORKSPACE_PAUSE_ATTRIBUTES = ['pk', 'sk', 'status', 'trial'] as const;

/** Let `role` read whether a workspace pauses a deployment-only plugin: GetItem on `WS#*`, held to
 *  {@link WORKSPACE_PAUSE_ATTRIBUTES}. Returns the env naming the deployment's enabled plugins, `enabledPluginIds`. */
export function grantDeploymentOnlyPluginCheck(
  role: iam.IRole, workspacesTable: dynamodb.ITable, enabledPluginIds: readonly string[],
): Record<string, string> {
  grantWorkspaceAttributeRead(role, workspacesTable, WORKSPACE_PAUSE_ATTRIBUTES);
  return { ENABLED_SOURCES: JSON.stringify(enabledPluginIds) };
}
