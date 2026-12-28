/**
 * BedrockModelAgreements (bedrock-access-stack.ts): the Bedrock model agreements on EVERY
 * deployment, best effort, with no flag and no opt-out. Ported from PR #429 by @aws-bryan (the
 * Claude agreements moved here from the us-east-1 VocWebSearchStack); the image agreement has been
 * here since 5.45.00.
 *
 * Pinned:
 * - one Claude agreement per allowlisted model, in the HOSTING stack's region (the app's), and the
 *   image model's in IMAGE_MODEL_REGION (us-west-2, whatever the app region);
 * - every agreement is marked best effort, so a refused or failed agreement never fails the deploy
 *   (the handler's behaviour is tested in lambda/shared/test/test_model_agreement_handler.py);
 * - one shared provider: a single agreement Lambda for all of them;
 * - with `webSearchModels` (an enabled plugin reads with them, 7.42.00), one agreement per OpenAI GPT model of the
 *   web search surface in the host region too, best effort like every other; without it, none;
 * - the image agreement and the provider keep the logical ids deployed since 5.45.00, so the image
 *   agreement keeps its ServiceToken (CloudFormation refuses to change one);
 * - (8.00.00 security) aws-marketplace:Subscribe is held by aws-marketplace:ProductId to the listings of the agreed
 *   models alone, ViewSubscriptions in a statement of its own.
 *
 * Where the app hosts it (VocCoreStack, with or without VocWebSearchStack) is pinned by
 * lib/app-region.test.ts.
 */
import { describe, expect, it } from 'vitest';
import * as cdk from 'aws-cdk-lib';
import { Template } from 'aws-cdk-lib/assertions';
import { z } from 'zod';

import { BedrockModelAgreements } from './bedrock-access-stack';
import { byCodeUnit } from '../utils/compare';
import { ALLOWED_FOUNDATION_MODEL_IDS, IMAGE_MODEL_ID, IMAGE_MODEL_REGION } from '../utils/model-allowlist';
import { marketplaceProductIdsOf } from '../utils/marketplace-product-ids';
import { WEB_SEARCH_MODELS, WEB_SEARCH_REGION } from '../utils/web-search-models';

/** `cdk.CustomResource` renders as this type. */
const AGREEMENT = 'AWS::CloudFormation::CustomResource';
const HOST_REGION = 'eu-west-1';

const AgreementSchema = z.object({
  Properties: z.object({
    ServiceToken: z.unknown(), modelId: z.string(), region: z.string(), bestEffort: z.string().optional(),
    retry: z.string().optional(),
  }),
});
const InlineFunctionSchema = z.object({ Properties: z.object({ Code: z.object({ ZipFile: z.string() }) }) });

function agreementsOf(template: Template): z.infer<typeof AgreementSchema>['Properties'][] {
  return Object.values(template.findResources(AGREEMENT)).map((resource) => AgreementSchema.parse(resource).Properties);
}

/** The agreements alone in a stack of another region than the image model's, under the app's id. */
function agreementsTemplate(retry?: string, webSearchModels?: boolean): Template {
  const app = new cdk.App({ context: { 'aws:cdk:bundling-stacks': [] } });
  const stack = new cdk.Stack(app, 'Host', { env: { account: '111111111111', region: HOST_REGION } });
  BedrockModelAgreements.addTo(stack, 'ImageModelAccess', { retry, webSearchModels });
  return Template.fromStack(stack);
}

const StatementSchema = z.looseObject({
  Action: z.union([z.string(), z.array(z.string())]), Resource: z.unknown(), Condition: z.unknown().optional(),
});
const PolicySchema = z.object({ Properties: z.object({ PolicyDocument: z.object({ Statement: z.array(StatementSchema) }) }) });

/** Every statement naming an aws-marketplace action, in every policy of `template`. */
function marketplaceStatements(template: Template): z.infer<typeof StatementSchema>[] {
  return Object.values(template.findResources('AWS::IAM::Policy'))
    .flatMap((policy) => PolicySchema.parse(policy).Properties.PolicyDocument.Statement)
    .filter((statement) => [statement.Action].flat().some((action) => action.startsWith('aws-marketplace:')));
}

/** The Marketplace statements a role that subscribes to `modelIds` alone holds. */
function heldTo(modelIds: readonly string[]): z.infer<typeof StatementSchema>[] {
  return [
    { Action: 'aws-marketplace:ViewSubscriptions', Effect: 'Allow', Resource: '*' },
    {
      Action: 'aws-marketplace:Subscribe', Effect: 'Allow', Resource: '*',
      Condition: { 'ForAnyValue:StringEquals': { 'aws-marketplace:ProductId': marketplaceProductIdsOf(modelIds) } },
    },
  ];
}

const isWebSearchModel = (modelId: string): boolean => WEB_SEARCH_MODELS.some((model) => model === modelId);

