/**
 * (7.616.00) The models checked under `aws_review` (engineering-fable-retention.ts AWS_REVIEW_CHECKED) held to every
 * model the deployment can invoke on Bedrock. Under that mode Bedrock invokes only models that support it, account-wide
 * in the region, so a model added to an allowlist and never checked could stop working once a deployment with the
 * retention resource sets it. The resource exists only under the global inference scope (none under
 * `-c inferenceScope=eu`: engineering-fable-retention.test.ts), so the global scope is the one read here.
 *
 * Two layers: the model lists themselves (every value a flag can take, which one synth does not), and every Bedrock
 * grant of a whole-app synth with every feature on and the hard delete built, read from its resources (a grant added
 * later that is not built from the lists is caught too). Every model must be in one of AWS_REVIEW_CHECKED's checks or in
 * AWS_REVIEW_NOT_CHECKED, never both; AWS_REVIEW_NOT_CHECKED's keys are pinned here, so growing it is a visible edit of
 * this file. And the synth-time warning (warnAwsReviewUnchecked) for each feature that grants a model never checked.
 */
import { readFileSync } from 'node:fs';
import path from 'node:path';

import * as cdk from 'aws-cdk-lib';
import { Annotations, Match, Template } from 'aws-cdk-lib/assertions';
import * as logs from 'aws-cdk-lib/aws-logs';
import { afterAll, describe, expect, it, vi } from 'vitest';
import { z } from 'zod';

import { ALL_FEATURES_CONTEXT } from '../test-support/all-features-context';
import { renderCfnString } from '../test-support/cfn-render';
import { actionCovers } from '../test-support/iam-action-match';
import {
  cleanupAssemblyDirs, diagnostics, HARD_DELETE_BUILD, synthApp, SYNTH_REGION, SYNTH_TIMEOUT_MS, type SynthResult,
} from '../test-support/synth-app';
import {
  AGENT_ONLY_MODEL_IDS, ALLOWED_MODEL_IDS, DEFAULT_PRICED_AGENT_MODEL_IDS, EMBEDDING_MODEL_ID, IMAGE_MODEL_ID,
} from '../utils/model-allowlist';
import { LOG_RETENTION } from '../utils/log-retention';
import { VOICE_MODEL_IDS } from '../utils/voice-personas';
import { MANTLE_INFERENCE_ACTION, WEB_SEARCH_MODELS } from '../utils/web-search-models';
import {
  AWS_REVIEW_CHECKED, AWS_REVIEW_NOT_CHECKED, FABLE_RETENTION_TYPE, warnAwsReviewUnchecked,
} from './engineering-fable-retention';
import { AGENT_ROLES } from './engineering-runtime';

/** A model a deployment can invoke, and what grants it. */
interface Granted {
  readonly id: string;
  readonly where: string;
}

/** What a synth gives the reader: its stacks and each one's template. */
type Assembly = Pick<SynthResult, 'stackNames' | 'template'>;

const REPO = path.join(__dirname, '..', '..', '..');
/** The three places that say which models were checked, each read whole. */
const DOCS = ['docs/deployment.md', 'docs/autonomous-engineering.md', 'TENETS.md'];
/** The models AWS_REVIEW_NOT_CHECKED names, pinned: a model leaves it only by a check, and joins it only by an edit here. */
const NOT_CHECKED_KEYS = ['amazon.nova-2-5-sonic', 'amazon.nova-2-sonic-v1:0', 'openai.gpt-5.4', 'openai.gpt-5.5',
  'openai.gpt-5.6-luna', 'openai.gpt-5.6-sol', 'openai.gpt-5.6-terra'];
/**
 * The Bedrock actions that run a model: each one's resources must name the models it may run (Converse and
 * ConverseStream are authorised as InvokeModel and InvokeModelWithResponseStream, but are read too, should a grant
 * name them). An agent's, a flow's or a knowledge base's resource names no model, so a grant of one fails, by design:
 * this test would have to learn which models it runs first.
 */
const MODEL_ACTIONS = ['bedrock:InvokeModel', 'bedrock:InvokeModelWithResponseStream',
  'bedrock:InvokeModelWithBidirectionalStream', 'bedrock:Converse', 'bedrock:ConverseStream',
  'bedrock:CreateModelInvocationJob', 'bedrock:StartAsyncInvoke', 'bedrock:RetrieveAndGenerate',
  'bedrock:RetrieveAndGenerateStream', 'bedrock:InvokeAgent', 'bedrock:InvokeInlineAgent', 'bedrock:InvokeFlow',
  'bedrock:Rerank', 'bedrock:CreateEvaluationJob', 'bedrock:CreateModelCustomizationJob', 'bedrock:OptimizePrompt'];
/** A model's segment in a Bedrock ARN: a foundation model or an inference profile. */
const MODEL_ARN = /:(?:foundation-model|inference-profile)\/(.+)$/;
/** An AWS managed policy's name in a role's ManagedPolicyArns (`arn:<partition>:iam::aws:policy/<name>`, rendered). */
const AWS_MANAGED = /:iam::aws:policy\/(.+)$/;

/** A model id without its cross-region profile prefix, so a profile and its foundation model compare equal: the same
 *  prefixes as engineering-fable-retention.ts `foundationOf`, the warning's (kept apart: a shared helper is a
 *  follow-up). */
function foundation(id: string): string {
  return id.replace(/^(?:global|us|eu|apac)\./, '');
}

const CHECKED = new Set(AWS_REVIEW_CHECKED.flatMap((check) => check.models.map(foundation)));
const NOT_CHECKED = new Set(Object.keys(AWS_REVIEW_NOT_CHECKED).map(foundation));

