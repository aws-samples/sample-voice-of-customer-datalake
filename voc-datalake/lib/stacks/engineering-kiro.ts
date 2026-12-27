/**
 * The Kiro harness's deployment settings (7.53.00; docs/autonomous-engineering.md "The Kiro harness (7.53.00)",
 * docs/deployment.md `engineeringHarness`): which roles run as Kiro CLI over ACP, and their API key.
 *
 * - `-c engineeringHarness`: `native` (the default: every agent on its skill's own adapter, the Bedrock Converse
 *   loop), `kiro` (every launchable role), or `kiro:<role>,<role>` (only those). The runtime gets it as
 *   ENGINEERING_HARNESS (lambda/engineering/runtime/harness_switch.py reads the same three shapes) and readiness too.
 * - The key: ONE SecureString per scope, `/[<prefix>-]voc/engineering-kiro/api-key` for the deployment's own and (8.00.00,
 *   W5b) `/[<prefix>-]voc/engineering-kiro/ws/<workspace id>/api-key` for a workspace's (lambda/shared/
 *   engineering_parameters.py `scoped_name`; an agent session reads its own scope's alone, by its `ws` tag), stored by an
 *   operator until 7.615.00 and
 *   since then by the agents API (below); no stack writes it. Since 7.58.00 on a path of its own, beside the connections' and outside them: under
 *   `/[<prefix>-]voc/engineering/` (7.53.00 to 7.57.00) the broker and the checkout
 *   cache's writer could read it and the Agents API could put or delete it, through their grants on every connection's
 *   parameter. Only the agent roles that run on Kiro may read it: `ssm:GetParameter` on exactly that parameter, and
 *   `kms:Decrypt` of the stack's key only through SSM and only for that parameter (SSM puts the parameter's ARN in the
 *   encryption context). The harness reads it with the agent's own role session and hands it to kiro-cli's environment
 *   only (lambda/engineering/runtime/harness/kiro.py).
 * - Since 7.615.00 the app stores it (the models note, section 6; voc-lead's 21:53: decision 19, an SSM parameter): a
 *   deployment administrator saves it in the agents API, which may put and delete exactly this parameter and encrypt
 *   it with the stack's key through SSM for it alone, and never read it (`grantKiroKeyWrites`: no `ssm:GetParameter`),
 *   in a managed policy of its own (the API's inline policy is at IAM's size). Still on its own path: the broker's and
 *   the checkout cache's grants never reach it.
 */
import * as cdk from 'aws-cdk-lib';
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as kms from 'aws-cdk-lib/aws-kms';
import type { Construct } from 'constructs';

import { DEFAULT_ENGINEERING_SCOPE, engineeringWorkspaceOf } from '../utils/engineering-workspace';
import { ENGINEERING_ROUTER_FUNCTION_BASE_NAME } from '../utils/function-names';
import { grantInvokeByName } from '../utils/worker-lambda';
import { WORKSPACE_ID_PATTERN } from './core-buckets';
import { WORKSPACE_PARAMETERS_SEGMENT } from './engineering-broker';

/** `-c engineeringHarness`. */
const HARNESS_CONTEXT = 'engineeringHarness';
/**
 * `-c engineeringKiroRegion` (8.00.00): the Kiro region of the deployment's key, us-east-1 by default. The sessions on
 * Kiro reach that region's two hosts (`management.<region>.kiro.dev`, `runtime.<region>.kiro.dev`;
 * lambda/engineering/runtime/egress.py `kiro_service_hosts`, which reads it as ENGINEERING_KIRO_REGION).
 */
const KIRO_REGION_CONTEXT = 'engineeringKiroRegion';
const DEFAULT_KIRO_REGION = 'us-east-1';
/** A region name's shape, as egress.py `_REGION_RE` reads it. */
const REGION_RE = /^[a-z]{2}(-[a-z]+)+-\d$/;
const NATIVE = 'native';
const KIRO = 'kiro';
/** The connections' path's last segment, and the key's, beside it (`/[<prefix>-]voc/engineering-kiro/api-key`). */
const CONNECTIONS_SEGMENT = '/engineering/';
const KIRO_KEY_PARAMETER = '/engineering-kiro/api-key';
/** The roles a deployment may run on Kiro: every launchable one (the coach is Learn's, never launched). */
function kiroLaunchable(roles: readonly string[]): string[] {
  return roles.filter((role) => role !== 'coach');
}

