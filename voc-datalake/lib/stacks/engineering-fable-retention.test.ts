/**
 * (7.614.00) The Bedrock data retention resource (engineering-fable-retention.ts; the design note's section 7, test 9):
 * on by default in the engineering runtime's stack where some native role is granted Fable, `-c
 * engineeringFableRetention=false` keeping it to reads (and its grants to the read actions); its handler's role alone
 * holds the retention pair; its read-back reaches the runtime's and the Agents API's `ENGINEERING_FABLE_RETENTION`; the
 * deploy output says the sentence docs/deployment.md says, word for word; under `-c inferenceScope=eu` there is none.
 */
import { readFileSync } from 'node:fs';
import path from 'node:path';

import { Match, Template } from 'aws-cdk-lib/assertions';
import { afterAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { buildApiStack, serviceEnvironment } from '../test-support/api-stack-template';
import { engineeringOnStack, functionEnv, runtimeStack, supervisorEnv } from '../test-support/engineering-runtime-fixture';
import { cleanupAssemblyDirs, synthApp, SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import {
  FABLE_RETENTION_SENTENCE, FABLE_RETENTION_TYPE, fableRetentionParameterName, fableRetentionSentence,
} from './engineering-fable-retention';

/** The record's name on an unprefixed deployment (the connections' path is `/voc/engineering/`). */
const FABLE_RETENTION_PARAMETER = '/voc/engineering-fable/retention-mode';

const RETENTION_ACTIONS = ['bedrock:GetAccountDataRetention', 'bedrock:PutAccountDataRetention'];
const AGREEMENT_ACTIONS = ['bedrock:ListFoundationModelAgreementOffers', 'bedrock:CreateFoundationModelAgreement',
  'bedrock:GetFoundationModelAvailability'];
const MARKETPLACE_ACTIONS = ['aws-marketplace:ViewSubscriptions', 'aws-marketplace:Subscribe'];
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
const RoleSchema = z.looseObject({
  Policies: z.array(z.looseObject({ PolicyDocument: DocumentSchema })).optional(),
  ManagedPolicyArns: z.array(z.unknown()).optional(),
});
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
  const regex = new RegExp(`^${pattern.split('*').map((part) => part.replace(/[.+?^${}()|[\]\\]/g, '\\$&')).join('.*')}$`, 'i');
  return regex.test(action);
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
    expect(api.ENGINEERING_FABLE_RETENTION).toBeUndefined();
  });

  it('runs its handler on a layer of its own that keeps the SDK, from its own small directory', () => {
    const [fn] = Object.values(on.template.findResources('AWS::Lambda::Function', {
      Properties: { Handler: 'fable_retention.handler' },
    }));
    // (5 minutes: every call and wait fits, the handler stopping with 30 s left)
    expect(fn?.Properties).toMatchObject({ Runtime: 'python3.15', Architectures: ['arm64'], Timeout: 300 });
    expect(JSON.stringify(fn?.Properties?.Layers)).toMatch(/FableRetentionSdkLayer/);
  });

  it('grants its handler\'s role the retention pair and Fable\'s agreement, in the stack\'s region alone', () => {
    expect(handlerStatements(on.template)).toStrictEqual([
      expect.objectContaining({ Effect: 'Allow', Action: RETENTION_ACTIONS, Resource: '*', Condition: IN_REGION }),
      expect.objectContaining({ Effect: 'Allow', Action: AGREEMENT_ACTIONS, Resource: '*', Condition: IN_REGION }),
      expect.objectContaining({ Effect: 'Allow', Action: MARKETPLACE_ACTIONS, Resource: '*' }),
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

  it('reaches the Agents API through the very parameter it writes, never an export', () => {
    const api = Template.fromStack(buildApiStack({ engineeringAgents: true }));
    const env = serviceEnvironment(api, 'voc-agents-api');
    const ref = z.object({ Ref: z.string() }).parse(env.ENGINEERING_FABLE_RETENTION);
    const parameter = ParametersSchema.parse(api.toJSON()).Parameters?.[ref.Ref];
    expect(parameter).toStrictEqual(expect.objectContaining({
      Type: 'AWS::SSM::Parameter::Value<String>', Default: FABLE_RETENTION_PARAMETER,
    }));
  });

  it('tells the Agents API the deployment is switched off, so readiness does not warn of the mode', () => {
    const on = serviceEnvironment(Template.fromStack(buildApiStack({ engineeringAgents: true })), 'voc-agents-api');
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
