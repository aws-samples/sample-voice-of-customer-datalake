/**
 * What the app deploys to us-east-1 when the app itself lives elsewhere, and where the Bedrock
 * model agreements go. Ported from PR #429 by @aws-bryan.
 *
 * Some accounts cannot use us-east-1 at all (a region-deny SCP). The promise to them is: leave
 * `anthropicUseCase` unset (the committed default) and deploy with `-c enableWebSearch=false`, and
 * nothing is deployed to, or references, us-east-1. These cases hold the app to that, and to the
 * two things that make it true: the model agreements follow the app's region (VocCoreStack, on every
 * deploy), and Core waits on the us-east-1 stack only when there is a form to submit.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

import { afterAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { byCodeUnit } from './utils/compare';
import { ALLOWED_FOUNDATION_MODEL_IDS, IMAGE_MODEL_ID } from './utils/model-allowlist';
import { WEB_SEARCH_MODELS, WEB_SEARCH_REGION } from './utils/web-search-models';
import { cleanupAssemblyDirs, synthApp, SYNTH_ACCOUNT, SYNTH_TIMEOUT_MS, type SynthResult } from './test-support/synth-app';

const APP_REGION = 'us-west-2';
const AGREEMENT = 'AWS::CloudFormation::CustomResource';

const USE_CASE = {
  companyName: 'Example Air',
  companyWebsite: 'https://example.com',
  intendedUsers: '0',
  industryOption: 'Technology',
  useCases: 'Testing which stacks wait on the use case submission.',
};

const ManifestSchema = z.object({
  artifacts: z.record(z.string(), z.object({
    type: z.string(),
    environment: z.string().optional(),
    dependencies: z.array(z.string()).optional(),
  })),
});
const ResourcesSchema = z.record(z.string(), z.object({ Type: z.string(), Properties: z.unknown() }).loose());
const AgreementPropsSchema = z.object({ modelId: z.string(), region: z.string(), bestEffort: z.string().optional() });

/** Each stack's target environment and the stacks it waits on. */
function stackArtifacts(result: SynthResult): Record<string, { environment?: string; dependsOn: string[] }> {
  const manifest = ManifestSchema.parse(JSON.parse(readFileSync(join(result.outdir, 'manifest.json'), 'utf8')));
  return Object.fromEntries(
    Object.entries(manifest.artifacts)
      .filter(([, artifact]) => artifact.type === 'aws:cloudformation:stack')
      .map(([name, artifact]) => [name, {
        environment: artifact.environment,
        dependsOn: (artifact.dependencies ?? []).filter((dep) => !dep.endsWith('.assets')),
      }]),
  );
}

/** The Claude agreements (not the image model's) of one stack. */
function modelAgreements(result: SynthResult, stack: string): z.infer<typeof AgreementPropsSchema>[] {
  return Object.values(ResourcesSchema.parse(result.template(stack).Resources ?? {}))
    .filter((resource) => resource.Type === AGREEMENT)
    .map((resource) => AgreementPropsSchema.parse(resource.Properties));
}

const isWebSearchModel = (modelId: string): boolean => WEB_SEARCH_MODELS.some((model) => model === modelId);

/** The Claude models' agreements: neither the image model's nor the web search surface's GPT models'. */
function claudeAgreements(result: SynthResult, stack: string): z.infer<typeof AgreementPropsSchema>[] {
  return modelAgreements(result, stack)
    .filter((agreement) => agreement.modelId !== IMAGE_MODEL_ID && !isWebSearchModel(agreement.modelId));
}

const appEnv = `aws://${SYNTH_ACCOUNT}/${APP_REGION}`;
const usEast1Env = `aws://${SYNTH_ACCOUNT}/us-east-1`;

afterAll(cleanupAssemblyDirs);

describe('the committed context submits no use case form', () => {
  it('carries no anthropicUseCase block', () => {
    const committed = z.record(z.string(), z.unknown())
      .parse(JSON.parse(readFileSync(join(__dirname, '..', 'cdk.context.json'), 'utf8')));
    expect(Object.keys(committed)).not.toContain('anthropicUseCase');
  });
});

