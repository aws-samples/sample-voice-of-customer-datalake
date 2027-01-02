/**
 * voc-engineering-issues-config (VocProcessingStack, with the engineering agents AND the github_issues plugin
 * deployed with its schedule; 7.50.02, docs/github-issues.md "Configured by your GitHub connection"): the one function
 * that reads and writes the deployment's GitHub Issues source's settings for the repository connections
 * (lambda/engineering/connectors/issues_config.py), so the Agents API holds no grant on the shared API-credentials
 * secret or the source's schedule rule. It takes `follow`, `unfollow` and `status` and refuses every other request
 * before anything is read; it writes only `github_issues_repos`, `github_issues_repos_managed` and
 * `github_issues_github_app_id`, and answers no secret.
 *
 * Its own role holds, on a deployment NOT on workspaces only (8.00.00: on workspaces there is no shared secret, the
 * deployment's source is not followed, and the function answers a request naming no workspace as unavailable),
 * exactly `secretsmanager:GetSecretValue` and `secretsmanager:PutSecretValue` on that one secret's
 * ARN (encrypted with the deployment key since 8.00.00: its `kms:Decrypt` and `kms:GenerateDataKey` through Secrets
 * Manager for that one secret only, `kms:EncryptionContext:SecretARN`) and `events:DescribeRule` and `events:EnableRule` on the
 * github_issues schedule rule alone (never DisableRule); and since 8.00.00 (a workspace's connections follow that
 * workspace's own source) `ssm:GetParameter` and `ssm:PutParameter` on the github_issues credentials parameter of any
 * one workspace (`{prefix}/ws_<id>/credentials/github_issues`) with the deployment key through SSM, never a delete: no
 * function URL, no resource policy, no table, no bucket. The Agents API's role invokes it by name (VocApiStack:
 * api-engineering-issues-sync.ts). Pay per use: no fixed cost.
 */
import * as cdk from 'aws-cdk-lib';
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as kms from 'aws-cdk-lib/aws-kms';
import type * as lambda from 'aws-cdk-lib/aws-lambda';
import * as path from 'path';
import type { Construct } from 'constructs';

import { getEnabledPlugins, getPluginsWithIngestor, loadPlugins } from '../plugin-loader';
import { ENGINEERING_ISSUES_CONFIG_FUNCTION_BASE_NAME } from '../utils/function-names';
import { workerRole } from '../utils/worker-lambda';
import { grantWorkspacePluginParameterReadWrite } from '../utils/workspace-secrets';
import { GITHUB_APP_SIGN_IN_PLUGIN, connectorFunction } from './engineering-app-tokens';
import type { ConnectorFunctionSpec } from './engineering-app-tokens';
import { engineeringAgentsEnabled } from './engineering-broker';

/** The Agents API's env var it finds the function by (lambda/shared/engineering_agents.py ISSUES_CONFIG_FUNCTION_ENV). */
export const ISSUES_CONFIG_FUNCTION_ENV = 'ENGINEERING_ISSUES_CONFIG_FUNCTION';

/** The function's name in `uniqueName`'s naming (the same in both stacks). */
export function issuesConfigFunctionName(uniqueName: (baseName: string) => string): string {
  return uniqueName(ENGINEERING_ISSUES_CONFIG_FUNCTION_BASE_NAME);
}

/** The github_issues ingestor's schedule rule (VocIngestionStack's name for it). */
function issuesScheduleRuleName(uniqueName: (baseName: string) => string): string {
  return uniqueName(`voc-ingest-${GITHUB_APP_SIGN_IN_PLUGIN}-schedule`);
}

/** Whether the function exists here: the engineering agents, and the github_issues plugin deployed with a schedule. */
export function issuesConfigDeployed(scope: Construct, enabledSources: readonly string[]): boolean {
  if (!engineeringAgentsEnabled(scope)) return false;
  const plugins = getEnabledPlugins(loadPlugins(path.join(__dirname, '../../plugins')), [...enabledSources]);
  return getPluginsWithIngestor(plugins).some((plugin) => plugin.id === GITHUB_APP_SIGN_IN_PLUGIN
    && Boolean(plugin.infrastructure.ingestor?.schedule));
}

interface IssuesConfigProps {
  /** The owning stack's prefix-aware `uniqueName()`. */
  uniqueName: (baseName: string) => string;
  layer: lambda.ILayerVersion;
  /** The shared API-credentials secret (VocIngestionStack's `secretsArn`); undefined on workspaces (8.00.00). */
  secretsArn: string | undefined;
  /** (8.00.00) The workspaces' parameters' prefixed base path (lib/utils/workspace-secrets.ts) and the key they are
   *  encrypted with: a workspace's own GitHub Issues source is its parameter of the plugin. */
  parameterBasePath: string;
  kmsKey: kms.IKey;
}

/** The function's own role: the one secret read and written, the one rule described and turned on, and (8.00.00) the
 *  github_issues parameter of any one workspace read and written; nothing else. Returns the environment the grant
 *  names (the workspaces' parameter prefix and key). */
/** The deployment's own source's settings, in the shared secret (off workspaces only). */
function grantSharedSettings(scope: Construct, role: iam.Role, secretsArn: string, kmsKey: kms.IKey): void {
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'IssuesSourceSettings', actions: ['secretsmanager:GetSecretValue', 'secretsmanager:PutSecretValue'],
    resources: [secretsArn],
  }));
  // (8.00.00) The secret is encrypted with the deployment key: a read decrypts it and a write asks for a data key,
  // through Secrets Manager and for this secret alone (Secrets Manager's encryption context names its ARN).
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'IssuesSourceSettingsKey', actions: ['kms:Decrypt', 'kms:GenerateDataKey'], resources: [kmsKey.keyArn],
    conditions: {
      StringEquals: {
        'kms:ViaService': `secretsmanager.${cdk.Stack.of(scope).region}.amazonaws.com`,
        'kms:EncryptionContext:SecretARN': secretsArn,
      },
    },
  }));
}

function issuesConfigRole(scope: Construct, props: IssuesConfigProps, rule: string): [iam.Role, Record<string, string>] {
  const role = workerRole(scope, 'EngineeringIssuesConfigRole');
  if (props.secretsArn !== undefined) grantSharedSettings(scope, role, props.secretsArn, props.kmsKey);
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'IssuesSourceSchedule', actions: ['events:DescribeRule', 'events:EnableRule'],
    resources: [cdk.Stack.of(scope).formatArn({ service: 'events', resource: 'rule', resourceName: rule })],
  }));
  const environment = grantWorkspacePluginParameterReadWrite(cdk.Stack.of(scope), role, props.parameterBasePath,
    props.kmsKey, GITHUB_APP_SIGN_IN_PLUGIN);
  return [role, environment];
}

export function createEngineeringIssuesConfig(scope: Construct, props: IssuesConfigProps): lambda.Function {
  const rule = issuesScheduleRuleName(props.uniqueName);
  const [role, parameters] = issuesConfigRole(scope, props, rule);
  const spec: ConnectorFunctionSpec = {
    functionName: issuesConfigFunctionName(props.uniqueName), role, layer: props.layer,
    // Under the Agents API's wait: a few Secrets Manager or SSM calls and one EventBridge call per request.
    timeout: cdk.Duration.seconds(15),
    environment: {
      ...(props.secretsArn === undefined ? {} : { ISSUES_SETTINGS_ARN: props.secretsArn }),
      ISSUES_SCHEDULE_RULE: rule, ...parameters,
    },
  };
  return connectorFunction(scope, 'EngineeringIssuesConfig', 'issues_config', 'voc-engineering-issues-config', spec);
}