function sortedRoles(roles: readonly string[]): string[] {
  const sorted = [...roles];
  sorted.sort((a, b) => a.localeCompare(b, 'en'));
  return sorted;
}

/** The switch as the runtime reads it, and the roles it runs on Kiro (sorted); anything off its shape fails the synth. */
export function engineeringHarness(scope: Construct, roles: readonly string[]): { value: string; kiroRoles: string[] } {
  const raw: unknown = scope.node.tryGetContext(HARNESS_CONTEXT);
  const text = raw === undefined || raw === null || raw === '' ? NATIVE : String(raw).trim();
  const launchable = kiroLaunchable(roles);
  const usage = `Use -c ${HARNESS_CONTEXT}=native, kiro, or kiro:<role>,<role> (roles: ${launchable.join(', ')}).`;
  if (text === NATIVE) return { value: NATIVE, kiroRoles: [] };
  if (text === KIRO) return { value: KIRO, kiroRoles: sortedRoles(launchable) };
  const named = text.startsWith(`${KIRO}:`)
    ? [...new Set(text.slice(KIRO.length + 1).split(',').map((role) => role.trim()).filter(Boolean))] : [];
  if (named.length === 0 || !named.every((role) => launchable.includes(role))) {
    throw new Error(`${HARNESS_CONTEXT} is not a harness setting. ${usage}`);
  }
  const sorted = sortedRoles(named);
  return { value: `${KIRO}:${sorted.join(',')}`, kiroRoles: sorted };
}

/** `-c engineeringKiroRegion` as the runtime reads it; a value off a region's shape fails the synth. */
export function engineeringKiroRegion(scope: Construct): string {
  const raw: unknown = scope.node.tryGetContext(KIRO_REGION_CONTEXT);
  const text = raw === undefined || raw === null || raw === '' ? DEFAULT_KIRO_REGION : String(raw).trim();
  if (!REGION_RE.test(text)) {
    throw new Error(`${KIRO_REGION_CONTEXT} is not a region name. Use -c ${KIRO_REGION_CONTEXT}=<the Kiro region of `
      + `the key> (default ${DEFAULT_KIRO_REGION}).`);
  }
  return text;
}

/**
 * The key's parameter name beside the connections' path (`parameterPrefix` is `/[<prefix>-]voc/engineering/`):
 * `/[<prefix>-]voc/engineering-kiro/api-key`, which no grant on `/[<prefix>-]voc/engineering/*` reaches.
 */
export function kiroKeyParameterName(parameterPrefix: string): string {
  return parameterBesideConnections(parameterPrefix, KIRO_KEY_PARAMETER);
}

/**
 * A parameter beside the connections' path: `parameterPrefix` (`/[<prefix>-]voc/engineering/`) with its last segment
 * replaced by `path` (`/engineering-<x>/<name>`). A prefix off that shape fails the synth.
 */
export function parameterBesideConnections(parameterPrefix: string, path: string): string {
  if (!parameterPrefix.endsWith(CONNECTIONS_SEGMENT)) {
    throw new Error(`the connections' path ends in ${CONNECTIONS_SEGMENT}: ${parameterPrefix}`);
  }
  return `${parameterPrefix.slice(0, -CONNECTIONS_SEGMENT.length)}${path}`;
}

/** The managed policy's construct id, in VocCoreStack (8.00.00; in VocApiStack before). */
const KIRO_KEY_WRITES_POLICY_ID = 'AgentsApiKiroKeyWrites';

