/**
 * A workspace's plugin credentials (docs/multi-workspace.md, decision 19): SSM Parameter Store SecureStrings,
 * standard tier (no monthly fee, 4 KB each), encrypted with the deployment's customer-managed KMS key, one per plugin
 * namespace: `{prefix}/{ws}/credentials/{plugin}` (the plugin's keys, its webhook secret among them). The prefix is
 * `/voc/ws` (`/<deployment prefix>-voc/ws` with `-c deploymentPrefix`, the convention of
 * lib/utils/radar-exa-parameter.ts); the Lambdas get it in `WORKSPACE_PARAMETER_PREFIX` ({@link workspaceParameterEnv})
 * and build each name from it, a verified workspace id and a plugin id (lambda/shared/workspace_ids.py).
 * CloudFormation never creates one, and neither does a workspace's creation: the first save in a workspace does
 * (lambda/shared/workspace_credentials.py). A plugin's config list is not a credential: it is a voc-aggregates row
 * (lambda/shared/plugin_configs.py) under the grants those roles already hold on that table.
 *
 * The grants, each on exactly one workspace id in the pattern (`ws_` and 26 `?`, lib/stacks/core-buckets.ts
 * WORKSPACE_ID_PATTERN, as the DynamoDB `LeadingKeys` conditions use it):
 *   - a reader ({@link grantWorkspaceParameterRead}: an ingestor role, the webhook role) gets `ssm:GetParameter` on its
 *     own plugins' names only, and `kms:Decrypt` through SSM for those names only;
 *   - the operator APIs ({@link grantWorkspaceParametersReadWrite}: integrations, scrapers) get `ssm:GetParameter` and
 *     `ssm:PutParameter` on every plugin's `credentials/*`, `ssm:GetParametersByPath` on that path (the integrations
 *     status), and `kms:Decrypt` and `kms:Encrypt` through SSM for those names only; an explicit Deny keeps them off
 *     the names no plugin id can be, `credentials/_*` (`_design_tools`, `_radar_exa`), and off their key use.
 * A standard-tier SecureString is encrypted and decrypted by SSM calling KMS directly with the parameter's ARN as the
 * encryption context (`kms:EncryptionContext:PARAMETER_ARN`), so no `kms:GenerateDataKey` is needed.
 *
 * The SSM-only key statements are NOT a second layer: every one of these roles also holds the deployment key
 * unconditioned (`grantEncryptDecrypt`, for its queues, tables and buckets), so they record which names the
 * parameters' key use is for; the boundary is the `ssm:GetParameter` / `ssm:PutParameter` resources (one plugin per
 * ingestor role since 8.00.00, G149) and, between workspaces, the code-built name.
 */
import * as cdk from 'aws-cdk-lib';
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as kms from 'aws-cdk-lib/aws-kms';

import { WORKSPACE_ID_PATTERN } from '../stacks/core-buckets';
import { byCodeUnit } from './compare';
import { acknowledgeNag, resourceFinding } from './nag-ack';

/** The path of every workspace's parameters, before the deployment prefix and without the leading `/`. */
export const WORKSPACE_PARAMETER_BASE_PATH = 'voc/ws';
/** The environment variable a writer takes the customer-managed key it encrypts with from. */
const WORKSPACE_PARAMETER_KEY_ENV = 'WORKSPACE_PARAMETER_KEY_ARN';

/** `{WORKSPACE_PARAMETER_PREFIX: '/voc/ws'}` (or `/<prefix>-voc/ws`) from the prefixed base path
 *  (`ctx.prefixed(WORKSPACE_PARAMETER_BASE_PATH)`): the one place the variable and its value are built. */
export function workspaceParameterEnv(prefixedBasePath: string): Record<string, string> {
  return { WORKSPACE_PARAMETER_PREFIX: `/${prefixedBasePath}` };
}

/** The ARN of `{prefix}/ws_<one id>/credentials[/{last}]` (`last` a plugin id, or `*` for every plugin). */
function credentialsArn(stack: cdk.Stack, prefixedBasePath: string, last?: string): string {
  const path = `${prefixedBasePath}/${WORKSPACE_ID_PATTERN}/credentials`;
  return stack.formatArn({
    service: 'ssm', resource: 'parameter', resourceName: last === undefined ? path : `${path}/${last}`,
    arnFormat: cdk.ArnFormat.SLASH_RESOURCE_NAME,
  });
}

/** The key actions SSM performs for these parameters, and only through SSM, for these names only. */
function keyThroughSsm(stack: cdk.Stack, kmsKey: kms.IKey, actions: readonly string[],
  parameterArns: readonly string[]): iam.PolicyStatement {
  return new iam.PolicyStatement({
    actions: [...actions],
    resources: [kmsKey.keyArn],
    conditions: {
      StringEquals: { 'kms:ViaService': `ssm.${stack.region}.amazonaws.com` },
      StringLike: { 'kms:EncryptionContext:PARAMETER_ARN': [...parameterArns] },
    },
  });
}