/** What a model in neither list must do, in the failure message: a check of its own, every field filled. */
function whatToDo({ id, where }: Granted): string {
  return `${id} (granted by ${where}) was never checked under aws_review (AWS_REVIEW_CHECKED, `
    + 'lib/stacks/engineering-fable-retention.ts): under that mode Bedrock invokes only models that support it, '
    + 'account-wide in the region. Check it before it ships: in a test account and region whose Bedrock data retention '
    + 'reads aws_review, invoke it once; when it answers, add a check of its own to AWS_REVIEW_CHECKED, every field '
    + 'filled: date (the day, YYYY-MM-DD), region (where it ran), models (its id as granted, '
    + `${id}), and above it a comment saying how (what was invoked and what it answered); and the date and region to `
    + 'docs/deployment.md, docs/autonomous-engineering.md and TENETS.md';
}

/** Every granted model in neither list, each with what to do. */
function unlisted(granted: readonly Granted[]): string[] {
  return granted.filter(({ id }) => !CHECKED.has(foundation(id)) && !NOT_CHECKED.has(foundation(id))).map(whatToDo);
}

/**
 * The Bedrock actions the app grants that run no model (read from the all-features synth's templates), each with why:
 * any other `bedrock:` action, and any other action of a `bedrock-*` service, fails as one this test has not reviewed.
 * bedrock-mantle's CreateInference is read apart (the web search models).
 */
const REVIEWED_NO_MODEL: Readonly<Record<string, string>> = {
  'bedrock:CreateFoundationModelAgreement': 'accepts a model\'s agreement',
  'bedrock:GetAccountDataRetention': 'reads the account\'s data retention mode',
  'bedrock:GetFoundationModelAvailability': 'reads a model\'s agreement availability',
  'bedrock:ListFoundationModelAgreementOffers': 'lists a model\'s agreement offers',
  'bedrock:PutAccountDataRetention': 'sets the data retention mode (the retention resource\'s own role)',
  'bedrock:PutUseCaseForModelAccess': 'submits the model access use case form',
  'bedrock-websearch:InvokeSearch': 'a web search: pages back, no model the deployment names',
  'bedrock-websearch:InvokeFetch': 'a page fetch',
  'bedrock-agentcore:ConnectBrowserAutomationStream': 'a managed browser\'s automation stream',
  'bedrock-agentcore:SaveBrowserSessionProfile': 'a managed browser\'s profile',
  'bedrock-agentcore:StartBrowserSession': 'a managed browser session',
  'bedrock-agentcore:StopBrowserSession': 'a managed browser session',
  'bedrock-agentcore:InvokeAgentRuntimeWithWebSocketStream': 'the app\'s own AgentCore runtime (its role\'s model '
    + 'grants are read here like any role\'s)',
  'bedrock-agentcore:StopRuntimeSession': 'stops an AgentCore runtime session',
  'bedrock-agentcore:InvokeGateway': 'an AgentCore gateway\'s tools (the app\'s own Lambdas, read here)',
  'bedrock-agentcore:UpdateGatewayTarget': 'an AgentCore gateway target\'s settings',
  'bedrock-agentcore:InvokeWebSearch': 'AgentCore web search: pages back, no model the deployment names',
};
const REVIEWED_LOWER = new Set(Object.keys(REVIEWED_NO_MODEL).map((action) => action.toLowerCase()));

/** Why one action pattern of an Allow cannot be read, or undefined: a Bedrock action (any `bedrock` service) is read
 *  only as one that runs a model, bedrock-mantle's CreateInference, or a reviewed one that runs none. */
function unreviewedAction(pattern: string): string | undefined {
  const service = pattern.split(':', 1)[0]?.toLowerCase() ?? '';
  if (!service.startsWith('bedrock') || MODEL_ACTIONS.some((action) => actionCovers(pattern, action))) return undefined;
  if (pattern === MANTLE_INFERENCE_ACTION || REVIEWED_LOWER.has(pattern.toLowerCase())) return undefined;
  return `${pattern} is a Bedrock action this test has not reviewed: add it to MODEL_ACTIONS if it runs a model, else `
    + 'to REVIEWED_NO_MODEL with why';
}

const StatementSchema = z.looseObject({
  Effect: z.string().optional(), Action: z.unknown().optional(), NotAction: z.unknown().optional(),
  Resource: z.unknown().optional(), NotResource: z.unknown().optional(),
});
const DocumentSchema = z.looseObject({ Statement: z.array(StatementSchema) });
const TemplateSchema = z.looseObject({
  Resources: z.record(z.string(), z.looseObject({ Type: z.string(), Properties: z.unknown().optional() })),
});
const PolicyPropertiesSchema = z.looseObject({ PolicyDocument: DocumentSchema });
const RolePropertiesSchema = z.looseObject({
  Policies: z.array(z.looseObject({ PolicyDocument: DocumentSchema })).optional(),
  ManagedPolicyArns: z.array(z.unknown()).optional(),
});
type Statement = z.infer<typeof StatementSchema>;

/** Every policy statement of every stack, with where it is: inline role policies, attached and managed policies. */
function statementsOf(result: Assembly): { where: string; statement: Statement }[] {
  return result.stackNames.flatMap((stack) => Object.entries(TemplateSchema.parse(result.template(stack)).Resources)
    .flatMap(([id, resource]) => {
      const where = `${stack}/${id}`;
      if (resource.Type === 'AWS::IAM::Role') {
        return (RolePropertiesSchema.parse(resource.Properties ?? {}).Policies ?? [])
          .flatMap((policy) => policy.PolicyDocument.Statement.map((statement) => ({ where, statement })));
      }
      if (!['AWS::IAM::Policy', 'AWS::IAM::ManagedPolicy', 'AWS::IAM::RolePolicy'].includes(resource.Type)) return [];
      return PolicyPropertiesSchema.parse(resource.Properties).PolicyDocument.Statement
        .map((statement) => ({ where, statement }));
    }));
}