describe('BedrockModelAgreements construct', () => {
  const template = agreementsTemplate();
  const agreements = agreementsOf(template);

  it('requests every allowlisted Claude model in the host region and the image model in its own', () => {
    const claude = agreements.filter((a) => a.modelId !== IMAGE_MODEL_ID);
    expect(claude.map((a) => a.modelId).sort(byCodeUnit)).toStrictEqual([...ALLOWED_FOUNDATION_MODEL_IDS].sort(byCodeUnit));
    expect(new Set(claude.map((a) => a.region))).toStrictEqual(new Set([HOST_REGION]));
    expect(agreements.filter((a) => a.modelId === IMAGE_MODEL_ID).map((a) => a.region)).toStrictEqual([IMAGE_MODEL_REGION]);
    expect(IMAGE_MODEL_REGION).toBe('us-west-2');
  });

  it('marks every agreement best effort', () => {
    expect(agreements).toHaveLength(ALLOWED_FOUNDATION_MODEL_IDS.length + 1);
    expect(agreements.filter((a) => a.bestEffort !== 'true')).toStrictEqual([]);
  });

  it('shares ONE agreement Lambda, whose handler turns any failure into UNAVAILABLE when best effort', () => {
    const inline = Object.values(template.findResources('AWS::Lambda::Function'))
      .map((fn) => InlineFunctionSchema.safeParse(fn))
      .flatMap((parsed) => (parsed.success ? [parsed.data.Properties.Code.ZipFile] : []));
    expect(inline).toHaveLength(1);
    const code = inline[0] ?? '';
    expect(code).toContain("properties.get('bestEffort', '')");
    expect(code).toContain('return _unavailable(model_id, code)');
  });

  it('keeps the image agreement and the provider under the logical ids deployed since 5.45.00', () => {
    const strip = (ids: string[]): string[] => ids.map((id) => id.replace(/[0-9A-F]{8}$/, ''));
    expect(strip(Object.keys(template.findResources('AWS::Lambda::Function'))))
      .toStrictEqual(['ImageModelAccessModelAgreementLambda', 'ImageModelAccessModelAgreementProviderframeworkonEvent']);
    expect(strip(Object.keys(template.findResources(AGREEMENT)))).toContain('ImageModelAccessImageModelAgreement');
  });

  it('may accept agreements and subscribe, and nothing else of Bedrock', () => {
    const json = JSON.stringify(template.findResources('AWS::IAM::Policy'));
    for (const action of [
      'bedrock:ListFoundationModelAgreementOffers', 'bedrock:CreateFoundationModelAgreement',
      'bedrock:GetFoundationModelAvailability', 'aws-marketplace:Subscribe', 'aws-marketplace:ViewSubscriptions',
    ]) expect(json).toContain(action);
    expect(json).not.toMatch(/bedrock:Invoke/);
  });
});

describe('retrying the agreements (-c modelAgreementRetry)', () => {
  it('sends no retry property without the option, so the properties never change', () => {
    expect(agreementsOf(agreementsTemplate()).every((agreement) => agreement.retry === undefined)).toBe(true);
  });

  it('stamps the token on every agreement, so a new value makes CloudFormation send an Update', () => {
    expect(agreementsOf(agreementsTemplate('2026-11-01')).map((agreement) => agreement.retry))
      .toStrictEqual(Array(ALLOWED_FOUNDATION_MODEL_IDS.length + 1).fill('2026-11-01'));
  });
});

describe('the web search surface\'s OpenAI GPT models (webSearchModels)', () => {
  it('requests each one in the web search region, wherever the host is, best effort, beside the others', () => {
    const agreements = agreementsOf(agreementsTemplate(undefined, true));
    const gpt = agreements.filter((a) => isWebSearchModel(a.modelId));
    expect(gpt.map((a) => a.modelId)).toStrictEqual([...WEB_SEARCH_MODELS]);
    expect(gpt.map((a) => [a.region, a.bestEffort])).toStrictEqual(WEB_SEARCH_MODELS.map(() => [WEB_SEARCH_REGION, 'true']));
    expect(agreements).toHaveLength(ALLOWED_FOUNDATION_MODEL_IDS.length + 1 + WEB_SEARCH_MODELS.length);
  });

  it('retries them with the others', () => {
    const gpt = agreementsOf(agreementsTemplate('2026-11-15', true)).filter((a) => isWebSearchModel(a.modelId));
    expect(gpt.map((a) => a.retry)).toStrictEqual(WEB_SEARCH_MODELS.map(() => '2026-11-15'));
  });

  it('the control: none without an enabled plugin that reads with them', () => {
    expect(agreementsOf(agreementsTemplate()).filter((a) => isWebSearchModel(a.modelId))).toStrictEqual([]);
    expect(agreementsOf(agreementsTemplate(undefined, false)).filter((a) => isWebSearchModel(a.modelId))).toStrictEqual([]);
  });
});

describe('the Marketplace subscription it may make (8.00.00 security)', () => {
  it('holds Subscribe to the image model\'s and every allowlisted Claude model\'s listing', () => {
    expect(marketplaceStatements(agreementsTemplate()))
      .toStrictEqual(heldTo([IMAGE_MODEL_ID, ...ALLOWED_FOUNDATION_MODEL_IDS]));
  });

  it('adds the web search models\' listings only while they are agreed', () => {
    expect(marketplaceStatements(agreementsTemplate(undefined, true)))
      .toStrictEqual(heldTo([IMAGE_MODEL_ID, ...ALLOWED_FOUNDATION_MODEL_IDS, ...WEB_SEARCH_MODELS]));
  });

  it('names one product id per agreed model, none twice', () => {
    const ids = marketplaceProductIdsOf([IMAGE_MODEL_ID, ...ALLOWED_FOUNDATION_MODEL_IDS, ...WEB_SEARCH_MODELS]);
    expect(ids).toHaveLength(1 + ALLOWED_FOUNDATION_MODEL_IDS.length + WEB_SEARCH_MODELS.length);
  });
});