/**
 * Read `plugins`' credentials parameters in any one workspace (GetParameter, decrypted), and nothing else: an
 * ingestor role's plugins, the webhook role's plugins. The names a call reads are built from the run's or the
 * delivery's verified workspace (decision 1's soft isolation keeps one workspace from another; IAM keeps a role to its
 * own plugins: one for an ingestor role, the webhook plugins for the webhook role). Returns the environment the Lambda reads the prefix
 * from.
 */
export function grantWorkspaceParameterRead(
  stack: cdk.Stack, role: iam.IRole, prefixedBasePath: string, kmsKey: kms.IKey, plugins: readonly string[],
): Record<string, string> {
  const arns = [...plugins].sort(byCodeUnit).map((plugin) => credentialsArn(stack, prefixedBasePath, plugin));
  if (arns.length > 0) {
    role.addToPrincipalPolicy(new iam.PolicyStatement({ actions: ['ssm:GetParameter'], resources: arns }));
    role.addToPrincipalPolicy(keyThroughSsm(stack, kmsKey, ['kms:Decrypt'], arns));
  }
  return workspaceParameterEnv(prefixedBasePath);
}

/** How every name of a workspace's credentials path that is no plugin's starts (`_design_tools`, `_radar_exa`): no
 *  plugin id starts with it (lambda/shared/plugin_identity.py). */
export const RESERVED_NAME_MARK = '_';

/**
 * Read and write every plugin's credentials parameter in any one workspace, with the deployment key they are
 * encrypted with through SSM, and no delete: an operator API's request in a workspace saves and reads that
 * workspace's plugin credentials there (lambda/shared/workspace_plugin_store.py, the names built from the request's
 * resolved workspace only; IAM reaches every workspace's, so only that code keeps a request to its own: decision 1's
 * soft isolation). Returns the environment the Lambda reads the prefix and the key from.
 */
export function grantWorkspaceParametersReadWrite(
  stack: cdk.Stack, role: iam.Role, prefixedBasePath: string, kmsKey: kms.IKey,
): Record<string, string> {
  const everyPlugin = credentialsArn(stack, prefixedBasePath, '*');
  // (8.00.00, G15) `credentials/*` also matches the workspace's own names beside the plugins', which no plugin id can
  // be (none starts with `_`): the design-tool tokens and the Radar Exa key, the settings and Radar APIs' alone. An
  // explicit Deny keeps these roles off them in IAM, not only in code: their read and write, and the key's use for
  // them (SSM's encryption context names the parameter). The status read lists the path without decryption and reads
  // each plugin's own name (lambda/shared/workspace_credentials.py read_workspace), so it never decrypts one.
  const reservedNames = credentialsArn(stack, prefixedBasePath, `${RESERVED_NAME_MARK}*`);
  role.addToPolicy(new iam.PolicyStatement({
    effect: iam.Effect.DENY, actions: ['ssm:GetParameter', 'ssm:PutParameter'], resources: [reservedNames],
  }));
  role.addToPolicy(new iam.PolicyStatement({
    effect: iam.Effect.DENY, actions: ['kms:Decrypt', 'kms:Encrypt'], resources: [kmsKey.keyArn],
    conditions: { StringLike: { 'kms:EncryptionContext:PARAMETER_ARN': [reservedNames] } },
  }));
  role.addToPolicy(new iam.PolicyStatement({ actions: ['ssm:GetParameter', 'ssm:PutParameter'], resources: [everyPlugin] }));
  // The integrations status lists every plugin's keys of the workspace: one paged read of its credentials path.
  role.addToPolicy(new iam.PolicyStatement({
    actions: ['ssm:GetParametersByPath'], resources: [credentialsArn(stack, prefixedBasePath)],
  }));
  role.addToPolicy(keyThroughSsm(stack, kmsKey, ['kms:Decrypt', 'kms:Encrypt'], [everyPlugin]));
  acknowledgeNag(role, [{
    id: 'AwsSolutions-IAM5',
    reason: 'A request in a workspace reads and writes that workspace\'s plugin credentials (voc/ws/{ws}/credentials/'
      + '{plugin}, decision 19), the names built from the request\'s resolved workspace and the route\'s validated '
      + 'plugin only; the grant reaches one workspace id segment of this deployment\'s path, no delete',
    findings: [resourceFinding(everyPlugin)],
  }]);
  return { ...workspaceParameterEnv(prefixedBasePath), [WORKSPACE_PARAMETER_KEY_ENV]: kmsKey.keyArn };
}

/**
 * Read and write ONE name of the credentials path (a plugin's parameter, or `_design_tools`) in any one workspace,
 * with the deployment key through SSM, and no delete: voc-engineering-issues-config's follow of a workspace's own GitHub
 * Issues source (8.00.00, lambda/engineering/connectors/issues_settings_store.py) and the settings API's design-tool
 * tokens. The name is built from the request's workspace only (decision 1's soft isolation). GetParameter also serves
 * a read of one of its versions (`name:version`). Returns the environment the Lambda reads the prefix and the key from.
 */