/** A statement field (`Action`, `Resource`) as a list of rendered strings. */
function strings(value: unknown): string[] {
  return (value === undefined ? [] : [value].flat()).map(renderCfnString);
}

/** The models one Allow statement that runs a model names, or why it cannot be read as a list of models. */
function modelsOf(where: string, statement: Statement): { granted: Granted[]; unreadable: string[] } {
  if (statement.NotResource !== undefined || statement.Resource === undefined) {
    return { granted: [], unreadable: [`${where}: a grant that runs a model on NotResource, or on no Resource, may run any model`] };
  }
  const granted: Granted[] = [];
  const unreadable: string[] = [];
  for (const resource of strings(statement.Resource)) {
    const id = MODEL_ARN.exec(resource)?.[1];
    if (id === undefined || id.includes('*') || id.includes('?')) {
      unreadable.push(`${where}: ${resource} names no one model, so it cannot be checked under aws_review`);
    } else {
      granted.push({ id, where });
    }
  }
  return { granted, unreadable };
}

/**
 * Every AWS managed policy a role holds, each a finding: it may grant a model this test cannot see. No role of the
 * all-features synth holds one (the app's Lambdas log through their own grants, lib/utils/lambda-log-grants.ts), so
 * none is allowed; one added later that grants no Bedrock action (read in IAM's policy reference) gets a list here.
 */
function unknownManagedPolicies(result: Assembly): string[] {
  return result.stackNames.flatMap((stack) => Object.entries(TemplateSchema.parse(result.template(stack)).Resources)
    .filter(([, resource]) => resource.Type === 'AWS::IAM::Role')
    .flatMap(([id, resource]) => (RolePropertiesSchema.parse(resource.Properties ?? {}).ManagedPolicyArns ?? [])
      .map(renderCfnString).flatMap((arn) => {
        const name = AWS_MANAGED.exec(arn)?.[1];
        return name === undefined ? []
          : [`${stack}/${id}: the AWS managed policy ${name} may grant models this test cannot see`];
      })));
}

/**
 * Every model the synth's Allow statements let a role run, read from their resources, and every grant that cannot be
 * read as a list of models (a resource that names no model or a wildcard one, NotResource or no Resource, an Allow with
 * NotAction, an Action that is not a plain string, a Bedrock action not reviewed, an AWS managed policy):
 * those fail. A Deny is skipped (it grants nothing); an Allow is a statement with no Effect too.
 */
function grantedBySynth(result: Assembly): { granted: Granted[]; unreadable: string[] } {
  const granted: Granted[] = [];
  const unreadable: string[] = unknownManagedPolicies(result);
  for (const { where, statement } of statementsOf(result)) {
    if ((statement.Effect ?? 'Allow') !== 'Allow') continue;
    if (statement.NotAction !== undefined) {
      unreadable.push(`${where}: an Allow with NotAction may run any model`);
      continue;
    }
    const raw = statement.Action === undefined ? [] : [statement.Action].flat();
    if (raw.some((action) => typeof action !== 'string')) {
      unreadable.push(`${where}: an Action that is not a plain string (a CloudFormation function) cannot be read`);
      continue;
    }
    const actions = strings(statement.Action);
    unreadable.push(...actions.flatMap((pattern) => unreviewedAction(pattern) ?? []).map((why) => `${where}: ${why}`));
    if (actions.some((pattern) => actionCovers(pattern, MANTLE_INFERENCE_ACTION))) {
      // The grant is the account's default project and names no model: the web search surface's allowlist is
      // enforced in code (lambda/shared/model_config.py WEB_SEARCH_MODELS, held to WEB_SEARCH_MODELS by
      // ingestion-web-search.test.ts), so this layer is only as strong as that code's model pin.
      granted.push(...WEB_SEARCH_MODELS.map((id) => ({ id, where: `${where} (${MANTLE_INFERENCE_ACTION})` })));
    }
    if (!actions.some((pattern) => MODEL_ACTIONS.some((action) => actionCovers(pattern, action)))) continue;
    const found = modelsOf(where, statement);
    granted.push(...found.granted);
    unreadable.push(...found.unreadable);
  }
  return { granted, unreadable };
}

/** The models the lists can grant under the global scope: every value each one takes. */
function grantedByLists(): Granted[] {
  return [
    ...ALLOWED_MODEL_IDS.map((id) => ({ id, where: 'model-allowlist.ts ALLOWED_MODEL_IDS' })),
    // (every agents-only model, which -c engineeringModelPrices can grant: not only the ones priced by default)
    ...AGENT_ONLY_MODEL_IDS.map((id) => ({ id, where: 'model-allowlist.ts AGENT_ONLY_MODEL_IDS' })),
    { id: IMAGE_MODEL_ID, where: 'model-allowlist.ts IMAGE_MODEL_ID' },
    { id: EMBEDDING_MODEL_ID, where: 'model-allowlist.ts EMBEDDING_MODEL_ID' },
    ...VOICE_MODEL_IDS.map((id) => ({ id, where: 'voice-personas.ts VOICE_MODEL_IDS (-c voiceModelId)' })),
    ...WEB_SEARCH_MODELS.map((id) => ({ id, where: 'web-search-models.ts WEB_SEARCH_MODELS (bedrock-mantle)' })),
  ];
}