/**
 * The agents API's writes of the key (7.615.00, shared/engineering_kiro_key.py): `ssm:PutParameter` and
 * `ssm:DeleteParameter` on exactly the key's parameter and (8.00.00, W5b) a workspace's own
 * (`…/engineering-kiro/ws/<one workspace id>/api-key`, lambda/shared/engineering_parameters.py `scoped_name`: the code
 * names the request's workspace's alone), and `kms:Encrypt` and `kms:GenerateDataKey` of the stack's key through SSM
 * for those parameters alone; never `ssm:GetParameter`. In a managed policy of its own, attached by the role
 * (its inline policy is at IAM's size: a statement more splits it into an overflow policy), made in `policyStack`,
 * VocCoreStack since 8.00.00 (api-core-policies.ts: VocApiStack is at its resource ceiling). The function's environment.
 */
export function grantKiroKeyWrites(role: iam.IRole, kmsKey: kms.IKey, parameterPrefix: string,
  policyStack: cdk.Stack): Record<string, string> {
  const parameterArns = [kiroKeyParameterArn(policyStack, parameterPrefix),
    workspaceKiroKeyParameterArn(policyStack, parameterPrefix, WORKSPACE_ID_PATTERN)];
  const policy = new iam.ManagedPolicy(policyStack, KIRO_KEY_WRITES_POLICY_ID, {
    description: 'The engineering agents\' Kiro API key: stored and removed from the app, never read back',
  });
  policy.addStatements(new iam.PolicyStatement({
    sid: 'KiroApiKeyWrites', actions: ['ssm:PutParameter', 'ssm:DeleteParameter'], resources: parameterArns,
  }));
  policy.addStatements(new iam.PolicyStatement({
    sid: 'KiroApiKeyWritesKey',
    actions: ['kms:Encrypt', 'kms:GenerateDataKey'],
    resources: [kmsKey.keyArn],
    conditions: {
      StringEquals: { 'kms:ViaService': `ssm.${policyStack.region}.amazonaws.com` },
      StringLike: { 'kms:EncryptionContext:PARAMETER_ARN': parameterArns },
    },
  }));
  role.addManagedPolicy(policy);
  return { ENGINEERING_KIRO_KEY_PARAMETER: kiroKeyParameterName(parameterPrefix) };
}

/** The key's parameter ARN in `stack`'s account and region. */
function kiroKeyParameterArn(stack: cdk.Stack, parameterPrefix: string): string {
  return stack.formatArn({
    service: 'ssm', resource: 'parameter', arnFormat: cdk.ArnFormat.SLASH_RESOURCE_NAME,
    resourceName: kiroKeyParameterName(parameterPrefix).slice(1),
  });
}

/**
 * (8.00.00, W5b) A workspace's own key's parameter name (`…/engineering-kiro/ws/<workspace>/api-key`, `workspace` an
 * id, the id pattern or a policy variable): its last segment under the workspace's segment, as
 * lambda/shared/engineering_parameters.py `scoped_name` builds it.
 */
export function workspaceKiroKeyParameterName(parameterPrefix: string, workspace: string): string {
  const name = kiroKeyParameterName(parameterPrefix);
  const at = name.lastIndexOf('/') + 1;
  return `${name.slice(0, at)}${WORKSPACE_PARAMETERS_SEGMENT}${workspace}/${name.slice(at)}`;
}

function workspaceKiroKeyParameterArn(stack: cdk.Stack, parameterPrefix: string, workspace: string): string {
  return stack.formatArn({
    service: 'ssm', resource: 'parameter', arnFormat: cdk.ArnFormat.SLASH_RESOURCE_NAME,
    resourceName: workspaceKiroKeyParameterName(parameterPrefix, workspace).slice(1),
  });
}

/**
 * An agent role that runs on Kiro: the key read and decrypted through SSM for it alone, held to the agent's own
 * scope by its session's `ws` tag (the run's scope, lambda/engineering/runtime/launcher.py): the deployment's key for a
 * session of the deployment's own scope (`deploymentScopes`), and (8.00.00, W5b) a workspace's session its own
 * workspace's key alone (`…/engineering-kiro/ws/${aws:PrincipalTag/ws}/api-key`), never another's.
 */
