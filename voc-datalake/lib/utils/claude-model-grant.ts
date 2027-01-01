/**
 * The `bedrock:InvokeModel*` grant on every allowlisted Claude model, in the three-part shape AWS documents for
 * cross-Region inference, with no Region wildcard:
 *   https://docs.aws.amazon.com/bedrock/latest/userguide/global-cross-region-inference.html  (global, default)
 *   https://docs.aws.amazon.com/bedrock/latest/userguide/geographic-cross-region-inference.html (`-c inferenceScope=eu`)
 *
 *  1. `ClaudeProfiles`: the inference profiles in the app region (the `modelId` every caller sends). No
 *     `bedrock:InferenceProfileArn` condition: Bedrock does not populate it on the profile evaluation.
 *  2. `ClaudeRegionalModels`: the foundation models in the app region (global) or in every destination Region of
 *     the `eu.` profiles (eu, model-allowlist.ts EU_PROFILE_DESTINATION_REGIONS), only through one of those profiles.
 *  3. `ClaudeGlobalModels` (global only): the Region-agnostic `arn:…:bedrock:::foundation-model/<model>`, for which
 *     Bedrock sets `aws:RequestedRegion` to `unspecified`, again only through one of the profiles.
 * Global: parts 1 and 2 also carry `aws:RequestedRegion` = the app region, exactly as the global doc's example.
 * Eu: no `aws:RequestedRegion`, exactly as the geographic doc's example.
 *
 * The statements live in customer-managed policies SHARED by every Bedrock role of a stack (one set per action
 * variant), not in each role's inline policy: three parts per model on ~23 roles would push the largest inline
 * policies (Settings ~5.6 KB of 10,240) past the 70% guard in api-stack-mcp.test.ts. Each managed policy carries
 * {@link MODELS_PER_POLICY} models so it stays under 70% of the 6,144-character managed quota in both scopes
 * (an eu policy lists 6–7 destination Regions per model).
 *
 * The image model and the Titan embedder are in-Region models invoked directly; their exact ARNs stay in the
 * callers' own statements (model-allowlist.ts imageModelArn / embeddingModelArn).
 *
 * Only allowlisted serverless models are granted: no statement names an ARN outside the allowlist.
 */
import * as cdk from 'aws-cdk-lib';
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as lambda from 'aws-cdk-lib/aws-lambda';
import type { IConstruct } from 'constructs';

import { type ClaudeModelArns, stackAgentModelArns, stackModelArns, toFoundationModelId } from './model-allowlist';
import { markModelRole } from './workspace-token-cap';

/** Models per managed policy; measured sizes in lib/utils/claude-model-grant.test.ts. */
export const MODELS_PER_POLICY = 4;

/** `invoke` = InvokeModel (Converse); `stream` adds InvokeModelWithResponseStream (ConverseStream). */
export type ClaudeInvokeVariant = 'invoke' | 'stream';

/**
 * Converse maps to bedrock:InvokeModel and ConverseStream to bedrock:InvokeModelWithResponseStream
 * (https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference-call.html).
 */
export const CLAUDE_INVOKE_ACTIONS: Readonly<Record<ClaudeInvokeVariant, readonly string[]>> = {
  invoke: ['bedrock:InvokeModel'],
  stream: ['bedrock:InvokeModel', 'bedrock:InvokeModelWithResponseStream'],
};

const POLICY_ID_PREFIX: Readonly<Record<ClaudeInvokeVariant, string>> = {
  invoke: 'ClaudeInvokePolicy',
  stream: 'ClaudeInvokeStreamPolicy',
};

function chunk<T>(items: readonly T[], size: number): T[][] {
  const chunks: T[][] = [];
  for (let i = 0; i < items.length; i += size) chunks.push(items.slice(i, i + size));
  return chunks;
}

/** The one `requestingRegion` of `models` (global scope), or undefined (eu); throws on a mix. */
function requestingRegionOf(models: readonly ClaudeModelArns[]): string | undefined {
  const regions = new Set(models.map((m) => m.requestingRegion));
  const [region, ...rest] = regions;
  if (rest.length > 0) throw new Error(`Claude grant models disagree on the requesting region: ${[...regions].join(', ')}`);
  return region;
}

