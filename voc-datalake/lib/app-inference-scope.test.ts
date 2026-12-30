/**
 * `-c inferenceScope=eu` across the WHOLE app (docs/eu-deployment.md): every
 * Bedrock-calling Lambda is told to map `global.` → `eu.` at call time, every
 * Bedrock grant names only `eu.` inference profiles, avatars are switched off and
 * the web-search gateway is not deployed. The default (`global`) synth is pinned
 * byte-for-byte by app-baseline.test.ts, which is what proves the flag is opt-in.
 */
import { afterAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { claudeRoleGrants, e2eProfileModels, IamPolicyResourceSchema, missingModelGrants } from './test-support/bedrock-grants';
import { resolvedPolicySize } from './test-support/policy-size';
import { cleanupAssemblyDirs, synthApp, SYNTH_TIMEOUT_MS } from './test-support/synth-app';
import { LambdaEnvironmentSchema } from './test-support/template-resources';

const FunctionSchema = z.object({
  Type: z.literal('AWS::Lambda::Function'),
  Properties: z.object({
    Role: z.object({ 'Fn::GetAtt': z.tuple([z.string(), z.string()]) }).optional(),
    Environment: LambdaEnvironmentSchema.optional(),
  }),
});
const TemplateSchema = z.object({ Resources: z.record(z.string(), z.unknown()) });

// An EU source Region of the eu. profiles: the grant lists that region's destination Regions.
const EU_REGION = 'eu-central-1';
const eu = synthApp({ inferenceScope: 'eu' }, EU_REGION);
afterAll(cleanupAssemblyDirs);

// Every template of the eu synth as one searchable text (for "nowhere" assertions).
const allTemplatesText = eu.stackNames.map((stack) => JSON.stringify(eu.template(stack))).join('\n');

const resourcesOf = (stack: string) => Object.entries(TemplateSchema.parse(eu.template(stack)).Resources);

/** Role logical ids (per stack) whose inline or managed policy may invoke a Bedrock model. */
function bedrockRoles(stack: string): Set<string> {
  return bedrockRolesOf(eu.template(stack));
}

/** {@link bedrockRoles} of one synthesized template. */
function bedrockRolesOf(template: unknown): Set<string> {
  return new Set(Object.values(TemplateSchema.parse(template).Resources).flatMap((resource) => {
    const policy = IamPolicyResourceSchema.safeParse(resource);
    if (!policy.success) return [];
    const invokes = policy.data.Properties.PolicyDocument.Statement
      .some((s) => s.Action.some((a) => a.startsWith('bedrock:InvokeModel')));
    return invokes ? (policy.data.Properties.Roles ?? []).map((role) => role.Ref) : [];
  }));
}

function bedrockFunctions(stack: string) {
  const roles = bedrockRoles(stack);
  return resourcesOf(stack).flatMap(([id, resource]) => {
    const fn = FunctionSchema.safeParse(resource);
    const roleId = fn.data?.Properties.Role?.['Fn::GetAtt'][0];
    return fn.success && roleId !== undefined && roles.has(roleId)
      ? [{ id, env: fn.data.Properties.Environment?.Variables ?? {} }]
      : [];
  });
}

describe('inferenceScope=eu', () => {
  it('finds the Bedrock callers it checks (processor, assistant stream, settings, …)', () => {
    const ids = eu.stackNames.flatMap((stack) => bedrockFunctions(stack).map((fn) => fn.id)).join(' ');
    expect(['FeedbackProcessor', 'ChatStreamApi', 'SettingsApi', 'ProductDocExtractorLambda']
      .filter((name) => !ids.includes(name))).toStrictEqual([]);
  });

  it('tells every Bedrock-calling Lambda BEDROCK_INFERENCE_SCOPE=eu and AVATARS_ENABLED=false', () => {
    const missing = eu.stackNames.flatMap((stack) => bedrockFunctions(stack)
      .filter((fn) => fn.env.BEDROCK_INFERENCE_SCOPE !== 'eu' || fn.env.AVATARS_ENABLED !== 'false')
      .map((fn) => `${stack}/${fn.id}`));
    expect(missing).toStrictEqual([]);
  });

  it('grants no global. inference profile anywhere, and the eu. profiles instead', () => {
    expect(allTemplatesText).not.toMatch(/inference-profile\/global\./);
    expect(allTemplatesText).toContain('inference-profile/eu.anthropic.claude-sonnet-5-5');
  });

  it('grants every Claude-invoking role the e2e profile models (Haiku 5.5 + its capacity fallback) as eu. profile and as foundation model in each destination Region', () => {
    const grants = claudeRoleGrants(eu);
    expect(grants.length).toBeGreaterThan(20);
    expect(missingModelGrants(grants, e2eProfileModels(), 'eu', EU_REGION)).toStrictEqual([]);
  });

  it('grants no Region-agnostic (global) foundation model and no Region wildcard on any Bedrock model', () => {
    expect(allTemplatesText).not.toContain('arn:aws:bedrock:::foundation-model/');
    expect(allTemplatesText).not.toMatch(/arn:aws:bedrock:\*/);
  });

  it('does not deploy the web-search gateway, nor hand any Lambda its URL', () => {
    expect(allTemplatesText).not.toContain('AWS::BedrockAgentCore::Gateway');
    expect(allTemplatesText).not.toContain('WEB_SEARCH_GATEWAY_URL');
  });
});

describe('inferenceScope validation', () => {
  it('rejects an unknown scope at synth', () => {
    expect(() => synthApp({ inferenceScope: 'us' })).toThrow(/Invalid -c inferenceScope="us"/);
  }, SYNTH_TIMEOUT_MS);

  it('rejects an explicit enableWebSearch=true with eu', () => {
    expect(() => synthApp({ inferenceScope: 'eu', enableWebSearch: true }, EU_REGION)).toThrow(/cannot be combined with inferenceScope=eu/);
  }, SYNTH_TIMEOUT_MS);

  it('rejects eu in a region with no eu. inference profiles (every Claude call would fail)', () => {
    expect(() => synthApp({ inferenceScope: 'eu' })).toThrow(/needs the app deployed to an EU source Region/);
  }, SYNTH_TIMEOUT_MS);
});

/**
 * An EU deployment with the engineering agents: every Bedrock grant names an allowlisted model by its exact ARNs, and
 * (8.00.00) `-c customModels` is refused at synth, so no grant names an imported or custom model.
 */
describe('inferenceScope=eu with the engineering agents', () => {
  const custom = synthApp({ inferenceScope: 'eu', engineeringAgents: true }, EU_REGION);
  const customText = custom.stackNames.map((stack) => JSON.stringify(custom.template(stack))).join('\n');
  const customResources = (stack: string) => Object.entries(TemplateSchema.parse(custom.template(stack)).Resources);
  const ManagedPolicySchema = z.object({
    Type: z.literal('AWS::IAM::ManagedPolicy'),
    Properties: z.object({ Roles: z.array(z.object({ Ref: z.string() })).optional(), PolicyDocument: z.unknown() }),
  });
  /** `<stack>/<role>` of every role attaching a policy whose logical id starts with `prefix`, with those policies. */
  const rolesAttaching = (prefix: string) => new Map<string, string>(custom.stackNames.flatMap((stack) => customResources(stack)
    .flatMap(([id, resource]) => {
      const policy = ManagedPolicySchema.safeParse(resource);
      return policy.success && id.startsWith(prefix)
        ? (policy.data.Properties.Roles ?? []).map((role) => [`${stack}/${role.Ref}`, JSON.stringify(policy.data.Properties.PolicyDocument)] as const)
        : [];
    })));

  it('refuses -c customModels at synth, naming its removal (8.00.00)', () => {
    const registry = [{ key: 'novaeu', id: 'eu.amazon.nova-pro-v1:0', label: 'Amazon Nova Pro', kind: 'bedrock' }];
    expect(() => synthApp({ inferenceScope: 'eu', customModels: JSON.stringify(registry) }, EU_REGION))
      .toThrow(/-c customModels was removed in 8\.00\.00/);
  }, SYNTH_TIMEOUT_MS);

  it('grants no imported model, custom model or Claude-only twin policy (8.00.00)', () => {
    expect(customText).not.toMatch(/imported-model|custom-model|application-inference-profile|"Sid":"Custom/);
    expect(customText).not.toContain('CUSTOM_MODELS');
    expect(rolesAttaching('ClaudeOnly').size).toBe(0);
  });

  it('grants no wildcard model, no global. profile and no provisioned throughput anywhere', () => {
    expect(customText).not.toContain('foundation-model/*');
    expect(customText).not.toMatch(/inference-profile\/global\.|arn:aws:bedrock:\*|bedrock:::foundation-model/);
    expect(customText).not.toMatch(/ProvisionedModelThroughput|provisioned-model/);
  });

  it('grants the agents\' own model (Fable 5.2, no eu. profile) to nobody (7.607.00)', () => {
    expect(rolesAttaching('ClaudeAgentModels').size).toBe(0);
    expect(customText).not.toContain('claude-fable');
  });

  it('leaves the avatar image model\'s grant as the default scope\'s', () => {
    const imageStatements = (text: string) => text.match(/\{[^{}]*foundation-model\/stability\.[^{}]*\}/g) ?? [];
    expect(imageStatements(customText)).toStrictEqual(imageStatements(allTemplatesText));
  });

  it('keeps each of voc-retention\'s managed policies under 6,144 characters with its eu. Silver pass grant (M3b)', () => {
    // The Silver pass's Haiku line in every eu. destination Region sits in the listings policy (retention-silver-pii.ts).
    const managedQuota = 6144;
    const sizes = customResources('VocProcessingStack').flatMap(([id, resource]) => {
      const policy = ManagedPolicySchema.safeParse(resource);
      return policy.success && id.startsWith('RetentionWorker')
        ? [[id, resolvedPolicySize(policy.data.Properties.PolicyDocument)] as const] : [];
    });
    expect(sizes.map(([id]) => id).filter((id) => id.startsWith('RetentionWorkerRetentionListingsPolicy'))).toHaveLength(1);
    expect(sizes.filter(([, size]) => size >= managedQuota)).toStrictEqual([]);
  });

});