/** A one-stack assembly of `resources`, for the reader's own cases. */
function fakeAssembly(resources: Record<string, { Type: string; Properties: unknown }>): Assembly {
  return { stackNames: ['Fake'], template: () => ({ Resources: resources }) };
}

/** A policy resource of `type` holding `statements`. */
function policy(type: string, ...statements: Record<string, unknown>[]): { Type: string; Properties: unknown } {
  return { Type: type, Properties: { PolicyDocument: { Statement: statements } } };
}

const MODEL = (id: string): string => `arn:aws:bedrock:us-east-1::foundation-model/${id}`;

describe('the models checked under aws_review', () => {
  it('name each model once: in a check or in AWS_REVIEW_NOT_CHECKED, never both, never twice', () => {
    const both = [...CHECKED].filter((id) => NOT_CHECKED.has(id));
    expect(both, 'a model is either checked under aws_review or not: take it out of AWS_REVIEW_NOT_CHECKED once '
      + 'checked').toStrictEqual([]);
    expect(AWS_REVIEW_CHECKED.flatMap((check) => check.models).length, 'a model is checked twice').toBe(CHECKED.size);
  });

  it('keep AWS_REVIEW_NOT_CHECKED to the models it names today: it only shrinks, by a check', () => {
    expect(Object.keys(AWS_REVIEW_NOT_CHECKED).sort((a, b) => a.localeCompare(b)), 'a model checked leaves '
      + 'AWS_REVIEW_NOT_CHECKED and NOT_CHECKED_KEYS here; none joins them').toStrictEqual(NOT_CHECKED_KEYS);
  });

  it('say for each check when and where it ran, and its models', () => {
    const bad = AWS_REVIEW_CHECKED.filter((check) => !/^\d{4}-\d{2}-\d{2}$/.test(check.date)
      || !/^[a-z]{2}-[a-z]+-\d$/.test(check.region) || check.models.length === 0);
    expect(bad, 'each check: date YYYY-MM-DD, region, its models (and how, in the comment above it)').toStrictEqual([]);
  });

  it('say why each other model was not, the web search models naming bedrock-mantle', () => {
    const missing = Object.entries(AWS_REVIEW_NOT_CHECKED)
      .filter(([, why]) => !why.includes('not checked live under aws_review')).map(([id]) => id);
    expect(missing, 'a model not checked says "not checked live under aws_review"').toStrictEqual([]);
    const mantle = WEB_SEARCH_MODELS.filter((id) => !(AWS_REVIEW_NOT_CHECKED[id] ?? '').includes('bedrock-mantle'));
    expect(mantle, 'whether aws_review applies to bedrock-mantle is unknown: say so').toStrictEqual([]);
  });

  it('hold every model the lists can grant (every value of each flag, every agents-only model)', () => {
    expect(unlisted(grantedByLists())).toStrictEqual([]);
  });

  it('are said in the docs: each check\'s region and date, the models not checked, the ways out as the warning says '
    + 'them, never 7.614.00\'s claim', () => {
    const wrong = DOCS.flatMap((file) => {
      const text = readFileSync(path.join(REPO, file), 'utf-8').replace(/\s+/g, ' ').replaceAll('`', '');
      const said = [...AWS_REVIEW_CHECKED.map((check) => `checked in ${check.region} on ${check.date}`),
        'AWS_REVIEW_NOT_CHECKED', 'Nova Sonic', 'GPT models',
        'which, with AWS_REVIEW_NOT_CHECKED, a test holds to every model the deployment grants',
        'voc:awsReviewUnchecked:region', 'pluginStatus.web_reviews false in cdk.context.json',
        'drop them from -c customModels', 'switched on or off, the synth warns',
        '-c engineeringFableRetention=false only stops this deployment setting the mode',
        'by another deployment or application) keeps it, and its unchecked models may be refused there',
        'only where this deployment set it', 'FableRetentionPut output true',
        'never where the account\'s owner chose aws_review',
        'Fable then stops for every deployment there (one whose record still says aws_review has its Fable calls '
          + 'refused by Bedrock until it re-reads, then refuses Fable by name)',
        'whether it takes inherit is not checked yet: a refusal leaves aws_review',
        'keep -c engineeringFableRetention=false on every later deploy (switched on, the next deploy puts aws_review '
          + 'again)',
        'The mode it had is inherit or default',
        'Data retention in ‹region›: {…}', 'its name contains FableRetentionLambdaLogs', 'kept one month',
        'FableRetentionModeFound shows it only until a later deploy runs the resource again',
        'which of the two to put is the owner\'s choice', 'Put it with Bedrock\'s PutAccountDataRetention (',
        'then re-read with the switch off: your usual full deploy (npm run deploy:infra with the same -c flags, not '
          + 'CDK_DEPLOY_CHANGED=1) with a new -c modelAgreementRetry=<value> and -c engineeringFableRetention=false'];
      return [...said.filter((phrase) => !text.includes(phrase)).map((phrase) => `${file}: says no "${phrase}"`),
        ...(text.includes('this deployment\'s were checked on 2026-12-18 (all answered)')
          ? [`${file}: still says 7.614.00's "this deployment's were checked on 2026-12-18 (all answered)"`] : []),
        // (a model not checked may be refused, not surely: nobody knows which)
        ...(text.includes('stay refused there') ? [`${file}: says unchecked models "stay refused there"`] : [])];
    });
    expect(wrong, `docs/deployment.md, docs/autonomous-engineering.md and TENETS.md each say every check's region and `
      + 'date and the models not checked').toStrictEqual([]);
  });
});