/** The three-part statements for `models` (part 3 only when the scope has a global foundation model), their Sids
 *  prefixed `sid` (`Claude` for the allowlist). */
function claudeModelStatements(models: readonly ClaudeModelArns[], actions: readonly string[], sid = 'Claude'): iam.PolicyStatement[] {
  if (models.length === 0) return [];
  const profiles = models.map((m) => m.profile);
  const viaProfile = { 'bedrock:InferenceProfileArn': profiles };
  const requesting = requestingRegionOf(models);
  const inRegion = requesting === undefined ? {} : { 'aws:RequestedRegion': requesting };
  const statements = [
    new iam.PolicyStatement({
      sid: `${sid}Profiles`,
      actions: [...actions],
      resources: profiles,
      ...(requesting === undefined ? {} : { conditions: { StringEquals: inRegion } }),
    }),
    new iam.PolicyStatement({
      sid: `${sid}RegionalModels`,
      actions: [...actions],
      resources: models.flatMap((m) => m.regionalModels),
      conditions: { StringEquals: { ...inRegion, ...viaProfile } },
    }),
  ];
  const globalModels = models.flatMap((m) => (m.globalModel === undefined ? [] : [m.globalModel]));
  if (globalModels.length > 0) {
    statements.push(new iam.PolicyStatement({
      sid: `${sid}GlobalModels`,
      actions: [...actions],
      resources: globalModels,
      conditions: { StringEquals: { 'aws:RequestedRegion': 'unspecified', ...viaProfile } },
    }));
  }
  return statements;
}

/** The stack's shared managed policies for `variant`, created on first use: the Claude allowlist in
 *  {@link MODELS_PER_POLICY} chunks. */
function stackClaudePolicies(scope: IConstruct, variant: ClaudeInvokeVariant): iam.ManagedPolicy[] {
  const stack = cdk.Stack.of(scope);
  const chunks = chunk(stackModelArns(stack), MODELS_PER_POLICY);
  return chunks.map((models, index) => {
    const id = `${POLICY_ID_PREFIX[variant]}${index}`;
    const existing = stack.node.tryFindChild(id);
    if (existing instanceof iam.ManagedPolicy) return existing;
    const actions = CLAUDE_INVOKE_ACTIONS[variant];
    return new iam.ManagedPolicy(stack, id, {
      description: `bedrock ${actions.join(', ')} on allowlisted Claude models (part ${index + 1})`,
      statements: claudeModelStatements(models, actions),
    });
  });
}

/**
 * Makes a role's CDK default inline policy wait for the shared Claude policies, whenever that default policy is
 * created (a role's first `addToPolicy` may come before or after its Claude grant): an aspect, so the order of the
 * grants in a stack does not matter.
 */
class DefaultPolicyAfterClaudePolicies implements cdk.IAspect {
  constructor(private readonly policies: readonly iam.ManagedPolicy[]) {}

  public visit(node: IConstruct): void {
    if (node instanceof iam.Policy && node.node.id === 'DefaultPolicy') {
      for (const policy of this.policies) node.node.addDependency(policy);
    }
  }
}

/** How a role is granted the models. */
export interface ClaudeGrantOptions {
  /**
   * (7.607.00) The engineering agents' own models to grant too (model-allowlist.ts AGENT_ONLY_MODEL_IDS: Fable 5.2;
   * the caller's are the ones the deployment prices, `-c engineeringModelPrices`), in one more shared policy, made
   * only under a scope with their profiles (none under eu), for the grant's own variant (8.00.00: `stream` for the
   * agents' streaming calls; before, InvokeModel only); the engineering runtime's agent roles alone, never a Settings
   * surface's role.
   */
  readonly agentModels?: readonly string[];
}

const AGENT_POLICY_ID: Readonly<Record<ClaudeInvokeVariant, string>> = {
  invoke: 'ClaudeAgentModelsInvokePolicy',
  stream: 'ClaudeAgentModelsInvokeStreamPolicy',
};
/** The model ids each stack's shared agent-model policy was made for: a later grant in the stack reuses it by id, so
 *  one naming other models would silently get the first caller's (a superset left ungranted, denied at run time). */
const AGENT_POLICY_MODELS = new WeakMap<iam.ManagedPolicy, string>();