function grantKiroKey(role: iam.Role, kmsKey: kms.IKey, parameterArns: KiroKeyArns): void {
  const viaSsm = { 'kms:ViaService': `ssm.${cdk.Stack.of(role).region}.amazonaws.com` };
  const ownScope = { 'aws:PrincipalTag/ws': parameterArns.deploymentScopes };
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'KiroApiKey', actions: ['ssm:GetParameter'], resources: [parameterArns.deployment],
    conditions: { StringEquals: ownScope },
  }));
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'KiroApiKeyDecrypt',
    actions: ['kms:Decrypt'],
    resources: [kmsKey.keyArn],
    conditions: { StringEquals: { ...viaSsm, 'kms:EncryptionContext:PARAMETER_ARN': parameterArns.deployment, ...ownScope } },
  }));
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'KiroApiKeyOwnWorkspace', actions: ['ssm:GetParameter'], resources: [parameterArns.ownWorkspace],
  }));
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'KiroApiKeyOwnWorkspaceDecrypt',
    actions: ['kms:Decrypt'],
    resources: [kmsKey.keyArn],
    conditions: { StringEquals: { ...viaSsm, 'kms:EncryptionContext:PARAMETER_ARN': parameterArns.ownWorkspace } },
  }));
}

/** The key's ARNs an agent role is granted: the deployment's (for its own scope's sessions) and its own workspace's. */
interface KiroKeyArns {
  deployment: string;
  /** The session tag values of the deployment's own scope: `default`, and the flag's id with -c engineeringWorkspace. */
  deploymentScopes: string[];
  ownWorkspace: string;
}

/**
 * (8.00.00) Who is told a Kiro models listing ended: the runtime's role (`role`, it runs the listing) may invoke the inbox
 * router by its name (`uniqueName`, the stack's naming: lambda/engineering/runtime/handler.py `router_function_name`),
 * which tells the listing's starter on `runs` (lambda/engineering/bus/notices.py). Only with a role on Kiro.
 */
export interface KiroListingEnds {
  role: iam.IRole;
  uniqueName: (baseName: string) => string;
}

/**
 * The runtime's side (engineering-runtime.ts): each agent role on Kiro granted the key (`grantKiroKey`), and the
 * environment the runtime and the start function take: ENGINEERING_HARNESS (lambda/engineering/runtime/harness_switch.py)
 * and, with a role on Kiro, ENGINEERING_KIRO_KEY_PARAMETER (the deployment's name: the runtime names a workspace's run's
 * own, harness_switch.py `key_parameter`), ENGINEERING_KIRO_REGION (8.00.00, `engineeringKiroRegion`: the Kiro
 * service's hosts its sessions reach), and the listing's end told (`listingEnds`). `parameterPrefix` is the
 * connections' path.
 */
export function wireKiroHarness(
  scope: Construct, agentRoles: ReadonlyMap<string, iam.Role>, kmsKey: kms.IKey, parameterPrefix: string,
  listingEnds: KiroListingEnds,
): Record<string, string> {
  const harness = engineeringHarness(scope, [...agentRoles.keys()]);
  if (harness.kiroRoles.length === 0) return { ENGINEERING_HARNESS: harness.value };
  const stack = cdk.Stack.of(scope);
  const arns: KiroKeyArns = {
    deployment: kiroKeyParameterArn(stack, parameterPrefix),
    // the deployment's own scope: `default`, and the default workspace's id with -c engineeringWorkspace
    deploymentScopes: [...new Set([DEFAULT_ENGINEERING_SCOPE, engineeringWorkspaceOf(scope) ?? DEFAULT_ENGINEERING_SCOPE])],
    ownWorkspace: workspaceKiroKeyParameterArn(stack, parameterPrefix, '${aws:PrincipalTag/ws}'),
  };
  for (const role of harness.kiroRoles) {
    const agentRole = agentRoles.get(role);
    if (agentRole) grantKiroKey(agentRole, kmsKey, arns);
  }
  grantInvokeByName(stack, listingEnds.role, [listingEnds.uniqueName(ENGINEERING_ROUTER_FUNCTION_BASE_NAME)],
    'TellAKiroListingsEnd');
  return { ENGINEERING_HARNESS: harness.value, ENGINEERING_KIRO_KEY_PARAMETER: kiroKeyParameterName(parameterPrefix),
    ENGINEERING_KIRO_REGION: engineeringKiroRegion(scope) };
}