describe('the grants reader', () => {
  const read = (resources: Record<string, { Type: string; Properties: unknown }>) => grantedBySynth(fakeAssembly(resources));

  it('reads an inline role policy, an attached and a managed policy, and a role policy, each by its resources', () => {
    const invoke = (id: string) => ({ Effect: 'Allow', Action: 'bedrock:InvokeModel', Resource: MODEL(id) });
    const found = read({
      Inline: { Type: 'AWS::IAM::Role', Properties: { Policies: [{ PolicyDocument: { Statement: [invoke('a.inline')] } }] } },
      Attached: policy('AWS::IAM::Policy', invoke('a.attached')),
      Managed: policy('AWS::IAM::ManagedPolicy', invoke('a.managed')),
      RolePolicy: policy('AWS::IAM::RolePolicy', invoke('a.rolepolicy')),
    });
    expect(found).toStrictEqual({ unreadable: [], granted: [{ id: 'a.inline', where: 'Fake/Inline' },
      { id: 'a.attached', where: 'Fake/Attached' }, { id: 'a.managed', where: 'Fake/Managed' },
      { id: 'a.rolepolicy', where: 'Fake/RolePolicy' }] });
  });

  it('reads actions as IAM does (any case, wildcards), every action that runs a model, an Allow with no Effect, and '
    + 'skips a Deny', () => {
    const found = read({ P: policy('AWS::IAM::Policy',
      { Effect: 'Allow', Action: 'BEDROCK:invokemodel', Resource: MODEL('a.case') },
      { Effect: 'Allow', Action: 'bedrock:Invoke?odel*', Resource: MODEL('a.glob') },
      { Effect: 'Allow', Action: ['bedrock:StartAsyncInvoke'], Resource: MODEL('a.async') },
      { Effect: 'Allow', Action: 'bedrock:CreateModelInvocationJob', Resource: MODEL('a.batch') },
      { Effect: 'Allow', Action: 'bedrock:InvokeModelWithBidirectionalStream', Resource: MODEL('a.bidi') },
      { Action: 'bedrock:InvokeModel', Resource: MODEL('a.noeffect') },
      { Effect: 'Allow', Action: 'bedrock:Rerank', Resource: MODEL('a.rerank') },
      { Effect: 'Allow', Action: 'bedrock:CreateEvaluationJob', Resource: MODEL('a.evaluation') },
      { Effect: 'Allow', Action: 'bedrock:CreateModelCustomizationJob', Resource: MODEL('a.customization') },
      { Effect: 'Allow', Action: 'bedrock:OptimizePrompt', Resource: MODEL('a.optimize') },
      { Effect: 'Allow', Action: 'bedrock:Converse', Resource: MODEL('a.converse') },
      { Effect: 'Allow', Action: 'bedrock:ConverseStream', Resource: MODEL('a.conversestream') },
      { Effect: 'Allow', Action: 'bedrock:RetrieveAndGenerate', Resource: MODEL('a.rag') },
      { Effect: 'Allow', Action: 'bedrock:RetrieveAndGenerateStream', Resource: MODEL('a.ragstream') },
      { Effect: 'Allow', Action: 'bedrock:InvokeAgent', Resource: MODEL('a.agent') },
      { Effect: 'Allow', Action: 'bedrock:InvokeInlineAgent', Resource: MODEL('a.inlineagent') },
      { Effect: 'Allow', Action: 'bedrock:InvokeFlow', Resource: MODEL('a.flow') },
      { Effect: 'Deny', Action: 'bedrock:InvokeModel', Resource: MODEL('a.denied') },
      { Effect: 'Allow', Action: 'bedrock:GetFoundationModelAvailability', Resource: MODEL('a.read') },
      { Effect: 'Allow', Action: ['bedrock-agentcore:InvokeGateway', 'bedrock-websearch:InvokeSearch'], Resource: '*' }) });
    expect(found).toStrictEqual({ unreadable: [], granted: ['a.case', 'a.glob', 'a.async', 'a.batch', 'a.bidi',
      'a.noeffect', 'a.rerank', 'a.evaluation', 'a.customization', 'a.optimize', 'a.converse', 'a.conversestream',
      'a.rag', 'a.ragstream', 'a.agent', 'a.inlineagent', 'a.flow'].map((id) => ({ id, where: 'Fake/P' })) });
  });

  it('refuses what it cannot read as a list of models, each with its reason', () => {
    const found = read({
      P: policy('AWS::IAM::Policy',
        { Effect: 'Allow', Action: 'bedrock:InvokeModel', Resource: MODEL('*') },
        { Effect: 'Allow', Action: 'bedrock:InvokeModel', Resource: MODEL('a.model-v?') },
        { Effect: 'Allow', NotAction: 's3:*', Resource: '*' },
        { Effect: 'Allow', Action: 'bedrock:InvokeModel', NotResource: MODEL('a.other') },
        { Effect: 'Allow', Action: 'bedrock:InvokeModel' },
        { Effect: 'Allow', Action: 'bedrock:InvokeAgent', Resource: 'arn:aws:bedrock:us-east-1:1:agent-alias/A/B' },
        { Effect: 'Allow', Action: 'bedrock-mantle:CreateProject', Resource: '*' },
        { Effect: 'Allow', Action: 'bedrock:GetFoundationModel', Resource: '*' },
        { Effect: 'Allow', Action: 'bedrock-agentcore:*', Resource: '*' },
        { Effect: 'Allow', Action: 'bedrock-agent:Retrieve', Resource: '*' },
        { Effect: 'Allow', Action: [{ 'Fn::If': ['C', 'bedrock:InvokeModel', 's3:GetObject'] }], Resource: '*' }),
      R: { Type: 'AWS::IAM::Role', Properties: { ManagedPolicyArns: [
        { 'Fn::Join': ['', ['arn:', { Ref: 'AWS::Partition' }, ':iam::aws:policy/AmazonBedrockFullAccess']] },
        { 'Fn::Join': ['', ['arn:', { Ref: 'AWS::Partition' }, ':iam::aws:policy/service-role/AWSLambdaBasicExecutionRole']] }] } },
    });
    expect([found.granted, found.unreadable]).toStrictEqual([[], [
      'Fake/R: the AWS managed policy AmazonBedrockFullAccess may grant models this test cannot see',
      'Fake/R: the AWS managed policy service-role/AWSLambdaBasicExecutionRole may grant models this test cannot see',
      `Fake/P: ${MODEL('*')} names no one model, so it cannot be checked under aws_review`,
      `Fake/P: ${MODEL('a.model-v?')} names no one model, so it cannot be checked under aws_review`,
      'Fake/P: an Allow with NotAction may run any model',
      'Fake/P: a grant that runs a model on NotResource, or on no Resource, may run any model',
      'Fake/P: a grant that runs a model on NotResource, or on no Resource, may run any model',
      'Fake/P: arn:aws:bedrock:us-east-1:1:agent-alias/A/B names no one model, so it cannot be checked under aws_review',
      ...['bedrock-mantle:CreateProject', 'bedrock:GetFoundationModel', 'bedrock-agentcore:*', 'bedrock-agent:Retrieve']
        .map((action) => `Fake/P: ${action} is a Bedrock action this test has not reviewed: add it to MODEL_ACTIONS if `
          + 'it runs a model, else to REVIEWED_NO_MODEL with why'),
      'Fake/P: an Action that is not a plain string (a CloudFormation function) cannot be read']]);
  });

  it('reads bedrock-mantle\'s inference as the web search models', () => {
    const found = read({ P: policy('AWS::IAM::Policy',
      { Effect: 'Allow', Action: MANTLE_INFERENCE_ACTION, Resource: 'arn:aws:bedrock-mantle:us-east-1:1:project/default' }) });
    expect(found.granted.map(({ id }) => id)).toStrictEqual([...WEB_SEARCH_MODELS]);
  });
});