/** The stack's shared policy for the agents-only models `ids`, made on first use; none when the app's inference scope
 *  has no profile for them (eu) or `ids` is empty. (8.00.00) `stream` too: the native harness's calls stream. */
function stackAgentModelPolicies(scope: IConstruct, variant: ClaudeInvokeVariant, ids: readonly string[]): iam.ManagedPolicy[] {
  if (ids.length === 0) return [];
  const stack = cdk.Stack.of(scope);
  const models = stackAgentModelArns(stack, ids);
  if (models.length === 0) return [];
  const id = AGENT_POLICY_ID[variant];
  // (the models the ids name, in the allowlist's order: an id naming no agent model grants nothing either way)
  const wanted = JSON.stringify(models.map((model) => model.profile));
  const existing = stack.node.tryFindChild(id);
  if (existing instanceof iam.ManagedPolicy) {
    if (AGENT_POLICY_MODELS.get(existing) !== wanted) {
      throw new Error(`${stack.node.path}/${id} was not made for the agent models ${wanted}: every engineering role `
        + 'of a stack takes the same list (agentModelsOf)');
    }
    return [existing];
  }
  const actions = CLAUDE_INVOKE_ACTIONS[variant];
  const policy = new iam.ManagedPolicy(stack, id, {
    description: `bedrock ${actions.join(', ')} on the engineering agents' own Claude models`,
    statements: claudeModelStatements(models, actions, 'AgentClaude'),
  });
  AGENT_POLICY_MODELS.set(policy, wanted);
  return [policy];
}

/**
 * Grant `role` `variant` on every allowlisted Claude model (model-allowlist.ts), via the stack's shared policies.
 *
 * The role's default inline policy is made to depend on the shared ones, so a deploy that moves the grant out of
 * the inline policy (5.76 → this shape) attaches the managed policies BEFORE it removes the inline statements,
 * instead of racing the two updates.
 */
export function grantClaudeModels(role: iam.IRole, variant: ClaudeInvokeVariant, options: ClaudeGrantOptions = {}): iam.ManagedPolicy[] {
  // (8.00.00, G34) The optional daily token cap per workspace reaches the Lambdas of the roles granted here.
  markModelRole(role);
  const policies = [...stackClaudePolicies(role, variant),
    ...stackAgentModelPolicies(role, variant, options.agentModels ?? [])];
  for (const policy of policies) policy.attachToRole(role);
  cdk.Aspects.of(role).add(new DefaultPolicyAfterClaudePolicies(policies));
  return policies;
}

/** {@link grantClaudeModels} on a function's execution role (CDK-created roles; an imported function has none). */
export function grantClaudeModelsToFunction(fn: lambda.IFunction, variant: ClaudeInvokeVariant,
  options: ClaudeGrantOptions = {}): iam.ManagedPolicy[] {
  if (fn.role === undefined) throw new Error(`${fn.node.path} has no execution role to grant Claude models to`);
  return grantClaudeModels(fn.role, variant, options);
}

/**
 * (8.00.00) The three-part statements of {@link grantClaudeModels} on the allowlisted `modelIds` alone (each must be
 * on the allowlist under the app's inference scope, or this throws), their Sids prefixed `sid`, for a caller that
 * pins its model and adds the statements to a policy of its own: voc-retention's Silver pass
 * (lib/stacks/retention-silver-pii.ts), whose role is at IAM's quota of ten managed policies, so the shared ones (two
 * for the allowlist) cannot be attached. No workspace token cap: the caller never resolves a
 * picker's model.
 */
export function claudeModelStatementsFor(scope: IConstruct, variant: ClaudeInvokeVariant, modelIds: readonly string[],
  sid: string): iam.PolicyStatement[] {
  const allowlisted = stackModelArns(scope);
  const models = modelIds.map((id) => {
    const suffix = `:foundation-model/${toFoundationModelId(id)}`;
    const found = allowlisted.find((model) => model.regionalModels.some((arn) => arn.endsWith(suffix)));
    if (found === undefined) throw new Error(`${id} is not an allowlisted Claude model under this inference scope`);
    return found;
  });
  return claudeModelStatements(models, CLAUDE_INVOKE_ACTIONS[variant], sid);
}