describe('web search off and no use case form (the opt-out path)', () => {
  const result = synthApp({ enableWebSearch: false }, APP_REGION);

  it('deploys four stacks, all to the app region', () => {
    const stacks = stackArtifacts(result);
    expect(Object.keys(stacks).sort(byCodeUnit)).toStrictEqual(['VocApiStack', 'VocCoreStack', 'VocIngestionStack', 'VocProcessingStack']);
    expect(new Set(Object.values(stacks).map((s) => s.environment))).toStrictEqual(new Set([appEnv]));
  });

  it('mentions us-east-1 in no template, but for the Fable price read and the web search GPT models', () => {
    // Catches a hard-coded region in a property (an SDK call, an ARN), which
    // the stack environments above cannot see. The exceptions: with the engineering agents (on by default), the
    // Fable price resource reads the AWS Price List Query API, whose endpoint is us-east-1 (engineering-fable-price.ts
    // PRICING_REGION): a read at deploy time, nothing stored or run there; and the web reviews plugin's GPT models
    // (enabled by default, apart from this stack's AgentCore gateway), always called in WEB_SEARCH_REGION
    // (web-search-models.ts): their agreements, the mantle project's ARN and the search grant's aws:RequestedRegion.
    const FABLE_PRICE = /^EngineeringRuntimeFablePrice/;
    const WEB_SEARCH_AGREEMENT = /WebSearchModelAgreement/;
    const WEB_SEARCH_GRANTS = [`:bedrock-mantle:${WEB_SEARCH_REGION}:`, `"aws:RequestedRegion":"${WEB_SEARCH_REGION}"`];
    const resourcesOf = (stack: string): [string, unknown][] => Object.entries(z.object({
      Resources: z.record(z.string(), z.unknown()) }).loose().parse(result.template(stack)).Resources);
    const unexpected = (stack: string): string => WEB_SEARCH_GRANTS.reduce((text, grant) => text.replaceAll(grant, ''),
      JSON.stringify(resourcesOf(stack).filter(([id]) => !FABLE_PRICE.test(id) && !WEB_SEARCH_AGREEMENT.test(id))));
    expect(result.stackNames.filter((stack) => unexpected(stack).includes('us-east-1'))).toStrictEqual([]);
    expect(JSON.stringify(resourcesOf('VocProcessingStack').filter(([id]) => FABLE_PRICE.test(id)))).toContain('us-east-1');
    expect(JSON.stringify(resourcesOf('VocIngestionStack'))).toContain(WEB_SEARCH_GRANTS[0]);
  });

  it('still creates every Claude agreement, in Core, in the app region, best effort', () => {
    const agreements = claudeAgreements(result, 'VocCoreStack');
    expect(agreements.map((a) => a.modelId).sort(byCodeUnit)).toStrictEqual([...ALLOWED_FOUNDATION_MODEL_IDS].sort(byCodeUnit));
    expect(new Set(agreements.map((a) => `${a.region}/${a.bestEffort}`))).toStrictEqual(new Set([`${APP_REGION}/true`]));
  });

  it('creates the web search surface\'s GPT agreements too, in the web search region, the plugin being enabled', () => {
    const agreements = modelAgreements(result, 'VocCoreStack').filter((a) => isWebSearchModel(a.modelId));
    expect(agreements.map((a) => a.modelId)).toStrictEqual([...WEB_SEARCH_MODELS]);
    expect(new Set(agreements.map((a) => `${a.region}/${a.bestEffort}`))).toStrictEqual(
      new Set([`${WEB_SEARCH_REGION}/true`]));
  });
}, SYNTH_TIMEOUT_MS);

describe('web search on, no use case form (the default)', () => {
  const result = synthApp({}, APP_REGION);
  const stacks = stackArtifacts(result);

  it('puts only the gateway stack in us-east-1, with no use-case form or agreement in it', () => {
    expect(stacks.VocWebSearchStack?.environment).toBe(usEast1Env);
    expect(stacks.VocCoreStack?.environment).toBe(appEnv);
    // The submission and the old agreements sat under the `BedrockModelAccess` construct id.
    const resources = ResourcesSchema.parse(result.template('VocWebSearchStack').Resources ?? {});
    expect(Object.keys(resources).filter((id) => id.startsWith('BedrockModelAccess'))).toStrictEqual([]);
  });

  it('does not make Core wait on the us-east-1 stack', () => {
    // With no form, Core has nothing to wait for, and a dependency would drag
    // the us-east-1 stack into `cdk deploy VocCoreStack`.
    expect(stacks.VocCoreStack?.dependsOn).not.toContain('VocWebSearchStack');
  });
}, SYNTH_TIMEOUT_MS);

describe('a use case form to submit (a deployer passes their own block)', () => {
  // Synthesized while the suite is collected, like the cases above: a whole-app synth on a
  // loaded machine can outlast any one test's timeout.
  const submitted = stackArtifacts(synthApp({ enableWebSearch: false, anthropicUseCase: USE_CASE }, APP_REGION));
  const skipped = stackArtifacts(synthApp(
    { enableWebSearch: false, anthropicUseCase: USE_CASE, skipUseCaseSubmission: true },
    APP_REGION,
  ));

  it('makes Core, which creates the model agreements, wait for the submission', () => {
    expect(submitted.VocWebSearchStack?.environment).toBe(usEast1Env);
    expect(submitted.VocCoreStack?.dependsOn).toContain('VocWebSearchStack');
  });

  it('submits nothing, and creates no us-east-1 stack, when the submission is skipped', () => {
    expect(Object.keys(skipped)).not.toContain('VocWebSearchStack');
  });
});