/** The region of the one check, where a stack gets no region warning. */
const CHECKED_REGION = 'us-west-2';

/** A stack of an app with `context`, in `region` (the checked one by default; `cdk.Aws.REGION`: a token), holding one
 *  resource (a template has one). */
function stackWith(context: Record<string, unknown>, region = CHECKED_REGION): cdk.Stack {
  const stack = new cdk.Stack(new cdk.App({ context }), 'Processing', { env: { account: '111111111111', region } });
  new cdk.CfnResource(stack, 'Queue', { type: 'AWS::SQS::Queue' });
  return stack;
}

/** What is so, switched on and off, as each warning opens (written out: a change to either shows). */
const LEAD_ON = 'This deployment sets this account\'s Bedrock data retention in the region to aws_review '
  + '(-c engineeringFableRetention), under which Bedrock invokes only models that support it';
const LEAD_OFF = 'This deployment (-c engineeringFableRetention=false) may run in an account already at aws_review in '
  + 'the region (set by an earlier deploy with the switch on, by hand, or by another deployment or application), under '
  + 'which Bedrock invokes only models that support it';
/** Switched on, what turning the switch off does and does not do (switched off, nothing). */
const SWITCH_ON = '; and -c engineeringFableRetention=false stops this deployment setting the mode (Fable is then '
  + 'refused by name unless the account is already set) but does not lower an account already at aws_review';
/** The pointer every warning ends with, before its ack id. */
const SEE_DOCS = 'To see the account\'s mode and how to set it back, see docs/deployment.md, engineeringFableRetention.';
/** Each feature's own way out, written out. */
const WEB_SEARCH_OFF = 'disable the web reviews plugin (pluginStatus.web_reviews false in cdk.context.json; its web '
  + 'search reads with them)';
/** A feature warning's end: its own way out, the switch's (switched on), the pointer, its ack id. */
function tail(turnOff: string, switchWay: string, id: string): string {
  return `; or ${turnOff}${switchWay}. ${SEE_DOCS} [ack: voc:awsReviewUnchecked:${id}]`;
}
/** What no warning says: the way back and acknowledging it live in the docs, which say when they are safe. */
const NEVER_SAID = [/PutAccountDataRetention/, /set it back yourself/i, /acknowledg/i, /modeFound/, /nothing here applies/i];

/** The text of every warning `stack` was given. */
function warningsOf(stack: cdk.Stack): string[] {
  return Annotations.fromStack(stack).findWarning('*', Match.anyValue()).map((found) => String(found.entry.data));
}

/** A valid in-Region custom model (custom-models.test.ts's shape). */
const CUSTOM_MODEL = { key: 'nova', id: 'amazon.nova-pro-v1:0', label: 'A model', kind: 'bedrock', surfaces: ['documents'],
  eu: false, capabilities: { tools: true, documents: true, json: true, temperature: true }, price: { in: 0.8, out: 3.2 } };
const ENGINEERING = { engineeringAgents: 'true' };