export function grantWorkspacePluginParameterReadWrite(
  stack: cdk.Stack, role: iam.IRole, prefixedBasePath: string, kmsKey: kms.IKey, last: string,
): Record<string, string> {
  const name = credentialsArn(stack, prefixedBasePath, last);
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    actions: ['ssm:GetParameter', 'ssm:PutParameter'], resources: [name],
  }));
  role.addToPrincipalPolicy(keyThroughSsm(stack, kmsKey, ['kms:Decrypt', 'kms:Encrypt'], [name]));
  // No cdk-nag acknowledgement: the name has no `*` (only the workspace id's `?`), so IAM5 reports none.
  return { ...workspaceParameterEnv(prefixedBasePath), [WORKSPACE_PARAMETER_KEY_ENV]: kmsKey.keyArn };
}

/**
 * The last segment of a workspace's design-tool tokens' name, `{prefix}/{ws}/credentials/_design_tools`
 * (lambda/shared/workspace_ids.py `DESIGN_TOOLS_NAME`): beside the plugins', and no plugin id (none starts with `_`).
 */
export const DESIGN_TOOLS_PARAMETER = '_design_tools';

/**
 * Read and write a workspace's design-tool tokens parameter (company context per workspace, part 2b: the settings
 * API's PUT /settings/design-system/integrations and its reference reads), in any one workspace, that one name only,
 * with the deployment key through SSM, and no delete (the workspace's hard delete takes it with its other
 * credentials). The name is built from the request's resolved workspace only (decision 1's soft isolation). Returns
 * the environment the Lambda reads the prefix and the key from.
 */
export function grantWorkspaceDesignToolsReadWrite(
  stack: cdk.Stack, role: iam.Role, prefixedBasePath: string, kmsKey: kms.IKey,
): Record<string, string> {
  return grantWorkspacePluginParameterReadWrite(stack, role, prefixedBasePath, kmsKey, DESIGN_TOOLS_PARAMETER);
}

/**
 * The last segment of a workspace's own Radar Exa key's name, `{prefix}/{ws}/credentials/_radar_exa`
 * (lambda/shared/workspace_ids.py `RADAR_EXA_NAME`): beside the plugins', and no plugin id (none starts with `_`).
 * The operator APIs' `credentials/*` read and write (`grantWorkspaceParametersReadWrite`: integrations, scrapers)
 * would reach it too, as it would `_design_tools`; since 8.00.00 (G15) an explicit Deny on `credentials/_*` and on
 * the key's use for those names keeps both out of those roles' reach, and the integrations status lists the path
 * without decryption (shared/workspace_credentials.py `read_workspace`).
 */
export const RADAR_EXA_PARAMETER = '_radar_exa';

/**
 * The Radar API's hold on a workspace's own Exa key (PUT / DELETE /radar/settings/exa-key inside a workspace, and
 * `settings.exa_configured`), in any one workspace, that one name only: GetParameter (read WITHOUT decryption, so no
 * `kms:Decrypt`), PutParameter with the deployment key through SSM (`kms:Encrypt`), and DeleteParameter (no key use).
 * The name is built from the request's resolved workspace only (decision 1's soft isolation). Returns the environment
 * the Lambda reads the prefix and the key from.
 */
export function grantWorkspaceRadarExaKey(
  stack: cdk.Stack, role: iam.Role, prefixedBasePath: string, kmsKey: kms.IKey,
): Record<string, string> {
  const exa = credentialsArn(stack, prefixedBasePath, RADAR_EXA_PARAMETER);
  role.addToPolicy(new iam.PolicyStatement({
    actions: ['ssm:GetParameter', 'ssm:PutParameter', 'ssm:DeleteParameter'], resources: [exa],
  }));
  role.addToPolicy(keyThroughSsm(stack, kmsKey, ['kms:Encrypt'], [exa]));
  // No cdk-nag acknowledgement: the name has no `*` (only the workspace id's `?`), so IAM5 reports none.
  return { ...workspaceParameterEnv(prefixedBasePath), [WORKSPACE_PARAMETER_KEY_ENV]: kmsKey.keyArn };
}

/**
 * The Radar scan's read of a workspace's own Exa key (its scan, once per run, decrypted), in any one workspace, that
 * one name only, with `kms:Decrypt` through SSM; the name built from the event's verified workspace. Returns the
 * environment the Lambda reads the prefix from.
 */
export function grantWorkspaceRadarExaKeyRead(
  stack: cdk.Stack, role: iam.IRole, prefixedBasePath: string, kmsKey: kms.IKey,
): Record<string, string> {
  return grantWorkspaceParameterRead(stack, role, prefixedBasePath, kmsKey, [RADAR_EXA_PARAMETER]);
}
