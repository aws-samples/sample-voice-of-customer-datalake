/**
 * (7.614.00) The Bedrock data retention resource (engineering-fable-retention.ts; the design note's section 7, test 9):
 * on by default in the engineering runtime's stack where some native role is granted Fable, `-c
 * engineeringFableRetention=false` keeping it to reads (and its grants to the read actions); its handler's role alone
 * holds the retention pair; its read-back reaches the runtime's `ENGINEERING_FABLE_RETENTION`, and (7.616.00) the Agents
 * API reads its record at request time (`ENGINEERING_FABLE_RETENTION_PARAMETER`, GetParameter on that ARN alone); the
 * deploy output says the sentence docs/deployment.md says, word for word; under `-c inferenceScope=eu` there is none.
 */
import { readFileSync } from 'node:fs';
import path from 'node:path';

import { Match, Template } from 'aws-cdk-lib/assertions';
import { afterAll, describe, expect, it, vi } from 'vitest';
import { z } from 'zod';

import { apiStackTemplate, buildApiStack, serviceEnvironment } from '../test-support/api-stack-template';
import { coreTemplateOf, corePolicyIdsOf } from '../test-support/core-held-policies';
import { actionCovers } from '../test-support/iam-action-match';
import { rolePoliciesSchema } from '../test-support/iam-statements';
import { engineeringOnStack, functionEnv, runtimeStack, supervisorEnv } from '../test-support/engineering-runtime-fixture';
import { cleanupAssemblyDirs, synthApp, SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { BEDROCK_SDK_LAYER_DIR } from '../utils/dependency-layers';
import { pythonLayerCode } from '../utils/python-layer-bundling';
import {
  FABLE_RETENTION_SENTENCE, FABLE_RETENTION_TYPE, fableRetentionParameterName, fableRetentionSentence,
} from './engineering-fable-retention';

// (the layer recipe as it is, every call recorded: the retention resource's layer must ask to keep the SDK)
vi.mock('../utils/python-layer-bundling', async (importOriginal) => {
  const original = await importOriginal<typeof import('../utils/python-layer-bundling')>();
  return { ...original, pythonLayerCode: vi.fn(original.pythonLayerCode) };
});

/** The record's name on an unprefixed deployment (the connections' path is `/voc/engineering/`). */
const FABLE_RETENTION_PARAMETER = '/voc/engineering-fable/retention-mode';

const RETENTION_ACTIONS = ['bedrock:GetAccountDataRetention', 'bedrock:PutAccountDataRetention'];
const AGREEMENT_ACTIONS = ['bedrock:ListFoundationModelAgreementOffers', 'bedrock:CreateFoundationModelAgreement',
  'bedrock:GetFoundationModelAvailability'];
/** (8.00.00 security) Subscribe held to Fable's listing alone (the model card's "Marketplace product ID"). */
const FABLE_PRODUCT = { 'ForAnyValue:StringEquals': { 'aws-marketplace:ProductId': ['prod-m733do2vrmi3o'] } };
const IN_REGION = { StringEquals: { 'aws:RequestedRegion': 'us-east-1' } };
const DOCS = path.join(__dirname, '..', '..', '..', 'docs', 'deployment.md');

const StatementSchema = z.looseObject({
  Effect: z.string(), Action: z.union([z.string(), z.array(z.string())]).optional(), Resource: z.unknown().optional(),
  Condition: z.unknown().optional(),
});
const DocumentSchema = z.looseObject({ Statement: z.array(StatementSchema) });
const ResourcesSchema = z.object({
  Resources: z.record(z.string(), z.looseObject({ Type: z.string(), Properties: z.unknown().optional() })),
});
const OutputsSchema = z.looseObject({
  Outputs: z.record(z.string(), z.looseObject({ Value: z.unknown().optional() })).optional(),
});
const PolicySchema = z.looseObject({ Roles: z.array(z.unknown()).optional(), PolicyDocument: DocumentSchema });
const RoleSchema = rolePoliciesSchema(DocumentSchema);
/** AWS managed policies that could hold the retention pair (any Bedrock or account-wide one). */
const COVERING_MANAGED = /:iam::aws:policy\/[^"]*(AdministratorAccess|PowerUserAccess|Bedrock)/;
const ParametersSchema = z.looseObject({
  Parameters: z.record(z.string(), z.looseObject({ Type: z.string(), Default: z.unknown().optional() })).optional(),
});

/** The retention resources of `template`. */
function retentionResources(template: Template): Record<string, { Properties?: Record<string, unknown> }> {
  return template.findResources(FABLE_RETENTION_TYPE);
}

/** Whether an IAM action pattern (`bedrock:*`, `bedrock:Put*`, `*`, case-insensitive as IAM reads it) covers `action`. */
function covers(pattern: string, action: string): boolean {
  return actionCovers(pattern, action);
}

/** Every Allow action pattern each role holds: its inline `Policies`, and the policies attached to it. */
function actionsByRole(resources: Record<string, { Type: string; Properties?: unknown }>): Map<string, string[]> {
  const found = new Map<string, string[]>();
  const add = (role: string, statements: z.infer<typeof StatementSchema>[]): void => {
    const actions = statements.filter((statement) => statement.Effect === 'Allow')
      .flatMap((statement) => [statement.Action ?? []].flat());
    found.set(role, [...(found.get(role) ?? []), ...actions]);
  };
  for (const [id, resource] of Object.entries(resources)) {
    if (resource.Type === 'AWS::IAM::Role') {
      const role = RoleSchema.parse(resource.Properties ?? {});
      for (const policy of role.Policies ?? []) {
        add(JSON.stringify({ Ref: id }), policy.PolicyDocument.Statement);
      }
      // (an AWS managed policy that could cover the pair is read as `*`)
      if ((role.ManagedPolicyArns ?? []).some((arn) => COVERING_MANAGED.test(JSON.stringify(arn)))) {
        add(JSON.stringify({ Ref: id }), [{ Effect: 'Allow', Action: '*' }]);
      }
    }
    if (resource.Type !== 'AWS::IAM::Policy' && resource.Type !== 'AWS::IAM::ManagedPolicy') continue;
    const policy = PolicySchema.parse(resource.Properties);
    for (const role of policy.Roles ?? []) add(JSON.stringify(role), policy.PolicyDocument.Statement);
  }
  return found;
}

/** The roles of `resources` that hold, or could hold, the retention pair. */
function retentionHolders(resources: Record<string, { Type: string; Properties?: unknown }>): string[] {
  return [...actionsByRole(resources)]
    .filter(([, patterns]) => RETENTION_ACTIONS.some((action) => patterns.some((pattern) => covers(pattern, action))))
    .map(([role]) => role);
}

/** The handler's policy's statements. */
function handlerStatements(template: Template): z.infer<typeof StatementSchema>[] {
  const policies = template.findResources('AWS::IAM::Policy', { Properties: {
    Roles: [{ Ref: Match.stringLikeRegexp('FableRetentionLambdaServiceRole') }],
  } });
  return Object.values(policies).flatMap((policy) => PolicySchema.parse(policy.Properties).PolicyDocument.Statement);
}

let cachedApi: Template | undefined;
/** VocApiStack with the engineering agents on (synthesized once). */
function apiTemplate(): Template {
  cachedApi ??= apiStackTemplate(buildApiStack({ engineeringAgents: true }));
  return cachedApi;
}

/** (7.616.00) Every IAM statement of `template` whose resource names the record, with whether it is the Agents API
 *  role's: inline role policies, attached policies and managed policies (by their `Roles`, or a role's
 *  `ManagedPolicyArns` that Ref them), and (8.00.00) the policies VocCoreStack holds for the stack's roles, by the
 *  imports in their `ManagedPolicyArns` (core-held-policies.ts). */
function recordStatements(template: Template): { agentsApi: boolean; statement: z.infer<typeof StatementSchema> }[] {
  const resources = Object.entries(ResourcesSchema.parse(template.toJSON()).Resources);
  const attachedBy = (policyId: string): string[] => resources.filter(([, resource]) => resource.Type === 'AWS::IAM::Role'
    && JSON.stringify(RoleSchema.parse(resource.Properties ?? {}).ManagedPolicyArns ?? []).includes(`{"Ref":"${policyId}"}`))
    .map(([id]) => id);
  const roles = resources.filter(([, resource]) => resource.Type === 'AWS::IAM::Role').map(([id]) => id);
  const documents = resources.flatMap(([id, resource]) => {
    if (resource.Type === 'AWS::IAM::Role') {
      return (RoleSchema.parse(resource.Properties ?? {}).Policies ?? [])
        .map((policy) => ({ roles: id, document: policy.PolicyDocument }));
    }
    if (resource.Type !== 'AWS::IAM::Policy' && resource.Type !== 'AWS::IAM::ManagedPolicy') return [];
    const policy = PolicySchema.parse(resource.Properties);
    return [{ roles: JSON.stringify([...(policy.Roles ?? []), ...attachedBy(id)]), document: policy.PolicyDocument }];
  });
  const coreDocuments = Object.entries(coreTemplateOf(template).findResources('AWS::IAM::ManagedPolicy'))
    .map(([id, resource]) => ({
      roles: JSON.stringify(roles.filter((role) => corePolicyIdsOf(template, role).includes(id))),
      document: PolicySchema.parse(resource.Properties).PolicyDocument,
    }));
  return [...documents, ...coreDocuments].flatMap(({ roles: holders, document }) => document.Statement
    .filter((statement) => JSON.stringify(statement.Resource ?? '').includes('engineering-fable'))
    .map((statement) => ({ agentsApi: /AgentsLambdaRole/.test(holders), statement })));
}

/** (7.616.00) The one statement naming the record `name`: the Agents API role's GetParameter on its exact ARN, and on
 *  (7.617.00) the Fable price record's beside it (`price`, engineering-fable-price.ts: readiness reads it), never a
 *  wildcard. */
function recordGrant(name: string, price: string): { agentsApi: boolean; statement: unknown } {
  const arn = (parameter: string): unknown => ({
    'Fn::Join': ['', ['arn:', { Ref: 'AWS::Partition' }, `:ssm:us-east-1:111111111111:parameter${parameter}`]],
  });
  return {
    agentsApi: true,
    statement: expect.objectContaining({
      Effect: 'Allow', Action: 'ssm:GetParameter', Resource: [arn(name), arn(price)],
    }),
  };
}

describe('the Bedrock data retention resource', { timeout: SYNTH_TIMEOUT_MS }, () => {
  const on = engineeringOnStack();
  afterAll(cleanupAssemblyDirs);

  it('is on by default: one resource, switch on, for Fable 5.2\'s foundation model in the stack\'s region', () => {
    const resources = Object.values(retentionResources(on.template));
    expect(resources).toHaveLength(1);
    expect(resources[0]?.Properties).toMatchObject({
      region: 'us-east-1', setMode: 'true', fableModelId: 'anthropic.claude-fable-5-2',
    });
  });

  it('only reads with -c engineeringFableRetention=false, and refuses a value off its shape', () => {
    const { template } = runtimeStack({ engineeringAgents: 'true', engineeringFableRetention: 'false' });
    expect(Object.values(retentionResources(template))[0]?.Properties).toMatchObject({ setMode: 'false' });
    expect(() => runtimeStack({ engineeringAgents: 'true', engineeringFableRetention: 'ture' }))
      .toThrow(/engineeringFableRetention/);
  });

  it('is not made where no native role is granted Fable (every role on Kiro)', () => {
    const { template } = runtimeStack({ engineeringAgents: 'true', engineeringHarness: 'kiro' });
    expect(retentionResources(template)).toStrictEqual({});
    expect(supervisorEnv(template).ENGINEERING_FABLE_RETENTION).toBeUndefined();
    const api = serviceEnvironment(Template.fromStack(buildApiStack({ engineeringAgents: true, engineeringHarness: 'kiro' })),
      'voc-agents-api');
    expect([api.ENGINEERING_FABLE_RETENTION, api.ENGINEERING_FABLE_RETENTION_PARAMETER])
      .toStrictEqual([undefined, undefined]);
  });

  it('runs its handler on a layer of its own that keeps the SDK, from its own small directory', () => {
    const [fn] = Object.values(on.template.findResources('AWS::Lambda::Function', {
      Properties: { Handler: 'fable_retention.handler' },
    }));
    // (5 minutes: every call and wait fits, the handler stopping with 30 s left)
    expect(fn?.Properties).toMatchObject({ Runtime: 'python3.15', Architectures: ['arm64'], Timeout: 300 });
    expect(JSON.stringify(fn?.Properties?.Layers)).toMatch(/FableRetentionSdkLayer/);
  });

  it('builds that layer with keepSdk, so its bundling keeps boto3 and botocore', () => {
    // (synthesized here, the calls cleared first: the earlier tests' synths (the switched-off one, the Kiro one) and
    // the suite's beforeAll call it too, so a count over them would depend on the tests' order)
    vi.mocked(pythonLayerCode).mockClear();
    runtimeStack({ engineeringAgents: 'true' });
    const builds = vi.mocked(pythonLayerCode).mock.calls.filter(([dir]) => dir === BEDROCK_SDK_LAYER_DIR);
    expect(builds.map(([, options]) => options)).toStrictEqual([{ keepSdk: true }]);
  });

  it('grants its handler\'s role the retention pair and Fable\'s agreement, in the stack\'s region alone', () => {
    expect(handlerStatements(on.template)).toStrictEqual([
      expect.objectContaining({ Effect: 'Allow', Action: RETENTION_ACTIONS, Resource: '*', Condition: IN_REGION }),
      expect.objectContaining({ Effect: 'Allow', Action: AGREEMENT_ACTIONS, Resource: '*', Condition: IN_REGION }),
      { Sid: 'FableModelSubscriptionView', Effect: 'Allow', Action: 'aws-marketplace:ViewSubscriptions', Resource: '*' },
      { Sid: 'FableModelSubscription', Effect: 'Allow', Action: 'aws-marketplace:Subscribe', Resource: '*',
        Condition: FABLE_PRODUCT },
    ]);
  });

  it('grants only the two reads when switched off', () => {
    const { template } = runtimeStack({ engineeringAgents: 'true', engineeringFableRetention: 'false' });
    expect(handlerStatements(template)).toStrictEqual([
      expect.objectContaining({ Effect: 'Allow', Resource: '*', Condition: IN_REGION,
        Action: ['bedrock:GetAccountDataRetention', 'bedrock:GetFoundationModelAvailability'] }),
    ]);
  });

  it('hands its read-back to the runtime, the start and the delivery as ENGINEERING_FABLE_RETENTION', () => {
    const [id] = Object.keys(retentionResources(on.template));
    const mode = { 'Fn::GetAtt': [id, 'mode'] };
    expect(supervisorEnv(on.template).ENGINEERING_FABLE_RETENTION).toStrictEqual(mode);
    expect(functionEnv(on.template, 'voc-engineering-start').ENGINEERING_FABLE_RETENTION).toStrictEqual(mode);
    expect(functionEnv(on.template, 'voc-engineering-delivery').ENGINEERING_FABLE_RETENTION).toStrictEqual(mode);
    // (7.616.00: the same stack's token, so no parameter to read: the parameter's name is the Agents API's alone)
    expect([supervisorEnv(on.template), functionEnv(on.template, 'voc-engineering-start'),
      functionEnv(on.template, 'voc-engineering-delivery')].map((env) => env.ENGINEERING_FABLE_RETENTION_PARAMETER))
      .toStrictEqual([undefined, undefined, undefined]);
    // (the record: the mode, and after an Update's refused put its mark and code, which only the Agents API reads)
    on.template.hasResourceProperties('AWS::SSM::Parameter', {
      Name: FABLE_RETENTION_PARAMETER, Value: { 'Fn::GetAtt': [id, 'record'] },
    });
  });

  it('names its record beside the connections\' path, never under it (a prefixed deployment\'s too)', () => {
    expect([fableRetentionParameterName('/voc/engineering/'), fableRetentionParameterName('/b-voc/engineering/')])
      .toStrictEqual([FABLE_RETENTION_PARAMETER, '/b-voc/engineering-fable/retention-mode']);
  });

  it('outputs the mode read back, the mode found, whether it put, the agreement, and the sentence', () => {
    const { Outputs } = OutputsSchema.parse(on.template.toJSON());
    const values = Object.values(Outputs ?? {}).map((output) => output.Value);
    const [id] = Object.keys(retentionResources(on.template));
    expect(values).toStrictEqual(expect.arrayContaining(
      ['mode', 'modeFound', 'put', 'agreement', 'notice'].map((name) => ({ 'Fn::GetAtt': [id, name] }))));
  });

  it('hands the handler the sentence, which its notice says only when it set the mode (else the mode left as found)', () => {
    expect(Object.values(retentionResources(on.template))[0]?.Properties).toMatchObject({
      notice: fableRetentionSentence('us-east-1'),
    });
  });

  it('says the notice switched off too (left as found, or why the read failed)', () => {
    const { template } = runtimeStack({ engineeringAgents: 'true', engineeringFableRetention: 'false' });
    const [id] = Object.keys(retentionResources(template));
    const values = Object.values(OutputsSchema.parse(template.toJSON()).Outputs ?? {}).map((output) => output.Value);
    expect(values).toContainEqual({ 'Fn::GetAtt': [id, 'notice'] });
  });

  it('says in docs/deployment.md the very sentence the deploy output says', () => {
    expect(FABLE_RETENTION_SENTENCE).toContain('<region>');
    expect(fableRetentionSentence('eu-west-1')).toBe(FABLE_RETENTION_SENTENCE.replace('<region>', 'eu-west-1'));
    expect(readFileSync(DOCS, 'utf8')).toContain(FABLE_RETENTION_SENTENCE);
  });

  it('says in the sentence that AWS keeps Fable\'s request data up to 30 days, and that it accepts the agreement', () => {
    expect(FABLE_RETENTION_SENTENCE).toContain('keep Claude Fable 5.2\'s request data (its inputs and outputs) within '
      + 'AWS for up to 30 days');
    expect(FABLE_RETENTION_SENTENCE).toContain('It also accepts Fable 5.2\'s model agreement.');
  });

  it('names its record to the Agents API, which reads it at request time: no template parameter', () => {
    const api = apiTemplate();
    const env = serviceEnvironment(api, 'voc-agents-api');
    expect([env.ENGINEERING_FABLE_RETENTION_PARAMETER, env.ENGINEERING_FABLE_RETENTION])
      .toStrictEqual([FABLE_RETENTION_PARAMETER, undefined]);
    // (7.616.00: nothing CloudFormation resolves at deploy, so neither a deploy that skips VocApiStack nor its rollback
    // once VocProcessingStack has deleted the record can stale or fail it)
    const parameters = Object.values(ParametersSchema.parse(api.toJSON()).Parameters ?? {});
    expect(parameters.filter((parameter) => parameter.Type.startsWith('AWS::SSM::Parameter::Value')
      && JSON.stringify(parameter.Default ?? '').includes('engineering-fable'))).toStrictEqual([]);
  });

  it('grants the Agents API GetParameter on that ARN alone, and no other role in VocApiStack anything on it', () => {
    // (every statement in VocApiStack whose resource names the record: the Agents API's role's one GetParameter, its
    // resource the exact ARN, so no wildcard)
    expect(recordStatements(apiTemplate())).toStrictEqual([recordGrant(FABLE_RETENTION_PARAMETER,
      '/voc/engineering-fable/price-read')]);
  });

  it('names and grants a prefixed deployment\'s own record alone', () => {
    // (7.616.00 round 1, S1: `/b-voc/…`, never the unprefixed deployment's)
    const prefixed = apiStackTemplate(buildApiStack({ engineeringAgents: true }, [], 'b'));
    const name = '/b-voc/engineering-fable/retention-mode';
    expect(serviceEnvironment(prefixed, 'voc-agents-api').ENGINEERING_FABLE_RETENTION_PARAMETER).toBe(name);
    expect(recordStatements(prefixed)).toStrictEqual([recordGrant(name, '/b-voc/engineering-fable/price-read')]);
  });

  it('tells the Agents API the deployment is switched off, so readiness does not warn of the mode', () => {
    const on = serviceEnvironment(apiTemplate(), 'voc-agents-api');
    expect(on.ENGINEERING_FABLE_RETENTION_SWITCH).toBeUndefined();
    const off = serviceEnvironment(Template.fromStack(buildApiStack({ engineeringAgents: true,
      engineeringFableRetention: 'false' })), 'voc-agents-api');
    expect(off.ENGINEERING_FABLE_RETENTION_SWITCH).toBe('off');
  });

  it('says in its mode output every change that runs it again', () => {
    const { Outputs } = OutputsSchema.parse(on.template.toJSON());
    const mode = Object.values(Outputs ?? {}).find((output) => JSON.stringify(output.Value).includes('"mode"'));
    expect(JSON.stringify(mode)).toContain('the switch, a new -c modelAgreementRetry=<value>, or a release that '
      + 'changes its notice');
    // (and the agreement output says what each value it may hold means)
    const agreement = Object.values(Outputs ?? {}).find((output) => JSON.stringify(output.Value).includes('"agreement"'));
    expect(JSON.stringify(agreement)).toMatch(/UNAVAILABLE: .*NOT_TRIED: /);
  });

  it('gives no role but its handler\'s the retention actions, wildcards, inline and managed policies read too', () => {
    const app = synthApp({ engineeringAgents: 'true' });
    const holders = app.stackNames.flatMap((stack) => retentionHolders(ResourcesSchema.parse(app.template(stack)).Resources)
      .map((role) => `${stack} ${role}`));
    // (a role whose AWS managed policy could cover the pair counts too)
    expect(retentionHolders({ R: { Type: 'AWS::IAM::Role', Properties: {
      ManagedPolicyArns: [{ 'Fn::Join': ['', ['arn:', { Ref: 'AWS::Partition' }, ':iam::aws:policy/AdministratorAccess']] }],
    } } })).toStrictEqual([JSON.stringify({ Ref: 'R' })]);
    expect(holders).toHaveLength(1);
    expect(holders[0]).toMatch(/^VocProcessingStack .*FableRetention/);
    expect([covers('bedrock:*', RETENTION_ACTIONS[1] ?? ''), covers('*', 'x:y'), covers('bedrock:Get*', 'bedrock:Put')])
      .toStrictEqual([true, true, false]);
  });

  it('is not made under -c inferenceScope=eu: no resource, no record, no variable anywhere', () => {
    const app = synthApp({ engineeringAgents: 'true', inferenceScope: 'eu' }, 'eu-west-1');
    const text = app.stackNames.map((stack) => JSON.stringify(app.template(stack))).join('\n');
    expect(text).not.toContain(FABLE_RETENTION_TYPE);
    expect(text).not.toContain('engineering-fable/retention-mode');
    expect(text).not.toContain('ENGINEERING_FABLE_RETENTION');
  });
});