describe('the synth-time warning for models never checked under aws_review', () => {
  it('warns of the web search models (on by default), naming each, how the others were checked and the ways out', () => {
    const stack = stackWith(ENGINEERING);
    expect(warnAwsReviewUnchecked(stack, AGENT_ROLES, { webSearchModels: true })).toStrictEqual(
      ['voc:awsReviewUnchecked:webSearch']);
    const [warning = ''] = warningsOf(stack);
    expect(warning).toBe(`${LEAD_ON}; it grants models that no aws_review check has covered: `
      + `${WEB_SEARCH_MODELS.join(', ')} (${AWS_REVIEW_NOT_CHECKED[WEB_SEARCH_MODELS[0]] ?? ''}). Check each under `
      + `aws_review in a test account as the others were (${CHECKED_REGION}, 2026-12-18) and add it as a check of its `
      + `own to AWS_REVIEW_CHECKED (lib/stacks/engineering-fable-retention.ts)${tail(WEB_SEARCH_OFF, SWITCH_ON, 'webSearch')}`);
  });

  it('names a granted model no list holds as such (a model added to a feature\'s list and nowhere else)', async () => {
    vi.resetModules();
    vi.doMock('../utils/web-search-models', async (original) => ({
      ...await original<typeof import('../utils/web-search-models')>(), WEB_SEARCH_MODELS: ['openai.gpt-9'],
    }));
    try {
      // (the module graph is fresh, so the stack and its assertions come from the same fresh aws-cdk-lib)
      const fresh = await import('./engineering-fable-retention');
      const freshCdk = await import('aws-cdk-lib');
      const assertions = await import('aws-cdk-lib/assertions');
      const stack = new freshCdk.Stack(new freshCdk.App({ context: ENGINEERING }), 'Processing',
        { env: { account: '111111111111', region: CHECKED_REGION } });
      new freshCdk.CfnResource(stack, 'Queue', { type: 'AWS::SQS::Queue' });
      fresh.warnAwsReviewUnchecked(stack, AGENT_ROLES, { webSearchModels: true });
      const texts = assertions.Annotations.fromStack(stack).findWarning('*', assertions.Match.anyValue())
        .map((found) => String(found.entry.data));
      expect(texts).toStrictEqual([expect.stringContaining(
        'covered: openai.gpt-9 (in no check and not in AWS_REVIEW_NOT_CHECKED). Check each')]);
    } finally {
      vi.doUnmock('../utils/web-search-models');
      vi.resetModules();
    }
  });

  it('warns switched off too: the account may already be at aws_review, which turning the switch off never lowers', () => {
    const stack = stackWith({ ...ENGINEERING, engineeringFableRetention: 'false' });
    expect(warnAwsReviewUnchecked(stack, AGENT_ROLES, { webSearchModels: true })).toStrictEqual(
      ['voc:awsReviewUnchecked:webSearch']);
    const [warning = ''] = warningsOf(stack);
    expect(warning.startsWith(`${LEAD_OFF}; it grants models that no aws_review check has covered`), warning).toBe(true);
    expect(warning.endsWith(tail(WEB_SEARCH_OFF, '', 'webSearch')), warning).toBe(true);
  });

  it('never tells the operator to set the mode back or to acknowledge the warning: the docs say when that is safe', () => {
    const texts = [{}, { engineeringFableRetention: 'false' }].flatMap((switched) => {
      const stack = stackWith({ ...ENGINEERING, ...switched, voicePersonas: 'true', customModels: [CUSTOM_MODEL] },
        'us-east-1');
      warnAwsReviewUnchecked(stack, AGENT_ROLES, { webSearchModels: true });
      return warningsOf(stack);
    });
    expect(texts).toHaveLength(8);
    expect(texts.flatMap((text) => NEVER_SAID.filter((said) => said.test(text)).map(String))).toStrictEqual([]);
  });

  it('warns of Nova Sonic with voice personas on, and of the deployment\'s own custom models, each with its way out', () => {
    const voice = stackWith({ ...ENGINEERING, voicePersonas: 'true' });
    const custom = stackWith({ ...ENGINEERING, customModels: [CUSTOM_MODEL] });
    expect([warnAwsReviewUnchecked(voice, AGENT_ROLES, { webSearchModels: false }),
      warnAwsReviewUnchecked(custom, AGENT_ROLES, { webSearchModels: false })]).toStrictEqual(
      [['voc:awsReviewUnchecked:voicePersonas'], ['voc:awsReviewUnchecked:customModels']]);
    expect([...warningsOf(voice), ...warningsOf(custom)]).toStrictEqual([
      expect.stringContaining(`covered: ${VOICE_MODEL_IDS[0]} (${AWS_REVIEW_NOT_CHECKED[VOICE_MODEL_IDS[0]] ?? ''}). `
        + 'Check each'),
      expect.stringContaining('amazon.nova-pro-v1:0 (the deployment\'s own -c customModels: nothing checks them under '
        + 'aws_review). Check each')]);
    expect([warningsOf(voice)[0]?.endsWith(tail('deploy with -c voicePersonas=false', SWITCH_ON, 'voicePersonas')),
      warningsOf(custom)[0]?.endsWith(tail('drop them from -c customModels', SWITCH_ON, 'customModels'))])
      .toStrictEqual([true, true]);
  });

  it('warns of no custom model a check answered, by its id or its profile\'s', () => {
    const profile = { ...CUSTOM_MODEL, key: 'profile', id: 'us.anthropic.claude-sonnet-5',
      regions: ['us-east-1', 'us-east-2', 'us-west-2'] };
    const stack = stackWith({ ...ENGINEERING,
      customModels: [{ ...CUSTOM_MODEL, key: 'plain', id: 'amazon.titan-embed-text-v2:0' }, profile] });
    expect(warnAwsReviewUnchecked(stack, AGENT_ROLES, { webSearchModels: false })).toStrictEqual([]);
  });

  it('warns once of the region where the deployment is in none of the checks\' regions, or its region is unknown', () => {
    const east = stackWith(ENGINEERING, 'us-east-1');
    const token = stackWith(ENGINEERING, cdk.Aws.REGION);
    expect([warnAwsReviewUnchecked(east, AGENT_ROLES, { webSearchModels: false }),
      warnAwsReviewUnchecked(stackWith(ENGINEERING), AGENT_ROLES, { webSearchModels: false }),
      warnAwsReviewUnchecked(token, AGENT_ROLES, { webSearchModels: false })]).toStrictEqual(
      [['voc:awsReviewUnchecked:region'], [], ['voc:awsReviewUnchecked:region']]);
    expect([...warningsOf(east), ...warningsOf(token)]).toStrictEqual([
      `${LEAD_ON}; the models in AWS_REVIEW_CHECKED were checked under aws_review in ${CHECKED_REGION} only, and this `
        + 'deployment is in us-east-1 (the mode is per account and region). Check them in a test account in this region '
        + `and add a check of this region to AWS_REVIEW_CHECKED (lib/stacks/engineering-fable-retention.ts)${SWITCH_ON}. `
        + `${SEE_DOCS} `
        + '[ack: voc:awsReviewUnchecked:region]',
      expect.stringContaining('only, and this deployment\'s region is not known at synth (the mode is per account')]);
  });

  it('warns of nothing with every unchecked feature off, and changes no template', () => {
    const stack = stackWith(ENGINEERING);
    expect([warnAwsReviewUnchecked(stack, AGENT_ROLES, { webSearchModels: false }), warningsOf(stack)])
      .toStrictEqual([[], []]);
    // (a warning is the assembly's metadata, not the template: the same stack with and without it)
    const template = (warn: boolean): string => {
      const stackOf = stackWith({ ...ENGINEERING, voicePersonas: 'true' });
      const warned = warn ? warnAwsReviewUnchecked(stackOf, AGENT_ROLES, { webSearchModels: true }) : [];
      return `${warned.length} warned: ${JSON.stringify(Template.fromStack(stackOf).toJSON())}`;
    };
    expect(template(true)).toBe(template(false).replace(/^0 warned/, '2 warned'));
  });

  it.each([
    ['the engineering agents off', {}],
    ['every role on Kiro', { ...ENGINEERING, engineeringHarness: 'kiro' }],
  ])('warns of nothing where the deployment has no retention resource: %s', (_, context) => {
    const stack = stackWith({ ...context, voicePersonas: 'true', customModels: [CUSTOM_MODEL] }, 'us-east-1');
    expect(warnAwsReviewUnchecked(stack, AGENT_ROLES, { webSearchModels: true })).toStrictEqual([]);
  });

  it('warns of nothing under -c inferenceScope=eu, which has no resource', () => {
    const stack = stackWith({ ...ENGINEERING, inferenceScope: 'eu' }, 'eu-west-1');
    expect(warnAwsReviewUnchecked(stack, AGENT_ROLES, { webSearchModels: true })).toStrictEqual([]);
  });
});

