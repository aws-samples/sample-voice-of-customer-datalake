/**
 * (7.617.00) Fable 5.2's price read from the AWS Price List at deploy (engineering-fable-price.ts; voc-lead's rulings
 * of 12-18): made exactly where the retention resource is; its handler's role alone holds `pricing:GetProducts`, at
 * the us-east-1 endpoint, and the read of its own record; its record reaches the runtime, the start and the delivery
 * as `ENGINEERING_MODEL_PRICE_READ`, the SSM record the Agents API's readiness reads, and the stack outputs; it runs
 * again on a release or a new `-c modelAgreementRetry` alone (voc-lead's ruling 2), never on every deploy.
 */
import { Match, Template } from 'aws-cdk-lib/assertions';
import { afterAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { buildApiStack, serviceEnvironment } from '../test-support/api-stack-template';
import { actionCovers } from '../test-support/iam-action-match';
import { IamPolicySchema, type IamStatement, statementActions, statementsByRole } from '../test-support/iam-statements';
import {
  engineeringOnStack, functionEnv, runtimeStack, supervisorEnv,
} from '../test-support/engineering-runtime-fixture';
import { cleanupAssemblyDirs, synthApp, SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { appVersion } from '../utils/connector-version';
import { FABLE_PRICE_TYPE } from './engineering-fable-price';
import { fablePriceParameterName } from './engineering-fable-retention';

const PRICE_PARAMETER = '/voc/engineering-fable/price-read';
const FABLE = 'global.anthropic.claude-fable-5-2';
/**
 * The most the runtime's record (the record without its `why`) takes as Lambda counts it, a JSON string with its quotes
 * escaped, in bytes (test_fable_price.py holds every answer's to it).
 */
const RUNTIME_MAX = 450;
/** Lambda's limit on a function's whole environment, keys and values, in bytes. */
const ENVIRONMENT_MAX = 4_096;
/** A role's ARN at its longest: `arn:aws-us-gov:iam::<12 digits>:role/` and a name of at most 64 (IAM's limit). */
const ROLE_ARN_MAX = 'arn:aws-us-gov:iam::123456789012:role/'.length + 64;
/**
 * What a Ref resolves to, by the resource's type: its name (the property that sets it, and the service's limit). An
 * unnamed one is named by CloudFormation `<stack>-<logical id>-<13 random characters>`, within that limit. A Ref to any
 * other type has no bound here and fails the test.
 */
const REF_NAMES: Readonly<Record<string, { property: string; max: number }>> = {
  'AWS::DynamoDB::Table': { property: 'TableName', max: 255 },
  'AWS::S3::Bucket': { property: 'BucketName', max: 63 },
  'AWS::Lambda::Function': { property: 'FunctionName', max: 64 },
  // (8.00.00, W7d: the launcher's roles go by name, ENGINEERING_AGENT_ROLES; IAM's limit)
  'AWS::IAM::Role': { property: 'RoleName', max: 64 },
};
/** The pseudo parameters these environments take, at their longest: the partition (`aws-us-gov`), the account id. */
const PSEUDO_BOUNDS: Readonly<Record<string, number>> = { 'AWS::Partition': 'aws-us-gov'.length, 'AWS::AccountId': 12 };
/** The stack's name at its longest: CloudFormation's limit. */
const STACK_NAME_MAX = 128;
/** The one non-ARN attribute these environments take, the retention resource's mode, at an assumed 128 bytes. */
const ATTRIBUTE_BOUNDS: Readonly<Record<string, number>> = { 'Custom::FableRetention.mode': 128 };

/** A template's resources, as far as this test reads them. */
const ResourcesSchema = z.record(z.string(), z.object({
  Type: z.string().optional(), Properties: z.record(z.string(), z.unknown()).optional(),
}));
type Resources = z.infer<typeof ResourcesSchema>;
/**
 * A deploy-time value this test knows how to bound: a Join, a Ref or a GetAtt, each alone. Any other intrinsic fails
 * the test, so a new kind of value in these environments is counted on purpose, never guessed.
 */
const TokenSchema = z.union([
  z.object({ 'Fn::Join': z.tuple([z.string(), z.array(z.unknown())]) }).strict(),
  z.object({ Ref: z.string() }).strict(),
  z.object({ 'Fn::GetAtt': z.tuple([z.string(), z.string()]) }).strict(),
]);

/** The most a Ref to `id` takes once deployed (`REF_NAMES`). */
function refBytes(id: string, resources: Resources): number {
  const pseudo = PSEUDO_BOUNDS[id];
  if (pseudo !== undefined) return pseudo;
  const resource = resources[id];
  const kind = REF_NAMES[resource?.Type ?? ''];
  if (kind === undefined) throw new Error(`a Ref to ${id} has no bound in this test`);
  const named = resource?.Properties?.[kind.property];
  if (typeof named === 'string') return Buffer.byteLength(named);
  // (a name given as a token: the service's limit; no name: CloudFormation's generated one)
  if (named !== undefined) return kind.max;
  return Math.min(kind.max, STACK_NAME_MAX + 1 + id.length + 1 + 13);
}

/** A role's ARN at its longest: `ROLE_ARN_MAX` with its Path (the default `/` already counted; a token fails). */
function roleArnBytes(id: string, resources: Resources): number {
  const path = resources[id]?.Properties?.Path;
  if (path === undefined) return ROLE_ARN_MAX;
  if (typeof path !== 'string') throw new Error(`${id}'s Path has no bound in this test`);
  return ROLE_ARN_MAX + Buffer.byteLength(path) - 1;
}

/** The most `id`'s `attribute` takes once deployed: a role's ARN, or a listed attribute (`ATTRIBUTE_BOUNDS`). */
function attributeBytes(id: string, attribute: string, resources: Resources): number {
  const type = resources[id]?.Type ?? '';
  if (attribute === 'Arn' && type === 'AWS::IAM::Role') return roleArnBytes(id, resources);
  const bound = ATTRIBUTE_BOUNDS[`${type}.${attribute}`];
  if (bound === undefined) throw new Error(`${id}.${attribute} has no bound in this test`);
  return bound;
}

/** The most `value` takes once deployed (the header of this function's test): a string itself, a Join its parts. */
function resolvedBytes(value: unknown, resources: Resources): number {
  if (typeof value === 'string') return Buffer.byteLength(value);
  const token = TokenSchema.parse(value);
  if ('Fn::Join' in token) {
    const [separator, parts] = token['Fn::Join'];
    return parts.reduce<number>((total, part) => total + resolvedBytes(part, resources), 0)
      + Buffer.byteLength(separator) * Math.max(parts.length - 1, 0);
  }
  if ('Ref' in token) return refBytes(token.Ref, resources);
  return attributeBytes(...token['Fn::GetAtt'], resources);
}

/**
 * `env`'s size in bytes as Lambda counts it: the variables as one JSON object, each key and value a JSON string (its
 * quotes, the `:` and the `,`; a literal's own quotes and backslashes escaped), the runtime's price record at its
 * largest.
 */
function environmentBytes(env: Record<string, unknown>, resources: Resources): number {
  const entries = Object.entries(env).map(([key, value]) => Buffer.byteLength(JSON.stringify(key)) + 1
    + (key === 'ENGINEERING_MODEL_PRICE_READ' ? RUNTIME_MAX : valueBytes(value, resources)));
  return 2 + entries.reduce((total, size) => total + size, 0) + Math.max(entries.length - 1, 0);
}

/** One value as a JSON string: a literal as written (its quotes and backslashes escaped), a token at its most. */
function valueBytes(value: unknown, resources: Resources): number {
  if (typeof value === 'string') return Buffer.byteLength(JSON.stringify(value));
  return resolvedBytes(value, resources) + 2;
}

/** The price resources of `template`. */
function priceResources(template: Template): Record<string, { Properties?: Record<string, unknown> }> {
  return template.findResources(FABLE_PRICE_TYPE);
}

/** The statements of the price handler's role's policy. */
function handlerStatements(template: Template): IamStatement[] {
  const attached = { Properties: { Roles: [{ Ref: Match.stringLikeRegexp('FablePriceLambdaServiceRole') }] } };
  return Object.values(template.findResources('AWS::IAM::Policy', attached))
    .flatMap((policy) => IamPolicySchema.parse(policy).Properties.PolicyDocument.Statement);
}

/** The stack outputs' values. */
function outputValues(template: Template): unknown[] {
  return Object.values(template.findOutputs('*')).map((output: { Value?: unknown }) => output.Value);
}

describe('Fable 5.2\'s price read at deploy', { timeout: SYNTH_TIMEOUT_MS }, () => {
  const on = engineeringOnStack();
  afterAll(cleanupAssemblyDirs);

  it('is made where the retention resource is: one, for Fable in the stack\'s region, with its record alone', () => {
    const resources = Object.values(priceResources(on.template));
    expect(resources).toHaveLength(1);
    expect(resources[0]?.Properties).toStrictEqual({
      ServiceToken: expect.anything(), region: 'us-east-1', partition: { Ref: 'AWS::Partition' }, model: FABLE,
      recordParameter: PRICE_PARAMETER, release: appVersion(),
    });
  });

  it('runs again on a release and a new -c modelAgreementRetry, and two synths of one tree give one template', () => {
    const properties = Object.values(priceResources(on.template))[0]?.Properties;
    expect(properties?.release).toBe(appVersion());
    expect(properties?.retry).toBeUndefined();
    const retried = runtimeStack({ engineeringAgents: 'true', modelAgreementRetry: '20261219' }).template;
    expect(Object.values(priceResources(retried))[0]?.Properties?.retry).toBe('20261219');
    expect(runtimeStack({ engineeringAgents: 'true' }).template.toJSON()).toStrictEqual(on.template.toJSON());
  });

  it('does not run again for a -c engineeringModelPrices row (readiness, not the read, says that row wins)', () => {
    const { template } = runtimeStack({ engineeringAgents: 'true',
      engineeringModelPrices: JSON.stringify({ [FABLE]: { input: '7', output: '35' } }) });
    expect(Object.values(priceResources(template))[0]?.Properties)
      .toStrictEqual(Object.values(priceResources(on.template))[0]?.Properties);
  });

  it('is not made where no native role is granted Fable (every role on Kiro)', () => {
    const kiro = runtimeStack({ engineeringAgents: 'true', engineeringHarness: 'kiro' }).template;
    const apiStack = buildApiStack({ engineeringAgents: true, engineeringHarness: 'kiro' });
    const api = serviceEnvironment(Template.fromStack(apiStack), 'voc-agents-api');
    expect([priceResources(kiro), supervisorEnv(kiro).ENGINEERING_MODEL_PRICE_READ,
      api.ENGINEERING_FABLE_PRICE_PARAMETER]).toStrictEqual([{}, undefined, undefined]);
  });

  it('is not made under -c inferenceScope=eu: no resource, no record, no variable anywhere', () => {
    const eu = synthApp({ engineeringAgents: 'true', inferenceScope: 'eu' }, 'eu-west-1');
    const text = eu.stackNames.map((stack) => JSON.stringify(eu.template(stack))).join('\n');
    expect([FABLE_PRICE_TYPE, 'engineering-fable/price-read', 'ENGINEERING_MODEL_PRICE_READ']
      .filter((name) => text.includes(name))).toStrictEqual([]);
  });

  it('runs its handler from its own directory on the runtime\'s SDK, in two minutes at most', () => {
    const [fn] = Object.values(on.template.findResources('AWS::Lambda::Function', {
      Properties: { Handler: 'fable_price.handler' },
    }));
    expect(fn?.Properties).toMatchObject({ Runtime: 'python3.15', Architectures: ['arm64'], Timeout: 120 });
    expect(fn?.Properties?.Layers).toBeUndefined();
  });

  it('grants its handler GetProducts at the us-east-1 endpoint alone, and the read of its own record', () => {
    expect(handlerStatements(on.template)).toStrictEqual([
      expect.objectContaining({ Effect: 'Allow', Action: 'pricing:GetProducts', Resource: '*',
        Condition: { StringEquals: { 'aws:RequestedRegion': 'us-east-1' } } }),
      expect.objectContaining({ Effect: 'Allow', Action: 'ssm:GetParameter', Resource: { 'Fn::Join': ['', [
        'arn:', { Ref: 'AWS::Partition' }, `:ssm:us-east-1:111111111111:parameter${PRICE_PARAMETER}`]] } }),
    ]);
  });

  it('gives no role but its handler\'s pricing:GetProducts, wildcards included', () => {
    // (every role's default policy and its overflow, and every customer-managed policy, in every stack)
    const found = [...statementsByRole(synthApp({ engineeringAgents: 'true' }))]
      .filter(([, statements]) => statements.some((statement) => statement.Effect === 'Allow'
        && statementActions(statement).some((pattern) => actionCovers(pattern, 'pricing:GetProducts'))))
      .map(([role]) => role);
    expect(found).toHaveLength(1);
    expect(found[0]).toMatch(/^VocProcessingStack\/.*FablePriceLambdaServiceRole/);
  });

  it('hands its record to the runtime, the start and the delivery, and to the SSM record', () => {
    const [id] = Object.keys(priceResources(on.template));
    const [record, runtime] = [{ 'Fn::GetAtt': [id, 'record'] }, { 'Fn::GetAtt': [id, 'runtime'] }];
    // (the runtime functions take the record without its why; the SSM record, for readiness, the whole of it)
    expect([supervisorEnv(on.template), functionEnv(on.template, 'voc-engineering-start'),
      functionEnv(on.template, 'voc-engineering-delivery')].map((env) => env.ENGINEERING_MODEL_PRICE_READ))
      .toStrictEqual([runtime, runtime, runtime]);
    on.template.hasResourceProperties('AWS::SSM::Parameter', { Name: PRICE_PARAMETER, Value: record });
  });

  it('leaves the runtime, the start and the delivery room for the largest record in their 4 KB environments', () => {
    const envs = { 'the runtime': supervisorEnv(on.template), 'the start': functionEnv(on.template, 'voc-engineering-start'),
      'the delivery': functionEnv(on.template, 'voc-engineering-delivery') };
    expect(Object.values(envs).map((env) => 'ENGINEERING_MODEL_PRICE_READ' in env)).toStrictEqual([true, true, true]);
    const resources = z.object({ Resources: ResourcesSchema }).parse(on.template.toJSON()).Resources;
    for (const [name, env] of Object.entries(envs)) {
      expect(environmentBytes(env, resources), `${name}, with the runtime's price record at its ${RUNTIME_MAX}-byte `
        + 'bound (CHANGELOG 7.617.00 Known gaps: the headroom)').toBeLessThanOrEqual(ENVIRONMENT_MAX);
    }
  });

  it('refuses to guess a value it cannot bound: an unknown intrinsic, a Ref or an attribute not listed', () => {
    const resources: Resources = { Queue: { Type: 'AWS::SQS::Queue' }, Role: { Type: 'AWS::IAM::Role' } };
    expect(() => resolvedBytes({ 'Fn::ImportValue': 'an-export' }, resources)).toThrow(z.ZodError);
    expect(() => resolvedBytes({ 'Fn::GetAtt': ['Queue', 'Arn'] }, resources)).toThrow('has no bound');
    expect(() => resolvedBytes({ Ref: 'Queue' }, resources)).toThrow('has no bound');
    expect(() => resolvedBytes({ 'Fn::GetAtt': ['Role', 'RoleId'] }, resources)).toThrow('has no bound');
  });

  it('counts a name given as a token at the service\'s limit, and a role\'s Path in its ARN', () => {
    const resources: Resources = {
      Tokened: { Type: 'AWS::DynamoDB::Table', Properties: { TableName: { 'Fn::Join': ['', ['a', 'b']] } } },
      Pathed: { Type: 'AWS::IAM::Role', Properties: { Path: '/engineering/agents/' } },
      TokenPath: { Type: 'AWS::IAM::Role', Properties: { Path: { Ref: 'AWS::StackName' } } },
    };
    expect(resolvedBytes({ Ref: 'Tokened' }, resources)).toBe(255);
    expect(resolvedBytes({ 'Fn::GetAtt': ['Pathed', 'Arn'] }, resources))
      .toBe(ROLE_ARN_MAX + '/engineering/agents/'.length - 1);
    expect(() => resolvedBytes({ 'Fn::GetAtt': ['TokenPath', 'Arn'] }, resources)).toThrow('has no bound');
  });

  it('counts a role\'s ARN at IAM\'s longest and the retention mode at its listed bound', () => {
    const resources: Resources = { Role: { Type: 'AWS::IAM::Role' }, Retention: { Type: 'Custom::FableRetention' } };
    expect(resolvedBytes({ 'Fn::GetAtt': ['Role', 'Arn'] }, resources)).toBe(ROLE_ARN_MAX);
    expect(resolvedBytes({ 'Fn::GetAtt': ['Retention', 'mode'] }, resources)).toBe(128);
  });

  it('counts a role\'s name at IAM\'s 64, the partition at aws-us-gov and the account at 12 digits (W7d)', () => {
    const resources: Resources = { Role: { Type: 'AWS::IAM::Role' } };
    expect([{ Ref: 'Role' }, { Ref: 'AWS::Partition' }, { Ref: 'AWS::AccountId' }]
      .map((ref) => resolvedBytes(ref, resources))).toStrictEqual([64, 10, 12]);
  });

  it('counts a Join as its parts and separators, a named resource at its name, an unnamed one at its longest', () => {
    const resources: Resources = {
      Named: { Type: 'AWS::DynamoDB::Table', Properties: { TableName: 'tbl' } },
      Bucket: { Type: 'AWS::S3::Bucket' },
      Unnamed: { Type: 'AWS::DynamoDB::Table' },
    };
    expect(resolvedBytes({ 'Fn::Join': ['--', ['ab', { Ref: 'Named' }, 'c']] }, resources)).toBe(2 + 3 + 1 + 2 * 2);
    expect(resolvedBytes({ Ref: 'Bucket' }, resources)).toBe(63);
    expect(resolvedBytes({ Ref: 'Unnamed' }, resources)).toBe(128 + 1 + 'Unnamed'.length + 1 + 13);
    // (as JSON: {"KEY":"a\"b","ENGINEERING_MODEL_PRICE_READ":<the record at its bound>})
    expect(environmentBytes({ KEY: 'a"b', ENGINEERING_MODEL_PRICE_READ: { Ref: 'Named' } }, resources))
      .toBe(2 + (5 + 1 + 6) + 1 + ('ENGINEERING_MODEL_PRICE_READ'.length + 2 + 1 + RUNTIME_MAX));
  });

  it('outputs the record and the notice', () => {
    const [id] = Object.keys(priceResources(on.template));
    expect(outputValues(on.template)).toStrictEqual(expect.arrayContaining(
      ['record', 'notice'].map((name) => ({ 'Fn::GetAtt': [id, name] }))));
  });

  it('names its record beside the retention record, a prefixed deployment\'s too', () => {
    expect([fablePriceParameterName('/voc/engineering/'), fablePriceParameterName('/b-voc/engineering/')])
      .toStrictEqual([PRICE_PARAMETER, '/b-voc/engineering-fable/price-read']);
  });

  it('names the record to the Agents API, whose readiness reads it at request time', () => {
    const env = serviceEnvironment(Template.fromStack(buildApiStack({ engineeringAgents: true })), 'voc-agents-api');
    expect([env.ENGINEERING_FABLE_PRICE_PARAMETER, env.ENGINEERING_MODEL_PRICE_READ])
      .toStrictEqual([PRICE_PARAMETER, undefined]);
  });
});