describe('every Bedrock grant of a deployment with the retention resource', { timeout: SYNTH_TIMEOUT_MS }, () => {
  afterAll(cleanupAssemblyDirs);
  let synth: SynthResult | undefined;
  const app = (): SynthResult => {
    synth ??= synthApp({ ...ALL_FEATURES_CONTEXT }, undefined, HARD_DELETE_BUILD);
    return synth;
  };

  it('is read from a synth that has the resource and grants every family of models', () => {
    const result = app();
    const resources = result.stackNames.flatMap((stack) => Object.values(
      TemplateSchema.parse(result.template(stack)).Resources)).filter((resource) => resource.Type === FABLE_RETENTION_TYPE);
    expect(resources, 'the all-features synth has the retention resource').toHaveLength(1);
    const found = new Set(grantedBySynth(result).granted.map(({ id }) => foundation(id)));
    const families = [...ALLOWED_MODEL_IDS, ...DEFAULT_PRICED_AGENT_MODEL_IDS, IMAGE_MODEL_ID, EMBEDDING_MODEL_ID,
      VOICE_MODEL_IDS[0], ...WEB_SEARCH_MODELS];
    expect(families.filter((id) => !found.has(foundation(id))), 'models the synth was expected to grant').toStrictEqual([]);
  });

  it('names one model each, and every one is in AWS_REVIEW_CHECKED or AWS_REVIEW_NOT_CHECKED', () => {
    const { granted, unreadable } = grantedBySynth(app());
    expect(unreadable).toStrictEqual([]);
    expect([...new Set(unlisted(granted))]).toStrictEqual([]);
  });

  it(`warns at synth (${SYNTH_REGION}, no check's region) of the region, the web search models and Nova Sonic`, () => {
    const ids = diagnostics(app()).flatMap((d) => /\[ack: (voc:awsReviewUnchecked:[A-Za-z]+)\]$/.exec(d.data)?.[1] ?? []);
    ids.sort((a, b) => a.localeCompare(b));
    expect(ids).toStrictEqual(['voc:awsReviewUnchecked:region', 'voc:awsReviewUnchecked:voicePersonas',
      'voc:awsReviewUnchecked:webSearch']);
  });

  it('keeps the retention function\'s log, where the docs say the mode it had is, one month (LOG_RETENTION)', () => {
    const groups = Object.entries(TemplateSchema.parse(app().template('VocProcessingStack')).Resources)
      .filter(([id, resource]) => resource.Type === 'AWS::Logs::LogGroup' && id.includes('FableRetentionLambdaLogs'))
      .map(([, resource]) => z.looseObject({ RetentionInDays: z.number() }).parse(resource.Properties).RetentionInDays);
    expect([LOG_RETENTION, groups]).toStrictEqual([logs.RetentionDays.ONE_MONTH, [30]]);
  });
});
